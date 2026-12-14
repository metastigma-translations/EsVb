@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
for %%F in ("tools\epica\unpack_resource_lzss.py" "tools\japanese\dump_lzss_dialogue.py" "tools\japanese\lzss_nested_text.py" "tools\japanese\jp_text_tool.py") do (
  if not exist "%%~F" (
    echo ERROR: не найден %%~F. Сначала выполни tools\japanese\PREPARE_TOOLS.bat.
    pause
    exit /b 1
  )
)
if not exist "EPICA_work\manifest.json" (
  echo ERROR: сначала распакуй EPICA.BIN через tools\epica\02_UNPACK_EPICA.bat.
  pause
  exit /b 1
)
for %%D in (dumps_A dumps_B dumps_C dumps_D_lzss_dialogue dumps_D_lzss_nested) do (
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
echo === Проверка внутреннего LZSS и manifest ===
%PY% "tools\epica\unpack_resource_lzss.py" --workdir "EPICA_work" --epica-tool "tools\epica\epica_tool.py"
if errorlevel 1 goto :fail
echo === Проверка BE16: ID357-408 ===
%PY% "tools\japanese\jp_text_tool.py" validate-be16 --workdir "EPICA_work" --start 357 --end 408
if errorlevel 1 goto :fail
echo === Проверка event BE16: ID120-175 ===
%PY% "tools\japanese\jp_text_tool.py" validate-event-be16 --workdir "EPICA_work" --start 120 --end 175
if errorlevel 1 goto :fail
echo === Проверка nested LE32/LE16: обычные банки ===
%PY% "tools\japanese\jp_text_tool.py" validate-nested-le16 --workdir "EPICA_work"
if errorlevel 1 goto :fail
echo === Дамп A: ID357-408 ===
%PY% "tools\japanese\jp_text_tool.py" dump-be16-range --workdir "EPICA_work" --output-dir "dumps_A" --start 357 --end 408
if errorlevel 1 goto :fail
echo === Дамп B: event ID120-175 ===
%PY% "tools\japanese\jp_text_tool.py" dump-event-be16-range --workdir "EPICA_work" --output-dir "dumps_B" --start 120 --end 175
if errorlevel 1 goto :fail
echo === Дамп C: nested LE32/LE16: 26 обычных ресурсов ===
%PY% "tools\japanese\jp_text_tool.py" dump-nested-le16-range --workdir "EPICA_work" --output-dir "dumps_C"
if errorlevel 1 goto :fail
echo === Диагностический дамп CP932-фрагментов после LZSS ===
%PY% "tools\japanese\dump_lzss_dialogue.py" --workdir "EPICA_work" --output-dir "dumps_D_lzss_dialogue" --all-resource-lzss --context-bytes 12
if errorlevel 1 goto :fail
echo === Редактируемый дамп D: штатный LE32/LE16 inserter, все 192 LZSS-ресурса ===
%PY% "tools\japanese\lzss_nested_text.py" dump --workdir "EPICA_work" --output-dir "dumps_D_lzss_nested"
if errorlevel 1 goto :fail
echo OK: созданы dumps_A, dumps_B, dumps_C и dumps_D_lzss_nested.
echo Переводи только поле translation в JSON dumps_D_lzss_nested.
echo Диагностические CP932-фрагменты лежат отдельно в dumps_D_lzss_dialogue.
pause
exit /b 0
:fail
echo ERROR: дамп остановлен. Смотри сообщение выше.
pause
exit /b 1
