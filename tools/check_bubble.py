"""临时脚本：渲染几条长台词的气泡，检查是否折行/溢出。

用法： python tools\\_bubble_check.py
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk  # noqa: E402

from capture_window import capture, write_png  # noqa: E402
from preview_strip import BG_COLOR, find_own_window, solid_background  # noqa: E402
from desktop_pet import winutil  # noqa: E402
from desktop_pet.app import App  # noqa: E402
from desktop_pet.behavior import Pose  # noqa: E402

TEXTS = [
    "呼噜呼噜…企鹅也会打呼",
    "精神了！还能再战三小时",
    "嘿嘿，被摸头了",
    "好饱好饱，一口都吃不下了",
    "别戳啦，再戳我就生气了",
    "小鱼干！最爱！",
]


def main() -> int:
    winutil.set_dpi_awareness()
    root = tk.Tk()
    app = App(root)
    app.win.move_to(80, 120)
    app.cfg["scale"] = 1.6 / app._dpi_factor()
    app.rebuild_window()
    root.update()
    solid_background(app, BG_COLOR)
    root.update()
    app._frame = lambda: None
    info = None
    for _ in range(10):
        root.update()
        info = find_own_window(os.getpid())
        if info:
            break
        time.sleep(0.05)
    hwnd, w, h = info
    print("window", w, h)
    for t in TEXTS:
        app.renderer.draw(Pose(state="idle"), bubble=t, particles=(), clock=1.3)
        root.update()
        bb = app.renderer.canvas.bbox("bubble")
        tb = app.renderer.canvas.bbox("all")
        print(f"{t}  bubble={bb}  canvas_limit={w}  ok={bb and bb[0] >= 0 and bb[2] <= w}")
    app.renderer.draw(Pose(state="idle"), bubble=TEXTS[0], particles=(), clock=1.3)
    root.update()
    time.sleep(0.1)
    root.update()
    ok, data = capture(hwnd, w, h)
    if ok:
        write_png(os.path.join(os.path.dirname(__file__), "bubble.png"), w, h, data)
    root.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
