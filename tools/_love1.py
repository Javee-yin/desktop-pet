import ast
import io

ROOT = r"D:\doubao\desktop-pet\desktop_pet"
ap = []


def patch(fname, pairs):
    p = ROOT + "\\" + fname
    s = io.open(p, encoding="utf-8").read()
    for tag, old, new in pairs:
        assert old in s, "%s MISS %s" % (fname, tag)
        s = s.replace(old, new, 1)
        ap.append(fname + ":" + tag)
    ast.parse(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


# ============================================================ stats.py
patch("stats.py", [
    ("fields",
     """    intimacy: float = 0.0
    born: float = field(default_factory=time.time)""",
     """    intimacy: float = 0.0
    love: float = 0.0           # 恋爱值 0~100，掉了会吃醋
    confessed: bool = False     # 会不会已经表白成功
    loved_at: float = 0.0       # 成为恋人的时间戳（0 = 还没）
    born: float = field(default_factory=time.time)"""),

    ("decay",
     """        self.intimacy = min(9999.0, self.intimacy + dt / 3600 * 0.5)""",
     """        self.intimacy = min(9999.0, self.intimacy + dt / 3600 * 0.5)
        # 恋爱值掉得很慢（约两天掉一成），但一直不理它确实会凉
        self.love = _clamp(self.love - (100.0 / 120.0) * dt / 3600)"""),

    ("stage",
     """    def mood_word(self) -> str:""",
     """    def love_stage(self) -> str:
        if self.confessed:
            return "热恋" if self.love >= 90 else "恋人"
        if self.love < 15:
            return "刚认识"
        if self.love < 35:
            return "朋友"
        if self.love < 55:
            return "有点心动"
        if self.love < 75:
            return "暧昧"
        return "心跳加速"

    def love_days(self) -> int:
        if not self.loved_at:
            return 0
        return int((time.time() - self.loved_at) // 86400) + 1

    def mood_word(self) -> str:"""),
])

print("APPLIED:\n" + "\n".join(ap))
