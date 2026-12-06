"""行为大脑：状态机 + 动画曲线 + 互动反应。

它不碰窗口，也不碰画布，只负责：
1. 推进各项数值；
2. 决定当前状态（发呆 / 溜达 / 跟随 / 睡觉 / 被拎起来 / 甩飞 / 吃东西 / 转圈 / 洗澡 / 生气 / 晕）；
3. 输出渲染层用的 Pose，以及本帧窗口该横向移动多少像素。

互动清单：
- 摸头、戳、双击、拎起、甩飞（抛物线 + 边缘反弹 + 落地砸星星）
- 快速连戳会生气（背过身、头顶冒青筋）
- 三种食物：小鱼干 / 冰淇淋 / 热咖啡，效果和反应都不同
- 转圈舞、洗澡（泡泡）、跟随鼠标小跑
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field

from . import speech
from .stats import Stats

WALK_SPEED = 52.0          # 设计像素/秒
FOLLOW_SPEED = 92.0
JUMP_TIME = 0.52


@dataclass
class Ctx:
    """每帧由主循环喂进来的环境信息。"""
    mouse: tuple[float, float] = (0.0, 0.0)
    head_center: tuple[float, float] = (0.0, 0.0)
    window: tuple[float, float, float, float] = (0.0, 0.0, 220.0, 340.0)
    work: tuple[float, float, float, float] = (0, 0, 1920, 1080)
    on_ground: bool = True
    scale: float = 1.0


@dataclass
class Pose:
    facing: int = 1
    offset_y: float = 0.0
    breath: float = 0.0
    blink: float = 0.0
    look: tuple[float, float] = (0.0, 0.0)
    walk_phase: float = 0.0
    mouth_open: float = 0.0
    eye_wide: float = 0.0
    flipper: float = 0.0
    spin: float = 0.0
    jitter: float = 0.0
    roll: float = 0.0      # 身体左右倾（摸头时头跟着手走）
    rope: float | None = None   # 跳绳：绳子转到第几圈（弧度）；None = 没绳
    blush: float = 0.0     # 脸红程度 0~1
    anger: float = 0.0
    dizzy: float = 0.0
    state: str = "idle"


@dataclass
class Particle:
    kind: str
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    life: float = 1.0
    decay: float = 0.9     # 每秒消耗的生命值


class Brain:
    def __init__(self, stats: Stats, auto_move: bool = True):
        self.stats = stats
        self.auto_move = auto_move
        self.follow = False
        self.pose = Pose()
        self.state = "idle"
        self.state_time = 0.0
        self.state_len = 0.0
        self.t = 0.0
        self.particles: list[Particle] = []

        self.bubble_text: str | None = None
        self.bubble_until = 0.0

        self._next_action = random.uniform(3.0, 6.5)
        self._next_idle_line = random.uniform(35.0, 70.0)
        self._next_hungry = 60.0
        self._blink_t = random.uniform(1.2, 3.4)
        self._blink_anim = -1.0
        self._walk_left = 0.0
        self._walk_dir = 1
        self._gaze_until = 0.0
        self._gaze = (0.0, 0.0)
        self._last_pat = -10.0
        self._pokes: list[float] = []
        self._spawn_acc = 0.0
        self._land_bounce = -1.0
        self._last_user = 0.0
        self._last_sit_warn = -999.0
        self._romance_cool = 0.0
        self.partner_here = False
        self._face_her = 0.0
        self._win_rect = (0.0, 0.0, 0.0, 0.0)
        self._couple_cool = 8.0
        self._last_gf = 0.0
        self._next_gf_say = 0.0
        self._last_hour = time.localtime().tm_hour

    # ================================================================ 对外接口
    def greet(self) -> None:
        self.say("hello", 2.6)

    def _love(self, amount: float) -> None:
        self.stats.love = min(100.0, max(0.0, self.stats.love + amount))

    def _touch_user(self) -> None:
        """记一笔"有人理我"，久坐提醒从这一刻重新计时。"""
        self._last_user = self.t

    def say(self, kind: str, duration: float = 2.4) -> None:
        self.bubble_text = speech.say(kind)
        self.bubble_until = self.t + duration

    def on_press(self) -> bool:
        """返回 True 表示这次点击被"叫醒"消化掉了。"""
        if self.state == "sleep":
            self.wake()
            return True
        return False

    def pat(self) -> None:
        if self.state in ("sleep", "drag", "fly", "dizzy"):
            return
        self._touch_user()
        if self.t - self._last_pat < 2.5:
            self._burst("heart", 1, 110, 78, 16)
            return
        self._last_pat = self.t
        self.stats.mood = min(100.0, self.stats.mood + 5)
        self._love(1.2)
        self.stats.intimacy += 1.0
        self._gain_exp(2)
        self._enter("pat", 0.85)
        self.say("pat", 2.2)
        self._burst("heart", 3, 110, 82, 22)

    def poke(self) -> None:
        if self.state in ("sleep", "drag", "fly", "dizzy"):
            return
        now = self.t
        self._touch_user()
        self._pokes = [t for t in self._pokes if now - t < 1.8]
        self._pokes.append(now)

        if len(self._pokes) >= 5:            # 疯狂连戳 -> 生气
            self._pokes.clear()
            self.become_angry()
            return

        self.stats.mood = min(100.0, self.stats.mood + 1)
        self._love(0.3)
        self._enter("jump", JUMP_TIME)
        self.say("click", 2.0)

    def become_angry(self) -> None:
        self.stats.mood = max(0.0, self.stats.mood - 2)
        self.pose.facing *= -1
        self._enter("angry", 2.6)
        self.say("angry", 2.6)
        self.particles.append(Particle("anger", 168, 42, 0, 0, 2.4, 1.0))

    def double_click(self) -> None:
        if self.state in ("sleep", "drag", "fly", "dizzy"):
            return
        self._touch_user()
        self.stats.mood = min(100.0, self.stats.mood + 3)
        self._love(1.5)
        self._gain_exp(3)
        self._enter("play", 1.6)
        self.say("play", 2.2)
        self._burst("heart", 5, 110, 84, 26)

    def drag_start(self) -> None:
        self._touch_user()
        if self.state == "sleep":
            self._wake_silent()
        self.state = "drag"
        self.state_time = 0.0
        self.bubble_until = 0.0
        self.say("drag", 2.0)

    def release(self, will_fall: bool, vx: float = 0.0, vy: float = 0.0) -> None:
        """松手：速度够大就甩出去，否则自由落体。"""
        speed = math.hypot(vx, vy)
        if speed > 780:
            self.state = "fly"
            self.state_time = 0.0
            self.say("throw", 2.0)
            self._burst("star", 3, 110, 190, 30)
            return
        if will_fall:
            self.state = "fall"
            self.state_time = 0.0
        else:
            self._enter("jump", JUMP_TIME * 0.8)
            self.say("drop", 2.0)

    def land(self, hard: bool = False) -> None:
        self._land_bounce = 0.0
        if hard:
            self._enter("dizzy", 1.8)
            self.say("dizzy", 2.2)
            self._burst("star", 6, 110, 205, 46)
        else:
            self._enter("idle", 0.0)
            if random.random() < 0.5:
                self.say("drop", 1.8)

    def feed(self, kind: str = "fish") -> bool:
        self._touch_user()
        if self.state == "sleep":
            self._wake_silent()
        if self.stats.satiety > 94 and kind == "fish":
            self.say("full", 2.4)
            return False

        self._love(1.0)
        if kind == "fish":
            self.stats.satiety = min(100.0, self.stats.satiety + 32)
            self.stats.mood = min(100.0, self.stats.mood + 5)
            self._gain_exp(6)
            self._enter("eat", 1.8)
            self.say("feed", 2.4)
            self._burst("heart", 2, 110, 120, 20)
        elif kind == "icecream":
            self.stats.satiety = min(100.0, self.stats.satiety + 12)
            self.stats.mood = min(100.0, self.stats.mood + 20)
            self.stats.energy = max(0.0, self.stats.energy - 6)
            self._gain_exp(7)
            self._enter("shiver", 1.7)
            self.say("ice", 2.4)
            self._burst("star", 4, 110, 140, 26)
        elif kind == "coffee":
            self.stats.satiety = min(100.0, self.stats.satiety + 8)
            self.stats.energy = min(100.0, self.stats.energy + 24)
            self.stats.mood = min(100.0, self.stats.mood + 4)
            self._gain_exp(6)
            self._enter("dance", 1.9)
            self.say("coffee", 2.4)
            self._burst("note", 5, 110, 92, 30)
        return True

    def play_now(self) -> bool:
        self._touch_user()
        if self.state == "sleep":
            self._wake_silent()
        if self.stats.energy < 12:
            self._enter("idle", 0.0)
            self.say("tired", 2.4)
            return False
        self.stats.mood = min(100.0, self.stats.mood + 20)
        self._love(2.0)
        self.stats.energy = max(0.0, self.stats.energy - 10)
        self.stats.satiety = max(0.0, self.stats.satiety - 4)
        self._gain_exp(8)
        self._enter("play", 1.8)
        self.say("play", 2.4)
        self._burst("heart", 4, 110, 88, 30)
        return True

    def dance(self) -> bool:
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return False
        if self.state == "sleep":
            self._wake_silent()
        if self.stats.energy < 10:
            self.say("tired", 2.4)
            return False
        self.stats.mood = min(100.0, self.stats.mood + 10)
        self._love(1.0)
        self.stats.energy = max(0.0, self.stats.energy - 6)
        self._gain_exp(6)
        self._enter("dance", 2.8)
        self.say("dance", 2.6)
        return True

    def wash(self) -> bool:
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return False
        if self.state == "sleep":
            self._wake_silent()
        self.stats.mood = min(100.0, self.stats.mood + 8)
        self._love(0.8)
        self.stats.energy = min(100.0, self.stats.energy + 5)
        self._gain_exp(4)
        self._enter("wash", 2.4)
        self.say("wash", 2.6)
        self._burst("bubble", 6, 110, 150, 28)
        return True

    # ---------------------------------------------------------------- 恋爱
    # 他自己谈：她来串门时他自己示好、自己表白，用户只负责看。
    def girl_arrived(self, side: int) -> None:
        """她来了：停一下，红着脸往她那边看。"""
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return
        if self.state == "sleep":
            self._wake_silent()
        self._love(2.0)
        self.stats.mood = min(100.0, self.stats.mood + 4)
        # side=+1 表示她从右边过来（最后会站在他左边）
        self.pose.facing = 1 if side > 0 else -1
        self.partner_here = True
        self._face_her = 0.50 if side > 0 else -0.50
        self._enter("shy", 1.8)
        self.say("gf_arrive", 2.4)
        self._burst("heart", 4, 110, 92, 24)
        self._romance_cool = self.t + 6.0

    def girl_settled(self) -> None:
        """她站定了，就在他旁边。"""
        self._romance_cool = self.t + random.uniform(2.5, 4.5)
        self.partner_here = True
        if self.state not in ("drag", "fly", "dizzy", "squeeze", "sleep"):
            self.say("gf_near", 2.4)

    def girl_left(self) -> None:
        """她走了。"""
        self._last_gf = self.t
        self.partner_here = False
        self._face_her = 0.0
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
        # 一直朝她看：走到哪边就朝哪边转，别背对着人家
        if partner.here and getattr(partner, "win", None) is not None:
            px, _py, pw, _ph = self._win_rect
            her_cx = partner.win.x + partner.win.width / 2.0
            self._face_her = 0.50 if her_cx > px + pw / 2.0 else -0.50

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

        if self.stats.confessed and self.t >= self._couple_cool:
            self._couple_cool = self.t + random.uniform(17.0, 27.0)
            self._couple_play(partner)
            return

        self._romance_cool = self.t + random.uniform(11.0, 19.0)
        if random.random() < 0.22:
            # 紧张得蹦一下
            self._enter("jump", JUMP_TIME * 0.8)
            self.say("gf_nervous", 2.2)
            self._love(0.8)
        else:
            self._love(random.uniform(1.8, 3.0))
            self.stats.mood = min(100.0, self.stats.mood + 4)
            self._enter("shy", 2.0)
            self.say("gf_woo", 2.6)
            self._burst("heart", 3, 110, 92, 22)
        self.stats.exp = self.stats.exp

    def _couple_play(self, partner) -> None:
        """两个人干点别的：一起跳舞 / 说悄悄话 / 贴贴。"""
        self._love(0.8)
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

    def jump_rope(self, length: float = 3.4) -> bool:
        """跳绳：连着蹦几下，绳子绕着头顶呼呼转。"""
        self._touch_user()
        if self.state in ("drag", "fly", "dizzy", "squeeze"):
            return False
        if self.state == "sleep":
            self._wake_silent()
        if self.stats.energy < 12:
            self.say("tired", 2.4)
            return False
        self.stats.mood = min(100.0, self.stats.mood + 12)
        self._love(1.0)
        self.stats.energy = max(0.0, self.stats.energy - 9)
        self.stats.satiety = max(0.0, self.stats.satiety - 3)
        self._gain_exp(7)
        if self.state != "rope":
            self._enter("rope", length)
            self.say("rope", 2.6)
            self._burst("note", 3, 110, 92, 26)
        return True

    def squeeze_start(self) -> None:
        """按住不动：被捏住了，扭来扭去，松手前一直保持。"""
        if self.state in ("sleep", "drag", "fly", "dizzy", "squeeze"):
            return
        self._touch_user()
        self.stats.mood = max(0.0, self.stats.mood - 1)
        self._enter("squeeze", 1e9)
        self.say("squeeze", 2.6)

    def squeeze_end(self) -> None:
        if self.state != "squeeze":
            return
        self._enter("idle", 0.0)
        self.pose.jitter = 0.0
        self.say("release", 2.0)
        self._next_action = random.uniform(2.0, 4.5)

    def toggle_sleep(self) -> None:
        if self.state == "sleep":
            self.wake()
        else:
            self.sleep()

    def sleep(self) -> None:
        if self.state in ("drag", "fly"):
            return
        self.state = "sleep"
        self.state_time = 0.0
        self.say("tired", 2.0)

    def wake(self) -> None:
        self._wake_silent()
        if random.random() < 0.5:
            self._touch_user()
            self._enter("stretch", 1.1)
            self.say("stretch", 2.6)
        else:
            self.say("wake", 2.2)

    def _wake_silent(self) -> None:
        self.state = "idle"
        self.state_time = 0.0
        self._next_action = random.uniform(2.0, 4.0)
        self.pose.blink = 0.0

    def set_follow(self, enabled: bool) -> None:
        self.follow = enabled
        if enabled:
            self._wake_silent()
            self.say("follow", 2.2)

    # ================================================================ 每帧更新
    def update(self, dt: float, ctx: Ctx) -> float:
        self.t += dt
        self._win_rect = ctx.window
        self.state_time += dt
        self.stats.update(dt, sleeping=self.state == "sleep")

        dx = 0.0
        if self.state == "walk":
            dx = self._do_walk(dt, ctx)
        elif self.state == "jump":
            self._do_jump()
        elif self.state == "play":
            self._do_play()
        elif self.state == "eat":
            self._do_eat()
        elif self.state == "pat":
            self._do_pat(ctx)
        elif self.state == "stretch":
            self._do_stretch()
        elif self.state == "burp":
            self._do_burp()
        elif self.state == "yawn":
            self._do_yawn()
        elif self.state == "squeeze":
            self._do_squeeze()
        elif self.state == "rope":
            self._do_rope()
        elif self.state == "shy":
            self._do_shy()
        elif self.state == "date":
            self._do_date(dt)
        elif self.state == "sulk":
            self._do_sulk()
        elif self.state == "dance":
            self._do_dance(dt)
        elif self.state == "wash":
            self._do_wash(dt)
        elif self.state == "shiver":
            self._do_shiver()
        elif self.state == "angry":
            self._do_angry()
        elif self.state == "dizzy":
            self._do_dizzy()

        if self.state in ("jump", "play", "eat", "pat", "dance", "wash", "shiver",
                          "angry", "dizzy", "stretch", "burp", "yawn", "rope",
                          "shy", "date", "sulk") \
                and self.state_time >= self.state_len:
            if self.state == "sulk":
                self.pose.facing = 1
            if self.state == "eat" and random.random() < 0.4:
                self._enter("burp", 0.8)
                self.say("burp", 2.0)
            else:
                self._enter("idle", 0.0)
                self._next_action = random.uniform(2.0, 5.0)

        self._update_anim(dt, ctx)
        self._update_particles(dt)
        self._auto_behaviour(dt, ctx)

        if self.bubble_until and self.t > self.bubble_until:
            self.bubble_text = None
            self.bubble_until = 0.0
        return dx

    # ---------------------------------------------------------------- 状态动作
    def _enter(self, state: str, length: float) -> None:
        self.state = state
        self.state_time = 0.0
        self.state_len = length
        self.pose.offset_y = 0.0
        self.pose.spin = 0.0
        self.pose.anger = 0.0
        self.pose.dizzy = 0.0

    def _do_walk(self, dt: float, ctx: Ctx) -> float:
        speed = (FOLLOW_SPEED if self.follow else WALK_SPEED) * ctx.scale
        wx, wy, ww, wh = ctx.window
        left, top, right, bottom = ctx.work

        if self.follow:
            target = ctx.mouse[0]
            center = wx + ww / 2.0
            delta = target - center
            if abs(delta) < 70 * ctx.scale:
                self._enter("idle", 0.0)
                self._next_action = 1.6
                return 0.0
            self._walk_dir = 1 if delta > 0 else -1
            self.pose.facing = self._walk_dir

        step = speed * dt
        nx = wx + self._walk_dir * step
        if nx < left - 6 or nx + ww > right + 6:
            if self.follow:
                return 0.0
            self._walk_dir *= -1
            self.pose.facing = self._walk_dir
            return 0.0
        if not self.follow:
            self._walk_left -= step
            if self._walk_left <= 0:
                self._enter("idle", 0.0)
                self._next_action = random.uniform(2.5, 6.0)
                return 0.0
        return self._walk_dir * step

    def _do_jump(self) -> None:
        p = min(1.0, self.state_time / max(0.01, self.state_len))
        self.pose.offset_y = -46.0 * math.sin(math.pi * p)

    def _do_play(self) -> None:
        p = self.state_time
        self.pose.offset_y = -30.0 * abs(math.sin(p * math.pi * 2.2))
        self.pose.mouth_open = 0.55
        self.pose.flipper = math.sin(p * 16.0) * 0.7

    def _do_eat(self) -> None:
        self.pose.mouth_open = 0.35 + 0.45 * abs(math.sin(self.state_time * 13.0))
        self.pose.offset_y = -2.0 + 2.0 * math.sin(self.state_time * 13.0)

    def _do_pat(self, ctx: Ctx) -> None:
        self.pose.blink = 1.0
        self.pose.offset_y = -2.5 * abs(math.sin(self.state_time * 7.0))
        # 手在头顶哪边，脑袋就往哪边歪
        hx = ctx.head_center[0]
        dxm = (ctx.mouse[0] - hx) / (150.0 * max(0.5, ctx.scale))
        self.pose.roll = max(-1.0, min(1.0, dxm)) * 0.22
        if int(self.state_time * 8) % 3 == 0:
            self._burst("heart", 1, 110, 84, 12)

    def _do_shy(self) -> None:
        self.pose.blush = 1.0
        self.pose.flipper = 0.72 + 0.12 * math.sin(self.state_time * 12.0)
        self.pose.mouth_open = 0.22
        self.pose.blink = 0.12 + 0.16 * (0.5 + 0.5 * math.sin(self.state_time * 3.4))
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
        # 真的转过去：yaw 转到背后，别只镜像
        self.pose.facing = 1
        self.pose.spin = min(2.05, self.state_time * 4.0)
        self.pose.jitter = math.sin(self.state_time * 9.0) * 0.9
        self.pose.offset_y = -1.0 * abs(math.sin(self.state_time * 5.0))
        self.pose.mouth_open = 0.0

    def _do_rope(self) -> None:
        cyc = self.state_time / 0.62           # 每 0.62 秒一跳
        up = math.sin((cyc % 1.0) * math.pi)
        self.pose.offset_y = -36.0 * up
        self.pose.flipper = 0.55
        self.pose.mouth_open = 0.2 + 0.3 * up
        # 一圈正好跳一下：跳到最高点时绳子从脚底下过（侧面看是一条竖线）
        self.pose.rope = -math.pi * 0.5 + 2.0 * math.pi * cyc

    def _do_stretch(self) -> None:
        p = min(1.0, self.state_time / 1.05)
        self.pose.offset_y = -13.0 * math.sin(p * math.pi)
        self.pose.flipper = 0.85 + 0.15 * math.sin(self.state_time * 9.0)
        self.pose.mouth_open = 0.55 * math.sin(p * math.pi)
        self.pose.blink = max(0.0, 0.9 - self.state_time * 1.5)

    def _do_burp(self) -> None:
        self.pose.jitter = math.sin(self.state_time * 38.0) * 2.2
        self.pose.mouth_open = 0.55 + 0.35 * abs(math.sin(self.state_time * 11.0))
        self.pose.offset_y = -2.0 * abs(math.sin(self.state_time * 9.0))

    def _do_yawn(self) -> None:
        p = min(1.0, self.state_time / 1.25)
        self.pose.mouth_open = math.sin(p * math.pi)
        self.pose.blink = 0.85 * math.sin(p * math.pi)
        self.pose.offset_y = -3.0 * math.sin(p * math.pi)
        self.pose.flipper = 0.25

    def _do_squeeze(self) -> None:
        self.pose.jitter = math.sin(self.state_time * 26.0) * 2.6
        self.pose.spin = math.sin(self.state_time * 9.0) * 0.16
        self.pose.mouth_open = 0.55
        self.pose.flipper = 0.75
        self.pose.eye_wide = 0.85

    def _do_dance(self, dt: float) -> None:
        self.pose.spin = self.state_time * 9.0
        self.pose.offset_y = -9.0 * abs(math.sin(self.state_time * 7.0))
        self.pose.flipper = math.sin(self.state_time * 14.0) * 0.9
        self._spawn_acc += dt
        if self._spawn_acc > 0.22:
            self._spawn_acc = 0.0
            self._burst("note", 1, 110, 92, 22)

    def _do_wash(self, dt: float) -> None:
        self.pose.flipper = 0.55 + math.sin(self.state_time * 8.0) * 0.35
        self._spawn_acc += dt
        if self._spawn_acc > 0.14:
            self._spawn_acc = 0.0
            self._burst("bubble", 2, 110, 168, 24)

    def _do_shiver(self) -> None:
        self.pose.jitter = math.sin(self.state_time * 46.0) * 3.2
        self.pose.mouth_open = 0.25
        self.pose.flipper = 0.4

    def _do_angry(self) -> None:
        self.pose.anger = 1.0
        self.pose.jitter = math.sin(self.state_time * 30.0) * 1.6
        self.pose.mouth_open = 0.0

    def _do_dizzy(self) -> None:
        self.pose.dizzy = 1.0
        self.pose.spin = math.sin(self.state_time * 3.0) * 0.25
        self.pose.offset_y = -3.0 * abs(math.sin(self.state_time * 3.0))
        self.pose.mouth_open = 0.3

    # ---------------------------------------------------------------- 动画
    def _update_anim(self, dt: float, ctx: Ctx) -> None:
        p = self.pose
        p.state = self.state

        if self.state == "sleep":
            p.breath = math.sin(self.t * 1.5) * 0.55
        else:
            p.breath = math.sin(self.t * 2.3)

        # 眨眼
        if self._blink_anim >= 0.0:
            self._blink_anim += dt
            prog = self._blink_anim / 0.16
            if prog >= 1.0:
                self._blink_anim = -1.0
                p.blink = 0.0
                self._blink_t = random.uniform(1.4, 4.6)
            else:
                p.blink = math.sin(math.pi * prog)
        elif self.state not in ("sleep", "pat"):
            self._blink_t -= dt
            if self._blink_t <= 0:
                self._blink_anim = 0.0
                if random.random() < 0.12:
                    self._blink_t = 0.22
        if self.state == "sleep":
            p.blink = 1.0
        elif self.state != "pat":
            p.blink = max(p.blink, 0.0)

        # 她在旁边就一直偏着头看她
        if self.state not in ("walk", "dance", "dizzy", "fly"):
            p.spin = self._face_her

        # 走路 / 跟随的步伐
        if self.state == "walk":
            p.walk_phase += dt * (13.0 if self.follow else 11.0)
        else:
            p.walk_phase = 0.0

        # 鳍的默认摆动
        if self.state not in ("play", "dance", "wash", "shiver", "fly",
                              "stretch", "yawn", "squeeze", "rope", "shy", "date"):
            if self.state == "walk":
                p.flipper = math.sin(p.walk_phase * 0.5) * 0.52
            elif self.state == "sleep":
                p.flipper = -0.05
            else:
                p.flipper = math.sin(self.t * 1.8) * 0.16
        if self.state == "fly":
            p.flipper = math.sin(self.t * 20.0) * 0.9

        # 眼神跟随鼠标
        hx, hy = ctx.head_center
        mx, my = ctx.mouse
        vx, vy = mx - hx, my - hy
        dist = math.hypot(vx, vy) or 1.0
        if dist > 900:
            vx, vy = 0.0, 0.0
        else:
            vx, vy = vx / dist, vy / dist
        if self.t < self._gaze_until:
            vx, vy = self._gaze
        if self.state == "sleep":
            vx, vy = 0.0, 0.15
        if self.state == "angry":
            vx, vy = -vx * 0.6, 0.2
        k = min(1.0, dt * 7.0)
        p.look = (p.look[0] + (vx - p.look[0]) * k, p.look[1] + (vy - p.look[1]) * k)

        p.eye_wide = 0.6 if self.state in ("drag", "fly", "jump") else max(
            0.0, p.eye_wide - dt * 3.0)
        if self.state == "squeeze":
            p.eye_wide = 0.85

        # 摸头结束，脑袋自己摆正
        if self.state != "pat":
            p.roll *= max(0.0, 1.0 - dt * 6.0)

        # 脸红慢慢退
        if self.state not in ("shy", "date"):
            p.blush = max(0.0, p.blush - dt * 1.5)

        # 绳子只在跳绳时存在（用 None 判断，0 弧度也是一帧合法相位）
        if self.state != "rope":
            p.rope = None

        if self.state not in ("eat", "play", "pat", "shiver", "dizzy",
                              "stretch", "burp", "yawn", "squeeze", "rope", "shy", "date"):
            p.mouth_open = max(0.0, p.mouth_open - dt * 3.0)
        if self.state == "drag":
            p.mouth_open = max(p.mouth_open, 0.4)
        if self.state == "fly":
            p.mouth_open = 0.8

        # 抖动归零（各状态自己会重新赋值）
        if self.state not in ("shiver", "angry", "squeeze", "burp", "sulk"):
            p.jitter = 0.0

        if self._land_bounce >= 0.0:
            self._land_bounce += dt
            if self._land_bounce < 0.28:
                p.offset_y = -6.0 * math.sin(math.pi * self._land_bounce / 0.28)
            else:
                self._land_bounce = -1.0

    # ---------------------------------------------------------------- 自主行为
    def _auto_behaviour(self, dt: float, ctx: Ctx) -> None:
        # 整点报时：换小时就说一句，睡觉/被拎着的时候不烦人
        hour = time.localtime().tm_hour
        if hour != self._last_hour:
            self._last_hour = hour
            if self.state not in ("sleep", "drag", "fly", "dizzy"):
                self.say("hour", 3.0)

        # 45 分钟没人理：提醒站起来动一动
        if (self.state in ("idle", "walk") and self.t - self._last_user > 45 * 60
                and self.t - self._last_sit_warn > 60 * 60):
            self._last_sit_warn = self.t
            self.say("sit", 3.4)
            self._enter("stretch", 1.1)

        if self.stats.energy <= 8 and self.state not in ("sleep", "drag", "fly", "dizzy", "angry"):
            self.sleep()
            return

        if self.follow and self.state in ("idle", "walk") and not self._dragging_like():
            wx, wy, ww, wh = ctx.window
            if abs(ctx.mouse[0] - (wx + ww / 2.0)) > 80 * ctx.scale:
                if self.state != "walk":
                    self._walk_dir = 1 if ctx.mouse[0] > wx else -1
                    self.pose.facing = self._walk_dir
                    self._enter("walk", 0.0)
                    self._walk_left = 1e9
                return

        if self.state == "idle":
            self._next_action -= dt
            if self._next_action <= 0:
                self._next_action = random.uniform(3.0, 7.5)
                if (self.auto_move and not self.partner_here
                        and self.stats.energy > 18 and random.random() < 0.55):
                    self._start_walk(ctx)
                elif random.random() < 0.25:
                    self._gaze = (random.uniform(-1, 1), random.uniform(-0.4, 0.6))
                    self._gaze_until = self.t + random.uniform(0.8, 2.0)
                elif self.stats.mood > 60 and self.stats.energy > 45 and random.random() < 0.12:
                    self.jump_rope(random.uniform(2.6, 3.8))
                elif self.stats.energy < 32 and random.random() < 0.35:
                    self._enter("yawn", 1.3)
                    self.say("yawn", 2.4)
                elif random.random() < 0.15:
                    self._enter("jump", JUMP_TIME * 0.7)
                elif random.random() < 0.06:
                    self.dance()

            self._next_idle_line -= dt
            if self._next_idle_line <= 0:
                self._next_idle_line = random.uniform(45.0, 95.0)
                if self.partner_here:
                    self.say(random.choice(("gf_near", "gf_love", "gf_woo")), 2.6)
                elif (self.stats.confessed and not self.partner_here
                        and random.random() < 0.35):
                    self.say("gf_love_idle", 2.6)
                elif self.t - self._last_pat > 30:
                    self.say("alone", 2.4)

            self._next_hungry -= dt
            if self._next_hungry <= 0:
                self._next_hungry = 70.0
                if self.stats.satiety < 25:
                    self.say("hungry", 2.6)
        else:
            self._next_action = max(self._next_action, 1.0)

    def _dragging_like(self) -> bool:
        return self.state in ("drag", "fly")

    def _start_walk(self, ctx: Ctx) -> None:
        wx, wy, ww, wh = ctx.window
        left, top, right, bottom = ctx.work
        room_right = (right - ww) - wx
        room_left = wx - left
        if room_right < 30 and room_left < 30:
            return
        if room_right < 30:
            self._walk_dir = -1
        elif room_left < 30:
            self._walk_dir = 1
        else:
            self._walk_dir = 1 if random.random() < 0.5 else -1
        self.pose.facing = self._walk_dir
        span = room_right if self._walk_dir > 0 else room_left
        self._walk_left = random.uniform(0.35, 1.0) * min(span, 320.0 * ctx.scale)
        if self._walk_left < 20:
            self._walk_left = 20
        self._enter("walk", 0.0)

    # ---------------------------------------------------------------- 粒子
    def _burst(self, kind: str, count: int, cx: float, cy: float, speed: float = 30.0) -> None:
        if len(self.particles) > 40:
            return
        for _ in range(count):
            ang = random.uniform(-math.pi * 0.9, -math.pi * 0.1)
            self.particles.append(Particle(
                kind=kind,
                x=cx + random.uniform(-18, 18),
                y=cy + random.uniform(-8, 8),
                vx=math.cos(ang) * speed * random.uniform(0.3, 0.9),
                vy=math.sin(ang) * speed * random.uniform(0.4, 1.0),
                life=1.0,
                decay=random.uniform(0.7, 1.2),
            ))

    def _update_particles(self, dt: float) -> None:
        alive = []
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            if p.kind in ("heart", "star", "note", "bubble"):
                p.vy -= 26.0 * dt          # 整体往上飘
            p.life -= p.decay * dt
            if p.life > 0:
                alive.append(p)
        self.particles = alive[:60]

    # ---------------------------------------------------------------- 经验
    def _gain_exp(self, amount: int) -> None:
        if self.stats.add_exp(amount):
            self.say("levelup", 3.0)
            self._burst("star", 7, 110, 78, 40)
            self._enter("play", 1.2)
