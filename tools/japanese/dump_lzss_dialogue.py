#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump Japanese text from resources after resource-level LZSS decompression."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))
import jp_text_tool
from typing import Any

TOKEN = rb"(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]|[\xa1-\xdf])"
RUN_RE = re.compile(TOKEN + rb"{2,}")
JP_PUNCT = "「」『』（）！？。、…・〜ー"
MODE_NAME = "dynamic-header-final-boundary"
FORMAT_NAME = "EPICA resource LZSS / dynamic segment directory"

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def char_counts(text: str) -> dict[str, int]:
    return {
        "hiragana": sum("\u3040" <= c <= "\u309f" for c in text),
        "fullwidth_katakana": sum("\u30a0" <= c <= "\u30ff" for c in text),
        "halfwidth_katakana": sum("\uff61" <= c <= "\uff9f" for c in text),
        "kanji": sum("\u3400" <= c <= "\u9fff" for c in text),
        "punctuation": sum(c in JP_PUNCT for c in text),
    }

def extract_text_runs(data: bytes, segment_boundaries: list[int], encoding: str = "cp932",
                      include_weak: bool = False, context_bytes: int = 8) -> tuple[list[dict[str, Any]], int]:
    if len(segment_boundaries) < 4:
        raise ValueError("resource LZSS segment directory has too few boundaries")
    header_size = struct.unpack_from("<I", data, 0)[0]
    starts = [header_size] + segment_boundaries[:-1]
    records: list[dict[str, Any]] = []
    weak_count = 0
    for segment_index, (segment_start, segment_end) in enumerate(zip(starts, segment_boundaries)):
        if not (header_size <= segment_start <= segment_end <= len(data)):
            raise ValueError(f"invalid segment {segment_index}: {segment_start:#x}..{segment_end:#x}")
        segment = data[segment_start:segment_end]
        for match in RUN_RE.finditer(segment):
            raw = match.group()
            try:
                text = jp_text_tool.decode_game_text(raw, encoding)
            except UnicodeDecodeError:
                continue
            counts = char_counts(text)
            strong = counts["hiragana"] >= 1 or counts["fullwidth_katakana"] >= 2 or counts["punctuation"] >= 1
            if not strong:
                weak_count += 1
                if not include_weak:
                    continue
            offset = segment_start + match.start()
            end = segment_start + match.end()
            records.append({
                "index": len(records),
                "segment_index": segment_index,
                "offset": offset,
                "end": end,
                "byte_length": len(raw),
                "character_length": len(text),
                "text": text,
                "raw_hex": raw.hex(" "),
                "character_counts": counts,
                "confidence": "japanese_text_run" if strong else "weak_cp932_candidate",
                "context_before_hex": data[max(segment_start, offset - context_bytes):offset].hex(" "),
                "context_after_hex": data[end:min(segment_end, end + context_bytes)].hex(" "),
            })
    return records, weak_count

def load_inner_resources(workdir: Path) -> tuple[dict[str, Any], list[int]]:
    manifest_path = workdir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ids = [
        int(entry["id"]) for entry in manifest.get("entries", [])
        if entry.get("codec") == "lzss"
        and entry.get("decode_mode") == MODE_NAME
        and entry.get("inner_lzss", {}).get("format") == FORMAT_NAME
    ]
    if not ids:
        raise ValueError("manifest has no decoded inner-LZSS resources; run unpack_resource_lzss.py after the EPICA container unpack")
    return manifest, sorted(ids)

def dump_resources(workdir: Path, output_dir: Path, ids: list[int], include_weak: bool = False,
                   context_bytes: int = 8, encoding: str = "cp932") -> dict[str, Any]:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest, available_ids = load_inner_resources(workdir)
    entries = {int(entry["id"]): entry for entry in manifest["entries"]}
    absent = [rid for rid in ids if rid not in available_ids]
    if absent:
        raise ValueError("requested resources are not decoded inner-LZSS resources: " + ", ".join(map(str, absent)))
    rows = []
    total_runs = 0
    total_weak = 0
    for rid in ids:
        entry = entries[rid]
        path = workdir / entry["file"]
        data = path.read_bytes()
        meta = entry["inner_lzss"]
        boundaries = [int(value) for value in meta["segment_boundaries"]]
        if boundaries[-1] != len(data):
            raise ValueError(f"ID{rid:03d}: decoded size differs from final directory boundary")
        runs, weak_count = extract_text_runs(data, boundaries, encoding, include_weak, context_bytes)
        payload = {
            "format": "EPICA resource-LZSS Japanese text runs",
            "resource_id": rid,
            "source_file": path.name,
            "source_size": len(data),
            "source_sha256": sha256(data),
            "resource_lzss": meta,
            "text_encoding": encoding,
            "text_run_count": len(runs),
            "weak_candidates_count": weak_count,
            "include_weak": include_weak,
            "insertion_enabled": False,
            "note": "Strings are extracted from the decompressed resource payload, not the compressed LZSS token stream. Script command semantics and insertion remain unimplemented.",
            "records": runs,
        }
        (output_dir / f"{rid:04d}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with (output_dir / f"{rid:04d}.txt").open("w", encoding="utf-8", newline="") as handle:
            handle.write(f"ID{rid:03d} — decoded {len(data):,} bytes — SHA256 {sha256(data)}\n")
            handle.write(f"Header {meta['header_size']:#x}; segments {meta['segment_count']}; Japanese strings {len(runs):,}; weak CP932 candidates {weak_count:,}\n\n")
            last_segment = None
            for record in runs:
                if record["segment_index"] != last_segment:
                    last_segment = record["segment_index"]
                    handle.write(f"--- SEGMENT {last_segment} ---\n")
                handle.write(f"[{record['index']:05d}] 0x{record['offset']:06X}  {record['text']}\n")
        rows.append({
            "resource_id": rid,
            "decoded_size": len(data),
            "sha256": sha256(data),
            "header_size": meta["header_size"],
            "segments": meta["segment_count"],
            "japanese_text_runs": len(runs),
            "weak_cp932_candidates": weak_count,
            "first_text_offset": runs[0]["offset"] if runs else "",
            "first_text": runs[0]["text"] if runs else "",
        })
        total_runs += len(runs)
        total_weak += weak_count
        if runs:
            print(f"ID{rid:03d}: {len(runs):,} Japanese text runs; first_offset=0x{runs[0]['offset']:X}")
        else:
            print(f"ID{rid:03d}: no Japanese text runs")
    with (output_dir / "summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    result = {"resource_count": len(ids), "text_runs": total_runs, "weak_candidates": total_weak,
              "output_dir": str(output_dir), "resource_ids": ids}
    (output_dir / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: {len(ids)} decoded resources / {total_runs:,} Japanese strings -> {output_dir}")
    return result

def main() -> int:
    parser = argparse.ArgumentParser(description="Dump Japanese text from inner LZSS decompressed resources")
    parser.add_argument("--workdir", required=True, help="EPICA work directory after unpack_resource_lzss.py")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--start", type=lambda x: int(x, 0), default=481)
    parser.add_argument("--end", type=lambda x: int(x, 0), default=487)
    parser.add_argument("--all-resource-lzss", action="store_true", help="dump every resource in the verified inner-LZSS family")
    parser.add_argument("--include-weak", action="store_true", help="also include half-width/short CP932 candidates")
    parser.add_argument("--context-bytes", type=int, default=8)
    parser.add_argument("--encoding", default="cp932")
    args = parser.parse_args()
    try:
        _, available = load_inner_resources(Path(args.workdir))
        ids = available if args.all_resource_lzss else [rid for rid in available if args.start <= rid <= args.end]
        if not ids:
            raise ValueError("no inner-LZSS resources in requested range")
        dump_resources(Path(args.workdir), Path(args.output_dir), ids, args.include_weak, args.context_bytes, args.encoding)
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
