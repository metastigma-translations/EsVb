@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
%PY% -m unittest discover -s "tools\epica\tests" -v
if errorlevel 1 goto :fail
%PY% -m unittest discover -s "tools\japanese\tests" -v
if errorlevel 1 goto :fail
echo OK: all EPICA and Japanese text tests passed.
pause
exit /b 0
:fail
echo ERROR: regression tests failed.
pause
exit /b 1
