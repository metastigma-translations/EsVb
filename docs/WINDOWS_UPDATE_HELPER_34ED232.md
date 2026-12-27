> SUPERSEDED (2026-12-27): This historical note records the helper instructions as originally supplied with revision 34ed232. Do not use it as the current build procedure. The maintained four-file helper targets the latest feature-branch HEAD and reuses the existing Windows Ninja cache. See [WINDOWS_UPDATE_HELPER_LATEST.md](WINDOWS_UPDATE_HELPER_LATEST.md) and `tools/windows-update-helper/`.

---

# EsVb Windows Update Helper — 34ed232

Recorded: 2026-12-27  
Target repository branch: `feature/external-fmv-mp4`  
Existing local source root: `E:\\EsVbBuild\\EsVb-indexless-build-src-fresh`

## Package manifest

The helper package is described as containing exactly these four files:

1. `BUILD_ESVB_WITH_EXISTING_CACHE.bat`
2. `BUILD_INDEXLESS_STELLA_WINDOWS.bat`
3. `BUILD_INDEXLESS_STELLA_WINDOWS.ps1`
4. `BUILD_HELPER_README_RU.txt`

The archive is named **EsVb Windows Update Helper — 34ed232.zip**. The user reports that the archive was checked and Windows CI passed. The archive bytes, workflow run URL/ID, and archive SHA-256 were not included in this repository update, so those checks are recorded as user-reported rather than independently re-verified here.

## Install and run

1. Extract/overwrite the four helper files directly into the existing `EsVb-Windows-x64` package directory.
2. Place `Epica_Stella_(Japan).cue` beside the BAT files. Every BIN referenced by the CUE's `FILE` entries must also be beside the BAT files.
3. Double-click **`BUILD_ESVB_WITH_EXISTING_CACHE.bat`**. This is the intended entry point for the existing-cache update workflow.

The package also contains `BUILD_INDEXLESS_STELLA_WINDOWS.bat`, the PowerShell implementation `BUILD_INDEXLESS_STELLA_WINDOWS.ps1`, and the Russian README. Do not substitute the other BAT for the specified existing-cache entry point unless the helper README explicitly directs that.

## Required build behaviour and safety constraints

- Reuse the already existing source checkout at `E:\\EsVbBuild\\EsVb-indexless-build-src-fresh`.
- Update/check out `feature/external-fmv-mp4` to the helper's specified revision `34ed232`.
- Reuse the existing Ninja/CMake build cache.
- Do **not** run `git reset`, `git clean`, wipe or regenerate the Ninja cache, delete the existing build directory, or create a second source checkout.
- Back up the previous `EsVb.exe` before replacing it.
- Verify the newly built EXE and create/verify the resulting portable ZIP.
- Keep the original CUE/BIN game-disc inputs beside the BAT files; they are local inputs and must not be added to public Git.

The helper is an update/build workflow, not a prebuilt game executable. A successful CI check or helper archive check does not itself prove that the local product build or in-game FMV playback has completed.

## Important revision boundary: 34ed232 is not the current branch tip

GitHub resolves short SHA `34ed232` to:

`34ed232d4bce63a1262c02d7f04a94e93fe05b45`  
Commit message: `Add provenance generation count stub for MDEC trace`.

At the time this note was committed, `feature/external-fmv-mp4` points to:

`e189a1f37325dcf7c7b5218a69b6c9749c493cc2`.

The GitHub compare endpoint confirms that `e189a1f` is **six commits ahead** of `34ed232` (and `34ed232` is its merge base/ancestor). The six later commits include:

- `afbdcb1` — direct STELLA SetLoc and terminal MDEC provenance corrections;
- `dbd268f` — documentation for those corrections;
- `e75f1a7` and `d3a5428` — updated external-FMV patch digest pin;
- `73c4cfe` — guarded migration from the previous external-FMV patch layer;
- `e189a1f` — repair of newline escapes in the migration regression fixtures.

Therefore, if the helper literally checks out `34ed232`, it builds that historical revision and does **not** include the six later commits, including the repeat-configure migration repair. Do not describe `34ed232` as the latest branch HEAD. Before using this helper against a local submodule that already contains the older FMV patch layer, confirm whether the BAT intentionally pins this historical commit or should instead fetch the current branch tip. This note preserves the helper specification exactly as supplied; it does not silently rewrite the target revision.

## Source of this record

The package manifest, install steps, source root, existing-cache requirement, backup/verification behaviour, archive-check statement, and Windows CI result above were supplied by the user on 2026-12-27. No helper ZIP was attached in this update, so no binary archive has been added to Git.
