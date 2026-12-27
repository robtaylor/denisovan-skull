"""Render the pictures for scripts/video.py, which runs this inside Blender.

blender -b output/denisovan_rig.blend --python-exit-code 1 -P scripts/video_frames.py -- frames.json outdir width height
frames.json maps each picture's name to its camera and slider values.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import views  # noqa: E402

frames, outdir, width, height = sys.argv[sys.argv.index("--") + 1:]
sc, ctrl = bpy.context.scene, bpy.data.objects["CONTROLS"]
views.setup(500, int(width))        # for the camera; Eevee replaces its Workbench look, which can't show skin or hair
sc.render.resolution_y = int(height)
sc.render.engine, sc.eevee.taa_render_samples = "BLENDER_EEVEE", 16
sc.render.image_settings.compression = 10
sc.view_settings.view_transform = "AgX"
sc.world.color = (.035, .04, .05)
sc.camera.data.shift_x = -.17       # leaves room for the captions on the left
bpy.data.objects.remove(bpy.data.objects["key"])
rig = bpy.data.objects.new("lights", None)          # the lights turn with the camera
sc.collection.objects.link(rig)
for name, energy, angles in (("key", 3.2, (50, 0, -35)), ("fill", 1.1, (75, 0, 50)), ("rim", 2.5, (-60, 0, 25))):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
    light.data.energy, light.data.angle = energy, .35
    light.parent, light.rotation_euler = rig, [math.radians(a) for a in angles]
    sc.collection.objects.link(light)

sliders = [k for k, v in ctrl.items() if isinstance(v, float)]
for name, now in json.loads(Path(frames).read_text()).items():
    if any(ctrl[k] != now[k] for k in sliders):
        for k in sliders:
            ctrl[k] = float(now[k])
        ctrl.update_tag()
    turn = Euler((0, 0, math.radians(now["turn"])))
    rig.rotation_euler = turn
    towards = turn.to_matrix() @ Matrix.Rotation(-math.radians(now["tilt"]), 3, "X") @ Vector((0, -1, 0))
    sc.camera.data.ortho_scale = now["width"]
    views.shoot(f"{outdir}/{name}.png", towards, (0, 0, now["height"]))
