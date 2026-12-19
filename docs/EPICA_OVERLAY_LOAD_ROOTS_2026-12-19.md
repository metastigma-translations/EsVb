# EPICA overlay loader roots and PSXRecomp inputs — 2026-12-19

## Loader contract

The verified main executable contains a wrapper at 0x80014748. It scales A0 by two, looks up a halfword in the table at 0x800100B8, then calls the raw reader at 0x8001479C. The table contains resource IDs 0, 1, 2, 3 in that order. The caller supplies the destination pointer in A1.

The five dwords at 0x80010000 are the shared destination and four end-exclusive extents:

| Field | Value |
|---|---:|
| Common load base | 0x8006BDB8 |
| Resource 0 end | 0x8008FD40 |
| Resource 1 end | 0x80098400 |
| Resource 2 end | 0x80081A2C |
| Resource 3 end | 0x800861F0 |

## Direct wrapper callers

All 21 direct JAL callers of 0x80014748 have been matched and statically classified:

| Resource index | Call PCs |
|---:|---|
| 0 | 0x8001610C, 0x800275F4, 0x80027904, 0x80029B9C, 0x8002FAAC, 0x8002FB18, 0x8002FB3C, 0x8002FB60, 0x8002FBA0 |
| 1 | 0x80015F3C, 0x80017594 |
| 2 | 0x80015E50, 0x80016124, 0x80029B2C |
| 3 | 0x80015E34, 0x80015EB0, 0x80015ECC, 0x80015EE8, 0x80015F04, 0x80015F20, 0x80015F8C |
| — | no unclassified direct wrapper calls remain |

The resource index is read from the JAL delay slot or a verified earlier A0 setup. At 0x800275BC the function executes addu s6,zero,zero; at 0x800275C8 it copies s6 into a0; the call at 0x800275F4 therefore passes resource index 0. No direct wrapper callsite remains with an unknown resource ID. The 0x8002FB18 path sets A0=0 in a taken-branch delay slot, and the 0x8002FBA0 path sets A0=0 at 0x8002FB84.

## Loader-associated entry roots

For each root, the main-EXE loader call selects the resource ID, a subsequent direct JAL enters that image, and the target has a JR RA boundary at target PC minus eight in the specific payload.

| Resource | Loader call | Entry call | Entry PC | Image offset |
|---:|---:|---:|---:|---:|
| 0 | 0x8001610C | 0x80016118 | 0x800893EC | +0x1D634 |
| 0 | 0x800275F4 | 0x800276B4 | 0x800811E0 | +0x15428 |
| 0 | 0x800275F4 | 0x800276EC | 0x8008D484 | +0x216CC |
| 0 | 0x800275F4 | 0x80027748 | 0x800811E0 | +0x15428 |
| 0 | 0x800275F4 | 0x8002785C | 0x800869C0 | +0x1AC08 |
| 0 | 0x8002FAAC | 0x8002FAB4 | 0x8008409C | +0x182E4 |
| 0 | 0x8002FB18 | 0x8002FB24 | 0x800811E0 | +0x15428 |
| 0 | 0x8002FB3C | 0x8002FB48 | 0x8008D484 | +0x216CC |
| 0 | 0x8002FB60 | 0x8002FB6C | 0x800869C0 | +0x1AC08 |
| 0 | 0x80029B9C | 0x80029BA4 | 0x80077514 | +0xB75C |
| 1 | 0x80015F3C | 0x80015F44 | 0x800736A0 | +0x78E8 |
| 2 | 0x80015E50 | 0x80015E60 | 0x8006C6D0 | +0x918 |
| 2 | 0x80029B2C | 0x80029B34 | 0x8006CF94 | +0x11DC |
| 3 | 0x80015E34 | 0x80015E3C | 0x80074B18 | +0x8D60 |
| 3 | 0x80015EB0 | 0x80015EB8 | 0x80070A24 | +0x4C6C |
| 3 | 0x80015ECC | 0x80015ED4 | 0x800700B0 | +0x42F8 |
| 3 | 0x80015EE8 | 0x80015EF0 | 0x8007FC38 | +0x13E80 |
| 3 | 0x80015F04 | 0x80015F0C | 0x80074578 | +0x87C0 |
| 3 | 0x80015F20 | 0x80015F28 | 0x8007557C | +0x97C4 |
| 3 | 0x80015F8C | 0x80015F94 | 0x800748DC | +0x8B24 |

The repeated ID-0 root at 0x800893EC is reached from two distinct ID-0 loader paths and is deduplicated. There are 16 unique loader-associated roots: six for ID0, one for ID1, two for ID2 and seven for ID3.

One additional direct main-EXE call at 0x800176C4 targets 0x80096C50. Its preceding instruction boundary is a JR RA, and the address lies only inside Resource 1's declared interval. It is included as one Resource-1 candidate, but its preceding load event is not proven. The generated total is therefore 17 unique seeds: 16 confirmed roots plus one candidate.

## Reproducible analyser

The new tools/port/analyze_epica_overlay_loads.py checks:

1. the original PS-X EXE identity and header;
2. the four-entry resource-index map and explicit base/end table;
3. all 21 direct wrapper callsites and their A0 source instructions;
4. every loader-associated entry JAL against the selected image and its JR RA boundary;
5. the unique-interval Resource-1 candidate.

Run after the four payload images have been extracted:

    py -3 tools/port/extract_epica_overlays.py --epica inputs/EPICA.BIN --out inputs/overlays
    py -3 tools/port/analyze_epica_overlay_loads.py --exe inputs/SLPS_014.65 --overlays inputs/overlays --out inputs/overlays/psxrecomp

The analyser writes loader_manifest.json, one .seeds.txt per resource and one synthetic .psx-exe container per resource. These synthetic files preserve overlay payload bytes exactly, use the actual guest load address 0x8006BDB8 and set their header entry PC to a confirmed root for that image. They are valid parser inputs for offline Recompiler analysis, but are not bootable game executables and must not replace the original SLPS_014.65.

## Recompiler invocation

After the pinned framework has been initialized and built, analyse each resource separately. Example for Resource 0:

    psxrecomp/recompiler/build/psxrecomp-game.exe inputs/overlays/psxrecomp/epica_resource_000.psx-exe --overlay --extra-funcs inputs/overlays/psxrecomp/epica_resource_000.seeds.txt --out-dir generated/overlays/resource_000 --project-root psxrecomp

Repeat with IDs 001–003 and separate output directories. Do not combine their generated translation units: all four images share one guest base, so the active resource ID is part of code identity.

The analyser and wrappers have been run locally against the original Japanese EXE and extracted EPICA payloads. The actual PSXRecomp code-generation command has not yet been run because the pinned framework cannot be cloned/built in this network-isolated container. Runtime linking and resource-ID-aware dispatch of generated overlay code remain a later integration step; runtime capture/cache and interpreter fallback must stay enabled meanwhile.


## Resource-0 loader site 0x800275F4 resolved

The call at 0x800275F4 is not dynamic. The caller executes 0x800275BC: addu s6,zero,zero, then 0x800275C8: addu a0,s6,zero. Therefore the resource-index argument is exactly zero. The same function subsequently calls Resource-0 entries 0x800811E0 (at 0x800276B4 and 0x80027748), 0x8008D484 (0x800276EC) and 0x800869C0 (0x8002785C). These targets already have verified JR RA boundaries in Resource 0; this load path adds provenance to their existing roots without increasing the unique seed count.
