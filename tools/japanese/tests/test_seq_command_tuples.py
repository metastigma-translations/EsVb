import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scan_seq_command_tuples as scanner


def make_resource(op1_operand=0x1C, op3_operand=56):
    table = 0x20
    headers = [0x200 + i * 0x80 for i in range(64)]
    data = bytearray(headers[-1] + scanner.HEADER_SIZE)
    data[8:12] = (table // 4).to_bytes(4, "little")
    for i, header in enumerate(headers):
        word_offset = (header - table) // 4
        pos = table + 4 * i
        data[pos:pos + 4] = word_offset.to_bytes(4, "little")
    data[headers[0]:headers[0] + 2] = (1).to_bytes(2, "little")
    data[headers[1]:headers[1] + 2] = (1).to_bytes(2, "little")

    first = headers[0] + scanner.HEADER_SIZE
    data[first + 0x1A:first + 0x1D] = bytes((1, op1_operand, 2))
    data[first + 0x1D:first + 0x20] = bytes((3, op3_operand, 0))
    return bytes(data)


class Resource1CommandTupleTests(unittest.TestCase):
    def test_scans_both_three_byte_slots(self):
        parsed = scanner.scan_companion(make_resource(), 0x0F, 0x128, 2)
        self.assertEqual(parsed["record_count"], 2)
        first, second = parsed["commands"]
        self.assertEqual(
            (first["opcode"], first["slot"], first["operand"], first["third_byte"]),
            (1, 0, 0x1C, 2),
        )
        self.assertEqual(
            (second["opcode"], second["slot"], second["operand"], second["third_byte"]),
            (3, 1, 56, 0),
        )
        self.assertEqual(first["command_offset"] + 3, second["command_offset"])

    def test_opcode3_operand_is_signed_and_range_checked(self):
        with self.assertRaisesRegex(ValueError, "outside 0..56"):
            scanner.scan_companion(make_resource(op3_operand=0xFF), 0x0F, 0x128, 2)

    def test_known_record_count_is_enforced(self):
        with self.assertRaisesRegex(ValueError, "expected 3 records"):
            scanner.scan_companion(make_resource(), 0x0F, 0x128, 3)

    def test_optional_only_families_are_included(self):
        families = {code: (resource, count) for code, resource, count in scanner.CODE_FAMILIES}
        self.assertEqual(len(families), 38)
        self.assertEqual(families[0x00], (0x109, 550))
        self.assertEqual(families[0x02], (0x10D, 462))
        self.assertEqual(families[0x03], (0x10F, 525))
        self.assertEqual(families[0x2A], (0x15D, 514))

    def test_opcode20_is_a_signed_block_select_operand(self):
        data = bytearray(make_resource())
        block_header = 0x200
        record = block_header + scanner.HEADER_SIZE
        data[record + 0x1D:record + 0x20] = bytes((20, 32, 1))
        parsed = scanner.scan_companion(bytes(data), 0x0F, 0x128, 2)
        block_select = [item for item in parsed["commands"] if item["opcode"] == 20]
        self.assertEqual(len(block_select), 1)
        self.assertEqual((block_select[0]["slot"], block_select[0]["operand"]), (1, 32))

    def test_opcode20_rejects_out_of_range_block_id(self):
        data = bytearray(make_resource())
        block_header = 0x200
        record = block_header + scanner.HEADER_SIZE
        data[record + 0x1D:record + 0x20] = bytes((20, 0xFF, 1))
        with self.assertRaisesRegex(ValueError, "block ID -1 outside 0..63"):
            scanner.scan_companion(bytes(data), 0x0F, 0x128, 2)


if __name__ == "__main__":
    unittest.main()
