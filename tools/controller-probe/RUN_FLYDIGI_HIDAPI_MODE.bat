@echo off
setlocal
set "EXE=%~dp0..\..\build\controller-probe\esvb_controller_probe.exe"
if not exist "%EXE%" (
  echo ERROR: Controller probe executable was not found:
  echo "%EXE%"
  echo Extract the complete package while preserving its build and tools folders.
  pause
  exit /b 2
)
echo.
echo EsVb controller probe - Flydigi HIDAPI route
echo This is the comparison run with the Flydigi HIDAPI driver enabled.
echo Press controller buttons and move the sticks, then press ESC in the probe window.
echo The complete result will be saved as probe_flydigi.log.
echo.
"%EXE%" --flydigi-hidapi=1 > "%~dp0probe_flydigi.log" 2>&1
type "%~dp0probe_flydigi.log"
echo.
echo Saved: %~dp0probe_flydigi.log
pause
endlocal
