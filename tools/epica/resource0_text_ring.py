#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Guarded Resource0 80-slot test derived from the accepted 64-slot layout.

The first two constructors allocate four rings each (EA80 + EA98 on two loop
iterations); the third constructor allocates two EA80 rings. Every parent
backing array is increased with its child-ring reservations.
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
    0x14AA4,  # VA 0x8008085C, EA80, path 1, iteration 1
    0x14B64,  # VA 0x8008091C, EA98, path 1, iteration 1
    0x1A4AC,  # VA 0x80086264, EA80, path 2, iteration 1
    0x1A56C,  # VA 0x80086324, EA98, path 2, iteration 1
    0x20BA8,  # VA 0x8008C960, EA80, path 3, iteration 1
    0x20C80,  # VA 0x8008CA38, EA80, path 3, iteration 2 (branch delay slot)
)

# owner+8 = caller argument + 1 in Resource0 helper 0x80081EBC.
# Paths 1/2 reserve four child rings; path 3 reserves two.
BACKING_CAPACITY_OFFSETS = (
    0x14A18,  # VA 0x800807D0: path 1 parent count
    0x1A420,  # VA 0x800861D8: path 2 parent count
    0x20B58,  # VA 0x8008C910: path 3 parent count
)
STOCK_RING_WORD = 0x24040036
RING_64_WORD = 0x24040040
TARGET_RING_WORD = 0x24040050
STOCK_BACKING_WORDS = (0x240200D8, 0x240200D8, 0x2402006C)
BACKING_64_WORDS = (0x24020100, 0x24020100, 0x24020080)
TARGET_BACKING_WORDS = (0x24020140, 0x24020140, 0x240200A0)
STOCK_BACKING_COUNTS = (217, 217, 109)
BACKING_64_COUNTS = (257, 257, 129)
TARGET_BACKING_COUNTS = (321, 321, 161)
KNOWN_STATES = {
    54: (STOCK_RING_WORD, STOCK_BACKING_WORDS, STOCK_BACKING_COUNTS),
    64: (RING_64_WORD, BACKING_64_WORDS, BACKING_64_COUNTS),
    80: (TARGET_RING_WORD, TARGET_BACKING_WORDS, TARGET_BACKING_COUNTS),
}

CALL_GUARDS = {
    0x14A20: 0x0C0207AF,  # VA 0x800807D8 -> 0x80081EBC, path 1 parent
    0x14AC8: 0x0C007FA2,  # VA 0x80080880 -> 0x8001FE88
    0x14B78: 0x0C007FA2,  # VA 0x80080930 -> 0x8001FE88
    0x1A428: 0x0C0207AF,  # VA 0x800861E0 -> 0x80081EBC, path 2 parent
    0x1A4D0: 0x0C007FA2,  # VA 0x80086288 -> 0x8001FE88
    0x1A580: 0x0C007FA2,  # VA 0x80086338 -> 0x8001FE88
    0x20B5C: 0x0C0207AF,  # VA 0x8008C914 -> 0x80081EBC, path 3 parent
    0x20BC8: 0x0C007FA2,  # VA 0x8008C980 -> 0x8001FE88, called twice by loop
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
    offsets = (*RING_CAPACITY_OFFSETS, *BACKING_CAPACITY_OFFSETS, *CALL_GUARDS)
    required_end = max(offset + 4 for offset in offsets)
    if len(data) < required_end:
        raise ValueError(f"Resource 0 is too short ({len(data):#x}); need {required_end:#x}")
    for offset, expected in CALL_GUARDS.items():
        actual = _read_word(data, offset)
        if actual != expected:
            raise ValueError(
                f"Resource 0 call guard mismatch at +{offset:#x}: "
                f"{actual:#010x}; expected {expected:#010x}"
            )
    ring_words = tuple(_read_word(data, offset) for offset in RING_CAPACITY_OFFSETS)
    backing_words = tuple(_read_word(data, offset) for offset in BACKING_CAPACITY_OFFSETS)
    capacity = next(
        (size for size, state in KNOWN_STATES.items()
         if all(word == state[0] for word in ring_words) and backing_words == state[1]),
        None,
    )
    if capacity is None:
        raise ValueError(
            "Resource0 ring/backing sites mixed or unsupported; refusing partial state. "
            f"Ring words={[hex(x) for x in ring_words]}, backing={[hex(x) for x in backing_words]}"
        )
    if require_patched and capacity != 80:
        raise ValueError(
            "Resource0 patch absent/inconsistent: expected six 80-slot rings and pools 321/321/161; "
            f"found {capacity}-slot layout"
        )
    return {
        "patched": capacity == 80, "capacity": capacity,
        "ring_words": ring_words, "backing_words": backing_words,
        "backing_counts": KNOWN_STATES[capacity][2],
    }


def patch_workdir(workdir: Path) -> dict[str, Any]:
    path = _resource0_path(workdir)
    original = path.read_bytes()
    state = inspect_resource0(original, require_patched=False)
    if state["capacity"] == 80:
        changed, changed_offsets = False, []
    else:
        patched = bytearray(original)
        for offset in RING_CAPACITY_OFFSETS:
            struct.pack_into("<I", patched, offset, TARGET_RING_WORD)
        for offset, word in zip(BACKING_CAPACITY_OFFSETS, TARGET_BACKING_WORDS):
            struct.pack_into("<I", patched, offset, word)
        changed_offsets = [i for i, (a, b) in enumerate(zip(original, patched)) if a != b]
        permitted = {i for off in (*RING_CAPACITY_OFFSETS, *BACKING_CAPACITY_OFFSETS)
                     for i in range(off, off + 4)}
        outside = [i for i in changed_offsets if i not in permitted]
        if outside:
            raise RuntimeError(f"Unexpected Resource0 patch footprint outside nine capacity words: {outside}")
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
        "status": "PASS", "changed": changed, "source_capacity": state["capacity"],
        "resource_id": RESOURCE_ID, "ring_capacity": 80,
        "ring_instances_per_constructor": [4, 4, 2],
        "ring_sites": [f"{offset:#x}" for offset in RING_CAPACITY_OFFSETS],
        "backing_capacity_sites": [f"{offset:#x}" for offset in BACKING_CAPACITY_OFFSETS],
        "backing_draw_records": list(TARGET_BACKING_COUNTS),
        "backing_record_bytes": 44,
        "backing_allocation_bytes": [count * 44 for count in TARGET_BACKING_COUNTS],
        "changed_offsets": [f"{offset:#x}" for offset in changed_offsets],
    }


def verify_workdir(workdir: Path) -> dict[str, Any]:
    path = _resource0_path(workdir)
    state = inspect_resource0(path.read_bytes(), require_patched=True)
    return {
        "status": "PASS", "resource_id": RESOURCE_ID, "ring_capacity": state["capacity"],
        "ring_instances_per_constructor": [4, 4, 2],
        "backing_draw_records": list(state["backing_counts"]),
        "ring_sites": [f"{offset:#x}" for offset in RING_CAPACITY_OFFSETS],
        "backing_capacity_sites": [f"{offset:#x}" for offset in BACKING_CAPACITY_OFFSETS],
        "backing_record_bytes": 44,
        "backing_allocation_bytes": [count * 44 for count in state["backing_counts"]],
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
