#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Connect the validated inner-LZSS set to jp_text_tool's existing nested inserter."""
from __future__ import annotations
import argparse, csv, hashlib, json, shutil, sys
from pathlib import Path
TOOL_DIR = Path(__file__).resolve().parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))
try:
    import jp_text_tool as jp
except ImportError as exc:
    raise SystemExit("jp_text_tool.py is missing; extract the complete two-BAT kit again.") from exc

MODE = "dynamic-header-final-boundary"
INNER_FORMAT = "EPICA resource LZSS / dynamic segment directory"

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def collect(workdir: Path, check_sha: bool = True):
    manifest_path = workdir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"EPICA manifest missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError(f"not an EPICA work directory: {workdir}")
    items = []
    for entry in manifest.get("entries", []):
        if entry.get("decode_mode") != MODE:
            continue
        rid = int(entry["id"])
        meta = entry.get("inner_lzss", {})
        if entry.get("codec") != "lzss" or meta.get("format") != INNER_FORMAT:
            raise ValueError(f"ID{rid:03d}: incomplete inner-LZSS metadata")
        source = workdir / entry["file"]
        if not source.is_file():
            raise FileNotFoundError(f"ID{rid:03d}: decoded resource missing")
        data = source.read_bytes()
        if check_sha and sha256(data) != entry.get("decoded_sha256"):
            raise ValueError(f"ID{rid:03d}: decoded SHA differs from manifest; re-dump first")
        parsed = jp.parse_nested_le32_le16_bank(data)
        if parsed["outer_offsets"] != meta.get("segment_boundaries"):
            raise ValueError(f"ID{rid:03d}: LE32 table differs from validated inner-LZSS directory")
        items.append((rid, entry, source))
    items.sort(key=lambda x: x[0])
    expected = manifest.get("inner_lzss_postprocess", {}).get("resource_count")
    if expected is not None and len(items) != int(expected):
        raise ValueError(f"manifest declares {expected} inner-LZSS resources, found {len(items)}")
    if not items:
        raise ValueError("no validated inner-LZSS resources found")
    return items

def dump_resources(workdir: Path, output_dir: Path, encoding: str = "cp932"):
    items = collect(workdir)
    if output_dir.exists():
        raise FileExistsError(f"dump directory already exists: {output_dir}")
    output_dir.mkdir(parents=True)
    rows, total = [], 0
    try:
        for rid, _entry, source in items:
            data = source.read_bytes()
            dump = jp.parse_nested_le32_le16_bank(data, encoding)
            for record in dump["records"]:
                record.setdefault("translation", record["text"])
            dump["resource_id"] = rid
            dump["source_file"] = source.name
            target = output_dir / f"{rid:04d}.json"
            target.write_text(json.dumps(dump, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            total += len(dump["records"])
            rows.append({"resource_id": rid, "source_size": len(data),
                         "segment_count": dump["segment_count"],
                         "pointer_count": dump["pointer_count"],
                         "first_text": dump["records"][0]["text"] if dump["records"] else "",
                         "dump_file": target.name})
        with (output_dir / "summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        summary = {"format": "inner-LZSS nested LE32/LE16 text dumps",
                   "resource_count": len(items), "record_count": total,
                   "resources": rows, "inserter": "jp_text_tool.py/build_nested_le32_le16_bank"}
        (output_dir / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return summary
    except Exception:
        shutil.rmtree(output_dir, ignore_errors=True)
        raise

def insert_resources(workdir: Path, dump_dir: Path, output_workdir: Path, encoding: str = "cp932"):
    items = collect(workdir)
    if output_workdir.exists():
        raise FileExistsError(f"output work directory already exists: {output_workdir}")
    shutil.copytree(workdir, output_workdir)
    rows, changed_resources, changed_records, total = [], 0, 0, 0
    try:
        for rid, _entry, source in items:
            dump_path = dump_dir / f"{rid:04d}.json"
            if not dump_path.is_file():
                raise FileNotFoundError(f"ID{rid:03d}: JSON dump missing: {dump_path}")
            dump = json.loads(dump_path.read_text(encoding="utf-8"))
            original = source.read_bytes()
            if dump.get("source_sha256") != sha256(original):
                raise ValueError(f"ID{rid:03d}: dump SHA does not match decoded source; re-dump first")
            parsed = jp.parse_nested_le32_le16_bank(original, encoding)
            immutable_dump_fields = (
                "format", "directory_bytes", "outer_offsets", "segment_count",
                "pointer_width", "pointer_endian", "pointer_count", "table_size",
                "encoding", "source_size", "source_sha256",
            )
            for field in immutable_dump_fields:
                if dump.get(field) != parsed.get(field):
                    raise ValueError(f"ID{rid:03d}: JSON metadata field {field} was edited")
            records = dump.get("records")
            if not isinstance(records, list) or len(records) != parsed["pointer_count"]:
                raise ValueError(f"ID{rid:03d}: JSON record list/count mismatch")
            immutable_record_fields = (
                "index", "relative_offset", "original_end", "text",
                "raw_text_hex", "suffix_hex",
            )
            for index, (record, source_record) in enumerate(zip(records, parsed["records"])):
                if not isinstance(record, dict):
                    raise ValueError(f"ID{rid:03d}: record {index} is not a JSON object")
                for field in immutable_record_fields:
                    if record.get(field) != source_record.get(field):
                        raise ValueError(
                            f"ID{rid:03d} record {index}: immutable field {field} was edited; "
                            "only translation may change"
                        )
                record.setdefault("translation", record.get("text", ""))
            changed = sum(str(r.get("translation", r.get("text", ""))) != str(r.get("text", "")) for r in records)
            changed_records += changed
            changed_resources += bool(changed)
            source_sha = sha256(original)
            if changed == 0:
                # Preserve the decoded source resource byte-for-byte. In particular,
                # do not CP932-normalize legacy marker bytes through a Unicode rebuild.
                total += parsed["pointer_count"]
                rows.append({"resource_id": rid, "old_size": len(original), "new_size": len(original),
                             "source_sha256": source_sha, "rebuilt_sha256": source_sha,
                             "source_hash_role": "original-source-provenance-only",
                             "pointer_count": parsed["pointer_count"], "segment_count": parsed["segment_count"],
                             "changed_records": 0, "rebuilt": False})
                continue

            # Only resources with edited translation fields reach the pointer/segment builder.
            rebuilt = jp.build_nested_le32_le16_bank(dump, original, encoding)
            checked = jp.parse_nested_le32_le16_bank(rebuilt, encoding)
            if checked["pointer_count"] != parsed["pointer_count"] or checked["segment_count"] != parsed["segment_count"]:
                raise RuntimeError(f"ID{rid:03d}: rebuilt pointer/segment count differs")
            for expected, actual in zip(records, checked["records"]):
                wanted = str(expected.get("translation", expected.get("text", "")))
                if jp.encode_game_text(actual["text"], encoding) != jp.encode_game_text(wanted, encoding):
                    raise RuntimeError(f"ID{rid:03d} record {expected.get('index')}: inserted text mismatch")
            rebuilt_sha = sha256(rebuilt)
            rebuilt_flag = rebuilt != original
            if rebuilt_flag:
                (output_workdir / "resources" / source.name).write_bytes(rebuilt)
            else:
                rebuilt_sha = source_sha
            total += checked["pointer_count"]
            rows.append({"resource_id": rid, "old_size": len(original), "new_size": len(rebuilt),
                         "source_sha256": source_sha, "rebuilt_sha256": rebuilt_sha,
                         "source_hash_role": "original-source-provenance-only",
                         "pointer_count": checked["pointer_count"], "segment_count": checked["segment_count"],
                         "changed_records": changed, "rebuilt": rebuilt_flag})
        rebuilt_count = sum(bool(row.get("rebuilt")) for row in rows)
        skipped_count = len(rows) - rebuilt_count
        report = {"format": "inner-LZSS nested text insertion report",
                  "resource_count": len(items), "record_count": total,
                  "changed_resource_count": changed_resources, "changed_record_count": changed_records,
                  "rebuilt_resource_count": rebuilt_count, "skipped_unchanged_resource_count": skipped_count,
                  "hash_policy": "source_sha256 identifies the untouched source dump; rebuilt_sha256 identifies the rebuilt resource (equal to source_sha256 when no bytes changed)",
                  "resources": rows, "next_step": "epica_tool.py pack"}
        (output_workdir / "inner_lzss_insert_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return report
    except Exception:
        shutil.rmtree(output_workdir, ignore_errors=True)
        raise

def verify_resources(workdir: Path, dump_dir: Path, encoding: str = "cp932"):
    items = collect(workdir, check_sha=False)
    total, changed = 0, 0
    for rid, _entry, source in items:
        path = dump_dir / f"{rid:04d}.json"
        if not path.is_file():
            raise FileNotFoundError(f"ID{rid:03d}: expected translation JSON missing")
        expected = json.loads(path.read_text(encoding="utf-8"))
        actual = jp.parse_nested_le32_le16_bank(source.read_bytes(), encoding)
        if actual["pointer_count"] != expected.get("pointer_count") or actual["segment_count"] != expected.get("segment_count"):
            raise ValueError(f"ID{rid:03d}: pointer/segment count differs after pack/re-extract")
        for record, rebuilt in zip(expected["records"], actual["records"]):
            text = str(record.get("translation", record.get("text", "")))
            if jp.encode_game_text(rebuilt["text"], encoding) != jp.encode_game_text(text, encoding):
                raise ValueError(f"ID{rid:03d} record {record.get('index')}: packed translation mismatch")
            changed += text != str(record.get("text", ""))
        total += actual["pointer_count"]
    return {"resource_count": len(items), "record_count": total, "verified_translated_records": changed}

def build_parser():
    p = argparse.ArgumentParser(description="Apply jp_text_tool nested LE32/LE16 insertion to inner-LZSS resources")
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("dump")
    d.add_argument("--workdir", required=True)
    d.add_argument("--output-dir", required=True)
    d.add_argument("--encoding", default="cp932")
    d.set_defaults(func=lambda a: dump_resources(Path(a.workdir), Path(a.output_dir), a.encoding))
    i = sub.add_parser("insert")
    i.add_argument("--workdir", required=True)
    i.add_argument("--dump-dir", required=True)
    i.add_argument("--output-workdir", required=True)
    i.add_argument("--encoding", default="cp932")
    i.set_defaults(func=lambda a: insert_resources(Path(a.workdir), Path(a.dump_dir), Path(a.output_workdir), a.encoding))
    v = sub.add_parser("verify")
    v.add_argument("--workdir", required=True)
    v.add_argument("--dump-dir", required=True)
    v.add_argument("--encoding", default="cp932")
    v.set_defaults(func=lambda a: verify_resources(Path(a.workdir), Path(a.dump_dir), a.encoding))
    return p

def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        result = args.func(args)
    except (OSError, ValueError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if result:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
