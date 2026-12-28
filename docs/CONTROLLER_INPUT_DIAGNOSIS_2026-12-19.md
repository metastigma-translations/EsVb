# Vader 4 Pro / SDL input diagnosis — 2026-12-19

## User-confirmed operating conditions

- Flydigi Vader 4 Pro.
- Original 2.4 GHz receiver.
- White status light: the controller is in XInput mode.
- Windows already detects the controller.
- The supplied game.toml contains [controller] p1_device = "gamepad".
- The supplied input.ini maps standard SDL GameController names to the PSX pad. Do not ask the user to repeat Windows detection or mode checks.

## Confirmed configuration facts

- input.ini [controller] device=0 is parsed into controller_device_index; the pinned runtime source contains no consumer of that value. It is not Player 1 assignment.
- input.ini [mapping] maps already-opened SDL GameController controls. It does not discover or assign a device.
- The user's game.toml [controller] p1_device="gamepad" is valid. Pinned recompiler/src/config_loader.cpp reads it at lines 1256–1260; runtime/src/main.cpp applies it to Player 1 at lines 20842–20845; set_player_device() converts gamepad to controller kind 2 at lines 6786–6791.
- Release runtime defaults P1 to keyboard when no setting is supplied, but the user's game.toml overrides that default. A persisted settings.toml setting can override game.toml later.
- Correction: an earlier note claimed a portable overlay with START_ESVB.ps1 and a replacement START_ESVB.bat existed. Those files are not in the repository tree. That claim is retracted; no such overlay is part of this fix.

## Confirmed SDL 3.4.10 source behaviour

- EsVb's pinned PSXRecomp startup sets SDL_HINT_JOYSTICK_HIDAPI=1, SDL_HINT_JOYSTICK_RAWINPUT=0, SDL_HINT_JOYSTICK_HIDAPI_XBOX=1, and SDL_HINT_JOYSTICK_HIDAPI_STEAM=1 before SDL initialization.
- SDL 3.4.10's Flydigi HIDAPI driver inherits the global HIDAPI hint if SDL_HINT_JOYSTICK_HIDAPI_FLYDIGI is not set. Its supported-device check uses Flydigi VID/PID identities; its device identity parser maps Vader 4 Pro IDs 85, 91 and 105.
- The Flydigi V2 HIDAPI path reads a status response and marks its HIDAPI joystick unavailable when status byte data[9] is not 1. This path is not the same as the standard Windows XInput backend.
- SDL's driver order puts HIDAPI before the Windows joystick driver. However, SDL 3.4.10 contains an explicit Flydigi V2 exception in HIDAPI_IsDevicePresent(): it skips Flydigi V2 devices when deciding whether to suppress the XInput interface. The source comment says this preserves the XInput interface, though that interface can have no input when the controller is in enhanced mode.
- Windows SDL's XInput backend uses XInputGetCapabilities to enumerate connected XInput pads and reports standard axes/buttons. SDL supplies a generic XInput mapping when the generated joystick GUID is recognized as XInput.
- Therefore, the earlier broad claim that Flydigi HIDAPI necessarily hides the Windows XInput device was too strong. The exact cause on this receiver is not yet hardware-confirmed.

Primary source locations (SDL release-3.4.10):
- src/joystick/hidapi/SDL_hidapi_flydigi.c: Flydigi enable predicate, VID/PID support, Vader 4 identity and status handling.
- src/joystick/hidapi/SDL_hidapijoystick.c: Flydigi V2 exception in HIDAPI device-presence matching.
- src/joystick/SDL_joystick.c: HIDAPI driver priority and SDL_JoystickHandledByAnotherDriver().
- src/joystick/windows/SDL_xinputjoystick.c: XInput enumeration, device info, open and button/axis polling.
- Pinned source: RetroPortingToolKit/psxrecomp commit b55dd44151ba76cc5c2d8ba8ee32cec34e527300.

## Runtime patch added

- EsVb's root CMake now applies cmake/ApplyControllerInputPatch.cmake to the pinned PSXRecomp runtime/src/main.cpp before including the runtime build.
- The patch explicitly sets SDL_JOYSTICK_HIDAPI_FLYDIGI=0, while leaving global HIDAPI, Xbox HIDAPI and Steam HIDAPI enabled. This makes the selected backend for this XInput-mode setup the Windows XInput route rather than SDL's vendor-specific Flydigi HIDAPI path.
- The same patch removes the silent blind spot in open_player(): it logs non-GameController SDL joysticks with VID/PID/GUID, logs when no candidate exists, and logs SDL_GameControllerOpen() failures. Existing selection and input.ini mappings are unchanged.
- The source patch is idempotent and fails configuration if the pinned runtime source no longer matches the expected anchors. It does not modify user data or controller configuration files.

## Diagnostic build

- tools/controller-probe/main.c builds a separate Windows x64 probe against SDL 3.4.10.
- Run default (Flydigi HIDAPI off, matching the runtime patch): esvb_controller_probe.exe.
- Compare with the prior routing: esvb_controller_probe.exe --flydigi-hidapi=1.
- The probe reports SDL compile/runtime versions, every joystick's name/path/VID/PID/GUID/type, SDL_IsGamepad, raw/gamepad open results, mappings and live button/axis events.
- GitHub Actions verifies the runtime patch applies twice and builds/verifies the probe as a Windows x64 PE.

## Remaining proof

- The Windows CI build proves the diagnostic executable compiles; it cannot enumerate the user's physical receiver.
- The actual failure mode is not confirmed until the probe is run on the user's machine and its output is available. If the default probe still lists zero joysticks, the next branch is Windows XInput enumeration; if it lists the receiver but SDL_IsGamepad=false, the next branch is SDL XInput GUID/mapping classification; if the controller opens but button events are absent, the next branch is the receiver's XInput data path.
- The current patch is a targeted runtime routing fix for the user's declared XInput mode. Do not claim the controller is fixed until the rebuilt EsVb executable is tested with the receiver.


## Latest Windows probe build — 2026-12-19

- GitHub Actions run 50526883001 completed successfully for source commit c7dd72b50e484780deef3fae14a731c5b8107d81. The patch-application check, second idempotent application, SDL 3.4.10 configure, Windows x64 compilation, PE architecture check and artifact upload all passed.
- Artifact ID 17324874436 contains a 4,934,944-byte Windows PE32+ x86-64 executable plus both launchers and the Russian readme. The artifact digest is SHA-256 2b2ccae119b418eb972eba7a6230ccb13f0bb8fe7e1fabcc53e631fe716b606e.
- The probe was rebuilt from the corrected source with the device handles held open while monitoring, a live event window, and launchers that save complete logs. The XInput-mode run is the first run; the Flydigi HIDAPI-on run is the A/B comparison.
- A further runtime patch now logs the resolved Player 1 source kind, configured GUID, preferred instance, whether the SDL handle opened, and the actual live instance immediately after startup device refresh. This differentiates a saved keyboard/other P1 assignment from an SDL discovery/open failure.
- Current repo head after correcting this log's newline handling: ac74eeb87eca6d67fedca1ead05d40392d33e44b.
- Open hardware proof: the actual Vader 4 Pro receiver has not yet been enumerated from the user's PC. The two logs from the probe are the required evidence to select the final branch. No source-only claim that the hardware is fixed is permitted.



## Rejected SDL3 index/instance-ID hypothesis and expanded candidate diagnostics

- A source-level concern was raised that the runtime's SDL2-style calls (SDL_NumJoysticks, SDL_IsGameController(index), SDL_GameControllerOpen(index)) might pass device indices where SDL3 requires instance IDs. This would create an off-by-one failure for a single pad.
- **Disproved for the pinned PSXRecomp runtime:** runtime/include/psx_sdl.h provides explicit SDL3 compatibility wrappers. SDL_NumJoysticks is mapped to psx_sdl_num_joysticks(), SDL_IsGameController to psx_sdl_is_game_controller(index), and SDL_GameControllerOpen to psx_sdl_game_controller_open(index). The wrappers enumerate with SDL_GetJoysticks(), translate each index to its actual SDL_JoystickID, then call SDL_IsGamepad(id) / SDL_OpenGamepad(id). The same seam translates device GUID and instance-ID queries. Thus the apparent SDL2-index/SDL3-instance mismatch is not the reason for this failure in this source revision.
- **Confirmed new diagnostics:** each SDL GameController candidate is now logged with its enumeration index, actual instance ID, VID/PID and GUID, in addition to non-GameController SDL devices, no-candidate result, open failure, and resolved P1 source kind/GUID/preferred-instance/open/live-instance.
- **Open:** Which candidate the user's receiver exposes, which candidate EsVb opens, and whether it emits button/axis events remain hardware observations. A/B probe logs are still the decisive next evidence; no other Windows checks are needed.
- The A/B runtime selection remains deliberately provisional: the current package tests the Windows XInput route first and Flydigi HIDAPI second. Do not mark the game fixed until probe output and rebuilt game input are verified.


## Final Windows x64 probe package — 2026-12-19

- Latest workflow run: 50528453607, source commit a44241a2801d1c90acf2ec6335c7e9d8b95426b9. All steps passed: repository checkout, pinned PSXRecomp patch application twice, source-marker checks, SDL 3.4.10 configure, probe build, PE32+ x86-64 verification and artifact upload.
- Actions artifact: 17326465311; SHA-256 d707481ef5a1f7bb01afb195cca9bb37c87959811c27f96043f5ab29839c8d4b.
- Downloaded and repacked as EsVb_Controller_Probe_Windows_x64.zip with its original relative directory structure so both BAT files resolve build/controller-probe/esvb_controller_probe.exe correctly. Packaged ZIP SHA-256: eb8e09a4997cfd96e3ed087a2d7b7c54f341e38557ab212344ebf877046f7e9c.
- PE inspection confirms the executable is PE32+ / x86-64. Executable size: 4,935,456 bytes. Archive also contains README_RU.txt and the XInput-first / Flydigi-HIDAPI A/B launchers.
- The P1 startup diagnostic reports the final selected configuration after settings overrides; each valid SDL GameController candidate reports enumeration index, instance ID, VID/PID and GUID; rejected SDL joystick devices and open failures are separately logged.
- A local Linux object-only compile of runtime main.cpp succeeded after mirroring the new candidate-tracing block with PSX_SDL3=1. The full EsVb runtime was not linked, and this is not a Windows game-executable build.
- The user's physical receiver has not yet been enumerated by this environment. Final hardware status remains **Open** pending the two probe logs; do not state that the controller is fixed until a real device is opened and button/axis events are observed.
- At the start of this checkpoint, main was a44241a2801d1c90acf2ec6335c7e9d8b95426b9.


## Physical Vader 4 Pro probe results — 2026-12-19

- **Confirmed from both uploaded logs:** SDL compile/runtime are 3.4.10. SDL enumerates two devices in both runs, both classified as GameController and both open successfully. Both are exposed as generic `Xbox 360 Controller` XInput devices; no separate native Flydigi HIDAPI device appears.
- **Confirmed active endpoint:** `XInput#0`, instance 4, GUID `0300fa675e0400008e02000014017801`, produces no button or axis events in either log. `XInput#2`, instance 3, GUID `03007ba65e0400008e02000004017801`, produces all observed button, hat and axis events. This is the endpoint actuated during the probe.
- **A/B result:** `SDL_JOYSTICK_HIDAPI_FLYDIGI=0` and `=1` produce the same two XInput candidates and the same active instance/GUID. The hint toggle does not explain the missing game input.
- **Confirmed runtime selection bug:** pinned `open_player()` chooses the first unclaimed candidate when the configured GUID is empty. `p1_device = "gamepad"` sets an empty GUID, so it selects the silent first candidate (instance 4), not the active endpoint (instance 3).
- **Game-specific constraint from the user:** EsVb supports the original digital PS1 pad only. The previous `game.toml` omitted the pad mode, leaving PSXRecomp's default analog mode in effect. PSXRecomp's game config accepts `default_mode = "digital"` and `lock_mode = true`; this pins every player slot to the supported digital pad type even if stale settings request analog.
- **Config correction committed:** `game.toml` now sets `default_mode = "digital"`, `lock_mode = true`, and P1's preferred device to active endpoint GUID `03007ba65e0400008e02000004017801`. If that exact GUID is absent on another host, PSXRecomp's existing fallback still opens the first available controller.
- **Remaining runtime verification:** launch the rebuilt EsVb executable and confirm its startup diagnostics show P1 opened with GUID `03007ba65e0400008e02000004017801` / live instance corresponding to `XInput#2`; then test movement and buttons in the game. Do not mark the game input fixed until that test succeeds.

## In-game active-controller detection — 2026-12-28

- The built-in one-disc **Game menu** has an **Input → Detect active controller** action. It is separate from the shared launcher Controller page and from the PS1 port 1/2 switch.
- Selecting the action temporarily opens every mapped SDL GameController endpoint so SDL generates button/axis events for all candidates, including the endpoint that was not selected at startup. The next button-down or significant axis event identifies the exact SDL instance ID that produced input. The scanner resolves that instance in the live SDL device list, verifies that it can be opened, assigns that endpoint to Player 1, and refreshes the PS1 SIO profile.
- The triggering button/axis event is consumed, so it does not also reach the game. If the selected endpoint cannot be opened, the previous Player 1 source is restored.
- On success, the detected endpoint GUID is saved to `settings.toml` when that file is valid. `game.toml` is not edited; `default_mode = "digital"` and `lock_mode = true` remain unchanged. The scan does not treat the first enumerated controller as the selected one.
- This is a live endpoint re-selection, not a stable physical identity for Windows XInput. If Windows assigns the receiver a different XInput slot on a later launch, use the in-game detection action again; startup's existing GUID/fallback policy is otherwise unchanged.
- Hardware acceptance is still pending. Test from the running game: open the runtime Game menu, choose Detect active controller, press a Vader button, and verify the menu reports the detected controller. The runtime log should show `in-game detection selected P1 instance=... GUID=... saved=yes`, followed by normal in-game button response.