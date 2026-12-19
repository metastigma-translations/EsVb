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



## Native static-overlay generation input (content-validated variants)

The framework's tools/compile_overlays.py --static accepts a list of v3
overlay-capture records. The project adapter
tools/port/prepare_epica_overlay_captures.py converts the verified loader
manifest and four raw images into exactly that schema:

```powershell
py -3 tools/port/prepare_epica_overlay_captures.py `
  --manifest inputs/overlays/psxrecomp/loader_manifest.json `
  --overlays inputs/overlays `
  --exe inputs/SLPS_014.65 `
  --out inputs/overlays/psxrecomp/overlay_captures.json
```

The generated file has four distinct records. Each record contains the exact
image bytes, load_addr = 0x8006BDB8, guard_bytes = 0, and its own
static_discovery_entry_pcs. Root provenance is retained in project-specific
metadata. The default set is 17 roots: Resource 0 = 6, Resource 1 = 2,
Resource 2 = 2, Resource 3 = 7. Resource 1's second root (0x80096C50) remains
labelled candidate: it has a direct main-EXE call and a local JR RA boundary
and is unique to the Resource-1 interval, but its preceding load event is
unresolved. Use --exclude-candidates to build the conservative 16-root set.

These are static-discovery roots, not runtime observations. The adapter does
not populate executed_pcs or function_entry_pcs; the framework still checks
each root against the image bytes and its callable-boundary/CFG rules. All
four byte variants stay separate despite their identical virtual load address.

After initializing and building the pinned PSXRecomp submodule, compile all
four variants into native C:

```powershell
py -3 psxrecomp/tools/compile_overlays.py --static `
  --captures inputs/overlays/psxrecomp/overlay_captures.json `
  --game-toml game.toml `
  --project-root psxrecomp `
  --recompiler psxrecomp/recompiler/build/psxrecomp-game.exe `
  --runtime-include psxrecomp/runtime/include `
  --out-dir generated/overlays `
  --gcc gcc `
  --jobs 2
```

The output is generated/overlays/overlays_static.c plus split
overlays_static_NNNN.c translation units. Root CMakeLists.txt now passes that
dispatcher to GAME_OVERLAY_STATIC_C; PSXRecomp's runtime CMake helper links
the dispatcher and its generated parts. Its static overlay dispatcher checks
live code ranges against each compiled variant's expected CRC before calling
native code. Thus same-base images are selected by actual code identity; a
separate hand-written resource-ID dispatcher is not required.

game.toml keeps runtime.overlay_cache = true. The captured static roots give
native coverage to known entry functions; other runtime-loaded code and
uncovered entry paths still have the framework's overlay-cache/interpreter
fallback.

The capture adapter was run on the original local EXE and EPICA inputs. It
produced four records with root counts [6, 2, 2, 7]; decoded bytes and all
four SHA-256 values match the extracted reference images. Its five portable
unit tests pass. The actual compile_overlays.py --static compiler stage and
final CMake link are not yet run: this environment has no initialized or
built pinned PSXRecomp submodule or psxrecomp-game executable.


## 2026-12-19 — PSXRecomp static-root dispatch path source-verified

### Confirmed against pinned PSXRecomp

- Inspected the exact submodule revision pinned by this project: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
- In `tools/compile_overlays.py`, `static_discovery_entry_pcs` are handled as `STATIC_DISCOVERY_ROOT` evidence. A root that passes the target-local callable-boundary check is included as a `call_root` seed; a weaker plausible root is retained as a function-pointer target for the recompiler's own validation. These roots are therefore compilation inputs even though they are not falsely labelled runtime-observed `dispatch_entry_pcs`.
- Static mode compiles each capture independently, audits the generated C and range manifest, and returns function variants containing entry PC, exact code ranges and per-function CRC. The final pass merges variants from all successful captures and calls `generate_overlay_dispatch(all_variants)`.
- `generate_overlay_dispatch` groups entries by exact guest PC and stores all compiled occupants at that PC. Dispatch tests variants by calling `psx_overlay_static_code_matches`; the runtime implementation in `runtime/src/overlay_loader.c` reads the corresponding live RAM ranges and compares their CRC with the compiled variant's expected CRC. Page-generation caching invalidates the fast path when watched code changes.
- This is the intended same-base variant-selection mechanism. The check is per compiled function's exact code ranges, not a single Resource-ID switch and not a claim that the entire overlay image is hashed on every dispatch.
- The upstream test `tools/test_compile_overlays_static_split.py::StaticDispatchApiTests::test_can_dispatch_uses_crc_lookup_and_does_not_invoke_cpu` builds generated dispatch C with GCC/Clang and checks two different implementations at one guest PC as the resident CRC changes. It exercises the dispatcher's candidate-selection path with a CRC test stub. It has not been run in this environment and does not replace a four-image EsVb integration test.
- The pinned runtime's `runtime/runtime.cmake` calls `psxrecomp_overlay_static_sources`; `runtime/overlay_static_sources.cmake` includes the configured dispatcher and sorted `overlays_static_NNNN.c` siblings. The project's `GAME_OVERLAY_STATIC_C` path matches that split-output naming contract.

### Local input re-verification

- Materialized the original user-library archive into the local working environment without adding it to Git.
- Rechecked `SLPS_014.65`: 346,112 bytes, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- Rechecked `EPICA.BIN`: 46,120,960 bytes, SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Extracted overlay payloads from the archive and independently rechecked all four expected sizes and SHA-256 values:
  - ID0: 147,336 bytes, `d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424`.
  - ID1: 181,832 bytes, `75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2`.
  - ID2: 89,204 bytes, `e6d10cd04cfa54ae4d960a9f81539991b39601ef4dcd88602aee8a333ce9b618`.
  - ID3: 107,576 bytes, `ee7a8a03d5e09b1f3aad94a4379e11b41b391d872e915ced7ce85f3bf13dee5a`.
- All source game files and extracted payloads remain local-only; none were added to the repository.

### Status and blocker

- Confirmed: original compile inputs and the framework's static variant-dispatch contract match the project's assumptions; the CMake split-source hook is wired to the expected output path.
- Not confirmed: the four captures have not been run through `psxrecomp-game`; no project-specific `overlays_static.c` or split translation units have been generated; no final executable has been linked; no live game dispatch has been observed.
- Execution blocker: the local recursive Git clone fails with `Could not resolve host: github.com`. The host has Python 3.13, CMake 3.31, GCC 14 and Ninja 1.12, but no initialized pinned `psxrecomp` checkout and no executable at `psxrecomp/recompiler/build/psxrecomp-game.exe`. GitHub connector reads permit source inspection but do not place the submodule source/build in the local compiler environment.
- Next action: on a network-enabled build host, initialize the exact pinned submodule, build `psxrecomp-game`, generate captures from the verified local EXE/EPICA inputs, run the documented `compile_overlays.py --static` command, then compile and exercise the resulting dispatcher against all four real overlay byte variants. Keep runtime overlay cache/interpreter fallback enabled until that test passes.


## 2026-12-19 — Fixed analyzer/adapter manifest size-field mismatch

- Reproduced the exact integration failure with the tracked analyzer manifest schema: `analyze_epica_overlay_loads.py` writes `stored_payload_size`; the capture adapter previously accepted only `size` and stopped with `resource 0: manifest size mismatch`.
- Updated `prepare_epica_overlay_captures.py` to accept either `size` or the analyzer's `stored_payload_size`. If both are present and disagree, it rejects the manifest instead of silently choosing one.
- Added regression coverage for the analyzer field and conflicting dual fields. The adapter test file now has 7 tests.
- Executed the tracked analyzer and patched tracked adapter locally against the original extracted EPICA inputs. Analyzer validated all 21 loader-wrapper calls and wrote 17 roots. Adapter produced four v3 captures with root counts `[6, 2, 2, 7]`; `--exclude-candidates` produced `[6, 1, 2, 7]`. All four capture payloads round-trip byte-exactly to the four extracted files; runtime-observation fields remain absent.
- Local adapter regression tests: 7/7 PASS.
- Native `compile_overlays.py --static` and final executable link remain blocked by the unavailable pinned PSXRecomp checkout/build in this environment.


## 2026-12-19 — Four EPICA overlays compiled to native C; dispatcher variant selection exercised

### Pinned compiler and static overlay compilation

- Built psxrecomp-game from the exact submodule revision pinned by this project: b55dd44151ba76cc5c2d8ba8ee32cec34e527300. The build ran in an isolated GitHub Actions Linux runner because this local container could not resolve github.com. The downloaded artifact included matching runtime headers and CMake-generated overlay_codegen_hash.h; binary SHA-256: d136910c4d0c37a305171647302645ac046e4b6693ad2ccece87d6e6d1918d50.
- Recompiler staleness guard passed: baked codegen hash 68ad6057 equals the hash read from the matching runtime header. No stale-guard bypass was used.
- Re-ran the tracked extractor, loader analyser and capture adapter against the original local Japanese EXE and EPICA.BIN. All source identities and four overlay payload size/SHA checks passed; the analyser validated 21 loader-wrapper call sites and produced 17 roots. The adapter emitted four v3 captures with static_discovery_entry_pcs counts [6, 2, 2, 7]; candidate-excluded counts [6, 1, 2, 7]. All four base64 image payloads round-trip byte-exactly to the extracted images.
- Ran the pinned compile_overlays.py --static successfully on all four actual images. Per-image output:
  - ID0: image CRC 459036E8, 190 compiled function bodies / exact function identities.
  - ID1: image CRC D13ABF96, 170 compiled function bodies / exact function identities. The additional Resource-1 candidate 0x80096C50 was included and independently accepted by the compiler's root classification.
  - ID2: image CRC B3545811, 55 compiled function bodies / exact function identities.
  - ID3: image CRC F347E144, 109 compiled function bodies / exact function identities.
- Every capture passed generated-C audit: Unsupported instruction TODOs = 0, Unknown/bad targets = 0; no capture failed. Final compiler summary: 4 built, 0 skipped, 0 failed.
- Generated output contains overlays_static.c and four split C files; the dispatcher has 15,799 unique guest-PC entry addresses, 18,058 exact function identities, 2,126 addresses with multiple variants, and at most three variants per address. The compiler synthesized 17,534 universal CPS resume wrappers; it needed no isolated interior shards for this capture set.
- The generated overlay dispatcher and all four generated overlay translation units passed GCC syntax validation and object compilation.

### Same-address variant-selection check

- Built a C harness against the actual generated overlays_static.c, with stubs for its external function symbols and a test CRC callback.
- At shared guest PC 0x8006C9D0, the generated table has two actual compiled occupants:
  - Resource 2: ov_0006BDB8_B3545811_DD466FF4_func_8006C9D0, function-range CRC 0x659EB669.
  - Resource 1: ov_0006BDB8_D13ABF96_6816E3B4_func_8006C9D0, function-range CRC 0xCD4E8C61.
- The harness proved that the dispatcher selects Resource 2 for the first CRC, then switches to Resource 1 when the resident CRC changes at the same guest PC. An unknown CRC returns no native dispatch, preserving interpreter fallback.
- Scope limit: the harness used a stub for psx_overlay_static_code_matches; it verifies the generated dispatcher's address lookup, candidate ordering, CRC-based selection and fallback, but does not execute the runtime's live-RAM CRC/page-generation implementation. The runtime implementation was source-inspected separately.

### Main EXE C generation and host compiler validation

- Generated the local-only 664-address seed file with the tracked tools/port/generate_seeds.py from the verified EXE and extracted SYSTEM.CNF.
- Ran the pinned psxrecomp-game --config game.toml --project-root psxrecomp against the real SLPS_014.65. The recompiler discovered 1,316 functions, built 32,866 basic blocks and detected 1,023 loops. It emitted 1,373,397 lines of main C across 37 split translation units, plus SLPS_014.65_decls.h, SLPS_014.65_dispatch.c and SLPS_014.65_full.ranges.
- All 37 main EXE shards, the main dispatcher and the five overlay C translation units passed GCC -fsyntax-only.
- GCC then compiled all 43 generated C translation units into object files successfully: 43/43 objects, approximately 28 MiB total. This checks native C compilation, not a final link.

### Port-tool regression suite and repository hygiene

- Fixed the analyzer test fixture so it writes the JR RA boundary for the Resource-1 candidate 0x80096C50, as the real candidate verification requires.
- Full tools/port/tests suite passes: 25/25.
- Temporary GitHub Actions workflows used only to fetch the pinned compiler and tools were removed from main. No original game EXE, EPICA.BIN, overlay payload, generated C or object file was added to Git.

### Remaining work / not claimed

- Native C generation is confirmed for all four overlays and for the main EXE; a linked game executable is not yet confirmed. The local compiler artifact contains runtime headers but not the full runtime source tree. The local host also lacks SDL3, OpenGL and Vulkan development headers/packages needed by the runtime build. Root CMake configure/link has therefore not been completed.
- The C harness did not exercise the runtime's real RAM-reading CRC gate. That requires linking and running the full runtime.
- The available Library archive contains extracted game files, not a sector-accurate BIN/CUE disc image. Runtime boot/play validation remains open until the project is given a full supported CUE/BIN image.
- Next: prepare a complete build host with the exact pinned PSXRecomp submodule and its runtime sources/dependencies; configure and link the root target with the generated main and overlay sources; then run a four-image live dispatch test using the runtime's real RAM CRC/page-generation gate and boot from a full CUE/BIN disc.


## 2026-12-19 — Pinned runtime static CRC gate source-verified

The exact runtime source was inspected at the PSXRecomp submodule revision pinned by this repository, `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. This is source-level confirmation, not yet a claim that the full runtime was linked or executed.

- In `runtime/src/overlay_loader.c:866-960`, `psx_overlay_static_code_matches(lo_len_pairs, count, expected_crc)` obtains the actual RAM base using `memory_get_ram_ptr()`. It fails closed when RAM/ranges are null, the range count is zero or exceeds 4096, or any range cannot be resolved by `psx_ram_resolve`.
- For each exact generated code range, it sums `overlay_watch_pagegen_sum(off, len)`. The cache key includes the range-array pointer, range count and expected CRC. A matching cached entry is reused only when its saved page-generation sum still equals the current sum.
- On a cache miss or changed generation, it arms page watches with `overlay_watch_set_range(off, len)`, computes CRC32 directly over `ram + off` for each range using `crc32_update`, final-xors with `0xFFFFFFFF`, and compares the result with that variant's `expected_crc`. A match is returned only for the bytes actually resident in RAM; this is not a resource-ID lookup or whole-image CRC test.
- In `runtime/src/memory.c:1163-1195`, page watching sets bits in `overlay_watch_bitmap`; `overlay_watch_pagegen_sum` sums generation counters over pages covering the byte range. Arming a watch does not itself increment the generation.
- In `runtime/src/memory.c:1250-1279`, the guest RAM write path checks the watch bitmap and increments `overlay_page_gen[pg]` for a watched page. It also invalidates the loader's generation-aware negative lookups and checks for writes into a currently executing native entry. This is the invalidation path that forces a subsequent dispatch to recompute the live CRC.
- The source confirms the design described in this document, but the prior EsVb dispatcher harness still used a CRC stub. Executing this exact matcher with real EsVb image bytes and page-generation changes remains the next validation step.

Pinned source links:
- [overlay_loader.c, exact pinned revision](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L833-L960)
- [memory.c, page watches and page-generation sum](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1163-L1195)
- [memory.c, guest-write generation invalidation](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1250-L1279)

### Independent raw-payload CRC cross-check

- Parsed the generated same-PC entry `0x8006C9D0` and its two range descriptors from `generated/overlays/overlays_static.c`.
- Resource 2 descriptor: physical RAM offset `0x0006C8B4`, length `0x144`; relative to overlay load base `0x8006BDB8`, the payload slice begins at `0xAFC`. Python `zlib.crc32` over the corresponding original Resource-2 payload bytes returns `0x659EB669`, exactly matching the generated expected CRC.
- Resource 1 descriptor: physical RAM offset `0x0006C960`, length `0x88`; relative payload offset `0xBA8`. Python `zlib.crc32` over the original Resource-1 payload slice returns `0xCD4E8C61`, exactly matching the generated expected CRC.
- This independently confirms that the two dispatcher CRCs are hashes of their exact per-function source payload ranges, not whole-resource image CRCs. It does not yet test the runtime's page-generation cache or dispatcher end-to-end.


### Focused live-RAM CRC / watched-page dispatch harness

A local-only C harness now exercises the pinned static matcher logic against the actual extracted Resource-1 and Resource-2 payload bytes, and then passes the decisions through the actual generated EsVb dispatcher table.

- The harness directly transcribes the pinned `overlay_loader.c` `psx_overlay_static_code_matches` body (lines 866–960) and pinned `crc32.c` `crc32_update` implementation (lines 74–91) at submodule revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. It also reproduces the pinned `memory.c` watch-arm and page-generation-sum helpers (lines 1163–1195), plus the watched-page generation increment branch at lines 1265–1279.
- It uses the real generated `overlays_static.c` entry/variant/range tables and dispatcher code, with no-op C stubs for the generated function bodies. The same-PC dispatch point is `0x8006C9D0`; both variant CRCs are computed from the actual original extracted overlay files loaded at physical base `0x0006BDB8`.
- Resource 2 resident: its range `0x0006C8B4 + 0x144` matches `0x659EB669`; the Resource-1 range `0x0006C960 + 0x88` does not match `0xCD4E8C61`. The generated dispatcher invokes the Resource-2 function stub.
- After replacing the RAM image with Resource 1 and notifying the watched page at `0x0006C960`, the page-generation sum increments from 0 to 1. The old Resource-2 cached match is rejected after rehash; Resource 1 matches and the generated dispatcher invokes its function stub.
- After replacing the image with Resource 2 and notifying the watched page at `0x0006C8B4`, the page-generation sum increments to 2; dispatch switches back to Resource 2.
- Unknown expected CRC, an unresolved retail-RAM range crossing the 2 MiB limit, and a range count of 4097 all fail closed.
- Result, repeated in GCC `-O2 -Wall -Wextra` and GCC AddressSanitizer + UndefinedBehaviorSanitizer builds: **PASS**. The test recorded 10 CRC rehashes, one unchanged-generation cache fast-path hit, seven negative CRC/range checks, and exactly three generated function-stub calls.

**Scope limit:** this is not the complete emulator runtime. The matcher and CRC functions are direct source transcriptions; RAM backing is a local harness, watch/page-generation helpers are copied from the pinned runtime source, and the harness explicitly calls the watched-page notification after replacing the RAM buffer with `memcpy`. It does not link the full `memory.c` store path, prove DMA-to-`psx_write_*` routing, run compiled overlay function bodies, build the root executable, or boot the game. The C harness and its binaries remain in the local ignored build folder and are not committed.

Pinned source references:
- [overlay_loader.c matcher](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L866-L960)
- [crc32.c incremental CRC](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/crc32.c#L63-L95)
- [memory.c watch and page-generation helpers](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1163-L1195)
- [memory.c watched-page write observer](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1250-L1279)


### DMA-to-RAM writes reach the overlay watched-page hook

Source inspection at pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300` confirms that the identified DMA paths which write into guest main RAM use `psx_write_word`, rather than writing directly through a RAM pointer:

- Standard/async DMA paths in `runtime/src/dma.c`: CD-ROM transfer loop (578), MDEC-to-RAM (704 and 770), GPU-readback-to-RAM (977), SPU-to-RAM (1069), OTC table writes (1098), device-zero fill (1127), and async CD-ROM-to-RAM (1455).
- Source-DMA bus paths in `runtime/src/dma_source_bus.inc`: MDEC output (186/194), GPU readback (205), CD-ROM (211), SPU (220), and OTC (363).
- The bulk `mdec_dma_write_words(ram + addr, n)` path at `dma.c:675-695` is explicitly RAM-to-MDEC: it reads guest RAM as the MDEC source. The comment at 675-677 says the reverse MDEC direction (channel 1, MDEC-to-RAM) remains on the `psx_write_word` path. It is not a guest-RAM write bypass.
- In `runtime/src/memory.c`, `psx_write_word` calls `overlay_watch_note_write(phys, 4)` before committing the four RAM bytes (2420, then 2425-2428); `psx_write_half` and `psx_write_byte` likewise call the watcher at 2557 and 3053. Therefore these DMA destination writes increment the watched page generation before RAM is modified, and the next static dispatch re-evaluates the resident code CRC.

Evidence: source inspection of every `psx_write_word` call in `dma.c` and `dma_source_bus.inc`, and the corresponding RAM-store hooks in `memory.c`. This confirms the identified DMA-to-RAM routes, not every possible guest-RAM writer in the runtime; raw bulk writers are being audited separately.

Pinned source references:
- [dma.c: main and asynchronous DMA RAM destinations](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/dma.c#L570-L591)
- [dma.c: remaining output-to-RAM paths](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/dma.c#L697-L711)
- [dma_source_bus.inc: device-to-RAM writes](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/dma_source_bus.inc#L180-L222)
- [memory.c: word store calls the watcher before writing RAM](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L2416-L2428)


### Full savestate RAM restore explicitly invalidates the static matcher

The raw-writer audit confirms the full savestate RAM restore has a dedicated overlay invalidation step:

- `runtime/src/boot_state.c:863-869` restores the RAM section with `memcpy(memory_get_ram_ptr(), p, memory_get_ram_bytes())`, then calls `psx_kernel_bless_note_range` for its separate kernel-bless bookkeeping.
- After the complete state-read flow, `boot_state.c:1527-1528` explicitly calls `overlay_watch_invalidate_after_ram_restore()`.
- Pinned `runtime/src/memory.c:1239-1247` increments every overlay page-generation counter, notes code-write invalidation, resynchronizes the text guard and kernel bless state, and calls `overlay_loader_resync_validation_after_restore()`.
- Pinned `runtime/src/overlay_loader.c:3460-3474` then invalidates dynamic candidate validation memos and clears both `s_static_match_cache` and its victim array. The static CRC matcher therefore cannot retain a previous match across a full savestate RAM replacement.

This explicit cache reset is materially stronger than `psx_kernel_bless_note_range`, which only updates the relocated-kernel bless table. Keep the two mechanisms distinct when auditing other raw RAM writers.

Pinned references:
- [boot_state.c RAM restore and final overlay invalidation](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/boot_state.c#L863-L870)
- [memory.c restore-wide page-generation invalidation](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1239-L1247)
- [overlay_loader.c cache resynchronization](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L3460-L3474)


### Confirmed same-process rematch stale static-overlay cache defect

**Source-level lifecycle:**

- In pinned `runtime/src/main.cpp:21415`, `overlay_loader_init(...)` is called before the `session_reboot:` label at line 22859.
- The rematch path at `main.cpp:25611-25620` reaches `goto session_reboot`. It re-enters the code at line 22859, including the `memory_init(bios_path_str.c_str())` call at line 22938, but it does not jump back over the earlier `overlay_loader_init` call. Therefore the in-process rematch reinitializes guest RAM without reinitializing the loader's process-global static-match cache.
- `runtime/src/memory.c:1515-1530` clears the RAM backing and invokes `dirty_ram_reset_for_boot()`. At lines 1150-1161 that function clears `overlay_watch_bitmap` and resets all `overlay_page_gen` values to zero.
- The static matcher cache and victim state are separate process-global arrays in `runtime/src/overlay_loader.c:851-852`. The loader's init path at lines 3292-3316 does not clear them, and is not re-entered at the rematch label. The only observed reset of those arrays is `overlay_loader_resync_validation_after_restore()` at lines 3460-3474, called from the full savestate RAM-restore path, not from `memory_init()`.

**Reproduction using the generated EsVb dispatcher and original payload bytes:**

- First-session Resource 2 was loaded at `0x0006BDB8`; the same-PC Resource-2 candidate was positively cached with page-generation sum 0. Resource 1's candidate miss was also cached at generation 0.
- The harness modelled the relevant effects of pinned `memory_init()` + `dirty_ram_reset_for_boot()`: RAM zeroed; page-watch bitmap and page generations cleared; static matcher cache left untouched. Resource 1 was then loaded at the same base. A store notification at its function page did not increment generation because the reset had cleared the watcher bitmap.
- Live Resource-1 bytes at the Resource-2 function range `[0x0006C8B4, 0x0006C9F8)` produce CRC `0xA4BCA935`, not expected Resource-2 CRC `0x659EB669`. Nevertheless the preserved gen=0 cache returned the old positive result and the generated dispatcher invoked the Resource-2 function stub at shared PC `0x8006C9D0`.
- Control: after explicitly clearing the static cache/victim arrays in the harness, dispatch rehashed resident bytes, selected Resource 1, and armed the watchers. Subsequent watched Resource-1/Resource-2 replacements switched variants correctly.
- GCC `-O2 -Wall -Wextra` and GCC AddressSanitizer + UndefinedBehaviorSanitizer builds both passed the harness, including ordinary page-generation swaps, the same-process reset reproduction, the cache-clear control and fail-closed invalid descriptors.

**Conclusion / scope:** this is a confirmed stale-cache lifecycle flaw in the pinned runtime source and focused source-derived harness. It can select a previous-session static overlay variant if a different overlay occupies the same guest range after an in-process rematch and its old cache entry had generation sum zero. It is not yet a full emulator run or proof that this exact Resource 1/2 sequence occurs in a normal EsVb play session. The harness directly models the RAM/page-generation reset and transcribes the pinned matcher; it does not link `memory.c` or execute `main.cpp`.

**Recommended upstream correction:** ensure the static matcher cache and candidate-validation memo state are invalidated whenever `memory_init()` resets RAM/page-generation state. A narrowly scoped loader-reset API is preferable to treating a boot reset as a savestate restore, because the latter also performs text-guard/kernel resynchronization work. Keep runtime overlay cache/interpreter fallback enabled until the corrected lifecycle is integrated and the same scenario passes against the linked runtime.

Pinned source references:
- [main.cpp: loader init before the session-reboot label](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/main.cpp#L21415-L21425)
- [main.cpp: rematch label and memory_init](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/main.cpp#L22859-L22940)
- [main.cpp: rematch goto](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/main.cpp#L25611-L25620)
- [memory.c: boot reset clears page watches and page generations](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1150-L1161)
- [memory.c: memory_init reset sequence](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1515-L1531)
- [overlay_loader.c: static cache storage](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L851-L852)
- [overlay_loader.c: only observed full validation reset](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L3460-L3474)


### Additional raw writer: optional CoSim RAM fault injection bypasses overlay page-generation tracking

- Pinned `runtime/src/cosim_state.c:155-164` applies a queued RAM injection as `ram[s_inj_ram_phys] ^= s_inj_ram_xor`, then calls `cosim_note_ram_write` and `psx_kernel_bless_note_range`. Neither is the overlay watcher; the code does not call `psx_write_byte`, `overlay_watch_note_write`, or full restore invalidation.
- The injection API accepts an arbitrary RAM physical address (`runtime/include/cosim_state.h:59-63`); the CoSim command handler forwards `inject ram <addr> <value>` (`runtime/src/cosim.c:273-279`). The CoSim build can compile the static overlay dispatch as well: runtime CMake collects overlay static sources and defines `PSX_HAS_OVERLAY_DISPATCH` when present, and independently defines `PSX_COSIM` for the CoSim target.
- The local harness applied the same raw XOR to a byte in the cached Resource-2 code range. Its exact live CRC changed to `0xA74A6EDA`, page generation remained unchanged, and the same-PC dispatcher reused the cached positive Resource-2 result. This confirms a stale result is possible if CoSim injection targets a watched native-code range.
- **Scope:** this is specific to the optional CoSim fault-injection facility, not the normal CPU/DMA write path. Either the injector must notify overlay code-write tracking or explicitly invalidate static overlay validation when it mutates RAM.

Sources:
- [cosim_state.c: raw injected RAM write](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/cosim_state.c#L155-L165)
- [cosim_state.h: arbitrary physical-address injection contract](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/include/cosim_state.h#L59-L63)
- [cosim.c: RAM injection command](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/cosim.c#L273-L279)
- [runtime.cmake: static overlay dispatch source inclusion](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/runtime.cmake#L1699-L1723)

### Render-pass and shadow-diff bulk rollback classification

The two full-RAM rollback memcpy paths do not independently call the overlay page watcher, but the inspected guest-execution paths record writes before rollback:

- runtime/src/main.cpp:24263-24272 wires the guest CPU's write_word, write_half, and write_byte callbacks to psx_write_word, psx_write_half, and psx_write_byte.
- Generated EsVb overlay code uses these cpu->write_* callbacks for guest store instructions (verified in all four local generated translation units). The pinned memory.c implementations call overlay_watch_note_write before committing a watched store.
- render_pass.c:648-697 snapshots RAM; checkpoint_restore at 700-715 restores it with memcpy but does not reset page generations. A store to a watched code page during the pass has already incremented its generation, which remains advanced after the byte contents are restored.
- overlay_loader.c:4962-4971 runs the interpreter pass first; if a native comparison is allowed, its rollback at 4994-4997 restores the initial RAM before the native pass, and the final restore at 5099-5105 copies the authoritative interpreter result back. Guest store instructions in both passes use the CPU write callbacks above; the raw rollback copies do not decrement the page-generation counters.
- A focused harness control mutated one byte in the watched Resource-2 function range using the watched-store path, restored the saved byte through a raw memcpy, and verified that generation stayed incremented and the matcher performed a fresh CRC rehash over the restored bytes. O2 and ASan/UBSan both passed this control.

**Classification:** these two rollback memcpy calls do not, on their own, create the same stale-cache problem as memory_init(), because they do not reset page generations and the normal guest stores performed during the transaction notify the watcher. This conclusion covers guest instruction stores routed through the configured CPU callbacks. It does not waive the separate raw CoSim injection bypass already recorded above; other host-side raw code writers would need their own audit.

Pinned references:
- [main.cpp: guest memory callbacks](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/main.cpp#L24263-L24272)
- [memory.c: watched word/half/byte stores](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L2416-L2428)
- [render_pass.c: snapshot and bulk rollback](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/render_pass.c#L648-L715)
- [overlay_loader.c: interpreter/native shadow passes and restores](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L4958-L5010)
- [overlay_loader.c: authoritative interpreter-state restore](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L5099-L5105)

### Narrow correction points identified and behaviorally modelled

The two confirmed bypasses have separate, narrowly scoped remedies:

1. **RAM boot/rematch reset:** after dirty_ram_reset_for_boot() has cleared overlay_watch_bitmap and reset overlay_page_gen, call overlay_loader_resync_validation_after_restore(). This existing loader routine only invalidates dynamic candidate validation epochs and, when PSX_HAS_OVERLAY_DISPATCH is enabled, clears s_static_match_cache and s_static_match_victim. Unlike overlay_watch_invalidate_after_ram_restore(), it does not invoke text-guard or kernel-bless resynchronization, so it avoids treating the just-zeroed boot RAM as a savestate image. Generalize its comment to say the caller has reset or advanced page generations, rather than only "bumped after restore".
2. **CoSim raw injection:** replace the raw XOR store in cosim_state.c with psx_write_byte(phys, (uint8_t)(ram[phys] ^ xor)), while retaining the kernel-bless range note if still required by that facility. The pinned psx_write_byte RAM path calls overlay_watch_note_write and, under PSX_COSIM, cosim_note_ram_write itself. Do not call the CoSim dirty-page notifier twice.

**Behavioral controls already passed:** the local harness's explicit static-cache/victim clear after the simulated RAM reset restores correct Resource-1 dispatch; its watched-byte mutation followed by snapshot memcpy restore preserves the generation and forces a rehash; its CoSim-like direct XOR reproduces a stale result, whereas the same mutation followed by the watched-store notification invalidates it. This validates the decision logic, not the complete source patch or full runtime build.

Pinned references:
- [memory.c: boot reset hook point](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L1150-L1161)
- [overlay_loader.c: reusable candidate/static-cache invalidator](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/overlay_loader.c#L3460-L3474)
- [memory.c: psx_write_byte side effects, overlay and CoSim hooks](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L3045-L3060)
- [cosim_state.c: raw injected write to be routed through psx_write_byte](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/cosim_state.c#L155-L165)

### Correction: active render-pass stores bypass the overlay page watcher

**Correction to the earlier “render-pass and shadow-diff rollback are safe” classification:** that conclusion was too broad. It remains applicable to the shadow-diff path under ordinary CPU stores, but it is not valid for an active render pass.

Pinned call chain:

- `memory.c:2307-2312`: when `g_psx_render_pass_active` is set, `psx_write_word` diverts to `render_pass_store` before reaching `psx_write_word_raw`.
- `memory.c:2290-2305`: `render_pass_store` builds a `RenderPassStoreTarget` pointing directly at the RAM backing and calls `render_pass_store_to`.
- `render_pass_plan.c:248-278`, specifically 257-261: for guest-RAM addresses the policy writes each byte directly to `t->ram[phys+i]`; it does not call `overlay_watch_note_write`.
- `psx_mod_write_word` at `mod_runtime.cpp:3893-3897` calls `psx_host_write_word`; `memory.c:3020-3023` routes that host write back through `psx_write_word`, so mod writes inside an active render pass take the same bypass branch.
- `render_pass_sprite_scene.hpp:163-184` is a concrete caller path: it requires `g_psx_render_pass_active`, restores a RAM snapshot with `memcpy`, then uses `psx_mod_write_word` and `psx_mod_run_guest_span` while the pass is active.

**Focused reproduction:** after warming the generated same-PC Resource-2 static match at `0x8006C9D0`, a model of the active render-pass RAM store changed a byte inside its exact generated code range. The live CRC changed, the page-generation sum remained 4, and the actual generated dispatcher reused the cached positive Resource-2 result. The test did not require a separate call to the raw matcher: it went through `psx_overlay_dispatch`. Restoring the saved byte through raw memcpy restored the original bytes without changing page generation. GCC `-O2 -Wall -Wextra` and AddressSanitizer + UndefinedBehaviorSanitizer builds both PASS.

**Scope:** confirmed source-level bypass and harness reproduction of the cache effect. An actual gameplay function does not necessarily write into its own/another function's exact compiled code bytes during a render pass; no such EsVb in-game event is claimed. The stale result is possible if an active-pass store overlaps an AOT function's exact range and a dispatch to that candidate occurs before the pass rollback.

**Shadow-diff remains distinct:** `run_shadow_diff_legacy` executes the interpreter pass and native comparison outside the active render-pass store interception. Its ordinary guest stores use the CPU's `psx_write_*` callbacks and page watcher. Its raw RAM rollback copies do not decrement the monotonic page generations. That path remains classified as safe for ordinary guest stores; the render-pass-specific conclusion above supersedes the earlier blanket wording.

Pinned references:
- [memory.c: render-pass interception before normal store path](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L2290-L2312)
- [render_pass_plan.c: direct RAM write without overlay watcher](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/render_pass_plan.c#L248-L278)
- [mod_runtime.cpp: mod host write API](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/mod_runtime.cpp#L3893-L3903)
- [memory.c: host write routes back through psx_write_word](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L3018-L3033)
- [render_pass_sprite_scene.hpp: active pass RAM restore/write/span sequence](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/include/render_pass_sprite_scene.hpp#L163-L184)

### Remaining raw-writer scope: sprite-scene data, text translation and the writer-test boundary

- **Sprite-scene call site:** `render_pass_sprite_scene.hpp`'s active `pass()` restores a full RAM snapshot, retargets draw/clip packets and actor/camera positions, writes OT packet payloads through `psx_mod_write_word`, then calls `psx_mod_run_guest_span(Draw, End)`. `psx_mod_write_word` routes through `psx_host_write_word` → `psx_write_word`; with the pass active this reaches the direct-store bypass documented above. The identified mod writes are for actor/camera values, display-environment packets and OT packet data. No evidence was found that these particular configured destinations overlap an AOT function's exact code byte range. The general active-pass path remains capable of writing any guest RAM address that `render_pass_store_to` accepts.
- **Text translator:** `text_xlate.cpp:52-67` implements `gwb` as a direct `ram[pa] = v` followed by `psx_kernel_bless_note_range` and later `dirty_ram_text_bless`. Call sites at 649, 718-727, 748-750 and 811-814 patch fixed-width glyph labels, in-place text records, separators, and temporary stack scratch. These are translation data, not a confirmed patch of generated overlay instruction bytes. No exact-range collision with EsVb AOT function bytes is established; retain as an unobserved writer if a future manifest targets executable bytes.
- **Writer-test boundary:** pinned `runtime/tests/test_raw_ram_writers.py` explicitly tests the `psx_kernel_bless_note_range` / `dirty_ram_mark_kernel_write` contract. Its `rule_holds()` does not test `overlay_watch_note_write`, page-generation changes, or static CRC invalidation. In particular, its enumerated raw writer list does not include `render_pass_plan.c`'s `t->ram[phys+i]` assignment. Passing this test is therefore not evidence that static overlay matching observes all RAM writes.
- **Code-write API:** `psx_mod_write_code_word` calls `psx_host_write_word` and `dirty_ram_mark_executable_range`; the latter is explicitly a marker, not a write-observer reset. GitHub code search at the pinned revision found the API definition and documentation but no in-tree call site. Outside an active render pass the host write follows the ordinary watched store; within an active pass it is intercepted by the raw render-pass store path and would not bump overlay page generation.

Pinned references:
- [render_pass_sprite_scene.hpp: concrete active-pass data writes and guest span](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/include/render_pass_sprite_scene.hpp#L119-L184)
- [mod_runtime.cpp: psx_mod_write_word and psx_mod_write_code_word](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/mod_runtime.cpp#L3893-L3903)
- [memory.c: host write helpers](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/memory.c#L3018-L3033)
- [text_xlate.cpp: raw data writer and patch call sites](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/src/text_xlate.cpp#L52-L67)
- [test_raw_ram_writers.py: kernel-bless-only raw-write policy](https://github.com/RetroPortingToolKit/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/runtime/tests/test_raw_ram_writers.py#L1-L18)

### Exact write-wrapper behavior and corrected CoSim remedy

The active-render-pass early return is present in all three guest-store widths, not only word stores:

- `psx_write_word`: `memory.c:2308-2312`
- `psx_write_half`: `memory.c:2525-2528`
- `psx_write_byte`: `memory.c:3002-3006`

Each branches to `render_pass_store` when `g_psx_render_pass_active` is set, before its normal raw-store implementation reaches `overlay_watch_note_write`. `psx_host_write_byte` merely calls `psx_write_byte`, so it has the same limitation.

**Correction to the earlier CoSim fix suggestion:** routing the injection through `psx_write_byte` or `psx_host_write_byte` would fix the normal path but is not sufficient for the CoSim checkpoint if it runs inside an active render pass. `cosim_record_checkpoint()` calls `cosim_state_hash()` at an instruction-count retirement boundary (`cosim.c:82-95`); the injection is applied there. A generic explicit overlay RAM-write observer is needed so the notification cannot be intercepted by render-pass sandboxing.

**Unified candidate patch design (not yet applied to the pinned submodule):**

1. Extract the current `overlay_watch_note_write(phys,size)` logic from `memory.c` into a public memory/overlay observer API. Preserve all its effects: watched-page generation increment, negative-candidate epoch invalidation, and active-native-entry write check. Keep its page-watch check so unrelated RAM-data writes are cheap.
2. Add an optional RAM-write observer callback to `RenderPassStoreTarget` in both runtime and overlay-toolchain copies of `render_pass_plan.h`. `memory.c::render_pass_store()` supplies the observer. `render_pass_store_to()` invokes it immediately before each actual guest-RAM write (after address folding/range validation), not for scratchpad/MMIO/cache-only writes. This covers word, halfword and byte writes intercepted by the active render pass.
3. In the CoSim injection path, call the public observer explicitly before the direct XOR mutation, while retaining `cosim_note_ram_write` for CoSim hash dirtiness and `psx_kernel_bless_note_range` for kernel-bless bookkeeping. Do not route through `psx_write_byte` as the only invalidation mechanism.
4. After `dirty_ram_reset_for_boot()` clears page watches and page generations, invalidate loader validation memos and the static CRC cache. Prefer a neutral helper name such as `overlay_loader_invalidate_validation_cache()`; the current `overlay_loader_resync_validation_after_restore()` name is restore-specific even though its body only invalidates host-side validation state. Use the same neutral helper from savestate restore.

**Regression test plan around existing upstream targets:**

- Extend `static_match_cache_test` (already links production `overlay_loader.c`) with: warm a positive gen-0 match; replace RAM and reset generation/watch state to zero; prove the old cache would be stale; invoke the neutral invalidator; prove the matcher rehashes and returns the new byte-derived result. Keep the existing saturation/eviction test.
- Extend `render_pass_plan_test` with a `RenderPassStoreTarget` observer spy. Verify RAM writes (word/half/byte widths) notify the physical folded address before bytes change, while scratchpad/MMIO/cache-isolated/dropped writes do not.
- Add a CoSim injection regression that asserts the explicit observer runs before XOR and CoSim dirty-page notification still occurs. Exercise it with active render-pass mode in the fixture; a call to `psx_write_byte` alone must not satisfy the test.
- Keep `test_raw_ram_writers.py` separate: it protects kernel-bless notifications, not the overlay AOT matcher.
- Add a source/lifecycle regression asserting the boot reset invalidator runs after `dirty_ram_reset_for_boot()` has reset the page-generation state.

**Important:** this is a source-derived patch design and test plan, not an applied or compiled upstream fix. No pinned runtime files have been modified. Interpreter fallback remains required until the production runtime tests pass.

### Current upstream master comparison and span-to-compiled dispatch proof

Current upstream `master` was checked at `e59d6f7aceec6c230de94621d59306772884b955` (2026-12-19), after confirming the EsVb submodule remains pinned at `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. The current master retains the same three relevant behaviors:

- `memory.c::dirty_ram_reset_for_boot()` still clears overlay watch bits/page generations without invalidating the static matcher cache; the loader's restore validator remains a separate function.
- `psx_write_word`, `psx_write_half`, and `psx_write_byte` still early-return to `render_pass_store` while a render pass is active, before normal raw-store watcher calls.
- `cosim_state.c` still mutates `ram[s_inj_ram_phys]` directly with XOR and records CoSim dirtiness/kernel bless, but not overlay page generation.
- `test_render_pass_guards.py` explicitly asserts that active-pass word/half/byte writes are diverted to `render_pass_store`; `test_raw_ram_writers.py` still verifies only kernel-bless notification. `static_match_cache_test` tests generation changes and cache behavior but has no boot-reset generation-zero case.

Thus no already-landed upstream fix can be copied into EsVb as of the checked upstream HEAD. No submodule update is recommended until a targeted patch passes its runtime tests.

The render-pass AOT risk is a possible execution path, not a proven EsVb gameplay occurrence:

- `psx_mod_run_guest_span()` runs `dirty_ram_run_span()`, whose contract forces PCs inside the draw span through the interpreter.
- When that interpreter encounters a call leaving the forced span, `dirty_ram_run_span()` calls `psx_dispatch_call(cpu, pc, ra)` (current master `dirty_ram_interp.c:3087-3095`). The interpreter describes these as calls that leave the span and use their normal backend.
- The interpreter's mixed-mode path can enter compiled code; the static overlay AOT tier is part of `dirty_ram_dispatch_inner()` (`dirty_ram_interp.c:3583-3593`). Therefore AOT dispatch can be reached from a call leaving a span while the render pass is active. The stale-cache result still requires an active-pass store to overlap an exact compiled-function byte range and a subsequent dispatch before rollback.
- The concrete sprite-scene plugin targets actor/camera data and OT/display packet bytes; no evidence currently shows those configured addresses overlap exact generated EsVb function ranges.

**Correction to the candidate patch design:** `render_pass_store_to()` has exactly one production call site at the pinned/current runtime: `memory.c::render_pass_store()`; the other call sites are isolated tests. Therefore adding an observer callback to both `runtime/include/render_pass_plan.h` and `overlay_toolchain/include/render_pass_plan.h` is unnecessary. The narrower integration point is in `memory.c::render_pass_store()`: after the mod-arena early return and after determining IsC/cache isolation, but before `render_pass_store_to()`, fold the guest address with the live RAM geometry and call the overlay observer only for a real guest-RAM target when IsC is not set. This leaves the render-pass plan ABI unchanged and keeps scratchpad/MMIO/cache-isolated/dropped writes out of the RAM observer.
  
The CoSim injection still needs an explicit observer call before its raw XOR: routing through `psx_write_byte` is insufficient because that wrapper has the same active-pass early return. The boot-reset cache invalidation remains independent.

Current-upstream source links:
- [master HEAD](https://github.com/RetroPortingToolKit/psxrecomp/commit/e59d6f7aceec6c230de94621d59306772884b955)
- [memory.c: boot reset and render-pass write wrappers](https://github.com/RetroPortingToolKit/psxrecomp/blob/e59d6f7aceec6c230de94621d59306772884b955/runtime/src/memory.c)
- [dirty_ram_interp.c: span call-out and static overlay dispatch tier](https://github.com/RetroPortingToolKit/psxrecomp/blob/e59d6f7aceec6c230de94621d59306772884b955/runtime/src/dirty_ram_interp.c)
- [cosim_state.c: raw injected write](https://github.com/RetroPortingToolKit/psxrecomp/blob/e59d6f7aceec6c230de94621d59306772884b955/runtime/src/cosim_state.c)
- [test_render_pass_guards.py](https://github.com/RetroPortingToolKit/psxrecomp/blob/e59d6f7aceec6c230de94621d59306772884b955/runtime/tests/test_render_pass_guards.py)
- [test_static_match_cache.c](https://github.com/RetroPortingToolKit/psxrecomp/blob/e59d6f7aceec6c230de94621d59306772884b955/runtime/tests/test_static_match_cache.c)
- [test_raw_ram_writers.py](https://github.com/RetroPortingToolKit/psxrecomp/blob/e59d6f7aceec6c230de94621d59306772884b955/runtime/tests/test_raw_ram_writers.py)


### Reproducible pinned-runtime correction patch — validated locally

A concrete patch has now been implemented in a separate local worktree derived from the exact pinned PSXRecomp source export. It is not yet applied to EsVb's submodule or to the external upstream repository.

- PSXRecomp input pin: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
- Local source-export baseline commit: `ab4735259608f723546dc0c01c94a9935caed180`.
- Local patch worktree commit: `8b0d4d9621a6c25f53170672f2a7c1c3d323b821`.
- Patch artifact: `psxrecomp-overlay-validation-fix.patch`, 13 files, 254 insertions / 24 deletions; SHA-256 `4a91283e7f68acf865998bac2d12d23a1fd7b0f27bf6a44b841218aeccdfe594`.
- The exact patch was applied with `git apply --check` and `git apply` to a fresh extraction of the same pinned source archive; `git diff --check` passed. No source path outside `runtime/` is changed; no RenderPassStoreTarget ABI change is introduced; the new runtime-only header is not a compiler codegen-hash input.

**Patch behavior and regression coverage:**

1. Introduces a narrow public `psx_overlay_ram_write_notify(phys,size)` observer delegating to the existing watched-page invalidation logic.
2. Invalidates dynamic candidate validation memos and static AOT CRC matches after `dirty_ram_reset_for_boot()` resets page generations, and reuses the same neutral invalidator after savestate RAM replacement. The restore-specific function remains as a compatibility wrapper.
3. Notifies the overlay watcher for actual folded live-RAM stores diverted through active render-pass handling, after mod-arena and IsC decisions, immediately before the real RAM store. Scratchpad, MMIO, mod arenas, cache-isolated writes and dropped stores do not notify it.
4. Notifies before the CoSim raw RAM XOR, while preserving CoSim hash dirtiness and kernel-bless side effects. This is explicit because the CoSim checkpoint can execute while render-pass mode is active, where routing only through `psx_write_byte` would still be intercepted.
5. Adds generation-zero boot-reset regression, actual `memory.c` + `render_pass_plan.c` active-pass store coverage, and a CoSim active-pass injection test.

**Verified test results in the pinned-source worktree:**

- `static_match_cache_test`: PASS, including generation-zero boot reset and explicit validation-cache invalidation.
- `psx_ram_runtime_map_test`: PASS against actual `memory.c`, `render_pass_plan.c`, DMA and savestate paths (2 MiB and 8 MiB geometry).
- `render_pass_plan_test`: PASS.
- `cosim_overlay_write_test`: PASS, linking actual `cosim_state.c` and the real memory observer while render-pass mode is active.
- `isc_store_test`: PASS.
- `pgxp_untracked_store_test`: PASS.
- Python guards `test_render_pass_guards.py`, `test_raw_ram_writers.py` (542 files scanned, 15 raw guest-RAM write statements) and `test_memory_debug_trace_guard.py`: PASS; relevant Python files also pass `py_compile`.
- GCC AddressSanitizer + UndefinedBehaviorSanitizer runs: PASS for static-match cache, RAM-map/savestate/render-pass integration, CoSim active-pass injection and IsC store test.

**Scope limits:** these are focused runtime-component tests compiled and linked from the pinned source export, not the complete emulator executable. A complete CMake runtime build/link, end-to-end live game test and boot from a full disc image remain outstanding. The patch is local and reproducible; EsVb's submodule pointer remains unchanged at the pin above. Keep the interpreter fallback enabled.

Next: validate the patch in a complete PSXRecomp checkout/build environment, including the supported root runtime CMake/link path. Only after that, publish/integrate the patch in a dedicated external branch and deliberately decide whether to update the submodule pin.


## 2026-12-19 — Full pinned CMake and standalone runtime link passed

The pinned runtime patch is now verified in a complete PSXRecomp checkout by GitHub Actions, not only in the local source-export harness.

- Exact PSXRecomp source pin: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; workflow verified the checkout SHA before applying the patch.
- Latest patch artifact SHA-256: `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5` (13 files, 267 insertions / 24 deletions). This supersedes the earlier local-only patch SHA `4a91283e...`; it includes explicit C11 compile features for the RAM-map, IsC and PGXP test targets that build `dma.c`.
- Complete runtime CMake configure passed with the default SDL3 backend, Vulkan/OpenXR disabled, and debug tooling off.
- All six selected production-linked runtime regression targets built and linked:
  `static_match_cache_test`, `psx_ram_runtime_map_test`, `render_pass_plan_test`, `cosim_overlay_write_test`, `isc_store_test`, `pgxp_untracked_store_test`.
- CTest result: **6/6 PASS**, total 0.17 seconds. The RAM-map target linked actual `memory.c`, `render_pass_plan.c`, DMA and savestate integration; CoSim test linked actual `cosim_state.c` and the observer path.
- The full framework standalone target `psx-runtime` also built and linked successfully under SDL3. The final build log reports `[668/669] Linking CXX executable PSXRecomp`, then stages the icon and bundled OpenBIOS files.
- Successful workflow: [GitHub Actions run 50499614068](https://github.com/metastigma-translations/EsVb/actions/runs/50499614068), commit `018cfece648d1969ffad1f253d57a2b894de713f` on the temporary validation branch.
- The two earlier full-build attempts exposed test/build-host configuration issues, not the overlay patch: test targets needed explicit C11 because `dma.c` uses `timespec_get`; standalone SDL3 configure needed `libxtst-dev`; forcing SDL2 hit an SDL3-only return-value use in `main.cpp`. The final default-SDL3 run passed after correcting the test standard and CI packages/backend.

**Scope limit:** this proves the patched pinned framework runtime configures, its six real runtime regression executables link and pass, and the standalone PSXRecomp runtime executable links. It does **not** link the EsVb-generated main EXE + four generated overlay C units into a game executable, boot a game, or validate gameplay from a full BIN/CUE disc image. No runtime patch has been applied to EsVb's submodule; the pin remains unchanged. Keep interpreter fallback enabled.

**Patch contents** remain as listed above: boot-reset cache invalidation; an explicit observer for writes diverted through an active render pass; CoSim raw XOR observer; no RenderPassStoreTarget ABI change; no codegen-hash input change.

Next: publish the verified patch as a dedicated branch/PR against the pinned PSXRecomp source, if repository permissions allow. Keep the EsVb submodule pin unchanged until that upstream patch is reviewable; then treat any pin update as a separate reviewable change. After upstream integration, run the EsVb-specific generated main/overlay C link and boot validation.


### Reproducible patch artifact archived in this repository

The exact compressed/base64 patch used by the successful pinned-source CI validation is now stored at:

- `patches/upstream/psxrecomp-overlay-validation-fix.patch.gz.b64`
- Target source: PSXRecomp exact pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
- Decompressed patch SHA-256: `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`.
- CI validation: run [50499614068](https://github.com/metastigma-translations/EsVb/actions/runs/50499614068), successful complete runtime CMake configure, six selected production-linked tests (6/6) and standalone runtime link.

From a checkout containing the PSXRecomp submodule, decode and verify/apply it with Git Bash or WSL:

```sh
base64 --decode patches/upstream/psxrecomp-overlay-validation-fix.patch.gz.b64 | gzip -dc > /tmp/psxrecomp-overlay-validation-fix.patch
sha256sum /tmp/psxrecomp-overlay-validation-fix.patch
git -C psxrecomp apply --check /tmp/psxrecomp-overlay-validation-fix.patch
git -C psxrecomp apply /tmp/psxrecomp-overlay-validation-fix.patch
git -C psxrecomp diff --check
```

This is a portable patch artifact only; it is not applied to EsVb's submodule and does not change the pinned submodule commit. The connected GitHub account has read-only permission on `RetroPortingToolKit/psxrecomp`, so publishing a branch/PR upstream remains blocked until a writable fork or upstream permission is available.
