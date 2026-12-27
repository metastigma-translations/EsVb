@echo off
setlocal
cd /d "%~dp0"
echo.
echo EsVb Windows indexless STELLA build - bootstrap from portable folder
echo Source checkout is cloned beside this folder when missing.
echo Ninja cache is configured automatically when missing.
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
