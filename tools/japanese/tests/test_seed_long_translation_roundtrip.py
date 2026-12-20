#!/usr/bin/env python3
"""Seed import -> expanded nested bank insertion -> final verification."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
KIT_ROOT = TOOL_DIR.parents[1]
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


pipeline = load_module("seed_long_lzss_nested_text", TOOL_DIR / "lzss_nested_text.py")
migrator = load_module("seed_long_migrate", TOOL_DIR / "migrate_legacy_dumps.py")


def make_nested_resource() -> bytes:
    directory_bytes = 0x14
    segment0_start = 0x30
    inner = struct.pack("<HH", 4, 6) + b"A\x00B\x00" + b"\x00" * 8
    segment1 = b"OPAQUE-SEGMENT-ONE!!"
    segment2 = b"OPAQUE-SEGMENT-TWO!!"
    offsets = [segment0_start,
               segment0_start + len(inner),
               segment0_start + len(inner) + len(segment1),
               segment0_start + len(inner) + len(segment1) + len(segment2)]
    header = struct.pack("<I4I", directory_bytes, *offsets)
    return header + b"\x00" * (segment0_start - directory_bytes) + inner + segment1 + segment2


class SeedLongTranslationRoundTripTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.work = self.root / "SOURCE_WORK"
        (self.work / "resources").mkdir(parents=True)
        self.seed = self.root / "seed"
        self.seed.mkdir()
        self.dumps = self.root / "DUMPS" / "D_LZSS_NESTED"
        (self.root / "DUMPS").mkdir(parents=True)
        self.legacy = self.root / "DUMPS" / "INNER_LZSS"
        self.legacy.mkdir(parents=True)
        self.source_bytes = make_nested_resource()
        (self.work / "resources" / "0481.bin").write_bytes(self.source_bytes)
        parsed = pipeline.jp.parse_nested_le32_le16_bank(self.source_bytes)
        entry = {
            "id": 481,
            "file": "resources/0481.bin",
            "codec": "lzss",
            "decode_mode": pipeline.MODE,
            "decoded_size": len(self.source_bytes),
            "decoded_sha256": pipeline.sha256(self.source_bytes),
            "inner_lzss": {
                "format": pipeline.INNER_FORMAT,
                "header_size": parsed["directory_bytes"],
                "segment_boundaries": parsed["outer_offsets"],
                "segment_count": parsed["segment_count"],
            },
        }
        manifest = {
            "format": "EPICA.BIN resource directory",
            "entries": [entry],
            "inner_lzss_postprocess": {"resource_count": 1},
        }
        (self.work / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        pipeline.dump_resources(self.work, self.dumps)

    def tearDown(self):
        self.tmp.cleanup()

    def test_seed_import_and_longer_than_original_translation_rebuild(self):
        dump_path = self.dumps / "0481.json"
        original_dump = json.loads(dump_path.read_text(encoding="utf-8"))
        source_dump = json.loads(json.dumps(original_dump, ensure_ascii=False))
        source_dump["records"][0]["translation"] = "Длинный русский перевод, существенно длиннее исходного A"
        source_dump["records"][1]["translation"] = "Вторая расширенная русская строка вместо B"
        seed_path = self.seed / "my_user_481.json"
        seed_raw = (json.dumps(source_dump, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        seed_path.write_bytes(seed_raw)

        report = migrator.migrate([self.dumps], self.legacy, self.seed)
        self.assertEqual(report["seed_files_used"], 1)
        self.assertEqual(report["records_copied"], 2)
        imported_dump = json.loads(dump_path.read_text(encoding="utf-8"))
        self.assertEqual(imported_dump["records"][0]["translation"], source_dump["records"][0]["translation"])
        self.assertEqual(imported_dump["records"][1]["translation"], source_dump["records"][1]["translation"])
        self.assertEqual(seed_path.read_bytes(), seed_raw, "seed input must remain byte-identical")

        inserted_work = self.root / "INSERTED_WORK"
        insert_report = pipeline.insert_resources(self.work, self.dumps, inserted_work)
        rebuilt = (inserted_work / "resources" / "0481.bin").read_bytes()
        rebuilt_sha = hashlib.sha256(rebuilt).hexdigest()
        source_sha = hashlib.sha256(self.source_bytes).hexdigest()
        self.assertNotEqual(rebuilt_sha, source_sha, "expanded translated resource must have a new hash")
        self.assertGreater(len(rebuilt), len(self.source_bytes), "longer translations must expand the resource")

        rebuilt_parsed = pipeline.jp.parse_nested_le32_le16_bank(rebuilt)
        self.assertEqual(
            pipeline.jp.encode_game_text(rebuilt_parsed["records"][0]["text"]),
            pipeline.jp.encode_game_text(source_dump["records"][0]["translation"]),
        )
        self.assertEqual(
            pipeline.jp.encode_game_text(rebuilt_parsed["records"][1]["text"]),
            pipeline.jp.encode_game_text(source_dump["records"][1]["translation"]),
        )
        self.assertEqual(
            rebuilt[rebuilt_parsed["outer_offsets"][1]:rebuilt_parsed["outer_offsets"][2]],
            b"OPAQUE-SEGMENT-ONE!!",
            "opaque segment 1 must remain byte-identical",
        )
        self.assertEqual(
            rebuilt[rebuilt_parsed["outer_offsets"][2]:rebuilt_parsed["outer_offsets"][3]],
            b"OPAQUE-SEGMENT-TWO!!",
            "opaque segment 2 must remain byte-identical",
        )

        row = insert_report["resources"][0]
        self.assertEqual(row["source_sha256"], source_sha)
        self.assertEqual(row["rebuilt_sha256"], rebuilt_sha)
        self.assertEqual(row["source_hash_role"], "original-source-provenance-only")

        # Simulate the real post-pack fresh unpack: the rebuilt directory
        # and decoded-resource hashes are generated from the rebuilt bytes.
        check_work = self.root / "CHECK_WORK"
        shutil.copytree(inserted_work, check_work)
        check_manifest_path = check_work / "manifest.json"
        check_manifest = json.loads(check_manifest_path.read_text(encoding="utf-8"))
        check_entry = check_manifest["entries"][0]
        check_entry["decoded_size"] = len(rebuilt)
        check_entry["decoded_sha256"] = rebuilt_sha
        check_entry["inner_lzss"]["segment_boundaries"] = rebuilt_parsed["outer_offsets"]
        check_entry["inner_lzss"]["segment_count"] = rebuilt_parsed["segment_count"]
        check_manifest_path.write_text(json.dumps(check_manifest), encoding="utf-8")
        verified = pipeline.verify_resources(check_work, self.dumps)
        self.assertEqual(verified["resource_count"], 1)
        self.assertEqual(verified["verified_translated_records"], 2)

    def test_old_nested_format_label_is_allowed_only_with_exact_record_identity(self):
        dump_path = self.dumps / "0481.json"
        target = json.loads(dump_path.read_text(encoding="utf-8"))
        seed = json.loads(json.dumps(target))
        seed["format"] = "old EsVb nested text dump v0"
        seed["records"][0]["translation"] = "Перевод старого формата"
        (self.seed / "0481_old.json").write_text(json.dumps(seed, ensure_ascii=False), encoding="utf-8")
        report = migrator.migrate([self.dumps], self.legacy, self.seed)
        self.assertEqual(report["records_copied"], 2)
        got = json.loads(dump_path.read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Перевод старого формата")

    def test_old_nested_seed_with_display_text_difference_uses_raw_bytes(self):
        dump_path = self.dumps / "0481.json"
        target = json.loads(dump_path.read_text(encoding="utf-8"))
        seed = json.loads(json.dumps(target))
        seed["format"] = "old EsVb nested text dump v0"
        seed["records"][0]["text"] = "display text differs in old exporter"
        seed["records"][0]["translation"] = "Перенести по исходным байтам"
        (self.seed / "0481_old.json").write_text(json.dumps(seed, ensure_ascii=False), encoding="utf-8")
        report = migrator.migrate([self.dumps], self.legacy, self.seed)
        self.assertEqual(report["seed_files_used"], 1)
        self.assertEqual(report["records_copied"], 2)
        got = json.loads(dump_path.read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Перенести по исходным байтам")
        self.assertEqual(got["records"][0]["text"], target["records"][0]["text"])

    def test_old_nested_seed_with_different_original_bytes_is_rejected(self):
        dump_path = self.dumps / "0481.json"
        target = json.loads(dump_path.read_text(encoding="utf-8"))
        seed = json.loads(json.dumps(target))
        seed["format"] = "old EsVb nested text dump v0"
        seed["records"][0]["raw_text_hex"] = "deadbeef"
        seed["records"][0]["translation"] = "Не переносить"
        (self.seed / "0481_old.json").write_text(json.dumps(seed, ensure_ascii=False), encoding="utf-8")
        report = migrator.migrate([self.dumps], self.legacy, self.seed)
        self.assertEqual(report["seed_files_used"], 0)
        self.assertTrue(report["seed_files_not_matched"])
        reason = report["skipped"][0]["reason"]
        self.assertIn("raw_text_hex", reason)


if __name__ == "__main__":
    unittest.main(verbosity=2)
