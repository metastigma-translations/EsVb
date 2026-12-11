import importlib.util
import struct
import sys
import unittest
from pathlib import Path

TOOL_PATH = Path(__file__).resolve().parents[1] / "eng_lzss_tool.py"
spec = importlib.util.spec_from_file_location("eng_lzss_tool", TOOL_PATH)
tool = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = tool
spec.loader.exec_module(tool)


def literal_lzss(data: bytes) -> bytes:
    out = bytearray()
    for start in range(0, len(data), 8):
        chunk = data[start:start + 8]
        out.append(0)
        out.extend(chunk)
    return bytes(out)


def make_nested_fixture() -> bytes:
    seg0 = struct.pack("<2H", 4, 6) + b"A\x00B\x00"
    segments = [seg0] + [bytes([index]) * 5 for index in range(1, 8)]
    gap = b"\xAA" * 8
    first_segment = 0x28 + len(gap)
    offsets = []
    cursor = first_segment
    for segment in segments:
        offsets.append(cursor)
        cursor += len(segment)
    offsets.append(cursor)
    return struct.pack("<I9I", 0x28, *offsets) + gap + b"".join(segments)


class EngLzssToolTests(unittest.TestCase):
    def test_decode_uses_outer_final_boundary_at_plus_0x24(self):
        decoded = make_nested_fixture()
        result, tail, offsets = tool.decode_resource(482, literal_lzss(decoded))
        self.assertEqual(result, decoded)
        self.assertEqual(tail, b"")
        self.assertEqual(offsets[-1], len(decoded))

    def test_single_zero_tail_only_for_known_resources(self):
        decoded = make_nested_fixture()
        compressed = literal_lzss(decoded) + b"\x00"
        result, tail, _ = tool.decode_resource(494, compressed)
        self.assertEqual(result, decoded)
        self.assertEqual(tail, b"\x00")
        with self.assertRaisesRegex(ValueError, "unexpected compressed tail"):
            tool.decode_resource(482, compressed)

    def test_nested_le16_parser_preserves_records_and_segments(self):
        parsed = tool.parse_nested_text_bank(make_nested_fixture())
        self.assertEqual(parsed["pointer_count"], 2)
        self.assertEqual([r["text"] for r in parsed["records"]], ["A", "B"])
        self.assertTrue(parsed["all_text_ascii"])
        self.assertEqual(parsed["segment_count"], 8)

    def test_rejects_bad_final_boundary(self):
        data = bytearray(make_nested_fixture())
        struct.pack_into("<I", data, 0x24, len(data) - 1)
        with self.assertRaisesRegex(ValueError, "final outer boundary"):
            tool.parse_nested_text_bank(bytes(data))


if __name__ == "__main__":
    unittest.main()
