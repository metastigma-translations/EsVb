@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
if exist "tools\epica\epica_tool.py" if exist "tools\japanese\jp_text_tool.py" goto :ready
if not exist "tools\EPICA_Unpacker.zip" (
  echo ERROR: не найден tools\EPICA_Unpacker.zip.
  pause
  exit /b 1
)
if not exist "tools\Japanese_Text_Tools_0.4.0.zip" (
  echo ERROR: не найден tools\Japanese_Text_Tools_0.4.0.zip.
  pause
  exit /b 1
)
echo Извлечение исходников распаковщика и JP dumper/inserter...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; Expand-Archive -LiteralPath 'tools\EPICA_Unpacker.zip' -DestinationPath '.' -Force; Expand-Archive -LiteralPath 'tools\Japanese_Text_Tools_0.4.0.zip' -DestinationPath '.' -Force"
if errorlevel 1 goto :fail
:ready
if not exist "tools\epica\epica_tool.py" goto :fail
if not exist "tools\japanese\jp_text_tool.py" goto :fail
if not exist "tools\japanese\dump_jp_fragments.py" goto :fail
echo OK: tools\epica, tools\japanese и fragment dumper готовы.
pause
exit /b 0
:fail
echo ERROR: не удалось подготовить исходники инструментов.
pause
exit /b 1
