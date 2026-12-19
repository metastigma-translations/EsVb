@echo off
setlocal
cd /d "%~dp0"
echo.
echo EsVb controller probe - Windows XInput route
echo Flydigi HIDAPI is disabled, matching the EsVb runtime patch.
echo Connect the Vader 4 Pro using its original 2.4 GHz receiver.
echo Press controller buttons and move both sticks, then press ESC in the probe window.
echo.
esvb_controller_probe.exe
endlocal
