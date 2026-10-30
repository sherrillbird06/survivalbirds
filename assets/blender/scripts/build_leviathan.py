"""Builds the Siltmaw, the giant river leviathan (brief section 5.3), with creature_lib.

    blender -b --factory-startup --python assets/blender/scripts/build_leviathan.py -- .

An eel-like river serpent about 44 studs long: a broad blunt head with a hinged lower jaw
full of hooked teeth, milky pin eyes and trailing barbels, a pair of paddle fins behind the
head, bony plates down the back (the dorsal ridge that breaks the surface when it stalks),
and a vertical tail fin. The spine chains outwards from the middle (Spine3 forward to the
head, Spine4 back to the tail); undulation is yaw on every segment.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import creature_lib as lib  # noqa: E402
from mathutils import Vector  # noqa: E402

NAME = "Creature_Leviathan"
SPINE_Y = {"neck": -14.5, "s1": -10, "s2": -5, "s3": 0, "s4": 5, "s5": 10, "s6": 15, "tail": 19.5}

JOINTS = {"snout": (0, -21, 0.3), "head": (0, -18, 0.4), "jawTip": (0, -20.4, -0.9), "finTip": (0, 23, 0)}
for joint, y in SPINE_Y.items():
    JOINTS[joint] = (0, y, 0)
for side, sx in (("L", 1), ("R", -1)):
    JOINTS.update({f"finBase{side}": (1.7 * sx, -13, -0.8), f"finTip{side}": (4.4 * sx, -10.5, -1.7)})

RADII = {
    "snout": (1.3, 1.0), "head": (2.2, 1.8), "jawTip": (0.9, 0.5), "neck": (2.1, 1.9), "s1": (2.3, 2.1),
    "s2": (2.2, 2.0), "s3": (2.0, 1.8), "s4": (1.7, 1.5), "s5": (1.3, 1.2), "s6": (0.9, 0.8), "tail": (0.5, 0.45),
    "finTip": (0.12, 0.1),
}
for side in "LR":
    RADII.update({f"finBase{side}": (0.4, 0.22), f"finTip{side}": (0.1, 0.05)})

EDGES = [("finTip", "tail"), ("tail", "s6"), ("s6", "s5"), ("s5", "s4"), ("s4", "s3"), ("s3", "s2"), ("s2", "s1"),
         ("s1", "neck"), ("neck", "head"), ("head", "snout"), ("head", "jawTip")]
BONES = [
    ("Spine3", "s3", "s2", "Root"),
    ("Spine2", "s2", "s1", "Spine3"),
    ("Spine1", "s1", "neck", "Spine2"),
    ("Neck", "neck", "head", "Spine1"),
    ("Head", "head", "snout", "Neck"),
    ("Jaw", "head", "jawTip", "Head"),
    ("Spine4", "s3", "s4", "Root"),
    ("Spine5", "s4", "s5", "Spine4"),
    ("Spine6", "s5", "s6", "Spine5"),
    ("Tail", "s6", "tail", "Spine6"),
    ("TailFin", "tail", "finTip", "Tail"),
]
for side in "LR":
    EDGES += [("neck", f"finBase{side}"), (f"finBase{side}", f"finTip{side}")]
    BONES += [(f"Fin{side}", f"finBase{side}", f"finTip{side}", "Neck")]

# head-to-tail order for the travelling wave, with each segment's share of the swing
WAVE = [("Neck", 0.35), ("Spine1", 0.45), ("Spine2", 0.55), ("Spine3", 0.6), ("Spine4", 0.7), ("Spine5", 0.85),
        ("Spine6", 1.0), ("Tail", 1.15), ("TailFin", 1.3)]


def materials():
    return {
        "skin": lib.skin_material("Skin", (0.03, 0.045, 0.04), (0.17, 0.21, 0.16), roughness=(0.2, 0.45), mottle=3,
                                  cells=12, bump=0.5),
        "plate": lib.flat_material("Plate", (0.2, 0.19, 0.15), 0.5),
        "tooth": lib.flat_material("Tooth", (0.78, 0.74, 0.6), 0.3),
        "eye": lib.flat_material("Eye", (0.75, 0.8, 0.65), 0.1, emission=(0.5, 0.6, 0.45), strength=1.0),
    }


def details(body, mats):
    parts = []
    # Dorsal ridge: plates down the back that break the surface while it stalks.
    for bone, y, size in (("Spine1", -11, 1.5), ("Spine2", -7, 1.7), ("Spine2", -3.5, 1.8), ("Spine3", -0.5, 1.7),
                          ("Spine4", 3, 1.6), ("Spine4", 6, 1.4), ("Spine5", 9, 1.2), ("Spine5", 12, 1.0),
                          ("Spine6", 15, 0.8)):
        location, normal = lib.surface(body, (0, y, 6), (0, 0, -1))
        if location is not None:
            parts.append(lib.plate(mats["plate"], bone, location + Vector((0, 0, size * 0.45)),
                                   (0.25, size * 1.4, size), rotation=(math.radians(-25), 0, 0), bevel=0.08))
    # Vertical tail fin.
    parts.append(lib.plate(mats["plate"], "TailFin", (0, 21.5, 0), (0.15, 3.5, 3.6), bevel=0.05))
    # Hooked teeth along the upper and lower jaw.
    for k in range(9):
        angle = math.radians(-70 + k * 17.5)
        upper = Vector((1.15 * math.sin(angle), -20.2 + 0.9 * (1 - math.cos(angle)), -0.15))
        parts.append(lib.segment(mats["tooth"], "Head", upper, upper + Vector((0, -0.2, -0.6)), 0.14, vertices=5, tip=0.0))
        lower = Vector((0.75 * math.sin(angle), -19.9 + 0.7 * (1 - math.cos(angle)), -0.6))
        parts.append(lib.segment(mats["tooth"], "Jaw", lower, lower + Vector((0, -0.15, 0.5)), 0.12, vertices=5, tip=0.0))
    # Barbels and pin eyes.
    for sx in (1, -1):
        root = Vector((0.9 * sx, -20.4, -0.2))
        parts.append(lib.segment(mats["skin"], "Head", root, root + Vector((0.8 * sx, 1.5, -1.4)), 0.12, vertices=5, tip=0.02))
        location, normal = lib.surface(body, (4 * sx, -18.6, 0.9), (-sx, 0, 0))
        if location is not None:
            eye = lib.add_part(bpy.ops.mesh.primitive_uv_sphere_add, mats["eye"], segments=8, ring_count=5, radius=0.22,
                               location=location + normal * 0.05)
            parts.append(lib.bind(eye, "Head"))
    return parts


def wave(phase, amplitude, length=0.9):
    return {bone: (0, amplitude * share * math.sin(phase - k * length), 0) for k, (bone, share) in enumerate(WAVE)}


def fins(beat):
    return {"FinL": (0, 0, -beat), "FinR": (0, 0, beat)}


def actions(rig):
    tau = math.tau
    w = lib.window

    def idle(t):
        p = t * tau
        return lib.merge(wave(p, 5), fins(10 * math.sin(p * 2))), (0, 0, 0.2 * math.sin(p))

    def swim(t):
        p = t * tau
        return lib.merge(wave(p, 11), fins(18 * math.sin(p * 2))), (0, 0, 0)

    def run(t):
        p = t * tau
        return lib.merge(wave(p, 16, 1.0), fins(25)), (0, 0, 0)

    def bite(t):
        rise, strike, back = w(t, 0, 0.35), w(t, 0.35, 0.55), w(t, 0.65, 1.0)
        up = rise * (1 - strike)
        lunge = strike * (1 - back)
        rot = {"Spine1": (18 * up - 8 * lunge, 0, 0), "Neck": (22 * up - 12 * lunge, 0, 0), "Head": (10 * up - 15 * lunge, 0, 0),
               "Jaw": (-40 * up + 35 * lunge, 0, 0)}
        return lib.merge(rot, fins(30 * up)), (0, -2.5 * lunge, 2.0 * up + 0.5 * lunge)

    def emerge(t):
        arc = math.sin(w(t, 0, 0.6) * math.pi * 0.5) * (1 - w(t, 0.75, 1.0))
        roar = math.sin(t * tau * 6) * arc
        rot = {"Spine2": (15 * arc, 0, 0), "Spine1": (25 * arc, 0, 0), "Neck": (25 * arc, 3 * roar, 0),
               "Jaw": (-45 * arc, 0, 0), "Spine5": (-8 * arc, 0, 0), "Spine6": (-10 * arc, 0, 0)}
        return lib.merge(rot, fins(35 * arc)), (0, 0, 3.0 * arc)

    def dive(t):
        down = math.sin(w(t, 0, 1.0) * math.pi)
        rot = {"Spine1": (-20 * down, 0, 0), "Neck": (-20 * down, 0, 0), "Spine5": (15 * down, 0, 0),
               "Spine6": (25 * down, 0, 0), "Tail": (30 * down, 0, 0), "TailFin": (20 * down, 0, 0)}
        return rot, (0, 0, -2.5 * down)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return lib.merge(wave(t * tau * 2, 10 * k), {"Neck": (12 * k, 0, 0), "Jaw": (-20 * k, 0, 0)}), (0, 0, 0)

    def death_side(t):
        roll = w(t, 0, 0.7)
        return {"Spine3": (0, 0, 120 * roll), "Spine4": (0, 0, 0), "Jaw": (-25 * roll, 0, 0)}, (0, 0, -3 * roll)

    return [
        ("Idle", 90, idle), ("Walk", 50, swim), ("Run", 30, run), ("AttackBite", 36, bite), ("Emerge", 48, emerge),
        ("Dive", 36, dive), ("HitReact", 14, hit), ("DeathSide", 48, death_side),
    ]


lib.build(lib.Spec(
    name=NAME, joints=JOINTS, radii=RADII, edges=EDGES, root_joint="s3", bones=BONES,
    materials=materials, details=details, actions=actions, budget=0.6, lumps=0.12, branch_smoothing=0.8,
    root_bone=((0, 2, 0), (0, -2, 0)), texture_size=1024,
    shots=[
        ("ThreeQuarter", (30, -38, 18), (0, -4, 0), "Idle", 0),
        ("Side", (52, 0, 6), (0, 0, 0), "Walk", 12),
        ("Head", (9, -32, 4), (0, -19, 0), "Idle", 0),
        ("Bite", (24, -36, 10), (0, -18, 1.5), "AttackBite", 12),
        ("Emerge", (30, -40, 10), (0, -12, 2), "Emerge", 26),
    ],
))
