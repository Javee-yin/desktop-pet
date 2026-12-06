@echo off
setlocal
cd /d "%~dp0"

rem Start the pet without leaving a console window behind.
rem Try the py launcher first, then pythonw, then python.

where pyw >nul 2>nul
if not errorlevel 1 (
    start "" pyw -3 "%~dp0start.pyw"
    exit /b 0
)

where pythonw >nul 2>nul
if not errorlevel 1 (
    start "" pythonw "%~dp0start.pyw"
    exit /b 0
)

where python >nul 2>nul
if not errorlevel 1 (
    start "" python "%~dp0start.pyw"
    exit /b 0
)

echo Python 3.8+ not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause
exit /b 1
