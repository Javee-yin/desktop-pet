"""Windows 平台相关的小工具：DPI、单实例、工作区、开机自启。"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

ERROR_ALREADY_EXISTS = 183
MONITOR_DEFAULTTONEAREST = 2
SPI_GETWORKAREA = 0x0030


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT),
                ("rcWork", RECT), ("dwFlags", ctypes.c_ulong)]


def set_dpi_awareness() -> None:
    """让窗口坐标等于物理像素，缩放比例自己算，避免拖动时错位。"""
    try:
        # PER_MONITOR_AWARE_V2 = -4
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


def single_instance(name: str = "Local\\DesktopPet.SingleInstance"):
    """返回互斥体句柄；已有实例在跑则返回 None。"""
    handle = kernel32.CreateMutexW(None, False, name)
    if not handle:
        return None
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return None
    return handle


def message_box(text: str, title: str = "桌面宠物", flags: int = 0x00000040) -> None:
    try:
        user32.MessageBoxW(None, text, title, flags)
    except Exception:
        pass


def primary_work_area() -> tuple[int, int, int, int]:
    """主屏可用区域（已排除任务栏）。"""
    rect = RECT()
    if user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
        return (rect.left, rect.top, rect.right, rect.bottom)
    return (0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))


def work_area_at(x: float, y: float) -> tuple[int, int, int, int]:
    """给定屏幕坐标所在显示器的工作区，多屏时按最近屏取值。"""
    try:
        pt = wt.POINT(int(x), int(y))
        mon = user32.MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(mon, ctypes.byref(info)):
            r = info.rcWork
            return (r.left, r.top, r.right, r.bottom)
    except Exception:
        pass
    return primary_work_area()


def _pythonw() -> str:
    exe = sys.executable or ""
    if exe.lower().endswith("python.exe"):
        candidate = exe[:-len("python.exe")] + "pythonw.exe"
        try:
            open(candidate, "rb").close()
            return candidate
        except OSError:
            pass
    return exe


def autostart_command(launcher: str) -> str:
    if launcher.lower().endswith(".exe"):
        return f'"{launcher}"'
    return f'"{_pythonw()}" "{launcher}"'


def set_autostart(enabled: bool, launcher: str, key_name: str = "DesktopPet") -> bool:
    """写 HKCU 的 Run 项，无需管理员权限。"""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                              r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            if enabled:
                winreg.SetValueEx(key, key_name, 0, winreg.REG_SZ, autostart_command(launcher))
            else:
                try:
                    winreg.DeleteValue(key, key_name)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def open_in_explorer(path: str) -> None:
    try:
        subprocess.Popen(["explorer", "/select,", path])
    except OSError:
        pass
