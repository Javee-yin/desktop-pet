"""给 pet3d 加女朋友：粉围巾 + 头顶蝴蝶结 + 可选调色板。"""
import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\pet3d.py"
s = io.open(p, encoding="utf-8").read()
ap = []


def rep(tag, old, new):
    global s
    assert old in s, "MISS " + tag
    s = s.replace(old, new, 1)
    ap.append(tag)


# 1) 女性配色
rep("female_pal", '''AMBIENT = {"belly": (0.70, 0.42)''',
    '''# 女朋友：同款身体，粉围巾 + 粉蝴蝶结
FEMALE = dict(BASE)
FEMALE.update({
    "body": (54, 58, 74), "flipper": (50, 54, 70),
    "flipper_l": (50, 54, 70), "flipper_r": (50, 54, 70),
    "scarf": (247, 116, 150), "scarf_flap": (247, 116, 150),
    "scarf_dk": (198, 70, 104), "scarf_knot": (198, 70, 104),
    "bow": (255, 86, 132),
})

AMBIENT = {"belly": (0.70, 0.42)''')

rep("spec_bow", '''        "scarf_flap": 0.0, "scarf_lt": 0.8}''',
    '''        "scarf_flap": 0.0, "scarf_lt": 0.8, "bow": 0.5}''')

# 2) render 支持调色板
rep("sig", '''           flip: float = 0.0, squash: float = 0.0) -> Image.Image:''',
    '''           flip: float = 0.0, squash: float = 0.0,
           base: dict | None = None) -> Image.Image:''')

rep("pal", '''            col = (int(234 - 46 * tt), int(74 - 40 * tt), int(58 - 34 * tt), 255)''',
    '''            f0 = (base or BASE).get("scarf_flap", (234, 74, 58))
            col = (int(f0[0] - 46 * tt), int(f0[1] - 40 * tt), int(f0[2] - 34 * tt), 255)''')

rep("shade", '''            col = _shade(mat, BASE.get(mat, (128, 128, 128)), nx, ny, nz)''',
    '''            col = _shade(mat, (base or BASE).get(mat, (128, 128, 128)), nx, ny, nz)''')

# 3) 女版网格
rep("build_female", '''# ---------------------------------------------------------------- 渲染
BASE = {''',
    '''def build_female() -> Mesh:
    """他女朋友：同款身体，头顶多一个蝴蝶结。"""
    mesh = Mesh()
    mesh.merge(build())
    bx, by = -26.0, -84.0
    bz = _surf_z(bx, by) + 1.5
    # 两个结耳 + 中间一个小结
    for dx in (-13.0, 13.0):
        mesh.merge(_part(_ball(6), 12, 15.0, 9.5, 5.0, "bow",
                         bx + dx, by, bz + dx * 0.08, rot_z=dx * 0.035))
    mesh.merge(_part(_ball(5), 10, 6.0, 6.0, 6.0, "bow", bx, by, bz + 2.0))
    if len(mesh.foot_side) < len(mesh.verts):
        mesh.foot_side.extend([0] * (len(mesh.verts) - len(mesh.foot_side)))
    if len(mesh.flip_side) < len(mesh.verts):
        mesh.flip_side.extend([0] * (len(mesh.verts) - len(mesh.flip_side)))
    mesh.smooth()
    return mesh


# ---------------------------------------------------------------- 渲染
BASE = {''')

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("APPLIED " + ",".join(ap))
