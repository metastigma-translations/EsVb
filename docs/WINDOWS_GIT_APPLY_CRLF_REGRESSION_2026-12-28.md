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
