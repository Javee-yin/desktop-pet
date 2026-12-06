# -*- coding: utf-8 -*-
"""把 build_exe.bat 以 GBK 写盘（cmd 只认 ANSI），避免中文把命令行切碎。"""
import io

TXT = r"""@echo off
setlocal
cd /d "%~dp0"

echo === 打包单文件 exe ===
echo.

rem PATH 里的 python 可能是别的运行时（没装 PyInstaller），这里挨个试
set "PYEXE="
for %%P in (
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    "%ProgramFiles%\Python313\python.exe"
    "%ProgramFiles%\Python312\python.exe"
) do (
    if not defined PYEXE if exist %%P (
        %%P -c "import PyInstaller, PIL" >nul 2>nul
        if errorlevel 1 (echo   [skip] %%~dpP) else (set "PYEXE=%%~P")
    )
)
if not defined PYEXE (
    python -c "import PyInstaller, PIL" >nul 2>nul
    if not errorlevel 1 set "PYEXE=python"
)
if not defined PYEXE (
    echo [x] 没找到装了 PyInstaller 和 Pillow 的 Python
    echo     先执行: python -m pip install pyinstaller pillow
    goto fail
)

echo 使用: %PYEXE%
echo.

"%PYEXE%" -u tools\make_icon.py
if errorlevel 1 goto fail

"%PYEXE%" -m PyInstaller --noconfirm --clean --onefile --windowed --name DesktopPet --icon pet.ico --hidden-import tkinter --exclude-module numpy --exclude-module matplotlib start.pyw
if errorlevel 1 goto fail

if not exist dist\DesktopPet.exe (
    echo [x] 没生成 dist\DesktopPet.exe
    goto fail
)
for %%F in (dist\DesktopPet.exe) do echo.
for %%F in (dist\DesktopPet.exe) do echo 完成: dist\DesktopPet.exe  %%~zF 字节
echo.
echo 注意: 本机若开着「智能应用控制」(Smart App Control)，
echo 未签名的 exe 会被系统直接拦掉。
pause
exit /b 0

:fail
echo.
echo 打包失败，详见 build\DesktopPet\ 下的日志。
pause
exit /b 1
"""

io.open(r"D:\doubao\desktop-pet\build_exe.bat", "w", encoding="gbk", newline="\r\n").write(TXT)
print("written")
