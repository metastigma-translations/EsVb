@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
echo.
echo EsVb - download source, recursive submodules and Windows toolchain
echo Portable folder: %~dp0
echo CUE/BIN files or NTFS symlinks must be beside this BAT.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0ESVB_BUILD_HELPER.ps1" -Mode Download -PackageRoot "%~dp0." -DiscPath "%~dp0Epica_Stella_(Japan).cue"
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
  echo DOWNLOAD / PREPARATION FAILED. Read the error above.
) else (
  echo DOWNLOAD STAGE COMPLETE. Now run 02_GENERATE_GAME_C_AND_BUILD.bat.
)
echo.
pause
exit /b %RC%