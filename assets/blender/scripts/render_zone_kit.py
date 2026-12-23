"""Proof renders of the zone kit in Cycles under the overcast sky (AgX).

    blender -b assets/blender/Zone_Halt_Trim.blend --python assets/blender/scripts/render_zone_kit.py -- <out.png> <w> <h> <samples> <camera x,y,z> <target x,y,z> <lens> [Object@x,y,turn ...]

With no objects named, every mesh in the file is set side by side.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import env_sculpt_lib as E
import sheet_lib as S
from mathutils import Vector

HDRI = os.path.join(S.ROOT, "assets", "blender", "textures", "source", "hdri", "kloofendal_overcast_puresky_1k.hdr")


def ground(size=400):
    material = bpy.data.materials.new("Ground")
    material.use_nodes = True
    tree = material.node_tree
    coords, scale = E.node(tree, "ShaderNodeTexCoord"), E.node(tree, "ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / 16, 1 / 16, 1)
    tree.links.new(coords.outputs["Object"], scale.inputs["Vector"])
    for kind, socket in (("Color", "Base Color"), ("Roughness", "Roughness")):
        tex = E.node(tree, "ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(S.ROOT, "assets", "export", "Zone_Kit", "ground", f"Ground_Trampled_{kind}.png"))
        if kind != "Color":
            tex.image.colorspace_settings.name = "Non-Color"
        tree.links.new(scale.outputs[0], tex.inputs[0])
        tree.links.new(tex.outputs[0], tree.nodes["Principled BSDF"].inputs[socket])
    bpy.ops.mesh.primitive_plane_add(size=size)
    bpy.context.object.data.materials.append(material)


def shoot(path, size, samples, position, target, lens):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 24
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = False
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    scene.render.resolution_x, scene.render.resolution_y = size
    camera = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    camera.location, camera.data.lens, camera.data.clip_end = position, lens, 2000
    camera.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)


def main(path, w, h, samples, position, target, lens, *layout):
    xyz = lambda text: tuple(float(v) for v in text.split(","))  # noqa: E731
    meshes = {o.name: o for o in bpy.context.scene.objects if o.type == "MESH"}
    if layout:
        for item in layout:
            name, spot = item.split("@")
            x, y, turn = xyz(spot)
            copy = meshes[name].copy()
            copy.location, copy.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
            bpy.context.scene.collection.objects.link(copy)
        for obj in meshes.values():
            obj.hide_render = True
    else:
        x = 0
        for obj in meshes.values():
            obj.location.x = x + obj.dimensions.x / 2
            x += obj.dimensions.x + 1.5
    ground()
    E.setup_light(HDRI)
    shoot(path, (int(w), int(h)), int(samples), xyz(position), xyz(target), float(lens))


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])
