@echo off
setlocal
cd /d "%~dp0..\\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "tools\\epica\\build_epica_texture_tool.py" (
  echo ERROR: missing tools\\epica\\build_epica_texture_tool.py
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
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)"
if errorlevel 1 (
  echo ERROR: Python 3.9 or newer is required.
  pause
  exit /b 1
)
%PY% -c "import PIL" >nul 2>nul
if errorlevel 1 (
  echo ERROR: Pillow is required for PNG export. Install with: py -3 -m pip install Pillow
  pause
  exit /b 1
)
echo === Verify/rebuild P2-aware graphics tool and golden fixture ===
%PY% "tools\\epica\\build_epica_texture_tool.py"
if errorlevel 1 goto :fail
echo === Build complete 702-resource / 213-TIM / 39-image-set catalog ===
%PY% "tools\\epica\\epica_texture_tool.pyz" prepare --workdir "EPICA_work" --epica-tool "tools\\epica\\epica_tool.py"
if errorlevel 1 goto :fail
echo === Export all standard TIM images ===
%PY% "tools\\epica\\epica_texture_tool.pyz" export --workdir "EPICA_work" --outdir "EPICA_TEXTURES"
if errorlevel 1 goto :fail
echo === Export custom P0/P1/P2 graphics: 39 CLUT / 624 root tiles / 1092 P2 ===
%PY% "tools\\epica\\epica_texture_tool.pyz" graphics-export --workdir "EPICA_work" --outdir "EPICA_GRAPHICS"
if errorlevel 1 goto :fail
echo OK: catalogs in EPICA_work\\catalog; exports in EPICA_TEXTURES and EPICA_GRAPHICS.
pause
exit /b 0
:fail
echo ERROR: texture/graphics catalog export did not complete. Original EPICA.BIN is unchanged.
pause
exit /b 1
