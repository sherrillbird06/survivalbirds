"""Lays the O0 test plot out from the finished kit and renders it in Cycles (AgX), by day or night.

    blender -b --factory-startup --python assets/blender/scripts/render_zone_plot.py -- <out.png> <shot> <w> <h> <samples> [night]

`layout()` is the one list of what stands where; stage_zone_kit.py writes it into the Studio
script, so the render and the place can't drift apart. Studs, +Z up, track along x at y = 0.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

RAIL_HEAD, HIGH, DECK = 0.9, 4.8, 0.7
EDGE = 5.05  # platform edge from the track's middle: half a 9.5-stud car and a 0.3 gap
SEGMENTS = 7
GROUND = ["RuderalMeadow", "DryMeadow", "Trampled", "WetMud", "SiltBank", "Ballast", "Cinder", "CrushedBrick", "ForestLitter", "DirtySand", "OldAsphalt", "ConcreteSlab"]


def layout():
    """[(mesh, x, y, z, degrees about z)]"""
    out = []
    long = SEGMENTS * 20
    for i in range(-7, 8):
        out.append(("Halt_Track_01", i * 20, 0, 0, 180 * (i % 2)))
    middle = EDGE + 6
    order = "4132131231213231231213213124"  # the striped slab marks each end; no two alike side by side
    for i in range(SEGMENTS * 4):
        x = -long / 2 + 2.5 + i * 5
        out.append((f"Halt_Slab_0{order[i]}", x, middle, HIGH - DECK, 0))
    for i in range(SEGMENTS * 2):
        out.append((f"Halt_Trestle_0{(1, 2, 2, 1, 2, 1, 1)[i % 7]}", -long / 2 + 5 + i * 10, middle, 0, 180 * (i % 2)))
    for i in range(SEGMENTS):
        out.append((f"Halt_Fence_0{(1, 3, 1, 1, 3, 2, 1)[i]}", -long / 2 + 10 + i * 20, EDGE + 11.6, HIGH, 0))
    for side, turn in ((-1, -90), (1, 90)):  # two flights side by side at each end
        for y in (3.3, 8.4):
            out.append(("Halt_Steps_01", side * (long / 2 + 7.36), EDGE + y, 0, turn))
        for y in (0.65, 11.05):
            out.append(("Halt_StairRail_01", side * (long / 2 + 7.36), EDGE + y, 0, turn))
    sx, back = -22.0, EDGE + 11.0
    out += [
        ("Shelter_Wall_01", sx - 3.5, back - 0.25, HIGH, 0),
        ("Shelter_Wall_02", sx + 3.5, back - 0.25, HIGH, 0),
        ("Shelter_Side_01", sx - 6.75, back - 3.5, HIGH, 90),
        ("Shelter_Side_01", sx + 6.75, back - 3.5, HIGH, -90),
        ("Shelter_Roof_01", sx - 4, back - 3.6, HIGH + 8, 0),
        ("Shelter_Roof_02", sx + 4, back - 3.6, HIGH + 8, 0),
        ("Shelter_Bench_01", sx, back - 1.3, HIGH, 0),
        ("Halt_Board_01", 4, EDGE + 10.6, HIGH, 0),
        ("Halt_Lamp_01", 20, EDGE + 13.4, 0, 0),
        ("Halt_KmPost_01", 34, -9.5, 0, 0),
    ]
    out += [
        ("Weed_Nettle_01", 11, EDGE + 14.5, 0, 40),
        ("Weed_Burdock_01", 27, EDGE + 15.5, 0, 200),
        ("Weed_OatGrass_01", 38, -13, 0, 90),
        ("Sapling_Birch_01", -36, EDGE + 18, 0, 0),
        ("Sapling_Pine_01", 45, EDGE + 22, 0, 0),
        ("Tree_Birch_01", -52, EDGE + 34, 0, 60),
    ]
    return out


def bulb_at():
    """The bulb hangs in the shade: the lamp's place plus the head's offset."""
    x, y = next((x, y) for name, x, y, *_ in layout() if name == "Halt_Lamp_01")
    return x, y - 3.2, 16.8


SHOTS = {
    # camera, target, lens
    "halt": ((58, -34, 9.5), (-6, 9, 7), 30),
    "deck": ((13.5, 7.2, HIGH + 4.6), (-24, 13.0, HIGH + 3.6), 26),
    "shelter": ((-20, -9, 9.5), (-22.5, 13, 8.6), 30),
    "board": ((6, 4.0, HIGH + 4.8), (4.6, 16, HIGH + 5.2), 24),
    "battery": ((25.2, 22.4, 3.4), (20.9, 18.4, 1.5), 34),
    "edge": ((-3, 2.0, HIGH + 2.8), (-9, 8.2, HIGH - 0.2), 32),
    "far": ((300 + 20, -70, 9), (20, 14, 12), 60),
    "plot": ((118, -118, 74), (0, 14, 0), 30),
}


def tiled(bpy, E, S, name, wet=False, tint=None):
    """A ground material from the palette's maps, 12 studs a tile."""
    material = bpy.data.materials.new(name + ("_Wet" if wet else ""))
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    coords, scale = E.node(tree, "ShaderNodeTexCoord"), E.node(tree, "ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / 12, 1 / 12, 1)
    tree.links.new(coords.outputs["Object"], scale.inputs["Vector"])
    base = os.path.join(S.ROOT, "assets", "export", "Zone_Kit", "ground", f"Ground_{name}_")
    images = {}
    for kind in ("Color", "Normal", "Roughness"):
        path = base + ("Wet" if wet and kind != "Color" else "") + kind + ".png"
        if not os.path.exists(path):
            path = base + kind + ".png"
        tex = E.node(tree, "ShaderNodeTexImage")
        tex.image = bpy.data.images.load(path, check_existing=True)
        if kind != "Color":
            tex.image.colorspace_settings.name = "Non-Color"
        tree.links.new(scale.outputs[0], tex.inputs[0])
        images[kind] = tex.outputs[0]
    mix = E.node(tree, "ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1
    shade = 0.42 if wet else 1.0
    linear = [((c / 255 + 0.055) / 1.055) ** 2.4 * shade for c in (tint or (255, 255, 255))]
    mix.inputs[7].default_value = (*linear, 1)
    tree.links.new(images["Color"], mix.inputs[6])
    tree.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    tree.links.new(images["Roughness"], bsdf.inputs["Roughness"])
    bump = E.node(tree, "ShaderNodeNormalMap")
    tree.links.new(images["Normal"], bump.inputs["Color"])
    tree.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return material


TINTS = {"RuderalMeadow": (118, 112, 74), "DryMeadow": (176, 156, 112)}


def scene(night):
    import bpy
    import env_sculpt_lib as E
    import render_zone_kit as R
    import sheet_lib as S
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = os.path.join(S.ROOT, "assets", "blender")
    kit = {}
    for file in ("Weeds", "Trees", "Halt_Platform", "Halt_Shelter", "Halt_Trim"):
        with bpy.data.libraries.load(os.path.join(root, f"Zone_{file}.blend")) as (source, into):
            into.objects = list(source.objects)
        kit.update({o.name: o for o in into.objects if o and o.type == "MESH"})
    into_scene = bpy.context.scene.collection.objects
    for name, x, y, z, turn in layout():
        copy = bpy.data.objects.new(name, kit[name].data)
        copy.location, copy.rotation_euler = (x, y, z), (0, 0, math.radians(turn))
        into_scene.link(copy)

    def sheet(name, x0, x1, y0, y1, z, material):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
        mesh.materials.append(material)
        into_scene.link(bpy.data.objects.new(name, mesh))

    meadow = tiled(bpy, E, S, "RuderalMeadow", tint=TINTS["RuderalMeadow"])
    sheet("Meadow", -600, 600, -600, 600, -0.02, meadow)
    sheet("Trampled", -84, 84, EDGE, EDGE + 13, 0.0, tiled(bpy, E, S, "Trampled"))
    sheet("Ballast", -150, 150, -7.5, EDGE + 1.0, 0.02, tiled(bpy, E, S, "Ballast"))
    # the palette's strip: every material, dry in the near row and its wet twin behind
    for i, name in enumerate(GROUND):
        for wet in (False, True):
            x, y = -132 + i * 22, -(48 if wet else 70)
            sheet(f"{name}{wet}", x, x + 21, y - 21, y, 0.01, tiled(bpy, E, S, name, wet, TINTS.get(name)))

    bx, by, bz = bulb_at()
    bulb = bpy.data.objects.new("Bulb", kit["Halt_Lamp_Bulb"].data.copy())
    bulb.location = (bx, by, bz)
    glow = bpy.data.materials.new("Glow")
    glow.use_nodes = True
    glow.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.62, 0.28, 1)
    glow.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 60 if night else 4
    bulb.data.materials.clear()
    bulb.data.materials.append(glow)
    into_scene.link(bulb)
    E.setup_light(R.HDRI, sun=0.0 if night else 2.0, sky=0.04 if night else 1.0)
    if night:
        lamp = bpy.data.lights.new("Lamp", "SPOT")
        lamp.energy, lamp.color, lamp.spot_size, lamp.shadow_soft_size = 30000, (1.0, 0.70, 0.40), math.radians(140), 0.2
        spot = bpy.data.objects.new("Lamp", lamp)
        spot.location = (bx, by, bz - 0.35)
        spot.rotation_euler = Vector((0, 0, 1)).to_track_quat("Z", "Y").to_euler()
        into_scene.link(spot)
    return R


def main(path, shot, w, h, samples, light="day"):
    camera, target, lens = SHOTS[shot]
    scene(light == "night").shoot(path, (int(w), int(h)), int(samples), camera, target, lens)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])
