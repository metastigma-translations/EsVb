# Apply the game-specific PSXRecomp correction before runtime/runtime.cmake is
# included. Keep the patcher's output visible so a slow Git check cannot look
# like CMake has frozen at Python discovery.
message(STATUS "EsVb overlay patch: verifying pinned PSXRecomp layer...")
find_package(Python3 3.8 COMPONENTS Interpreter REQUIRED)
execute_process(
    COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_LIST_DIR}/../tools/port/apply_overlay_validation_patch.py"
            --target "${PSXRECOMP_ROOT}"
    WORKING_DIRECTORY "${CMAKE_CURRENT_LIST_DIR}/.."
    RESULT_VARIABLE _overlay_patch_result
)
if(NOT _overlay_patch_result EQUAL 0)
    message(FATAL_ERROR
        "EsVb could not apply the pinned overlay-validation correction (exit ${_overlay_patch_result}).")
endif()
