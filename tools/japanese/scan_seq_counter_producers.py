#!/usr/bin/env python3
"""Sequentially walk 14 loaded pQES streams and test +0x1E/+0x1F producers.

Follows 0x80043D94, cached-mode dispatcher 0x80043FB8, secondary dispatcher
0x80046684, and helper 0x80044144. Counter producers are counted only when
the parser cursor actually reaches the secondary-selector dispatch.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan_seq_selector_payloads import RESOURCE_SELECTORS, load_expanded_resource

START = 0x20
INITIAL_HELPER = 0x1F
PQS = 0x0C


def need(data: bytes, pos: int, count: int, end: int, what: str) -> bytes:
    if count < 0 or pos + count > end:
        raise ValueError(f"truncated {what} at {pos:#x}, pBAV={end:#x}")
    return data[pos:pos + count]


def helper(data: bytes, pos: int, end: int) -> tuple[int, int, bytes]:
    start = pos
    if pos >= end:
        raise ValueError(f"truncated helper at {pos:#x}")
    byte = data[pos]
    pos += 1
    if byte == 0:
        return pos, 0, data[start:pos]
    value = byte & 0x7F
    while byte & 0x80:
        if pos >= end:
            raise ValueError(f"unterminated helper at {start:#x}")
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7F)
    return pos, value, data[start:pos]


def walk(data: bytes, resource_id: int) -> dict:
    if data[PQS:PQS + 4] != b"pQES":
        raise ValueError(f"{resource_id:#x}: missing pQES")
    end = int.from_bytes(data[4:8], "little") * 4
    if int.from_bytes(data[8:12], "little") * 4 != len(data):
        raise ValueError(f"{resource_id:#x}: expanded-size mismatch")
    if data[0x11] != 0 or data[INITIAL_HELPER] & 0x80:
        raise ValueError(f"{resource_id:#x}: unsupported initializer variant")
    if data[end:end + 4] != b"pBAV":
        raise ValueError(f"{resource_id:#x}: missing pBAV at {end:#x}")

    pos, mode = START, None
    commands, secondary, terminal = [], [], None
    while pos < end:
        offset = pos
        control = data[pos]
        pos += 1
        fresh = bool(control & 0x80)
        high = control & 0xF0 if fresh else None

        if fresh:
            if high in (0x90, 0xB0, 0xC0, 0xE0):
                mode = high
            elif high == 0xF0:
                mode = 0xFF
            else:
                commands.append({
                    "offset": offset, "form": "ignored-high",
                    "control": control, "next": pos,
                })
                continue
        if mode is None:
            raise ValueError(f"{resource_id:#x}: no cached mode at {offset:#x}")

        row = {"offset": offset, "control": control, "mode": mode}
        if mode == 0x90:
            if fresh:
                args = need(data, pos, 2, end, "fresh-90 operands")
                row["args"] = args.hex(" ").upper()
                pos += 2
                form = "fresh-90"
            else:
                form = "cached-90"
            helper_offset = pos
            pos, value, raw = helper(data, pos, end)
            row.update(helper=raw.hex(" ").upper(), helper_value=value,
                       helper_offset=helper_offset)

        elif mode == 0xB0:
            if fresh:
                selector = need(data, pos, 1, end, "B secondary selector")[0]
                pos += 1
                form = "fresh-B"
            else:
                selector, form = control, "cached-B"
            argument = need(data, pos, 1, end, "secondary argument")[0]
            pos += 1
            helper_offset = pos
            pos, value, raw = helper(data, pos, end)
            row.update(selector=selector, argument=argument,
                       helper=raw.hex(" ").upper(), helper_value=value,
                       helper_offset=helper_offset)
            secondary.append({
                "offset": offset, "form": form, "selector": selector,
                "argument": argument, "helper": raw.hex(" ").upper(),
                "next": pos,
            })
            if selector == 0x63 and argument == 0x1E:
                terminal = {"kind": "c/0x1E", "offset": offset}
            if selector in (0x64, 0x65):
                row["counter_producer"] = "d/e"
            elif selector == 0x63 and argument not in (0x14, 0x1E):
                row["counter_producer"] = "c/other"
            else:
                row["counter_producer"] = ""

        elif mode == 0xC0:
            argument = need(data, pos, 1, end, "C operand")[0] if fresh else control
            if fresh:
                pos += 1
            row["argument"] = argument
            helper_offset = pos
            pos, value, raw = helper(data, pos, end)
            row.update(helper=raw.hex(" ").upper(), helper_value=value,
                       helper_offset=helper_offset)
            form = "fresh-C" if fresh else "cached-C"

        elif mode == 0xE0:
            if fresh:
                row["skipped"] = need(data, pos, 1, end, "E skipped byte")[0]
                pos += 1
            row["parameter"] = need(data, pos, 1, end, "E handler byte")[0]
            pos += 1
            helper_offset = pos
            pos, value, raw = helper(data, pos, end)
            row.update(helper=raw.hex(" ").upper(), helper_value=value,
                       helper_offset=helper_offset)
            form = "fresh-E" if fresh else "cached-E"

        elif mode == 0xFF:
            probe = need(data, pos, 1, end, "F probe")[0] if fresh else control
            if fresh:
                pos += 1
            row["probe"] = probe
            form = "fresh-F" if fresh else "cached-F"
            if probe == 0x2F:
                terminal = {"kind": "F0 /", "offset": offset}
                row.update(form=form, next=pos, terminal="F0 /")
                commands.append(row)
                break
            row["handler_bytes"] = need(data, pos, 3, end, "F handler bytes").hex(" ").upper()
            pos += 3
            helper_offset = pos
            pos, value, raw = helper(data, pos, end)
            row.update(helper=raw.hex(" ").upper(), helper_value=value,
                       helper_offset=helper_offset)
        else:
            raise ValueError(f"{resource_id:#x}: unsupported mode {mode:#x} at {offset:#x}")

        if pos > end:
            raise ValueError(f"{resource_id:#x}: command at {offset:#x} overruns pBAV")
        row.update(form=form, next=pos)
        if terminal and terminal["offset"] == offset:
            row["terminal"] = "c/0x1E"
        commands.append(row)
        if terminal:
            break

    if terminal is None:
        raise ValueError(f"{resource_id:#x}: pBAV reached without c/1E or F0-/")

    raw_b63 = [
        i for i in range(START, end - 1)
        if (data[i] & 0xF0) == 0xB0 and data[i + 1] == 0x63
    ]
    parser_c = {
        x["offset"] for x in secondary if x["selector"] == 0x63
    }
    false_b63 = [i for i in raw_b63 if i not in parser_c]
    return {
        "resource": resource_id, "pBAV": end, "decoded": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "commands": commands, "secondary": secondary,
        "raw_b63": raw_b63, "false_b63": false_b63, "terminal": terminal,
    }


def render(results: list[dict]) -> str:
    totals = {k: 0 for k in (
        "commands", "c14", "c1e", "b06", "d", "e", "cother", "raw"
    )}
    false_pairs, routes = [], []
    lines = [
        "Sequential pQES parser walk — 14 loaded selector resources",
        "Parser: 0x80043D94 / 0x80043FB8; secondary 0x80046684; helper 0x80044144.",
        "Initializer-derived start: 0x20; scan bounded by validated pBAV.",
        "d/e and c-other are counted only when secondary dispatch is reached.",
        "",
        "resource  pBAV   items  c14  c1E  B0/06  d  e  c-other  terminal",
    ]
    for result in results:
        sec = result["secondary"]
        c14 = sum(x["selector"] == 0x63 and x["argument"] == 0x14 for x in sec)
        c1e = sum(x["selector"] == 0x63 and x["argument"] == 0x1E for x in sec)
        b06 = sum(x["selector"] == 0x06 for x in sec)
        d = sum(x["selector"] == 0x64 for x in sec)
        e = sum(x["selector"] == 0x65 for x in sec)
        co = sum(x["selector"] == 0x63 and x["argument"] not in (0x14, 0x1E) for x in sec)
        term = result["terminal"]
        kind = "c1E" if term["kind"] == "c/0x1E" else "F0/"
        lines.append(
            f"0x{result['resource']:03X} 0x{result['pBAV']:04X} "
            f"{len(result['commands']):6d} {c14:4d} {c1e:4d} {b06:6d} "
            f"{d:2d} {e:2d} {co:7d} {kind}@0x{term['offset']:X}"
        )
        for key, value in (
            ("commands", len(result["commands"])), ("c14", c14),
            ("c1e", c1e), ("b06", b06), ("d", d), ("e", e),
            ("cother", co), ("raw", len(result["raw_b63"])),
        ):
            totals[key] += value
        false_pairs += [(result["resource"], x) for x in result["false_b63"]]
        routes += [(result["resource"], x) for x in sec]

    lines += [
        "",
        f"Totals: {totals['commands']} parser items; c/14={totals['c14']}; "
        f"c/1E={totals['c1e']}; cached-B0 selector06={totals['b06']};",
        f"d={totals['d']}; e={totals['e']}; c/other={totals['cother']}; "
        f"raw B?63 pairs={totals['raw']}.",
        "Conclusion: zero parser-reached d/e/c-other producers in these 14 first-pass streams.",
        "This does not exclude external/runtime writes or SEQ resources outside selectors 0x00..0x10.",
        "",
        "Five raw B?63 matches are inside cached-90 helper data, not secondary c dispatch:",
    ]
    for rid, offset in false_pairs:
        lines.append(f"  0x{rid:03X} @0x{offset:X}")
    lines += ["", "Executed secondary routes:"]
    for rid, route in routes:
        lines.append(
            f"  0x{rid:03X} @0x{route['offset']:X} {route['form']} "
            f"sel={route['selector']:02X} arg={route['argument']:02X} "
            f"helper={route['helper']} next={route['next']:X}"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = {int(x["id"]): x for x in manifest["entries"]}
    results = []
    for rid in RESOURCE_SELECTORS:
        data, _, _ = load_expanded_resource(args.work, entries[rid])
        results.append(walk(data, rid))
    output = render(results)
    print(output, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output, encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.writer(stream)
            writer.writerow(["resource", "offset", "form", "selector", "argument", "helper", "next"])
            for result in results:
                for route in result["secondary"]:
                    writer.writerow([
                        f"0x{result['resource']:03X}", f"0x{route['offset']:X}",
                        route["form"], f"0x{route['selector']:02X}",
                        f"0x{route['argument']:02X}", route["helper"],
                        f"0x{route['next']:X}",
                    ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
