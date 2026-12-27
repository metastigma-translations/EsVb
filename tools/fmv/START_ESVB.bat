@echo off
setlocal
cd /d "%~dp0"
set "DISC=%~1"
if not defined DISC (
  echo Enter the path to the full CUE image or drag the CUE file onto this BAT.
  set /p "DISC=CUE path: "
)
if not defined DISC (
  echo No disc image selected.
  pause
  exit /b 1
)
rem Interactive input may contain literal surrounding quotes; remove them.
rem Quotes cannot be part of a valid Windows file path.
set "DISC=%DISC:"=%"
if not exist "%DISC%" (
  echo File not found: "%DISC%"
  pause
  exit /b 2
)
"%~dp0EsVb.exe" --disc "%DISC%"
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" pause
exit /b %RC%
