#!/usr/bin/env python3
"""Audit both three-byte command slots in resource-1 32-byte records.

Reads the union of 34 static main-object families and 19 optional-template
families (38 unique primary-map code bytes) documented in
docs/XA_SELECTOR_MANIFEST.md. It validates each companion resource's 64-block
table and every record boundary, then scans both command slots.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

# (primary-map code byte, first raw resource n, expected command-record count)
# Union: 34 main descriptor values + the four optional-only values 00, 02, 03, 2A.
CODE_FAMILIES = (
    (0x00, 0x109, 550), (0x01, 0x10B, 487), (0x02, 0x10D, 462),
    (0x03, 0x10F, 525), (0x04, 0x111, 525), (0x05, 0x113, 525),
    (0x06, 0x115, 525), (0x07, 0x117, 525), (0x08, 0x119, 525),
    (0x09, 0x11B, 453), (0x0A, 0x11D, 465), (0x0B, 0x11F, 525),
    (0x0C, 0x121, 321), (0x0D, 0x123, 525), (0x0F, 0x127, 514),
    (0x10, 0x129, 464), (0x11, 0x12B, 527), (0x12, 0x12D, 525),
    (0x13, 0x12F, 525), (0x14, 0x131, 463), (0x16, 0x135, 526),
    (0x17, 0x137, 360), (0x19, 0x13B, 465), (0x1A, 0x13D, 525),
    (0x1B, 0x13F, 620), (0x1C, 0x141, 466), (0x1D, 0x143, 526),
    (0x1E, 0x145, 344), (0x1F, 0x147, 525), (0x20, 0x149, 525),
    (0x21, 0x14B, 526), (0x22, 0x14D, 528), (0x25, 0x153, 526),
    (0x26, 0x155, 525), (0x2A, 0x15D, 514),
    (0x2B, 0x15F, 525), (0x2C, 0x161, 321),
    (0x2D, 0x163, 525),
)
BLOCKS = 64
HEADER_SIZE = 0x40
RECORD_SIZE = 32
SLOT_DELTAS = (0x1A, 0x1D)
MAX_OPCODE = 36
XA_SELECTOR_ROWS = 57
BLOCK_SELECT_OPCODE = 20
BLOCK_TABLE_ENTRIES = 64


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def u32(data: bytes, pos: int) -> int:
    if pos < 0 or pos + 4 > len(data):
        raise ValueError(f"u32 at {pos:#x} is outside data size {len(data):#x}")
    return struct.unpack_from("<I", data, pos)[0]


def parse_directory(epica: bytes) -> dict[int, tuple[int, int]]:
    if len(epica) < 0x1800:
        raise ValueError("EPICA.BIN is shorter than its 0x1800-byte directory")
    entries = {}
    for rid in range(768):
        offset, size = struct.unpack_from("<II", epica, rid * 8)
        if size:
            if rid >= 702 or offset < 0x1800 or offset + size > len(epica):
                raise ValueError(f"invalid populated directory record {rid}: {offset:#x}+{size:#x}")
            entries[rid] = (offset, size)
    if len(entries) != 702 or 702 in entries:
        raise ValueError(f"expected resource IDs 0..701 populated, found {len(entries)} entries")
    eof_offset, eof_size = struct.unpack_from("<II", epica, 702 * 8)
    if eof_offset != len(epica) or eof_size != 0:
        raise ValueError("expected EPICA EOF marker at directory entry 702")
    return entries


def scan_companion(data: bytes, code_byte: int, resource_id: int,
                   expected_records: int | None = None) -> dict:
    if len(data) < 12:
        raise ValueError(f"resource {resource_id:#x} is too short")
    table = u32(data, 8) * 4
    if table < 12 or table + BLOCKS * 4 > len(data):
        raise ValueError(f"resource {resource_id:#x}: 64-entry table outside resource")
    offsets = [u32(data, table + i * 4) for i in range(BLOCKS)]
    if any(left >= right for left, right in zip(offsets, offsets[1:])):
        raise ValueError(f"resource {resource_id:#x}: block offsets are not strictly increasing")

    commands = []
    opcode_histogram = Counter()
    block_counts = []
    for block, word_offset in enumerate(offsets):
        header = table + word_offset * 4
        if header < table + BLOCKS * 4 or header + HEADER_SIZE > len(data):
            raise ValueError(f"resource {resource_id:#x} block {block}: invalid header {header:#x}")
        count = struct.unpack_from("<H", data, header)[0]
        record_start = header + HEADER_SIZE
        record_end = record_start + count * RECORD_SIZE
        next_header = table + offsets[block + 1] * 4 if block + 1 < BLOCKS else len(data)
        if record_end > next_header or record_end > len(data):
            raise ValueError(f"resource {resource_id:#x} block {block}: record area crosses boundary")
        block_counts.append(count)

        for row in range(count):
            record = record_start + row * RECORD_SIZE
            for slot, delta in enumerate(SLOT_DELTAS):
                command = record + delta
                opcode = data[command]
                opcode_histogram[opcode] += 1
                if opcode > MAX_OPCODE:
                    raise ValueError(
                        f"resource {resource_id:#x}, block {block}, row {row}, slot {slot}: "
                        f"opcode {opcode} exceeds 36-entry dispatch table"
                    )
                if opcode not in (1, 3, BLOCK_SELECT_OPCODE):
                    continue
                raw_operand = data[command + 1]
                operand = (
                    raw_operand if opcode == 1
                    else struct.unpack("b", bytes([raw_operand]))[0]
                )
                if opcode == 3 and not 0 <= operand < XA_SELECTOR_ROWS:
                    raise ValueError(
                        f"resource {resource_id:#x}, block {block}, row {row}, slot {slot}: "
                        f"signed XA selector {operand} outside 0..56"
                    )
                if opcode == BLOCK_SELECT_OPCODE and not 0 <= operand < BLOCK_TABLE_ENTRIES:
                    raise ValueError(
                        f"resource {resource_id:#x}, block {block}, row {row}, slot {slot}: "
                        f"signed block ID {operand} outside 0..63"
                    )
                commands.append({
                    "code_byte": code_byte,
                    "resource_id": resource_id,
                    "block": block,
                    "record_index": row,
                    "record_offset": record,
                    "slot": slot,
                    "command_offset": command,
                    "opcode": opcode,
                    "operand": operand,
                    "raw_operand": raw_operand,
                    "third_byte": data[command + 2],
                })

    record_count = sum(block_counts)
    if expected_records is not None and record_count != expected_records:
        raise ValueError(
            f"resource {resource_id:#x}: expected {expected_records} records, found {record_count}"
        )
    return {
        "code_byte": code_byte,
        "resource_id": resource_id,
        "size": len(data),
        "sha256": sha256(data),
        "table_offset": table,
        "block_counts": block_counts,
        "record_count": record_count,
        "opcode_histogram": dict(sorted(opcode_histogram.items())),
        "commands": commands,
    }


def scan_epica(path: Path) -> dict:
    epica = path.read_bytes()
    directory = parse_directory(epica)
    families = []
    for code_byte, first_id, expected in CODE_FAMILIES:
        companion_id = first_id + 1
        offset, size = directory[companion_id]
        family = scan_companion(
            epica[offset:offset + size], code_byte, companion_id, expected
        )
        family["first_resource_id"] = first_id
        family["first_resource_size"] = directory[first_id][1]
        families.append(family)
    return {
        "epica_size": len(epica),
        "epica_sha256": sha256(epica),
        "populated_resources": len(directory),
        "families": families,
    }


def summarize(result: dict) -> dict:
    op1_counts = Counter()
    op3_counts = Counter()
    op20_counts = Counter()
    op1_slots = Counter()
    op3_slots = Counter()
    op20_slots = Counter()
    op1_timer_bytes = Counter()
    opcode_counts = Counter()
    family_rows = []
    records_total = 0

    for family in result["families"]:
        records_total += family["record_count"]
        opcode_counts.update(family["opcode_histogram"])
        op1 = [c for c in family["commands"] if c["opcode"] == 1]
        op3 = [c for c in family["commands"] if c["opcode"] == 3]
        op20 = [c for c in family["commands"] if c["opcode"] == BLOCK_SELECT_OPCODE]
        for c in op1:
            op1_counts[c["operand"]] += 1
            op1_slots[c["slot"]] += 1
            op1_timer_bytes[c["third_byte"]] += 1
        for c in op3:
            op3_counts[c["operand"]] += 1
            op3_slots[c["slot"]] += 1
        for c in op20:
            op20_counts[c["operand"]] += 1
            op20_slots[c["slot"]] += 1
        family_rows.append({
            "code_byte": family["code_byte"],
            "resource_id": family["resource_id"],
            "first_resource_id": family["first_resource_id"],
            "records": family["record_count"],
            "opcode1": len(op1),
            "opcode3": len(op3),
            "opcode3_selectors": dict(sorted(Counter(c["operand"] for c in op3).items())),
            "opcode20_block_ids": dict(sorted(Counter(c["operand"] for c in op20).items())),
        })

    return {
        "families": len(family_rows),
        "records": records_total,
        "command_slots": records_total * 2,
        "opcode_counts": dict(sorted(opcode_counts.items())),
        "opcode1_count": sum(op1_counts.values()),
        "opcode1_slots": dict(sorted(op1_slots.items())),
        "opcode1_event_indices": dict(sorted(op1_counts.items())),
        "opcode1_timer_byte_counts": dict(sorted(op1_timer_bytes.items())),
        "opcode1_0x1c_count": op1_counts.get(0x1C, 0),
        "opcode3_count": sum(op3_counts.values()),
        "opcode3_slots": dict(sorted(op3_slots.items())),
        "opcode3_selector_counts": dict(sorted(op3_counts.items())),
        "opcode20_count": sum(op20_counts.values()),
        "opcode20_slots": dict(sorted(op20_slots.items())),
        "opcode20_block_ids": dict(sorted(op20_counts.items())),
        "family_rows": family_rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("epica", type=Path, help="original EPICA.BIN")
    ap.add_argument("--json", dest="json_path", type=Path, help="write JSON census")
    ap.add_argument("--csv", type=Path, help="write each opcode-1/opcode-3 tuple")
    args = ap.parse_args()

    result = scan_epica(args.epica)
    summary = summarize(result)
    print(f"EPICA: {result['epica_size']} bytes; SHA-256 {result['epica_sha256']}")
    print(
        f"Families={summary['families']}; records={summary['records']}; "
        f"command slots={summary['command_slots']}"
    )
    print(
        f"Opcode 1={summary['opcode1_count']} (slots {summary['opcode1_slots']}); "
        f"opcode 1 value 0x1C={summary['opcode1_0x1c_count']}"
    )
    print(
        f"Opcode 3={summary['opcode3_count']} (slots {summary['opcode3_slots']}); "
        f"selectors={summary['opcode3_selector_counts']}"
    )
    print(
        f"Opcode 20 block-select tuples={summary['opcode20_count']} "
        f"(slots {summary['opcode20_slots']}); block IDs={summary['opcode20_block_ids']}"
    )
    print("code  pair       records op1 op3 op20 opcode3 selectors")
    for row in summary["family_rows"]:
        selectors = ",".join(str(x) for x in row["opcode3_selectors"])
        print(
            f"{row['code_byte']:02X}    {row['first_resource_id']:03X}/{row['resource_id']:03X}  "
            f"{row['records']:4d}    {row['opcode1']:3d} {row['opcode3']:3d} "
            f"{sum(row['opcode20_block_ids'].values()):4d}  {selectors or '-'}"
        )

    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(
            json.dumps({"summary": summary, "result": result}, indent=2),
            encoding="utf-8",
        )
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        fields = [
            "code_byte", "resource_id", "block", "record_index", "record_offset",
            "slot", "command_offset", "opcode", "operand", "raw_operand", "third_byte",
        ]
        with args.csv.open("w", newline="", encoding="utf-8-sig") as out:
            writer = csv.DictWriter(out, fieldnames=fields)
            writer.writeheader()
            for family in result["families"]:
                writer.writerows(family["commands"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
