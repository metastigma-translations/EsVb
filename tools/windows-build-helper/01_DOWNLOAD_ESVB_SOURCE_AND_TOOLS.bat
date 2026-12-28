@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
echo.
echo EsVb - download source, recursive submodules and Windows toolchain
echo Portable folder: %~dp0
echo CUE/BIN files or NTFS symlinks must be beside this BAT.

rem Prefer the helper in the adjacent source checkout. The copy beside this
rem BAT is only a bootstrap fallback for the first run, before the checkout
rem has been created. This prevents a stale packaged helper from running
rem regressions after Git has updated the authoritative source helper.
set "SOURCE_HELPER=%~dp0..\EsVb-indexless-build-src\tools\windows-build-helper\ESVB_BUILD_HELPER.ps1"
if exist "%SOURCE_HELPER%" goto source_helper
set "HELPER=%~dp0ESVB_BUILD_HELPER.ps1"
if not exist "%HELPER%" goto helper_missing
echo [WARN] Source checkout helper is not present yet; using bundled bootstrap helper.
goto run_helper

:source_helper
set "HELPER=%SOURCE_HELPER%"
echo [OK] Using authoritative source-checkout helper:
echo "%HELPER%"

:run_helper
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%HELPER%" -Mode Download -PackageRoot "%~dp0." -DiscPath "%~dp0Epica_Stella_(Japan).cue"
set "RC=%ERRORLEVEL%"
goto report

:helper_missing
echo.
echo [ERROR] Neither the source-checkout helper nor the bundled bootstrap helper was found.
echo Expected source helper:
echo "%SOURCE_HELPER%"
echo Expected bootstrap helper:
echo "%~dp0ESVB_BUILD_HELPER.ps1"
set "RC=1"

:report
echo.
if not "%RC%"=="0" (
  echo DOWNLOAD / PREPARATION FAILED. Read the error above.
) else (
  echo DOWNLOAD STAGE COMPLETE. Now run 02_GENERATE_GAME_C_AND_BUILD.bat.
)
echo.
pause
exit /b %RC%
