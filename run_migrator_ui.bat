@echo off
setlocal

rem The wizard runs without a window (pythonw), writing what it prints to vpxwiz.log next to this file; Stop server
rem in the browser stops it, and it stops by itself when the browser page is closed. A start that fails shows a
rem message box. run_migrator_console.bat (or VPXWIZ_CONSOLE=1) runs it in this window instead, to troubleshoot.

set "SCRIPT=%~dp0migrate_vpx109.py"
set "BUNDLED_PY=%~dp0python\python.exe"
set "BUNDLED_PYW=%~dp0python\pythonw.exe"
set "PY_CMD="
set "PYW_CMD="
set "PYTHONUTF8=1"

if exist "%BUNDLED_PY%" goto :run_bundled

where py >nul 2>nul
if not errorlevel 1 (
    py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
    if not errorlevel 1 (
        set "PY_CMD=py -3"
        where pyw >nul 2>nul && set "PYW_CMD=pyw -3"
        goto :run
    )
)

where python >nul 2>nul
if not errorlevel 1 (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
    if not errorlevel 1 (
        set "PY_CMD=python"
        where pythonw >nul 2>nul && set "PYW_CMD=pythonw"
        goto :run
    )
)

where python3 >nul 2>nul
if not errorlevel 1 (
    python3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
    if not errorlevel 1 (
        set "PY_CMD=python3"
        where pythonw >nul 2>nul && set "PYW_CMD=pythonw"
        goto :run
    )
)

echo.
echo Python 3.9 or newer was not found on your PATH.
echo Download the Windows portable ZIP from GitHub Releases (includes Python),
echo or install Python from https://www.python.org/downloads/ and check
echo "Add python.exe to PATH" during installation, then run this file again.
echo.
pause
exit /b 1

:run_bundled
if not "%VPXWIZ_CONSOLE%"=="1" if exist "%BUNDLED_PYW%" (
    start "" /D "%~dp0." "%BUNDLED_PYW%" "%SCRIPT%" --web %*
    exit /b 0
)
pushd "%~dp0"
"%BUNDLED_PY%" "%SCRIPT%" --web %*
set "EXIT_CODE=%errorlevel%"
popd
if not "%EXIT_CODE%"=="0" (
    echo.
    pause
)
exit /b %EXIT_CODE%

:run
if not "%VPXWIZ_CONSOLE%"=="1" if defined PYW_CMD (
    start "" /D "%~dp0." %PYW_CMD% "%SCRIPT%" --web %*
    exit /b 0
)
pushd "%~dp0"
%PY_CMD% "%SCRIPT%" --web %*
set "EXIT_CODE=%errorlevel%"
popd
if not "%EXIT_CODE%"=="0" (
    echo.
    pause
)

exit /b %EXIT_CODE%
