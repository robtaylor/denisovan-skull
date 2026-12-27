"""Render views: blender -b -P scripts/render.py -- outdir view[,view] mesh.ply ..."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import views  # noqa: E402

outdir, names, *files = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in files:
    bpy.ops.wm.ply_import(filepath=f)
    bpy.context.object.data.shade_smooth()
views.setup(265, 1000)
for name in names.split(","):
    views.shoot(f"{outdir}/{name}.png", name, (0, 0, -20))
