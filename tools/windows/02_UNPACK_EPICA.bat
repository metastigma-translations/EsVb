@echo off
setlocal
cd /d "%~dp0..\\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "tools\\epica\\epica_tool.py" goto :missing
if not exist "tools\\epica\\unpack_resource_lzss.py" goto :missing
if not exist "tools\\epica\\epica_texture_tool.pyz" goto :missing
if not exist "tools\\epica\\build_epica_texture_tool.py" goto :missing
if not exist "EPICA.BIN" (
  echo ERROR: положи оригинальный EPICA.BIN в корень комплекта.
  pause
  exit /b 1
)
if exist "EPICA_work\\manifest.json" (
  echo ERROR: EPICA_work уже существует. Переименуй старую папку; она не будет удалена.
  pause
  exit /b 1
)
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: нужен Python 3.9 или новее.
  pause
  exit /b 1
)
echo === Этап 0: проверка и сборка P2-aware texture tool ===
%PY% "tools\\epica\\build_epica_texture_tool.py"
if errorlevel 1 goto :fail
echo === Этап 1: внешний контейнер (75 профилей LZSS) ===
%PY% "tools\\epica\\epica_tool.py" unpack "EPICA.BIN" -o "EPICA_work"
if errorlevel 1 goto :fail
echo === Этап 2: 192 внутренних LZSS-ресурса ===
%PY% "tools\\epica\\unpack_resource_lzss.py" --workdir "EPICA_work" --epica-tool "tools\\epica\\epica_tool.py"
if errorlevel 1 goto :fail
echo === Этап 3: каталог 702 ресурсов, 213 TIM и 39 image-set ===
%PY% "tools\\epica\\epica_texture_tool.pyz" prepare --workdir "EPICA_work" --epica-tool "tools\\epica\\epica_tool.py"
if errorlevel 1 goto :fail
echo OK: каталоги созданы в EPICA_work\\catalog.
echo Экспорт текстур и P0/P1/P2 graphics: tools\\windows\\08_BUILD_TEXTURE_CATALOG.bat
pause
exit /b 0
:missing
echo ERROR: Не найден один из инструментов EPICA в tools\\epica.
pause
exit /b 1
:fail
echo ERROR: распаковка не завершена. Оригинальный EPICA.BIN не изменён.
pause
exit /b 1
