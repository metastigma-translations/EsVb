@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1

rem Capture only the supported FMV sources encountered in this game session.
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
echo This boots the game normally from the selected disc.
echo Only cutscenes actually reached in this session can be captured.
echo You do NOT need to finish the game to test the index writer.
echo The separate FMV-INDEX-WRITER-SELFTEST-WINDOWS-X64.zip contains
echo TEST_FMV_INDEX_WRITER.bat for an offline test of all three ranges.
echo SetLoc 83009 is a final-game event; this BAT cannot jump to that scene.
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
echo Complete indexes found in this session:
dir /b "%PSX_FMV_HD_CAPTURE_DIR%\\FMVHD003_*.index.bin" 2>nul
if errorlevel 1 echo No complete source stream was captured in this session.
echo.
echo This session is not a test of all three ranges. Use TEST_FMV_INDEX_WRITER.bat.
echo.
pause
exit /b %RC%
