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


# 3D：抬脚幅度、起伏、鳍摆幅一起放大，走路要看得出来
patch(r"desktop_pet\pet3d.py", [
    ("bob", "bob = -1.7 * abs(math.sin(walk)) * walk_amt",
     "bob = -2.8 * abs(math.sin(walk)) * walk_amt"),
    ("flip", "ang = -sdir * (0.05 + flip * 0.50)",
     "ang = -sdir * (0.05 + flip * 0.85)"),
    ("lift", """                y -= 7.0 * lift
                z += 3.2 * lift
                x += sdir * 1.6 * lift""",
     """                y -= 12.0 * lift
                z += 5.0 * lift
                x += sdir * 3.4 * lift"""),
])

# 她：步频再快一点、鳍摆大
patch(r"desktop_pet\partner.py", [
    ("phase", "p.walk_phase += dt * 13.0", "p.walk_phase += dt * 14.0"),
    ("flip", "p.flipper = math.sin(p.walk_phase * 0.5) * 0.65",
     "p.flipper = math.sin(p.walk_phase * 0.5) * 0.95"),
])

# 他：走路鳍也摆大一点
patch(r"desktop_pet\behavior.py", [
    ("flip", "p.flipper = math.sin(p.walk_phase * 0.5) * 0.45",
     "p.flipper = math.sin(p.walk_phase * 0.5) * 0.75"),
])

print("OK " + ",".join(ap))
