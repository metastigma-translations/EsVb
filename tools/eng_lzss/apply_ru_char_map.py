#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply an inferred, byte-preserving Russian glyph map to alternate ENG dumps.

This creates a readable overlay only. Raw strings and byte hex remain present.
It never edits or repacks resource bytes.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

DUMP_RE = re.compile(r"^file_(\d{4})\.json$", re.IGNORECASE)


def load_map(path: Path) -> tuple[dict[str, str], dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    mapping = payload.get("mapping")
    if not isinstance(mapping, dict) or not mapping:
        raise ValueError("map file must contain a non-empty 'mapping' object")
    checked: dict[str, str] = {}
    for key, value in mapping.items():
        if not isinstance(key, str) or len(key) != 1 or ord(key) > 0x7F:
            raise ValueError(f"mapping key must be one ASCII character: {key!r}")
        if not isinstance(value, str) or len(value) != 1:
            raise ValueError(f"mapping value must be one Unicode character: {value!r}")
        checked[key] = value
    return checked, payload


def apply_map(text: str, mapping: dict[str, str]) -> tuple[str, Counter[str]]:
    out: list[str] = []
    unmapped: Counter[str] = Counter()
    for char in text:
        replacement = mapping.get(char)
        if replacement is None:
            out.append(char)
            if char.isalnum() and ord(char) < 0x80:
                unmapped[char] += 1
        else:
            out.append(replacement)
    return "".join(out), unmapped


def run(input_dir: Path, output_dir: Path, map_path: Path, force: bool) -> int:
    if input_dir.resolve() == output_dir.resolve():
        raise ValueError("input and output directories must differ; raw dumps are never overwritten")
    if output_dir.exists() and any(output_dir.iterdir()) and not force:
        raise FileExistsError(f"output directory is not empty: {output_dir} (use --force)")
    output_dir.mkdir(parents=True, exist_ok=True)
    mapping, map_meta = load_map(map_path)

    files: list[tuple[int, Path]] = []
    for path in sorted(input_dir.glob("file_*.json")):
        match = DUMP_RE.match(path.name)
        if match:
            files.append((int(match.group(1)), path))
    if not files:
        raise FileNotFoundError(f"no file_####.json dumps in {input_dir}")

    summary: list[dict[str, Any]] = []
    total_records = 0
    total_unmapped: Counter[str] = Counter()
    for resource_id, path in files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        records = payload.get("records")
        if not isinstance(records, list):
            raise ValueError(f"{path.name}: missing records array")

        text_lines: list[str] = []
        resource_unmapped: Counter[str] = Counter()
        for record in records:
            raw = str(record.get("text", ""))
            decoded, unmapped = apply_map(raw, mapping)
            resource_unmapped.update(unmapped)
            record["text_raw"] = raw
            record["text_decoded"] = decoded
            text_lines.append(
                f"[{int(record.get('index', 0)):03d}] @0x{int(record.get('relative_offset', 0)):04X}\n"
                f"RAW:     {raw}\n"
                f"DECODED: {decoded}\n"
            )

        payload["character_map"] = {
            "map_id": map_meta.get("map_id", map_path.name),
            "status": map_meta.get("status", "unspecified"),
            "source_map_file": map_path.name,
            "insertion_enabled": False,
        }
        out_json = output_dir / path.name
        out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with (output_dir / f"file_{resource_id:04d}.txt").open("w", encoding="utf-8", newline="") as handle:
            handle.write("\n".join(text_lines))

        total_records += len(records)
        total_unmapped.update(resource_unmapped)
        summary.append({
            "resource_id": resource_id,
            "records": len(records),
            "unmapped_ascii_alnum_count": sum(resource_unmapped.values()),
            "unmapped_ascii_alnum": " ".join(f"{key}:{value}" for key, value in sorted(resource_unmapped.items())),
            "mapping_status": map_meta.get("status", "unspecified"),
        })
        print(f"ID{resource_id:03d}: mapped {len(records)} records; unmapped ASCII alnum={sum(resource_unmapped.values())}")

    with (output_dir / "summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    (output_dir / "mapping_metadata.json").write_text(
        json.dumps({
            "map_id": map_meta.get("map_id", map_path.name),
            "status": map_meta.get("status", "unspecified"),
            "description": map_meta.get("description", ""),
            "mapping": mapping,
            "unmapped_ascii_alnum": dict(sorted(total_unmapped.items())),
            "records": total_records,
            "insertion_enabled": False,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"PASS: mapped {len(files)} resources / {total_records} records -> {output_dir}")
    print("NOTE: raw text and raw hex are retained; mapping is provisional; insertion remains disabled.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply provisional Russian single-byte glyph mapping to ENG text dumps")
    parser.add_argument("input_dir", help="directory created by eng_lzss_tool.py dump")
    parser.add_argument("-o", "--output-dir", required=True, help="mapped output directory, separate from raw input")
    parser.add_argument("--map", type=Path, default=Path(__file__).with_name("ru_char_map_inferred.json"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        return run(Path(args.input_dir), Path(args.output_dir), args.map, args.force)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
