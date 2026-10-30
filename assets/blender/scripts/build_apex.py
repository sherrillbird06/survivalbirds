"""Builds the Skyharrow, the winged apex predator and roaming world boss (brief section 5.3), with creature_lib.

    blender -b --factory-startup --python assets/blender/scripts/build_apex.py -- .

A gaunt flying predator with a 26-stud wingspan: leathery membranes stretched between three
long wing fingers, a long neck and a narrow skull with a swept-back crest of horns, a split
jaw, hooked talons for snatching prey, and a whip tail ending in a bony blade.

Wing membranes are two-sided meshes whose vertices are each pinned to the nearest wing bone
(body edge, arm, finger tips), so they stretch as the wing bones move. Wings point outward
along X, so they rise with roll (left wing negative, right positive) and sweep back with yaw
(left positive, right negative).
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import creature_lib as lib  # noqa: E402
from mathutils import Vector  # noqa: E402

NAME = "Creature_Apex"

JOINTS = {
    "tailEnd": (0, 9.5, 3.4), "tailMid": (0, 6.6, 3.2), "hips": (0, 3.8, 3.1), "spine": (0, 1.4, 3.3),
    "chest": (0, -1.0, 3.5), "neckBase": (0, -2.6, 3.8), "neckMid": (0, -4.1, 4.4), "head": (0, -5.3, 4.7),
    "snout": (0, -7.6, 4.3), "jawTip": (0, -7.0, 3.8),
}
for side, sx in (("L", 1), ("R", -1)):
    JOINTS.update({
        f"shoulder{side}": (1.1 * sx, -1.3, 3.9), f"elbow{side}": (4.6 * sx, 0.3, 4.7), f"wrist{side}": (8.2 * sx, -0.9, 4.5),
        f"fingerA{side}": (13.0 * sx, -2.4, 4.1), f"fingerB{side}": (12.2 * sx, 2.2, 3.7), f"fingerC{side}": (8.8 * sx, 4.8, 3.3),
        f"hipJ{side}": (0.9 * sx, 3.6, 2.8), f"knee{side}": (1.3 * sx, 2.6, 1.7), f"ankle{side}": (1.3 * sx, 3.5, 0.8),
        f"talon{side}": (1.3 * sx, 2.7, 0.1),
    })

RADII = {
    "tailEnd": (0.12, 0.12), "tailMid": (0.55, 0.5), "hips": (1.25, 1.1), "spine": (1.45, 1.3), "chest": (1.65, 1.5),
    "neckBase": (0.95, 0.9), "neckMid": (0.62, 0.6), "head": (0.8, 0.72), "snout": (0.32, 0.28), "jawTip": (0.22, 0.16),
}
for side in "LR":
    RADII.update({
        f"shoulder{side}": (0.55, 0.55), f"elbow{side}": (0.34, 0.34), f"wrist{side}": (0.26, 0.26),
        f"fingerA{side}": (0.06, 0.06), f"fingerB{side}": (0.06, 0.06), f"fingerC{side}": (0.06, 0.06),
        f"hipJ{side}": (0.55, 0.55), f"knee{side}": (0.36, 0.36), f"ankle{side}": (0.24, 0.24), f"talon{side}": (0.07, 0.07),
    })

EDGES = [("tailEnd", "tailMid"), ("tailMid", "hips"), ("hips", "spine"), ("spine", "chest"), ("chest", "neckBase"),
         ("neckBase", "neckMid"), ("neckMid", "head"), ("head", "snout"), ("head", "jawTip")]
BONES = [
    ("Hips", "hips", "spine", "Root"),
    ("Spine", "spine", "chest", "Hips"),
    ("Chest", "chest", "neckBase", "Spine"),
    ("Neck", "neckBase", "head", "Chest"),
    ("Head", "head", "snout", "Neck"),
    ("Jaw", "head", "jawTip", "Head"),
    ("Tail1", "hips", "tailMid", "Hips"),
    ("Tail2", "tailMid", "tailEnd", "Tail1"),
]
for side in "LR":
    EDGES += [("chest", f"shoulder{side}"), (f"shoulder{side}", f"elbow{side}"), (f"elbow{side}", f"wrist{side}"),
              (f"wrist{side}", f"fingerA{side}"), (f"wrist{side}", f"fingerB{side}"), (f"wrist{side}", f"fingerC{side}"),
              ("hips", f"hipJ{side}"), (f"hipJ{side}", f"knee{side}"), (f"knee{side}", f"ankle{side}"),
              (f"ankle{side}", f"talon{side}")]
    BONES += [
        (f"UpperArm{side}", f"shoulder{side}", f"elbow{side}", "Chest"),
        (f"ForeArm{side}", f"elbow{side}", f"wrist{side}", f"UpperArm{side}"),
        (f"FingerA{side}", f"wrist{side}", f"fingerA{side}", f"ForeArm{side}"),
        (f"FingerB{side}", f"wrist{side}", f"fingerB{side}", f"ForeArm{side}"),
        (f"FingerC{side}", f"wrist{side}", f"fingerC{side}", f"ForeArm{side}"),
        (f"Thigh{side}", f"hipJ{side}", f"knee{side}", "Hips"),
        (f"Shin{side}", f"knee{side}", f"ankle{side}", f"Thigh{side}"),
        (f"Talon{side}", f"ankle{side}", f"talon{side}", f"Shin{side}"),
    ]


def materials():
    return {
        "skin": lib.skin_material("Skin", (0.03, 0.025, 0.025), (0.17, 0.13, 0.12), roughness=(0.35, 0.6), mottle=5,
                                  cells=26, bump=0.55),
        "membrane": lib.flat_material("Membrane", (0.13, 0.055, 0.05), 0.6),
        "bone": lib.flat_material("Bone", (0.55, 0.5, 0.42), 0.35),
        "eye": lib.flat_material("Eye", (1.0, 0.6, 0.15), 0.1, emission=(1.0, 0.55, 0.1), strength=3.0),
    }


def membrane(material, side, sx):
    """Two-sided wing membrane; every vertex is pinned to one bone so the skin stretches."""
    j = {k: Vector(v) for k, v in JOINTS.items()}
    a, b, c = j[f"fingerA{side}"], j[f"fingerB{side}"], j[f"fingerC{side}"]
    wrist, elbow, shoulder = j[f"wrist{side}"], j[f"elbow{side}"], j[f"shoulder{side}"]
    chest_side, hip_side = Vector((1.0 * sx, -0.6, 3.6)), Vector((1.0 * sx, 3.4, 3.1))
    ab = wrist.lerp((a + b) / 2, 0.78)
    bc = wrist.lerp((b + c) / 2, 0.8)
    ch = elbow.lerp((c + hip_side) / 2, 0.85)
    points = [
        (shoulder, f"UpperArm{side}"), (elbow, f"ForeArm{side}"), (wrist, f"ForeArm{side}"),
        (a, f"FingerA{side}"), (ab, f"FingerA{side}"), (b, f"FingerB{side}"), (bc, f"FingerB{side}"), (c, f"FingerC{side}"),
        (ch, f"ForeArm{side}"), (hip_side, "Hips"), (chest_side, "Chest"),
    ]
    S, E, W, A, AB, B, BC, C, CH, H, CS = range(len(points))
    faces = [(W, A, AB), (W, AB, B), (W, B, BC), (W, BC, C), (W, C, E), (E, C, CH), (E, CH, H), (E, H, CS),
             (E, CS, S), (S, W, E)]
    verts = [tuple(p) for p, _ in points]
    back = [(x, y, z - 0.04) for x, y, z in verts]
    count = len(verts)
    mesh = bpy.data.meshes.new(f"Membrane{side}")
    mesh.from_pydata(verts + back, [], faces + [tuple(count + i for i in reversed(f)) for f in faces])
    obj = bpy.data.objects.new(f"Membrane{side}", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    for index, (_, bone) in enumerate(points):
        group = obj.vertex_groups.get(f"bind:{bone}") or obj.vertex_groups.new(name=f"bind:{bone}")
        group.add([index, index + count], 1.0, "REPLACE")
    return obj


def details(body, mats):
    parts = []
    bone_mat = mats["bone"]
    for side, sx in (("L", 1), ("R", -1)):
        parts.append(membrane(mats["membrane"], side, sx))
        wrist = Vector(JOINTS[f"wrist{side}"])
        parts.append(lib.segment(bone_mat, f"ForeArm{side}", wrist, wrist + Vector((0.3 * sx, -1.1, 0.5)), 0.14, vertices=6, tip=0.0))
        talon = Vector(JOINTS[f"talon{side}"])
        for k in (-1, 0, 1):
            base = talon + Vector((0.18 * k, 0.1, 0.15))
            parts.append(lib.segment(bone_mat, f"Talon{side}", base, base + Vector((0.15 * k, -0.9, -0.35)), 0.11, vertices=6, tip=0.0))
        # crest horns swept back from the skull
        for k, (y, z, length) in enumerate(((-5.6, 5.2, 2.4), (-5.0, 5.3, 2.0), (-4.5, 5.1, 1.5))):
            base = Vector((0.35 * sx, y, z))
            parts.append(lib.segment(bone_mat, "Head", base, base + Vector((0.35 * sx, length, 0.45 * length)), 0.16 - 0.03 * k,
                                     vertices=6, tip=0.0))
        location, normal = lib.surface(body, (3 * sx, -6.0, 4.85), (-sx, 0, 0))
        if location is not None:
            eye = lib.add_part(bpy.ops.mesh.primitive_uv_sphere_add, mats["eye"], segments=8, ring_count=5, radius=0.13,
                               location=location + normal * 0.03)
            parts.append(lib.bind(eye, "Head"))
    # teeth along both jaws
    for k in range(5):
        y = -7.2 + k * 0.35
        for sx in (1, -1):
            upper = Vector((0.2 * sx, y, 4.1))
            parts.append(lib.segment(bone_mat, "Head", upper, upper + Vector((0, 0, -0.3)), 0.06, vertices=4, tip=0.0))
            lower = Vector((0.15 * sx, y + 0.2, 3.9))
            parts.append(lib.segment(bone_mat, "Jaw", lower, lower + Vector((0, 0, 0.25)), 0.05, vertices=4, tip=0.0))
    # dorsal spikes and the tail blade
    for bone, y in (("Chest", -0.6), ("Spine", 0.6), ("Spine", 1.8), ("Hips", 3.0)):
        location, normal = lib.surface(body, (0, y, 8), (0, 0, -1))
        if location is not None:
            parts.append(lib.segment(bone_mat, bone, location - normal * 0.1, location + Vector((0, 0.5, 0.8)), 0.2, vertices=5, tip=0.0))
    parts.append(lib.plate(bone_mat, "Tail2", (0, 9.6, 3.4), (0.12, 1.6, 1.0), rotation=(math.radians(20), 0, 0), bevel=0.05))
    return parts


def wings(up, sweep=0.0, fold=0.0):
    """up: degrees raised; sweep: degrees swept back; fold: degrees the hand folds in."""
    return {
        "UpperArmL": (0, sweep, -up), "UpperArmR": (0, -sweep, up),
        "ForeArmL": (0, fold, -up * 0.45), "ForeArmR": (0, -fold, up * 0.45),
        "FingerAL": (0, fold * 0.6, -up * 0.2), "FingerAR": (0, -fold * 0.6, up * 0.2),
        "FingerBL": (0, fold * 0.5, -up * 0.2), "FingerBR": (0, -fold * 0.5, up * 0.2),
        "FingerCL": (0, fold * 0.3, 0), "FingerCR": (0, -fold * 0.3, 0),
    }


def legs(pitch, curl=0.0):
    return {"ThighL": (pitch, 0, 0), "ThighR": (pitch, 0, 0), "TalonL": (-curl, 0, 0), "TalonR": (-curl, 0, 0)}


def actions(rig):
    tau = math.tau
    w = lib.window

    def hover(t):
        p = t * tau
        beat = math.sin(p)
        return lib.merge(wings(38 * beat - 4, 0, 10 * max(0.0, -beat)), legs(-15), {"Neck": (5 * beat, 0, 0),
                         "Tail1": (6 * beat, 0, 0), "Tail2": (0, 10 * math.sin(p * 0.5), 0)}), (0, 0, -0.5 * beat)

    def cruise(t):
        p = t * tau
        beat = math.sin(p)
        return lib.merge(wings(42 * beat, 0, 15 * max(0.0, -beat)), legs(-35), {"Neck": (-8, 0, 0)}), (0, 0, -0.6 * beat)

    def glide(t):
        p = t * tau
        return lib.merge(wings(8 + 4 * math.sin(p), 0, 0), legs(-45), {"Neck": (-12, 0, 0),
                         "Tail2": (0, 6 * math.sin(p), 0)}), (0, 0, 0.2 * math.sin(p))

    def swoop(t):
        tuck = w(t, 0, 0.4) * (1 - w(t, 0.8, 1.0))
        strike = w(t, 0.45, 0.7) * (1 - w(t, 0.85, 1.0))
        return lib.merge(wings(10 * tuck, 55 * tuck, 40 * tuck), legs(-30 * tuck + 75 * strike, 30 * (1 - strike)),
                         {"Neck": (-25 * tuck, 0, 0), "Head": (-10 * tuck, 0, 0), "Jaw": (-30 * strike, 0, 0)}), (0, 0, 0)

    def grab(t):
        reach = w(t, 0, 0.3) * (1 - w(t, 0.45, 0.6))
        clench = w(t, 0.4, 0.6)
        beat = math.sin(t * tau * 2)
        return lib.merge(wings(45 * beat, 0, 0), legs(70 * reach + 20 * clench, -30 * reach + 50 * clench),
                         {"Neck": (-15, 0, 0)}), (0, 0, 0.5 * beat)

    def bite(t):
        coil, strike, back = w(t, 0, 0.3), w(t, 0.3, 0.5), w(t, 0.7, 1.0)
        rot = {"Neck": (25 * coil * (1 - strike) - 25 * strike * (1 - back), 0, 0), "Head": (-15 * strike * (1 - back), 0, 0),
               "Jaw": (-40 * coil * (1 - back), 0, 0)}
        return lib.merge(wings(20 * math.sin(t * tau)), legs(-15), rot), (0, -1.0 * strike * (1 - back), 0)

    def roar(t):
        k = w(t, 0, 0.3) * (1 - w(t, 0.8, 1.0))
        shake = math.sin(t * tau * 8) * k
        return lib.merge(wings(55 * k, -10 * k, 0), legs(-20), {"Neck": (35 * k, 4 * shake, 0), "Head": (15 * k, 0, 0),
                         "Jaw": (-50 * k, 0, 0)}), (0, 0, 0.6 * k)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return lib.merge(wings(-20 * k), {"Neck": (20 * k, 10 * k, 0), "Spine": (10 * k, 0, 0)}), (0, 0.6 * k, 0.3 * k)

    def stagger(t):
        flail = math.sin(t * tau * 3) * (1 - w(t, 0.75, 1.0))
        drop = w(t, 0, 0.4) * (1 - w(t, 0.7, 1.0))
        return lib.merge(wings(40 * flail - 20 * drop, 0, 25 * drop), legs(30 * drop),
                         {"Neck": (-25 * drop, 15 * flail, 0), "Spine": (0, 0, 12 * flail)}), (0, 0, -1.5 * drop)

    def perch(t):
        b = math.sin(t * tau)
        return lib.merge(wings(-30, 70, 60), {"Hips": (25, 0, 0), "Chest": (8, 0, 0), "Neck": (15 + 3 * b, 12 * math.sin(t * tau * 0.5), 0),
                         "ThighL": (35, 0, 0), "ThighR": (35, 0, 0), "ShinL": (-30, 0, 0), "ShinR": (-30, 0, 0),
                         "Tail1": (-20, 0, 0), "Tail2": (-10, 8 * b, 0)}), (0, 0, -0.6 + 0.05 * b)

    def death_side(t):
        fall = w(t, 0, 0.6)
        return lib.merge(wings(-35 * fall, 20 * fall, 40 * fall), {"Spine": (0, 0, 80 * fall), "Neck": (-30 * fall, 20 * fall, 0),
                         "Jaw": (-25 * fall, 0, 0)}), (0, 0, -2.4 * fall)

    def death_forward(t):
        fall = w(t, 0, 0.55)
        return lib.merge(wings(-25 * fall, 35 * fall, 50 * fall), {"Hips": (-25 * fall, 0, 0), "Neck": (-35 * fall, 0, 0),
                         "Head": (-20 * fall, 0, 0)}), (0, -1.5 * fall, -2.6 * fall)

    return [
        ("Idle", 36, hover), ("Walk", 44, cruise), ("Run", 60, glide), ("AttackSwoop", 36, swoop), ("AttackGrab", 30, grab),
        ("AttackBite", 26, bite), ("Roar", 48, roar), ("HitReact", 14, hit), ("Stagger", 60, stagger), ("Perch", 90, perch),
        ("DeathSide", 48, death_side), ("DeathForward", 48, death_forward),
    ]


lib.build(lib.Spec(
    name=NAME, joints=JOINTS, radii=RADII, edges=EDGES, root_joint="chest", bones=BONES,
    materials=materials, details=details, actions=actions, budget=0.4, lumps=0.05,
    root_bone=((0, 1.0, 0), (0, -1.0, 0)), texture_size=1024,
    shots=[
        ("ThreeQuarter", (22, -26, 14), (0, 0, 3.5), "Idle", 9),
        ("Front", (0, -34, 8), (0, 0, 3.5), "Run", 0),
        ("Top", (0, -6, 40), (0, 0, 3), "Run", 0),
        ("Head", (4, -13, 6), (0, -6, 4.5), "Idle", 0),
        ("Swoop", (20, -24, 10), (0, 0, 3), "AttackSwoop", 20),
        ("Perch", (16, -18, 8), (0, 0, 2.5), "Perch", 0),
    ],
))
