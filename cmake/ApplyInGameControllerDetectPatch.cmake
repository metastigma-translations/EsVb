if(NOT DEFINED PSXRECOMP_ROOT)
    message(FATAL_ERROR "PSXRECOMP_ROOT must be set before applying the in-game controller detection patch")
endif()

set(_runtime_main "${PSXRECOMP_ROOT}/runtime/src/main.cpp")
set(_runtime_menu "${PSXRECOMP_ROOT}/runtime/src/psx_runtime_menu.c")
set(_runtime_menu_header "${PSXRECOMP_ROOT}/runtime/include/psx_runtime_menu.h")
foreach(_required "${_runtime_main}" "${_runtime_menu}" "${_runtime_menu_header}")
    if(NOT EXISTS "${_required}")
        message(FATAL_ERROR "Pinned PSXRecomp menu/controller source not found: ${_required}")
    endif()
endforeach()

file(READ "${_runtime_main}" _main)
set(_main_original "${_main}")
file(READ "${_runtime_menu}" _menu)
set(_menu_original "${_menu}")
file(READ "${_runtime_menu_header}" _header)
set(_header_original "${_header}")

macro(_patch_once _var _old _new _description)
    string(FIND "${${_var}}" "${_old}" _patch_pos)
    if(_patch_pos EQUAL -1)
        message(FATAL_ERROR "Controller detection patch refused: ${_description} anchor not found")
    endif()
    string(REPLACE "${_old}" "${_new}" ${_var} "${${_var}}")
endmacro()

# Extend the built-in one-disc Game menu with a one-shot active-pad detector.
if(NOT _header MATCHES "PSX_MENU_ACTION_DETECT_CONTROLLER")
    _patch_once(_header [=[
    PSX_MENU_SETTING_COUNT
};
]=] [=[
    PSX_MENU_SETTING_COUNT
};
enum PsxRuntimeMenuAction {
    PSX_MENU_ACTION_DETECT_CONTROLLER = 100
};
]=] "runtime menu action enum")
endif()

if(NOT _header MATCHES "psx_runtime_menu_set_status")
    _patch_once(_header
        "void psx_runtime_menu_set_host(const PsxRuntimeMenuHost *host);"
        "void psx_runtime_menu_set_host(const PsxRuntimeMenuHost *host);\nvoid psx_runtime_menu_set_status(const char *text);"
        "runtime menu status declaration")
endif()

if(NOT _menu MATCHES "input.detect_controller")
    _patch_once(_menu
        "static RecompRuntimeUiItem s_items[2 + PSX_MENU_SETTING_COUNT + 1];"
        "static RecompRuntimeUiItem s_items[2 + PSX_MENU_SETTING_COUNT + 2];"
        "runtime menu item capacity")

    _patch_once(_menu [=[static const RecompRuntimeUiItem s_resume_item =
]=] [=[static const RecompRuntimeUiItem s_detect_controller_item =
    {"input.detect_controller", "Input", "Detect active controller",
     "Select this row, then press any button on the controller you want to use.",
     RECOMP_RUNTIME_UI_ACTION, 0, 0, 0, NULL, 0, NULL};
static const RecompRuntimeUiItem s_resume_item =
]=] "runtime menu Resume item")

    _patch_once(_menu [=[    const int setting = setting_of(item);
    if (setting >= 0)
]=] [=[    const int setting = setting_of(item);
    if (!strcmp(item->key, "input.detect_controller"))
        return s_have_host && s_host.set &&
            (!s_host.enabled || s_host.enabled(s_host.context, PSX_MENU_ACTION_DETECT_CONTROLLER));
    if (setting >= 0)
]=] "runtime menu enabled callback")

    _patch_once(_menu [=[    if (!strcmp(item->key, "media.insert")) {
        psx_runtime_menu_insert();
    } else {
        recomp_runtime_ui_close(s_ui);
    }
]=] [=[    if (!strcmp(item->key, "input.detect_controller")) {
        const int allowed = s_have_host && s_host.set &&
            (!s_host.enabled || s_host.enabled(s_host.context, PSX_MENU_ACTION_DETECT_CONTROLLER));
        if (allowed && s_host.set(s_host.context, PSX_MENU_ACTION_DETECT_CONTROLLER, 1))
            psx_runtime_menu_set_status("Press any button on the controller to detect it.");
        else
            psx_runtime_menu_set_status("Controller detection is unavailable.");
    } else if (!strcmp(item->key, "media.insert")) {
        psx_runtime_menu_insert();
    } else {
        recomp_runtime_ui_close(s_ui);
    }
]=] "runtime menu action callback")

    _patch_once(_menu [=[    if (s_have_host)
        for (int i = 0; i < PSX_MENU_SETTING_COUNT; ++i) s_items[n++] = s_setting_items[i];
    s_items[n++] = s_resume_item;
]=] [=[    if (s_have_host) {
        for (int i = 0; i < PSX_MENU_SETTING_COUNT; ++i) s_items[n++] = s_setting_items[i];
        s_items[n++] = s_detect_controller_item;
    }
    s_items[n++] = s_resume_item;
]=] "runtime menu item initialization")

    _patch_once(_menu [=[void psx_runtime_menu_set_host(const PsxRuntimeMenuHost *host) {
    s_have_host = host && host->get && host->set;
    if (s_have_host) s_host = *host;
    else memset(&s_host, 0, sizeof s_host);
}
]=] [=[void psx_runtime_menu_set_host(const PsxRuntimeMenuHost *host) {
    s_have_host = host && host->get && host->set;
    if (s_have_host) s_host = *host;
    else memset(&s_host, 0, sizeof s_host);
}
void psx_runtime_menu_set_status(const char *text) {
    if (!s_ui) return;
    if (text && text[0]) {
        snprintf(s_status, sizeof s_status, "%s", text);
        recomp_runtime_ui_set_status(s_ui, s_status);
    } else {
        s_status[0] = 0;
        recomp_runtime_ui_set_status(s_ui, NULL);
    }
}
]=] "runtime menu host setter")

    _patch_once(_menu
        "    recomp_runtime_ui_set_status(s_ui, NULL);"
        "    psx_runtime_menu_set_status(NULL);"
        "runtime menu status reset")

    _patch_once(_menu
        "void psx_runtime_menu_set_host(const PsxRuntimeMenuHost *host) { (void)host; }"
        "void psx_runtime_menu_set_host(const PsxRuntimeMenuHost *host) { (void)host; }\nvoid psx_runtime_menu_set_status(const char *text) { (void)text; }"
        "runtime menu non-launcher stub")
endif()

# UI callbacks may run off-thread; apply the selected device on the SDL main thread.
if(NOT _main MATCHES "g_runtime_controller_detect_pending")
    _patch_once(_main [=[static int runtime_menu_window_width(void) {
]=] [=[static std::atomic<int> g_runtime_controller_detect_pending{0};
static int runtime_menu_window_width(void) {
]=] "runtime menu width")

    _patch_once(_main [=[static int runtime_menu_setting_set(void*, int setting, int value) {
    switch (setting) {
]=] [=[static int runtime_menu_setting_set(void*, int setting, int value) {
    if (setting == PSX_MENU_ACTION_DETECT_CONTROLLER) {
        if (value != 1 || g_ovl_lock_device || psx_netplay_active()) return 0;
        g_runtime_controller_detect_pending.store(1);
        return 1;
    }
    switch (setting) {
]=] "runtime menu setting setter")

    _patch_once(_main [=[static int runtime_menu_setting_enabled(void*, int setting) {
    /* Fullscreen owns the window size; leave windowed mode to resize. */
]=] [=[static int runtime_menu_setting_enabled(void*, int setting) {
    if (setting == PSX_MENU_ACTION_DETECT_CONTROLLER)
        return !g_ovl_lock_device && !psx_netplay_active();
    /* Fullscreen owns the window size; leave windowed mode to resize. */
]=] "runtime menu setting enabled")

    _patch_once(_main [=[static bool drain_host_events() {
]=] [=[static bool runtime_controller_detect_event(const SDL_Event& ev);
static bool drain_host_events() {
]=] "main host-event forward declaration")

    _patch_once(_main [=[static int runtime_menu_setting_set(void*, int setting, int value) {
]=] [=[struct RuntimeControllerDetectHandle {
    SDL_GameController *handle = nullptr;
    SDL_JoystickID instance = -1;
    char guid[40] = {0};
    char name[128] = {0};
};
static std::vector<RuntimeControllerDetectHandle> g_runtime_controller_detect_handles;

static void runtime_controller_detect_close_handles(void) {
    for (auto &candidate : g_runtime_controller_detect_handles) {
        if (candidate.handle) SDL_GameControllerClose(candidate.handle);
    }
    g_runtime_controller_detect_handles.clear();
}

static void runtime_controller_detect_begin(void) {
    if (!g_runtime_controller_detect_pending.load()) {
        runtime_controller_detect_close_handles();
        return;
    }
    if (!psx_runtime_menu_is_open() || psx_netplay_active()) {
        g_runtime_controller_detect_pending.store(0);
        runtime_controller_detect_close_handles();
        return;
    }
    if (!g_runtime_controller_detect_handles.empty()) return;

    const int count = SDL_NumJoysticks();
    for (int i = 0; i < count; ++i) {
        if (!SDL_IsGameController(i)) continue;
        RuntimeControllerDetectHandle candidate;
        candidate.instance = SDL_JoystickGetDeviceInstanceID(i);
        if (candidate.instance < 0) continue;
        candidate.handle = SDL_GameControllerOpen(i);
        if (!candidate.handle) continue;
        SDL_JoystickGUID device_guid = SDL_JoystickGetDeviceGUID(i);
        SDL_JoystickGetGUIDString(device_guid, candidate.guid,
                                  (int)sizeof(candidate.guid));
        if (!candidate.guid[0]) {
            SDL_GameControllerClose(candidate.handle);
            continue;
        }
        const char *name = SDL_GameControllerName(candidate.handle);
        std::snprintf(candidate.name, sizeof(candidate.name), "%s",
                      name ? name : "Gamepad");
        g_runtime_controller_detect_handles.push_back(candidate);
    }
    if (g_runtime_controller_detect_handles.empty()) {
        g_runtime_controller_detect_pending.store(0);
        psx_runtime_menu_set_status("No mapped gamepad is available to detect.");
    } else {
        std::fprintf(stdout,
            "psxrecomp input: in-game controller detection armed for %zu SDL endpoints\n",
            g_runtime_controller_detect_handles.size());
    }
}

static bool runtime_controller_detect_event(const SDL_Event& ev) {
    if (!g_runtime_controller_detect_pending.load()) return false;
    if (!psx_runtime_menu_is_open()) {
        g_runtime_controller_detect_pending.store(0);
        runtime_controller_detect_close_handles();
        return false;
    }
    if (psx_netplay_active()) {
        g_runtime_controller_detect_pending.store(0);
        runtime_controller_detect_close_handles();
        psx_runtime_menu_set_status("Controller detection was cancelled by netplay.");
        return false;
    }
    if (ev.type == SDL_CONTROLLERDEVICEADDED ||
        ev.type == SDL_CONTROLLERDEVICEREMOVED) {
        runtime_controller_detect_close_handles();
        runtime_controller_detect_begin();
        return false;
    }

    SDL_JoystickID instance = -1;
    bool pressed = false;
#if defined(PSX_SDL3)
    if (ev.type == SDL_EVENT_GAMEPAD_BUTTON_DOWN) {
        instance = ev.gbutton.which;
        pressed = true;
    } else if (ev.type == SDL_EVENT_GAMEPAD_AXIS_MOTION &&
               (ev.gaxis.value >= 12000 || ev.gaxis.value <= -12000)) {
        instance = ev.gaxis.which;
        pressed = true;
    }
#else
    if (ev.type == SDL_CONTROLLERBUTTONDOWN) {
        instance = ev.cbutton.which;
        pressed = true;
    } else if (ev.type == SDL_CONTROLLERAXISMOTION &&
               (ev.caxis.value >= 12000 || ev.caxis.value <= -12000)) {
        instance = ev.caxis.which;
        pressed = true;
    }
#endif
    if (!pressed || instance < 0) return false;

    const RuntimeControllerDetectHandle *found = nullptr;
    for (const auto &candidate : g_runtime_controller_detect_handles) {
        if (candidate.instance == instance) {
            found = &candidate;
            break;
        }
    }
    if (!found) return false;

    char guid[40] = {0};
    char name[128] = {0};
    std::snprintf(guid, sizeof(guid), "%s", found->guid);
    std::snprintf(name, sizeof(name), "%s", found->name);
    runtime_controller_detect_close_handles();

    PlayerInput& player = g_players[0];
    const int previous_kind = player.kind;
    const int previous_mode = player.mode;
    const SDL_JoystickID previous_instance = player.preferred_instance;
    const std::string previous_guid = player.guid;
    std::string previous_device;
    switch (previous_kind) {
    case 0: previous_device = "none"; break;
    case 1: previous_device = "keyboard"; break;
    case 3: previous_device = "mouse"; break;
    case 4: previous_device = "guncon"; break;
    default: previous_device = previous_guid.empty() ? "gamepad" : previous_guid; break;
    }

    close_player(player);
    set_player_device(player, guid, previous_mode);
    player.preferred_instance = instance;
    refresh_player_devices();
    if (!player.handle || player.instance != instance) {
        close_player(player);
        set_player_device(player, previous_device, previous_mode);
        player.preferred_instance = previous_instance;
        refresh_player_devices();
        g_runtime_controller_detect_pending.store(0);
        psx_runtime_menu_set_status("The detected controller could not be activated.");
        return true;
    }

    bool saved = false;
#if defined(RECOMP_LAUNCHER)
    if (!g_overlay_settings_path.empty()) {
        try {
            PSXRecompV4::UserSettings settings =
                PSXRecompV4::load_user_settings(g_overlay_settings_path);
            if (!settings.parse_error) {
                settings.p_device[0] = guid;
                settings.has_p_device[0] = true;
                saved = PSXRecompV4::save_user_settings(g_overlay_settings_path, settings);
            }
        } catch (...) {
            saved = false;
        }
    }
#endif
    char message[192] = {0};
    if (saved)
        std::snprintf(message, sizeof(message), "Controller detected and saved: %s", name);
    else
        std::snprintf(message, sizeof(message), "Controller detected for this session: %s", name);
    std::fprintf(stdout,
        "psxrecomp input: in-game detection selected P1 instance=%d GUID=%s name=\"%s\" saved=%s\n",
        (int)instance, guid, name, saved ? "yes" : "no");
    psx_runtime_menu_set_status(message);
    host_osd_push(message, 2500);
    g_runtime_controller_detect_pending.store(0);
    return true;
}

static int runtime_menu_setting_set(void*, int setting, int value) {
]=] "controller detection implementation after runtime declarations")

    _patch_once(_main [=[static bool drain_host_events() {
    SDL_Event ev;
]=] [=[static bool drain_host_events() {
    runtime_controller_detect_begin();
    SDL_Event ev;
]=] "main host-event detection begin")

    _patch_once(_main [=[        /* In-game overlay provider sees events first (host_overlay.h P3). */
        if (psx_host_input_sink_dispatch(&ev)) continue;]=] [=[        if (runtime_controller_detect_event(ev)) continue;
        /* In-game overlay provider sees events first (host_overlay.h P3). */
        if (psx_host_input_sink_dispatch(&ev)) continue;]=] "main host-event dispatch")
endif()

if(NOT "${_header}" STREQUAL "${_header_original}")
    file(WRITE "${_runtime_menu_header}" "${_header}")
endif()
if(NOT "${_menu}" STREQUAL "${_menu_original}")
    file(WRITE "${_runtime_menu}" "${_menu}")
endif()
if(NOT "${_main}" STREQUAL "${_main_original}")
    file(WRITE "${_runtime_main}" "${_main}")
    message(STATUS "Applied EsVb in-game active-controller detection to pinned PSXRecomp runtime")
else()
    message(STATUS "EsVb in-game active-controller detection already applied")
endif()
