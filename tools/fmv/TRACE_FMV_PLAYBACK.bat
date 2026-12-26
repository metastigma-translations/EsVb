@echo off
setlocal
cd /d "%~dp0"
set "DISC=%~1"
if not defined DISC (
  echo Enter the full path to Epica_Stella_(Japan).cue or drag the CUE file onto this BAT.
  set /p "DISC=CUE path: "
)
if not defined DISC (
  echo No disc image selected.
  pause
  exit /b 1
)
rem Remove literal surrounding quotes from interactive input.
set "DISC=%DISC:"=%"
if not exist "%DISC%" (
  echo CUE file not found: "%DISC%"
  pause
  exit /b 2
)
if not exist "%~dp0fmv_hd" mkdir "%~dp0fmv_hd"
set "TRACE_LOG=%~dp0fmv_hd\fmv_runtime_trace.log"
if exist "%TRACE_LOG%" del /q "%TRACE_LOG%"
set "PSX_FMV_HD_TRACE=1"
echo.
echo FMV diagnostics are enabled.
echo The game will start directly; close it after the first cutscene has shown the disc video.
echo Trace log: "%TRACE_LOG%"
echo.
"%~dp0EsVb.exe" --no-launcher --disc "%DISC%" > "%TRACE_LOG%" 2>&1
set "RC=%ERRORLEVEL%"
set "PSX_FMV_HD_TRACE="
echo.
echo Game exit code: %RC%
echo FMV trace: "%TRACE_LOG%"
if exist "%TRACE_LOG%" start "" notepad.exe "%TRACE_LOG%"
exit /b %RC%
