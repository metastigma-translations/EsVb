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

