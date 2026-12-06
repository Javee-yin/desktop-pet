"""女朋友：另一只企鹅，会自己来串门、自己走。

她在独立的透明窗口里，和主宠物同一套 3D 网格（粉围巾 + 蝴蝶结），
走路/发呆/害羞/离开都由这里驱动；什么时候来、待多久也由她自己决定。
主宠物对她的反应在 behavior.py 里（girl_arrived / tick_love / girl_left）。
"""
from __future__ import annotations

import math
import random
import tkinter as tk

from . import pet3d, speech
from .behavior import Pose
from .pet_window import PetWindow
from .renderer import Renderer

MESH = pet3d.build_female()
PALETTE = pet3d.FEMALE

GAP = 10.0            # 站在他旁边时留的缝（设计单位）
SPEED = 78.0          # 走路速度（设计单位/秒）


class Partner:
    def __init__(self, app) -> None:
        self.app = app
        self.win: PetWindow | None = None
        self.renderer: Renderer | None = None
        self.pose = Pose()
        self.state = "away"          # away / incoming / stay / leaving
        self.time = 0.0
        self.energy = 100.0
        self.blink_t = 2.2
        self.blink_anim = -1.0
        self.bubble: str | None = None
        self.bubble_until = 0.0
        self.stay_left = 0.0
        self.target_x = 0.0
        self.side = 1
        self.leave_dir = 1
        self.blush = 0.0
        self.blush_until = 0.0
        self.dance_until = 0.0
        self.hop_until = 0.0
        self.next_visit = random.uniform(35.0, 55.0)   # 第一次什么时候来
        self._last_line_t = -99.0

    # ------------------------------------------------------------ 状态
    @property
    def here(self) -> bool:
        return self.state in ("incoming", "stay", "leaving")

    @property
    def standing(self) -> bool:
        return self.state == "stay"

    def full_x(self) -> float:
        return self.win.x + self.win.width / 2.0 if self.win else 0.0

    # ------------------------------------------------------------ 窗口
    def _ensure_window(self) -> None:
        if self.win is not None and self.win.root.winfo_exists():
            self._show()
            return
        top = tk.Toplevel(self.app.root)
        self.win = PetWindow(top, self.app.scale)
        self.renderer = Renderer(self.win.canvas, self.app.scale,
                                 mesh=MESH, palette=PALETTE)
        self.win.canvas.bind("<Button-1>", lambda _e: self.on_click())
        self.win.canvas.bind("<Button-3>", lambda _e: self.on_click())

    def _show(self) -> None:
        """上次离开时 withdraw 过，这次得重新显示出来。"""
        if self.win is None:
            return
        try:
            self.win.root.deiconify()
            self.win.root.attributes("-topmost", True)
            self.win.root.lift()
        except tk.TclError:
            pass

    def summon(self) -> bool:
        """从屏幕边上走过来，站到宠物旁边。"""
        if self.here:
            return False
        if self.app.brain.state == "sleep":
            return False
        self._ensure_window()
        assert self.win is not None
        self._show()
        pet = self.app.win
        work = pet.work_area()
        mid = (work[0] + work[2]) / 2.0
        # 他偏左就从右边来，反之亦然，别从自己身上穿过去
        self.side = 1 if pet.x + pet.width / 2.0 < mid else -1
        if self.side > 0:
            self.target_x = pet.x - self.win.width - GAP * self.app.scale
        else:
            self.target_x = pet.x + pet.width + GAP * self.app.scale
        if self.target_x < work[0] + 4 or self.target_x + self.win.width > work[2] - 4:
            # 站不下就换一边
            self.side = -self.side
            if self.side > 0:
                self.target_x = max(work[0] + 4,
                                    pet.x - self.win.width - GAP * self.app.scale)
            else:
                self.target_x = min(work[2] - self.win.width - 4,
                                    pet.x + pet.width + GAP * self.app.scale)

        start_x = work[2] + 2 if self.side > 0 else work[0] - self.win.width - 2
        self.win.move_to(start_x, pet.ground_y(work))
        self.state = "incoming"
        self.pose = Pose(facing=-1 if self.side > 0 else 1)
        self.bubble = None
        self.bubble_until = 0.0
        self.blush = 0.0
        self.say("gf_hi", 2.6)
        self.app.brain.girl_arrived(self.side)
        return True

    def leave(self) -> None:
        if not self.here or self.state == "leaving":
            return
        assert self.win is not None
        work = self.app.win.work_area()
        self.state = "leaving"
        self.say("gf_bye", 2.4)
        # 往近的那边走出去
        self.target_x = work[2] + 2 if self.win.x > (work[0] + work[2]) / 2 else work[0] - self.win.width - 2
        self.leave_dir = 1 if self.target_x > self.win.x else -1
        self.pose.facing = self.leave_dir

    def dismiss(self) -> None:
        """和宠物一起退出/重建窗口时用，直接收走，不播走路。"""
        if self.win is not None:
            try:
                self.win.root.destroy()
            except tk.TclError:
                pass
        self.win = None
        self.renderer = None
        self.state = "away"

    def rescale(self, scale: float) -> None:
        """主人改了体型：她也跟着重建，然后下次再来。"""
        if self.win is not None:
            self.dismiss()
        self.next_visit = min(self.next_visit, 3.0)

    # ------------------------------------------------------------ 说话
    def say(self, kind: str, duration: float = 2.4) -> None:
        self.bubble = speech.say(kind)
        self.bubble_until = self.time + duration

    def on_click(self) -> None:
        if not self.here:
            return
        self.blush = 1.0
        self.blush_until = self.time + 2.6
        self.say("gf_pat", 2.2)
        self.app.brain.partner_touched()

    # ------------------------------------------------------------ 每帧
    def update(self, dt: float) -> None:
        self.time += dt
        if self.state == "away":
            if self.time >= self.next_visit:
                if not self.summon():
                    self.next_visit = self.time + 25.0
            return
        if self.win is None or not self.win.root.winfo_exists():
            self.state = "away"
            return

        pet = self.app.win
        work = pet.work_area()
        s = self.app.scale
        step = SPEED * s * dt
        x = self.win.x
        x0 = x

        if self.state == "incoming":
            if abs(x - self.target_x) <= step:
                self.win.move_to(self.target_x, pet.ground_y(work))
                self.state = "stay"
                self.stay_left = random.uniform(70.0, 130.0)
                self.app.brain.girl_settled()
            else:
                self.win.move_to(x + (step if self.target_x > x else -step), pet.ground_y(work))
        elif self.state == "leaving":
            if self.leave_dir > 0:
                beyond = x >= self.target_x - 0.5
            else:
                beyond = x <= self.target_x + 0.5
            if beyond:
                try:
                    self.win.root.withdraw()
                except tk.TclError:
                    pass
                self.state = "away"
                gap = random.uniform(240.0, 520.0)
                if self.app.stats.confessed:
                    gap = random.uniform(150.0, 360.0)
                self.next_visit = self.time + gap
                self.app.brain.girl_left()
            else:
                self.win.move_to(x + (step if self.target_x > x else -step), pet.ground_y(work))
        else:                                   # stay
            self.stay_left -= dt
            # 站到他旁边：他挪走就跟过去，免得被落下
            need = self.win.width + GAP * s
            left_room = pet.x - work[0]
            right_room = work[2] - (pet.x + pet.width)
            if self.side > 0:
                if left_room < need <= right_room:
                    self.side = -1
            elif right_room < need <= left_room:
                self.side = 1
            want = pet.x - self.win.width - GAP * s if self.side > 0 else pet.x + pet.width + GAP * s
            want = max(work[0] + 4, min(want, work[2] - self.win.width - 4))
            if abs(self.win.x - want) > 3 * s:
                self.win.move_to(self.win.x + (step if want > self.win.x else -step), pet.ground_y(work))
            else:
                self.win.move_to(want, pet.ground_y(work))
            if self.stay_left <= 0:
                self.leave()

        self._update_pose(dt, self.win.x - x0)
        if self.bubble_until and self.time > self.bubble_until:
            self.bubble = None
            self.bubble_until = 0.0
        self.renderer.draw(self.pose, bubble=self.bubble, particles=(), clock=self.time)

    def _update_pose(self, dt: float, dx: float = 0.0) -> None:
        p = self.pose
        # 只要这一帧真的挪了位置就算走路（跟着他调整站位时也要抬脚）
        moving = abs(dx) > 0.15
        p.state = "walk" if moving else "idle"
        p.breath = math.sin(self.time * 2.1)
        if moving:
            self.energy = 0.0
            p.walk_phase += dt * 11.0
            p.spin = 0.0
            p.facing = 1 if dx > 0 else -1
            p.flipper = math.sin(p.walk_phase * 0.5) * 0.52
            p.offset_y = 0.0
        else:
            p.walk_phase = 0.0
            p.flipper = math.sin(self.time * 1.6 + 1.0) * 0.14
            p.offset_y = -1.2 * abs(math.sin(self.time * 2.0))

        # 看他
        if self.win is not None and self.app.win is not None:
            pet_cx = self.app.win.x + self.app.win.width / 2.0
            me_cx = self.win.x + self.win.width / 2.0
            if self.state == "stay" and not moving:
                p.facing = 1 if pet_cx > me_cx else -1
                p.spin = 0.50 if pet_cx > me_cx else -0.50

        # 跳舞 / 蹦一下
        if self.time < self.dance_until:
            p.state = "dance"
            p.spin = math.sin(self.time * 9.0) * 0.55
            p.offset_y = -5.0 * abs(math.sin(self.time * 7.0))
            p.flipper = 0.55 + 0.20 * math.sin(self.time * 9.0)
        elif self.time < self.hop_until:
            p.offset_y = -7.0 * abs(math.sin((self.hop_until - self.time) * 9.0))

        # 眨眼
        if self.blink_anim >= 0.0:
            self.blink_anim += dt
            prog = self.blink_anim / 0.16
            if prog >= 1.0:
                self.blink_anim = -1.0
                p.blink = 0.0
                self.blink_t = random.uniform(1.6, 4.4)
            else:
                p.blink = math.sin(math.pi * prog)
        else:
            self.blink_t -= dt
            if self.blink_t <= 0.0:
                self.blink_anim = 0.0

        # 脸红
        if self.time > self.blush_until:
            self.blush = max(0.0, self.blush - dt * 0.8)
        p.blush = self.blush

    # ------------------------------------------------------------ 互动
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
    def blush_for(self, seconds: float = 3.0) -> None:
        self.blush = 1.0
        self.blush_until = self.time + seconds
