import importlib.util
import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))
spec = importlib.util.spec_from_file_location("lzss_nested_text", TOOL_DIR / "lzss_nested_text.py")
if spec is None or spec.loader is None:
    raise RuntimeError("cannot load lzss_nested_text.py")
pipeline = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = pipeline
spec.loader.exec_module(pipeline)


def make_nested_lzss_decoded():
    header_size = 0x14
    segment0_start = 0x30
    first = b"A B!"  # Legacy raw ASCII; no-op insertion must preserve these exact bytes.
    second = b"B"
    second_offset = 4 + len(first) + 1
    inner = struct.pack("<HH", 4, second_offset) + first + b"\x00" + second + b"\x00" + b"\x00" * 6
    segment1 = b"OPAQUE-SEG"
    segment2 = b"TAIL"
    boundaries = [segment0_start, segment0_start + len(inner),
                  segment0_start + len(inner) + len(segment1),
                  segment0_start + len(inner) + len(segment1) + len(segment2)]
    header = struct.pack("<I4I", header_size, *boundaries)
    return header + b"\x00" * (segment0_start - header_size) + inner + segment1 + segment2


class InnerLzssNestedPipelineTests(unittest.TestCase):
    def test_ascii_space_and_exclamation_use_custom_marker_slots(self):
        actual = pipeline.jp.encode_game_text("A B!")
        self.assertEqual(actual, bytes.fromhex("41 84 9F 42 84 A6"))

    def test_all_22_custom_punctuation_markers_are_remapped(self):
        source = " ,.・:;?!/…()«»「」『』+-%—"
        actual = pipeline.jp.encode_game_text(source)
        expected = b"".join(bytes((0x84, trail)) for trail in range(0x9F, 0xB5))
        self.assertEqual(actual, expected)

    def test_cyrillic_with_custom_ascii_punctuation_remains_supported(self):
        source = "Ёж: всё готово! Регина"
        expected = (
            "Ёж".encode("cp932") + bytes.fromhex("84 A3 84 9F")
            + "всё".encode("cp932") + bytes.fromhex("84 9F")
            + "готово".encode("cp932") + bytes.fromhex("84 A6 84 9F")
            + "Регина".encode("cp932")
        )
        self.assertEqual(pipeline.jp.encode_game_text(source), expected)

    def test_non_cp932_encoding_is_not_transformed(self):
        source = "A B!"
        self.assertEqual(pipeline.jp.encode_game_text(source, "utf-8"), source.encode("utf-8"))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.work = self.root / "work"
        (self.work / "resources").mkdir(parents=True)
        self.data = make_nested_lzss_decoded()
        (self.work / "resources" / "0482.bin").write_bytes(self.data)
        parsed = pipeline.jp.parse_nested_le32_le16_bank(self.data)
        entry = {
            "id": 482, "file": "resources/0482.bin", "codec": "lzss",
            "decode_mode": pipeline.MODE,
            "decoded_sha256": pipeline.sha256(self.data), "decoded_size": len(self.data),
            "inner_lzss": {"format": pipeline.INNER_FORMAT, "header_size": 0x14,
                           "segment_boundaries": parsed["outer_offsets"],
                           "segment_count": len(parsed["outer_offsets"])},
        }
        manifest = {"format": "EPICA.BIN resource directory", "entries": [entry],
                    "inner_lzss_postprocess": {"resource_count": 1}}
        (self.work / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_existing_inserter_recalculates_both_pointer_levels_and_verifies(self):
        dumps = self.root / "dumps"
        summary = pipeline.dump_resources(self.work, dumps)
        self.assertEqual((summary["resource_count"], summary["record_count"]), (1, 2))
        dump_path = dumps / "0482.json"
        dump = json.loads(dump_path.read_text(encoding="utf-8"))
        old_next = dump["records"][1]["relative_offset"]
        translation = "LONGER TRANSLATED! TEXT"
        dump["records"][0]["translation"] = translation
        dump_path.write_text(json.dumps(dump, ensure_ascii=False), encoding="utf-8")

        inserted = self.root / "inserted"
        report = pipeline.insert_resources(self.work, dumps, inserted)
        self.assertEqual(report["changed_resource_count"], 1)
        self.assertEqual(report["changed_record_count"], 1)
        rebuilt = (inserted / "resources" / "0482.bin").read_bytes()
        parsed = pipeline.jp.parse_nested_le32_le16_bank(rebuilt)
        self.assertEqual(
            pipeline.jp.encode_game_text(parsed["records"][0]["text"]),
            pipeline.jp.encode_game_text(translation),
        )
        self.assertEqual(
            pipeline.jp.encode_game_text(parsed["records"][0]["text"]),
            bytes.fromhex("4c 4f 4e 47 45 52 84 9f 54 52 41 4e 53 4c 41 54 45 44 84 a6 84 9f 54 45 58 54"),
        )
        original_text_size = len(bytes.fromhex(dump["records"][0]["raw_text_hex"]))
        self.assertEqual(parsed["records"][1]["relative_offset"],
                         old_next + len(pipeline.jp.encode_game_text(translation)) - original_text_size)
        self.assertEqual(rebuilt[parsed["outer_offsets"][1]:parsed["outer_offsets"][2]], b"OPAQUE-SEG")

        # A fresh unpack refreshes the decoded hash and LE32 boundary metadata.
        verify_work = self.root / "verify"
        shutil.copytree(inserted, verify_work)
        manifest_path = verify_work / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        data = (verify_work / "resources" / "0482.bin").read_bytes()
        current = pipeline.jp.parse_nested_le32_le16_bank(data)
        manifest["entries"][0]["decoded_sha256"] = pipeline.sha256(data)
        manifest["entries"][0]["decoded_size"] = len(data)
        manifest["entries"][0]["inner_lzss"]["segment_boundaries"] = current["outer_offsets"]
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        verified = pipeline.verify_resources(verify_work, dumps)
        self.assertEqual(verified["verified_translated_records"], 1)

    def test_noop_rebuild_keeps_all_resource_bytes(self):
        dumps = self.root / "dumps"
        pipeline.dump_resources(self.work, dumps)
        inserted = self.root / "inserted"
        report = pipeline.insert_resources(self.work, dumps, inserted)
        self.assertEqual(report["changed_record_count"], 0)
        self.assertEqual((inserted / "resources" / "0482.bin").read_bytes(), self.data)

    def test_cyrillic_cp932_translation_survives_nested_insertion(self):
        dumps = self.root / "dumps"
        pipeline.dump_resources(self.work, dumps)
        dump_path = dumps / "0482.json"
        dump = json.loads(dump_path.read_text(encoding="utf-8"))
        translation = "Ёж: всё готово. Регина"
        self.assertEqual(translation.encode("cp932").decode("cp932"), translation)
        dump["records"][0]["translation"] = translation
        dump_path.write_text(json.dumps(dump, ensure_ascii=False), encoding="utf-8")
        inserted = self.root / "inserted"
        report = pipeline.insert_resources(self.work, dumps, inserted)
        self.assertEqual(report["changed_record_count"], 1)
        rebuilt = (inserted / "resources" / "0482.bin").read_bytes()
        parsed = pipeline.jp.parse_nested_le32_le16_bank(rebuilt)
        self.assertEqual(
            pipeline.jp.encode_game_text(parsed["records"][0]["text"]),
            pipeline.jp.encode_game_text(translation),
        )

    def test_noop_range_inserter_skips_be16_event_and_nested_builders(self):
        import hashlib
        from unittest.mock import patch

        def run_case(resource_id, original, kind):
            work = self.root / f"work_{kind}"
            dump_dir = self.root / f"dumps_{kind}"
            output = self.root / f"output_{kind}"
            (work / "resources").mkdir(parents=True)
            dump_dir.mkdir()
            (work / "resources" / f"{resource_id:04d}.bin").write_bytes(original)

            if kind == "be16":
                dump = pipeline.jp.parse_be16_prefixed_bank(original)
                builder_name = "build_be16_prefixed_bank"
            elif kind == "event":
                dump = pipeline.jp.parse_event_be16_bank(original)
                dump["header_prefix_hex"] = original[:dump["table_base"]].hex()
                builder_name = "build_event_be16_bank"
            else:
                dump = pipeline.jp.parse_nested_le32_le16_bank(original)
                builder_name = "build_nested_le32_le16_bank"
            dump["resource_id"] = resource_id
            dump["source_file"] = f"{resource_id:04d}.bin"
            dump["source_sha256"] = hashlib.sha256(original).hexdigest()
            (dump_dir / f"{resource_id:04d}.json").write_text(
                json.dumps(dump, ensure_ascii=False), encoding="utf-8"
            )

            with patch.object(pipeline.jp, builder_name, side_effect=AssertionError("no-op bank was rebuilt")):
                pipeline.jp.insert_range(work, dump_dir, output, [resource_id], kind, "cp932")
            self.assertEqual((output / "resources" / f"{resource_id:04d}.bin").read_bytes(), original)

        be16_first = b"\x01A B!\x00\x00"
        be16_second = b"\x01B\x00\x00"
        be16 = struct.pack(">HH", 4, 4 + len(be16_first)) + be16_first + be16_second
        run_case(357, be16, "be16")

        event_first = b"\x01\x01\x01A B!\x00"
        event_second = b"\x00\x01\x01B\x00"
        event = struct.pack(">HHHH", 4, 4, 4, 4 + len(event_first)) + event_first + event_second
        run_case(120, event, "event")

        nested = make_nested_lzss_decoded()
        run_case(481, nested, "nested")

    def test_event_legacy_text_edit_is_promoted_after_original_bytes_are_verified(self):
        # Older B_EVENT_BE16 edits replaced the display "text" value directly.
        # The original bytes and structural fields remain untouched, so this is
        # safely promoted to the canonical "translation" field by insert_range.
        prefix = b"\\x01\\x01\\x01"
        raw_records = [
            prefix + "Говорящий".encode("cp932") + b"\\x00",
            prefix + "Первая строка".encode("cp932") + b"\\x00",
            prefix + "原文".encode("cp932") + b"\\x00",
        ]
        table_size = len(raw_records) * 2
        pointers = []
        cursor = table_size
        for raw in raw_records:
            pointers.append(cursor)
            cursor += len(raw)
        header = struct.pack(">HH", 4, 4)
        table = struct.pack(">" + "H" * len(pointers), *pointers)
        original = header + table + b"".join(raw_records)

        work = self.root / "event_work"
        dump_dir = self.root / "event_dumps"
        output = self.root / "event_output"
        (work / "resources").mkdir(parents=True)
        dump_dir.mkdir()
        (work / "resources/0120.bin").write_bytes(original)

        dump = pipeline.jp.parse_event_be16_bank(original)
        dump["resource_id"] = 120
        dump["source_file"] = "0120.bin"
        dump["header_prefix_hex"] = original[:dump["table_base"]].hex()
        translation = "Русский текст!"
        dump["records"][2]["text"] = translation
        dump_path = dump_dir / "0120.json"
        dump_path.write_text(json.dumps(dump, ensure_ascii=False), encoding="utf-8")

        pipeline.jp.insert_range(work, dump_dir, output, [120], "event", "cp932")

        rebuilt = (output / "resources/0120.bin").read_bytes()
        parsed = pipeline.jp.parse_event_be16_bank(rebuilt)
        self.assertEqual(parsed["records"][0]["text"], "Говорящий")
        self.assertEqual(parsed["records"][1]["text"], "Первая строка")
        self.assertEqual(parsed["records"][2]["text"], translation)
        self.assertEqual((work / "resources/0120.bin").read_bytes(), original)

    def test_event_legacy_text_edit_does_not_bypass_raw_byte_identity(self):
        prefix = b"\\x01\\x01\\x01"
        raw_records = [
            prefix + "Говорящий".encode("cp932") + b"\\x00",
            prefix + "Первая строка".encode("cp932") + b"\\x00",
            prefix + "原文".encode("cp932") + b"\\x00",
        ]
        table_size = len(raw_records) * 2
        pointers = []
        cursor = table_size
        for raw in raw_records:
            pointers.append(cursor)
            cursor += len(raw)
        original = (
            struct.pack(">HH", 4, 4)
            + struct.pack(">" + "H" * len(pointers), *pointers)
            + b"".join(raw_records)
        )
        work = self.root / "event_guard_work"
        dump_dir = self.root / "event_guard_dumps"
        output = self.root / "event_guard_output"
        (work / "resources").mkdir(parents=True)
        dump_dir.mkdir()
        (work / "resources/0120.bin").write_bytes(original)
        dump = pipeline.jp.parse_event_be16_bank(original)
        dump["resource_id"] = 120
        dump["header_prefix_hex"] = original[:dump["table_base"]].hex()
        dump["records"][2]["text"] = "Русский текст!"
        dump["records"][2]["raw_text_hex"] = "deadbeef"
        (dump_dir / "0120.json").write_text(json.dumps(dump, ensure_ascii=False), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "immutable field raw_text_hex"):
            pipeline.jp.insert_range(work, dump_dir, output, [120], "event", "cp932")
        self.assertFalse(output.exists())

    def test_only_translation_field_may_be_changed(self):
        dumps = self.root / "dumps"
        pipeline.dump_resources(self.work, dumps)
        dump_path = dumps / "0482.json"
        dump = json.loads(dump_path.read_text(encoding="utf-8"))
        dump["records"][0]["suffix_hex"] = "0000"
        dump_path.write_text(json.dumps(dump), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "immutable field suffix_hex"):
            pipeline.insert_resources(self.work, dumps, self.root / "inserted")


if __name__ == "__main__":
    unittest.main(verbosity=2)
