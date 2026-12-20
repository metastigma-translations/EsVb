from __future__ import annotations

import importlib.util
import json
import shutil
import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image

TOOL_PATH = Path(__file__).resolve().parents[1] / "font_png_tool.py"
SPEC = importlib.util.spec_from_file_location("font_png_tool_under_test", TOOL_PATH)
assert SPEC and SPEC.loader
font_png_tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(font_png_tool)


class FontPngToolTests(unittest.TestCase):
    def make_workdir(self, root: Path) -> Path:
        workdir = root / "EPICA_work"
        resources = workdir / "resources"
        resources.mkdir(parents=True)
        (workdir / "manifest.json").write_text("{}\n", encoding="utf-8")

        # Minimal structural replicas of the original font resources. Only the
        # verified headers, lookup entries and target glyph slots are relevant.
        id5 = bytearray(0xE6B4)
        struct.pack_into("<6I", id5, 0, *font_png_tool.ID5_OLD_HEADER)
        id6 = bytearray(0x6FF4)
        struct.pack_into("<6I", id6, 0, *font_png_tool.ID6_HEADER)

        for rid, target, gids, width in (
            (5, id5, range(49, 59), 12),
            (6, id6, (19, 20, 21), 15),
        ):
            for digit, gid in enumerate(gids):
                struct.pack_into(
                    "<H", target,
                    font_png_tool.LOOKUP_START + (font_png_tool.FULLWIDTH_DIGIT_LOOKUP_START + digit) * 2,
                    gid,
                )
                rows = [0] * 13
                rows[1] = (1 << min(digit, width - 1)) | 1
                rows[11] = (1 << (width - 1)) | 1
                struct.pack_into("<13H", target, font_png_tool.GLYPH_START + gid * 26, *rows)
        (resources / "0005.bin").write_bytes(id5)
        (resources / "0006.bin").write_bytes(id6)
        return workdir

    def test_record_png_roundtrip_uses_bank_specific_widths(self):
        for width in (12, 15):
            pixels = [[False] * width for _ in range(13)]
            pixels[0][0] = True
            pixels[6][width - 1] = True
            record = font_png_tool.encode_record(pixels, width)
            self.assertEqual(font_png_tool.decode_record(record, width), pixels)
            png = font_png_tool.png_from_record(record, width)
            self.assertEqual(png.size, (width, 13))
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "glyph.png"
                png.save(path)
                self.assertEqual(font_png_tool.record_from_png(path, width), record)

    def test_export_then_import_without_edits_is_byte_exact(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = self.make_workdir(root)
            font_dir = root / "FONTS"
            font_png_tool.export_digits(workdir, font_dir)
            output = root / "IMPORTED"
            report = root / "report.json"
            result = font_png_tool.import_digits(workdir, font_dir, output, report)
            self.assertEqual(result["changed_glyph_count"], 0)
            for rid in (5, 6):
                self.assertEqual(
                    (workdir / "resources" / f"{rid:04d}.bin").read_bytes(),
                    (output / "resources" / f"{rid:04d}.bin").read_bytes(),
                )

    def test_only_edited_digit_glyph_record_is_changed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = self.make_workdir(root)
            font_dir = root / "FONTS"
            font_png_tool.export_digits(workdir, font_dir)
            png_path = font_dir / "ID005_SCSFONT" / "digits" / "digit_4.png"
            with Image.open(png_path) as source:
                image = source.convert("RGBA")
            pixels = image.load()
            pixels[0, 0] = (255, 255, 255, 255)
            image.save(png_path)

            output = root / "IMPORTED"
            report_path = root / "report.json"
            report = font_png_tool.import_digits(workdir, font_dir, output, report_path)
            self.assertEqual(report["changed_resource_ids"], [5])
            self.assertEqual(report["changed_glyph_count"], 1)

            before = (workdir / "resources" / "0005.bin").read_bytes()
            after = (output / "resources" / "0005.bin").read_bytes()
            gid = 53
            start = font_png_tool.GLYPH_START + gid * font_png_tool.RECORD_SIZE
            self.assertEqual(before[:start], after[:start])
            self.assertNotEqual(before[start:start + 26], after[start:start + 26])
            self.assertEqual(before[start + 26:], after[start + 26:])
            self.assertEqual(
                (workdir / "resources" / "0006.bin").read_bytes(),
                (output / "resources" / "0006.bin").read_bytes(),
            )

    def test_import_updates_merged_id5_verification_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = self.make_workdir(root)
            font_dir = root / "FONTS"
            font_png_tool.export_digits(workdir, font_dir)
            id5 = (workdir / "resources" / "0005.bin").read_bytes()
            marker = {
                "format": "EsVb translated EPICA + Russian font merge",
                "resource_id": 5,
                "patched_id5_sha256": font_png_tool.sha256(id5),
            }
            (workdir / "ru_font_merge.json").write_text(json.dumps(marker), encoding="utf-8")

            png_path = font_dir / "ID005_SCSFONT" / "digits" / "digit_0.png"
            with Image.open(png_path) as source:
                image = source.convert("RGBA")
            image.putpixel((0, 0), (255, 255, 255, 255))
            image.save(png_path)

            output = root / "IMPORTED"
            font_png_tool.import_digits(workdir, font_dir, output, root / "report.json")
            updated = json.loads((output / "ru_font_merge.json").read_text(encoding="utf-8"))
            output_id5 = (output / "resources" / "0005.bin").read_bytes()
            self.assertEqual(updated["patched_id5_sha256"], font_png_tool.sha256(output_id5))
            self.assertEqual(updated["digit_png_overrides"], [{
                "digit": 0,
                "glyph_id": 49,
                "png": "ID005_SCSFONT/digits/digit_0.png",
            }])

    def test_import_rejects_png_with_lost_transparency(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = self.make_workdir(root)
            font_dir = root / "FONTS"
            font_png_tool.export_digits(workdir, font_dir)
            png_path = font_dir / "ID005_SCSFONT" / "digits" / "digit_0.png"
            with Image.open(png_path) as source:
                flattened = source.convert("RGB")
            flattened.save(png_path)
            with self.assertRaisesRegex(ValueError, "потерял прозрачный фон"):
                font_png_tool.import_digits(workdir, font_dir, root / "IMPORTED", root / "report.json")

    def test_import_rejects_resized_png(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = self.make_workdir(root)
            font_dir = root / "FONTS"
            font_png_tool.export_digits(workdir, font_dir)
            png_path = font_dir / "ID006_W_FONT" / "digits" / "digit_1.png"
            with Image.open(png_path) as source:
                resized = source.resize((16, 13))
            resized.save(png_path)
            with self.assertRaisesRegex(ValueError, "ожидается PNG 15x13"):
                font_png_tool.import_digits(workdir, font_dir, root / "IMPORTED", root / "report.json")


if __name__ == "__main__":
    unittest.main()
