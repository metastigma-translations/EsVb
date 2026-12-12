@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"

set "SOURCE=EPICA_RU.BIN"
set "OUTPUT=EPICA_RU_DASH_FIXED.BIN"
set "SHEET=tools\font\RU_88_GLYPHS_EDITED.bmp"
if not "%~1"=="" set "SOURCE=%~1"
if not "%~2"=="" set "OUTPUT=%~2"
if not "%~3"=="" set "SHEET=%~3"

if not exist "%SOURCE%" (
  echo ERROR: не найдена уже собранная EPICA:
  echo %SOURCE%
  echo Передай путь к своей EPICA первым аргументом.
  goto :fail
)
if not exist "%SHEET%" (
  echo ERROR: не найден BMP:
  echo %SHEET%
  goto :fail
)
if not exist "tools\epica\epica_tool.py" (
  echo ERROR: tools\epica\epica_tool.py отсутствует.
  echo Сначала запусти PREPARE_TOOLS.bat.
  goto :fail
)
if exist "%OUTPUT%" (
  echo ERROR: выходной файл уже существует:
  echo %OUTPUT%
  echo Переименуй его, чтобы не перезаписывать результат.
  goto :fail
)

%PY% "tools\font\patch_epica_dash_bitmap.py" --epica "%SOURCE%" --sheet "%SHEET%" --punctuation-map "tools\font\RU_CP932_punctuation_map.csv" --epica-tool "tools\epica\epica_tool.py" --output "%OUTPUT%"
if errorlevel 1 goto :fail

echo.
echo ГОТОВО: только bitmap GID 14 в ID5 обновлён из BMP row 7 / col 10.
echo Исходная EPICA и BMP не изменены.
pause
exit /b 0

:fail
echo.
echo ОШИБКА. Исходная EPICA и BMP не изменены.
pause
exit /b 1
