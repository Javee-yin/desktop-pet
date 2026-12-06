"""app / stats / ui 接线：女朋友自己来，用户只旁观。"""
import ast
import io

ROOT = r"D:\doubao\desktop-pet\desktop_pet"
ap = []


def patch(name, pairs):
    p = ROOT + "\\" + name
    s = io.open(p, encoding="utf-8").read()
    for tag, old, new in pairs:
        assert old in s, "%s MISS %s" % (name, tag)
        s = s.replace(old, new, 1)
        ap.append(name + ":" + tag)
    ast.parse(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


# ---------------------------------------------------------------- stats
patch("stats.py", [
    ("stage", '''    def love_stage(self) -> str:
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
        return "心跳加速"''',
     '''    def love_stage(self) -> str:
        """他自己追到哪一步了。"""
        if self.confessed:
            return "热恋中" if self.love >= 90 else "在一起了"
        if self.love < 15:
            return "还没留意她"
        if self.love < 35:
            return "见过几次"
        if self.love < 55:
            return "有点在意"
        if self.love < 75:
            return "在追她"
        return "快憋不住了"'''),
])

# ---------------------------------------------------------------- app
patch("app.py", [
    ("import", "from .behavior import Brain, Ctx",
     "from .behavior import Brain, Ctx\nfrom .partner import Partner"),

    ("create", """        self.renderer = Renderer(self.win.canvas, self.scale)""",
     """        self.renderer = Renderer(self.win.canvas, self.scale)
        self.partner = Partner(self)"""),

    ("frame", """        self.renderer.draw(
            self.brain.pose,
            bubble=self.brain.bubble_text,
            particles=self.brain.particles,
            clock=self._clock,
        )""",
     """        self.renderer.draw(
            self.brain.pose,
            bubble=self.brain.bubble_text,
            particles=self.brain.particles,
            clock=self._clock,
        )
        self.brain.tick_love(dt, self.partner)
        self.partner.update(dt)"""),

    ("rebuild", """        self.renderer = Renderer(self.win.canvas, self.scale)
        self._bind_events()""",
     """        self.renderer = Renderer(self.win.canvas, self.scale)
        self.partner.rescale(self.scale)
        self._bind_events()"""),

    ("actions", """    def action_flower(self) -> None:
        self.brain.give_flower()
        self._touch_panel()

    def action_date(self) -> None:
        self.brain.date()
        self._touch_panel()

    def action_confess(self) -> None:
        self.brain.confess()
        self._touch_panel()
""",
     """    def action_call_her(self) -> None:
        \"\"\"帮它把她叫来（不是替它谈恋爱，只是把人请过来）。\"\"\"
        if self.partner.here:
            self.brain.say("gf_jealous", 2.0)
            return
        if not self.partner.summon():
            self.brain.say("tired", 2.0)
        self._touch_panel()

    def action_stroll(self) -> None:
        \"\"\"她在的时候，让它俩一起溜达一圈。\"\"\"
        if not self.partner.standing:
            self.brain.say("gf_miss", 2.2)
            return
        self.brain.stats.mood = min(100.0, self.brain.stats.mood + 3)
        self.brain._enter("date", 3.0)
        self.brain.say("gf_love", 2.6)
        self.brain._burst("heart", 5, 110, 92, 24)
        self.partner.blush_for(3.0)

    def action_love_log(self) -> None:
        from tkinter import messagebox
        st = self.brain.stats
        if not st.loved_at:
            body = "还没在一起。\\n它自己也说不清，反正她一走就发呆。"
        else:
            body = f"已经在一起 {st.love_days()} 天。\\n它每天到点就往屏幕边上看。"
        messagebox.showinfo("它的恋爱", f"阶段：{st.love_stage()}\\n心动值：{int(st.love)} / 100\\n\\n{body}")
"""),
])

# ---------------------------------------------------------------- ui
patch("ui.py", [
    ("bar_label", '''        tk.Label(love_row, text="恋爱值", bg=CARD, fg=TEXT,''',
     '''        tk.Label(love_row, text="心动值", bg=CARD, fg=TEXT,'''),

    ("ops", '''        _btn(2, 0, "送花", self.app.action_flower, first=True)
        _btn(2, 1, "约会", self.app.action_date)
        self.confess_btn = _btn(2, 2, "表白", self.app.action_confess, last=True)''',
     '''        _btn(2, 0, "叫她来", self.app.action_call_her, first=True)
        self.stroll_btn = _btn(2, 1, "一起散步", self.app.action_stroll)
        self.confess_btn = _btn(2, 2, "恋爱小记", self.app.action_love_log, last=True)'''),

    ("refresh", '''        if st.confessed:
            self.confess_btn.config(text="已在一起", state="disabled")
        else:
            self.confess_btn.config(text="表白", state="normal")''',
     '''        self.stroll_btn.config(
            state="normal" if self.app.partner.standing else "disabled")'''),

    ("menu", '''    menu.add_command(label="送它一朵花", command=app.action_flower)
    menu.add_command(label="出去约会", command=app.action_date)
    menu.add_command(label="向它表白" if not app.stats.confessed else "已经在一起了",
                     command=app.action_confess,
                     state="normal" if not app.stats.confessed else "disabled")''',
     '''    menu.add_command(label="叫它女朋友来串门", command=app.action_call_her)
    menu.add_command(label="让它俩一起散步", command=app.action_stroll,
                     state="normal" if app.partner.standing else "disabled")'''),
])

print("APPLIED " + ",".join(ap))
