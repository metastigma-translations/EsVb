@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"

if not exist "tools\epica\epica_tool.py" (
  echo ERROR: tools\epica\epica_tool.py отсутствует.
  echo В полном комплекте сборки этот исходник уже лежит на месте.
  goto :fail
)
if not exist "tools\epica\unpack_resource_lzss.py" (
  echo ERROR: tools\epica\unpack_resource_lzss.py отсутствует.
  goto :fail
)
if not exist "tools\japanese\jp_text_tool.py" (
  echo ERROR: tools\japanese\jp_text_tool.py отсутствует.
  echo Файл должен быть внутри tools\japanese, уже извлечённый.
  echo Никакие ZIP-архивы этот BAT не распаковывает.
  goto :fail
)
if not exist "tools\japanese\dump_lzss_dialogue.py" goto :fail
if not exist "tools\japanese\lzss_nested_text.py" goto :fail

%PY% "tools\japanese\patch_ascii_compat.py"
if errorlevel 1 goto :fail

echo OK: EPICA tools, LZSS decode/recode и вложенный JP inserter готовы.
pause
exit /b 0

:fail
echo ERROR: комплект неполон. Проверь расположение tools\epica и tools\japanese.
pause
exit /b 1
