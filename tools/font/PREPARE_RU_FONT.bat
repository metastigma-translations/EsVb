@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"

if not exist "EPICA.BIN" (
  echo ERROR: положи оригинальный EPICA.BIN в корень репозитория.
  goto :fail
)
if not exist "SLPS_014.65" (
  echo ERROR: положи оригинальный SLPS_014.65 в корень репозитория.
  goto :fail
)
if not exist "tools\font\apply_ru_font.py" goto :fail
if not exist "tools\font\RU_CP932_66_metrics.csv" goto :fail
if not exist "tools\font\RU_CP932_66_insert_map.csv" goto :fail
if not exist "tools\font\RU_88_GLYPHS_EDITED.bmp" (
  if not exist "tools\font\RU_88_GLYPHS_EDITED.zip" goto :fail
  echo Извлечение монтажного листа 88 глифов...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; Expand-Archive -LiteralPath 'tools\font\RU_88_GLYPHS_EDITED.zip' -DestinationPath 'tools\font' -Force"
  if errorlevel 1 goto :fail
)
if not exist "tools\font\RU_CP932_punctuation_map.csv" goto :fail

%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  goto :fail
)

if not exist "tools\epica\epica_tool.py" (
  if not exist "tools\EPICA_Unpacker.zip" (
    echo ERROR: не найден tools\EPICA_Unpacker.zip.
    goto :fail
  )
  echo Извлечение EPICA unpacker...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; Expand-Archive -LiteralPath 'tools\EPICA_Unpacker.zip' -DestinationPath '.' -Force"
  if errorlevel 1 goto :fail
)
if not exist "tools\epica\epica_tool.py" (
  echo ERROR: tools\epica\epica_tool.py не найден после распаковки архива.
  goto :fail
)

echo Проверка исходного EPICA.BIN...
%PY% "tools\epica\epica_tool.py" selftest "EPICA.BIN"
if errorlevel 1 goto :fail

if exist "EPICA_work\manifest.json" goto :ready
if exist "EPICA_work" (
  echo ERROR: каталог EPICA_work уже существует, но manifest.json отсутствует.
  echo Переименуй неполный каталог вручную; BAT его не удаляет.
  goto :fail
)
echo Распаковка исходного EPICA.BIN...
%PY% "tools\epica\epica_tool.py" unpack "EPICA.BIN" -o "EPICA_work"
if errorlevel 1 goto :fail

:ready
if not exist "EPICA_work\resources\0005.bin" (
  echo ERROR: в EPICA_work отсутствует resources\0005.bin.
  goto :fail
)
echo.
echo ГОТОВО: исходные файлы проверены, EPICA_work подготовлен.
if /i "%~1"=="nopause" exit /b 0
echo Далее запусти APPLY_RU_FONT.bat.
pause
exit /b 0

:fail
echo.
echo ОШИБКА подготовки. Исходные EPICA.BIN и SLPS_014.65 не изменялись.
pause
exit /b 1
