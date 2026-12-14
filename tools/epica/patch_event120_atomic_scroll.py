#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Patch Event120 dialogue scrolling from 8 x 2 px to 1 x 16 px.

The constants live in raw EPICA resource ID 1 (Resource-1), not in the PS-X EXE.
This tool patches only the two immediate-value bytes and preserves every other
byte in the EPICA container. It accepts both the original and already-patched
values so rerunning it is safe.

Usage:
    python patch_event120_atomic_scroll.py EPICA_RU.BIN -o EPICA_RU_ATOMIC_SCROLL.BIN
"""
from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from pathlib import Path

DIRECTORY_SIZE = 0x1800
DIRECTORY_ENTRY_SIZE = 8
RESOURCE_ID = 1

# Resource-1 runtime VAs and byte positions within the raw resource payload.
SCROLL_STEP_VA = 0x80092828
SCROLL_COUNT_VA = 0x80092838
SCROLL_STEP_RESOURCE_OFFSET = 0x26A70
SCROLL_COUNT_RESOURCE_OFFSET = 0x26A80

# addiu s2,zero,2  -> addiu s2,zero,16
SCROLL_STEP_OLD = struct.pack("<I", 0x24120002)
SCROLL_STEP_NEW = struct.pack("<I", 0x24120010)
# addiu s5,zero,8  -> addiu s5,zero,1
SCROLL_COUNT_OLD = struct.pack("<I", 0x24150008)
SCROLL_COUNT_NEW = struct.pack("<I", 0x24150001)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resource_range(container: bytes, resource_id: int) -> tuple[int, int]:
    if len(container) < DIRECTORY_SIZE:
        raise ValueError(f"EPICA is too small for its 0x{DIRECTORY_SIZE:X}-byte directory")
    record_offset = resource_id * DIRECTORY_ENTRY_SIZE
    if record_offset + DIRECTORY_ENTRY_SIZE > DIRECTORY_SIZE:
        raise ValueError(f"resource ID {resource_id} is outside the directory")

    offset, size = struct.unpack_from("<II", container, record_offset)
    if size == 0:
        raise ValueError(f"resource ID {resource_id} is empty")
    if offset < DIRECTORY_SIZE:
        raise ValueError(f"resource ID {resource_id} overlaps the EPICA directory")
    if offset + size > len(container):
        raise ValueError(f"resource ID {resource_id} extends beyond the EPICA file")
    return offset, size


def replace_expected(data: bytearray, absolute_offset: int, old: bytes, new: bytes, label: str) -> bool:
    current = bytes(data[absolute_offset:absolute_offset + len(old)])
    if current == new:
        return False
    if current != old:
        raise ValueError(
            f"{label} does not match the researched Resource-1 instruction: "
            f"found {current.hex(' ')}, expected {old.hex(' ')} or {new.hex(' ')}"
        )
    data[absolute_offset:absolute_offset + len(new)] = new
    return True


def patch_container(source: bytes) -> tuple[bytes, dict[str, object]]:
    resource_offset, resource_size = resource_range(source, RESOURCE_ID)

    required_end = max(
        SCROLL_STEP_RESOURCE_OFFSET + len(SCROLL_STEP_OLD),
        SCROLL_COUNT_RESOURCE_OFFSET + len(SCROLL_COUNT_OLD),
    )
    if resource_size < required_end:
        raise ValueError(
            f"Resource-1 is too short ({resource_size:#x}); needs at least {required_end:#x} bytes"
        )

    out = bytearray(source)
    step_abs = resource_offset + SCROLL_STEP_RESOURCE_OFFSET
    count_abs = resource_offset + SCROLL_COUNT_RESOURCE_OFFSET

    step_changed = replace_expected(
        out, step_abs, SCROLL_STEP_OLD, SCROLL_STEP_NEW, "scroll step at Resource-1+0x26A70"
    )
    count_changed = replace_expected(
        out, count_abs, SCROLL_COUNT_OLD, SCROLL_COUNT_NEW, "scroll count at Resource-1+0x26A80"
    )

    result = bytes(out)
    changed_positions = [i for i, (a, b) in enumerate(zip(source, result)) if a != b]
    allowed_positions = {step_abs, count_abs}
    if not set(changed_positions).issubset(allowed_positions):
        raise RuntimeError("internal safety check failed: bytes outside the two patch sites changed")

    report = {
        "resource_id": RESOURCE_ID,
        "resource_file_offset": resource_offset,
        "resource_stored_size": resource_size,
        "scroll_step_va": SCROLL_STEP_VA,
        "scroll_step_epica_offset": step_abs,
        "scroll_step_old": SCROLL_STEP_OLD.hex(),
        "scroll_step_new": SCROLL_STEP_NEW.hex(),
        "scroll_count_va": SCROLL_COUNT_VA,
        "scroll_count_epica_offset": count_abs,
        "scroll_count_old": SCROLL_COUNT_OLD.hex(),
        "scroll_count_new": SCROLL_COUNT_NEW.hex(),
        "step_changed": step_changed,
        "count_changed": count_changed,
        "changed_byte_offsets": changed_positions,
        "changed_byte_count": len(changed_positions),
        "input_sha256": sha256(source),
        "output_sha256": sha256(result),
    }
    return result, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Make Event120 text scrolling one discrete 16-pixel line step."
    )
    parser.add_argument("input", type=Path, help="input EPICA.BIN (normally your completed Russian build)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="new output EPICA.BIN path")
    parser.add_argument("--force", action="store_true", help="overwrite the output file if it exists")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        parser.error(f"input file not found: {args.input}")
    if args.output.exists() and not args.force:
        parser.error(f"output already exists: {args.output} (use --force to overwrite)")
    if args.input.resolve() == args.output.resolve():
        parser.error("input and output must be different files; the source is never modified in place")

    source = args.input.read_bytes()
    try:
        patched, report = patch_container(source)
    except (ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_name(args.output.name + ".tmp")
    temp.write_bytes(patched)
    temp.replace(args.output)

    print("Event120 atomic line scroll patch: PASS")
    print(f"Resource-1 file offset: 0x{report['resource_file_offset']:X}")
    print(f"Step: {report['scroll_step_old']} -> {report['scroll_step_new']} at EPICA 0x{report['scroll_step_epica_offset']:X}")
    print(f"Count: {report['scroll_count_old']} -> {report['scroll_count_new']} at EPICA 0x{report['scroll_count_epica_offset']:X}")
    print(f"Changed bytes: {report['changed_byte_count']} (only the two immediate bytes)")
    print(f"Input SHA-256:  {report['input_sha256']}")
    print(f"Output SHA-256: {report['output_sha256']}")
    print(f"Output: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
