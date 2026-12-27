@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
echo.
echo EsVb - generate game C + EPICA overlays + first install / update Windows build
echo Only original CUE/BIN required; an existing EsVb.exe is NOT required
echo CUE and each BIN track must be beside the BAT files; NTFS symlinks are supported.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0ESVB_BUILD_HELPER.ps1" -Mode Build -PackageRoot "%~dp0." -DiscPath "%~dp0Epica_Stella_(Japan).cue"
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
  echo GENERATION / BUILD FAILED. Any previous EsVb.exe is retained until verified install.
) else (
  echo GENERATION AND BUILD COMPLETE.
)
echo.
pause
exit /b %RC%