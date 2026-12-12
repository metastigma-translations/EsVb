@echo off
setlocal
cd /d "%~dp0..\\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "tools\\epica\\epica_texture_tool.pyz" (
  echo ERROR: missing tools\\epica\\epica_texture_tool.pyz
  pause
  exit /b 1
)
if not exist "tools\\epica\\epica_tool.py" (
  echo ERROR: missing tools\\epica\\epica_tool.py
  pause
  exit /b 1
)
if not exist "EPICA_work\\manifest.json" (
  echo ERROR: run 02_UNPACK_EPICA.bat first
  pause
  exit /b 1
)
echo === Rebuild verified 702-resource / 213-TIM catalog ===
%PY% "tools\\epica\\epica_texture_tool.pyz" prepare --workdir "EPICA_work" --epica-tool "tools\\epica\\epica_tool.py"
if errorlevel 1 goto :fail
echo === Export all standard TIM blocks, CLUTs and indexed PNGs ===
%PY% "tools\\epica\\epica_texture_tool.pyz" export --workdir "EPICA_work" --outdir "EPICA_TEXTURES"
if errorlevel 1 goto :fail
echo OK: resource_catalog.csv, texture_catalog.csv and EPICA_TEXTURES are ready.
pause
exit /b 0
:fail
echo ERROR: texture catalog/export failed; original EPICA.BIN was not modified.
pause
exit /b 1