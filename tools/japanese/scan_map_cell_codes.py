#!/usr/bin/env python3
"""Validate map-cell records and D+0x3A lookup values for all 56 boot rows.

The boot loader selects a row in the 56-entry descriptor table at VA 0x80057DAC,
loads the row's first-halfword EPICA resource, and copies a subrange to main-state
+0x4698. That copied subrange begins with (width,height) followed by 10-byte
cell records. The first byte of each cell record indexes the row-specific
12-byte lookup selected by the pointer table at VA 0x80059658; the result is
written to the boot-created resource-1 descriptor field D+0x3A.

Inputs are the original PS-X EXE and EPICA.BIN. This tool validates every range
and reports both the actual cell-code domain and the resulting D+0x3A values.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

EXE_LOAD_ADDRESS = 0x80010000
EXE_HEADER_SIZE = 0x800
DESCRIPTOR_TABLE_VA = 0x80057DAC
DESCRIPTOR_ROW_COUNT = 56
DESCRIPTOR_ROW_SIZE = 0x1C
CELL_LOOKUP_POINTERS_VA = 0x80059658
CELL_LOOKUP_COUNT = 12
CELL_RECORD_SIZE = 10
EMPTY_CELL = 0xFF


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def u16(data: bytes, pos: int) -> int:
    if pos < 0 or pos + 2 > len(data):
        raise ValueError(f"u16 at {pos:#x} outside buffer size {len(data):#x}")
    return struct.unpack_from("<H", data, pos)[0]


def u32(data: bytes, pos: int) -> int:
    if pos < 0 or pos + 4 > len(data):
        raise ValueError(f"u32 at {pos:#x} outside buffer size {len(data):#x}")
    return struct.unpack_from("<I", data, pos)[0]


def va_to_file_offset(va: int, length: int, exe_size: int) -> int:
    if va < EXE_LOAD_ADDRESS:
        raise ValueError(f"VA {va:#x} precedes EXE load address")
    off = EXE_HEADER_SIZE + va - EXE_LOAD_ADDRESS
    if off < EXE_HEADER_SIZE or off + length > exe_size:
        raise ValueError(f"VA range {va:#x}+{length:#x} outside PS-X EXE")
    return off


def lzss_decode_full(src: bytes) -> tuple[bytes, int]:
    """Decode the game's 1 KiB LZSS stream with per-byte ring wrapping."""
    window = bytearray(0x400)
    write_pos = 0x3BE
    ip = 0
    out = bytearray()
    flags = 0
    bits_left = 0

    while ip < len(src):
        if bits_left == 0:
            flags = src[ip]
            ip += 1
            bits_left = 8
        is_reference = flags & 1
        flags >>= 1
        bits_left -= 1
        if not is_reference:
            if ip >= len(src):
                raise EOFError(f"truncated LZSS literal at {ip:#x}")
            value = src[ip]
            ip += 1
            out.append(value)
            window[write_pos] = value
            write_pos = (write_pos + 1) & 0x3FF
        else:
            if ip + 2 > len(src):
                raise EOFError(f"truncated LZSS reference at {ip:#x}")
            lo, hi_len = src[ip], src[ip + 1]
            ip += 2
            read_pos = lo | ((hi_len & 0xC0) << 2)
            length = (hi_len & 0x3F) + 3
            for _ in range(length):
                value = window[read_pos]
                read_pos = (read_pos + 1) & 0x3FF
                out.append(value)
                window[write_pos] = value
                write_pos = (write_pos + 1) & 0x3FF
    return bytes(out), ip


def parse_cell_payload(data: bytes) -> dict:
    """Parse the copied map subrange: 4-byte grid header + 10-byte cells."""
    if len(data) < 4:
        raise ValueError("map-cell copied subrange is shorter than its 4-byte grid header")
    width, height = struct.unpack_from("<HH", data, 0)
    if width == 0 or height == 0:
        raise ValueError(f"invalid zero map dimension {width}x{height}")
    count = width * height
    expected = 4 + count * CELL_RECORD_SIZE
    if len(data) != expected:
        raise ValueError(
            f"map-cell size mismatch: {len(data):#x} != 4 + "
            f"{width}*{height}*{CELL_RECORD_SIZE} ({expected:#x})"
        )
    codes = [data[4 + i * CELL_RECORD_SIZE] for i in range(count)]
    invalid = sorted({x for x in codes if x != EMPTY_CELL and x >= CELL_LOOKUP_COUNT})
    if invalid:
        raise ValueError(f"cell-code values do not fit 12-entry lookup: {invalid}")
    return {"width": width, "height": height, "codes": codes}


def parse_epica_directory(epica: bytes) -> dict[int, tuple[int, int]]:
    if len(epica) < 0x1800:
        raise ValueError("EPICA.BIN is shorter than the 0x1800-byte directory")
    result = {}
    for rid in range(768):
        off, size = struct.unpack_from("<II", epica, rid * 8)
        if not size:
            continue
        if off < 0x1800 or off + size > len(epica):
            raise ValueError(f"invalid EPICA directory entry {rid}: {off:#x}+{size:#x}")
        result[rid] = (off, size)
    eof_off, eof_size = struct.unpack_from("<II", epica, 702 * 8)
    if eof_off != len(epica) or eof_size != 0:
        raise ValueError("EPICA directory EOF marker (entry 702) is invalid")
    return result


def read_lookup_tables(exe: bytes) -> list[bytes]:
    pointer_off = va_to_file_offset(
        CELL_LOOKUP_POINTERS_VA, DESCRIPTOR_ROW_COUNT * 4, len(exe)
    )
    arrays = []
    for row in range(DESCRIPTOR_ROW_COUNT):
        ptr = u32(exe, pointer_off + row * 4)
        arr_off = va_to_file_offset(ptr, CELL_LOOKUP_COUNT, len(exe))
        arr = exe[arr_off:arr_off + CELL_LOOKUP_COUNT]
        if any(v > 3 for v in arr):
            raise ValueError(
                f"row {row}: D+0x3A lookup returns out-of-domain values {sorted(set(arr))}"
            )
        arrays.append(arr)
    return arrays


def scan(exe_path: Path, epica_path: Path) -> dict:
    exe = exe_path.read_bytes()
    epica = epica_path.read_bytes()
    directory = parse_epica_directory(epica)
    row_table_off = va_to_file_offset(
        DESCRIPTOR_TABLE_VA, DESCRIPTOR_ROW_COUNT * DESCRIPTOR_ROW_SIZE, len(exe)
    )
    lookups = read_lookup_tables(exe)

    expanded_by_resource: dict[int, bytes] = {}
    rows = []
    total_codes = Counter()
    total_states = Counter()
    total_cells = 0
    total_nonempty = 0

    for row in range(DESCRIPTOR_ROW_COUNT):
        descriptor_off = row_table_off + row * DESCRIPTOR_ROW_SIZE
        descriptor_first_dword = u32(exe, descriptor_off)
        resource_id = descriptor_first_dword & 0xFFFF
        if resource_id not in directory:
            raise ValueError(f"descriptor row {row}: missing map resource {resource_id:#x}")

        if resource_id not in expanded_by_resource:
            raw_off, raw_size = directory[resource_id]
            raw = epica[raw_off:raw_off + raw_size]
            expanded, consumed = lzss_decode_full(raw)
            if consumed != raw_size:
                raise ValueError(
                    f"resource {resource_id:#x}: LZSS consumed {consumed}/{raw_size}"
                )
            if u32(expanded, 0) != 6:
                raise ValueError(
                    f"resource {resource_id:#x}: expected map resource type 6, "
                    f"got {u32(expanded, 0):#x}"
                )
            expanded_by_resource[resource_id] = expanded

        expanded = expanded_by_resource[resource_id]
        source_offset = u32(expanded, 8) * 4
        copied_size = u32(expanded, 12) * 4
        if source_offset + copied_size != len(expanded):
            raise ValueError(
                f"resource {resource_id:#x}: map subrange {source_offset:#x}+{copied_size:#x} "
                f"does not end at decoded EOF {len(expanded):#x}"
            )
        map_blob = expanded[source_offset:source_offset + copied_size]
        parsed = parse_cell_payload(map_blob)

        codes = parsed["codes"]
        code_counts = Counter(codes)
        lookup = lookups[row]
        state_counts = Counter(lookup[code] for code in codes if code != EMPTY_CELL)
        total_codes.update(code_counts)
        total_states.update(state_counts)
        total_cells += len(codes)
        total_nonempty += len(codes) - code_counts.get(EMPTY_CELL, 0)

        rows.append({
            "descriptor_row": row,
            "resource_id": resource_id,
            "decoded_size": len(expanded),
            "decoded_sha256": sha256(expanded),
            "grid_width": parsed["width"],
            "grid_height": parsed["height"],
            "cell_count": len(codes),
            "map_source_offset": source_offset,
            "map_copy_size": copied_size,
            "cell_code_counts": dict(sorted(code_counts.items())),
            "d_plus_0x3a_lookup": list(lookup),
            "d_plus_0x3a_counts": dict(sorted(state_counts.items())),
        })

    return {
        "exe_size": len(exe),
        "exe_sha256": sha256(exe),
        "epica_size": len(epica),
        "epica_sha256": sha256(epica),
        "descriptor_rows": DESCRIPTOR_ROW_COUNT,
        "unique_map_resources": len(expanded_by_resource),
        "expanded_total": sum(len(v) for v in expanded_by_resource.values()),
        "total_cells_across_rows": total_cells,
        "total_nonempty_cells": total_nonempty,
        "cell_code_counts": dict(sorted(total_codes.items())),
        "cell_code_domain": sorted(total_codes),
        "d_plus_0x3a_counts": dict(sorted(total_states.items())),
        "d_plus_0x3a_domain": sorted(total_states),
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("exe", type=Path, help="original SLPS_014.65 PS-X EXE")
    ap.add_argument("epica", type=Path, help="original EPICA.BIN")
    ap.add_argument("--json", dest="json_path", type=Path)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()

    result = scan(args.exe, args.epica)
    print(f"EXE SHA-256:   {result['exe_sha256']}")
    print(f"EPICA SHA-256: {result['epica_sha256']}")
    print(
        f"Rows={result['descriptor_rows']}; unique map resources={result['unique_map_resources']}; "
        f"cells={result['total_cells_across_rows']}; nonempty={result['total_nonempty_cells']}"
    )
    print(f"Cell-code histogram (0xFF = empty): {result['cell_code_counts']}")
    print(f"Cell-code domain: {[hex(x) for x in result['cell_code_domain']]}")
    print(f"D+0x3A output histogram (nonempty cells): {result['d_plus_0x3a_counts']}")
    print(f"D+0x3A output domain: {result['d_plus_0x3a_domain']}")
    print("row resource grid cells state-histogram")
    for row in result["rows"]:
        print(
            f"{row['descriptor_row']:02X} {row['resource_id']:03X} "
            f"{row['grid_width']}x{row['grid_height']} {row['cell_count']:4d} "
            f"{row['d_plus_0x3a_counts']}"
        )

    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        fields = [
            "descriptor_row", "resource_id", "decoded_size", "decoded_sha256",
            "grid_width", "grid_height", "cell_count", "map_source_offset",
            "map_copy_size", "cell_code_counts", "d_plus_0x3a_lookup", "d_plus_0x3a_counts",
        ]
        with args.csv.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for row in result["rows"]:
                flattened = dict(row)
                flattened["cell_code_counts"] = json.dumps(
                    flattened["cell_code_counts"], sort_keys=True
                )
                flattened["d_plus_0x3a_lookup"] = " ".join(
                    f"{v:02X}" for v in flattened["d_plus_0x3a_lookup"]
                )
                flattened["d_plus_0x3a_counts"] = json.dumps(
                    flattened["d_plus_0x3a_counts"], sort_keys=True
                )
                writer.writerow(flattened)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
