#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Guarded Event120 first-child packet-capacity patch for an unpacked EPICA tree.

Only Resource 1 + 0x26A30 changes: addiu a0, zero, 70 -> 160.
The allocator calls and the second 70-slot child allocation are strict guards.
Scroll cadence and the PS-X EXE are not modified.
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
from pathlib import Path
from typing import Any

RESOURCE_ID = 1
FIRST_CAPACITY_OFFSET = 0x26A30
FIRST_ALLOCATOR_CALL_OFFSET = 0x26A5C
SECOND_CAPACITY_OFFSET = 0x26AD0
SECOND_ALLOCATOR_CALL_OFFSET = 0x26AE4

OLD_CAPACITY_WORD = 0x24040046
NEW_CAPACITY_WORD = 0x240400A0
ALLOCATOR_CALL_WORD = 0x0C007FA2
EXPECTED_RESOURCE_COUNT = 702


def _resource1_path(workdir: Path) -> Path:
    manifest_path = workdir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"EPICA manifest is missing: {manifest_path}")
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError(f"Unexpected EPICA manifest format in {manifest_path}")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) != EXPECTED_RESOURCE_COUNT:
        count = len(entries) if isinstance(entries, list) else "invalid entries"
        raise ValueError(f"Expected {EXPECTED_RESOURCE_COUNT} active resources, found {count}")
    matches = [
        row for row in entries
        if isinstance(row, dict) and row.get("id") == RESOURCE_ID
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one Resource {RESOURCE_ID} manifest entry, found {len(matches)}")
    relative = Path(str(matches[0].get("file", "")))
    if not str(relative) or relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe Resource {RESOURCE_ID} path in manifest: {relative}")
    path = workdir / relative
    if not path.is_file():
        raise FileNotFoundError(f"Resource {RESOURCE_ID} payload is missing: {path}")
    return path


def _read_word(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError(f"Resource 1 word at +{offset:#x} is outside payload size {len(data):#x}")
    return struct.unpack_from("<I", data, offset)[0]


def inspect_resource1(data: bytes, *, require_patched: bool) -> dict[str, int]:
    required_end = max(
        FIRST_CAPACITY_OFFSET + 4,
        FIRST_ALLOCATOR_CALL_OFFSET + 4,
        SECOND_CAPACITY_OFFSET + 4,
        SECOND_ALLOCATOR_CALL_OFFSET + 4,
    )
    if len(data) < required_end:
        raise ValueError(f"Resource 1 is too short ({len(data):#x}); need {required_end:#x}")

    first = _read_word(data, FIRST_CAPACITY_OFFSET)
    first_call = _read_word(data, FIRST_ALLOCATOR_CALL_OFFSET)
    second = _read_word(data, SECOND_CAPACITY_OFFSET)
    second_call = _read_word(data, SECOND_ALLOCATOR_CALL_OFFSET)

    if first_call != ALLOCATOR_CALL_WORD:
        raise ValueError(
            f"First allocator call mismatch at +{FIRST_ALLOCATOR_CALL_OFFSET:#x}: "
            f"{first_call:#010x}"
        )
    if second_call != ALLOCATOR_CALL_WORD:
        raise ValueError(
            f"Second allocator call mismatch at +{SECOND_ALLOCATOR_CALL_OFFSET:#x}: "
            f"{second_call:#010x}"
        )
    if second != OLD_CAPACITY_WORD:
        raise ValueError(
            f"Second child capacity at +{SECOND_CAPACITY_OFFSET:#x} changed: "
            f"{second:#010x}; expected 70-slot word {OLD_CAPACITY_WORD:#010x}"
        )
    if require_patched:
        if first != NEW_CAPACITY_WORD:
            raise ValueError(f"First child capacity is {first:#010x}, expected {NEW_CAPACITY_WORD:#010x}")
    elif first not in (OLD_CAPACITY_WORD, NEW_CAPACITY_WORD):
        raise ValueError(
            f"First child capacity at +{FIRST_CAPACITY_OFFSET:#x} is unknown: {first:#010x}"
        )
    return {
        "first": first,
        "first_call": first_call,
        "second": second,
        "second_call": second_call,
    }


def patch_workdir(workdir: Path) -> dict[str, int | str | bool]:
    path = _resource1_path(workdir)
    original = path.read_bytes()
    state = inspect_resource1(original, require_patched=False)
    if state["first"] == NEW_CAPACITY_WORD:
        changed = False
    else:
        patched = bytearray(original)
        struct.pack_into("<I", patched, FIRST_CAPACITY_OFFSET, NEW_CAPACITY_WORD)
        changed_offsets = [
            i for i, (before, after) in enumerate(zip(original, patched)) if before != after
        ]
        if changed_offsets != [FIRST_CAPACITY_OFFSET]:
            raise RuntimeError(f"Unexpected Resource 1 patch footprint: {changed_offsets}")
        temporary = path.with_name(path.name + ".event120.tmp")
        try:
            temporary.write_bytes(patched)
            os.replace(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()
        inspect_resource1(path.read_bytes(), require_patched=True)
        changed = True
    return {
        "status": "PASS",
        "changed": changed,
        "resource_id": RESOURCE_ID,
        "resource_relative_offset": f"{FIRST_CAPACITY_OFFSET:#x}",
        "old_instruction": f"{OLD_CAPACITY_WORD:#010x}",
        "new_instruction": f"{NEW_CAPACITY_WORD:#010x}",
        "first_capacity": 160,
        "second_capacity": 70,
        "scroll_cadence": "unchanged: 8 steps x 2 px",
    }


def verify_workdir(workdir: Path) -> dict[str, int | str]:
    path = _resource1_path(workdir)
    state = inspect_resource1(path.read_bytes(), require_patched=True)
    return {
        "status": "PASS",
        "resource_id": RESOURCE_ID,
        "first_capacity": 160,
        "second_capacity": 70,
        "first_capacity_offset": f"{FIRST_CAPACITY_OFFSET:#x}",
        "second_capacity_offset": f"{SECOND_CAPACITY_OFFSET:#x}",
        "first_allocator_call": f"{state['first_call']:#010x}",
        "second_allocator_call": f"{state['second_call']:#010x}",
        "scroll_cadence": "unchanged: 8 steps x 2 px",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("patch", "verify"):
        item = sub.add_parser(command)
        item.add_argument("--workdir", required=True)
        item.set_defaults(func=patch_workdir if command == "patch" else verify_workdir)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = args.func(Path(args.workdir))
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
