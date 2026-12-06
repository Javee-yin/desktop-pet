"""看她走路到底有没有抬脚/摆鳍：出 6 帧走路 + 2 帧站着对照。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

from desktop_pet import pet3d
from desktop_pet.behavior import Pose
from desktop_pet.renderer import DH, DW

MESH = pet3d.build_female()
s = 0.8
w, h = int(DW * s), int(DH * s)
frames = []
for i in range(6):
    p = Pose()
    p.state = "walk"
    p.walk_phase = i * 0.9
    p.flipper = 0.4
    img = pet3d.render(MESH, w, h, s, p, yaw=0.3, walk=p.walk_phase,
                       walk_amt=1.0, flip=0.4, base=pet3d.FEMALE)
    frames.append(img.convert("RGB"))
for i in range(2):
    p = Pose()
    p.state = "idle"
    frames.append(pet3d.render(MESH, w, h, s, p, base=pet3d.FEMALE).convert("RGB"))

strip = Image.new("RGB", (w * len(frames), h), (245, 246, 248))
for i, f in enumerate(frames):
    strip.paste(f, (i * w, 0))
out = r"D:\doubao\desktop-pet\tools\her_walk.png"
strip.save(out)
print("saved", out, strip.size)
