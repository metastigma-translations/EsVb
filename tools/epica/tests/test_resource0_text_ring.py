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

from resource0_text_ring import (
    BACKING_COUNT_OFFSET,
    CALL_GUARDS,
    NEW_BACKING_WORD,
    NEW_RING_WORD,
    OLD_BACKING_WORD,
    OLD_RING_WORD,
    RING_CAPACITY_OFFSETS,
    patch_workdir,
    verify_workdir,
)


class Resource0TextRingTests(unittest.TestCase):
    def make_workdir(self, root: Path) -> tuple[Path, Path]:
        workdir = root / "work"
        workdir.mkdir()
        resource = workdir / "resources" / "0000.bin"
        resource.parent.mkdir()
        size = max((*[x + 4 for x in RING_CAPACITY_OFFSETS], BACKING_COUNT_OFFSET + 4,
                    *[x + 4 for x in CALL_GUARDS]))
        data = bytearray(size + 0x100)
        for offset in RING_CAPACITY_OFFSETS:
            struct.pack_into("<I", data, offset, OLD_RING_WORD)
        struct.pack_into("<I", data, BACKING_COUNT_OFFSET, OLD_BACKING_WORD)
        for offset, value in CALL_GUARDS.items():
            struct.pack_into("<I", data, offset, value)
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

    def test_patch_changes_only_the_seven_expected_instruction_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            before = resource.read_bytes()
            result = patch_workdir(workdir)
            after = resource.read_bytes()
            changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
            self.assertEqual(changed, sorted((*RING_CAPACITY_OFFSETS, BACKING_COUNT_OFFSET)))
            for offset in RING_CAPACITY_OFFSETS:
                self.assertEqual(struct.unpack_from("<I", after, offset)[0], NEW_RING_WORD)
            self.assertEqual(struct.unpack_from("<I", after, BACKING_COUNT_OFFSET)[0], NEW_BACKING_WORD)
            self.assertTrue(result["changed"])
            self.assertEqual(verify_workdir(workdir)["ring_capacity"], 64)
            self.assertEqual(verify_workdir(workdir)["backing_draw_records"], 128)

    def test_patch_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            self.assertTrue(patch_workdir(workdir)["changed"])
            self.assertFalse(patch_workdir(workdir)["changed"])

    def test_rejects_mixed_ring_capacities(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, RING_CAPACITY_OFFSETS[2], NEW_RING_WORD)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_new_rings_with_old_backing_pool(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            for offset in RING_CAPACITY_OFFSETS:
                struct.pack_into("<I", data, offset, NEW_RING_WORD)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_wrong_allocator_call_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            guard = next(iter(CALL_GUARDS))
            struct.pack_into("<I", data, guard, 0)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_wrong_parent_initializer_call(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, 0x20B5C, 0)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_verify_rejects_unpatched_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            with self.assertRaises(ValueError):
                verify_workdir(workdir)

    def test_rejects_wrong_ring_instruction(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, RING_CAPACITY_OFFSETS[-1], 0xDEADBEEF)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_short_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            resource.write_bytes(b"short")
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_bad_manifest_count(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
            manifest["entries"].pop()
            (workdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_unsafe_resource_path(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
            manifest["entries"][0]["file"] = "../outside.bin"
            (workdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                patch_workdir(workdir)


if __name__ == "__main__":
    unittest.main()
