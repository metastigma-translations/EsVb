if(NOT DEFINED PSXRECOMP_ROOT OR NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR "ApplyExternalFMVVulkanPatch requires the pinned PSXRECOMP_ROOT.")
endif()

message(STATUS "EsVb external FMV Vulkan patch: verifying presentation layer...")
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(_external_fmv_vulkan_patcher "${CMAKE_CURRENT_LIST_DIR}/../tools/port/apply_external_fmv_vulkan_patch.py")
set(_external_fmv_vulkan_patch "${CMAKE_CURRENT_LIST_DIR}/../patches/upstream/psxrecomp-external-fmv-vulkan.patch")
execute_process(
    COMMAND "${Python3_EXECUTABLE}" "${_external_fmv_vulkan_patcher}"
            --framework "${PSXRECOMP_ROOT}" --patch "${_external_fmv_vulkan_patch}"
    RESULT_VARIABLE _external_fmv_vulkan_result
)
if(NOT _external_fmv_vulkan_result EQUAL 0)
    message(FATAL_ERROR
        "External-FMV Vulkan runtime patch failed (exit ${_external_fmv_vulkan_result}).")
endif()
