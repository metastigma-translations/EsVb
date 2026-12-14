@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if errorlevel 1 exit /b 1
chcp 65001 >nul 2>&1

py -3 --version >nul 2>&1
if not errorlevel 1 goto use_py
python --version >nul 2>&1
if errorlevel 1 goto no_python
set "PYTHON=python"
goto run_workflow

:use_py
set "PYTHON=py -3"

:run_workflow
echo [INFO] Starting full EPICA unpack, text dump and texture export.
%PYTHON% workflow_two_bat.py unpack
set "WORKFLOW_RC=%ERRORLEVEL%"
if not "%WORKFLOW_RC%"=="0" goto fail

echo.
echo [OK] EPICA unpack, text dumps and texture export completed.
pause
exit /b 0

:no_python
echo [ERROR] Python 3.10 or newer was not found. Install Python and run this file again.
pause
exit /b 9009

:fail
echo.
echo [ERROR] Unpack workflow failed with exit code %WORKFLOW_RC%.
echo Original EPICA.BIN and existing translation sources were not intentionally overwritten.
pause
exit /b %WORKFLOW_RC%
