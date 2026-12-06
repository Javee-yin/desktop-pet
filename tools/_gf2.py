"""把恋爱从“用户追宠物”改回“宠物自己去谈恋爱”。"""
import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\behavior.py"
s = io.open(p, encoding="utf-8").read()
ap = []


def rep(tag, old, new):
    global s
    assert old in s, "MISS " + tag
    s = s.replace(old, new, 1)
    ap.append(tag)


# ---------------------------------------------------------------- 1) 删掉用户侧的送花/约会/表白
i = s.index("    def give_flower(self) -> bool:")
j = s.index("    def jump_rope(self, length: float = 3.4) -> bool:")
new_block = '''    # ---------------------------------------------------------------- 恋爱
    # 他自己谈：她来串门时他自己示好、自己表白，用户只负责看。
    def girl_arrived(self, side: int) -> None:
        """她来了：停一下，红着脸往她那边看。"""
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return
        if self.state == "sleep":
            self._wake_silent()
        self._love(2.0)
        self.stats.mood = min(100.0, self.stats.mood + 4)
        # side=+1 表示她站在他左边
        self.pose.facing = -1 if side > 0 else 1
        self._enter("shy", 1.8)
        self.say("gf_arrive", 2.4)
        self._burst("heart", 4, 110, 92, 24)
        self._romance_cool = self.t + 6.0

    def girl_settled(self) -> None:
        """她站定了，就在他旁边。"""
        self._romance_cool = self.t + random.uniform(2.5, 4.5)
        if self.state not in ("drag", "fly", "dizzy", "squeeze", "sleep"):
            self.say("gf_near", 2.4)

    def girl_left(self) -> None:
        """她走了。"""
        self._last_gf = self.t
        if self.state == "shy":
            self._enter("idle", 0.0)
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return
        self.say("gf_miss", 3.0)
        if self.stats.confessed:
            self._love(-1.0)

    def partner_touched(self) -> None:
        """用户摸了她一下：他会有点小得意。"""
        self._love(0.6)
        if self.state in ("idle", "walk", "shy") and random.random() < 0.5:
            self.say("gf_jealous", 2.2)

    def tick_love(self, dt: float, partner) -> None:
        """她站在旁边时，他自己找机会表现。"""
        if not partner.here:
            # 好久没来了：望着屏幕边上发呆
            if (self.stats.confessed and self.state == "idle"
                    and self.t - self._last_gf > 20 * 60 and self.t > self._next_gf_say):
                self._next_gf_say = self.t + 8 * 60
                self.say("gf_wait", 3.0)
            return
        if not partner.standing:
            return
        if self.state not in ("idle", "walk", "jump"):
            return
        if self.t < self._romance_cool:
            return

        if self.stats.confessed:
            self._romance_cool = self.t + random.uniform(11.0, 18.0)
            self._love(1.0)
            self.stats.mood = min(100.0, self.stats.mood + 3)
            self._enter("date", 3.0)
            self.say("gf_love", 2.8)
            self._burst("heart", 4, 110, 92, 22)
            return

        if self.stats.love >= 70:
            self._confess_to(partner)
            return

        self._romance_cool = self.t + random.uniform(8.0, 14.0)
        if random.random() < 0.22:
            # 紧张得蹦一下
            self._enter("jump", JUMP_TIME * 0.8)
            self.say("gf_nervous", 2.2)
            self._love(1.0)
        else:
            self._love(random.uniform(2.5, 4.0))
            self.stats.mood = min(100.0, self.stats.mood + 4)
            self._enter("shy", 2.0)
            self.say("gf_woo", 2.6)
            self._burst("heart", 3, 110, 92, 22)
        self.stats.exp = self.stats.exp

    def _confess_to(self, partner) -> None:
        self._romance_cool = self.t + 26.0
        self.stats.confessed = True
        self.stats.loved_at = time.time()
        self.stats.love = max(self.stats.love, 88.0)
        self.stats.mood = 100.0
        self._gain_exp(20)
        self._enter("shy", 3.6)
        self.say("gf_confess", 4.0)
        self._burst("heart", 12, 110, 92, 42)
        partner.blush_for(5.0)
        partner.say("gf_yes", 3.6)

'''
s = s[:i] + new_block + s[j:]
ap.append("love_block")

# ---------------------------------------------------------------- 2) 初始化字段
rep("fields", """        self._last_jealous = -9.0e4""",
    """        self._romance_cool = 0.0
        self._last_gf = 0.0
        self._next_gf_say = 0.0""")

# ---------------------------------------------------------------- 3) 吃醋改成想她
rep("jealous_out", """        # 已经是恋人了还一直不理它：背过身生闷气
        if (self.stats.confessed and self.state in ("idle", "walk")
                and self.t - self._last_user > 25 * 60
                and self.t - self._last_jealous > 40 * 60):
            self._last_jealous = self.t
            self._love(-3.0)
            self._enter("sulk", 3.2)
            self.say("jealous", 3.4)

""", "")

rep("love_idle", """                if self.stats.confessed and random.random() < 0.45:
                    self.say("love_idle", 2.6)""",
    """                if self.stats.confessed and random.random() < 0.35:
                    self.say("gf_love_idle", 2.6)""")

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("APPLIED " + ",".join(ap))
