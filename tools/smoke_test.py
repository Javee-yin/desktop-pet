"""冒烟测试：企鹅版全流程 —— 初始化、九种互动、甩飞物理、跟随、存档、缩放。

用法： python tools\\smoke_test.py
"""
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk  # noqa: E402

from desktop_pet import winutil  # noqa: E402
from desktop_pet.app import App  # noqa: E402
from desktop_pet.behavior import Ctx  # noqa: E402


class FakeEvent:
    def __init__(self, x=110, y=200, x_root=None, y_root=None):
        self.x = x
        self.y = y
        self.x_root = x_root if x_root is not None else 0
        self.y_root = y_root if y_root is not None else 0


def main() -> int:
    winutil.set_dpi_awareness()
    root = tk.Tk()
    errors = []

    def report(exc_type, exc_value, exc_tb):
        errors.append("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))

    root.report_callback_exception = report

    try:
        app = App(root)
    except Exception:
        traceback.print_exc()
        return 1

    checks = []

    orig_cfg = dict(app.cfg)      # 测试会改体型等设置，结束要还原

    def check(name, cond, extra=""):
        checks.append((name, bool(cond), extra))

    def ctx(mouse=None):
        work = app.win.work_area()
        w = app.win.rect
        return Ctx(
            mouse=mouse if mouse is not None else (w[0] + 10, w[1]),
            head_center=app.win.head_center(),
            window=w, work=work,
            on_ground=abs(app.win.y - app.win.ground_y(work)) < 2,
            scale=app.scale,
        )

    def steps(n=1, mouse=None, dt=1 / 30):
        for _ in range(n):
            app.brain.update(dt, ctx(mouse))

    try:
        # 保证测试期间不因升级打断状态断言，精力充足以便跳舞/陪玩
        app.stats.level = 40
        app.stats.exp = 0
        app.stats.energy = 90.0
        app.stats.satiety = 50.0

        # 1) 点头顶 -> 摸头
        hx = int(110 * app.scale)
        hy = int((72 + 42) * app.scale)
        app._on_press(FakeEvent(x=hx, y=hy, x_root=hx, y_root=hy))
        app._on_release(FakeEvent(x=hx, y=hy, x_root=hx, y_root=hy))
        root.update()
        check("点头顶触发 pat", app.brain.state == "pat", app.brain.state)

        # 2) 双击 -> 陪玩
        time.sleep(0.4)
        app._last_click = time.time() - 0.1
        app._on_press(FakeEvent(x=hx, y=hy, x_root=hx, y_root=hy))
        app._on_release(FakeEvent(x=hx, y=hy, x_root=hx, y_root=hy))
        root.update()
        check("双击触发 play", app.brain.state == "play", app.brain.state)

        # 3) 三种食物效果不同
        app.brain._enter("idle", 0)
        app.stats.satiety = 40
        ok = app.brain.feed("fish")
        check("喂小鱼干加饱食", ok and app.stats.satiety > 60 and app.brain.state == "eat",
              f"{app.stats.satiety:.0f}/{app.brain.state}")

        app.brain._enter("idle", 0)
        app.stats.mood = 50.0
        ok = app.brain.feed("icecream")
        check("冰淇淋发冷发抖", ok and app.brain.state == "shiver" and app.stats.mood > 50,
              f"{app.brain.state}/{app.stats.mood:.0f}")

        app.brain._enter("idle", 0)
        en0 = app.stats.energy
        ok = app.brain.feed("coffee")
        check("咖啡可能量开跳", ok and app.brain.state == "dance" and app.stats.energy >= en0,
              app.brain.state)

        # 4) 跳舞 / 洗澡
        app.brain._enter("idle", 0)
        ok = app.brain.dance()
        steps(3)
        check("跳舞进入 dance 且有旋转", ok and app.brain.state == "dance" and app.brain.pose.spin > 0,
              f"{app.brain.state}/{app.brain.pose.spin:.2f}")

        app.brain._enter("idle", 0)
        app.brain.particles.clear()
        ok = app.brain.wash()
        steps(6)
        kinds = {p.kind for p in app.brain.particles}
        check("洗澡冒泡泡", ok and app.brain.state == "wash" and "bubble" in kinds, str(kinds))

        # 5) 连戳五下 -> 生气
        app.brain._enter("idle", 0)
        face0 = app.brain.pose.facing
        for _ in range(5):
            app.brain.poke()
        check("连戳五下会生气", app.brain.state == "angry" and app.brain.pose.facing != face0,
              app.brain.state)
        check("生气有怒气粒子", any(p.kind == "anger" for p in app.brain.particles))

        # 6) 慢慢放下 -> 自由落体 -> 落地
        app.brain._enter("idle", 0)
        work = app.win.work_area()
        ground = app.win.ground_y(work)
        app.win.move_to(app.win.x, max(work[1], ground - 300))
        px, py = int(app.win.x + 100), int(app.win.y + 200)
        app._on_press(FakeEvent(x=100, y=200, x_root=px, y_root=py))
        app._on_motion(FakeEvent(x=100, y=200, x_root=px + 8, y_root=py + 8))
        now = time.perf_counter()
        app._drag_track = [(now - 0.5, px, py), (now, px + 20, py + 10)]
        app._on_release(FakeEvent(x=100, y=200, x_root=px + 20, y_root=py + 10))
        check("轻放进入下落", app.brain.state == "fall", app.brain.state)

        for _ in range(400):
            if app.win.step_fall(1 / 60, ground):
                app.brain.land()
                break
        check("能够落地", abs(app.win.y - ground) < 1.5, f"y={app.win.y:.1f} ground={ground:.1f}")
        check("落地后恢复", app.brain.state in ("idle", "jump"), app.brain.state)

        # 7) 甩飞 -> 抛物线飞行 -> 停稳
        app.brain._enter("idle", 0)
        app.win.move_to(app.win.x, max(work[1], ground - 340))
        px, py = int(app.win.x + 100), int(app.win.y + 200)
        app._on_press(FakeEvent(x=100, y=200, x_root=px, y_root=py))
        app._on_motion(FakeEvent(x=100, y=200, x_root=px + 8, y_root=py + 8))
        now = time.perf_counter()
        app._drag_track = [(now - 0.1, px, py), (now, px + 260, py - 120)]
        app._on_release(FakeEvent(x=100, y=200, x_root=px + 260, y_root=py - 120))
        check("快速甩出进入 fly", app.brain.state == "fly", app.brain.state)
        check("甩飞带上了初速度", abs(app.win.vx) > 100 or abs(app.win.vy) > 100,
              f"v=({app.win.vx:.0f},{app.win.vy:.0f})")

        settled, impact = False, 0.0
        for _ in range(900):
            settled, impact = app.win.step_flight(1 / 60, work)
            if settled:
                break
        check("甩飞后能停下来", settled, f"impact={impact:.0f}")
        app.brain.land(hard=impact > 900)

        # 8) 跟随鼠标
        app.var_follow.set(True)
        app.set_follow()
        app.brain._enter("idle", 0)
        steps(4, mouse=(app.win.x + app.win.width + 500, app.win.y))
        check("跟随开关生效", app.brain.follow and app.cfg.get("follow") is True,
              f"{app.brain.follow}/{app.cfg.get('follow')}")
        check("跟着鼠标走起来", app.brain.state == "walk", app.brain.state)
        app.var_follow.set(False)
        app.set_follow()

        # 9) 睡觉 / 叫醒
        app.brain.sleep()
        check("睡眠状态", app.brain.state == "sleep")
        steps(2)
        check("睡觉闭眼", app.brain.pose.blink >= 0.99, f"{app.brain.pose.blink:.2f}")
        app.brain.on_press()
        check("点击叫醒", app.brain.state != "sleep", app.brain.state)

        # 10) 存档往返
        app.stats.name = "测试企鹅"
        app.save_state()
        from desktop_pet import config
        from desktop_pet.stats import Stats
        saved = config.load_state()
        restored = Stats.from_dict(saved.get("stats", {}))
        check("存档可读回", restored.name == "测试企鹅" and saved.get("pos") is not None)

        # 11) 跑 90 帧主循环
        app.stats.name = "豆豆"
        app.brain._enter("idle", 0)
        for _ in range(90):
            app._frame()
            root.update()
            time.sleep(0.008)
        check("主循环 90 帧无异常", not errors)

        # 11.5) 本轮新增的互动
        app.brain._enter("idle", 0)
        app.brain.squeeze_start()
        steps(4)
        check("长按进入 squeeze", app.brain.state == "squeeze" and abs(app.brain.pose.jitter) > 0.5,
              f"{app.brain.state}/{app.brain.pose.jitter:.2f}")
        app.brain.squeeze_end()
        steps(2)
        check("松手回 idle", app.brain.state == "idle", app.brain.state)

        app.brain._enter("stretch", 1.1)
        steps(7)
        check("伸懒腰抬鳍", app.brain.pose.flipper > 0.5, f"{app.brain.pose.flipper:.2f}")

        app.brain._enter("yawn", 1.3)
        steps(8)
        check("打哈欠张嘴", app.brain.pose.mouth_open > 0.3, f"{app.brain.pose.mouth_open:.2f}")

        app.brain._enter("burp", 0.8)
        steps(4)
        check("打嗝有反应", abs(app.brain.pose.jitter) > 0.2 or app.brain.pose.mouth_open > 0.3,
              f"{app.brain.pose.jitter:.2f}/{app.brain.pose.mouth_open:.2f}")

        app.brain._enter("idle", 0)
        app.brain.pat()
        hx2, hy2 = app.win.head_center()
        steps(6, mouse=(hx2 + 260, hy2))
        check("摸头时脑袋跟着手歪", abs(app.brain.pose.roll) > 0.05,
              f"roll={app.brain.pose.roll:.2f}")

        app.brain._enter("idle", 0)
        app.stats.energy = 90.0
        ok = app.brain.jump_rope()
        steps(6)
        check("跳绳能起跳", ok and app.brain.state == "rope"
              and app.brain.pose.rope is not None and app.brain.pose.offset_y < -5,
              f"{app.brain.state}/{app.brain.pose.offset_y:.1f}")
        app.brain.state_time = app.brain.state_len + 0.05
        steps(2)
        check("跳完收绳回 idle", app.brain.state == "idle" and app.brain.pose.rope is None,
              f"{app.brain.state}/{app.brain.pose.rope}")

        s0 = float(app.cfg.get("scale", 1.0))
        ev = FakeEvent()
        ev.delta = 120
        app._wheel_t = 0.0
        app._on_wheel(ev)
        root.update()
        s1 = float(app.cfg.get("scale", 1.0))
        check("滚轮放大体型", s1 > s0, f"{s0} -> {s1}")
        app.set_scale(s0)                    # 立刻还原，别把用户体型写坏
        root.update()

        # 12) 缩放重建
        app.set_scale(1.25)
        root.update()
        check("缩放重建", abs(app.scale - 1.25 * app._dpi_factor()) < 0.01, f"{app.scale:.2f}")
        app.set_scale(1.0)
        root.update()
        for _ in range(10):
            app._frame()
            root.update()

        # 13) 恋爱：女朋友自己来，他自己追
        st = app.stats
        love0, conf0, loved0 = st.love, st.confessed, st.loved_at
        gf = app.partner
        app.open_panel()
        root.update()

        st.love = 40.0
        st.confessed = False
        gf.dismiss()                      # 前面改体型时她可能已经开始走过来
        gf.next_visit = 1e9
        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        ok = gf.summon()
        steps(2)
        check("她能自己走过来", ok and gf.here, f"{ok}/{gf.state}")
        check("她来了他会脸红", app.brain.state == "shy" and app.brain.pose.blush > 0.2,
              f"{app.brain.state}/{app.brain.pose.blush:.2f}")
        check("她来了心动值涨", st.love > 41.5, f"{st.love:.1f}")

        # 站定后他自己凑上去示好
        gf.win.move_to(gf.target_x, gf.win.y)
        gf.state, gf.stay_left = "stay", 90.0
        app.brain.girl_settled()
        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        app.brain._romance_cool = 0.0
        app.brain.tick_love(1 / 30, gf)
        steps(2)
        check("他会自己示好", app.brain.state in ("shy", "jump", "date") and st.love > 42.5,
              f"{app.brain.state}/{st.love:.1f}")

        # 心动值够了就自己表白
        st.love = 72.0
        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        app.brain._romance_cool = 0.0
        app.brain.tick_love(1 / 30, gf)
        steps(2)
        check("心动够了他自己表白", st.confessed and app.brain.state == "shy",
              f"{st.confessed}/{app.brain.state}")
        check("表白后她会脸红", gf.blush > 0.5, f"{gf.blush:.2f}")
        check("表白后是恋人", st.love_stage() in ("在一起了", "热恋中"), st.love_stage())

        # 待够了自己走
        gf.stay_left = 0.0
        gf.update(1 / 30)
        check("待够了她会走", gf.state == "leaving", gf.state)
        gf.win.move_to(gf.target_x, gf.win.y)
        gf.update(1 / 30)
        check("走出屏幕就藏起来", gf.state == "away", gf.state)

        # 面板
        app.panel.refresh()
        root.update()
        check("面板显示心动值", " · " in app.panel.love_lbl.cget("text"),
              app.panel.love_lbl.cget("text"))
        check("面板有叫她来的按钮", app.panel.confess_btn.cget("text") == "恋爱小记",
              app.panel.confess_btn.cget("text"))

        gf.dismiss()
        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        app.brain.pose.blush = 0.0
        st.love, st.confessed, st.loved_at = love0, conf0, loved0

        # 还原用户设置（set_scale 会写回 config.json）
        app.cfg.clear()
        app.cfg.update(orig_cfg)
        from desktop_pet import config as _cfg
        _cfg.save_config(app.cfg)
        app.set_scale(float(orig_cfg.get("scale", 1.0)))
        root.update()
    except Exception:
        traceback.print_exc()
        return 1

    print()
    failed = 0
    for name, ok, extra in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {extra if not ok else ''}".rstrip())
        failed += 0 if ok else 1
    if errors:
        print("\n回调异常：")
        for e in errors:
            print(e)
        failed += 1

    root.after(50, root.destroy)
    root.mainloop()
    print("\nRESULT:", "SMOKE_OK" if failed == 0 else f"{failed} 项失败")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
