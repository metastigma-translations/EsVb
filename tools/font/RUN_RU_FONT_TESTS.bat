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
  goto :fail
)
if not exist "tools\font\tests\test_apply_ru_font.py" goto :fail

%PY% -m unittest discover -s "tools\font\tests" -v
if errorlevel 1 goto :fail

echo.
echo OK: все регрессионные тесты патчера пройдены.
pause
exit /b 0

:fail
echo.
echo ERROR: тесты не пройдены или отсутствуют необходимые файлы.
pause
exit /b 1
