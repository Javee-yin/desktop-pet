"""恋爱系统四个画面：送花脸红 / 约会 / 吃醋背身 / 面板恋爱条。

用法： python tools\\preview_love.py [输出路径]
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk  # noqa: E402

from capture_window import capture, list_windows, write_png  # noqa: E402
from desktop_pet import winutil  # noqa: E402
from desktop_pet.app import App  # noqa: E402
from desktop_pet.behavior import Pose  # noqa: E402

BG_COLOR = "#F6F1E8"

VARIANTS = [
    ("shy", dict(state="shy", blush=1.0, flipper=0.72, blink=0.9, mouth_open=0.22), "送我的吗？谢谢…"),
    ("date", dict(state="date", blush=0.85, offset_y=-13, flipper=0.3, mouth_open=0.18), "今天去哪玩？"),
    ("sulk", dict(state="sulk", spin=2.05), "哼，都不理我"),
]


def find_own_window(pid: int):
    for hwnd, title, cls, w, h in list_windows(pid):
        if cls == "TkTopLevel" and w > 100 and h > 100:
            return hwnd, w, h
    return None


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "love.png")
    winutil.set_dpi_awareness()

    root = tk.Tk()
    app = App(root)
    app.win.move_to(80, 120)
    app.win.canvas.configure(bg=BG_COLOR)
    app.root.configure(bg=BG_COLOR)
    try:
        app.root.attributes("-transparentcolor", "")
    except tk.TclError:
        pass
    root.update()
    time.sleep(0.15)
    app._frame = lambda: None

    info = None
    for _ in range(10):
        root.update()
        info = find_own_window(os.getpid())
        if info:
            break
        time.sleep(0.05)
    if not info:
        print("找不到自己的窗口")
        return 2
    hwnd, w, h = info

    tiles = []
    for name, kwargs, bubble in VARIANTS:
        app.renderer.draw(Pose(**kwargs), bubble=bubble, particles=(), clock=1.3)
        root.update()
        time.sleep(0.08)
        root.update()
        ok, data = capture(hwnd, w, h)
        if not ok:
            print("抓取失败:", name)
            return 3
        tiles.append(data)

    # 面板：开出来截一张
    app.stats.love = 82.0
    app.stats.confessed = False
    app.open_panel()
    root.update()
    time.sleep(0.4)
    root.update()
    panel_tile = None
    for hwnd2, title, cls, w2, h2 in list_windows(os.getpid()):
        if w2 > w and h2 > 100 and cls in ("TkTopLevel", "TkChild"):
            ok, data = capture(hwnd2, w2, h2)
            if ok:
                panel_tile = (w2, h2, data)
                break

    comp_w = w * len(tiles)
    comp = bytearray(comp_w * h * 4)
    for idx, data in enumerate(tiles):
        for y in range(h):
            src = y * w * 4
            dst = (y * comp_w + idx * w) * 4
            comp[dst:dst + w * 4] = data[src:src + w * 4]
    write_png(out, comp_w, h, bytes(comp))
    print("已生成", os.path.abspath(out), f"{comp_w}x{h}")

    if panel_tile:
        pw, ph, pdata = panel_tile
        pout = os.path.join(os.path.dirname(os.path.abspath(out)), "panel_love.png")
        write_png(pout, pw, ph, pdata)
        print("面板", pout, f"{pw}x{ph}")

    root.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
