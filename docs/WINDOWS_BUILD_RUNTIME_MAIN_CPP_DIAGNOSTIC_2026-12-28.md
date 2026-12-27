# Windows runtime compile stall: main.cpp diagnosis checkpoint — 2026-12-28

## User-visible build state

The user's latest Windows run now passes CMake configure and successfully applies the Overlay, External-FMV, Controller and Vulkan-FMV patch layers. CMake generates the Ninja graph, then the helper requests:

`cmake --build ... --parallel 12 --target esvb-stage-runtime-dependencies`

The visible build output reaches:

`[10/13] Building CXX object CMakeFiles/psx-runtime.dir/psxrecomp/runtime/src/main.cpp.obj`

No compiler diagnostic, non-zero exit, or link error appears in the supplied excerpt. The last visible Ninja progress line alone cannot prove a process hang; Ninja reports completed jobs, so a long-running translation unit leaves progress stationary.

## Confirmed source/target relationships

- EsVb's root CMake file defines `esvb-stage-runtime-dependencies` using `$<TARGET_FILE_DIR:psx-runtime>` and `$<TARGET_RUNTIME_DLLS:psx-runtime>`. This stages runtime DLLs but also makes the runtime executable a build dependency; the stage target is not a packaging-only command.
- At pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, `runtime/runtime.cmake` lists `runtime/src/main.cpp` as the first entry in `PSXRECOMP_RUNTIME_SOURCES`.
- The exact pinned `runtime/src/main.cpp` fetched from GitHub has 25,628 lines and 1,250,722 UTF-8 characters (blob `4bcea640f10eddb7eadd447a11865e0cc15629c7`). It is materially larger than an ordinary runtime source translation unit.
- The same pinned runtime applies the target-scoped Release/RelWithDebInfo/MinSizeRel IPO property when `PSX_RUNTIME_IPO=ON`; the module `cmake/psx_runtime_ipo.cmake` describes this as experimental runtime IPO.
- The pinned CLI's product build chooses `CMAKE_BUILD_PARALLEL_LEVEL` when set, otherwise `os.cpu_count()`. The user's log shows 12 parallel jobs, matching a 12-logical-CPU default. The helper currently does not set an explicit build parallelism limit or pass `--no-lto`.
- The helper does not delete the Ninja cache at this stage; its build target reuses `build-indexless-win64`.

## Confirmed vs open

**Confirmed:** CMake configuration and all four patch layers succeeded. The build reached the real C++ runtime compilation. The specific outstanding task shown is `main.cpp.obj`, not CMake configure or game-C generation.

**Plausible but unconfirmed:** High compile time or memory pressure from this large Release/IPO C++ translation unit, potentially amplified by 12-way build concurrency.

**Open:** Whether `clang++.exe` is actively consuming CPU, blocked on I/O, or memory-starved. The transcript does not include process CPU deltas, working set, available RAM, compiler command line, or elapsed compile time.

## Immediate discriminator

Sample `clang++.exe`, `ninja.exe` and `cmake.exe` CPU-time deltas over 8–10 seconds, alongside working-set memory and thread counts. A rising clang++ CPU counter means compilation is progressing even while Ninja's visible step number is unchanged. A flat CPU counter across repeated samples warrants inspecting disk/commit pressure and then retrying the same retained cache with `CMAKE_BUILD_PARALLEL_LEVEL=2`; do not delete the cache, reset submodules, regenerate game C, or touch the original CUE/BIN. Consider disabling runtime IPO only if the low-parallelism run still shows a reproducible compiler/resource stall.

## Verification boundary

No change to the runtime source, compiler flags, or build helper has been made from this diagnosis alone. No claim is made that the compile is hung or that a replacement executable exists. The previous installed `EsVb.exe` must remain untouched until the new product is fully built and verified.
