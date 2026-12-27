# Windows x64 full product build — 2026-12-26

## Result

**PASS — the complete Windows x64 product target was rebuilt from the current FMV feature branch.** This is a real PE32+ AMD64 GUI executable, not the Media Foundation provider test executable or a standalone PSXRecomp runtime.

| Artifact | Size | SHA-256 |
|---|---:|---|
| `EsVb.exe` | 55,017,984 bytes | `cf8b9c1135c50c8901e27986d84e1947a5da3bd65820548ac78aa5746f2cf052` |
| `EsVb-Windows-x64-FMV.zip` | 16,868,018 bytes | `b7d716bb429f099bfda9d3e5d9c9756cdf6d6f31d4a4b1199759cdb04a9c6981` |

The distributable ZIP has 43 entries, 14 bundled package manifests, and 42 SHA-256 entries. ZIP CRC, all package hashes, the executable bytes inside the ZIP, and the execution-manifest binary binding were checked after packaging.

## Source and build configuration

- EsVb branch: `feature/external-fmv-mp4`
- Source HEAD used for the build: `ae1b7f906446e1e95f5bb5f9821af92b4ff3f8ef`
- PR: #6 (Draft; not merged); `main` unchanged.
- PSXRecomp pin: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`
- recomp-ui pin: `027080943a8df2a54e3162dce42f722389a8aa29`
- retcomm-rbengine pin: `28a2a472986a7d692d0378a22e756b0936413507`
- Toolchain: LLVM-MinGW UCRT x86-64, Clang 24 nightly.
- Target: `psx-runtime`; Ninja completed 727/727 steps; final link exit code 0.
- `PSXRECOMP_REQUIRE_GAME_C=ON`, PGXP, Mods UI, Rewind, SDL3/OpenGL, and the Windows Media Foundation provider were included.
- 37 main generated-C shards + dispatcher and 4 static EPICA overlay shards + dispatcher were compiled.
- The build-local `EsVb.execution.json` was staged against the final binary using the pinned `release_stage.py stage-execution` tool. `stage-mods` verified 14 manifests (1 game-owned + 13 framework-owned) against the CMake-published catalog.
- PE headers report COFF-x86-64 / AMD64 and Windows GUI subsystem. Imports include Windows system libraries `MFPlat.dll` and `MFReadWrite.dll`, plus `OPENGL32.dll`; SDL3 is statically linked.

## Distribution

The package contains the fresh executable, matching execution sidecar and config, UI assets/fonts, OpenBIOS and license, original executable input used for code generation, launch BAT, and 14 bundled manifests. The proprietary generated C shards and original EPICA/XA payload files were not included.

The package README documents the optional external-FMV pack layout:

- `fmv_hd/liste.txt` lists pack subdirectories.
- Each pack directory contains a user-supplied `index.bin` (matching FMVHD003 stream/frame index) and `movie.mp4` (H.264 + AAC).
- This release does not provide a converter or index generator.

## Validation boundary

**Confirmed:** full Windows-target compile/link, PE architecture/subsystem, system imports, presence of the Media Foundation provider in the executable, generated main/overlay code compilation, PGXP/UI/Rewind compile flags, mod catalog staging, execution-sidecar binding, ZIP CRC and SHA-256 verification.

**Not claimed:** launching this exact new executable in a physical Windows desktop during this build session; testing real MP4 decoding, AAC delivery and A/V sync in the game; pause/skip/stop/save-restore FMV lifecycle; or capturing/producing a valid FMVHD003 index from the three original streams. Those require a Windows gameplay session and matching real index/media packs. An existing green provider compile is not an in-game playback test.

The local toolchain did not include Vulkan SDK headers/`glslc`; this configuration uses OpenGL as selected in `game.toml`, and Vulkan is not the selected renderer.



## 2026-12-26 — FMV index-capture instructions corrected

The initial distribution README incorrectly said the user must supply a pre-generated `index.bin` and implied an MP4 from another movie was unsuitable. The current executable already contains the opt-in native-scanout FMVHD003 recorder.

- Run `CAPTURE_FMV_INDEXES.bat`. It creates `fmv_hd\\captured`, sets `PSX_FMV_HD_CAPTURE_DIR`, then launches the normal `START_ESVB.bat`.
- Let a supported original cutscene finish. The recorder samples the original native frame, builds its 64×64 signature and records delivered guest LBA. It writes `FMVHD003_<SetLoc-start>_<generation>.index.bin` only after complete expected frame count and CD/DMA/MDEC drain.
- Supported original streams: SetLoc 55409 (1380 frames), 69209 (1380), and 83009 (584). Their full A/V end LBAs are respectively 69208, 83008 and 88848.
- Copy the appropriate generated capture file into a replacement pack as `index.bin`; place any user-selected H.264/AAC `movie.mp4` beside it. The MP4's picture may be completely different: the index is for recognizing the original game stream, then source frame ordinal selects the replacement MP4 frame.
- This replaces an existing FMV event only. It does not insert new game events. The video/audio timeline must cover the original stream; invalid/short AAC safely falls back to native XA.

New portable package with corrected Russian instructions and capture helper:
`EsVb-Windows-x64-FMV-INDEX-CAPTURE.zip`, SHA-256 `ed6afb2fd0da1cf8976432c4a2ad3bc08e084972d6fa9e16d05bd999ad3f18ca`.
The contained executable is byte-for-byte unchanged from the fully linked binary above.


## 2026-12-26 — Windows self-test packaging correction

The previous full-game ZIP did not include a user-runnable version of the production FMV writer regression. A separate CI artifact is now being added: `FMV-INDEX-WRITER-SELFTEST-WINDOWS-X64.zip`. It contains `FMV_INDEX_WRITER_TEST.exe` and `TEST_FMV_INDEX_WRITER.bat`; it verifies the three source-range writer/finalization cases with synthetic frames and does not launch the game. It is not a replacement for the complete EsVb game executable and does not generate authentic disc indexes.


## 2026-12-26 — indexless STELLA support is a newer source change, not in this old binary

The previously packaged binary listed above was built from source HEAD `ae1b7f9`; it predates the indexless SetLoc/LBA mapper. Do not expect that existing ZIP to accept a pack without `index.bin`.

The feature branch now adds a built-in map for the three original STELLA sources. The intended pack format is `fmv_hd\\liste.txt` with numeric folder names `55409`, `69209`, `83009`; each folder contains only `movie.mp4`. No capture BAT or signature `index.bin` is needed for those streams. The runtime uses the tagged MDEC source interval to derive the zero-based frame ordinal. A new complete Windows product build and real Windows playback validation are still required before publishing a replacement game ZIP.

## 2026-12-26 — indexless STELLA MP4 runtime implemented and CI-verified

**Purpose:** remove the user-generated `index.bin` requirement for the three original STELLA cutscenes. This is runtime work, not the standalone writer self-test.

### Implemented
- The built-in pack names are the actual SetLoc starts: `55409`, `69209`, `83009`.
- A listed pack folder contains only `movie.mp4`; the external MP4 is prepared by the Windows Media Foundation provider. No `index.bin`, signature extraction, capture BAT, or endgame capture is required.
- The presenter publishes the most recent consumed colour-MDEC source provenance regardless of whether `PSX_FMV_HD_CAPTURE_DIR` is set.
- For a verified built-in stream, the source MDEC interval maps directly to MP4 ordinal: `(source_first_lba - SetLoc) / 10`, with alignment, stream-boundary, and source-interval checks. The indexless branch bypasses signature-array access.
- The indexless movie uses the existing MP4 video worker and the exact XA audio-sector callback. Audio remains keyed by original SetLoc/LBA; failed/missing AAC retains native XA.
- The signature/FMVHD003 path remains available for custom legacy packs.

### Source evidence
- Original raw-sector manifest: 3,344 complete frames over A/V spans 55409–69208 (1,380), 69209–83008 (1,380), 83009–88848 (584).
- For every frame in the three original sequences, first MDEC LBA = SetLoc + 10 × zero-based frame ordinal; packet fragments stay in that ten-sector cell.
- MP4 presentation rate in the built-in header: 15/2 fps.

### Verified CI on current feature source
- EsVb head: `c68c6ba4806b480548352e4b78cf5c2b0d69025c`; PR #6 remains Draft; `main` unchanged.
- Linux runtime run `51965924909`, job `160669546709`: PASS. The patch app-locator tests passed, exact PSXRecomp pin and both runtime patches verified, production-linked runtime regression targets built and ran; CTest reported 10/10 passed including `gpu_fmv_hd_test`; standalone PSX runtime linked.
- Windows Media Foundation run `51966295627`, job `160670693846`: PASS. Exact runtime patch applied; Media Foundation provider and Windows compile harness compiled/linked; Windows self-test built and the artifact step succeeded.
- Windows link-harness stub for `gpu_fmv_hd_get_stella_stream_info` is test-only. Production implementation is compiled in the `gpu_fmv_hd.c` test target and linked into the actual game target through the upstream patch.

### Exact user pack layout
```text
fmv_hd/
  liste.txt       # 55409, 69209, 83009 (one per line)
  55409/movie.mp4
  69209/movie.mp4
  83009/movie.mp4
```

### Not yet delivered / still open
- The existing full Windows ZIP and its `EsVb.exe` were built from source HEAD `ae1b7f906446e1e95f5bb5f9821af92b4ff3f8ef`; they predate this indexless change. Do not instruct the user to put the no-index pack beside that old EXE.
- No new full EsVb Windows product EXE has yet been built or packaged from `c68c6ba`. This repo does not contain the generated game-C shards or original PS-X EXE input; those remain in the user's Library/package and must not be added to public Git. The present environment has no Windows cross toolchain. CI green on the runtime harness is not a full game product build or an in-game playback test.
- Next: build the full product using the user's existing local game input and Windows toolchain without committing that input; then verify the new EXE's embedded Media Foundation provider and exercise one reachable real cutscene plus AAC delivery. Only then publish the replacement game ZIP.

## 2026-12-26 — local Windows full-product build helper prepared

- Helper package: `INDEXLESS-STELLA-WINDOWS-BUILD-HELPER.zip`, SHA-256 `10f8a0ee328a8953253c92b12dfa4de2c5cafda516539de062b62eef6694b849`.
- Extract its three files directly into the existing `EsVb-Windows-x64` package folder (the folder containing `EsVb.exe` and `inputs/SLPS_014.65`), then run `BUILD_INDEXLESS_STELLA_WINDOWS.bat`.
- The script checks the packaged PS-X EXE against the expected SHA-256, validates the CUE and every FILE track, clones the current feature branch and recursive pinned submodules, keeps the original game input local/ignored, runs the pinned `psxrecomp_cli.py generate` and `rebuild` commands, verifies an AMD64 PE, stages execution metadata and Mods, updates the local portable folder, and creates `EsVb-Windows-x64-FMV-INDEXLESS.zip` without CUE/BIN disc sources.
- Default CUE path: `PackageRoot/Epica_Stella_(Japan).cue`; pass `-DiscPath "full path"` to the BAT if it is elsewhere. Requires Git for Windows, Python 3.11+, GitHub access to the EsVb branch/submodules, and a valid CUE with its referenced tracks.
- This helper is a **local builder**, not a prebuilt product EXE. It has not been executed on the user's Windows machine in this session. The old shipped `EsVb.exe` remains index-dependent until this local full-product build succeeds and is installed.
- Latest source CI at head `4d27a9fac7b76a13a581f1f9d2b3d1a90428e299`: Linux run `51967056551` PASS (runtime tests/build/link); Windows run `51967056560` PASS (Media Foundation provider compile/link). Neither run builds the complete proprietary game target because the game PS-X EXE input is intentionally absent from public Git.

## 2026-12-26 — indexless source-tracking activation-order correction

The first local INDEXLESS product build had the expected executable hash, correct pack paths and valid `liste.txt`, but the game still presented native disc video. Source inspection found a runtime wiring defect:

- `gpu_fmv_hd` accepts a built-in indexless replacement only when the current colour-MDEC decode carries a verified CD-sector provenance range.
- The DMA3-to-RAM and RAM-to-MDEC tags were allocated only when `PSX_FMV_HD_CAPTURE_DIR` was set. That variable is intentionally absent during ordinary indexless playback, because authentic index capture is not required.
- Mod activation runs before `memory_init()`. Therefore the external-FMV preload must request source tracking during activation, and `memory_init()` must preserve that request instead of replacing it with the optional capture-directory setting.

The runtime correction now requests the provenance sidecar only after at least one built-in indexless MP4 pack is successfully prepared. `memory_init()` preserves that request. The optional writer still creates FMVHD003 files only when `PSX_FMV_HD_CAPTURE_DIR` is set; normal indexless playback does not enable the writer or require a capture BAT.

Windows provider compile/link, pinned Linux runtime regressions, and a fresh full-product rebuild remain validation gates. The previously built local EXE cannot contain this correction and should not be retested as a code-fix build.


## 2026-12-27 — SetLoc/LBA correction and exact-head CI PASS

**Verified code checkpoint:** `9adc2f7098f4b8c822b5006352fe8ab7650e0048` on `feature/external-fmv-mp4`; PR #6 remains Draft; `main` unchanged.

### Confirmed correction
- Runtime distinguishes the game's pre-roll SetLoc from the first A/V payload sector: 55408 → 55409, 69208 → 69209, and 83008 → 83009.
- Frame ordinal calculation remains based on the actual colour-MDEC source LBA, not the pre-roll SetLoc.
- The GPU regression fixture now uses the real runtime identity values: SetLoc in `source.stream_lba` and `timeline.stream_lba`, while `source.first_lba/last_lba` remain the actual MDEC source interval. This fixes two stale fixture assumptions without weakening source-LBA checks.
- Three opt-in GPU trace lines use normal newline escapes again.

### CI on exact code head
- Linux Actions run [52009579835](https://github.com/metastigma-translations/EsVb/actions/runs/52009579835), job [160808551735](https://github.com/metastigma-translations/EsVb/actions/runs/52009579835/job/160808551735): **PASS**. Exact pinned PSXRecomp revision confirmed; patch applicators and CMake hooks passed; production-linked targets built; CTest **10/10 passed**, including `gpu_fmv_hd_test`; standalone `PSXRecomp` executable linked.
- Windows Actions run [52009579941](https://github.com/metastigma-translations/EsVb/actions/runs/52009579941), job [160808553113](https://github.com/metastigma-translations/EsVb/actions/runs/52009579941/job/160808553113): **PASS**. Exact external-FMV patch applied; Media Foundation provider compiled/linked; Windows self-test printed `PASS FMV bounds, lifecycle, guest timeline and external audio sectors`; artifact ID `17936161421` uploaded. This is a synthetic provider/writer regression, not the full game EXE or an in-game playback test.

### Remaining acceptance gate — local full-product build
- The public repository intentionally does not contain the user's original PS-X EXE input, generated game-C shards, or local disc/CUE/BIN inputs. The GitHub CI jobs therefore validate runtime integration but cannot produce the complete user-specific Windows product.
- A prior full-product helper reached the fresh clone's `psxrecomp_cli.py generate` step, but its diagnostic rerun was entered out of order and did not execute. The latest one-line diagnostic command was provided; no output from that command has been received in this checkpoint. Do not claim that product generation/build succeeded.
- Local inputs and the existing package remain untouched. Do not replace the old EXE until a fresh full build, AMD64 PE verification, execution-manifest binding, and ZIP hash/CRC checks succeed.
- Next: resume from the existing local fresh source root and retrieve the actual `generate` log/exit code, then continue the same clean build only after generation succeeds. After installing the new EXE, run `tools/fmv/TRACE_FMV_PLAYBACK.bat` on one reachable cutscene and inspect `fmv_hd/fmv_runtime_trace.log` for external-frame selection and AAC sector delivery.


## 2026-12-27 — three-stream indexless lookup and AAC diagnostics

**Latest source checkpoint:** `7e5d31f062fefe0c1f990412a25018a3de07da37` on `feature/external-fmv-mp4`; PR #6 remains Draft; `main` unchanged.

### Three-stream GPU lookup regression
- Expanded the fake-provider `gpu_fmv_hd_test` so it creates all three numbered packs without `index.bin` and drives the real `gpu_fmv_hd_lookup()` path.
- Confirmed lookup for first frame of SetLoc 55408 → source stream 55409; first frame of SetLoc 69208 → source stream 69209; and final frame 583 of SetLoc 83008 → source stream 83009, using final valid MDEC source sectors 88839–88847 (not the XA end sector 88848).
- Added per-stream first AAC-sector mapping assertions. The test deliberately contains no `index.bin` for these built-in STELLA folders.
- Commit `22e01903a0270eb40881aa678fa523c123b34e32`: Linux runtime CI **PASS**, CTest **10/10 passed**, including `gpu_fmv_hd_test`; standalone runtime linked. Windows Media Foundation compile/link and synthetic self-test **PASS**. Linux run [52011697304](https://github.com/metastigma-translations/EsVb/actions/runs/52011697304), Windows run [52011697308](https://github.com/metastigma-translations/EsVb/actions/runs/52011697308).

### AAC failure diagnostics
- Added precise failure-stage, HRESULT, decoded PCM frame count versus expected frame count, read-iteration count, and end-of-stream state to `PSX_FMV_HD_TRACE=1` output.
- Distinguishes source-reader open, audio-stream selection, PCM output negotiation, sample read, sample-buffer conversion/lock, block alignment, overflow, and short-at-EOS/short-before-EOS failures.
- The 44.1 kHz stereo S16 output, 4704 frames per XA sector, audio mapping, short-stream threshold, encoder-padding trim, and native XA fallback are unchanged.
- Commits `ab084459`, `7f6030f`, `8d259a1`, `7e5d31f`. An intermediate Linux safety-test failure on `8d259a1` was only a diagnostic label mismatch (`iterations` vs `read_iterations`); fixed in `7e5d31f`.

### CI on latest checkpoint
- Windows run [52012236719](https://github.com/metastigma-translations/EsVb/actions/runs/52012236719): **PASS** for Media Foundation compile/link, runnable FMV self-test package and artifact upload.
- Linux run [52012236718](https://github.com/metastigma-translations/EsVb/actions/runs/52012236718), job [160817065856](https://github.com/metastigma-translations/EsVb/actions/runs/52012236718/job/160817065856): **PASS** on this AAC-diagnostic checkpoint. Python safety suite, exact PSXRecomp pin, runtime patch application, CMake configuration, production-linked runtime target build, CTest **10/10** (including `gpu_fmv_hd_test`) and standalone `psx-runtime` link all succeeded.
- Windows run [52012236719](https://github.com/metastigma-translations/EsVb/actions/runs/52012236719), job [160817065492](https://github.com/metastigma-translations/EsVb/actions/runs/52012236719/job/160817065492): **PASS**. Media Foundation provider compiled/linked; synthetic self-test printed `PASS FMV bounds, lifecycle, guest timeline and external audio sectors`; artifact [FMV-INDEX-WRITER-SELFTEST-WINDOWS-X64.zip](https://github.com/metastigma-translations/EsVb/actions/runs/52012236719/artifacts/17936677270) uploaded (artifact ID `17936677270`, SHA-256 `c71e4b8f89f44435e2a83d38224fdc059c7040e28b6e61d926d885852e528daf`). This artifact is a synthetic self-test, not a full EsVb game EXE or proof of in-game playback.
- Prior three-stream regression run [52011697304](https://github.com/metastigma-translations/EsVb/actions/runs/52011697304) at commit `22e0190` also passed both Linux and Windows checks.

### Acceptance boundary
- These are runtime regression and provider compile/self-test results, not a complete proprietary game build or actual in-game MP4 playback proof.
- Full product build remains on the user's Windows machine with its existing local PS-X EXE, generated game C shards and CUE/BIN. No local paths, media files, or EXE were modified here.
- Next runtime acceptance after the user's rebuilt product: inspect the new AAC trace stage/HRESULT/decoded frame count for each MP4 and confirm the first external video frame is selected at source MDEC LBA 55409, with XA used only when AAC is not ready.


## 2026-12-27 — current-branch existing-cache update helper supersedes older helper packages

The latest helper package is now the four-file `EsVb-Windows-Update-Helper-LATEST.zip`, maintained under `tools/windows-update-helper/`. Extract it beside `EsVb.exe`, place `Epica_Stella_(Japan).cue` and every `FILE` track beside the BAT files, then run `BUILD_ESVB_WITH_EXISTING_CACHE.bat`. It fetches the latest `feature/external-fmv-mp4` HEAD at run time (requiring the repeat-configure migration fix `e189a1f` or later) and reuses the already-configured `build-indexless-win64` cache. The older helper package pins a historical commit and is superseded.
