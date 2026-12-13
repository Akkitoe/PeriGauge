@echo off
setlocal
cd /d "%~dp0"
where pythonw.exe >nul 2>&1
if not errorlevel 1 (
    start "" pythonw.exe -m perigauge
    exit /b
)
where pyw.exe >nul 2>&1
if not errorlevel 1 (
    start "" pyw.exe -3 -m perigauge
    exit /b
)
echo Please install 64-bit Python 3.11 or later with Tk support.
pause
