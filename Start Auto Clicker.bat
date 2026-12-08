@echo off
cd /d "%~dp0"
if exist "%~dp0dist\AFK Auto Clicker.exe" (
    start "" "%~dp0dist\AFK Auto Clicker.exe"
    exit /b 0
)
where pyw >nul 2>&1
if %errorlevel%==0 (
    start "" pyw -3 "%~dp0autoclicker.py"
    exit /b 0
)
start "" pythonw "%~dp0autoclicker.py"
