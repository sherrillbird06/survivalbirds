"""Builds the Longshank, the lanky stalker (brief section 5.3), with creature_lib.

    blender -b --factory-startup --python assets/blender/scripts/build_stalker.py -- .

A hunched, eyeless biped about 7.5 studs tall with arms that hang past its knees,
digitigrade legs, a long skull with a split jaw and sensory pits, and a ridge of
spurs down the spine. Pitch signs (creature_lib): up-pointing bones lean BACK with
+pitch, so the trunk leans forward with negative pitch; arms and legs (pointing
down) swing forward with +pitch; the jaw (forward-down) opens with negative pitch.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import creature_lib as lib  # noqa: E402
from mathutils import Vector  # noqa: E402

NAME = "Creature_Stalker"

JOINTS = {
    "pelvis": (0, 0.3, 4.4),
    "mid": (0, 0.05, 5.35),
    "chest": (0, -0.45, 6.25),
    "neckBase": (0, -0.95, 6.75),
    "head": (0, -1.5, 6.95),
    "skull": (0, -2.2, 6.85),
    "jawMid": (0, -1.9, 6.6),
    "jawTip": (0, -2.3, 6.45),
}
for side, sx in (("L", 1), ("R", -1)):
    JOINTS.update({
        f"hip{side}": (0.42 * sx, 0.3, 4.15),
        f"knee{side}": (0.5 * sx, -0.55, 2.8),
        f"hock{side}": (0.5 * sx, 0.45, 1.25),
        f"foot{side}": (0.5 * sx, 0.1, 0.16),
        f"toe{side}": (0.5 * sx, -0.5, 0.06),
        f"shoulder{side}": (0.72 * sx, -0.55, 6.2),
        f"elbow{side}": (0.95 * sx, -0.85, 4.5),
        f"wrist{side}": (0.92 * sx, -1.1, 2.55),
        f"hand{side}": (0.88 * sx, -1.3, 1.65),
    })

RADII = {
    "pelvis": (0.38, 0.32), "mid": (0.28, 0.24), "chest": (0.55, 0.42), "neckBase": (0.2, 0.2),
    "head": (0.3, 0.34), "skull": (0.15, 0.18), "jawMid": (0.14, 0.1), "jawTip": (0.07, 0.05),
}
for side in "LR":
    RADII.update({
        f"hip{side}": (0.26, 0.26), f"knee{side}": (0.13, 0.13), f"hock{side}": (0.09, 0.09),
        f"foot{side}": (0.1, 0.08), f"toe{side}": (0.08, 0.04),
        f"shoulder{side}": (0.2, 0.2), f"elbow{side}": (0.11, 0.11), f"wrist{side}": (0.08, 0.08),
        f"hand{side}": (0.15, 0.06),
    })

EDGES = [
    ("pelvis", "mid"), ("mid", "chest"), ("chest", "neckBase"), ("neckBase", "head"),
    ("head", "skull"), ("head", "jawMid"), ("jawMid", "jawTip"),
]
for side in "LR":
    EDGES += [
        ("pelvis", f"hip{side}"), (f"hip{side}", f"knee{side}"), (f"knee{side}", f"hock{side}"),
        (f"hock{side}", f"foot{side}"), (f"foot{side}", f"toe{side}"),
        ("chest", f"shoulder{side}"), (f"shoulder{side}", f"elbow{side}"),
        (f"elbow{side}", f"wrist{side}"), (f"wrist{side}", f"hand{side}"),
    ]

BONES = [
    ("Hips", "pelvis", "mid", "Root"),
    ("Spine", "mid", "chest", "Hips"),
    ("Chest", "chest", "neckBase", "Spine"),
    ("Neck", "neckBase", "head", "Chest"),
    ("Head", "head", "skull", "Neck"),
    ("Jaw", "head", "jawTip", "Head"),
]
for side in "LR":
    BONES += [
        (f"Thigh{side}", f"hip{side}", f"knee{side}", "Hips"),
        (f"Shin{side}", f"knee{side}", f"hock{side}", f"Thigh{side}"),
        (f"Meta{side}", f"hock{side}", f"foot{side}", f"Shin{side}"),
        (f"Foot{side}", f"foot{side}", f"toe{side}", f"Meta{side}"),
        (f"UpperArm{side}", f"shoulder{side}", f"elbow{side}", "Chest"),
        (f"ForeArm{side}", f"elbow{side}", f"wrist{side}", f"UpperArm{side}"),
        (f"Hand{side}", f"wrist{side}", f"hand{side}", f"ForeArm{side}"),
    ]


def materials():
    return {
        "skin": lib.skin_material("Skin", (0.1, 0.1, 0.12), (0.5, 0.48, 0.47), roughness=(0.35, 0.6), mottle=7),
        "claw": lib.flat_material("Claw", (0.16, 0.14, 0.12), 0.35),
        "pit": lib.flat_material("Pit", (0.05, 0.02, 0.02), 0.2, emission=(0.45, 0.05, 0.04), strength=2.0),
    }


def details(body, mats):
    parts = []
    # Spurs down the spine, raking back.
    for i, t in enumerate((0.15, 0.35, 0.55, 0.75, 0.9)):
        a, b = Vector(JOINTS["pelvis"]), Vector(JOINTS["neckBase"])
        center = a.lerp(b, t)
        location, _ = lib.surface(body, center + Vector((0, 3, 0.4)), (0, -1, -0.15))
        if location is None:
            continue
        height = 0.22 + 0.1 * math.sin(i / 4 * math.pi)
        spur = lib.add_part(
            bpy.ops.mesh.primitive_cone_add, mats["claw"], vertices=5, radius1=0.07, radius2=0.0, depth=height,
            location=location + Vector((0, height * 0.3, 0.02)), rotation=(math.radians(-60), 0, 0),
        )
        parts.append(lib.bind(spur, "Hips" if t < 0.3 else ("Spine" if t < 0.65 else "Chest")))
    for side, sx in (("L", 1), ("R", -1)):
        # Three long finger claws per hand, curling forward and down.
        hand = Vector(JOINTS[f"hand{side}"])
        for k, spread in enumerate((-0.12, 0.0, 0.12)):
            tip = hand + Vector((spread * sx, -0.55, -0.75 + 0.05 * k))
            parts.append(lib.segment(mats["claw"], f"Hand{side}", hand, tip, 0.04, vertices=5, tip=0.005))
        # Sensory pits along the skull instead of eyes.
        for k in range(3):
            location, normal = lib.surface(body, (1.5 * sx, -1.6 - 0.22 * k, 7.0 - 0.03 * k), (-sx, 0, 0))
            if location is not None:
                pit = lib.add_part(
                    bpy.ops.mesh.primitive_uv_sphere_add, mats["pit"], segments=8, ring_count=5, radius=0.045,
                    location=location - normal * 0.02,
                )
                parts.append(lib.bind(pit, "Head"))
        # Needle teeth along the split jaw.
        for i in range(4):
            t = 0.15 + 0.7 * i / 3
            jaw = Vector(JOINTS["jawMid"]).lerp(Vector(JOINTS["jawTip"]), t)
            tooth = lib.add_part(
                bpy.ops.mesh.primitive_cone_add, mats["claw"], vertices=4, radius1=0.025, radius2=0.0, depth=0.12,
                location=(0.06 * sx, jaw.y, jaw.z + 0.1),
            )
            parts.append(lib.bind(tooth, "Jaw"))
    return parts


def legs(phase_l, phase_r, swing, lift):
    rot = {}
    for side, phase in (("L", phase_l), ("R", phase_r)):
        s, c = math.sin(phase), max(0.0, math.cos(phase))
        rot[f"Thigh{side}"] = (swing * s, 0, 0)
        rot[f"Shin{side}"] = (-lift * c, 0, 0)
        rot[f"Meta{side}"] = (lift * 0.8 * c, 0, 0)
    return rot


def actions(rig):
    tau = math.tau
    w = lib.window

    def idle(t):
        b = math.sin(t * tau)
        twitch = math.sin(t * tau * 3) * max(0.0, math.sin(t * tau * 0.5))
        return {
            "Chest": (1.5 * b, 0, 0), "Neck": (-4 * b, 10 * twitch, 0), "Head": (2 * b, 0, 12 * twitch),
            "Jaw": (-4 - 3 * b, 0, 0), "UpperArmL": (3 * b, 0, 2), "UpperArmR": (3 * math.sin(t * tau + 1), 0, -2),
            "ForeArmL": (6, 0, 0), "ForeArmR": (6, 0, 0),
        }, (0, 0, 0.04 * b)

    def walk(t):
        p = t * tau
        rot = legs(p, p + math.pi, 24, 32)
        rot.update({
            "Hips": (0, 4 * math.sin(p), 0), "Spine": (-4, -3 * math.sin(p), 0), "Neck": (-6, 0, 0),
            "UpperArmL": (-16 * math.sin(p), 0, 0), "UpperArmR": (16 * math.sin(p), 0, 0),
            "ForeArmL": (10, 0, 0), "ForeArmR": (10, 0, 0), "Head": (0, 6 * math.sin(p * 0.5), 0),
        })
        return rot, (0, 0, 0.08 * math.sin(2 * p))

    def run(t):
        p = t * tau
        rot = legs(p, p + math.pi, 46, 60)
        reach = math.sin(p)
        rot.update({
            "Hips": (-12, 0, 0), "Spine": (-18, 0, 0), "Chest": (-8, 0, 0), "Neck": (10, 0, 0),
            "UpperArmL": (45 - 30 * reach, 0, 6), "UpperArmR": (45 + 30 * reach, 0, -6),
            "ForeArmL": (20, 0, 0), "ForeArmR": (20, 0, 0), "Jaw": (-10, 0, 0),
        })
        return rot, (0, 0, -0.3 + 0.25 * abs(reach))

    def slash(t):
        wind, strike, back = w(t, 0, 0.35), w(t, 0.35, 0.55), w(t, 0.65, 1.0)
        up = wind * (1 - strike)
        down = strike * (1 - back)
        arm = 140 * up - 30 * down
        rot = {
            "UpperArmL": (arm, 0, 25 * up), "UpperArmR": (arm, 0, -25 * up),
            "ForeArmL": (40 * up + 10 * down, 0, 0), "ForeArmR": (40 * up + 10 * down, 0, 0),
            "Spine": (8 * up - 20 * down, 0, 0), "Hips": (-10 * down, 0, 0), "Neck": (-10 * up, 0, 0),
            "Jaw": (-30 * (up + down), 0, 0),
        }
        return rot, (0, -0.8 * down, 0)

    def lunge(t):
        coil, air, land = w(t, 0, 0.25), w(t, 0.25, 0.7), w(t, 0.7, 1.0)
        arc = math.sin(air * math.pi)
        reach = arc * (1 - land)
        rot = legs(0, 0, -25 * coil * (1 - air) + 30 * reach, 40 * coil * (1 - air))
        rot.update({
            "Hips": (-25 * reach, 0, 0), "Spine": (-20 * reach, 0, 0),
            "UpperArmL": (100 * reach, 0, 20 * reach), "UpperArmR": (100 * reach, 0, -20 * reach),
            "ForeArmL": (-20 * reach, 0, 0), "ForeArmR": (-20 * reach, 0, 0), "Jaw": (-35 * reach, 0, 0),
        })
        return rot, (0, -5.0 * air, -0.6 * coil * (1 - air) + 1.8 * arc)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return {"Spine": (12 * k, 0, 0), "Neck": (15 * k, 0, 0), "Head": (10 * k, 0, 10 * k),
                "UpperArmL": (-15 * k, 0, 10 * k), "UpperArmR": (-10 * k, 0, -10 * k), "Jaw": (-20 * k, 0, 0)}, (0, 0.3 * k, 0)

    def stagger(t):
        sway = math.sin(t * tau * 1.5) * (1 - t)
        rot = lib.merge(legs(t * tau, t * tau + 1.5, 12 * (1 - t), 20 * (1 - t)),
                        {"Hips": (0, 0, 8 * sway), "Chest": (0, 0, -10 * sway), "Neck": (8 * (1 - t), 0, 0),
                         "UpperArmL": (0, 0, 25 * sway), "UpperArmR": (0, 0, 25 * sway)})
        return rot, (0.3 * sway, 0.4 * t, -0.2 * math.sin(t * math.pi))

    def death_forward(t):
        buckle, fall = w(t, 0, 0.35), w(t, 0.3, 0.8)
        rot = {"ThighL": (45 * buckle, 0, 0), "ThighR": (40 * buckle, 0, 0), "ShinL": (-70 * buckle, 0, 0),
               "ShinR": (-65 * buckle, 0, 0), "Hips": (-75 * fall, 0, 0), "Spine": (-10 * fall, 0, 0),
               "Neck": (20 * fall, 0, 15 * fall), "UpperArmL": (60 * fall, 0, 20), "UpperArmR": (50 * fall, 0, -20),
               "Jaw": (-25 * fall, 0, 0)}
        return rot, (0, -1.5 * fall, -1.6 * buckle - 2.3 * fall)

    def death_side(t):
        fall, limp = w(t, 0.05, 0.6), w(t, 0.5, 1.0)
        rot = {"Hips": (0, 0, 80 * fall), "ThighL": (30 * limp, 0, 0), "ShinL": (-40 * limp, 0, 0),
               "UpperArmL": (40 * limp, 0, 30 * limp), "UpperArmR": (20 * limp, 0, 0), "Neck": (0, 0, 25 * limp),
               "Jaw": (-25 * limp, 0, 0)}
        return rot, (0.6 * fall, 0, -3.6 * fall)

    def climb(t):
        p = t * tau
        rot = legs(p + math.pi, p, 20, 50)
        rot.update({"Hips": (-30, 0, 0), "Spine": (-25, 0, 0), "Neck": (25, 0, 0),
                    "UpperArmL": (150 + 25 * math.sin(p), 0, 15), "UpperArmR": (150 - 25 * math.sin(p), 0, -15),
                    "ForeArmL": (-20 + 30 * max(0, math.cos(p)), 0, 0), "ForeArmR": (-20 + 30 * max(0, -math.cos(p)), 0, 0)})
        return rot, (0, -0.6, 0.15 * math.sin(2 * p))

    def leap(t):
        coil, air, land = w(t, 0, 0.25), w(t, 0.25, 0.75), w(t, 0.75, 1.0)
        arc = math.sin(air * math.pi)
        tuck = arc * (1 - land)
        rot = legs(0, 0, 40 * tuck, 50 * coil * (1 - air) + 30 * tuck)
        rot.update({"UpperArmL": (70 * tuck, 0, 0), "UpperArmR": (70 * tuck, 0, 0), "Hips": (-15 * tuck, 0, 0)})
        return rot, (0, -4.0 * air, -0.5 * coil * (1 - air) + 2.4 * arc)

    return [
        ("Idle", 60, idle), ("Walk", 34, walk), ("Run", 18, run), ("AttackSlash", 24, slash),
        ("AttackLunge", 30, lunge), ("HitReact", 12, hit), ("Stagger", 30, stagger),
        ("DeathForward", 40, death_forward), ("DeathSide", 40, death_side), ("Climb", 30, climb), ("Leap", 30, leap),
    ]


lib.build(lib.Spec(
    name=NAME, joints=JOINTS, radii=RADII, edges=EDGES, root_joint="pelvis", bones=BONES,
    root_bone=((0, 0.8, 0), (0, -0.2, 0)), materials=materials, details=details, actions=actions, budget=0.66,
    shots=[
        ("ThreeQuarter", (8.0, -9.5, 6.5), (0, -0.6, 4.2), "Idle", 0),
        ("Side", (13.0, -0.5, 4.5), (0, -0.5, 4.0), "Idle", 0),
        ("Head", (2.5, -5.0, 7.2), (0, -1.8, 6.8), "Idle", 0),
        ("Run", (11.0, -4.0, 4.2), (0, -0.5, 3.6), "Run", 4),
        ("Slash", (9.0, -8.0, 5.5), (0, -1.0, 4.5), "AttackSlash", 14),
        ("DeathForward", (9.0, -6.0, 5.0), (0, -1.5, 1.0), "DeathForward", 40),
    ],
))
