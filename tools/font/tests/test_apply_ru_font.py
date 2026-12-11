from __future__ import annotations

import csv
import hashlib
import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FONT_DIR = Path(__file__).resolve().parents[1]
PATCHER_PATH = FONT_DIR / "apply_ru_font.py"
MAP_PATH = FONT_DIR / "RU_CP932_66_insert_map.csv"
PUNCTUATION_MAP_PATH = FONT_DIR / "RU_CP932_punctuation_map.csv"

spec = importlib.util.spec_from_file_location("apply_ru_font", PATCHER_PATH)
patcher = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = patcher
spec.loader.exec_module(patcher)


def value(*names):
    for name in names:
        if hasattr(patcher, name):
            return getattr(patcher, name)
    raise AttributeError(names)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_fake_id5() -> bytes:
    data = bytearray(0xE6B4)
    struct.pack_into("<6I", data, 0, *value("OLD_ID5_HEADER", "EXPECTED_HEADER"))
    metric_start = value("OLD_METRICS_START", "PRIMARY_BITMAP_END")
    secondary_start = value("OLD_SECONDARY", "OLD_SECONDARY_MAP")
    data[metric_start:secondary_start] = bytes(i & 0xFF for i in range(secondary_start - metric_start))
    for i in range(secondary_start, len(data)):
        data[i] = (i * 13 + 7) & 0xFF
    return bytes(data)


def make_pixels(map_rows, ink: bool = True):
    pixels = [[(0, 0, 0) for _ in range(patcher.SHEET_W)] for _ in range(patcher.SHEET_H)]
    if ink:
        for row in map_rows:
            x = int(row["sheet_col"]) * 16 + 2
            y = int(row["sheet_row"]) * 20 + 2
            pixels[y][x] = (255, 255, 255)
    return pixels


def make_bmp24() -> bytes:
    width, height = patcher.SHEET_W, patcher.SHEET_H
    stride = ((width * 3 + 3) // 4) * 4
    pixels = bytearray(stride * height)
    offset = (height - 1) * stride
    pixels[offset:offset + 3] = bytes((255, 255, 255))
    file_offset = 54
    file_size = file_offset + len(pixels)
    header = bytearray(b"BM")
    header += struct.pack("<IHHI", file_size, 0, 0, file_offset)
    header += struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    return bytes(header + pixels)


class ProportionalRussianFontTests(unittest.TestCase):
    def setUp(self):
        self.map_rows = patcher.load_map(MAP_PATH)
        self.punctuation_rows = patcher.load_punctuation_map(PUNCTUATION_MAP_PATH)

    def test_cp932_map_contains_66_exact_slots_and_target_cells(self):
        self.assertEqual(len(self.map_rows), 66)
        indexes = [int(row["lookup_index"]) for row in self.map_rows]
        self.assertEqual(indexes, value("INDICES", "EXPECTED_INDICES"))
        self.assertEqual(len({row["char"] for row in self.map_rows}), 66)

    def test_advance_csv_requires_all_66_explicit_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "metrics.csv"
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(("char", "lookup_index", "advance_px"))
                for n, row in enumerate(self.map_rows):
                    writer.writerow((row["char"], row["lookup_index"], 13 if n == 0 else 4 + (n % 9)))
            advances = patcher.load_advances(path, self.map_rows)
            self.assertEqual(len(advances), 66)
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(("char", "lookup_index", "advance_px"))
                for n, row in enumerate(self.map_rows):
                    writer.writerow((row["char"], row["lookup_index"], 256 if n == 0 else 8))
            with self.assertRaises(ValueError):
                patcher.load_advances(path, self.map_rows)

    def test_id5_extension_preserves_latin_metrics_and_secondary_bank(self):
        original = make_fake_id5()
        sha_name = "ID5_SHA" if hasattr(patcher, "ID5_SHA") else "EXPECTED_ID5_SHA"
        advances = {int(row["lookup_index"]): 1 + (i % 12) for i, row in enumerate(self.map_rows)}
        with mock.patch.object(patcher, sha_name, sha(original)):
            patched = patcher.patch_id5(original, make_pixels(self.map_rows), self.map_rows, advances)

        self.assertEqual(
            struct.unpack_from("<6I", patched, 0),
            value("NEW_ID5_HEADER", "EXPECTED_NEW_HEADER"),
        )
        old_metric_start = value("OLD_METRICS_START", "PRIMARY_BITMAP_END")
        old_secondary = value("OLD_SECONDARY", "OLD_SECONDARY_MAP")
        new_metric_start = value("NEW_METRICS_START", "NEW_ADVANCE_START")
        new_secondary = value("NEW_SECONDARY", "NEW_SECONDARY_MAP")
        self.assertEqual(
            patched[new_metric_start:new_metric_start + 280],
            original[old_metric_start:old_secondary],
        )
        self.assertEqual(patched[new_secondary:], original[old_secondary:])
        self.assertLessEqual(len(patched), 0xF000)
        for index, advance in advances.items():
            self.assertEqual(patched[new_metric_start + index], advance)
        glyph_base = value("OLD_METRICS_START", "PRIMARY_BITMAP_END")
        self.assertEqual(struct.unpack_from("<H", patched, glyph_base)[0], 1)

    def test_blank_glyph_is_rejected(self):
        original = make_fake_id5()
        sha_name = "ID5_SHA" if hasattr(patcher, "ID5_SHA") else "EXPECTED_ID5_SHA"
        advances = {int(row["lookup_index"]): 8 for row in self.map_rows}
        with mock.patch.object(patcher, sha_name, sha(original)):
            with self.assertRaises(ValueError):
                patcher.patch_id5(
                    original, make_pixels(self.map_rows, ink=False), self.map_rows, advances
                )

    def test_space_and_exclamation_get_proportional_advances_and_visible_bitmap(self):
        original = bytearray(make_fake_id5())
        # The original Japanese ID5 already maps its punctuation slots to
        # their source glyph records; only the em-dash slot is intentionally blank.
        for row in self.punctuation_rows:
            struct.pack_into(
                "<H", original, 0x18 + 2 * int(row["lookup_index"]),
                int(row["original_glyph_id"])
            )
        original = bytes(original)
        advances = {int(row["lookup_index"]): 8 for row in self.map_rows}
        sha_name = "ID5_SHA" if hasattr(patcher, "ID5_SHA") else "EXPECTED_ID5_SHA"
        with mock.patch.object(patcher, sha_name, sha(original)):
            cyrillic_font = patcher.patch_id5(
                original, make_pixels(self.map_rows), self.map_rows, advances
            )

        pixels = make_pixels(self.map_rows)
        for row in self.punctuation_rows:
            if row["char"] not in ("　", "―"):
                x = int(row["sheet_col"]) * 16 + 2
                y = int(row["sheet_row"]) * 20 + 2
                pixels[y][x] = (255, 255, 255)

        patched, glyph_count, metric_count, lookup_count = patcher.patch_punctuation(
            cyrillic_font, pixels, self.punctuation_rows
        )
        metric_start = patcher.NEW_METRICS_START
        self.assertEqual(patched[metric_start], 4)
        self.assertEqual(patched[metric_start + 9], 4)
        self.assertEqual(struct.unpack_from("<H", patched, 0x18)[0], 0)
        self.assertEqual(struct.unpack_from("<H", patched, 0x18 + 2 * 9)[0], 9)
        exclamation = next(row for row in self.punctuation_rows if row["char"] == "！")
        start = 0x3818 + 9 * 26
        self.assertEqual(patched[start:start + 26], patcher.glyph_bytes(pixels, exclamation))
        self.assertGreater(sum(patched[start:start + 26]), 0)
        self.assertEqual((glyph_count, metric_count, lookup_count), (20, 22, 1))

    def test_exe_patch_changes_only_the_two_immediate_bytes(self):
        exe_size = value("EXE_SIZE", "EXPECTED_EXE_SIZE")
        patch_offset = patcher.EXE_PATCH_OFFSET
        upper_offset = (
            patcher.EXE_UPPER_OFFSET
            if hasattr(patcher, "EXE_UPPER_OFFSET")
            else patcher.EXE_UPPER_BOUND_OFFSET
        )
        old_ins = patcher.EXE_OLD if hasattr(patcher, "EXE_OLD") else patcher.EXE_OLD_INSTRUCTION
        new_ins = patcher.EXE_NEW if hasattr(patcher, "EXE_NEW") else patcher.EXE_NEW_INSTRUCTION
        upper_ins = (
            patcher.EXE_UPPER_EXPECTED
            if hasattr(patcher, "EXE_UPPER_EXPECTED")
            else patcher.EXE_UPPER_BOUND_INSTRUCTION
        )
        original = bytearray(exe_size)
        original[patch_offset:patch_offset + 4] = old_ins
        original[upper_offset:upper_offset + 4] = upper_ins
        sha_name = "EXE_SHA" if hasattr(patcher, "EXE_SHA") else "EXPECTED_EXE_SHA"
        with mock.patch.object(patcher, sha_name, sha(original)):
            patched = patcher.patch_exe(bytes(original))
        self.assertEqual(patched[patch_offset:patch_offset + 4], new_ins)
        self.assertEqual(sum(a != b for a, b in zip(original, patched)), 2)

    def test_workdir_validation_detects_mixed_or_modified_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            resources = root / "resources"
            resources.mkdir()
            payloads = [bytes((i % 251,)) for i in range(702)]
            prefix = bytes(6144)
            base = prefix + b"".join(payloads)
            (root / "container_prefix.bin").write_bytes(prefix)
            entries = []
            for i, payload in enumerate(payloads):
                name = f"resources/{i:04d}.bin"
                (root / name).write_bytes(payload)
                entries.append({
                    "id": i,
                    "offset": 6144 + i,
                    "stored_size": 1,
                    "stored_sha256": sha(payload),
                    "file": name,
                    "decoded_size": 1,
                    "decoded_sha256": sha(payload),
                    "decoder_consumed": 1,
                    "tail_file": None,
                    "tail_size": 0,
                })
            manifest = {
                "format": "EPICA.BIN resource directory",
                "source_sha256": sha(base),
                "source_size": len(base),
                "directory_slots": 768,
                "directory_size": 6144,
                "active_resource_count": 702,
                "eof_marker_id": 702,
                "prefix_file": "container_prefix.bin",
                "entries": entries,
            }
            epica_hash_name = "EPICA_SHA" if hasattr(patcher, "EPICA_SHA") else "EXPECTED_EPICA_SHA"
            id5_hash_name = "ID5_SHA" if hasattr(patcher, "ID5_SHA") else "EXPECTED_ID5_SHA"
            with mock.patch.object(patcher, epica_hash_name, sha(base)), mock.patch.object(
                patcher, id5_hash_name, sha(payloads[5])
            ):
                patcher.validate_original_workdir(root, manifest, base)
                (resources / "0003.bin").write_bytes(b"X")
                with self.assertRaises(ValueError):
                    patcher.validate_original_workdir(root, manifest, base)

    def test_bmp_reader_rejects_truncated_pixel_array(self):
        good = make_bmp24()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sheet.bmp"
            path.write_bytes(good)
            pixels = patcher.read_bmp24(path)
            self.assertEqual(len(pixels), patcher.SHEET_H)
            self.assertEqual(len(pixels[0]), patcher.SHEET_W)
            path.write_bytes(good[:-10])
            with self.assertRaises(ValueError):
                patcher.read_bmp24(path)


if __name__ == "__main__":
    unittest.main()
