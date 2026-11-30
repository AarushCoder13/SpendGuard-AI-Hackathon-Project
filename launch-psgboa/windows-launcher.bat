@echo off
setlocal

set "SCRIPT_DIR=%~dp0"

where py >nul 2>nul
if %errorlevel% equ 0 (
    py -3 "%SCRIPT_DIR%.launcher.py" %*
    exit /b %errorlevel%
)

where python >nul 2>nul
if %errorlevel% equ 0 (
    python "%SCRIPT_DIR%.launcher.py" %*
    exit /b %errorlevel%
)

echo Python 3 not found in PATH. >&2
exit /b 1
