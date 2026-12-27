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


## 2026-12-27 — Vulkan startup regression recovery

The first Vulkan-enabled portable build was not accepted as a working product. The log showed a successful link, but the prior `--help --headless` check returned before SDL initialization and therefore did not test a window or renderer.

Source inspection of the pinned runtime found an unsafe fallback: selecting renderer value 2 creates the SDL window with `SDL_WINDOW_VULKAN`; if `vk_renderer_init_context` fails, the code switches the GPU facade to software but leaves that Vulkan window flag in place, after which the normal SDL renderer path attempts to create a non-Vulkan renderer on that window. This does not establish that every failed launch has this cause, but it is a confirmed defect in the fallback path.

The recovery build therefore:

- configures `PSX_ENABLE_VULKAN=OFF` and writes `offer_vulkan = false` to the portable `game.toml`;
- relies on the pinned runtime's compile-time guard to convert a saved Vulkan renderer selection to OpenGL before SDL window creation;
- parses the actual PE import tables in PowerShell, stages the transitive non-system AMD64 DLL closure, and fails before replacing the installed EXE when an import cannot be resolved;
- runs the CLI loader test with PATH restricted to the portable folder and Windows system directories, so SDK/toolchain DLLs cannot mask a missing package dependency.

The four-file replacement ZIP keeps both BAT files and `extract_iso_file.py` unchanged. The CUE and BIN tracks remain beside the BAT files and are not rewritten. This recovery configuration deliberately disables Vulkan; re-enabling it requires a separate fix for window fallback and a real SDL/window/GPU test.

**Verification boundary:** the helper and ZIP were statically inspected and the ZIP was checked to contain exactly the four root files. PowerShell was not executed under Windows in the authoring environment, and no full SDL/window/gameplay test has been claimed. The helper's `--help --headless` test is a loader check only.


## 2026-12-27 — Duplicate [video] table repair

The next launch trace reached `main()` and then failed while parsing the package `game.toml`: TOML reported `[video]` defined twice (lines 28 and 41). This is a configuration-format failure before SDL/window initialization, not a graphics-driver or Vulkan-loader failure.

The helper now merges every repeated top-level `[video]` table into the first one, preserving video keys (the last occurrence wins), forces `offer_vulkan = false` for the OpenGL recovery profile, and validates the resulting file with Python 3.11+ `tomllib` **before** copying the newly built EXE into GAME. The existing config is backed up before normalization. If TOML validation fails, installation stops before replacing the portable EXE.

The four-file replacement package keeps the two BAT files and `extract_iso_file.py` unchanged.


Recovery profile detail: the TOML normalizer also forces `renderer = "opengl"` (along with `offer_vulkan = false`), so the already-installed Vulkan-enabled executable is steered away from Vulkan for the immediate recovery attempt. The original configuration is backed up before repair.


## 2026-12-27 — repeat-CMake FMV migration before Controller Input

The user's next Windows configure passed the Overlay guard but stopped in
`ApplyExternalFMVPatch.cmake`. The external-FMV patcher reported all 31 FMV
targets as locally modified. This is the next guard in the same patch-stack
migration, not a CMake compiler failure.

Source inspection identified a layer-order mismatch: the previous FMV patch
recognizer required the complete Controller Input marker set, even though
`ApplyControllerInputPatch.cmake` runs only after the external-FMV CMake hook.
The FMV main-runtime hunk was therefore not accepted in the valid pre-controller
state, and the exact previous-patch upgrade was never reached.

The feature branch now:
- verifies the previous FMV `main.cpp` hunk with
  `git apply --reverse --check` before Controller Input is present;
- accepts the post-controller state only when the FMV entry points and the
  complete known Controller Input marker set are present;
- recognizes an already-installed current indexless FMV layer before
  Controller Input, while continuing exact reverse-checks for every
  non-semantic patch section;
- keeps the existing exact previous-patch SHA, four-file changed-section
  allow-list, rollback, CoSim hook and XA test-target checks;
- adds a CI migration scenario that starts from the pinned PSXRecomp revision,
  applies Overlay plus the archived previous FMV patch, upgrades it before the
  Controller layer, repeats the configure checks, then applies Controller.

**Current validation boundary:** source changes are committed to
`feature/external-fmv-mp4`; GitHub Actions has not yet returned a run for the
latest HEAD. The user's Windows configure has not yet been rerun with this
specific FMV-patcher correction. Do not clear the PSXRecomp checkout or build
cache. No local reset, clean, submodule update, CMake-cache deletion, or game
input modification is part of this repair.


## 2026-12-27 — preserve shared Overlay/FMV files during legacy migration

The next user log still stopped at the external-FMV CMake hook. Static review
of the old/new patch archives showed 31 identical target paths and only four
changed sections. Three other targets are shared with the pinned Overlay layer:
`runtime/src/memory.c`, `runtime/src/overlay_loader.c`, and
`runtime/tests/test_psx_ram_runtime_map.c`.

The previous migration implementation tried to reverse/reapply every FMV
section except `main.cpp`. That unnecessarily treated the three composite
Overlay + FMV files as standalone FMV-owned files. The migration now validates
the Overlay archive/reverse-check and the FMV additions in those files without
rewriting them. It reverse-checks the 23 unchanged non-overlapping sections and
updates only the four reviewed changed sections. Controller/Vulkan changes in
`main.cpp` remain untouched.

Additional regression tests check the pinned shared-path intersection,
preservation of an Overlay line while updating an FMV-only section, and the
exact four-file migration set. A pinned-submodule integration scenario is
present in the overlay/FMV GitHub Actions workflow. The patcher now includes
specific failure reasons when migration preconditions do not match.

**Not yet verified:** no CI result for the latest branch head and no subsequent
Windows configure output have been observed. Keep the existing PSXRecomp tree,
generated game C and CMake cache intact; do not use reset/clean as a workaround.


## 2026-12-27 — classify mixed legacy/current FMV semantic sections

The user's next Windows build run executed all 43 existing FMV/Vulkan
regression tests successfully, generated the main game C, and compiled all
four static EPICA overlay shards. CMake configuration then stopped in the
FMV migration guard with:

`Previous FMV migration rejected: legacy gpu_fmv_hd.c SetLoc pre-roll signature is missing`

The diagnostic was caused by an incorrect guard order. The archived legacy
patch contains the standalone condition
`if (setloc_lba == starts[i] - 1)`, while the current patch replaces it with
`if (setloc_lba == starts[i] || setloc_lba == starts[i] - 1)`. The migration
tested for the standalone legacy form first and rejected before it could
recognize the current form. This did not prove the local file was corrupt.

The migration now classifies each of the four changed semantic files by an
exact reverse-check against both pinned patch revisions. It accepts a file
only when exactly one revision matches. Files still on the legacy revision
are updated selectively; files already on the current revision are not
rewritten. Files matching neither revision, or ambiguously matching both,
remain a hard failure. This handles a partially completed earlier migration
without weakening protection against unrelated local edits.

Two regression tests were added: classification of a hybrid stack containing
both old and current sections, and selective replacement of only the section
still on the old revision. These new tests have not yet been executed in the
user's Windows environment. The 43 passing tests in the supplied log ran
against the previous source revision and do not validate this latest repair.
No Windows CMake configure, final product build, EXE install, reset/clean,
cache deletion, or original disc-file modification has been performed as
part of this change.


### Follow-up — preserve the non-hybrid patch replacement path

A final review caught that the new selective-path guard must be limited to
hybrid migrations. The helper's original full-layer mode intentionally
reverses and reapplies unchanged sections too; applying the new subset check
to that mode would reject valid callers. The guard now applies only when an
explicit `replace_paths` subset is supplied. A third regression test protects
the original full-layer behavior. The updated test module now contains 39
FMV patch tests; with the seven Vulkan FMV tests, the expected combined
selection is 46 tests. This expected count is not a test result: the three new
tests still await execution by the Windows helper or CI.
