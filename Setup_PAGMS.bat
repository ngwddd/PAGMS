@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.13 --version >nul 2>&1
    if errorlevel 1 (
        python -c "import sys; raise SystemExit(sys.version_info[:2] != (3, 13))" >nul 2>&1
        if errorlevel 1 (
            py -V:Astral/CPython3.13 -m venv .venv
        ) else (
            python -m venv .venv
        )
    ) else (
        py -3.13 -m venv .venv
    )
    if errorlevel 1 (
        echo PAGMS needs Python 3.13 from the Windows Python launcher or PATH. 1>&2
        exit /b 1
    )
)
".venv\Scripts\python.exe" -m pip --version >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m ensurepip || exit /b 1
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || exit /b 1
if /i "%~1"=="--deps-only" exit /b 0
if /i "%~1"=="--empty" goto empty
if /i "%~1"=="--demo" goto demo
if not "%~1"=="" (
    echo Use --empty, --demo or --deps-only. 1>&2
    exit /b 1
)
if exist "data\pagms.sqlite3" (
    echo Existing database retained. Setup complete.
    exit /b 0
)
choice /c EDS /m "Choose Empty database, Demo database, or Skip initialization"
if errorlevel 3 exit /b 0
if errorlevel 2 goto demo
:empty
".venv\Scripts\python.exe" -m scripts.create_database
exit /b %errorlevel%
:demo
".venv\Scripts\python.exe" -m scripts.create_database || exit /b 1
".venv\Scripts\python.exe" -m scripts.seed_database
exit /b %errorlevel%
