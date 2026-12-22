"""Lit proof renders of the plants: Cycles, overcast daylight, AgX, on bare soil with a 5.1-stud figure for scale.

    blender -b -t 4 --factory-startup --python assets/blender/scripts/render_plants.py -- <view> [scale] [samples]

Views are listed in VIEWS. Out: docs/previews/O0-plants/render_<view>.png
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
import env_sculpt_lib as E
import numpy as np
import sheet_lib as S
from mathutils import Vector

HDRI = os.path.join(S.ROOT, "assets", "blender", "textures", "source", "hdri", "kloofendal_overcast_puresky_1k.hdr")
OUT = os.path.join(S.ROOT, "docs", "previews", "O0-plants")

# view: size, camera, target, lens, figure at, [(piece, x, y, degrees, scale)]
VIEWS = {
    "nettle": ((1100, 1000), (0, -13, 3.6), (0, 0, 2.5), 50, (-4.2, 0.5), [("Weed_Nettle_01", 0, 0, 0, 1)]),
    "burdock": ((1100, 1000), (0, -11, 3.6), (0, 0, 2.2), 50, (-3.8, 0.5), [("Weed_Burdock_01", 0, 0, 0, 1)]),
    "oat": ((1100, 1000), (0, -12.5, 3.4), (0, 0, 2.4), 50, (-4.6, 0.5), [("Weed_OatGrass_01", 0, 0, 0, 1)]),
    "saplings": ((1400, 1000), (0, -20, 4.2), (0, 0, 3.6), 50, (0.4, 0.5), [("Sapling_Birch_01", -4.6, 0, 0, 1), ("Sapling_Pine_01", 4.2, 0, 0, 1)]),
    "birch": ((1000, 1300), (0, -100, 5), (0, 0, 29), 50, (-8, 0), [("Tree_Birch_01", 0, 0, 0, 1)]),
    "birch_far": ((1300, 900), (0, -290, 6), (0, 0, 28), 95, (0, 0), [("Tree_Birch_01", -20, 0, 0, 1), ("Tree_Birch_01_Far", 20, 0, 0, 1)]),
    "close": ((1400, 900), (0.3, -6.2, 4.2), (0, 0, 2.6), 45, None, [("Weed_Nettle_01", -2.6, 0, 60, 1), ("Weed_Burdock_01", 1.6, -0.4, 0, 1), ("Weed_OatGrass_01", 4.6, 1.5, 0, 1)]),
}

NEAR = ((1700, 900), (0, -21, 4.6), (0, 0, 3.0), 45)


def row(names, gap, start=None, **more):
    """Pieces side by side."""
    start = -gap * (len(names) - 1) / 2 if start is None else start
    return [(name, start + i * gap, 0, 40 * i, 1) for i, name in enumerate(names)]


VIEWS.update({
    "stalks": (*NEAR, (0, 1), row([f"Weed_{k}_0{i}" for k in ("Mugwort", "Goldenrod") for i in (1, 2, 3)], 4.4)),
    "weeds": ((1700, 800), (0, -27, 5), (0, 0, 2.8), 45, (0, 4), row([f"Weed_{k}_0{i}" for k in ("Nettle", "Burdock", "OatGrass") for i in (2, 3)], 5.6)),
    "saplings_a": ((1800, 900), (0, -38, 6), (0, 0, 5.5), 45, (0, -4), row([f"Sapling_{k}_0{i}" for k in ("Birch", "Pine", "Aspen") for i in (2, 3, 4)], 4.4)),
    "saplings_b": ((1800, 900), (0, -38, 6), (0, 0, 5.5), 45, (0, -4), row([f"Sapling_{k}_0{i}" for k in ("BoxElder", "Willow", "Poplar") for i in (2, 3, 4)], 4.6)),
    "thickets": ((1700, 900), (0, -48, 6), (0, 0, 7), 42, (0, -8), row(["Thicket_Willow_01", "Thicket_Willow_02", "Thicket_Poplar_02", "Thicket_Poplar_01"], 14)),
    "trees": ((1900, 1000), (0, -165, 6), (0, 0, 36), 40, (22, -20), row(["Tree_Pine_01", "Tree_Lime_01", "Tree_Poplar_01", "Tree_Birch_02"], 46)),
    "trees_far": ((1900, 1000), (0, -330, 6), (0, 0, 36), 58, None, [(f"Tree_{k}{far}", x + (14 if far else -14) * (1.3 if k[0] != "P" else 1), 0, 0, 1) for k, x in (("Pine_01", -100), ("Lime_01", -28), ("Poplar_01", 62)) for far in ("", "_Far")]),
    "cracks": ((1700, 900), (0, -9.5, 5.2), (0, 1.2, 0.4), 40, (5.6, 2.6), [("WeedLine_8_01", -4, 0, 0, 1), ("WeedLine_8_02", 4, 0, 0, 1), ("WeedLine_4_01", 0, 2, 90, 1), ("WeedLine_4_02", 0, -2, 90, 1),
              ("Litter_Drift_01", -4, 5.75, 0, 1), ("Litter_Flat_03", 2.6, -2.4, 0, 1), ("Litter_Flat_02", -4.2, 2.7, 0, 1), ("Moss_Edge_01", 4, 5.8, 0, 1)]),
    "cover": ((1700, 900), (0, -11, 4.4), (0, 5, 3.0), 42, (6.6, 3.5), [("Moss_Patch_01", -6, 6.0, 0, 1), ("Moss_Patch_02", -2.6, 6.0, 0, 1), ("Moss_Patch_03", -0.6, 6.0, 0, 1), ("Moss_Drip_01", 1.2, 6.0, 0, 1), ("Moss_Drip_02", 3.4, 6.0, 0, 1),
             ("Lichen_01", -2.6, 6.0, 0, 1), ("Lichen_02", -0.6, 6.0, 0, 1), ("Lichen_03", 0.4, 6.0, 0, 1), ("Litter_Flat_01", -3.5, 1, 0, 1), ("Litter_Drift_02", 3, 5.9, 0, 1), ("Moss_Edge_02", -4, 5.85, 0, 1)]),
})
ON_WALL = {"Moss_Patch_01": 3.2, "Moss_Patch_02": 4.6, "Moss_Patch_03": 3.2, "Moss_Drip_01": 4.4, "Moss_Drip_02": 3.6, "Lichen_01": 2.2, "Lichen_02": 5.2, "Lichen_03": 2.0}  # studs up


def concrete(view):
    """Slabs with open joints, and a kerb or a wall behind them."""
    material = bpy.data.materials.new("Concrete")
    material.use_nodes = True
    tree = material.node_tree
    noise, ramp = E.node(tree, "ShaderNodeTexNoise"), E.node(tree, "ShaderNodeValToRGB")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.3, 14
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.75
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*S.rgb("#6E6B62"), 1), (*S.rgb("#98948A"), 1)
    coords = E.node(tree, "ShaderNodeNewGeometry")
    tree.links.new(coords.outputs["Position"], noise.inputs["Vector"])
    tree.links.new(noise.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    blocks = [((x, y, -0.26), (7.9, 5.9 if y > 0 else 11.9, 0.5)) for x in (-12, -4, 4, 12) for y in (2.99, -6.0)]
    blocks.append(((0, 6.6, 0.3), (60, 1.2, 1.2)) if view == "cracks" else ((0, 7.02, 4), (60, 2, 12)))
    for at, size in blocks:
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        bpy.context.object.scale = size
        bpy.context.object.data.materials.append(material)


def patch():
    """A verge as the placement script will grow it: thick along the back, open where people walked."""
    rng = np.random.default_rng(4)
    out = [("Tree_Birch_01", -24, 62, 0, 1), ("Tree_Birch_01", 22, 80, 130, 0.92), ("Sapling_Birch_01", -8, 22, 0, 1), ("Sapling_Birch_01", -11, 25, 90, 0.7),
           ("Sapling_Pine_01", 13, 26, 0, 1), ("Sapling_Birch_01", 9, 34, 200, 1.15)]
    names = ["Weed_Nettle_01", "Weed_Burdock_01", "Weed_OatGrass_01"]
    for _ in range(330):
        x, y = rng.uniform(-34, 34), rng.uniform(0, 60)
        path = abs(x - 1.5 - 3 * math.sin(y / 14))
        if path < 3.2 or rng.random() > min(1, 0.15 + path / 13):
            continue
        near = math.sin(x * 0.19 + 1) + math.sin(y * 0.16 + x * 0.05)  # kinds gather in drifts
        pick = 0 if near > 0.7 else 1 if near < -1.1 else 2
        out.append((names[pick], x, y, rng.uniform(0, 360), rng.uniform(0.55, 1.1) * min(1, 0.6 + path / 20)))
    return out


VIEWS["patch"] = ((1600, 900), (1.5, -13, 5.2), (0, 30, 6.5), 28, (1.2, 12), None)


def glow_through(material, share=0.4):
    """Leaves let light through, or every leaf seen from behind renders black."""
    tree = material.node_tree
    bsdf, out = tree.nodes["Principled BSDF"], tree.nodes["Material Output"]
    color = bsdf.inputs["Base Color"].links[0].from_socket
    through, mix, clear, cut = (E.node(tree, f"ShaderNode{kind}") for kind in ("BsdfTranslucent", "MixShader", "BsdfTransparent", "MixShader"))
    alpha = bsdf.inputs["Alpha"].links[0].from_socket
    tree.links.remove(bsdf.inputs["Alpha"].links[0])
    bsdf.inputs["Alpha"].default_value = 1
    mix.inputs[0].default_value = share
    tree.links.new(color, through.inputs["Color"])
    tree.links.new(bsdf.outputs[0], mix.inputs[1])
    tree.links.new(through.outputs[0], mix.inputs[2])
    tree.links.new(alpha, cut.inputs[0])
    tree.links.new(clear.outputs[0], cut.inputs[1])
    tree.links.new(mix.outputs[0], cut.inputs[2])
    tree.links.new(cut.outputs[0], out.inputs["Surface"])


def drop_backs(mesh):
    """The meshes carry a reversed twin of each leaf for Roblox; two faces in one place would speckle here."""
    seen, twins = set(), []
    for face in mesh.polygons:
        spot = tuple(sorted(tuple(round(c, 4) for c in mesh.vertices[i].co) for i in face.vertices))
        if spot in seen:
            twins.append(face.index)
        seen.add(spot)
    edit = bmesh.new()
    edit.from_mesh(mesh)
    edit.faces.ensure_lookup_table()
    bmesh.ops.delete(edit, geom=[edit.faces[i] for i in twins], context="FACES")
    edit.to_mesh(mesh)
    edit.free()


def soil(size=700, down=0.0):
    material = bpy.data.materials.new("Soil")
    material.use_nodes = True
    tree = material.node_tree
    coords = E.node(tree, "ShaderNodeTexCoord")
    noise, ramp = E.node(tree, "ShaderNodeTexNoise"), E.node(tree, "ShaderNodeValToRGB")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.9, 12
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.72
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*S.rgb("#3B352A"), 1), (*S.rgb("#6A6350"), 1)
    bump = E.node(tree, "ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.15
    tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
    tree.links.new(noise.outputs[0], ramp.inputs[0])
    tree.links.new(noise.outputs[0], bump.inputs["Height"])
    bsdf = tree.nodes["Principled BSDF"]
    tree.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    tree.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, -down))
    bpy.context.object.data.materials.append(material)


def figure(x, y):
    """A plain R15-sized stand-in: 5.1 studs."""
    material = bpy.data.materials.new("Figure")
    material.use_nodes = True
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.16, 0.17, 1)
    for size, at in (((0.85, 0.85, 2), (-0.45, 0, 1)), ((0.85, 0.85, 2), (0.45, 0, 1)), ((1.8, 0.9, 1.9), (0, 0, 2.95)), ((0.75, 0.75, 1.9), (-1.3, 0, 2.95)),
                     ((0.75, 0.75, 1.9), (1.3, 0, 2.95)), ((1.1, 1.1, 1.15), (0, 0, 4.52))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + at[0], y + at[1], at[2]))
        bpy.context.object.scale = size
        bpy.context.object.data.materials.append(material)


def main(view, scale="1", samples="48"):
    size, position, target, lens, person, layout = VIEWS[view]
    S.fresh()
    pieces = {}
    layout = layout or patch()
    wanted = {piece[0] for piece in layout}
    for group in ("Weeds", "Stalks", "Trees", "Broadleaf", "Cover"):
        with bpy.data.libraries.load(os.path.join(S.ROOT, "assets", "blender", f"Zone_Plants_{group}.blend")) as (source, into):
            into.objects = [name for name in source.objects if name in wanted]
        pieces.update({o.name: o for o in into.objects})
    for name in {piece[0] for piece in layout}:
        drop_backs(pieces[name].data)
    for name, x, y, turn, big in layout:
        copy = pieces[name].copy()
        copy.location, copy.rotation_euler, copy.scale = (x, y, 0), (0, 0, math.radians(turn)), (big,) * 3
        if view == "cover" and name in ON_WALL:
            copy.location.z, copy.rotation_euler = ON_WALL[name], (math.pi / 2, 0, 0)
        bpy.context.scene.collection.objects.link(copy)
    for material in {slot.material for piece in pieces.values() for slot in piece.material_slots}:
        glow_through(material)
    soil(down=0.12 if view in ("cracks", "cover") else 0)
    if view in ("cracks", "cover"):
        concrete(view)
    if person:
        figure(*person)
    E.setup_light(HDRI)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_adaptive_sampling = scene.cycles.use_denoising = True
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 4, 32
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = False
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.resolution_x, scene.render.resolution_y = (round(s * float(scale)) for s in size)
    camera = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    camera.location, camera.data.lens, camera.data.clip_end = position, lens, 3000
    camera.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.filepath = os.path.join(OUT, f"render_{view}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])
