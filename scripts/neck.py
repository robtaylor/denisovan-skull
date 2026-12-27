"""Schematic cervical vertebrae C1-C7 (invented; Neanderthal-like proportions).

C1 and C2 follow Neanderthal means in Gomez-Olivencia et al. 2007 (tables 6 and 12). C3-C7
follow Palancar et al. 2025 in kind only: shorter, wider bodies, longer and flatter spines.

Each vertebra is an implicit surface in local mm coordinates (-y anterior, +z up).
C1's origin is the occipital condyle pivot; the others' origin is the top centre of
the vertebral body.
"""
import numpy as np
import trimesh
from skimage.measure import marching_cubes

STEP = 0.8
# pivot of each vertebra relative to the one above (y, z)
PIVOTS = {"C2": (-9.0, -19.0), "C3": (0.0, -23.0), "C4": (0.0, -17.0), "C5": (0.0, -17.0),
          "C6": (0.0, -17.0), "C7": (0.0, -17.5)}


def smin(a, b, k=3.0):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def capsule(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)


def ellipsoid(p, c, r):
    r = np.array(r, float)
    return (np.linalg.norm((p - c) / r, axis=-1) - 1) * r.min()


def disc_body(p, c, rx, ry, half_h, rnd=2.0):
    q = p - np.array(c, float)
    radial = (np.hypot(q[..., 0] / rx, q[..., 1] / ry) - 1) * min(rx, ry)
    d = np.stack([radial + rnd, np.abs(q[..., 2]) - half_h + rnd], -1)
    return np.minimum(d.max(-1), 0) + np.linalg.norm(np.maximum(d, 0), axis=-1) - rnd


def surface(fn, lo, hi):
    lo = np.array(lo) + (.137, .211, .173)  # keep flat faces off the grid points
    ax = [np.arange(a, b, STEP) for a, b in zip(lo, hi)]
    f = fn(np.stack(np.meshgrid(*ax, indexing="ij"), -1))
    v, faces, _, _ = marching_cubes(f, 0, spacing=(STEP,) * 3)
    m = trimesh.Trimesh(v + lo, faces)
    if m.volume < 0:
        m.invert()
    assert m.is_watertight
    return m


def atlas(p):
    d = np.full(p.shape[:-1], 1e3)
    front = [(-17, -3, -12), (-9, -13, -12), (0, -16, -12), (9, -13, -12), (17, -3, -12)]
    back = [(-17, 3, -12), (-17, 14, -12), (-9, 24, -12), (0, 27, -12), (9, 24, -12), (17, 14, -12), (17, 3, -12)]
    for pts, r in ((front, 3.6), (back, 3.6)):
        for a, b in zip(pts, pts[1:]):
            d = smin(d, capsule(p, a, b, r))
    for s in (-1, 1):
        d = smin(d, ellipsoid(p, (s * 18, 0, -11), (7.5, 11, 6.5)))
        d = smin(d, capsule(p, (s * 22, 1, -12), (s * 38, 4, -13), 4.5, 3.6))
    return d


def axis_or_lower(n):
    def fn(p):
        g = (n - 3) / 4
        rx, ry = 10.5 + 3.5 * max(g, 0), 8.2 + .8 * max(g, 0)
        if n == 2:
            d = disc_body(p, (0, 0, -8.5), 10, 8, 9)
            d = smin(d, capsule(p, (0, 0, -2), (0, 0, 13), 5.6, 4.6))  # dens
            for s in (-1, 1):
                d = smin(d, ellipsoid(p, (s * 16, 3, -4), (8, 8, 3.6)))
        else:
            d = disc_body(p, (0, 0, -6.3), rx * 1.06, ry, 6.3)
        z = -8
        length = {2: 15, 3: 17, 4: 18, 5: 22, 6: 29, 7: 38}[n]
        droop = .33 if n < 5 else .12
        for s in (-1, 1):
            d = smin(d, capsule(p, (s * 9, 4, z), (s * 20, 13, z), 3.6))
            d = smin(d, capsule(p, (s * 20, 13, z + 5.5), (s * 20, 14, z - 6), 5))
            d = smin(d, capsule(p, (s * 20, 14, z), (0, 29, z - 2), 3.4))
            d = smin(d, capsule(p, (s * 10, 1, z), (s * (25 + 4 * max(g, 0)), 5, z - 1), 3.2, 2.8))
        return smin(d, capsule(p, (0, 28, z - 2), (0, 28 + length * .8, z - 4 - length * droop), 3.6, 3.2))
    return fn


def vertebrae():
    out = {"C1": surface(atlas, (-46, -24, -24), (46, 36, 0))}
    for n in range(2, 8):
        out[f"C{n}"] = surface(axis_or_lower(n), (-42, -16, -36), (42, 66, 22))
    return out
