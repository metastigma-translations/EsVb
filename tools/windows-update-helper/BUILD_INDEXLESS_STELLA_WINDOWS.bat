@echo off
setlocal
cd /d "%~dp0"
echo.
echo EsVb Windows indexless STELLA build - use current local checkout
echo SourceRoot and existing Ninja cache: auto-detected or selected locally
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0BUILD_INDEXLESS_STELLA_WINDOWS.ps1" %*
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
