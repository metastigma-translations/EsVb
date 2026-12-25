#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract raw CP932 dialogue resources from EPICA.BIN.

The verified type-4 pointer-table format is used by resources 120-175 in the
supplied Japanese EPICA.BIN. This tool is extraction-only; it never rewrites
or repacks resource bytes. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

FORMAT_NAME = "EPICA raw dialogue / type-4 pointer table"


def read_u16_be(data: bytes, offset: int, field: str) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise ValueError(f"{field} at {offset:#x} is outside resource ({len(data):#x} bytes)")
    return struct.unpack_from(">H", data, offset)[0]


def decode_record(raw: bytes, resource_id: Optional[int], pointer: int) -> dict:
    record = {
        "pointer": pointer,
        "raw_length": len(raw),
        "raw_hex": raw.hex(" "),
        "terminator_removed": False,
        "control_prefix_hex": None,
        "text_cp932": "",
        "has_printable_text": False,
        "sentinel": False,
    }
    prefix = f"resource {resource_id}: " if resource_id is not None else ""

    # ID120 has a final pointer to a single 00 byte after the last text block.
    if raw == b"\x00":
        record["sentinel"] = True
        return record
    if len(raw) < 3 or any(value >= 0x20 for value in raw[:3]):
        raise ValueError(
            f"{prefix}pointer {pointer:#x} has no valid 3-byte control prefix: {raw[:3].hex(' ')}"
        )

    body = raw[3:]
    if body.endswith(b"\x00"):
        # Remove exactly one final record terminator; retain any earlier NUL.
        body = body[:-1]
        record["terminator_removed"] = True
    try:
        text = body.decode("cp932", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"{prefix}pointer {pointer:#x} has invalid CP932 after control prefix "
            f"(body offset {exc.start:#x})"
        ) from exc

    record["control_prefix_hex"] = raw[:3].hex(" ")
    record["text_cp932"] = text
    record["has_printable_text"] = any(char.isprintable() for char in text)
    return record


def parse_dialogue_resource(
    data: bytes,
    resource_id: Optional[int] = None,
    archive_offset: Optional[int] = None,
) -> dict:
    """Parse one type-4 resource and retain the pointer-to-record mapping.

    Header +0: BE u16 type (4); +2: BE u16 pointer-table offset.
    At the table, its first BE u16 is the table byte length and first target.
    Thus pointer_count = first_value / 2. Each table pointer is relative to
    the table start. Repeated pointers are valid and are not discarded.
    """
    if len(data) < 4:
        raise ValueError("resource is too short for the 4-byte dialogue header")
    resource_type = read_u16_be(data, 0, "resource type")
    if resource_type != 4:
        raise ValueError(f"not a type-4 raw dialogue resource (header value {resource_type:#x})")

    table_offset = read_u16_be(data, 2, "pointer-table offset")
    table_size = read_u16_be(data, table_offset, "pointer-table byte length")
    if table_size < 2 or table_size & 1:
        raise ValueError(f"invalid pointer-table byte length: {table_size:#x}")
    table_end = table_offset + table_size
    if table_end > len(data):
        raise ValueError(f"pointer table {table_offset:#x}+{table_size:#x} exceeds resource size {len(data):#x}")

    pointer_count = table_size // 2
    pointers = list(struct.unpack_from(">" + "H" * pointer_count, data, table_offset))
    if pointers[0] != table_size:
        raise ValueError(
            f"first pointer does not equal pointer-table byte length: {pointers[0]:#x} != {table_size:#x}"
        )
    if pointers != sorted(pointers):
        raise ValueError("dialogue pointers are not in nondecreasing order")
    if any(pointer < table_size for pointer in pointers):
        raise ValueError("dialogue pointer targets overlap the pointer table")
    if any(table_offset + pointer >= len(data) for pointer in pointers):
        raise ValueError("dialogue pointer target is outside the resource")

    unique_pointers = sorted(set(pointers))
    pointer_to_record: Dict[int, int] = {}
    records = []
    for record_index, pointer in enumerate(unique_pointers):
        start = table_offset + pointer
        end = (
            table_offset + unique_pointers[record_index + 1]
            if record_index + 1 < len(unique_pointers)
            else len(data)
        )
        record = decode_record(data[start:end], resource_id, pointer)
        record.update(
            {
                "record_index": record_index,
                "resource_offset": start,
                "resource_end_offset": end,
                "absolute_epica_offset": archive_offset + start if archive_offset is not None else None,
            }
        )
        records.append(record)
        pointer_to_record[pointer] = record_index

    pointer_entries = [
        {
            "table_index": index,
            "pointer": pointer,
            "resource_offset": table_offset + pointer,
            "record_index": pointer_to_record[pointer],
        }
        for index, pointer in enumerate(pointers)
    ]
    text_count = sum(bool(record["has_printable_text"]) for record in records)
    return {
        "format": FORMAT_NAME,
        "resource_id": resource_id,
        "resource_size": len(data),
        "resource_sha256": hashlib.sha256(data).hexdigest(),
        "archive_resource_offset": archive_offset,
        "header": {
            "type": resource_type,
            "pointer_table_offset": table_offset,
            "pointer_table_size": table_size,
            "pointer_count": pointer_count,
            "data_start": table_end,
        },
        "stats": {
            "pointer_entries": pointer_count,
            "unique_pointer_targets": len(records),
            "text_records": text_count,
            "nontext_or_blank_records": len(records) - text_count,
        },
        "pointer_entries": pointer_entries,
        "records": records,
    }


def parse_id_list(value: str) -> List[int]:
    result = set()
    for item in value.split(","):
        item = item.strip()
        match = re.fullmatch(r"(\d+)(?:\s*-\s*(\d+))?", item)
        if not match:
            raise ValueError(f"invalid resource ID/range: {item!r}")
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) is not None else start
        if end < start:
            raise ValueError(f"descending resource ID range: {item!r}")
        result.update(range(start, end + 1))
    if not result:
        raise ValueError("no resource IDs were selected")
    return sorted(result)


def write_preview(path: Path, parsed: dict) -> None:
    lines = [
        f"# {parsed['format']}",
        f"# resource ID: {parsed['resource_id']}",
        f"# resource SHA-256: {parsed['resource_sha256']}",
        f"# pointer table: +{parsed['header']['pointer_table_offset']:#x}",
        f"# pointer entries: {parsed['stats']['pointer_entries']}",
        f"# unique targets: {parsed['stats']['unique_pointer_targets']}",
        "",
    ]
    indices_by_record: Dict[int, List[int]] = {}
    for entry in parsed["pointer_entries"]:
        indices_by_record.setdefault(entry["record_index"], []).append(entry["table_index"])
    for record in parsed["records"]:
        indices = ", ".join(map(str, indices_by_record[record["record_index"]])) or "-"
        lines.append(
            f"=== record {record['record_index']:03d} resource+{record['resource_offset']:#x} "
            f"(table index: {indices}) ==="
        )
        if record["absolute_epica_offset"] is not None:
            lines.append(f"# EPICA.BIN+{record['absolute_epica_offset']:#x}")
        if record["sentinel"]:
            lines.append("# terminal 00 marker; no dialogue payload")
        else:
            lines.append(f"# control prefix: {record['control_prefix_hex']}")
            # Keep original CRLF and leading ideographic spaces unchanged.
            # Embedded NUL is rendered visibly here; raw_hex remains exact.
            lines.append(record["text_cp932"].replace("\x00", r"\0"))
        lines.append("")
    with path.open("w", encoding="utf-8", newline="") as stream:
        stream.write("\n".join(lines))


def cmd_extract(args: argparse.Namespace) -> int:
    try:
        from epica_tool import EpicaContainer
    except ImportError:  # pragma: no cover - package-style invocation
        from .epica_tool import EpicaContainer

    source = Path(args.container).resolve()
    output = Path(args.output).resolve()
    if output.exists() and any(output.iterdir()) and not args.force:
        raise FileExistsError(f"output directory is not empty: {output} (use --force to overwrite)")
    output.mkdir(parents=True, exist_ok=True)
    container = EpicaContainer(source)
    selected_ids = parse_id_list(args.ids)
    manifest = {
        "format": FORMAT_NAME,
        "source_file": str(source),
        "source_size": len(container.data),
        "source_sha256": hashlib.sha256(container.data).hexdigest(),
        "selected_ids": selected_ids,
        "extracted_ids": [],
        "skipped": [],
    }

    for resource_id in selected_ids:
        if resource_id < 0 or resource_id >= len(container.active):
            manifest["skipped"].append({"resource_id": resource_id, "reason": "ID outside active resource range"})
            continue
        source_record = container.active[resource_id]
        try:
            parsed = parse_dialogue_resource(
                container.payload(resource_id), resource_id, source_record["offset"]
            )
        except ValueError as exc:
            manifest["skipped"].append({"resource_id": resource_id, "reason": str(exc)})
            continue

        stem = f"raw_dialogue_{resource_id:03d}"
        (output / f"{stem}.json").write_text(
            json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        write_preview(output / f"{stem}.txt", parsed)
        manifest["extracted_ids"].append(resource_id)
        print(
            f"OK ID{resource_id:03d}: {parsed['stats']['pointer_entries']} table entries, "
            f"{parsed['stats']['unique_pointer_targets']} unique targets, "
            f"{parsed['stats']['text_records']} text blocks"
        )

    (output / "raw_dialogue_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\nExtracted {len(manifest['extracted_ids'])}/{len(selected_ids)} resources to {output}")
    if manifest["skipped"]:
        print(f"Skipped: {len(manifest['skipped'])} (see raw_dialogue_manifest.json)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Extract raw CP932 dialogue blocks from EPICA.BIN.")
    sub = parser.add_subparsers(dest="command", required=True)
    extract = sub.add_parser("extract", help="export JSON/raw bytes and a readable UTF-8 preview")
    extract.add_argument("container", help="original EPICA.BIN")
    extract.add_argument("-o", "--output", required=True, help="output directory")
    extract.add_argument("--ids", default="120-175", help="comma-separated IDs/ranges (default: 120-175)")
    extract.add_argument("--force", action="store_true", help="allow extraction into a non-empty output directory")
    extract.set_defaults(func=cmd_extract)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, IndexError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
