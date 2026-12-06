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


# 记录本帧真实位移，按"真走了没"来决定走路动画
rep("x0", """        pet = self.app.win
        work = pet.work_area()
        s = self.app.scale
        step = SPEED * s * dt
        x = self.win.x""",
    """        pet = self.app.win
        work = pet.work_area()
        s = self.app.scale
        step = SPEED * s * dt
        x = self.win.x
        x0 = x""")

rep("pose", """        self._update_pose(dt)""",
    """        self._update_pose(dt, abs(self.win.x - x0))""")

rep("sig", """    def _update_pose(self, dt: float) -> None:
        p = self.pose
        moving = abs(self.win.x - self.target_x) > 2.0 and self.state in ("incoming", "leaving")
        p.state = "walk" if moving else "idle\"""",
    """    def _update_pose(self, dt: float, moved: float = 0.0) -> None:
        p = self.pose
        # 只要这一帧真的挪了位置就算走路（跟着他调整站位时也要抬脚）
        moving = moved > 0.15
        p.state = "walk" if moving else "idle\"""")

rep("phase", """        if moving:
            self.energy = 0.0
            p.walk_phase += dt * 10.5""",
    """        if moving:
            self.energy = 0.0
            p.walk_phase += dt * 10.5
            p.spin = 0.0""")

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("OK " + ",".join(ap))
