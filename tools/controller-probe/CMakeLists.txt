cmake_minimum_required(VERSION 3.24)
project(esvb_controller_probe LANGUAGES C CXX)

include(FetchContent)
set(SDL_SHARED OFF CACHE BOOL "" FORCE)
set(SDL_STATIC ON CACHE BOOL "" FORCE)
set(SDL_TEST_LIBRARY OFF CACHE BOOL "" FORCE)
set(SDL_TESTS OFF CACHE BOOL "" FORCE)
set(SDL_EXAMPLES OFF CACHE BOOL "" FORCE)
set(SDL_INSTALL OFF CACHE BOOL "" FORCE)
set(SDL_HIDAPI ON CACHE BOOL "" FORCE)
set(SDL_HIDAPI_JOYSTICK ON CACHE BOOL "" FORCE)
set(SDL_JOYSTICK ON CACHE BOOL "" FORCE)

FetchContent_Declare(SDL3
    GIT_REPOSITORY https://github.com/libsdl-org/SDL.git
    GIT_TAG release-3.4.10
    GIT_SHALLOW TRUE
)
FetchContent_MakeAvailable(SDL3)

add_executable(esvb_controller_probe main.c)
target_link_libraries(esvb_controller_probe PRIVATE SDL3::SDL3-static)

if(DEFINED RUNTIME_MONITOR_COMPILE_SOURCE)
    if(NOT EXISTS "${RUNTIME_MONITOR_COMPILE_SOURCE}")
        message(FATAL_ERROR "Runtime monitor compile fixture is missing: ${RUNTIME_MONITOR_COMPILE_SOURCE}")
    endif()
    if(NOT DEFINED PSXRECOMP_ROOT OR NOT EXISTS "${PSXRECOMP_ROOT}/runtime/include/psx_sdl.h")
        message(FATAL_ERROR "PSXRECOMP_ROOT must point to the pinned runtime source")
    endif()
    add_executable(esvb_runtime_monitor_compile "${RUNTIME_MONITOR_COMPILE_SOURCE}")
    target_include_directories(esvb_runtime_monitor_compile PRIVATE
        "${PSXRECOMP_ROOT}/runtime/include")
    target_link_libraries(esvb_runtime_monitor_compile PRIVATE SDL3::SDL3-static)
    target_compile_features(esvb_runtime_monitor_compile PRIVATE cxx_std_17)
endif()
