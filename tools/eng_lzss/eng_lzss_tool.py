#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only decoder/dumper for the alternate ENG LZSS resource set.

Expanded size is the final outer-directory boundary at decoded +0x24.
Segment 0 contains an LE16 pointer table and NUL-terminated byte strings.
The glyph map is unknown, so output preserves bytes and insertion is disabled.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
from typing import Any

WINDOW_SIZE = 0x400
WINDOW_MASK = WINDOW_SIZE - 1
INITIAL_WRITE_POS = 0x3BE
MIN_MATCH = 3
ALLOWED_ZERO_TAIL_IDS = {494, 506}
FILE_RE = re.compile(r"^file_(\d{4})\.lzss$", re.IGNORECASE)
DEC_RE = re.compile(r"^file_(\d{4})\.dec$", re.IGNORECASE)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_u16(data: bytes, off: int) -> int:
    if off < 0 or off + 2 > len(data):
        raise ValueError(f"LE16 outside data at {off:#x}")
    return struct.unpack_from("<H", data, off)[0]


def read_u32(data: bytes, off: int) -> int:
    if off < 0 or off + 4 > len(data):
        raise ValueError(f"LE32 outside data at {off:#x}")
    return struct.unpack_from("<I", data, off)[0]


def lzss_decode(src: bytes, expected_size: int) -> tuple[bytes, int]:
    if not 0 <= expected_size <= 0x10000000:
        raise ValueError(f"unreasonable decoded size: {expected_size:#x}")
    window = bytearray(WINDOW_SIZE)
    write_pos = INITIAL_WRITE_POS
    ip = 0
    out = bytearray()
    flags = 0
    bits_left = 0

    def need(n: int, what: str) -> None:
        if ip + n > len(src):
            raise EOFError(f"truncated LZSS {what} at {ip:#x}")

    while len(out) < expected_size:
        if bits_left == 0:
            need(1, "flag byte")
            flags = src[ip]
            ip += 1
            bits_left = 8
        is_ref = flags & 1
        flags >>= 1
        bits_left -= 1
        if not is_ref:
            need(1, "literal")
            value = src[ip]
            ip += 1
            out.append(value)
            window[write_pos] = value
            write_pos = (write_pos + 1) & WINDOW_MASK
            continue
        need(2, "back-reference")
        lo, hi_len = src[ip], src[ip + 1]
        ip += 2
        read_pos = lo | ((hi_len & 0xC0) << 2)
        length = min((hi_len & 0x3F) + MIN_MATCH, expected_size - len(out))
        for _ in range(length):
            value = window[read_pos]
            read_pos = (read_pos + 1) & WINDOW_MASK
            out.append(value)
            window[write_pos] = value
            write_pos = (write_pos + 1) & WINDOW_MASK
    return bytes(out), ip


def parse_outer(prefix: bytes, size: int) -> list[int]:
    directory_bytes = read_u32(prefix, 0)
    if directory_bytes != 0x28:
        raise ValueError(f"unexpected outer directory size {directory_bytes:#x}")
    offsets = list(struct.unpack_from("<9I", prefix, 4))
    if offsets[0] < directory_bytes or offsets != sorted(offsets) or len(set(offsets)) != 9:
        raise ValueError("invalid outer segment boundaries")
    if offsets[-1] != size or any(x > size for x in offsets):
        raise ValueError("final outer boundary does not match decoded size")
    return offsets


def decode_resource(resource_id: int, compressed: bytes) -> tuple[bytes, bytes, list[int]]:
    prefix, _ = lzss_decode(compressed, 0x28)
    decoded_size = read_u32(prefix, 0x24)
    if decoded_size < 0x28:
        raise ValueError(f"invalid +0x24 decoded-size field: {decoded_size:#x}")
    offsets = parse_outer(prefix, decoded_size)
    decoded, consumed = lzss_decode(compressed, decoded_size)
    tail = compressed[consumed:]
    if tail and (resource_id not in ALLOWED_ZERO_TAIL_IDS or tail != b"\x00"):
        raise ValueError(f"unexpected compressed tail for ID{resource_id:03d}: {tail.hex(' ')}")
    if offsets[-1] != len(decoded):
        raise RuntimeError("decoded EOF differs from final outer segment boundary")
    return decoded, tail, offsets


def parse_nested_text_bank(data: bytes) -> dict[str, Any]:
    if len(data) < 0x28:
        raise ValueError("resource is too short for the outer directory")
    offsets = parse_outer(data[:0x28], len(data))
    segment0 = data[offsets[0]:offsets[1]]
    table_size = read_u16(segment0, 0)
    if table_size < 2 or table_size & 1 or table_size > len(segment0):
        raise ValueError(f"invalid LE16 pointer table size {table_size:#x}")
    count = table_size // 2
    ptrs = list(struct.unpack_from("<" + "H" * count, segment0, 0))
    if ptrs[0] != table_size or ptrs != sorted(ptrs) or len(set(ptrs)) != len(ptrs):
        raise ValueError("invalid LE16 pointer sequence")
    if any(p < table_size or p >= len(segment0) for p in ptrs):
        raise ValueError("LE16 pointer outside segment 0")

    records = []
    all_ascii = True
    for index, start in enumerate(ptrs):
        end = ptrs[index + 1] if index + 1 < count else len(segment0)
        raw = segment0[start:end]
        nul = raw.find(b"\x00")
        if nul < 0:
            raise ValueError(f"record {index} has no NUL terminator")
        text_bytes = raw[:nul]
        is_ascii = all(b < 0x80 for b in text_bytes)
        all_ascii = all_ascii and is_ascii
        text = text_bytes.decode("latin-1")  # byte-preserving view; not glyph decoding
        records.append({
            "index": index,
            "relative_offset": start,
            "original_end": end,
            "text": text,
            "translation": text,
            "text_is_ascii": is_ascii,
            "raw_text_hex": text_bytes.hex(" "),
            "suffix_hex": raw[nul:].hex(" "),
        })
    return {
        "format": "alternate-eng-nested-le32-le16-byte-bank",
        "outer_offsets": offsets,
        "segment_count": len(offsets) - 1,
        "pointer_count": count,
        "table_size": table_size,
        "source_size": len(data),
        "source_sha256": sha256(data),
        "all_text_ascii": all_ascii,
        "text_encoding_note": "Latin-1 byte-preserving view only; actual font/glyph map is unverified.",
        "records": records,
    }


def prepare_output(path: Path, force: bool) -> None:
    if path.exists() and any(path.iterdir()) and not force:
        raise FileExistsError(f"output directory is not empty: {path} (use --force)")
    path.mkdir(parents=True, exist_ok=True)


def cmd_decode(args: argparse.Namespace) -> int:
    source = Path(args.input_dir)
    output = Path(args.output_dir)
    reference = Path(args.reference_dir) if args.reference_dir else None
    prepare_output(output, args.force)
    files = []
    for path in sorted(source.glob("file_*.lzss")):
        m = FILE_RE.match(path.name)
        if m:
            files.append((int(m.group(1)), path))
    if not files:
        raise FileNotFoundError(f"no file_####.lzss files in {source}")

    entries = []
    for rid, path in files:
        compressed = path.read_bytes()
        decoded, tail, offsets = decode_resource(rid, compressed)
        parsed = parse_nested_text_bank(decoded)
        ref_path = reference / f"file_{rid:04d}.dec" if reference else None
        ref_match = None
        if ref_path and ref_path.is_file():
            ref_match = ref_path.read_bytes() == decoded
            if not ref_match:
                raise ValueError(f"ID{rid:03d}: output differs from reference {ref_path}")
        decoded_name = f"file_{rid:04d}.dec"
        (output / decoded_name).write_bytes(decoded)
        tail_name = None
        if tail:
            tail_name = f"file_{rid:04d}.tail.bin"
            (output / tail_name).write_bytes(tail)
        entries.append({
            "resource_id": rid,
            "input_file": path.name,
            "compressed_size": len(compressed),
            "compressed_sha256": sha256(compressed),
            "decoded_file": decoded_name,
            "decoded_size": len(decoded),
            "decoded_sha256": sha256(decoded),
            "decode_size_source": "LE32 at decompressed +0x24",
            "outer_offsets": offsets,
            "compressed_bytes_consumed": len(compressed) - len(tail),
            "tail_file": tail_name,
            "tail_size": len(tail),
            "reference_match": ref_match,
            "text_record_count": parsed["pointer_count"],
        })
        print(f"ID{rid:03d}: {len(compressed):,} -> {len(decoded):,} bytes; {parsed['pointer_count']} records; tail={len(tail)}")

    manifest = {
        "format": "alternate ENG LZSS resource set",
        "source_directory": str(source.resolve()),
        "reference_directory": str(reference.resolve()) if reference else None,
        "resource_count": len(entries),
        "entries": entries,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: decoded {len(entries)} resources -> {output}")
    return 0


def cmd_dump(args: argparse.Namespace) -> int:
    source = Path(args.input_dir)
    output = Path(args.output_dir)
    prepare_output(output, args.force)
    files = []
    for path in sorted(source.glob("file_*.dec")):
        m = DEC_RE.match(path.name)
        if m:
            files.append((int(m.group(1)), path))
    if not files:
        raise FileNotFoundError(f"no file_####.dec files in {source}")

    summary = []
    total_records = 0
    for rid, path in files:
        data = path.read_bytes()
        dump = parse_nested_text_bank(data)
        dump.update({
            "resource_id": rid,
            "source_file": path.name,
            "insertion_enabled": False,
            "insertion_note": "Disabled until the font/glyph mapping is established.",
        })
        json_path = output / f"file_{rid:04d}.json"
        json_path.write_text(json.dumps(dump, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with (output / f"file_{rid:04d}.txt").open("w", encoding="utf-8", newline="") as handle:
            for rec in dump["records"]:
                handle.write(f"[{rec['index']:03d}] @0x{rec['relative_offset']:04X}\n{rec['text']}\n\n")
        count = dump["pointer_count"]
        total_records += count
        summary.append({
            "resource_id": rid,
            "records": count,
            "segments": dump["segment_count"],
            "source_size": len(data),
            "all_text_ascii": dump["all_text_ascii"],
            "sha256": dump["source_sha256"],
        })
        print(f"ID{rid:03d}: {count} records -> {json_path.name}")

    with (output / "summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f"PASS: {len(files)} resources / {total_records} records -> {output}")
    print("NOTE: byte-preserving view only; semantic glyph conversion and insertion are disabled.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Alternate ENG LZSS resource decoder and text dumper")
    sub = parser.add_subparsers(dest="command", required=True)
    dec = sub.add_parser("decode", help="decode .lzss files using the expanded-size field at +0x24")
    dec.add_argument("input_dir")
    dec.add_argument("-o", "--output-dir", required=True)
    dec.add_argument("--reference-dir")
    dec.add_argument("--force", action="store_true")
    dec.set_defaults(func=cmd_decode)
    dump = sub.add_parser("dump", help="dump nested LE16 records from decoded .dec files")
    dump.add_argument("input_dir")
    dump.add_argument("-o", "--output-dir", required=True)
    dump.add_argument("--force", action="store_true")
    dump.set_defaults(func=cmd_dump)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
