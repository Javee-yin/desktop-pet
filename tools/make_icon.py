"""从 3D 渲染生成多尺寸 exe 图标（pet.ico），带浅色圆角底，任务栏深色也看得清。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageChops, ImageDraw

from desktop_pet import pet3d

pose = type("P", (), {"breath": 0.0, "mouth_open": 0.0, "blink": 0.0,
                      "eye_wide": 0.0, "offset_y": 0.0})()
KEY = (14, 13, 12)
img = pet3d.render(pet3d.build(), 352, 449, 1.55, pose, 0.26, 0.0, 0.0, ss=3)

# 渲染出来是画在抠色底上的，先把底色抠成透明
diff = ImageChops.difference(img.convert("RGB"), Image.new("RGB", img.size, KEY))
mask = diff.convert("L").point(lambda v: 0 if v < 6 else 255)
rgba = img.convert("RGBA")
rgba.putalpha(mask)
img = rgba.crop(rgba.getbbox())

w, h = img.size
side = max(w, h)
pad = Image.new("RGBA", (side, side), (0, 0, 0, 0))
pad.paste(img, ((side - w) // 2, (side - h) // 2))

S = 256
canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(canvas).rounded_rectangle((4, 4, S - 4, S - 4), radius=56,
                                         fill=(248, 246, 241, 255))
pet = pad.resize((int(S * 0.86), int(S * 0.86)), Image.LANCZOS)
canvas.alpha_composite(pet, ((S - pet.width) // 2, int(S * 0.11)))

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pet.ico")
canvas.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
canvas.save(out.replace(".ico", "_preview.png"))
print("icon:", out)
