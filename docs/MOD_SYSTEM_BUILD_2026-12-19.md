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
