import struct
import sys
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_DIR))
import jp_text_tool as jp


def make_be16_bank(texts):
    records = [b"\x7e" + jp.encode_game_text(text) + b"\x00" for text in texts]
    table_size = len(records) * 2
    offsets = []
    cursor = table_size
    for record in records:
        offsets.append(cursor)
        cursor += len(record)
    return struct.pack(">" + "H" * len(offsets), *offsets) + b"".join(records)


def make_event_bank(texts):
    blocks = [bytes.fromhex("01 02 03") + jp.encode_game_text(text) + b"\x00" for text in texts]
    table_size = len(blocks) * 2
    offsets = []
    cursor = table_size
    for block in blocks:
        offsets.append(cursor)
        cursor += len(block)
    header = struct.pack(">HH", 0x0004, 4)
    table = struct.pack(">" + "H" * len(offsets), *offsets)
    return header + table + b"".join(blocks)


def make_nested_bank(segment1=b"OPAQUE-SEG!!"):
    # Header + three 4-byte-aligned boundaries, followed by two opaque segments.
    directory_bytes = 0x14
    segment0 = struct.pack("<H", 2) + b"old\x00"
    segment0 += b"\x00" * ((-len(segment0)) & 3)
    segment2 = b"TAIL"
    boundaries = [directory_bytes,
                  directory_bytes + len(segment0),
                  directory_bytes + len(segment0) + len(segment1),
                  directory_bytes + len(segment0) + len(segment1) + len(segment2)]
    header = struct.pack("<I4I", directory_bytes, *boundaries)
    return header + segment0 + segment1 + segment2


class MarkerDecodeRegressionTests(unittest.TestCase):
    def test_all_22_reserved_markers_round_trip(self):
        visible = "".join(jp.CUSTOM_GAME_TEXT_BYTES)
        encoded = jp.encode_game_text(visible, "cp932")
        self.assertEqual(jp.decode_game_text(encoded, "cp932"), visible)
        self.assertEqual(len(encoded), 44)

    def test_decode_preserves_cp932_cyrillic_and_japanese_around_markers(self):
        visible = "Ёж: всё готово! Name -—「引用」"
        encoded = jp.encode_game_text(visible, "cp932")
        self.assertEqual(jp.decode_game_text(encoded, "cp932"), visible)

    def test_non_cp932_encodings_are_not_marker_transformed(self):
        visible = "A -— B"
        encoded = jp.encode_game_text(visible, "utf-8")
        self.assertEqual(encoded, visible.encode("utf-8"))
        self.assertEqual(jp.decode_game_text(encoded, "utf-8"), visible)

    def test_be16_parser_hides_internal_marker_pairs(self):
        source = make_be16_bank(["Name -— after", "Second, line!"])
        parsed = jp.parse_be16_prefixed_bank(source)
        self.assertEqual(parsed["records"][0]["text"], "Name -— after")
        self.assertEqual(parsed["records"][1]["text"], "Second, line!")

    def test_event_parser_hides_internal_marker_pairs(self):
        source = make_event_bank(["Name -— after", "Second, line!"])
        parsed = jp.parse_event_be16_bank(source)
        self.assertEqual(parsed["records"][0]["text"], "Name -— after")
        self.assertEqual(parsed["records"][1]["text"], "Second, line!")

    def test_event_parser_and_builder_support_pointer_bounded_unterminated_cp932_block(self):
        blocks = [
            bytes.fromhex("01 02 03") + jp.encode_game_text("Обычный блок") + b"\x00",
            bytes.fromhex("00 01 00") + jp.encode_game_text("カモーシュ\r\n「・・・・・・・・・"),
        ]
        table_size = len(blocks) * 2
        offsets = []
        cursor = table_size
        for block in blocks:
            offsets.append(cursor)
            cursor += len(block)
        header = struct.pack(">HH", 0x0004, 4)
        source = header + struct.pack(">HH", *offsets) + b"".join(blocks)

        parsed = jp.parse_event_be16_bank(source)
        parsed["header_prefix_hex"] = source[:parsed["table_base"]].hex()
        record = parsed["records"][1]
        self.assertEqual(record["status"], "editable")
        self.assertFalse(record["terminator_present"])
        self.assertEqual(record["suffix_hex"], "")
        self.assertEqual(record["text"], "カモーシュ\r\n「・・・・・・・・・")

        record["translation"] = "Камош\r\n«........»"
        rebuilt = jp.build_event_be16_bank(parsed)
        checked = jp.parse_event_be16_bank(rebuilt)
        self.assertEqual(checked["records"][1]["text"], "Камош\r\n«........»")
        self.assertFalse(checked["records"][1]["terminator_present"])
        self.assertEqual(checked["records"][1]["suffix_hex"], "")
        self.assertEqual(checked["records"][0]["text"], "Обычный блок")

    def test_nested_parser_and_builder_hide_markers_and_keep_4byte_boundaries(self):
        source = make_nested_bank()
        parsed = jp.parse_nested_le32_le16_bank(source)
        self.assertEqual(parsed["records"][0]["text"], "old")
        parsed["records"][0]["translation"] = "A longer name -— after"

        rebuilt = jp.build_nested_le32_le16_bank(parsed, source)
        checked = jp.parse_nested_le32_le16_bank(rebuilt)
        self.assertEqual(checked["records"][0]["text"], "A longer name -— after")
        self.assertTrue(all(offset % 4 == 0 for offset in checked["outer_offsets"]))
        self.assertEqual(len(checked["outer_offsets"]), 4)
        self.assertEqual(
            rebuilt[checked["outer_offsets"][1]:checked["outer_offsets"][2]],
            b"OPAQUE-SEG!!",
        )
        self.assertEqual(
            rebuilt[checked["outer_offsets"][2]:checked["outer_offsets"][3]],
            b"TAIL",
        )
        self.assertIn(bytes.fromhex("84 9F"), rebuilt)  # encoded space
        self.assertIn(bytes.fromhex("84 B2"), rebuilt)  # encoded hyphen
        self.assertIn(bytes.fromhex("84 B4"), rebuilt)  # encoded em dash

    def test_nested_parser_rejects_non_aligned_source_segment_boundaries(self):
        source = make_nested_bank(segment1=b"ODD!!")
        with self.assertRaisesRegex(ValueError, "4-byte aligned"):
            jp.parse_nested_le32_le16_bank(source)


if __name__ == "__main__":
    unittest.main()
