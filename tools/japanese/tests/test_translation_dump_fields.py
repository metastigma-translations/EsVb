import argparse
import importlib.util
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))

spec = importlib.util.spec_from_file_location("jp_text_tool_dumpfields", TOOL_DIR / "jp_text_tool.py")
if spec is None or spec.loader is None:
    raise RuntimeError("cannot load jp_text_tool.py")
jp = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = jp
spec.loader.exec_module(jp)


def make_be16_bank():
    payloads = [b"\x01" + b"HELLO\x00", b"\x02" + b"WORLD\x00"]
    offsets = []
    pos = 4
    for payload in payloads:
        offsets.append(pos)
        pos += len(payload)
    return struct.pack(">HH", *offsets) + b"".join(payloads)


def make_event_bank():
    editable = b"\x01\x02\x03" + b"EVENT\x00"
    locked = b"\x00"
    table_size = 4
    ptrs = [table_size, table_size + len(editable)]
    return struct.pack(">HH", 0x0004, 4) + struct.pack(">HH", *ptrs) + editable + locked


def make_nested_bank():
    segment0 = struct.pack("<H", 2) + b"TEXT\x00"
    segment0 += b"\x00" * ((-len(segment0)) & 3)
    segment1 = b"OPAQUE!!"
    offsets = [16, 16 + len(segment0), 16 + len(segment0) + len(segment1)]
    directory = struct.pack("<I3I", 16, *offsets)
    return directory + segment0 + segment1


class TranslationFieldDumpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "work/resources").mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def write_resource(self, rid, data):
        (self.root / "work/resources" / f"{rid:04d}.bin").write_bytes(data)

    def test_a_be16_dump_has_translation_for_every_record(self):
        self.write_resource(357, make_be16_bank())
        out = self.root / "A"
        jp.cmd_dump_be16_range(argparse.Namespace(workdir=str(self.root / "work"), output_dir=str(out), start=357, end=357, encoding="cp932"))
        dump = json.loads((out / "0357.json").read_text(encoding="utf-8"))
        self.assertEqual([r["translation"] for r in dump["records"]], [r["text"] for r in dump["records"]])

    def test_b_event_dump_has_translation_only_for_editable_records(self):
        self.write_resource(120, make_event_bank())
        out = self.root / "B"
        jp.cmd_dump_event_be16_range(argparse.Namespace(workdir=str(self.root / "work"), output_dir=str(out), start=120, end=120, encoding="cp932"))
        dump = json.loads((out / "0120.json").read_text(encoding="utf-8"))
        self.assertEqual(dump["records"][0]["translation"], dump["records"][0]["text"])
        self.assertEqual(dump["records"][0]["status"], "editable")
        self.assertEqual(dump["records"][1]["status"], "locked")
        self.assertNotIn("translation", dump["records"][1])

    def test_c_nested_dump_has_translation_for_every_record(self):
        self.write_resource(488, make_nested_bank())
        out = self.root / "C"
        jp.cmd_dump_nested_le16_range(argparse.Namespace(workdir=str(self.root / "work"), output_dir=str(out), ids="488", encoding="cp932"))
        dump = json.loads((out / "0488.json").read_text(encoding="utf-8"))
        self.assertEqual(dump["records"][0]["translation"], dump["records"][0]["text"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
