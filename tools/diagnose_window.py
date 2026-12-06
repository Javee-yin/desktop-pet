"""诊断：打印桌宠窗口样式、屏幕尺寸，以及若干点命中的窗口信息。"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture_window import list_windows  # noqa: E402

user32 = ctypes.WinDLL("user32", use_last_error=True)
GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000


def describe(hwnd: int) -> str:
    if not hwnd:
        return "None"
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 2)
    user32.GetWindowTextW(hwnd, buf, length + 2)
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return f"hwnd={hwnd} class={cls.value!r} title={buf.value!r} rect=({r.left},{r.top},{r.right},{r.bottom})"


def main() -> int:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    print("screen:", user32.GetSystemMetrics(0), "x", user32.GetSystemMetrics(1))

    target = None
    for pid in _pids():
        for hwnd, title, cls, w, h in list_windows(pid):
            if cls == "TkTopLevel":
                target = (hwnd, w, h)
                break
        if target:
            break
    if not target:
        print("no pet window")
        return 2
    hwnd, w, h = target
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    print(describe(hwnd))
    print(f"exstyle=0x{ex & 0xFFFFFFFF:08x} layered={bool(ex & WS_EX_LAYERED)} "
          f"transparent={bool(ex & WS_EX_TRANSPARENT)}")
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    for name, px, py in (
        ("head", r.left + w // 2, r.top + int(h * 0.5)),
        ("body", r.left + w // 2, r.top + int(h * 0.8)),
        ("corner", r.left + 4, r.top + 4),
        ("left-edge-transparent", r.left + 8, r.top + int(h * 0.5)),
    ):
        hh = user32.WindowFromPoint(wt.POINT(px, py))
        print(f"{name:22s} ({px},{py}) -> {describe(hh)}")
    return 0


def _pids():
    import subprocess
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-Process pythonw -ErrorAction SilentlyContinue | ForEach-Object { $_.Id }"],
        capture_output=True, text=True).stdout
    return [int(x) for x in out.split() if x.isdigit()]


if __name__ == "__main__":
    sys.exit(main())
