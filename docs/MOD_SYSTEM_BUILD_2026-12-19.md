# Built-in mod catalog and runtime UI — 2026-12-19

## Confirmed diagnosis

- The pinned PSXRecomp `runtime/runtime.cmake` already stages framework-owned packages into `<exe-dir>/mods/bundled` for every `psxrecomp_add_game_runtime()` target. Its stage and catalog-check targets are part of the build.
- The previous EsVb build tree proves that this ran: `build/psx_mod_catalog_psx-runtime.txt` listed 12 packages, and `build/mods/bundled/` contained their manifests, including `psx.enhancement.internal-resolution` and `psx.enhancement.pgxp`.
- Runtime `mod_runtime_initialize()` scans `<exe-dir>/mods`, including `bundled`, and loads `mods/state.toml`. `start_mod_session()` later calls `mod_runtime_activate_plugins()`. Thus the bundle was not orphaned from runtime discovery.
- The actual missing connection was the user interface: old root `CMakeLists.txt` forced `PSX_RECOMP_UI=OFF`. That omitted the launcher/in-game UI and its Mods page, so the player could not enable or configure optional packages.
- Internal Resolution's framework manifest defaults to enabled at 4x on a fresh profile. PGXP's feature defaults to disabled, and the EsVb target previously did not pass the runtime's `PGXP` build option, so the generated `PGXP_*` hooks were compiled out.

## Project integration change

- Added `recomp-ui` as a root-level pinned submodule at `027080943a8df2a54e3162dce42f722389a8aa29`.
- Enabled the shared launcher by default and explicitly enabled its Mods page.
- Enabled the framework's local Rewind support by default. This requires the nested `psxrecomp/lib/retcomm-rbengine` submodule, hence recursive submodule checkout.
- Passed `PGXP` to `psxrecomp_add_game_runtime()`, compiling the single EsVb executable with PGXP hook flavor rather than creating a separate A/B executable.
- Declared `mods/preloaded` as the title-local package catalog. The framework remains the sole owner of staging to `mods/bundled`.
- Kept Netplay disabled because this is a single-player title.

## Feature defaults and access

- Internal Resolution: framework-owned, fresh-profile default enabled, 4x. The Mods page exposes its scale/options.
- PGXP Precision: framework-owned, fresh-profile default disabled. The Mods page lets the user enable geometry and perspective correction; the compiled PGXP flavor now supplies its full hook path.
- Rewind: framework-owned, default disabled. Available when the nested rewind backend is initialized and compiled.
- Other framework packages remain discoverable in the same Mods page, with their own manifest defaults and hardware/resource requirements.

## Build verification boundary

The old local build is a Linux validation build and was configured before the UI/PGXP integration change. A successful package-staging check proves that package manifests were staged; it does not prove that the UI was linked or that PGXP hooks were active. The refreshed build must use recursive submodules and verify the Mods page, PGXP overlay flavor 2, the catalog test, and the resulting executable separately.


## Actual EsVb runtime build and mod audit — 2026-12-19

- **Built and linked:** local Linux x86-64 `build/EsVb`, 86,374,064 bytes; SHA-256 `4514bfc6f4b6e0dd1d3ba5afcade0f946125d767ff7352cddd410aa738aa125d`. `file` identifies an ELF64 x86-64 PIE. `ldd -r` reports no missing libraries or unresolved symbols.
- **PGXP is compiled into this binary:** the actual Ninja compile command contains `-DPSX_PGXP=1` and `-DPSX_OVERLAY_FLAVOR=2`; the generated flavor marker is `2`. Objects exist for `pgxp.cpp`, `pgxp_session.cpp`, `mod_builtin_pgxp.c`, and `mod_internal_resolution.c`.
- **Catalog staging passes:** `ninja -C build psx-runtime_mod_catalog_check` reports 12 package manifests: 0 title-local + 12 framework-owned; all are under `mods/bundled`, none under legacy `mods/packages`. The built catalog contains Internal Resolution, PGXP and the other 10 framework packages.
- **The runtime does load this catalog:** the pinned runtime calls `mod_runtime_initialize(<exe-dir>/mods, game_id, ...)`; the package manager scans its `bundled` root and `installed` root. At game-session start, the mod runtime activates registered plugins. `mods/bundled` is generated build output beside the executable, not a source folder to commit.
- **Feature defaults:** Internal Resolution is enabled on a fresh profile at 4x. PGXP is optional and disabled by default; it can now be enabled by the Mods UI, and this executable has the matching PGXP hook flavor. PGXP is a visual correction, not a promise of universal compatibility or frame-rate improvement. The 8 MB RAM option is also opt-in/hidden and is not appropriate for ordinary retail games.
- **Smoke checks:** `SDL_VIDEODRIVER=dummy ./EsVb --help` exits 0. A no-launcher startup reads the copied `game.toml` (including digital-only pad lock and the active Vader XInput GUID) and refuses with `no_disc`, as expected because this workspace does not contain a sector-accurate BIN/CUE image.
- **Known local-validation limitation:** the source snapshot used for this Linux build did not contain the root `recomp-ui` submodule nor the nested `psxrecomp/lib/retcomm-rbengine` checkout. Therefore this *local validation invocation* explicitly used `PSX_RECOMP_UI=OFF` and `PSX_REWIND=OFF`. It validates the runtime, PGXP code path and package staging, but not the newly enabled shared UI/Mods page or functional Rewind. The committed root build configuration now defaults UI, Mods and Rewind ON and pins `recomp-ui`; a real full build must use `git submodule update --init --recursive` so both UI and the nested rewind backend exist.
- **Plugin audit caveat:** the local `./EsVb --audit-mod-plugins ./mods/bundled` reports 12 manifests vs 13 registered plugins and names only `psx.rewind` as undeclared. This is explained by the deliberate local `PSX_REWIND=OFF` override excluding the rewind package while the runtime's rewind plugin remains registered. Temporarily adding the framework's Rewind manifest made the audit pass at 13/13, and that temporary manifest was removed. This is not a passing audit for the production Rewind-enabled configuration; rerun it after recursive checkout and a full Rewind-enabled build.
- **Not verified:** no Windows executable was built in this validation pass, no graphical desktop was available to open the launcher/Mods page, and no game boot or physical controller-in-game test was possible without the complete disc image. Do not equate the Linux link result with a Windows/gameplay validation.


## Superseding full-feature Windows x64 build — 2026-12-20

The preceding Linux-only validation and its local limitation notes remain historically accurate for that earlier invocation, but they no longer describe the current build state. A full Windows x64 runtime was subsequently configured and linked with the recursive pinned submodules and all requested compile features enabled.

- **Supersedes this document's Windows/UI/Rewind limitation:** full Windows x64 build record: `docs/WINDOWS_BUILD_2026-12-20.md`.
- **Confirmed:** PGXP target flavor, recomp-ui/Mods UI, Rewind with the real nested rbengine snapshot-ring backend, SDL3 Windows video/OpenGL/input backends, and 13 framework-owned manifests staged and verified under `mods/bundled`.
- **Confirmed artifact:** `EsVb.exe`, PE32+ AMD64 / Windows GUI, 54,817,280 bytes, SHA-256 `f7bc584904b2b035200e5fffd13a54baf726e2c81dbd6c22d868fdea96e48a2e`.
- **Confirmed package:** `EsVb-Windows-x64.zip`, 16,735,922 bytes, SHA-256 `7b39a0252aa5fb946a5790c7deece90e661ce48a4045973b7414a1a91a5b8f13`.
- **Still open:** physical Windows GUI launch, visible Mods-page interaction, physical controller input in the final executable and gameplay boot with a full sector-accurate disc image. The build record explicitly preserves these verification limits.

Do not repeat the earlier local Linux build limitation as a limitation of the current Windows build. Use the exact source pins, CMake command, toolchain provenance and artifact checks in the 2026-12-20 Windows build record.
