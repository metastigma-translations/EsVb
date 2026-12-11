@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "tools\japanese\dump_jp_fragments.py" (
  echo ERROR: не найден японский fragment dumper tools\japanese\dump_jp_fragments.py.
  pause
  exit /b 1
)
if not exist "EPICA_work\manifest.json" (
  echo ERROR: сначала распакуй EPICA.BIN.
  pause
  exit /b 1
)
for %%D in (dumps_A dumps_B dumps_C dumps_D_fragments) do (
  if exist "%%D" (
    echo ERROR: папка %%D уже существует. Переименуй старые дампы.
    pause
    exit /b 1
  )
)
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
echo === Проверка BE16: ID357-408 ===
%PY% "tools\japanese\jp_text_tool.py" validate-be16 --workdir "EPICA_work" --start 357 --end 408
if errorlevel 1 goto :fail
echo === Проверка event BE16: ID120-175 ===
%PY% "tools\japanese\jp_text_tool.py" validate-event-be16 --workdir "EPICA_work" --start 120 --end 175
if errorlevel 1 goto :fail
echo === Проверка nested LE32/LE16 ===
%PY% "tools\japanese\jp_text_tool.py" validate-nested-le16 --workdir "EPICA_work"
if errorlevel 1 goto :fail
echo === Дамп A: ID357-408 ===
%PY% "tools\japanese\jp_text_tool.py" dump-be16-range --workdir "EPICA_work" --output-dir "dumps_A" --start 357 --end 408
if errorlevel 1 goto :fail
echo === Дамп B: event ID120-175 ===
%PY% "tools\japanese\jp_text_tool.py" dump-event-be16-range --workdir "EPICA_work" --output-dir "dumps_B" --start 120 --end 175
if errorlevel 1 goto :fail
echo === Дамп C: nested LE32/LE16 ===
%PY% "tools\japanese\jp_text_tool.py" dump-nested-le16-range --workdir "EPICA_work" --output-dir "dumps_C"
if errorlevel 1 goto :fail
echo === Дамп D: фрагменты смешанных японских скриптов ID481-487 ===
%PY% "tools\japanese\dump_jp_fragments.py" --workdir "EPICA_work" --output-dir "dumps_D_fragments" --start 481 --end 487 --context-bytes 12
if errorlevel 1 goto :fail
echo OK: созданы dumps_A, dumps_B, dumps_C и dumps_D_fragments.
echo D — только read-only кандидаты CP932, не готовые строки и не для вставки.
pause
exit /b 0
:fail
echo ERROR: дамп остановлен. Смотри сообщение выше.
pause
exit /b 1
