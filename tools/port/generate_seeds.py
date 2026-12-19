#!/usr/bin/env python3
"""Generate first-pass PSXRecomp function seeds from the verified boot EXE.

This is port bootstrap code, not a translation/import tool. It reads the local
original executable and writes only seeds/ghidra_funcs.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from pathlib import Path

EXPECTED_SHA256 = "c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a"
EXPECTED_LOAD = 0x80010000
EXPECTED_ENTRY = 0x80042D24
EXPECTED_TEXT_SIZE = 0x54000
HEADER_SIZE = 0x800


def parse_header(data: bytes) -> tuple[int, int, int, int]:
    if len(data) < HEADER_SIZE or data[:8] != b"PS-X EXE":
        raise ValueError("input is not a valid PS-X EXE")
    entry_pc = struct.unpack_from("<I", data, 0x10)[0]
    load_address = struct.unpack_from("<I", data, 0x18)[0]
    text_size = struct.unpack_from("<I", data, 0x1C)[0]
    stack_base = struct.unpack_from("<I", data, 0x30)[0]
    if text_size == 0 or len(data) < HEADER_SIZE + text_size:
        raise ValueError("PS-X EXE image is shorter than its declared text segment")
    if load_address & 3 or text_size & 3:
        raise ValueError("PS-X EXE load address and text size must be word-aligned")
    return entry_pc, load_address, text_size, stack_base


def scan_seed_addresses(data: bytes) -> tuple[list[int], int]:
    entry_pc, load_address, text_size, _stack_base = parse_header(data)
    image = data[HEADER_SIZE : HEADER_SIZE + text_size]
    end_address = load_address + len(image)
    seeds = {entry_pc}
    jal_targets: set[int] = set()
    for offset in range(0, len(image) - 3, 4):
        word = struct.unpack_from("<I", image, offset)[0]
        if (word >> 26) != 0x03:
            continue
        pc = load_address + offset
        target = (pc & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
        if load_address <= target < end_address and (target & 3) == 0:
            jal_targets.add(target)
    seeds.update(jal_targets)
    return sorted(seeds), len(jal_targets)


def generate(exe_path: Path, output_path: Path, *, verify_reference: bool = True) -> tuple[int, int]:
    data = exe_path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if verify_reference and digest != EXPECTED_SHA256:
        raise ValueError(
            "unexpected SLPS_014.65 SHA-256; refusing to write seeds for a different executable: "
            f"{digest}"
        )
    entry_pc, load_address, text_size, _stack_base = parse_header(data)
    if verify_reference and (load_address, entry_pc, text_size) != (
        EXPECTED_LOAD, EXPECTED_ENTRY, EXPECTED_TEXT_SIZE
    ):
        raise ValueError("PS-X EXE header differs from the verified Japanese reference")
    seeds, jal_count = scan_seed_addresses(data)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Auto-scanned JAL targets (+ entry) from original SLPS_014.65",
        f"# entry=0x{entry_pc:08X} load=0x{load_address:08X} text_size=0x{text_size:X}",
        f"# unique in-range JAL targets={jal_count}; total seeds={len(seeds)}",
        "# First-pass only — indirect/runtime-loaded entry points remain to be discovered.",
        "",
        *(f"0x{address:08X}" for address in seeds),
        "",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return jal_count, len(seeds)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=Path("inputs/SLPS_014.65"))
    parser.add_argument("--output", type=Path, default=Path("seeds/ghidra_funcs.txt"))
    parser.add_argument("--allow-nonreference", action="store_true",
                        help="scan another PS-X EXE without the reference SHA/header gate")
    args = parser.parse_args()
    try:
        jal_count, total = generate(args.exe, args.output,
                                    verify_reference=not args.allow_nonreference)
    except (OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {total} unique seeds ({jal_count} in-range JAL targets + entry) to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
