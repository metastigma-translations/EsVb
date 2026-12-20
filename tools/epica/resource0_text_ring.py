#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Guarded Resource0 story rings, draw pools, and glyph staging buffers.

The first two constructors allocate four rings each; the third allocates two.
The patch keeps the 44-byte ring draw-record pool separate from the independent
84-byte-per-glyph staging buffer and grows both capacities explicitly.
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

RING_CAPACITY_OFFSETS = (
    0x14AA4,  # VA 0x8008085C, EA80, path 1
    0x14B64,  # VA 0x8008091C, EA98, path 1
    0x1A4AC,  # VA 0x80086264, EA80, path 2
    0x1A56C,  # VA 0x80086324, EA98, path 2
    0x20BA8,  # VA 0x8008C960, EA80, path 3 iteration 1
    0x20C80,  # VA 0x8008CA38, EA80, path 3 iteration 2 (branch delay slot)
)

# Parent owner+8 is caller_arg+1. Paths 1/2 use four rings; path 3 uses two.
# 4*128+1 = 513; 2*128+1 = 257.
BACKING_CAPACITY_OFFSETS = (
    0x14A18,  # VA 0x800807D0, path 1 argument 512 -> count 513
    0x1A420,  # VA 0x800861D8, path 2 argument 512 -> count 513
    0x20B58,  # VA 0x8008C910, path 3 argument 256 -> count 257
)
# Exact known layouts: retail 54, earlier 64, current target 96, rejected 128.
OLD_RING_WORD = 0x24040036
OLD_BACKING_WORDS = (0x240200D8, 0x240200D8, 0x2402006C)
OLD_BACKING_COUNTS = (217, 217, 109)

RING_64_WORD = 0x24040040
BACKING_64_WORDS = (0x24020100, 0x24020100, 0x24020080)
BACKING_64_COUNTS = (257, 257, 129)

RING_128_WORD = 0x24040080
BACKING_128_WORDS = (0x24020200, 0x24020200, 0x24020100)
BACKING_128_COUNTS = (513, 513, 257)

NEW_RING_CAPACITY = 96
NEW_RING_WORD = 0x24040060
NEW_BACKING_WORDS = (0x24020180, 0x24020180, 0x240200C0)
NEW_BACKING_COUNTS = (385, 385, 193)

# Separate first-owner glyph-source buffers: 84 bytes per staging tile.
# Path 1/2 restore s1 after supplying the larger value so secondary owners
# retain their original s1=8 argument; path 3 uses a direct stack constant.
GLYPH_STAGING_WORD_OFFSETS = (
    0x149BC,  # VA 0x80080774, path 1 initial s1=8 -> 47 (owner+4 becomes 48)
    0x14A28,  # VA 0x800807E0, restore s1=8 after first parent initialization
    0x14A2C,  # VA 0x800807E4, form owner pointer with one ADDIU
    0x1A3CC,  # VA 0x80086184, path 2 initial s1=8 -> 47
    0x1A430,  # VA 0x800861E8, restore s1=8 after first parent initialization
    0x1A434,  # VA 0x800861EC, form owner pointer with one ADDIU
    0x20B40,  # VA 0x8008C8F8, path 3 first-owner argument 4 -> 47
)
OLD_GLYPH_STAGING_WORDS = (
    0x24110008, 0x3404EA00, 0x02E42021,
    0x24110008, 0x3404EA00, 0x02C42021,
    0x24020004,
)
NEW_GLYPH_STAGING_WORDS = (
    0x2411002F, 0x24110008, 0x26E4EA00,
    0x2411002F, 0x24110008, 0x26C4EA00,
    0x2402002F,
)
NEW_GLYPH_STAGING_CAPACITY = 48
NEW_GLYPH_STAGING_BYTES = NEW_GLYPH_STAGING_CAPACITY * 84

CALL_GUARDS = {
    0x14A20: 0x0C0207AF,  # VA 0x800807D8 -> 0x80081EBC, path 1 parent
    0x14AC8: 0x0C007FA2,  # VA 0x80080880 -> 0x8001FE88
    0x14B78: 0x0C007FA2,  # VA 0x80080930 -> 0x8001FE88
    0x1A428: 0x0C0207AF,  # VA 0x800861E0 -> 0x80081EBC, path 2 parent
    0x1A4D0: 0x0C007FA2,  # VA 0x80086288 -> 0x8001FE88
    0x1A580: 0x0C007FA2,  # VA 0x80086338 -> 0x8001FE88
    0x20B5C: 0x0C0207AF,  # VA 0x8008C914 -> 0x80081EBC, path 3 parent
    0x20BC8: 0x0C007FA2,  # VA 0x8008C980 -> 0x8001FE88, called twice
}
LOOP_GUARDS = {
    0x14BFC: 0x1440FFA6,  # VA 0x800809B4, path 1 two-iteration loop
    0x1A604: 0x1440FFA6,  # VA 0x800863BC, path 2 two-iteration loop
    0x20C7C: 0x1440FFCB,  # VA 0x8008CA34, path 3 two-iteration loop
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
    all_offsets = (
        *RING_CAPACITY_OFFSETS,
        *BACKING_CAPACITY_OFFSETS,
        *GLYPH_STAGING_WORD_OFFSETS,
        *CALL_GUARDS,
        *LOOP_GUARDS,
    )
    required_end = max(offset + 4 for offset in all_offsets)
    if len(data) < required_end:
        raise ValueError(f"Resource 0 is too short ({len(data):#x}); need {required_end:#x}")

    for label, guards in (("call", CALL_GUARDS), ("loop", LOOP_GUARDS)):
        for offset, expected in guards.items():
            actual = _read_word(data, offset)
            if actual != expected:
                raise ValueError(
                    f"Resource 0 {label} guard mismatch at +{offset:#x}: "
                    f"{actual:#010x}; expected {expected:#010x}"
                )

    ring_words = tuple(_read_word(data, offset) for offset in RING_CAPACITY_OFFSETS)
    backing_words = tuple(_read_word(data, offset) for offset in BACKING_CAPACITY_OFFSETS)
    glyph_staging_words = tuple(_read_word(data, offset) for offset in GLYPH_STAGING_WORD_OFFSETS)
    if glyph_staging_words not in (OLD_GLYPH_STAGING_WORDS, NEW_GLYPH_STAGING_WORDS):
        raise ValueError(
            "Resource0 glyph-staging instructions are mixed or unknown; refusing partial state: "
            f"{[hex(x) for x in glyph_staging_words]}"
        )
    glyph_staging_patched = glyph_staging_words == NEW_GLYPH_STAGING_WORDS
    known_states = (
        (54, OLD_RING_WORD, OLD_BACKING_WORDS, OLD_BACKING_COUNTS),
        (64, RING_64_WORD, BACKING_64_WORDS, BACKING_64_COUNTS),
        (NEW_RING_CAPACITY, NEW_RING_WORD, NEW_BACKING_WORDS, NEW_BACKING_COUNTS),
        (128, RING_128_WORD, BACKING_128_WORDS, BACKING_128_COUNTS),
    )
    matches = [
        (capacity, counts)
        for capacity, ring_word, pool_words, counts in known_states
        if ring_words == tuple(ring_word for _ in RING_CAPACITY_OFFSETS)
        and backing_words == pool_words
    ]
    if len(matches) != 1:
        raise ValueError(
            "Resource0 ring/backing sites mixed or unknown; refusing partial state. "
            f"Ring words={[hex(x) for x in ring_words]}, backing words={[hex(x) for x in backing_words]}"
        )

    capacity, backing_counts = matches[0]
    is_target = capacity == NEW_RING_CAPACITY and glyph_staging_patched
    if require_patched and capacity != NEW_RING_CAPACITY:
        raise ValueError(
            "Resource0 draw-ring patch absent/inconsistent: expected six 96-slot rings and pools 385/385/193"
        )
    if require_patched and not glyph_staging_patched:
        raise ValueError(
            "Resource0 glyph-staging patch absent: expected first-owner capacities 48/48/48"
        )
    return {
        "patched": is_target,
        "glyph_staging_patched": glyph_staging_patched,
        "glyph_staging_capacity_by_path": (48, 48, 48) if glyph_staging_patched else (9, 9, 5),
        "ring_words": ring_words,
        "backing_words": backing_words,
        "ring_capacity": capacity,
        "backing_counts": backing_counts,
    }


def patch_workdir(workdir: Path) -> dict[str, Any]:
    path = _resource0_path(workdir)
    original = path.read_bytes()
    state = inspect_resource0(original, require_patched=False)
    if state["patched"]:
        changed = False
    else:
        patched = bytearray(original)
        for offset in RING_CAPACITY_OFFSETS:
            struct.pack_into("<I", patched, offset, NEW_RING_WORD)
        for offset, word in zip(BACKING_CAPACITY_OFFSETS, NEW_BACKING_WORDS):
            struct.pack_into("<I", patched, offset, word)
        for offset, word in zip(GLYPH_STAGING_WORD_OFFSETS, NEW_GLYPH_STAGING_WORDS):
            struct.pack_into("<I", patched, offset, word)

        changed_bytes = [i for i, (before, after) in enumerate(zip(original, patched)) if before != after]
        target_word_offsets = (
            *RING_CAPACITY_OFFSETS,
            *BACKING_CAPACITY_OFFSETS,
            *GLYPH_STAGING_WORD_OFFSETS,
        )
        expected_bytes = sorted(
            offset + byte_index
            for offset in target_word_offsets
            for byte_index in range(4)
            if original[offset + byte_index] != patched[offset + byte_index]
        )
        if changed_bytes != expected_bytes:
            raise RuntimeError(
                "Unexpected Resource0 patch footprint outside the nine guarded instruction words: "
                f"{changed_bytes}; expected {expected_bytes}"
            )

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
        "ring_capacity": NEW_RING_CAPACITY,
        "ring_instances_per_constructor": [4, 4, 2],
        "ring_sites": [f"{offset:#x}" for offset in RING_CAPACITY_OFFSETS],
        "backing_capacity_sites": [f"{offset:#x}" for offset in BACKING_CAPACITY_OFFSETS],
        "loop_guard_sites": [f"{offset:#x}" for offset in LOOP_GUARDS],
        "old_backing_draw_records": list(OLD_BACKING_COUNTS),
        "new_backing_draw_records": list(NEW_BACKING_COUNTS),
        "backing_record_bytes": 44,
        "backing_allocation_bytes": [count * 44 for count in NEW_BACKING_COUNTS],
        "glyph_staging_glyphs_by_path": [NEW_GLYPH_STAGING_CAPACITY] * 3,
        "glyph_staging_bytes_by_path": [NEW_GLYPH_STAGING_BYTES] * 3,
        "glyph_staging_instruction_sites": [f"{offset:#x}" for offset in GLYPH_STAGING_WORD_OFFSETS],
    }


def verify_workdir(workdir: Path) -> dict[str, Any]:
    path = _resource0_path(workdir)
    state = inspect_resource0(path.read_bytes(), require_patched=True)
    return {
        "status": "PASS",
        "resource_id": RESOURCE_ID,
        "ring_capacity": state["ring_capacity"],
        "ring_instances_per_constructor": [4, 4, 2],
        "backing_draw_records": list(state["backing_counts"]),
        "ring_sites": [f"{offset:#x}" for offset in RING_CAPACITY_OFFSETS],
        "backing_capacity_sites": [f"{offset:#x}" for offset in BACKING_CAPACITY_OFFSETS],
        "loop_guard_sites": [f"{offset:#x}" for offset in LOOP_GUARDS],
        "backing_record_bytes": 44,
        "backing_allocation_bytes": [count * 44 for count in state["backing_counts"]],
        "glyph_staging_glyphs_by_path": list(state["glyph_staging_capacity_by_path"]),
        "glyph_staging_bytes_by_path": [count * 84 for count in state["glyph_staging_capacity_by_path"]],
        "glyph_staging_instruction_sites": [f"{offset:#x}" for offset in GLYPH_STAGING_WORD_OFFSETS],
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
