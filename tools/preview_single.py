"""放大渲染一帧，用来细看美术。

用法： python tools\\preview_single.py [输出路径] [放大倍数]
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


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "single.png")
    zoom = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    winutil.set_dpi_awareness()

    root = tk.Tk()
    app = App(root)
    app.win.move_to(80, 120)
    # 只改内存里的倍数，不走 set_scale（那会写回用户的 config.json）
    app.cfg["scale"] = zoom / app._dpi_factor()
    app.rebuild_window()
    root.update()
    app.win.move_to(80, 120)
    solid_background(app, BG_COLOR)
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

    app.renderer.draw(Pose(state="idle"), particles=(), clock=1.3)
    root.update()
    time.sleep(0.1)
    root.update()
    ok, data = capture(hwnd, w, h)
    if not ok:
        print("抓取失败")
        return 3
    write_png(out, w, h, data)
    print("已生成", os.path.abspath(out), f"{w}x{h}")
    root.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
