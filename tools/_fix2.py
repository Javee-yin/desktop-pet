import ast
import io

# ---------------- behavior：他来的时候会转头看她，她不在时才说想她
p = r"D:\doubao\desktop-pet\desktop_pet\behavior.py"
s = io.open(p, encoding="utf-8").read()
ap = []


def rep(tag, old, new):
    global s
    assert old in s, "MISS " + tag
    s = s.replace(old, new, 1)
    ap.append(tag)


rep("field", """        self._romance_cool = 0.0""",
    """        self._romance_cool = 0.0
        self.partner_here = False
        self._face_her = 0.0""")

rep("arrive", """        # side=+1 表示她站在他左边
        self.pose.facing = -1 if side > 0 else 1""",
    """        # side=+1 表示她站在他左边
        self.pose.facing = -1 if side > 0 else 1
        self.partner_here = True
        self._face_her = -0.42 if side > 0 else 0.42""")

rep("settled", """        self._romance_cool = self.t + random.uniform(2.5, 4.5)""",
    """        self._romance_cool = self.t + random.uniform(2.5, 4.5)
        self.partner_here = True""")

rep("left", """        self._last_gf = self.t""",
    """        self._last_gf = self.t
        self.partner_here = False
        self._face_her = 0.0""")

rep("spin", """        # 走路 / 跟随的步伐
        if self.state == "walk":""",
    """        # 她在旁边就一直偏着头看她
        if self.state not in ("walk", "dance", "dizzy", "fly"):
            p.spin = self._face_her

        # 走路 / 跟随的步伐
        if self.state == "walk":""")

rep("idle_line", """                if self.stats.confessed and random.random() < 0.35:""",
    """                if (self.stats.confessed and not self.partner_here
                        and random.random() < 0.35):""")

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# ---------------- partner：站着的时候也转头看他
q = r"D:\doubao\desktop-pet\desktop_pet\partner.py"
t = io.open(q, encoding="utf-8").read()
old = """            if self.state == "stay":
                p.facing = 1 if pet_cx > me_cx else -1"""
new = """            if self.state == "stay":
                p.facing = 1 if pet_cx > me_cx else -1
                p.spin = 0.42 if pet_cx > me_cx else -0.42"""
assert old in t
t = t.replace(old, new, 1)
ast.parse(t)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)

print("APPLIED " + ",".join(ap))
