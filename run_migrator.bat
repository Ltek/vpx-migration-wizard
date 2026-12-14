@echo off
setlocal

set "SCRIPT=%~dp0migrate_vpx109.py"
set "PY_CMD="

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
    if %errorlevel%==0 set "PY_CMD=py -3"
)

if not defined PY_CMD (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
        if %errorlevel%==0 set "PY_CMD=python"
    )
)

if not defined PY_CMD (
    where python3 >nul 2>nul
    if %errorlevel%==0 (
        python3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
        if %errorlevel%==0 set "PY_CMD=python3"
    )
)

if not defined PY_CMD (
    echo.
    echo Python 3.9 or newer was not found on your PATH.
    echo Download Python from https://www.python.org/downloads/ and check
    echo "Add python.exe to PATH" during installation, then run this file again.
    echo.
    pause
    exit /b 1
)

%PY_CMD% "%SCRIPT%" %*
set "EXIT_CODE=%errorlevel%"

if "%~1"=="" (
    echo.
    pause
)

exit /b %EXIT_CODE%
