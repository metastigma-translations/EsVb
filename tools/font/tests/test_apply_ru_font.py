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
METRICS_88_PATH = FONT_DIR / "RU_CP932_88_metrics.csv"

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
        self.marker_rows = patcher.load_marker_slots(METRICS_88_PATH)

    def test_cp932_map_contains_66_exact_slots_and_target_cells(self):
        self.assertEqual(len(self.map_rows), 66)
        indexes = [int(row["lookup_index"]) for row in self.map_rows]
        self.assertEqual(indexes, value("INDICES", "EXPECTED_INDICES"))
        self.assertEqual(len({row["char"] for row in self.map_rows}), 66)

    def test_88_metrics_csv_supplies_all_cyrillic_advances_and_marker_slots(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "metrics.csv"
            with METRICS_88_PATH.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 88)
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            advances = patcher.load_advances(path, self.map_rows)
            markers = patcher.load_marker_slots(path)
            self.assertEqual(len(advances), 66)
            self.assertEqual(len(markers), 22)
            invalid = [dict(row) for row in rows]
            next(row for row in invalid if row["char"] == "А")["advance_px"] = "256"
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=invalid[0].keys())
                writer.writeheader()
                writer.writerows(invalid)
            with self.assertRaises(ValueError):
                patcher.load_advances(path, self.map_rows)

    def test_custom_ascii_space_punctuation_hyphen_and_em_dash_routes(self):
        by_char = {row["char"]: row for row in self.marker_rows}
        expected_routes = {
            " ": (658, 437),
            "!": (665, 9),
            ")": (669, 21),
            "-": (677, 35),
            "—": (679, 14),
        }
        for char, expected in expected_routes.items():
            row = by_char[char]
            self.assertEqual(
                (int(row["lookup_index"]), int(row["target_glyph_id"])),
                expected,
            )

    def test_custom_marker_widths_are_read_from_csv_and_written_verbatim(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "metrics.csv"
            with METRICS_88_PATH.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))

            marker_rows = [row for row in rows if row["group"].strip() != "cyrillic"]
            expected_widths = {}
            for index, row in enumerate(marker_rows):
                # Deliberately use non-default values to prove the CSV is the source of truth.
                width = 17 + index
                row["advance_px"] = str(width)
                expected_widths[row["char"]] = width

            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)

            configured_markers = patcher.load_marker_slots(path)
            font = bytearray(0xEF40)
            struct.pack_into("<6I", font, 0, *patcher.NEW_ID5_HEADER)
            pixels = patcher.read_bmp24(FONT_DIR / "RU_88_GLYPHS_EDITED.bmp")
            patched, _ = patcher.patch_marker_slots(
                bytes(font), configured_markers, pixels, self.punctuation_rows
            )

            for row in configured_markers:
                index = int(row["lookup_index"])
                self.assertEqual(
                    patched[patcher.NEW_METRICS_START + index],
                    expected_widths[row["char"]],
                )

    def test_custom_marker_patch_writes_blank_space_cell_and_preserves_other_glyphs(self):
        font = bytearray(0xEF40)
        struct.pack_into("<6I", font, 0, *patcher.NEW_ID5_HEADER)
        pixels = patcher.read_bmp24(FONT_DIR / "RU_88_GLYPHS_EDITED.bmp")
        space_source = next(row for row in self.punctuation_rows if row["char"] == "　")
        self.assertEqual((int(space_source["sheet_row"]), int(space_source["sheet_col"])), (6, 0))

        # GID 0 contains artwork and GID 437 is the intentionally reserved ASCII-space slot.
        gid0_start = 0x3818
        gid9_start = 0x3818 + 9 * 26
        gid21_start = 0x3818 + 21 * 26
        gid437_start = 0x3818 + 437 * 26
        gid0_record = bytes(range(1, 27))
        gid9_record = bytes([0x19] * 26)
        gid21_record = bytes([0x29] * 26)
        gid437_record = bytes(range(26, 0, -1))
        font[gid0_start:gid0_start + 26] = gid0_record
        font[gid9_start:gid9_start + 26] = gid9_record
        font[gid21_start:gid21_start + 26] = gid21_record
        font[gid437_start:gid437_start + 26] = gid437_record
        original = bytes(font)

        patched, remapped = patcher.patch_marker_slots(
            original, self.marker_rows, pixels, self.punctuation_rows
        )
        self.assertEqual(remapped, 22)
        self.assertEqual(len(patched), len(original))
        self.assertEqual(struct.unpack_from("<6I", patched, 0), patcher.NEW_ID5_HEADER)

        for row in self.marker_rows:
            index = int(row["lookup_index"])
            self.assertEqual(
                struct.unpack_from("<H", patched, 0x18 + 2 * index)[0],
                int(row["target_glyph_id"]),
            )
            self.assertEqual(
                patched[patcher.NEW_METRICS_START + index],
                int(row["advance_px"]),
            )

        self.assertEqual(struct.unpack_from("<H", patched, 0x18 + 2 * 658)[0], 437)
        self.assertEqual(struct.unpack_from("<H", patched, 0x18 + 2 * 665)[0], 9)
        self.assertEqual(struct.unpack_from("<H", patched, 0x18 + 2 * 669)[0], 21)
        self.assertEqual(patched[gid0_start:gid0_start + 26], gid0_record)
        self.assertEqual(patched[gid9_start:gid9_start + 26], gid9_record)
        self.assertEqual(patched[gid21_start:gid21_start + 26], gid21_record)
        self.assertEqual(patched[gid437_start:gid437_start + 26], bytes(26))

        # The marker stage writes no bitmap except the designated GID 437 space slot.
        original_bank = original[0x3818:patcher.NEW_METRICS_START]
        expected_bank = bytearray(original_bank)
        relative = 437 * 26
        expected_bank[relative:relative + 26] = bytes(26)
        self.assertEqual(
            patched[0x3818:patcher.NEW_METRICS_START],
            bytes(expected_bank),
        )

    def test_marker_patch_rejects_nonblank_designated_bmp_cell(self):
        font = bytearray(0xEF40)
        struct.pack_into("<6I", font, 0, *patcher.NEW_ID5_HEADER)
        pixels = patcher.read_bmp24(FONT_DIR / "RU_88_GLYPHS_EDITED.bmp")
        pixels = [list(row) for row in pixels]
        pixels[6 * 20 + 2][2] = (255, 255, 255)
        with self.assertRaisesRegex(ValueError, "is not empty"):
            patcher.patch_marker_slots(
                bytes(font), self.marker_rows, pixels, self.punctuation_rows
            )

    def test_isolated_dash_bitmap_repair_changes_only_gid14(self):
        font = bytearray(0xEF40)
        struct.pack_into("<6I", font, 0, *patcher.NEW_ID5_HEADER)
        gid14_start = 0x3818 + 14 * 26
        font[gid14_start:gid14_start + 26] = bytes([0xAA] * 26)
        pixels = make_pixels(self.punctuation_rows)
        dash = next(row for row in self.punctuation_rows if row["char"] == "―")
        x = int(dash["sheet_col"]) * 16 + 2
        y = int(dash["sheet_row"]) * 20 + 2
        pixels[y][x] = (255, 255, 255)

        patched, changed = patcher.patch_dash_bitmap(bytes(font), pixels, self.punctuation_rows)
        self.assertTrue(changed)
        self.assertEqual(patched[gid14_start:gid14_start + 26], patcher.glyph_bytes(pixels, dash))
        self.assertEqual(patched[:gid14_start], bytes(font[:gid14_start]))
        self.assertEqual(patched[gid14_start + 26:], bytes(font[gid14_start + 26:]))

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

    def test_punctuation_width_values_are_written_from_the_map(self):
        punctuation_rows = [dict(row) for row in punctuation_rows]
        custom_widths = {"　": 7, "！": 11}
        for row in punctuation_rows:
            if row["char"] in custom_widths:
                row["advance_px"] = str(custom_widths[row["char"]])

        original = bytearray(make_fake_id5())
        # The original Japanese ID5 already maps its punctuation slots to
        # their source glyph records; only the em-dash slot is intentionally blank.
        for row in punctuation_rows:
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
        for row in punctuation_rows:
            if row["char"] != "　":
                x = int(row["sheet_col"]) * 16 + 2
                y = int(row["sheet_row"]) * 20 + 2
                pixels[y][x] = (255, 255, 255)

        patched, glyph_count, metric_count, lookup_count = patcher.patch_punctuation(
            cyrillic_font, pixels, punctuation_rows
        )
        metric_start = patcher.NEW_METRICS_START
        for char in ("　", "！"):
            row = next(item for item in punctuation_rows if item["char"] == char)
            self.assertEqual(
                patched[metric_start + int(row["lookup_index"])],
                int(row["advance_px"]),
            )
        self.assertEqual(struct.unpack_from("<H", patched, 0x18)[0], 0)
        self.assertEqual(struct.unpack_from("<H", patched, 0x18 + 2 * 9)[0], 9)
        exclamation = next(row for row in punctuation_rows if row["char"] == "！")
        start = 0x3818 + 9 * 26
        self.assertEqual(patched[start:start + 26], patcher.glyph_bytes(pixels, exclamation))
        self.assertGreater(sum(patched[start:start + 26]), 0)
        right_paren = next(row for row in punctuation_rows if row["char"] == "）")
        right_paren_start = 0x3818 + 21 * 26
        self.assertEqual(
            patched[right_paren_start:right_paren_start + 26],
            patcher.glyph_bytes(pixels, right_paren),
        )

        # The supplied BMP cell at row 7 / col 10 is the short 6px dash.
        # It must replace the old long Japanese horizontal-bar art in GID 14.
        dash = next(row for row in punctuation_rows if row["char"] == "―")
        dash_start = 0x3818 + 14 * 26
        self.assertEqual((int(dash["sheet_row"]), int(dash["sheet_col"])), (7, 10))
        self.assertEqual(patched[dash_start:dash_start + 26], patcher.glyph_bytes(pixels, dash))
        self.assertNotEqual(patched[dash_start:dash_start + 26], cyrillic_font[dash_start:dash_start + 26])

        self.assertEqual((glyph_count, metric_count, lookup_count), (21, 22, 1))

    def _make_exe_patch_fixture(self):
        original = bytearray(patcher.EXE_SIZE)
        original[patcher.EXE_PATCH_OFFSET:patcher.EXE_PATCH_OFFSET + 4] = patcher.EXE_OLD
        original[patcher.EXE_UPPER_OFFSET:patcher.EXE_UPPER_OFFSET + 4] = patcher.EXE_UPPER_EXPECTED
        original[patcher.EXE_ASCII_HYPHEN_OFFSET:patcher.EXE_ASCII_HYPHEN_OFFSET + 2] = patcher.EXE_ASCII_HYPHEN_OLD
        original[patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET:patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET + 4] = patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_EXPECTED
        original[patcher.EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET:patcher.EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET + 4] = patcher.EXE_BATTLE_TEXT_SHADOW_STORE_EXPECTED
        original[patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET:patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET + 4] = patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OLD
        return original

    def test_exe_patch_normalizes_battle_map_text_advance_without_touching_other_bytes(self):
        original = self._make_exe_patch_fixture()
        with mock.patch.object(patcher, "EXE_SHA", sha(original)):
            patched = patcher.patch_exe(bytes(original))

        self.assertEqual(
            patched[patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET:patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET + 4],
            patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_NEW,
        )
        # Only the third byte of this store instruction changes: $zero -> $a2.
        self.assertEqual(patched[patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET + 2], 0x86)
        changed_positions = [i for i, (a, b) in enumerate(zip(original, patched)) if a != b]
        self.assertEqual(
            changed_positions,
            sorted([
                patcher.EXE_PATCH_OFFSET,
                patcher.EXE_PATCH_OFFSET + 1,
                patcher.EXE_ASCII_HYPHEN_OFFSET,
                patcher.EXE_ASCII_HYPHEN_OFFSET + 1,
                patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET + 2,
            ]),
        )
        self.assertEqual(patched[patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET:patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET + 4], patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_EXPECTED)
        self.assertEqual(patched[patcher.EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET:patcher.EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET + 4], patcher.EXE_BATTLE_TEXT_SHADOW_STORE_EXPECTED)

    def test_exe_patch_refuses_unverified_battle_advance_register_setup(self):
        for offset, message in (
            (patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET, "Unexpected \\$a2=1 initializer"),
            (patcher.EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET, "Unexpected shadow-flag store"),
            (patcher.EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET, "Unexpected battle text advance-bias store"),
        ):
            original = self._make_exe_patch_fixture()
            original[offset:offset + 4] = bytes(4)
            with self.subTest(offset=hex(offset)), mock.patch.object(patcher, "EXE_SHA", sha(original)):
                with self.assertRaisesRegex(ValueError, message):
                    patcher.patch_exe(bytes(original))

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
