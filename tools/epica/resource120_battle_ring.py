#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Guarded 72-packet expansion for the Resource120 battle-message renderer.

The target message is Resource120 scenario 0, text block 2, event record 0.
Its first child ring is allocated by Resource-1 overlay code. This patch changes
that first 70-entry allocator request to 72 and deliberately leaves the second
70-entry child ring unchanged.
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
from pathlib import Path
from typing import Any

RESOURCE_ID = 1  # Resource-1 overlay containing the Event120 allocator.
RESOURCE_COUNT = 702
MESSAGE_RESOURCE_ID = 120

FIRST_RING_CAPACITY_OFFSET = 0x26A30  # Resource-1 payload offset; 0x80092814 runtime.
FIRST_ALLOCATOR_CALL_OFFSET = 0x26A5C  # JAL 0x8001FE88.
SECOND_RING_CAPACITY_OFFSET = 0x26AD0  # Must remain the original 70.
SECOND_ALLOCATOR_CALL_OFFSET = 0x26AE4  # JAL 0x8001FE88.

ORIGINAL_RING_WORD = 0x24040046  # addiu a0,zero,70
TARGET_RING_WORD = 0x24040048  # addiu a0,zero,72
ALLOCATOR_CALL_WORD = 0x0C007FA2  # jal 0x8001FE88

ORIGINAL_FIRST_CAPACITY = 70
TARGET_FIRST_CAPACITY = 72
SECOND_CAPACITY = 70
GLYPH_SOURCE_CAPACITY = 160
DRAW_RECORD_CAPACITY = 288


def _resource_path(workdir: Path) -> Path:
    manifest_path = workdir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"EPICA manifest is missing: {manifest_path}")
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError(f"Unexpected EPICA manifest format in {manifest_path}")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) != RESOURCE_COUNT:
        count = len(entries) if isinstance(entries, list) else "invalid entries"
        raise ValueError(f"Expected {RESOURCE_COUNT} active resources, found {count}")
    matches = [row for row in entries if isinstance(row, dict) and row.get("id") == RESOURCE_ID]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one Resource {RESOURCE_ID} manifest entry, found {len(matches)}")
    relative = Path(str(matches[0].get("file", "")))
    if not str(relative) or relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe Resource {RESOURCE_ID} path in manifest: {relative}")
    root = workdir.resolve()
    resolved = (workdir / relative).resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError(f"Resource {RESOURCE_ID} path escapes the work directory: {relative}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Resource {RESOURCE_ID} payload is missing: {resolved}")
    return resolved


def _read_word(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError(f"Resource-1 word at +{offset:#x} is outside payload size {len(data):#x}")
    return struct.unpack_from("<I", data, offset)[0]


def inspect_resource1(data: bytes, *, require_patched: bool) -> dict[str, Any]:
    offsets = (
        FIRST_RING_CAPACITY_OFFSET,
        FIRST_ALLOCATOR_CALL_OFFSET,
        SECOND_RING_CAPACITY_OFFSET,
        SECOND_ALLOCATOR_CALL_OFFSET,
    )
    required_end = max(offset + 4 for offset in offsets)
    if len(data) < required_end:
        raise ValueError(f"Resource 1 is too short ({len(data):#x}); need {required_end:#x}")

    first_word = _read_word(data, FIRST_RING_CAPACITY_OFFSET)
    first_call = _read_word(data, FIRST_ALLOCATOR_CALL_OFFSET)
    second_word = _read_word(data, SECOND_RING_CAPACITY_OFFSET)
    second_call = _read_word(data, SECOND_ALLOCATOR_CALL_OFFSET)

    if first_word not in (ORIGINAL_RING_WORD, TARGET_RING_WORD):
        raise ValueError(
            f"Unexpected first Event120 ring instruction at +{FIRST_RING_CAPACITY_OFFSET:#x}: "
            f"{first_word:#010x}; expected 70 or 72"
        )
    if first_call != ALLOCATOR_CALL_WORD:
        raise ValueError(
            f"First allocator-call guard mismatch at +{FIRST_ALLOCATOR_CALL_OFFSET:#x}: "
            f"{first_call:#010x}; expected {ALLOCATOR_CALL_WORD:#010x}"
        )
    if second_word != ORIGINAL_RING_WORD:
        raise ValueError(
            f"Second Event120 ring must remain 70 at +{SECOND_RING_CAPACITY_OFFSET:#x}: "
            f"found {second_word:#010x}"
        )
    if second_call != ALLOCATOR_CALL_WORD:
        raise ValueError(
            f"Second allocator-call guard mismatch at +{SECOND_ALLOCATOR_CALL_OFFSET:#x}: "
            f"{second_call:#010x}; expected {ALLOCATOR_CALL_WORD:#010x}"
        )

    first_capacity = TARGET_FIRST_CAPACITY if first_word == TARGET_RING_WORD else ORIGINAL_FIRST_CAPACITY
    total_reserved = first_capacity + SECOND_CAPACITY
    if total_reserved > GLYPH_SOURCE_CAPACITY:
        raise ValueError(
            f"Event120 child ranges reserve {total_reserved} slots, exceeding the "
            f"{GLYPH_SOURCE_CAPACITY}-entry glyph source allocation"
        )
    if total_reserved > DRAW_RECORD_CAPACITY:
        raise ValueError(
            f"Event120 child ranges reserve {total_reserved} records, exceeding the "
            f"{DRAW_RECORD_CAPACITY}-record draw pool"
        )
    if require_patched and first_capacity != TARGET_FIRST_CAPACITY:
        raise ValueError("Resource120 battle ring patch absent: first child ring must be 72; second remains 70")

    return {
        "patched": first_capacity == TARGET_FIRST_CAPACITY,
        "first_capacity": first_capacity,
        "second_capacity": SECOND_CAPACITY,
        "total_reserved": total_reserved,
        "first_word": first_word,
        "second_word": second_word,
    }


def patch_workdir(workdir: Path) -> dict[str, Any]:
    path = _resource_path(workdir)
    original = path.read_bytes()
    state = inspect_resource1(original, require_patched=False)
    changed_offsets: list[str] = []
    if not state["patched"]:
        patched = bytearray(original)
        struct.pack_into("<I", patched, FIRST_RING_CAPACITY_OFFSET, TARGET_RING_WORD)
        changed_bytes = [i for i, (before, after) in enumerate(zip(original, patched)) if before != after]
        if changed_bytes != [FIRST_RING_CAPACITY_OFFSET]:
            raise RuntimeError(
                f"Unexpected Resource-1 patch footprint: {changed_bytes}; "
                f"expected only [{FIRST_RING_CAPACITY_OFFSET:#x}]"
            )
        temporary = path.with_name(path.name + ".resource120_battle_ring.tmp")
        try:
            temporary.write_bytes(patched)
            os.replace(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()
        inspect_resource1(path.read_bytes(), require_patched=True)
        changed_offsets = [f"{FIRST_RING_CAPACITY_OFFSET:#x}"]

    return {
        "status": "PASS",
        "changed": bool(changed_offsets),
        "patched_overlay_resource_id": RESOURCE_ID,
        "message_resource_id": MESSAGE_RESOURCE_ID,
        "message_case": "scenario 0 / text block 2 / event record 0",
        "first_ring_capacity": TARGET_FIRST_CAPACITY,
        "second_ring_capacity": SECOND_CAPACITY,
        "first_ring_range": [0, TARGET_FIRST_CAPACITY],
        "second_ring_range": [TARGET_FIRST_CAPACITY, TARGET_FIRST_CAPACITY + SECOND_CAPACITY],
        "total_reserved_slots": TARGET_FIRST_CAPACITY + SECOND_CAPACITY,
        "glyph_source_capacity": GLYPH_SOURCE_CAPACITY,
        "draw_record_capacity": DRAW_RECORD_CAPACITY,
        "allocator_record_bytes": 44,
        "changed_offsets": changed_offsets,
    }


def verify_workdir(workdir: Path) -> dict[str, Any]:
    path = _resource_path(workdir)
    state = inspect_resource1(path.read_bytes(), require_patched=True)
    return {
        "status": "PASS",
        "patched_overlay_resource_id": RESOURCE_ID,
        "message_resource_id": MESSAGE_RESOURCE_ID,
        "first_ring_capacity": state["first_capacity"],
        "second_ring_capacity": state["second_capacity"],
        "first_ring_range": [0, state["first_capacity"]],
        "second_ring_range": [state["first_capacity"], state["total_reserved"]],
        "total_reserved_slots": state["total_reserved"],
        "glyph_source_capacity": GLYPH_SOURCE_CAPACITY,
        "draw_record_capacity": DRAW_RECORD_CAPACITY,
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
