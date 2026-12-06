import ast
import io

root = r"D:\doubao\desktop-pet"
ap = []


def patch(rel, pairs):
    p = root + "\\" + rel
    s = io.open(p, encoding="utf-8").read()
    for tag, old, new in pairs:
        assert old in s, "MISS %s %s" % (rel, tag)
        s = s.replace(old, new, 1)
        ap.append(tag)
    ast.parse(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


# merge() 只搬顶点/面，脚和鳍的标记丢了 —— 她的网格没有 foot_side/flip_side，
# 所以走路只有身子摇、没有抬脚摆鳍。
patch(r"desktop_pet\pet3d.py", [
    ("tags", """    mesh = Mesh()
    mesh.merge(build())
    bx, by = -28.0, -80.0""",
     """    src = build()
    mesh = Mesh()
    mesh.merge(src)
    # merge 只搬顶点和面，脚 / 鳍的标记必须单独带过来，否则她走路不抬脚、鳍也不摆
    mesh.foot_side = list(src.foot_side)
    mesh.flip_side = list(src.flip_side)
    bx, by = -28.0, -80.0"""),
])

# 她的走路参数改成和他一模一样
patch(r"desktop_pet\partner.py", [
    ("phase", "p.walk_phase += dt * 14.0", "p.walk_phase += dt * 11.0"),
    ("flip", "p.flipper = math.sin(p.walk_phase * 0.5) * 0.95",
     "p.flipper = math.sin(p.walk_phase * 0.5) * 0.75"),
    ("bob", """            p.flipper = math.sin(p.walk_phase * 0.5) * 0.75
            p.offset_y = -2.4 * abs(math.sin(p.walk_phase * 0.5))""",
     """            p.flipper = math.sin(p.walk_phase * 0.5) * 0.75
            p.offset_y = 0.0"""),
])

print("OK " + ",".join(ap))
