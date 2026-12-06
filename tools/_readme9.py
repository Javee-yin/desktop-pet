import io

p = r"D:\doubao\desktop-pet\README.md"
s = io.open(p, encoding="utf-8").read()

pairs = [
    ("纯 Python + tkinter 实现，3D 立体形象用 Pillow 光栅化（没装 Pillow 会自动退回矢量 2D，照样能跑），",
     "纯 Python + tkinter 实现，形象是真 3D 网格，用 Pillow 光栅化成位图（唯一渲染路径，没有 2D 分支），"),
    ("""- **不用图片素材**：3D 网格是代码生成的（`pet3d.py` 里的 lathe/椭球/锥体），2D 回退版由 Canvas 矢量图元画出来，
  两种都任意缩放都清晰，改配色只改文件顶部常量。围巾轮廓是照参考图逐像素量出来、再换算进设计坐标的
  （`tools/trace_scarf.py`），不是手画的近似形。""",
     """- **不用图片素材**：3D 网格是代码生成的（`pet3d.py` 里的 lathe/椭球/锥体），
  任意缩放都清晰，改配色只改文件顶部常量。围巾轮廓是照参考图逐像素量出来、再换算进设计坐标的
  （`tools/trace_scarf.py`），不是手画的近似形。"""),
    ("3D 形象需要 Pillow：`pip install pillow`（不装也能跑，会自动用矢量 2D）。",
     "需要 Pillow：`pip install pillow`（形象只有 3D 一条渲染路径，缺它启动会报错）。"),
    ("│  ├─ renderer.py          绘制入口：3D 位图铺底层 + 气泡/粒子/zzz 矢量图元；含 2D 回退分支",
     "│  ├─ renderer.py          绘制入口：3D 位图铺底层 + 气泡/粒子/zzz 矢量图元"),
    ("""- **2D 回退**：`renderer._HAS_3D` 为假（没装 Pillow、或渲染抛异常）时自动走原来的 Canvas 矢量分支，
  右键菜单里的「3D 立体形象」可以随时手动切换，配置存在 `config.json` 的 `render3d`。""",
     """- **只有 3D**：原来的 Canvas 矢量形象（身体/围巾/嘴/鳍的 2D 版）已整块删除，
  渲染不再有分支，`config.json` 的 `render3d` 开关一并去掉。"""),
]

for a, b in pairs:
    assert a in s, a[:28]
    s = s.replace(a, b, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
