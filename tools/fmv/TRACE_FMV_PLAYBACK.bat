@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1

rem The CUE is expected beside this BAT and EsVb.exe.
rem An optional first argument can override the default CUE path.
set "DISC=%~dp0Epica_Stella_(Japan).cue"
if not "%~1"=="" set "DISC=%~1"

if not exist "%DISC%" goto :missing_cue
if not exist "%~dp0EsVb.exe" goto :missing_exe

if not exist "%~dp0fmv_hd" mkdir "%~dp0fmv_hd"
set "TRACE_LOG=%~dp0fmv_hd\fmv_runtime_trace.log"
if exist "%TRACE_LOG%" del /q "%TRACE_LOG%"

set "PSX_FMV_HD_TRACE=1"
echo.
echo FMV diagnostics are enabled.
echo The game will start directly; close it after the first cutscene has shown the disc video.
echo CUE: "%DISC%"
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

:missing_cue
echo ERROR: CUE file not found:
echo "%DISC%"
echo Place Epica_Stella_(Japan).cue beside this BAT and EsVb.exe.
pause
exit /b 2

:missing_exe
echo ERROR: EsVb.exe is not beside this BAT.
pause
exit /b 3
