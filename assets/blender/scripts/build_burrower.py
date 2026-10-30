"""Builds the Delver, the pale eyeless burrower (brief section 5.3), with creature_lib.

    blender -b --factory-startup --python assets/blender/scripts/build_burrower.py -- .

A hunched, hairless digger about 6.5 studs long: a heavy chest over two huge shovel-clawed
forelimbs, short hind legs, a blind wedge head ending in a ring of feeler tendrils, and a
naked tail. Down-pointing limbs swing forward with +pitch; the spine and head (pointing
forward) tip up with +pitch.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creature_lib as lib  # noqa: E402
from mathutils import Vector  # noqa: E402

NAME = "Creature_Burrower"

JOINTS = {
    "snout": (0, -3.1, 1.25), "head": (0, -2.4, 1.5), "neck": (0, -1.7, 1.75), "chest": (0, -0.8, 1.95),
    "belly": (0, 0.5, 1.85), "hips": (0, 1.6, 1.6), "tail": (0, 2.6, 1.2), "tailEnd": (0, 3.5, 0.7),
}
for side, sx in (("L", 1), ("R", -1)):
    JOINTS.update({
        f"shoulder{side}": (0.75 * sx, -0.9, 1.7), f"elbow{side}": (1.25 * sx, -1.3, 1.0),
        f"hand{side}": (1.35 * sx, -1.8, 0.22), f"claw{side}": (1.4 * sx, -2.5, 0.05),
        f"hip{side}": (0.65 * sx, 1.5, 1.4), f"knee{side}": (0.85 * sx, 1.0, 0.75),
        f"foot{side}": (0.85 * sx, 1.6, 0.1), f"toe{side}": (0.85 * sx, 1.15, 0.03),
    })

RADII = {
    "snout": (0.3, 0.26), "head": (0.55, 0.48), "neck": (0.62, 0.56), "chest": (0.92, 0.82),
    "belly": (1.0, 0.88), "hips": (0.8, 0.72), "tail": (0.3, 0.28), "tailEnd": (0.08, 0.08),
}
for side in "LR":
    RADII.update({
        f"shoulder{side}": (0.42, 0.42), f"elbow{side}": (0.3, 0.3), f"hand{side}": (0.36, 0.2),
        f"claw{side}": (0.06, 0.05), f"hip{side}": (0.36, 0.36), f"knee{side}": (0.26, 0.26),
        f"foot{side}": (0.18, 0.14), f"toe{side}": (0.05, 0.05),
    })

EDGES = [("tailEnd", "tail"), ("tail", "hips"), ("hips", "belly"), ("belly", "chest"), ("chest", "neck"),
         ("neck", "head"), ("head", "snout")]
BONES = [
    ("Hips", "hips", "belly", "Root"),
    ("Spine", "belly", "chest", "Hips"),
    ("Neck", "chest", "head", "Spine"),
    ("Head", "head", "snout", "Neck"),
    ("Tail", "hips", "tailEnd", "Hips"),
]
for side in "LR":
    EDGES += [("chest", f"shoulder{side}"), (f"shoulder{side}", f"elbow{side}"), (f"elbow{side}", f"hand{side}"),
              (f"hand{side}", f"claw{side}"), ("hips", f"hip{side}"), (f"hip{side}", f"knee{side}"),
              (f"knee{side}", f"foot{side}"), (f"foot{side}", f"toe{side}")]
    BONES += [
        (f"UpperArm{side}", f"shoulder{side}", f"elbow{side}", "Spine"),
        (f"ForeArm{side}", f"elbow{side}", f"hand{side}", f"UpperArm{side}"),
        (f"Claw{side}", f"hand{side}", f"claw{side}", f"ForeArm{side}"),
        (f"Thigh{side}", f"hip{side}", f"knee{side}", "Hips"),
        (f"Shin{side}", f"knee{side}", f"foot{side}", f"Thigh{side}"),
    ]


def materials():
    return {
        "skin": lib.skin_material("Skin", (0.42, 0.33, 0.31), (0.72, 0.64, 0.6), roughness=(0.35, 0.6), mottle=4, cells=18,
                                  bump=0.6),
        "claw": lib.flat_material("Claw", (0.1, 0.085, 0.07), 0.35),
        "tendril": lib.flat_material("Tendril", (0.62, 0.36, 0.36), 0.4),
    }


def details(body, mats):
    parts = []
    for side, sx in (("L", 1), ("R", -1)):
        hand, tip = Vector(JOINTS[f"hand{side}"]), Vector(JOINTS[f"claw{side}"])
        for k in (-1, 0, 1):
            a = hand + Vector((0.13 * k * sx, -0.15, -0.05))
            b = tip + Vector((0.28 * k * sx, -0.3, 0.0))
            parts.append(lib.segment(mats["claw"], f"Claw{side}", a, b, 0.1, vertices=6, tip=0.0))
    # Feeler ring around the blind snout.
    snout = Vector(JOINTS["snout"])
    for k in range(10):
        angle = k / 10 * math.tau
        offset = Vector((0.22 * math.cos(angle), -0.02, 0.2 * math.sin(angle)))
        a = snout + offset
        b = a + Vector((0.22 * math.cos(angle), -0.38, 0.22 * math.sin(angle)))
        parts.append(lib.segment(mats["tendril"], "Head", a, b, 0.045, vertices=5, tip=0.01))
    # Knobbly ridge down the back.
    for k, (bone, y) in enumerate((("Spine", -0.6), ("Spine", 0.0), ("Hips", 0.6), ("Hips", 1.2))):
        location, normal = lib.surface(body, (0, y, 4), (0, 0, -1))
        if location is not None:
            parts.append(lib.segment(mats["claw"], bone, location - normal * 0.05, location + normal * 0.28, 0.12,
                                     vertices=5, tip=0.02))
    return parts


def gait(phase, swing, lift):
    """Diagonal pairs: front left with hind right."""
    rot = {}
    for side, offset in (("L", 0.0), ("R", math.pi)):
        p = phase + offset
        rot[f"UpperArm{side}"] = (swing * math.sin(p), 0, 0)
        rot[f"ForeArm{side}"] = (-lift * max(0.0, math.cos(p)), 0, 0)
        q = p + math.pi
        rot[f"Thigh{side}"] = (swing * 0.8 * math.sin(q), 0, 0)
        rot[f"Shin{side}"] = (lift * 0.8 * max(0.0, math.cos(q)), 0, 0)
    return rot


def actions(rig):
    tau = math.tau
    w = lib.window

    def idle(t):
        b = math.sin(t * tau)
        sniff = math.sin(t * tau * 4)
        return {"Head": (6 * b + 3 * sniff, 10 * math.sin(t * tau * 2), 0), "Neck": (3 * b, 0, 0),
                "Tail": (0, 8 * b, 0), "Spine": (2 * b, 0, 0)}, (0, 0, 0.04 * b)

    def walk(t):
        p = t * tau
        return lib.merge(gait(p, 24, 35), {"Spine": (0, 4 * math.sin(p), 0), "Tail": (0, 10 * math.sin(p), 0),
                                           "Head": (-4, 0, 0)}), (0, 0, 0.05 * math.sin(2 * p))

    def run(t):
        p = t * tau
        bound = math.sin(p)
        return lib.merge(gait(p, 40, 50), {"Spine": (8 * bound, 0, 0), "Hips": (-6 * bound, 0, 0), "Head": (-10, 0, 0),
                                           "Tail": (-10 * bound, 0, 0)}), (0, 0, 0.18 * abs(bound))

    def swipe(t):
        rear, strike, back = w(t, 0, 0.35), w(t, 0.35, 0.55), w(t, 0.7, 1.0)
        up = rear * (1 - back)
        hit = strike * (1 - back)
        return {"Spine": (28 * up, 0, 0), "Hips": (-10 * up, 0, 0), "Head": (10 * up, 0, 0),
                "UpperArmR": (60 * up - 90 * hit, -25 * hit, 0), "ForeArmR": (-40 * up + 30 * hit, 0, 0),
                "UpperArmL": (35 * up, 0, 0)}, (0, -0.4 * hit, 0.5 * up)

    def lunge(t):
        coil, go, back = w(t, 0, 0.3), w(t, 0.3, 0.55), w(t, 0.7, 1.0)
        reach = go * (1 - back)
        crouch = coil * (1 - go)
        rot = {"Spine": (-10 * crouch + 12 * reach, 0, 0), "Head": (15 * reach, 0, 0),
               "UpperArmL": (-30 * crouch + 70 * reach, 0, 0), "UpperArmR": (-30 * crouch + 70 * reach, 0, 0),
               "ThighL": (-20 * reach, 0, 0), "ThighR": (-20 * reach, 0, 0)}
        return rot, (0, -1.8 * reach, -0.35 * crouch + 0.3 * reach)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return {"Spine": (15 * k, 6 * k, 0), "Head": (20 * k, 0, 0)}, (0, 0.3 * k, 0)

    def death_side(t):
        fall = w(t, 0.05, 0.55)
        rot = {"Hips": (0, 0, 85 * fall), "Head": (-20 * fall, 0, 0)}
        for side in "LR":
            rot[f"UpperArm{side}"] = (40 * fall, 0, 0)
            rot[f"Thigh{side}"] = (35 * fall, 0, 0)
        return rot, (0, 0, -0.7 * fall)

    def death_forward(t):
        drop = w(t, 0.0, 0.5)
        return {"Spine": (-25 * drop, 0, 0), "Head": (-30 * drop, 0, 0), "UpperArmL": (-50 * drop, 0, 0),
                "UpperArmR": (-50 * drop, 0, 0)}, (0, -0.3 * drop, -0.9 * drop)

    def burrow_in(t):
        dig = math.sin(t * tau * 5)
        sink = w(t, 0.15, 1.0)
        return {"Spine": (-30 * w(t, 0, 0.2), 0, 0), "Head": (-35 * w(t, 0, 0.2), 0, 0),
                "UpperArmL": (-40 + 50 * dig, 0, 0), "UpperArmR": (-40 - 50 * dig, 0, 0),
                "ForeArmL": (-30, 0, 0), "ForeArmR": (-30, 0, 0)}, (0, -0.6 * sink, -3.2 * sink)

    def burrow_out(t):
        rise = w(t, 0.0, 0.45)
        spread = w(t, 0.25, 0.55) * (1 - w(t, 0.7, 1.0))
        return {"Spine": (35 * spread, 0, 0), "Head": (25 * spread, 0, 0),
                "UpperArmL": (80 * spread, 0, 0), "UpperArmR": (80 * spread, 0, 0),
                "ForeArmL": (-30 * spread, 0, 0), "ForeArmR": (-30 * spread, 0, 0)}, (0, 0, -3.2 * (1 - rise) + 0.4 * spread)

    def leap(t):
        coil, air = w(t, 0, 0.25), w(t, 0.25, 0.75)
        arc = math.sin(air * math.pi)
        return {"UpperArmL": (70 * arc, 0, 0), "UpperArmR": (70 * arc, 0, 0), "ThighL": (-40 * arc, 0, 0),
                "ThighR": (-40 * arc, 0, 0), "Spine": (10 * arc, 0, 0)}, (0, -3.5 * air, -0.3 * coil * (1 - air) + 1.6 * arc)

    return [
        ("Idle", 60, idle), ("Walk", 28, walk), ("Run", 16, run), ("AttackSwipe", 24, swipe),
        ("AttackLunge", 26, lunge), ("HitReact", 12, hit), ("DeathSide", 36, death_side),
        ("DeathForward", 36, death_forward), ("BurrowIn", 32, burrow_in), ("BurrowOut", 26, burrow_out),
        ("Leap", 26, leap),
    ]


lib.build(lib.Spec(
    name=NAME, joints=JOINTS, radii=RADII, edges=EDGES, root_joint="chest", bones=BONES,
    materials=materials, details=details, actions=actions, budget=0.5, lumps=0.05,
    root_bone=((0, 0.6, 0), (0, -0.4, 0)),
    shots=[
        ("ThreeQuarter", (6.5, -7.5, 4.0), (0, -0.5, 1.2), "Idle", 0),
        ("Side", (9.0, 0.0, 2.0), (0, 0, 1.2), "Idle", 0),
        ("Head", (1.6, -4.6, 2.0), (0, -2.6, 1.4), "Idle", 0),
        ("Swipe", (6.5, -6.5, 3.5), (0, -1, 1.6), "AttackSwipe", 12),
        ("BurrowOut", (6.5, -6.5, 3.0), (0, -1, 0.6), "BurrowOut", 14),
    ],
))
