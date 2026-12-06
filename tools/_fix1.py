import ast
import io

# ---------------- app.py：点击判定改到松手时做，拖拽开始即清掉双击计时
p = r"D:\doubao\desktop-pet\desktop_pet\app.py"
s = io.open(p, encoding="utf-8").read()

old = """        # 双击：陪它玩
        now = time.time()
        if now - self._last_click < 0.32:
            self._last_click = 0.0
            self._dragging = False
            self.brain.double_click()
            self._touch_panel()
            return
        self._last_click = now

        if self.brain.on_press():            # 睡着了先叫醒
            self._dragging = False
            return

        dx, dy = self._to_design(ev)
        if Renderer.head_hit(dx, dy):
            self._dragging = False
            self.brain.pat()
            self._touch_panel()
"""
new = """        self._consumed = False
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
"""
assert old in s
s = s.replace(old, new, 1)

old2 = """            self._drag_started = True
            self.win.vx = 0.0
            self.win.vy = 0.0
            self.brain.drag_start()"""
new2 = """            self._drag_started = True
            self._last_click = 0.0          # 拖过就不算点击，别把下一次点击当双击
            self.win.vx = 0.0
            self.win.vy = 0.0
            self.brain.drag_start()"""
assert old2 in s
s = s.replace(old2, new2, 1)

old3 = """    def _on_release(self, ev) -> None:
        if self._squeezing:"""
new3 = """    def _on_release(self, ev) -> None:
        if getattr(self, "_consumed", False):
            self._consumed = False
            return
        if self._squeezing:"""
assert old3 in s
s = s.replace(old3, new3, 1)

old4 = """        self._dragging = False
        if not self._drag_started:
            self.brain.poke()
            self._touch_panel()
            return"""
new4 = """        self._dragging = False
        if not self._drag_started:
            # 点脑袋=摸头，点身体=戳一下
            dx, dy = self._to_design(ev)
            if Renderer.head_hit(dx, dy):
                self.brain.pat()
            else:
                self.brain.poke()
            self._touch_panel()
            return"""
assert old4 in s
s = s.replace(old4, new4, 1)

old5 = """        self._squeezing = False
        self._wheel_t = 0.0"""
new5 = """        self._squeezing = False
        self._consumed = False
        self._wheel_t = 0.0"""
assert old5 in s
s = s.replace(old5, new5, 1)

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# ---------------- partner.py：往左走时用左边缘判断出屏
q = r"D:\doubao\desktop-pet\desktop_pet\partner.py"
t = io.open(q, encoding="utf-8").read()
old6 = """            if self.leave_dir > 0:
                beyond = x >= self.target_x - 0.5
            else:
                beyond = x + self.win.width <= self.target_x + 0.5"""
new6 = """            if self.leave_dir > 0:
                beyond = x >= self.target_x - 0.5
            else:
                beyond = x <= self.target_x + 0.5"""
assert old6 in t
t = t.replace(old6, new6, 1)
ast.parse(t)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
