import os
import sys

sys.path.insert(0, r"D:\doubao\desktop-pet")
import tkinter as tk

from desktop_pet import winutil
from desktop_pet.app import App

winutil.set_dpi_awareness()
root = tk.Tk()
app = App(root)
root.update()

app.brain.state = "idle"
app.brain.state_len = 1.0
app.brain.state_time = 0.0
app.stats.love = 40.0
app.stats.confessed = False

gf = app.partner
print("before: state=%s here=%s brain=%s time=%.1f next=%.1f" % (
    gf.state, gf.here, app.brain.state, gf.time, gf.next_visit))
r = gf.summon()
print("summon ->", r, "state=", gf.state, "here=", gf.here, "brain=", app.brain.state)

print("win", gf.win, gf.win.x if gf.win else None, gf.target_x, "side", gf.side)
gf.win.move_to(gf.target_x, gf.win.y)
gf.state = "stay"
gf.stay_left = 0.0
gf.update(1 / 30)
print("after leave start:", gf.state, gf.target_x, gf.win.x, gf.win.width, gf.side)
gf.win.move_to(gf.target_x, gf.win.y)
gf.update(1 / 30)
print("after step:", gf.state, gf.win.x)
root.destroy()
