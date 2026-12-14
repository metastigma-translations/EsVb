@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
%PY% -c "import sys; print('Python:', sys.version); raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
echo OK: Python подходит. Сторонние библиотеки не требуются.
pause
