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
echo [INFO] Starting text, texture and Russian font build, EXE patch and EPICA repack.
%PYTHON% workflow_two_bat.py build
set "WORKFLOW_RC=%ERRORLEVEL%"
if not "%WORKFLOW_RC%"=="0" goto fail

echo.
echo [OK] EPICA_TRANSLATED.BIN and SLPS_014.65_RU were created and verified.
pause
exit /b 0

:no_python
echo [ERROR] Python 3.10 or newer was not found. Install Python and run this file again.
pause
exit /b 9009

:fail
echo.
echo [ERROR] Build workflow failed with exit code %WORKFLOW_RC%.
echo Original files, DUMPS and TEXTURES were preserved by the workflow.
echo BUILD temporary files, if present, were retained for diagnostics.
pause
exit /b %WORKFLOW_RC%
