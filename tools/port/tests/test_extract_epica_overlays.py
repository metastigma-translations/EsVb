import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "extract_epica_overlays.py"
SPEC = importlib.util.spec_from_file_location("extract_epica_overlays", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class EpicaDirectoryTests(unittest.TestCase):
    def build_archive(self) -> bytes:
        directory = bytearray(MODULE.DIRECTORY_SIZE)
        payloads = [b"overlay-zero", b"overlay-one", b"overlay-two", b"overlay-three"]
        offset = MODULE.DIRECTORY_SIZE
        for resource_id, payload in enumerate(payloads):
            struct.pack_into("<II", directory, resource_id * 8, offset, len(payload))
            offset += len(payload)
        struct.pack_into("<II", directory, 702 * 8, offset, 0)
        return bytes(directory) + b"".join(payloads)

    def test_reads_768_little_endian_directory_slots(self):
        records, stats = MODULE.parse_directory(self.build_archive())
        self.assertEqual(len(records), 768)
        self.assertEqual(stats.payload_entries, 4)
        self.assertEqual(stats.terminal_entries, 1)
        self.assertEqual(stats.empty_entries, 763)

    def test_rejects_payload_that_overlaps_directory(self):
        archive = bytearray(self.build_archive())
        struct.pack_into("<II", archive, 0, 8, 4)
        with self.assertRaisesRegex(ValueError, "overlaps the directory"):
            MODULE.parse_directory(bytes(archive))

    def test_rejects_payload_outside_archive(self):
        archive = bytearray(self.build_archive())
        struct.pack_into("<II", archive, 0, len(archive) - 2, 8)
        with self.assertRaisesRegex(ValueError, "exceeds EPICA size"):
            MODULE.parse_directory(bytes(archive))

    def test_rejects_overlapping_payload_ranges(self):
        archive = bytearray(self.build_archive())
        first_offset = struct.unpack_from("<I", archive, 0)[0]
        struct.pack_into("<II", archive, 8, first_offset + 2, 8)
        with self.assertRaisesRegex(ValueError, "overlapping EPICA payloads"):
            MODULE.parse_directory(bytes(archive))

    def test_reference_hash_gate_rejects_another_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            epica = Path(temp) / "EPICA.BIN"
            epica.write_bytes(self.build_archive())
            with self.assertRaisesRegex(ValueError, "does not match the verified"):
                MODULE.extract_overlays(epica, Path(temp) / "out")


if __name__ == "__main__":
    unittest.main()
