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
