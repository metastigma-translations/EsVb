# Windows Git patch input is newline-translated by text-mode subprocess — 2026-12-28

## User-visible failure

The local Windows run now reaches the pinned Vulkan integration fixture but
fails earlier, while applying the FMV main.cpp patch section:

```text
git apply - failed:
error: patch failed: runtime/src/main.cpp:33
error: runtime/src/main.cpp: patch does not apply
```

The failure occurs in the test helper's `git("apply", "-", input_text=...)`,
before the Controller CMake layer or Vulkan patch is reached.

## Confirmed mechanism

The integration test copies source files from the exact pinned PSXRecomp Git
object and writes the fixture with LF newlines (`write_text(..., newline="")`).
Its local `git()` wrapper then passes patch input using
`subprocess.run(..., input=input_text, text=True, encoding="utf-8")`.

On Windows, Python's text-mode stdin performs newline translation and sends
the patch stream with CRLF line endings. Git's patch context therefore carries
CR characters that are absent from the LF fixture file. A minimal independent
reproduction with an LF source file and the same patch converted to CRLF
produces the same `git apply` context failure. On Linux, text-mode stdin does
not translate LF, which explains why the Linux integration test passed.

The previous Windows CI result did not cover this path: its checkout omitted
the PSXRecomp submodule, so this submodule-dependent integration fixture was
skipped. The green Windows status therefore was not evidence that the full
pinned-source integration test passed on Windows.

## Required repair

1. Pass patch text to `git apply` as UTF-8 bytes with `text=False`; decode
   captured stdout/stderr only for diagnostics. Do not normalize the fixture
   files to CRLF and do not weaken/skip the integration test.
2. Check out the top-level PSXRecomp submodule in the Windows Actions job,
   verify its exact pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, and run
   the same pinned-source integration test instead of allowing a skip.
3. Re-run the complete regression suite on both operating systems and verify
   the complete patch stack and idempotence.

## Validation boundary

The text-mode CRLF mechanism is confirmed by the exact test implementation,
the user's Windows failure, and a minimal Git reproduction. The source change,
Windows full-submodule CI run, and new final CI result are pending.

No local PSXRecomp working tree, CMake/Ninja cache, generated game C, or
original CUE/BIN was modified during this diagnosis.


## Repair and cross-platform verification — 2026-12-28

The integration fixture's local `git()` wrapper now passes patch text as
UTF-8 bytes (`input=patch_input, text=False`) and decodes captured stdout and
stderr only for diagnostics. The patch source is read as text (normalizing
file newlines to LF) and then encoded to bytes, so Python never applies
Windows text-mode newline translation to Git's patch stream. The fixture
files remain byte-exact LF.

The Windows Actions job now checks out the top-level PSXRecomp submodule,
asserts the exact pin
`b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, and runs the integration test.
A static bootstrap regression also requires this Windows submodule checkout
and pin check to remain in the workflow.

**Verified CI:** Actions run
[52186864022](https://github.com/metastigma-translations/EsVb/actions/runs/52186864022)
on code commit `629f0c149dfbc6d6f2410ed9b2d790bf18de1088` completed
**SUCCESS**.

- Windows verified the exact PSXRecomp pin and reported
  `test_patch_applies_to_pinned_runtime_after_fmv_and_controller_layers ... ok`;
  75 tests ran and the result was `OK` with no skipped tests. The full
  PowerShell helper parser also passed.
- Linux ran 82 tests; the same pinned-source integration fixture passed.
  The complete Overlay → FMV → Controller → Vulkan CMake sequence applied,
  then passed a second application/idempotence pass; `git diff --check`
  completed successfully.

This closes the **cross-platform integration-test newline defect** and fixes
the previous Windows CI coverage gap. It still does not constitute a full
Windows EsVb product configure/compile/link, EXE package/install, or in-game
Vulkan FMV playback test. The next local helper run should now pass this
integration test and proceed to the actual build stage.


## Second Windows stdin regression: production Vulkan patcher still uses text mode — 2026-12-28

### User-visible failure

The user's Windows build completed the 82-test regression group, generated all
1,316 main-image functions and all four EPICA overlay shards, then failed at
CMake configuration when the Vulkan-FMV patch could not apply to
`runtime/src/main.cpp:11625`. The external FMV and Controller layers had
already been recognized/applied. No product build or install was performed.

### Confirmed source-level cause

The production entry point is
`cmake/ApplyExternalFMVVulkanPatch.cmake`, which invokes
`tools/port/apply_external_fmv_vulkan_patch.py`. Its production
`run_git()` currently calls `subprocess.run(..., input=input_text, text=True)`.
On Windows, that text-mode stdin can translate the LF patch stream to CRLF
before Git reads it, while the pinned source fixture/files are LF.

The integration test does **not** exercise that production stdin path. Its
local `git()` wrapper separately encodes `input_text` as UTF-8 bytes and
calls subprocess with `text=False`. Thus the test verifies the safe mechanism
but does not detect the text-mode defect in `MODULE.run_git()`. The passing
82-test result is therefore not evidence that the actual CMake Vulkan patcher
can apply on Windows.

This is distinct from the earlier fixture-wrapper regression recorded above:
that wrapper was repaired, but the same unsafe text-mode pattern remains in
the separate production Vulkan patcher.

### Required repair and validation

1. Change the production Vulkan patcher's Git wrapper to send UTF-8 bytes with
   `text=False`, and decode captured stdout/stderr for existing diagnostics.
2. Make the integration fixture call the production `MODULE.run_git()`
   rather than maintaining a second implementation of Git stdin handling.
   Add a focused unit test asserting that patch input reaches subprocess as
   bytes with `text=False`.
3. Re-run the exact 82-test suite on Windows with the pinned PSXRecomp
   submodule present; require the full Overlay → FMV → Controller → Vulkan
   patch sequence and reverse/idempotence checks to pass.
4. Proceed to full CMake configure/build only after those checks pass. Preserve
   the existing EsVb.exe until a verified replacement is installed.

### Validation boundary

The mismatch between production and test code is confirmed by direct source
inspection. The exact Windows text-mode conversion is the failure mechanism
consistent with the reported hunk-only error and the earlier reproduced
regression. The source fix and Windows re-run are pending. The user's original
CUE/BIN, generated game C, Ninja cache, and retained EsVb.exe must not be
cleaned or overwritten during this repair.


## 2026-12-28 checkpoint: production Vulkan patcher LF stdin repair CI-verified; local product build pending

**Confirmed:** The Windows build's 82-test block passed, main C generation and four EPICA overlay compilations completed, but CMake stopped at the Vulkan presentation patch hunk in `runtime/src/main.cpp:11625`. It did not reach product compilation, linking or install.

**Root cause:** The production `tools/port/apply_external_fmv_vulkan_patch.py::run_git()` used `subprocess.run(input=input_text, text=True)`. Windows can newline-translate the LF unified diff to CRLF on stdin. The integration regression had its own byte-mode subprocess wrapper and therefore did not exercise this production function.

**Code repair now committed:** `run_git()` converts patch strings to UTF-8 bytes, sets `text=False`, and decodes stdout/stderr after process completion. The pinned-runtime integration test now delegates to this production wrapper; a focused unit test checks UTF-8 byte input and disables text translation.

**CI-verified (integration/regression only):** GitHub Actions run [52188037144](https://github.com/metastigma-translations/EsVb/actions/runs/52188037144) completed SUCCESS on commit `ae2e8a255eed5ad42f9ed17bd3fb4662f4edef1b`. Linux ran 83 tests; Windows ran 76 tests. Both verified the exact pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; the pinned-runtime FMV → Controller → Vulkan integration fixture passed on Windows and Linux. Linux additionally applied the complete Overlay → FMV → Controller → Vulkan CMake sequence and verified repeat-application idempotence. Full Windows product configure/build, EXE package/install and live Vulkan FMV playback remain **unverified**. Preserve the existing executable and all build inputs until verification succeeds.

**Next:** run pinned-source CI on both OSes with no skipped Vulkan integration fixture, then re-run the full Windows configure/build only after CI passes.
