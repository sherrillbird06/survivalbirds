"""Ground-cover kit: the dense ferns, grass, wildflowers and undershrubs the client grows round the
player (FoliageController). Each plant is a clump of many crossing, arching cards (textures from
assets/textures/build_groundcover_tex.py), so it has volume from every side; there's no single
card lying flat or stuck on a wall.

    blender -b --factory-startup --python assets/blender/scripts/build_groundcover.py -- .

Exports assets/export/Groundcover_Kit.fbx (meshes <Asset>_<Mat>, each at the origin), previews in
assets/blender/previews/groundcover/. scripts/studio/import_groundcover.luau makes
ReplicatedStorage.Assets.Groundcover.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = globals().get("KIT_ROOT", os.getcwd())
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import build_benchmark as B  # noqa: E402

NAME = "Groundcover_Kit"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "groundcover")
Z = Vector((0, 0, 1))
rng = random.Random(9090)


def strip(group, mat, base, heading, rise, length, width, droop=0.6, segs=8, roll=0.0, flip=False):
    """An arching card: leaves the base at `rise` radians above horizontal, bends down along its
    length. UV U across (0..1), V from base (0) to tip (1)."""
    base = Vector(base)
    out = Vector((math.cos(heading), math.sin(heading), 0))
    side = Vector((-out.y, out.x, 0))
    side = Matrix.Rotation(roll, 3, out) @ side
    p = base
    angle = rise
    prev = None
    for k in range(segs + 1):
        t = k / segs
        l, r = p - side * width / 2, p + side * width / 2
        if prev:
            pl, pr, pt = prev
            u0, u1 = (1, 0) if flip else (0, 1)
            B.add(group, mat, [tuple(pl), tuple(pr), tuple(r), tuple(l)], [(u0, pt), (u1, pt), (u1, t), (u0, t)])
        prev = (l, r, t)
        step = length / segs
        p = p + (out * math.cos(angle) + Z * math.sin(angle)) * step
        angle -= droop * 2 / segs


def card(group, mat, base, heading, height, width, lean=0.0, bend=0.15, segs=3):
    """An upright card (grass, flowers), bending a little as it rises."""
    base = Vector(base)
    out = Vector((math.cos(heading), math.sin(heading), 0))
    side = Vector((-out.y, out.x, 0))
    p = base
    prev = None
    for k in range(segs + 1):
        t = k / segs
        l, r = p - side * width / 2, p + side * width / 2
        if prev:
            pl, pr, pt = prev
            B.add(group, mat, [tuple(pl), tuple(pr), tuple(r), tuple(l)], [(0, pt), (1, pt), (1, t), (0, t)])
        prev = (l, r, t)
        step = height / segs
        p = p + (out * math.sin(lean + bend * t) + Z * math.cos(lean + bend * t)) * step


def disc(group, mat, c, r, tilt=0.15):
    """A flower head card lying almost flat, tilted a little."""
    c = Vector(c)
    a = rng.uniform(0, math.tau)
    m = Matrix.Rotation(tilt, 3, Vector((math.cos(a), math.sin(a), 0)))
    corners = [m @ Vector(v) * r for v in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0))]
    B.add(group, mat, [tuple(c + v) for v in corners], [(0, 0), (1, 0), (1, 1), (0, 1)])


def fern(name, fronds, length, rise=(0.75, 1.15)):
    for k in range(fronds):
        h = k * math.tau / fronds + rng.uniform(-0.25, 0.25)
        strip(name, "Frond", (math.cos(h) * 0.08, math.sin(h) * 0.08, 0.02), h, rng.uniform(*rise),
              length * rng.uniform(0.75, 1.1), length * 0.36, droop=rng.uniform(0.7, 1.1), roll=rng.uniform(-0.35, 0.35))
    # a few young fronds standing up in the middle
    for k in range(3):
        h = rng.uniform(0, math.tau)
        strip(name, "Frond", (0, 0, 0.02), h, 1.35, length * 0.55, length * 0.22, droop=0.4)


def grass(name, cards, height, spread, mat="Blades"):
    for k in range(cards):
        h = k * math.pi / cards + rng.uniform(-0.15, 0.15)
        off = Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), -0.05))
        card(name, mat, off, h, height * rng.uniform(0.8, 1.15), height * rng.uniform(1.0, 1.4), lean=rng.uniform(-0.15, 0.15))


def yarrow(name):
    grass(name, 4, 1.7, 0.35)
    for _ in range(rng.randint(5, 7)):
        a = rng.uniform(0, math.tau)
        base = Vector((math.cos(a) * rng.uniform(0, 0.4), math.sin(a) * rng.uniform(0, 0.4), 0))
        top = base + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(2.3, 3.2)))
        B.tube(name, "Stem", base, top, 0.035, 0.025, 4)
        disc(name, "Umbel", top + Z * 0.02, rng.uniform(0.32, 0.45))


def undershrub(name, sprigs, size):
    """Leafy sprigs radiating up and out from a root: a dense low shrub."""
    for k in range(sprigs):
        h = rng.uniform(0, math.tau)
        rise = rng.uniform(0.25, 1.2)
        strip(name, "Leaves", (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, size * 0.25)), h, rise,
              size * rng.uniform(0.6, 1.0), size * 0.5, droop=rng.uniform(0.3, 0.7), segs=4, roll=rng.uniform(-0.6, 0.6))


def clover(name):
    # a low mound, not a flat mat: cards tilted up 25-40 degrees round a centre
    for k in range(6):
        h = k * math.tau / 6 + rng.uniform(-0.2, 0.2)
        strip(name, "Clover", (0, 0, 0.02), h, rng.uniform(0.35, 0.6), rng.uniform(1.0, 1.4), 1.1, droop=0.3, segs=3)


def build():
    fern("FernA", 12, 3.4)
    fern("FernB", 9, 2.6)
    fern("FernC", 15, 4.2, rise=(0.9, 1.3))
    grass("Grass", 6, 2.2, 0.4)
    grass("GrassTall", 7, 3.4, 0.5)
    grass("Wildflowers", 3, 2.0, 0.3, "Blades")
    for k in range(3):
        card("Wildflowers", "Flowers", (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), -0.05), k * math.pi / 3, 2.3, 2.4)
    yarrow("Yarrow")
    undershrub("Undershrub", 26, 2.6)
    undershrub("UndershrubTall", 34, 4.0)
    clover("Clover")


PREVIEW_COLORS = {"Frond": (0.25, 0.4, 0.16), "Blades": (0.36, 0.44, 0.2), "Flowers": (0.8, 0.8, 0.75),
                  "Umbel": (0.9, 0.9, 0.86), "Stem": (0.3, 0.4, 0.2), "Leaves": (0.26, 0.42, 0.16), "Clover": (0.28, 0.44, 0.18)}


def render_previews(by_asset):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "OBJECT"
    scene.render.resolution_x, scene.render.resolution_y = 500, 500
    world = bpy.data.worlds.new("Preview")
    world.color = (0.32, 0.33, 0.34)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 45
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for asset, objects in by_asset.items():
        lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
        for name, other in by_asset.items():
            for obj in other:
                obj.hide_render = name != asset
        for obj in objects:
            for v in obj.data.vertices:
                lo = Vector(map(min, lo, v.co))
                hi = Vector(map(max, hi, v.co))
        centre = (lo + hi) / 2
        size = max((hi - lo).length, 1.0)
        cam.location = centre + Vector((-0.8, -1.0, 0.55)).normalized() * size * 1.3
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{asset}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
    build()
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = B.build_meshes()
    by_asset, report = {}, {}
    for name, obj in objs.items():
        asset, mat = name.rsplit("_", 1)
        obj.color = (*PREVIEW_COLORS.get(mat, (0.8, 0.2, 0.8)), 1.0)
        if asset == "Origin":
            continue
        by_asset.setdefault(asset, []).append(obj)
        report[asset] = report.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    render_previews(by_asset)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{NAME}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", path_mode="AUTO",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("BUILD_RESULT", {"assets": len(report), "tris": report})


if __name__ == "__main__":
    main()
