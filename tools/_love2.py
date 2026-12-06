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


patch("behavior.py", [
    ("pose_blush",
     "    rope: float | None = None   # 跳绳：绳子转到第几圈（弧度）；None = 没绳",
     "    rope: float | None = None   # 跳绳：绳子转到第几圈（弧度）；None = 没绳\n"
     "    blush: float = 0.0     # 脸红程度 0~1"),

    ("init",
     """        self._last_sit_warn = -999.0""",
     """        self._last_sit_warn = -999.0
        self._last_jealous = 0.0"""),

    ("love_helper",
     """    def _touch_user(self) -> None:""",
     """    def _love(self, amount: float) -> None:
        self.stats.love = min(100.0, max(0.0, self.stats.love + amount))

    def _touch_user(self) -> None:"""),

    # 日常互动攒恋爱值
    ("pat_love",
     """        self.stats.mood = min(100.0, self.stats.mood + 5)
        self.stats.intimacy += 1.0""",
     """        self.stats.mood = min(100.0, self.stats.mood + 5)
        self._love(1.2)
        self.stats.intimacy += 1.0"""),

    ("poke_love",
     """        self.stats.mood = min(100.0, self.stats.mood + 1)
        self._enter("jump", JUMP_TIME)""",
     """        self.stats.mood = min(100.0, self.stats.mood + 1)
        self._love(0.3)
        self._enter("jump", JUMP_TIME)"""),

    ("dbl_love",
     """        self.stats.mood = min(100.0, self.stats.mood + 3)
        self._gain_exp(3)""",
     """        self.stats.mood = min(100.0, self.stats.mood + 3)
        self._love(1.5)
        self._gain_exp(3)"""),

    ("feed_love",
     """        if kind == "fish":
            self.stats.satiety = min(100.0, self.stats.satiety + 32)""",
     """        self._love(1.0)
        if kind == "fish":
            self.stats.satiety = min(100.0, self.stats.satiety + 32)"""),

    ("play_love",
     """        self.stats.mood = min(100.0, self.stats.mood + 20)
        self.stats.energy = max(0.0, self.stats.energy - 10)""",
     """        self.stats.mood = min(100.0, self.stats.mood + 20)
        self._love(2.0)
        self.stats.energy = max(0.0, self.stats.energy - 10)"""),

    ("dance_love",
     """        self.stats.mood = min(100.0, self.stats.mood + 10)
        self.stats.energy = max(0.0, self.stats.energy - 6)""",
     """        self.stats.mood = min(100.0, self.stats.mood + 10)
        self._love(1.0)
        self.stats.energy = max(0.0, self.stats.energy - 6)"""),

    ("wash_love",
     """        self.stats.mood = min(100.0, self.stats.mood + 8)
        self.stats.energy = min(100.0, self.stats.energy + 5)""",
     """        self.stats.mood = min(100.0, self.stats.mood + 8)
        self._love(0.8)
        self.stats.energy = min(100.0, self.stats.energy + 5)"""),

    ("rope_love",
     """        self.stats.mood = min(100.0, self.stats.mood + 12)
        self.stats.energy = max(0.0, self.stats.energy - 9)""",
     """        self.stats.mood = min(100.0, self.stats.mood + 12)
        self._love(1.0)
        self.stats.energy = max(0.0, self.stats.energy - 9)"""),

    # 送花 / 约会 / 表白
    ("love_api",
     """    def jump_rope(self, length: float = 3.4) -> bool:""",
     """    def give_flower(self) -> bool:
        \"\"\"送一朵花：脸红、冒爱心。\"\"\"
        self._touch_user()
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return False
        if self.state == "sleep":
            self._wake_silent()
        self._love(9.0)
        self.stats.mood = min(100.0, self.stats.mood + 8)
        self._gain_exp(4)
        self._enter("shy", 2.2)
        self.say("flower", 2.8)
        self._burst("heart", 5, 110, 90, 26)
        return True

    def date(self) -> bool:
        \"\"\"出去约会：飘一会儿，撒星星和爱心。\"\"\"
        self._touch_user()
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return False
        if self.state == "sleep":
            self._wake_silent()
        if self.stats.energy < 15:
            self.say("tired", 2.4)
            return False
        self._love(14.0)
        self.stats.mood = min(100.0, self.stats.mood + 15)
        self.stats.energy = max(0.0, self.stats.energy - 12)
        self.stats.satiety = max(0.0, self.stats.satiety - 6)
        self._gain_exp(9)
        self._enter("date", 4.6)
        self.say("date", 3.2)
        self._burst("heart", 7, 110, 92, 30)
        return True

    def confess(self) -> bool:
        \"\"\"表白：恋爱值够 70 才答应，不够就闹别扭。\"\"\"
        self._touch_user()
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return False
        if self.state == "sleep":
            self._wake_silent()
        if self.stats.confessed:
            self._enter("shy", 1.8)
            self.say("confess_again", 2.8)
            return False
        if self.stats.love < 70:
            self.stats.mood = max(0.0, self.stats.mood - 2)
            self._enter("sulk", 2.4)
            self.say("confess_wait", 3.0)
            return False
        self.stats.confessed = True
        self.stats.loved_at = time.time()
        self.stats.love = max(self.stats.love, 88.0)
        self.stats.mood = 100.0
        self._gain_exp(20)
        self._enter("shy", 3.2)
        self.say("confess_ok", 3.6)
        self._burst("heart", 12, 110, 92, 42)
        return True

    def jump_rope(self, length: float = 3.4) -> bool:"""),

    # 状态分发
    ("dispatch",
     """        elif self.state == "rope":
            self._do_rope()""",
     """        elif self.state == "rope":
            self._do_rope()
        elif self.state == "shy":
            self._do_shy()
        elif self.state == "date":
            self._do_date(dt)
        elif self.state == "sulk":
            self._do_sulk()"""),

    ("auto_exit",
     '"angry", "dizzy", "stretch", "burp", "yawn", "rope") \\',
     '"angry", "dizzy", "stretch", "burp", "yawn", "rope",\n'
     '                          "shy", "date", "sulk") \\'),

    ("exit_restore",
     """            if self.state == "eat" and random.random() < 0.4:""",
     """            if self.state == "sulk":
                self.pose.facing = 1
            if self.state == "eat" and random.random() < 0.4:"""),

    ("do_love_states",
     """    def _do_rope(self) -> None:""",
     """    def _do_shy(self) -> None:
        self.pose.blush = 1.0
        self.pose.flipper = 0.72 + 0.12 * math.sin(self.state_time * 12.0)
        self.pose.mouth_open = 0.22
        self.pose.blink = 0.55 + 0.45 * math.sin(self.state_time * 4.0)
        self.pose.offset_y = -2.0 * abs(math.sin(self.state_time * 6.0))

    def _do_date(self, dt: float) -> None:
        self.pose.blush = 0.85
        self.pose.offset_y = -13.0 * math.sin(self.state_time * 1.7)
        self.pose.flipper = 0.3 + 0.1 * math.sin(self.state_time * 3.0)
        self.pose.mouth_open = 0.18
        self._spawn_acc += dt
        if self._spawn_acc > 0.26:
            self._spawn_acc = 0.0
            self._burst("heart" if random.random() < 0.5 else "star", 1, 110, 96, 22)

    def _do_sulk(self) -> None:
        # 背过身去生闷气
        self.pose.facing = -1
        self.pose.jitter = math.sin(self.state_time * 9.0) * 0.9
        self.pose.offset_y = -1.0 * abs(math.sin(self.state_time * 5.0))
        self.pose.mouth_open = 0.0

    def _do_rope(self) -> None:"""),

    ("anim_flip",
     '"stretch", "yawn", "squeeze", "rope"):',
     '"stretch", "yawn", "squeeze", "rope", "shy", "date"):'),

    ("anim_mouth",
     '"stretch", "burp", "yawn", "squeeze", "rope"):',
     '"stretch", "burp", "yawn", "squeeze", "rope", "shy", "date"):'),

    ("anim_jitter",
     '        if self.state not in ("shiver", "angry", "squeeze", "burp"):',
     '        if self.state not in ("shiver", "angry", "squeeze", "burp", "sulk"):'),

    ("anim_blush",
     """        # 绳子只在跳绳时存在（用 None 判断，0 弧度也是一帧合法相位）""",
     """        # 脸红慢慢退
        if self.state not in ("shy", "date"):
            p.blush = max(0.0, p.blush - dt * 1.5)

        # 绳子只在跳绳时存在（用 None 判断，0 弧度也是一帧合法相位）"""),

    # 吃醋 + 恋人日常
    ("jealous",
     """        # 45 分钟没人理：提醒站起来动一动""",
     """        # 已经是恋人了还一直不理它：背过身生闷气
        if (self.stats.confessed and self.state in ("idle", "walk")
                and self.t - self._last_user > 25 * 60
                and self.t - self._last_jealous > 40 * 60):
            self._last_jealous = self.t
            self._love(-3.0)
            self._enter("sulk", 3.2)
            self.say("jealous", 3.4)

        # 45 分钟没人理：提醒站起来动一动"""),

    ("love_idle",
     """                if self.t - self._last_pat > 30:
                    self.say("alone", 2.4)""",
     """                if self.stats.confessed and random.random() < 0.45:
                    self.say("love_idle", 2.6)
                elif self.t - self._last_pat > 30:
                    self.say("alone", 2.4)"""),
])

patch("speech.py", [
    ("love_lines",
     '''    "rope": [''',
     '''    "flower": [
        "送我的吗？谢谢…",
        "这个花好香",
        "（小声）我收下了",
        "下次别破费啦，不过…很好看",
    ],
    "date": [
        "今天去哪玩？",
        "和你在一起就很开心",
        "看，天上有星星",
        "走慢点，我跟得上",
    ],
    "confess_ok": [
        "我…我也喜欢你！",
        "真的吗？那我们在一起吧",
        "（脸红）你别一直看我啦",
    ],
    "confess_wait": [
        "太快了…我还没准备好",
        "我们…再多相处一阵子吧",
        "你确定吗？先陪陪我嘛",
    ],
    "confess_again": [
        "我们不是已经在一起了吗",
        "嘿嘿，还要再表白一次？",
    ],
    "shy": [
        "（捂脸）",
        "别、别盯着我看",
        "心跳好快…",
    ],
    "jealous": [
        "你去哪了…我等好久",
        "哼，都不理我",
        "是不是有别的宠物了",
    ],
    "love_idle": [
        "在想你呀",
        "你忙吧，我就在旁边",
        "要不要摸摸我？就一下",
        "今天也喜欢你",
    ],
    "rope": ['''),
])

print("APPLIED:\n" + "\n".join(ap))
