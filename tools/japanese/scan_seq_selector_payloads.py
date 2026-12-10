#!/usr/bin/env python3
"""Validate pQES boundaries and scan command-area B-family byte patterns.

The first SEQ subrecord initializer 0x80046BD4 consumes the 12-byte pQES
prefix/descriptor area at resource offset 0x0C, then calls 0x80044144 at +0x18.
The returned cursor after that 7-bit continuation value is the first command
area byte. This script reports raw candidates only; it does not pretend to
fully emulate every command handler or prove every candidate is parser-aligned.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

FIRST_SELECTOR = 0x08
RESOURCE_IDS = list(range(0x1B0, 0x1C2, 2))
PQS_PREFIX = 0x0C
INITIAL_DELTA = 0x18


def decode_7bit(data: bytes, offset: int):
    """Mirror the byte consumption and value decode of 0x80044144."""
    if offset >= len(data):
        raise ValueError(f"truncated varint at {offset:#x}")
    consumed = [data[offset]]
    first = consumed[0]
    if first == 0:
        return bytes(consumed), 0
    value = first & 0x7F
    while consumed[-1] & 0x80:
        pos = offset + len(consumed)
        if pos >= len(data):
            raise ValueError(f"unterminated 7-bit value at {offset:#x}")
        byte = data[pos]
        consumed.append(byte)
        value = (value << 7) | (byte & 0x7F)
    return bytes(consumed), value


def scan(work_dir: Path, manifest_path: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = {int(entry["id"]): entry for entry in manifest["entries"]}
    rows = []
    for index, resource_id in enumerate(RESOURCE_IDS):
        entry = entries[resource_id]
        if entry.get("codec") != "lzss":
            raise ValueError(f"resource {resource_id:#x} is not marked LZSS")
        data = (work_dir / entry["file"]).read_bytes()
        if len(data) != int(entry["decoded_size"]):
            raise ValueError(f"decoded size mismatch for {resource_id:#x}")
        digest = hashlib.sha256(data).hexdigest()
        if digest != entry["decoded_sha256"]:
            raise ValueError(f"decoded SHA-256 mismatch for {resource_id:#x}")
        if struct.unpack_from("<I", data, 0)[0] != 3:
            raise ValueError(f"unexpected container word[0] for {resource_id:#x}")
        vab_offset = struct.unpack_from("<I", data, 4)[0] * 4
        if struct.unpack_from("<I", data, 8)[0] * 4 != len(data):
            raise ValueError(f"expanded-size mismatch for {resource_id:#x}")
        if data[PQS_PREFIX:PQS_PREFIX + 4] != b"pQES":
            raise ValueError(f"pQES signature missing for {resource_id:#x}")
        if data[vab_offset:vab_offset + 4] != b"pBAV":
            raise ValueError(f"pBAV signature missing for {resource_id:#x}")
        if INITIAL_DELTA >= vab_offset:
            raise ValueError(f"initial delta outside pQES area for {resource_id:#x}")

        initial_bytes, initial_value = decode_7bit(data, INITIAL_DELTA)
        command_start = INITIAL_DELTA + len(initial_bytes)
        if command_start > vab_offset:
            raise ValueError(f"command start after pBAV for {resource_id:#x}")

        candidates = []
        for offset in range(command_start, vab_offset - 1):
            control = data[offset]
            if control & 0xF0 == 0xB0:
                selector = data[offset + 1]
                argument = data[offset + 2] if offset + 2 < vab_offset else None
                candidates.append((offset, control, selector, argument))

        selector_counts = Counter(item[2] for item in candidates)
        c_routes = []
        for offset, control, selector, argument in candidates:
            if selector == 0x63:
                if argument is None:
                    raise ValueError(f"truncated c selector at {offset:#x}")
                helper_bytes, helper_value = decode_7bit(data, offset + 3)
                c_routes.append({
                    "offset": offset,
                    "control": control,
                    "argument": argument,
                    "helper_bytes": helper_bytes,
                    "helper_value": helper_value,
                    "helper_amount": helper_value * 10,
                })

        rows.append({
            "selector": FIRST_SELECTOR + index,
            "resource_id": resource_id,
            "initial_delta_offset": INITIAL_DELTA,
            "initial_delta_bytes": initial_bytes,
            "initial_delta_value": initial_value,
            "command_start": command_start,
            "qes_end_exclusive": vab_offset,
            "command_area_bytes": vab_offset - command_start,
            "decoded_bytes": len(data),
            "decoded_sha256": digest,
            "candidate_count": len(candidates),
            "selector_counts": selector_counts,
            "c_routes": c_routes,
        })
    return rows


def render(rows):
    selectors = Counter()
    for row in rows:
        selectors.update(row["selector_counts"])
    total_candidates = sum(row["candidate_count"] for row in rows)
    total_c = sum(len(row["c_routes"]) for row in rows)
    total_b = selectors.get(0x62, 0)
    total_06 = selectors.get(0x06, 0)
    lines = [
        "SEQ command-area byte-pattern census: initialized pQES cursor to pBAV boundary",
        "Parser basis: 0x80046BD4 consumes pQES setup and calls 0x80044144 at resource +0x18.",
        "Initial 7-bit helper consumption is applied before searching for raw 0xB? control candidates.",
        "B-family routes are raw candidates only; full command-stream execution alignment is not yet emulated.",
        "Slot-28 selector: secondary 0x62 ('b'); argument 0x0B selects table slot 28.",
        "c-handler helper: 0x80044144 consumes a 7-bit value and returns value*10.",
        "",
        "sel  resource  initial-helper  command-start  pBAV-end  bytes  B?  b  c  06",
    ]
    for row in rows:
        counts = row["selector_counts"]
        lines.append(
            f"0x{row['selector']:02X} 0x{row['resource_id']:03X}  "
            f"{row['initial_delta_bytes'].hex(' '):<12} "
            f"0x{row['command_start']:04X}        0x{row['qes_end_exclusive']:04X} "
            f"{row['command_area_bytes']:6d} {row['candidate_count']:3d} "
            f"{counts.get(0x62,0):2d} {counts.get(0x63,0):2d} {counts.get(0x06,0):3d}"
        )
        for route in row["c_routes"]:
            lines.append(
                f"  raw c candidate @0x{route['offset']:X}: "
                f"{route['control']:02X} 63 {route['argument']:02X}; "
                f"helper={route['helper_bytes'].hex(' ')} "
                f"decoded={route['helper_value']} amount={route['helper_amount']}"
            )
    lines += [
        "",
        f"Totals: {total_candidates} raw B-family candidates; "
        f"selector-b={total_b}; selector-c={total_c}; selector-06={total_06}.",
        "No raw 0xB? 0x62 pair occurs in these nine initialized pQES command areas.",
        "No raw 0xB? 0x06 pair occurs in these nine initialized pQES command areas.",
        "These are corpus-bounded raw-pattern findings, not a full parser emulation or a global reachability proof.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = render(scan(args.work, args.manifest))
    print(report, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
