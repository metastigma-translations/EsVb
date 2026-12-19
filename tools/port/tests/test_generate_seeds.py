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
        struct.pack_into("<I", data, 0x30, 0x801FFFF0)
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
