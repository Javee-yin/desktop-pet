"""把宠物各个状态的画面拼成一张预览图，方便调美术。

用法： python tools\\preview_strip.py [输出路径]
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
    ("idle", dict(state="idle"), None),
    ("blink", dict(state="idle", blink=1.0), None),
    ("walk", dict(state="walk", facing=-1, walk_phase=1.2, breath=0.3), None),
    ("sleep", dict(state="sleep", blink=1.0), None),
    ("drag", dict(state="drag", eye_wide=1.0, mouth_open=0.5), None),
    ("fly", dict(state="fly", eye_wide=1.0, mouth_open=0.8, offset_y=-30), None),
    ("dance", dict(state="dance", spin=1.1, mouth_open=0.5, offset_y=-12), None),
    ("dizzy", dict(state="dizzy", dizzy=1.0, mouth_open=0.3, spin=0.2), None),
    ("bubble", dict(state="idle"), "小鱼干！最爱！"),
]


def find_own_window(pid: int):
    for hwnd, title, cls, w, h in list_windows(pid):
        if cls == "TkTopLevel" and w > 100 and h > 100:
            return hwnd, w, h
    return None


def solid_background(app, color: str) -> None:
    """临时关掉抠色透明换成纯色底：PrintWindow 抓透明窗口时背景不可控。"""
    app.win.canvas.configure(bg=color)
    app.root.configure(bg=color)
    try:
        app.root.attributes("-transparentcolor", "")
    except tk.TclError:
        pass


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "preview.png")
    winutil.set_dpi_awareness()

    root = tk.Tk()
    app = App(root)
    app.win.move_to(80, 120)
    solid_background(app, BG_COLOR)
    root.update()
    time.sleep(0.15)
    app._frame = lambda: None          # 冻结主循环，保持手动指定的姿态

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

    comp_w = w * len(tiles)
    comp = bytearray(comp_w * h * 4)
    for idx, data in enumerate(tiles):
        for y in range(h):
            src = y * w * 4
            dst = (y * comp_w + idx * w) * 4
            comp[dst:dst + w * 4] = data[src:src + w * 4]
    write_png(out, comp_w, h, bytes(comp))
    print("已生成", os.path.abspath(out), f"{comp_w}x{h}")
    root.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
