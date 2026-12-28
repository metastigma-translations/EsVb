#!/usr/bin/env python3
"""Extract the exact runtime hotplug monitor from pinned main.cpp for an SDL3 compile check."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys


PREFIX = r"""#define PSX_SDL3 1
#include "psx_sdl.h"
#include <cstdio>
#include <string>
#include <vector>

struct PlayerInput {
    int kind = 0;
    int mode = 0;
    SDL_GameController *handle = nullptr;
    SDL_JoystickID instance = -1;
    SDL_JoystickID preferred_instance = -1;
    char guid[40] = {};
    bool steering_wheel = false;
    bool rumble_known = false;
    bool rumble_warned = false;
};

static PlayerInput g_players[1];

static bool psx_netplay_active(void) { return false; }
static bool psx_controller_name_is_wheel(const char *) { return false; }
static void host_osd_push(const char *, int) {}
static void refresh_player_devices(void) {}
static void close_player(PlayerInput& player) {
    if (player.handle) SDL_GameControllerClose(player.handle);
    player.handle = nullptr;
}
static void set_player_device(PlayerInput& player, const std::string& device, int mode) {
    player.kind = 2;
    player.mode = mode;
    std::snprintf(player.guid, sizeof(player.guid), "%s", device.c_str());
}

"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source = args.source.read_text(encoding="utf-8")
    begin_marker = "struct RuntimeControllerMonitorEntry {"
    end_marker = "static bool drain_host_events() {"
    begin = source.find(begin_marker)
    end = source.find(end_marker, begin + len(begin_marker))
    if begin < 0 or end < 0 or end <= begin:
        raise SystemExit("Could not locate exact runtime controller monitor block in main.cpp")
    block = source[begin:end].rstrip()
    if "runtime_controller_monitor_input" not in block or "SDL_GameControllerOpen(i)" not in block:
        raise SystemExit("Extracted controller monitor block is incomplete")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(PREFIX + block + "\nint main() { return 0; }\n", encoding="utf-8", newline="\n")
    print(f"Extracted {len(block.splitlines())} runtime monitor lines for SDL3 compilation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
