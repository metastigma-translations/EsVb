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
if exist "ENG_DUMPS\summary.csv" (
  echo ERROR: ENG_DUMPS уже существует. Переименуй или удали старый результат вручную.
  pause
  exit /b 1
)
%PY% "tools\eng_lzss\eng_lzss_tool.py" dump "ENG_DECODED" -o "ENG_DUMPS"
if errorlevel 1 goto :fail
echo OK: JSON/TXT и summary.csv созданы в ENG_DUMPS.
echo Вставка отключена до определения таблицы символов шрифта.
pause
exit /b 0
:fail
echo ERROR: дамп не завершился.
pause
exit /b 1
