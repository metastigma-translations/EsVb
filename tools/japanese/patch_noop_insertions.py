#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install resource-level no-op guards in the generated JP text inserter."""
from __future__ import annotations

import re

NOOP_MARKER = "# EPICA no-op text insertion: never re-encode a bank without changed translation records."
EVENT_TEXT_COMPAT_MARKER = "# EPICA Event text compatibility: preserve original bytes and migrate legacy text edits."

NOOP_HELPERS = r'''# EPICA no-op text insertion: never re-encode a bank without changed translation records.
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
                         "status", "lock_reason", "prefix_hex", "raw_text_hex", "suffix_hex")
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
        if kind == "event" and source_record.get("status") == "editable":
            # EPICA Event text compatibility: preserve original bytes and migrate legacy text edits.
            # The original CP932 bytes (raw_hex/raw_text_hex) are the identity.
            # Older user-edited dumps sometimes replace the decoded display
            # field "text" instead of adding "translation". Accept that legacy
            # form only after every original byte/offset/header field above has
            # matched the source, then move the edit into the canonical field.
            edited_text = str(record.get("text", source_record.get("text", "")))
            original_text = str(source_record.get("text", ""))
            if edited_text != original_text:
                explicit_translation = record.get("translation")
                if explicit_translation is None:
                    record["translation"] = edited_text
                    record["text"] = source_record["text"]
                    print(
                        f"NOTICE: event record {index}: preserved the edited legacy "
                        "text value as translation; original CP932 bytes remain verified."
                    )
                elif str(explicit_translation) == edited_text:
                    record["text"] = source_record["text"]
                else:
                    raise ValueError(
                        f"record {index}: both text and translation contain different edits; "
                        "restore text from a fresh dump and keep the Russian value in translation"
                    )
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


'''

NOOP_BE16_COMMAND = r'''def cmd_insert_be16_range(args: argparse.Namespace) -> int:
    return insert_range(
        Path(args.workdir), Path(args.dump_dir), Path(args.output_workdir),
        list(range(args.start, args.end + 1)), "be16", args.encoding,
    )
'''

NOOP_INSERT_RANGE = r'''def insert_range(workdir: Path, dumpdir: Path, output_workdir: Path,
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
'''

def patch_noop_insertions(source: str) -> str:
    """Patch no-op resource skipping idempotently; upgrade older installed guards."""
    if NOOP_MARKER in source:
        if source.count(NOOP_MARKER) != 1 or source.count("def changed_translation_count(") != 1:
            raise ValueError("no-op insertion patch marker is duplicated or incomplete")
        if source.count("resource bytes preserved, rebuild skipped") != 1:
            raise ValueError("no-op insertion patch body is incomplete")
        if EVENT_TEXT_COMPAT_MARKER not in source:
            # Previously shipped kits already contained the no-op patch marker.
            # Replace only its validator/helper block, preserving the existing
            # range inserter and its byte-preserving no-op behaviour.
            pattern = re.escape(NOOP_MARKER) + r".*?(?=\ndef insert_range\()"
            source, count = re.subn(pattern, lambda _match: NOOP_HELPERS.rstrip(), source,
                                    count=1, flags=re.S)
            if count != 1:
                raise ValueError("cannot upgrade the installed event-text validator")
        if source.count(EVENT_TEXT_COMPAT_MARKER) != 1:
            raise ValueError("event-text compatibility marker is missing or duplicated")
        return source

    be16_pattern = r"def cmd_insert_be16_range\(args: argparse\.Namespace\) -> int:\n.*?(?=\ndef cmd_verify_be16\()"
    source, be16_count = re.subn(be16_pattern, NOOP_BE16_COMMAND, source, count=1, flags=re.S)
    if be16_count != 1:
        raise ValueError("cannot replace BE16 range inserter")

    range_anchor = "def insert_range(workdir: Path, dumpdir: Path, output_workdir: Path,\n"
    if source.count(range_anchor) != 1:
        raise ValueError("cannot find unique generic text range inserter")
    source = source.replace(range_anchor, NOOP_HELPERS + range_anchor, 1)
    range_pattern = r"def insert_range\(workdir: Path, dumpdir: Path, output_workdir: Path,\n.*?(?=\ndef cmd_insert_event_be16_range\()"
    source, range_count = re.subn(range_pattern, NOOP_INSERT_RANGE, source, count=1, flags=re.S)
    if range_count != 1:
        raise ValueError("cannot replace generic text range inserter")
    return source
