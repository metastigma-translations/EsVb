#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import json, struct, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import resource0_text_ring as patcher

class Resource0TextRing80Tests(unittest.TestCase):
    def make_workdir(self, root: Path, capacity: int = 54):
        workdir=root/"work"; workdir.mkdir()
        resource=workdir/"resources"/"0000.bin"; resource.parent.mkdir()
        size=max((*patcher.RING_CAPACITY_OFFSETS,*patcher.BACKING_CAPACITY_OFFSETS,*patcher.CALL_GUARDS))+0x200
        data=bytearray(size+4)
        ring,backing,_=patcher.KNOWN_STATES[capacity]
        for off in patcher.RING_CAPACITY_OFFSETS: struct.pack_into("<I",data,off,ring)
        for off,word in zip(patcher.BACKING_CAPACITY_OFFSETS,backing): struct.pack_into("<I",data,off,word)
        for off,word in patcher.CALL_GUARDS.items(): struct.pack_into("<I",data,off,word)
        resource.write_bytes(data)
        entries=[{"id":i,"file":"resources/0000.bin" if i==0 else f"resources/{i:04d}.bin"} for i in range(702)]
        (workdir/"manifest.json").write_text(json.dumps({"format":"EPICA.BIN resource directory","entries":entries}),encoding="utf-8")
        return workdir,resource
    def test_stock54_to80(self):
        with tempfile.TemporaryDirectory() as t:
            w,p=self.make_workdir(Path(t),54); before=p.read_bytes()
            r=patcher.patch_workdir(w); after=p.read_bytes()
            self.assertTrue(r["changed"]); self.assertEqual(r["source_capacity"],54)
            self.assertEqual(patcher.verify_workdir(w)["backing_draw_records"],[321,321,161])
            allowed={i for off in (*patcher.RING_CAPACITY_OFFSETS,*patcher.BACKING_CAPACITY_OFFSETS) for i in range(off,off+4)}
            changed={i for i,(a,b) in enumerate(zip(before,after)) if a!=b}
            self.assertTrue(changed); self.assertTrue(changed.issubset(allowed))
    def test_accepted64_to80(self):
        with tempfile.TemporaryDirectory() as t:
            w,_=self.make_workdir(Path(t),64); r=patcher.patch_workdir(w)
            self.assertTrue(r["changed"]); self.assertEqual(r["source_capacity"],64)
            self.assertEqual(patcher.verify_workdir(w)["ring_capacity"],80)
    def test_idempotent(self):
        with tempfile.TemporaryDirectory() as t:
            w,_=self.make_workdir(Path(t),64); self.assertTrue(patcher.patch_workdir(w)["changed"])
            r=patcher.patch_workdir(w); self.assertFalse(r["changed"]); self.assertEqual(r["source_capacity"],80)
    def test_rejects_mixed_ring(self):
        with tempfile.TemporaryDirectory() as t:
            w,p=self.make_workdir(Path(t),64); d=bytearray(p.read_bytes())
            struct.pack_into("<I",d,patcher.RING_CAPACITY_OFFSETS[0],patcher.TARGET_RING_WORD); p.write_bytes(d)
            with self.assertRaises(ValueError): patcher.patch_workdir(w)
    def test_rejects_96(self):
        with tempfile.TemporaryDirectory() as t:
            w,p=self.make_workdir(Path(t),64); d=bytearray(p.read_bytes())
            for off in patcher.RING_CAPACITY_OFFSETS: struct.pack_into("<I",d,off,0x24040060)
            for off,word in zip(patcher.BACKING_CAPACITY_OFFSETS,(0x24020180,0x24020180,0x240200C0)): struct.pack_into("<I",d,off,word)
            p.write_bytes(d)
            with self.assertRaises(ValueError): patcher.patch_workdir(w)
    def test_rejects_wrong_call_guards(self):
        for guard in patcher.CALL_GUARDS:
            with self.subTest(guard=hex(guard)),tempfile.TemporaryDirectory() as t:
                w,p=self.make_workdir(Path(t),64); d=bytearray(p.read_bytes()); struct.pack_into("<I",d,guard,0); p.write_bytes(d)
                with self.assertRaises(ValueError): patcher.patch_workdir(w)
    def test_verify_rejects_64(self):
        with tempfile.TemporaryDirectory() as t:
            w,_=self.make_workdir(Path(t),64)
            with self.assertRaises(ValueError): patcher.verify_workdir(w)
    def test_rejects_unsafe_path(self):
        with tempfile.TemporaryDirectory() as t:
            w,_=self.make_workdir(Path(t),64); m=json.loads((w/"manifest.json").read_text())
            m["entries"][0]["file"]="../outside.bin"; (w/"manifest.json").write_text(json.dumps(m))
            with self.assertRaises(ValueError): patcher.patch_workdir(w)
    def test_rejects_bad_manifest_count(self):
        with tempfile.TemporaryDirectory() as t:
            w,_=self.make_workdir(Path(t),64); m=json.loads((w/"manifest.json").read_text())
            m["entries"].pop(); (w/"manifest.json").write_text(json.dumps(m))
            with self.assertRaises(ValueError): patcher.patch_workdir(w)

if __name__=="__main__": unittest.main()
