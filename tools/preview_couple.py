"""他 + 她 的对照图：粉围巾和蝴蝶结够不够明显。

用法： python tools\\preview_couple.py [输出路径]
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, r"D:\doubao\desktop-pet")
from PIL import Image  # noqa: E402

from desktop_pet import pet3d  # noqa: E402
from desktop_pet.behavior import Pose  # noqa: E402

W, H, S = 220, 281, 1.6


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else r"D:\doubao\desktop-pet\tools\couple.png"
    male = pet3d.build()
    female = pet3d.build_female()
    frames = []
    for mesh, pal, yaw, pose in (
        (male, pet3d.BASE, 0.0, Pose(state="idle")),
        (male, pet3d.BASE, 0.0, Pose(state="shy", blush=0.9)),
        (female, pet3d.FEMALE, 0.0, Pose(state="idle")),
        (female, pet3d.FEMALE, 0.0, Pose(state="shy", blush=1.0)),
        (female, pet3d.FEMALE, 0.9, Pose(state="idle")),
    ):
        img = pet3d.render(mesh, int(W * S), int(H * S), S, pose, yaw=yaw,
                           ss=2, key=(246, 241, 232), base=pal)
        frames.append(img)

    comp = Image.new("RGB", (frames[0].width * len(frames), frames[0].height), (246, 241, 232))
    for i, img in enumerate(frames):
        comp.paste(img, (i * frames[0].width, 0))
    comp.save(out)
    print("已生成", os.path.abspath(out), comp.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
