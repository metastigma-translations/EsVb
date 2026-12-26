@echo off
setlocal
cd /d "%~dp0"

rem The recorder requires an existing writable directory before EsVb starts.
set "PSX_FMV_HD_CAPTURE_DIR=%~dp0fmv_hd\captured"
if not exist "%PSX_FMV_HD_CAPTURE_DIR%" mkdir "%PSX_FMV_HD_CAPTURE_DIR%"
if not exist "%PSX_FMV_HD_CAPTURE_DIR%" (
  echo ERROR: Cannot create FMV capture directory:
  echo "%PSX_FMV_HD_CAPTURE_DIR%"
  pause
  exit /b 1
)

echo.
echo EsVb will record source indexes for the three supported original cutscenes.
echo Let each original cutscene finish completely. Do not skip or close the game
echo before the end of a cutscene, or its index will not be written.
echo.
echo Captured FMVHD003 files will be saved here:
echo "%PSX_FMV_HD_CAPTURE_DIR%"
echo.
echo When the game exits, copy the matching FMVHD003_*.index.bin file into
echo a replacement pack folder as index.bin, then place your own movie.mp4
echo (H.264 + AAC) beside it.
echo.
pause

call "%~dp0START_ESVB.bat" %*
set "RC=%ERRORLEVEL%"

echo.
echo Capture session finished. Check:
echo "%PSX_FMV_HD_CAPTURE_DIR%"
echo.
echo Expected source SetLoc starts:
echo   55409 = first stream (1380 frames)
echo   69209 = second stream (1380 frames)
echo   83009 = third stream (584 frames)
echo.
pause
exit /b %RC%
