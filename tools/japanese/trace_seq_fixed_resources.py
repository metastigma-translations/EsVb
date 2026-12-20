#!/usr/bin/env python3
"""Trace the fixed-loaded pQES-only streams in EPICA resources 476/477.

These resources contain pQES but no pBAV. The executable loads their sequence
bytes into object-relative buffers and supplies a separately opened VAB handle
to 0x80013CC8. The walker validates the manifest hashes and follows the
recovered 0x90/B0/C0/E0/F0 parser cursor grammar to the first c/0x1E route.

Unsupported fresh high-nibble controls are consumed as one byte without
changing cached mode, matching the default branch in 0x80043D94. The tool
stops at c/0x1E because its handler may rewind; a following F0-/ byte pair is
reported as physically present, not claimed executed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scan_seq_selector_payloads import load_expanded_resource, decode_7bit  # noqa: E402

RESOURCE_IDS = (0x1DC, 0x1DD)
PQS_OFFSET = 0x0C
INITIAL_HELPER_OFFSET = 0x1F
EXPECTED = {
    0x1DC: {
        "size": 17192,
        "sha256": "eaa3748b821d928244711d8441a3bdfc75ccbbec92d56af49b7aaccb81e8598b",
        "declared_offset": 0x4324,
        "items": 5285,
        "secondary": [(0x1933, 0x63, 0x14), (0x1937, 0x06, 0x7F), (0x431A, 0x63, 0x1E)],
        "ignored_high": [(0x0D0C, 0x81), (0x1687, 0x81), (0x2A89, 0x81), (0x3737, 0x81), (0x40B2, 0x81)],
        "f0_offset": 0x431E,
    },
    0x1DD: {
        "size": 19960,
        "sha256": "5867605f843c37f6583344d8dfe3357c656eb6675d7b95c2a23c2f5e3c36e0f2",
        "declared_offset": 0x4DF4,
        "items": 5991,
        "secondary": [(0x1BD6, 0x63, 0x14), (0x1BDA, 0x06, 0x7F), (0x4DED, 0x63, 0x1E)],
        "ignored_high": [(0x0048, 0x82), (0x20EA, 0x81), (0x2172, 0x81), (0x21FB, 0x81), (0x2306, 0x82)],
        "f0_offset": 0x4DF1,
    },
}


def require(data: bytes, pos: int, count: int, end: int, what: str) -> bytes:
    if pos < 0 or count < 0 or pos + count > end:
        raise ValueError(f"truncated {what} at {pos:#x}, bound={end:#x}")
    return data[pos:pos + count]


def parse_stream(data: bytes, resource_id: int) -> dict:
    if len(data) < 0x24 or data[PQS_OFFSET:PQS_OFFSET + 4] != b"pQES":
        raise ValueError(f"{resource_id:#x}: missing pQES at +0x0C")
    if int.from_bytes(data[0:4], "little") != 3:
        raise ValueError(f"{resource_id:#x}: dword[0] is not 3")
    if int.from_bytes(data[8:12], "little") * 4 != len(data):
        raise ValueError(f"{resource_id:#x}: expanded-size field mismatch")
    if b"pBAV" in data:
        raise ValueError(f"{resource_id:#x}: unexpected pBAV signature")
    if data[0x11] != 0:
        raise ValueError(f"{resource_id:#x}: unsupported pQES initializer byte +0x11")

    init_bytes, init_value = decode_7bit(data, INITIAL_HELPER_OFFSET)
    start = INITIAL_HELPER_OFFSET + len(init_bytes)
    if start != 0x20:
        raise ValueError(f"{resource_id:#x}: expected first command at 0x20, got {start:#x}")

    declared_offset = int.from_bytes(data[4:8], "little") * 4
    if declared_offset + 4 > len(data):
        raise ValueError(f"{resource_id:#x}: dword[+4] offset outside expanded resource")
    offset_bytes = data[declared_offset:declared_offset + 4]

    # dword[+4] is not a pBAV boundary in these files. Parse against the
    # expanded resource length and stop at the first actual c/0x1E dispatch.
    pos = start
    mode = None
    rows: list[dict] = []
    secondary: list[dict] = []
    ignored_high: list[tuple[int, int]] = []
    terminal = None

    while pos < len(data):
        command_offset = pos
        control = data[pos]
        pos += 1
        fresh = bool(control & 0x80)

        if fresh:
            high = control & 0xF0
            if high in (0x90, 0xB0, 0xC0, 0xE0):
                mode = high
            elif high == 0xF0:
                mode = 0xFF
            else:
                ignored_high.append((command_offset, control))
                rows.append({
                    "offset": command_offset, "form": "ignored-high", "kind": "ignored-high",
                    "control": control, "mode": mode, "next": pos,
                })
                continue

        if mode is None:
            raise ValueError(f"{resource_id:#x}: no cached mode at {command_offset:#x}")

        row = {"offset": command_offset, "control": control, "fresh": fresh, "mode": mode}

        if mode == 0x90:
            if fresh:
                operands = require(data, pos, 2, len(data), "fresh-90 operands")
                row["operands"] = operands.hex(" ").upper()
                pos += 2
                form = "fresh-90"
            else:
                form = "cached-90"
            helper_offset = pos
            helper_bytes, helper_value = decode_7bit(data, pos)
            pos += len(helper_bytes)
            row.update(
                helper_offset=helper_offset, helper=helper_bytes.hex(" ").upper(),
                helper_value=helper_value, helper_result=helper_value * 10, form=form,
            )

        elif mode == 0xB0:
            if fresh:
                selector = require(data, pos, 1, len(data), "fresh-B selector")[0]
                pos += 1
                form = "fresh-B"
            else:
                selector = control
                form = "cached-B"
            argument = require(data, pos, 1, len(data), "B argument")[0]
            pos += 1
            helper_offset = pos
            helper_bytes, helper_value = decode_7bit(data, pos)
            pos += len(helper_bytes)
            route = {
                "offset": command_offset, "form": form, "selector": selector,
                "argument": argument, "helper": helper_bytes.hex(" ").upper(),
                "helper_value": helper_value, "next": pos,
            }
            secondary.append(route)
            row.update(
                selector=selector, argument=argument, helper_offset=helper_offset,
                helper=helper_bytes.hex(" ").upper(), helper_value=helper_value,
                helper_result=helper_value * 10, form=form,
            )
            if selector == 0x63 and argument == 0x1E:
                terminal = {"kind": "c/0x1E", "offset": command_offset, "next": pos}

        elif mode == 0xC0:
            if fresh:
                argument = require(data, pos, 1, len(data), "fresh-C operand")[0]
                pos += 1
                form = "fresh-C"
            else:
                argument = control
                form = "cached-C"
            helper_offset = pos
            helper_bytes, helper_value = decode_7bit(data, pos)
            pos += len(helper_bytes)
            row.update(
                argument=argument, helper_offset=helper_offset,
                helper=helper_bytes.hex(" ").upper(), helper_value=helper_value,
                helper_result=helper_value * 10, form=form,
            )

        elif mode == 0xE0:
            if fresh:
                row["skipped_byte"] = require(data, pos, 1, len(data), "fresh-E skip")[0]
                pos += 1
                form = "fresh-E"
            else:
                form = "cached-E"
            row["argument"] = require(data, pos, 1, len(data), "E argument")[0]
            pos += 1
            helper_offset = pos
            helper_bytes, helper_value = decode_7bit(data, pos)
            pos += len(helper_bytes)
            row.update(
                helper_offset=helper_offset, helper=helper_bytes.hex(" ").upper(),
                helper_value=helper_value, helper_result=helper_value * 10, form=form,
            )

        elif mode == 0xFF:
            if fresh:
                probe = require(data, pos, 1, len(data), "fresh-F probe")[0]
                pos += 1
                form = "fresh-F"
            else:
                probe = control
                form = "cached-F"
            row["probe"] = probe
            if probe == 0x2F:
                row.update(form=form, kind="F0-slash", next=pos)
                rows.append(row)
                break
            row["handler_bytes"] = require(data, pos, 3, len(data), "F handler data").hex(" ").upper()
            pos += 3
            helper_offset = pos
            helper_bytes, helper_value = decode_7bit(data, pos)
            pos += len(helper_bytes)
            row.update(
                helper_offset=helper_offset, helper=helper_bytes.hex(" ").upper(),
                helper_value=helper_value, helper_result=helper_value * 10, form=form,
            )
        else:
            raise ValueError(f"{resource_id:#x}: unsupported cached mode {mode:#x}")

        if pos > len(data):
            raise ValueError(f"{resource_id:#x}: command at {command_offset:#x} overruns resource")
        row.update(kind=row["form"], next=pos)
        rows.append(row)
        if terminal and terminal["offset"] == command_offset:
            break

    if terminal is None:
        raise ValueError(f"{resource_id:#x}: first c/0x1E route not found")

    marker_offset = terminal["next"]
    f0_marker = data[marker_offset:marker_offset + 2] == b"\xFF/"
    expected = EXPECTED[resource_id]
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != expected["size"] or digest != expected["sha256"]:
        raise ValueError(f"{resource_id:#x}: expanded size/SHA differs from audited source")
    if declared_offset != expected["declared_offset"]:
        raise ValueError(f"{resource_id:#x}: dword[+4] offset differs from audited source")
    if len(rows) != expected["items"]:
        raise ValueError(f"{resource_id:#x}: parser item count {len(rows)} != expected {expected['items']}")

    actual_secondary = [(r["offset"], r["selector"], r["argument"]) for r in secondary]
    if actual_secondary != expected["secondary"]:
        raise ValueError(f"{resource_id:#x}: secondary route list differs: {actual_secondary}")
    if ignored_high != expected["ignored_high"]:
        raise ValueError(f"{resource_id:#x}: ignored-high controls differ: {ignored_high}")
    if marker_offset != expected["f0_offset"] or not f0_marker:
        raise ValueError(f"{resource_id:#x}: expected physical F0-/ marker at {expected['f0_offset']:#x}")

    counts = Counter(row["kind"] for row in rows)
    return {
        "resource": resource_id, "expanded_size": len(data), "sha256": digest,
        "word0": int.from_bytes(data[0:4], "little"),
        "word4": int.from_bytes(data[4:8], "little"),
        "word8": int.from_bytes(data[8:12], "little"),
        "pQES_offset": PQS_OFFSET, "initial_helper_offset": INITIAL_HELPER_OFFSET,
        "initial_helper": init_bytes.hex(" ").upper(), "initial_helper_value": init_value,
        "first_command": start, "declared_aux_offset": declared_offset,
        "declared_aux_bytes": offset_bytes.hex(" ").upper(), "pBAV_present": False,
        "parser_items": len(rows), "counts": dict(counts), "secondary": secondary,
        "ignored_high": ignored_high, "c1e_terminal_offset": terminal["offset"],
        "c1e_next_cursor": terminal["next"],
        "following_bytes": data[marker_offset:marker_offset + 8].hex(" ").upper(),
        "f0_slash_offset": marker_offset, "f0_slash_present": f0_marker, "rows": rows,
    }


def render(results: list[dict]) -> str:
    lines = [
        "Fixed-loaded pQES-only resource trace: EPICA IDs 476 and 477",
        "Parser basis: 0x80043D94 / 0x80043FB8, secondary dispatch 0x80046684, helper 0x80044144.",
        "The parser stops at the first c/0x1E route; following F0-/ bytes are physical markers, not claimed executed.",
        "",
        "resource  expanded  first  items  fresh90  cached90  freshC  ignored-high  c14  B0/06  c1E",
    ]
    for result in results:
        counts = result["counts"]
        sec = result["secondary"]
        c14 = sum(x["selector"] == 0x63 and x["argument"] == 0x14 for x in sec)
        b06 = sum(x["selector"] == 0x06 and x["argument"] == 0x7F for x in sec)
        lines.append(
            f"0x{result['resource']:03X}  {result['expanded_size']:8d}  "
            f"0x{result['first_command']:04X}  {result['parser_items']:5d}  "
            f"{counts.get('fresh-90',0):7d} {counts.get('cached-90',0):9d} "
            f"{counts.get('fresh-C',0):7d} {counts.get('ignored-high',0):12d} "
            f"{c14:3d} {b06:6d} 0x{result['c1e_terminal_offset']:04X}"
        )
        lines += [
            f"  SHA-256: {result['sha256']}",
            f"  dword[+0]=3; dword[+4]*4=0x{result['declared_aux_offset']:X}; "
            f"dword[+8]*4=0x{result['expanded_size']:X}",
            f"  bytes at dword[+4]*4: {result['declared_aux_bytes']} (CRLF CRLF; no pBAV signature)",
            f"  pQES at +0x0C; initial helper +0x1F={result['initial_helper']} -> "
            f"{result['initial_helper_value']*10}; first command +0x{result['first_command']:X}",
            "  executed secondary routes: " + "; ".join(
                f"@0x{x['offset']:X} sel={x['selector']:02X} arg={x['argument']:02X} "
                f"helper={x['helper']} next=0x{x['next']:X}" for x in sec
            ),
            "  ignored one-byte controls: " + ", ".join(
                f"{byte:02X}@0x{offset:X}" for offset, byte in result["ignored_high"]
            ),
            f"  c/1E consumes through 0x{result['c1e_next_cursor']:X}; "
            f"following bytes: {result['following_bytes']}; physical F0-/ at 0x{result['f0_slash_offset']:X}",
        ]
    lines += [
        "",
        "Runtime linkage confirmed in SLPS_014.65:",
        "- 0x80017530 calls 0x80020C50 with mode 1 at 0x8001759C.",
        "- Mode 1 selects raw VAB resources 13 and 14; 0x80020C50 opens them through 0x80013C58 and writes the returned signed handle to global 0x8006659C at 0x80020D08.",
        "- 0x80017D3C fixed-loads resources 476/477 into object+0x8C3B4 / object+0x913B4 at 0x80018630 / 0x80018644.",
        "- 0x80017098 selects one buffer using current subrecord byte +0x1C8, reads dword[+0] (=3), and calls 0x80013CC8 with sequence pointer base+0x0C, current handle (s16)global[0x8006659C], and count/parameter 1.",
        "- The returned sequence handle is stored at object+0x13C8; 0x80013DB4 is then called with numeric mode 0x28 or 0x26. These values remain unnamed.",
        "- 0x8001B5DC is the only direct base-EXE caller found for 0x80017098; it calls only when the preceding 0x8008DB4C result is zero.",
        "",
        "Evidence boundary:",
        "- These are pQES-only sequence streams linked to a separately opened VAB handle; they are not standalone pQES/pBAV containers.",
        "- The first sequential pass reaches c/0x1E after c/0x14 and cached-B0 selector06/argument7F. The c/0x1E handler may rewind based on record+0x1D; do not claim the following F0-/ is reached in this pass.",
        "- dword[+4] is recorded as a raw offset field only. Its value lands on CRLF CRLF; this trace does not assign that field a semantic name.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="EPICA unpack work directory")
    parser.add_argument("--manifest", type=Path, required=True, help="EPICA manifest.json")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = {int(entry["id"]): entry for entry in manifest["entries"]}
    results = []
    for rid in RESOURCE_IDS:
        if rid not in entries:
            raise ValueError(f"manifest does not contain resource {rid:#x}")
        data, _, _ = load_expanded_resource(args.work, entries[rid])
        results.append(parse_stream(data, rid))
    report = render(results)
    print(report, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.writer(stream)
            writer.writerow([
                "resource", "offset", "form", "control", "mode", "selector",
                "argument", "helper", "helper_value", "next",
            ])
            for result in results:
                for row in result["rows"]:
                    writer.writerow([
                        f"0x{result['resource']:03X}", f"0x{row['offset']:X}",
                        row.get("form") or row["kind"], f"0x{row['control']:02X}",
                        "" if row["mode"] is None else f"0x{row['mode']:02X}",
                        "" if "selector" not in row else f"0x{row['selector']:02X}",
                        "" if "argument" not in row else f"0x{row['argument']:02X}",
                        row.get("helper", ""), row.get("helper_value", ""),
                        f"0x{row['next']:X}",
                    ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
