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
