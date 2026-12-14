import hashlib
import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
EPICA_DIR = HERE.parents[1]
FIXTURES = HERE.parent / "fixtures"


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
    def test_outer_lzss_inventory_has_73_loader_supported_profiles(self):
        expected_ids = (
            {5, 6, 7, 8, 16}
            | set(range(176, 215))
            | set(range(422, 475, 2))
            | {476, 477}
        )
        self.assertEqual(len(EP.BUILTIN_SPECS), 73)
        self.assertEqual(set(EP.BUILTIN_SPECS), expected_ids)
        self.assertNotIn(9, EP.BUILTIN_SPECS)
        self.assertNotIn(10, EP.BUILTIN_SPECS)
        for rid in (9, 10):
            self.assertEqual(EP.default_spec_for(rid)["codec"], "raw")
            self.assertIsNone(EP.default_spec_for(rid)["decode_mode"])
            self.assertIn("0x8001479C", EP.default_spec_for(rid)["note"])
        self.assertEqual(EP.BUILTIN_SPECS[16]["decode_mode"], "eof")
        for rid in range(422, 475, 2):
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

    def make_tim(self):
        prefix = b"PAD"
        clut_data = bytes(range(32))
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 0, 0, 16, 1) + clut_data
        image_data = bytes([0x21, 0x43, 0x65, 0x87] * 4)
        image = struct.pack("<IHHHH", 12 + len(image_data), 0, 0, 4, 2) + image_data
        return prefix + struct.pack("<II", 0x10, 0x08) + clut + image, len(prefix), image_data

    def test_tim_parser_finds_embedded_4bpp_tim_and_exact_offsets(self):
        data, offset, raw_image = self.make_tim()
        found = TX.find_tims(data)
        self.assertEqual(len(found), 1)
        tim = found[0]
        self.assertEqual(tim["offset"], offset)
        self.assertEqual(tim["bpp"], 4)
        self.assertEqual((tim["pixel_width"], tim["height"]), (16, 2))
        d = tim["image"]["data_offset"]
        self.assertEqual(data[d:d + len(raw_image)], raw_image)

    def test_4bpp_png_indices_repack_low_nibble_first(self):
        from PIL import Image
        data, offset, _ = self.make_tim()
        tim = TX.parse_tim(data, offset)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "indices.png"
            image = Image.new("L", (16, 2))
            image.putdata(list(range(16)) + list(reversed(range(16))))
            image.save(path)
            packed = TX.import_indices_png(path, tim)
        self.assertEqual(len(packed), tim["image"]["data_size"])
        self.assertEqual((packed[0], packed[1], packed[7]), (0x10, 0x32, 0xFE))

    def test_tim_parser_rejects_truncated_block(self):
        data, offset, _ = self.make_tim()
        self.assertIsNone(TX.parse_tim(data[:-1], offset))

    def test_custom_startup_ids_9_and_10_are_not_standard_tim_catalog_entries(self):
        data, _offset, _raw_image = self.make_tim()
        entry = {"id": 9, "file": "resources/0009.bin"}
        standard, excluded = TX.catalog_tims_for_resource(9, data, entry)
        self.assertEqual(standard, [])
        self.assertEqual(len(excluded), 1)
        self.assertEqual(excluded[0]["bpp"], 4)

        entry = {"id": 10, "file": "resources/0010.bin"}
        standard, excluded = TX.catalog_tims_for_resource(10, data, entry)
        self.assertEqual(standard, [])
        self.assertEqual(len(excluded), 1)

        entry = {"id": 7, "file": "resources/0007.bin"}
        standard, excluded = TX.catalog_tims_for_resource(7, data, entry)
        self.assertEqual(len(standard), 1)
        self.assertEqual(excluded, [])

    def test_outer_lzss_catalog_expectation_matches_runtime_profiles(self):
        self.assertEqual(TX.EXPECTED_OUTER_LZSS_COUNT, len(EP.BUILTIN_SPECS))
        self.assertEqual(TX.EXPECTED_OUTER_LZSS_COUNT, 73)
        self.assertEqual(TX.EXPECTED_TIM_COUNT, 213)

    def test_p2_golden_stream_and_exact_encoder_match(self):
        data = (FIXTURES / "id176_decoded.bin").read_bytes()
        self.assertEqual(len(data), 8548)
        self.assertEqual(hashlib.sha256(data).hexdigest(), "6607ffc6467afa0bf9661f74e3658146c95cd321555dc74ee5b91157b00ed2ab")
        parsed = TX.parse_secondary_image_set(data, 176)
        tile = parsed["p2_tiles_internal"][0]
        start = tile["resource_offset"]
        compressed = data[start:start + tile["compressed_size"]]
        decoded = TX.decode_p2_lzw(compressed, 0x120)
        self.assertEqual(hashlib.sha256(decoded).hexdigest(), "9ead616bf6a848c2afea711f0ef710fcf73a99dcde6313e7a05e5e635a720d4e")
        self.assertEqual(TX.encode_p2_lzw(decoded), compressed)

    def test_all_image_set_structure_counts_for_golden_resource(self):
        data = (FIXTURES / "id176_decoded.bin").read_bytes()
        parsed = TX.parse_secondary_image_set(data, 176)
        self.assertEqual(len(parsed["root_tiles"]), 16)
        self.assertEqual(parsed["root_clut"]["data_size"], 0x20)
        self.assertEqual(len(parsed["p0_records"]), 28)
        self.assertEqual(parsed["p1_group_count"], 18)
        self.assertEqual(parsed["p1_tuple_count"], 72)
        self.assertEqual(len(parsed["p2_tiles_internal"]), 28)
        self.assertEqual(parsed["p2_referenced_index_count"], 24)
        self.assertEqual(parsed["p2_unreferenced_indices"], [24, 25, 26, 27])

    def test_p2_stream_width_growth_round_trips(self):
        import random
        rng = random.Random(170214)
        for size in (288, 512, 1024, 2048):
            source = bytes(rng.randrange(256) for _ in range(size))
            encoded = TX.encode_p2_lzw(source)
            self.assertEqual(TX.decode_p2_lzw(encoded, size), source)

    def test_rebuild_p2_updates_offsets_and_resource_word_counts(self):
        source = (FIXTURES / "id176_decoded.bin").read_bytes()
        parsed = TX.parse_secondary_image_set(source, 176)
        tile0 = bytearray(parsed["p2_tiles_internal"][0]["decoded_data"])
        tile0[:] = bytes((i * 73 + 19) & 0xFF for i in range(0x120))
        rebuilt = TX.rebuild_p2_resource(source, parsed, {0: bytes(tile0)})
        self.assertNotEqual(len(rebuilt), len(source))
        new_words = struct.unpack_from("<H", rebuilt, 8)[0]
        aux_words = struct.unpack_from("<H", rebuilt, 6)[0]
        self.assertEqual(new_words * 4, len(rebuilt))
        aux_start = struct.unpack_from("<H", rebuilt, 4)[0] * 4
        self.assertEqual(aux_words * 4, len(rebuilt) - aux_start)
        checked = TX.parse_secondary_image_set(rebuilt, 176)
        self.assertEqual(checked["p2_tiles_internal"][0]["decoded_data"], bytes(tile0))
        self.assertEqual(len(checked["p2_tiles_internal"]), 28)

    def test_noop_import_passthrough_preserves_all_source_files(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source"
            output = Path(temp) / "output"
            (source / "resources").mkdir(parents=True)
            (source / "resources" / "0001.bin").write_bytes(b"unchanged resource bytes")
            (source / "manifest.json").write_text("{}\n", encoding="utf-8")

            result = TX.copy_workdir_for_noop_import(source, output, "No edits detected.")

            self.assertEqual(result, 0)
            self.assertEqual(
                (output / "resources" / "0001.bin").read_bytes(),
                b"unchanged resource bytes",
            )
            self.assertEqual(
                (output / "manifest.json").read_text(encoding="utf-8"),
                "{}\n",
            )

    def test_root_tile_index_png_round_trip(self):
        from PIL import Image
        raw = bytes((i * 37 + 11) & 0xFF for i in range(0x120))
        indices = TX.root_tile_indices(raw)
        self.assertEqual(len(indices), 24 * 24)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "root.png"
            image = Image.new("L", (24, 24))
            image.putdata(indices)
            image.save(path)
            packed = TX.import_root_tile_indices_png(path)
        self.assertEqual(packed, raw)


if __name__ == "__main__":
    unittest.main()
