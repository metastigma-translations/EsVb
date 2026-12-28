if(NOT DEFINED PSXRECOMP_ROOT)
    message(FATAL_ERROR "PSXRECOMP_ROOT must be set before applying runtime controller auto-detection")
endif()

set(_runtime_main "${PSXRECOMP_ROOT}/runtime/src/main.cpp")
set(_runtime_menu "${PSXRECOMP_ROOT}/runtime/src/psx_runtime_menu.c")
set(_runtime_menu_header "${PSXRECOMP_ROOT}/runtime/include/psx_runtime_menu.h")
foreach(_required "${_runtime_main}" "${_runtime_menu}" "${_runtime_menu_header}")
    if(NOT EXISTS "${_required}")
        message(FATAL_ERROR "Pinned PSXRecomp source not found: ${_required}")
    endif()
endforeach()

file(READ "${_runtime_main}" _main)
set(_main_original "${_main}")
file(READ "${_runtime_menu}" _menu)
set(_menu_original "${_menu}")
file(READ "${_runtime_menu_header}" _header)
set(_header_original "${_header}")

# Clean up the previous incorrect PS1 menu chooser experiment in already
# patched local submodule worktrees. These replacements are no-ops on clean CI.
string(REPLACE [=[
enum PsxRuntimeMenuAction {
    PSX_MENU_ACTION_DETECT_CONTROLLER = 100
};
]=] "" _header "${_header}")
string(REPLACE [=[
void psx_runtime_menu_set_status(const char *text);
]=] "" _header "${_header}")
string(REPLACE "static RecompRuntimeUiItem s_items[2 + PSX_MENU_SETTING_COUNT + 2];"
               "static RecompRuntimeUiItem s_items[2 + PSX_MENU_SETTING_COUNT + 1];"
               _menu "${_menu}")
string(REPLACE [=[
static const RecompRuntimeUiItem s_detect_controller_item =
    {"input.detect_controller", "Input", "Detect active controller",
     "Select this row, then press any button on the controller you want to use.",
     RECOMP_RUNTIME_UI_ACTION, 0, 0, 0, NULL, 0, NULL};
]=] "" _menu "${_menu}")
string(REPLACE [=[
    if (!strcmp(item->key, "input.detect_controller"))
        return s_have_host && s_host.set &&
            (!s_host.enabled || s_host.enabled(s_host.context, PSX_MENU_ACTION_DETECT_CONTROLLER));
]=] "" _menu "${_menu}")
string(REPLACE [=[
    if (!strcmp(item->key, "input.detect_controller")) {
        const int allowed = s_have_host && s_host.set &&
            (!s_host.enabled || s_host.enabled(s_host.context, PSX_MENU_ACTION_DETECT_CONTROLLER));
        if (allowed && s_host.set(s_host.context, PSX_MENU_ACTION_DETECT_CONTROLLER, 1))
            psx_runtime_menu_set_status("Press any button on the controller to detect it.");
        else
            psx_runtime_menu_set_status("Controller detection is unavailable.");
    } else if (!strcmp(item->key, "media.insert")) {
]=] [=[
    if (!strcmp(item->key, "media.insert")) {
]=] _menu "${_menu}")
string(REPLACE [=[
    if (s_have_host) {
        for (int i = 0; i < PSX_MENU_SETTING_COUNT; ++i) s_items[n++] = s_setting_items[i];
        s_items[n++] = s_detect_controller_item;
    }
    s_items[n++] = s_resume_item;
]=] [=[
    if (s_have_host)
        for (int i = 0; i < PSX_MENU_SETTING_COUNT; ++i) s_items[n++] = s_setting_items[i];
    s_items[n++] = s_resume_item;
]=] _menu "${_menu}")
string(FIND "${_menu}" "void psx_runtime_menu_set_status(const char *text) {" _legacy_status_start)
if(NOT _legacy_status_start EQUAL -1)
    string(FIND "${_menu}" "static int enabled(void *ctx, const RecompRuntimeUiItem *item) {" _legacy_status_end)
    if(_legacy_status_end EQUAL -1 OR _legacy_status_end LESS _legacy_status_start)
        message(FATAL_ERROR "Could not safely remove previous runtime menu status helper")
    endif()
    string(SUBSTRING "${_menu}" 0 ${_legacy_status_start} _menu_before_status)
    string(SUBSTRING "${_menu}" ${_legacy_status_end} -1 _menu_after_status)
    set(_menu "${_menu_before_status}${_menu_after_status}")
endif()
string(REPLACE "    psx_runtime_menu_set_status(NULL);" "    recomp_runtime_ui_set_status(s_ui, NULL);" _menu "${_menu}")
string(REPLACE [=[
void psx_runtime_menu_set_status(const char *text) { (void)text; }
]=] "" _menu "${_menu}")

# Remove the previous runtime-side menu action and scanner.
string(REPLACE [=[
static std::atomic<int> g_runtime_controller_detect_pending{0};
]=] "" _main "${_main}")
string(REPLACE [=[
    if (setting == PSX_MENU_ACTION_DETECT_CONTROLLER) {
        if (value != 1 || g_ovl_lock_device || psx_netplay_active()) return 0;
        g_runtime_controller_detect_pending.store(1);
        return 1;
    }
]=] "" _main "${_main}")
string(REPLACE [=[
    if (setting == PSX_MENU_ACTION_DETECT_CONTROLLER)
        return !g_ovl_lock_device && !psx_netplay_active();
]=] "" _main "${_main}")
string(REPLACE [=[
static bool runtime_controller_detect_event(const SDL_Event& ev);
]=] "" _main "${_main}")
string(REPLACE [=[
    runtime_controller_detect_begin();
]=] "" _main "${_main}")
string(REPLACE [=[
        if (runtime_controller_detect_event(ev)) continue;
]=] "" _main "${_main}")
string(FIND "${_main}" "struct RuntimeControllerDetectHandle {" _legacy_scanner_start)
if(NOT _legacy_scanner_start EQUAL -1)
    string(FIND "${_main}" "static int runtime_menu_setting_set(void*, int setting, int value) {" _legacy_scanner_end)
    if(_legacy_scanner_end EQUAL -1 OR _legacy_scanner_end LESS _legacy_scanner_start)
        message(FATAL_ERROR "Could not safely remove previous runtime controller scanner")
    endif()
    string(SUBSTRING "${_main}" 0 ${_legacy_scanner_start} _main_before_legacy_scanner)
    string(SUBSTRING "${_main}" ${_legacy_scanner_end} -1 _main_after_legacy_scanner)
    set(_main "${_main_before_legacy_scanner}${_main_after_legacy_scanner}")
endif()

# Open every mapped endpoint. A real button/axis event, not enumeration order,
# identifies which XInput slot is actually carrying the physical controller.
if(NOT _main MATCHES "runtime_controller_monitor_refresh")
    set(_old [=[static bool drain_host_events() {
]=])
    set(_new [=[struct RuntimeControllerMonitorEntry {
    SDL_GameController *handle = nullptr;
    SDL_JoystickID instance = -1;
    char guid[40] = {};
};
static std::vector<RuntimeControllerMonitorEntry> g_runtime_controller_monitor_entries;
static bool g_runtime_controller_monitor_armed = false;

static void runtime_controller_monitor_close(void) {
    for (auto &entry : g_runtime_controller_monitor_entries) {
        if (entry.handle) SDL_GameControllerClose(entry.handle);
    }
    g_runtime_controller_monitor_entries.clear();
    g_runtime_controller_monitor_armed = false;
}

static void runtime_controller_monitor_refresh(void) {
    runtime_controller_monitor_close();
    const int count = SDL_NumJoysticks();
    for (int i = 0; i < count; ++i) {
        if (!SDL_IsGameController(i)) continue;
        RuntimeControllerMonitorEntry entry;
        entry.instance = SDL_JoystickGetDeviceInstanceID(i);
        if (entry.instance < 0) continue;
        SDL_JoystickGUID device_guid = SDL_JoystickGetDeviceGUID(i);
        SDL_JoystickGetGUIDString(device_guid, entry.guid, (int)sizeof(entry.guid));
        if (!entry.guid[0]) continue;
        entry.handle = SDL_GameControllerOpen(i);
        if (!entry.handle) continue;
        g_runtime_controller_monitor_entries.push_back(entry);
    }
    g_runtime_controller_monitor_armed = true;
}

static void runtime_controller_monitor_input(const SDL_Event& ev) {
    if (!g_runtime_controller_monitor_armed) return;
    if (psx_netplay_active()) {
        runtime_controller_monitor_close();
        return;
    }

    SDL_JoystickID instance = -1;
    bool input_seen = false;
#if defined(PSX_SDL3)
    if (ev.type == SDL_EVENT_GAMEPAD_BUTTON_DOWN) {
        instance = ev.gbutton.which;
        input_seen = true;
    } else if (ev.type == SDL_EVENT_GAMEPAD_AXIS_MOTION &&
               (ev.gaxis.value >= 12000 || ev.gaxis.value <= -12000)) {
        instance = ev.gaxis.which;
        input_seen = true;
    }
#else
    if (ev.type == SDL_CONTROLLERBUTTONDOWN) {
        instance = ev.cbutton.which;
        input_seen = true;
    } else if (ev.type == SDL_CONTROLLERAXISMOTION &&
               (ev.caxis.value >= 12000 || ev.caxis.value <= -12000)) {
        instance = ev.caxis.which;
        input_seen = true;
    }
#endif
    if (!input_seen || instance < 0) return;

    RuntimeControllerMonitorEntry *found = nullptr;
    for (auto &entry : g_runtime_controller_monitor_entries) {
        if (entry.instance == instance) {
            found = &entry;
            break;
        }
    }
    if (!found) return;

    char detected_guid[40] = {};
    std::snprintf(detected_guid, sizeof(detected_guid), "%s", found->guid);
    SDL_GameController *detected_handle = found->handle;

    PlayerInput& player = g_players[0];
    if (player.kind == 2 && player.instance == instance) {
        runtime_controller_monitor_close();
        return;
    }
    found->handle = nullptr;
    runtime_controller_monitor_close();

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
    set_player_device(player, detected_guid, previous_mode);
    player.handle = detected_handle;
    SDL_Joystick *detected_joy = SDL_GameControllerGetJoystick(player.handle);
    player.instance = detected_joy ? SDL_JoystickInstanceID(detected_joy) : instance;
    player.preferred_instance = player.instance;
    const char *detected_name = SDL_GameControllerName(player.handle);
    player.steering_wheel = psx_controller_name_is_wheel(detected_name);
    player.rumble_known = false;
    player.rumble_warned = false;
    refresh_player_devices();
    if (!player.handle || player.instance != instance) {
        close_player(player);
        set_player_device(player, previous_device, previous_mode);
        player.preferred_instance = previous_instance;
        refresh_player_devices();
        host_osd_push("Controller detection failed", 1800);
        return;
    }

    std::fprintf(stdout, "psxrecomp input: automatic P1 controller selection instance=%d GUID=%s",
                 (int)instance, detected_guid);
    std::fputc(10, stdout);
    host_osd_push("Controller detected", 1500);
}

static bool drain_host_events() {
]=])
    string(FIND "${_main}" "${_old}" _monitor_anchor_pos)
    if(_monitor_anchor_pos EQUAL -1)
        message(FATAL_ERROR "Controller auto-detect patch refused: SDL event loop anchor not found")
    endif()
    string(REPLACE "${_old}" "${_new}" _main "${_main}")

    set(_old [=[static bool drain_host_events() {
    SDL_Event ev;
]=])
    set(_new [=[static bool drain_host_events() {
    static bool monitor_initialized = false;
    if (!monitor_initialized) {
        runtime_controller_monitor_refresh();
        monitor_initialized = true;
    }
    SDL_Event ev;
]=])
    string(FIND "${_main}" "${_old}" _drain_init_pos)
    if(_drain_init_pos EQUAL -1)
        message(FATAL_ERROR "Controller auto-detect patch refused: event-loop initialization anchor not found")
    endif()
    string(REPLACE "${_old}" "${_new}" _main "${_main}")

    set(_old [=[        if (steam_desktop_echo_event(ev)) continue;
        if (psx_local_mouse_event(ev)) continue;]=])
    set(_new [=[        if (steam_desktop_echo_event(ev)) continue;
        runtime_controller_monitor_input(ev);
        if (psx_local_mouse_event(ev)) continue;]=])
    string(FIND "${_main}" "${_old}" _dispatch_pos)
    if(_dispatch_pos EQUAL -1)
        message(FATAL_ERROR "Controller auto-detect patch refused: SDL event dispatch anchor not found")
    endif()
    string(REPLACE "${_old}" "${_new}" _main "${_main}")

    set(_old [=[        } else if (ev.type == SDL_CONTROLLERDEVICEADDED) {
            refresh_player_devices();
        } else if (ev.type == SDL_CONTROLLERDEVICEREMOVED) {]=])
    set(_new [=[        } else if (ev.type == SDL_CONTROLLERDEVICEADDED) {
            refresh_player_devices();
            runtime_controller_monitor_refresh();
        } else if (ev.type == SDL_CONTROLLERDEVICEREMOVED) {]=])
    string(FIND "${_main}" "${_old}" _added_pos)
    if(_added_pos EQUAL -1)
        message(FATAL_ERROR "Controller auto-detect patch refused: gamepad-added event anchor not found")
    endif()
    string(REPLACE "${_old}" "${_new}" _main "${_main}")

    set(_old [=[            if (ours) {
                close_controller();
                refresh_player_devices();
            }
        } else if (ev.type == SDL_CONTROLLERBUTTONDOWN) {]=])
    set(_new [=[            if (ours) {
                close_controller();
                refresh_player_devices();
            }
            runtime_controller_monitor_refresh();
        } else if (ev.type == SDL_CONTROLLERBUTTONDOWN) {]=])
    string(FIND "${_main}" "${_old}" _removed_pos)
    if(_removed_pos EQUAL -1)
        message(FATAL_ERROR "Controller auto-detect patch refused: gamepad-removed event anchor not found")
    endif()
    string(REPLACE "${_old}" "${_new}" _main "${_main}")
endif()

if(NOT "${_main}" STREQUAL "${_main_original}")
    file(WRITE "${_runtime_main}" "${_main}")
endif()
if(NOT "${_menu}" STREQUAL "${_menu_original}")
    file(WRITE "${_runtime_menu}" "${_menu}")
endif()
if(NOT "${_header}" STREQUAL "${_header_original}")
    file(WRITE "${_runtime_menu_header}" "${_header}")
endif()

if(_main MATCHES "runtime_controller_monitor_refresh" AND
   NOT _main MATCHES "runtime_controller_detect_event" AND
   NOT _menu MATCHES "input.detect_controller" AND
   NOT _header MATCHES "PSX_MENU_ACTION_DETECT_CONTROLLER")
    message(STATUS "Applied EsVb automatic runtime controller hotplug detection")
else()
    message(FATAL_ERROR "Controller auto-detect patch verification failed")
endif()
