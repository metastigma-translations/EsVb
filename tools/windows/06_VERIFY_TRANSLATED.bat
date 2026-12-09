@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "EPICA_TRANSLATED.BIN" ( echo ERROR: сначала создай EPICA_TRANSLATED.BIN. & pause & exit /b 1 )
if exist "EPICA_TRANSLATED_check\manifest.json" ( echo ERROR: EPICA_TRANSLATED_check уже существует. Переименуй старую папку. & pause & exit /b 1 )
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
echo === Проверка LZSS ===
%PY% "tools\epica\epica_tool.py" selftest "EPICA_TRANSLATED.BIN"
if errorlevel 1 goto :fail
echo === Повторная распаковка ===
%PY% "tools\epica\epica_tool.py" unpack "EPICA_TRANSLATED.BIN" -o "EPICA_TRANSLATED_check"
if errorlevel 1 goto :fail
echo === Валидация A: BE16 ===
%PY% "tools\japanese\jp_text_tool.py" validate-be16 --workdir "EPICA_TRANSLATED_check" --start 357 --end 408
if errorlevel 1 goto :fail
echo === Валидация B: event ===
%PY% "tools\japanese\jp_text_tool.py" validate-event-be16 --workdir "EPICA_TRANSLATED_check" --start 120 --end 175
if errorlevel 1 goto :fail
echo === Валидация C: nested ===
%PY% "tools\japanese\jp_text_tool.py" validate-nested-le16 --workdir "EPICA_TRANSLATED_check"
if errorlevel 1 goto :fail
echo OK: собранный контейнер повторно распакован, все три семейства указателей валидны.
pause
exit /b 0
:fail
echo ERROR: проверка результата не пройдена.
pause
exit /b 1
