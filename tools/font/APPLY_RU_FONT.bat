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

set "SHEET=tools\font\RU_88_GLYPHS_EDITED.bmp"
set "METRICS=tools\font\RU_CP932_88_metrics.csv"
set "PUNCTUATION_MAP=tools\font\RU_CP932_punctuation_map.csv"
if not "%~1"=="" set "SHEET=%~1"
if not "%~2"=="" set "METRICS=%~2"
if not "%~3"=="" set "PUNCTUATION_MAP=%~3"

if not exist "EPICA.BIN" (
  echo ERROR: положи оригинальный EPICA.BIN в корень репозитория.
  goto :fail
)
if not exist "SLPS_014.65" (
  echo ERROR: положи оригинальный SLPS_014.65 в корень репозитория.
  goto :fail
)
if not exist "EPICA_work\manifest.json" (
  echo EPICA_work отсутствует. Запускаю подготовку...
  call "tools\font\PREPARE_RU_FONT.bat" nopause
  if errorlevel 1 goto :fail
)
if not exist "%SHEET%" (
  echo Монтажный лист отсутствует. Запускаю подготовку...
  call "tools\font\PREPARE_RU_FONT.bat" nopause
  if errorlevel 1 goto :fail
)
if not exist "tools\epica\epica_tool.py" (
  echo ERROR: tools\epica\epica_tool.py не найден. Запусти PREPARE_RU_FONT.bat.
  goto :fail
)
if not exist "tools\font\apply_ru_font.py" goto :fail
if not exist "tools\font\RU_CP932_66_insert_map.csv" goto :fail
if not exist "%PUNCTUATION_MAP%" (
  echo ERROR: не найдена карта пробела/пунктуации:
  echo %PUNCTUATION_MAP%
  goto :fail
)
if not exist "%SHEET%" (
  echo ERROR: не найден монтажный лист:
  echo %SHEET%
  echo Сохрани BMP 176x160, 24-bit RGB, 66 русских + 22 знака/пробел.
  goto :fail
)
if not exist "%METRICS%" (
  echo ERROR: не найдена CSV-таблица ширин:
  echo %METRICS%
  goto :fail
)

echo.
echo Сборка пропорционального русского ID5...
echo BMP: %SHEET%
echo Метрики: %METRICS%
echo Карта пробела/пунктуации: %PUNCTUATION_MAP%
echo.
%PY% "tools\font\apply_ru_font.py" --workdir "EPICA_work" --base "EPICA.BIN" --exe "SLPS_014.65" --sheet "%SHEET%" --metrics "%METRICS%" --epica-tool "tools\epica\epica_tool.py" --map "tools\font\RU_CP932_66_insert_map.csv" --punctuation-map "%PUNCTUATION_MAP%" --outdir "EPICA_work_RU" --output "EPICA_RU.BIN" --checkdir "EPICA_RU_check" --out-exe "SLPS_014.65_RU"
if errorlevel 1 goto :fail

echo.
echo ГОТОВО. Созданы отдельные файлы:
echo   EPICA_RU.BIN
echo   SLPS_014.65_RU
echo   EPICA_work_RU\
echo   EPICA_RU_check\
echo Оригинальные EPICA.BIN и SLPS_014.65 не изменялись.
pause
exit /b 0

:fail
echo.
echo ОШИБКА сборки. Проверь сообщения выше.
echo Патчер не перезаписывает исходные файлы или существующие результаты.
pause
exit /b 1
