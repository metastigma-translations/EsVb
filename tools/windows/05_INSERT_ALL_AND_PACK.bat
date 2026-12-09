@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "EPICA.BIN" ( echo ERROR: нет исходного EPICA.BIN. & pause & exit /b 1 )
if not exist "EPICA_work\manifest.json" ( echo ERROR: нет EPICA_work. Сначала распакуй оригинал. & pause & exit /b 1 )
for %%D in (dumps_A dumps_B dumps_C) do ( if not exist "%%D" ( echo ERROR: нет %%D. Сначала сделай дампы. & pause & exit /b 1 ) )
for %%D in (EPICA_work_A EPICA_work_AB EPICA_work_ABC) do ( if exist "%%D" ( echo ERROR: %%D уже существует; переименуй его. & pause & exit /b 1 ) )
if exist "EPICA_TRANSLATED.BIN" ( echo ERROR: EPICA_TRANSLATED.BIN уже существует; переименуй старый результат. & pause & exit /b 1 )
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
echo === Вставка A: BE16 ID357-408 ===
%PY% "tools\japanese\jp_text_tool.py" insert-be16-range --workdir "EPICA_work" --dump-dir "dumps_A" --output-workdir "EPICA_work_A" --start 357 --end 408
if errorlevel 1 goto :fail
echo === Вставка B: event ID120-175 ===
%PY% "tools\japanese\jp_text_tool.py" insert-event-be16-range --workdir "EPICA_work_A" --dump-dir "dumps_B" --output-workdir "EPICA_work_AB" --start 120 --end 175
if errorlevel 1 goto :fail
echo === Вставка C: nested LE32/LE16 ===
%PY% "tools\japanese\jp_text_tool.py" insert-nested-le16-range --workdir "EPICA_work_AB" --dump-dir "dumps_C" --output-workdir "EPICA_work_ABC"
if errorlevel 1 goto :fail
echo === Сборка EPICA_TRANSLATED.BIN ===
%PY% "tools\epica\epica_tool.py" pack "EPICA_work_ABC" -o "EPICA_TRANSLATED.BIN" --base "EPICA.BIN"
if errorlevel 1 goto :fail
echo OK: EPICA_TRANSLATED.BIN создан. Оригинальный EPICA.BIN не изменён.
pause
exit /b 0
:fail
echo ERROR: процесс остановлен. Исходный EPICA.BIN не изменён; промежуточные каталоги сохранены.
pause
exit /b 1
