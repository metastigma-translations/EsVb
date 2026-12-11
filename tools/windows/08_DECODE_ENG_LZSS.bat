@echo off
setlocal
cd /d "%~dp0..\.."
chcp 65001 >nul
set "PY=py -3"
py -3 --version >nul 2>nul
if errorlevel 1 set "PY=python"
if not exist "LZSS_FILES" (
  echo ERROR: извлеки LZSS_FILES.7z так, чтобы папка LZSS_FILES лежала в корне репозитория.
  pause
  exit /b 1
)
if exist "ENG_DECODED\manifest.json" (
  echo ERROR: ENG_DECODED уже существует. Переименуй или удали старый результат вручную.
  pause
  exit /b 1
)
%PY% "tools\eng_lzss\eng_lzss_tool.py" decode "LZSS_FILES" -o "ENG_DECODED" --reference-dir "LZSS_FILES"
if errorlevel 1 goto :fail
echo OK: ресурсы декодированы в ENG_DECODED.
pause
exit /b 0
:fail
echo ERROR: декодирование не завершилось.
pause
exit /b 1
