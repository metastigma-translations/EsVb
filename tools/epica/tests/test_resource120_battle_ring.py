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
import resource120_battle_ring as patcher


class Resource120BattleRingTests(unittest.TestCase):
    def make_workdir(self, root: Path, first_capacity: int = 70, second_capacity: int = 70):
        workdir = root / "work"
        workdir.mkdir()
        resource = workdir / "resources" / "0001.bin"
        resource.parent.mkdir()
        size = max(
            patcher.FIRST_RING_CAPACITY_OFFSET,
            patcher.FIRST_ALLOCATOR_CALL_OFFSET,
            patcher.SECOND_RING_CAPACITY_OFFSET,
            patcher.SECOND_ALLOCATOR_CALL_OFFSET,
        ) + 0x100
        data = bytearray(size)
        first_word = {70: patcher.ORIGINAL_RING_WORD, 72: patcher.TARGET_RING_WORD}.get(first_capacity, first_capacity)
        second_word = {70: patcher.ORIGINAL_RING_WORD, 72: patcher.TARGET_RING_WORD}.get(second_capacity, second_capacity)
        struct.pack_into("<I", data, patcher.FIRST_RING_CAPACITY_OFFSET, first_word)
        struct.pack_into("<I", data, patcher.FIRST_ALLOCATOR_CALL_OFFSET, patcher.ALLOCATOR_CALL_WORD)
        struct.pack_into("<I", data, patcher.SECOND_RING_CAPACITY_OFFSET, second_word)
        struct.pack_into("<I", data, patcher.SECOND_ALLOCATOR_CALL_OFFSET, patcher.ALLOCATOR_CALL_WORD)
        resource.write_bytes(data)
        entries = [
            {"id": rid, "file": "resources/0001.bin" if rid == 1 else f"resources/{rid:04d}.bin"}
            for rid in range(702)
        ]
        (workdir / "manifest.json").write_text(
            json.dumps({"format": "EPICA.BIN resource directory", "entries": entries}),
            encoding="utf-8",
        )
        return workdir, resource

    def test_patch_70_to_72_changes_one_byte_only(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            before = resource.read_bytes()
            result = patcher.patch_workdir(workdir)
            after = resource.read_bytes()
            changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
            self.assertEqual(changed, [patcher.FIRST_RING_CAPACITY_OFFSET])
            self.assertTrue(result["changed"])
            self.assertEqual(result["first_ring_capacity"], 72)
            self.assertEqual(result["second_ring_capacity"], 70)
            self.assertEqual(result["first_ring_range"], [0, 72])
            self.assertEqual(result["second_ring_range"], [72, 142])
            self.assertEqual(patcher.verify_workdir(workdir)["total_reserved_slots"], 142)

    def test_patch_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            self.assertTrue(patcher.patch_workdir(workdir)["changed"])
            second = patcher.patch_workdir(workdir)
            self.assertFalse(second["changed"])
            self.assertEqual(second["first_ring_capacity"], 72)

    def test_verify_rejects_unpatched_70_ring(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            with self.assertRaises(ValueError):
                patcher.verify_workdir(workdir)

    def test_rejects_second_ring_change(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp), second_capacity=72)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_unknown_first_ring_value(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp), first_capacity=71)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_wrong_first_allocator_call(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, patcher.FIRST_ALLOCATOR_CALL_OFFSET, 0)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_wrong_second_allocator_call(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, patcher.SECOND_ALLOCATOR_CALL_OFFSET, 0)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patcher.patch_workdir(workdir)

    def test_rejects_unsafe_manifest_path(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
            manifest["entries"][1]["file"] = "../outside.bin"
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


if __name__ == "__main__":
    unittest.main()
