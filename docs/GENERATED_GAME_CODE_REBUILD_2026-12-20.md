# Reproducing the EsVb generated-C inputs — 2026-12-20

## Recovered source artifact

The earlier Actions input artifact was retrieved again:

- Workflow run: 50512781207
- Artifact ID: 17319557052
- Downloaded ZIP SHA-256: 9b78f3164c411fde37960f43681c4483c9134c0fe19f93245e268448ed127f05

The downloaded bytes match the SHA-256 already recorded in the handoff. The ZIP contains esvb-native-port-source.tar.gz. This archive contains the EsVb project snapshot and a full PSXRecomp source checkout, but no original EsVb game-generated C shards or overlay static C. Its generated/ entries are the framework OpenBIOS backend only. The original source inputs and generated game C therefore still need to be restored/reproduced separately.

## Exact PSXRecomp source verification

The recovered PSXRecomp source was compared against Git blob IDs at required pin b55dd44151ba76cc5c2d8ba8ee32cec34e527300:

| File | Expected Git blob | Recovered checkout blob |
|---|---|---|
| runtime/runtime.cmake | a2955ae0b75d3ab655085c0eff46e25f23158c59 | a2955ae0b75d3ab655085c0eff46e25f23158c59 |
| recompiler/CMakeLists.txt | 5ce4a55044572d51c31f8151338c3a1d24219d26 | 5ce4a55044572d51c31f8151338c3a1d24219d26 |
| runtime/CMakeLists.txt | 550b0ee0c2eab9676f4a04d01f64fbc487993073 | 550b0ee0c2eab9676f4a04d01f64fbc487993073 |
| runtime/src/overlay_loader.c | 32446a458a180f5d879777c8ec63dced84b8ee2c | 32446a458a180f5d879777c8ec63dced84b8ee2c |
| runtime/src/memory.c | 6c9184ea0c07cc899bcfed84d5e2a6b39c00b1f3 | 6c9184ea0c07cc899bcfed84d5e2a6b39c00b1f3 |

All five comparisons match exactly, validating the recovered source snapshot against the required pin.

## Original input restoration and regeneration

The user's Library archive was restored to a private local worktree. The three inputs used by the port preparation have the exact previously recorded hashes:

| Input | SHA-256 |
|---|---|
| inputs/SLPS_014.65 | c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a |
| inputs/EPICA.BIN | cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e |
| inputs/SYSTEM.CNF | fd8824d670a3d4585ef027e048e09286404903e8133268c2f34af34d10214bc8 |

Re-ran the committed preparation scripts:

1. tools/port/generate_seeds.py — emitted 664 unique seeds (663 in-range direct JAL targets plus the EXE entry point).
2. tools/port/extract_epica_overlays.py — extracted four SHA-verified code images at shared guest base 0x8006BDB8 from an EPICA directory with 702 active payloads, one zero-size terminal entry, and 65 empty slots.
3. tools/port/analyze_epica_overlay_loads.py — validated 21 overlay-loader calls and emitted 17 image-specific roots (16 confirmed roots and one Resource-1 candidate).
4. tools/port/prepare_epica_overlay_captures.py — emitted the four static-overlay input manifests with root counts [6, 2, 2, 7] (17 total). These are instruction-backed static seeds, not runtime-observed PCs.

The original input files, extracted overlay payloads, synthetic analysis EXEs, manifests, seeds, compiler outputs, and generated game C remain local-only; none were uploaded to this documentation commit.

## Current state / next work

The PSXRecomp recompiler CMake configuration succeeded in the recovered source tree. Its 769-step Release build has started but was still running when this checkpoint was written. No recompiler executable, generated main game C, generated four overlay C sources, or EsVb root runtime link is claimed yet.

Next steps:
1. Complete the recompiler build and run its own CTest suite.
2. Generate the 1,316-function main EXE translation and four independent EPICA static-overlay variants with the pinned CLI.
3. Syntax-check and object-compile all generated C units, verifying all expected shards and overlay manifests.
4. Apply the validated overlay-cache correction in a working copy of the exact pin, then configure the EsVb root runtime and link the actual generated game C.
5. Keep the final Windows/gameplay validation boundary explicit; a complete sector-accurate disc image is still required for gameplay boot.

No game input, translation, font bitmap, texture, original executable, or EPICA payload was modified.


## 2026-12-20 — Main EXE and all four EPICA variants regenerated from original inputs

### Recompiler build
- The pinned PSXRecomp recompiler targets `psxrecomp-game`, `psxrecomp-bios`, and `psxrecomp-toml` built successfully from the recovered exact-pin source checkout (Release/Ninja, GCC).
- Recompiler codegen hash: `68ad6057`.

### Main executable translation
- Ran `psxrecomp/recompiler/build/psxrecomp-game --config game.toml --project-root psxrecomp` against original `inputs/SLPS_014.65`.
- **Confirmed:** 1,316 functions, 32,866 basic blocks, 1,023 loops, 1,373,397 lines of C.
- **Confirmed:** 37 `SLPS_014.65_full_NN.c` shards, shared decls header, 1,316-entry dispatcher, and the `SLPS_014.65_full.ranges` code-range manifest were emitted.
- Command exit code: 0.

### Four fixed-base EPICA code images
- Recreated the four-record v3 capture input with `tools/port/prepare_epica_overlay_captures.py` from the exact-hash original EXE/EPICA payloads.
- Ran the pinned `psxrecomp/tools/compile_overlays.py --static` pipeline on all four images at guest base `0x8006BDB8`.
- **PASS:** 4 built, 0 skipped, 0 failed; 18,058 exact function identities; 17 static-discovery roots [6, 2, 2, 7]; 17,534 static universal CPS resume wrappers; no unsupported instruction TODOs or unknown/bad targets reported for the per-image recompile summaries.
- **Confirmed output:** `generated/overlays/overlays_static.c` dispatcher plus four split C translation units `overlays_static_0000.c` through `overlays_static_0003.c`.
- Overlay pipeline exit code: 0.

### Important boundary
These results regenerate game-specific C from original binary inputs; they do not prove the generated units are linked into a fresh root game executable. That is the next step. The private generated C and proprietary original inputs remain local-only and are not committed.


## 2026-12-20 — Verified local Windows rebuild-input package

- Located the Library package `EsVb-Windows-Rebuild-Inputs.zip` and extracted it into a private local worktree; the archive CRC test passed.
- Archive SHA-256: `afeb3f2a19c00c7175131afd71b4db5dac93bb1b17807dd928e8e1dba470524e`.
- The package's SHA-256 manifest contains 46 entries: all 46 files matched, with no missing files or mismatches.
- The package contains 43 generated C translation units: 37 main full-C shards, the main dispatcher, the static-overlay dispatcher and four per-image overlay shards. It also includes the declarations header and ranges manifest.
- Original input comparison against `Epica Stella (Japan).zip`: `SLPS_014.65` matches SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`; `EPICA.BIN` matches `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; `SYSTEM.CNF` matches `fd8824d670a3d4585ef027e048e09286404903e8133268c2f34af34d10214bc8`.
- **Privacy boundary:** original game binaries, generated game C and local build inputs remain in the private worktree and are not committed or uploaded to the public repository.
- **Next:** restore these files into the local build tree, initialize the exact recursive submodules and pinned dependency sources, then run EsVb root configure/build with the overlay hook enabled. The successful standalone PSXRecomp CI run is not a substitute for this game-target link.


## 2026-12-20 — Rebuild source/toolchain audit

- The complete generated-C and original-input package remains verified separately as recorded above.
- Retrieved the prior `esvb-native-port-source` Actions artifact (ID 17319557052; SHA-256 `9b78f3164c411fde37960f43681c4483c9134c0fe19f93245e268448ed127f05`). It supplies a PSXRecomp file snapshot but no Git metadata or recursive UI/Rewind submodules. Five critical PSXRecomp files were previously checked against Git blob IDs at the required pin; this does not turn the export into a complete Git checkout.
- Retrieved LLVM-MinGW artifact 17310055600 (SHA-256 `1f552e0854992fb50b8e9402d1b4fd96cfc264808ae828bac9ab4d6cdcd215f9`); toolchain is Nightly 2026-12-19 with LLVM commit `3a4d2c195d1cb0c2c0096103ac5f68f42cdc1b3f` and mingw-w64 commit `d3ebccee8801867aaeb0fe8c0e813945392718e1`.
- **Current local blocker:** source export lacks root `.gitmodules` and `.git`, the `recomp-ui` submodule is absent, and nested `psxrecomp/lib/retcomm-rbengine` is empty. A complete recursive checkout is still required for the exact-pin applicator and full-feature UI/Rewind build; do not remove the strict checks or disable those features.
- The updated PR's green Actions run performs the recursive checkout on GitHub and validates the correction plus standalone runtime. It is not the EsVb root game build.


## 2026-12-20 — Restored private generated-C package linked into full Windows game target

- Restored the previously hash-verified generated inputs locally (46/46 manifest entries matched): 37 main full-C shards, main dispatcher, static overlay dispatcher and four static overlay image shards, plus the required headers/ranges files and original PS-X EXE input.
- Combined them with the exact recursive checkout, SDL3 3.4.10 source, pinned libwebp source and LLVM-MinGW UCRT x86-64 toolchain. Original EXE/EPICA/SYSTEM.CNF hashes were independently checked against the Japanese source ZIP.
- Root configure and link now pass on the Windows target with all private generated C present. The `psx-runtime` target compiled all 37 main shards and all four EPICA static overlay shards and linked the 54,901,248-byte PE32+ executable (SHA-256 `3a8be9023cc1dbee97cb3809a41cb66006c17ef68d41a240871017c15b4ef633`).
- No original game input or generated C was added to Git or Actions artifacts. The public branch contains only source tooling, patch archive, workflow and documentation.
- A portable ZIP was produced locally from the verified distribution, replacing the executable and game config and retaining assets, BIOS/license, launcher, input EXE and 13 bundled manifests; ZIP SHA-256 `a1a5a2295991c1c7b77941c2eb94785825fcb73802bc34fe610f68119074f06e`.
- Runtime boundary remains: PE not launched on Windows; no real disc image/CUE available for boot or gameplay. The separate `g_players[1]` debug-JSON warning with `PSX_MAX_PLAYERS=1` remains unfixed.

- Final portable package includes the matching `EsVb.execution.json` sidecar (SHA-256 `e210fdf5ede2b99937869e534c684eecf527714ee6db2631bc620b29ad15fda8`); final archive contains 39 files and 13 bundled manifests, CRC verified. Final ZIP SHA-256: `a1a5a2295991c1c7b77941c2eb94785825fcb73802bc34fe610f68119074f06e`.
