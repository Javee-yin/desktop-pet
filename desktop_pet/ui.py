"""右键菜单 + 状态面板。"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

BG = "#FFF9F0"
CARD = "#FFFFFF"
BORDER = "#EADCC8"
TEXT = "#4A3B30"
SUB = "#9A8574"
ACCENT = "#F2A45C"
BAR_BG = "#F1E7D8"
FONT = "Microsoft YaHei UI"

SCALES = [("迷你 (50%)", 0.5), ("很小 (65%)", 0.65), ("小 (80%)", 0.8),
          ("标准 (100%)", 1.0), ("大 (125%)", 1.25), ("特大 (150%)", 1.5)]

FOODS = [("小鱼干", "fish"), ("冰淇淋", "icecream"), ("热咖啡", "coffee")]


class Bar(tk.Canvas):
    """圆角进度条。"""

    def __init__(self, master, color: str, width: int = 196, height: int = 12):
        super().__init__(master, width=width, height=height, bg=CARD,
                         highlightthickness=0, bd=0)
        self.w, self.h, self.color = width, height, color
        self._draw(0.0)

    def _round(self, x1, y1, x2, y2, r, fill):
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        self.create_polygon(*pts, fill=fill, outline="", smooth=True)

    def _draw(self, ratio: float) -> None:
        self.delete("all")
        r = self.h / 2
        self._round(0, 0, self.w, self.h, r, BAR_BG)
        w = max(self.h, self.w * max(0.0, min(1.0, ratio)))
        self._round(0, 0, w, self.h, r, self.color)


class StatusPanel:
    def __init__(self, app):
        self.app = app
        self.stats = app.stats
        self.win = tk.Toplevel(app.root)
        self.win.title("桌面宠物 · 状态")
        self.win.configure(bg=BG)
        self.win.resizable(False, False)
        self.win.attributes("-topmost", bool(app.cfg.get("always_on_top", True)))
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        self._build()
        self._refresh()

        # 宽高都按内容实测：字体被系统 DPI 放大时靠固定宽度会被裁掉
        self.win.update_idletasks()
        self.fit()
        self.place_near_pet()

    def fit(self) -> None:
        self.win.update_idletasks()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        w = max(330, self.win.winfo_reqwidth())
        h = max(300, self.win.winfo_reqheight())
        self.win.minsize(w, min(h, sh - 80))
        self.win.geometry(f"{w}x{min(h, sh - 80)}")
        self.w, self.h = w, min(h, sh - 80)

    def place_near_pet(self) -> None:
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        w, h = getattr(self, "w", 330), getattr(self, "h", 560)
        px, py = self.app.win.x, self.app.win.y
        x = max(10, min(sw - w - 10, int(px - w - 20)))
        y = max(10, min(sh - h - 60, int(py + 120 - h / 2)))
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    # ------------------------------------------------------------ 构建
    def _build(self) -> None:
        root = tk.Frame(self.win, bg=BG, padx=16, pady=14)
        root.pack(fill="both", expand=True)

        head = tk.Frame(root, bg=BG)
        head.pack(fill="x")
        self.name_lbl = tk.Label(head, text="", bg=BG, fg=TEXT,
                                 font=(FONT, 15, "bold"))
        self.name_lbl.pack(side="left")
        tk.Label(head, text="Lv.", bg=BG, fg=SUB,
                 font=(FONT, 10)).pack(side="left", padx=(10, 0), pady=(6, 0))
        self.lv_lbl = tk.Label(head, text="", bg=BG, fg=ACCENT,
                               font=(FONT, 12, "bold"))
        self.lv_lbl.pack(side="left")

        self.sub_lbl = tk.Label(root, text="", bg=BG, fg=SUB,
                                font=(FONT, 10), anchor="w")
        self.sub_lbl.pack(fill="x", pady=(2, 10))

        card = tk.Frame(root, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x")

        self.bars = {}
        for key, label, color in (
            ("satiety", "饱食度", "#F5A65B"),
            ("mood", "心情", "#F27D93"),
            ("energy", "精力", "#6FBFD8"),
        ):
            row = tk.Frame(card, bg=CARD, padx=12, pady=6)
            row.pack(fill="x")
            tk.Label(row, text=label, bg=CARD, fg=TEXT,
                     font=(FONT, 10)).pack(side="left")
            self.bars[key] = tk.Label(row, text="", bg=CARD, fg=SUB, font=(FONT, 10))
            self.bars[key].pack(side="right")
            bar = Bar(card, color)
            bar.pack(fill="x", padx=12, pady=(0, 6))
            self.bars[key + "_bar"] = bar

        love_row = tk.Frame(card, bg=CARD, padx=12, pady=2)
        love_row.pack(fill="x", pady=(2, 0))
        tk.Label(love_row, text="心动值", bg=CARD, fg=TEXT,
                 font=(FONT, 10)).pack(side="left")
        self.love_lbl = tk.Label(love_row, text="", bg=CARD, fg=SUB, font=(FONT, 10))
        self.love_lbl.pack(side="right")
        self.love_bar = Bar(card, "#E86A8A")
        self.love_bar.pack(fill="x", padx=12, pady=(0, 8))

        exp_row = tk.Frame(card, bg=CARD, padx=12, pady=2)
        exp_row.pack(fill="x", pady=(4, 0))
        tk.Label(exp_row, text="成长值", bg=CARD, fg=TEXT, font=(FONT, 10)).pack(side="left")
        self.exp_lbl = tk.Label(exp_row, text="", bg=CARD, fg=SUB, font=(FONT, 10))
        self.exp_lbl.pack(side="right")
        self.exp_bar = Bar(card, ACCENT)
        self.exp_bar.pack(fill="x", padx=12, pady=(0, 10))

        # 两排按钮：等宽铺满整行，右边不留一大块空白
        ops = tk.Frame(root, bg=BG)
        ops.pack(fill="x", pady=(12, 8))
        for c in range(3):
            ops.columnconfigure(c, weight=1, uniform="btn")

        def _btn(row, col, text, cmd, accent=False, first=False, last=False):
            pad = (0, 4) if first else ((4, 0) if last else (4, 4))
            b = tk.Button(ops, text=text, command=cmd,
                          bg=ACCENT if accent else "#FFFFFF",
                          fg="#FFFFFF" if accent else TEXT,
                          activebackground="#E5944C" if accent else "#F6ECDD",
                          activeforeground="#FFFFFF" if accent else TEXT,
                          relief="flat", bd=0, pady=6, cursor="hand2",
                          highlightbackground=BORDER,
                          highlightthickness=0 if accent else 1,
                          font=(FONT, 10))
            b.grid(row=row, column=col, sticky="ew", padx=pad, pady=(0, 4))
            return b

        self.feed_btn = tk.Menubutton(
            ops, text="喂食 ▾", bg=ACCENT, fg="#FFFFFF", activebackground="#E5944C",
            activeforeground="#FFFFFF", relief="flat", bd=0, pady=6,
            cursor="hand2", font=(FONT, 10), indicatoron=False)
        feed_menu = tk.Menu(self.feed_btn, tearoff=0, font=(FONT, 10))
        for label, kind in FOODS:
            feed_menu.add_command(label=label, command=lambda k=kind: self.app.action_feed(k))
        self.feed_btn.config(menu=feed_menu)
        self.feed_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))

        _btn(0, 1, "陪玩", self.app.action_play, accent=True)
        _btn(0, 2, "跳舞", self.app.action_dance, accent=True, last=True)
        _btn(1, 0, "洗澡", self.app.action_wash, first=True)
        self.sleep_btn = _btn(1, 1, "睡觉", self.app.action_toggle_sleep)
        _btn(1, 2, "改名", self.app.action_rename, last=True)
        _btn(2, 0, "叫她来", self.app.action_call_her, first=True)
        self.stroll_btn = _btn(2, 1, "一起散步", self.app.action_stroll)
        self.confess_btn = _btn(2, 2, "恋爱小记", self.app.action_love_log, last=True)

        # 设置
        opts = tk.LabelFrame(root, text=" 设置 ", bg=BG, fg=SUB, bd=1, relief="groove",
                             font=(FONT, 10))
        opts.pack(fill="x", pady=(6, 8))

        self.var_move = tk.BooleanVar(value=bool(self.app.cfg.get("auto_move", True)))
        self.var_top = tk.BooleanVar(value=bool(self.app.cfg.get("always_on_top", True)))
        self.var_start = tk.BooleanVar(value=bool(self.app.cfg.get("autostart", False)))
        self.var_follow = tk.BooleanVar(value=bool(self.app.cfg.get("follow", False)))
        for text, var, cmd in (
            ("跟着鼠标跑", self.var_follow, self.app.set_follow),
            ("允许自己在桌面溜达", self.var_move, self.app.set_auto_move),
            ("窗口始终置顶", self.var_top, self.app.set_topmost),
            ("开机自动启动", self.var_start, self.app.set_autostart),
        ):
            tk.Checkbutton(opts, text=text, variable=var, command=cmd, bg=BG, fg=TEXT,
                           activebackground=BG, selectcolor="#FFFFFF", bd=0,
                           anchor="w", font=(FONT, 10)).pack(fill="x", padx=8)

        size_row = tk.Frame(opts, bg=BG)
        size_row.pack(fill="x", padx=8, pady=(4, 8))
        tk.Label(size_row, text="体型", bg=BG, fg=TEXT, font=(FONT, 10)).pack(side="left")
        self.size_var = tk.StringVar(value=self._size_label())
        combo = ttk.Combobox(size_row, textvariable=self.size_var, state="readonly",
                             values=[s[0] for s in SCALES], width=12, font=(FONT, 10))
        combo.pack(side="left", padx=8)
        combo.bind("<<ComboboxSelected>>", self._on_size)

        tk.Button(root, text="退出宠物", command=self.app.quit, bg="#FFFFFF", fg="#C0563E",
                  relief="flat", bd=0, highlightbackground=BORDER, highlightthickness=1,
                  pady=6, cursor="hand2",
                  font=(FONT, 10)).pack(fill="x", side="bottom", pady=(4, 0))

    # ------------------------------------------------------------ 刷新
    def _size_label(self) -> str:
        cur = float(self.app.cfg.get("scale", 1.0))
        for label, value in SCALES:
            if abs(value - cur) < 1e-6:
                return label
        return "标准 (100%)"

    def _on_size(self, _event=None) -> None:
        label = self.size_var.get()
        for text, value in SCALES:
            if text == label:
                self.app.set_scale(value)
                break

    def refresh(self) -> None:
        st = self.stats
        self.name_lbl.config(text=st.name)
        self.lv_lbl.config(text=str(st.level))
        self.sub_lbl.config(
            text=f"陪伴第 {st.days_together()} 天 · {st.mood_word()} · 亲密度 {int(st.intimacy)}"
        )
        for key in ("satiety", "mood", "energy"):
            value = getattr(st, key)
            self.bars[key].config(text=f"{int(value)} / 100")
            self.bars[key + "_bar"]._draw(value / 100.0)
        self.love_lbl.config(text=f"{int(st.love)} · {st.love_stage()}")
        self.love_bar._draw(st.love / 100.0)
        self.stroll_btn.config(
            state="normal" if self.app.partner.standing else "disabled")

        need = st.exp_need()
        self.exp_lbl.config(text=f"{st.exp} / {need}")
        self.exp_bar._draw(st.exp / need if need else 0.0)

        sleeping = self.app.brain.state == "sleep"
        self.sleep_btn.config(text="叫醒" if sleeping else "睡觉")

    def _refresh(self) -> None:
        if not self.win.winfo_exists():
            return
        self.refresh()
        self.win.after(600, self._refresh)

    def close(self) -> None:
        self.app.panel = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass


def build_menu(app) -> tk.Menu:
    menu = tk.Menu(app.root, tearoff=0, font=(FONT, 10))

    food = tk.Menu(menu, tearoff=0, font=(FONT, 10))
    food.add_command(label="小鱼干  +饱食", command=lambda: app.action_feed("fish"))
    food.add_command(label="冰淇淋  心情大好", command=lambda: app.action_feed("icecream"))
    food.add_command(label="热咖啡  提神醒脑", command=lambda: app.action_feed("coffee"))
    menu.add_cascade(label="喂点吃的", menu=food)

    menu.add_command(label="陪它玩", command=app.action_play)
    menu.add_command(label="跳个舞", command=app.action_dance)
    menu.add_command(label="跳个绳", command=app.action_rope)
    menu.add_command(label="洗个澡", command=app.action_wash)
    menu.add_command(label="摸摸头", command=app.action_pat)
    menu.add_command(label="捏一下它", command=app.action_squeeze)
    menu.add_separator()
    menu.add_command(label="叫它女朋友来串门", command=app.action_call_her)
    menu.add_command(label="让它俩一起散步", command=app.action_stroll,
                     state="normal" if app.partner.standing else "disabled")
    sleeping = app.brain.state == "sleep"
    menu.add_command(label="叫醒它" if sleeping else "让它睡觉", command=app.action_toggle_sleep)
    menu.add_separator()
    menu.add_checkbutton(label="跟着鼠标跑", variable=app.var_follow, command=app.set_follow)
    menu.add_checkbutton(label="自动溜达", variable=app.var_move, command=app.set_auto_move)
    menu.add_checkbutton(label="始终置顶", variable=app.var_top, command=app.set_topmost)
    menu.add_checkbutton(label="开机自启", variable=app.var_start, command=app.set_autostart)
    menu.add_separator()
    menu.add_command(label="状态面板…", command=app.open_panel)
    menu.add_command(label="改个名字…", command=app.action_rename)
    menu.add_command(label="关于", command=app.show_about)
    menu.add_command(label="退出", command=app.quit)
    return menu
