#!/usr/bin/env python3
"""Verify the PS-X EXE's EPICA overlay loader and emit image-specific PSXRecomp inputs."""
from __future__ import annotations
import argparse, hashlib, json, struct, sys
from pathlib import Path

EXE_SHA = "c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a"
HEADER, BASE, ENTRY, SIZE = 0x800, 0x80010000, 0x80042D24, 0x54000
OV_BASE, INDEX_TABLE, END_TABLE = 0x8006BDB8, 0x800100B8, 0x80010000
WRAPPER, RAW = 0x80014748, 0x8001479C
OVERLAYS = {
 0:(0x23F88,"d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424"),
 1:(0x2C648,"75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2"),
 2:(0x15C74,"e6d10cd04cfa54ae4d960a9f81539991b39601ef4dcd88602aee8a333ce9b618"),
 3:(0x1A438,"ee7a8a03d5e09b1f3aad94a4379e11b41b391d872e915ced7ce85f3bf13dee5a"),
}
# Explicit base/end words from the main EXE; don't infer these from stored sizes.
OVERLAY_ENDS=(0x8006BDB8,0x8008FD40,0x80098400,0x80081A2C,0x800861F0)
# call PC -> (resource index or None, A0 source PC or None, expected source word or None)
CALLS={
0x80015E34:(3,0x80015E38,0x24040003),0x80015E50:(2,0x80015E54,0x24040002),
0x80015EB0:(3,0x80015EB4,0x24040003),0x80015ECC:(3,0x80015ED0,0x24040003),
0x80015EE8:(3,0x80015EEC,0x24040003),0x80015F04:(3,0x80015F08,0x24040003),
0x80015F20:(3,0x80015F24,0x24040003),0x80015F3C:(1,0x80015F40,0x24040001),
0x80015F8C:(3,0x80015F90,0x24040003),0x8001610C:(0,0x80016110,0x00002021),
0x80016124:(2,0x80016128,0x24040002),0x80017594:(1,0x80017598,0x24040001),
0x800275F4:(0,0x800275C8,0x02C02021),0x80027904:(0,0x80027908,0x00002021),
0x80029B2C:(2,0x80029B24,0x24040002),0x80029B9C:(0,0x80029BA0,0x00002021),
0x8002FAAC:(0,0x8002FAB0,0x00002021),0x8002FB18:(0,0x8002FAEC,0x00002021),
0x8002FB3C:(0,0x8002FB34,0x00002021),0x8002FB60:(0,0x8002FB58,0x00002021),
0x8002FBA0:(0,0x8002FB84,0x00002021),
}
# resource, load call, entry call, overlay function entry
ROOTS=(
(3,0x80015E34,0x80015E3C,0x80074B18),(2,0x80015E50,0x80015E60,0x8006C6D0),
(3,0x80015EB0,0x80015EB8,0x80070A24),(3,0x80015ECC,0x80015ED4,0x800700B0),
(3,0x80015EE8,0x80015EF0,0x8007FC38),(3,0x80015F04,0x80015F0C,0x80074578),
(3,0x80015F20,0x80015F28,0x8007557C),(1,0x80015F3C,0x80015F44,0x800736A0),
(3,0x80015F8C,0x80015F94,0x800748DC),(0,0x8001610C,0x80016118,0x800893EC),
(0,0x800275F4,0x800276B4,0x800811E0),
(0,0x800275F4,0x800276EC,0x8008D484),
(0,0x800275F4,0x80027748,0x800811E0),
(0,0x800275F4,0x8002785C,0x800869C0),
(2,0x80029B2C,0x80029B34,0x8006CF94),(0,0x80029B9C,0x80029BA4,0x80077514),
(0,0x8002FAAC,0x8002FAB4,0x8008409C),(0,0x8002FB18,0x8002FB24,0x800811E0),
(0,0x8002FB3C,0x8002FB48,0x8008D484),(0,0x8002FB60,0x8002FB6C,0x800869C0),
(0,0x8002FBA0,0x8002FBB0,0x800893EC),
)
CANDIDATE=(1,0x800176C4,0x80096C50)
SIGNATURE={0x80014748:0x27BDFFE0,0x8001474C:0x3C028001,0x80014754:0x244800B8,
0x80014778:0x00042040,0x8001477C:0x03A41021,0x80014780:0x84440010,0x80014784:0x0C0051E7,0x800275BC:0x0000B021}

def sha(data): return hashlib.sha256(data).hexdigest()
def off(va):
    n=HEADER+va-BASE
    if n<HEADER or n+4>HEADER+SIZE: raise ValueError(f"EXE address outside text: 0x{va:08X}")
    return n
def word(data, at): return struct.unpack_from("<I",data,at)[0]
def jal_target(ins,pc):
    return (((pc+4)&0xF0000000)|((ins&0x03FFFFFF)<<2)) if ins>>26==3 else None
def parse_exe(data,reference=True):
    digest=sha(data)
    if reference and digest!=EXE_SHA: raise ValueError(f"SLPS_014.65 SHA mismatch: {digest}")
    if len(data)<HEADER or data[:8]!=b"PS-X EXE": raise ValueError("not a PS-X EXE")
    entry,load,size=(word(data,x) for x in (0x10,0x18,0x1C))
    if (entry,load,size)!=(ENTRY,BASE,SIZE): raise ValueError("Japanese reference EXE header mismatch")
    if len(data)<HEADER+size: raise ValueError("EXE payload truncated")
    return {"sha256":digest,"entry_pc":entry,"load_address":load,"text_size":size}
def verify_loader(data):
    if struct.unpack_from("<5I",data,off(END_TABLE))!=OVERLAY_ENDS: raise ValueError("overlay base/end table mismatch")
    index=struct.unpack_from("<4H",data,off(INDEX_TABLE))
    if index!=(0,1,2,3): raise ValueError(f"resource-index map mismatch: {index}")
    for va,expected in SIGNATURE.items():
        if word(data,off(va))!=expected: raise ValueError(f"loader instruction changed at 0x{va:08X}")
    if jal_target(word(data,off(0x80014784)),0x80014784)!=RAW: raise ValueError("wrapper no longer calls raw loader")
    image=data[HEADER:HEADER+SIZE]
    discovered=[BASE+i for i in range(0,len(image)-3,4) if jal_target(word(image,i),BASE+i)==WRAPPER]
    if discovered!=sorted(CALLS): raise ValueError("21-site loader-wrapper JAL census changed")
    result=[]
    for pc,(rid,src,srcword) in sorted(CALLS.items()):
        if src is not None and word(data,off(src))!=srcword: raise ValueError(f"A0 source changed at 0x{src:08X}")
        result.append({"call_pc":pc,"resource_index":rid,"resource_id":None if rid is None else index[rid],
                       "a0_source_pc":src,"a0_source_word":srcword})
    return result
def read_images(directory,reference=True):
    result={}
    for rid,(size,digest) in OVERLAYS.items():
        b=(directory/f"epica_resource_{rid:03d}.bin").read_bytes()
        if len(b)!=size: raise ValueError(f"resource {rid} size mismatch")
        if reference and sha(b)!=digest: raise ValueError(f"resource {rid} SHA-256 mismatch")
        result[rid]=b
    return result
def make_analysis_exe(rid,payload,entry):
    if rid not in OVERLAYS or len(payload)!=OVERLAYS[rid][0]: raise ValueError("invalid overlay image")
    if not OV_BASE<=entry<OV_BASE+len(payload): raise ValueError("entry outside overlay")
    h=bytearray(HEADER); h[:8]=b"PS-X EXE"
    for at,value in ((0x10,entry),(0x14,0),(0x18,OV_BASE),(0x1C,len(payload)),(0x30,0x801FFF00)):
        struct.pack_into("<I",h,at,value)
    return bytes(h)+payload
def verify_roots(exe,images):
    roots=[]
    for rid,loadpc,entrycall,entry in ROOTS:
        if CALLS[loadpc][0]!=rid: raise ValueError("root/resource mismatch")
        if jal_target(word(exe,off(entrycall)),entrycall)!=entry: raise ValueError(f"entry call changed: 0x{entrycall:08X}")
        b=images[rid]; pos=entry-OV_BASE
        if pos<8 or word(b,pos-8)!=0x03E00008: raise ValueError(f"JR RA boundary missing at 0x{entry:08X}")
        existing=next((x for x in roots if x["resource_id"]==rid and x["entry_pc"]==entry),None)
        if existing is None:
            roots.append({"resource_id":rid,"entry_pc":entry,"image_offset":pos,"load_call_pcs":[loadpc],
                          "entry_call_pcs":[entrycall],"status":"confirmed"})
        else:
            existing["load_call_pcs"].append(loadpc); existing["entry_call_pcs"].append(entrycall)
    rid,call,entry=CANDIDATE; b=images[rid]; pos=entry-OV_BASE
    if jal_target(word(exe,off(call)),call)!=entry or word(b,pos-8)!=0x03E00008:
        raise ValueError("Resource-1 candidate call/boundary changed")
    owners=[i for i,(size,_) in OVERLAYS.items() if OV_BASE<=entry<OV_BASE+size]
    if owners!=[rid]: raise ValueError("candidate address not unique to Resource 1")
    roots.append({"resource_id":rid,"entry_pc":entry,"image_offset":pos,"load_call_pcs":[],
                  "entry_call_pcs":[call],"status":"candidate",
                  "note":"unique Resource-1 interval and direct EXE JAL; preceding load event unresolved"})
    return roots
def analyze(exe_path,overlay_dir,out,reference=True):
    data=exe_path.read_bytes(); identity=parse_exe(data,reference); calls=verify_loader(data)
    images=read_images(overlay_dir,reference); roots=verify_roots(data,images); out.mkdir(parents=True,exist_ok=True)
    records=[]; wrappers=[]
    for rid in range(4):
        rr=[r for r in roots if r["resource_id"]==rid]
        seeds=sorted({r["entry_pc"] for r in rr})
        confirmed=sorted(r["entry_pc"] for r in rr if r["status"]=="confirmed")
        if not confirmed: raise ValueError(f"resource {rid} has no confirmed loader root")
        seedname=f"epica_resource_{rid:03d}.seeds.txt"
        (out/seedname).write_text("".join(f"0x{x:08X}\n" for x in seeds),encoding="ascii")
        exe_name=f"epica_resource_{rid:03d}.psx-exe"; wrapped=make_analysis_exe(rid,images[rid],confirmed[0])
        (out/exe_name).write_bytes(wrapped)
        wrappers.append({"resource_id":rid,"path":exe_name,"analysis_only":True,"entry_pc":confirmed[0],
                         "load_address":OV_BASE,"payload_size":len(images[rid]),"sha256":sha(wrapped)})
        records.append({"resource_id":rid,"load_address":OV_BASE,"stored_payload_size":len(images[rid]),
                        "sha256":sha(images[rid]),"seed_count":len(seeds),"seed_file":seedname,
                        "analysis_exe":exe_name,"entry_roots":rr})
    manifest={"schema":"esvb-epica-overlay-load-map-v1","source_exe":exe_path.name,"source_exe_identity":identity,
              "wrapper":WRAPPER,"raw_loader":RAW,"index_table":INDEX_TABLE,"index_map":[0,1,2,3],
              "loader_call_count":len(calls),"loader_calls":calls,"overlays":records,"analysis_exes":wrappers,
              "notes":["All four images share one guest RAM base; code identity includes resource ID and SHA-256.",
                       "The dynamic-A0 wrapper call is deliberately unassigned.",
                       "The extra Resource-1 root is a candidate with unresolved preceding load event.",
                       "Synthetic PS-X EXEs are Recompiler analysis containers, not bootable files.",
                       "Keep overlay capture/cache and interpreter fallback until runtime dispatch is integrated."]}
    (out/"loader_manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return manifest
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe",type=Path,default=Path("inputs/SLPS_014.65"))
    p.add_argument("--overlays",type=Path,default=Path("inputs/overlays"))
    p.add_argument("--out",type=Path,default=Path("inputs/overlays/psxrecomp"))
    p.add_argument("--allow-nonreference",action="store_true"); a=p.parse_args()
    try: result=analyze(a.exe,a.overlays,a.out,not a.allow_nonreference)
    except (OSError,ValueError,struct.error) as e:
        print(f"ERROR: {e}",file=sys.stderr); return 2
    total=sum(x["seed_count"] for x in result["overlays"])
    print(f"Validated {result['loader_call_count']} loader calls; wrote {total} overlay seeds.")
    print(f"Manifest: {(a.out/'loader_manifest.json').resolve()}"); return 0
if __name__=="__main__": raise SystemExit(main())
