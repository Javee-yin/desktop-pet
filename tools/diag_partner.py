"""诊断：她走过来之后会不会跟他走。"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk

from desktop_pet import winutil
from desktop_pet.app import App

winutil.set_dpi_awareness()
root = tk.Tk()
app = App(root)
gf = app.partner
app.brain.auto_move = False
app.brain.follow = False
app.brain.state, app.brain.state_len, app.brain.state_time = "idle", 1.0, 0.0
gf.next_visit = 1e9
gf.dismiss()
print("summon", gf.summon())
t0 = time.time()
last = -1.0
lines = []
while time.time() - t0 < 12.0:
    now = time.time() - t0
    dt = 1 / 30.0
    gf.update(dt)
    root.update()
    if now - last >= 1.0:
        last = now
        lines.append("t=%.1f state=%s her=%s target=%.1f pet=%s gap=%.1f" % (
            now, gf.state, gf.win.x if gf.win else -1, gf.target_x,
            app.win.x, (gf.win.x - app.win.x) if gf.win else 0))
    time.sleep(1 / 60.0)

# 他现在走到最左边，她应该跟过来
app.win.move_to(2, app.win.y)
for _ in range(150):
    gf.update(1 / 30.0)
    root.update()
lines.append("after pet->2: her=%.1f gap=%.1f state=%s" % (
    gf.win.x, gf.win.x - app.win.x, gf.state))

try:
    gf.dismiss()
except Exception:
    pass
root.destroy()
print("\n".join(lines))
