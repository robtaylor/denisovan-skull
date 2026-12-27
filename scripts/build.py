# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "trimesh", "networkx", "manifold3d", "scikit-image"]
# ///
"""Composite Denisovan skull: Harbin cranium + Penghu 1 mandible.

Frame (mm): x=0 midsagittal, +x individual's left, -y anterior, +z up.
Run: uv run scripts/build.py
"""
import json
import logging
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import RBFInterpolator
from scipy.optimize import brentq
from scipy.spatial import cKDTree

from colours import PROVENANCE as COLOURS
from fit_midlines import HARBIN_PLANE, PENGHU_PLANE, load, plane_normal
from neck import PIVOTS, vertebrae

logging.basicConfig(level=logging.INFO, format="%(relativeCreated)6d ms  %(message)s")
log = logging.getLogger("build")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"

# --- observed parameters ----------------------------------------------------------
FOSSA_ROOF = np.array([60.0, -8.0, -34.4])  # deepest point of Harbin mandibular fossa, read by eye
FOSSA_TOLERANCE = .5     # mm; judgement
JOINT_SPACE = 2.0        # assumed soft-tissue gap in the jaw joint
OPENING_DEG = 1.5        # pitch that levels Penghu's tooth row with Harbin's
RAMUS_AXIS = np.array([0.0, 0.30, 1.0])  # Penghu's own backward ramus lean
_a = np.radians(OPENING_DEG)
OPENING_ROT = np.array([[1, 0, 0], [0, np.cos(_a), -np.sin(_a)], [0, np.sin(_a), np.cos(_a)]])
CONDYLE_TARGET = np.array([0, FOSSA_ROOF[1], FOSSA_ROOF[2] - JOINT_SPACE])
HINGE_BELOW_CONDYLE = 7.0  # jaw rotation axis, below the condyle top
BITE_GAP = 0.15          # clearance left between the opposing M2s


def plane_frame(yaw, roll, off):
    n = plane_normal(*np.radians([yaw, roll]))
    z = np.array([0, 0, 1.0]) - n * n[2]
    z /= np.linalg.norm(z)
    m = np.eye(4)
    m[:3, :3] = [n, np.cross(z, n), z]
    m[0, 3] = -off
    return m


def loft(rings):
    """Closed surface from equal-length rings ordered bottom to top."""
    rings = np.asarray(rings)
    k, n = rings.shape[:2]
    v = np.vstack([rings.reshape(-1, 3), rings[0].mean(0), rings[-1].mean(0)])
    i = np.arange(n)
    j = (i + 1) % n
    f = []
    for a in range(k - 1):
        b, t = a * n, (a + 1) * n
        f += [np.c_[b + i, b + j, t + j], np.c_[b + i, t + j, t + i]]
    f += [np.c_[np.full(n, k * n), j, i],
          np.c_[np.full(n, k * n + 1), (k - 1) * n + i, (k - 1) * n + j]]
    m = trimesh.Trimesh(v, np.vstack(f), process=True)
    if m.volume < 0:
        m.invert()
    assert m.is_watertight
    return m


def crown(centre, angle, md, bl, neck_z, tip_z, incisor=False, root=8.0, lean=0.0):
    """Schematic worn tooth. angle: mesiodistal axis in the xy plane (deg)."""
    up = np.sign(tip_z - neck_z)
    h = abs(tip_z - neck_z)
    # (height from neck, md scale, bl scale)
    prof = [(-root, .35, .35), (-root * .5, .6, .62), (0, .78, .82), (.25 * h, .92, .97),
            (.5 * h, 1, 1), (.8 * h, 1, .96), (.94 * h, .95, .9), (h, .82, .74)]
    if incisor:
        prof = [(-root, .4, .5), (-root * .5, .6, .8), (0, .74, .95), (.25 * h, .85, 1),
                (.5 * h, .95, .85), (.8 * h, 1, .6), (.95 * h, .98, .45), (h, .9, .32)]
    zz, ma, ba = np.array(prof).T
    s = np.linspace(zz[0], zz[-1], 40)
    ma, ba = np.interp(s, zz, ma), np.interp(s, zz, ba)
    ker = np.array([1, 2, 3, 2, 1]) / 9
    ma, ba = (np.convolve(np.pad(q, 2, mode="edge"), ker, "valid") for q in (ma, ba))
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    e = 2 / 2.6
    cx = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** e
    cy = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** e
    a = np.radians(angle)
    u, w = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    rings = []
    for q, m_, b_ in zip(s, ma, ba):
        xy = np.outer(cx * md / 2 * m_, u) + np.outer(cy * bl / 2 * b_, w) + centre
        xy[:, 1] -= lean * q
        rings.append(np.c_[xy, np.full(len(t), neck_z + up * q)])
    return loft(rings)


def mirror(mesh):
    m = mesh.copy()
    m.vertices = m.vertices * [-1, 1, 1]
    m.invert()
    return m


def smoothstep(q):
    q = np.clip(q, 0, 1)
    return q * q * (3 - 2 * q)


def paint(mesh, labels):
    mesh.visual = trimesh.visual.ColorVisuals(
        mesh, vertex_colors=np.array([(*COLOURS[c], 255) for c in labels], np.uint8))
    return mesh


# --- mandible -----------------------------------------------------------------------
def penghu_half():
    """Penghu 1 right side cut at its own midsagittal plane."""
    p = load("penghu1_mandible.stl")
    p.apply_transform(plane_frame(*PENGHU_PLANE))
    keep = trimesh.creation.box(bounds=[[-100, -100, -100], [0.01, 100, 100]])  # overlap to fuse
    half = trimesh.boolean.intersection([p, keep], engine="manifold")
    assert half.is_watertight
    return half


def coronoid():
    """Replacement for the broken coronoid tip (shape is conjecture)."""
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    rings = []
    for q in np.linspace(0, 1, 60):
        ay = 9.6 * (1 - q ** 1.7) ** .62 + .25
        ax = (2.5 * (1 - q ** 2.2) ** .6 + .2) * (.35 + .65 * smoothstep(q / .4))
        ay *= .75 + .25 * smoothstep(q / .4)
        c = np.array([-53.6 - 1.2 * q, 13.2 + 2.5 * q, 12 + 23 * q])
        rings.append(np.c_[c[0] + ax * np.cos(t) - .13 * ay * np.sin(t),
                           c[1] + ay * np.sin(t), np.full(72, c[2])])
    return loft(rings)


def ramus_field(half):
    """Unit displacement field: 0 on the corpus and tooth row, 1 on the upper ramus."""
    v = half.vertices
    m2_zone = (v[:, 0] > -38) & (v[:, 1] < 7) & (v[:, 2] < 4)
    fixed = v[(v[:, 1] < -3) | (v[:, 2] < -14) | m2_zone]
    moved = v[(v[:, 1] > 1) & (v[:, 2] > 17)]
    rng = np.random.default_rng(0)
    zone = v[m2_zone & (v[:, 1] > -10)]
    f = np.vstack([fixed[rng.choice(len(fixed), 260, replace=False)],
                   zone[rng.choice(len(zone), 120, replace=False)]])
    m = moved[rng.choice(len(moved), 160, replace=False)]
    rbf = RBFInterpolator(np.vstack([f, m]), np.r_[np.zeros(len(f)), np.ones(len(m))],
                          kernel="thin_plate_spline", smoothing=.05)
    return lambda x: np.clip(rbf(x), 0, 1)


def pose(points, stretch, w):
    """Lengthen the ramus, then seat the condyles in Harbin's fossae."""
    q = points + np.outer(w * stretch, RAMUS_AXIS)
    c = COND + stretch * RAMUS_AXIS
    return (q - [0, c[1], c[2]]) @ OPENING_ROT.T + CONDYLE_TARGET


def fossa_roof(cranium):
    """Highest point of the bone that faces down into the jaw socket, averaged over both sides."""
    p = cranium.vertices[cranium.vertex_normals[:, 2] < -.7]
    tops = []
    for side in (1, -1):
        q = p * [side, 1, 1]
        q = q[(np.abs(q - FOSSA_ROOF) < [8, 8, 9]).all(1)]
        tops.append(q[q[:, 2].argmax()])
    return np.mean(tops, 0)


def bite_gap(upper, lower):
    """Smallest vertical gap between upper tooth underside and lower tooth tops."""
    t = cKDTree(lower[:, :2])
    d, i = t.query(upper[:, :2], k=6)
    ok = d[:, 0] < .4
    return (upper[ok, 2] - lower[i[ok], 2].max(1)).min()


harbin = load("harbin_cranium.stl")
harbin.apply_transform(plane_frame(*HARBIN_PLANE))
measured = fossa_roof(harbin)
log.info("jaw socket roof: measured %s, used %s", measured.round(1), FOSSA_ROOF)
assert np.abs(measured - FOSSA_ROOF).max() < FOSSA_TOLERANCE, measured

half = penghu_half()
v = half.vertices
cond = v[(v[:, 1] > 38) & (v[:, 2] > 25)]
COND = np.array([0, cond[cond[:, 2] > cond[:, 2].max() - 5][:, 1].mean(), cond[:, 2].max()])
field = ramus_field(half)

hv = harbin.vertices
um2 = hv[(hv[:, 0] > 21) & (hv[:, 0] < 40) & (hv[:, 1] > -65) & (hv[:, 1] < -48)
         & (hv[:, 2] < -79.5) & (harbin.vertex_normals[:, 2] < -.2)]
teeth = v[(v[:, 0] < -20) & (v[:, 0] > -37) & (v[:, 1] < 5) & (v[:, 1] > -24) & (v[:, 2] > -3)]
tw = field(teeth)


def gap(s):
    return bite_gap(um2, pose(teeth, s, tw) * [-1, 1, 1])


unstretched_gap = gap(0.0)
stretch = brentq(lambda s: gap(s) - BITE_GAP, 0, 25, xtol=.02)
log.info("M2 gap with unmodified Penghu: %.1f mm -> ramus lengthened by %.1f mm",
         unstretched_gap, stretch)

log.info("joined")
joined = trimesh.boolean.union([half, coronoid()], engine="manifold")
assert joined.is_watertight
w = field(joined.vertices)
dist, _ = cKDTree(half.vertices).query(joined.vertices)
eps = .5
strain = np.linalg.norm(np.stack(
    [(field(joined.vertices + eps * e) - w) / eps for e in np.eye(3)], 1), axis=1) * stretch
kind = np.where(dist > .45, "invented", np.where(strain > .12, "stretched", "original"))

log.info("right")
right = trimesh.Trimesh(pose(joined.vertices, stretch, w), joined.faces, process=False)
left = mirror(right)
mandible = trimesh.boolean.union([right, left], engine="manifold")
assert mandible.is_watertight
_, i = cKDTree(right.vertices).query(mandible.vertices * np.where(
    mandible.vertices[:, :1] > 0, [-1, 1, 1], [1, 1, 1]))
lab = kind[i].astype("U9")
mandible_w = w[i]
lab[(mandible.vertices[:, 0] > 0) & (lab == "original")] = "mirrored"
paint(mandible, lab)

plain = trimesh.Trimesh(pose(half.vertices, 0, np.zeros(len(half.vertices))), half.faces, process=False)
plain = trimesh.boolean.union([plain, mirror(plain)], engine="manifold")

# --- teeth --------------------------------------------------------------------------
# Left M2 is real; its mirror image fills the right side.
log.info("box")
box = trimesh.creation.box(extents=[21, 17.5, 13], transform=trimesh.transformations.translation_matrix([31, -56, -78.6]))
m2 = trimesh.boolean.intersection([harbin, box], engine="manifold")
m2 = max(m2.split(only_watertight=False), key=lambda m: m.volume)
right_m2 = paint(mirror(m2), ["mirrored"] * len(m2.vertices))

occl = np.median(um2[:, 2])
# name: (x, y, md-axis angle, md, bl, incisor)
UPPER = {"I1": (5.4, -108.6, 8, 9.6, 8.2, True), "I2": (14.6, -106.4, 22, 8.0, 7.8, True),
         "C": (23.3, -100.6, 48, 8.8, 9.8, False), "P3": (28.6, -92.6, 74, 8.2, 11.4, False),
         "P4": (30.6, -84.2, 82, 8.0, 11.6, False), "M1": (31.3, -70.6, 88, 13.0, 14.0, False)}
LOWER = {"I1": (-3.7, -48.6, 0, 6.0, 7.2, True), "I2": (-10.2, -47.8, -10, 7.0, 7.6, True),
         "C": (-16.6, -43.9, -40, 8.2, 9.2, False)}
fake_upper, fake_lower = [], []
for name, (x, y, ang, md, bl, inc) in UPPER.items():
    tip = occl - (2.0 if inc else 1.2 if name == "C" else 0)
    if name in ("P3", "P4", "M1"):
        near = right.vertices[np.hypot(right.vertices[:, 0] + x, right.vertices[:, 1] - y) < 4.5]
        tip = max(near[:, 2].max() + BITE_GAP + .45, occl - 3)
    t = crown((x, y), ang, md, bl, -76.5, tip, inc, lean=.12 if inc else 0)
    fake_upper += [t, mirror(t)]
for name, (x, y, ang, md, bl, inc) in LOWER.items():
    t = crown((x, y), ang, md, bl, -7.5, 3.6 if inc else 2.2, inc, lean=.05 if inc else 0)
    t.vertices = pose(t.vertices, stretch, np.zeros(len(t.vertices)))
    fake_lower += [t, mirror(t)]
fake_teeth = trimesh.util.concatenate(fake_upper + fake_lower)
paint(fake_teeth, ["invented"] * len(fake_teeth.vertices))
paint(harbin, ["original"] * len(hv))

# --- checks -------------------------------------------------------------------------
mv = mandible.vertices
real_teeth = (v[:, 0] > -37) & (v[:, 0] < -12) & (v[:, 1] < 4.5) & (v[:, 1] > -41) & (v[:, 2] > -3)
tooth_shift = float(field(v[real_teeth]).max() * stretch)
log.info("clash")
clash = trimesh.boolean.intersection([harbin, mandible], engine="manifold")
c = mv[(mv[:, 2] > -46) & (mv[:, 1] > -20)]
report = {
    "harbin_bounding_length_mm": float(np.ptp(hv[:, 1])),
    "m2_gap_unmodified_penghu_mm": float(unstretched_gap),
    "ramus_lengthening_vertical_mm": float(stretch),
    "ramus_shift_posterior_mm": float(stretch * RAMUS_AXIS[1]),
    "max_warp_displacement_on_penghu_teeth_mm": tooth_shift,
    "vertices_by_provenance": {k: int((lab == k).sum()) for k in COLOURS},
    "bicondylar_mm": float(np.ptp(c[:, 0])),
    "ramus_height_M70a_estimate_mm": float(60 + stretch),
    "infradentale_to_prosthion_mm": float(mv[abs(mv[:, 0]) < 3][:, 1].min() - hv[abs(hv[:, 0]) < 6][:, 1].min()),
    "jaw_cranium_overlap_mm3": float(clash.volume) if len(clash.faces) else 0.0,
    "jaw_cranium_overlap_bounds": clash.bounds.round(1).tolist() if len(clash.faces) else None,
}
log.info(json.dumps(report, indent=1))
OUT.mkdir(exist_ok=True)
(OUT / "fit_report.json").write_text(json.dumps(report, indent=1) + "\n")
parts = {"cranium_harbin": harbin, "mandible_reconstructed": mandible,
         "tooth_mirrored_M2": right_m2, "teeth_hypothetical": fake_teeth}
scene = trimesh.Scene()
for n, m in parts.items():
    m.export(OUT / f"{n}.ply")
    scene.add_geometry(m, node_name=n, geom_name=n)
# printable solids
for name, items in {"print_cranium": [harbin, right_m2, *fake_upper],
                    "print_mandible": [mandible, *fake_lower]}.items():
    solid = trimesh.boolean.union(items, engine="manifold")
    solid = max(solid.split(only_watertight=False), key=lambda b: b.volume)  # drop midline sliver
    assert solid.is_watertight
    log.info("%s: %d faces, %d bodies, extents %s", name, len(solid.faces), solid.body_count,
             solid.extents.round(1))
    solid.export(OUT / f"{name}.stl")
plain.export(OUT / "comparison_mandible_unmodified.ply")
scene.export(OUT / "denisovan_skull.glb")

# --- data for the Blender rig (scripts/rig.py) --------------------------------------
axis_posed = OPENING_ROT @ RAMUS_AXIS
upper = trimesh.util.concatenate(fake_upper)
lower = trimesh.util.concatenate(fake_lower)
rig = {"meta": np.array(json.dumps({
    "stretch_mm": float(stretch), "neck_pivots": PIVOTS,
    "jaw_pivot": (CONDYLE_TARGET - [0, 0, HINGE_BELOW_CONDYLE]).tolist(),
    "skull_pivot": [0, 20.0, -57.5], "foramen_tilt_deg": 1.5}))}


def pack(name, mesh, colours, w_=None):
    rig[f"{name}/v"], rig[f"{name}/f"] = mesh.vertices, mesh.faces
    rig[f"{name}/c"] = colours
    if w_ is not None:  # vertex offsets that undo the ramus stretch
        rig[f"{name}/unstretch"] = np.outer((1 - w_) * stretch, axis_posed)


def flat(mesh, key):
    return np.tile([*COLOURS[key], 255], (len(mesh.vertices), 1))


pack("cranium", harbin, harbin.visual.vertex_colors)
pack("upper_M2_mirrored", right_m2, right_m2.visual.vertex_colors)
pack("upper_teeth", upper, flat(upper, "invented"))
pack("mandible", mandible, mandible.visual.vertex_colors, mandible_w)
pack("lower_teeth", lower, flat(lower, "invented"), np.zeros(len(lower.vertices)))
for name, m in vertebrae().items():
    pack(name, m, flat(m, "invented"))
np.savez_compressed(OUT / "rig_data.npz", **rig)
log.info("rig data written")
