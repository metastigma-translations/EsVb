import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "generate_seeds.py"
SPEC = importlib.util.spec_from_file_location("generate_seeds", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class SeedScanTests(unittest.TestCase):
    def make_exe(self) -> bytes:
        data = bytearray(MODULE.HEADER_SIZE + 0x1000)
        data[:8] = b"PS-X EXE"
        struct.pack_into("<I", data, 0x10, 0x80010000)
        struct.pack_into("<I", data, 0x18, 0x80010000)
        struct.pack_into("<I", data, 0x1C, 0x1000)
        struct.pack_into("<I", data, 0x30, 0x801FFFF0)  # s_addr
        struct.pack_into("<I", data, 0x34, 0x20)        # s_size
        jal_inside = (0x03 << 26) | ((0x80010020 >> 2) & 0x03FFFFFF)
        jal_outside = (0x03 << 26) | ((0x80070000 >> 2) & 0x03FFFFFF)
        struct.pack_into("<I", data, MODULE.HEADER_SIZE + 0x00, jal_inside)
        struct.pack_into("<I", data, MODULE.HEADER_SIZE + 0x04, jal_inside)
        struct.pack_into("<I", data, MODULE.HEADER_SIZE + 0x08, jal_outside)
        return bytes(data)

    def test_scans_entry_and_unique_in_range_jal_targets(self):
        seeds, jal_count = MODULE.scan_seed_addresses(self.make_exe())
        self.assertEqual(jal_count, 1)
        self.assertEqual(seeds, [0x80010000, 0x80010020])

    def test_rejects_non_psx_exe(self):
        with self.assertRaises(ValueError):
            MODULE.scan_seed_addresses(b"not an exe")

    def test_reads_exe_stack_base_and_offset_at_real_fields(self):
        _pc, _load, _size, stack_base, stack_offset = MODULE.parse_header(self.make_exe())
        self.assertEqual(stack_base, 0x801FFFF0)
        self.assertEqual(stack_offset, 0x20)
        self.assertEqual(stack_base + stack_offset, 0x80200010)

    def test_parses_system_cnf_boot_stack(self):
        cnf = (
            b"BOOT = cdrom:\\SLPS_014.65;1\r\n"
            b"TCB = 4\r\nEVENT = 16\r\nSTACK = 801fff00\r\n"
        )
        boot, stack = MODULE.parse_system_cnf(cnf)
        self.assertEqual(boot, "SLPS_014.65")
        self.assertEqual(stack, 0x801FFF00)

    def test_first_duplicate_system_cnf_key_wins(self):
        cnf = b"STACK = 801fff00\nSTACK = 801ffff0\nBOOT = SLPS_014.65;1\n"
        _boot, stack = MODULE.parse_system_cnf(cnf)
        self.assertEqual(stack, 0x801FFF00)

    def test_reference_cnf_is_checked(self):
        cnf = b"BOOT = cdrom:\\SLPS_014.65;1\r\nSTACK = 801fff00\r\n"
        self.assertEqual(
            MODULE.verify_reference_system_cnf(cnf),
            ("SLPS_014.65", 0x801FFF00),
        )
        wrong = b"BOOT = SLPS_014.65;1\nSTACK = 801ffff0\n"
        with self.assertRaises(ValueError):
            MODULE.verify_reference_system_cnf(wrong)

    def test_writes_sorted_reproducible_file(self):
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / "test.exe"
            out = Path(temp) / "seeds" / "funcs.txt"
            exe.write_bytes(self.make_exe())
            jal_count, total = MODULE.generate(exe, out, verify_reference=False)
            self.assertEqual((jal_count, total), (1, 2))
            self.assertIn("0x80010020", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
