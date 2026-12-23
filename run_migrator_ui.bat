@echo off
rem Old name of run_wizard.bat, kept only so wizard builds before 2026.12.23.86 can update themselves to this one
rem (their updater looks for this file). Start the wizard with run_wizard.bat.
call "%~dp0run_wizard.bat" %*
