# PSXRecomp overlay-validation correction integration — 2026-12-20

## Purpose

This makes the already-tested game-port correction part of EsVb's normal configure path. It is not a new game binary patch and does not alter the original PS-X EXE, EPICA resources, generated game C, symbols, or overlay payloads.

The defect was found while validating static EPICA overlay dispatch. EsVb has four distinct EPICA code images that reuse guest address 0x8006BDB8; static dispatch must validate live guest-RAM bytes and invalidate its cached match whenever executable bytes or RAM lifecycle state changes.

The correction covers four source paths in the pinned PSXRecomp runtime:

1. A public guest-RAM write observer shared by the overlay matcher.
2. Static/dynamic overlay validation-cache invalidation after boot RAM reset and savestate RAM restore.
3. Overlay page-generation notification for live-RAM writes routed through the active render-pass store path.
4. An explicit overlay notification for CoSim's direct RAM XOR injection, preserving CoSim hash and kernel-bless bookkeeping.

## Exact source and patch identity

| Item | Required value |
|---|---|
| PSXRecomp submodule | RetroPortingToolKit/psxrecomp |
| Required commit | b55dd44151ba76cc5c2d8ba8ee32cec34e527300 |
| Archived patch | patches/upstream/psxrecomp-overlay-validation-fix.patch.gz.b64 |
| SHA-256 of decompressed patch | 1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5 |
| Original local patch worktree commit | 8b0d4d9621a6c25f53170672f2a7c1c3d323b821 |
| Source-export baseline | ab4735259608f723546dc0c01c94a9935caed180 |

The patch remains in EsVb rather than changing the upstream submodule commit. This preserves the source pin and keeps game-specific runtime changes reproducible in the parent project. The patch changes only the checked-out submodule worktree at configure time; it does not move the submodule gitlink or commit generated/proprietary files.

## Automatic application

Root CMakeLists.txt includes cmake/ApplyOverlayValidationPatch.cmake after the existing controller-source patch and before runtime/runtime.cmake is included.

The CMake helper calls tools/port/apply_overlay_validation_patch.py. The Python helper:

- decodes the base64 + gzip archive;
- verifies the exact decompressed patch SHA-256;
- verifies git rev-parse HEAD equals the required PSXRecomp pin;
- parses patch target paths and rejects unsafe paths;
- detects an already-applied complete patch with git apply --reverse --check;
- rejects local staged/unstaged changes that overlap patch target files;
- runs git apply --check before applying;
- applies the patch and verifies it again with a reverse-check.

Repeated CMake configuration is idempotent. A different PSXRecomp revision or conflicting local edits causes a fatal configure error instead of silently applying a stale or partial patch.

## Validation

### Local helper tests

python3 -m unittest tools.port.tests.test_apply_overlay_validation_patch -v

PASS: 6/6 tests in the isolated local worktree. Tests cover first application, repeat/idempotent application, wrong source revision, wrong patch hash, overlapping local edits, and path traversal refusal. These tests validate the applicator safety contract; they do not themselves apply the real archived patch to the live PSXRecomp submodule.

### Previously completed patch validation

The exact archived patch digest above was previously applied to the exact PSXRecomp pin in GitHub Actions run 50499614068. That validation built and passed six production-linked runtime regression targets (static_match_cache_test, psx_ram_runtime_map_test, render_pass_plan_test, cosim_overlay_write_test, isc_store_test, pgxp_untracked_store_test) and linked the standalone psx-runtime executable. It did not build the EsVb-generated game executable or boot EsVb.

### New continuous validation

.github/workflows/overlay-validation-patch.yml repeats the six-target runtime validation from an EsVb recursive checkout. Before building, it tests the helper, confirms the exact submodule revision, invokes the patch through the same CMake hook used by the product, repeats the helper to verify idempotence, and checks the resulting submodule diff. Inspect the new workflow result before treating this integration checkpoint as fully verified.

## Explicit limits

- This patch addresses overlay validation-cache coherence; it does not resolve game-level behavior that has not been traced to this cache.
- It does not fix the separately confirmed Resource120 70-packet glyph-ring overflow.
- It does not prove that the BIOS-to-VBlank callback invoker has been traced end-to-end.
- The standalone runtime test suite is not an EsVb gameplay test.
- No claim is made here that a Windows desktop boot, physical controller session, or gameplay test has passed.

## Next validation sequence

1. Confirm the new EsVb workflow passes, including all six production-linked tests and standalone runtime link.
2. Run the normal full-feature EsVb Windows configure/build with private generated C and original local inputs restored. Confirm the overlay patch is reported as applied on first configure and already applied on reconfigure.
3. With a sector-accurate disc image, exercise transitions between Resource 1 and Resource 2 at shared guest PC 0x8006C9D0, then repeat after RAM reset/rematch and after savestate restore. Capture selected variant and live CRC/page-generation evidence.
4. Only after these tests, mark the overlay cache correction as verified in the actual game runtime.


## 2026-12-20 — First PR workflow failure and correction

- Observed run: Actions run 50543286760 passed recursive checkout (including the exact submodule pins), all six applicator safety tests, and the explicit PSXRecomp revision check. The CMake application step failed before `git apply`; runtime dependency installation, six production-linked runtime tests and standalone runtime link were skipped.
- Root cause: the first version of `cmake/ApplyOverlayValidationPatch.cmake` contained escaped `${...}` sequences, so CMake passed literal variable expressions instead of the Python path, PSXRECOMP_ROOT and diagnostic variables. The first workflow command also escaped the shell's GITHUB_WORKSPACE expansion.
- Correction on this branch: remove unintended escaping from CMake variable references and use `$GITHUB_WORKSPACE/psxrecomp` in the workflow. Add an additional unit test that decodes the real archived patch and checks its SHA-256, so the helper suite tests production patch bytes as well as synthetic apply/idempotence safety.
- Verification state: first run is recorded as FAIL before patch application; no PSXRecomp source was modified in that run. The corrected workflow must complete before this integration is described as validated.


## 2026-12-20 — Second PR workflow failure and correction

- Observed run 50543678729: recursive checkout completed, but the applicator test step failed before submodule revision/application steps.
- Root cause: the new test import was written with literal backslash-n sequences rather than actual line breaks, causing a Python syntax error. The production applicator and CMake hook were not reached; the submodule remained untouched.
- Correction: replace the literal escape sequences with real source newlines. The archive-decoding regression test remains in the suite, bringing it to seven tests.
- State: no runtime test or standalone runtime link was executed in this run. Wait for the next Actions result before claiming validation.


## 2026-12-20 — Corrected automatic patch integration validated in EsVb PR CI

- **PASS:** Actions run 50543916474, source commit 6afa45fe72912a4f72d6e35625a616ad5439063c, job 155957697317.
- **PASS:** recursive EsVb checkout and exact PSXRecomp commit b55dd44151ba76cc5c2d8ba8ee32cec34e527300.
- **PASS:** 7/7 Python applicator tests, including decoding the actual archived production patch and checking its SHA-256.
- **PASS:** the same CMake hook used by the root project reports the archived patch applied; two subsequent direct helper invocations report "already applied". The submodule diff passes git diff --check.
- **PASS:** complete standalone pinned runtime CMake configure; six production-linked regression targets built and CTest reports 100% passed (6/6); standalone PSXRecomp psx-runtime links successfully.
- **Artifact:** CI log bundle artifact ID 17332750570.
- **Still not verified:** the private EsVb generated-C root target, full-feature Windows game executable after this patch, or an EsVb disc boot/gameplay session. The PR intentionally remains draft until the integrated EsVb target can be rebuilt with local generated C and proprietary input files restored.


## 2026-12-20 — Synchronized integration CI result

- **PASS:** Actions run 50553574805 on synchronized PR head `66d193f807288755d4ed4f5e9dad62fd91ca5600`.
- Exact recursive PSXRecomp pin passed; seven applicator tests passed; real archived patch was applied through EsVb's CMake hook; subsequent invocations detected the already-applied patch; `git diff --check` passed.
- Standalone pinned runtime CMake configure passed; the six production-linked regression targets built and passed CTest 6/6; standalone `psx-runtime` linked successfully.
- CI artifacts: log bundle `17336372210`; pinned libwebp archive `17336401649`.
- **Validation boundary unchanged:** this does not build EsVb's private generated-C root target or Windows game executable and does not prove game boot/gameplay. Next gate is the full EsVb target with local generated C and proprietary inputs restored.


## 2026-12-20 — Local product-build dependency audit

- The synchronized PR's Actions validation is complete and green (run 50553574805, tested code head `66d193f807288755d4ed4f5e9dad62fd91ca5600`). It covers the actual recursive submodule checkout, patch hook, six runtime regression tests and standalone PSX runtime link.
- The local toolchain archive was restored and hash-verified (artifact 17310055600, SHA-256 `1f552e0854992fb50b8e9402d1b4fd96cfc264808ae828bac9ab4d6cdcd215f9`); the recorded LLVM/mingw-w64 commits match the prior Windows build record.
- Local source archive 17319557052 has SHA-256 `9b78f3164c411fde37960f43681c4483c9134c0fe19f93245e268448ed127f05`, but it is a source export, not a recursive clone. It lacks Git metadata/root submodule registration, the `recomp-ui` checkout and nested Rewind rbengine files. A local EsVb root configure with the strict patch applicator and full features therefore remains blocked.
- Do not claim a root game link or disable UI/Rewind to bypass the missing source. Restore the exact recursive submodules at the recorded pins before running the full-feature product build.


## 2026-12-20 — Full EsVb root-target build confirms overlay patch integration

- **PASS:** local full-feature EsVb root configure and Windows x64 `psx-runtime` link succeeded with the automatic patch hook enabled. The configure log records the exact pin and patch digest, first `applied`, then `already applied` on repeat configure.
- The full target compiled game-specific generated C (37 main shards + dispatcher and 4 static EPICA overlay shards + dispatcher), the PGXP variant, recomp-ui/Mods, SDL3 and the nested rbengine Rewind backend. The framework catalog stage verified 13 bundled packages.
- PE result: 54,901,248-byte Windows GUI PE32+ AMD64; SHA-256 `3a8be9023cc1dbee97cb3809a41cb66006c17ef68d41a240871017c15b4ef633`. No SDL3 DLL import; OpenGL system import present.
- **Scope boundary:** this confirms compile/link integration into the real EsVb game target. It does not yet test a Windows desktop launch, actual overlay selection across Resource 1/2, invalidation after reset/savestate, disc boot or gameplay. Keep those as separate runtime gates.
- Separate warning for follow-up: debug host JSON reads `g_players[1]` with the one-player EsVb build (`PSX_MAX_PLAYERS=1`); not changed by the overlay patch.

 
## 2026-12-20 — Overlay-cache correction merged and full Windows target linked

- **Merged into main:** PR [#2](https://github.com/metastigma-translations/EsVb/pull/2), squash commit `b251401537a91d600d76bc0eeb42bf383a76548b`. The branch was current with main at merge time; no submodule gitlink update.
- Root CMake now applies the pinned overlay-cache correction after the controller-input patch and before PSXRecomp runtime CMake. Exact pin: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; decompressed patch SHA-256: `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`.
- CI verification: Actions run 50553574805 passed 7/7 applicator tests, six production-linked runtime regression tests (6/6), and standalone runtime link. The real EsVb Windows root target was also cross-built locally with all generated main and EPICA overlay units: Ninja 726/726, exit 0.
- PE32+ AMD64 GUI: 54,901,248 bytes, SHA-256 `3a8be9023cc1dbee97cb3809a41cb66006c17ef68d41a240871017c15b4ef633`. UI/Mods, PGXP and Rewind compiled; 13 bundled mod manifests were verified by `release_stage.py stage-mods`.
- Final portable package: `EsVb-Windows-x64-overlay-cache-validated.zip`, 39 files, includes the executable-bound `EsVb.execution.json` sidecar and 13 bundled manifests. `release_stage.py stage-execution` verified the embedded identity and bound the manifest to the executable. ZIP CRC and SHA-sum checks passed; ZIP SHA-256 `4ada0d9e59f5c4f852cf719c6d58e709dcc56f7b51268170fd98d272d9cec104`.
- Original game inputs and generated C stayed private/local and were not committed.
- **Open runtime gates:** physical Windows launch, physical controller verification, full-disc boot, gameplay, and actual overlay transitions/reset/savestate tests. No Wine or sector-accurate CUE/BIN/CHD was available in the build environment. Vulkan SDK was absent; the package uses OpenGL and the Vulkan renderer is a software stub.
- **Separate warning:** `psx_debug_menu_host_json()` reads `g_players[1].kind` at `psxrecomp/runtime/src/main.cpp:19445` despite `PSX_MAX_PLAYERS=1`; this unrelated OOB warning is not part of the overlay correction and remains a separate follow-up.
