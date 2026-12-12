import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
EPICA_DIR = HERE.parents[1]

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

EP = load_module("epica_tool", EPICA_DIR / "epica_tool.py")
sys.path.insert(0, str(EPICA_DIR / "epica_texture_tool.pyz"))
import epica_texture_tool as TX

class EpicaTextureToolTests(unittest.TestCase):
    def test_outer_lzss_inventory_has_75_verified_profiles(self):
        self.assertEqual(len(EP.BUILTIN_SPECS), 75)
        self.assertEqual(EP.BUILTIN_SPECS[16]["decode_mode"], "eof")
        for rid in (422, 424, 430, 432, 448, 450, 474):
            self.assertEqual(EP.BUILTIN_SPECS[rid]["decode_mode"], "u32x4@0x08")
        self.assertNotIn(475, EP.BUILTIN_SPECS)

    def test_dynamic_inner_lzss_requires_valid_directory_and_full_consumption(self):
        source = bytearray(0x30)
        struct.pack_into("<I4I", source, 0, 0x14, 0x18, 0x20, 0x28, 0x30)
        source[0x14:] = bytes(range(0x1C))
        compressed = EP.lzss_encode(bytes(source))
        decoded, info = TX.probe_dynamic_lzss(compressed, EP)
        self.assertEqual(decoded, bytes(source))
        self.assertEqual(info["decode_mode"], TX.INNER_MODE)
        with self.assertRaises((ValueError, EOFError)):
            TX.probe_dynamic_lzss(compressed + b"\\x00", EP)

    def _tim(self):
        prefix = b"PAD"
        clut_data = bytes(range(32))
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 0, 0, 16, 1) + clut_data
        image_data = bytes([0x21, 0x43, 0x65, 0x87] * 4)
        image = struct.pack("<IHHHH", 12 + len(image_data), 0, 0, 4, 2) + image_data
        return prefix + struct.pack("<II", 0x10, 0x08) + clut + image, len(prefix), image_data

    def test_embedded_4bpp_tim_and_exact_offsets(self):
        data, offset, raw_image = self._tim()
        tims = TX.find_tims(data)
        self.assertEqual(len(tims), 1)
        self.assertEqual(tims[0]["offset"], offset)
        self.assertEqual(tims[0]["bpp"], 4)
        self.assertEqual((tims[0]["pixel_width"], tims[0]["height"]), (16, 2))
        d = tims[0]["image"]["data_offset"]
        self.assertEqual(data[d:d+len(raw_image)], raw_image)

    def test_4bpp_index_png_pack_order(self):
        from PIL import Image
        data, offset, _ = self._tim()
        tim = TX.parse_tim(data, offset)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "indices.png"
            image = Image.new("L", (16, 2))
            image.putdata(list(range(16)) + list(reversed(range(16))))
            image.save(path)
            packed = TX.import_indices_png(path, tim)
        self.assertEqual(len(packed), tim["image"]["data_size"])
        self.assertEqual((packed[0], packed[1], packed[7]), (0x10, 0x32, 0xFE))

    def test_truncated_tim_block_is_rejected(self):
        data, offset, _ = self._tim()
        self.assertIsNone(TX.parse_tim(data[:-1], offset))

if __name__ == "__main__":
    unittest.main()
