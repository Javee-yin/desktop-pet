"""抓取桌宠窗口的位图并存成 PNG（用于开发时目视检查画面）。

不依赖 Pillow / Ghostscript：用 GDI 的 PrintWindow 把窗口画到内存位图，
再手写一个最小 PNG 编码器落盘。
"""
from __future__ import annotations

import ctypes
import os
import struct
import sys
import zlib
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def list_windows(pid: int):
    found = []
    proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _lparam):
        wpid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
        if wpid.value == pid and user32.IsWindowVisible(hwnd):
            rect = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            length = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(length + 2)
            user32.GetWindowTextW(hwnd, buf, length + 2)
            cls = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, cls, 256)
            found.append((hwnd, buf.value, cls.value,
                          rect.right - rect.left, rect.bottom - rect.top))
        return True

    user32.EnumWindows(proc_type(cb), 0)
    return found


def capture(hwnd, width, height):
    hdc_screen = user32.GetDC(0)
    hdc = gdi32.CreateCompatibleDC(hdc_screen)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = width
    bmi.bmiHeader.biHeight = -height          # 负数 = 自上而下
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0           # BI_RGB

    bits = ctypes.c_void_p()
    hbmp = gdi32.CreateDIBSection(hdc_screen, ctypes.byref(bmi), 0,
                                  ctypes.byref(bits), None, 0)
    gdi32.SelectObject(hdc, hbmp)
    # PW_RENDERFULLCONTENT = 2，能抓到分层/透明窗口的内容
    ok = user32.PrintWindow(hwnd, hdc, 2)
    size = width * height * 4
    data = ctypes.string_at(bits, size)

    gdi32.DeleteObject(hbmp)
    gdi32.DeleteDC(hdc)
    user32.ReleaseDC(0, hdc_screen)
    return ok, data


def write_png(path: str, width: int, height: int, bgra: bytes) -> None:
    rows = []
    for y in range(height):
        base = y * width * 4
        row = bytearray(b"\x00")
        for x in range(width):
            i = base + x * 4
            b, g, r = bgra[i], bgra[i + 1], bgra[i + 2]
            row += bytes((r, g, b))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + tag + payload +
                struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", ihdr))
        fh.write(chunk(b"IDAT", zlib.compress(raw, 6)))
        fh.write(chunk(b"IEND", b""))


def main() -> int:
    # 必须自己也 DPI 感知，否则 GetWindowRect 拿到的是被缩放过的逻辑坐标
    try:
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            user32.SetProcessDPIAware()

    target_pid = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    out = sys.argv[2] if len(sys.argv) > 2 else "preview.png"

    pids = [target_pid] if target_pid else []
    if not pids:
        import subprocess
        out_txt = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process pythonw -ErrorAction SilentlyContinue | ForEach-Object { $_.Id }"],
            capture_output=True, text=True).stdout
        pids = [int(x) for x in out_txt.split() if x.isdigit()]
    if not pids:
        print("没有找到运行中的 pythonw 进程")
        return 2

    for pid in pids:
        for hwnd, title, cls, w, h in list_windows(pid):
            if w < 40 or h < 40:
                continue
            print(f"pid={pid} hwnd={hwnd} class={cls} title={title!r} size={w}x{h}")
            ok, data = capture(hwnd, w, h)
            write_png(out, w, h, data)
            print("PrintWindow:", bool(ok), "->", os.path.abspath(out))
            return 0
    print("没有找到合适的窗口")
    return 3


if __name__ == "__main__":
    sys.exit(main())
