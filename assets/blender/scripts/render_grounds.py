"""Proof renders of the ground materials: each tiled over a 40 x 40-stud patch by day, in Cycles (AgX).

    blender -b --factory-startup --python assets/blender/scripts/render_grounds.py -- <out folder> <w> <h> <samples> <Name[_Wet]> ... [--views=stand,feet,top]

The patch is a flat plane wearing only the colour, normal and roughness maps, because that is all Roblox
draws: no displacement, so nothing here looks deeper than it can in game. The tile repeats square, which
is the worst case; terrain's Organic pattern breaks it up.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import ground_lib as G
from mathutils import Vector

HDRI = os.path.join(G.ROOT, "assets", "blender", "textures", "source", "hdri", "kloofendal_overcast_puresky_1k.hdr")
VIEWS = {  # camera, target, lens (36 mm wide)
    "stand": ((0, -25, 8.5), (0, -7.5, 0), 26),  # over a player's shoulder
    "feet": ((0, -14, 5), (0.4, -9.2, 0), 32),  # eye height, looking at the ground ahead
    "top": ((0, 0, 60), (0, 0.001, 0), 54),  # the whole patch, for repeats
}


def patch(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"]
    coords, scale = tree.nodes.new("ShaderNodeTexCoord"), tree.nodes.new("ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / G.TILE, 1 / G.TILE, 1)
    tree.links.new(coords.outputs["Object"], scale.inputs["Vector"])
    for kind in ("Color", "Roughness", "Normal"):
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(G.ROOT, "assets", "export", "Zone_Kit", "ground", f"Ground_{name}_{kind}.png"))
        tree.links.new(scale.outputs[0], tex.inputs[0])
        if kind == "Color":
            tint = tree.nodes.new("ShaderNodeVectorMath")  # as the terrain slot does to the meadows
            tint.operation = "MULTIPLY"
            tint.inputs[1].default_value = [float(c) ** 2.2 for c in G.slot_tint(name)]
            tree.links.new(tex.outputs[0], tint.inputs[0])
            tree.links.new(tint.outputs[0], shader.inputs["Base Color"])
            continue
        tex.image.colorspace_settings.name = "Non-Color"
        if kind == "Roughness":
            tree.links.new(tex.outputs[0], shader.inputs["Roughness"])
        else:
            turn = tree.nodes.new("ShaderNodeNormalMap")
            tree.links.new(tex.outputs[0], turn.inputs["Color"])
            tree.links.new(turn.outputs[0], shader.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=40)
    bpy.context.object.data.materials.append(material)


def daylight():
    world = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    sky = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    sky.image = bpy.data.images.load(HDRI)
    world.node_tree.links.new(sky.outputs[0], world.node_tree.nodes["Background"].inputs[0])
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 4.2, math.radians(2.5), (1, 0.95, 0.87)
    sun.rotation_euler = Vector((0.75, -0.55, -0.62)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(sun)


def main(out, w, h, samples, *names):
    views = next((n[8:].split(",") for n in names if n.startswith("--views=")), list(VIEWS))
    for name in (n for n in names if not n.startswith("--")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = int(samples)
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 3
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.render.resolution_percentage = 100
        patch(name)
        daylight()
        for view in views:
            at, target, lens = VIEWS[view]
            scene.render.resolution_x, scene.render.resolution_y = (int(h), int(h)) if view == "top" else (int(w), int(h))
            camera = bpy.data.objects.new(view, bpy.data.cameras.new(view))
            camera.location, camera.data.lens = at, lens
            camera.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(camera)
            scene.camera = camera
            scene.render.filepath = os.path.join(os.path.abspath(out), f"{name}_{view}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[render] {name} {view}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])
