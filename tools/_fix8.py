import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\partner.py"
s = io.open(p, encoding="utf-8").read()
ap = []


def rep(tag, old, new):
    global s
    assert old in s, "MISS " + tag
    s = s.replace(old, new, 1)
    ap.append(tag)


rep("call", "        self._update_pose(dt, abs(self.win.x - x0))",
    "        self._update_pose(dt, self.win.x - x0)")

rep("sig", """    def _update_pose(self, dt: float, moved: float = 0.0) -> None:
        p = self.pose
        # 只要这一帧真的挪了位置就算走路（跟着他调整站位时也要抬脚）
        moving = moved > 0.15
        p.state = "walk" if moving else "idle"
        p.breath = math.sin(self.time * 2.1)
        if moving:
            self.energy = 0.0
            p.walk_phase += dt * 10.5
            p.spin = 0.0
            p.flipper = math.sin(p.walk_phase * 0.5) * 0.4
        else:""",
    """    def _update_pose(self, dt: float, dx: float = 0.0) -> None:
        p = self.pose
        # 只要这一帧真的挪了位置就算走路（跟着他调整站位时也要抬脚）
        moving = abs(dx) > 0.15
        p.state = "walk" if moving else "idle"
        p.breath = math.sin(self.time * 2.1)
        if moving:
            self.energy = 0.0
            p.walk_phase += dt * 13.0
            p.spin = 0.0
            p.facing = 1 if dx > 0 else -1
            p.flipper = math.sin(p.walk_phase * 0.5) * 0.65
            p.offset_y = -2.4 * abs(math.sin(p.walk_phase * 0.5))
        else:""")

rep("look", """            if self.state == "stay":""",
    """            if self.state == "stay" and not moving:""")

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("OK " + ",".join(ap))
