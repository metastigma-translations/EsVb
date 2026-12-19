# Windows controller assignment diagnosis — 2026-12-19

## Confirmed cause of "controller not seen"

- The supplied `input.ini` content is a **button mapping**, not the player/device assignment. Its `[mapping]` section translates SDL GameController sources (A/B/X/Y, d-pad, triggers and axes) into PSX pad buttons after a controller has been opened.
- In the Release runtime, Player 1 starts as `keyboard` unless the game config `[controller] p1_device` or persisted `settings.toml [controller] p1_device` changes the source. This default is explicit in `runtime/src/main.cpp` around the `player_device[]` initialization: Debug builds default to `auto`, Release builds default to `keyboard`.
- `input.ini [controller] device = 0` is parsed into `controller_device_index`, but repository search confirms that variable is not read anywhere else. It currently does not select a controller or route it to Player 1.
- The runtime only opens entries for which `SDL_IsGameController(i)` is true. It then uses SDL GameController button/axis names to evaluate the configured mappings. An unrecognized raw joystick needs a valid SDL GameController mapping before it can feed this path.
- A saved `settings.toml [controller] p1_device` overrides the game.toml default; the launcher may also change and persist the assignment.

## Fix applied

- `game.toml` now declares `[controller] p1_device = "gamepad"`, so a fresh Release install defaults Player 1 to the first recognized SDL GameController.
- The portable Windows controller-fix overlay adds `START_ESVB.ps1` and replaces `START_ESVB.bat`. The script passes `--set controller.p1_device="gamepad"` for this launch. This run-only override takes priority over an old saved keyboard assignment without overwriting the user's settings.
- The overlay intentionally does not replace `input.ini`; user's button map remains unchanged.
- `--set` parser accepts `controller.p1_device` through the same validated per-player setting family used by the runtime; its semantics are a run-only setting.

## Remaining hardware verification

- The current build host has no physical Windows controller and no Windows desktop/Wine, so device enumeration and actual button delivery cannot be tested here.
- If the fixed launcher still produces no input, next determine whether Windows exposes the pad in `joy.cpl` and whether SDL classifies it as a GameController. Record the exact controller make/model and connect path (USB/Bluetooth/Steam Input); do not change the user's button map before that evidence exists.


## Vader 4 Pro / SDL input path — confirmed source checkpoint (2026-12-19)

### Confirmed

- The user's `game.toml` key `[controller] p1_device = "gamepad"` is a recognized runtime key: the pinned PSXRecomp `recompiler/src/config_loader.cpp` reads it at lines 1256–1260 into `default_p1_device` and sets `has_default_p1_device`.
- Runtime applies that setting to Player 1 at `runtime/src/main.cpp` lines 20842–20845. `set_player_device()` maps `gamepad` to controller kind 2 at lines 6786–6791.
- `open_player()` scans `SDL_NumJoysticks()`, drops every entry for which `SDL_IsGameController(i)` is false, and then calls `SDL_GameControllerOpen()`. If no qualifying device is found, it returns silently. Its success path logs the opened controller name; the no-device/no-open paths have no equivalent diagnostic.
- On the normal Windows startup path, runtime sets `SDL_HINT_JOYSTICK_HIDAPI=1` and `SDL_HINT_JOYSTICK_RAWINPUT=0` before `SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER)`. It also enables HIDAPI Xbox and Steam subdrivers. In SDL 3.4.10, the Flydigi HIDAPI subdriver's enable predicate inherits `SDL_HINT_JOYSTICK_HIDAPI` when `SDL_HINT_JOYSTICK_HIDAPI_FLYDIGI` is unset, so the source-level default is enabled when this SDL source is actually linked.
- SDL 3.4.10 source contains the Flydigi HIDAPI driver and identifies Vader 4 Pro device IDs 85, 91 and 105 as `SDL_FLYDIGI_VADER4_PRO`.

### Corrected / still unproven

- The exact SDL version compiled into the supplied `EsVb.exe` has **not** been proven from the executable or retained build log. The pinned PSXRecomp CMake does `find_package(SDL3 3.4 CONFIG QUIET)` first and accepts an already available SDL3 package; when one is found it skips the pinned SDL3 FetchContent archive. Therefore the dependency manifest's SDL 3.4.10 pin does not, by itself, prove this particular EXE used 3.4.10.
- Windows device visibility in the OS does not establish that SDL enumerates the receiver as a GameController. No hardware observation from SDL exists yet.

### Next action

Build a standalone Windows x64 diagnostic executable against the exact SDL 3.4.10 source archive and identical SDL hints. It must report SDL runtime version, every joystick's name/path/VID/PID/GUID/type, `SDL_IsGamepad`, raw joystick open/counts, gamepad open result, and live button/axis events. Use that result to choose the runtime fix; do not alter the user's `input.ini`, `game.toml`, or keyboard bindings as an experiment.
