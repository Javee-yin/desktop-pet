import ast
import io

# ---------------- partner.py：离开判定按目标方向，而不是按她当初从哪边来
p = r"D:\doubao\desktop-pet\desktop_pet\partner.py"
s = io.open(p, encoding="utf-8").read()
old = """        elif self.state == "leaving":
            if self.side > 0:
                beyond = x > work[2]
            else:
                beyond = x + self.win.width < work[0]
            if beyond:"""
new = """        elif self.state == "leaving":
            if self.target_x > x:
                beyond = x >= self.target_x - 0.5
            else:
                beyond = x + self.win.width <= self.target_x + 0.5
            if beyond:"""
assert old in s
s = s.replace(old, new, 1)
ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# ---------------- smoke_test：先把她收走再测召唤
q = r"D:\doubao\desktop-pet\tools\smoke_test.py"
t = io.open(q, encoding="utf-8").read()
t = t.replace('        print("DBG before summon", gf.state, gf.here, app.brain.state, gf.next_visit, gf.time)\n', "")
t = t.replace('        print("DBG after summon", ok, gf.state, gf.here, app.brain.state)\n', "")
old2 = """        st.love = 40.0
        st.confessed = False
        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        ok = gf.summon()"""
new2 = """        st.love = 40.0
        st.confessed = False
        gf.dismiss()                      # 前面改体型时她可能已经开始走过来
        gf.next_visit = 1e9
        app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
        ok = gf.summon()"""
assert old2 in t
t = t.replace(old2, new2, 1)
ast.parse(t)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
