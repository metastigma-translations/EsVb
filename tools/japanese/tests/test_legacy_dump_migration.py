import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("migrate_legacy_dumps", TOOL_DIR / "migrate_legacy_dumps.py")
if spec is None or spec.loader is None:
    raise RuntimeError("cannot load migrate_legacy_dumps.py")
migration = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = migration
spec.loader.exec_module(migration)

import jp_text_tool as jp


def sample_dump(translation, resource_id=481, fmt="nested-le32-le16-text-bank", source_sha="abc123"):
    return {
        "format": fmt, "resource_id": resource_id, "source_sha256": source_sha,
        "directory_bytes": 12, "outer_offsets": [12, 14, 24],
        "pointer_width": 2, "pointer_endian": "little", "encoding": "cp932",
        "pointer_count": 1, "segment_count": 2, "table_size": 2, "source_size": 24,
        "records": [{"index": 0, "relative_offset": 2, "original_end": 5,
                     "text": "日本語", "raw_text_hex": "93fa967b8cea", "suffix_hex": "00",
                     "translation": translation}],
    }


class UserSeedMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.seed = self.root / "seed"
        self.legacy = self.root / "DUMPS/INNER_LZSS"
        self.a = self.root / "DUMPS/A_BE16"
        self.b = self.root / "DUMPS/B_EVENT_BE16"
        self.c = self.root / "DUMPS/C_NESTED"
        self.d = self.root / "DUMPS/D_LZSS_NESTED"
        for path in (self.seed, self.legacy, self.a, self.b, self.c, self.d):
            path.mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def migrate(self):
        return migration.migrate([self.a, self.b, self.c, self.d], self.legacy, self.seed)

    def test_discovers_arbitrary_user_seed_filename_and_resource_id(self):
        self.write(self.seed / "my_own_translation_backup.json", sample_dump("Мой перевод"))
        target = sample_dump("日本語")
        self.write(self.d / "0481.json", target)
        result = self.migrate()
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Мой перевод")
        self.assertEqual(result["seed_files_used"], 1)

    def test_discovers_seed_by_numeric_id_in_filename(self):
        source = sample_dump("Перевод по имени файла", resource_id=482)
        source.pop("resource_id")
        self.write(self.seed / "ID482_RU_seed.json", source)
        self.write(self.c / "0482.json", sample_dump("日本語", resource_id=482,
                                                       fmt="nested-le32-le16-text-bank"))
        result = self.migrate()
        got = json.loads((self.c / "0482.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Перевод по имени файла")
        self.assertEqual(result["seed_files_used"], 1)

    def test_seed_scans_multiple_a_b_c_d_targets_without_hardcoded_ids(self):
        cases = [
            (self.a, 357, "be16-prefixed-text-bank"),
            (self.b, 120, "event-be16-block-bank"),
            (self.c, 563, "nested-le32-le16-text-bank"),
            (self.d, 590, "nested-le32-le16-text-bank"),
        ]
        for directory, rid, fmt in cases:
            self.write(directory / f"{rid:04d}.json", sample_dump("日本語", rid, fmt))
            self.write(self.seed / f"custom_{rid:04d}.json", sample_dump(f"RU-{rid}", rid, fmt))
        result = self.migrate()
        for directory, rid, _fmt in cases:
            got = json.loads((directory / f"{rid:04d}.json").read_text(encoding="utf-8"))
            self.assertEqual(got["records"][0]["translation"], f"RU-{rid}")
        self.assertEqual(result["seed_files_used"], 4)

    def test_user_seed_has_priority_over_legacy_dump(self):
        self.write(self.d / "0481.json", sample_dump("日本語"))
        self.write(self.legacy / "0481.json", sample_dump("Старый перевод"))
        self.write(self.seed / "0481_user.json", sample_dump("Мой новый перевод"))
        result = self.migrate()
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Мой новый перевод")
        self.assertEqual(result["seed_files_used"], 1)
        self.assertEqual(result["legacy_files_used"], 0)

    def test_legacy_is_used_as_fallback(self):
        self.write(self.d / "0481.json", sample_dump("日本語"))
        self.write(self.legacy / "0481.json", sample_dump("Старый перевод"))
        result = self.migrate()
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Старый перевод")
        self.assertEqual(result["legacy_files_used"], 1)

    def test_missing_seed_directory_is_not_a_build_dependency(self):
        self.write(self.d / "0481.json", sample_dump("日本語"))
        result = migration.migrate([self.a, self.b, self.c, self.d], self.legacy,
                                   self.root / "seed_was_deleted")
        self.assertEqual(result["files"], 0)
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "日本語")

    def test_incompatible_seed_is_skipped_not_required(self):
        self.write(self.d / "0481.json", sample_dump("日本語"))
        stale = sample_dump("Не переносить", source_sha="different")
        stale["records"][0]["raw_text_hex"] = "deadbeef"
        self.write(self.seed / "0481_stale.json", stale)
        result = self.migrate()
        self.assertEqual(result["files"], 0)
        self.assertTrue(result["skipped"])
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "日本語")

    def test_previous_event_seed_keeps_translations_when_unterminated_block_is_unlocked(self):
        import struct
        # Build a compact Event BE16 resource with one NUL-terminated block and
        # one valid CP932 block whose end is defined only by the next pointer.
        block0 = b"\x01\x02\x03" + "ランディ".encode("cp932") + b"\x00"
        block1 = b"\x00\x01\x00" + "カモーシュ\r\n「・・・・・・・・・".encode("cp932")
        table_size = 4
        pointer1 = table_size + len(block0)
        raw = (struct.pack(">HH", 0x0004, 4)
               + struct.pack(">HH", table_size, pointer1)
               + block0 + block1)
        fresh = jp.initialize_translation_fields(jp.parse_event_be16_bank(raw))
        fresh["resource_id"] = 120
        fresh["header_prefix_hex"] = raw[:fresh["table_base"]].hex()

        old = json.loads(json.dumps(fresh, ensure_ascii=False))
        old["stats"] = {"editable": 1, "empty": 0, "locked": 1}
        old_record = old["records"][1]
        old_record.update({
            "status": "locked", "lock_reason": "unterminated block",
            "prefix_hex": "", "raw_text_hex": None, "text": "",
            "suffix_hex": "", "terminator_present": None,
            "translation": None,
        })
        old["records"][0]["translation"] = "Старый перевод Рэнди"
        # The source seed is the old schema; the fresh dump uses the fixed parser.
        self.write(self.seed / "0120.json", old)
        self.write(self.b / "0120.json", fresh)
        before_seed = (self.seed / "0120.json").read_bytes()

        result = self.migrate()
        migrated = json.loads((self.b / "0120.json").read_text(encoding="utf-8"))
        self.assertEqual(result["seed_files_used"], 1)
        self.assertEqual(migrated["records"][0]["translation"], "Старый перевод Рэнди")
        self.assertEqual(migrated["records"][1]["status"], "editable")
        self.assertEqual(migrated["records"][1]["text"], "カモーシュ\r\n「・・・・・・・・・")
        self.assertEqual(migrated["records"][1]["translation"], migrated["records"][1]["text"])
        self.assertEqual(migrated["stats"], {"editable": 2, "empty": 0, "locked": 0})
        self.assertEqual((self.seed / "0120.json").read_bytes(), before_seed)

    def test_current_event_seed_refreshes_stale_locked_target_and_inserts_translation(self):
        import struct
        # The user's current seed was generated by the fixed parser, but their
        # existing DUMPS/B_EVENT_BE16 file predates that parser and still marks
        # this valid unterminated pointer-bounded CP932 block as locked.
        block0 = b"\x01\x02\x03" + "ランディ".encode("cp932") + b"\x00"
        block1 = b"\x00\x01\x00" + "カモーシュ\r\n「・・・・・・・・・\r\n".encode("cp932")
        table_size = 4
        pointer1 = table_size + len(block0)
        raw = (struct.pack(">HH", 0x0004, 4)
               + struct.pack(">HH", table_size, pointer1)
               + block0 + block1)
        current = jp.initialize_translation_fields(jp.parse_event_be16_bank(raw))
        current["resource_id"] = 120
        current["header_prefix_hex"] = raw[:current["table_base"]].hex()
        current["records"][1]["translation"] = "Камош:\r\n.........\r\n"

        stale = json.loads(json.dumps(current, ensure_ascii=False))
        stale["stats"] = {"editable": 1, "empty": 0, "locked": 1}
        stale_record = stale["records"][1]
        stale_record.update({
            "status": "locked", "lock_reason": "unterminated block",
            "prefix_hex": "", "raw_text_hex": "", "text": "",
            "suffix_hex": "", "terminator_present": None,
            "translation": None,
        })
        self.write(self.seed / "0120.json", current)
        self.write(self.b / "0120.json", stale)

        result = self.migrate()
        migrated = json.loads((self.b / "0120.json").read_text(encoding="utf-8"))
        self.assertEqual(result["seed_files_used"], 1)
        self.assertEqual(result["records_copied"], 2)
        self.assertEqual(migrated["records"][1]["status"], "editable")
        self.assertEqual(migrated["records"][1]["text"], "カモーシュ\r\n「・・・・・・・・・\r\n")
        self.assertEqual(migrated["records"][1]["translation"], "Камош:\r\n.........\r\n")
        self.assertEqual(migrated["stats"], {"editable": 2, "empty": 0, "locked": 0})

        rebuilt = jp.build_event_be16_bank(migrated)
        checked = jp.parse_event_be16_bank(rebuilt)
        self.assertEqual(checked["records"][1]["text"], "Камош:\r\n.........\r\n")
        self.assertFalse(checked["records"][1]["terminator_present"])

    def test_seed_and_legacy_sources_are_never_modified(self):
        self.write(self.d / "0481.json", sample_dump("日本語"))
        seed_file = self.seed / "0481.json"
        legacy_file = self.legacy / "0481.json"
        self.write(seed_file, sample_dump("Русский seed"))
        self.write(legacy_file, sample_dump("Старый перевод"))
        before_seed = seed_file.read_bytes()
        before_legacy = legacy_file.read_bytes()
        self.migrate()
        self.assertEqual(seed_file.read_bytes(), before_seed)
        self.assertEqual(legacy_file.read_bytes(), before_legacy)

    def test_imports_legacy_raw_dialogue_with_resource_sha_and_offsets(self):
        raw_text = "ランディ\r\n「やめろ！"
        raw_text_hex = raw_text.encode("cp932").hex()
        prefix = "010101"
        raw_hex = prefix + raw_text_hex + "00"
        source = {
            "format": "EPICA raw dialogue / type-4 pointer table",
            "resource_id": 120, "resource_size": 400,
            "resource_sha256": "a" * 64,
            "header": {"pointer_table_offset": 20, "pointer_count": 4},
            "records": [{"record_index": 0, "resource_offset": 28,
                         "resource_end_offset": 28 + len(bytes.fromhex(raw_hex)),
                         "control_prefix_hex": prefix, "raw_hex": " ".join(raw_hex[i:i+2] for i in range(0,len(raw_hex),2)),
                         "text_cp932": raw_text, "translation": "Рэнди\n«Прекрати！"}],
        }
        target = {
            "format": "event-be16-block-bank", "resource_id": 120,
            "source_size": 400, "source_sha256": "a" * 64,
            "table_base": 20, "pointer_count": 4,
            "records": [{"index": 0, "original_offset": 28, "original_end": 28 + len(bytes.fromhex(raw_hex)),
                         "status": "editable", "prefix_hex": prefix,
                         "raw_text_hex": raw_text_hex, "suffix_hex": "00", "text": raw_text}],
        }
        self.write(self.seed / "old_raw_120.json", source)
        self.write(self.b / "0120.json", target)
        result = self.migrate()
        got = json.loads((self.b / "0120.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Рэнди\n«Прекрати！")
        self.assertEqual(result["seed_files_used"], 1)


    def test_imports_old_numbered_ru_dialogue_txt(self):
        old_text = (
            "ESVB — НАЧАЛЬНАЯ СЦЕНА\n"
            "EPICA resource ID 481; 2 записей; Japanese source bank CP932.\n\n"
            "[00]\nРэнди\n「Привет！\n\n"
            "[01]\nКамош\n「Готов？\n"
        )
        (self.seed / "ID481_RU_dialogue.txt").write_text(old_text, encoding="utf-8")
        target = sample_dump("日本語", resource_id=481)
        target["records"].append({"index": 1, "relative_offset": 8, "original_end": 16,
                                  "text": "日本語２", "raw_text_hex": "93fa967b32", "suffix_hex": "00",
                                  "translation": "日本語２"})
        target["records"][0].update({"relative_offset": 2, "original_end": 8})
        self.write(self.d / "0481.json", target)
        result = self.migrate()
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Рэнди\n「Привет！")
        self.assertEqual(got["records"][1]["translation"], "Камош\n「Готов？")
        self.assertEqual(result["seed_files_used"], 1)


    def test_imports_old_txt_without_header_using_id_filename_and_one_based_indices(self):
        content = "[01]\nСпикер\n「Первая строка！\n\n[02]\nСпикер2\n「Вторая строка？\n"
        (self.seed / "ID482_RU_dialogue.txt").write_text(content, encoding="utf-8")
        target = sample_dump("日本語", resource_id=482)
        target["records"].append({"index": 1, "relative_offset": 8, "original_end": 16,
                                  "text": "日本語２", "raw_text_hex": "93fa967b32", "suffix_hex": "00",
                                  "translation": "日本語２"})
        target["records"][0].update({"relative_offset": 2, "original_end": 8})
        self.write(self.d / "0482.json", target)
        result = self.migrate()
        got = json.loads((self.d / "0482.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Спикер\n「Первая строка！")
        self.assertEqual(got["records"][1]["translation"], "Спикер2\n「Вторая строка？")
        self.assertEqual(result["seed_files_used"], 1)

    def test_seed_json_with_utf8_bom_is_discovered(self):
        value = sample_dump("BOM translation")
        path = self.seed / "0481_bom.json"
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8-sig")
        self.write(self.d / "0481.json", sample_dump("日本語"))
        result = self.migrate()
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "BOM translation")
        self.assertEqual(result["seed_files_used"], 1)

    def test_nested_seed_uses_raw_cp932_bytes_when_display_text_differs(self):
        source = sample_dump("Русский перевод")
        source["records"][0]["text"] = "Другая Unicode-строка из старого декодера"
        target = sample_dump("日本語")
        self.write(self.seed / "0481_old_decode.json", source)
        self.write(self.d / "0481.json", target)
        result = self.migrate()
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "Русский перевод")
        self.assertEqual(got["records"][0]["text"], "日本語")
        self.assertEqual(result["records_copied"], 1)

    def test_nested_seed_still_rejects_different_original_bytes(self):
        source = sample_dump("Не переносить")
        source["records"][0]["raw_text_hex"] = "deadbeef"
        self.write(self.seed / "0481_wrong_raw.json", source)
        self.write(self.d / "0481.json", sample_dump("日本語"))
        result = self.migrate()
        got = json.loads((self.d / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(got["records"][0]["translation"], "日本語")
        self.assertEqual(result["records_copied"], 0)
        self.assertIn("byte identity differs: raw_text_hex", result["skipped"][0]["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
