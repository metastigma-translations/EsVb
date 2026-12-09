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
if exist "EPICA_work\manifest.json" (
  echo ERROR: EPICA_work уже существует. Переименуй старую папку; она не будет удалена.
  pause
  exit /b 1
)
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
%PY% "tools\epica\epica_tool.py" unpack "EPICA.BIN" -o "EPICA_work"
if errorlevel 1 goto :fail
echo OK: создана папка EPICA_work.
pause
exit /b 0
:fail
echo ERROR: распаковка не завершилась. EPICA.BIN не изменён.
pause
exit /b 1
