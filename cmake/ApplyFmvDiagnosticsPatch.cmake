# Apply diagnostic-only FMV queue instrumentation to the exact pinned
# PSXRecomp source before the runtime CMake project is included.
find_package(Python3 3.8 COMPONENTS Interpreter REQUIRED)
execute_process(
    COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_LIST_DIR}/../tools/port/apply_fmv_diagnostics_patch.py"
            --target "${PSXRECOMP_ROOT}"
    WORKING_DIRECTORY "${CMAKE_CURRENT_LIST_DIR}/.."
    RESULT_VARIABLE _fmv_patch_result
    OUTPUT_VARIABLE _fmv_patch_stdout
    ERROR_VARIABLE _fmv_patch_stderr
)
if(NOT _fmv_patch_result EQUAL 0)
    message(FATAL_ERROR
        "EsVb could not apply the pinned FMV diagnostics patch.\n"
        "stdout: ${_fmv_patch_stdout}\n"
        "stderr: ${_fmv_patch_stderr}")
endif()
string(STRIP "${_fmv_patch_stdout}" _fmv_patch_stdout)
message(STATUS "${_fmv_patch_stdout}")
