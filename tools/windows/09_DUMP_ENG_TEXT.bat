@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "ENG_DECODED\manifest.json" (
  echo ERROR: сначала выполни 08_DECODE_ENG_LZSS.bat.
  pause
  exit /b 1
)
if exist "ENG_DUMPS_RAW\summary.csv" (
  echo ERROR: ENG_DUMPS_RAW уже существует. Переименуй старую папку.
  pause
  exit /b 1
)
if exist "ENG_DUMPS\summary.csv" (
  echo ERROR: ENG_DUMPS уже существует. Переименуй старую папку.
  pause
  exit /b 1
)
echo === Сырой дамп исходных байтов ===
%PY% "tools\eng_lzss\eng_lzss_tool.py" dump "ENG_DECODED" -o "ENG_DUMPS_RAW"
if errorlevel 1 goto :fail
echo === Читаемое русское представление ===
%PY% "tools\eng_lzss\apply_ru_char_map.py" "ENG_DUMPS_RAW" -o "ENG_DUMPS"
if errorlevel 1 goto :fail
echo.
echo OK: исходные байты: ENG_DUMPS_RAW
echo OK: русское представление: ENG_DUMPS
echo Карта символов предварительная; вставка/пересборка отключена.
pause
exit /b 0
:fail
echo ERROR: дамп не завершился. Проверь сообщение выше.
pause
exit /b 1
