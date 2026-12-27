# Windows generation/build helper fixes — 2026-12-27

This checkpoint records the Windows helper repair for `feature/external-fmv-mp4`.
The helper source is versioned under `tools/windows-build-helper/`; the ZIP is a
reproducible convenience package, not the only copy of the changes.

## CUE/BIN symlinks and staging

- `extract_iso_file.py` keeps the lexical CUE path (`abspath`, not `resolve`) so
a CUE symlink in the portable folder does not redirect relative `FILE` records
  to the source computer's physical path.
- Both the PowerShell CUE validator and the ISO extractor prefer sibling BIN
  files/symlinks in the portable folder. For legacy absolute `FILE` entries,
  they rebind to a sibling symlink with the same basename when present.
- PSXRecomp receives a small CUE shim inside the source checkout. Its `FILE`
  entries point to the original BIN paths/symlinks beside the BAT files.
- No BIN file is copied or hardlinked. The old staged-file size comparison is
  removed; opening the linked target is the validation, avoiding `Get-Item`
  reparse-point length errors and large duplicate disc images.

## FMV folder layout

Before Python, Git, toolchain, CUE staging, or generation can fail in Build mode,
the helper creates the executable-side `fmv_hd` root and the three built-in
folders `55409`, `69209`, `83009`. It creates `liste.txt` when absent and appends
missing built-in IDs to an existing list without deleting custom entries. It
never overwrites existing movies or user list content. The external-FMV runtime
contract for these three built-in streams is `fmv_hd/<SetLoc>/movie.mp4`.

## Vulkan

- `game.toml` sets `offer_vulkan = true` while retaining `renderer = "opengl"`.
  This exposes Vulkan as a selectable backend without changing the existing
  default before the title's Vulkan visuals have been validated.
- The build helper obtains the official LunarG Vulkan SDK 1.4.370.0 Windows x64
  installer, verifies its published SHA-256, installs it under the current
  user's LocalAppData with `copy_only=1`, and sets `VULKAN_SDK`/`PATH` only in the
  helper process. The supported `copy_only=1` mode avoids admin/UAC and system
  PATH changes; LunarG may still leave installer-maintenance metadata in the
  registry.
- CMake receives `-DPSX_ENABLE_VULKAN=ON`. The build is accepted only when the
  CMake cache confirms the option and a non-empty `vk_shaders_spv.h` was
  generated. Missing SDK pieces therefore cannot silently pass as a Vulkan
  build.
- The SDK contains headers and shader tools, not the GPU vendor's Vulkan ICD.
  Real device/driver rendering is still an in-game validation step.

## Other retained build fixes

- Static EPICA overlays are compiled with `--force` after fresh capture JSON is
  written.
- The diagnostic `g_players[1]` access is guarded for `PSX_MAX_PLAYERS > 1`.
- TinyCC mirror fallback may relax TLS verification only as a transport
  fallback; the archive is accepted only with its pinned SHA-256.
- Existing EXE backup, user `game.toml`, saves, Mods state, installed Mods,
  FMV movie files and original disc links remain preserved.

## Verification boundary for this checkpoint

Executed locally:

- Python syntax compilation for `extract_iso_file.py`.
- Synthetic symlink tests with a CUE symlink and BIN symlink in a package folder,
  including a legacy absolute `FILE` reference; both resolved through the local
  BIN symlink.
- TOML parse of `game.toml` and checks for `offer_vulkan = true` while retaining
  OpenGL as the default.
- Static assertions for overlay `--force`, Vulkan cache/SPIR-V verification,
  P2 bounds guard, FMV directory IDs and the absence of the old staging
  copy/size-mismatch path.

A PowerShell host and a Windows toolchain are not available in the authoring
container. Therefore the `.ps1` has not been executed here, and this checkpoint
does not claim a full Windows product build or real Vulkan-driver gameplay test.

## 2026-12-27 — Portable EXE loadability and runtime DLL closure

- The latest Windows build log linked `EsVb.exe` and installed it, but the
  installer copied only the EXE, execution sidecar, bundled Mods, and selected
  runtime asset directories. It did not enumerate/copy imported runtime DLLs.
- The same log reported `using prebuilt/system SDL3`. Depending on the imported
  SDL3 target selected by the toolchain, this can mean a shared `SDL3.dll`;
  a successful link does not prove that the DLL is beside the portable EXE.
- The Windows build now invokes an always-run
  `esvb-stage-runtime-dependencies` target. It evaluates
  `$<TARGET_RUNTIME_DLLS:psx-runtime>`, copies non-system runtime DLLs beside
  the build output, and writes `runtime-dependencies.txt`. An empty manifest
  is explicit evidence that the selected target has static linkage.
- The installer validates every manifest entry, backs up conflicting DLLs,
  installs the DLLs beside `EsVb.exe`, and records the dependency list in
  `BUILD_SOURCE_REVISION.txt`.
- Before replacing the existing portable executable, it runs the exact EXE +
  DLL set from an isolated temporary folder with `--help --headless`. The
  pinned runtime handles this flag before SDL/window creation, while Windows
  still has to load the EXE and its imported DLLs. A missing dependency now
  stops installation before the old EXE is replaced.
- This smoke test verifies Windows loader/startup and CLI dispatch, not
  successful graphics-device creation or full gameplay. Those remain runtime
  validation steps.
