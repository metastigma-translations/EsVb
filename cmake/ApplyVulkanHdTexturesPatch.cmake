# Apply the guarded Vulkan HD-texture resolver patch before the pinned
# PSXRecomp runtime CMake project is included. The patcher refuses any other
# framework commit and is idempotent on a previously patched checkout.
if(NOT DEFINED PSXRECOMP_ROOT)
    set(PSXRECOMP_ROOT "\${CMAKE_CURRENT_LIST_DIR}/../psxrecomp")
endif()
find_package(Python3 3.8 COMPONENTS Interpreter REQUIRED)
execute_process(
    COMMAND "\${Python3_EXECUTABLE}"
            "\${CMAKE_CURRENT_LIST_DIR}/../tools/port/apply_vulkan_hd_textures_patch.py"
            --framework "\${PSXRECOMP_ROOT}"
    WORKING_DIRECTORY "\${CMAKE_CURRENT_LIST_DIR}/.."
    RESULT_VARIABLE _vulkan_hd_patch_result
    OUTPUT_VARIABLE _vulkan_hd_patch_stdout
    ERROR_VARIABLE _vulkan_hd_patch_stderr
)
if(NOT _vulkan_hd_patch_result EQUAL 0)
    message(FATAL_ERROR
        "EsVb could not apply the pinned Vulkan HD-texture patch.\n"
        "stdout: \${_vulkan_hd_patch_stdout}\n"
        "stderr: \${_vulkan_hd_patch_stderr}")
endif()
string(STRIP "\${_vulkan_hd_patch_stdout}" _vulkan_hd_patch_stdout)
message(STATUS "\${_vulkan_hd_patch_stdout}")
