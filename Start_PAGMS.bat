@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run Setup_PAGMS.bat first. 1>&2
    exit /b 1
)
".venv\Scripts\python.exe" -c "import flask, tzdata" >nul 2>&1
if errorlevel 1 (
    echo Dependencies are missing. Run Setup_PAGMS.bat first. 1>&2
    exit /b 1
)
".venv\Scripts\python.exe" -m scripts.start %*
exit /b %errorlevel%
