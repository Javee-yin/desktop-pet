import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

from desktop_pet import pet3d
from desktop_pet.behavior import Pose
from desktop_pet.renderer import DH, DW

m = pet3d.build()
s = 0.8
w, h = int(DW * s), int(DH * s)
ys = [-0.6, -0.3, 0.0, 0.3, 0.6]
frames = []
for y in ys:
    p = Pose()
    p.blush = 1.0
    frames.append(pet3d.render(m, w, h, s, p, yaw=y).convert("RGB"))
strip = Image.new("RGB", (w * len(frames), h), (245, 246, 248))
for i, f in enumerate(frames):
    strip.paste(f, (i * w, 0))
strip.save(r"D:\doubao\desktop-pet\tools\yaw_sign.png")
print("ok", ys)
