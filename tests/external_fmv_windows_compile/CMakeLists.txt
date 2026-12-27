cmake_minimum_required(VERSION 3.20)
# The user-runnable regression compiles the production C writer and C++ harness.
project(esvb_external_fmv_windows_compile LANGUAGES C CXX)
find_package(Threads REQUIRED)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(external_fmv_windows_compile
    ../../runtime/external_fmv_media_foundation.cpp
    host_api_stubs.cpp)
target_include_directories(external_fmv_windows_compile PRIVATE
    ../../psxrecomp/runtime/include)
target_compile_features(external_fmv_windows_compile PRIVATE cxx_std_17)
target_link_libraries(external_fmv_windows_compile PRIVATE
    mfplat mfreadwrite mfuuid ole32 Threads::Threads)


# Build the same production FMV index writer regression that runs in Linux CI.
# This is a Windows-runnable test binary, not a game-launch wrapper. Its test
# synthesizes tagged source frames for all three verified SetLoc ranges and
# validates the actual FMVHD003 writer/finalization code.
find_package(SDL3 CONFIG REQUIRED COMPONENTS SDL3-static)
add_executable(fmv_index_writer_test
    ../../psxrecomp/runtime/tests/test_gpu_fmv_hd.cpp
    ../../psxrecomp/runtime/src/gpu_fmv_hd.c)
target_include_directories(fmv_index_writer_test PRIVATE
    ../../psxrecomp/runtime/include)
target_compile_definitions(fmv_index_writer_test PRIVATE
    SDL_MAIN_HANDLED PSX_SDL3=1 PSX_FMV_HD_TESTING=1)
target_link_libraries(fmv_index_writer_test PRIVATE SDL3::SDL3-static)
if(MINGW)
    target_link_options(fmv_index_writer_test PRIVATE
        -static -static-libgcc -static-libstdc++)
endif()
