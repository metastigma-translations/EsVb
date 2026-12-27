@echo off
setlocal
cd /d "%~dp0"
echo.
echo EsVb Windows Update Helper - existing Ninja cache
echo Source branch: feature/external-fmv-mp4 (latest remote head)
echo SourceRoot and existing Ninja cache: auto-detected or selected locally
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0BUILD_INDEXLESS_STELLA_WINDOWS.ps1" -UpdateSource %*
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
  echo BUILD FAILED. See _build_helper_logs for details.
) else (
  echo BUILD AND PACKAGE COMPLETE.
)
echo.
pause
exit /b %RC%
