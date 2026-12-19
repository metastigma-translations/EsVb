if(NOT DEFINED PSXRECOMP_ROOT)
    message(FATAL_ERROR "PSXRECOMP_ROOT must be set before applying the controller patch")
endif()

set(_runtime_main "${PSXRECOMP_ROOT}/runtime/src/main.cpp")
if(NOT EXISTS "${_runtime_main}")
    message(FATAL_ERROR "Pinned PSXRecomp runtime source not found: ${_runtime_main}")
endif()

file(READ "${_runtime_main}" _runtime_source)

# This build uses Vader 4 Pro in standard XInput mode. SDL 3.4+ enables its
# proprietary Flydigi HIDAPI driver by inheriting the global HIDAPI=1 hint.
# Disable only that subdriver so the Windows XInput backend owns the XInput
# interface; other HIDAPI devices (including Steam virtual controllers) stay on.
set(_old_hint [=[
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "1");
]=])
set(_new_hint [=[
    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "1");
    SDL_SetHint("SDL_JOYSTICK_HIDAPI_FLYDIGI", "0");
]=])
if(NOT _runtime_source MATCHES "SDL_JOYSTICK_HIDAPI_FLYDIGI")
    string(FIND "${_runtime_source}" "${_old_hint}" _hint_pos)
    if(_hint_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: expected SDL HIDAPI hint anchor was not found in ${_runtime_main}")
    endif()
    string(REPLACE "${_old_hint}" "${_new_hint}" _runtime_source "${_runtime_source}")
endif()

# Log devices skipped by SDL_IsGameController and report empty/open failure.
# This does not change the existing gamepad-selection policy.
set(_old_filter [=[
    for (int i = 0; i < joysticks; i++) {
        if (!SDL_IsGameController(i)) continue;
]=])
set(_new_filter [=[
    int gamepad_candidates = 0;
    for (int i = 0; i < joysticks; i++) {
        if (!SDL_IsGameController(i)) {
            SDL_JoystickGUID ignored_guid = SDL_JoystickGetDeviceGUID(i);
            char ignored_guid_text[40] = {0};
            SDL_JoystickGetGUIDString(ignored_guid, ignored_guid_text,
                                      (int)sizeof(ignored_guid_text));
            const unsigned ignored_vid =
                (unsigned)ignored_guid.data[4] | ((unsigned)ignored_guid.data[5] << 8);
            const unsigned ignored_pid =
                (unsigned)ignored_guid.data[8] | ((unsigned)ignored_guid.data[9] << 8);
            std::fprintf(stdout,
                "psxrecomp runtime: SDL joystick index %d rejected by SDL_IsGameController "
                "(VID:PID=%04x:%04x GUID=%s)\n",
                i, ignored_vid, ignored_pid, ignored_guid_text);
            continue;
        }
        ++gamepad_candidates;
]=])
if(NOT _runtime_source MATCHES "gamepad_candidates")
    string(FIND "${_runtime_source}" "${_old_filter}" _filter_pos)
    if(_filter_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: expected SDL_IsGameController filter was not found")
    endif()
    string(REPLACE "${_old_filter}" "${_new_filter}" _runtime_source "${_runtime_source}")
endif()

set(_old_no_device [=[
    if (chosen < 0) return;
]=])
set(_new_no_device [=[
    if (chosen < 0) {
        std::fprintf(stderr,
            "psxrecomp runtime: no SDL GameController for slot %d "
            "(SDL joysticks=%d, gamepad candidates=%d)\n",
            self_slot + 1, joysticks, gamepad_candidates);
        return;
    }
]=])
if(NOT _runtime_source MATCHES "no SDL GameController for slot")
    string(FIND "${_runtime_source}" "${_old_no_device}" _no_device_pos)
    if(_no_device_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: missing no-device return anchor")
    endif()
    string(REPLACE "${_old_no_device}" "${_new_no_device}" _runtime_source "${_runtime_source}")
endif()

set(_old_open_end [=[
        p.rumble_warned = false;
    }
}

/* Forward the emulated DualShock's two motors
]=])
set(_new_open_end [=[
        p.rumble_warned = false;
    } else {
        std::fprintf(stderr,
            "psxrecomp runtime: SDL_GameControllerOpen failed for slot %d, "
            "device index %d: %s\n",
            self_slot + 1, chosen, SDL_GetError());
    }
}

/* Forward the emulated DualShock's two motors
]=])
if(NOT _runtime_source MATCHES "SDL_GameControllerOpen failed for slot")
    string(FIND "${_runtime_source}" "${_old_open_end}" _open_end_pos)
    if(_open_end_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: missing controller-open diagnostic anchor")
    endif()
    string(REPLACE "${_old_open_end}" "${_new_open_end}" _runtime_source "${_runtime_source}")
endif()

file(WRITE "${_runtime_main}" "${_runtime_source}")
message(STATUS "Applied EsVb Flydigi XInput routing and controller diagnostics to pinned PSXRecomp runtime")