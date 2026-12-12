@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"

set "SOURCE=EPICA_RU.BIN"
set "OUTPUT=EPICA_RU_MARKERS.BIN"
if not "%~1"=="" set "SOURCE=%~1"
if not "%~2"=="" set "OUTPUT=%~2"

if not exist "%SOURCE%" (
  echo ERROR: не найдена уже собранная EPICA:
  echo %SOURCE%
  echo Передай путь к своей EPICA первым аргументом.
  goto :fail
)
if not exist "tools\font\RU_CP932_88_metrics.csv" (
  echo ERROR: RU_CP932_88_metrics.csv отсутствует.
  goto :fail
)
if not exist "tools\epica\epica_tool.py" (
  echo ERROR: tools\epica\epica_tool.py отсутствует.
  goto :fail
)
if exist "%OUTPUT%" (
  echo ERROR: выходной файл уже существует:
  echo %OUTPUT%
  echo Переименуй его, чтобы не перезаписывать результат.
  goto :fail
)

%PY% "tools\font\patch_epica_marker_slots.py" --epica "%SOURCE%" --metrics "tools\font\RU_CP932_88_metrics.csv" --epica-tool "tools\epica\epica_tool.py" --output "%OUTPUT%"
if errorlevel 1 goto :fail

echo.
echo ГОТОВО: в EPICA изменены только lookup/metrics ID5.
echo BMP и исходная EPICA не изменялись.
pause
exit /b 0

:fail
echo.
echo ОШИБКА. Исходная EPICA и BMP не изменены.
pause
exit /b 1
