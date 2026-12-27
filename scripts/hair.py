"""Head and facial hair, from human-like growth to ape-like fur. Used by scripts/rig.py.

Runs inside Blender's Python (numpy, bpy and mathutils only). Each strand is grown once at its longest,
draped over the skin. A Geometry Nodes modifier then trims, curls and moves it with the skin,
so the sliders respond without growing anything again.
"""
import bpy
import numpy as np
from mathutils import Color

SCALP, BEARD, BROW, FUR, FACE = range(5)
STRANDS = {SCALP: 18000, BEARD: 4000, BROW: 900, FUR: 60000, FACE: 20000}
LONGEST = {SCALP: 300, BEARD: 120, BROW: 8, FUR: 150, FACE: 16}   # mm
LIFT = {SCALP: 8, BEARD: 7, BROW: 1.5, FUR: 9, FACE: 1.5}          # mm; how deep the layers of hair are
BODY_Z = -160                                           # below this, fur lies down and outwards
COLOUR = (.030, .017, .010)                             # dark brown, linear
FUZZ = (.20, .12, .07)                                  # the finest face hair; judgement
# lower edge of the human hairline seen from the side: y, z
HAIRLINE = np.array([(-90, 66), (-70, 56), (-56, 42), (-42, 26), (-24, 12), (-14, -26), (-4, -30),
                     (2, -6), (20, -8), (30, -40), (60, -62), (110, -74)])


def ramp(q):
    q = np.clip(q, 0, 1)
    return q * q * (3 - 2 * q)


def unit(q):
    return q / np.linalg.norm(q, axis=-1, keepdims=True).clip(1e-9)


class Field:
    """Distance to the skin and its direction, sampled between grid points."""

    def __init__(self, values, lo, step):
        d = values.astype(np.float32)
        self.grid = np.stack([d, *np.gradient(d)], -1)
        self.lo, self.step = np.asarray(lo, float), float(step)

    def __call__(self, p):
        """Distance and outward direction at each point."""
        q = np.clip((p - self.lo) / self.step, 0, np.array(self.grid.shape[:3]) - 1.001)
        i = q.astype(int)
        f = q - i
        out = np.zeros((len(p), 4))
        for a in range(8):
            c = np.array([a >> 2 & 1, a >> 1 & 1, a & 1])
            out += np.where(c, f, 1 - f).prod(1)[:, None] * self.grid[tuple((i + c).T)]
        return out[:, 0], unit(out[:, 1:])

    def push(self, p, clear):
        """Move points out until they clear the skin by this much."""
        d, n = self(p)
        return p + n * np.maximum(clear - d, 0)[:, None]


def masks(v, eye, ear_at, mouth_z):
    """How densely each kind of hair grows at each skin vertex. All of this is judgement."""
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    near_ear = np.hypot((y - ear_at[1]) / 14, (z - ear_at[2]) / 26)
    no_ear = np.where(x > 45, ramp((near_ear - .8) / .3), 1)
    scalp = ramp((z - np.interp(y, *HAIRLINE.T)) / 7) * no_ear
    lip = ramp((np.hypot(np.maximum(x - 24, 0) / 8, (z - mouth_z) / 11) - .9) / .4)
    cheek_line = np.interp(y, [-105, -60, -15], [-72, -66, -30])
    beard = ramp((cheek_line - z) / 10) * ramp((-4 - y) / 12) * ramp((z + 140) / 20)
    moustache = ramp((34 - x) / 8) * ramp((z - mouth_z - 2) / 4) * ramp((mouth_z + 22 - z) / 5) * (y < -90)
    beard = np.maximum(beard, moustache) * lip * no_ear
    arch = eye[2] + 25 - ((x - eye[0]) / 30) ** 2 * 7
    brow = ramp((5.5 - np.abs(z - arch)) / 3) * ramp((x - 13) / 6) * ramp((60 - x) / 10) * (y < -60)
    # apes: bare around the eyes, nose and mouth, hairy everywhere else
    bare_back = np.interp(z, [-125, -100, -60, -10, 24, 40], [-60, -52, -48, -62, -78, -130])
    fur = ramp((y - bare_back) / 14) * no_ear
    scalp = scalp * (1 + 2 * ramp((-50 - y) / 20))      # hair is combed away from the front, so more is needed there
    fur = fur * np.where(z < BODY_Z, .7, 1)               # sparser on the body, where strands lie flatter
    # what apes leave bare, for the face_hair slider; eyelids, nostrils and lips stay bare
    lids = ramp((np.hypot((x - eye[0]) / 21, (z - eye[2]) / 13) - .9) / .3)
    nose = ramp((np.hypot(x / 21, (z - mouth_z - 30) / 15) - .9) / .3)
    face = ramp((-10 - y) / 25) * ramp((z + 135) / 20) * lids * nose * lip * no_ear
    return {SCALP: scalp, BEARD: beard, BROW: brow, FUR: fur * (1 - scalp.clip(0, 1)), FACE: face * (1 - scalp.clip(0, 1))}


def comb(p, n, kind, mouth_z):
    """Direction the hair lies along the skin; weaker where the skin faces that way."""
    s = np.sign(p[:, :1]) * np.minimum(np.abs(p[:, :1]) / 25, 1)
    z = np.zeros((len(p), 1))
    if kind == BROW:
        g = np.c_[s, z + .1, z + .15]
    elif kind == BEARD:
        lip = ramp((p[:, 2:] - mouth_z) / 6) * (p[:, 1:2] < -85)     # a moustache grows sideways
        g = np.c_[s * (.1 + 1.4 * lip), z - .1, z - 1 + .5 * lip]
    elif kind == FACE:                                  # away from the nose: up the forehead, back and down the cheeks
        g = np.c_[s, z + .5, np.clip((p[:, 2:] - mouth_z - 45) / 30, -1, 1)]
    else:
        top = ramp((n[:, 2:] - .1) / .7)
        g = np.c_[s * .55, z + 1, z - .3] * top + np.c_[s * .1, z + .45, z - 1] * (1 - top)
    g = unit(g)
    if kind == FUR:                                    # down and outwards on the body
        g = np.where(p[:, 2:] < BODY_Z, unit(np.c_[s * .5, z + .15, z - 1]), g)
    return g - (g * n).sum(1, keepdims=True) * n


def grow(v, f, field, density, kind, mouth_z, rng):
    """Root positions and draped strands at full length: (nearest vertex, points)."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    chance = np.linalg.norm(np.cross(b - a, c - a), axis=1) * density[f].mean(1)
    pick = rng.choice(len(f), STRANDS[kind], p=chance / chance.sum())
    r = rng.random((len(pick), 2))
    r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
    p = a[pick] + (b - a)[pick] * r[:, :1] + (c - a)[pick] * r[:, 1:]
    here, n = field(p)
    d = unit(unit(comb(p, n, kind, mouth_z)) + n * .55 + rng.normal(0, .12, p.shape))
    lift = 2 + rng.random(len(p)) ** 1.5 * LIFT[kind]
    long = LONGEST[kind]
    along = np.r_[np.arange(0, min(long, 40), 4), np.arange(40, long + 1, 10)] if long > 40 else np.arange(0, long + 1, 4)
    path = [p]
    for s, step in zip(along[1:], np.diff(along), strict=True):
        fall = np.array([0, 0, -1.0]) * (0 if kind == BROW else min(s / 60, 1) * .6)
        settle = np.where(here > lift + 2, .35, 0)[:, None]      # fall back onto the head after a bump
        lie = .45 * comb(p, n, kind, mouth_z) * np.clip(1.5 - here / 20, 0, 1)[:, None]
        d = unit(d + (lie + fall - settle * n) * step / 5)
        q = field.push(p + d * step, lift * min(s / 15, 1) + .3)
        d = unit(q - p)
        p = p + d * step
        here, n = field(p)
        path.append(p)
    path = np.stack(path, 1)
    # gather neighbouring strands into locks
    guides = path[rng.choice(len(path), len(path) // 22, replace=False)]
    mate = np.empty(len(path), int)
    for i in range(0, len(path), 1000):
        mate[i:i + 1000] = ((path[i:i + 1000, None, 0] - guides[None, :, 0]) ** 2).sum(-1).argmin(1)
    pull = ramp(along / 70)[None, :, None] * .65
    path = path * (1 - pull) + guides[mate] * pull
    flat = path[:, 1:].reshape(-1, 3)                   # averaging can cut a corner through the skin
    for _ in range(3):
        flat = field.push(flat, 1.5)
    path[:, 1:] = flat.reshape(path[:, 1:].shape)
    corner = f[pick]
    return corner[np.arange(len(pick)), ((v[corner] - path[:, :1]) ** 2).sum(-1).argmin(1)], path


def build(fd, skin, origin, parent, collection, drive):
    """Add the hair object. drive(owner, path, index, expression, **sliders) links it to the rig."""
    v, f = fd["v"], fd["f"]
    field = Field(fd["skin_d"], fd["skin_lo"], fd["skin_step"])
    rng = np.random.default_rng(3)
    mouth_z = float(fd["mouth_z"])
    grown = {k: grow(v, f, field, m, k, mouth_z, rng) for k, m in masks(v, fd["eye"], fd["ear_at"], mouth_z).items()}
    hair = bpy.data.hair_curves.new("hair")
    hair.add_curves([path.shape[1] for _, path in grown.values() for _ in path])
    points = np.vstack([p.reshape(-1, 3) for _, p in grown.values()]) - origin
    hair.position_data.foreach_set("vector", points.astype(np.float32).ravel())
    root = np.concatenate([i for i, _ in grown.values()])
    # fat pushes every point of a strand out by as much as the skin beneath it
    fat = Field(fd["skin_fat"], fd["skin_lo"], fd["skin_step"])
    counts = [path.shape[1] for _, path in grown.values() for _ in path]
    world = points + origin
    push = field(world)[1] * fat(world)[0][:, None] - np.repeat(fd["body_fat"][root], counts, axis=0)
    hair.attributes.new("fat", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", push.astype(np.float32).ravel())
    kind = np.concatenate([np.full(len(i), k) for k, (i, _) in grown.items()])
    for name, typ, key, val in (
            ("root", "INT", "value", root.astype(np.int32)), ("kind", "INT", "value", kind.astype(np.int32)),
            ("vary", "FLOAT", "value", rng.random(len(root)).astype(np.float32)),
            ("skin_rest", "FLOAT_VECTOR", "vector", (v[root] - origin).astype(np.float32).ravel())):
        hair.attributes.new(name, typ, "CURVE").data.foreach_set(key, val)
    o = bpy.data.objects.new("hair", hair)
    collection.objects.link(o)
    o.parent = parent
    hair.materials.append(material(fd["guess"], drive))
    mod = o.modifiers.new("hair", "NODES")
    mod.node_group = nodes(skin, drive)


def nodes(skin, drive):
    g = bpy.data.node_groups.new("hair", "GeometryNodeTree")
    g.is_modifier = True
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def node(typ, **props):
        n = g.nodes.new(typ)
        for k, x in props.items():
            setattr(n, k, x)
        return n

    def link(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            g.links.new(value, socket)
        else:
            socket.default_value = value

    def math(op, *args):
        n = node("ShaderNodeMath", operation=op)
        for a, s in zip(args, n.inputs, strict=False):
            link(a, s)
        return n.outputs[0]

    def vmath(op, *args):
        n = node("ShaderNodeVectorMath", operation=op)
        for a, s in zip(args, n.inputs, strict=False):
            link(a, s)
        return n.outputs[0]

    def slider(expr, **props):
        n = node("ShaderNodeValue")
        drive(n.outputs[0], "default_value", None, expr, **props)
        return n.outputs[0]

    def attribute(name, typ):
        n = node("GeometryNodeInputNamedAttribute", data_type=typ)
        n.inputs["Name"].default_value = name
        return next(s for s in n.outputs if s.enabled and s.name == "Attribute")

    def per_curve(value, typ):
        n = node("GeometryNodeFieldOnDomain", domain="CURVE", data_type=typ)
        link(value, n.inputs[0])
        return n.outputs[0]

    kind, vary = attribute("kind", "INT"), attribute("vary", "FLOAT")

    def pick(values):
        """One value per kind of hair."""
        total = 0.0
        for k, x in values.items():
            total = math("ADD", total, math("MULTIPLY", math("COMPARE", kind, float(k), .1), x))
        return total

    ape = slider("a", a="hair_pattern")
    fur = slider("a", a="fur_length_mm")
    beard = slider("a", a="beard_length_mm")
    human = pick({SCALP: slider("a", a="hair_length_mm"), BEARD: beard, BROW: float(LONGEST[BROW])})
    apelike = pick({SCALP: fur, FUR: fur, BEARD: beard})
    length = math("ADD", math("MULTIPLY", human, math("SUBTRACT", 1.0, ape)), math("MULTIPLY", apelike, ape))
    # face_hair adds strands and lengthens them together, whatever the pattern
    face = slider("a", a="face_hair")
    present = math("LESS_THAN", math("FRACT", math("MULTIPLY", vary, 7.13)), math("POWER", face, 1.3))
    fuzz = math("MULTIPLY", present, math("ADD", 3.0, math("MULTIPLY", face, LONGEST[FACE] - 3.0)))
    length = math("ADD", length, pick({FACE: fuzz}))
    length = math("MULTIPLY", length, math("ADD", .72, math("MULTIPLY", vary, .28)))
    visible = slider("(a>0.5)*(b>0.3)", a="show_hair", b="skin_opacity")

    src = node("NodeGroupInput").outputs[0]
    drop = node("GeometryNodeDeleteGeometry", domain="CURVE")
    link(src, drop.inputs["Geometry"])
    link(math("LESS_THAN", math("MULTIPLY", length, visible), 1.0), drop.inputs["Selection"])
    trim = node("GeometryNodeTrimCurve", mode="LENGTH")
    link(drop.outputs[0], trim.inputs["Curve"])
    ends = [s for s in trim.inputs if s.name == "End"]
    link(length, ends[1])

    # move each strand with the skin at its root
    info = node("GeometryNodeObjectInfo", transform_space="RELATIVE")
    info.inputs["Object"].default_value = skin
    at = node("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT")
    link(info.outputs["Geometry"], at.inputs["Geometry"])
    link(node("GeometryNodeInputPosition").outputs[0], at.inputs["Value"])
    link(attribute("root", "INT"), at.inputs["Index"])
    follow = per_curve(vmath("SUBTRACT", at.outputs[0], attribute("skin_rest", "FLOAT_VECTOR")), "FLOAT_VECTOR")

    along = node("GeometryNodeSplineParameter").outputs["Length"]
    curl = slider("a", a="hair_curl")
    turn = math("ADD", math("MULTIPLY", along, math("ADD", .12, math("MULTIPLY", curl, .25))), math("MULTIPLY", vary, 40.0))
    wave = node("ShaderNodeCombineXYZ")
    link(math("SINE", turn), wave.inputs[0])
    link(math("COSINE", turn), wave.inputs[1])
    link(math("SINE", math("MULTIPLY", turn, 1.3)), wave.inputs[2])
    size = math("MULTIPLY", math("MULTIPLY", curl, 4.0), math("MINIMUM", math("DIVIDE", along, 25.0), 1.0))
    scaled = node("ShaderNodeVectorMath", operation="SCALE")
    link(wave.outputs[0], scaled.inputs[0])
    link(size, scaled.inputs["Scale"])

    move = node("GeometryNodeSetPosition")
    link(trim.outputs[0], move.inputs["Geometry"])
    fatter = node("ShaderNodeVectorMath", operation="SCALE")
    link(attribute("fat", "FLOAT_VECTOR"), fatter.inputs[0])
    link(slider("a", a="body_fat"), fatter.inputs["Scale"])
    link(vmath("ADD", vmath("ADD", follow, fatter.outputs[0]), scaled.outputs[0]), move.inputs["Offset"])
    thin = node("GeometryNodeSetCurveRadius")
    link(move.outputs[0], thin.inputs[0])
    tip = math("SUBTRACT", 1.0, math("MULTIPLY", node("GeometryNodeSplineParameter").outputs["Factor"], .8))
    pale = pick({FACE: math("SUBTRACT", 1.0, face)})      # fuzz is thinner and paler
    fine = math("SUBTRACT", 1.0, math("MULTIPLY", pale, .85))
    link(math("MULTIPLY", math("MULTIPLY", tip, fine), .32), thin.inputs["Radius"])
    store = node("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="CURVE")
    link(thin.outputs[0], store.inputs["Geometry"])
    store.inputs["Name"].default_value = "pale"
    link(pale, store.inputs["Value"])
    link(store.outputs[0], node("NodeGroupOutput").inputs[0])
    return g


def colour_mix(nodes):
    """A colour Mix node: its factor, two colour inputs and output."""
    n = nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    a, b = (q for q in n.inputs if q.type == "RGBA")
    return n.inputs[0], a, b, next(q for q in n.outputs if q.type == "RGBA")


def material(guess, drive):
    m = bpy.data.materials.new("hair")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    surf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    surf.inputs["Roughness"].default_value = .5
    vary, pale = nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeAttribute")
    vary.attribute_name, pale.attribute_name = "vary", "pale"
    shade = nodes.new("ShaderNodeValToRGB")
    shade.color_ramp.elements[0].color = (*(.6 * np.array(COLOUR)), 1)
    shade.color_ramp.elements[1].color = (*(1.9 * np.array(COLOUR)), 1)
    links.new(vary.outputs["Fac"], shade.inputs[0])
    fac, dark, light, tone = colour_mix(nodes)
    links.new(pale.outputs["Fac"], fac)
    links.new(shade.outputs[0], dark)
    light.default_value = (*FUZZ, 1)
    show, plain, marked, out = colour_mix(nodes)
    links.new(tone, plain)
    marked.default_value = (*Color(guess).from_srgb_to_scene_linear(), 1)
    links.new(out, surf.inputs["Base Color"])
    drive(show, "default_value", None, "a", a="show_evidence")
    return m
