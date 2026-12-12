#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge independent same-source TIM and P0/P1/P2 texture-import workdirs safely."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


RESOURCE_COUNT = 702
RESOURCE_DIR = "resources"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return value


def safe_path(root: Path, relative: str, label: str) -> Path:
    resolved_root = root.resolve()
    result = (root / relative).resolve()
    if not result.is_relative_to(resolved_root):
        raise ValueError(f"{label} escapes its work directory: {relative!r}")
    return result


def load_manifest(workdir: Path, expected_source_sha: str) -> dict:
    manifest = read_json(workdir / "manifest.json")
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError(f"not an EPICA work directory: {workdir}")
    if manifest.get("source_sha256") != expected_source_sha:
        raise ValueError(f"{workdir}: extracted from a different EPICA.BIN")
    if manifest.get("directory_size") != 0x1800 or manifest.get("directory_slots") != 768:
        raise ValueError(f"{workdir}: unexpected EPICA directory geometry")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) != RESOURCE_COUNT:
        raise ValueError(f"{workdir}: expected exactly {RESOURCE_COUNT} resource entries")
    ids = [int(entry.get("id", -1)) for entry in entries]
    if ids != list(range(RESOURCE_COUNT)):
        raise ValueError(f"{workdir}: resource IDs are missing, duplicated or out of order")
    return manifest


def files_below(root: Path) -> Dict[str, bytes]:
    result: Dict[str, bytes] = {}
    for path in root.rglob("*"):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            result[rel] = path.read_bytes()
    return result


def merge_equal_length(base: bytes, left: bytes, right: bytes, rid: int) -> Tuple[bytes, int]:
    """Three-way byte merge; reject only offsets changed differently by both branches."""
    if len(base) != len(left) or len(base) != len(right):
        raise ValueError(
            f"ID{rid:03d}: both texture branches changed this resource but its size differs "
            f"(base={len(base)}, TIM={len(left)}, graphics={len(right)}); "
            "cannot safely merge a rebuilt variable-length resource"
        )
    merged = bytearray(base)
    changed_offsets = 0
    for offset, (b, a, g) in enumerate(zip(base, left, right)):
        if a == b:
            if g != b:
                merged[offset] = g
                changed_offsets += 1
        elif g == b or a == g:
            merged[offset] = a
            changed_offsets += 1
        else:
            raise ValueError(
                f"ID{rid:03d}: TIM and P0/P1/P2 imports conflict at resource byte {offset:#x}; "
                "both branches changed the same byte differently"
            )
    return bytes(merged), changed_offsets


def merge_workdirs(
    base_workdir: Path,
    texture_workdir: Optional[Path],
    graphics_workdir: Optional[Path],
    output_workdir: Path,
    base_container: Path,
    text_dump_dirs: Optional[List[Path]] = None,
) -> dict:
    base_workdir = base_workdir.resolve()
    output_workdir = output_workdir.resolve()
    if texture_workdir is None and graphics_workdir is None:
        raise ValueError("provide at least one TIM or P0/P1/P2 graphics work directory")
    if output_workdir.exists():
        raise FileExistsError(f"output work directory already exists: {output_workdir}")

    base_manifest = read_json(base_workdir / "manifest.json")
    source_sha = str(base_manifest.get("source_sha256", ""))
    if not source_sha or sha256(base_container.read_bytes()) != source_sha:
        raise ValueError("base EPICA.BIN SHA-256 does not match the extracted EPICA_work manifest")
    base_manifest = load_manifest(base_workdir, source_sha)
    base_entries = {int(entry["id"]): entry for entry in base_manifest["entries"]}

    branches: List[Tuple[str, Path, dict]] = []
    for label, branch in (("TIM", texture_workdir), ("P0/P1/P2", graphics_workdir)):
        if branch is None:
            continue
        branch = branch.resolve()
        manifest = load_manifest(branch, source_sha)
        # Importers are required to preserve the original manifest. It is the
        # baseline used by epica_tool.py pack to detect and recompress changes.
        if manifest != base_manifest:
            raise ValueError(f"{label} branch manifest differs from the original EPICA_work manifest")
        branches.append((label, branch, manifest))

    # Do not silently drop non-resource edits, sidecars or extra generated files.
    base_files = files_below(base_workdir)
    for label, branch, _manifest in branches:
        branch_files = files_below(branch)
        if set(branch_files) != set(base_files):
            missing = sorted(set(base_files) - set(branch_files))
            extra = sorted(set(branch_files) - set(base_files))
            raise ValueError(
                f"{label} branch file layout differs from EPICA_work; "
                f"missing={missing[:5]}, extra={extra[:5]}"
            )
        resource_paths = {entry["file"] for entry in base_manifest["entries"]}
        for rel in sorted(set(base_files) - resource_paths):
            if branch_files[rel] != base_files[rel]:
                raise ValueError(f"{label} branch changed non-resource file {rel}; refusing to ignore it")

    branch_maps = []
    for label, branch, manifest in branches:
        branch_maps.append((label, branch, {int(e["id"]): e for e in manifest["entries"]}))

    changed_by_branch: Dict[str, List[int]] = {label: [] for label, _branch, _manifest in branches}
    merged_resources: Dict[int, bytes] = {}
    merge_counts: Dict[int, int] = {}
    for rid in range(RESOURCE_COUNT):
        rel = base_entries[rid]["file"]
        base_path = safe_path(base_workdir, rel, f"ID{rid:03d} resource")
        base_data = base_path.read_bytes()
        branch_versions: Dict[str, bytes] = {}
        for label, branch, entries in branch_maps:
            branch_rel = entries[rid]["file"]
            if branch_rel != rel:
                raise ValueError(f"{label} branch ID{rid:03d} file mapping differs from the base")
            branch_data = safe_path(branch, branch_rel, f"{label} ID{rid:03d} resource").read_bytes()
            if branch_data != base_data:
                changed_by_branch[label].append(rid)
                branch_versions[label] = branch_data

        labels = list(branch_versions)
        if not labels:
            continue
        if len(labels) == 1:
            merged_resources[rid] = branch_versions[labels[0]]
            continue
        left_label, right_label = labels
        left, right = branch_versions[left_label], branch_versions[right_label]
        if left == right:
            merged_resources[rid] = left
        elif len(branch_maps) == 2:
            merged, count = merge_equal_length(base_data, left, right, rid)
            merged_resources[rid] = merged
            merge_counts[rid] = count
        else:
            raise ValueError(f"ID{rid:03d}: unsupported multi-branch resource collision")

    if not merged_resources:
        raise ValueError("no edited TIM or P0/P1/P2 resources were found in the supplied work directories")

    text_resource_ids = set()
    for dump_dir in text_dump_dirs or []:
        dump_dir = Path(dump_dir).resolve()
        if not dump_dir.is_dir():
            raise FileNotFoundError(f"text dump directory is missing: {dump_dir}")
        for dump_path in dump_dir.glob("*.json"):
            if dump_path.stem.isdigit():
                text_resource_ids.add(int(dump_path.stem))
    collisions = sorted(set(merged_resources) & text_resource_ids)
    if collisions:
        joined = ", ".join(f"ID{rid:03d}" for rid in collisions)
        raise ValueError(
            f"texture edits overlap text-inserter source resources: {joined}. "
            "The text dumper validates complete source-resource SHA-256 values; "
            "the build is stopped rather than dropping either edit."
        )

    # All hashes, mappings and collisions are checked before creating output.
    shutil.copytree(base_workdir, output_workdir)
    for rid, data in sorted(merged_resources.items()):
        rel = base_entries[rid]["file"]
        target = safe_path(output_workdir, rel, f"output ID{rid:03d} resource")
        target.write_bytes(data)

    report = {
        "format": "EsVb merged TIM and P0/P1/P2 texture work directories",
        "source_epica_sha256": source_sha,
        "tim_changed_resource_ids": changed_by_branch.get("TIM", []),
        "graphics_changed_resource_ids": changed_by_branch.get("P0/P1/P2", []),
        "merged_resource_ids": sorted(merged_resources),
        "byte_level_three_way_merge_resource_ids": sorted(merge_counts),
        "output_workdir": str(output_workdir),
    }
    report_path = output_workdir / "texture_merge_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("TIM changed IDs:", ", ".join(map(str, report["tim_changed_resource_ids"])) or "(none)")
    print("P0/P1/P2 changed IDs:", ", ".join(map(str, report["graphics_changed_resource_ids"])) or "(none)")
    print("Merged resource IDs:", ", ".join(map(str, report["merged_resource_ids"])))
    if merge_counts:
        print("Byte-level three-way merge IDs:", ", ".join(map(str, sorted(merge_counts))))
    print(f"Texture branches merged into: {output_workdir}")
    print("Original EPICA_work and both imported branches were not modified.")
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-workdir", required=True, help="original prepared EPICA_work")
    parser.add_argument("--base-epica", required=True, help="original EPICA.BIN matching the base manifest")
    parser.add_argument("--tim-workdir", default=None, help="output of TIM import (EPICA_work_TEXTURES)")
    parser.add_argument("--graphics-workdir", default=None, help="output of graphics-import (EPICA_work_GRAPHICS)")
    parser.add_argument("--output-workdir", required=True, help="new combined texture work directory")
    parser.add_argument(
        "--text-dump-dir", action="append", default=[],
        help="text dump directory whose resource IDs must remain unchanged; may be repeated",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        merge_workdirs(
            Path(args.base_workdir),
            Path(args.tim_workdir) if args.tim_workdir else None,
            Path(args.graphics_workdir) if args.graphics_workdir else None,
            Path(args.output_workdir),
            Path(args.base_epica),
            [Path(item) for item in args.text_dump_dir],
        )
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
