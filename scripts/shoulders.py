"""Schematic shoulder girdle and upper chest (invented). Numpy only, shared by face.py and rig.py.

Only the collarbone length comes from fossils: 165 mm, the mean of five Sima de los Huesos
adults (Garcia-Gonzalez et al. 2024). Everything else is judgement.

Coordinates are in mm from the C7 pivot, with the skull's axes (-y front, +z up). Shapes are
for the individual's left side; pass |x| to get both.
"""
import numpy as np

CLAVICLE_MM = 165.0
RETRACTION_DEG, ELEVATION_DEG = 20.0, 6.0           # how far the outer end points back and up: judgement
STERNAL = np.array([14.0, -52.0, -86.0])            # inner end of the collarbone
_r, _e = np.radians([RETRACTION_DEG, ELEVATION_DEG])
ALONG = np.array([np.cos(_e) * np.cos(_r), np.cos(_e) * np.sin(_r), np.sin(_e)])
ACROMIAL = STERNAL + CLAVICLE_MM * ALONG            # outer end
BOW_MM = 11.0                                       # depth of the collarbone's S-curve: judgement
CUT_Z = -230.0                                      # the bust stops here


def bow(s):
    """Front-back curve of the collarbone, s from 0 at the inner end to 1."""
    return -BOW_MM * np.sin(2 * np.pi * s) * np.interp(s, [0, .15, .85, 1], [.6, 1, 1, .6])


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def ellipsoid(p, c, r):
    return (np.sqrt(sum(((q - a) / b) ** 2 for q, a, b in zip(p, c, r, strict=True))) - 1) * min(r)


def capsule(p, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip(sum((q - s) * e for q, s, e in zip(p, a, d, strict=True)) / (d @ d), 0, 1)
    return np.sqrt(sum((q - s - t * e) ** 2 for q, s, e in zip(p, a, d, strict=True))) - (ra + ((ra if rb is None else rb) - ra) * t)


def flesh(p):
    """Skin over the chest and shoulders, negative inside."""
    a = ACROMIAL
    d = ellipsoid(p, (0, 22, -215), (150, 98, 185))                                    # chest
    for part in (ellipsoid(p, (78, -34, -150), (92, 40, 72)),                          # pectorals
                 ellipsoid(p, (96, 82, -142), (76, 34, 92)),                           # over the shoulder blade
                 ellipsoid(p, (108, 42, -84), (62, 40, 30)),                           # hollow above the blade
                 capsule(p, (56, 36, -35), a + [-4, 10, -4], 29, 21),                  # upper slope
                 ellipsoid(p, a + [16, 8, -44], (58, 54, 74)),                         # deltoid
                 capsule(p, a + [18, 8, -50], a + [36, 12, -190], 48, 46)):            # upper arm
        d = smin(d, part, 22)
    s = np.linspace(0, 1, 9)
    side = np.array([-np.sin(_r), np.cos(_r), 0])
    line = STERNAL + s[:, None] * CLAVICLE_MM * ALONG + bow(s)[:, None] * side
    ridge = np.minimum.reduce([capsule(p, q, r, 15) for q, r in zip(line[:-1], line[1:], strict=True)])
    return smin(d, ridge, 14)


def triangle(p, a, b, c):
    """Distance to a flat triangle."""
    q = np.stack(np.broadcast_arrays(*p), -1)
    a, b, c = (np.asarray(s, float) for s in (a, b, c))
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n)
    inside = np.ones(q.shape[:-1], bool)
    for s, e in ((a, b), (b, c), (c, a)):
        inside &= (q - s) @ np.cross(n, e - s) >= 0
    edges = np.minimum.reduce([capsule(p, s, e, 0, 0) for s, e in ((a, b), (b, c), (c, a))])
    return np.where(inside, np.abs((q - a) @ n), edges)


def scapula(p):
    a = ACROMIAL
    top, low, neck = np.array([72, 72, -74]), np.array([86, 100, -212]), a + [-6, 24, -34]
    d = triangle(p, top, low, neck) - 2.6
    d = smin(d, capsule(p, top, low, 3.4), 3)
    d = smin(d, capsule(p, low, neck, 4.5), 4)
    d = smin(d, capsule(p, (76, 82, -100), a + [10, 24, 0], 3.5, 6), 5)                # spine
    d = smin(d, ellipsoid(p, a + [12, 12, 2], (12, 18, 5)), 5)                         # acromion
    d = smin(d, ellipsoid(p, a + [-2, 20, -33], (8, 13, 19)), 5)                       # socket
    return smin(d, capsule(p, a + [-8, 16, -20], a + [-10, -10, -22], 5.5, 5), 4)      # coracoid


def humerus(p):
    a = ACROMIAL
    d = ellipsoid(p, a + [14, 14, -34], (23, 23, 23))
    d = smin(d, capsule(p, a + [22, 14, -44], a + [30, 14, -95], 17, 11), 8)
    d = smin(d, capsule(p, a + [30, 14, -95], a + [36, 12, -200], 11, 11), 4)
    return np.maximum(d, CUT_Z + 6 - p[2])


def breastbone(p):
    """Top of the breastbone and the first ribs, both sides."""
    p = [np.abs(p[0]), *p[1:]]
    d = smin(ellipsoid(p, (0, -50, -110), (29, 7, 24)), ellipsoid(p, (0, -54, -160), (18, 6, 48)), 8)
    ribs = [(20, 18, -26), (46, 24, -30), (62, 4, -48), (52, -28, -72), (22, -47, -98)]
    for s, e in zip(ribs, ribs[1:], strict=False):
        d = smin(d, capsule(p, s, e, 5), 3)
    return d


BONES = {"scapula": (scapula, (55, -20, -222), (205, 118, -45)),
         "humerus": (humerus, (150, -20, -232), (240, 60, -70)),
         "breastbone": (breastbone, (-72, -66, -214), (72, 40, -14))}


def clavicle():
    """S-shaped tube lying along +x from the inner end, as vertices and quads."""
    n, m = 41, 16
    s, t = np.linspace(0, 1, n), np.linspace(0, 2 * np.pi, m, endpoint=False)
    wide = np.interp(s, [0, .12, .4, .75, 1], [11, 8, 6.2, 8, 11])
    tall = np.interp(s, [0, .12, .4, .75, 1], [11, 8, 6, 5.5, 5])
    close = np.sqrt(np.clip(1 - np.maximum(np.abs(2 * s - 1) - .95, 0) ** 2 / .05 ** 2, .02, 1))
    v = np.stack([np.repeat(s[:, None] * CLAVICLE_MM, m, 1), bow(s)[:, None] + (wide * close)[:, None] * np.cos(t),
                  (tall * close)[:, None] * np.sin(t)], -1).reshape(-1, 3)
    i = np.arange(n * m).reshape(n, m)
    j = np.roll(i, -1, 1)
    return v, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)[:, ::-1]
