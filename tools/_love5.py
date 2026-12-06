import ast
import io

p = r"D:\doubao\desktop-pet\tools\smoke_test.py"
s = io.open(p, encoding="utf-8").read()

OLD = """        # 还原用户设置（set_scale 会写回 config.json）"""
NEW = '''        # 13) 恋爱系统
        st = app.stats
        love0, conf0, loved0 = st.love, st.confessed, st.loved_at
        app.open_panel()
        root.update()

        st.love = 10.0
        st.confessed = False
        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        ok = app.brain.give_flower()
        steps(4)
        check("送花会脸红", ok and app.brain.state == "shy" and app.brain.pose.blush > 0.5,
              f"{app.brain.state}/{app.brain.pose.blush:.2f}")
        check("送花涨恋爱值", st.love > 17.0, f"{st.love:.1f}")

        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        st.energy = 90.0
        ok = app.brain.date()
        steps(8)
        check("约会会飘起来", ok and app.brain.state == "date"
              and abs(app.brain.pose.offset_y) > 3.0,
              f"{app.brain.state}/{app.brain.pose.offset_y:.1f}")

        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        st.love = 40.0
        ok = app.brain.confess()
        steps(3)
        check("恋爱不够会被拒", (not ok) and (not st.confessed) and app.brain.state == "sulk",
              f"{ok}/{st.confessed}/{app.brain.state}")
        check("被拒会背过身", app.brain.pose.facing == -1, app.brain.pose.facing)

        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        st.love = 80.0
        ok = app.brain.confess()
        steps(3)
        check("恋爱够了就答应", ok and st.confessed and st.love >= 88.0,
              f"{ok}/{st.confessed}/{st.love:.1f}")
        check("表白后是恋人", st.love_stage() == "恋人", st.love_stage())
        check("表白后脸红", app.brain.state == "shy" and app.brain.pose.blush > 0.5,
              f"{app.brain.state}/{app.brain.pose.blush:.2f}")
        check("不会重复表白", app.brain.confess() is False, "")

        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        app.brain._last_jealous = 0.0
        app.brain._last_user = app.brain.t - 26 * 60
        lv = st.love
        steps(3)
        check("晾久了会吃醋", app.brain.state == "sulk" and st.love < lv,
              f"{app.brain.state}/{lv:.1f}->{st.love:.1f}")
        app.brain.state_time = app.brain.state_len + 0.05
        steps(3)
        check("生完气转回正面", app.brain.pose.facing == 1, app.brain.pose.facing)

        app.panel.refresh()
        root.update()
        check("面板显示恋爱值", " · " in app.panel.love_lbl.cget("text"),
              app.panel.love_lbl.cget("text"))
        check("面板有表白按钮", app.panel.confess_btn.cget("text") == "已在一起",
              app.panel.confess_btn.cget("text"))

        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        app.brain.pose.blush = 0.0
        st.love, st.confessed, st.loved_at = love0, conf0, loved0
        app.brain._last_jealous = 0.0
        app.brain._last_user = app.brain.t

        # 还原用户设置（set_scale 会写回 config.json）'''

assert OLD in s
s = s.replace(OLD, NEW, 1)
ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
