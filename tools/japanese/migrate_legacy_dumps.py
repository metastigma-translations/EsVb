#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Import user-supplied EsVb translation JSON into fresh A/B/C/D dumps.

Supported inputs:
  1. Canonical dumps from current/older jp_text_tool and lzss_nested_text.
     They require exact format, decoded SHA-256, structural metadata and record
     identity. Older nested D banks may use the strict structural adapter when
     whole-resource SHA differs but every boundary and original text record matches.
  2. Legacy `EPICA raw dialogue / type-4 pointer table` JSON for B_EVENT_BE16.
     These use resource_sha256/resource_size/text_cp932 and map by verified
     resource byte offsets, control prefix and original CP932 record bytes.

Any *.json file in seed/ is discovered recursively (UTF-8 or UTF-8 BOM).
No resource IDs or seed filenames are embedded. Source files are read-only.
A report is always written so unsupported files cannot be silently ignored.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

META_IDENTITY_FIELDS = (
    "format", "source_sha256", "pointer_count", "segment_count",
    "table_size", "source_size", "directory_bytes", "outer_offsets",
    "pointer_width", "pointer_endian", "encoding", "header_marker",
    "table_base", "header_prefix_hex", "stats",
)
TRANSLATION_FIELDS = ("translation", "translated_text", "translation_ru", "ru_text")


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return value


def resource_id(path: Path, payload: dict[str, Any]) -> int | None:
    for key in ("resource_id", "id"):
        value = payload.get(key)
        if value is not None:
            try:
                rid = int(value)
                if 0 <= rid <= 9999:
                    return rid
            except (TypeError, ValueError):
                pass
    stem = path.stem
    match = re.search(r"(?i)(?:^|[^A-Z0-9])ID0*(\d{1,4})(?=$|[^A-Z0-9])", stem)
    if match:
        return int(match.group(1))
    four_digit = re.findall(r"(?<!\d)(\d{4})(?!\d)", stem)
    if len(four_digit) == 1:
        return int(four_digit[0])
    numeric_tokens = re.findall(r"(?<!\d)(\d{1,3})(?!\d)", stem)
    return int(numeric_tokens[0]) if len(numeric_tokens) == 1 else None


def get_translation(record: dict[str, Any]) -> tuple[str | None, str | None]:
    for key in TRANSLATION_FIELDS:
        value = record.get(key)
        if value is not None:
            if not isinstance(value, str):
                raise ValueError(f"record translation field {key} is not text")
            return value, key
    return None, None


def validate_canonical_pair(source_path: Path, source: dict[str, Any],
                            target_path: Path, target: dict[str, Any],
                            rid: int) -> tuple[list[tuple[int, str]], int]:
    if source.get("format") != target.get("format"):
        raise ValueError("format differs")
    source_sha = source.get("source_sha256")
    if not isinstance(source_sha, str) or not source_sha or source_sha != target.get("source_sha256"):
        raise ValueError("source_sha256 differs or is missing")
    for payload in (source, target):
        payload_rid = payload.get("resource_id", rid)
        if int(payload_rid) != rid:
            raise ValueError("resource_id differs")
    for field in META_IDENTITY_FIELDS:
        if field in source or field in target:
            if source.get(field) != target.get(field):
                raise ValueError(f"metadata field {field} differs")
    old_records, new_records = source.get("records"), target.get("records")
    if not isinstance(old_records, list) or not isinstance(new_records, list):
        raise ValueError("records is missing or not an array")
    if len(old_records) != len(new_records):
        raise ValueError("record count differs")
    updates: list[tuple[int, str]] = []
    recognized = 0
    for index, (old, new) in enumerate(zip(old_records, new_records)):
        if not isinstance(old, dict) or not isinstance(new, dict):
            raise ValueError(f"record {index} is not an object")
        old_identity = {k: v for k, v in old.items() if k not in TRANSLATION_FIELDS}
        new_identity = {k: v for k, v in new.items() if k not in TRANSLATION_FIELDS}
        if old_identity != new_identity:
            differing = sorted(k for k in set(old_identity) | set(new_identity)
                               if old_identity.get(k) != new_identity.get(k))
            raise ValueError(f"record {index} identity differs ({', '.join(differing[:5])})")
        value, key = get_translation(old)
        if key is not None:
            recognized += 1
            updates.append((index, value or ""))
    return updates, recognized


def validate_event_pointer_bounded_pair(source: dict[str, Any], target: dict[str, Any],
                                          rid: int) -> tuple[list[tuple[int, str]], int, dict[int, dict[str, Any]]]:
    """Import an older B_EVENT dump after an unterminated pointer-bounded block
    has been correctly reclassified as editable.

    This compatibility path is intentionally narrow: the resource SHA, event
    header/pointer metadata, record count, every record offset and every raw
    record byte must match. It accepts the one known parser-classification change
    in either direction (old locked seed -> current editable target, or current
    editable seed -> stale locked target). In the latter case only the staged
    target's parser fields/statistics are refreshed after byte reconstruction;
    the original seed and DUMPS are never rewritten.
    """
    if source.get("format") != "event-be16-block-bank" or target.get("format") != "event-be16-block-bank":
        raise ValueError("event compatibility requires event-be16-block-bank on both dumps")
    source_sha = source.get("source_sha256")
    if not isinstance(source_sha, str) or not source_sha or source_sha != target.get("source_sha256"):
        raise ValueError("event source_sha256 differs or is missing")
    for payload in (source, target):
        try:
            if int(payload.get("resource_id", rid)) != rid:
                raise ValueError("event resource_id differs")
        except (TypeError, ValueError):
            raise ValueError("event resource_id is missing or invalid")

    # The only expected top-level difference is the classification statistics
    # caused by unlocking one pointer-bounded CP932 block.
    for field in META_IDENTITY_FIELDS:
        if field == "stats":
            continue
        if source.get(field) != target.get(field):
            raise ValueError(f"event structural metadata differs: {field}")

    old_records, new_records = source.get("records"), target.get("records")
    if not isinstance(old_records, list) or not isinstance(new_records, list):
        raise ValueError("event records is missing or not an array")
    if len(old_records) != len(new_records) or len(old_records) != int(target.get("pointer_count", -1)):
        raise ValueError("event record/pointer count differs")

    updates: list[tuple[int, str]] = []
    recognized = 0
    unlocked = 0
    # When a current seed is paired with an older exported dump, the target may
    # still classify the known pointer-bounded ID120 block as locked. Record the
    # parser fields needed to promote that staged copy after byte identity has
    # been independently proved. The user's seed and original DUMPS remain read-only.
    promoted_records: dict[int, dict[str, Any]] = {}
    old_counts = {"editable": 0, "empty": 0, "locked": 0}
    new_counts = {"editable": 0, "empty": 0, "locked": 0}
    for index, (old, new) in enumerate(zip(old_records, new_records)):
        if not isinstance(old, dict) or not isinstance(new, dict):
            raise ValueError(f"event record {index} is not an object")
        for field in ("index", "relative_offset", "original_offset", "original_end"):
            if old.get(field) != new.get(field):
                raise ValueError(f"event record {index}: {field} differs")
        old_raw_hex = old.get("raw_hex")
        new_raw_hex = new.get("raw_hex")
        if not isinstance(old_raw_hex, str) or not isinstance(new_raw_hex, str):
            raise ValueError(f"event record {index}: raw_hex is missing")
        try:
            old_raw = bytes.fromhex(old_raw_hex)
            new_raw = bytes.fromhex(new_raw_hex)
        except ValueError as exc:
            raise ValueError(f"event record {index}: invalid raw_hex") from exc
        if old_raw != new_raw:
            raise ValueError(f"event record {index}: original raw bytes differ")

        old_status = old.get("status")
        new_status = new.get("status")
        if old_status not in old_counts or new_status not in new_counts:
            raise ValueError(f"event record {index}: unknown status")
        old_counts[old_status] += 1
        new_counts[new_status] += 1

        if old_status == new_status:
            if old.get("lock_reason") != new.get("lock_reason"):
                raise ValueError(f"event record {index}: lock classification differs")
        elif (old_status == "locked" and new_status == "editable"
              and old.get("lock_reason") == "unterminated block"
              and new.get("terminator_present") is False
              and new.get("suffix_hex") == ""
              and isinstance(new.get("prefix_hex"), str) and len(new["prefix_hex"]) == 6
              and isinstance(new.get("raw_text_hex"), str) and bool(new["raw_text_hex"])):
            # Older seed -> fresh target: prove the fresh prefix + text exactly
            # reconstructs the original pointer-bounded record bytes.
            rebuilt_raw = (bytes.fromhex(new["prefix_hex"])
                           + bytes.fromhex(new["raw_text_hex"])
                           + bytes.fromhex(new["suffix_hex"]))
            if rebuilt_raw != old_raw:
                raise ValueError(f"event record {index}: bounded block bytes do not reconstruct")
            unlocked += 1
        elif (old_status == "editable" and new_status == "locked"
              and old.get("terminator_present") is False
              and old.get("suffix_hex") == ""
              and isinstance(old.get("prefix_hex"), str) and len(old["prefix_hex"]) == 6
              and isinstance(old.get("raw_text_hex"), str) and bool(old["raw_text_hex"])
              and new.get("lock_reason") == "unterminated block"):
            # Current seed -> stale target: verify the current parser's exposed
            # prefix + text against the exact locked bytes before promoting only
            # the build-stage copy of this record to editable.
            rebuilt_raw = (bytes.fromhex(old["prefix_hex"])
                           + bytes.fromhex(old["raw_text_hex"])
                           + bytes.fromhex(old["suffix_hex"]))
            if rebuilt_raw != new_raw:
                raise ValueError(f"event record {index}: current bounded block does not reconstruct stale target bytes")
            promoted_records[index] = {
                field: old.get(field)
                for field in ("status", "prefix_hex", "text", "raw_text_hex",
                              "suffix_hex", "terminator_present")
            }
            unlocked += 1
        else:
            raise ValueError(f"event record {index}: unsupported status transition {old_status!r}->{new_status!r}")

        # When both versions expose parsed text bytes, require exact identity.
        # The one locked/editable transition is exempt because the older side
        # intentionally did not expose parsed fields for this unterminated block.
        transition = ((old_status == "locked" and new_status == "editable")
                      or (old_status == "editable" and new_status == "locked"))
        if not transition:
            for field in ("prefix_hex", "raw_text_hex", "suffix_hex", "text"):
                if old.get(field) != new.get(field):
                    raise ValueError(f"event record {index}: {field} differs")
        value, key = get_translation(old)
        if key is not None:
            recognized += 1
            updates.append((index, value or ""))

    if unlocked != 1:
        raise ValueError(f"expected exactly one pointer-bounded unterminated block transition, got {unlocked}")
    forward_transition = (
        old_counts["editable"] + 1 == new_counts["editable"]
        and old_counts["locked"] - 1 == new_counts["locked"]
        and old_counts["empty"] == new_counts["empty"]
    )
    reverse_transition = (
        old_counts["editable"] - 1 == new_counts["editable"]
        and old_counts["locked"] + 1 == new_counts["locked"]
        and old_counts["empty"] == new_counts["empty"]
    )
    if not (forward_transition or reverse_transition):
        raise ValueError("event status statistics differ by more than the single unlocked block")
    if source.get("stats") != old_counts or target.get("stats") != new_counts:
        raise ValueError("event status statistics do not match record classifications")
    if recognized == 0:
        raise ValueError("event seed contains no translation values")
    return updates, recognized, promoted_records


def validate_nested_structural_pair(source: dict[str, Any], target: dict[str, Any],
                                     rid: int) -> tuple[list[tuple[int, str]], int, bool]:
    """Bridge older D seed schemas when the resource SHA changed but every
    nested-bank boundary and every original text record is byte-identical.

    This is still a strict identity check: it never matches by filename alone.
    The only relaxed field is the whole-resource SHA-256; every text record,
    pointer/segment dimension and source offset must match the fresh D dump.
    """
    if target.get("format") != "nested-le32-le16-text-bank":
        raise ValueError("target is not a D_LZSS_NESTED bank")
    # Older exporters used several labels for the same nested LE32/LE16
    # structure. The label is descriptive, not an identity check. The actual
    # acceptance gate below is the complete directory/pointer metadata plus
    # every original record's index, offsets, CP932 text and raw bytes.
    source_format = source.get("format")
    if source_format is not None and not isinstance(source_format, str):
        raise ValueError("nested seed format label is not text")
    for payload in (source, target):
        try:
            if int(payload.get("resource_id", rid)) != rid:
                raise ValueError("resource_id differs")
        except (TypeError, ValueError):
            raise ValueError("resource_id is missing or invalid")

    # These fields define the LE32 segment directory and LE16 text pointer bank.
    required_meta = (
        "directory_bytes", "outer_offsets", "segment_count", "pointer_width",
        "pointer_endian", "pointer_count", "table_size", "encoding", "source_size",
    )
    for field in required_meta:
        if field not in source or field not in target:
            raise ValueError(f"nested structural metadata missing: {field}")
        if source[field] != target[field]:
            raise ValueError(f"nested structural metadata differs: {field}")

    old_records, new_records = source.get("records"), target.get("records")
    if not isinstance(old_records, list) or not isinstance(new_records, list):
        raise ValueError("records is missing or not an array")
    if len(old_records) != len(new_records) or len(old_records) != int(target["pointer_count"]):
        raise ValueError("record/pointer count differs")

    # Record identity is anchored to the binary CP932 bytes, not the decoded
    # Unicode display string. Older exporters can decode/normalize line breaks
    # or punctuation differently while preserving the exact original bytes.
    # The fresh target's text and metadata are retained; only translation moves.
    required_record_fields = ("index", "relative_offset", "original_end")
    byte_fields = ("raw_text_hex", "suffix_hex")
    updates: list[tuple[int, str]] = []
    recognized = 0
    display_text_mismatches: list[int] = []
    for index, (old, new) in enumerate(zip(old_records, new_records)):
        if not isinstance(old, dict) or not isinstance(new, dict):
            raise ValueError(f"record {index} is not an object")
        for field in required_record_fields:
            if field not in old or field not in new:
                raise ValueError(f"record {index}: identity field missing: {field}")
            if old[field] != new[field]:
                raise ValueError(f"record {index}: structural identity differs: {field}")
        compared_bytes = 0
        for field in byte_fields:
            # At least the original text bytes must be present on both sides.
            # Suffix bytes are also checked when available in both schemas.
            if field == "raw_text_hex":
                if not old.get(field) or not new.get(field):
                    raise ValueError(f"record {index}: original byte identity missing: {field}")
                compared_bytes += 1
            if field in old or field in new:
                if old.get(field) != new.get(field):
                    raise ValueError(f"record {index}: byte identity differs: {field}")
        if compared_bytes == 0:
            if "text" not in old or old.get("text") != new.get("text"):
                raise ValueError(f"record {index}: no raw byte identity; decoded text differs")
        elif old.get("text") != new.get("text"):
            # Informational only: CP932 raw bytes are the authoritative identity.
            display_text_mismatches.append(index)
        value, key = get_translation(old)
        if key is not None:
            recognized += 1
            updates.append((index, value or ""))
    if recognized == 0:
        raise ValueError("nested seed contains no translation fields")
    same_sha = (isinstance(source.get("source_sha256"), str)
                and source.get("source_sha256") == target.get("source_sha256"))
    return updates, recognized, same_sha


def validate_raw_dialogue_pair(source: dict[str, Any], target: dict[str, Any],
                               rid: int) -> tuple[list[tuple[int, str]], int]:
    """Bridge the former raw-dialogue extractor to the current B event dumper."""
    if source.get("format") != "EPICA raw dialogue / type-4 pointer table":
        raise ValueError("unsupported legacy format")
    if target.get("format") != "event-be16-block-bank":
        raise ValueError("legacy raw-dialogue JSON only maps to B_EVENT_BE16")
    if int(source.get("resource_id", -1)) != rid or int(target.get("resource_id", rid)) != rid:
        raise ValueError("resource_id differs")
    # The legacy extractor hashes the complete uncompressed EPICA resource.
    if source.get("resource_sha256") != target.get("source_sha256"):
        raise ValueError("resource_sha256 does not match target source_sha256")
    if int(source.get("resource_size", -1)) != int(target.get("source_size", -2)):
        raise ValueError("resource_size does not match target source_size")
    header = source.get("header") or {}
    if int(header.get("pointer_table_offset", -1)) != int(target.get("table_base", -2)):
        raise ValueError("pointer-table base differs")
    if int(header.get("pointer_count", -1)) != int(target.get("pointer_count", -2)):
        raise ValueError("pointer count differs")

    old_records = source.get("records")
    new_records = target.get("records")
    if not isinstance(old_records, list) or not isinstance(new_records, list):
        raise ValueError("records is missing or not an array")
    # Current B records retain the absolute resource byte position. Legacy
    # records retain resource_offset and the original 3-byte control prefix.
    target_by_offset: dict[int, tuple[int, dict[str, Any]]] = {}
    for index, record in enumerate(new_records):
        if isinstance(record, dict) and record.get("original_offset") is not None:
            target_by_offset[int(record["original_offset"])] = (index, record)
    updates: list[tuple[int, str]] = []
    recognized = 0
    matched = 0
    for old in old_records:
        if not isinstance(old, dict):
            raise ValueError("legacy record is not an object")
        value, key = get_translation(old)
        if key is None:
            continue
        recognized += 1
        offset = old.get("resource_offset")
        if offset is None or int(offset) not in target_by_offset:
            raise ValueError(f"translated legacy record has no target at resource_offset={offset}")
        target_index, new = target_by_offset[int(offset)]
        if new.get("status") != "editable":
            raise ValueError(f"legacy record at {offset} maps to a non-editable target block")
        if old.get("text_cp932") != new.get("text"):
            raise ValueError(f"legacy text differs at resource_offset={offset}")
        if old.get("control_prefix_hex", "").lower() != str(new.get("prefix_hex", "")).lower():
            raise ValueError(f"legacy control prefix differs at resource_offset={offset}")
        raw_hex = old.get("raw_hex")
        if raw_hex:
            old_raw = bytes.fromhex(str(raw_hex).replace(" ", ""))
            new_raw = (bytes.fromhex(str(new.get("prefix_hex", "")))
                       + bytes.fromhex(str(new.get("raw_text_hex", "")))
                       + bytes.fromhex(str(new.get("suffix_hex", ""))))
            if old_raw != new_raw:
                raise ValueError(f"legacy original record bytes differ at resource_offset={offset}")
        updates.append((target_index, value or ""))
        matched += 1
    if recognized == 0:
        raise ValueError("legacy raw-dialogue JSON contains no translation fields")
    if matched != recognized:
        raise ValueError("not all translated legacy records were matched")
    return updates, recognized


def json_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(path for path in directory.rglob("*")
                  if path.is_file() and path.suffix.lower() == ".json")


def parse_legacy_dialogue_text(path: Path) -> tuple[int, list[tuple[int, str]]]:
    """Read old IDxxx_RU_dialogue.txt exports with [NN] record sections.

    This old human-readable export has no per-file SHA. It is accepted only
    when the embedded EPICA resource ID, declared record count, and complete
    contiguous index range match a freshly dumped D nested bank. The workflow
    itself pins the original EPICA.BIN by SHA-256 before this importer runs.
    """
    content = path.read_text(encoding="utf-8-sig")
    rid_match = re.search(r"(?i)EPICA\s+resource\s+ID\s*[:=]?\s*(\d+)", content)
    count_match = re.search(r"(?i)(\d+)\s*(?:запис(?:ей|и)|records|entries)", content)
    rid = int(rid_match.group(1)) if rid_match else resource_id(path, {})
    if rid is None:
        raise ValueError("old TXT resource ID is missing from its header and filename")
    pattern = re.compile(r"(?ms)^\[(\d{1,4})\][ \t]*\r?\n(.*?)(?=^\[\d{1,4}\][ \t]*$|\Z)")
    sections = [(int(m.group(1)), m.group(2).strip("\r\n")) for m in pattern.finditer(content)]
    if not sections:
        raise ValueError("old TXT has no [NN] record sections")
    expected_count = int(count_match.group(1)) if count_match else len(sections)
    indices = [index for index, _ in sections]
    if len(sections) != expected_count:
        raise ValueError(f"TXT declares {expected_count} records but contains {len(sections)} sections")
    if indices == list(range(expected_count)):
        pass  # zero-based
    elif indices == list(range(1, expected_count + 1)):
        sections = [(index - 1, value) for index, value in sections]  # one-based legacy export
    else:
        raise ValueError("TXT record indexes are not a complete zero-based or one-based sequence")
    if any(not value for _, value in sections):
        raise ValueError("TXT contains an empty translation record")
    return rid, sections


def discover_targets(target_dirs: list[Path]) -> dict[int, list[Path]]:
    result: dict[int, list[Path]] = {}
    for directory in target_dirs:
        if not directory.is_dir():
            continue
        for path in json_files(directory):
            if path.name.lower() == "summary.json":
                continue
            try:
                payload = load(path)
            except Exception:
                continue
            rid = resource_id(path, payload)
            if rid is not None and isinstance(payload.get("records"), list):
                result.setdefault(rid, []).append(path)
    return result


def payload_translations(payload: dict[str, Any]) -> tuple[str | None, ...]:
    values = []
    for record in payload.get("records", []):
        if not isinstance(record, dict):
            values.append(None)
        else:
            value, _key = get_translation(record)
            values.append(value)
    return tuple(values)


def migrate(target_dirs: list[Path], legacy_dir: Path | None,
            seed_dir: Path | None) -> dict[str, Any]:
    existing_targets = [p for p in target_dirs if p.is_dir()]
    if not existing_targets:
        raise FileNotFoundError("no target dump directories were found")
    by_id = discover_targets(existing_targets)
    seed_candidates: dict[Path, list[tuple[Path, dict[str, Any], list[tuple[int, str]], int, int, dict[int, dict[str, Any]]]]] = {}
    legacy_candidates: dict[Path, list[tuple[Path, dict[str, Any], list[tuple[int, str]], int]]] = {}
    skipped: list[dict[str, str]] = []
    seed_paths = json_files(seed_dir) if seed_dir is not None else []
    seed_translated_files = 0
    seed_required_sources: set[str] = set()
    seed_matched_sources: set[str] = set()
    seed_conflicting_sources: set[str] = set()
    seed_verification: dict[str, str] = {}

    for source_path in seed_paths:
        if source_path.name.lower() == "summary.json":
            skipped.append({"source": str(source_path), "reason": "summary files are not translation dumps"})
            continue
        seed_required_sources.add(str(source_path))
        try:
            source = load(source_path)
        except Exception as exc:
            skipped.append({"source": str(source_path), "reason": f"invalid JSON: {exc}"})
            continue
        source_has_translation = any(
            isinstance(record, dict) and any(k in record for k in TRANSLATION_FIELDS)
            for record in source.get("records", [])
        )
        if source_has_translation:
            seed_translated_files += 1
        rid = resource_id(source_path, source)
        if rid is None:
            skipped.append({"source": str(source_path), "reason": "resource ID not found in resource_id/id or filename"})
            continue
        possible = by_id.get(rid, [])
        matches: list[tuple[Path, dict[str, Any], list[tuple[int, str]], int, dict[int, dict[str, Any]]]] = []
        reasons: list[str] = []
        for target_path in possible:
            try:
                target = load(target_path)
                record_upgrades: dict[int, dict[str, Any]] = {}
                try:
                    updates, recognized = validate_canonical_pair(source_path, source, target_path, target, rid)
                    verification_rank = 3  # identical source hash + full record identity
                except Exception as canonical_exc:
                    # Route to a compatibility adapter only when the SOURCE
                    # actually declares that legacy format. Never mask a
                    # canonical validation failure with an unrelated error.
                    if source.get("format") == "EPICA raw dialogue / type-4 pointer table":
                        updates, recognized = validate_raw_dialogue_pair(source, target, rid)
                        verification_rank = 2  # matching resource hash + original bytes/pointers
                    elif (source.get("format") == "event-be16-block-bank"
                          and target.get("format") == "event-be16-block-bank"):
                        try:
                            updates, recognized, record_upgrades = validate_event_pointer_bounded_pair(source, target, rid)
                        except Exception as event_exc:
                            raise ValueError(
                                f"canonical validation failed ({canonical_exc}); "
                                f"event compatibility validation failed ({event_exc})"
                            ) from event_exc
                        verification_rank = 3  # identical source SHA + full raw record identity
                    elif target.get("format") == "nested-le32-le16-text-bank":
                        try:
                            updates, recognized, same_sha = validate_nested_structural_pair(source, target, rid)
                        except Exception as structural_exc:
                            raise ValueError(
                                f"seed format={source.get('format')!r}, target format={target.get('format')!r}; "
                                f"canonical validation failed ({canonical_exc}); "
                                f"nested identity validation failed ({structural_exc})"
                            ) from structural_exc
                        verification_rank = 3 if same_sha else 2
                    else:
                        raise ValueError(f"canonical validation failed: {canonical_exc}") from canonical_exc
                if recognized == 0:
                    raise ValueError("file has no translation values to import")
                matches.append((target_path, target, updates, recognized, record_upgrades))
            except Exception as exc:
                reasons.append(f"{target_path}: {exc}")
        if len(matches) == 1:
            target_path, source_target, updates, recognized, record_upgrades = matches[0]
            seed_candidates.setdefault(target_path, []).append(
                (source_path, source, updates, recognized, verification_rank, record_upgrades)
            )
            seed_verification[str(source_path)] = (
                "source_sha256+verified structure/pointers+original CP932 record bytes (decoded text display is not identity)"
                if verification_rank == 3 else
                "resource_id+full nested pointer/segment metadata+all original CP932 record bytes (decoded text display is not identity); whole-resource SHA differs"
            )
            if source_has_translation:
                seed_matched_sources.add(str(source_path))
        elif len(matches) > 1:
            skipped.append({"source": str(source_path), "reason": "ambiguous: more than one target matched this resource ID"})
        else:
            detail = reasons[0] if reasons else "no target with this resource ID"
            skipped.append({"source": str(source_path), "reason": f"not imported: {detail}"})

    seed_text_paths = sorted(
        path for path in (seed_dir.rglob("*") if seed_dir is not None and seed_dir.is_dir() else [])
        if path.is_file() and path.suffix.lower() == ".txt" and path.name.lower() not in ("readme.txt", "readme_ru.txt")
    )
    for source_path in seed_text_paths:
        seed_required_sources.add(str(source_path))
        try:
            rid, updates = parse_legacy_dialogue_text(source_path)
            seed_translated_files += 1
            possible = [p for p in by_id.get(rid, []) if p.parent.name.upper() == "D_LZSS_NESTED"]
            matches: list[tuple[Path, dict[str, Any], list[tuple[int, str]], int, dict[int, dict[str, Any]]]] = []
            reasons: list[str] = []
            for target_path in possible:
                try:
                    target = load(target_path)
                    if target.get("format") != "nested-le32-le16-text-bank":
                        raise ValueError("target is not a D nested text bank")
                    if int(target.get("resource_id", rid)) != rid:
                        raise ValueError("resource_id differs")
                    if len(target.get("records", [])) != len(updates):
                        raise ValueError(f"target has {len(target.get('records', []))} records; TXT has {len(updates)}")
                    # Text exports do not carry the source SHA; index completeness,
                    # exact count, and the pinned original EPICA are the safeguards.
                    matches.append((target_path, target, updates, len(updates)))
                except Exception as exc:
                    reasons.append(f"{target_path}: {exc}")
            if len(matches) == 1:
                target_path, _target, updates, count = matches[0]
                seed_candidates.setdefault(target_path, []).append((source_path, {"format": "legacy-dialogue-txt"}, updates, count, 1))
                seed_matched_sources.add(str(source_path))
            elif len(matches) > 1:
                skipped.append({"source": str(source_path), "reason": "ambiguous: more than one D target matched this resource ID"})
            else:
                detail = reasons[0] if reasons else "no D target with this resource ID"
                skipped.append({"source": str(source_path), "reason": f"old TXT not imported: {detail}"})
        except Exception as exc:
            skipped.append({"source": str(source_path), "reason": f"old TXT not imported: {exc}"})

    # Old D_LZSS_NESTED dumps are a read-only fallback for D only.
    if legacy_dir is not None and legacy_dir.is_dir():
        d_targets = [p for p in existing_targets if p.name.upper() == "D_LZSS_NESTED"]
        if d_targets:
            for source_path in json_files(legacy_dir):
                try:
                    source = load(source_path)
                    rid = resource_id(source_path, source)
                    if rid is None:
                        raise ValueError("legacy resource ID not found")
                    for target_dir in d_targets:
                        target_path = target_dir / f"{rid:04d}.json"
                        if not target_path.is_file():
                            continue
                        target = load(target_path)
                        updates, recognized = validate_canonical_pair(source_path, source, target_path, target, rid)
                        if recognized:
                            legacy_candidates.setdefault(target_path, []).append((source_path, source, updates, recognized))
                except Exception as exc:
                    skipped.append({"source": str(source_path), "reason": f"legacy not imported: {exc}"})

    selected: list[tuple[Path, Path, list[tuple[int, str]], int, str, dict[int, dict[str, Any]]]] = []
    for target_path in sorted(set(seed_candidates) | set(legacy_candidates)):
        seeds = seed_candidates.get(target_path, [])
        kind = "seed"
        candidates = seeds
        if candidates:
            # Prefer the strongest evidence when the same resource was supplied
            # in several old formats: canonical SHA+record identity > raw-dialogue
            # resource SHA+byte identity > legacy human-readable TXT.
            best_rank = max(item[4] for item in candidates)
            best = [item for item in candidates if item[4] == best_rank]
            for weaker in (item for item in candidates if item[4] < best_rank):
                skipped.append({"source": str(weaker[0]),
                                "reason": f"superseded by a more strongly verified seed for {target_path}"})
            candidates = best
        else:
            candidates = legacy_candidates.get(target_path, [])
            kind = "legacy"
        if not candidates:
            continue
        if len(candidates) > 1:
            first = candidates[0][2]
            first_upgrades = candidates[0][5] if kind == "seed" and len(candidates[0]) > 5 else {}
            if any(
                item[2] != first
                or (item[5] if kind == "seed" and len(item) > 5 else {}) != first_upgrades
                for item in candidates[1:]
            ):
                conflict_sources = [str(x[0]) for x in candidates]
                skipped.append({"source": "; ".join(conflict_sources),
                                "reason": f"conflicting {kind} files with equal verification priority for {target_path}; target left unchanged"})
                if kind == "seed":
                    seed_conflicting_sources.update(conflict_sources)
                continue
        source_path, _payload, updates, recognized = candidates[0][:4]
        record_upgrades = candidates[0][5] if kind == "seed" and len(candidates[0]) > 5 else {}
        selected.append((source_path, target_path, updates, recognized, kind, record_upgrades))

    for source_path, target_path, updates, _recognized, _kind, record_upgrades in selected:
        target = load(target_path)
        if record_upgrades:
            # The migration adapter has already proved byte-for-byte identity
            # for the one locked -> editable schema refresh. Promote only that
            # record in the staged target and synchronize parser classification
            # statistics from the verified current seed.
            source = load(source_path)
            for index, parser_fields in record_upgrades.items():
                target_record = target["records"][index]
                target_record.update(parser_fields)
                target_record.pop("lock_reason", None)
            target["stats"] = source["stats"]
        for index, value in updates:
            target["records"][index]["translation"] = value
        temp = target_path.with_suffix(target_path.suffix + ".migration.tmp")
        temp.write_text(json.dumps(target, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(target_path)

    ignored_non_json: list[str] = []
    if seed_dir is not None and seed_dir.is_dir():
        ignored_non_json = [str(p) for p in sorted(seed_dir.rglob("*"))
                            if p.is_file() and p.suffix.lower() not in (".json", ".txt")]
    def verification_label(source_path: Path) -> str:
        if str(source_path) in seed_verification:
            return seed_verification[str(source_path)]
        if source_path.suffix.lower() == ".txt":
            return "resource_id+record_count+complete_indices; original EPICA SHA pinned"
        try:
            source_payload = load(source_path)
        except Exception:
            return "unverified input; see skip reason"
        if source_payload.get("format") == "EPICA raw dialogue / type-4 pointer table":
            return "resource_sha256+resource_size+pointer_table+original_record_bytes"
        return "source_sha256+full metadata+record identity"

    return {
        "seed_json_files_found": len(seed_paths),
        "seed_legacy_txt_files_found": len(seed_text_paths),
        "seed_files_with_translation_fields": seed_translated_files,
        "seed_files_not_matched": sorted(seed_required_sources - seed_matched_sources),
        "seed_files_conflicting": sorted(seed_conflicting_sources),
        "files": len(selected),
        "files_imported": len(selected),
        "seed_files_used": sum(item[4] == "seed" for item in selected),
        "seed_source_files_used": len({str(item[0]) for item in selected if item[4] == "seed"}),
        "legacy_files_used": sum(item[4] == "legacy" for item in selected),
        "records_copied": sum(item[3] for item in selected),
        "records_with_translation": sum(item[3] for item in selected),
        "hash_policy": "seed source_sha256 identifies only the untouched source dump; translated rebuilt resources receive new hashes",
        "skipped": skipped,
        "ignored_non_json_files": ignored_non_json,
        "imported": [{"source": str(src), "target": str(dst), "records": count, "source_kind": kind,
                      "verification": verification_label(src)}
                     for src, dst, _updates, count, kind, _upgrades in selected],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-dirs", nargs="+", required=True, type=Path)
    parser.add_argument("--legacy-dir", type=Path, default=Path("DUMPS/INNER_LZSS"))
    parser.add_argument("--seed-dir", type=Path, default=Path("seed"))
    parser.add_argument("--report", type=Path, default=Path("DUMPS/SEED_IMPORT_REPORT_RU.json"))
    args = parser.parse_args()
    result = migrate(args.target_dirs, args.legacy_dir, args.seed_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("\n=== SEED IMPORT REPORT ===")
    print(f"Seed JSON found: {result['seed_json_files_found']}")
    print(f"Legacy TXT dialogue files found: {result['seed_legacy_txt_files_found']}")
    print(f"Seed files with translation fields/sections: {result['seed_files_with_translation_fields']}")
    print(f"Seed targets imported: {result['seed_files_used']}")
    print(f"Seed source files used: {result['seed_source_files_used']}")
    print(f"Legacy files imported: {result['legacy_files_used']}")
    print(f"Translation records copied: {result['records_copied']}")
    print(f"Detailed report: {args.report}")
    for item in result["imported"]:
        print(f"IMPORT {item['source']} -> {item['target']} ({item['records']} records; {item['verification']})")
    for item in result["skipped"]:
        print(f"SKIP {item['source']}: {item['reason']}")
    for path in result["ignored_non_json_files"]:
        print(f"IGNORE non-JSON seed file: {path}")
    print("Seed and legacy input files are read-only and are never deleted or changed.")
    if result["seed_files_not_matched"] or result["seed_files_conflicting"]:
        print("ERROR: one or more user seed files were not matched or conflict with another seed. See report; BUILD/INSERT is stopped before modifying game resources.")
        for path in result["seed_files_not_matched"]:
            print(f"UNMATCHED SEED: {path}")
        for path in result["seed_files_conflicting"]:
            print(f"CONFLICTING SEED: {path}")
        return 3
    if not result["files_imported"]:
        print("No compatible translation source found; fresh translation fields remain initialized to source text.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
