"""Chewing and neck muscle surfaces for scripts/rig.py (runs inside Blender's Python).

Each muscle is a closed sheet of fibres: u runs front to back, t from skull (0) to jaw (1).
Coordinates are the skull frame in mm; s is +1 for the left side, -1 for the right.
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import shoulders

NU, NT = 48, 56
LOW, HIGH = .5, 2.5   # muscle_bulk values stored as shapes (1 is about living-human size)
NECK_LOW, NECK_HIGH = .5, 2.0
ARCH_THICK, ARCH_OUT = 14, 64   # cheekbone arch: greatest thickness, least distance from midline
ORBIT_TOP_Z = 12.0   # level of the upper orbital margin, where temporalis is measured
# Area grows with the square of size: Harbin's face width over the mean of 224 modern men
# (Howells data in the R package TestDimorph).
SIZE_AREA = (162.4 / 133.5) ** 2
TARGET_CM2 = {"masseter": 5.2 * SIZE_AREA, "temporalis": 4.0 * SIZE_AREA}
CLEAR = .4            # gap kept between muscle and bone

# (y, z) outlines in side view. Front of the temporal line is traced from surface relief;
# behind y=10 the line is faint and this is an estimate.
TEMPORAL_LINE = [(-56, 14), (-54, 21), (-47, 27), (-30, 31), (-10, 38), (12, 44), (33, 41), (50, 30),
                 (60, 12), (56, -6), (40, -18), (22, -22)]
GATE = [(-52, -34), (-44, -34), (-34, -32), (-25, -29)]          # inside the cheekbone arch
CORONOID = [(-48.5, -60), (-45, -48), (-38, -40), (-32, -47), (-29, -54)]
ARCH_Y = (-69, -27)                                              # masseter origin on the arch
JAW_ANGLE = [(-45, -110), (-32, -111.5), (-20, -106), (-11, -92)]  # masseter insertion


def along(pts, u):
    p = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.linspace(0, d[-1], 400)
    c = np.stack([np.interp(q, d, p[:, i]) for i in range(2)], -1)
    for _ in range(int(400 * 3.5 / d[-1]) ** 2 // 2 + 1):  # round corners over a few mm, ends fixed
        c[1:-1] = .5 * c[1:-1] + .25 * (c[:-2] + c[2:])
    return np.stack([np.interp(u * d[-1], q, c[:, i]) for i in range(2)], -1)


def smooth(a, n, axes=(0, 1)):
    for _ in range(n):
        for ax in axes:
            p = np.pad(a, [(1, 1) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge")
            a = .5 * a + .25 * (np.take(p, range(0, a.shape[ax]), ax) + np.take(p, range(2, a.shape[ax] + 2), ax))
    return a


class Bone:
    def __init__(self, v, f):
        self.tree = BVHTree.FromPolygons(v.tolist(), f.tolist())

    def hits(self, y, z, s):
        """|x| of surfaces met going inwards from the side."""
        o, d, out = Vector((s * 120, y, z)), Vector((-s, 0, 0)), []
        while len(out) < 6:
            h = self.tree.ray_cast(o, d)[0]
            if h is None or h.x * s < 0:
                break
            out.append(h.x * s)
            o = h + d * .05
        return out


    def inside(self, p):
        """Odd number of surface crossings, by the majority of three rays: one ray can graze a fold."""
        first, second = self.odd(p, (1, .013, .007)), self.odd(p, (-.02, 1, .011))
        return first if first == second else self.odd(p, (.6, -.7, .4))

    def odd(self, p, direction):
        n, start, ray = 0, Vector(p), Vector(direction).normalized()
        while (h := self.tree.ray_cast(start, ray)[0]) is not None and n < 50:
            n, start = n + 1, h + ray * 1e-3
        return n % 2 == 1


def world_verts(e):
    """World-space points of an evaluated mesh or hair object."""
    points = e.data.attributes["position"].data
    co = np.empty(len(points) * 3, np.float32)
    points.foreach_get("vector", co)
    m = np.array(e.matrix_world)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def through_arch(h):
    """True if the surfaces met start with the cheekbone arch, then the skull wall."""
    return len(h) > 2 and h[0] - h[1] < ARCH_THICK and h[0] > ARCH_OUT


def ramp(t, start, width):
    q = np.clip((t - start) / width, 0, 1)
    return q * q * (3 - 2 * q)


def closed(sup, deep):
    n, m = sup.shape[:2]
    v = np.vstack([sup.reshape(-1, 3), deep.reshape(-1, 3)])
    i = np.arange(n * m).reshape(n, m)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    rim = np.r_[i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]]
    r2 = np.roll(rim, -1)
    k = n * m
    return v, np.vstack([q, q[:, ::-1] + k, np.stack([r2, rim, rim + k, r2 + k], -1)])


def edge(u, p=.45):
    return np.clip(4 * u * (1 - u), 0, 1) ** p


def temporalis(skull, s):
    u = np.linspace(0, 1, NU)
    t = np.linspace(0, 1, NT)
    a, g, b = along(TEMPORAL_LINE, u), along(GATE, u), along(CORONOID, u)
    tg = .72
    yz = np.where((t < tg)[None, :, None], a[:, None] + (g - a)[:, None] * (t / tg)[None, :, None],
                  g[:, None] + (b - g)[:, None] * ((t - tg) / (1 - tg))[None, :, None])
    yz = smooth(yz, 12, (1,))
    wall, arch = np.zeros((NU, NT)), np.full((NU, NT), 200.0)
    for i in range(NU):
        for j in range(NT):
            y, z = yz[i, j]
            h = skull.hits(y, z, s) or [30.0]
            if through_arch(h) and z < -20:  # through the arch
                arch[i, j], wall[i, j] = h[1], h[2]
            else:
                wall[i, j] = h[0]
    wall = np.minimum(wall, 90)
    k = ramp(t, .45, .45)[None, :]
    base = smooth(np.maximum(wall, np.where(yz[..., 1] < -20, 40, 0)), 3)
    prof = np.interp(t, [0, .12, .4, tg, .88, 1], [0, .15, .3, 1, .75, .15])[None] * edge(u)[:, None]
    lims = arch - 1.2

    def sheet(bulk):
        half = 12 * bulk * prof
        centre = (base + CLEAR + half) * (1 - k) + 54.5 * k
        deep = np.where(yz[..., 1] > -44, np.maximum(centre - half, wall + CLEAR), centre - half)
        sup = np.minimum(np.maximum(centre + half, deep + .15), lims)
        near = arch < 199
        sup = np.where(near, sup, smooth(sup, 2))
        sup = np.where(yz[..., 1] > -44, np.maximum(sup, wall + CLEAR + .1), sup)
        deep = np.minimum(deep, sup - .1)
        sup, deep = smooth(sup, 2), smooth(deep, 2)
        return [np.concatenate([(s * x)[..., None], yz], -1) for x in (sup, deep)]
    w = ramp(t, .55, .35)
    return sheet, np.broadcast_to(w[None], (NU, NT))


def masseter(skull, jaw, s):
    u, t = np.linspace(0, 1, NU), np.linspace(0, 1, NT)
    top = []
    for y in ARCH_Y[0] + (ARCH_Y[1] - ARCH_Y[0]) * u:   # lowest edge of the cheekbone arch
        z = -30.0
        good = None
        while z > -66:
            h = skull.hits(y, z, s)
            if h and h[0] > 58:
                good = (h[0], y, z)
            elif good:
                break
            z -= .5
        assert good, y
        top.append((good[0] - 2.5, good[1], good[2] + .5))
    top = smooth(np.array(top), 4, (0,))
    b = along(JAW_ANGLE, u)
    yz = top[:, None, 1:] + (b - top[:, 1:])[:, None] * t[None, :, None]
    bone = np.zeros((NU, NT))
    for i in range(NU):
        for j in range(NT):
            h = jaw.hits(*yz[i, j], s)
            bone[i, j] = h[0] if h else 0
    end = np.array([max(r[-8:].max(), 45) for r in bone])
    end = smooth(end, 6, (0,))
    line = top[:, :1] + (end[:, None] - top[:, :1]) * t[None] ** .9
    prof = np.interp(t, [0, .1, .35, .6, .85, 1], [.25, .55, .95, 1, .6, .08])[None] * edge(u)[:, None]

    def sheet(bulk):
        half = 7.5 * bulk * prof
        deep = np.where(t[None] > .15, np.maximum(line - half, bone + CLEAR), line - half)
        sup = smooth(np.maximum(line + half, deep + 1.6 * half * np.minimum(1, t / .3)), 2)
        sup = np.maximum(sup, deep + .15)
        return [np.concatenate([(s * x)[..., None], yz], -1) for x in (sup, deep)]
    return sheet, np.broadcast_to(t[None], (NU, NT))


def section_area(sup, deep, j):
    """Cross-section (mm2) of the sheet across its fibres at step j."""
    p, q = sup[:, j], deep[:, j]
    width = np.linalg.norm(np.diff((p + q) / 2, axis=0), axis=1)
    thick = np.linalg.norm(p - q, axis=1)
    f = (sup[:, min(j + 2, NT - 1)] - sup[:, j - 2])
    f /= np.linalg.norm(f, axis=1)[:, None]
    e = np.diff((p + q) / 2, axis=0)
    fm = (f[:-1] + f[1:]) / 2
    sin = np.linalg.norm(np.cross(e, fm), axis=1) / np.maximum(width, 1e-6)
    return float((width * sin * (thick[:-1] + thick[1:]) / 2).sum())


def gap_area(skull, s, z=-36.0):
    """Area of the opening between skull wall and arch at height z (mm2)."""
    a = 0.0
    for y in np.arange(-64, -16, .5):
        h = skull.hits(y, z, s)
        if through_arch(h):
            a += (h[1] - max(h[2], 25)) * .5
    return a


def straighten(points, ends, w, deg):
    """Offsets that keep fibres straight when the hook rotates the jaw end by deg."""
    a = np.radians(deg)
    r1 = np.array([[np.cos(a) - 1, -np.sin(a)], [np.sin(a), np.cos(a) - 1]])
    want = w[:, None] * ((ends - points)[:, 1:] @ r1.T)
    m = np.eye(2)[None] + w[:, None, None] * r1[None]
    return np.c_[np.zeros(len(w)), np.linalg.solve(m, want[..., None])[..., 0]]


# Neck muscles, left side: attachment arc on the skull (x, y, z), then the lower end.
# "local" ends are in C7's own frame; "world" ends are offsets from the C7 pivot.
# The skull arcs follow the nuchal ridge seen on Harbin. Lower ends are invented.
NECK = {
    "semispinalis": dict(top=[(4, 90, -42), (15, 88, -42), (28, 80, -44)], space="local",
                         low=[(12, 25, -8), (18, 20, -8), (24, 15, -8)], half=8.0, push=4, end="c7"),
    "splenius": dict(top=[(34, 92, -30), (50, 74, -33), (61, 48, -42)], space="local",
                     low=[(3, 48, -4), (5, 45, -9), (8, 38, -14)], half=5.5, push=9, end="c7"),
    "trapezius": dict(top=[(2, 107, -33), (12, 106, -32), (27, 100, -30)], space="world",
                      low=[(4, 62, -30), (76, 40, -50), shoulders.ACROMIAL + (-18, 10, 5)], half=4.5, push=2,
                      flare=2.6, rigid=.72, end="shoulder"),
    "sternocleidomastoid": dict(top=[(58, 62, -36), (68, 42, -42), (66, 25, -54)], space="world",
                                low=[(52, -38, -78), (30, -46, -82), shoulders.STERNAL + (-2, 2, 2)], half=7.5, push=6),
}


def neck_sheet(name, skull, s, c7):
    """Fibre sheet from the skull to the C7 region. c7 is C7's 4x4 world matrix."""
    d = NECK[name]
    u, t = np.linspace(0, 1, NU), np.linspace(0, 1, NT)

    def arc(p):   # quadratic through three points
        p = np.array(p, float) * [s, 1, 1]
        a = np.array([(1 - u) * (1 - 2 * u), 4 * u * (1 - u), u * (2 * u - 1)])
        return a.T @ p
    top, low = arc(d["top"]), arc(d["low"])
    top = np.array([list(skull.tree.find_nearest(Vector(p))[0]) for p in top])
    low = low @ c7[:3, :3].T + c7[:3, 3] if d["space"] == "local" else low + c7[:3, 3]
    go = np.stack([t ** d.get("flare", 1)] * 2 + [t], -1)       # flared sheets hug the neck, then spread
    p = top[:, None] + (low - top)[:, None] * go[None]
    n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    n /= np.linalg.norm(n, axis=2)[..., None]
    n *= np.sign((n[..., 0] * s).mean() + n[..., 1].mean())   # point outwards
    p = p + n * (d["push"] * np.sin(np.pi * t) ** .8)[None, :, None]
    prof = np.interp(t, [0, .12, .4, .75, 1], [.15, .7, 1, .9, .35])[None] * edge(u, .5)[:, None]

    def sheet(bulk):
        out = []
        for sign in (1, -1):
            q = p + sign * n * (d["half"] * bulk * prof)[..., None]
            for i in range(NU):         # slide anything inside the skull back to its surface
                for j in range(NT // 2):
                    h, hn, _, dist = skull.tree.find_nearest(Vector(q[i, j]))
                    if dist < 25 and (Vector(q[i, j]) - h).dot(hn) < .3:
                        q[i, j] = h + hn * (.5 if sign > 0 else .3)
            out.append(q)
        return out
    # share of the chest's movement; a rigid lower part moves with the skin of the shoulders
    return sheet, np.broadcast_to(np.clip(t / d.get("rigid", 1), 0, 1)[None], (NU, NT))


def slice_area(v, faces, z):
    """Area (mm2) of a closed quad mesh cut by the horizontal plane at z."""
    tri = np.vstack([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]])
    p = v[tri]
    d = p[..., 2] - z
    total = 0.0
    up = d > 0
    cut = up.any(1) & ~up.all(1)
    for q, e in zip(p[cut], d[cut]):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (e[a] > 0) != (e[b] > 0):
                w = e[a] / (e[a] - e[b])
                pts.append((q[a] + w * (q[b] - q[a]), e[a] > 0))
        (a, down), (b, _) = pts
        a, b = (a, b) if down else (b, a)
        total += a[0] * b[1] - a[1] * b[0]
    return abs(total) / 2


def area_cm2(kind, sup, deep):
    """Section area comparable with the published scans."""
    if kind == "temporalis":
        return slice_area(*closed(sup, deep), ORBIT_TOP_Z) / 100
    return section_area(sup, deep, NT // 2) / 100
