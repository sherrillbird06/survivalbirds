"""Scale check: a finished weapon in the hands of the blocky R15 rig, posed like the game does it.

    blender -b --factory-startup --python assets/blender/scripts/check_hold.py -- . <Weapons_X.blend> <Name> <Rifle|Pistol>

Reads the hold from src/shared/Config/WeaponHolds.luau (aim stance): the Handle (our Grip origin)
sits at `grip` in a frame at the chest facing the aim, shoulders turned `yaw` degrees leading with
the left. Arms are drawn straight from shoulder to hand, which is enough to judge reach and size.
Renders a third-person over-the-shoulder view and a side view into assets/blender/previews/weapons.
"""

import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
ROOT = os.path.abspath(ARGS[0])
BLEND, NAME, CLASS = ARGS[1], ARGS[2], ARGS[3]
OUT = os.path.join(ROOT, "assets", "blender", "previews", "weapons")


def read_hold(cls):
    src = open(os.path.join(ROOT, "src", "shared", "Config", "WeaponHolds.luau"), encoding="utf-8").read()
    block = src[src.index(f"\t{cls} = {{"):]
    aim = re.search(r"aim = \{ grip = CFrame\.new\(([-\d., ]+)\), yaw = ([-\d.]+) \}", block)
    sup = re.search(r"support = Vector3\.new\(([-\d., ]+)\)", block)
    grip = [float(x) for x in aim.group(1).split(",")]
    support = [float(x) for x in sup.group(1).split(",")] if sup else None
    return grip, float(aim.group(2)), support


def rb(v):
    """Roblox (x right, y up, -z fwd) to Blender (-x right, z up, -y fwd)."""
    return Vector((-v[0], v[2], v[1]))


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    for o in list(scene.objects):
        if o.type in {"CAMERA", "LIGHT"} or o.name.endswith("_Att"):
            bpy.data.objects.remove(o)
    weapon = [o for o in scene.objects if o.type == "MESH" and o.name.startswith(NAME + "_")]

    grip, yaw, support = read_hold(CLASS)
    col = bpy.data.collections.new("Rig")
    scene.collection.children.link(col)

    # character root at the origin; the chest frame is the UpperTorso centre (root + 0.1 up)
    chest = Vector((0, 0.1, 0))
    rig = W.r15_proxy(col)
    mats = rig.pop("_mats")
    turn = Matrix.Rotation(math.radians(-yaw), 4, "Z")  # leading with the left shoulder (Blender: about +Z)
    for nm in ("UpperTorso", "LowerTorso", "Head"):
        o = rig[nm]
        o.matrix_world = turn @ o.matrix_world

    hand = chest + Vector(grip)  # Roblox space, aim frame (unturned)
    grip_b = rb(hand)
    for o in weapon:
        o.location = grip_b

    sh_r = turn @ rb((1.0 + 0.0, 0.1 + 0.56, 0))
    sh_l = turn @ rb((-1.0, 0.1 + 0.56, 0))
    W.arm_segments(col, sh_r, grip_b + Vector((0, 0, -0.05)), mats, "RightArm")
    if support:
        W.arm_segments(col, sh_l, grip_b + rb(support), mats, "LeftArm")

    W.world_hdri("forest.exr", 1.0, bg="#5d6166")
    W.sun(3.0, (math.radians(50), 0, math.radians(-30)))
    floor_m = bpy.data.meshes.new("Floor")
    import bmesh
    bm = W.box((30, 30, 0.1), (0, 0, -3.05))
    bm.to_mesh(floor_m)
    bm.free()
    floor = bpy.data.objects.new("Floor", floor_m)
    col.objects.link(floor)

    # over the right shoulder, like the game's third-person camera
    eye = rb((2.2, 2.4, 6.5))
    cam = W.camera("Over", tuple(eye), tuple(rb((0.2, 0.6, -4.0))), lens=40)
    W.render(os.path.join(OUT, f"{NAME}_hold_third.png"), cam, (1600, 1000), 64)
    side = W.camera("Side", tuple(rb((-9.0, 0.8, -1.0))), tuple(rb((0.0, 0.3, -1.0))), lens=50)
    W.render(os.path.join(OUT, f"{NAME}_hold_side.png"), side, (1600, 1000), 64)
    front = W.camera("Front", tuple(rb((3.5, 1.2, -7.5))), tuple(rb((0.3, 0.4, -0.8))), lens=45)
    W.render(os.path.join(OUT, f"{NAME}_hold_front.png"), front, (1600, 1000), 64)


main()
