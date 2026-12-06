"""复现：她第二次来串门时窗口是不是还藏着（withdraw 后没 deiconify）。"""
import sys
import tkinter as tk

sys.path.insert(0, r"D:\doubao\desktop-pet")

from desktop_pet import winutil
from desktop_pet.app import App

winutil.set_dpi_awareness()
root = tk.Tk()
app = App(root)
gf = app.partner
app.brain.auto_move = False
gf.next_visit = 1e9
gf.dismiss()


def step(n=1):
    for _ in range(n):
        gf.update(1 / 30.0)
        root.update()


print("visit1 summon", gf.summon())
step(300)
print("  state", gf.state, "viewable", gf.win.root.winfo_viewable())
gf.leave()
step(400)
print("after leave state", gf.state, "viewable", gf.win.root.winfo_viewable() if gf.win else "-")
print("visit2 summon", gf.summon())
step(60)
print("  state", gf.state, "viewable", gf.win.root.winfo_viewable(), "x", round(gf.win.x))
gf.dismiss()
root.destroy()
