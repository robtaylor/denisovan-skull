"""Build output/denisovan_rig.blend:  blender -b --python-exit-code 1 -P scripts/rig.py

Select the CONTROLS object, then Object Properties > Custom Properties for the sliders.
Drivers use simple expressions only, so the file needs no auto-run permission.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import muscles as mus  # noqa: E402

data = dict(np.load(ROOT / "output/rig_data.npz"))  # decompress once
meta = json.loads(str(data["meta"]))
FIT = meta["stretch_mm"]
FIT_EXPR = f"a/{FIT:.6f}"
STRAIGHTEN_DEG = 30   # jaw opening at which the masseter "straighten" shape is exact

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", .001
sc.unit_settings.length_unit = "MILLIMETERS"

mat = bpy.data.materials.new("provenance")
mat.use_nodes = True
nt = mat.node_tree
att = nt.nodes.new("ShaderNodeVertexColor")
att.layer_name = "Col"
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Roughness"].default_value = .7
nt.links.new(att.outputs["Color"], bsdf.inputs["Base Color"])


def empty(name, loc, parent=None, size=12):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type, o.empty_display_size = "PLAIN_AXES", size
    sc.collection.objects.link(o)
    o.parent, o.location = parent, loc
    return o


def new_mesh_obj(name, verts, faces, rgba, parent, collection=None):
    """rgba is one 0-1 sRGB colour per vertex."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.color_attributes.new("Col", "BYTE_COLOR", "POINT").data.foreach_set("color_srgb", rgba.astype(np.float32).ravel())
    me.shade_smooth()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    (collection or sc.collection).objects.link(o)
    o.parent = parent
    return o


def add_key(o, name, co, expr, **props):
    """Shape key at coordinates co, driven by a slider expression."""
    if not o.data.shape_keys:
        o.shape_key_add(name="Basis")
    k = o.shape_key_add(name=name)
    k.data.foreach_set("co", co.astype(np.float32).ravel())
    k.slider_max = 2
    drive(k, "value", None, expr, **props)


def hook(o, target, weights):
    """Make vertices follow target by weight, without moving them now."""
    vg = o.vertex_groups.new(name="follow")
    for i in np.flatnonzero(weights > 0):
        vg.add([int(i)], float(weights[i]), "REPLACE")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    hk = o.modifiers.new("follow", "HOOK")
    hk.object, hk.vertex_group, hk.falloff_type = target, "follow", "NONE"
    hk.matrix_inverse = target.evaluated_get(dg).matrix_world.inverted() @ o.evaluated_get(dg).matrix_world


def mesh_obj(name, parent, origin):
    v = data[f"{name}/v"] - np.array(origin)
    un = data.get(f"{name}/unstretch")
    o = new_mesh_obj(name, v if un is None else v + un, data[f"{name}/f"], data[f"{name}/c"] / 255, parent)
    if un is not None:
        add_key(o, "ramus_fit", v, FIT_EXPR, a="ramus_lengthening_mm")
    return o


SLIDERS = {  # name: (default, min, max, description)
    "head_pitch_deg": (0, -30, 30, "Head tilt from the level (Frankfurt) position; + is chin up"),
    "neck_lean_deg": (15, -10, 60, "Overall forward lean of the neck; 0 is vertical"),
    "neck_curve_deg": (44, -10, 60, "Total C1-C7 lordosis; 0 is straight. Published means: modern 40, Neanderthal 48"),
    "neck_length": (1, .75, 1.3, "Neck length relative to the default"),
    "vertebra_size": (1, .85, 1.3, "Vertebra breadth and depth relative to default"),
    "jaw_open_deg": (0, 0, 35, "Jaw opening about the condyles"),
    "jaw_forward_mm": (0, -2, 8, "Forward slide of the condyles"),
    "jaw_drop_mm": (0, -2, 5, "Extra joint space beyond the 2 mm default"),
    "ramus_lengthening_mm": (FIT, 0, 20, "Ramus height added to Penghu 1; 0 is the raw fossil"),
    "temporalis_bulk": (1, mus.LOW, mus.HIGH, "Temporalis thickness; 1 is about living-human size, the default is scaled to Harbin"),
    "masseter_bulk": (1, mus.LOW, mus.HIGH, "Masseter thickness; 1 is about living-human size, the default is scaled to Harbin"),
    "neck_muscle_bulk": (1, mus.NECK_LOW, mus.NECK_HIGH, "Thickness of all neck muscles"),
}
ctrl = empty("CONTROLS", (0, -170, 60), size=20)
ctrl.empty_display_type = "SPHERE"
for name, (d, lo, hi, txt) in SLIDERS.items():
    ctrl[name] = float(d)
    ctrl.id_properties_ui(name).update(min=float(lo), max=float(hi), soft_min=float(lo),
                                       soft_max=float(hi), default=float(d), description=txt)


def drive(owner, path, index, expr, **props):
    dr = (owner.driver_add(path) if index is None else owner.driver_add(path, index)).driver
    for var, prop in props.items():
        x = dr.variables.new()
        x.name = var
        x.targets[0].id = ctrl
        x.targets[0].data_path = f'["{prop}"]'
    dr.expression = expr
    assert dr.is_simple_expression, expr


S, J = meta["skull_pivot"], meta["jaw_pivot"]
skull = empty("SKULL_PIVOT", S)
drive(skull, "rotation_euler", 0, "-radians(a)", a="head_pitch_deg")
jaw = empty("JAW_PIVOT", Vector(J) - Vector(S), skull)
drive(jaw, "rotation_euler", 0, "radians(a)", a="jaw_open_deg")
drive(jaw, "location", 1, f"{J[1] - S[1]}-a", a="jaw_forward_mm")
drive(jaw, "location", 2, f"{J[2] - S[2]}-a", a="jaw_drop_mm")
for n in ("cranium", "upper_M2_mirrored", "upper_teeth"):
    mesh_obj(n, skull, S)
for n in ("mandible", "lower_teeth"):
    mesh_obj(n, jaw, J)

joint = empty("NECK_C1", S)
drive(joint, "rotation_euler", 0, "radians(a-b/2)", a="neck_lean_deg", b="neck_curve_deg")
for n in ["C1", *meta["neck_pivots"]]:
    if n != "C1":
        y, z = meta["neck_pivots"][n]
        joint = empty(f"NECK_{n}", (0, y, z), joint, 8)
        drive(joint, "rotation_euler", 0, "radians(b/6)", b="neck_curve_deg")
        drive(joint, "location", 1, f"{y}*a", a="vertebra_size")
        drive(joint, "location", 2, f"{z}*a", a="neck_length")
    o = mesh_obj(n, joint, (0, 0, 0))
    for i, p in enumerate(("vertebra_size", "vertebra_size", "neck_length")):
        drive(o, "scale", i, "a", a=p)

# --- chewing muscles ---------------------------------------------------------------
muscle_col = bpy.data.collections.new("Muscles")
sc.collection.children.link(muscle_col)
bpy.context.view_layer.update()
cran = mus.Bone(data["cranium/v"], data["cranium/f"])
jawb = mus.Bone(data["mandible/v"], data["mandible/f"])
jaw_kd = KDTree(len(data["mandible/v"]))
for i, p in enumerate(data["mandible/v"]):
    jaw_kd.insert(p, i)
jaw_kd.balance()
stats, sheets = {}, {}
O = np.array(S)
SIDES = (("L", 1), ("R", -1))
FIBRE = np.tile(np.repeat(np.arange(mus.NU), mus.NT) % 4 < 2, 2)
FIBRE_RGBA = np.c_[np.where(FIBRE[:, None], (128, 38, 48), (152, 56, 62)) / 255, np.ones(len(FIBRE))]
BUILD = {"temporalis": lambda s: mus.temporalis(cran, s), "masseter": lambda s: mus.masseter(cran, jawb, s)}
for side, sgn in SIDES:
    for kind, build in BUILD.items():
        sheet, w = build(sgn)
        (thin, faces), (thick, _), (mid, _) = (mus.closed(*sheet(b)) for b in (mus.LOW, mus.HIGH, 1.0))
        sheets[kind, sgn] = np.array(sheet(mus.LOW)), np.array(sheet(mus.HIGH))
        ww = np.r_[w.ravel(), w.ravel()]
        off = np.array([data["mandible/unstretch"][jaw_kd.find(p)[1]] for p in mid]) * ww[:, None]
        rest = thin + off - O
        o = new_mesh_obj(f"{kind}_{side}", rest, faces[:, ::sgn], FIBRE_RGBA, skull, muscle_col)
        add_key(o, "ramus_fit", thin - O, FIT_EXPR, a="ramus_lengthening_mm")
        # muscles thin as the jaw opens and stretches them
        add_key(o, "bulk", thick + off - O, f"max(0,a*(1-b*0.01)-{mus.LOW})/{mus.HIGH - mus.LOW}",
                a=f"{kind}_bulk", b="jaw_open_deg")
        if kind == "masseter":
            g = mid.reshape(2, mus.NU, mus.NT, 3)
            ends = np.broadcast_to(g[:, :, -1:], g.shape).reshape(-1, 3)
            add_key(o, "straighten", rest + mus.straighten(mid, ends, ww, STRAIGHTEN_DEG), f"a/{STRAIGHTEN_DEG}", a="jaw_open_deg")
        hook(o, jaw, ww)
        c = mid.reshape(2, mus.NU, mus.NT, 3).mean(0)
        c0 = c + off[:mus.NU * mus.NT].reshape(c.shape)
        length, raw = (float(np.linalg.norm(np.diff(q, axis=1), axis=2).sum(1).mean()) for q in (c, c0))
        d = c[mus.NU // 2, -1] - c[mus.NU // 2, 0]
        stats[f"{kind}_{side}"] = {
            "fibre_length_mm": round(length), "fibre_length_raw_penghu_ramus_mm": round(raw),
            "mid_fibre_lean_from_vertical_deg": round(float(np.degrees(np.arctan2(d[1], -d[2]))))}
    stats[f"arch_opening_cm2_{side}"] = round(mus.gap_area(cran, sgn) / 100, 1)


def bulk_area(kind, sgn, b):
    """Area at slider value b, using the same blended shapes as the rig."""
    lo, hi = sheets[kind, sgn]
    return mus.area_cm2(kind, *(lo + (hi - lo) * (b - mus.LOW) / (mus.HIGH - mus.LOW)))


for kind, target in mus.TARGET_CM2.items():
    grid = np.linspace(mus.LOW, mus.HIGH, 21)
    curve = np.array([(bulk_area(kind, 1, b) + bulk_area(kind, -1, b)) / 2 for b in grid])
    assert curve[0] < target < curve[-1], (kind, curve, target)
    best = round(float(np.interp(target, curve, grid)), 2)
    ctrl[f"{kind}_bulk"] = best
    ctrl.id_properties_ui(f"{kind}_bulk").update(default=best)
    stats[f"{kind}_default"] = {"bulk": best, "target_cm2": round(target, 1), "area_L": round(bulk_area(kind, 1, best), 1),
                                "area_R": round(bulk_area(kind, -1, best), 1), "area_at_bulk_1": round(float(np.interp(1, grid, curve)), 1)}

# --- neck muscles --------------------------------------------------------------------
bpy.context.view_layer.update()
neck_col = bpy.data.collections.new("Neck muscles")
sc.collection.children.link(neck_col)
c7 = bpy.data.objects["NECK_C7"]
chest = empty("CHEST", (0, 0, 0), size=15)   # moves with C7 but does not turn with it
chest.constraints.new("COPY_LOCATION").target = c7
bpy.context.view_layer.update()
c7m = np.array(c7.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
for side, sgn in SIDES:
    for kind, spec in mus.NECK.items():
        sheet, w = mus.neck_sheet(kind, cran, sgn, c7m)
        (thin, faces), (thick, _) = (mus.closed(*sheet(b)) for b in (mus.NECK_LOW, mus.NECK_HIGH))
        volume = np.einsum("ij,ij->", thin[faces[:, 0]], np.cross(thin[faces[:, 1]], thin[faces[:, 2]]))
        o = new_mesh_obj(f"{kind}_{side}", thin - O, faces if volume > 0 else faces[:, ::-1], FIBRE_RGBA, skull, neck_col)
        add_key(o, "bulk", thick - O, f"(a-{mus.NECK_LOW})/{mus.NECK_HIGH - mus.NECK_LOW}", a="neck_muscle_bulk")
        hook(o, c7 if spec["space"] == "local" else chest, np.r_[w.ravel(), w.ravel()])
        stats[f"{kind}_{side}"] = {"mid_area_cm2": round(mus.section_area(*sheet(1.0), mus.NT // 2) / 100, 1)}
print("STATS", json.dumps(stats, indent=1))
(ROOT / "output/muscle_report.json").write_text(json.dumps(stats, indent=1) + "\n")

read = empty("READOUT", (0, -170, 30), size=8)
read["skull_to_C1_bend_deg"] = 0.0
drive(read, '["skull_to_C1_bend_deg"]', None, f"a-b/2+c-{meta['foramen_tilt_deg']}",
      a="neck_lean_deg", b="neck_curve_deg", c="head_pitch_deg")

sun = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
sun.data.energy, sun.rotation_euler = 3, (.9, .2, -.6)
sc.collection.objects.link(sun)
for o in sc.objects:
    o.select_set(o is ctrl)
bpy.context.view_layer.objects.active = ctrl
for scr in bpy.data.screens:  # open in colour, with sensible clipping for millimetres
    for area in scr.areas:
        if area.type == "VIEW_3D":
            sp = area.spaces.active
            sp.shading.type, sp.clip_start, sp.clip_end = "MATERIAL", 1, 10000
            sp.region_3d.view_distance, sp.region_3d.view_location = 600, (0, 10, -50)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "output/denisovan_rig.blend"), compress=True)
print("RIG SAVED")
