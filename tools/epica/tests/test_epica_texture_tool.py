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

    def make_resource7_tim(self):
        # Real Resource 7 block geometry: 64 VRAM words x 200 rows.
        clut_data = bytes((i * 3) & 0xFF for i in range(64 * 6 * 2))
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 896, 250, 64, 6) + clut_data
        image_data = bytes((i * 29 + 7) & 0xFF for i in range(64 * 200 * 2))
        image = struct.pack("<IHHHH", 12 + len(image_data), 896, 0, 64, 200) + image_data
        return struct.pack("<II", 0x10, 0x09) + clut + image, image_data

    def test_narrow_16_colour_clut_infers_4bpp_runtime_view_for_all_matching_tims(self):
        data, _raw_image = self.make_resource7_tim()
        parsed = TX.parse_tim(data, 0)
        self.assertEqual((parsed["flags"], parsed["mode"], parsed["bpp"]), (0x09, 1, 8))
        self.assertEqual((parsed["pixel_width"], parsed["height"]), (128, 200))

        resource7 = TX.apply_tim_runtime_view(7, parsed)
        self.assertEqual((resource7["mode"], resource7["bpp"], resource7["pixel_width"]), (1, 8, 128))
        self.assertEqual((resource7["view_mode"], resource7["view_bpp"], resource7["view_pixel_width"], resource7["view_height"]), (0, 4, 256, 200))
        self.assertEqual(resource7["flags"], 0x09)

        other = TX.apply_tim_runtime_view(265, parsed)
        self.assertEqual((other["view_mode"], other["view_bpp"], other["view_pixel_width"]), (0, 4, 256))
        self.assertEqual(other["view_palette_banks_per_row"], 4)
        self.assertEqual(other["flags"], 0x09)
        self.assertEqual(other["mode"], 1)

    def test_full_256_word_clut_keeps_8bpp_runtime_view(self):
        clut_data = bytes(256 * 2)
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 0, 0, 256, 1) + clut_data
        image_data = bytes(64 * 2 * 4)
        image = struct.pack("<IHHHH", 12 + len(image_data), 0, 0, 64, 4) + image_data
        data = struct.pack("<II", 0x10, 0x09) + clut + image
        parsed = TX.parse_tim(data, 0)
        view = TX.apply_tim_runtime_view(300, parsed)
        self.assertEqual((view["view_mode"], view["view_bpp"], view["view_pixel_width"]), (1, 8, 128))
        self.assertIsNone(view["view_palette_banks_per_row"])

    def test_resource7_runtime_export_creates_only_visual_preview(self):
        from PIL import Image
        data, _raw_image = self.make_resource7_tim()
        tim = TX.apply_tim_runtime_view(7, TX.parse_tim(data, 0))
        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview.png"
            indices = Path(temp) / "indices.png"
            TX.render_tim_preview(data, tim, preview)
            with Image.open(preview) as preview_image:
                self.assertEqual(preview_image.size, (256, 200))
                self.assertEqual(preview_image.mode, "RGBA")
            self.assertFalse(indices.exists())

    def test_ps1_stp_is_not_exported_as_png_alpha(self):
        # 0000h is transparent; STP on a visible colour is renderer state, not 50% PNG alpha.
        self.assertEqual(TX.ps1_color(0), (0, 0, 0, 0))
        self.assertEqual(TX.ps1_color(0x0001)[3], 255)
        self.assertEqual(TX.ps1_color(0x8001)[3], 255)
        self.assertEqual(TX.ps1_color(0x8000)[3], 255)

    def test_indexed_preview_import_preserves_stp_separately_from_alpha(self):
        from PIL import Image
        # Index 1 is visible green with STP; indices 2/3 share another colour,
        # but differ in STP. Recolouring source STP must select index 3; filling
        # a transparent texel must select the non-STP index 2.
        words = [0, 0x8001, 0x03E0, 0x83E0] + [0] * 12
        clut_data = b"".join(struct.pack("<H", word) for word in words)
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 0, 0, 16, 1) + clut_data
        raw = bytes([0x01, 0x00])  # four 4bpp pixels; first=index 1 (STP), second=index 0 (transparent)
        image = struct.pack("<IHHHH", 12 + len(raw), 0, 0, 1, 1) + raw
        resource = struct.pack("<II", 0x10, 0x08) + clut + image
        tim = TX.parse_tim(resource, 0)
        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview.png"
            TX.render_tim_preview(resource, tim, preview)
            with Image.open(preview) as im:
                self.assertEqual(im.getpixel((0, 0))[3], 255)
                self.assertEqual(im.getpixel((1, 0))[3], 0)
                edited = im.convert("RGBA")
            edited.putpixel((0, 0), TX.ps1_color(words[2]))
            edited.putpixel((1, 0), TX.ps1_color(words[2]))
            edited.save(preview)
            packed = TX.import_tim_preview_png(preview, resource, tim)
        self.assertEqual(packed[0] & 0x0F, 3)  # retains original STP class
        self.assertEqual(packed[0] >> 4, 2)   # newly filled texel defaults non-STP

    def test_16bpp_preview_import_keeps_stp_bit_but_uses_binary_alpha(self):
        from PIL import Image
        raw = struct.pack("<HH", 0x8001, 0x0000)
        image = struct.pack("<IHHHH", 12 + len(raw), 0, 0, 2, 1) + raw
        resource = struct.pack("<II", 0x10, 0x02) + image
        tim = TX.parse_tim(resource, 0)
        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview.png"
            TX.render_tim_preview(resource, tim, preview)
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            self.assertEqual(edited.getpixel((0, 0))[3], 255)
            self.assertEqual(edited.getpixel((1, 0))[3], 0)
            edited.putpixel((0, 0), (0, 0, 255, 255))
            edited.putpixel((1, 0), (255, 255, 255, 255))
            edited.save(preview)
            packed = TX.import_tim_preview_png(preview, resource, tim)
        first, second = struct.unpack("<HH", packed)
        self.assertTrue(first & 0x8000)  # original STP survives a recolour
        self.assertFalse(second & 0x8000)  # transparent-to-visible defaults non-STP
        self.assertNotEqual(second, 0)

    def test_tim_preview_import_uses_visual_rgba_and_preserves_unchanged_indices(self):
        from PIL import Image
        # 16-colour CLUT with transparent entry 0 and distinct opaque colours.
        words = [0]
        for i in range(1, 16):
            r, g, b = i, (i * 3) & 31, (i * 7) & 31
            alpha_bit = 0x8000 if i in (1, 6) else 0
            words.append(alpha_bit | r | (g << 5) | (b << 10))
        clut_data = b"".join(struct.pack("<H", x) for x in words)
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 0, 0, 16, 1) + clut_data
        raw = bytes([0x10, 0x32] * 16)
        image = struct.pack("<IHHHH", 12 + len(raw), 0, 0, 4, 4) + raw
        resource = bytearray(struct.pack("<II", 0x10, 0x08) + clut + image)
        tim = TX.parse_tim(bytes(resource), 0)
        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview.png"
            TX.render_tim_preview(bytes(resource), tim, preview)
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            # Edit one originally transparent pixel to palette index 5's exact RGBA.
            palette = [TX.ps1_color(word) for word in words]
            px = list(edited.getdata())
            px[0] = palette[5]
            px[1] = palette[6]  # semi-transparent -> another semi-transparent CLUT entry
            edited.putdata(px)
            edited.save(preview)
            packed = TX.import_tim_preview_png(preview, resource, tim)
        self.assertEqual(len(packed), len(raw))
        self.assertEqual(packed[0] & 0x0F, 5)
        # All other nibbles, including duplicate-visible colours, stay exact.
        self.assertEqual(packed[0] >> 4, 6)
        self.assertEqual(packed[1:], raw[1:])

    def test_tim_preview_import_uses_8bpp_rgba_palette_indices(self):
        from PIL import Image
        # Full 256-entry CLUT keeps the actual 8bpp path.
        words = [0] + [(i * 47) & 0x7FFF for i in range(1, 256)]
        clut_data = b"".join(struct.pack("<H", x) for x in words)
        clut = struct.pack("<IHHHH", 12 + len(clut_data), 0, 0, 256, 1) + clut_data
        raw = bytes(range(32))
        image = struct.pack("<IHHHH", 12 + len(raw), 0, 0, 8, 2) + raw
        resource = struct.pack("<II", 0x10, 0x09) + clut + image
        tim = TX.apply_tim_runtime_view(300, TX.parse_tim(resource, 0))
        self.assertEqual(tim["view_mode"], 1)
        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview.png"
            TX.render_tim_preview(resource, tim, preview)
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            palette = [TX.ps1_color(word) for word in words]
            pixels = list(edited.getdata())
            pixels[0] = palette[200]
            edited.putdata(pixels)
            edited.save(preview)
            packed = TX.import_tim_preview_png(preview, resource, tim)
        self.assertEqual(len(packed), len(raw))
        self.assertEqual(packed[0], 200)
        self.assertEqual(packed[1:], raw[1:])

    def test_cli_import_uses_preview_png_and_ignores_indices_png(self):
        import json
        from types import SimpleNamespace
        from PIL import Image
        import hashlib
        data, offset, raw_image = self.make_tim()
        entry = {"id": 7, "file": "resources/0007.bin"}
        record = TX.tim_records_for_resource(7, data, entry)[0]
        source_hash = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = root / "EPICA_work"
            (workdir / "resources").mkdir(parents=True)
            (workdir / "catalog").mkdir()
            (workdir / entry["file"]).write_bytes(data)
            (workdir / "manifest.json").write_text(json.dumps({
                "source_sha256": TX.EXPECTED_SOURCE_SHA256,
                "entries": [{**entry, "decoded_sha256": source_hash}],
            }), encoding="utf-8")
            (workdir / "catalog" / "texture_catalog.json").write_text(json.dumps({
                "source_sha256": TX.EXPECTED_SOURCE_SHA256,
                "textures": [record],
            }), encoding="utf-8")
            texture_dir = root / "TEXTURES" / "TIM"
            folder = texture_dir / record["folder"]
            folder.mkdir(parents=True)
            (folder / "metadata.json").write_text(json.dumps({
                "resource_sha256": source_hash,
                "offset": offset,
                "image_data_sha256": hashlib.sha256(raw_image).hexdigest(),
            }), encoding="utf-8")
            tim = TX.apply_tim_runtime_view(7, TX.parse_tim(data, offset))
            preview = folder / "preview.png"
            indices = folder / "indices.png"  # stale legacy file must not affect preview import
            TX.render_tim_preview(data, tim, preview)
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            original_palette = [TX.ps1_color(struct.unpack_from("<H", data, tim["clut"]["data_offset"] + i * 2)[0]) for i in range(16)]
            pixels = list(edited.getdata())
            pixels[0] = original_palette[5]
            edited.putdata(pixels)
            edited.save(preview)
            # A deliberately conflicting dark index image must be ignored.
            Image.new("L", edited.size, 14).save(indices)
            out = root / "TIM_WORK"
            TX.cmd_import(SimpleNamespace(
                workdir=str(workdir), catalog=None, texture_dir=str(texture_dir), output_workdir=str(out)
            ))
            rebuilt = (out / entry["file"]).read_bytes()
            rebuilt_tim = TX.parse_tim(rebuilt, offset)
            self.assertEqual(rebuilt[0:offset], data[0:offset])
            self.assertEqual(rebuilt[8:tim["image"]["header_offset"]], data[8:tim["image"]["header_offset"]])
            self.assertEqual(rebuilt_tim["flags"], tim["flags"])
            self.assertEqual(rebuilt[rebuilt_tim["clut"]["data_offset"]:rebuilt_tim["clut"]["data_offset"] + rebuilt_tim["clut"]["data_size"]],
                             data[tim["clut"]["data_offset"]:tim["clut"]["data_offset"] + tim["clut"]["data_size"]])
            pixel_bytes = rebuilt[rebuilt_tim["image"]["data_offset"]:rebuilt_tim["image"]["data_offset"] + rebuilt_tim["image"]["data_size"]]
            self.assertEqual(pixel_bytes[0] & 0x0F, 5)
            self.assertEqual(len(rebuilt), len(data))

    def test_tim_preview_import_preserves_alpha_and_roundtrips_untouched_texture(self):
        from PIL import Image
        data, offset, raw_image = self.make_tim()
        tim = TX.parse_tim(data, offset)
        with tempfile.TemporaryDirectory() as temp:
            preview = Path(temp) / "preview.png"
            TX.render_tim_preview(data, tim, preview)
            self.assertEqual(TX.import_tim_preview_png(preview, data, tim), raw_image)

    def test_root_tile_preview_import_preserves_original_indices_and_alpha(self):
        from PIL import Image
        words = [0] + [((i & 31) | (((i * 2) & 31) << 5) | (((i * 3) & 31) << 10)) for i in range(1, 16)]
        clut = b"".join(struct.pack("<H", x) for x in words)
        original = bytes([0x10, 0x32] * 144)
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            preview = folder / "preview.png"
            TX.render_root_tile_preview(original, clut, preview)
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            palette = [TX.ps1_color(word) for word in words]
            px = list(edited.getdata())
            px[0] = palette[7]
            edited.putdata(px)
            edited.save(preview)
            imported = TX.import_root_tile_preview_png(preview, clut, original)
        self.assertEqual(len(imported), 0x120)
        self.assertEqual(imported[0] & 0x0F, 7)
        self.assertEqual(imported[0] >> 4, 1)
        self.assertEqual(imported[1:], original[1:])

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

    def test_graphics_cli_imports_p2_preview_and_ignores_indices_and_raw_files(self):
        import json
        from types import SimpleNamespace
        from PIL import Image
        data = (FIXTURES / "id176_decoded.bin").read_bytes()
        parsed = TX.parse_secondary_image_set(data, 176)
        tile = parsed["p2_tiles_internal"][0]
        original = tile["decoded_data"]
        clut_info = parsed["root_clut"]
        clut = data[clut_info["resource_offset"]:clut_info["resource_offset"] + clut_info["data_size"]]
        palette = [TX.ps1_color(struct.unpack_from("<H", clut, i * 2)[0]) for i in range(16)]
        old_index = TX.root_tile_indices(original)[0]
        new_index = (old_index + 1) % 16
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = root / "EPICA_work"
            (workdir / "resources").mkdir(parents=True)
            (workdir / "catalog").mkdir()
            (workdir / "resources" / "0176.bin").write_bytes(data)
            resource_hash = hashlib.sha256(data).hexdigest()
            (workdir / "manifest.json").write_text(json.dumps({
                "source_sha256": TX.EXPECTED_SOURCE_SHA256,
                "entries": [{"id": 176, "file": "resources/0176.bin", "decoded_sha256": resource_hash}],
            }), encoding="utf-8")
            graphic = {
                "graphic_id": "ID176_P2_00", "resource_id": 176,
                "resource_sha256": resource_hash, "graphic_type": "p2_tile",
                "index": 0, "resource_offset": tile["resource_offset"],
                "folder": "ID176_P2_00", "decoded_sha256": hashlib.sha256(original).hexdigest(),
                "decoded_size": len(original),
            }
            graphics = [graphic] + [
                {"folder": f"_unused_{i}"} for i in range(1754)
            ]
            (workdir / "catalog" / "graphics_catalog.json").write_text(json.dumps({
                "source_sha256": TX.EXPECTED_SOURCE_SHA256,
                "graphics_record_count": 1755, "graphics": graphics,
            }), encoding="utf-8")
            graphics_dir = root / "TEXTURES" / "GRAPHICS"
            folder = graphics_dir / graphic["folder"]
            folder.mkdir(parents=True)
            (folder / "metadata.json").write_text(json.dumps(graphic), encoding="utf-8")
            preview = folder / "preview.png"
            raw_path = folder / "decoded_data.bin"
            indices = folder / "indices.png"  # stale legacy file must not affect preview import
            TX.render_root_tile_preview(original, clut, preview)
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            pixels = list(edited.getdata())
            pixels[0] = palette[new_index]
            edited.putdata(pixels)
            edited.save(preview)
            Image.new("L", (24, 24), 15).save(indices)
            raw_path.write_bytes(bytes([0xAA]) * 0x120)
            out = root / "GRAPHICS_WORK"
            TX.cmd_graphics_import(SimpleNamespace(
                workdir=str(workdir), catalog=None, graphics_dir=str(graphics_dir), output_workdir=str(out)
            ))
            rebuilt = (out / "resources" / "0176.bin").read_bytes()
            checked = TX.parse_secondary_image_set(rebuilt, 176)
            self.assertEqual(checked["p2_tiles_internal"][0]["decoded_data"][0] & 0x0F, new_index)
            self.assertEqual(checked["p2_tiles_internal"][0]["decoded_data"][1:], original[1:])
            self.assertEqual(
                rebuilt[clut_info["resource_offset"]:clut_info["resource_offset"] + 0x20], clut
            )
            for i in range(1, len(parsed["p2_tiles_internal"])):
                self.assertEqual(checked["p2_tiles_internal"][i]["decoded_data"], parsed["p2_tiles_internal"][i]["decoded_data"])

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

    def test_p2_tile_is_exported_as_structural_24x24_4bpp_view(self):
        data = (FIXTURES / "id176_decoded.bin").read_bytes()
        parsed = TX.parse_secondary_image_set(data, 176)
        tile = parsed["p2_tiles_internal"][0]
        self.assertEqual(len(tile["decoded_data"]), 0x120)
        self.assertEqual((tile["bpp"], tile["pixel_width"], tile["height"]), (4, 24, 24))
        self.assertEqual(tile["clut_id"], "ID176_ROOT_CLUT")
        self.assertIn("structural inference", tile["format_confidence"])
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            preview_path = folder / "preview.png"
            indices_path = folder / "indices.png"
            clut_info = parsed["root_clut"]
            clut = data[clut_info["resource_offset"]:clut_info["resource_offset"] + clut_info["data_size"]]
            TX.render_root_tile_preview(tile["decoded_data"], clut, preview_path)
            self.assertFalse(indices_path.exists())
            from PIL import Image
            with Image.open(preview_path) as image:
                self.assertEqual(image.size, (24, 24))


if __name__ == "__main__":
    unittest.main()
