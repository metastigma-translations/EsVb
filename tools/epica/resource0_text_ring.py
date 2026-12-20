#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Guarded Resource0 text glyph-ring expansion for an unpacked EPICA tree.

The three Resource0 EA80/EA98 descriptor constructors reserve two adjacent
54-packet rings. This patch raises both rings in all three constructors to 64
and grows the third constructor's 44-byte draw-record backing array from 109
to 128 entries. No EXE, text, font, or Resource120 data is modified.
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
from pathlib import Path
from typing import Any

RESOURCE_ID = 0
RESOURCE_COUNT = 702
RESOURCE0_BASE_VA = 0x8006BDB8

# Resource0 VAs converted to offsets relative to the Resource0 image.
RING_CAPACITY_OFFSETS = (
    0x14AA4,  # VA 0x8008085C, EA80 ring (initializer path 1)
    0x14B64,  # VA 0x8008091C, EA98 ring (initializer path 1)
    0x1A4AC,  # VA 0x80086264, EA80 ring (initializer path 2)
    0x1A56C,  # VA 0x80086324, EA98 ring (initializer path 2)
    0x20BA8,  # VA 0x8008C960, first EA80 ring (initializer path 3)
    0x20C80,  # VA 0x8008CA38, second EA80 ring (loop delay slot)
)
BACKING_COUNT_OFFSET = 0x20B58  # VA 0x8008C910: argument 108 -> desc+8 = 109

OLD_RING_WORD = 0x24040036       # addiu a0,zero,54
NEW_RING_WORD = 0x24040040       # addiu a0,zero,64
OLD_BACKING_WORD = 0x2402006C    # addiu v0,zero,108; allocator stores +1 = 109
NEW_BACKING_WORD = 0x2402007F    # addiu v0,zero,127; allocator stores +1 = 128

# JAL guards: all ring-capacity sites must still belong to the known
# 0x8001FE88 allocator call paths; third parent capacity is passed to 0x80081EBC.
CALL_GUARDS = {
    0x14AC8: 0x0C007FA2,  # VA 0x80080880 -> 0x8001FE88
    0x14B78: 0x0C007FA2,  # VA 0x80080930 -> 0x8001FE88
    0x1A4D0: 0x0C007FA2,  # VA 0x80086288 -> 0x8001FE88
    0x1A580: 0x0C007FA2,  # VA 0x80086338 -> 0x8001FE88
    0x20BC8: 0x0C007FA2,  # VA 0x8008C980 -> 0x8001FE88
    0x20B5C: 0x0C0207AF,  # VA 0x8008C914 -> 0x80081EBC
}


def _resource0_path(workdir: Path) -> Path:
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
    path = workdir / relative
    # Prevent an existing symlink under the workdir from redirecting writes.
    root = workdir.resolve()
    resolved = path.resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError(f"Resource {RESOURCE_ID} path escapes the work directory: {relative}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Resource {RESOURCE_ID} payload is missing: {resolved}")
    return resolved


def _read_word(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError(f"Resource 0 word at +{offset:#x} is outside payload size {len(data):#x}")
    return struct.unpack_from("<I", data, offset)[0]


def inspect_resource0(data: bytes, *, require_patched: bool) -> dict[str, Any]:
    required_end = max((*[x + 4 for x in RING_CAPACITY_OFFSETS], BACKING_COUNT_OFFSET + 4,
                        *[x + 4 for x in CALL_GUARDS]))
    if len(data) < required_end:
        raise ValueError(f"Resource 0 is too short ({len(data):#x}); need {required_end:#x}")

    for offset, expected in CALL_GUARDS.items():
        actual = _read_word(data, offset)
        if actual != expected:
            raise ValueError(
                f"Resource 0 call guard mismatch at +{offset:#x}: "
                f"{actual:#010x}; expected {expected:#010x}"
            )

    ring_words = [_read_word(data, offset) for offset in RING_CAPACITY_OFFSETS]
    backing_word = _read_word(data, BACKING_COUNT_OFFSET)
    old_state = all(word == OLD_RING_WORD for word in ring_words) and backing_word == OLD_BACKING_WORD
    new_state = all(word == NEW_RING_WORD for word in ring_words) and backing_word == NEW_BACKING_WORD
    if require_patched:
        if not new_state:
            raise ValueError("Resource 0 text-ring patch is absent or inconsistent; expected six 64-slot sites and 128 backing entries")
    elif not (old_state or new_state):
        raise ValueError(
            "Resource 0 text-ring sites are mixed or unknown; refusing a partial/ambiguous patch. "
            f"Ring words={[hex(x) for x in ring_words]}, backing={backing_word:#010x}"
        )

    return {
        "patched": new_state,
        "ring_words": ring_words,
        "backing_word": backing_word,
        "ring_capacity": 64 if new_state else 54,
        "backing_draw_records": 128 if new_state else 109,
    }


def patch_workdir(workdir: Path) -> dict[str, int | str | bool]:
    path = _resource0_path(workdir)
    original = path.read_bytes()
    state = inspect_resource0(original, require_patched=False)
    if state["patched"]:
        changed = False
    else:
        patched = bytearray(original)
        for offset in RING_CAPACITY_OFFSETS:
            struct.pack_into("<I", patched, offset, NEW_RING_WORD)
        struct.pack_into("<I", patched, BACKING_COUNT_OFFSET, NEW_BACKING_WORD)
        changed_bytes = [i for i, (before, after) in enumerate(zip(original, patched)) if before != after]
        expected_bytes = sorted((*RING_CAPACITY_OFFSETS, BACKING_COUNT_OFFSET))
        if changed_bytes != expected_bytes:
            raise RuntimeError(f"Unexpected Resource 0 patch footprint: {changed_bytes}; expected {expected_bytes}")
        temporary = path.with_name(path.name + ".resource0_text_ring.tmp")
        try:
            temporary.write_bytes(patched)
            os.replace(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()
        inspect_resource0(path.read_bytes(), require_patched=True)
        changed = True
    return {
        "status": "PASS",
        "changed": changed,
        "resource_id": RESOURCE_ID,
        "ring_capacity": 64,
        "ring_count_per_context": 2,
        "ring_sites": [f"{offset:#x}" for offset in RING_CAPACITY_OFFSETS],
        "backing_count_offset": f"{BACKING_COUNT_OFFSET:#x}",
        "old_backing_draw_records": 109,
        "new_backing_draw_records": 128,
        "backing_record_bytes": 44,
        "backing_allocation_bytes": 128 * 44,
    }


def verify_workdir(workdir: Path) -> dict[str, Any]:
    path = _resource0_path(workdir)
    state = inspect_resource0(path.read_bytes(), require_patched=True)
    return {
        "status": "PASS",
        "resource_id": RESOURCE_ID,
        "ring_capacity": state["ring_capacity"],
        "ring_count_per_context": 2,
        "backing_draw_records": state["backing_draw_records"],
        "ring_sites": [f"{offset:#x}" for offset in RING_CAPACITY_OFFSETS],
        "backing_count_offset": f"{BACKING_COUNT_OFFSET:#x}",
        "backing_record_bytes": 44,
        "backing_allocation_bytes": state["backing_draw_records"] * 44,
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
