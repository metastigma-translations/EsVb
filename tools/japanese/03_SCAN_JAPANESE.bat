@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "EPICA_work\manifest.json" (
  echo ERROR: сначала запусти tools\epica\02_UNPACK_EPICA.bat.
  pause
  exit /b 1
)
if exist "jp_inventory" (
  echo ERROR: jp_inventory уже существует; сохрани/переименуй её.
  pause
  exit /b 1
)
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
%PY% "tools\japanese\jp_text_tool.py" scan --workdir "EPICA_work" --out "jp_inventory"
if errorlevel 1 goto :fail
echo OK: инвентарь записан в jp_inventory.
pause
exit /b 0
:fail
echo ERROR: сканирование завершилось с ошибкой.
pause
exit /b 1
