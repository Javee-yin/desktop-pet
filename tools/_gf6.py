"""冒烟测试：把“用户追宠物”的用例换成“它自己谈恋爱”。"""
import ast
import io

p = r"D:\doubao\desktop-pet\tools\smoke_test.py"
s = io.open(p, encoding="utf-8").read()

i = s.index("        # 13) 恋爱系统")
j = s.index("        # 还原用户设置（set_scale 会写回 config.json）")

new = '''        # 13) 恋爱：女朋友自己来，他自己追
        st = app.stats
        love0, conf0, loved0 = st.love, st.confessed, st.loved_at
        gf = app.partner
        app.open_panel()
        root.update()

        st.love = 40.0
        st.confessed = False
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
        check("他会自己示好", app.brain.state in ("shy", "jump", "date") and st.love > 43.0,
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

'''

s = s[:i] + new + s[j:]
ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
