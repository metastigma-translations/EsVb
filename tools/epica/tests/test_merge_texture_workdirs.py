from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
EPICA_DIR = HERE.parents[1]
SCRIPT = EPICA_DIR / "merge_texture_workdirs.py"
spec = importlib.util.spec_from_file_location("merge_texture_workdirs", SCRIPT)
merge = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = merge
spec.loader.exec_module(merge)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class MergeTextureWorkdirsTests(unittest.TestCase):
    def make_workdir(self, root: Path, source_sha: str) -> None:
        resources = root / "resources"
        resources.mkdir(parents=True)
        entries = []
        for rid in range(merge.RESOURCE_COUNT):
            name = f"resources/{rid:04d}.bin"
            data = bytes((rid & 0xFF, (rid + 1) & 0xFF, (rid + 2) & 0xFF, (rid + 3) & 0xFF))
            (root / name).write_bytes(data)
            entries.append({"id": rid, "file": name})
        (root / "container_prefix.bin").write_bytes(b"synthetic prefix")
        manifest = {
            "format": "EPICA.BIN resource directory",
            "source_sha256": source_sha,
            "directory_size": 0x1800,
            "directory_slots": 768,
            "entries": entries,
        }
        (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_disjoint_and_same_resource_edits_merge_without_losing_either_branch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = b"synthetic original EPICA"
            base = root / "EPICA_work"
            tim = root / "EPICA_work_TEXTURES"
            graphics = root / "EPICA_work_GRAPHICS"
            output = root / "EPICA_work_TEXTURES_GRAPHICS"
            base.mkdir()
            self.make_workdir(base, sha(source))
            shutil.copytree(base, tim)
            shutil.copytree(base, graphics)

            tim0 = bytearray((tim / "resources/0000.bin").read_bytes())
            tim0[0] = 0xA1
            (tim / "resources/0000.bin").write_bytes(tim0)
            graphics0 = bytearray((graphics / "resources/0000.bin").read_bytes())
            graphics0[1] = 0xB2
            (graphics / "resources/0000.bin").write_bytes(graphics0)
            (tim / "resources/0002.bin").write_bytes(b"TIM2")
            (graphics / "resources/0001.bin").write_bytes(b"GFX1")

            base_container = root / "EPICA.BIN"
            base_container.write_bytes(source)
            report = merge.merge_workdirs(base, tim, graphics, output, base_container)

            self.assertEqual((output / "resources/0000.bin").read_bytes(), bytes((0xA1, 0xB2, 2, 3)))
            self.assertEqual((output / "resources/0001.bin").read_bytes(), b"GFX1")
            self.assertEqual((output / "resources/0002.bin").read_bytes(), b"TIM2")
            self.assertEqual(report["merged_resource_ids"], [0, 1, 2])
            self.assertEqual(report["byte_level_three_way_merge_resource_ids"], [0])
            self.assertEqual((base / "resources/0000.bin").read_bytes(), bytes((0, 1, 2, 3)))

    def test_unchanged_texture_branches_are_valid_for_text_only_build(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = b"synthetic original EPICA"
            base = root / "EPICA_work"
            tim = root / "EPICA_work_TEXTURES"
            graphics = root / "EPICA_work_GRAPHICS"
            output = root / "EPICA_work_TEXTURES_GRAPHICS"
            base.mkdir()
            self.make_workdir(base, sha(source))
            shutil.copytree(base, tim)
            shutil.copytree(base, graphics)
            base_container = root / "EPICA.BIN"
            base_container.write_bytes(source)

            report = merge.merge_workdirs(base, tim, graphics, output, base_container)

            self.assertEqual(report["merged_resource_ids"], [])
            self.assertEqual(report["tim_changed_resource_ids"], [])
            self.assertEqual(report["graphics_changed_resource_ids"], [])
            self.assertEqual((output / "resources/0000.bin").read_bytes(), (base / "resources/0000.bin").read_bytes())

    def test_conflicting_byte_edits_are_rejected_before_output_creation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = b"synthetic original EPICA"
            base = root / "EPICA_work"
            tim = root / "EPICA_work_TEXTURES"
            graphics = root / "EPICA_work_GRAPHICS"
            output = root / "EPICA_work_TEXTURES_GRAPHICS"
            base.mkdir()
            self.make_workdir(base, sha(source))
            shutil.copytree(base, tim)
            shutil.copytree(base, graphics)
            (tim / "resources/0005.bin").write_bytes(b"TIM!")
            (graphics / "resources/0005.bin").write_bytes(b"GFX!")

            base_container = root / "EPICA.BIN"
            base_container.write_bytes(source)
            with self.assertRaisesRegex(ValueError, "conflict at resource byte"):
                merge.merge_workdirs(base, tim, graphics, output, base_container)
            self.assertFalse(output.exists())

    def test_texture_edit_overlapping_a_text_dump_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = b"synthetic original EPICA"
            base = root / "EPICA_work"
            tim = root / "EPICA_work_TEXTURES"
            output = root / "EPICA_work_TEXTURES_GRAPHICS"
            dumps = root / "dumps_A"
            base.mkdir()
            self.make_workdir(base, sha(source))
            shutil.copytree(base, tim)
            changed = bytearray((tim / "resources/0357.bin").read_bytes())
            changed[0] ^= 0xFF
            (tim / "resources/0357.bin").write_bytes(changed)
            dumps.mkdir()
            (dumps / "0357.json").write_text("{}", encoding="utf-8")
            base_container = root / "EPICA.BIN"
            base_container.write_bytes(source)

            with self.assertRaisesRegex(ValueError, "overlap text-inserter"):
                merge.merge_workdirs(base, tim, None, output, base_container, [dumps])
            self.assertFalse(output.exists())

    def test_variable_length_collision_is_rejected(self):
        base = b"abcd"
        tim = b"abcde"
        graphics = b"abXcd"
        with self.assertRaisesRegex(ValueError, "size differs"):
            merge.merge_equal_length(base, tim, graphics, 176)

    def test_same_change_from_both_branches_is_accepted(self):
        merged, changed = merge.merge_equal_length(b"abcd", b"aXcd", b"aXcd", 176)
        self.assertEqual(merged, b"aXcd")
        self.assertEqual(changed, 1)


if __name__ == "__main__":
    unittest.main()
