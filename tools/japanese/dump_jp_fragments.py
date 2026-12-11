#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only CP932 fragment dumper for mixed Japanese script/control resources.

Not a pointer-bank parser: it exposes candidate Japanese byte runs with exact
offsets and surrounding gaps. It never enables insertion or rewrites resources.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

JP_PUNCT = "「」『』（）！？。、…・〜ー"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def jp_counts(text: str) -> tuple[int, int, int, int]:
    hira = sum("\u3040" <= c <= "\u309f" for c in text)
    kata = sum("\u30a0" <= c <= "\u30ff" or "\uff61" <= c <= "\uff9f" for c in text)
    kanji = sum("\u3400" <= c <= "\u9fff" for c in text)
    punct = sum(text.count(c) for c in JP_PUNCT)
    return hira, kata, kanji, punct


def scan_cp932_fragments(data: bytes, encoding: str = "cp932", context_bytes: int = 12) -> dict[str, Any]:
    """Find strictly-decodable CP932 runs, including single-glyph candidates."""
    if context_bytes < 0 or context_bytes > 256:
        raise ValueError("context_bytes must be between 0 and 256")

    def token_at(offset: int) -> tuple[str, int] | None:
        value = data[offset]
        if 0x81 <= value <= 0x9F or 0xE0 <= value <= 0xFC:
            if offset + 1 < len(data):
                trail = data[offset + 1]
                if 0x40 <= trail <= 0x7E or 0x80 <= trail <= 0xFC:
                    return "double", offset + 2
            return None
        if 0xA1 <= value <= 0xDF:
            return "half", offset + 1
        return None

    matches: list[tuple[int, int, bytes, str, tuple[int, int, int, int], str]] = []
    pos = 0
    while pos < len(data):
        token = token_at(pos)
        if token is None:
            pos += 1
            continue
        kind, end = token
        start = pos
        pos = end
        while pos < len(data):
            next_token = token_at(pos)
            if next_token is None or next_token[0] != kind:
                break
            pos = next_token[1]
        raw = data[start:pos]
        try:
            text = raw.decode(encoding, errors="strict")
        except (UnicodeDecodeError, LookupError):
            continue
        counts = jp_counts(text)
        if sum(counts) == 0:
            continue
        matches.append((start, pos, raw, text, counts, kind))

    candidates: list[dict[str, Any]] = []
    previous_end = 0
    for index, (start, end, raw, text, counts, kind) in enumerate(matches):
        hira, kata, kanji, punct = counts
        jp_chars = hira + kata + kanji
        if kind == "half" or jp_chars < 2:
            quality = "weak_cp932_candidate"
        elif jp_chars >= 5 and (hira >= 1 or kata >= 1):
            quality = "likely_text_fragment"
        else:
            quality = "possible_text_fragment"
        candidates.append({
            "index": index,
            "offset": start,
            "end": end,
            "byte_length": end - start,
            "character_length": len(text),
            "text": text,
            "raw_hex": raw.hex(" "),
            "hiragana": hira,
            "katakana": kata,
            "kanji": kanji,
            "punctuation": punct,
            "japanese_characters": jp_chars,
            "quality": quality,
            "run_type": "halfwidth_kana" if kind == "half" else "double_byte_cp932",
            "gap_before_hex": data[previous_end:start].hex(" "),
            "context_before_hex": data[max(0, start - context_bytes):start].hex(" "),
            "context_after_hex": data[end:min(len(data), end + context_bytes)].hex(" "),
        })
        previous_end = end

    quality_counts = {
        label: sum(item["quality"] == label for item in candidates)
        for label in ("likely_text_fragment", "possible_text_fragment", "weak_cp932_candidate")
    }
    return {
        "format": "cp932-fragment-script-resource",
        "encoding": encoding,
        "source_size": len(data),
        "source_sha256": sha256(data),
        "all_cp932_candidate_runs": len(candidates),
        "quality_counts": quality_counts,
        "context_bytes": context_bytes,
        "all_candidates": candidates,
        "trailing_gap_hex": data[previous_end:].hex(" "),
        "insertion_enabled": False,
        "note": (
            "Read-only CP932 candidates from a mixed script/control stream. "
            "These are not validated dialogue records; do not merge or insert "
            "until the command grammar is understood."
        ),
    }


def dump_range(
    workdir: Path,
    output_dir: Path,
    start: int = 481,
    end: int = 487,
    encoding: str = "cp932",
    context_bytes: int = 12,
    include_weak: bool = False,
) -> int:
    if start < 0 or end < start:
        raise ValueError("invalid resource range")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    total_candidates = 0
    total_exported = 0
    for rid in range(start, end + 1):
        source = workdir / "resources" / f"{rid:04d}.bin"
        if not source.is_file():
            raise FileNotFoundError(f"resource ID{rid:03d} not found: {source}")
        data = source.read_bytes()
        dump = scan_cp932_fragments(data, encoding, context_bytes)
        all_candidates = dump.pop("all_candidates")
        exported = all_candidates if include_weak else [
            item for item in all_candidates if item["quality"] != "weak_cp932_candidate"
        ]

        # Include every skipped/structural byte in the gap before the next
        # exported run; exported runs plus gaps reconstruct the original file.
        previous_end = 0
        for item in exported:
            item["gap_before_hex"] = data[previous_end:item["offset"]].hex(" ")
            previous_end = item["end"]

        dump.update({
            "resource_id": rid,
            "source_file": source.name,
            "fragment_count": len(exported),
            "weak_candidates_omitted": 0 if include_weak else dump["quality_counts"]["weak_cp932_candidate"],
            "include_weak_candidates": include_weak,
            "exported_quality_counts": {
                label: sum(item["quality"] == label for item in exported)
                for label in ("likely_text_fragment", "possible_text_fragment", "weak_cp932_candidate")
            },
            "fragments": exported,
            "trailing_gap_hex": data[previous_end:].hex(" "),
        })
        (output_dir / f"{rid:04d}.json").write_text(
            json.dumps(dump, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        with (output_dir / f"{rid:04d}.txt").open("w", encoding="utf-8", newline="") as handle:
            handle.write(f"ID{rid:03d}  {len(data):,} bytes  SHA256={dump['source_sha256']}\n")
            handle.write(
                f"Exported={len(exported):,}/{len(all_candidates):,}; "
                f"quality={dump['exported_quality_counts']}; "
                f"weak omitted={dump['weak_candidates_omitted']:,}\n"
            )
            handle.write("READ-ONLY: CP932 candidates, not validated dialogue records.\n\n")
            for item in exported:
                handle.write(
                    f"[{item['index']:05d}] 0x{item['offset']:06X}-0x{item['end']:06X} "
                    f"{item['quality']} jp={item['japanese_characters']}\n"
                )
                handle.write(f"TEXT: {item['text']}\n")
                handle.write(f"RAW:  {item['raw_hex']}\n")
                handle.write(f"GAP_BEFORE: {item['gap_before_hex']}\n")
                handle.write(
                    f"CTX: [{item['context_before_hex']}] <TEXT> [{item['context_after_hex']}]\n\n"
                )
            handle.write(f"TRAILING_GAP: {dump['trailing_gap_hex']}\n")

        rows.append({
            "resource_id": rid,
            "source_size": len(data),
            "sha256": dump["source_sha256"],
            "all_cp932_candidate_runs": len(all_candidates),
            "exported_fragments": len(exported),
            "weak_candidates_omitted": dump["weak_candidates_omitted"],
            **dump["quality_counts"],
        })
        total_candidates += len(all_candidates)
        total_exported += len(exported)
        print(
            f"ID{rid:03d}: exported {len(exported):,}/{len(all_candidates):,}; "
            f"likely={dump['quality_counts']['likely_text_fragment']:,}, "
            f"possible={dump['quality_counts']['possible_text_fragment']:,}, "
            f"weak={dump['quality_counts']['weak_cp932_candidate']:,}"
        )

    with (output_dir / "summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(
        f"PASS: {len(rows)} resources; exported {total_exported:,} fragments "
        f"from {total_candidates:,} candidates -> {output_dir}"
    )
    print("NOTE: read-only fragments; no records are editable and no insertion is implemented.")
    return total_exported


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Dump CP932 fragments from mixed Japanese script/control resources"
    )
    parser.add_argument("--workdir", required=True, help="EPICA work directory from epica_tool.py unpack")
    parser.add_argument("--output-dir", required=True, help="new/empty output directory")
    parser.add_argument("--start", type=lambda value: int(value, 0), default=481)
    parser.add_argument("--end", type=lambda value: int(value, 0), default=487)
    parser.add_argument("--encoding", default="cp932")
    parser.add_argument("--context-bytes", type=int, default=12)
    parser.add_argument("--include-weak", action="store_true", help="include all one-character and half-width candidates")
    args = parser.parse_args()
    try:
        dump_range(
            Path(args.workdir), Path(args.output_dir),
            args.start, args.end, args.encoding, args.context_bytes, args.include_weak
        )
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
