"""无边框透明窗口 + 桌面坐标下的物理落体。"""
from __future__ import annotations

import tkinter as tk

from . import winutil
from .config import APP_NAME
from .renderer import DH, DW, FEET_Y

KEY_COLOR = "#0E0D0C"      # 抠色键：画布上这个颜色完全透明且不响应点击
GRAVITY = 2600.0


class PetWindow:
    def __init__(self, root: tk.Tk, scale: float):
        self.root = root
        self.scale = scale
        self.width = int(round(DW * scale))
        self.height = int(round(DH * scale))
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0

        root.title(APP_NAME)
        root.overrideredirect(True)
        root.configure(bg=KEY_COLOR)
        try:
            root.attributes("-topmost", True)
        except tk.TclError:
            pass
        try:
            root.attributes("-transparentcolor", KEY_COLOR)
        except tk.TclError:
            root.configure(bg="#FFFFFF")

        self.canvas = tk.Canvas(
            root, width=self.width, height=self.height,
            bg=KEY_COLOR, highlightthickness=0, bd=0, takefocus=0,
        )
        self.canvas.pack(side="left", anchor="nw")
        root.geometry(f"{self.width}x{self.height}+0+0")

    # ------------------------------------------------------------ 坐标
    @property
    def rect(self) -> tuple[float, float, float, float]:
        return (self.x, self.y, self.width, self.height)

    @property
    def feet_y(self) -> float:
        return self.y + FEET_Y * self.scale

    def ground_y(self, work: tuple[int, int, int, int]) -> float:
        return work[3] - FEET_Y * self.scale

    def head_center(self) -> tuple[float, float]:
        return (self.x + 110.0 * self.scale, self.y + 114.0 * self.scale)

    def move_to(self, x: float, y: float) -> None:
        self.x, self.y = float(x), float(y)
        self.root.geometry(f"{self.width}x{self.height}+{int(round(self.x))}+{int(round(self.y))}")

    def move_by(self, dx: float) -> None:
        if dx:
            self.move_to(self.x + dx, self.y)

    def place_default(self, work: tuple[int, int, int, int]) -> None:
        left, top, right, bottom = work
        self.move_to(right - self.width - 90 * self.scale, bottom - FEET_Y * self.scale)

    def work_area(self) -> tuple[int, int, int, int]:
        cx = self.x + self.width / 2
        cy = self.y + self.height / 2
        return winutil.work_area_at(cx, cy)

    # ------------------------------------------------------------ 物理
    def step_fall(self, dt: float, ground: float) -> bool:
        """返回 True 表示这一帧落地了。"""
        self.vy += GRAVITY * dt
        self.y += self.vy * dt
        if self.y >= ground:
            self.y = ground
            self.vy = 0.0
            self.move_to(self.x, self.y)
            return True
        self.move_to(self.x, self.y)
        return False

    def step_flight(self, dt: float, work: tuple[int, int, int, int]) -> tuple[bool, float]:
        """被甩出去之后的抛物线飞行：边缘反弹、落地再弹几下。

        返回 (是否停稳, 这一帧落地时的下落速度)。
        """
        left, top, right, bottom = work
        impact = 0.0
        self.vy += GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.x < left:
            self.x = left
            self.vx = -self.vx * 0.55
        elif self.x + self.width > right:
            self.x = right - self.width
            self.vx = -self.vx * 0.55
        if self.y < top:
            self.y = top
            self.vy = -self.vy * 0.45

        ground = self.ground_y(work)
        if self.y >= ground:
            impact = abs(self.vy)
            self.y = ground
            if impact > 320:
                self.vy = -impact * 0.42
                self.vx *= 0.7
                self.move_to(self.x, self.y)
                return False, impact
            self.vy = 0.0
            self.vx = 0.0
            self.move_to(self.x, self.y)
            return True, impact

        self.move_to(self.x, self.y)
        return False, impact

    def set_topmost(self, enabled: bool) -> None:
        try:
            self.root.attributes("-topmost", bool(enabled))
        except tk.TclError:
            pass
