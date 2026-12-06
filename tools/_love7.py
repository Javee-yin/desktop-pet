import ast
import io

ap = []


def patch(p, pairs):
    s = io.open(p, encoding="utf-8").read()
    for tag, old, new in pairs:
        assert old in s, "MISS " + tag
        s = s.replace(old, new, 1)
        ap.append(tag)
    ast.parse(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


patch(r"D:\doubao\desktop-pet\desktop_pet\renderer.py", [
    ("blush_geo",
     """            self._oval(110.0 + sx * 42.0, 132.0 + dy,
                       11.0 + 5.0 * b, 6.0 + 3.0 * b, "#F58FA0", None, 0, 1)""",
     """            self._oval(110.0 + sx * 40.0, 116.0 + dy,
                       8.5 + 4.0 * b, 5.0 + 2.5 * b, "#EE7F92", None, 0, 1)"""),
])

patch(r"D:\doubao\desktop-pet\desktop_pet\behavior.py", [
    ("shy_blink",
     """        self.pose.blink = 0.55 + 0.45 * math.sin(self.state_time * 4.0)""",
     """        self.pose.blink = 0.12 + 0.16 * (0.5 + 0.5 * math.sin(self.state_time * 3.4))"""),

    ("sulk_spin",
     """        # 背过身去生闷气
        self.pose.facing = -1
        self.pose.jitter = math.sin(self.state_time * 9.0) * 0.9""",
     """        # 真的转过去：yaw 转到背后，别只镜像
        self.pose.facing = 1
        self.pose.spin = min(math.pi, self.state_time * 5.0)
        self.pose.jitter = math.sin(self.state_time * 9.0) * 0.9"""),
])

print("APPLIED " + ",".join(ap))
