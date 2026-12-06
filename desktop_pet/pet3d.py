"""3D 企鹅：真三维网格 + 平滑光照 + 2 倍超采样，用 Pillow 光栅化。

坐标约定（和二维版同一套设计坐标，画布 220×281）：
    原点 = 本体中心，落在画布 (110, 171)；x 向右、y 向下、z 朝观众，1 单位 = 1 设计像素。

每帧流程：顶点旋转 + 透视投影 → 背面剔除 → 按深度排序（画家算法）→ 逐面平滑打光填色
→ 只在宠物包围盒里画 → 降采样 → 铺到抠色键背景上。
"""
from __future__ import annotations

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

CX, CY = 110.0, 171.0
RX, RY, RZ = 74.0, 95.0, 70.0
CAM = 1500.0
SEGS = 50

C_BODY = (48, 53, 66)
C_FLIPPER = (44, 49, 62)
C_BELLY = (252, 253, 255)
C_BEAK = (255, 170, 38)
C_BEAK_DK = (226, 130, 12)
C_FEET = (255, 158, 28)
C_SCARF = (225, 52, 38)
C_SCARF_DK = (168, 24, 14)
C_EYE_W = (255, 255, 255)
C_EYE = (18, 20, 30)
C_EYE_RIM = (34, 38, 52)
OUTLINE = (17, 18, 26, 255)   # 轮廓描边色

LIGHT = (-0.40, -0.54, 0.74)
_n = math.sqrt(sum(v * v for v in LIGHT))
LIGHT = tuple(v / _n for v in LIGHT)
HALF = (LIGHT[0], LIGHT[1], LIGHT[2] + 1.0)
_n = math.sqrt(sum(v * v for v in HALF))
HALF = tuple(v / _n for v in HALF)

# 身体侧影：yy 从 -1（头顶）到 +1（屁股），rr 是该高度的半径比例
_PROFILE = [
    (-1.000, 0.030), (-0.975, 0.215), (-0.940, 0.365), (-0.895, 0.495), (-0.840, 0.605),
    (-0.775, 0.700), (-0.700, 0.780), (-0.615, 0.848), (-0.520, 0.902), (-0.415, 0.944),
    (-0.300, 0.975), (-0.180, 0.993), (-0.060, 1.000), (0.060, 1.000), (0.180, 0.992),
    (0.300, 0.977), (0.415, 0.952), (0.525, 0.918), (0.628, 0.874), (0.720, 0.820),
    (0.802, 0.754), (0.872, 0.672), (0.928, 0.572), (0.968, 0.450), (0.992, 0.300),
    (1.000, 0.030),
]
RINGS = 36

EYE_X, EYE_Y = 25.0, -46.0
EYE_RX, EYE_RY = 18.5, 22.0
BEAK_CY, BEAK_AX, BEAK_AY = -25.0, 38.0, 13.0
BEAK_OUT = 21.0
SCARF_TOP, SCARF_BOT = -13.0, 19.0
BELLY_CY, BELLY_RX, BELLY_RY = 55.0, 53.0, 33.0

# 鳍的侧影：上端挂在肩膀，下端收成圆角
FLIP_PROF = [(-1.00, 0.58), (-0.82, 0.88), (-0.52, 1.00), (-0.18, 0.99), (0.16, 0.90),
             (0.46, 0.76), (0.70, 0.58), (0.88, 0.34), (1.00, 0.09)]


def _raw_r(yy: float) -> float:
    if yy <= _PROFILE[0][0]:
        return _PROFILE[0][1]
    lo = _PROFILE[0]
    for hi in _PROFILE[1:]:
        if hi[0] >= yy:
            span = hi[0] - lo[0]
            t = (yy - lo[0]) / span if span > 1e-9 else 0.0
            return lo[1] + (hi[1] - lo[1]) * t
        lo = hi
    return _PROFILE[-1][1]


PROFILE = [(-1.0 + 2.0 * i / (RINGS - 1), _raw_r(-1.0 + 2.0 * i / (RINGS - 1)))
           for i in range(RINGS)]


def _surf_z(x: float, y: float) -> float:
    """正面 (x, y) 处的身体表面 z，用来把五官和围巾贴上去。"""
    yy = max(-0.995, min(0.995, y / RY))
    rr = _raw_r(yy)
    ax = RX * rr
    az = RZ * rr
    if ax <= 1e-6:
        return 0.0
    return az * math.sqrt(max(0.0, 1.0 - min(1.0, (x / ax) ** 2)))


def surf_normal(x: float, y: float, z: float) -> tuple[float, float, float]:
    nx = x / (RX * RX)
    ny = y / (RY * RY)
    nz = z / (RZ * RZ)
    ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / ln, ny / ln, nz / ln


class Mesh:
    __slots__ = ("verts", "faces", "norms", "foot_side", "flip_side")

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[tuple[int, ...], str, bool]] = []
        self.norms: list[tuple[float, float, float]] = []
        self.foot_side: list[int] = []      # 每只脚属于哪个顶点：-1 左 / +1 右 / 0 不是脚
        self.flip_side: list[int] = []      # 每片鳍属于哪个顶点（同上）

    def face(self, pts, mat: str, two_sided: bool = False) -> None:
        i = len(self.verts)
        self.verts.extend(pts)
        self.faces.append((tuple(range(i, i + len(pts))), mat, two_sided))

    def merge(self, other: "Mesh") -> None:
        off = len(self.verts)
        self.verts.extend(other.verts)
        for idxs, mat, two in other.faces:
            self.faces.append((tuple(i + off for i in idxs), mat, two))

    def smooth(self) -> None:
        acc = [[0.0, 0.0, 0.0] for _ in self.verts]
        for idxs, _mat, _two in self.faces:
            ax, ay, az = self.verts[idxs[0]]
            ux = self.verts[idxs[1]][0] - ax
            uy = self.verts[idxs[1]][1] - ay
            uz = self.verts[idxs[1]][2] - az
            vx = self.verts[idxs[2]][0] - ax
            vy = self.verts[idxs[2]][1] - ay
            vz = self.verts[idxs[2]][2] - az
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            for i in idxs:
                d = acc[i]
                d[0] += nx
                d[1] += ny
                d[2] += nz
        out = []
        for x, y, z in acc:
            ln = math.sqrt(x * x + y * y + z * z) or 1.0
            out.append((x / ln, y / ln, z / ln))
        self.norms = out


def _lathe(mesh: Mesh, prof, rx, ry, rz, mat, cx=0.0, cy=0.0, cz=0.0, segs: int = SEGS) -> None:
    base = len(mesh.verts)
    for yy, rr in prof:
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            mesh.verts.append((cx + rr * rx * math.sin(a), cy + yy * ry, cz + rr * rz * math.cos(a)))
    for i in range(len(prof) - 1):
        for j in range(segs):
            j2 = (j + 1) % segs
            mesh.faces.append(((base + i * segs + j, base + i * segs + j2,
                                base + (i + 1) * segs + j2, base + (i + 1) * segs + j), mat, False))


def _ball(n: int = 8) -> list[tuple[float, float]]:
    return [(math.cos(math.pi * i / n), max(0.05, math.sin(math.pi * i / n)))
            for i in range(n + 1)]


def _xform(pts, tx, ty, tz, rot_z=0.0, rot_x=0.0):
    cz, sz = math.cos(rot_z), math.sin(rot_z)
    cx, sx = math.cos(rot_x), math.sin(rot_x)
    out = []
    for x, y, z in pts:
        y, z = y * cx - z * sx, y * sx + z * cx
        x, y = x * cz - y * sz, x * sz + y * cz
        out.append((x + tx, y + ty, z + tz))
    return out


def _part(prof, segs, rx, ry, rz, mat, tx, ty, tz, rot_z=0.0, rot_x=0.0) -> Mesh:
    m = Mesh()
    _lathe(m, prof, rx, ry, rz, mat, segs=segs)
    m.verts = _xform(m.verts, tx, ty, tz, rot_z, rot_x)
    return m


def _belly(mesh: Mesh, n: int = 54, m: int = 6) -> None:
    """贴身体表面的白肚皮：极坐标切片，边缘是真正的椭圆，不会出锯齿台阶。"""
    cx, cy = 0.0, BELLY_CY
    base = len(mesh.verts)
    mesh.verts.append((cx, cy, _surf_z(cx, cy) + 1.5))
    for k in range(1, m + 1):
        f = k / m
        for t in range(n):
            a = 2.0 * math.pi * t / n
            x = cx + math.cos(a) * BELLY_RX * f
            y = cy + math.sin(a) * BELLY_RY * f
            mesh.verts.append((x, y, _surf_z(x, y) + 1.6))
    for t in range(n):
        mesh.faces.append(((base, base + 1 + t, base + 1 + (t + 1) % n), "belly", False))
    for k in range(m - 1):
        a0 = base + 1 + k * n
        a1 = a0 + n
        for t in range(n):
            t2 = (t + 1) % n
            mesh.faces.append(((a0 + t, a1 + t, a1 + t2, a0 + t2), "belly", False))


def build() -> Mesh:
    mesh = Mesh()
    _lathe(mesh, PROFILE, RX, RY, RZ, "body")
    _belly(mesh)

    # 脚：两只扁椭圆，从肚子底下往前探出来
    mesh.foot_side = [0] * len(mesh.verts)
    for side in (-1, 1):
        n0 = len(mesh.verts)
        mesh.merge(_part(_ball(7), 18, 27.0, 13.0, 25.0, "feet",
                         side * 25.0, 88.0, 32.0, rot_z=side * -0.13))
        mesh.foot_side.extend([side] * (len(mesh.verts) - n0))

    # 短鳍：贴在身体两侧，上端挂肩膀、下端收圆
    mesh.flip_side = [0] * len(mesh.verts)
    for side in (-1, 1):
        n0 = len(mesh.verts)
        mesh.merge(_part(FLIP_PROF, 22, 8.0, 27.0, 14.0,
                         "flipper_l" if side < 0 else "flipper_r",
                         side * 75.0, 14.0, -3.0, rot_z=side * -0.22, rot_x=0.10))
        mesh.flip_side.extend([side] * (len(mesh.verts) - n0))

    # 围巾：绕脖子一圈的厚布带，前侧略微往下垂
    segs = 36
    rings = []
    for y, bulge, sag in ((SCARF_TOP, 1.052, 4.2), (SCARF_TOP + 9.5, 1.075, 5.6),
                          (SCARF_BOT - 9.0, 1.070, 6.6), (SCARF_BOT, 1.050, 7.2)):
        rings.append((y, _raw_r(y / RY) * bulge, sag))
    base = len(mesh.verts)
    for y, rr, sag in rings:
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            mesh.verts.append((rr * RX * math.sin(a), y + sag * math.cos(a), rr * RZ * math.cos(a)))
    for i in range(len(rings) - 1):
        for j in range(segs):
            j2 = (j + 1) % segs
            a = base + i * segs + j
            b = base + i * segs + j2
            c = base + (i + 1) * segs + j2
            d = base + (i + 1) * segs + j
            mat = "scarf_dk" if i == 2 else "scarf"
            mesh.faces.append(((a, b, c, d), mat, False))

    # 围巾结：前左一小坨，围巾才像系起来的
    knot_x, knot_y = -33.0, 1.0
    mesh.merge(_part(_ball(6), 12, 11.5, 10.0, 9.5, "scarf_knot",
                     knot_x, knot_y, _surf_z(knot_x, knot_y) + 8.0, rot_z=0.35))

    # 围巾垂下来的一截：从结底下挂到肚子前面，越往下越窄
    rows = 8
    prev = None
    for k in range(rows):
        t = k / (rows - 1)
        y = SCARF_BOT - 3.0 + 46.0 * t
        wl = 46.0 - 21.0 * t + 3.2 * math.sin(t * 2.6)
        wr = 19.0 - 12.5 * t + 2.0 * math.sin(t * 2.6 + 0.5)
        if k == rows - 1:
            wl = wr = 0.5 * (wl + wr)
        yz = min(y, 84.0)
        zl = _surf_z(-wl, yz) + 9.5 + 1.2 * t
        zr = _surf_z(-wr, yz) + 9.5 + 1.2 * t
        cur = ((-wl, y, zl), (-wr, y + 0.8, zr))
        if prev is not None:
            mesh.face([prev[0], prev[1], cur[1], cur[0]], "scarf_flap", two_sided=True)
        prev = cur

    # 嘴：从脸上探出来的锥体
    n = 16
    ring = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        x = math.cos(a) * BEAK_AX
        y = BEAK_CY + math.sin(a) * BEAK_AY
        ring.append((x, y, _surf_z(x, y) - 2.0))
    rb = len(mesh.verts)
    mesh.verts.extend(ring)
    ai = rb + n
    mesh.verts.append((0.0, BEAK_CY + 10.0, _surf_z(0.0, BEAK_CY) + BEAK_OUT))
    for i in range(n):
        mesh.faces.append(((rb + i, rb + (i + 1) % n, ai), "beak", False))

    if len(mesh.foot_side) < len(mesh.verts):
        mesh.foot_side.extend([0] * (len(mesh.verts) - len(mesh.foot_side)))
    if len(mesh.flip_side) < len(mesh.verts):
        mesh.flip_side.extend([0] * (len(mesh.verts) - len(mesh.flip_side)))
    mesh.smooth()
    return mesh


def build_female() -> Mesh:
    """他女朋友：同款身体，头顶多一个蝴蝶结。"""
    src = build()
    mesh = Mesh()
    mesh.merge(src)
    # merge 只搬顶点和面，脚 / 鳍的标记必须单独带过来，否则她走路不抬脚、鳍也不摆
    mesh.foot_side = list(src.foot_side)
    mesh.flip_side = list(src.flip_side)
    bx, by = -28.0, -80.0
    bz = _surf_z(bx, by) + 1.5
    # 两个结耳 + 中间一个小结
    for dx in (-16.0, 16.0):
        mesh.merge(_part(_ball(6), 12, 18.0, 12.0, 6.0, "bow",
                         bx + dx, by, bz + dx * 0.10, rot_z=dx * 0.045))
    mesh.merge(_part(_ball(5), 10, 7.5, 7.5, 7.5, "bow", bx, by, bz + 2.5))
    if len(mesh.foot_side) < len(mesh.verts):
        mesh.foot_side.extend([0] * (len(mesh.verts) - len(mesh.foot_side)))
    if len(mesh.flip_side) < len(mesh.verts):
        mesh.flip_side.extend([0] * (len(mesh.verts) - len(mesh.flip_side)))
    mesh.smooth()
    return mesh


# ---------------------------------------------------------------- 渲染
BASE = {
    "body": C_BODY, "belly": C_BELLY, "beak": C_BEAK, "beak_dk": C_BEAK_DK,
    "feet": C_FEET, "scarf": C_SCARF, "scarf_dk": C_SCARF_DK,
    "scarf_flap": C_SCARF, "scarf_knot": C_SCARF_DK, "flipper": C_FLIPPER,
    "flipper_l": C_FLIPPER, "flipper_r": C_FLIPPER,
}
# 女朋友：同款身体，粉围巾 + 粉蝴蝶结
FEMALE = dict(BASE)
FEMALE.update({
    "body": (54, 58, 74), "flipper": (50, 54, 70),
    "flipper_l": (50, 54, 70), "flipper_r": (50, 54, 70),
    "scarf": (247, 116, 150), "scarf_flap": (247, 116, 150),
    "scarf_dk": (198, 70, 104), "scarf_knot": (198, 70, 104),
    "bow": (255, 86, 132),
})

AMBIENT = {"belly": (0.70, 0.42), "feet": (0.46, 0.62), "beak": (0.50, 0.60),
           "flipper_l": (0.34, 0.60), "flipper_r": (0.34, 0.60)}
# 高光/边缘光强度系数：白肚皮上打高光会变成一圈圈亮纹，直接关掉
SPEC = {"belly": 0.0, "feet": 0.45, "beak": 0.55, "scarf": 0.8, "scarf_dk": 0.8,
        "flipper_l": 0.3, "flipper_r": 0.3,
        "scarf_flap": 0.0, "scarf_lt": 0.8, "bow": 0.5}
# 白肚皮和身体表面几乎重合，排序时给它一点“永远在前”的优先级
SORT_BIAS = {"belly": 6.0, "scarf": 9.0, "scarf_dk": 9.0,
             "scarf_knot": 13.0, "scarf_flap": 20.0}


def _shade(mat, base, nx, ny, nz):
    amb, dif = AMBIENT.get(mat, (0.42, 0.68))
    ks = SPEC.get(mat, 1.0)
    d = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    if d < 0.0:
        d = 0.0
    sp = nx * HALF[0] + ny * HALF[1] + nz * HALF[2]
    sp = 0.0 if sp < 0.0 else sp ** 7
    rim = max(0.0, 1.0 - nz) ** 3.4
    k = amb + dif * d
    return (min(255, int(base[0] * k + (46 * rim + 74 * sp) * ks)),
            min(255, int(base[1] * k + (58 * rim + 74 * sp) * ks)),
            min(255, int(base[2] * k + (86 * rim + 74 * sp) * ks)), 255)


def render(mesh: Mesh, w: int, h: int, scale: float, pose,
           yaw: float = 0.0, pitch: float = 0.0, roll: float = 0.0,
           ss: int = 2, key=(14, 13, 12),
           walk: float = 0.0, walk_amt: float = 1.0,
           flip: float = 0.0, squash: float = 0.0,
           base: dict | None = None) -> Image.Image:
    breath = getattr(pose, "breath", 0.0)
    dy = getattr(pose, "offset_y", 0.0)
    blink = min(1.0, max(0.0, getattr(pose, "blink", 0.0)))
    mouth = min(1.0, max(0.0, getattr(pose, "mouth_open", 0.0)))

    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    cp, sp_ = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    sx_ = 1.0 + breath * 0.0022
    sy2 = 1.0 + breath * 0.0040

    def rot(x, y, z):
        x1 = x * cy_ + z * sy_
        z1 = -x * sy_ + z * cy_
        y1 = y * cp - z1 * sp_
        z2 = y * sp_ + z1 * cp
        return x1 * cr - y1 * sr, x1 * sr + y1 * cr, z2

    pix = scale * ss
    # 走路：整体上下起伏 + 两只脚交替抬起前送（不这样的话就是一块会滑动的石头）
    bob = -1.9 * abs(math.sin(walk)) * walk_amt if walk and walk_amt > 0.001 else 0.0
    dy = dy + bob
    PIVY = 96.0
    sq_y = 1.0 + squash
    sq_x = 1.0 - squash * 0.5
    fside = mesh.foot_side
    # 鳍：绕肩点(±58,-34)在 x-y 平面里摆，正数往外抬
    ftrans = None
    if flip:
        ftrans = [None, None, None]
        for sdir in (-1, 1):
            ang = -sdir * (0.05 + flip * 0.55)
            ftrans[sdir + 1] = (math.cos(ang), math.sin(ang), sdir * 75.0, -11.0)
    proj = []
    zs = []
    for i, (x, y, z) in enumerate(mesh.verts):
        if ftrans and mesh.flip_side[i]:
            t = ftrans[mesh.flip_side[i] + 1]
            if t is not None:
                ca, sa, px_, py_ = t
                dx_, dy_ = x - px_, y - py_
                x = px_ + dx_ * ca - dy_ * sa
                y = py_ + dx_ * sa + dy_ * ca
        if walk and walk_amt > 0.001 and fside and fside[i]:
            sdir = fside[i]
            lift = math.sin(walk if sdir < 0 else walk + math.pi)
            if lift > 0.0:
                lift *= walk_amt
                y -= 8.5 * lift
                z += 3.6 * lift
                x += sdir * 2.2 * lift
        if squash:
            x *= sq_x
            y = PIVY + (y - PIVY) * sq_y
        x3, y3, z2 = rot(x * sx_, y * sy2, z)
        k = CAM / (CAM - z2)
        proj.append(((CX + x3 * k) * pix, (CY + y3 * k + dy) * pix))
        zs.append(z2)

    norms = mesh.norms
    faces = []
    # 一侧鳍转到正前方时会"糊"在胸口上（画家算法的老毛病），干脆不画它：
    # 这个角度本来就是侧对镜头，藏掉比糊一块干净
    _sy = math.sin(yaw)
    hide_l = _sy > 0.78
    hide_r = _sy < -0.78
    minx = miny = 1e9
    maxx = maxy = -1e9
    for idxs, mat, two in mesh.faces:
        if mat[:7] == "flipper":
            if (mat[-1] == "l" and hide_l) or (mat[-1] == "r" and hide_r):
                continue
        zsum = 0.0
        nx = ny = nz = 0.0
        for i in idxs:
            zsum += zs[i]
            n = norms[i]
            nx += n[0]
            ny += n[1]
            nz += n[2]
        nx, ny, nz = rot(nx, ny, nz)
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx /= ln
        ny /= ln
        nz /= ln
        if two and nz < 0.0:
            nx, ny, nz = -nx, -ny, -nz
        elif nz <= 0.002:
            continue

        if mat == "belly":
            # 白肚皮是贴着球面的薄片，按法线打光会出现一圈圈同心"唱片纹"，
            # 这里直接用纵向渐变，干净很多
            byv = (mesh.verts[idxs[0]][1] + mesh.verts[idxs[-1]][1]) * 0.5
            bt = min(1.0, max(0.0, (byv - 20.0) / 70.0))
            col = (int(252 - 30 * bt), int(253 - 31 * bt), int(255 - 26 * bt), 255)
        elif mat == "scarf_flap":
            # 垂带是块平面布，用固定渐变代替光照，免得每小片一亮一暗
            cyv = (mesh.verts[idxs[0]][1] + mesh.verts[idxs[-1]][1]) * 0.5
            tt = min(1.0, max(0.0, (cyv - 6.0) / 58.0))
            f0 = (base or BASE).get("scarf_flap", (234, 74, 58))
            col = (int(f0[0] - 46 * tt), int(f0[1] - 40 * tt), int(f0[2] - 34 * tt), 255)
        else:
            col = _shade(mat, (base or BASE).get(mat, (128, 128, 128)), nx, ny, nz)
        pts = [proj[i] for i in idxs]
        for px, py in pts:
            if px < minx:
                minx = px
            if px > maxx:
                maxx = px
            if py < miny:
                miny = py
            if py > maxy:
                maxy = py
        faces.append((zsum / len(idxs) + SORT_BIAS.get(mat, 0.0), pts, col))

    x0 = max(0, int(minx) - 2) // ss * ss
    y0 = max(0, int(miny) - 2) // ss * ss
    x1 = min(w * ss, int(maxx) + 3)
    y1 = min(h * ss, int(maxy) + 3)
    sw, sh = max(1, x1 - x0), max(1, y1 - y0)

    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    faces.sort(key=lambda t: t[0])
    for _z, pts, col in faces:
        dr.polygon([(px - x0, py - y0) for px, py in pts], fill=col)

    # 眼睛：贴在脸上的椭圆，跟着旋转做透视缩放；转到背面自动消失
    for side in (-1, 1):
        ex, ey = side * EYE_X, EYE_Y
        ez = _surf_z(ex, ey)
        nnx, nny, nnz = surf_normal(ex, ey, ez)
        nz_eye = rot(nnx, nny, nnz)[2]
        if nz_eye <= 0.45:
            continue
        wx, wy, wz = ex, ey, ez
        if squash:
            wx *= sq_x
            wy = PIVY + (wy - PIVY) * sq_y
        wx, wy, wz = rot(wx, wy, wz)
        k = CAM / (CAM - wz)
        px = (CX + wx * k) * pix - x0
        py = (CY + wy * k + dy) * pix - y0
        rx = EYE_RX * k * pix * (0.46 + 0.54 * min(1.0, nz_eye))
        ry = max(1.2, EYE_RY * k * pix * (1.0 - 0.88 * blink))
        rim = 2.4 * ss
        dr.ellipse([px - rx - rim, py - ry - rim, px + rx + rim, py + ry + rim],
                   fill=C_EYE_RIM + (255,))
        dr.ellipse([px - rx, py - ry, px + rx, py + ry], fill=C_EYE_W + (255,))
        ir = rx * 0.63
        iry = ry * 0.67
        dr.ellipse([px - ir, py - iry, px + ir, py + iry], fill=C_EYE + (255,))
        hr = ir * 0.30
        dr.ellipse([px - ir * 0.44 - hr, py - iry * 0.48 - hr,
                    px - ir * 0.44 + hr, py - iry * 0.48 + hr], fill=(255, 255, 255, 255))
        if blink < 0.3:
            hr2 = ir * 0.17
            dr.ellipse([px + ir * 0.36 - hr2, py + iry * 0.34 - hr2,
                        px + ir * 0.36 + hr2, py + iry * 0.34 + hr2],
                       fill=(255, 255, 255, 205))

    # 张嘴：在嘴尖压一个小暗口
    if mouth > 0.15:
        bz = _surf_z(0.0, BEAK_CY) + BEAK_OUT - 3.0
        _my = PIVY + (BEAK_CY + 10.0 - PIVY) * sq_y if squash else BEAK_CY + 10.0
        bx, by, bwz = rot(0.0, _my, bz)
        k = CAM / (CAM - bwz)
        px = (CX + bx * k) * pix - x0
        py = (CY + by * k + dy) * pix - y0
        r = 6.5 * k * pix * (0.45 + 0.85 * mouth)
        dr.ellipse([px - r * 1.3, py - r * 0.5, px + r * 1.3, py + r * 0.8],
                   fill=(148, 60, 18, 255))

    # 腮红：和眼睛一样按 3D 位置投影，侧脸 / 转身时不会贴在错的地方
    blush = min(1.0, max(0.0, float(getattr(pose, "blush", 0.0))))
    if blush > 0.02:
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for side in (-1, 1):
            chx, chy = side * 49.0, -30.0
            chz = _surf_z(chx, chy) + 1.0
            nnx, nny, nnz = surf_normal(chx, chy, chz)
            nzf = rot(nnx, nny, nnz)[2]
            if nzf <= 0.20:
                continue
            wx, wy, wz = chx, chy, chz
            if squash:
                wx *= sq_x
                wy = PIVY + (wy - PIVY) * sq_y
            wx, wy, wz = rot(wx, wy, wz)
            kk = CAM / (CAM - wz)
            bx = (CX + wx * kk) * pix - x0
            by = (CY + wy * kk + dy) * pix - y0
            rx = 10.0 * kk * pix * (0.50 + 0.50 * min(1.0, nzf)) * (0.60 + 0.40 * blush)
            ry = rx * 0.58
            od.ellipse([bx - rx, by - ry, bx + rx, by + ry],
                       fill=(238, 122, 142, int(210 * blush)))
        img = Image.alpha_composite(img, ov)
        dr = ImageDraw.Draw(img)

    small = img.reduce(ss) if ss > 1 else img
    # 面片是纯色填充，相邻面之间有亮度台阶；盒式模糊抹平，alpha 用原图贴回，轮廓不糊
    alpha0 = small.getchannel("A")
    _sw, _sh = small.size
    # 竖向条纹是"经线方向"平涂面片造成的，只做横向平滑就能抹掉，
    # 横向边（围巾上下沿、眼睛）不会被糊掉
    small = small.resize((max(1, _sw // 3), _sh), Image.BILINEAR).resize(
        (_sw, _sh), Image.BILINEAR)
    small.putalpha(alpha0)
    # 轮廓内描 1px 深色边：收住毛边，也更像插画
    alpha = alpha0
    ring = ImageChops.subtract(alpha, alpha.filter(ImageFilter.MinFilter(3)))
    small.paste(Image.new("RGBA", small.size, OUTLINE), (0, 0), ring)
    out = Image.new("RGB", (w, h), key)
    out.paste(small, (x0 // ss, y0 // ss), small)
    return out
