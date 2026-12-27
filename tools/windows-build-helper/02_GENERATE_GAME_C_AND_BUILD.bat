@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
echo.
echo EsVb - generate game C + EPICA overlays + first install / update Windows build
echo Only original CUE/BIN required; an existing EsVb.exe is NOT required
echo CUE and each BIN track must be beside the BAT files; NTFS symlinks are supported.
set "SOURCE_HELPER=%~dp0..\EsVb-indexless-build-src\tools\windows-build-helper\ESVB_BUILD_HELPER.ps1"
if not exist "%SOURCE_HELPER%" goto source_missing
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SOURCE_HELPER%" -Mode Build -PackageRoot "%~dp0." -DiscPath "%~dp0Epica_Stella_(Japan).cue"
set "RC=%ERRORLEVEL%"
goto report

:source_missing
echo.
echo [ERROR] Updated source-checkout helper was not found:
echo "%SOURCE_HELPER%"
echo Run 01_DOWNLOAD_ESVB_SOURCE_AND_TOOLS.bat first. The build will not fall back
echo to a possibly stale ESVB_BUILD_HELPER.ps1 copied beside this BAT.
set "RC=1"

:report
echo.
if not "%RC%"=="0" (
  echo GENERATION / BUILD FAILED. Any previous EsVb.exe is retained until verified install.
) else (
  echo GENERATION AND BUILD COMPLETE.
)
echo.
pause
exit /b %RC%
