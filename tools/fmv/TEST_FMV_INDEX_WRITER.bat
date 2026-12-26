@echo off
setlocal
cd /d "%~dp0" || exit /b 1

set "TEST_EXE=%~dp0FMV_INDEX_WRITER_TEST.exe"
if not exist "%TEST_EXE%" (
  echo ERROR: FMV_INDEX_WRITER_TEST.exe is missing.
  echo Extract the complete FMV-INDEX-WRITER-SELFTEST-WINDOWS-X64.zip first.
  pause
  exit /b 2
)

echo Running the production FMV index-writer regression tests.
echo This does not launch the game and does not create authentic disc indexes.
echo It exercises the three configured source ranges with synthetic tagged frames.
echo.
"%TEST_EXE%"
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" (
  echo PASS: the FMVHD003 writer accepted all three configured test streams.
) else (
  echo FAIL: FMV index-writer self-test exited with code %RC%.
)
echo.
pause
exit /b %RC%
