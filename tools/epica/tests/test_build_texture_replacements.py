import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "tools" / "epica" / "epica_texture_tool.pyz"))
import epica_texture_tool as TX

SPEC = importlib.util.spec_from_file_location("workflow_two_bat", ROOT / "workflow_two_bat.py")
WORKFLOW = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WORKFLOW
SPEC.loader.exec_module(WORKFLOW)


class BuildTextureReplacementTests(unittest.TestCase):
    def test_only_changed_resources_are_exported_under_original_resource_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            final_work = root / "FINAL_WORK"
            (final_work / "resources").mkdir(parents=True)
            (final_work / "resources" / "0007.bin").write_bytes(b"changed-resource-seven")
            (final_work / "resources" / "0176.bin").write_bytes(b"changed-resource-176")
            previous_build = WORKFLOW.BUILD
            try:
                WORKFLOW.BUILD = root / "BUILD"
                changes = {
                    7: {
                        "resource_id": 7,
                        "resource_file": "resources/0007.bin",
                        "changed_tim_textures": [{"texture_id": "ID007_OFF00000000", "changed_parts": ["preview.png"]}],
                        "changed_graphics_blocks": [],
                    }
                }
                result = WORKFLOW.export_build_texture_replacements(final_work, changes)
            finally:
                WORKFLOW.BUILD = previous_build

            self.assertEqual(result, "BUILD/TEXTURE_REPLACEMENTS")
            output = root / "BUILD" / "TEXTURE_REPLACEMENTS"
            self.assertEqual(
                sorted(path.relative_to(output).as_posix() for path in output.rglob("*.bin")),
                ["resources/0007.bin"],
            )
            self.assertEqual(
                (output / "resources" / "0007.bin").read_bytes(),
                b"changed-resource-seven",
            )
            manifest = json.loads((output / "TEXTURE_REPLACEMENTS_RU.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["resource_file_count"], 1)
            self.assertEqual(manifest["resources"][0]["resource_file"], "resources/0007.bin")
            self.assertEqual(manifest["changed_tim_texture_count"], 1)

    def test_texture_edit_state_ignores_tim_preview_but_detects_raw_data_edits(self):
        import hashlib
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = root / "EPICA_work"
            (workdir / "resources").mkdir(parents=True)
            (workdir / "catalog").mkdir()
            clut_data = bytes(range(32))
            clut = __import__("struct").pack("<IHHHH", 12 + len(clut_data), 0, 0, 16, 1) + clut_data
            raw = bytes([0x21, 0x43, 0x65, 0x87] * 4)
            image = __import__("struct").pack("<IHHHH", 12 + len(raw), 0, 0, 4, 2) + raw
            data = __import__("struct").pack("<II", 0x10, 0x08) + clut + image
            resource_hash = hashlib.sha256(data).hexdigest()
            entry = {"id": 7, "file": "resources/0007.bin", "decoded_sha256": resource_hash}
            (workdir / entry["file"]).write_bytes(data)
            (workdir / "manifest.json").write_text(json.dumps({
                "source_sha256": TX.EXPECTED_SOURCE_SHA256, "entries": [entry]
            }), encoding="utf-8")
            record = TX.tim_records_for_resource(7, data, entry)[0]
            (workdir / "catalog" / "texture_catalog.json").write_text(json.dumps({
                "textures": [record]
            }), encoding="utf-8")
            (workdir / "catalog" / "graphics_catalog.json").write_text(json.dumps({"graphics": []}), encoding="utf-8")
            texture_root = root / "TEXTURES"
            tim_folder = texture_root / "TIM" / record["folder"]
            (tim_folder).mkdir(parents=True)
            (texture_root / "GRAPHICS").mkdir(parents=True)
            tim = TX.apply_tim_runtime_view(7, TX.parse_tim(data, 0))
            preview = tim_folder / "preview.png"
            indices = tim_folder / "indices.png"
            TX.render_tim_preview(data, tim, preview)
            (tim_folder / "image_data.bin").write_bytes(raw)
            (tim_folder / "clut_data.bin").write_bytes(clut_data)
            (tim_folder / "metadata.json").write_text(json.dumps({
                "resource_sha256": resource_hash,
                "offset": 0,
                "image_data_sha256": hashlib.sha256(raw).hexdigest(),
                "clut_data_sha256": hashlib.sha256(clut_data).hexdigest(),
            }), encoding="utf-8")
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            palette = [TX.ps1_color(__import__("struct").unpack_from("<H", clut_data, i * 2)[0]) for i in range(16)]
            pixels = list(edited.getdata())
            pixels[0] = palette[5]
            edited.putdata(pixels)
            edited.save(preview)
            previous_root, previous_textures = WORKFLOW.ROOT, WORKFLOW.TEXTURES
            try:
                WORKFLOW.ROOT = root
                WORKFLOW.TEXTURES = texture_root
                has_tim, has_graphics, tim_ids, graphics_ids, changes = WORKFLOW.texture_edit_state(workdir)
                # A visual preview edit is not an import source.
                self.assertFalse(has_tim)
                self.assertFalse(has_graphics)
                self.assertEqual(tim_ids, [])
                self.assertEqual(graphics_ids, [])
                self.assertEqual(changes, {})

                # Restore the preview, alter indices (ignored) and the raw payload (imported).
                TX.render_tim_preview(data, tim, preview)
                indices.write_bytes(b"not-an-edit-source")
                (tim_folder / "image_data.bin").write_bytes(b"not-an-edit-source")
                result = WORKFLOW.texture_edit_state(workdir)
                self.assertTrue(result[0])
                self.assertFalse(result[1])
                self.assertEqual(result[2], [7])
                self.assertEqual(result[4][7]["changed_tim_textures"][0]["changed_parts"], ["image_data.bin"])
            finally:
                WORKFLOW.ROOT, WORKFLOW.TEXTURES = previous_root, previous_textures

    def test_texture_edit_state_ignores_p2_preview_but_detects_raw_data_edits(self):
        import hashlib
        import struct
        from PIL import Image
        fixture = HERE.parent / "fixtures" / "id176_decoded.bin"
        data = fixture.read_bytes()
        parsed = TX.parse_secondary_image_set(data, 176)
        tile = parsed["p2_tiles_internal"][0]
        original = tile["decoded_data"]
        clut_info = parsed["root_clut"]
        clut = data[clut_info["resource_offset"]:clut_info["resource_offset"] + 0x20]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workdir = root / "EPICA_work"
            (workdir / "resources").mkdir(parents=True)
            (workdir / "catalog").mkdir()
            resource_hash = hashlib.sha256(data).hexdigest()
            entry = {"id": 176, "file": "resources/0176.bin", "decoded_sha256": resource_hash}
            (workdir / entry["file"]).write_bytes(data)
            (workdir / "manifest.json").write_text(json.dumps({
                "source_sha256": TX.EXPECTED_SOURCE_SHA256, "entries": [entry]
            }), encoding="utf-8")
            (workdir / "catalog" / "texture_catalog.json").write_text(json.dumps({"textures": []}), encoding="utf-8")
            graphic = {
                "graphic_id": "ID176_P2_00", "resource_id": 176,
                "resource_sha256": resource_hash, "graphic_type": "p2_tile", "index": 0,
                "resource_offset": tile["resource_offset"], "folder": "ID176_P2_00",
                "decoded_data_sha256": hashlib.sha256(original).hexdigest(),
            }
            (workdir / "catalog" / "graphics_catalog.json").write_text(json.dumps({"graphics": [graphic]}), encoding="utf-8")
            texture_root = root / "TEXTURES"
            (texture_root / "TIM").mkdir(parents=True)
            (texture_root / "GRAPHICS").mkdir(parents=True)
            folder = texture_root / "GRAPHICS" / graphic["folder"]
            folder.mkdir()
            preview, indices = folder / "preview.png", folder / "indices.png"
            TX.render_root_tile_preview(original, clut, preview)
            (folder / "decoded_data.bin").write_bytes(original)
            (folder / "metadata.json").write_text(json.dumps(graphic), encoding="utf-8")
            with Image.open(preview) as im:
                edited = im.convert("RGBA")
            palette = [TX.ps1_color(struct.unpack_from("<H", clut, i * 2)[0]) for i in range(16)]
            pixels = list(edited.getdata())
            old_index = TX.root_tile_indices(original)[0]
            pixels[0] = palette[(old_index + 1) % 16]
            edited.putdata(pixels)
            edited.save(preview)
            previous_root, previous_textures = WORKFLOW.ROOT, WORKFLOW.TEXTURES
            try:
                WORKFLOW.ROOT = root
                WORKFLOW.TEXTURES = texture_root
                result = WORKFLOW.texture_edit_state(workdir)
                # A visual preview edit is ignored by the build importer.
                self.assertFalse(result[0])
                self.assertFalse(result[1])
                self.assertEqual(result[3], [])
                self.assertEqual(result[4], {})

                # Restore preview; indices remain display-only, but decoded_data.bin is importable.
                TX.render_root_tile_preview(original, clut, preview)
                Image.new("L", (24, 24), 15).save(indices)
                (folder / "decoded_data.bin").write_bytes(bytes([0xAA]) * 0x120)
                changed = WORKFLOW.texture_edit_state(workdir)
                self.assertFalse(changed[0])
                self.assertTrue(changed[1])
                self.assertEqual(changed[3], [176])
                self.assertEqual(changed[4][176]["changed_graphics_blocks"][0]["changed_parts"], ["decoded_data.bin"])
            finally:
                WORKFLOW.ROOT, WORKFLOW.TEXTURES = previous_root, previous_textures

    def test_no_changes_create_no_replacement_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            previous_build = WORKFLOW.BUILD
            try:
                WORKFLOW.BUILD = Path(temp) / "BUILD"
                result = WORKFLOW.export_build_texture_replacements(Path(temp), {})
                self.assertIsNone(result)
                self.assertFalse(WORKFLOW.BUILD.exists())
            finally:
                WORKFLOW.BUILD = previous_build


if __name__ == "__main__":
    unittest.main()
