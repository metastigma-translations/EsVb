# Fixed-base EPICA code overlays — 2026-12-19

## Extraction format and verified inputs

The original EPICA.BIN has a directory of 768 little-endian records. Each record is two consecutive u32 values: file offset, then stored size.

The original EPICA.BIN is 46,120,960 bytes with SHA-256:
cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e

The directory census is:

| Record type | Count |
|---|---:|
| Directory slots | 768 |
| Nonzero payload entries | 702 |
| Zero-size terminal entry | 1 |
| Empty (zero/zero) slots | 65 |

The terminal record is resource ID 702: offset 0x02BFC000, size zero. All 702 nonzero payload ranges are inside the archive and non-overlapping.

## Four code images sharing one RAM base

Resources 0–3 are separate code images loaded at the same guest address, 0x8006BDB8. Their virtual ranges therefore overlap by design when considered together. Their bytes, sizes and hashes are distinct:

| Resource ID | EPICA file offset | Size | Runtime range (end exclusive) | SHA-256 |
|---:|---:|---:|---|---|
| 0 | 0x1800 | 0x23F88 | 0x8006BDB8–0x8008FD40 | d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424 |
| 1 | 0x25800 | 0x2C648 | 0x8006BDB8–0x80098400 | 75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2 |
| 2 | 0x52000 | 0x15C74 | 0x8006BDB8–0x80081A2C | e6d10cd04cfa54ae4d960a9f81539991b39601ef4dcd88602aee8a333ce9b618 |
| 3 | 0x68000 | 0x1A438 | 0x8006BDB8–0x800861F0 | ee7a8a03d5e09b1f3aad94a4379e11b41b391d872e915ced7ce85f3bf13dee5a |

**Do not composite these four resources into one RAM image for function analysis.** A virtual address identifies a code location only together with the active resource ID. This is the same-address overlay collision already observed in the Resource-1 function audit.

## Reproducible extraction tool

The local-only extractor is tools/port/extract_epica_overlays.py.

Run from the repository root:

    py -3 tools/port/extract_epica_overlays.py --epica inputs/EPICA.BIN --out inputs/overlays

It verifies the complete archive SHA-256, parses and validates the whole 768-entry directory, checks non-overlap and bounds, checks each of the four resource directory entries and payload SHA-256 values, then extracts:

- inputs/overlays/epica_resource_000.bin
- inputs/overlays/epica_resource_001.bin
- inputs/overlays/epica_resource_002.bin
- inputs/overlays/epica_resource_003.bin
- inputs/overlays/manifest.json

The repo's /inputs/ ignore rule keeps the original archive contents, extracted code, and manifest out of Git. The tool does not rewrite EPICA.BIN or commit game payloads.

## Static JAL census inside each overlay

An aligned-word scan of the four extracted images, using the original load base, finds the following direct JAL candidates:

| Resource | Image bytes | JAL words | Unique target addresses | Targets inside same image | Targets in boot EXE range | Other targets |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 147,336 | 1,613 | 312 | 404 | 1,189 | 20 |
| 1 | 181,832 | 1,993 | 319 | 715 | 1,258 | 20 |
| 2 | 89,204 | 757 | 183 | 94 | 483 | 180 |
| 3 | 107,576 | 1,254 | 247 | 399 | 849 | 6 |

This is a raw aligned-word census, not a fully reachable call graph: data words can resemble JAL opcodes, and a cross-overlay call target needs its caller's active image identity. In particular, Resource 2's 180 targets outside its own image and the main-EXE interval remain unclassified; do not infer their purpose from target addresses alone.

## Confirmed XA selector call sites in the overlays

The seven direct overlay calls to boot-EXE selector 0x800212D0 are tied to the extracted byte images. The first-level arguments are read directly from the call and its MIPS delay slot:

| Resource | Overlay PC | Image-relative offset | A0 at call | A1 (delay slot) |
|---:|---:|---:|---|---:|
| 1 | 0x8006FC64 | +0x03EAC | signed byte lb -1(s2) | 1 |
| 1 | 0x80084000 | +0x18248 | 36 | 1 |
| 1 | 0x800840BC | +0x18304 | byte from [0x8007DBDC + 4*index] | 1 |
| 1 | 0x80085994 | +0x19BDC | 56 | 1 |
| 1 | 0x80085AE0 | +0x19D28 | 52 | 1 |
| 3 | 0x8007599C | +0x09BE4 | signed halfword lh 0x94(sp) | 0 |
| 3 | 0x8007AF64 | +0x0F1AC | signed byte lb -1(s2) | 1 |

The Resource-3 call at 0x8007599C is preceded by a call to alternate setup 0x8001433C, a call to 0x80014550, and a wait loop on 0x80014618. Its call delay slot supplies A1=0, unlike the six other sites with A1=1. This is an instruction-level difference, not yet a claim about the high-level meaning of either mode.

The call at Resource-3 0x8007AF64 sits after an indirect dispatch through a state-selected function pointer and obtains A0 from the current script pointer. Static call presence does not alone prove that either call site executes in a normal playthrough.

## Next port step

Use per-image byte identity, direct local JAL roots and loader-established entry references to build per-overlay analysis inputs. Never transfer seeds between same-base images without a matching resource identity. The runtime's existing overlay capture/cache remains the fallback for code images or entry paths not yet covered by static evidence.


Detailed loader callsites and entry roots: see [EPICA_OVERLAY_LOAD_ROOTS_2026-12-19.md](EPICA_OVERLAY_LOAD_ROOTS_2026-12-19.md).


## Loader-site correction

Callsite 0x800275F4 is proven to load resource ID 0: at 0x800275BC the caller clears S6, then at 0x800275C8 copies S6 to A0. The function later calls Resource-0 entries 0x800811E0, 0x8008D484 and 0x800869C0. Details are in [EPICA_OVERLAY_LOAD_ROOTS_2026-12-19.md](EPICA_OVERLAY_LOAD_ROOTS_2026-12-19.md).


## Native integration correction

The next runtime integration does not require a custom resource-ID dispatch
table. The pinned PSXRecomp framework has a static overlay dispatcher that can
compile multiple byte variants at the same guest load address and validate
live code ranges against each compiled variant's expected CRC. The four images
remain separate build inputs and capture records, but the live code bytes
select the correct native implementation. See
docs/EPICA_OVERLAY_LOAD_ROOTS_2026-12-19.md for the v3 capture-adapter and
compile_overlays.py --static workflow.
