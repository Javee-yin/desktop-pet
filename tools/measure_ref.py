"""把用户给的参考图量一遍：解出 PNG，逐行/逐列找出围巾（红色）的轮廓，
换算到 220x281 的设计坐标系里，方便照着实测轮廓重画。

用法：python -u tools/measure_ref.py [参考图.png]
"""
from __future__ import annotations

import struct
import sys
import zlib


def read_png(path: str):
    with open(path, "rb") as fp:
        data = fp.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "不是 PNG"
    pos = 8
    width = height = 0
    bitdepth = colortype = 0
    idat = bytearray()
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bitdepth, colortype = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
    assert bitdepth == 8, f"只支持 8bit，当前 {bitdepth}"
    channels = {2: 3, 6: 4, 0: 1, 4: 2}[colortype]
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    out = bytearray(width * height * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif f == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        o = y * width * 3
        for x in range(width):
            s = x * channels
            out[o + x * 3] = line[s]
            out[o + x * 3 + 1] = line[s + 1] if channels >= 3 else line[s]
            out[o + x * 3 + 2] = line[s + 2] if channels >= 3 else line[s]
        prev = line
    return width, height, bytes(out)


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else \
        r"C:\Users\86255\AppData\Local\Doubao\User Data\ClipboardTemp\fe176fa8-b8e2-4f89-8cc5-64b39f801f76.png"
    w, h, px = read_png(path)
    print(f"size {w}x{h}")

    def rgb(x, y):
        o = (y * w + x) * 3
        return px[o], px[o + 1], px[o + 2]

    def is_red(x, y):
        r, g, b = rgb(x, y)
        return r > 140 and g < 110 and b < 110

    def is_dark(x, y):
        r, g, b = rgb(x, y)
        return r < 90 and g < 90 and b < 95

    # 左半只企鹅
    x_max = w // 2
    ys = [y for y in range(h) if any(not (rgb(x, y)[0] > 240 and rgb(x, y)[1] > 240 and rgb(x, y)[2] > 240)
                                     for x in range(0, x_max, 2))]
    xs = [x for x in range(0, x_max) if any(not (rgb(x, y)[0] > 240 and rgb(x, y)[1] > 240 and rgb(x, y)[2] > 240)
                                            for y in range(0, h, 2))]
    print("figure bbox", min(xs), max(xs), min(ys), max(ys))

    red_ys = [y for y in range(h) if any(is_red(x, y) for x in range(0, x_max))]
    red_xs = [x for x in range(0, x_max) if any(is_red(x, y) for y in range(h))]
    print("scarf bbox", min(red_xs), max(red_xs), min(red_ys), max(red_ys))

    print("\n# 逐行扫围巾的左右边界 + 该行红色像素数")
    for y in range(min(red_ys), max(red_ys) + 1, 8):
        row = [x for x in range(0, x_max) if is_red(x, y)]
        if row:
            print(f"y={y:4d} x={min(row):4d}..{max(row):4d} n={len(row):4d}")

    print("\n# 逐列扫红色像素的上下边界（每 12 列）")
    for x in range(min(red_xs), max(red_xs) + 1, 12):
        col = [y for y in range(h) if is_red(x, y)]
        if col:
            print(f"x={x:4d} y={min(col):4d}..{max(col):4d} n={len(col):4d}")

    print("\n# 每 40 行：整只企鹅的左右边缘（黑色轮廓）")
    for y in range(min(ys), max(ys) + 1, 40):
        row = [x for x in range(0, x_max) if is_dark(x, y) or is_red(x, y)]
        if row:
            print(f"y={y:4d} body x={min(row):4d}..{max(row):4d}")


if __name__ == "__main__":
    main()
