cmake_minimum_required(VERSION 3.21)
project(EsVbRecompiled LANGUAGES C CXX)

set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH
    "Path to the pinned PSXRecomp framework")
if(NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR
        "PSXRecomp is missing at ${PSXRECOMP_ROOT}. Run:\n"
        "  git submodule update --init --recursive\n"
        "or set -DPSXRECOMP_ROOT=<framework checkout>.")
endif()

# The shared recomp-ui supplies the actual launcher and the Mods page. The
# packages were already staged by the framework, but without this UI there was
# no in-game/launcher surface to configure them.
option(PSX_RECOMP_UI "Build the shared recomp-ui launcher and in-game menu" ON)
option(RECOMP_UI_ENABLE_MODS "Expose the built-in and title-local Mods catalog" ON)
option(PSX_REWIND "Build and expose local rewind support" ON)
set(PSX_NETPLAY OFF CACHE BOOL "Netplay is not part of this single-player port" FORCE)

# Apply the shared runtime patches before the title-local controller
# diagnostics. The FMV patch owns main.cpp too, so applying the controller
# edit first makes the FMV patcher's overlap guard correctly reject it.
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/ApplyOverlayValidationPatch.cmake")
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/ApplyExternalFMVPatch.cmake")
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/ApplyControllerInputPatch.cmake")
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/ApplyRuntimeControllerAutoDetectPatch.cmake")
# The Vulkan FMV layer is last because it extends the already layered main.cpp
# while adding the same external movie lookup to Vulkan's 24-bit presenter.
include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/ApplyExternalFMVVulkanPatch.cmake")

include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

psxrecomp_add_game_runtime(psx-runtime
    # Compile the PGXP hook flavor into this one executable. The generated C
    # already contains PGXP_* hooks; without this flag those calls preprocess
    # away and the PGXP mod cannot deliver full-precision projection tracking.
    PGXP
    WINDOW_TITLE "EsVb"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    MAX_PLAYERS 1
    GEN_MARKER "generated/SLPS_014.65_dispatch.c"
    PRELOADED_MODS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/mods/preloaded"
    # Keep before GEN_FULL_GLOB, which the game-runtime wrapper parses as a
    # multi-value argument.
    GAME_OVERLAY_STATIC_C "${CMAKE_CURRENT_SOURCE_DIR}/generated/overlays/overlays_static.c"
    GEN_FULL_GLOB "generated/SLPS_014.65_full_*.c"
)

# The FMV provider is title-owned code. The runtime patch supplies the stable
# MDEC/LBA and XA-sector bridge; Windows uses in-process Media Foundation.
target_sources(psx-runtime PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/runtime/external_fmv_media_foundation.cpp")
target_include_directories(psx-runtime PRIVATE
    "${PSXRECOMP_ROOT}/runtime/include")
target_compile_features(psx-runtime PRIVATE cxx_std_17)
find_package(Threads REQUIRED)
target_link_libraries(psx-runtime PRIVATE Threads::Threads)
if(WIN32)
    target_link_libraries(psx-runtime PRIVATE mfplat mfreadwrite mfuuid ole32)
endif()

foreach(_runtime_config game.toml)
    add_custom_command(TARGET psx-runtime POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/${_runtime_config}"
            "$<TARGET_FILE_DIR:psx-runtime>/${_runtime_config}"
        VERBATIM)
endforeach()

# Build a portable Windows product, not just a linked EXE. A system/toolchain
# SDL3 package may resolve to SDL3.dll (or another imported shared dependency).
# TARGET_RUNTIME_DLLS exposes the transitive runtime DLL closure; the custom
# target always runs, including when Ninja has no C/C++ work to do.
if(WIN32)
    add_custom_target(esvb-stage-runtime-dependencies
        COMMAND "${CMAKE_COMMAND}"
            "-DPSX_RUNTIME_DIR=$<TARGET_FILE_DIR:psx-runtime>"
            "-DPSX_RUNTIME_DLLS=$<JOIN:$<TARGET_RUNTIME_DLLS:psx-runtime>,|>"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/cmake/StageRuntimeDlls.cmake"
        DEPENDS psx-runtime
        COMMENT "Stage Windows runtime DLL dependencies beside EsVb.exe"
        VERBATIM)
endif()
