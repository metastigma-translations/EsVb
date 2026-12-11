import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "dump_jp_fragments.py"
spec = importlib.util.spec_from_file_location("dump_jp_fragments", TOOL)
if spec is None or spec.loader is None:
    raise RuntimeError(f"cannot load tool: {TOOL}")
jp = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = jp
spec.loader.exec_module(jp)


class FragmentScriptDumpTests(unittest.TestCase):
    def test_keeps_text_fragments_split_by_control_bytes(self):
        first = "今日は".encode("cp932")
        second = "日本".encode("cp932")
        raw = b"\x02\xBB\xC0" + first + b"\x0f\x01" + second + b"\x00tail"
        dump = jp.scan_cp932_fragments(raw, context_bytes=4)
        texts = [item["text"] for item in dump["all_candidates"]]
        self.assertIn("今日は", texts)
        self.assertIn("日本", texts)
        one = next(item for item in dump["all_candidates"] if item["text"] == "日本")
        self.assertEqual(bytes.fromhex(one["gap_before_hex"]), b"\x0f\x01")
        self.assertEqual(bytes.fromhex(one["raw_hex"]), second)

    def test_preserves_leading_and_trailing_non_text_bytes(self):
        text = "王国".encode("cp932")
        raw = b"\x02\x2c\xbb\xc0" + text + b"\x00\xff"
        dump = jp.scan_cp932_fragments(raw)
        rebuilt = b"".join(
            bytes.fromhex(item["gap_before_hex"]) + bytes.fromhex(item["raw_hex"])
            for item in dump["all_candidates"]
        ) + bytes.fromhex(dump["trailing_gap_hex"])
        self.assertEqual(rebuilt, raw)
        self.assertEqual(dump["source_sha256"], jp.sha256(raw))

    def test_short_single_character_candidates_are_not_silently_dropped(self):
        raw = b"\x81\x75\x00"
        dump = jp.scan_cp932_fragments(raw)
        self.assertEqual(len(dump["all_candidates"]), 1)
        self.assertEqual(dump["all_candidates"][0]["text"], "「")
        self.assertEqual(dump["all_candidates"][0]["quality"], "weak_cp932_candidate")

    def test_resource_482_examples_are_detected(self):
        data = bytearray(0x2E0)
        data[0x295:0x295 + 7] = bytes.fromhex("90 5C 82 B5 82 DC 82 B7")
        data[0x2CC:0x2CC + 6] = bytes.fromhex("89 A4 8D 91 82 C6")
        data[0x2D7:0x2D7 + 6] = bytes.fromhex("96 BF 82 F0 8C 8B")
        dump = jp.scan_cp932_fragments(bytes(data))
        by_offset = {item["offset"]: item["text"] for item in dump["all_candidates"]}
        self.assertEqual(by_offset[0x295], "申します")
        self.assertEqual(by_offset[0x2CC], "王国と")
        self.assertEqual(by_offset[0x2D7], "盟を結")

    def test_dump_range_creates_separate_read_only_json_and_txt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            work = root / "work"
            resource_dir = work / "resources"
            resource_dir.mkdir(parents=True)
            raw = b"\x00" * 32 + "今日は日本です".encode("cp932") + b"\x03\x00"
            (resource_dir / "0482.bin").write_bytes(raw)
            out = root / "dump"
            jp.dump_range(work, out, 482, 482)
            dump = json.loads((out / "0482.json").read_text(encoding="utf-8"))
            self.assertFalse(dump["insertion_enabled"])
            self.assertTrue((out / "0482.txt").is_file())
            self.assertTrue((out / "summary.csv").is_file())

    def test_exported_fragment_gaps_reconstruct_file_when_weak_runs_omitted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            work = root / "work"
            resource_dir = work / "resources"
            resource_dir.mkdir(parents=True)
            raw = b"\x00\x81\x75\x02" + "日本語です".encode("cp932") + b"\xa1\xa2\x00tail"
            (resource_dir / "0482.bin").write_bytes(raw)
            out = root / "dump"
            jp.dump_range(work, out, 482, 482, include_weak=False)
            dump = json.loads((out / "0482.json").read_text(encoding="utf-8"))
            rebuilt = b"".join(
                bytes.fromhex(item["gap_before_hex"]) + bytes.fromhex(item["raw_hex"])
                for item in dump["fragments"]
            ) + bytes.fromhex(dump["trailing_gap_hex"])
            self.assertEqual(rebuilt, raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
