cmake_minimum_required(VERSION 3.20)
project(esvb_external_fmv_windows_compile LANGUAGES CXX)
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
