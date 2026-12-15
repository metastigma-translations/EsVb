import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
EPICA_DIR = HERE.parents[1]
sys.path.insert(0, str(EPICA_DIR / "epica_texture_tool.pyz"))
import epica_texture_tool as TX


class RuntimeTimExportTests(unittest.TestCase):
    def make_short_clut_tim(self, flags=0x09, image_words=64, height=200):
        image_bytes = image_words * height * 2
        image_header = 0x314
        image_data = image_header + 12
        total = image_data + image_bytes
        data = bytearray(total)
        struct.pack_into("<II", data, 0, 0x10, flags)
        struct.pack_into("<I", data, 0x08, 0x30C)
        struct.pack_into("<HHHH", data, 0x0C, 896, 250, 64, 6)
        struct.pack_into("<I", data, image_header, 12 + image_bytes)
        struct.pack_into("<HHHH", data, image_header + 4, 896, 0, image_words, height)
        # 16-colour CLUT bank selected by the battle HUD CBA.
        struct.pack_into("<16H", data, 0x114, *([0, 0x8001] + [0x7FFF] * 14))
        data[image_data:] = bytes((i * 13 + 7) & 0xFF for i in range(image_bytes))
        return bytes(data)

    def test_id007_header_8bpp_exports_runtime_4bpp_256x200(self):
        data = self.make_short_clut_tim()
        source = TX.parse_tim(data, 0)
        self.assertEqual((source["bpp"], source["pixel_width"]), (8, 128))

        runtime = TX.runtime_tim_view(7, source)
        self.assertEqual((runtime["bpp"], runtime["pixel_width"], runtime["height"]), (4, 256, 200))
        self.assertEqual(runtime["tim_header_bpp"], 8)
        self.assertEqual(runtime["preview_palette_data_offset"], 0x114)
        self.assertEqual(runtime["preview_palette_entries"], 16)

        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview.png"
            TX.render_tim_preview(data, runtime, preview)
            self.assertTrue(preview.is_file())
            self.assertFalse((Path(temp) / "indices.png").exists())
            from PIL import Image
            with Image.open(preview) as image:
                self.assertEqual(image.size, (256, 200))
                self.assertEqual(set(image.getchannel("A").getdata()), {0, 255})

    def test_short_clut_4bpp_runtime_geometry_is_applied_for_other_resource_ids(self):
        data = self.make_short_clut_tim(image_words=128, height=170)
        runtime = TX.runtime_tim_view(16, TX.parse_tim(data, 0))
        self.assertEqual((runtime["bpp"], runtime["pixel_width"], runtime["height"]), (4, 512, 170))
        self.assertTrue(runtime["runtime_bpp_inferred"])

    def test_wide_clut_8bpp_tim_keeps_header_geometry(self):
        data = self.make_short_clut_tim()
        mutable = bytearray(data)
        # Replace the CLUT block with a full-width 128-word palette rectangle.
        # The image block stays at +0x314 for this focused parser fixture.
        struct.pack_into("<I", mutable, 0x08, 0x60C)
        struct.pack_into("<HHHH", mutable, 0x0C, 896, 250, 128, 6)
        # A real TIM with this enlarged CLUT moves the image block; construct it.
        clut_data = bytes(128 * 6 * 2)
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 896, 250, 128, 6) + clut_data
        old_image = mutable[0x314:]
        tim = struct.pack("<II", 0x10, 0x09) + clut + old_image
        parsed = TX.parse_tim(tim, 0)
        runtime = TX.runtime_tim_view(7, parsed)
        self.assertEqual((runtime["bpp"], runtime["pixel_width"]), (8, 128))
        self.assertFalse(runtime["runtime_bpp_inferred"])

    def test_ps1_stp_is_not_converted_to_half_png_alpha(self):
        self.assertEqual(TX.ps1_color(0x8001)[3], 255)
        self.assertEqual(TX.ps1_color(0x0000)[3], 0)


if __name__ == "__main__":
    unittest.main()
