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

from event120_first_ring import (
    ALLOCATOR_CALL_WORD,
    FIRST_ALLOCATOR_CALL_OFFSET,
    FIRST_CAPACITY_OFFSET,
    NEW_CAPACITY_WORD,
    OLD_CAPACITY_WORD,
    SECOND_ALLOCATOR_CALL_OFFSET,
    SECOND_CAPACITY_OFFSET,
    patch_workdir,
    verify_workdir,
)


class Event120FirstRingTests(unittest.TestCase):
    def make_workdir(self, root: Path) -> tuple[Path, Path]:
        workdir = root / "work"
        workdir.mkdir()
        resource = workdir / "res" / "0001.bin"
        resource.parent.mkdir()
        data = bytearray(0x2C648)
        struct.pack_into("<I", data, FIRST_CAPACITY_OFFSET, OLD_CAPACITY_WORD)
        struct.pack_into("<I", data, FIRST_ALLOCATOR_CALL_OFFSET, ALLOCATOR_CALL_WORD)
        struct.pack_into("<I", data, SECOND_CAPACITY_OFFSET, OLD_CAPACITY_WORD)
        struct.pack_into("<I", data, SECOND_ALLOCATOR_CALL_OFFSET, ALLOCATOR_CALL_WORD)
        resource.write_bytes(data)
        entries = [
            {"id": rid, "file": "res/0001.bin" if rid == 1 else f"res/{rid:04d}.bin"}
            for rid in range(702)
        ]
        (workdir / "manifest.json").write_text(
            json.dumps({"format": "EPICA.BIN resource directory", "entries": entries}),
            encoding="utf-8",
        )
        return workdir, resource

    def test_patch_changes_only_the_first_capacity_instruction(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            before = resource.read_bytes()
            result = patch_workdir(workdir)
            after = resource.read_bytes()
            changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
            self.assertEqual(changed, [FIRST_CAPACITY_OFFSET])
            self.assertEqual(struct.unpack_from("<I", after, FIRST_CAPACITY_OFFSET)[0], NEW_CAPACITY_WORD)
            self.assertEqual(struct.unpack_from("<I", after, SECOND_CAPACITY_OFFSET)[0], OLD_CAPACITY_WORD)
            self.assertTrue(result["changed"])
            self.assertEqual(verify_workdir(workdir)["first_capacity"], 160)

    def test_patch_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            self.assertTrue(patch_workdir(workdir)["changed"])
            self.assertFalse(patch_workdir(workdir)["changed"])

    def test_rejects_wrong_first_allocator_call(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, FIRST_ALLOCATOR_CALL_OFFSET, 0)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_wrong_second_allocator_call(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, SECOND_ALLOCATOR_CALL_OFFSET, 0)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_changed_second_capacity(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, SECOND_CAPACITY_OFFSET, NEW_CAPACITY_WORD)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_unknown_first_capacity(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            data = bytearray(resource.read_bytes())
            struct.pack_into("<I", data, FIRST_CAPACITY_OFFSET, 0xDEADBEEF)
            resource.write_bytes(data)
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_verify_rejects_unpatched_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, _ = self.make_workdir(Path(temp))
            with self.assertRaises(ValueError):
                verify_workdir(workdir)

    def test_rejects_short_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            resource.write_bytes(b"short")
            with self.assertRaises(ValueError):
                patch_workdir(workdir)

    def test_rejects_unsafe_manifest_path(self):
        with tempfile.TemporaryDirectory() as temp:
            workdir, resource = self.make_workdir(Path(temp))
            manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
            manifest["entries"][1]["file"] = "../outside.bin"
            (workdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                patch_workdir(workdir)


if __name__ == "__main__":
    unittest.main()
