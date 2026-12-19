EsVb controller probe (Windows x64, SDL 3.4.10)

1. Leave the existing game configuration files unchanged.
2. Keep the extracted folders build/ and tools/ together. Run tools/controller-probe/RUN_XINPUT_MODE.bat first.
3. In the probe window, press several controller buttons and move the left and right sticks. Press ESC to close it.
4. The complete result is saved in probe_xinput.log.
5. Run RUN_FLYDIGI_HIDAPI_MODE.bat and repeat the same button/stick test. Its result is saved in probe_flydigi.log.
6. Send both .log files back. They include the SDL version, device name/path, VID/PID, GUID, SDL Gamepad classification, open status, mapping and the received button/axis events.

The first run matches the EsVb runtime patch: HIDAPI remains enabled globally, but SDL's Flydigi-specific HIDAPI subdriver is disabled so the Windows XInput backend can enumerate the pad.
The second run is an A/B comparison with SDL's Flydigi-specific HIDAPI subdriver enabled.

The probe does not alter game.toml, input.ini, keybinds.ini, settings.toml, Windows controller settings or the receiver.
