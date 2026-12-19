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
echo EsVb controller probe - Windows XInput route
echo Flydigi HIDAPI is disabled, matching the EsVb runtime patch.
echo Connect the Vader 4 Pro using its original 2.4 GHz receiver.
echo Press controller buttons and move the sticks, then press ESC in the probe window.
echo The complete result will be saved as probe_xinput.log.
echo.
"%EXE%" > "%~dp0probe_xinput.log" 2>&1
type "%~dp0probe_xinput.log"
echo.
echo Saved: %~dp0probe_xinput.log
pause
endlocal
