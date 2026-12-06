"""应用主体：窗口、主循环、输入、菜单动作。

一个 App 实例 = 一只桌宠：
    PetWindow  无边框透明窗口 + 落体物理
    Brain      状态机（不碰 Tk，只吐 dx / Pose）
    Renderer   3D 渲染 + 气泡粒子
    Partner    女朋友（另一个透明窗口，自己来自己走）
"""
from __future__ import annotations

import logging
import math
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog

from . import config, winutil
from .behavior import Brain, Ctx
from .partner import Partner
from .pet_window import PetWindow
from .renderer import Renderer
from .stats import Stats
from .ui import SCALES, StatusPanel, build_menu

log = logging.getLogger("desktop_pet")

TICK_ACTIVE = 25      # ms（走动/跳舞等动作状态）
TICK_CALM = 32        # ms（发呆/吃饭等安静状态，省点 CPU）
TICK_SLEEP = 60
AUTOSAVE_SECONDS = 30.0
VERSION = "2.10.7"
MAX_THROW_SPEED = 2600.0


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.cfg = config.load_config()
        self.stats, self._saved_pos = self._load_state()

        dpi = self._dpi_factor()
        self.scale = max(0.5, min(4.0, float(self.cfg.get("scale", 1.0)) * dpi))

        self.win = PetWindow(root, self.scale)
        self.brain = Brain(self.stats, auto_move=bool(self.cfg.get("auto_move", True)))
        self.brain.follow = bool(self.cfg.get("follow", False))
        self.renderer = Renderer(self.win.canvas, self.scale)
        self.partner = Partner(self)

        work = winutil.primary_work_area()
        if self._saved_pos and self._pos_ok(self._saved_pos, work):
            self.win.move_to(*self._saved_pos)
        else:
            self.win.place_default(work)

        self.var_top = tk.BooleanVar(value=bool(self.cfg.get("always_on_top", True)))
        self.var_move = tk.BooleanVar(value=bool(self.cfg.get("auto_move", True)))
        self.var_start = tk.BooleanVar(value=bool(self.cfg.get("autostart", False)))
        self.var_follow = tk.BooleanVar(value=bool(self.cfg.get("follow", False)))
        self.win.set_topmost(self.cfg.get("always_on_top", True))

        self.menu = build_menu(self)
        self.panel: StatusPanel | None = None

        self._dragging = False
        self._drag_started = False
        self._press_pos = (0.0, 0.0)
        self._press_win = (0.0, 0.0)
        self._drag_track: list[tuple[float, float, float]] = []
        self._last_click = 0.0
        self._press_t0 = 0.0
        self._squeezing = False
        self._consumed = False
        self._wheel_t = 0.0
        self._last_frame = time.perf_counter()
        self._save_acc = 0.0
        self._clock = 0.0

        self._bind_events()
        self.root.after(600, self.brain.greet)
        self.root.after(TICK_ACTIVE, self._tick)

    # ================================================================ 初始化辅助
    def _dpi_factor(self) -> float:
        try:
            factor = self.root.winfo_fpixels("1i") / 96.0
        except tk.TclError:
            factor = 1.0
        return factor if 0.5 <= factor <= 4.0 else 1.0

    def _load_state(self):
        data = config.load_state()
        raw = data.get("stats") if isinstance(data.get("stats"), dict) else data
        stats = Stats.from_dict(raw or {})
        if stats.updated:
            stats.apply_offline(time.time() - stats.updated)
        pos = data.get("pos")
        saved = None
        if isinstance(pos, (list, tuple)) and len(pos) == 2:
            try:
                saved = (float(pos[0]), float(pos[1]))
            except (TypeError, ValueError):
                saved = None
        return stats, saved

    def _pos_ok(self, pos, work) -> bool:
        left, top, right, bottom = work
        x, y = pos
        return (left - self.win.width < x < right) and (top - 40 < y < bottom)

    def save_state(self) -> None:
        try:
            config.save_state({
                "stats": self.stats.to_dict(),
                "pos": [round(self.win.x), round(self.win.y)],
            })
        except OSError:
            log.warning("保存存档失败", exc_info=True)

    # ================================================================ 事件绑定
    def _bind_events(self) -> None:
        c = self.win.canvas
        c.bind("<Button-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_motion)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<MouseWheel>", self._on_wheel)
        c.bind("<Button-3>", self._on_menu)
        c.bind("<Button-2>", self._on_menu)

    def _to_design(self, ev) -> tuple[float, float]:
        return (ev.x / self.scale, ev.y / self.scale)

    def _on_press(self, ev) -> None:
        self._press_t0 = time.perf_counter()
        self._squeezing = False
        self._press_pos = (ev.x_root, ev.y_root)
        self._press_win = (self.win.x, self.win.y)
        self._drag_track = [(self._press_t0, ev.x_root, ev.y_root)]
        self._dragging = True
        self._drag_started = False

        self._consumed = False
        # 双击：陪它玩
        now = time.time()
        if now - self._last_click < 0.32:
            self._last_click = 0.0
            self._dragging = False
            self._consumed = True
            self.brain.double_click()
            self._touch_panel()
            return
        self._last_click = now

        if self.brain.on_press():            # 睡着了先叫醒
            self._dragging = False
            self._consumed = True

    def _on_wheel(self, ev) -> None:
        """滚轮直接改体型，不用翻菜单。"""
        now = time.perf_counter()
        if now - self._wheel_t < 0.35:
            return
        self._wheel_t = now
        cur = float(self.cfg.get("scale", 1.0))
        idx = min(range(len(SCALES)), key=lambda i: abs(SCALES[i][1] - cur))
        step = 1 if getattr(ev, "delta", 0) > 0 else -1
        nxt = max(0, min(len(SCALES) - 1, idx + step))
        if nxt == idx:
            return
        label, value = SCALES[nxt]
        self.set_scale(value)
        self.brain.bubble_text = "体型：" + label
        self.brain.bubble_until = self.brain.t + 1.8

    def _on_motion(self, ev) -> None:
        if not self._dragging:
            return
        dx = ev.x_root - self._press_pos[0]
        dy = ev.y_root - self._press_pos[1]
        if not self._drag_started:
            if math.hypot(dx, dy) < 5:
                return
            self._drag_started = True
            self._last_click = 0.0          # 拖过就不算点击，别把下一次点击当双击
            self.win.vx = 0.0
            self.win.vy = 0.0
            self.brain.drag_start()

        now = time.perf_counter()
        self._drag_track.append((now, ev.x_root, ev.y_root))
        self._drag_track = [p for p in self._drag_track if now - p[0] < 0.16][-8:]

        nx = self._press_win[0] + dx
        ny = self._press_win[1] + dy
        work = winutil.work_area_at(ev.x_root, ev.y_root)
        nx = max(work[0] - self.win.width * 0.5, min(work[2] - self.win.width * 0.5, nx))
        ny = max(work[1] - 40, min(work[3] - 20, ny))
        self.win.move_to(nx, ny)

    def _drag_velocity(self) -> tuple[float, float]:
        if len(self._drag_track) < 2:
            return (0.0, 0.0)
        t0, x0, y0 = self._drag_track[0]
        t1, x1, y1 = self._drag_track[-1]
        dt = max(1e-3, t1 - t0)
        vx = (x1 - x0) / dt
        vy = (y1 - y0) / dt
        speed = math.hypot(vx, vy)
        if speed > MAX_THROW_SPEED:
            k = MAX_THROW_SPEED / speed
            vx *= k
            vy *= k
        return vx, vy

    def _on_release(self, ev) -> None:
        if getattr(self, "_consumed", False):
            self._consumed = False
            return
        if self._squeezing:
            self._squeezing = False
            self._dragging = False
            self._drag_started = False
            self.brain.squeeze_end()
            return
        if not self._dragging:
            return
        self._dragging = False
        if not self._drag_started:
            # 点脑袋=摸头，点身体=戳一下
            dx, dy = self._to_design(ev)
            if Renderer.head_hit(dx, dy):
                self.brain.pat()
            else:
                self.brain.poke()
            self._touch_panel()
            return
        self._drag_started = False
        vx, vy = self._drag_velocity()
        self.win.vx, self.win.vy = vx, vy
        self.brain.release(True, vx, vy)
        self._touch_panel()

    def _on_menu(self, ev) -> None:
        self.var_top.set(bool(self.cfg.get("always_on_top", True)))
        self.var_move.set(bool(self.cfg.get("auto_move", True)))
        self.var_start.set(bool(self.cfg.get("autostart", False)))
        self.var_follow.set(bool(self.cfg.get("follow", False)))
        self.menu = build_menu(self)
        try:
            self.menu.tk_popup(ev.x_root, ev.y_root)
        finally:
            self.menu.grab_release()

    # ================================================================ 主循环
    def _tick(self) -> None:
        try:
            self._frame()
        except Exception:
            log.exception("主循环异常")
        st = self.brain.state
        if st == "sleep":
            interval = TICK_SLEEP
        elif st in ("idle", "pat", "eat", "wash"):
            interval = TICK_CALM
        else:
            interval = TICK_ACTIVE
        self.root.after(interval, self._tick)

    def _frame(self) -> None:
        now = time.perf_counter()
        dt = min(0.12, max(0.0, now - self._last_frame))
        self._last_frame = now
        self._clock += dt

        work = self.win.work_area()
        ground = self.win.ground_y(work)

        # 按住不动 0.6 秒 -> 被捏住了
        if (self._dragging and not self._drag_started and not self._squeezing
                and now - self._press_t0 > 0.6):
            self._squeezing = True
            self.brain.squeeze_start()

        # 甩飞 / 自由落体
        if self.brain.state == "fly":
            settled, impact = self.win.step_flight(dt, work)
            if settled:
                self.brain.land(hard=impact > 900)
        elif self.brain.state == "fall":
            if self.win.step_fall(dt, ground):
                self.brain.land(hard=False)

        ctx = Ctx(
            mouse=self.root.winfo_pointerxy(),
            head_center=self.win.head_center(),
            window=self.win.rect,
            work=work,
            on_ground=abs(self.win.y - ground) < 2,
            scale=self.scale,
        )
        dx = self.brain.update(dt, ctx)
        if dx:
            self.win.move_by(dx)

        self.renderer.draw(
            self.brain.pose,
            bubble=self.brain.bubble_text,
            particles=self.brain.particles,
            clock=self._clock,
        )
        self.brain.tick_love(dt, self.partner)
        self.partner.update(dt)

        if self.panel is not None and not self.panel.win.winfo_exists():
            self.panel = None

        self._save_acc += dt
        if self._save_acc >= AUTOSAVE_SECONDS:
            self._save_acc = 0.0
            self.save_state()

    # ================================================================ 菜单动作
    def action_feed(self, kind: str = "fish") -> None:
        self.brain.feed(kind)
        self._touch_panel()

    def action_play(self) -> None:
        self.brain.play_now()
        self._touch_panel()

    def action_pat(self) -> None:
        self.brain.pat()

    def action_squeeze(self) -> None:
        self.brain.squeeze_start()
        self.root.after(1100, self.brain.squeeze_end)

    def action_dance(self) -> None:
        self.brain.dance()
        self._touch_panel()

    def action_rope(self) -> None:
        self.brain.jump_rope()
        self._touch_panel()

    def action_wash(self) -> None:
        self.brain.wash()
        self._touch_panel()

    def action_toggle_sleep(self) -> None:
        self.brain.toggle_sleep()
        self._touch_panel()

    def action_call_her(self) -> None:
        """帮它把她叫来（不是替它谈恋爱，只是把人请过来）。"""
        if self.partner.here:
            self.brain.say("gf_jealous", 2.0)
            return
        if not self.partner.summon():
            self.brain.say("tired", 2.0)
        self._touch_panel()

    def action_stroll(self) -> None:
        """她在的时候，让它俩一起溜达一圈。"""
        if not self.partner.standing:
            self.brain.say("gf_miss", 2.2)
            return
        self.brain.stats.mood = min(100.0, self.brain.stats.mood + 3)
        self.brain._enter("date", 3.0)
        self.brain.say("gf_love", 2.6)
        self.brain._burst("heart", 5, 110, 92, 24)
        self.partner.blush_for(3.0)
        self._touch_panel()

    def action_love_log(self) -> None:
        st = self.brain.stats
        if not st.loved_at:
            body = "还没在一起。\n它自己也说不清，反正她一走就发呆。"
        else:
            body = f"已经在一起 {st.love_days()} 天。\n它每天到点就往屏幕边上看。"
        messagebox.showinfo(
            "它的恋爱",
            f"阶段：{st.love_stage()}\n心动值：{int(st.love)} / 100\n\n{body}",
            parent=self.panel.win if self.panel else self.root,
        )

    def action_rename(self) -> None:
        name = simpledialog.askstring(
            "改个名字", "它叫什么？", initialvalue=self.stats.name,
            parent=self.panel.win if self.panel else self.root,
        )
        if name:
            self.stats.name = name.strip()[:12] or self.stats.name
            self.save_state()
            self._touch_panel()

    # ================================================================ 设置
    def set_topmost(self) -> None:
        value = bool(self.var_top.get())
        self.cfg["always_on_top"] = value
        config.save_config(self.cfg)
        self.win.set_topmost(value)

    def set_auto_move(self) -> None:
        value = bool(self.var_move.get())
        self.cfg["auto_move"] = value
        config.save_config(self.cfg)
        self.brain.auto_move = value

    def set_follow(self) -> None:
        value = bool(self.var_follow.get())
        self.cfg["follow"] = value
        config.save_config(self.cfg)
        self.brain.set_follow(value)

    def set_autostart(self) -> None:
        value = bool(self.var_start.get())
        ok = winutil.set_autostart(value, self._launcher())
        if not ok:
            self.var_start.set(not value)
            self.brain.bubble_text = "设置开机自启失败"
            self.brain.bubble_until = self.brain.t + 3.0
            return
        self.cfg["autostart"] = value
        config.save_config(self.cfg)

    def _launcher(self) -> str:
        if getattr(sys, "frozen", False):
            return sys.executable
        return str(Path(__file__).resolve().parent.parent / "start.pyw")

    def set_scale(self, value: float) -> None:
        self.cfg["scale"] = float(value)
        config.save_config(self.cfg)
        self.rebuild_window()

    def rebuild_window(self) -> None:
        """改体型：窗口尺寸和渲染器都要重建，位置尽量保持。"""
        old_x, old_y = self.win.x, self.win.y
        self.win.canvas.destroy()
        dpi = self._dpi_factor()
        self.scale = max(0.5, min(4.0, float(self.cfg.get("scale", 1.0)) * dpi))
        self.win = PetWindow(self.root, self.scale)
        self.win.move_to(old_x, min(old_y, self.win.ground_y(self.win.work_area())))
        self.renderer = Renderer(self.win.canvas, self.scale)
        self.partner.rescale(self.scale)
        self._bind_events()
        self.brain.say("hello", 1.6)

    # ================================================================ 面板
    def open_panel(self) -> None:
        if self.panel and self.panel.win.winfo_exists():
            self.panel.win.deiconify()
            self.panel.win.lift()
            self.panel.refresh()
            return
        self.panel = StatusPanel(self)

    def _touch_panel(self) -> None:
        if self.panel is None:
            return
        try:
            if self.panel.win.winfo_exists():
                self.panel.refresh()
            else:
                self.panel = None
        except tk.TclError:
            self.panel = None

    # ================================================================ 杂项
    def show_about(self) -> None:
        messagebox.showinfo(
            "关于",
            f"桌面宠物 v{VERSION}\n\n"
            "左键点身体=打招呼，点脑袋=摸头（头会跟着你的手歪），双击=陪你玩。\n"
            "按住不动 0.6 秒=捏住它，它会扭着叫；按住拖动可以拎走。\n"
            "甩得快会把它扔出去（落地会晕），滚轮可以直接改体型。\n"
            "右键有喂食（小鱼干/冰淇淋/咖啡）、跳舞、跳绳、洗澡、捏一下、跟随、睡觉。\n"
            "连戳五下它会生气；睡醒会伸懒腰，吃饱会打嗝，困了会打哈欠。\n"
            "45 分钟没人理它会喊你起来动动，每到整点报一次时。\n"
            "它有自己的恋爱：女朋友会自己从屏幕边走过来串门，它自己凑过去示好、"
            "自己表白；心动值到 70 它就憋不住开口了。成了以后她来得更勤。\n\n"
            f"存档目录：{config.DATA_DIR}",
            parent=self.panel.win if self.panel else self.root,
        )

    def quit(self) -> None:
        self.save_state()
        try:
            self.partner.dismiss()
        except Exception:
            pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass


def _setup_logging() -> None:
    try:
        handler = logging.FileHandler(config.LOG_PATH, encoding="utf-8")
    except OSError:
        handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


def main() -> int:
    _setup_logging()
    winutil.set_dpi_awareness()
    if not winutil.single_instance():
        winutil.message_box("已经有一只企鹅在桌面上了。", "桌面宠物")
        return 1
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
