"""Render two isometric KiTherm views from view.npz. Run with Blender:

    blender --background --python thermal/render_isometric.py -- view.npz top.png bottom.png
"""

import sys

import bpy
import numpy as np
from mathutils import Vector


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:]
    npz, top_png, bottom_png = argv
    data = np.load(npz)
    nodes = np.asarray(data["nodes"], dtype=np.float64)
    tris = np.asarray(data["tris"], dtype=np.int32)
    temperature = np.asarray(data["T"], dtype=np.float64)
    low, high = np.nanpercentile(temperature, [2, 98])
    unit = np.clip((temperature - low) / max(high - low, 1e-6), 0.0, 1.0)
    colors = np.stack([unit, 0.25 + 0.45 * unit, 1.0 - unit, np.ones_like(unit)], axis=1)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new("board")
    mesh.from_pydata(nodes.tolist(), [], tris.tolist())
    mesh.update()
    attribute = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attribute.data.foreach_set("color", colors.astype(np.float32).ravel())
    board = bpy.data.objects.new("board", mesh)
    bpy.context.collection.objects.link(board)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "VERTEX"
    scene.display.shading.light = "STUDIO"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    def shoot(location, path):
        camera_data = bpy.data.cameras.new("camera")
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = 110
        camera = bpy.data.objects.new("camera", camera_data)
        bpy.context.collection.objects.link(camera)
        camera.location = location
        direction = Vector((0.0, 0.0, 2.0)) - camera.location
        camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.camera = camera
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)

    shoot((78.0, -78.0, 62.0), top_png)
    shoot((78.0, -78.0, -54.0), bottom_png)
    print(f"temperature {low:.1f} to {high:.1f} C")


if __name__ == "__main__":
    main()
