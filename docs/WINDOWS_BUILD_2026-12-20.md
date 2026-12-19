# Windows x64 full-feature build record — 2026-12-20

## Result and precedence

**Confirmed: the full Windows x64 runtime was compiled, linked and packaged.** This is the build with PGXP, the shared recomp-ui launcher/Mods page, Rewind and the framework-owned bundled-mod catalog enabled. It supersedes the preliminary Windows build note dated 2026-12-19, whose CMake configuration had UI and Rewind disabled and did not compile the PGXP target flavor.

The build is a Linux-to-Windows cross-build using LLVM-MinGW UCRT x86-64. It is a real Windows PE executable, not the Linux ELF and not the small controller diagnostic.

| Artifact | Size | SHA-256 |
|---|---:|---|
| `EsVb.exe` | 54,817,280 bytes | `f7bc584904b2b035200e5fffd13a54baf726e2c81dbd6c22d868fdea96e48a2e` |
| `EsVb-Windows-x64.zip` | 16,735,922 bytes | `7b39a0252aa5fb946a5790c7deece90e661ce48a4045973b7414a1a91a5b8f13` |

The ZIP contains 72 filesystem entries, including the executable, `game.toml`, OpenBIOS and its license, UI assets/fonts, `START_ESVB.bat`, a catalog listing and 13 bundled mod manifests. The ZIP has a top-level `EsVb-Windows-x64/` directory; after extraction, run `EsVb-Windows-x64/START_ESVB.bat`.

The package's internal `SHA256SUMS.txt` records:
- executable: `f7bc584904b2b035200e5fffd13a54baf726e2c81dbd6c22d868fdea96e48a2e`;
- `game.toml`: `71eb8891d76ce567e913c8fa5740bc05d20c379cb57ccf7c6d0e2e6ccef13a5e`.

## Source revision and pinned dependencies

The project root configuration used for this build corresponds to `main` at `020b554bd431ce08e0977c1e073150746318ba0e` (the `recomp-ui` submodule URL correction). The relevant source pins are:

| Component | Exact revision / version |
|---|---|
| Project root | `020b554bd431ce08e0977c1e073150746318ba0e` |
| PSXRecomp | `b55dd44151ba76cc5c2d8ba8ee32cec34e527300` |
| Project's recomp-ui fork | `027080943a8df2a54e3162dce42f722389a8aa29` |
| Nested Rewind snapshot backend (rbengine) | `28a2a472986a7d692d0378a22e756b0936413507` |
| SDL | `3.4.10`, SDL revision `SDL-release-3.4.10-0-g8e37db5e7` |
| libwebp | commit `4fa21912338357f89e4fd51cf2368325b59e9bd9` |
| libchdr | vendored source archive pin `6cde5348eb118da3baf94f75a69577a005a484fd` |

A clean checkout must initialize all nested submodules, not only the top-level PSXRecomp directory:

```sh
git submodule update --init --recursive

test "$(git -C psxrecomp rev-parse HEAD)" = \
  "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
test "$(git -C recomp-ui rev-parse HEAD)" = \
  "027080943a8df2a54e3162dce42f722389a8aa29"
test "$(git -C psxrecomp/lib/retcomm-rbengine rev-parse HEAD)" = \
  "28a2a472986a7d692d0378a22e756b0936413507"
```

The root project has two submodules: `psxrecomp` and `recomp-ui`. The latter is the maintained project fork, not an optional empty folder. Rewind additionally requires the nested `psxrecomp/lib/retcomm-rbengine` checkout. If any of these directories is empty, the build environment is incomplete; do not turn off UI/Rewind to make the error disappear.

## Toolchain and host tools

The successful build used the official `mstorsjo/llvm-mingw` Linux UCRT x86-64 Actions artifact:

- Repository: `mstorsjo/llvm-mingw`.
- Artifact: `linux-ucrt-x86_64-toolchain`, artifact ID `17310055600`, workflow run `50450053200`.
- The downloaded ZIP was 86,178,730 bytes; SHA-256 `1f552e0854992fb50b8e9402d1b4fd96cfc264808ae828bac9ab4d6cdcd215f9`.
- Its `versions.txt` identifies Nightly 2026-12-19, LLVM commit `3a4d2c195d1cb0c2c0096103ac5f68f42cdc1b3f`, and mingw-w64 commit `d3ebccee8801867aaeb0fe8c0e813945392718e1`.
- Compiler identifies as Clang `24.0.0git`, target `x86_64-w64-windows-gnu`.

The build host tools were CMake 3.31.6 and Ninja 1.12.1. The actual compiler wrappers were:
- `x86_64-w64-mingw32-gcc`;
- `x86_64-w64-mingw32-g++`;
- `x86_64-w64-mingw32-windres`;
- `x86_64-w64-mingw32-ar`;
- `x86_64-w64-mingw32-ranlib`.

The C++ flag `-include exception` was required for this Clang/TOML dependency combination so `std::terminate` has its declaration. It is a toolchain compatibility flag, not a game-code patch.

## Required local inputs

The proprietary/original program input and generated C units stay local; they are not committed to public `main`. Before configuring:

1. Restore the original PS-X EXE input into the path expected by the local `game.toml`.
2. Restore the generated main executable dispatcher and all 37 full-C shards under `generated/`.
3. Restore the static overlay dispatcher and its four C shards under `generated/overlays/`.
4. Keep the framework's OpenBIOS source/license available through the pinned PSXRecomp checkout.

The completed build used 37 main full-C shards plus the main dispatcher, and four static overlay C shards plus their dispatcher. The CMake option `PSXRECOMP_REQUIRE_GAME_C=ON` makes the build fail rather than silently produce a runtime without the generated program.

Do not upload original game inputs or generated game C to the public repository. The build-input Actions artifact used during this work was `esvb-native-port-source` (artifact ID `17319557052`, workflow run `50512781207`, SHA-256 `9b78f3164c411fde37960f43681c4483c9134c0fe19f93245e268448ed127f05`). Actions artifacts expire; retain the user's original local inputs and generated C separately.

## Dependency source overrides

To avoid relying on a network download during CMake configuration, the successful build supplied source directories for SDL3 and libwebp:

- `PSX_SDL3_SOURCE_DIR` pointed at the source extracted from the pinned PSXRecomp archive `third_party/SDL3-3.4.10.tar.gz`. Archive SHA-256: `12b34280415ec8418c864408b93d008a20a6530687ee613d60bfbd20411f2785`.
- `PSX_LIBWEBP_SOURCE_DIR` pointed at libwebp commit `4fa21912338357f89e4fd51cf2368325b59e9bd9`. Source tarball SHA-256: `923f3382a47a2af185c3240c954cf004428b237bd7317413a95146d01eb4b94b`.
- libchdr was taken from the pinned PSXRecomp vendored archive; its archive SHA-256 is `a222b1f1c842f988c2aad51e5f56ba94a423ed87ccab71f1abdb757caa7444f5`.

The environment variables must be set before the CMake configure command. Example paths below are placeholders; use the actual extracted source directories:

```sh
export LLVM_MINGW_ROOT=/opt/llvm-mingw-nightly-ucrt-ubuntu-22.04-x86_64
export PATH="$LLVM_MINGW_ROOT/bin:$PATH"
export PSX_SDL3_SOURCE_DIR=/opt/deps/SDL3-3.4.10
export PSX_LIBWEBP_SOURCE_DIR=/opt/deps/libwebp
```

The build log confirms SDL3 configured as a Windows target with Windows video, OpenGL, HIDAPI and the following joystick drivers: DirectInput, HIDAPI, Raw Input, WGI and XInput. SDL3 was built as a static library; `SDL3.dll` is not an executable import.

## Exact CMake configuration

This is the configure command used for the successful build. It deliberately enables each requested feature explicitly:

```sh
cmake -S . -B build-windows -G Ninja \
  -DCMAKE_SYSTEM_NAME=Windows \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
  -DCMAKE_C_COMPILER="$LLVM_MINGW_ROOT/bin/x86_64-w64-mingw32-gcc" \
  -DCMAKE_CXX_COMPILER="$LLVM_MINGW_ROOT/bin/x86_64-w64-mingw32-g++" \
  -DCMAKE_RC_COMPILER="$LLVM_MINGW_ROOT/bin/x86_64-w64-mingw32-windres" \
  -DCMAKE_AR="$LLVM_MINGW_ROOT/bin/x86_64-w64-mingw32-ar" \
  -DCMAKE_RANLIB="$LLVM_MINGW_ROOT/bin/x86_64-w64-mingw32-ranlib" \
  -DCMAKE_CXX_FLAGS="-include exception" \
  -DPSXRECOMP_REQUIRE_GAME_C=ON \
  -DPSXRECOMP_BIOS_STALE_FATAL=ON \
  -DPSXRECOMP_FORCE_SETUP_HOST=OFF \
  -DPSXRECOMP_ALLOW_NO_BIOS=OFF \
  -DPSXRECOMP_BIOS_STEMS=OpenBIOS \
  -DPSX_RECOMP_UI=ON \
  -DRECOMP_UI_ENABLE_MODS=ON \
  -DPSX_REWIND=ON \
  -DPSX_NETPLAY=OFF \
  -DPSX_SDL_BACKEND=SDL3 \
  -DPSX_SDL3_FETCH=ON \
  -DPSX_STATIC_RUNTIME=ON
```

Then build the actual runtime target (not the controller probe and not a Linux target):

```sh
cmake --build build-windows --target psx-runtime --parallel 2
```

A repeat invocation with the same configuration also completed successfully (exit code 0), rechecked generated game C, restaged the mod catalog and printed:

```text
[psx-runtime] staged mod catalog OK: 13 package(s) = 0 game-owned + 13 framework-owned, all under mods/bundled, no mods/packages
```

## Feature inclusion evidence

These are build-graph/compiler facts, not guesses based solely on CMake option values:

- **PGXP:** the root runtime call passes the `PGXP` target option. `compile_commands.json` contains `PSX_PGXP=1`; PGXP implementation/session objects and `mod_builtin_pgxp.c` were compiled.
- **Mods UI:** the project fork's `recomp-ui` sources were compiled, including its SDL3 platform implementation, ImGui launcher, ImGui core and SDL3/OpenGL3 backends. `compile_commands.json` contains `RECOMP_UI_ENABLE_MODS=1`.
- **Rewind:** CMake reports the pinned `rewind snap_ring` backend. The build compiled `psx_rewind.c`, `mod_builtin_rewind.c` and the real `rbe_snap_ring.c` implementation from the nested rbengine pin. Compile definitions include `RECOMP_UI_PSX_HAS_REWIND=1` and `PSX_HAS_RBENGINE_SNAP=1`.
- **Bundled mods:** the CMake/Ninja staging step created and then verified 13 package manifests under `<exe-dir>/mods/bundled`: 0 game-owned and 13 framework-owned. The legacy `mods/packages` directory was not used. All 13 manifests are present in the portable ZIP, including Internal Resolution, PGXP and Rewind.
- **Controller routing:** the build applies `cmake/ApplyControllerInputPatch.cmake` to the pinned runtime. It disables the Flydigi HIDAPI subdriver while leaving SDL HIDAPI globally enabled, and adds candidate/open/P1 diagnostics. `game.toml` locks the pad mode to digital and selects the XInput endpoint identified by the supplied probe logs.
- **OpenGL and Windows input:** SDL3 configure output reports `Platform: Windows`, `SDL_OPENGL=ON`, `SDL_HIDAPI=ON`, `SDL_XINPUT=ON`, with joystick drivers `dinput hidapi rawinput virtual wgi xinput`.

## PE and package verification

The following checks passed on the completed executable:

```sh
file build-windows/EsVb.exe
# PE32+ executable for MS Windows 6.00 (GUI), x86-64

llvm-readobj --file-headers build-windows/EsVb.exe
# Machine: IMAGE_FILE_MACHINE_AMD64
# Subsystem: IMAGE_SUBSYSTEM_WINDOWS_GUI

llvm-objdump -p build-windows/EsVb.exe
# Includes OPENGL32.dll and Windows system/UCRT imports.
# No SDL3.dll import: SDL3 is statically linked.

find build-windows/mods/bundled -name manifest.toml | wc -l
# 13
```

The executable is PE32+ AMD64, Windows GUI subsystem. The import table includes `OPENGL32.dll`; no `SDL3.dll` import exists. The CMake and Ninja logs, CMake cache and compile database were retained locally during this build. Their SHA-256 values are:

| Evidence file | SHA-256 |
|---|---|
| `configure-windows-full.log` | `8053f3ee48c0ddcf512cd560a6fd641584f2f0991bc938f94de940e9b46befbf` |
| `build-windows-full.log` | `b41f6bff14ed267b37e37f417aba149ed3fe2f4a1dd756e1a4cbd840acd21d98` |
| `build-windows/CMakeCache.txt` | `ef430f6650b144aa5bc64c7b7eeadfb6ba2566f4a217452d5df9a79f83b95188` |
| `build-windows/compile_commands.json` | `0fa3dec6c18bc0193ba764ba4caca555cb21dde7a84612b941726b99b916fc66` |

## Runtime verification boundary

**Confirmed:** Windows x64 PE build, link, GUI subsystem, OpenGL import, SDL3 static linkage, compilation of PGXP/UI/Rewind, and the 13-package `mods/bundled` stage/check.

**Not yet confirmed:** opening the GUI on an actual Windows desktop, visually navigating the Mods page, using a physical controller with the final executable, or entering gameplay. Those require a Windows desktop/device run.

The supplied local materials contain extracted program/media files, not a sector-accurate disc image. The portable ZIP therefore does not contain a complete CUE/BIN or CHD. The launcher expects the user to select a full disc image through `START_ESVB.bat`; do not synthesize a CUE from extracted files. No claim of successful game boot is made.

## Maintenance rule

Do not report that a Windows compiler is unavailable merely because the current shell does not have a preinstalled MinGW/MSVC command. This project has a demonstrated Linux-to-Windows route: restore the pinned llvm-mingw UCRT toolchain, initialize all three source pins, restore the private generated C/input files, set the SDL3/libwebp source overrides, and run the exact CMake/build commands above. If a later environment lacks one of these inputs, identify that specific missing input and restore it from its pinned source; do not disable PGXP, UI, Mods or Rewind to get a misleading partial build.


## 2026-12-20 — Overlay-cache patch included in a fresh full-feature EsVb Windows build

This is a new root-project build performed after the archived overlay-cache correction was integrated through CMake. It supersedes the earlier executable/package hashes above for this patch-validation checkpoint.

### Source pins and patch
- EsVb working tree: synchronized integration branch, exact recursive dependency checkout.
- PSXRecomp: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
- recomp-ui: `027080943a8df2a54e3162dce42f722389a8aa29`.
- nested rbengine: `28a2a472986a7d692d0378a22e756b0936413507`.
- Overlay patch decompressed SHA-256: `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`.
- The CMake helper applied the patch on first configure and reported `already applied` on the repeat configure. The controller-source patch likewise passed repeat-application checks.

### Root target result
- Full root target: `psx-runtime`, output `EsVb.exe`, Ninja 726/726, exit 0.
- PE: Windows PE32+ AMD64, GUI subsystem, 54,901,248 bytes, SHA-256 `3a8be9023cc1dbee97cb3809a41cb66006c17ef68d41a240871017c15b4ef633`.
- Main generated code: 37 full-C shards + dispatcher. Static EPICA overlays: 4 per-image C shards + dispatcher. All were compiled into the product target.
- Feature evidence: PGXP compile definition; shared recomp-ui + Mods UI; Rewind and actual nested rbengine snapshot ring; 13 framework-owned mod manifests staged in `mods/bundled`.
- SDL3 is static; PE imports system `OPENGL32.dll`, not `SDL3.dll`. Vulkan SDK/`glslc` unavailable in this environment, so the Vulkan renderer was a software stub; game config uses OpenGL.
- Build log warnings include generated-MIPS tautological self-comparisons and one independent out-of-bounds warning in `psx_debug_menu_host_json()`: `g_players[1].kind` when `PSX_MAX_PLAYERS=1`. No unrelated runtime changes were made.

### Portable package and validation boundary
- Updated local package: `EsVb-Windows-x64-overlay-cache-validated.zip`, SHA-256 `4ada0d9e59f5c4f852cf719c6d58e709dcc56f7b51268170fd98d272d9cec104`. It keeps the known launcher, assets, BIOS/license, game input EXE and all 13 bundled package manifests, replacing only the new executable and `game.toml` and regenerating `SHA256SUMS.txt`.
- ZIP CRC validation passed. This package was built locally; no proprietary game inputs/generated C were committed or uploaded.
- No Windows desktop launch or physical controller test was possible here (no Wine). The original ZIP does not contain a sector-accurate CUE/BIN/CHD, so no disc boot/gameplay or actual overlay transition/reset/savestate test is claimed.

- Final portable package includes the matching `EsVb.execution.json` sidecar (SHA-256 `106835988af2f23b632e4cebd4af373154165574c30a348288a8a6cba2ce6cbc`); final archive contains 39 files and 13 bundled manifests, CRC verified. Final ZIP SHA-256: `4ada0d9e59f5c4f852cf719c6d58e709dcc56f7b51268170fd98d272d9cec104`.

- Release staging reran `release_stage.py stage-execution`: the execution identity was found inside the PE and the sidecar was bound to this exact executable. `release_stage.py stage-mods` independently verified and staged all 13 packages against the build-published catalog. Final sidecar SHA-256: `106835988af2f23b632e4cebd4af373154165574c30a348288a8a6cba2ce6cbc`; final portable ZIP SHA-256: `4ada0d9e59f5c4f852cf719c6d58e709dcc56f7b51268170fd98d272d9cec104`.
