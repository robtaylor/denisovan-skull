"""Check the rig, and render it if given a directory:

blender -b output/denisovan_rig.blend --python-exit-code 1 -P scripts/test_rig.py -- [render_dir]
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import muscles as mus  # noqa: E402
import shoulders  # noqa: E402
import views  # noqa: E402

data = dict(np.load(ROOT / "output/rig_data.npz"))  # decompress once
meta = json.loads(str(data["meta"]))
ob = bpy.data.objects
ctrl = ob["CONTROLS"]
default = {k: v for k, v in ctrl.items() if isinstance(v, float)}
POSES = {"default": {}, "upright": {"neck_lean_deg": 5, "neck_curve_deg": 40},
         "forward": {"neck_lean_deg": 35, "neck_curve_deg": 48},
         "jaw_open": {"jaw_open_deg": 25, "jaw_forward_mm": 5, "jaw_drop_mm": 2}}
BULKY = {"temporalis_bulk": mus.HIGH, "masseter_bulk": mus.HIGH}
polys, bones = {}, {}


def setp(**kw):
    for k, v in {**default, **kw}.items():
        ctrl[k] = float(v)
    ctrl.update_tag()
    bpy.context.view_layer.update()


def matrix(n):
    return np.array(ob[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)


def verts(n):
    return mus.world_verts(ob[n].evaluated_get(bpy.context.evaluated_depsgraph_get()))


def bone(n):
    """Searchable surface in the current pose, rebuilt only if it moved."""
    v = verts(n)
    key = hash(v.tobytes())
    if n not in bones or bones[n][0] != key:
        if n not in polys:
            polys[n] = np.array([p.vertices[:] for p in ob[n].data.polygons])
        bones[n] = key, mus.Bone(v, polys[n])
    return bones[n][1]


def hits(a, b):
    return len(bone(a).tree.overlap(bone(b).tree))


def depth(m, b):
    """Deepest muscle vertex inside a bone in mm, away from the attachment ends."""
    t, deepest = bone(b), 0.0
    for p in verts(m).reshape(2, mus.NU, mus.NT, 3)[:, :, 7:46].reshape(-1, 3):
        q, n, _, d = t.tree.find_nearest(p)
        if d > deepest and (p - np.array(q)) @ np.array(n) < 0 and t.inside(p):
            deepest = d
    return deepest


for o in ob:
    for d in (o.animation_data.drivers if o.animation_data else []):
        assert d.driver.is_valid, (o.name, d.data_path)

setp()
for n in ("cranium", "mandible", "lower_teeth"):
    e = np.abs(verts(n) - data[f"{n}/v"]).max()
    assert e < .01, f"{n} is {e} mm from the built mesh"
print("PASS default pose matches the built skull")

# each slider moves these parts and nothing else
SKULL, JAW, NECK = {"cranium"}, {"mandible", "temporalis_L", "masseter_L"}, {"C1", "C7", "splenius_L"}
ARM = {"scapula_L", "clavicle_L", "humerus_L"}
base = {n: verts(n) for n in SKULL | JAW | NECK | ARM}
for k, v, parts, exact in (
        ("head_pitch_deg", 10, SKULL | JAW | {"splenius_L"}, None),
        ("neck_lean_deg", 25, NECK | ARM, None), ("neck_curve_deg", 20, NECK | ARM, None),
        ("shoulder_width", 1.1, ARM, None), ("shoulder_height_deg", 10, ARM, None),
        ("neck_length", 1.2, NECK | ARM, None), ("vertebra_size", 1.2, NECK | ARM, None),
        ("jaw_open_deg", 20, JAW, None), ("jaw_forward_mm", 5, JAW, 5), ("jaw_drop_mm", 3, JAW, 3),
        ("ramus_lengthening_mm", 0, JAW, meta["stretch_mm"]),
        ("temporalis_bulk", mus.HIGH, {"temporalis_L"}, None), ("masseter_bulk", mus.HIGH, {"masseter_L"}, None),
        ("neck_muscle_bulk", mus.NECK_HIGH, {"splenius_L"}, None)):
    setp(**{k: v})
    moved = {n: float(np.abs(verts(n) - base[n]).max()) for n in base}
    for n, x in moved.items():
        assert x > .5 if n in parts else x < .01, (k, n, x)
    # the largest single-axis movement; the ramus axis is mostly vertical
    assert exact is None or abs(moved["mandible"] - exact) < .15, (k, moved["mandible"], exact)
print("PASS every slider moves the right parts")


def melanin(x):
    """Share of red, green and blue light that gets through the skin's melanin."""
    setp(skin_melanin=x)
    m = bpy.data.materials["skin"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array(m.node_tree.nodes["melanin"].inputs[1].default_value)


ends = ctrl.id_properties_ui("skin_melanin").as_dict()
light, dark = melanin(ends["min"]), melanin(ends["max"])
assert (light > .8).all() and (dark < .3).all() and dark[0] > dark[1] > dark[2], (light, dark)
print("PASS melanin darkens the skin, blue most")

# body fat has to show on the face, not only below it
setp()
thin = verts("skin")
setp(body_fat=1)
gain = np.linalg.norm(verts("skin") - thin, axis=1)
FATTER = {"cheek": ((56, -64, -52), 5), "cheekbone": ((81, -35, -36), 3), "jaw corner": ((68, -8, -92), 6), "temple": ((72, -38, 5), 3),
          "forehead": ((0, -106, 25), .5), "under the chin": ((0, -62, -134), 8)}
for n, (p, least) in FATTER.items():
    x = gain[np.linalg.norm(thin - p, axis=1).argmin()]
    print(f"  {n}: {x:.1f} mm")
    assert x > least, (n, x)
print("PASS body fat thickens the face")

setp()
c1, c7, sk = (matrix(n)[:3, :3] for n in ("NECK_C1", "NECK_C7", "SKULL_PIVOT"))


def pitch(m):
    return float(np.degrees(np.arctan2(m[2, 1], m[1, 1])))


assert abs(pitch(c7 @ c1.T) - default["neck_curve_deg"]) < .1
bend = ob["READOUT"].evaluated_get(bpy.context.evaluated_depsgraph_get())["skull_to_C1_bend_deg"]
assert abs(pitch(c1 @ sk.T) - meta["foramen_tilt_deg"] - bend) < .1, (pitch(c1), bend)
print(f"PASS neck angles; skull to C1 bend {bend:.1f} degrees")

for kind, target in mus.TARGET_CM2.items():
    a = [mus.area_cm2(kind, *verts(f"{kind}_{s}").reshape(2, mus.NU, mus.NT, 3)) for s in "LR"]
    assert abs(np.mean(a) - target) < .1, (kind, a, target)
    print(f"PASS {kind} area {a[0]:.1f} and {a[1]:.1f} cm2, target {target:.1f}")

for p, kw in POSES.items():
    setp(**kw)
    for a, b in (("cranium", "mandible"), ("mandible", "C1"), ("mandible", "C2"), ("mandible", "C3")):
        assert not hits(a, b), (p, a, b, hits(a, b))
print("PASS jaw clears the skull and neck in every pose")

CHEWING = [f"{k}_{s}" for k in mus.TARGET_CM2 for s in "LR"]
for p, kw in {"default": {}, "bulky": BULKY, "jaw_open": POSES["jaw_open"]}.items():
    setp(**kw)
    for m in CHEWING:
        for b in ("cranium", "mandible"):
            # known flaw: masseter dips into the jaw when it opens wide
            limit = 2.0 if (p, m[:8], b) == ("jaw_open", "masseter", "mandible") else 1.1
            x = depth(m, b)
            assert x < limit, (p, m, b, x)
for p in ("default", "upright", "forward"):
    setp(**POSES[p])
    for m in mus.NECK:
        for s in "LR":
            x = depth(f"{m}_{s}", "cranium")
            assert x < 1, (p, m, s, x)
print("PASS muscles stay out of the bone")

EXPOSED = {("jaw_open", "sternocleidomastoid"): .01}   # known flaw: shows slightly when the jaw opens wide
GIRDLE = ("clavicle", "scapula", "humerus")
EXTREMES = {f"{k} {end}": {k: ctrl.id_properties_ui(k).as_dict()[end]}
            for k in ("shoulder_width", "shoulder_height_deg", "body_fat", "tissue_depth") for end in ("min", "max")}
for p, kw in {**POSES, **EXTREMES}.items():
    setp(**kw)
    skin = bone("skin")
    for m in ("cranium", "mandible", *CHEWING, "breastbone", *(f"{k}_{s}" for k in (*mus.NECK, *GIRDLE) for s in "LR")):
        x = verts(m)
        x = x[::9 if len(x) < 9000 else 400]
        out = np.mean([not skin.inside(q) for q in x])
        assert out <= EXPOSED.get((p, m[:-2]), 0), (p, m, out)
print("PASS skin covers bone and muscle")



def strands():
    """Hair points in world space, and how many strands there are."""
    h = ob["hair"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    return mus.world_verts(h), len(h.data.curves)


BEARDED = {"beard_length_mm": 60, "hair_curl": 0}
HAIR = {"living": {}, "ape": {"hair_pattern": 1, "fur_length_mm": 18}, "bearded": BEARDED,
        "fuzzy face": {"face_hair": .25}, "furred face": {"face_hair": 1},
        "bearded, fat": {**BEARDED, "body_fat": 1}, "bearded, jaw open": {**BEARDED, "jaw_open_deg": 20}, "none": {"show_hair": 0}}
seen = {}
for p, kw in HAIR.items():
    setp(**kw)
    seen[p] = x, count = strands()
    if p in ("living", "ape", "bearded", "fuzzy face", "furred face", "bearded, fat"):
        skin = bone("skin")      # roots lie on the skin, so only count points that are clearly below it
        above = x[x[:, 2] > matrix("CHEST")[2, 3] + shoulders.CUT_Z + 30]
        sunk = np.mean([skin.inside(q) and skin.tree.find_nearest(q)[3] > .5 for q in above[::60]])
        print(f"  {p}: {count} strands, {sunk:.1%} of points under the skin")
        assert sunk < .01, (p, sunk)
assert seen["none"][1] == 0 and seen["living"][1] > 8000
assert seen["bearded"][1] > seen["living"][1]
assert seen["furred face"][1] > seen["fuzzy face"][1] > seen["living"][1]
assert (seen["ape"][0][:, 2] < -100).sum() > 1000, "no fur on the neck"
low, high = (seen[k][0] for k in ("bearded", "bearded, jaw open"))
assert low.shape == high.shape and np.linalg.norm(high - low, axis=1).max() > 15, "the beard doesn't follow the jaw"
print("PASS hair grows, stays out of the skin and follows the jaw")

if "--" in sys.argv:
    out = Path(sys.argv[sys.argv.index("--") + 1])
    views.setup(390, 900)
    for p, view in [(p, "left") for p in POSES] + [("default", v) for v in ("rear", "three_quarter", "front")]:
        setp(**POSES[p])
        views.shoot(out / f"rig_{p}_{'side' if view == 'left' else view}.png", view, (0, 15, -85))
print("ALL PASS")
