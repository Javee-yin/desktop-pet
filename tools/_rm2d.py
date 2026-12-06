"""删除矢量 2D 形象，只保留 3D 一条渲染路径。"""
import ast
import io
import re

ROOT = r"D:\doubao\desktop-pet\desktop_pet"
ap = []


def load(name):
    return io.open(ROOT + "\\" + name, encoding="utf-8").read()


def save(name, s):
    ast.parse(s)
    io.open(ROOT + "\\" + name, "w", encoding="utf-8", newline="\n").write(s)


# ---------------------------------------------------------------- renderer.py
s = load("renderer.py")

# 1) 头部文档
old_doc = s[:s.index('from __future__')]
new_doc = '''"""绘制层：QQ 企鹅（3D）。

形象由 pet3d 三维网格 + Pillow 离屏光栅化成一帧位图铺在画布底层；
气泡、粒子、Z、晕眩星、怒气符号仍然用 Canvas 图元叠在上面。
坐标写在 220×281 的设计坐标系里（顶部 42px 留给对话气泡），绘制时乘 scale。
"""
'''
s = new_doc + s[s.index('from __future__'):]

# 2) 不再有 2D 回退
old_imp = s[s.index('try:                        # 3D'):s.index('DW, DH = 220, 281')]
new_imp = '''from PIL import ImageTk

from . import pet3d as _pet3d

_MESH = _pet3d.build()      # 网格只建一次，之后每帧复用

'''
s = s.replace(old_imp, new_imp, 1)

# 3) 删掉只在 2D 里用到的轮廓常量与曲线工具
i = s.index('SILHOUETTE = [')
j = s.index('class Renderer:')
s = s[:i] + s[j:]

# 4) 构造函数 / set_3d
s = s.replace('''    def __init__(self, canvas: tk.Canvas, scale: float,
                 font_family: str = "Microsoft YaHei UI", use3d: bool = True):''',
              '''    def __init__(self, canvas: tk.Canvas, scale: float,
                 font_family: str = "Microsoft YaHei UI"):''', 1)
s = s.replace('''        self.can3d = _HAS_3D
        self.use3d = bool(use3d and _HAS_3D)
''', '', 1)
s = s.replace('''    def set_3d(self, on: bool) -> None:
        self.use3d = bool(on) and _HAS_3D

''', '', 1)

# 5) draw() 只走 3D
old_draw = s[s.index('        f = pose.facing\n        if self.use3d:'):s.index('        if float(getattr(pose, "blush", 0.0)) > 0.02:')]
new_draw = '''        f = pose.facing
        self._draw_3d(pose, clock)
'''
s = s.replace(old_draw, new_draw, 1)

# 6) 删掉四个 2D 绘制段落（身体/脸）
i = s.index('    # ------------------------------------------------------------ 身体（矢量 2D，可回退）')
j = s.index('    # ------------------------------------------------------------ 粒子')
s = s[:i] + s[j:]

# 7) 清理只给 2D 用的配色
for name in ("C_BODY", "C_BODY_EDGE", "C_BODY_HI", "C_GLOSS", "C_EYE_WHITE", "C_EYE",
             "C_BEAK", "C_BEAK_HI", "C_BEAK_DARK", "C_MOUTH", "C_FEET", "C_FEET_DARK",
             "C_SCARF", "C_SCARF_DARK", "C_SCARF_HI", "C_BELLY", "C_BELLY_SHADE"):
    s = re.sub(r"^%s = .*\n" % name, "", s, count=1, flags=re.M)

save("renderer.py", s)
ap.append("renderer.py")

# ---------------------------------------------------------------- app.py
s = load("app.py")
s = s.replace('''        self.renderer = Renderer(self.win.canvas, self.scale,
                                  use3d=bool(self.cfg.get("render3d", True)))''',
              '''        self.renderer = Renderer(self.win.canvas, self.scale)''')
s = s.replace('''        self.var_3d = tk.BooleanVar(value=bool(self.cfg.get("render3d", True)))
        self.var_3d.trace_add("write", lambda *_: self.set_render3d())
''', '', 1)
s = s.replace('''        self.var_3d.set(bool(self.cfg.get("render3d", True)))
''', '', 1)
s = s.replace('''    def set_render3d(self) -> None:
        value = bool(self.var_3d.get())
        if value == bool(self.cfg.get("render3d", True)):
            return
        self.cfg["render3d"] = value
        config.save_config(self.cfg)
        self.renderer.set_3d(value)
        self.brain.say("hello", 1.2)

''', '', 1)
assert "var_3d" not in s and "set_render3d" not in s and "use3d" not in s
save("app.py", s)
ap.append("app.py")

# ---------------------------------------------------------------- ui.py
s = load("ui.py")
s = s.replace('    menu.add_checkbutton(label="3D 立体形象", variable=app.var_3d)\n', '', 1)
assert "var_3d" not in s
save("ui.py", s)
ap.append("ui.py")

# ---------------------------------------------------------------- config.py
s = load("config.py")
s = s.replace('    "render3d": True,      # 3D 立体形象（关掉退回矢量 2D）\n', '', 1)
assert "render3d" not in s
save("config.py", s)
ap.append("config.py")

print("APPLIED " + ",".join(ap))
