@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "EPICA.BIN" (
  echo ERROR: положи оригинальный EPICA.BIN в корень комплекта.
  pause
  exit /b 1
)
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
%PY% "tools\epica\epica_tool.py" selftest "EPICA.BIN"
if errorlevel 1 goto :fail
echo OK: тесты известных LZSS-ресурсов пройдены.
pause
exit /b 0
:fail
echo ERROR: проверка не пройдена. Исходный файл не изменялся.
pause
exit /b 1
