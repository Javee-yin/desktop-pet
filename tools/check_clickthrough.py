"""检查透明区域是否真的"点到就穿过去"。

原理：WindowFromPoint 返回屏幕某点命中的窗口句柄。
如果抠色区域是穿透的，那一点就不应该返回桌宠自己的窗口。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from capture_window import list_windows  # noqa: E402

user32 = ctypes.WinDLL("user32", use_last_error=True)


def main() -> int:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    target = None
    for pid in _pids():
        for hwnd, title, cls, w, h in list_windows(pid):
            if cls == "TkTopLevel":
                target = (hwnd, w, h, title)
                break
        if target:
            break
    if not target:
        print("没找到桌宠窗口")
        return 2

    hwnd, w, h, title = target
    rect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    left, top = rect.left, rect.top
    print(f"桌宠窗口 hwnd={hwnd} 位置=({left},{top}) 尺寸={w}x{h}")

    def hit(px, py):
        return user32.WindowFromPoint(wt.POINT(px, py))

    GA_ROOT = 2
    body_x, body_y = left + w // 2, top + int(h * 0.55)
    corner_x, corner_y = left + 3, top + 3

    h_body = hit(body_x, body_y)
    h_corner = hit(corner_x, corner_y)
    body_is_ours = user32.GetAncestor(h_body, GA_ROOT) == hwnd
    corner_is_ours = user32.GetAncestor(h_corner, GA_ROOT) == hwnd
    print(f"身体位置命中窗口: {h_body} -> {'落在桌宠上(正常)' if body_is_ours else '没落在桌宠上(异常)'}")
    print(f"左上透明角命中窗口: {h_corner} -> {'被桌宠挡住(异常)' if corner_is_ours else '穿透成功'}")
    ok = body_is_ours and not corner_is_ours
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def _pids():
    import subprocess
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-Process pythonw -ErrorAction SilentlyContinue | ForEach-Object { $_.Id }"],
        capture_output=True, text=True).stdout
    return [int(x) for x in out.split() if x.isdigit()]


if __name__ == "__main__":
    sys.exit(main())
