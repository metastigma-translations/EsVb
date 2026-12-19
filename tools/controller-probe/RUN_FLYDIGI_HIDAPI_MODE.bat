@echo off
setlocal
cd /d "%~dp0"
echo.
echo EsVb controller probe - Flydigi HIDAPI route
echo This is the comparison run with the Flydigi HIDAPI driver enabled.
echo Press controller buttons and move both sticks, then press ESC in the probe window.
echo.
esvb_controller_probe.exe --flydigi-hidapi=1
endlocal
