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
