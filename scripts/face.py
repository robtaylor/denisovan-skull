# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "scikit-image"]
# ///
"""Skin, eyes and ears over the skull and muscles, as implicit surfaces.

scripts/rig.py runs this after writing the muscles to output/muscle_data.npz, then adds
the result, output/face_data.npz, to the rig.
"""
import json
import logging
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull, Delaunay, cKDTree
from skimage.measure import marching_cubes

logging.basicConfig(level=logging.INFO, format="%(relativeCreated)6d ms  %(message)s")
log = logging.getLogger("face")
OUT = Path(__file__).resolve().parent.parent / "output"
bone = dict(np.load(OUT / "rig_data.npz"))
muscle = dict(np.load(OUT / "muscle_data.npz"))

H = 1.25                                          # voxel size, mm
LO, HI = np.array([-105., -150, -200]), np.array([105., 156, 104])
DEPTH_HIGH = float(muscle["tissue_high"])         # tissue_depth slider value stored as a shape

# Mean depth of living adults in mm (Hona & Stephan 2023, table 3) at an approximate
# position on this skull, which is snapped to the nearest bone.
DEPTHS = {
    "op": ((0, 110, -25), 6), "v": ((0, 10, 88), 5), "g": ((0, -106, 15), 5.5), "n": ((0, -98, -3), 6),
    "mn": ((0, -99, -13), 4.5), "rhi": ((0, -104, -26), 3), "ss": ((0, -106, -62), 13.5),
    "mp": ((0, -109, -68), 11.5), "pr": ((0, -113, -76), 12), "id": ((0, -106, -96), 13.5),
    "sm": ((0, -103, -106), 11), "pg": ((0, -102, -118), 11), "gn": ((0, -98, -124), 7.5), "me": ((0, -92, -127), 7),
    "mso": ((38, -98, 14), 7), "mio": ((38, -83, -34), 6.5), "ac": ((18, -100, -50), 10), "go": ((56, -18, -104), 12.5),
    "zy": ((81, -35, -36), 7.5), "sC": ((21, -106, -72), 10.5), "iC": ((18, -100, -98), 11),
    "sM2": ((34, -62, -70), 26), "iM2": ((32, -58, -100), 22), "mr": ((58, -30, -78), 19.5), "mmb": ((36, -66, -120), 11)}
OVER_MUSCLE = 4.0                                 # skin and fat over muscle: judgement

EYE = np.array([38.5, -77.0, -9.0])               # eyeball centre, left side: judgement
EYE_R = 12.3
MOUTH_Z = -88.0
MOUTH_HALF = 29.0                                 # half width of the mouth: judgement
NOSE_HALF = 24.0                                  # half width across the nostrils: judgement

ax = [np.arange(LO[i], HI[i], H, dtype=np.float32) for i in range(3)]
SHAPE = tuple(len(a) for a in ax)
X, Y, Z = np.meshgrid(*ax, indexing="ij", sparse=True)
AX = np.abs(X)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def ellipsoid(c, r, grid=None):
    x, y, z = grid or (X if c[0] == 0 else AX, Y, Z)
    q = np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2)
    return (q - 1) * min(r)


def capsule(a, b, ra, rb, grid=None):
    a, b = np.array(a, float), np.array(b, float)
    x, y, z = grid or (X if a[0] == b[0] == 0 else AX, Y, Z)
    d = b - a
    t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / (d @ d), 0, 1)
    return np.sqrt((x - a[0] - t * d[0]) ** 2 + (y - a[1] - t * d[1]) ** 2 + (z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)


def index(p):
    return np.round((p - LO) / H).astype(int)


def mark(points):
    i = index(points)
    ok = ((i >= 0) & (i < SHAPE)).all(1)
    m = np.zeros(SHAPE, bool)
    m[tuple(i[ok].T)] = True
    return m


def dense(v, f, step=1.0):
    """Points covering every triangle at about the voxel spacing."""
    f = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]) if f.shape[1] == 4 else f
    t = v[f]
    n = int(np.ceil(np.linalg.norm(t[:, [1, 2, 2]] - t[:, [0, 0, 1]], axis=2).max(1).clip(0, 12).max() / step))
    out = [v]
    for i in range(n + 1):
        for j in range(n + 1 - i):
            out.append(t[:, 0] * (1 - (i + j) / n) + t[:, 1] * i / n + t[:, 2] * j / n)
    return np.vstack(out)


def signed(mask):
    inner = np.zeros(mask.shape)
    box = tuple(slice(max(s.start - 1, 0), s.stop + 1) for s in ndi.find_objects(mask.astype(np.uint8))[0])
    inner[box] = ndi.distance_transform_edt(mask[box])
    return ((ndi.distance_transform_edt(~mask) - inner) * H).astype(np.float32)


def surface(d, h=H, lo=LO):
    v, f, _, _ = marching_cubes(d, 0, spacing=(h,) * 3)
    return v + lo, f[:, ::-1]


def sample(field, p):
    return ndi.map_coordinates(field, ((p - LO) / H).T, order=1, mode="nearest")


# --- bone, closed over so that small gaps don't dent the skin ---------------------------
parts = [bone[f"{n}/v"] for n in ("cranium", "mandible", "upper_teeth", "lower_teeth", "upper_M2_mirrored")]
bone_v = np.vstack(parts)
tree = cKDTree(bone_v)
CLOSE = 11.0
solid = ndi.distance_transform_edt(~mark(bone_v)) * H <= CLOSE
solid = ndi.binary_fill_holes(solid)
closed_d = ndi.gaussian_filter(signed(solid) + CLOSE, 2.2)     # distance from the closed bone
log.info("bone field")

muscle_pts = {n[:-2]: dense(muscle[n], muscle[n[:-2] + "/f"]) for n in muscle if n.endswith("/v")}
flesh = ndi.binary_fill_holes(ndi.binary_dilation(mark(np.vstack(list(muscle_pts.values())))))
muscle_d = ndi.gaussian_filter(signed(flesh) + H, 1.5)
log.info("muscle field")

# --- neck: convex hull of the neck muscles and a guessed throat, slice by slice ------------
neck_pts = np.vstack([p for n, p in muscle_pts.items() if n[:-2] not in ("temporalis", "masseter")])
gx, gy = np.meshgrid(ax[0], ax[1], indexing="ij")
plane = np.c_[gx.ravel(), gy.ravel()]
neck_pts = neck_pts[np.argsort(neck_pts[:, 2])]
neck = np.zeros(SHAPE, bool)
C7_Y = float(muscle["c7"][1])                     # the throat runs down in front of the lowest neck vertebra
ang = np.linspace(0, 2 * np.pi, 16)
for k, z in enumerate(ax[2]):
    if z > -62:
        break
    p = neck_pts[slice(*np.searchsorted(neck_pts[:, 2], [z - 1.5, z + 1.5]))][:, :2]
    t = np.clip((-z - 62) / 60, 0, 1)
    throat = np.c_[20 * np.cos(ang), -8 + (C7_Y - 55) * t + 14 * np.sin(ang)]
    p = np.vstack([p, throat])
    q = p[ConvexHull(p).vertices]
    neck[:, :, k] = (Delaunay(q).find_simplex(plane) >= 0).reshape(gx.shape)
neck_d = ndi.gaussian_filter(signed(neck), 3)
log.info("neck field")

# --- depth of soft tissue everywhere, from the landmarks ----------------------------------
marks = {}
for n, (p, d) in DEPTHS.items():
    marks[n] = bone_v[tree.query(p)[1]], d
pts = np.array([q for p, _ in marks.values() for q in (p, p * [-1, 1, 1] + [.01, 0, 0])])
val = np.array([d for _, d in marks.values() for _ in (0, 1)], float)
extra = np.array([(s * x, y, z) for s in (-1, 1) for x, y, z in ((78, 20, 20), (60, 85, 10), (45, 10, 75), (70, 30, -45), (62, -72, 0))])
coarse = [np.linspace(LO[i], HI[i], 36) for i in range(3)]
grid = np.stack(np.meshgrid(*coarse, indexing="ij"), -1).reshape(-1, 3)


def depth_field(values):
    rbf = RBFInterpolator(np.vstack([pts, extra]), np.r_[values, np.full(len(extra), 6.)], kernel="linear", smoothing=.2)
    t = ndi.zoom(rbf(grid).clip(1, 34).reshape(36, 36, 36), [n / 36 for n in SHAPE], order=1).astype(np.float32)
    assert t.shape == SHAPE
    return t


def envelope(depth):
    """Skin over bone and muscle, before any guessed feature is added."""
    return ndi.gaussian_filter(smin(closed_d - T * depth, muscle_d - OVER_MUSCLE * depth, 6), 1.6)


def nearest_skin(field):
    sv, _ = surface(field)
    return cKDTree(sv).query(pts)[0]


want = val.copy()
for _ in range(4):          # correct for the smoothing and for bone near the landmark
    T = depth_field(want)
    flesh_skin = envelope(1.0)
    got = nearest_skin(flesh_skin)
    want = (want + val - got).clip(1, 34)
log.info("depth field")

# --- nose size from Rynn et al. 2010, as given in Bulut et al. 2019 table 5 ---------------
nasion, rhinion, subspinale, prosthion = (np.array(DEPTHS[k][0], float) for k in ("n", "rhi", "ss", "pr"))
acanthion = np.array([0, -105.5, -57])            # no published depth here
down = (prosthion - nasion) / np.linalg.norm(prosthion - nasion)
fwd = np.array([0, down[2], -down[1]])
x_, y_ = np.linalg.norm(acanthion - nasion), np.linalg.norm(rhinion - subspinale)
projection = .83 * y_ - 3.5
tip = nasion + down * (.9 * x_ - 2) + fwd * projection
log.info("nose tip %s, %.1f mm in front of the nasion-prosthion line", tip.round(1), projection)


def face(depth, d):
    """Implicit skin, negative inside: adds neck, orbits, nose and lids to the envelope d."""
    d = smin(d, neck_d - 4 * depth, 14)
    # orbit filling, then lids over the eyeball
    d = smin(d, ellipsoid(EYE + [0, 6, 0], (23, 15, 18)), 5)
    # nose: bridge, tip, wings, columella
    n = capsule((0, -99, -4), (0, rhinion[1] - 2, rhinion[2]), 7, 7.5)
    n = smin(n, capsule((0, rhinion[1] - 2, rhinion[2]), tip + [0, 11.5, 0], 7.5, 11), 5)
    n = smin(n, ellipsoid((NOSE_HALF - 8.5, tip[1] + 17, tip[2] - 5), (8.5, 13, 8)), 9)
    n = smin(n, capsule(tip + [0, 9, -5], (0, -115, -59), 5, 5), 5)
    d = smin(d, n, 9)
    d = smin(d, ellipsoid(EYE, (EYE_R + 2.0,) * 3), 3)
    return d


base = face(1.0, flesh_skin)


def skin_y(x, z, field):
    """Front skin position on the line at (x, z)."""
    i, k = index(np.array([x, 0, z]))[[0, 2]]
    col = field[i, :, k]
    j = int(np.argmax(col < 0))
    return ax[1][j] - H * col[j] / (col[j] - col[j - 1])


MX = np.linspace(0, MOUTH_HALF, 9)
MY = np.array([skin_y(x, MOUTH_Z, base) for x in MX])
MY = np.polyval(np.polyfit(MX ** 2, MY, 2), MX ** 2)       # smooth, symmetric arc


def finish(d):
    """Lips, mouth line, nostrils and the opening between the lids."""
    d = d.copy()
    box = tuple(slice(*np.searchsorted(q, r)) for q, r in zip(
        ax, ((-60, 60), (MY.min() - 33, MY.max() + 33), (MOUTH_Z - 36, MOUTH_Z + 36)), strict=True))
    grid = AX[box[0]], Y[:, box[1]], Z[:, :, box[2]]
    m = d[box]
    segments = [(MX[i], MX[i + 1], MY[i], MY[i + 1]) for i in range(len(MX) - 1)]
    for a, b, ya, yb in segments:
        ra, rb = (np.clip(1 - (q / MOUTH_HALF) ** 2, 0, 1) ** .8 for q in (a, b))
        up = capsule((a, ya + 2.2, MOUTH_Z + 1 + 3.4 * ra), (b, yb + 2.2, MOUTH_Z + 1 + 3.4 * rb), 1.2 + 3.5 * ra, 1.2 + 3.5 * rb, grid)
        lo = capsule((a, ya + 2.6, MOUTH_Z - 1 - 4.2 * ra), (b, yb + 2.6, MOUTH_Z - 1 - 4.2 * rb), 1.2 + 4.2 * ra, 1.2 + 4.2 * rb, grid)
        m = smin(m, np.minimum(up, lo), 2.5)
    for a, b, ya, yb in segments:
        m = np.maximum(m, -capsule((a, ya - 2.2, MOUTH_Z), (b, yb - 2.2, MOUTH_Z), 1.5, 1.5, grid))
    d[box] = m
    d = np.maximum(d, -ellipsoid((8.0, tip[1] + 13, tip[2] - 13), (3.6, 5.5, 6)))
    q = np.clip(1 - ((AX - EYE[0]) / 15.5) ** 2, 0, 1)
    slot = np.maximum((Z - EYE[2]) - 4.4 * q, -(Z - EYE[2]) - 4.0 * q)
    slot = np.maximum(slot, np.abs(AX - EYE[0]) - 15.5)
    d = np.maximum(d, -np.maximum(slot, Y - EYE[1] - 2))
    return ndi.gaussian_filter(np.maximum(d, -190 - Z), .7)


skin = finish(base)
lab, _ = ndi.label(skin < 0)
skin = np.where((lab > 0) & (lab != np.bincount(lab.ravel())[1:].argmax() + 1), 1, skin)
v, f = surface(skin)
# keep the outer surface only (drop closed pockets)
e = np.vstack([f[:, :2], f[:, 1:]])
_, comp = connected_components(coo_matrix((np.ones(len(e)), e.T), (len(v), len(v))), directed=False)
keep = comp == np.bincount(comp).argmax()
f = f[keep[f[:, 0]]]
new = np.cumsum(keep) - 1
v, f = v[keep], new[f]
log.info("skin: %d vertices, %d faces", len(v), len(f))

# --- thicker tissue as a shape: move each vertex to the other surface ---------------------
high_f = face(DEPTH_HIGH, envelope(DEPTH_HIGH))
grad = np.stack([sample(ndi.gaussian_filter(g, 2), v) for g in np.gradient(base, H)], -1)
grad /= np.linalg.norm(grad, axis=1)[:, None].clip(1e-6)
shift = np.zeros(len(v))
for _ in range(25):
    p = v + grad * shift[:, None]
    shift -= .6 * (sample(high_f, p) - sample(base, v)).clip(-4, 4)
shift = shift.clip(0, 22)


BLUR = 5 / H
cell = tuple(index(v).T)


def spread(c):
    g = np.zeros(SHAPE, np.float32)
    np.add.at(g, cell, c)
    return sample(ndi.gaussian_filter(g, BLUR), v)


crowd = spread(1)


def blur(q):
    """Average a per-vertex quantity over about 5 mm of space. Averaging along mesh edges
    instead leaves speckles, because marching cubes makes sliver triangles."""
    return np.stack([spread(c) / crowd for c in q.reshape(len(q), -1).T], -1).reshape(q.shape)


thick = blur(grad * shift[:, None])
log.info("thicker shape: moves %.1f mm at most", shift.max())


def ramp(q):
    q = np.clip(q, 0, 1)
    return q * q * (3 - 2 * q)


# --- shapes for the guessed parts ---------------------------------------------------------
a = np.abs(v[:, 0])
nose_w = ramp((34 - np.linalg.norm((v - (tip + [0, 14, 2])) / [1, 1, 1.15], axis=1)) / 18)
nose_big = nose_w[:, None] * (v - [0, -104, -20]) * [.35, .5, .3]
nose_wide = np.c_[nose_w * v[:, 0] * .4, np.zeros((len(v), 2))]
my = np.interp(a, MX, MY)
lip_r = np.hypot((v[:, 2] - MOUTH_Z) / 11, np.minimum(v[:, 1] - my, 0) / 12)
on_lip = ramp((1.25 - lip_r) / .6) * ramp((MOUTH_HALF + 2 - a) / 8) * (v[:, 1] < my + 8)
lips = on_lip[:, None] * np.c_[np.zeros(len(v)), np.full(len(v), -4.0), np.sign(v[:, 2] - MOUTH_Z) * np.minimum(abs(v[:, 2] - MOUTH_Z), 6) * .5]

# --- what follows the jaw and the neck ----------------------------------------------------
corner_y = MY[-1]
line_z = np.interp(v[:, 1], [corner_y, -8], [MOUTH_Z, -42])
beyond = np.hypot(np.maximum(a - MOUTH_HALF, 0), np.maximum(v[:, 1] - corner_y, 0) * (a > 12))
below_line = line_z - v[:, 2]
at_corner = np.clip(a / MOUTH_HALF, 0, 1) ** 2 * (v[:, 1] < corner_y + 8) + (v[:, 1] >= corner_y + 8)   # 0 mid-mouth, 1 at the corners
part = 1 - at_corner * (1 - ramp(np.abs(below_line) / (22 + .9 * beyond)))
jaw_w = .5 + .5 * np.sign(below_line) * part
near_jaw = cKDTree(bone["mandible/v"][::5]).query(v, workers=-1)[0]
jaw_w *= ramp((60 - near_jaw) / 38) * ramp((12 - v[:, 1]) / 25)
neck_w = ramp((-60 - v[:, 2]) / 120)


def muscle_weight(own, moving, still=()):
    """Close to a muscle, skin moves as much as the muscle does."""
    mv = np.concatenate([muscle[f"{n}_{s}/v"] for n in (*moving, *still) for s in "LR"])
    mw = np.concatenate([muscle[f"{n}_{s}/w"] * (n in moving) for n in (*moving, *still) for s in "LR"])
    near, i = cKDTree(mv).query(v, k=12, workers=-1)
    trust = ramp((26 - near[:, 0]) / 16)
    return blur(own * (1 - trust) + mw[i].mean(1) * trust)


off_mouth = ramp((np.maximum(a - MOUTH_HALF, 0) + np.maximum(v[:, 1] - corner_y, 0) - 4) / 15)
jaw_w = jaw_w * (1 - off_mouth) + muscle_weight(jaw_w, ["masseter"], ["sternocleidomastoid"]) * off_mouth
neck_w = muscle_weight(neck_w, ["trapezius", "sternocleidomastoid"]) * (1 - jaw_w)

# split the mesh along the mouth so that it can open
fv = v[f]
mouth = (np.abs(fv[:, :, 0]).max(1) < MOUTH_HALF - 1) & (fv[:, :, 1].max(1) < corner_y + 6)
below = fv[:, :, 2].mean(1) < MOUTH_Z
side = v[:, 2] < MOUTH_Z
wrong = mouth[:, None] & (side[f] != below[:, None])
dup = np.unique(f[wrong])
remap = np.full(len(v), -1)
remap[dup] = len(v) + np.arange(len(dup))
f = np.where(wrong, remap[f], f)
take = np.r_[np.arange(len(v)), dup]
v, thick, nose_big, nose_wide, lips, jaw_w, neck_w = (q[take] for q in (v, thick, nose_big, nose_wide, lips, jaw_w, neck_w))
nose_w, on_lip = nose_w[take], on_lip[take]
jaw_w[len(v) - len(dup):] = .5 - .5 * np.sign(below_line[dup]) * part[dup]

# --- colours: neutral clay, and a map of how well each area is supported -------------------
SUPPORTED, PARTLY, GUESS = np.array([(96, 150, 110), (214, 178, 92), (196, 92, 84)]) / 255
lids = ramp((20 - np.linalg.norm(np.c_[np.abs(v[:, 0]), v[:, 1:]] - EYE, axis=1)) / 4)
cheek = ramp((cKDTree(np.vstack([marks[k][0] * [s, 1, 1] for k in ("sM2", "iM2", "mr") for s in (1, -1)])).query(v)[0] - 45) / -15)
throat = ramp((-105 - v[:, 2]) / 25) * ramp((near_jaw[take] - 12) / 15)
guess = np.clip(np.maximum.reduce([nose_w, on_lip, lids, throat]), 0, 1)[:, None]
evidence = SUPPORTED * (1 - cheek[:, None]) + PARTLY * cheek[:, None]
evidence = evidence * (1 - guess) + GUESS * guess
CLAY = np.array([.70, .56, .47])
clay = CLAY * (1 - .55 * on_lip[:, None]) + np.array([.62, .40, .36]) * .55 * on_lip[:, None]


# --- ear, built around its attachment and placed by the rig --------------------------------
def ear():
    h = .7
    g = [np.arange(-14, 16, h), np.arange(-24, 28, h), np.arange(-40, 40, h)]
    x, y, z = np.meshgrid(*g, indexing="ij")
    wide = 17 + 3.5 * np.clip(z / 30, -1, 1)
    rim = np.hypot(y / wide, z / 32)
    plate = np.maximum(np.abs(x - 1 - 4 * np.clip(y / 20, -.5, 1)) - 1.6, (rim - .97) * 16)
    helix = np.hypot((rim - .92) * 18, x - 3 - 4 * np.clip(y / 20, -.5, 1)) - 2.6
    helix = np.where((y < -8) & (z < 2), 9., helix)
    rim2 = np.hypot((y - 1) / 10.5, (z + 1) / 19)
    anti = np.hypot((rim2 - 1) * 12, x - 2.5 - 4 * np.clip(y / 20, -.5, 1)) - 2.0
    anti = np.where(y < -5, 9., anti)
    grid = x, y, z
    tragus = ellipsoid((3, -12, -3), (4, 4, 6), grid)
    lobe = ellipsoid((2, -2, -29), (3.2, 9, 9), grid)
    root = ellipsoid((-6, -5, -2), (9, 9, 17), grid)
    d = plate
    for q in (helix, anti, tragus, lobe, root):
        d = smin(d, q, 2.5)
    d = np.maximum(d, -ellipsoid((5, -3, -4), (6, 6.5, 9), grid))
    return surface(ndi.gaussian_filter(np.pad(d, 2, constant_values=9), .8), h, [q[0] - 2 * h for q in g])


ear_v, ear_f = ear()
ear_at = np.array([0, 12.0, -28.0])
row = skin[:, index(ear_at)[1], index(ear_at)[2]]
ear_at[0] = ax[0][np.flatnonzero(row < 0).max()]

# distance to the skin and ears, for draping hair
around = np.minimum(skin, ellipsoid(ear_at + [2, 0, 0], (11, 17, 32)))[::2, ::2, ::2].astype(np.float16)

# --- check and save ------------------------------------------------------------------------
measured = {n: [d, round(float(got[2 * i]), 1)] for i, (n, (_, d)) in enumerate(marks.items())}
report = {"nose_tip": tip.round(1).tolist(), "nose_projection_mm": round(projection, 1),
          "depth_mm_published_then_model": measured}
log.info(json.dumps(report))
for n, (d, g) in measured.items():
    # the masseter is deliberately larger than in living people, so the cheek over it is deeper
    assert -1.5 < g - d < (3 if n == "mr" else 1.5), (n, d, g)
(OUT / "face_report.json").write_text(json.dumps(report, indent=1) + "\n")
np.savez(OUT / "face_data.npz", v=v, f=f, clay=clay, evidence=evidence, jaw_w=jaw_w, neck_w=neck_w, tissue_depth=thick,
         nose_size=nose_big, nose_width=nose_wide, lip_fullness=lips, ear_v=ear_v, ear_f=ear_f, ear_at=ear_at,
         ear_clay=CLAY, guess=GUESS, mouth_z=MOUTH_Z, eye=EYE, eye_r=EYE_R,
         skin_d=around, skin_lo=LO, skin_step=2 * H)
