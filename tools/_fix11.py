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


# 两个人走路都收一点幅度
patch(r"desktop_pet\pet3d.py", [
    ("bob", "bob = -2.8 * abs(math.sin(walk)) * walk_amt",
     "bob = -1.9 * abs(math.sin(walk)) * walk_amt"),
    ("flip", "ang = -sdir * (0.05 + flip * 0.85)",
     "ang = -sdir * (0.05 + flip * 0.55)"),
    ("lift", """                y -= 12.0 * lift
                z += 5.0 * lift
                x += sdir * 3.4 * lift""",
     """                y -= 8.5 * lift
                z += 3.6 * lift
                x += sdir * 2.2 * lift"""),
])

# 他：鳍摆回来
patch(r"desktop_pet\behavior.py", [
    ("flip", "p.flipper = math.sin(p.walk_phase * 0.5) * 0.75",
     "p.flipper = math.sin(p.walk_phase * 0.5) * 0.52"),
])

# 她：走慢一点、鳍摆同样幅度
patch(r"desktop_pet\partner.py", [
    ("speed", "SPEED = 112.0", "SPEED = 78.0"),
    ("flip", "p.flipper = math.sin(p.walk_phase * 0.5) * 0.75",
     "p.flipper = math.sin(p.walk_phase * 0.5) * 0.52"),
])

print("OK " + ",".join(ap))
