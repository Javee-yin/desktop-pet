"""连拍她的窗口（按围巾粉色挑窗口）：验证她走路抬脚摆鳍。

用法： python tools\\shot_her.py <pid>
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import capture_window as cw  # noqa: E402
from PIL import Image  # noqa: E402

TMP = r"D:\doubao\desktop-pet\tools\_her_tmp.png"


def windows(pid):
    out = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        p = wt.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and ctypes.windll.user32.IsWindowVisible(h):
            r = wt.RECT()
            ctypes.windll.user32.GetWindowRect(h, ctypes.byref(r))
            out.append((h, r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    ctypes.windll.user32.EnumWindows(cb, 0)
    return out


def pink_score(img):
    n = 0
    w, h = img.size
    for y in range(int(h * 0.45), int(h * 0.62), 3):
        for x in range(0, w, 3):
            r, g, b = img.getpixel((x, y))
            if r > 190 and g < 175 and b > 110:
                n += 1
    return n


def shot(hwnd, w, h):
    ok, data = cw.capture(hwnd, w, h)
    cw.write_png(TMP, w, h, data)
    return Image.open(TMP).convert("RGB")


def main():
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        pass
    pid = int(sys.argv[1])
    wins = windows(pid)
    if len(wins) < 2:
        print("她现在不在（只有一个窗口）")
        return 1
    best, score = None, -1
    for hwnd, x, y, w, h in wins:
        s = pink_score(shot(hwnd, w, h))
        if s > score:
            best, score = (hwnd, w, h), s
    hwnd, w, h = best
    frames = []
    for _ in range(6):
        frames.append(shot(hwnd, w, h))
        time.sleep(0.28)
    strip = Image.new("RGB", (w * len(frames), h), (240, 242, 245))
    for i, f in enumerate(frames):
        strip.paste(f, (i * w, 0))
    out = r"D:\doubao\desktop-pet\tools\her_walk_live.png"
    strip.save(out)
    print("saved", out, strip.size, "pink", score)
    return 0


if __name__ == "__main__":
    sys.exit(main())
