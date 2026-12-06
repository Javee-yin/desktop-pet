"""列出某进程所有可见窗口的位置（用于核对两只企鹅的站位）。"""
import ctypes
import ctypes.wintypes as w
import io
import sys

pid = int(io.open(r"D:\doubao\desktop-pet\tools\pid.txt", encoding="utf-8-sig").read().strip())
if len(sys.argv) > 1:
    pid = int(sys.argv[1])

u = ctypes.windll.user32
out = []


@ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
def cb(h, _l):
    p = w.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == pid and u.IsWindowVisible(h):
        r = w.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        out.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
    return True


u.EnumWindows(cb, 0)
out.sort()
for x in out:
    print("x=%d y=%d w=%d h=%d" % x)
