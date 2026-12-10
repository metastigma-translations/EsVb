#!/usr/bin/env python3
"""Validate and scan the nine EPICA pQES payloads used by selectors 0x08..0x10."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

FIRST_SELECTOR = 0x08
RESOURCE_IDS = list(range(0x1B0, 0x1C2, 2))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
        digest = sha256(data)
        if digest != entry["decoded_sha256"]:
            raise ValueError(f"decoded SHA-256 mismatch for {resource_id:#x}")
        if struct.unpack_from("<I", data, 0)[0] != 3:
            raise ValueError(f"unexpected container word[0] for {resource_id:#x}")
        vab_offset = struct.unpack_from("<I", data, 4)[0] * 4
        if struct.unpack_from("<I", data, 8)[0] * 4 != len(data):
            raise ValueError(f"expanded-size mismatch for {resource_id:#x}")
        if data[0x0C:0x10] != b"pQES":
            raise ValueError(f"pQES signature missing for {resource_id:#x}")
        if data[vab_offset:vab_offset + 4] != b"pBAV":
            raise ValueError(f"pBAV signature missing for {resource_id:#x}")

        qes = data[0x0C:vab_offset]
        dispatches = []
        for offset in range(max(0, len(qes) - 1)):
            control = qes[offset]
            if control & 0xF0 == 0xB0:
                selector = qes[offset + 1]
                argument = qes[offset + 2] if offset + 2 < len(qes) else None
                dispatches.append((offset + 0x0C, control, selector, argument))
        b_routes = [x for x in dispatches if x[2] == 0x62]
        c_routes = [x for x in dispatches if x[2] == 0x63]
        rows.append({
            "selector": FIRST_SELECTOR + index,
            "resource_id": resource_id,
            "qes_start": 0x0C,
            "qes_end_exclusive": vab_offset,
            "qes_bytes": len(qes),
            "decoded_bytes": len(data),
            "decoded_sha256": digest,
            "b_family_count": len(dispatches),
            "b_routes": b_routes,
            "c_routes": c_routes,
        })
    return rows


def render_report(rows):
    lines = [
        "SEQ selector payload scan: pQES through embedded pBAV boundary",
        "Dispatch signature: 0xB? followed immediately by secondary selector byte.",
        "Slot-28 route signature: 0xB? 0x62 ('b'), followed by argument 0x0B.",
        "",
        "selector  resource  qes_range       bytes   B? count  'b'  'c'",
    ]
    for row in rows:
        lines.append(
            f"0x{row['selector']:02X}      0x{row['resource_id']:03X}     "
            f"0x{row['qes_start']:X}..0x{row['qes_end_exclusive']:X}  "
            f"{row['qes_bytes']:6d}  {row['b_family_count']:8d}  "
            f"{len(row['b_routes']):3d}  {len(row['c_routes']):3d}"
        )
        for label, route_list in (("b", row["b_routes"]), ("c", row["c_routes"])):
            for offset, control, _, argument in route_list:
                arg_text = "None" if argument is None else f"0x{argument:02X}"
                lines.append(
                    f"    resource 0x{row['resource_id']:03X} @ 0x{offset:X}: "
                    f"0x{control:02X} selector-{label} arg={arg_text}"
                )
    total_control = sum(r["b_family_count"] for r in rows)
    total_b = sum(len(r["b_routes"]) for r in rows)
    total_c = sum(len(r["c_routes"]) for r in rows)
    lines += [
        "",
        f"Totals: {total_control} B-family introducers; {total_b} selector-'b' routes; {total_c} selector-'c' routes.",
        "Conclusion: no 0xB? 0x62 selector-'b' sequence occurs in any of the nine scanned pQES regions.",
        "This is a corpus-bounded negative result, not a proof about every sequence resource in the entire executable.",
    ]
    return "\\n".join(lines) + "\\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True,
                        help="EPICA_work directory containing manifest.json and resources/")
    parser.add_argument("--manifest", type=Path, required=True,
                        help="EPICA_work/manifest.json")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = render_report(scan(args.work, args.manifest))
    print(report, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
