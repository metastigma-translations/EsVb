if(NOT DEFINED PSXRECOMP_ROOT OR NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR "ApplyExternalFMVPatch requires the pinned PSXRECOMP_ROOT.")
endif()

message(STATUS "EsVb external FMV patch: verifying pinned runtime layer...")
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(_external_fmv_patcher "${CMAKE_CURRENT_LIST_DIR}/../tools/port/apply_external_fmv_patch.py")
set(_external_fmv_patch "${CMAKE_CURRENT_LIST_DIR}/../patches/upstream/psxrecomp-external-fmv.patch")
execute_process(
    COMMAND "${Python3_EXECUTABLE}" "${_external_fmv_patcher}"
            --framework "${PSXRECOMP_ROOT}" --patch "${_external_fmv_patch}"
    RESULT_VARIABLE _external_fmv_result
)
if(NOT _external_fmv_result EQUAL 0)
    message(FATAL_ERROR
        "External FMV runtime patch failed (exit ${_external_fmv_result}).")
endif()
