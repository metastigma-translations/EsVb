from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("workflow_two_bat_tested", ROOT / "workflow_two_bat.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load workflow_two_bat.py")
WORKFLOW = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WORKFLOW
SPEC.loader.exec_module(WORKFLOW)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class TextureEditTrackingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.work = self.root / "EPICA_work"
        (self.work / "resources").mkdir(parents=True)
        self.textures = self.root / "TEXTURES"
        self.tim_dir = self.textures / "TIM" / "ID001"
        self.graphics_dir = self.textures / "GRAPHICS" / "ROOT_TILE_0001"
        self.tim_dir.mkdir(parents=True)
        self.graphics_dir.mkdir(parents=True)

        self.tim_original = b"original TIM image block"
        self.graphics_original = b"original root tile block"
        (self.work / "resources/0001.bin").write_bytes(b"resource one")
        (self.work / "resources/0002.bin").write_bytes(b"resource two")
        (self.work / "manifest.json").write_text(json.dumps({
            "entries": [
                {"id": 1, "file": "resources/0001.bin"},
                {"id": 2, "file": "resources/0002.bin"},
            ]
        }), encoding="utf-8")

        tim = {
            "resource_id": 1, "folder": "ID001", "texture_id": "ID001_OFF00000000",
            "resource_sha256": "resource-one", "offset": 0, "tim_header_bpp": 8,
            "bpp": 4, "pixel_width": 256, "height": 200, "clut": None,
        }
        (self.work / "catalog").mkdir()
        (self.work / "catalog/texture_catalog.json").write_text(
            json.dumps({"textures": [tim]}), encoding="utf-8"
        )
        (self.tim_dir / "image_data.bin").write_bytes(self.tim_original)
        (self.tim_dir / "metadata.json").write_text(json.dumps({
            "resource_sha256": "resource-one",
            "offset": 0,
            "image_data_sha256": digest(self.tim_original),
        }), encoding="utf-8")

        graphic = {
            "graphic_id": "ROOT_TILE_0001", "resource_id": 2, "index": 0,
            "resource_sha256": "resource-two", "graphic_type": "root_tile",
            "resource_offset": 0x100, "data_size": len(self.graphics_original),
            "folder": "ROOT_TILE_0001",
        }
        (self.work / "catalog/graphics_catalog.json").write_text(
            json.dumps({"graphics": [graphic]}), encoding="utf-8"
        )
        (self.graphics_dir / "image_data.bin").write_bytes(self.graphics_original)
        (self.graphics_dir / "metadata.json").write_text(json.dumps({
            "graphic_id": "ROOT_TILE_0001", "resource_id": 2, "index": 0,
            "resource_sha256": "resource-two", "graphic_type": "root_tile",
            "resource_offset": 0x100, "data_sha256": digest(self.graphics_original),
        }), encoding="utf-8")
        # Display-only previews and legacy index sidecars must not be used as import sources.
        (self.tim_dir / "preview.png").write_bytes(b"display preview")
        (self.tim_dir / "indices.png").write_bytes(b"legacy indices must be ignored")
        (self.graphics_dir / "preview.png").write_bytes(b"display preview")
        (self.graphics_dir / "indices.png").write_bytes(b"legacy indices must be ignored")

        WORKFLOW.ROOT = self.root
        WORKFLOW.TEXTURES = self.textures
        WORKFLOW.BUILD = self.root / "BUILD"
        WORKFLOW.BUILD.mkdir()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_preview_and_indices_sidecars_do_not_count_as_edits(self) -> None:
        has_tim, has_graphics, tim_ids, graphics_ids, changes = WORKFLOW.texture_edit_state(self.work)
        self.assertFalse(has_tim)
        self.assertFalse(has_graphics)
        self.assertEqual(tim_ids, [])
        self.assertEqual(graphics_ids, [])
        self.assertEqual(changes, {})

    def test_only_edited_raw_blocks_are_reported(self) -> None:
        (self.tim_dir / "image_data.bin").write_bytes(b"edited TIM image block")
        (self.graphics_dir / "image_data.bin").write_bytes(b"edited root tile block")
        has_tim, has_graphics, tim_ids, graphics_ids, changes = WORKFLOW.texture_edit_state(self.work)
        self.assertTrue(has_tim)
        self.assertTrue(has_graphics)
        self.assertEqual(tim_ids, [1])
        self.assertEqual(graphics_ids, [2])
        self.assertEqual(changes[1]["changed_tim_textures"][0]["changed_parts"], ["image_data.bin"])
        self.assertEqual(changes[2]["changed_graphics_blocks"][0]["changed_parts"], ["image_data.bin"])

    def test_build_replacements_keep_original_resource_paths_and_only_changed_ids(self) -> None:
        final = self.root / "FINAL_WORK"
        (final / "resources").mkdir(parents=True)
        (final / "resources/0001.bin").write_bytes(b"rebuilt edited resource")
        changes = {
            1: {
                "resource_id": 1,
                "resource_file": "resources/0001.bin",
                "changed_tim_textures": [{"texture_id": "ID001"}],
                "changed_graphics_blocks": [],
            }
        }
        result = WORKFLOW.export_build_texture_replacements(final, changes)
        self.assertEqual(result, "BUILD/TEXTURE_REPLACEMENTS")
        copied = WORKFLOW.BUILD / "TEXTURE_REPLACEMENTS/resources/0001.bin"
        self.assertEqual(copied.read_bytes(), b"rebuilt edited resource")
        manifest = json.loads((WORKFLOW.BUILD / "TEXTURE_REPLACEMENTS/TEXTURE_REPLACEMENTS_RU.json").read_text())
        self.assertEqual(manifest["resource_file_count"], 1)
        self.assertEqual(manifest["resources"][0]["resource_id"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
