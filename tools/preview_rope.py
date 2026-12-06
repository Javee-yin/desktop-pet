"""渲染跳绳的几帧（真实 Tk 画布 + PrintWindow 抓图），拼成一条看绳子相位。

用法： python tools\\preview_rope.py [输出路径] [放大倍数]
"""
from __future__ import annotations

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tkinter as tk  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from capture_window import capture  # noqa: E402
from preview_strip import BG_COLOR, find_own_window, solid_background  # noqa: E402
from desktop_pet import winutil  # noqa: E402
from desktop_pet.app import App  # noqa: E402
from desktop_pet.behavior import Pose  # noqa: E402


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "rope.png")
    zoom = float(sys.argv[2]) if len(sys.argv) > 2 else 1.6
    winutil.set_dpi_awareness()

    root = tk.Tk()
    app = App(root)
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

    frames = []
    for k in range(5):
        t = 0.62 * k / 4.0
        cyc = t / 0.62
        up = math.sin((cyc % 1.0) * math.pi)
        pose = Pose(state="rope", offset_y=-36.0 * up, flipper=0.55,
                    mouth_open=0.2 + 0.3 * up,
                    rope=-math.pi * 0.5 + 2.0 * math.pi * cyc)
        app.renderer.draw(pose, particles=(), clock=1.0 + k)
        root.update()
        time.sleep(0.08)
        root.update()
        ok, data = capture(hwnd, w, h)
        if not ok:
            print("抓取失败")
            return 3
        frames.append(Image.frombytes("RGBA", (w, h), data, "raw", "BGRA").convert("RGB"))

    sheet = Image.new("RGB", (w * len(frames), h + 26), (248, 246, 242))
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(frames):
        sheet.paste(im, (i * w, 26))
        d.text((i * w + 8, 6), "t=%.2fs" % (0.62 * i / 4.0), fill=(110, 100, 90))
    sheet.save(out)
    print("已生成", os.path.abspath(out), sheet.size)
    root.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
