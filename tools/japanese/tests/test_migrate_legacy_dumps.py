#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "migrate_legacy_dumps.py"
SPEC = importlib.util.spec_from_file_location("migrate_legacy_dumps_tested", TOOL)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {TOOL}")
MIGRATOR = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MIGRATOR
SPEC.loader.exec_module(MIGRATOR)


def payload(resource_id: int = 481, translation: str = "Русский перевод",
            text: str = "日本語", raw_text_hex: str = "93fa967b8cea",
            source_sha: str = "a" * 64, fmt: str = "nested-le32-le16-text-bank") -> dict:
    return {
        "format": fmt,
        "resource_id": resource_id,
        "source_sha256": source_sha,
        "source_size": 64,
        "directory_bytes": 20,
        "outer_offsets": [48, 64],
        "segment_count": 1,
        "pointer_width": 2,
        "pointer_endian": "little",
        "pointer_count": 1,
        "table_size": 2,
        "encoding": "cp932",
        "records": [{
            "index": 0,
            "relative_offset": 2,
            "original_end": 8,
            "text": text,
            "raw_text_hex": raw_text_hex,
            "suffix_hex": "0000",
            "translation": translation,
        }],
    }


class SeedMigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.target_dir = self.root / "D_LZSS_NESTED"
        self.seed_dir = self.root / "seed"
        self.legacy_dir = self.root / "legacy"
        self.target_dir.mkdir()
        self.seed_dir.mkdir()
        target = payload(source_sha="b" * 64)
        (self.target_dir / "0481.json").write_text(
            json.dumps(target, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def migrate(self) -> dict:
        return MIGRATOR.migrate([self.target_dir], self.legacy_dir, self.seed_dir)

    def test_old_nested_seed_uses_original_bytes_when_display_text_differs(self) -> None:
        seed = payload(text="старый декодер показывает иначе", translation="Длинный русский перевод " * 8)
        seed["source_sha256"] = "a" * 64
        seed["format"] = "older nested export"
        path = self.seed_dir / "nested" / "0481.json"
        path.parent.mkdir()
        original = (json.dumps(seed, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        path.write_bytes(original)

        report = self.migrate()
        target = json.loads((self.target_dir / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(report["seed_files_used"], 1)
        self.assertEqual(report["records_copied"], 1)
        self.assertEqual(report["seed_files_not_matched"], [])
        self.assertEqual(target["records"][0]["translation"], seed["records"][0]["translation"])
        self.assertEqual(target["records"][0]["text"], "日本語")
        self.assertEqual(target["source_sha256"], "b" * 64)
        self.assertEqual(path.read_bytes(), original)

    def test_changed_original_bytes_are_rejected(self) -> None:
        seed = payload(raw_text_hex="deadbeef", source_sha="a" * 64)
        seed_path = self.seed_dir / "0481.json"
        seed_path.write_text(json.dumps(seed, ensure_ascii=False), encoding="utf-8")
        report = self.migrate()
        self.assertEqual(report["seed_files_used"], 0)
        self.assertEqual(len(report["seed_files_not_matched"]), 1)
        self.assertIn("raw_text_hex", report["skipped"][0]["reason"])

    def test_conflicting_seeds_for_same_resource_are_not_guessed(self) -> None:
        first = payload(translation="Первый вариант")
        second = payload(translation="Второй вариант")
        (self.seed_dir / "one_0481.json").write_text(json.dumps(first, ensure_ascii=False), encoding="utf-8")
        (self.seed_dir / "two_0481.json").write_text(json.dumps(second, ensure_ascii=False), encoding="utf-8")
        report = self.migrate()
        target = json.loads((self.target_dir / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(report["seed_files_used"], 0)
        self.assertEqual(len(report["seed_files_conflicting"]), 2)
        self.assertEqual(target["records"][0]["translation"], "Русский перевод")

    def test_empty_seed_directory_is_a_valid_noop(self) -> None:
        report = self.migrate()
        self.assertEqual(report["seed_json_files_found"], 0)
        self.assertEqual(report["records_copied"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
