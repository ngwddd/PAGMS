@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
title PAGMS - Perth Art Gallery Management System
set "PAGMS_PY=runtime\python.exe"
if not exist "%PAGMS_PY%" set "PAGMS_PY=.venv\Scripts\python.exe"
if not exist "%PAGMS_PY%" (
    echo Python environment missing. Run Setup_PAGMS.bat for the source package, or extract the complete portable package. 1>&2
    if "%~2"=="" pause
    exit /b 1
)
echo [1/4] Checking the PAGMS runtime...
"%PAGMS_PY%" -B -c "import flask, tzdata, sqlite3" >nul 2>&1
if errorlevel 1 (
    echo Runtime check failed. Re-extract the complete portable package or rerun Setup_PAGMS.bat. 1>&2
    if "%~2"=="" pause
    exit /b 1
)
"%PAGMS_PY%" -X utf8 -B -m %*
set "PAGMS_RESULT=%errorlevel%"
if not "%PAGMS_RESULT%"=="0" if "%~2"=="" pause
exit /b %PAGMS_RESULT%
