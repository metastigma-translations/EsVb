#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Japanese text inventory and pointer-aware dumper/inserter for EsVb.

Implemented format profile (verified on EPICA.BIN resource IDs 357-408):
  u16be pointer table at file offset 0; first pointer == table byte length;
  each pointed record = one opaque prefix byte + CP932 NUL-terminated text
  + original suffix/padding up to the next pointer.

Also supports the verified event BE16 bank family (IDs 120-175) and nested
LE32/LE16 text banks (26 verified resources). Unknown families remain read-only.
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

VERSION = "0.4.1"
TOKEN = rb"(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]|[\xa1-\xdf])"
RUN_RE = re.compile(TOKEN + rb"{2,}")
JP_PUNCT = "「」『』（）！？。、…・〜ー"

# Manually checked high-confidence EPICA text-bearing resource groups.
CONFIRMED_IDS = (
    set(range(0, 4))
    | set(range(120, 176))
    | set(range(357, 409))
    | {
        413, 415, 417, 416, 418, 480, 488, 489, 492, 494, 505, 509, 510, 520,
        527, 528, 533, 534, 535, 537, 538, 539, 542, 543, 551,
        565, 570, 573, 575, 580, 584,
    }
)
# Text fragments are present but mixed with event/control bytes or custom tokens.
FRAGMENTARY_IDS = (
    set(range(481, 590))
    | set(range(590, 700))
    | {555}
) - CONFIRMED_IDS

NOTES: dict[int, str] = {
    0: "Shop/item/message strings; CP932 NUL-separated pool. Pointer/index ownership not yet mapped.",
    1: "System/UI/debug labels; contains Japanese strings and 32-bit runtime-address-looking values.",
    2: "Sound/settings UI, speed labels and track titles; contains pointer-like fields.",
    3: "Terrain/map labels and kana chart; BE16-looking offset structures present.",
    120: "Story/dialogue event bank; internal header/offset grammar not yet fully mapped.",
    357: "Battle voice/text bank; verified 68-entry BE16 pointer table and prefixed CP932 records.",
    413: "Mixed binary resource with several coherent stage-title strings; rest is not safely classified as text.",
    415: "Mixed binary resource with several coherent stage-title strings; rest is not safely classified as text.",
    417: "Mixed binary resource with several coherent stage-title strings; rest is not safely classified as text.",
    416: "Tutorial/help text (Router character).",
    418: "Story/dialogue block; readable Japanese lines mixed with non-text data.",
    480: "Staff-roll labels/titles.",
    488: "Story block; LE32 count + file-relative block-offset directory; nested command grammar open.",
    542: "Story block; LE32 count + file-relative block-offset directory; nested command grammar open.",
    555: "Custom/script-like structure; text candidates are fragmented and not yet safely editable.",
    590: "Scenario/event stream family; Japanese fragments mixed with control/encoded bytes; parser required.",
    599: "Scenario/event stream family; Japanese fragments mixed with control/encoded bytes; parser required.",
}


# EPICA custom CP932 marker slots: keep ordinary punctuation in JSON; emit hidden 0x84 pairs.
CUSTOM_GAME_TEXT_BYTES = {
    " ": bytes.fromhex("84 9F"),
    ",": bytes.fromhex("84 A0"),
    ".": bytes.fromhex("84 A1"),
    "・": bytes.fromhex("84 A2"),
    ":": bytes.fromhex("84 A3"),
    ";": bytes.fromhex("84 A4"),
    "?": bytes.fromhex("84 A5"),
    "!": bytes.fromhex("84 A6"),
    "/": bytes.fromhex("84 A7"),
    "…": bytes.fromhex("84 A8"),
    "(": bytes.fromhex("84 A9"),
    ")": bytes.fromhex("84 AA"),
    "«": bytes.fromhex("84 AB"),
    "»": bytes.fromhex("84 AC"),
    "「": bytes.fromhex("84 AD"),
    "」": bytes.fromhex("84 AE"),
    "『": bytes.fromhex("84 AF"),
    "』": bytes.fromhex("84 B0"),
    "+": bytes.fromhex("84 B1"),
    "-": bytes.fromhex("84 B2"),
    "%": bytes.fromhex("84 B3"),
    "—": bytes.fromhex("84 B4"),
}


def encode_game_text(text: str, encoding: str = "cp932") -> bytes:
    """Encode the 22 custom punctuation slots as raw CP932 0x84 marker pairs."""
    import codecs
    value = str(text)
    if codecs.lookup(encoding).name != "cp932":
        return value.encode(encoding, errors="strict")
    encoded = bytearray()
    plain = []
    for char in value:
        marker = CUSTOM_GAME_TEXT_BYTES.get(char)
        if marker is None:
            plain.append(char)
            continue
        if plain:
            encoded.extend("".join(plain).encode(encoding, errors="strict"))
            plain.clear()
        encoded.extend(marker)
    if plain:
        encoded.extend("".join(plain).encode(encoding, errors="strict"))
    return bytes(encoded)


def decode_game_text(data: bytes, encoding: str = "cp932") -> str:
    """Decode game bytes and restore ordinary punctuation from private CP932 slots."""
    import codecs
    if codecs.lookup(encoding).name != "cp932":
        return data.decode(encoding, errors="strict")
    reverse = {
        marker.decode(encoding, errors="strict"): char
        for char, marker in CUSTOM_GAME_TEXT_BYTES.items()
    }
    decoded = data.decode(encoding, errors="strict")
    return "".join(reverse.get(char, char) for char in decoded)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def jp_counts(text: str) -> tuple[int, int, int, int]:
    hira = sum("\u3040" <= c <= "\u309f" for c in text)
    kata = sum("\u30a0" <= c <= "\u30ff" or "\uff61" <= c <= "\uff9f" for c in text)
    kanji = sum("\u3400" <= c <= "\u9fff" for c in text)
    punct = sum(text.count(c) for c in JP_PUNCT)
    return hira, kata, kanji, punct


def strict_runs(data: bytes, encoding: str = "cp932") -> list[dict[str, Any]]:
    """Return strictly decodable Japanese runs and byte offsets."""
    out: list[dict[str, Any]] = []
    for match in RUN_RE.finditer(data):
        raw = match.group()
        try:
            text = decode_game_text(raw, encoding)
        except (UnicodeDecodeError, LookupError):
            continue
        hira, kata, kanji, punct = jp_counts(text)
        jp = hira + kata + kanji
        if jp < 2 or not (hira >= 1 or kata >= 2 or punct >= 1):
            continue
        out.append({
            "offset": match.start(), "end": match.end(), "byte_length": len(raw),
            "text": text, "raw_hex": raw.hex(" "),
            "hiragana": hira, "katakana": kata, "kanji": kanji, "punctuation": punct,
        })
    return out


def classify_epica_id(rid: int, runs: list[dict[str, Any]]) -> tuple[str, str, int]:
    phrase_runs = 0
    for run in runs:
        t = run["text"]
        h, k, c, p = jp_counts(t)
        if len(t) >= 6 and h >= 3 and (c >= 1 or p >= 1):
            phrase_runs += 1
    if rid in CONFIRMED_IDS:
        return "confirmed", NOTES.get(rid, "Manually checked readable Japanese text."), phrase_runs
    if rid in FRAGMENTARY_IDS:
        return "fragmentary_candidate", NOTES.get(rid, "Japanese fragments detected; may be mixed with event/control bytes."), phrase_runs
    if phrase_runs >= 3:
        return "review_candidate", "At least three phrase-like CP932 runs; manually review before translation.", phrase_runs
    if runs:
        return "low_confidence", "Sparse CP932-like runs; could be binary false positives.", phrase_runs
    return "none", "No Japanese text candidates detected by the CP932 scanner.", phrase_runs


def load_manifest(workdir: Path) -> dict[str, Any]:
    p = workdir / "manifest.json"
    if not p.exists():
        raise FileNotFoundError(f"manifest not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def cmd_scan(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir)
    manifest = load_manifest(workdir)
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    detailed: list[dict[str, Any]] = []
    for entry in manifest["entries"]:
        rid = int(entry["id"])
        p = workdir / entry["file"]
        if not p.exists():
            continue
        data = p.read_bytes()
        runs = strict_runs(data, args.encoding)
        category, note, phrase_runs = classify_epica_id(rid, runs)
        hira = sum(x["hiragana"] for x in runs)
        kata = sum(x["katakana"] for x in runs)
        kanji = sum(x["kanji"] for x in runs)
        punct = sum(x["punctuation"] for x in runs)
        rows.append({
            "resource_id": rid,
            "file": entry["file"],
            "outer_codec": entry.get("codec", "unknown"),
            "stored_size": entry.get("stored_size", ""),
            "decoded_size": len(data),
            "classification": category,
            "phrase_like_runs": phrase_runs,
            "japanese_runs": len(runs),
            "hiragana": hira, "katakana": kata, "kanji": kanji, "punctuation": punct,
            "sha256": sha256(data), "note": note,
        })
        if category != "none":
            item = {
                "resource_id": rid, "classification": category,
                "outer_codec": entry.get("codec", "unknown"),
                "size": len(data), "sha256": sha256(data),
                "phrase_like_runs": phrase_runs, "japanese_runs": len(runs),
                "note": note,
            }
            if args.include_runs:
                item["runs"] = runs
            detailed.append(item)
    csv_path = outdir / "epica_japanese_inventory.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        fields = list(rows[0].keys()) if rows else ["resource_id"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(rows)
    json_name = "epica_japanese_runs.json" if args.include_runs else "epica_japanese_summary.json"
    json_path = outdir / json_name
    json_path.write_text(json.dumps(detailed, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Scanned {len(rows)} EPICA resources")
    print(f"Inventory: {csv_path}")
    if args.include_runs:
        print(f"Detailed text runs: {json_path}")
    else:
        print(f"Compact resource summary: {json_path}")
        print("Use --include-runs to export every individual candidate run (can be very large).")
    for cat in ("confirmed", "fragmentary_candidate", "review_candidate", "low_confidence"):
        ids = [str(x["resource_id"]) for x in rows if x["classification"] == cat]
        if ids:
            print(f"{cat}: {', '.join(ids)}")
    return 0


def parse_be16_prefixed_bank(data: bytes, encoding: str = "cp932") -> dict[str, Any]:
    """Validate the known 68-record (or same-layout) BE16 pointer-table format."""
    if len(data) < 4:
        raise ValueError("resource too short for BE16 pointer table")
    first_ptr = struct.unpack_from(">H", data, 0)[0]
    if first_ptr == 0 or first_ptr & 1:
        raise ValueError(f"invalid first pointer/table size: {first_ptr:#x}")
    count = first_ptr // 2
    if count < 2 or first_ptr > len(data):
        raise ValueError(f"implausible pointer count/table size: {count}")
    ptrs = list(struct.unpack_from(">" + "H" * count, data, 0))
    if ptrs[0] != first_ptr:
        raise ValueError("first pointer does not equal pointer table byte length")
    if ptrs != sorted(ptrs) or len(set(ptrs)) != len(ptrs):
        raise ValueError("pointer table is not strictly increasing")
    if any(p < first_ptr or p >= len(data) for p in ptrs):
        raise ValueError("pointer points outside record area")
    records = []
    for idx, start in enumerate(ptrs):
        end = ptrs[idx + 1] if idx + 1 < len(ptrs) else len(data)
        raw_record = data[start:end]
        if len(raw_record) < 2:
            raise ValueError(f"record {idx}: too short")
        nul = raw_record.find(b"\x00", 1)
        if nul < 0:
            raise ValueError(f"record {idx}: missing NUL terminator")
        raw_text = raw_record[1:nul]
        try:
            text = decode_game_text(raw_text, encoding)
        except UnicodeDecodeError as exc:
            raise ValueError(f"record {idx}: cannot decode as {encoding} at byte {exc.start}") from exc
        # All original bytes from the first NUL through the next pointer are retained.
        suffix = raw_record[nul:]
        records.append({
            "index": idx, "original_offset": start, "original_end": end,
            "prefix_hex": raw_record[:1].hex(), "text": text,
            "raw_text_hex": raw_text.hex(), "suffix_hex": suffix.hex(),
        })
    return {"format": "be16-prefixed-text-bank", "pointer_endian": "big",
            "pointer_width": 2, "pointer_count": count, "table_size": first_ptr,
            "encoding": encoding, "source_size": len(data), "source_sha256": sha256(data),
            "records": records}


def cmd_validate_be16(args: argparse.Namespace) -> int:
    work = Path(args.workdir)
    ids = list(range(args.start, args.end + 1))
    failures = []
    for rid in ids:
        p = work / "resources" / f"{rid:04d}.bin"
        if not p.exists():
            failures.append((rid, "missing")); continue
        try:
            parsed = parse_be16_prefixed_bank(p.read_bytes(), args.encoding)
            print(f"OK ID{rid:03d}: {parsed['pointer_count']} BE16 pointers, {parsed['source_size']:#x} bytes")
        except Exception as exc:
            failures.append((rid, str(exc)))
    if failures:
        print("FAILURES:")
        for rid, msg in failures: print(f"  ID{rid:03d}: {msg}")
        return 2
    print(f"PASS: {len(ids)} banks validated")
    return 0


def initialize_translation_fields(dump: dict[str, Any]) -> dict[str, Any]:
    """Expose an editable translation value for every supported text record.

    Event banks also contain empty/locked records; those must remain immutable
    and therefore intentionally do not receive a translation field.
    """
    records = dump.get("records", [])
    if not isinstance(records, list):
        raise ValueError("dump records must be a list")
    for record in records:
        if not isinstance(record, dict) or "text" not in record:
            continue
        if record.get("status", "editable") != "editable":
            continue
        record.setdefault("translation", record.get("text", ""))
    return dump


def cmd_dump_be16(args: argparse.Namespace) -> int:
    data = Path(args.input).read_bytes()
    result = initialize_translation_fields(parse_be16_prefixed_bank(data, args.encoding))
    result["resource_id"] = args.resource_id
    result["source_file"] = str(Path(args.input).name)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Dumped {len(result['records'])} records to {args.output}")
    return 0


def cmd_dump_be16_range(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir)
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    dumped = 0
    for rid in range(args.start, args.end + 1):
        source = workdir / "resources" / f"{rid:04d}.bin"
        if not source.is_file():
            raise FileNotFoundError(f"resource {rid} is missing: {source}")
        data = source.read_bytes()
        result = initialize_translation_fields(parse_be16_prefixed_bank(data, args.encoding))
        result["resource_id"] = rid
        result["source_file"] = source.name
        target = outdir / f"{rid:04d}.json"
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"ID{rid:03d}: {len(result['records'])} records -> {target}")
        dumped += 1
    print(f"Dumped {dumped} banks to {outdir}")
    return 0


def build_be16_prefixed_bank(dump: dict[str, Any], encoding: str = "cp932") -> bytes:
    if dump.get("format") != "be16-prefixed-text-bank":
        raise ValueError("unsupported dump format; expected be16-prefixed-text-bank")
    records = dump.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("dump has no records")
    count = int(dump.get("pointer_count", len(records)))
    if len(records) != count:
        raise ValueError(f"record count changed ({len(records)} != {count}); table shape is fixed")
    table_size = count * 2
    payloads: list[bytes] = []
    offsets: list[int] = []
    cursor = table_size
    for rec in records:
        prefix = bytes.fromhex(rec["prefix_hex"])
        suffix = bytes.fromhex(rec["suffix_hex"])
        if len(prefix) != 1:
            raise ValueError(f"record {rec.get('index')}: prefix must remain one byte")
        value = rec.get("translation")
        if value is None:
            value = rec.get("text", "")
        text = str(value)
        try:
            encoded = encode_game_text(text, encoding)
        except UnicodeEncodeError as exc:
            raise ValueError(f"record {rec.get('index')}: cannot encode with {encoding}: {exc}") from exc
        if b"\x00" in encoded:
            raise ValueError(f"record {rec.get('index')}: embedded NUL is not allowed")
        if not suffix or suffix[0] != 0:
            raise ValueError(f"record {rec.get('index')}: original suffix must begin with NUL")
        offsets.append(cursor)
        payload = prefix + encoded + suffix
        payloads.append(payload)
        cursor += len(payload)
    if cursor > 0x10000:
        raise ValueError(f"BE16 offsets overflow 0xFFFF: output size {cursor:#x}")
    table = b"".join(struct.pack(">H", off) for off in offsets)
    out = table + b"".join(payloads)
    # Validate that rebuilt pointers and strings are internally consistent.
    checked = parse_be16_prefixed_bank(out, encoding)
    if len(checked["records"]) != count:
        raise RuntimeError("rebuilt pointer table validation failed")
    return out


def cmd_insert_be16(args: argparse.Namespace) -> int:
    dump = json.loads(Path(args.dump).read_text(encoding="utf-8"))
    out = build_be16_prefixed_bank(dump, args.encoding)
    Path(args.output).write_bytes(out)
    print(f"Built {len(out):,} bytes -> {args.output}")
    print(f"Original size: {dump['source_size']:,}; new size: {len(out):,}; pointer count: {dump['pointer_count']}")
    print(f"SHA-256: {sha256(out)}")
    return 0


def cmd_insert_be16_range(args: argparse.Namespace) -> int:
    return insert_range(
        Path(args.workdir), Path(args.dump_dir), Path(args.output_workdir),
        list(range(args.start, args.end + 1)), "be16", args.encoding,
    )

def cmd_verify_be16(args: argparse.Namespace) -> int:
    a = Path(args.original).read_bytes(); b = Path(args.rebuilt).read_bytes()
    p = parse_be16_prefixed_bank(a, args.encoding)
    q = parse_be16_prefixed_bank(b, args.encoding)
    if p["pointer_count"] != q["pointer_count"]:
        raise ValueError("pointer count changed")
    changed = []
    for x, y in zip(p["records"], q["records"]):
        if x["text"] != y["text"]: changed.append(x["index"])
    print(f"Original: {len(a):,} bytes; rebuilt: {len(b):,} bytes")
    print(f"Pointers: {p['pointer_count']} (BE16, resource-relative); changed text records: {len(changed)}")
    print("Changed indices:", ", ".join(map(str, changed)) if changed else "(none)")
    print("Byte-identical:", "YES" if a == b else "NO")
    return 0



# --- Verified format B: event blocks with a BE16 pointer table ---

def parse_event_be16_bank(data: bytes, encoding: str = "cp932") -> dict[str, Any]:
    """Parse the ID120-175 event bank; malformed blocks are preserved as locked."""
    if len(data) < 6:
        raise ValueError("event bank too short")
    marker, table_base = struct.unpack_from(">HH", data, 0)
    if marker != 0x0004:
        raise ValueError(f"unexpected event header marker: {marker:#06x}")
    if table_base < 4 or table_base + 2 > len(data):
        raise ValueError(f"invalid event pointer-table base: {table_base:#x}")
    table_size = struct.unpack_from(">H", data, table_base)[0]
    if table_size < 2 or table_size & 1 or table_base + table_size > len(data):
        raise ValueError(f"invalid event pointer-table size: {table_size:#x}")
    count = table_size // 2
    ptrs = list(struct.unpack_from(">" + "H" * count, data, table_base))
    if ptrs[0] != table_size:
        raise ValueError("event first pointer does not equal pointer-table byte length")
    if ptrs != sorted(ptrs):
        raise ValueError("event pointers are not nondecreasing")
    limit = len(data) - table_base
    if any(v < table_size or v > limit for v in ptrs):
        raise ValueError("event pointer outside resource data")

    records: list[dict[str, Any]] = []
    stats = {"editable": 0, "empty": 0, "locked": 0}
    for idx, rel_start in enumerate(ptrs):
        rel_end = ptrs[idx + 1] if idx + 1 < count else limit
        if rel_end < rel_start:
            raise ValueError(f"event block {idx}: end precedes start")
        raw = data[table_base + rel_start:table_base + rel_end]
        rec: dict[str, Any] = {
            "index": idx, "relative_offset": rel_start,
            "original_offset": table_base + rel_start,
            "original_end": table_base + rel_end,
            "raw_hex": raw.hex(),
        }
        if not raw:
            rec.update({"status": "empty", "prefix_hex": "", "text": "", "suffix_hex": ""})
            stats["empty"] += 1
        elif len(raw) == 1 and raw == b"\x00":
            rec.update({"status": "locked", "lock_reason": "single-NUL anomaly", "prefix_hex": "", "text": "", "suffix_hex": ""})
            stats["locked"] += 1
        elif len(raw) < 4:
            rec.update({"status": "locked", "lock_reason": "block shorter than 3-byte prefix plus terminator", "prefix_hex": "", "text": "", "suffix_hex": ""})
            stats["locked"] += 1
        else:
            # The next BE16 pointer is the authoritative end of this block.
            # A NUL terminator is common, but not mandatory: ID120 block 9 is
            # a valid CP932 string which occupies its complete pointer range.
            nul = raw.find(b"\x00", 3)
            has_terminator = nul >= 0
            raw_text = raw[3:nul] if has_terminator else raw[3:]
            try:
                text_value = decode_game_text(raw_text, encoding)
            except UnicodeDecodeError as exc:
                reason = (f"{encoding} decode error at byte {exc.start}" if has_terminator
                          else f"unterminated block is not valid {encoding} text (decode error at byte {exc.start})")
                rec.update({"status": "locked", "lock_reason": reason, "prefix_hex": "", "text": "", "suffix_hex": ""})
                stats["locked"] += 1
            else:
                rec.update({
                    "status": "editable", "prefix_hex": raw[:3].hex(),
                    "text": text_value, "raw_text_hex": raw_text.hex(),
                    "suffix_hex": raw[nul:].hex() if has_terminator else "",
                    "terminator_present": has_terminator,
                })
                stats["editable"] += 1
        records.append(rec)

    return {
        "format": "event-be16-block-bank", "header_marker": marker,
        "table_base": table_base, "pointer_width": 2, "pointer_endian": "big",
        "pointer_count": count, "table_size": table_size,
        "encoding": encoding, "source_size": len(data),
        "source_sha256": sha256(data), "stats": stats, "records": records,
    }


def build_event_be16_bank(dump: dict[str, Any], encoding: str = "cp932") -> bytes:
    if dump.get("format") != "event-be16-block-bank":
        raise ValueError("unsupported dump format; expected event-be16-block-bank")
    records = dump.get("records")
    if not isinstance(records, list) or not records:
        raise ValueError("event dump has no records")
    count = int(dump.get("pointer_count", len(records)))
    if len(records) != count:
        raise ValueError(f"event record count changed ({len(records)} != {count})")
    table_base = int(dump["table_base"])
    table_size = count * 2
    payloads: list[bytes] = []
    ptrs: list[int] = []
    cursor = table_size
    for rec in records:
        status = rec.get("status")
        ptrs.append(cursor)
        if status == "empty":
            payload = b""
        elif status == "locked":
            payload = bytes.fromhex(rec["raw_hex"])
        elif status == "editable":
            prefix = bytes.fromhex(rec["prefix_hex"])
            suffix = bytes.fromhex(rec["suffix_hex"])
            if len(prefix) != 3:
                raise ValueError(f"event block {rec.get('index')}: prefix must remain 3 bytes")
            terminator_present = rec.get("terminator_present", bool(suffix))
            if terminator_present:
                if not suffix or suffix[0] != 0:
                    raise ValueError(f"event block {rec.get('index')}: suffix must begin with NUL")
            elif suffix:
                raise ValueError(f"event block {rec.get('index')}: unterminated record must keep an empty suffix")
            value = rec.get("translation")
            if value is None:
                value = rec.get("text", "")
            try:
                encoded = encode_game_text(str(value), encoding)
            except UnicodeEncodeError as exc:
                raise ValueError(f"event block {rec.get('index')}: cannot encode with {encoding}: {exc}") from exc
            if b"\x00" in encoded:
                raise ValueError(f"event block {rec.get('index')}: embedded NUL is not allowed")
            payload = prefix + encoded + suffix
        else:
            raise ValueError(f"event block {rec.get('index')}: unknown status {status!r}")
        payloads.append(payload)
        cursor += len(payload)
    if cursor > 0xFFFF:
        raise ValueError(f"event BE16 offsets overflow 0xFFFF: table-relative size {cursor:#x}")
    table = b"".join(struct.pack(">H", off) for off in ptrs)
    out = bytes.fromhex(dump.get("header_prefix_hex", ""))
    if len(out) != table_base:
        raise ValueError("event header-prefix length does not match table_base")
    rebuilt = out + table + b"".join(payloads)
    checked = parse_event_be16_bank(rebuilt, encoding)
    if checked["pointer_count"] != count:
        raise RuntimeError("rebuilt event bank pointer count mismatch")
    return rebuilt


def cmd_validate_event_be16(args: argparse.Namespace) -> int:
    work = Path(args.workdir)
    failures = []
    totals = {"editable": 0, "empty": 0, "locked": 0}
    for rid in range(args.start, args.end + 1):
        source = work / "resources" / f"{rid:04d}.bin"
        try:
            parsed = parse_event_be16_bank(source.read_bytes(), args.encoding)
            for k in totals:
                totals[k] += parsed["stats"][k]
            print(f"OK ID{rid:03d}: {parsed['pointer_count']} blocks; "
                  f"editable={parsed['stats']['editable']} empty={parsed['stats']['empty']} locked={parsed['stats']['locked']}")
        except Exception as exc:
            failures.append((rid, str(exc)))
    if failures:
        for rid, err in failures:
            print(f"FAIL ID{rid:03d}: {err}")
        return 2
    print(f"PASS: {args.end - args.start + 1} event banks; totals={totals}")
    return 0


def cmd_dump_event_be16_range(args: argparse.Namespace) -> int:
    work = Path(args.workdir)
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    for rid in range(args.start, args.end + 1):
        source = work / "resources" / f"{rid:04d}.bin"
        data = source.read_bytes()
        dump = initialize_translation_fields(parse_event_be16_bank(data, args.encoding))
        dump["resource_id"] = rid
        dump["source_file"] = source.name
        dump["header_prefix_hex"] = data[:dump["table_base"]].hex()
        target = outdir / f"{rid:04d}.json"
        target.write_text(json.dumps(dump, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"ID{rid:03d}: {dump['pointer_count']} blocks -> {target}")
    return 0


def parse_nested_le32_le16_bank(data: bytes, encoding: str = "cp932") -> dict[str, Any]:
    """Parse outer LE32 segment directory and inner LE16 NUL-string bank."""
    if len(data) < 12:
        raise ValueError("nested bank too short")
    directory_bytes = struct.unpack_from("<I", data, 0)[0]
    if directory_bytes < 8 or directory_bytes > len(data) or (directory_bytes - 4) % 4:
        raise ValueError(f"invalid outer directory byte count: {directory_bytes:#x}")
    offset_count = (directory_bytes - 4) // 4
    offsets = list(struct.unpack_from("<" + "I" * offset_count, data, 4))
    if len(offsets) < 2:
        raise ValueError("outer directory has fewer than two segment boundaries")
    if offsets[0] < directory_bytes or offsets[-1] != len(data):
        raise ValueError("outer directory first/final boundary is invalid")
    if offsets != sorted(offsets) or len(set(offsets)) != len(offsets):
        raise ValueError("outer segment boundaries are not strictly increasing")
    if any(v & 3 for v in offsets):
        raise ValueError("outer segment boundaries are not 4-byte aligned")
    if any(v > len(data) for v in offsets):
        raise ValueError("outer segment boundary exceeds resource EOF")

    segment0 = data[offsets[0]:offsets[1]]
    if len(segment0) < 2:
        raise ValueError("inner text segment is too short")
    table_size = struct.unpack_from("<H", segment0, 0)[0]
    if table_size < 2 or table_size & 1 or table_size > len(segment0):
        raise ValueError(f"invalid inner LE16 pointer table size: {table_size:#x}")
    count = table_size // 2
    ptrs = list(struct.unpack_from("<" + "H" * count, segment0, 0))
    if ptrs[0] != table_size:
        raise ValueError("inner first pointer does not equal table byte length")
    if ptrs != sorted(ptrs) or len(set(ptrs)) != len(ptrs):
        raise ValueError("inner LE16 pointers are not strictly increasing")
    if any(v < table_size or v >= len(segment0) for v in ptrs):
        raise ValueError("inner LE16 pointer outside segment 0")

    records: list[dict[str, Any]] = []
    for idx, start in enumerate(ptrs):
        end = ptrs[idx + 1] if idx + 1 < count else len(segment0)
        raw = segment0[start:end]
        nul = raw.find(b"\x00")
        if nul < 0:
            raise ValueError(f"inner record {idx}: missing NUL terminator")
        try:
            text_value = decode_game_text(raw[:nul], encoding)
        except UnicodeDecodeError as exc:
            raise ValueError(f"inner record {idx}: {encoding} decode error at byte {exc.start}") from exc
        records.append({
            "index": idx, "relative_offset": start,
            "original_end": end, "text": text_value,
            "raw_text_hex": raw[:nul].hex(), "suffix_hex": raw[nul:].hex(),
        })
    return {
        "format": "nested-le32-le16-text-bank", "directory_bytes": directory_bytes,
        "outer_offsets": offsets, "segment_count": len(offsets) - 1,
        "pointer_width": 2, "pointer_endian": "little",
        "pointer_count": count, "table_size": table_size,
        "encoding": encoding, "source_size": len(data),
        "source_sha256": sha256(data), "records": records,
    }


def build_nested_le32_le16_bank(dump: dict[str, Any], original: bytes, encoding: str = "cp932") -> bytes:
    if dump.get("format") != "nested-le32-le16-text-bank":
        raise ValueError("unsupported dump format; expected nested-le32-le16-text-bank")
    # source_sha256 is an immutable provenance guard for the untouched input
    # resource. It is checked BEFORE rebuilding. The returned translated
    # resource is expected to have a different size and SHA-256 when text grows.
    if sha256(original) != dump.get("source_sha256"):
        raise ValueError("nested dump source_sha256 does not identify this untouched source resource")
    parsed = parse_nested_le32_le16_bank(original, encoding)
    records = dump.get("records")
    count = int(dump.get("pointer_count", len(records) if isinstance(records, list) else -1))
    if not isinstance(records, list) or len(records) != count or count != parsed["pointer_count"]:
        raise ValueError("nested inner record count changed")
    offsets = parsed["outer_offsets"]
    directory_bytes = parsed["directory_bytes"]
    if any(v & 3 for v in offsets):
        raise ValueError("source outer segment boundaries are not 4-byte aligned")
    segments = [original[offsets[i]:offsets[i + 1]] for i in range(len(offsets) - 1)]
    if any(len(segment) & 3 for segment in segments):
        raise ValueError("source segment lengths are not multiples of four")

    ptrs: list[int] = []
    payloads: list[bytes] = []
    cursor = count * 2
    for rec in records:
        ptrs.append(cursor)
        suffix = bytes.fromhex(rec["suffix_hex"])
        if not suffix or suffix[0] != 0:
            raise ValueError(f"nested record {rec.get('index')}: suffix must begin with NUL")
        value = rec.get("translation")
        if value is None:
            value = rec.get("text", "")
        try:
            encoded = encode_game_text(str(value), encoding)
        except UnicodeEncodeError as exc:
            raise ValueError(f"nested record {rec.get('index')}: cannot encode with {encoding}: {exc}") from exc
        if b"\x00" in encoded:
            raise ValueError(f"nested record {rec.get('index')}: embedded NUL is not allowed")
        payload = encoded + suffix
        payloads.append(payload)
        cursor += len(payload)
    if cursor > 0x10000:
        raise ValueError(f"nested LE16 offsets overflow 0xFFFF: segment size {cursor:#x}")
    inner = b"".join(struct.pack("<H", v) for v in ptrs) + b"".join(payloads)
    # The outer LE32 directory stores 4-byte-aligned segment boundaries.
    # Pad only after the final record suffix; never insert bytes between records.
    alignment_pad = (-len(inner)) & 3
    segments[0] = inner + (b"\x00" * alignment_pad)

    prefix = original[:offsets[0]]
    new_offsets: list[int] = []
    cursor_outer = len(prefix)
    for segment in segments:
        new_offsets.append(cursor_outer)
        cursor_outer += len(segment)
    new_offsets.append(cursor_outer)
    if len(new_offsets) != len(offsets):
        raise RuntimeError("outer segment count changed")
    if any(v & 3 for v in new_offsets):
        raise RuntimeError("rebuilt outer segment boundaries are not 4-byte aligned")
    if directory_bytes != 4 + 4 * len(offsets):
        raise RuntimeError("outer directory shape is inconsistent")
    directory = struct.pack("<I", directory_bytes) + b"".join(struct.pack("<I", x) for x in new_offsets)
    if len(directory) != directory_bytes:
        raise RuntimeError("outer directory size changed")
    rebuilt = directory + original[directory_bytes:offsets[0]] + b"".join(segments)
    # Verify both levels, record count, and opaque segments.
    checked = parse_nested_le32_le16_bank(rebuilt, encoding)
    if checked["pointer_count"] != count or checked["segment_count"] != len(segments):
        raise RuntimeError("rebuilt nested directory validation failed")
    new_segments = [rebuilt[checked["outer_offsets"][i]:checked["outer_offsets"][i + 1]] for i in range(len(checked["outer_offsets"]) - 1)]
    for i in range(1, len(segments)):
        if new_segments[i] != segments[i]:
            raise RuntimeError(f"opaque nested segment {i} changed during rebuild")
    return rebuilt


def parse_id_list(value: str | None) -> list[int]:
    if not value:
        return list(NESTED_RESOURCE_IDS)
    return [int(part.strip(), 0) for part in value.split(",") if part.strip()]


NESTED_RESOURCE_IDS = (
    488, 489, 492, 494, 505, 509, 510, 520, 527, 528, 533, 534, 535,
    537, 538, 539, 542, 543, 551, 563, 565, 570, 573, 575, 580, 584,
)


def cmd_validate_nested_le16(args: argparse.Namespace) -> int:
    work = Path(args.workdir)
    ids = parse_id_list(args.ids)
    failures = []
    total = 0
    for rid in ids:
        source = work / "resources" / f"{rid:04d}.bin"
        try:
            parsed = parse_nested_le32_le16_bank(source.read_bytes(), args.encoding)
            total += parsed["pointer_count"]
            print(f"OK ID{rid:03d}: {parsed['pointer_count']} strings, {parsed['segment_count']} segments")
        except Exception as exc:
            failures.append((rid, str(exc)))
    if failures:
        for rid, err in failures:
            print(f"FAIL ID{rid:03d}: {err}")
        return 2
    print(f"PASS: {len(ids)} nested banks; {total} records")
    return 0


def cmd_dump_nested_le16_range(args: argparse.Namespace) -> int:
    work = Path(args.workdir)
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    for rid in parse_id_list(args.ids):
        source = work / "resources" / f"{rid:04d}.bin"
        data = source.read_bytes()
        dump = initialize_translation_fields(parse_nested_le32_le16_bank(data, args.encoding))
        dump["resource_id"] = rid
        dump["source_file"] = source.name
        target = outdir / f"{rid:04d}.json"
        target.write_text(json.dumps(dump, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"ID{rid:03d}: {len(dump['records'])} strings -> {target}")
    return 0


# EPICA no-op text insertion: never re-encode a bank without changed translation records.
def validate_unchanged_text_dump(dump: dict[str, Any], original: bytes,
                                 kind: str, encoding: str) -> dict[str, Any]:
    """Validate dump structure against source bytes before deciding to skip a no-op bank."""
    if kind == "be16":
        parsed = parse_be16_prefixed_bank(original, encoding)
        dump_fields = ("format", "pointer_count", "table_size", "encoding", "source_size", "source_sha256")
        record_fields = ("index", "original_offset", "original_end", "prefix_hex", "text", "raw_text_hex", "suffix_hex")
    elif kind == "event":
        parsed = parse_event_be16_bank(original, encoding)
        dump_fields = ("format", "header_marker", "table_base", "pointer_width", "pointer_endian",
                       "pointer_count", "table_size", "encoding", "source_size", "source_sha256", "stats")
        record_fields = ("index", "relative_offset", "original_offset", "original_end", "raw_hex",
                         "status", "lock_reason", "prefix_hex", "text", "raw_text_hex", "suffix_hex",
                         "terminator_present")
        expected_prefix = original[:parsed["table_base"]].hex()
        if dump.get("header_prefix_hex") != expected_prefix:
            raise ValueError("event dump immutable field header_prefix_hex was edited")
    elif kind == "nested":
        parsed = parse_nested_le32_le16_bank(original, encoding)
        dump_fields = ("format", "directory_bytes", "outer_offsets", "segment_count", "pointer_width",
                       "pointer_endian", "pointer_count", "table_size", "encoding", "source_size", "source_sha256")
        record_fields = ("index", "relative_offset", "original_end", "text", "raw_text_hex", "suffix_hex")
    else:
        raise ValueError(f"unknown bank kind {kind}")

    for field in dump_fields:
        if dump.get(field) != parsed.get(field):
            raise ValueError(f"text dump immutable metadata field {field} was edited")
    records = dump.get("records")
    source_records = parsed.get("records")
    if not isinstance(records, list) or not isinstance(source_records, list) or len(records) != len(source_records):
        raise ValueError("text dump record list/count does not match the source resource")
    for index, (record, source_record) in enumerate(zip(records, source_records)):
        if not isinstance(record, dict):
            raise ValueError(f"record {index} is not a JSON object")
        for field in record_fields:
            if record.get(field) != source_record.get(field):
                raise ValueError(f"record {index}: immutable field {field} was edited")
    return parsed


def changed_translation_count(dump: dict[str, Any], kind: str) -> int:
    records = dump.get("records")
    if not isinstance(records, list):
        raise ValueError("text dump has no record list")
    changed = 0
    for record in records:
        if kind == "event" and record.get("status") != "editable":
            continue
        original_text = str(record.get("text", ""))
        translated_text = str(record.get("translation", original_text))
        changed += translated_text != original_text
    return changed


def insert_range(workdir: Path, dumpdir: Path, output_workdir: Path,
                 ids: list[int], kind: str, encoding: str) -> int:
    import shutil
    source_workdir = workdir.resolve()
    dumpdir = dumpdir.resolve()
    output_workdir = output_workdir.resolve()
    if output_workdir.exists():
        raise FileExistsError(f"output work directory already exists: {output_workdir}")
    shutil.copytree(source_workdir, output_workdir)
    rebuilt_count = 0
    skipped_count = 0
    changed_record_total = 0
    try:
        for rid in ids:
            dump_path = dumpdir / f"{rid:04d}.json"
            source_path = source_workdir / "resources" / f"{rid:04d}.bin"
            target_path = output_workdir / "resources" / f"{rid:04d}.bin"
            if not dump_path.is_file() or not source_path.is_file() or not target_path.is_file():
                raise FileNotFoundError(f"ID{rid:03d}: source, target or JSON dump missing")
            dump = json.loads(dump_path.read_text(encoding="utf-8"))
            original = source_path.read_bytes()
            if dump.get("source_sha256") != sha256(original):
                raise ValueError(f"ID{rid:03d}: dump SHA-256 does not match source; re-dump before inserting")

            parsed_source = validate_unchanged_text_dump(dump, original, kind, encoding)
            changed_records = changed_translation_count(dump, kind)
            changed_record_total += changed_records
            if changed_records == 0:
                skipped_count += 1
                print(f"ID{rid:03d}: unchanged ({kind}); resource bytes preserved, rebuild skipped")
                continue

            if kind == "event":
                rebuilt = build_event_be16_bank(dump, encoding)
                check = parse_event_be16_bank(rebuilt, encoding)
            elif kind == "nested":
                rebuilt = build_nested_le32_le16_bank(dump, original, encoding)
                check = parse_nested_le32_le16_bank(rebuilt, encoding)
            elif kind == "be16":
                rebuilt = build_be16_prefixed_bank(dump, encoding)
                check = parse_be16_prefixed_bank(rebuilt, encoding)
            else:
                raise ValueError(f"unknown bank kind {kind}")
            if check["pointer_count"] != parsed_source["pointer_count"]:
                raise RuntimeError(f"ID{rid:03d}: rebuilt pointer count mismatch")
            for expected, actual in zip(dump["records"], check["records"]):
                wanted = str(expected.get("translation", expected.get("text", "")))
                if encode_game_text(actual["text"], encoding) != encode_game_text(wanted, encoding):
                    raise RuntimeError(f"ID{rid:03d} record {expected.get('index')}: inserted text mismatch")
            if rebuilt != original:
                target_path.write_bytes(rebuilt)
                rebuilt_count += 1
                print(f"ID{rid:03d}: rebuilt {len(original):,} -> {len(rebuilt):,} bytes; {check['pointer_count']} pointers")
            else:
                skipped_count += 1
                print(f"ID{rid:03d}: translation already matches source bytes; rebuild output discarded")
    except Exception:
        shutil.rmtree(output_workdir, ignore_errors=True)
        raise
    print(f"Rebuilt {rebuilt_count} changed resources; skipped {skipped_count} unchanged resources ({changed_record_total} changed records).")
    print(f"Prepared new work directory: {output_workdir}")
    print("Unchanged source resource files were copied byte-for-byte, not re-encoded.")
    return 0

def cmd_insert_event_be16_range(args: argparse.Namespace) -> int:
    return insert_range(Path(args.workdir), Path(args.dump_dir), Path(args.output_workdir),
                        list(range(args.start, args.end + 1)), "event", args.encoding)


def cmd_insert_nested_le16_range(args: argparse.Namespace) -> int:
    return insert_range(Path(args.workdir), Path(args.dump_dir), Path(args.output_workdir),
                        parse_id_list(args.ids), "nested", args.encoding)

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="EsVb Japanese text inventory and pointer-aware dumper/inserter")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("scan", help="scan all decoded EPICA resources and produce inventory CSV/JSON")
    s.add_argument("--workdir", required=True, help="EPICA unpack directory containing manifest.json and resources/")
    s.add_argument("--out", required=True, help="output directory")
    s.add_argument("--encoding", default="cp932")
    s.add_argument("--include-runs", action="store_true", help="include every detected text run in JSON; output can be very large")
    s.set_defaults(func=cmd_scan)

    v = sub.add_parser("validate-be16", help="validate the known BE16 text-bank range")
    v.add_argument("--workdir", required=True)
    v.add_argument("--start", type=lambda x: int(x, 0), default=357)
    v.add_argument("--end", type=lambda x: int(x, 0), default=408)
    v.add_argument("--encoding", default="cp932")
    v.set_defaults(func=cmd_validate_be16)

    d = sub.add_parser("dump-be16", help="dump a verified BE16 prefixed-string bank to JSON")
    d.add_argument("input")
    d.add_argument("-o", "--output", required=True)
    d.add_argument("--resource-id", type=int)
    d.add_argument("--encoding", default="cp932")
    d.set_defaults(func=cmd_dump_be16)

    dr = sub.add_parser("dump-be16-range", help="dump a range of verified BE16 banks from an EPICA work directory")
    dr.add_argument("--workdir", required=True, help="EPICA work directory produced by epica_tool.py unpack")
    dr.add_argument("--output-dir", required=True, help="directory for one JSON dump per resource")
    dr.add_argument("--start", type=lambda x: int(x, 0), default=357)
    dr.add_argument("--end", type=lambda x: int(x, 0), default=408)
    dr.add_argument("--encoding", default="cp932")
    dr.set_defaults(func=cmd_dump_be16_range)

    i = sub.add_parser("insert-be16", help="insert translated strings and recalculate every BE16 pointer")
    i.add_argument("dump")
    i.add_argument("-o", "--output", required=True)
    i.add_argument("--encoding", default="cp932", help="target byte encoding; must match the game's glyph mapping")
    i.set_defaults(func=cmd_insert_be16)

    ir = sub.add_parser("insert-be16-range", help="insert a range of edited JSON dumps into a COPY of an EPICA work directory")
    ir.add_argument("--workdir", required=True, help="source EPICA work directory")
    ir.add_argument("--dump-dir", required=True, help="directory containing NNNN.json dumps")
    ir.add_argument("--output-workdir", required=True, help="new work directory; must not already exist")
    ir.add_argument("--start", type=lambda x: int(x, 0), default=357)
    ir.add_argument("--end", type=lambda x: int(x, 0), default=408)
    ir.add_argument("--encoding", default="cp932")
    ir.set_defaults(func=cmd_insert_be16_range)

    ev = sub.add_parser("validate-event-be16", help="validate story/event BE16 block banks (IDs 120-175)")
    ev.add_argument("--workdir", required=True)
    ev.add_argument("--start", type=lambda x: int(x, 0), default=120)
    ev.add_argument("--end", type=lambda x: int(x, 0), default=175)
    ev.add_argument("--encoding", default="cp932")
    ev.set_defaults(func=cmd_validate_event_be16)

    ed = sub.add_parser("dump-event-be16-range", help="dump verified story/event block banks to JSON")
    ed.add_argument("--workdir", required=True)
    ed.add_argument("--output-dir", required=True)
    ed.add_argument("--start", type=lambda x: int(x, 0), default=120)
    ed.add_argument("--end", type=lambda x: int(x, 0), default=175)
    ed.add_argument("--encoding", default="cp932")
    ed.set_defaults(func=cmd_dump_event_be16_range)

    ei = sub.add_parser("insert-event-be16-range", help="insert event-bank translations into a copied work directory")
    ei.add_argument("--workdir", required=True)
    ei.add_argument("--dump-dir", required=True)
    ei.add_argument("--output-workdir", required=True)
    ei.add_argument("--start", type=lambda x: int(x, 0), default=120)
    ei.add_argument("--end", type=lambda x: int(x, 0), default=175)
    ei.add_argument("--encoding", default="cp932")
    ei.set_defaults(func=cmd_insert_event_be16_range)

    nv = sub.add_parser("validate-nested-le16", help="validate outer LE32/inner LE16 text banks")
    nv.add_argument("--workdir", required=True)
    nv.add_argument("--ids", default=None, help="comma-separated resource IDs; default is all 26 verified banks")
    nv.add_argument("--encoding", default="cp932")
    nv.set_defaults(func=cmd_validate_nested_le16)

    nd = sub.add_parser("dump-nested-le16-range", help="dump verified nested LE32/LE16 banks to JSON")
    nd.add_argument("--workdir", required=True)
    nd.add_argument("--output-dir", required=True)
    nd.add_argument("--ids", default=None)
    nd.add_argument("--encoding", default="cp932")
    nd.set_defaults(func=cmd_dump_nested_le16_range)

    ni = sub.add_parser("insert-nested-le16-range", help="insert nested-bank translations into a copied work directory")
    ni.add_argument("--workdir", required=True)
    ni.add_argument("--dump-dir", required=True)
    ni.add_argument("--output-workdir", required=True)
    ni.add_argument("--ids", default=None)
    ni.add_argument("--encoding", default="cp932")
    ni.set_defaults(func=cmd_insert_nested_le16_range)

    t = sub.add_parser("verify-be16", help="compare original/rebuilt BE16 banks and list changed records")
    t.add_argument("original")
    t.add_argument("rebuilt")
    t.add_argument("--encoding", default="cp932")
    t.set_defaults(func=cmd_verify_be16)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, UnicodeError, json.JSONDecodeError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
