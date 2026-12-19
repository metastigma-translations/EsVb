import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT=Path(__file__).resolve().parents[1]/"analyze_epica_overlay_loads.py"
SPEC=importlib.util.spec_from_file_location("analyze_epica_overlay_loads",SCRIPT)
MODULE=importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name]=MODULE
SPEC.loader.exec_module(MODULE)

def put(data,va,value): struct.pack_into("<I",data,MODULE.off(va),value)
def jal(target): return 0x0C000000|((target>>2)&0x03FFFFFF)

def fake(root):
    exe=bytearray(MODULE.HEADER+MODULE.SIZE); exe[:8]=b"PS-X EXE"
    for at,value in ((0x10,MODULE.ENTRY),(0x18,MODULE.BASE),(0x1C,MODULE.SIZE)):
        struct.pack_into("<I",exe,at,value)
    struct.pack_into("<5I",exe,MODULE.off(MODULE.END_TABLE),*MODULE.OVERLAY_ENDS)
    struct.pack_into("<4H",exe,MODULE.off(MODULE.INDEX_TABLE),0,1,2,3)
    sig={0x80014748:0x27BDFFE0,0x8001474C:0x3C028001,0x80014754:0x244800B8,
         0x80014778:0x00042040,0x8001477C:0x03A41021,0x80014780:0x84440010,0x80014784:0x0C0051E7,0x800275BC:0x0000B021}
    for va,v in sig.items(): put(exe,va,v)
    for pc,(rid,src,ins) in MODULE.CALLS.items():
        put(exe,pc,jal(MODULE.WRAPPER))
        if src is not None: put(exe,src,ins)
    for rid,load,call,entry in MODULE.ROOTS: put(exe,call,jal(entry))
    rid,call,entry=MODULE.CANDIDATE; put(exe,call,jal(entry))
    exe_path=root/"SLPS_014.65"; exe_path.write_bytes(exe)
    folder=root/"overlays"; folder.mkdir()
    images={rid:bytearray(x[0]) for rid,x in MODULE.OVERLAYS.items()}
    for rid,_,_,entry in MODULE.ROOTS:
        pos=entry-MODULE.OV_BASE; struct.pack_into("<I",images[rid],pos-8,0x03E00008)
    candidate_rid,_,candidate_entry=MODULE.CANDIDATE
    candidate_pos=candidate_entry-MODULE.OV_BASE
    struct.pack_into("<I",images[candidate_rid],candidate_pos-8,0x03E00008)
    for rid,b in images.items(): (folder/f"epica_resource_{rid:03d}.bin").write_bytes(b)
    return exe_path,folder

class OverlayTests(unittest.TestCase):
    def test_all_21_calls_have_proven_resource_ids(self):
        with tempfile.TemporaryDirectory() as d:
            exe,folder=fake(Path(d)); calls=MODULE.verify_loader(exe.read_bytes())
            self.assertEqual(len(calls),21)
            site=next(x for x in calls if x["call_pc"]==0x800275F4)
            self.assertEqual(site["resource_id"],0)
            self.assertEqual(site["a0_source_pc"],0x800275C8)
    def test_roots_remain_image_specific(self):
        with tempfile.TemporaryDirectory() as d:
            exe,folder=fake(Path(d)); images=MODULE.read_images(folder,False)
            roots=MODULE.verify_roots(exe.read_bytes(),images)
            self.assertEqual(len(roots),17)
            counts={rid:sum(x["resource_id"]==rid for x in roots) for rid in range(4)}
            self.assertEqual(counts,{0:6,1:2,2:2,3:7})
            self.assertEqual(sum(x["status"]=="candidate" for x in roots),1)
            self.assertTrue(any(0x800275F4 in x["load_call_pcs"] for x in roots if x["resource_id"]==0))
    def test_wrong_index_map_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            exe,_=fake(Path(d)); b=bytearray(exe.read_bytes())
            struct.pack_into("<H",b,MODULE.off(MODULE.INDEX_TABLE),1)
            with self.assertRaisesRegex(ValueError,"resource-index map"): MODULE.verify_loader(bytes(b))
    def test_missing_function_boundary_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            exe,folder=fake(Path(d)); p=folder/"epica_resource_003.bin"
            b=bytearray(p.read_bytes()); struct.pack_into("<I",b,0x80074B18-MODULE.OV_BASE-8,0); p.write_bytes(b)
            with self.assertRaisesRegex(ValueError,"JR RA boundary"): MODULE.verify_roots(exe.read_bytes(),MODULE.read_images(folder,False))
    def test_analysis_exe_preserves_raw_payload(self):
        with tempfile.TemporaryDirectory() as d:
            _,folder=fake(Path(d)); payload=(folder/"epica_resource_003.bin").read_bytes()
            wrapped=MODULE.make_analysis_exe(3,payload,0x800700B0)
            self.assertEqual(wrapped[MODULE.HEADER:],payload)
            self.assertEqual(struct.unpack_from("<I",wrapped,0x18)[0],MODULE.OV_BASE)
    def test_emits_four_image_specific_seed_sets(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); exe,folder=fake(root); out=root/"out"
            manifest=MODULE.analyze(exe,folder,out,False)
            self.assertEqual(manifest["loader_call_count"],21)
            self.assertEqual(sum(x["seed_count"] for x in manifest["overlays"]),17)
            for rid in range(4):
                self.assertTrue((out/f"epica_resource_{rid:03d}.seeds.txt").is_file())
                self.assertTrue((out/f"epica_resource_{rid:03d}.psx-exe").is_file())
            self.assertTrue((out/"loader_manifest.json").is_file())

if __name__=="__main__": unittest.main()
