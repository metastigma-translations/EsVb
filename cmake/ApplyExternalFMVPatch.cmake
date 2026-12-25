if(NOT DEFINED PSXRECOMP_ROOT OR NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR "ApplyExternalFMVPatch requires the pinned PSXRECOMP_ROOT.")
endif()

find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(_external_fmv_patcher "${CMAKE_CURRENT_LIST_DIR}/../tools/port/apply_external_fmv_patch.py")
set(_external_fmv_patch "${CMAKE_CURRENT_LIST_DIR}/../patches/upstream/psxrecomp-external-fmv.patch")
execute_process(
    COMMAND "${Python3_EXECUTABLE}" "${_external_fmv_patcher}"
            --framework "${PSXRECOMP_ROOT}" --patch "${_external_fmv_patch}"
    RESULT_VARIABLE _external_fmv_result
    OUTPUT_VARIABLE _external_fmv_stdout
    ERROR_VARIABLE _external_fmv_stderr)
if(NOT _external_fmv_result EQUAL 0)
    message(FATAL_ERROR
        "External FMV runtime patch failed:\n${_external_fmv_stdout}\n${_external_fmv_stderr}")
endif()
message(STATUS "${_external_fmv_stdout}")
