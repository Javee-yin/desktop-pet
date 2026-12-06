"""离线渲染 3D 企鹅，用来快速看造型（不启动整个桌宠）。

用法： python tools\\preview3d.py [输出路径] [倍数] [yaw角度] [状态]
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

from desktop_pet import pet3d  # noqa: E402
from desktop_pet.behavior import Pose  # noqa: E402


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "p3d.png")
    scale = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    yaw_deg = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    state = sys.argv[4] if len(sys.argv) > 4 else "idle"

    mesh = pet3d.build()
    pose = Pose(state=state)
    if state == "open":
        pose.mouth_open = 1.0

    w = int(220 * scale)
    h = int(281 * scale)
    img = pet3d.render(mesh, w, h, scale, pose, yaw=yaw_deg * 3.14159 / 180.0)
    bg = Image.new("RGB", img.size, (246, 241, 232))
    bg.paste(img, (0, 0))
    # 把抠色键（近黑底）涂成浅色，方便肉眼看轮廓
    px = bg.load()
    for yy in range(img.size[1]):
        for xx in range(img.size[0]):
            r, g, b = px[xx, yy]
            if r < 20 and g < 20 and b < 20:
                bg.putpixel((xx, yy), (246, 241, 232))
    bg.save(out)
    print("已生成", os.path.abspath(out), bg.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
