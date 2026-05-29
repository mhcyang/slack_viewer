@echo off
chcp 65001 >nul
title Slack Archive Viewer

echo ======================================
echo   Slack Archive Viewer
echo   Author: Mark Yang ^| v1.2.0
echo ======================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [!] Error: Python not found
    echo     Please install Python: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

REM Check/Install Flask
python -c "import flask" 2>nul
if errorlevel 1 (
    echo [*] Installing Flask...
    pip install flask -q
)

echo [*] Starting server...
echo.

python slack_viewer.py

pause
