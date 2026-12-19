#!/usr/bin/env python3
"""Generate first-pass PSXRecomp seeds from the verified boot EXE + SYSTEM.CNF.

This is native-port bootstrap code, not a translation/import tool. It reads
local original inputs and writes only seeds/ghidra_funcs.txt.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import struct
import sys
from pathlib import Path

EXPECTED_SHA256 = "c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a"
EXPECTED_BOOT_EXE = "SLPS_014.65"
EXPECTED_SYSTEM_STACK = 0x801FFF00
EXPECTED_LOAD = 0x80010000
EXPECTED_ENTRY = 0x80042D24
EXPECTED_TEXT_SIZE = 0x54000
HEADER_SIZE = 0x800


def parse_header(data: bytes) -> tuple[int, int, int, int, int]:
    """Return PC, load, size, EXE s_addr, and EXE s_size."""
    if len(data) < HEADER_SIZE or data[:8] != b"PS-X EXE":
        raise ValueError("input is not a valid PS-X EXE")
    entry_pc = struct.unpack_from("<I", data, 0x10)[0]
    load_address = struct.unpack_from("<I", data, 0x18)[0]
    text_size = struct.unpack_from("<I", data, 0x1C)[0]
    stack_base = struct.unpack_from("<I", data, 0x30)[0]  # s_addr
    stack_offset = struct.unpack_from("<I", data, 0x34)[0]  # s_size
    if text_size == 0 or len(data) < HEADER_SIZE + text_size:
        raise ValueError("PS-X EXE image is shorter than its declared text segment")
    if load_address & 3 or text_size & 3:
        raise ValueError("PS-X EXE load address and text size must be word-aligned")
    return entry_pc, load_address, text_size, stack_base, stack_offset


def parse_system_cnf(data: bytes) -> tuple[str, int]:
    """Return BOOT executable basename and SYSTEM.CNF STACK value.

    PSX SYSTEM.CNF keywords are ASCII and the first repeated key wins.
    """
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("SYSTEM.CNF is not ASCII") from exc

    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        match = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", raw_line)
        if not match:
            continue
        key, value = match.group(1).upper(), match.group(2)
        values.setdefault(key, value)

    boot = values.get("BOOT")
    stack = values.get("STACK")
    if not boot:
        raise ValueError("SYSTEM.CNF has no BOOT entry")
    if not stack:
        raise ValueError("SYSTEM.CNF has no STACK entry")

    boot_path = boot.split(";", 1)[0].strip().replace("/", "\\")
    boot_name = boot_path.rsplit("\\", 1)[-1].rsplit(":", 1)[-1]
    try:
        stack_value = int(stack.strip(), 16)
    except ValueError as exc:
        raise ValueError(f"invalid SYSTEM.CNF STACK value: {stack!r}") from exc
    return boot_name.upper(), stack_value


def verify_reference_system_cnf(data: bytes) -> tuple[str, int]:
    boot_name, stack_value = parse_system_cnf(data)
    if boot_name != EXPECTED_BOOT_EXE:
        raise ValueError(
            f"SYSTEM.CNF BOOT points to {boot_name}, expected {EXPECTED_BOOT_EXE}"
        )
    if stack_value != EXPECTED_SYSTEM_STACK:
        raise ValueError(
            f"SYSTEM.CNF STACK is 0x{stack_value:08X}, "
            f"expected 0x{EXPECTED_SYSTEM_STACK:08X}"
        )
    return boot_name, stack_value


def scan_seed_addresses(data: bytes) -> tuple[list[int], int]:
    entry_pc, load_address, text_size, _exe_stack_base, _exe_stack_offset = parse_header(data)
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


def generate(
    exe_path: Path,
    output_path: Path,
    *,
    cnf_path: Path | None = None,
    verify_reference: bool = True,
) -> tuple[int, int]:
    data = exe_path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if verify_reference and digest != EXPECTED_SHA256:
        raise ValueError(
            "unexpected SLPS_014.65 SHA-256; refusing to write seeds for a different executable: "
            f"{digest}"
        )
    entry_pc, load_address, text_size, exe_stack_base, exe_stack_offset = parse_header(data)
    if verify_reference and (load_address, entry_pc, text_size) != (
        EXPECTED_LOAD, EXPECTED_ENTRY, EXPECTED_TEXT_SIZE
    ):
        raise ValueError("PS-X EXE header differs from the verified Japanese reference")

    cnf_info: tuple[str, int] | None = None
    if cnf_path is not None:
        cnf_data = cnf_path.read_bytes()
        cnf_info = (
            verify_reference_system_cnf(cnf_data)
            if verify_reference else parse_system_cnf(cnf_data)
        )
    elif verify_reference:
        raise ValueError("SYSTEM.CNF is required for the verified BOOT executable")

    seeds, jal_count = scan_seed_addresses(data)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Auto-scanned JAL targets (+ entry) from original SLPS_014.65",
        f"# entry=0x{entry_pc:08X} load=0x{load_address:08X} text_size=0x{text_size:X}",
        f"# EXE s_addr=0x{exe_stack_base:08X} s_size=0x{exe_stack_offset:08X}",
    ]
    if cnf_info:
        lines.append(
            f"# SYSTEM.CNF BOOT={cnf_info[0]} STACK=0x{cnf_info[1]:08X}"
        )
    lines += [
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
    parser.add_argument("--cnf", type=Path, default=Path("inputs/SYSTEM.CNF"))
    parser.add_argument("--output", type=Path, default=Path("seeds/ghidra_funcs.txt"))
    parser.add_argument(
        "--allow-nonreference",
        action="store_true",
        help="scan another PS-X EXE/SYSTEM.CNF pair without the reference identity gate",
    )
    args = parser.parse_args()
    try:
        jal_count, total = generate(
            args.exe, args.output, cnf_path=args.cnf,
            verify_reference=not args.allow_nonreference,
        )
        boot, stack = parse_system_cnf(args.cnf.read_bytes())
    except (OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(
        f"Wrote {total} unique seeds ({jal_count} in-range JAL targets + entry) "
        f"to {args.output}; BOOT={boot}, initial boot SP=0x{stack:08X}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
