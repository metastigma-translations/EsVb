#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge the independently-built Russian ID5 overlay into the translated EPICA tree."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import List, Optional

import apply_ru_font as font

EXPECTED_RESOURCE_COUNT = 702
OVERLAY_FORMAT = "EsVb Russian font overlay"
MERGE_FORMAT = "EsVb translated EPICA + Russian font merge"

EVENT120_STEP_OFFSET = 0x26A70
EVENT120_COUNT_OFFSET = 0x26A80
EVENT120_OLD_INSTRUCTIONS = (
    (EVENT120_STEP_OFFSET, bytes.fromhex("02001224"), bytes.fromhex("10001224")),
    (EVENT120_COUNT_OFFSET, bytes.fromhex("08001524"), bytes.fromhex("01001524")),
)
EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET = 0x26A30
EVENT120_DIALOGUE_RING_FIRST_CALL_OFFSET = 0x26A5C
EVENT120_DIALOGUE_RING_SECOND_CAP_OFFSET = 0x26AD0
EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET = 0x26AE4
EVENT120_DIALOGUE_RING_CAP_OLD = bytes.fromhex("46000424")
EVENT120_DIALOGUE_RING_CAP_NEW = bytes.fromhex("a0000424")
EVENT120_DIALOGUE_RING_SECOND_CAP = bytes.fromhex("46000424")
EVENT120_DIALOGUE_RING_ALLOCATOR_CALL = bytes.fromhex("a27f000c")


def expected_resource_after_event120_patch(
    resource_id: int,
    data: bytes,
    event120_atomic_scroll: bool = False,
    event120_dialogue_ring_160: bool = False,
) -> bytes:
    """Model the explicitly enabled Event120 Resource-1 instruction changes."""
    if resource_id != 1:
        return data
    patched = bytearray(data)
    if event120_atomic_scroll:
        for offset, old, new in EVENT120_OLD_INSTRUCTIONS:
            current = bytes(patched[offset:offset + 4])
            if current == old:
                patched[offset:offset + 4] = new
            elif current != new:
                raise ValueError(
                    f"Resource-1 Event120 instruction mismatch at {offset:#x}: "
                    f"{current.hex()} (expected {old.hex()} or {new.hex()})"
                )

    if event120_dialogue_ring_160:
        if len(patched) < EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET + 4:
            raise ValueError("Resource-1 is too short for the Event120 dialogue-ring patch")
        for offset, expected, label in (
            (EVENT120_DIALOGUE_RING_FIRST_CALL_OFFSET, EVENT120_DIALOGUE_RING_ALLOCATOR_CALL, "first"),
            (EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET, EVENT120_DIALOGUE_RING_ALLOCATOR_CALL, "second"),
            (EVENT120_DIALOGUE_RING_SECOND_CAP_OFFSET, EVENT120_DIALOGUE_RING_SECOND_CAP, "second capacity"),
        ):
            actual = bytes(patched[offset:offset + 4])
            if actual != expected:
                raise ValueError(
                    f"Resource-1 Event120 {label} guard mismatch at {offset:#x}: {actual.hex()}"
                )
        current = bytes(patched[EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET:
                                EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET + 4])
        if current == EVENT120_DIALOGUE_RING_CAP_OLD:
            patched[EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET:
                    EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET + 4] = EVENT120_DIALOGUE_RING_CAP_NEW
        elif current != EVENT120_DIALOGUE_RING_CAP_NEW:
            raise ValueError(
                "Resource-1 Event120 first dialogue-ring capacity mismatch: "
                f"{current.hex()}"
            )
    return bytes(patched)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise FileNotFoundError(f"required manifest is missing: {path}")
    if not isinstance(value, dict):
        raise ValueError(f"manifest is not a JSON object: {path}")
    return value


def load_work_manifest(workdir: Path, expected_source_sha: str) -> dict:
    manifest = read_json(workdir / "manifest.json")
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError(f"not an EPICA work directory: {workdir}")
    if manifest.get("source_sha256") != expected_source_sha:
        raise ValueError(f"{workdir}: manifest does not describe the supplied original EPICA.BIN")
    if manifest.get("directory_size") != 0x1800 or manifest.get("directory_slots") != 768:
        raise ValueError(f"{workdir}: unexpected EPICA directory geometry")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) != EXPECTED_RESOURCE_COUNT:
        raise ValueError(
            f"{workdir}: expected {EXPECTED_RESOURCE_COUNT} resource entries, "
            f"found {len(entries) if isinstance(entries, list) else 'invalid'}"
        )
    ids = [int(entry.get("id", -1)) for entry in entries]
    if ids != list(range(EXPECTED_RESOURCE_COUNT)):
        raise ValueError(f"{workdir}: resource IDs are missing, duplicated or out of order")
    return manifest


def entry_by_id(manifest: dict) -> dict[int, dict]:
    return {int(entry["id"]): entry for entry in manifest["entries"]}


def merge_font_overlay(
    base_path: Path,
    original_workdir: Path,
    translated_workdir: Path,
    font_workdir: Path,
    patched_exe: Path,
) -> dict:
    base_bytes = base_path.read_bytes()
    base_sha = sha(base_bytes)
    if base_sha != font.EPICA_SHA:
        raise ValueError("EPICA.BIN is not the researched original; refusing to merge this font overlay")

    original_manifest = read_json(original_workdir / "manifest.json")
    # Revalidate every byte of the original extraction before trusting it as
    # the common source of the text and font branches.
    font.validate_original_workdir(original_workdir, original_manifest, base_bytes)
    translated_manifest = load_work_manifest(translated_workdir, base_sha)
    font_manifest = load_work_manifest(font_workdir, base_sha)

    original_entries = entry_by_id(original_manifest)
    translated_entries = entry_by_id(translated_manifest)
    font_entries = entry_by_id(font_manifest)

    for rid in range(EXPECTED_RESOURCE_COUNT):
        original_entry = original_entries[rid]
        translated_entry = translated_entries[rid]
        font_entry = font_entries[rid]
        expected_file = original_entry.get("file")
        if translated_entry.get("file") != expected_file or font_entry.get("file") != expected_file:
            raise ValueError(f"resource {rid}: file mapping differs between build branches")
        source_path = original_workdir / expected_file
        font_path = font_workdir / expected_file
        if not source_path.is_file() or not font_path.is_file():
            raise FileNotFoundError(f"resource {rid}: original or font-branch file is missing")
        if rid != 5 and source_path.read_bytes() != font_path.read_bytes():
            raise ValueError(f"resource {rid}: font branch changed a resource other than ID5")

    original_id5 = original_workdir / original_entries[5]["file"]
    translated_id5 = translated_workdir / translated_entries[5]["file"]
    patched_id5 = font_workdir / font_entries[5]["file"]
    if translated_id5.read_bytes() != original_id5.read_bytes():
        raise ValueError("translated work tree changed ID5 before the font overlay merge")

    marker_path = font_workdir / "ru_font_patch.json"
    overlay = read_json(marker_path)
    if overlay.get("format") != OVERLAY_FORMAT or overlay.get("version") != 1:
        raise ValueError("unsupported or incomplete Russian font overlay manifest")
    if overlay.get("resource_id") != 5:
        raise ValueError("font overlay does not target EPICA resource ID5")
    if overlay.get("source_epica_sha256") != base_sha:
        raise ValueError("font overlay was built from a different EPICA.BIN")
    if overlay.get("source_id5_sha256") != sha(original_id5.read_bytes()):
        raise ValueError("font overlay source ID5 does not match the original resource")
    patched_bytes = patched_id5.read_bytes()
    if overlay.get("patched_id5_sha256") != sha(patched_bytes):
        raise ValueError("font overlay ID5 does not match its completion manifest")
    if not patched_exe.is_file() or overlay.get("patched_exe_sha256") != sha(patched_exe.read_bytes()):
        raise ValueError("patched SLPS_014.65 is missing or does not match the font overlay manifest")
    asset_specs = (
        ("sheet_path", "sheet_sha256", "glyph BMP"),
        ("metrics_path", "metrics_sha256", "88-row metrics CSV"),
        ("glyph_map_path", "glyph_map_sha256", "66-glyph CP932 map"),
        ("punctuation_map_path", "punctuation_map_sha256", "punctuation map"),
    )
    for path_key, hash_key, label in asset_specs:
        asset_path = Path(str(overlay.get(path_key, "")))
        if not asset_path.is_file():
            raise FileNotFoundError(f"{label} recorded by APPLY_RU_FONT is missing: {asset_path}")
        if overlay.get(hash_key) != sha(asset_path.read_bytes()):
            raise ValueError(f"{label} changed after APPLY_RU_FONT; rebuild the font overlay")

    merge_marker = translated_workdir / "ru_font_merge.json"
    if merge_marker.exists():
        raise FileExistsError(f"font overlay was already merged: {merge_marker}")

    # Replace only ID5, atomically. The original EPICA tree and the Japanese
    # text inserter's other resource changes are left untouched.
    temp_path = translated_id5.with_name(translated_id5.name + ".font.tmp")
    temp_path.write_bytes(patched_bytes)
    temp_path.replace(translated_id5)

    report = {
        "format": MERGE_FORMAT,
        "source_epica_sha256": base_sha,
        "resource_id": 5,
        "source_id5_sha256": sha(original_id5.read_bytes()),
        "patched_id5_sha256": sha(patched_bytes),
        "patched_exe_sha256": overlay["patched_exe_sha256"],
        "translated_workdir": str(translated_workdir),
    }
    temp_report = merge_marker.with_name(merge_marker.name + ".tmp")
    temp_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp_report.replace(merge_marker)
    print("OK: Russian ID5 merged into the translated EPICA work tree.")
    print(f"ID5 SHA-256: {report['patched_id5_sha256']}")
    print(f"EXE SHA-256: {report['patched_exe_sha256']}")
    return report


def verify_packed(
    workdir: Path,
    checkdir: Path,
    container_path: Path,
    event120_atomic_scroll: bool = False,
    event120_dialogue_ring_160: bool = False,
) -> dict:
    work_manifest = read_json(workdir / "manifest.json")
    check_manifest = read_json(checkdir / "manifest.json")
    if work_manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError(f"not an EPICA work directory: {workdir}")
    if check_manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError(f"not an EPICA check directory: {checkdir}")
    work_entries = work_manifest.get("entries", [])
    check_entries = check_manifest.get("entries", [])
    if len(work_entries) != EXPECTED_RESOURCE_COUNT or len(check_entries) != EXPECTED_RESOURCE_COUNT:
        raise ValueError("packed container does not expose all 702 active resources")
    if sha(container_path.read_bytes()) != check_manifest.get("source_sha256"):
        raise ValueError("check manifest does not describe the packed EPICA_TRANSLATED.BIN")

    work_by_id = entry_by_id(work_manifest)
    check_by_id = entry_by_id(check_manifest)
    for rid in range(EXPECTED_RESOURCE_COUNT):
        expected = work_by_id[rid]
        actual = check_by_id[rid]
        if expected.get("file") != actual.get("file"):
            raise ValueError(f"resource {rid}: file mapping changed during pack/unpack")
        rel = expected["file"]
        expected_path = workdir / rel
        actual_path = checkdir / rel
        if not expected_path.is_file() or not actual_path.is_file():
            raise FileNotFoundError(f"resource {rid}: packed/unpacked resource is missing")
        expected_bytes = expected_path.read_bytes()
        if event120_atomic_scroll or event120_dialogue_ring_160:
            expected_bytes = expected_resource_after_event120_patch(
                rid, expected_bytes, event120_atomic_scroll, event120_dialogue_ring_160
            )
        if expected_bytes != actual_path.read_bytes():
            raise ValueError(f"resource {rid}: packed/unpacked bytes differ")
        expected_tail = expected.get("tail_file")
        actual_tail = actual.get("tail_file")
        if expected_tail != actual_tail:
            raise ValueError(f"resource {rid}: tail sidecar mapping changed")
        if expected_tail:
            if (workdir / expected_tail).read_bytes() != (checkdir / actual_tail).read_bytes():
                raise ValueError(f"resource {rid}: packed/unpacked tail differs")

    merge_report = read_json(workdir / "ru_font_merge.json")
    id5_path = workdir / work_by_id[5]["file"]
    if merge_report.get("format") != MERGE_FORMAT:
        raise ValueError("merged font report is missing or invalid")
    if merge_report.get("patched_id5_sha256") != sha(id5_path.read_bytes()):
        raise ValueError("merged ID5 differs from the recorded font patch")
    if (checkdir / check_by_id[5]["file"]).read_bytes() != id5_path.read_bytes():
        raise ValueError("ID5 did not survive the final EPICA pack/unpack unchanged")

    result = {
        "resource_count": EXPECTED_RESOURCE_COUNT,
        "verified_resources": EXPECTED_RESOURCE_COUNT,
        "verified_id5_sha256": sha(id5_path.read_bytes()),
        "container_sha256": sha(container_path.read_bytes()),
        "event120_atomic_scroll_verified": event120_atomic_scroll,
        "event120_dialogue_ring_160_verified": event120_dialogue_ring_160,
    }
    print(
        f"PASS: {result['verified_resources']}/{result['resource_count']} resources "
        "round-trip byte-identically; merged Russian ID5 verified."
    )
    print(f"EPICA_TRANSLATED.BIN SHA-256: {result['container_sha256']}")
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Merge and verify the parallel Russian font/text EPICA build.")
    sub = parser.add_subparsers(dest="command", required=True)

    merge = sub.add_parser("merge", help="merge the font-only ID5 patch into the translated work directory")
    merge.add_argument("--base", required=True)
    merge.add_argument("--original-workdir", required=True)
    merge.add_argument("--translated-workdir", required=True)
    merge.add_argument("--font-workdir", required=True)
    merge.add_argument("--patched-exe", required=True)
    merge.set_defaults(func=lambda a: merge_font_overlay(
        Path(a.base), Path(a.original_workdir), Path(a.translated_workdir),
        Path(a.font_workdir), Path(a.patched_exe)
    ))

    verify = sub.add_parser("verify-packed", help="compare every repacked resource with the translated work tree")
    verify.add_argument("--workdir", required=True)
    verify.add_argument("--checkdir", required=True)
    verify.add_argument("--container", required=True)
    verify.add_argument(
        "--event120-atomic-scroll", action="store_true",
        help="allow only the two verified Event120 scroll instruction changes in decoded Resource-1",
    )
    verify.add_argument(
        "--event120-dialogue-ring-160", action="store_true",
        help="allow only the verified first Event120 ring capacity change from 70 to 160",
    )
    verify.set_defaults(func=lambda a: verify_packed(
        Path(a.workdir), Path(a.checkdir), Path(a.container),
        a.event120_atomic_scroll, a.event120_dialogue_ring_160
    ))
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = args.func(args)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if result:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
