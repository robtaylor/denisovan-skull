"""Shared camera and Workbench setup for renders (runs inside Blender's Python)."""
import bpy
from mathutils import Matrix, Vector

VIEWS = {"front": (0, -1, .02), "left": (1, 0, 0), "right": (-1, 0, 0), "three_quarter": (.75, -1, .22),
         "right_three_quarter": (-.8, -1, .05), "below": (0, -.35, -1), "back": (0, 1, 0), "rear": (.8, 1, -.15)}


def setup(width_mm, pixels):
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", width_mm, 5000
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.cavity_type = "STUDIO", "VERTEX", True, "BOTH"
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (.012, .013, .016)
    sc.render.resolution_x = sc.render.resolution_y = pixels


def shoot(path, view, centre):
    """Save a picture. view is a name from VIEWS, or the direction from the centre to the camera."""
    sc = bpy.context.scene
    z = Vector(VIEWS[view] if isinstance(view, str) else view).normalized()
    sc.camera.matrix_world = Matrix.Translation(Vector(centre) + z * 1000) @ z.to_track_quat("Z", "Y").to_matrix().to_4x4()
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
