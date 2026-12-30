import importlib.util
import struct
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
EPICA_DIR = HERE.parents[1]
sys.path.insert(0, str(EPICA_DIR))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RAW = load_module("raw_dialogue_tool", EPICA_DIR / "raw_dialogue_tool.py")


def make_resource(records, pointers=None):
    base = 8
    if pointers is None:
        table_size = len(records) * 2
        pointers = []
        next_pointer = table_size
        for record in records:
            pointers.append(next_pointer)
            next_pointer += len(record)
    output = bytearray(base + len(pointers) * 2)
    struct.pack_into(">HH", output, 0, 4, base)
    struct.pack_into(">" + "H" * len(pointers), output, base, *pointers)
    for record in records:
        output.extend(record)
    return bytes(output)


class RawDialogueToolTests(unittest.TestCase):
    def test_cp932_crlf_and_ideographic_space_are_preserved(self):
        text = "帝国兵２\r\n「この村に想機は\r\n　この２機しか無いようです。".encode("cp932")
        raw = b"\x01\x01\x01" + text + b"\x00"
        parsed = RAW.parse_dialogue_resource(make_resource([raw]), 120, 0x4B9000)
        self.assertEqual(parsed["records"][0]["text_cp932"], text.decode("cp932"))
        self.assertEqual(parsed["records"][0]["control_prefix_hex"], "01 01 01")
        self.assertEqual(parsed["records"][0]["absolute_epica_offset"], 0x4B900A)
        self.assertEqual(parsed["records"][0]["raw_hex"], raw.hex(" "))

    def test_duplicate_pointers_preserve_each_index_and_share_one_record(self):
        first = b"\x00\x01\x00" + "同じ台詞".encode("cp932") + b"\x00"
        second = b"\x02\x00\x01" + "次の台詞".encode("cp932") + b"\x00"
        table_size = 6
        second_pointer = table_size + len(first)
        data = make_resource([first, second], [table_size, table_size, second_pointer])
        parsed = RAW.parse_dialogue_resource(data)
        self.assertEqual(parsed["stats"]["pointer_entries"], 3)
        self.assertEqual(parsed["stats"]["unique_pointer_targets"], 2)
        self.assertEqual([x["record_index"] for x in parsed["pointer_entries"]], [0, 0, 1])
        self.assertEqual([x["text_cp932"] for x in parsed["records"]], ["同じ台詞", "次の台詞"])

    def test_removes_one_final_nul_but_keeps_internal_nul(self):
        raw = b"\x00\x00\x01A\x00B\x00\x00"
        parsed = RAW.parse_dialogue_resource(make_resource([raw]))
        self.assertEqual(parsed["records"][0]["text_cp932"], "A\x00B\x00")
        self.assertEqual(parsed["records"][0]["raw_hex"], raw.hex(" "))

    def test_single_zero_terminal_marker_is_preserved(self):
        first = b"\x00\x01\x00" + "本文".encode("cp932") + b"\x00"
        table_size = 4
        data = make_resource([first, b"\x00"], [table_size, table_size + len(first)])
        parsed = RAW.parse_dialogue_resource(data)
        self.assertTrue(parsed["records"][1]["sentinel"])
        self.assertEqual(parsed["records"][1]["raw_hex"], "00")

    def test_rejects_bad_type_and_unsorted_pointers(self):
        bad_type = bytearray(make_resource([b"\x00\x01\x00A\x00"]))
        struct.pack_into(">H", bad_type, 0, 3)
        with self.assertRaisesRegex(ValueError, "not a type-4"):
            RAW.parse_dialogue_resource(bytes(bad_type))
        bad_order = make_resource(
            [b"\x00\x01\x00A\x00", b"\x00\x01\x00B\x00"], [4, 2]
        )
        with self.assertRaisesRegex(ValueError, "nondecreasing order"):
            RAW.parse_dialogue_resource(bad_order)

    def test_rejects_invalid_cp932_after_control_prefix(self):
        data = make_resource([b"\x00\x01\x00\x81\x00"])
        with self.assertRaisesRegex(ValueError, "invalid CP932"):
            RAW.parse_dialogue_resource(data)


if __name__ == "__main__":
    unittest.main()
