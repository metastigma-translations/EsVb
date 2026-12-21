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
    def make_workdir(self, root: Path, source_capacity: int = 54) -> tuple[Path, Path]:
        workdir = root / "work"
        workdir.mkdir()
        resource = workdir / "resources" / "0000.bin"
        resource.parent.mkdir()
        offsets = (
            *patcher.RING_CAPACITY_OFFSETS,
            *patcher.BACKING_CAPACITY_OFFSETS,
            *patcher.CALL_GUARDS,
        )
        size = max(offset + 4 for offset in offsets)
        data = bytearray(size + 0x100)
        source_layouts = {
            54: (patcher.RETAIL_RING_WORD, patcher.RETAIL_BACKING_WORDS),
            64: (patcher.POOL64_RING_WORD, patcher.POOL64_BACKING_WORDS),
        }
        if source_capacity not in source_layouts:
            raise ValueError(f"Unsupported test source capacity: {source_capacity}")
        source_ring, source_backing = source_layouts[source_capacity]
        for offset in patcher.RING_CAPACITY_OFFSETS:
            struct.pack_into("<I", data, offset, source_ring)
        for offset, word in zip(patcher.BACKING_CAPACITY_OFFSETS, source_backing):
            struct.pack_into("<I", data, offset, word)
        for offset, word in patcher.CALL_GUARDS.items():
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
            word_offsets = (*patcher.RING_CAPACITY_OFFSETS, *patcher.BACKING_CAPACITY_OFFSETS)
            expected = sorted(
                offset + byte_index
                for offset in word_offsets
                for byte_index in range(4)
                if before[offset + byte_index] != after[offset + byte_index]
            )
            self.assertEqual(changed, expected)
            self.assertTrue(result["changed"])
            state = patcher.verify_workdir(workdir)
            self.assertEqual(state["ring_capacity"], 72)
            self.assertEqual(state["ring_instances_per_constructor"], [4, 4, 2])
            self.assertEqual(state["backing_draw_records"], [289, 289, 145])
            for offset in patcher.RING_CAPACITY_OFFSETS:
                self.assertEqual(struct.unpack_from("<I", after, offset)[0], patcher.NEW_RING_WORD)
            for offset, word in zip(patcher.BACKING_CAPACITY_OFFSETS, patcher.NEW_BACKING_WORDS):
                self.assertEqual(struct.unpack_from("<I", after, offset)[0], word)

    def test_patch_transitions_accepted_64_to_72(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp), source_capacity=64)
            before = resource.read_bytes()
            result = patcher.patch_workdir(workdir)
            self.assertTrue(result["changed"])
            self.assertEqual(patcher.verify_workdir(workdir)["ring_capacity"], 72)
            state = patcher.verify_workdir(workdir)
            self.assertEqual(state["backing_draw_records"], [289, 289, 145])
            after = resource.read_bytes()
            self.assertNotEqual(before, after)
            changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
            expected = sorted(
                offset + byte_index
                for offset in (*patcher.RING_CAPACITY_OFFSETS, *patcher.BACKING_CAPACITY_OFFSETS)
                for byte_index in range(4)
                if before[offset + byte_index] != after[offset + byte_index]
            )
            self.assertEqual(changed, expected)

    def test_patch_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            self.assertTrue(patcher.patch_workdir(workdir)["changed"])
            self.assertFalse(patcher.patch_workdir(workdir)["changed"])

    def test_rejects_wrong_child_allocator_calls(self):
        for guard in (0x14AC8, 0x14B78, 0x1A4D0, 0x1A580, 0x20BC8):
            with self.subTest(guard=hex(guard)), tempfile.TemporaryDirectory() as temp:
                workdir, resource = self.make_workdir(Path(temp))
                data = bytearray(resource.read_bytes())
                struct.pack_into("<I", data, guard, 0)
                resource.write_bytes(data)
                with self.assertRaises(ValueError):
                    patcher.patch_workdir(workdir)

    def test_rejects_wrong_parent_initializer_calls(self):
        for guard in (0x14A20, 0x1A428, 0x20B5C):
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

    def test_verify_rejects_unpatched_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            with self.assertRaises(ValueError):
                patcher.verify_workdir(workdir)

    def test_rejects_wrong_ring_instruction(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, patcher.RING_CAPACITY_OFFSETS[-1], 0xDEADBEEF)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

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
