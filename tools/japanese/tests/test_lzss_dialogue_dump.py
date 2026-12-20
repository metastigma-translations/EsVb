import importlib.util
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_PATH = Path(__file__).resolve().parents[1] / "dump_lzss_dialogue.py"
spec = importlib.util.spec_from_file_location("dump_lzss_dialogue", TOOL_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError(f"cannot load tool: {TOOL_PATH}")
dumper = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = dumper
spec.loader.exec_module(dumper)

def make_decoded_resource():
    header_size = 0x14
    boundaries = [0x80, 0xC0, 0x100, 0x140]
    data = bytearray(b"\x00" * boundaries[-1])
    data[:header_size] = struct.pack("<I4I", header_size, *boundaries)
    value = "ランディ".encode("cp932") + bytes.fromhex("84 B2")
    data[0x20:0x20 + len(value)] = value
    value = "「災難だったね。".encode("cp932")
    data[0x30:0x30 + len(value)] = value
    value = "ジュリエ".encode("cp932")
    data[0x88:0x88 + len(value)] = value
    return bytes(data)

class LzssDialogueDumpTests(unittest.TestCase):
    def test_text_is_extracted_from_decoded_segments(self):
        data = make_decoded_resource()
        runs, weak = dumper.extract_text_runs(data, [0x80, 0xC0, 0x100, 0x140])
        texts = [row["text"] for row in runs]
        self.assertIn("ランディ-", texts)
        self.assertIn("「災難だったね。", texts)
        self.assertIn("ジュリエ", texts)
        self.assertEqual(next(row for row in runs if row["text"] == "ランディ-")["offset"], 0x20)
        self.assertTrue(all(row["confidence"] == "japanese_text_run" for row in runs))

    def test_dumper_requires_inner_lzss_manifest_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            (work / "manifest.json").write_text(
                json.dumps({"format": "EPICA.BIN resource directory", "entries": []}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "no decoded inner-LZSS resources"):
                dumper.load_inner_resources(work)

    def test_writes_json_and_txt_with_first_dialogue(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp) / "work"
            resources = work / "resources"
            resources.mkdir(parents=True)
            data = make_decoded_resource()
            (resources / "0482.bin").write_bytes(data)
            meta = {
                "format": "EPICA resource LZSS / dynamic segment directory",
                "header_size": 0x14,
                "segment_boundaries": [0x80, 0xC0, 0x100, 0x140],
                "segment_count": 4,
            }
            manifest = {
                "format": "EPICA.BIN resource directory",
                "entries": [{
                    "id": 482,
                    "file": "resources/0482.bin",
                    "codec": "lzss",
                    "decode_mode": "dynamic-header-final-boundary",
                    "inner_lzss": meta,
                }],
            }
            (work / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            output = Path(temp) / "dumps"
            dumper.dump_resources(work, output, [482])
            payload = json.loads((output / "0482.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["records"][0]["text"], "ランディ-")
            self.assertIn("「災難だったね。", (output / "0482.txt").read_text(encoding="utf-8"))
            self.assertEqual(payload["records"][0]["offset"], 0x20)

if __name__ == "__main__":
    unittest.main(verbosity=2)
