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


# ---------------------------------------------------------------- behavior
patch(r"desktop_pet\behavior.py", [
    ("fields", """        self._face_her = 0.0
        self._last_gf = 0.0""",
     """        self._face_her = 0.0
        self._win_rect = (0.0, 0.0, 0.0, 0.0)
        self._couple_cool = 8.0
        self._last_gf = 0.0"""),

    ("win", """    def update(self, dt: float, ctx: Ctx) -> float:
        self.t += dt""",
     """    def update(self, dt: float, ctx: Ctx) -> float:
        self.t += dt
        self._win_rect = ctx.window"""),

    # 她还在往这边走的时候，就得朝着她来的方向看
    ("arrive_face", """        # side=+1 表示她站在他左边
        self.pose.facing = -1 if side > 0 else 1
        self.partner_here = True
        self._face_her = -0.50 if side > 0 else 0.50""",
     """        # side=+1 表示她从右边过来（最后会站在他左边）
        self.pose.facing = 1 if side > 0 else -1
        self.partner_here = True
        self._face_her = 0.50 if side > 0 else -0.50"""),

    ("face_track", """    def tick_love(self, dt: float, partner) -> None:
        \"\"\"她站在旁边时，他自己找机会表现。\"\"\"
        if not partner.here:""",
     """    def tick_love(self, dt: float, partner) -> None:
        \"\"\"她站在旁边时，他自己找机会表现。\"\"\"
        # 一直朝她看：走到哪边就朝哪边转，别背对着人家
        if partner.here and getattr(partner, "win", None) is not None:
            px, _py, pw, _ph = self._win_rect
            her_cx = partner.win.x + partner.win.width / 2.0
            self._face_her = 0.50 if her_cx > px + pw / 2.0 else -0.50

        if not partner.here:"""),

    ("couple", """        self._romance_cool = self.t + random.uniform(11.0, 19.0)
        if random.random() < 0.22:""",
     """        if self.t >= self._couple_cool:
            self._couple_cool = self.t + random.uniform(17.0, 27.0)
            self._couple_play(partner)
            return

        self._romance_cool = self.t + random.uniform(11.0, 19.0)
        if random.random() < 0.22:"""),

    ("play", """    def _confess_to(self, partner) -> None:""",
     """    def _couple_play(self, partner) -> None:
        \"\"\"两个人干点别的：一起跳舞 / 说悄悄话 / 贴贴。\"\"\"
        kind = random.choice(("dance", "chat", "snug"))
        if kind == "dance":
            self.dance()
            partner.dance(3.2)
            self.say("gf_dance", 2.8)
            self._burst("star", 4, 110, 92, 24)
        elif kind == "chat":
            self.say("gf_woo", 2.8)
            partner.say("gf_yes" if self.stats.confessed else "gf_hi", 2.6)
            partner.blush_for(2.4)
            self._burst("heart", 3, 110, 92, 24)
        else:
            self._enter("date", 2.8)
            partner.hop(1.4)
            self.say("gf_love", 2.8)
            partner.say("gf_pat", 2.4)
            partner.blush_for(2.8)
            self._burst("heart", 5, 110, 92, 26)

    def _confess_to(self, partner) -> None:"""),
])

# ---------------------------------------------------------------- partner
patch(r"desktop_pet\partner.py", [
    ("fields", """        self.blush = 0.0
        self.blush_until = 0.0""",
     """        self.blush = 0.0
        self.blush_until = 0.0
        self.dance_until = 0.0
        self.hop_until = 0.0"""),

    ("api", """    # ------------------------------------------------------------ 剧情节点
    def blush_for(self, seconds: float = 3.0) -> None:""",
     """    # ------------------------------------------------------------ 互动
    def dance(self, seconds: float = 3.0) -> None:
        if not self.here:
            return
        self.dance_until = self.time + seconds
        self.say("gf_love", 2.4)

    def hop(self, seconds: float = 1.2) -> None:
        if not self.here:
            return
        self.hop_until = self.time + seconds

    # ------------------------------------------------------------ 剧情节点
    def blush_for(self, seconds: float = 3.0) -> None:"""),

    ("dance_pose", """        # 眨眼
        if self.blink_anim >= 0.0:""",
     """        # 跳舞 / 蹦一下
        if self.time < self.dance_until:
            p.state = "dance"
            p.spin = math.sin(self.time * 9.0) * 0.55
            p.offset_y = -5.0 * abs(math.sin(self.time * 7.0))
            p.flipper = 0.55 + 0.20 * math.sin(self.time * 9.0)
        elif self.time < self.hop_until:
            p.offset_y = -7.0 * abs(math.sin((self.hop_until - self.time) * 9.0))

        # 眨眼
        if self.blink_anim >= 0.0:"""),
])

# ---------------------------------------------------------------- 台词
patch(r"desktop_pet\speech.py", [
    ("gf_dance", """    "rope": [""",
     """    "gf_dance": [
        "来，我转个圈给你看",
        "一起跳一个？",
        "看我的，别眨眼",
    ],
    "rope": ["""),
])

print("OK " + ",".join(ap))
