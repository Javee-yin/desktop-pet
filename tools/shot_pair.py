"""抓 pid 名下所有无边框窗口的并集区域（桌宠 + 女朋友）。

用法： python tools\\shot_pair.py <pid> <输出png>
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from capture_window import list_windows  # noqa: E402
from desktop_pet import winutil  # noqa: E402
from shot_screen import grab  # noqa: E402

user32 = ctypes.windll.user32


def main() -> int:
    winutil.set_dpi_awareness()
    pid = int(sys.argv[1])
    out = sys.argv[2]
    boxes = []
    for hwnd, title, cls, w, h in list_windows(pid):
        if cls != "TkTopLevel":
            continue
        r = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        if r.right - r.left < 40 or r.bottom - r.top < 40:
            continue
        if not user32.IsWindowVisible(hwnd):
            continue
        boxes.append((r.left, r.top, r.right, r.bottom))
    if not boxes:
        print("no window")
        return 1
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    pad = 30
    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    img = grab(x0, y0, x1 - x0 + pad * 2, y1 - y0 + pad * 2)
    img.save(out)
    print("saved", out, img.size, "windows", len(boxes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
