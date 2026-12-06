"""把参考图里的围巾轮廓直接抠成多边形，输出到 220x281 的设计坐标系。
只处理左边那只（红围巾），阈值挑的是"正红"，避开橙色嘴和脚。
"""
from __future__ import annotations

import sys

sys.path.insert(0, "tools")
from measure_ref import read_png  # noqa: E402

REF = (r"C:\Users\86255\AppData\Local\Doubao\User Data\ClipboardTemp"
       r"\fe176fa8-b8e2-4f89-8cc5-64b39f801f76.png")

# 参考图 -> 设计坐标：把参考的躯干（不含脚）映射到 36..184 / 34..224
REF_BODY = (86.0, 461.0, 87.0, 620.0)
DESIGN_BODY = (36.0, 184.0, 34.0, 224.0)


def main() -> None:
    w, h, px = read_png(REF)

    def red(x, y):
        r, g, b = px[(y * w + x) * 3:(y * w + x) * 3 + 3]
        return r > 115 and g < 115 and b < 115 and r - g > 55

    x0, x1 = 80, 470
    y0, y1 = 250, 500
    sx = (DESIGN_BODY[1] - DESIGN_BODY[0]) / (REF_BODY[1] - REF_BODY[0])
    sy = (DESIGN_BODY[3] - DESIGN_BODY[2]) / (REF_BODY[3] - REF_BODY[2])

    def dx(x):
        return DESIGN_BODY[0] + (x - REF_BODY[0]) * sx

    def dy(y):
        return DESIGN_BODY[2] + (y - REF_BODY[2]) * sy

    top, bot = [], []
    for x in range(x0, x1):
        col = [y for y in range(y0, y1) if red(x, y)]
        if len(col) < 3:
            continue
        top.append((x, min(col)))
        bot.append((x, max(col)))
    # 抹掉个别的噪点（和邻居差太多就丢掉）
    def clean(seq):
        out = []
        for i, (x, y) in enumerate(seq):
            if 0 < i < len(seq) - 1 and abs(y - seq[i - 1][1]) > 40 and abs(y - seq[i + 1][1]) > 40:
                out.append((x, seq[i - 1][1]))
            else:
                out.append((x, y))
        return out

    top, bot = clean(top), clean(bot)
    step = max(1, len(top) // 70)
    top = top[::step]
    bot = bot[::step]

    pts = [(round(dx(x), 1), round(dy(y), 1)) for x, y in top]
    pts += [(round(dx(x), 1), round(dy(y), 1)) for x, y in reversed(bot)]
    print(f"# {len(pts)} 点")
    line = "    "
    for i, p in enumerate(pts):
        line += f"({p[0]}, {p[1]}), "
        if (i + 1) % 6 == 0:
            print(line)
            line = "    "
    if line.strip():
        print(line)


if __name__ == "__main__":
    main()
