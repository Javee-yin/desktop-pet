"""绘制层：QQ 企鹅（3D）。

形象由 pet3d 三维网格 + Pillow 离屏光栅化成一帧位图铺在画布底层；
气泡、粒子、Z、晕眩星、怒气符号仍然用 Canvas 图元叠在上面。
坐标写在 220×281 的设计坐标系里（顶部 42px 留给对话气泡），绘制时乘 scale。
"""
from __future__ import annotations

import math
import tkinter as tk
from tkinter import font as tkfont

KEY_RGB = (14, 13, 12)      # 必须和 pet_window.KEY_COLOR（#0E0D0C）一致

from PIL import ImageTk

from . import pet3d as _pet3d

_MESH = _pet3d.build()      # 网格只建一次，之后每帧复用

DW, DH = 220, 281     # 设计坐标系尺寸
ART_DY = 42           # 角色本体相对画布顶部的偏移
FEET_Y = 277          # 脚底在设计坐标系中的 y（= 本体 235 + 42）

# ---------------------------------------------------------------- 配色
C_TEXT = "#3A2E28"
C_HEART = "#FF6B8A"
C_STAR = "#FFD34E"
C_BUBBLE_P = "#DFF1FF"
C_NOTE = "#6C7A89"
C_ANGER = "#F0524B"
C_BUBBLE = "#FFFFFF"
C_BUBBLE_LINE = "#A07C55"


class Renderer:
    def __init__(self, canvas: tk.Canvas, scale: float,
                 font_family: str = "Microsoft YaHei UI",
                 mesh=None, palette=None):
        self.canvas = canvas
        self._mesh = mesh
        self._palette = palette
        self.scale = scale
        self.font_family = font_family
        self._kx = 1.0        # 横向压扁系数（转身用）
        self._jx = 0.0        # 整体抖动位移
        self._fonts: dict[tuple[str, int], tkfont.Font] = {}
        self._photo = None
        self._photo_size = (0, 0)
        # 3D 动画的低通状态（把状态切换的瞬变磨圆）
        self._last_clock = None
        self._last_off = None
        self._anim: dict = {}

    # ------------------------------------------------------------ 基础图元
    def _xy(self, x: float, y: float, facing: int = 1):
        if facing < 0:
            x = DW - x
        if self._kx != 1.0:
            x = 110.0 + (x - 110.0) * self._kx
        if self._jx:
            x += self._jx
        return x * self.scale, (y + ART_DY) * self.scale

    def _oval(self, cx, cy, rx, ry, fill, outline=None, width=1.6, facing=1):
        x1, y1 = self._xy(cx - rx, cy - ry, facing)
        x2, y2 = self._xy(cx + rx, cy + ry, facing)
        if x1 > x2:
            x1, x2 = x2, x1
        if y1 > y2:
            y1, y2 = y2, y1
        return self.canvas.create_oval(
            x1, y1, x2, y2, fill=fill,
            outline=outline or "", width=(width * self.scale) if outline else 0,
        )

    def _poly(self, pts, fill, outline=None, width=1.8, facing=1, smooth=True):
        coords: list[float] = []
        for x, y in pts:
            coords.extend(self._xy(x, y, facing))
        return self.canvas.create_polygon(
            *coords, fill=fill, outline=outline or "",
            width=(width * self.scale) if outline else 0,
            smooth=smooth, joinstyle="round",
        )

    def _line(self, pts, fill, width, facing=1, smooth=True):
        coords: list[float] = []
        for x, y in pts:
            coords.extend(self._xy(x, y, facing))
        return self.canvas.create_line(
            *coords, fill=fill, width=width * self.scale,
            smooth=smooth, capstyle="round", joinstyle="round",
        )

    def _text(self, x, y, text, size, fill, anchor="center", facing=1, bold=False):
        px, py = self._xy(x, y, facing)
        return self.canvas.create_text(
            px, py, text=text, fill=fill, anchor=anchor, justify="center",
            font=(self.font_family, -max(8, int(size * self.scale)), "bold" if bold else "normal"),
        )

    def _round_rect_px(self, x1, y1, x2, y2, r, fill, outline=None, width=1, tag=""):
        """像素坐标版本（气泡用，不参与设计坐标变换）。"""
        pts = [
            (x1 + r, y1), (x2 - r, y1), (x2, y1), (x2, y1 + r),
            (x2, y2 - r), (x2, y2), (x2 - r, y2), (x1 + r, y2),
            (x1, y2), (x1, y2 - r), (x1, y1 + r), (x1, y1), (x1 + r, y1),
        ]
        flat: list[float] = []
        for x, y in pts:
            flat.extend((x, y))
        item = self.canvas.create_polygon(*flat, fill=fill, outline=outline or "",
                                          width=width, smooth=True)
        if tag:
            self.canvas.addtag_withtag(tag, item)
        return item

    # ------------------------------------------------------------ 主入口
    def draw(self, pose, bubble: str | None = None, particles=(), clock: float = 0.0):
        self.canvas.delete("all")

        st = pose.state
        dy = pose.offset_y
        br = pose.breath
        if st == "sleep":
            dy += 8.0
            br *= 0.55

        f = pose.facing
        self._draw_3d(pose, clock)
        if getattr(pose, "rope", None) is not None:
            self._draw_rope(pose, dy)
        self._draw_particles(particles)
        if getattr(pose, "dizzy", 0.0) > 0:
            self._draw_dizzy(clock, f)
        if getattr(pose, "anger", 0.0) > 0:
            self._draw_anger(f)
        if st == "sleep":
            self._draw_zzz(clock, f)
        if bubble:
            self._draw_bubble(bubble)

    # ------------------------------------------------------------ 脸红
    def _draw_blush(self, pose, dy: float) -> None:
        """两团腮红，贴在脸颊上；body 是深色，粉一点就够明显。"""
        b = min(1.0, max(0.0, float(getattr(pose, "blush", 0.0))))
        for sx in (-1.0, 1.0):
            self._oval(110.0 + sx * 40.0, 107.0 + dy,
                       8.5 + 4.0 * b, 5.0 + 2.5 * b, "#EE7F92", None, 0, 1)

    # ------------------------------------------------------------ 跳绳的绳
    ROPE_C = "#3E86CC"        # 绳子：冷色，和红围巾分得开
    ROPE_C_HI = "#8DC3F0"
    ROPE_GRIP = "#C98B4B"

    # 绳圈中心 / 半宽 / 半高（设计坐标）：上到头顶上方，下到脚底
    ROPE_CX, ROPE_CY = 110.0, 118.0
    ROPE_A, ROPE_B = 88.0, 112.0
    # 被身体挡住的判定椭圆（略小于身体轮廓，绳子才不会贴着边）
    BODY_CX, BODY_CY, BODY_RX, BODY_RY = 110.0, 129.0, 66.0, 90.0

    def _draw_rope(self, pose, dy: float) -> None:
        """一根绕着头顶转的绳。

        半宽 a 随相位收缩、半高 b 固定，所以正面看是个不断变扁的椭圆——
        这就是"绳子在转"的读法。落在身体轮廓里的点直接跳过，绳子于是
        从身后绕过去，只露出头顶上方、脚底下方和手边的一小段。
        """
        ph = float(getattr(pose, "rope", 0.0) or 0.0)
        cy = self.ROPE_CY + dy

        a = self.ROPE_A * math.cos(ph)
        if abs(a) < 9.0:
            a = 9.0 if a >= 0.0 else -9.0
        b = self.ROPE_B

        seg: list[tuple[float, float]] = []
        segs: list[list[tuple[float, float]]] = []
        n = 60
        for i in range(n + 1):
            t = 2.0 * math.pi * i / n
            x = self.ROPE_CX + a * math.sin(t)
            y = cy - b * math.cos(t)
            inside = ((x - self.BODY_CX) / self.BODY_RX) ** 2 + \
                     ((y - self.BODY_CY - dy) / self.BODY_RY) ** 2 < 1.0
            if inside:
                if len(seg) > 1:
                    segs.append(seg)
                seg = []
            else:
                seg.append((x, y))
        if len(seg) > 1:
            segs.append(seg)

        # 侧对镜头时绳子糊成一条，画细画亮一点，像残影
        edge = abs(math.cos(ph)) < 0.42
        col = self.ROPE_C_HI if edge else self.ROPE_C
        wdt = 1.6 if edge else 2.8
        for sg in segs:
            self._line(sg, col, wdt, 1, smooth=True)

    # ------------------------------------------------------------ 3D 主体
    def _draw_3d(self, pose, clock: float) -> None:
        """把三维网格渲染成一帧位图铺在画布最底层；气泡/粒子/zzz 仍叠在上面。"""
        self._kx = 1.0
        self._jx = 0.0
        w = max(2, int(round(DW * self.scale)))
        h = max(2, int(round(DH * self.scale)))
        clock = float(clock)
        dt = 0.0 if self._last_clock is None else min(0.12, max(0.0, clock - self._last_clock))
        self._last_clock = clock
        st = getattr(pose, "state", "")
        wp = float(getattr(pose, "walk_phase", 0.0))
        walking = st == "walk"

        # ---- 目标姿态
        yaw = float(getattr(pose, "spin", 0.0))
        # 站位永远朝着观众（不然一转身就是个没脸的蛋），只在走路时侧一侧身
        if walking:
            yaw += 0.30 if getattr(pose, "facing", 1) >= 0 else -0.30
            yaw += 0.055 * math.sin(wp * 0.5)
        pitch = 0.06 if st == "sleep" else 0.0
        roll = getattr(pose, "roll", 0.0) + getattr(pose, "jitter", 0.0) * 0.012
        if getattr(pose, "dizzy", 0.0) > 0:
            roll += 0.055 * math.sin(clock * 7.0) * min(1.0, float(pose.dizzy))
        if walking:
            roll += 0.075 * math.sin(wp * 0.5)      # 企鹅式左右摇摆

        # 竖向速度 -> 挤压/拉伸，跳起来细长、落地压扁
        off = float(getattr(pose, "offset_y", 0.0))
        if dt > 0.0 and self._last_off is not None:
            squash = max(-0.13, min(0.10, -(off - self._last_off) / dt * 0.0009))
        else:
            squash = 0.0
        self._last_off = off

        # ---- 低通，把状态切换时的"瞬变"磨圆
        a = self._anim
        want_walk = 1.0 if walking else 0.0
        if not a or dt <= 0.0:
            a = {"yaw": yaw, "pitch": pitch, "roll": roll, "squash": squash,
                 "wamt": want_walk, "phase": wp,
                 "flip": float(getattr(pose, "flipper", 0.0))}
            self._anim = a
        else:
            d = (yaw - a["yaw"] + math.pi) % (2.0 * math.pi) - math.pi
            a["yaw"] += d * (1.0 - math.exp(-dt / 0.085))
            a["pitch"] += (pitch - a["pitch"]) * (1.0 - math.exp(-dt / 0.12))
            a["roll"] += (roll - a["roll"]) * (1.0 - math.exp(-dt / 0.07))
            a["squash"] += (squash - a["squash"]) * (1.0 - math.exp(-dt / 0.05))
            # 走路的抬脚幅度淡入淡出，停下时脚不会"啪"地弹回去
            a["wamt"] += (want_walk - a["wamt"]) * (1.0 - math.exp(-dt / 0.10))
            if walking:
                a["phase"] = wp
            a["flip"] += (float(getattr(pose, "flipper", 0.0)) - a["flip"]) * (
                1.0 - math.exp(-dt / 0.05))

        img = _pet3d.render(self._mesh or _MESH, w, h, self.scale, pose,
                            yaw=a["yaw"], pitch=a["pitch"], roll=a["roll"],
                            ss=2, key=KEY_RGB, walk=a["phase"],
                            walk_amt=a["wamt"], flip=a.get("flip", 0.0),
                            squash=a["squash"], base=self._palette)
        if self._photo is None or self._photo_size != (w, h):
            self._photo = ImageTk.PhotoImage(img)
            self._photo_size = (w, h)
        else:
            self._photo.paste(img)
        self.canvas.create_image(0, 0, image=self._photo, anchor="nw")

    # ------------------------------------------------------------ 粒子
    def _draw_particles(self, particles):
        for p in particles:
            t = p.life
            if t <= 0:
                continue
            x, y = p.x * self.scale, (p.y + ART_DY) * self.scale
            kind = p.kind
            if kind == "heart":
                size = 15.0 * min(1.0, t * 2.2) * self.scale
                pts = [
                    x, y + size * 0.62,
                    x - size * 0.62, y - size * 0.06,
                    x - size * 0.46, y - size * 0.46,
                    x, y - size * 0.14,
                    x + size * 0.46, y - size * 0.46,
                    x + size * 0.62, y - size * 0.06,
                ]
                self.canvas.create_polygon(*pts, fill=C_HEART, outline="", smooth=True)
            elif kind == "star":
                self._star(x, y, 10.0 * min(1.0, t * 2.0) * self.scale, C_STAR)
            elif kind == "bubble":
                r = 8.0 * min(1.0, t * 2.0) * self.scale
                self.canvas.create_oval(x - r, y - r, x + r, y + r,
                                        fill=C_BUBBLE_P, outline="#B7DDF5",
                                        width=max(1, self.scale))
                self.canvas.create_oval(x - r * 0.5, y - r * 0.6, x - r * 0.1, y - r * 0.15,
                                        fill="#FFFFFF", outline="")
            elif kind == "note":
                self.canvas.create_text(x, y, text="♪", fill=C_NOTE,
                                        font=(self.font_family, -max(8, int(16 * self.scale)), "bold"))
            elif kind == "anger":
                s = 11.0 * self.scale
                for a, b in ((1, 1), (1, -1)):
                    self.canvas.create_line(x - s * a, y - s * b, x + s * a, y + s * b,
                                            fill=C_ANGER, width=3.2 * self.scale, capstyle="round")
                    self.canvas.create_line(x - s * b, y - s * a, x + s * b, y + s * a,
                                            fill=C_ANGER, width=3.2 * self.scale, capstyle="round")

    def _star(self, x, y, r, color):
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.extend((x + rad * math.cos(ang), y + rad * math.sin(ang)))
        self.canvas.create_polygon(*pts, fill=color, outline="", smooth=False)

    def _draw_dizzy(self, clock, f):
        for i in range(3):
            ang = clock * 3.0 + i * 2.1
            x = 110 + 46 * math.cos(ang)
            y = 40 + 10 * math.sin(ang)
            self._star(x * self.scale, (y + ART_DY) * self.scale, 6.5 * self.scale, C_STAR)

    def _draw_anger(self, f):
        s = self.scale
        x, y = 168 * s, (46 + ART_DY) * s
        for sx, sy in ((1, 1), (1, -1)):
            self.canvas.create_line(x - 10 * s * sx, y - 4 * s * sy,
                                    x + 10 * s * sx, y + 4 * s * sy,
                                    fill=C_ANGER, width=3.4 * s, capstyle="round")
            self.canvas.create_line(x - 4 * s * sy, y - 10 * s * sx,
                                    x + 4 * s * sy, y + 10 * s * sx,
                                    fill=C_ANGER, width=3.4 * s, capstyle="round")

    def _draw_zzz(self, clock, f):
        for i in range(3):
            phase = (clock * 0.55 + i * 0.33) % 1.0
            size = 11.0 + 8.0 * phase
            x = 156.0 + 24.0 * phase
            y = 62.0 - 40.0 * phase
            color = "#8E7B68" if phase < 0.75 else "#D9CEC0"
            self._text(x, y, "Z", size, color, "center", f, bold=True)

    # ------------------------------------------------------------ 气泡
    def _wrap_text(self, text: str, fpx: float, maxw: float) -> tuple[str, int]:
        """按像素宽度手工折行（Tk 的 text width 只按空格断，中文会溢出）。"""
        key = (self.font_family, int(fpx))
        f = self._fonts.get(key)
        if f is None:
            f = tkfont.Font(family=self.font_family, size=-int(fpx))
            self._fonts[key] = f
        lines: list[str] = []
        cur = ""
        for ch in text:
            if not cur or f.measure(cur + ch) <= maxw:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
        return "\n".join(lines), len(lines)

    def _draw_bubble(self, text: str):
        c, s = self.canvas, self.scale
        cx = 110 * s
        # 字号不跟着体型一起缩，保证小体型也看得清
        fpx = max(13 * s, 30.0)
        maxw = (DW - 24) * s
        # 中文没有空格，Tk 自带的 width 折行对中文不生效，这里自己按像素宽度断行。
        # 优先缩一点点字号换"一行放得下"，实在不行才折成两行。
        shown = text
        picked = None
        for cand in (fpx, fpx - 2.0, fpx - 4.0):
            if cand < 20:
                break
            wrapped, rows = self._wrap_text(text, cand, maxw)
            if rows == 1:
                picked = (wrapped, cand)
                break
        if picked is None:
            fpx = max(20.0, fpx - 4.0)
            shown, _ = self._wrap_text(text, fpx, maxw)
        else:
            shown, fpx = picked
        item = c.create_text(
            cx, 4 * s, text=shown, anchor="n",
            fill=C_TEXT, justify="center",
            font=(self.font_family, -int(fpx)),
        )
        bbox = c.bbox(item)
        if not bbox:
            return
        x1, y1, x2, y2 = bbox
        pad_x, pad_y = 14 * s, 8 * s
        # 气泡顶到窗口外就整体下移，保证边框完整
        if y1 - pad_y < 2 * s:
            shift_y = 2 * s - (y1 - pad_y)
            c.move(item, 0, shift_y)
            y1 += shift_y
            y2 += shift_y
        left, right = x1 - pad_x, x2 + pad_x
        top, bottom = y1 - pad_y, y2 + pad_y
        if left < 2 * s:
            shift = 2 * s - left
            left += shift
            right += shift
        if right > DW * s - 2 * s:
            shift = right - (DW * s - 2 * s)
            left -= shift
            right -= shift
        if left < 2 * s:
            left, right = 2 * s, DW * s - 2 * s

        self._round_rect_px(left, top, right, bottom, 11 * s,
                            C_BUBBLE, C_BUBBLE_LINE, 2 * s, tag="bubble")
        tip_y = bottom + 9 * s
        c.create_polygon(cx - 7 * s, bottom - 2 * s, cx + 8 * s, bottom - 2 * s, cx + 1 * s, tip_y,
                         fill=C_BUBBLE, outline="", tags=("bubble",))
        c.create_line(cx - 7 * s, bottom - 2 * s, cx + 1 * s, tip_y, cx + 8 * s, bottom - 2 * s,
                      fill=C_BUBBLE_LINE, width=2 * s, tags=("bubble",))
        c.tag_lower("bubble", item)

    # ------------------------------------------------------------ 供外部使用
    @staticmethod
    def head_hit(design_x: float, design_y: float) -> bool:
        """判断点击是否落在头部（摸头 vs 戳身体）。"""
        return ((design_x - 110) / 62.0) ** 2 + ((design_y - ART_DY - 72) / 58.0) ** 2 <= 1.0
