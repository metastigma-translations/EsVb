# EsVb Windows x64 build — 2026-12-19

## Confirmed build result

- **Confirmed:** the root EsVb target `psx-runtime` was cross-compiled and linked as `EsVb.exe`, a PE32+ AMD64 executable with the Windows GUI subsystem.
- Output: 70,595,584 bytes (68 MiB).
- SHA-256: `a19ede8ad40f3576fdd76377493996a6a9aeb8d7fc73813a6575a2444355b380`.
- The linked title includes the generated `SLPS_014.65` main EXE translation (dispatcher + 37 full-C shards), the static EPICA overlay dispatcher/four shards, and the pinned PSXRecomp runtime at `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
- A subsequent Ninja target invocation completed successfully and re-verified generated C and the staged 12-package bundled mod catalog.

## Windows host configuration

- Toolchain: `llvm-mingw` Linux UCRT x86-64 cross-toolchain, Clang 24.0.0git, target `x86_64-w64-mingw32`.
- CMake: `CMAKE_SYSTEM_NAME=Windows`, Release, Ninja, static SDL3, zlib FetchContent, libchdr, pinned libwebp decoder; MSVC runtime selection set to static.
- `PSXRECOMP_REQUIRE_GAME_C=ON`; root CMake explicitly reports linking generated game C for `SLPS_014.65_dispatch.c`.
- Vulkan/OpenXR/Netplay/UI/Rewind compile features disabled for this first Windows milestone. The game config selects OpenGL.
- Clang needed `-include exception` to supply a direct standard header for `std::terminate` in the TOML dependency. This is a local compiler compatibility flag, not a source or submodule patch.
- SDL3 configured with the Windows video driver and joystick backends `dinput`, `hidapi`, `rawinput`, `wgi`, and `xinput`. OpenGL resolves to `opengl32`.
- SDL3, zlib, WebP decoder and libchdr are statically linked. PE import inspection shows Windows system DLLs/API-set UCRT imports only; there is no SDL3 DLL dependency.

## PE verification

- `file`: `PE32+ executable for MS Windows 6.00 (GUI), x86-64`.
- LLVM PE inspection: machine `IMAGE_FILE_MACHINE_AMD64`; subsystem `IMAGE_SUBSYSTEM_WINDOWS_GUI`; import table includes `OPENGL32.dll`, `USER32.dll`, `KERNEL32.dll`, `SETUPAPI.dll`, `WINMM.dll`, `WS2_32.dll`, and UCRT API-set DLLs.
- ZIP package: `EsVb-Windows-x64.zip` contains the executable, matching game config, BIOS and license, all 12 bundled mod manifests, and the extracted input files supplied in the Library archive. The package SHA-256 is `6f8717d3845f15d2fd402844129c34cc1a703f82ebfb41c5540d300fce012c97`.

## Explicit verification boundary

- **Not yet confirmed:** executing this PE on an actual Windows desktop, creating a visible SDL window there, connecting a physical gamepad, or booting into gameplay. This Linux container has no Wine/Windows desktop or physical controller.
- The PE is a Windows GUI build, not the previous Linux dummy/offscreen ELF. OpenGL and SDL Windows input backends are compiled and linked; physical hardware behavior still requires a Windows run.
- The available original archive contains extracted `SLPS_014.65`, `EPICA.BIN`, `STELLA.XA`, and `SYSTEM.CNF`, not a sector-accurate disc image. For game boot, the user must supply the original full `.cue` plus referenced track files, or an equivalent `.chd`/`.iso`, via `--disc <path>` or the launcher. Do not synthesize the track layout from the extracted-file archive.
- No generated C, proprietary game inputs, executable or toolchain was committed to this public repository. The binary and portable ZIP are conversation artifacts, not repository assets.
- EsVb main remains on its existing PSXRecomp submodule pin; no upstream fork or PR was created.
