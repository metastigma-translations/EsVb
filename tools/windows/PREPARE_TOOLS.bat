@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "tools\epica\epica_tool.py" (
  echo ERROR: не найден tools\epica\epica_tool.py в комплекте.
  goto :fail
)
if not exist "tools\epica\unpack_resource_lzss.py" (
  echo ERROR: не найден tools\epica\unpack_resource_lzss.py в комплекте.
  goto :fail
)
if not exist "tools\japanese\jp_text_tool.py" (
  if not exist "tools\Japanese_Text_Tools_0.4.0.zip" (
    echo ERROR: не найден tools\Japanese_Text_Tools_0.4.0.zip.
    goto :fail
  )
  echo Извлечение только японских текстовых инструментов...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; Expand-Archive -LiteralPath 'tools\Japanese_Text_Tools_0.4.0.zip' -DestinationPath '.' -Force"
  if errorlevel 1 goto :fail
)
:extract_done
if not exist "tools\epica\epica_tool.py" goto :fail
if not exist "tools\epica\unpack_resource_lzss.py" goto :fail
if not exist "tools\japanese\jp_text_tool.py" goto :fail
if not exist "tools\japanese\dump_lzss_dialogue.py" goto :fail
if not exist "tools\japanese\lzss_nested_text.py" goto :fail
%PY% "tools\japanese\patch_ascii_compat.py"
if errorlevel 1 goto :fail
echo OK: EPICA tools, LZSS decode/recode и вложенный JP inserter готовы.
pause
exit /b 0
:fail
echo ERROR: не удалось подготовить исходники инструментов.
pause
exit /b 1
