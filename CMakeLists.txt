cmake_minimum_required(VERSION 3.20)
project(EsVbRecompiled LANGUAGES C CXX)

set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH
    "Path to the pinned PSXRecomp framework")
if(NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR
        "PSXRecomp is missing at ${PSXRECOMP_ROOT}. Run:\n"
        "  git submodule update --init --recursive\n"
        "or set -DPSXRECOMP_ROOT=<framework checkout>.")
endif()

# No launcher/UI submodule is needed for the initial native port.
set(PSX_RECOMP_UI OFF CACHE BOOL "Build without the optional launcher UI" FORCE)
set(PSX_NETPLAY OFF CACHE BOOL "Netplay is not part of the initial port" FORCE)
set(PSX_REWIND OFF CACHE BOOL "Rewind is not part of the initial port" FORCE)

include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/ApplyControllerInputPatch.cmake")

include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

psxrecomp_add_game_runtime(psx-runtime
    WINDOW_TITLE "EsVb"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    MAX_PLAYERS 1
    GEN_MARKER "generated/SLPS_014.65_dispatch.c"
    # Forwarded to psxrecomp_add_runtime_target; keep before GEN_FULL_GLOB,
    # which the game-runtime wrapper parses as a multi-value argument.
    GAME_OVERLAY_STATIC_C "${CMAKE_CURRENT_SOURCE_DIR}/generated/overlays/overlays_static.c"
    GEN_FULL_GLOB "generated/SLPS_014.65_full_*.c"
)

foreach(_runtime_config game.toml)
    add_custom_command(TARGET psx-runtime POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/${_runtime_config}"
            "$<TARGET_FILE_DIR:psx-runtime>/${_runtime_config}"
        VERBATIM)
endforeach()
