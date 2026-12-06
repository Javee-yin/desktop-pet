import io
import re

ROOT = r"D:\doubao\desktop-pet\desktop_pet"
checks = [
    ("renderer.py", "_draw_blush"),
    ("renderer.py", "pose, \"blush\", 0.0"),
    ("ui.py", "self.love_bar"),
    ("ui.py", "action_flower"),
    ("ui.py", "action_confess"),
    ("ui.py", "self.confess_btn"),
    ("app.py", "def action_flower"),
    ("app.py", "VERSION = \"2.8.0\""),
    ("behavior.py", "def give_flower"),
    ("behavior.py", "_do_sulk"),
    ("stats.py", "def love_stage"),
]
out = []
for f, k in checks:
    s = io.open(ROOT + "\\" + f, encoding="utf-8").read()
    out.append("%-14s %-26s %s" % (f, k, "OK" if k in s else "MISS"))

# 关键点：ui 里 Bar 是否已定义、app 里 _touch_panel 是否存在
ui = io.open(ROOT + "\\ui.py", encoding="utf-8").read()
app = io.open(ROOT + "\\app.py", encoding="utf-8").read()
out.append("ui has class Bar: %s" % ("class Bar" in ui))
out.append("app has _touch_panel: %s" % ("def _touch_panel" in app))
beh = io.open(ROOT + "\\behavior.py", encoding="utf-8").read()
out.append("behavior has _burst: %s" % ("def _burst" in beh))
out.append("behavior has _spawn_acc: %s" % ("_spawn_acc" in beh))
out.append("behavior imports time: %s" % bool(re.search(r"^import time", beh, re.M)))
print("\n".join(out))
