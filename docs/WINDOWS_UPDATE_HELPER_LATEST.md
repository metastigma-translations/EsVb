# EsVb Windows Update Helper — latest feature branch

**Current helper package:** `EsVb-Windows-Update-Helper-LATEST.zip`  
**Branch:** `feature/external-fmv-mp4` (the latest remote HEAD at run time, not a hard-coded 34ed232 checkout)  
**Recommended entry point:** `BUILD_ESVB_WITH_EXISTING_CACHE.bat`

## Package and install

The package contains exactly four files:

1. `BUILD_ESVB_WITH_EXISTING_CACHE.bat`
2. `BUILD_INDEXLESS_STELLA_WINDOWS.bat`
3. `BUILD_INDEXLESS_STELLA_WINDOWS.ps1`
4. `BUILD_HELPER_README_RU.txt`

Extract/overwrite these four files directly into the existing `EsVb-Windows-x64` package directory beside `EsVb.exe`. Put `Epica_Stella_(Japan).cue` beside the BAT files and keep every file referenced by its `FILE` entries in that same directory.

Double-click `BUILD_ESVB_WITH_EXISTING_CACHE.bat`. It fetches the latest remote branch and fast-forwards the existing checkout. `BUILD_INDEXLESS_STELLA_WINDOWS.bat` is the no-fetch alternate and only builds an already-updated local feature checkout.

## Portable path discovery

No drive letter, directory name, or Python installation path is hard-coded.

- SourceRoot is detected among existing checkouts near the package folder. If discovery is ambiguous or unsuccessful, the helper prompts for an existing checkout (`.git` + `CMakeLists.txt`).
- The existing Ninja cache is detected under SourceRoot using `CMakeCache.txt`, `build.ninja`, and `CMAKE_HOME_DIRECTORY`. If several candidates exist, the helper asks which existing cache to reuse. If none is found, it prompts for an existing cache path; it never creates one.
- CMake and Ninja are resolved from the existing CMake cache or `PATH`; compiler/linker directories recorded in the cache are added to the process `PATH`.
- Python 3.11+ is discovered as `python.exe`, `python3.exe`, or `py.exe -3`.

For non-interactive use, set `ESVB_SOURCE_ROOT`, `ESVB_BUILD_DIR`, and `ESVB_PYTHON`, or pass `-SourceRoot`, `-BuildDirectory`, and `-PythonPath` to the PowerShell script. These settings are local to each user and are not project directory requirements.

## Live build output

CMake configure and Ninja build output is streamed to the console line-by-line while the process runs and is appended to the helper log. Long operations no longer buffer all output until exit, so the console remains active and diagnostic messages appear as CMake/Ninja emits them.

## Windows PowerShell 5.1 native process handling

Native command stdout/stderr is captured with a temporary `ErrorActionPreference=Continue`; the caller preference is restored, and success is determined from the process exit code. This handles Git's successful `fetch` progress on stderr under Windows PowerShell 5.1. The helper CI runs a local-remote fetch regression on Windows PowerShell 5.1.

## What it checks and builds

The helper updates only `feature/external-fmv-mp4`. It requires the branch to contain migration fix `e189a1f37325dcf7c7b5218a69b6c9749c493cc2` or later, and verifies the unchanged recursive framework pins:

- PSXRecomp `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`
- recomp-ui `027080943a8df2a54e3162dce42f722389a8aa29`
- rbengine `28a2a472986a7d692d0378a22e756b0936413507`

A native Windows cache may omit `CMAKE_SYSTEM_NAME`: an empty cache entry means CMake uses the host platform. In that case the helper verifies `CMAKE_HOST_SYSTEM_NAME` when present and requires the actual host to be Windows. An explicit non-Windows target is still rejected. It validates the original local `inputs/SLPS_014.65` hash and the generated main game C (dispatcher + 37 shards). Static-overlay C is optional: when `generated/overlays/overlays_static.c` is absent, the helper preserves the established build flow and lets CMake emit its non-fatal warning; affected images use the dirty-RAM interpreter instead of native static-overlay code. The helper never synthesizes or regenerates private overlay C. It validates the CUE and every `FILE` track, confirms the exact existing Ninja/Windows/Release CMake cache, and re-runs CMake configure in that cache so the current overlay/FMVs CMake hooks can migrate the known old patch layer.

It then builds the full `psx-runtime` target with the cache's existing toolchain and LTO settings. The package step verifies a PE32+ AMD64 Windows GUI executable and its Media Foundation imports, stages the build-published execution sidecar against that executable, verifies the mod catalog, backs up the old `EsVb.exe`, and updates the portable package. Only `mods/bundled` is refreshed; player-installed mods and `state.toml` are left untouched. The resulting ZIP is `EsVb-Windows-x64-FMV-INDEXLESS.zip` next to the package directory; the CUE and its referenced disc tracks are excluded.

## Non-destructive contract

The helper does not execute `git reset`, `git clean`, stash/rebase, forced branch replacement, submodule update/reset, build-directory deletion, CMake cache deletion, or creation of another source checkout. If root tracked files are modified, the local feature branch cannot fast-forward, the existing cache is missing/mismatched, or a required local input is absent, it stops without trying to erase or reconstruct the environment.

The old executable is copied to `EsVb.exe.backup-<timestamp>` before replacement. Logs are retained under `_build_helper_logs`. The output ZIP is checked by reading all entries and comparing the embedded EXE hash to the verified build.

## Verification boundary

The helper ZIP itself is verified to contain exactly four files. The Windows helper CI parses the PowerShell source and checks the package/safety contract; that is not a full build using the user's private local game inputs. The user's Windows run remains the acceptance test for the existing CMake cache, PE link and in-game replacement playback.
