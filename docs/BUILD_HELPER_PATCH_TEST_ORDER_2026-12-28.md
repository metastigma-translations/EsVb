# Windows patch-regression test runs before bundled CMake activation — 2026-12-28

## Observed failure

The user's Windows build helper stopped in
`Test-FmvRuntimePatches` with:

```text
FAIL: test_patch_applies_to_pinned_runtime_after_fmv_and_controller_layers
AssertionError: CMake is required for the controller-layer fixture
Ran 75 tests
FAILED (failures=1)
```

This failure occurs inside the test fixture before the product CMake configure
or C++ build. It is not evidence that the Vulkan patch failed to apply or that
the Windows compiler failed.

## Confirmed cause

The integration test calls `shutil.which("cmake")` and requires the result.
The Windows helper currently calls `Test-FmvRuntimePatches` before
`Ensure-ToolchainAndEmitters`.

The latter function runs the pinned PSXRecomp `ensure-toolchain` command and
then explicitly prepends
`<SourceRoot>\\toolchain\\latest\\bin` to the current PowerShell process
`PATH`. The pinned `tools/toolchain_pack.py` defines the portable pack as
`cmake-clang-v1`, checks for `bin/cmake.exe`, and verifies it by running
`cmake --version`.

Thus the test is executed before the helper exposes the CMake executable that
the normal build flow has provisioned for this checkout. The unit test's
requirement is valid; the helper's call order is wrong.

## Minimal repair

Move `Test-FmvRuntimePatches` to immediately after
`Ensure-ToolchainAndEmitters`. This keeps the regression suite before game-C
generation and before the final Release configure/build, while ensuring the
portable CMake path is available. Do not weaken the integration test by
skipping it or replacing the actual Controller CMake layer with a Python
approximation.

## Validation boundary

The cause above is confirmed by the user's failure log and inspection of the
feature-branch helper, integration test, and pinned PSXRecomp toolchain code.
At the time this finding was recorded, the helper reorder, local Windows
rerun, CI result, and full EsVb product build were still pending.

No local working tree, PSXRecomp submodule, CMake/Ninja cache, generated game
C, or original CUE/BIN was modified during this diagnosis.


## Repair and CI verification — 2026-12-28

The helper now separates portable-toolchain setup from emitter compilation:

1. `Ensure-PortableToolchain` prepares the external streaming CLI and runs
   `ensure-toolchain`.
2. It resolves the actual CMake bin directory from
   `toolchain/.psxrecomp-bin` (the stamp written by the pinned toolchain
   package), with `toolchain/latest/bin` as a compatibility fallback and an
   already-installed `cmake.exe` on PATH as the final fallback.
3. It verifies `cmake.exe` and prepends that directory to the current
   PowerShell process PATH.
4. Only then does `Test-FmvRuntimePatches` execute. Pinned PSXRecomp emitter
   compilation remains after the regression suite.

The integration test was not weakened or skipped. The local BAT regression
suite now also runs `test_windows_build_bootstrap`, whose new test guards the
toolchain/test/emitter ordering and verifies the project-stamp lookup. The
Windows CI job runs this bootstrap test as well.

**Verified CI:** GitHub Actions run
[52185466113](https://github.com/metastigma-translations/EsVb/actions/runs/52185466113)
on code commit `671419feb3156a98b92f82436c34490e640c6fae` completed
**SUCCESS**.

- Linux: 81 tests passed, including the pinned-source Vulkan/Controller
  integration fixture. Overlay → FMV → Controller → Vulkan applied, the full
  sequence ran again and every layer was recognized as already applied;
  final `git diff --check` passed.
- Windows: 74 tests passed, one submodule-dependent integration fixture
  skipped because this CI job intentionally has no recursive PSXRecomp
  checkout. PowerShell parsed the complete helper successfully.

**Remaining boundary:** CI verifies the code and regression sequence, but it
does not execute the helper against the user's installed Windows toolchain or
prove the full EsVb product configure, compile/link, packaging, or in-game
Vulkan FMV playback. The user's normal Windows BAT run is still required.
No reset/clean, CMake/Ninja cache deletion, submodule reset, or original
CUE/BIN modification is part of this repair.

## Downloader BAT stale-helper selection — 2026-12-28

A Windows run fast-forwarded the adjacent source checkout from
`7c73a6a` to `eb2228be`, but then ran the old 59-test FMV-only sequence and
failed because `shutil.which("cmake")` could not find CMake. The Git fetch and
fast-forward had succeeded; the remaining defect was helper selection.

The downloader BAT always launched `ESVB_BUILD_HELPER.ps1` beside itself.
That portable copy can predate the authoritative script in
`EsVb-indexless-build-src`, so its already-loaded code cannot perform the
source-helper handoff added to the current checkout.

The downloader BAT now prefers
`..\EsVb-indexless-build-src\tools\windows-build-helper\ESVB_BUILD_HELPER.ps1`
whenever that file exists. The adjacent packaged helper is retained only as
the first-run bootstrap fallback when no source checkout exists. The build BAT
already used the authoritative source-checkout helper. A Windows bootstrap
regression test now guards both selection and the fallback boundary.

This fix does not change FMV queue behavior, FPS/timebase, audio paths,
worker count, memory limit, CMake/Ninja cache, submodules, or game-disc files.
