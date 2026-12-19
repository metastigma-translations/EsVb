# Apply the game-specific PSXRecomp correction before runtime/runtime.cmake is
# included. The helper verifies the exact submodule pin and patch digest, then
# uses git apply --check plus a reverse-check for an idempotent application.
find_package(Python3 3.8 COMPONENTS Interpreter REQUIRED)
execute_process(
    COMMAND "\${Python3_EXECUTABLE}"
            "\${CMAKE_CURRENT_LIST_DIR}/../tools/port/apply_overlay_validation_patch.py"
            --target "\${PSXRECOMP_ROOT}"
    WORKING_DIRECTORY "\${CMAKE_CURRENT_LIST_DIR}/.."
    RESULT_VARIABLE _overlay_patch_result
    OUTPUT_VARIABLE _overlay_patch_stdout
    ERROR_VARIABLE _overlay_patch_stderr
)
if(NOT _overlay_patch_result EQUAL 0)
    message(FATAL_ERROR
        "EsVb could not apply the pinned overlay-validation correction.\n"
        "stdout: \${_overlay_patch_stdout}\n"
        "stderr: \${_overlay_patch_stderr}")
endif()
string(STRIP "\${_overlay_patch_stdout}" _overlay_patch_stdout)
message(STATUS "\${_overlay_patch_stdout}")
