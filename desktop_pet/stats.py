"""养成数值：饱食度 / 心情 / 精力 / 经验等级 / 亲密度。

数值随真实时间衰减，关掉程序期间同样会掉（最多补算 10 小时），
这样"隔天再来看看它"才有 QQ 宠物那种牵挂感。
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

MAX_VALUE = 100.0
OFFLINE_CAP_SECONDS = 10 * 3600

# 每小时自然衰减
DECAY_PER_HOUR = {"satiety": 100 / 7.0, "mood": 100 / 9.0, "energy": 100 / 16.0}
SLEEP_RECOVER_PER_HOUR = 100 / 1.5   # 睡觉回精力：约 1.5 小时回满


def _clamp(v: float) -> float:
    return 0.0 if v < 0 else (MAX_VALUE if v > MAX_VALUE else v)


@dataclass
class Stats:
    name: str = "豆豆"
    level: int = 1
    exp: int = 0
    satiety: float = 78.0
    mood: float = 82.0
    energy: float = 80.0
    intimacy: float = 0.0
    love: float = 0.0           # 恋爱值 0~100，掉了会吃醋
    confessed: bool = False     # 会不会已经表白成功
    loved_at: float = 0.0       # 成为恋人的时间戳（0 = 还没）
    born: float = field(default_factory=time.time)
    updated: float = field(default_factory=time.time)
    play_seconds: float = 0.0

    # ------------------------------------------------------------------ 等级
    def exp_need(self) -> int:
        return 60 + (self.level - 1) * 45

    def add_exp(self, amount: int) -> bool:
        """返回是否升级（可能连升，一次性给够经验的情况很少）。"""
        leveled = False
        self.exp += int(amount)
        while self.exp >= self.exp_need():
            self.exp -= self.exp_need()
            self.level += 1
            leveled = True
        return leveled

    # ------------------------------------------------------------------ 衰减
    def update(self, dt: float, sleeping: bool) -> None:
        self.play_seconds += dt
        self.satiety = _clamp(self.satiety - DECAY_PER_HOUR["satiety"] * dt / 3600)

        mood_rate = DECAY_PER_HOUR["mood"]
        if self.satiety < 20:          # 饿着肚子情绪掉得更快
            mood_rate *= 2.2
        if self.energy < 15:
            mood_rate *= 1.5
        self.mood = _clamp(self.mood - mood_rate * dt / 3600)

        if sleeping:
            self.energy = _clamp(self.energy + SLEEP_RECOVER_PER_HOUR * dt / 3600)
        else:
            self.energy = _clamp(self.energy - DECAY_PER_HOUR["energy"] * dt / 3600)

        self.intimacy = min(9999.0, self.intimacy + dt / 3600 * 0.5)
        # 恋爱值掉得很慢（约两天掉一成），但一直不理它确实会凉
        self.love = _clamp(self.love - (100.0 / 120.0) * dt / 3600)
        self.updated = time.time()

    def apply_offline(self, seconds: float) -> None:
        seconds = max(0.0, min(seconds, OFFLINE_CAP_SECONDS))
        if seconds <= 0:
            return
        # 离线时按"没在睡觉"算，避免睡一觉回来精力爆表
        self.update(seconds, sleeping=False)

    # ------------------------------------------------------------------ 其它
    def days_together(self) -> int:
        return int((time.time() - self.born) // 86400) + 1

    def love_stage(self) -> str:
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
        return "快憋不住了"

    def love_days(self) -> int:
        if not self.loved_at:
            return 0
        return int((time.time() - self.loved_at) // 86400) + 1

    def mood_word(self) -> str:
        if self.satiety < 15:
            return "饿得发慌"
        if self.mood > 80:
            return "心情超好"
        if self.mood > 55:
            return "还不错"
        if self.mood > 30:
            return "有点无聊"
        return "闷闷不乐"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Stats":
        st = cls()
        for key, value in (data or {}).items():
            if hasattr(st, key):
                try:
                    setattr(st, key, type(getattr(st, key))(value))
                except (TypeError, ValueError):
                    pass
        return st
