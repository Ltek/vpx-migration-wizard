@echo off
rem Runs the wizard in this console window, showing what it prints (for troubleshooting).
set "VPXWIZ_CONSOLE=1"
call "%~dp0run_migrator_ui.bat" %*
