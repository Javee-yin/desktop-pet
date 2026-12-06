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


# ============================================================ renderer.py
patch("renderer.py", [
    ("call",
     """        if getattr(pose, "rope", None) is not None:
            self._draw_rope(pose, dy)""",
     """        if float(getattr(pose, "blush", 0.0)) > 0.02:
            self._draw_blush(pose, dy)
        if getattr(pose, "rope", None) is not None:
            self._draw_rope(pose, dy)"""),

    ("method",
     """    # ------------------------------------------------------------ 跳绳的绳""",
     """    # ------------------------------------------------------------ 脸红
    def _draw_blush(self, pose, dy: float) -> None:
        \"\"\"两团腮红，贴在脸颊上；body 是深色，粉一点就够明显。\"\"\"
        b = min(1.0, max(0.0, float(getattr(pose, "blush", 0.0))))
        for sx in (-1.0, 1.0):
            self._oval(110.0 + sx * 42.0, 132.0 + dy,
                       11.0 + 5.0 * b, 6.0 + 3.0 * b, "#F58FA0", None, 0, 1)

    # ------------------------------------------------------------ 跳绳的绳"""),
])

# ============================================================ ui.py
patch("ui.py", [
    ("panel_love_bar",
     """        exp_row = tk.Frame(card, bg=CARD, padx=12, pady=2)""",
     """        love_row = tk.Frame(card, bg=CARD, padx=12, pady=2)
        love_row.pack(fill="x", pady=(2, 0))
        tk.Label(love_row, text="恋爱值", bg=CARD, fg=TEXT,
                 font=(FONT, 10)).pack(side="left")
        self.love_lbl = tk.Label(love_row, text="", bg=CARD, fg=SUB, font=(FONT, 10))
        self.love_lbl.pack(side="right")
        self.love_bar = Bar(card, "#E86A8A")
        self.love_bar.pack(fill="x", padx=12, pady=(0, 8))

        exp_row = tk.Frame(card, bg=CARD, padx=12, pady=2)"""),

    ("panel_ops3",
     """        _btn(1, 0, "洗澡", self.app.action_wash, first=True)
        self.sleep_btn = _btn(1, 1, "睡觉", self.app.action_toggle_sleep)
        _btn(1, 2, "改名", self.app.action_rename, last=True)""",
     """        _btn(1, 0, "洗澡", self.app.action_wash, first=True)
        self.sleep_btn = _btn(1, 1, "睡觉", self.app.action_toggle_sleep)
        _btn(1, 2, "改名", self.app.action_rename, last=True)
        _btn(2, 0, "送花", self.app.action_flower, first=True)
        _btn(2, 1, "约会", self.app.action_date)
        self.confess_btn = _btn(2, 2, "表白", self.app.action_confess, last=True)"""),

    ("panel_refresh",
     """        need = st.exp_need()""",
     """        self.love_lbl.config(text=f"{int(st.love)} · {st.love_stage()}")
        self.love_bar._draw(st.love / 100.0)
        if st.confessed:
            self.confess_btn.config(text="已在一起", state="disabled")
        else:
            self.confess_btn.config(text="表白", state="normal")

        need = st.exp_need()"""),

    ("menu_love",
     """    menu.add_command(label="捏一下它", command=app.action_squeeze)""",
     """    menu.add_command(label="捏一下它", command=app.action_squeeze)
    menu.add_separator()
    menu.add_command(label="送它一朵花", command=app.action_flower)
    menu.add_command(label="出去约会", command=app.action_date)
    menu.add_command(label="向它表白" if not app.stats.confessed else "已经在一起了",
                     command=app.action_confess,
                     state="normal" if not app.stats.confessed else "disabled")"""),
])

# ============================================================ app.py
patch("app.py", [
    ("version", 'VERSION = "2.7.0"', 'VERSION = "2.8.0"'),

    ("actions",
     """    def action_wash(self) -> None:""",
     """    def action_flower(self) -> None:
        self.brain.give_flower()
        self._touch_panel()

    def action_date(self) -> None:
        self.brain.date()
        self._touch_panel()

    def action_confess(self) -> None:
        self.brain.confess()
        self._touch_panel()

    def action_wash(self) -> None:"""),

    ("about",
     '''            "45 分钟没人理它会喊你起来动动，每到整点报一次时。\\n\\n"''',
     '''            "45 分钟没人理它会喊你起来动动，每到整点报一次时。\\n"
            "送花、约会长恋爱值；恋人到 70 才肯答应表白，成了会撒娇，"
            "晾太久会吃醋背过身。\\n\\n"'''),
])

patch("__init__.py", [
    ("version", '__version__ = "2.7.0"', '__version__ = "2.8.0"'),
])

print("APPLIED:\n" + "\n".join(ap))
