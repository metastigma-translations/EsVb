#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import resource0_text_ring as patcher


class Resource0TextRingTests(unittest.TestCase):
    def make_workdir(self, root: Path, ring_capacity: int = 54) -> tuple[Path, Path]:
        workdir = root / "work"
        workdir.mkdir()
        resource = workdir / "resources" / "0000.bin"
        resource.parent.mkdir()
        offsets = (
            *patcher.RING_CAPACITY_OFFSETS,
            *patcher.BACKING_CAPACITY_OFFSETS,
            *patcher.GLYPH_STAGING_WORD_OFFSETS,
            *patcher.CALL_GUARDS,
            *patcher.LOOP_GUARDS,
        )
        data = bytearray(max(offsets) + 0x104)
        layouts = {
            54: (patcher.OLD_RING_WORD, patcher.OLD_BACKING_WORDS),
            64: (patcher.RING_64_WORD, patcher.BACKING_64_WORDS),
            96: (patcher.NEW_RING_WORD, patcher.NEW_BACKING_WORDS),
            128: (patcher.RING_128_WORD, patcher.BACKING_128_WORDS),
        }
        if ring_capacity not in layouts:
            raise ValueError(f"Unknown test ring capacity: {ring_capacity}")
        ring_word, backing_words = layouts[ring_capacity]
        for offset in patcher.RING_CAPACITY_OFFSETS:
            struct.pack_into("<I", data, offset, ring_word)
        for offset, word in zip(patcher.BACKING_CAPACITY_OFFSETS, backing_words):
            struct.pack_into("<I", data, offset, word)
        for offset, word in zip(patcher.GLYPH_STAGING_WORD_OFFSETS, patcher.OLD_GLYPH_STAGING_WORDS):
            struct.pack_into("<I", data, offset, word)
        for guards in (patcher.CALL_GUARDS, patcher.LOOP_GUARDS):
            for offset, word in guards.items():
                struct.pack_into("<I", data, offset, word)
        resource.write_bytes(data)
        entries = [
            {"id": rid, "file": "resources/0000.bin" if rid == 0 else f"resources/{rid:04d}.bin"}
            for rid in range(702)
        ]
        (workdir / "manifest.json").write_text(
            json.dumps({"format": "EPICA.BIN resource directory", "entries": entries}),
            encoding="utf-8",
        )
        return workdir, resource

    def test_patch_updates_all_rings_and_three_backing_pools(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            before = resource.read_bytes()
            result = patcher.patch_workdir(workdir)
            after = resource.read_bytes()
            changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
            allowed_words = (
                *patcher.RING_CAPACITY_OFFSETS,
                *patcher.BACKING_CAPACITY_OFFSETS,
                *patcher.GLYPH_STAGING_WORD_OFFSETS,
            )
            expected = sorted(
                offset + byte_index
                for offset in allowed_words
                for byte_index in range(4)
                if before[offset + byte_index] != after[offset + byte_index]
            )
            self.assertEqual(changed, expected)
            self.assertEqual(len(changed), 28)
            self.assertTrue(result["changed"])
            state = patcher.verify_workdir(workdir)
            self.assertEqual(state["ring_capacity"], 96)
            self.assertEqual(state["ring_instances_per_constructor"], [4, 4, 2])
            self.assertEqual(state["backing_draw_records"], [385, 385, 193])
            self.assertEqual(state["glyph_staging_capacity_by_path"], (48, 48, 48))
            self.assertEqual(state["glyph_staging_bytes_by_path"], [4032, 4032, 4032])
            for offset, word in zip(patcher.GLYPH_STAGING_WORD_OFFSETS, patcher.NEW_GLYPH_STAGING_WORDS):
                self.assertEqual(struct.unpack_from("<I", after, offset)[0], word)
            for offset in patcher.RING_CAPACITY_OFFSETS:
                self.assertEqual(struct.unpack_from("<I", after, offset)[0], patcher.NEW_RING_WORD)
            for offset, word in zip(patcher.BACKING_CAPACITY_OFFSETS, patcher.NEW_BACKING_WORDS):
                self.assertEqual(struct.unpack_from("<I", after, offset)[0], word)

    def test_rejects_mixed_glyph_staging_instructions(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, patcher.GLYPH_STAGING_WORD_OFFSETS[0], patcher.NEW_GLYPH_STAGING_WORDS[0])
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_patch_reduces_previous_128_layout_to_96(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp), ring_capacity=128)
            before = resource.read_bytes()
            result = patcher.patch_workdir(workdir)
            self.assertTrue(result["changed"])
            after = resource.read_bytes()
            self.assertEqual(sum(a != b for a, b in zip(before, after)), 29)
            state = patcher.verify_workdir(workdir)
            self.assertEqual(state["ring_capacity"], 96)
            self.assertEqual(state["backing_draw_records"], [385, 385, 193])

    def test_patch_updates_previous_64_layout_to_96(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp), ring_capacity=64)
            before = resource.read_bytes()
            result = patcher.patch_workdir(workdir)
            self.assertTrue(result["changed"])
            after = resource.read_bytes()
            self.assertEqual(sum(a != b for a, b in zip(before, after)), 26)
            state = patcher.verify_workdir(workdir)
            self.assertEqual(state["ring_capacity"], 96)
            self.assertEqual(state["backing_draw_records"], [385, 385, 193])

    def test_patch_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            self.assertTrue(patcher.patch_workdir(workdir)["changed"])
            self.assertFalse(patcher.patch_workdir(workdir)["changed"])

    def test_rejects_wrong_parent_and_child_allocator_calls(self):
        for guard in patcher.CALL_GUARDS:
            with self.subTest(guard=hex(guard)), tempfile.TemporaryDirectory() as temp:
                workdir, resource = self.make_workdir(Path(temp))
                data = bytearray(resource.read_bytes())
                struct.pack_into("<I", data, guard, 0)
                resource.write_bytes(data)
                with self.assertRaises(ValueError):
                    patcher.patch_workdir(workdir)

    def test_rejects_wrong_loop_branches(self):
        for guard in patcher.LOOP_GUARDS:
            with self.subTest(guard=hex(guard)), tempfile.TemporaryDirectory() as temp:
                workdir, resource = self.make_workdir(Path(temp))
                data = bytearray(resource.read_bytes())
                struct.pack_into("<I", data, guard, 0)
                resource.write_bytes(data)
                with self.assertRaises(ValueError):
                    patcher.patch_workdir(workdir)

    def test_rejects_partial_ring_state(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, patcher.RING_CAPACITY_OFFSETS[0], patcher.NEW_RING_WORD)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_partial_backing_state(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, patcher.BACKING_CAPACITY_OFFSETS[0], patcher.NEW_BACKING_WORDS[0])
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_new_rings_with_old_backing_pools(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            for offset in patcher.RING_CAPACITY_OFFSETS:
                struct.pack_into("<I", data, offset, patcher.NEW_RING_WORD)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.verify_workdir(workdir)

    def test_rejects_unknown_backing_words_at_all_three_sites(self):
        for offset in patcher.BACKING_CAPACITY_OFFSETS:
            with self.subTest(offset=hex(offset)), tempfile.TemporaryDirectory() as temp:
                workdir, resource = self.make_workdir(Path(temp))
                data = bytearray(resource.read_bytes())
                struct.pack_into("<I", data, offset, 0xDEADBEEF)
                resource.write_bytes(data)
                with self.assertRaises(ValueError):
                    patcher.patch_workdir(workdir)

    def test_rejects_wrong_ring_instruction(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, patcher.RING_CAPACITY_OFFSETS[-1], 0xDEADBEEF)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_verify_rejects_unpatched_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            with self.assertRaises(ValueError):
                patcher.verify_workdir(workdir)

    def test_rejects_short_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            resource.write_bytes(b"short")
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_unsafe_resource_path(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
            manifest["entries"][0]["file"] = "../outside.bin"
            (workdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_bad_manifest_count(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
            manifest["entries"].pop()
            (workdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_missing_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir = Path(temp) / "work"
            workdir.mkdir()
            with self.assertRaises(FileNotFoundError):
                patcher.patch_workdir(workdir)


if __name__ == "__main__":
    unittest.main()
