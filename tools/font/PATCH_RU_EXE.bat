@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"

set "SOURCE=SLPS_014.65"
set "OUTPUT=SLPS_014.65_RU"
if not "%~1"=="" set "SOURCE=%~1"
if not "%~2"=="" set "OUTPUT=%~2"

if not exist "%SOURCE%" (
  echo ERROR: не найден оригинальный SLPS_014.65:
  echo %SOURCE%
  goto :fail
)
if exist "%OUTPUT%" (
  echo ERROR: выходной EXE уже существует:
  echo %OUTPUT%
  echo Переименуй его, чтобы не перезаписывать результат.
  goto :fail
)
%PY% "tools\font\patch_ru_exe.py" --exe "%SOURCE%" --output "%OUTPUT%"
if errorlevel 1 goto :fail

echo.
echo ГОТОВО: создан отдельный исправленный EXE.
echo EPICA и BMP не открывались и не изменялись.
pause
exit /b 0

:fail
echo.
echo ОШИБКА. Исходный EXE не изменён.
pause
exit /b 1
