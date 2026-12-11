@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "tools\epica\epica_tool.py" (
  echo ERROR: не найден tools\epica\epica_tool.py. Сначала выполни PREPARE_TOOLS.bat.
  pause
  exit /b 1
)
if not exist "tools\epica\unpack_resource_lzss.py" (
  echo ERROR: не найден декодер внутренних LZSS-ресурсов.
  pause
  exit /b 1
)
if not exist "EPICA.BIN" (
  echo ERROR: положи оригинальный EPICA.BIN в корень комплекта.
  pause
  exit /b 1
)
if exist "EPICA_work\manifest.json" (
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
echo === Первый этап: внешний EPICA-контейнер ===
%PY% "tools\epica\epica_tool.py" unpack "EPICA.BIN" -o "EPICA_work"
if errorlevel 1 goto :fail
echo === Второй этап: внутренние LZSS-ресурсы ===
%PY% "tools\epica\unpack_resource_lzss.py" --workdir "EPICA_work" --epica-tool "tools\epica\epica_tool.py"
if errorlevel 1 goto :fail
echo OK: EPICA_work создан; внутренний LZSS распакован, manifest исправлен.
pause
exit /b 0
:fail
echo ERROR: распаковка не завершилась. Оригинальный EPICA.BIN не изменён.
pause
exit /b 1
