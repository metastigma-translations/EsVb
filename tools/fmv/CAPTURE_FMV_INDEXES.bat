@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1

rem Capture all three sources during one uninterrupted game playthrough.
set "PSX_FMV_HD_CAPTURE_DIR=%~dp0fmv_hd\captured"
if not exist "%PSX_FMV_HD_CAPTURE_DIR%" mkdir "%PSX_FMV_HD_CAPTURE_DIR%"
if not exist "%PSX_FMV_HD_CAPTURE_DIR%" (
  echo ERROR: Cannot create FMV capture directory:
  echo "%PSX_FMV_HD_CAPTURE_DIR%"
  pause
  exit /b 1
)

set "DISC=%~1"
if not defined DISC (
  echo Enter the full CUE path. You may paste it with or without quotes.
  set /p "DISC=CUE path: "
)
rem Remove literal quotes retained by SET /P.
set "DISC=%DISC:"=%"
if not defined DISC (
  echo ERROR: No CUE path was entered.
  pause
  exit /b 2
)
if not exist "%DISC%" (
  echo ERROR: CUE file not found:
  echo "%DISC%"
  pause
  exit /b 3
)

echo.
echo Starting the game directly. The pre-game Recomp launcher is bypassed.
echo Keep this one playthrough running through the ending sequence.
echo The third supported stream (SetLoc 83009) occurs at the end of the game.
echo The first and second indexes are captured earlier; do not restart after them.
echo.
echo Capture directory:
echo "%PSX_FMV_HD_CAPTURE_DIR%"
echo.

rem --no-launcher is required: --disc alone opens the graphical Recomp launcher.
"%~dp0EsVb.exe" --no-launcher --disc "%DISC%"
set "RC=%ERRORLEVEL%"

echo.
echo EsVb exited with code %RC%.
echo Check captured indexes in:
echo "%PSX_FMV_HD_CAPTURE_DIR%"
echo Expected stream starts: 55409, 69209, 83009.
echo A stream is written only after that complete source cutscene and pipeline drain.
echo.
pause
exit /b %RC%
