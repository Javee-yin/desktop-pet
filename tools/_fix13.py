import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\pet3d.py"
s = io.open(p, encoding="utf-8").read()

old = """    small = img.reduce(ss) if ss > 1 else img"""
new = """    # 腮红：和眼睛一样按 3D 位置投影，侧脸 / 转身时不会贴在错的地方
    blush = min(1.0, max(0.0, float(getattr(pose, "blush", 0.0))))
    if blush > 0.02:
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for side in (-1, 1):
            chx, chy = side * 46.0, -12.0
            chz = _surf_z(chx, chy) + 1.0
            nnx, nny, nnz = surf_normal(chx, chy, chz)
            nzf = rot(nnx, nny, nnz)[2]
            if nzf <= 0.20:
                continue
            wx, wy, wz = chx, chy, chz
            if squash:
                wx *= sq_x
                wy = PIVY + (wy - PIVY) * sq_y
            wx, wy, wz = rot(wx, wy, wz)
            kk = CAM / (CAM - wz)
            bx = (CX + wx * kk) * pix - x0
            by = (CY + wy * kk + dy) * pix - y0
            rx = 10.0 * kk * pix * (0.50 + 0.50 * min(1.0, nzf)) * (0.60 + 0.40 * blush)
            ry = rx * 0.58
            od.ellipse([bx - rx, by - ry, bx + rx, by + ry],
                       fill=(238, 122, 142, int(210 * blush)))
        img = Image.alpha_composite(img, ov)
        dr = ImageDraw.Draw(img)

    small = img.reduce(ss) if ss > 1 else img"""
assert old in s
s = s.replace(old, new, 1)
ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

q = r"D:\doubao\desktop-pet\desktop_pet\renderer.py"
t = io.open(q, encoding="utf-8").read()
old_call = """        if float(getattr(pose, "blush", 0.0)) > 0.02:
            self._draw_blush(pose, dy)
"""
assert old_call in t
t = t.replace(old_call, "", 1)
ast.parse(t)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("OK blush")
