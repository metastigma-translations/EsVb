if(NOT DEFINED PSXRECOMP_ROOT)
    message(FATAL_ERROR "PSXRECOMP_ROOT must be set before applying the controller patch")
endif()

set(_runtime_main "${PSXRECOMP_ROOT}/runtime/src/main.cpp")
if(NOT EXISTS "${_runtime_main}")
    message(FATAL_ERROR "Pinned PSXRecomp runtime source not found: ${_runtime_main}")
endif()

file(READ "${_runtime_main}" _runtime_source)
set(_runtime_source_original "${_runtime_source}")

# Vader 4 Pro is being used in standard XInput mode. Keep SDL HIDAPI enabled
# for other controller families and Steam, but disable the proprietary Flydigi
# HIDAPI subdriver so the Windows XInput backend owns the receiver's XInput path.
set(_old_hint [=[    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "1");]=])
set(_new_hint [=[    SDL_SetHint(SDL_HINT_JOYSTICK_HIDAPI, "1");
    SDL_SetHint("SDL_JOYSTICK_HIDAPI_FLYDIGI", "0");]=])
if(NOT _runtime_source MATCHES "SDL_JOYSTICK_HIDAPI_FLYDIGI")
    string(FIND "${_runtime_source}" "${_old_hint}" _hint_pos)
    if(_hint_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: SDL HIDAPI hint anchor not found in ${_runtime_main}")
    endif()
    string(REPLACE "${_old_hint}" "${_new_hint}" _runtime_source "${_runtime_source}")
endif()

# The original selection silently discarded SDL joysticks without gamepad mappings.
# Log their VID/PID/GUID and report no-candidate/open failures for the next diagnosis.
set(_old_filter [=[    for (int i = 0; i < joysticks; i++) {
        if (!SDL_IsGameController(i)) continue;]=])
set(_new_filter [=[    int gamepad_candidates = 0;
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
        SDL_JoystickGUID candidate_guid = SDL_JoystickGetDeviceGUID(i);
        char candidate_guid_text[40] = {0};
        SDL_JoystickGetGUIDString(candidate_guid, candidate_guid_text,
                                  (int)sizeof(candidate_guid_text));
        const unsigned candidate_vid =
            (unsigned)candidate_guid.data[4] | ((unsigned)candidate_guid.data[5] << 8);
        const unsigned candidate_pid =
            (unsigned)candidate_guid.data[8] | ((unsigned)candidate_guid.data[9] << 8);
        const SDL_JoystickID candidate_instance = SDL_JoystickGetDeviceInstanceID(i);
        std::fprintf(stdout,
            "psxrecomp runtime: SDL GameController candidate index %d instance %d "
            "(VID:PID=%04x:%04x GUID=%s)\\n",
            i, (int)candidate_instance, candidate_vid, candidate_pid,
            candidate_guid_text);]=])
if(NOT _runtime_source MATCHES "gamepad_candidates")
    string(FIND "${_runtime_source}" "${_old_filter}" _filter_pos)
    if(_filter_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: SDL_IsGameController filter not found")
    endif()
    string(REPLACE "${_old_filter}" "${_new_filter}" _runtime_source "${_runtime_source}")
endif()

set(_old_no_device [=[    if (chosen < 0) return;]=])
set(_new_no_device [=[    if (chosen < 0) {
        std::fprintf(stderr,
            "psxrecomp runtime: no SDL GameController for slot %d "
            "(SDL joysticks=%d, gamepad candidates=%d)\n",
            self_slot + 1, joysticks, gamepad_candidates);
        return;
    }]=])
if(NOT _runtime_source MATCHES "no SDL GameController for slot")
    string(FIND "${_runtime_source}" "${_old_no_device}" _no_device_pos)
    if(_no_device_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: no-device anchor not found")
    endif()
    string(REPLACE "${_old_no_device}" "${_new_no_device}" _runtime_source "${_runtime_source}")
endif()

set(_old_open_end "        p.rumble_known = false;\n        p.rumble_warned = false;\n    }\n}\n")
set(_new_open_end [=[        p.rumble_known = false;
        p.rumble_warned = false;
    } else {
        std::fprintf(stderr,
            "psxrecomp runtime: SDL_GameControllerOpen failed for slot %d, "
            "device index %d: %s\n",
            self_slot + 1, chosen, SDL_GetError());
    }
}
]=])
if(NOT _runtime_source MATCHES "SDL_GameControllerOpen failed for slot")
    string(FIND "${_runtime_source}" "${_old_open_end}" _open_end_pos)
    if(_open_end_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: controller-open diagnostic anchor not found")
    endif()
    string(REPLACE "${_old_open_end}" "${_new_open_end}" _runtime_source "${_runtime_source}")
endif()

set(_old_startup [=[
    refresh_player_devices();  /* open SDL handles to match the player config */
]=])
set(_new_startup [=[
    refresh_player_devices();  /* open SDL handles to match the player config */
    for (int s = 0; s < PSX_MAX_PLAYERS; ++s) {
        const PlayerInput& input = g_players[s];
        std::fprintf(stdout,
            "psxrecomp runtime: Player %d source kind=%d GUID=%s preferred_instance=%d "
            "opened=%s live_instance=%d\n",
            s + 1, input.kind, input.guid[0] ? input.guid : "(auto)",
            (int)input.preferred_instance, input.handle ? "yes" : "no",
            (int)input.instance);
    }
]=])
if(NOT _runtime_source MATCHES "Player %d source kind=")
    string(FIND "${_runtime_source}" "${_old_startup}" _startup_pos)
    if(_startup_pos EQUAL -1)
        message(FATAL_ERROR "Controller patch refused: P1 startup log anchor was not found")
    endif()
    string(REPLACE "${_old_startup}" "${_new_startup}" _runtime_source "${_runtime_source}")
endif()
if(NOT "${_runtime_source}" STREQUAL "${_runtime_source_original}")
    file(WRITE "${_runtime_main}" "${_runtime_source}")
    message(STATUS "Applied EsVb Flydigi XInput routing and controller diagnostics to pinned PSXRecomp runtime")
else()
    message(STATUS "EsVb controller patch already applied; pinned PSXRecomp runtime unchanged")
endif()
message(STATUS "Applied EsVb Flydigi XInput routing and controller diagnostics to pinned PSXRecomp runtime")