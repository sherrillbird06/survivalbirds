"""Builds the Shellback, the armored crustacean brute (brief section 5.3), with creature_lib.

    blender -b --factory-startup --python assets/blender/scripts/build_brute.py -- .

Low and wide (about 6 studs across the legs, 3.5 tall): a domed thorax under a thick
frontal carapace, two crusher claws, six jointed legs, eyestalks, and a soft, segmented
abdomen with glowing sacs on its back (the weak spot). Legs and claws point outward, so
they swing with yaw and lift with roll (left side negative roll lifts, right positive).
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import creature_lib as lib  # noqa: E402
from mathutils import Vector  # noqa: E402

NAME = "Creature_Brute"
LEGS = ("A", "B", "C")

JOINTS = {
    "thorax": (0, 0.0, 2.3),
    "front": (0, -1.4, 2.2),
    "head": (0, -2.2, 2.0),
    "abdomen": (0, 1.5, 2.1),
    "tailEnd": (0, 2.7, 1.7),
}
for side, sx in (("L", 1), ("R", -1)):
    for i, (leg, y) in enumerate(zip(LEGS, (-0.7, 0.1, 0.9))):
        JOINTS.update({
            f"base{leg}{side}": (1.3 * sx, y, 2.0),
            f"knee{leg}{side}": (2.5 * sx, y + (i - 1) * 0.4, 2.7),
            f"foot{leg}{side}": (3.1 * sx, y + (i - 1) * 0.8, 0.12),
        })
    JOINTS.update({
        f"shoulder{side}": (1.0 * sx, -1.5, 2.4),
        f"elbow{side}": (1.9 * sx, -2.5, 2.7),
        f"wrist{side}": (1.5 * sx, -3.5, 2.3),
        f"tip{side}": (1.25 * sx, -4.7, 2.1),
    })

RADII = {
    "thorax": (1.55, 1.05), "front": (1.3, 0.95), "head": (0.55, 0.42),
    "abdomen": (1.1, 0.8), "tailEnd": (0.5, 0.35),
}
for side in "LR":
    for leg in LEGS:
        RADII.update({f"base{leg}{side}": (0.28, 0.28), f"knee{leg}{side}": (0.2, 0.2), f"foot{leg}{side}": (0.07, 0.07)})
    RADII.update({
        f"shoulder{side}": (0.38, 0.38), f"elbow{side}": (0.4, 0.4), f"wrist{side}": (0.55, 0.45),
        f"tip{side}": (0.15, 0.12),
    })

EDGES = [("tailEnd", "abdomen"), ("abdomen", "thorax"), ("thorax", "front"), ("front", "head")]
BONES = [
    ("Body", "thorax", "front", "Root"),
    ("Head", "front", "head", "Body"),
    ("Abdomen", "thorax", "abdomen", "Body"),
    ("Tail", "abdomen", "tailEnd", "Abdomen"),
]
for side in "LR":
    for leg in LEGS:
        EDGES += [("thorax", f"base{leg}{side}"), (f"base{leg}{side}", f"knee{leg}{side}"),
                  (f"knee{leg}{side}", f"foot{leg}{side}")]
        BONES += [(f"Leg{leg}{side}", f"base{leg}{side}", f"knee{leg}{side}", "Body"),
                  (f"Foot{leg}{side}", f"knee{leg}{side}", f"foot{leg}{side}", f"Leg{leg}{side}")]
    EDGES += [("front", f"shoulder{side}"), (f"shoulder{side}", f"elbow{side}"), (f"elbow{side}", f"wrist{side}"),
              (f"wrist{side}", f"tip{side}")]
    BONES += [(f"ClawArm{side}", f"shoulder{side}", f"elbow{side}", "Body"),
              (f"ClawFore{side}", f"elbow{side}", f"wrist{side}", f"ClawArm{side}"),
              (f"Pincer{side}", f"wrist{side}", f"tip{side}", f"ClawFore{side}")]


def materials():
    return {
        "skin": lib.skin_material("Skin", (0.05, 0.06, 0.07), (0.3, 0.33, 0.35), roughness=(0.3, 0.55), mottle=4, cells=14),
        "chitin": lib.flat_material("Chitin", (0.11, 0.1, 0.09), 0.28),
        "sac": lib.flat_material("Sac", (0.55, 0.25, 0.06), 0.3, emission=(0.95, 0.45, 0.1), strength=2.5),
        "eye": lib.flat_material("Eye", (0.02, 0.02, 0.02), 0.1, emission=(0.6, 0.55, 0.2), strength=1.0),
    }


def details(body, mats):
    parts = []
    chitin = mats["chitin"]
    # The frontal carapace: a heavy shield over the front and a dome over the thorax.
    parts.append(lib.plate(chitin, "Body", (0, -1.95, 2.55), (2.9, 0.45, 1.3), rotation=(math.radians(-20), 0, 0), bevel=0.12))
    parts.append(lib.plate(chitin, "Body", (0, -0.6, 3.25), (3.0, 1.9, 0.38), rotation=(math.radians(8), 0, 0), bevel=0.12))
    for sx in (1, -1):
        parts.append(lib.plate(chitin, "Body", (1.35 * sx, -0.9, 2.75), (0.4, 1.8, 0.9),
                               rotation=(0, math.radians(25 * sx), 0), bevel=0.1))
    # Armour on the crusher claws.
    for side, sx in (("L", 1), ("R", -1)):
        wrist, tip = Vector(JOINTS[f"wrist{side}"]), Vector(JOINTS[f"tip{side}"])
        parts.append(lib.plate(chitin, f"Pincer{side}", wrist.lerp(tip, 0.35) + Vector((0, 0, 0.25)), (0.75, 1.0, 0.35),
                               bevel=0.08))
        # The moving finger of the pincer.
        parts.append(lib.segment(chitin, f"Pincer{side}", wrist + Vector((-0.15 * sx, -0.2, -0.35)),
                                 tip + Vector((-0.2 * sx, 0.1, -0.45)), 0.14, vertices=6, tip=0.03))
        # Eyestalks.
        base = Vector((0.28 * sx, -2.3, 2.3))
        top = Vector((0.4 * sx, -2.55, 2.95))
        parts.append(lib.segment(mats["chitin"], "Head", base, top, 0.06, vertices=6))
        eye = lib.add_part(bpy.ops.mesh.primitive_uv_sphere_add, mats["eye"], segments=10, ring_count=6, radius=0.12,
                           location=top)
        parts.append(lib.bind(eye, "Head"))
    # Weak spot: soft glowing sacs on the back of the abdomen.
    for location, radius in (((0.45, 1.75, 2.75), 0.32), ((-0.45, 1.75, 2.75), 0.32), ((0, 2.3, 2.4), 0.28)):
        sac = lib.add_part(bpy.ops.mesh.primitive_uv_sphere_add, mats["sac"], segments=12, ring_count=8,
                           radius=radius, location=location)
        parts.append(lib.bind(sac, "Abdomen" if location[1] < 2 else "Tail"))
    return parts


def gait(phase, swing, lift):
    """Tripod gait: A-L, B-R, C-L move together; the other three half a cycle later."""
    rot = {}
    for side, sign in (("L", -1), ("R", 1)):
        for i, leg in enumerate(LEGS):
            group = (i + (0 if side == "L" else 1)) % 2
            p = phase + group * math.pi
            s, c = math.sin(p), max(0.0, math.cos(p))
            rot[f"Leg{leg}{side}"] = (0, -sign * swing * s, sign * lift * c)
            rot[f"Foot{leg}{side}"] = (0, 0, -sign * lift * 0.6 * c)
    return rot


def claws(raise_deg, spread_deg=0, pinch=0):
    rot = {}
    for side, sign in (("L", 1), ("R", -1)):
        rot[f"ClawArm{side}"] = (raise_deg, sign * spread_deg, 0)
        rot[f"ClawFore{side}"] = (raise_deg * 0.4, 0, 0)
        rot[f"Pincer{side}"] = (pinch, 0, 0)
    return rot


def actions(rig):
    tau = math.tau
    w = lib.window

    def idle(t):
        b = math.sin(t * tau)
        rot = lib.merge(claws(4 * b, 3 * math.sin(t * tau * 2)), {"Head": (3 * b, 4 * math.sin(t * tau * 1.5), 0),
                        "Abdomen": (2 * b, 0, 0), "Tail": (4 * b, 0, 0)})
        return rot, (0, 0, 0.05 * b)

    def walk(t):
        p = t * tau
        rot = lib.merge(gait(p, 16, 22), claws(6, 0, 0), {"Body": (0, 0, 3 * math.sin(p)), "Tail": (0, 5 * math.sin(p), 0)})
        return rot, (0, 0, 0.06 * math.sin(2 * p))

    def run(t):
        p = t * tau
        rot = lib.merge(gait(p, 28, 34), claws(-10, -12, 0), {"Body": (-6, 0, 4 * math.sin(p)), "Head": (-6, 0, 0)})
        return rot, (0, 0, -0.2 + 0.12 * abs(math.sin(p)))

    def slam(t):
        lift, smash, back = w(t, 0, 0.4), w(t, 0.4, 0.55), w(t, 0.7, 1.0)
        up = lift * (1 - smash)
        down = smash * (1 - back)
        rot = lib.merge(claws(70 * up - 35 * down, 10 * up, 0),
                        {"Body": (12 * up - 10 * down, 0, 0), "Head": (-8 * up, 0, 0)})
        return rot, (0, -0.4 * down, 0.4 * up - 0.3 * down)

    def swipe(t):
        wind, sweep, back = w(t, 0, 0.35), w(t, 0.35, 0.6), w(t, 0.7, 1.0)
        arc = (40 * wind - 110 * sweep) * (1 - back)
        return {"ClawArmL": (15 * wind * (1 - back), arc, 0), "ClawForeL": (10, 0, 0),
                "Body": (0, -12 * sweep * (1 - back) + 8 * wind * (1 - sweep), 0)}, (0, 0, 0)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return lib.merge(claws(-12 * k, 15 * k), {"Body": (8 * k, 0, 5 * k), "Head": (10 * k, 0, 0)}), (0, 0.25 * k, 0)

    def stagger(t):
        sway = math.sin(t * tau * 1.5) * (1 - t)
        return lib.merge(gait(t * tau, 10 * (1 - t), 14 * (1 - t)), {"Body": (0, 0, 12 * sway)}), (0.3 * sway, 0.3 * t, 0)

    def death_side(t):
        roll, limp = w(t, 0.1, 0.6), w(t, 0.5, 1.0)
        rot = lib.merge(claws(-30 * limp, 30 * limp), {"Body": (0, 0, 150 * roll)})
        for side in "LR":
            for leg in LEGS:
                rot[f"Foot{leg}{side}"] = (0, 0, (40 if side == "L" else -40) * limp)
        return rot, (0.8 * roll, 0, 0.6 * math.sin(roll * math.pi) - 0.4 * roll)

    def death_forward(t):
        splay = w(t, 0, 0.5)
        rot = lib.merge(claws(-25 * splay, 35 * splay), {"Head": (-15 * splay, 0, 0), "Tail": (-20 * splay, 0, 0)})
        for side, sign in (("L", -1), ("R", 1)):
            for leg in LEGS:
                rot[f"Leg{leg}{side}"] = (0, 0, -sign * 25 * splay)
        return rot, (0, 0, -1.4 * splay)

    def rear(t):
        up = w(t, 0, 0.3) * (1 - w(t, 0.75, 1.0))
        rot = lib.merge(claws(60 * up, 35 * up, -20 * up), {"Body": (25 * up, 0, 0), "Head": (10 * up, 0, 0)})
        return rot, (0, 0.4 * up, 0.5 * up)

    def dazed(t):
        """Looped while it reels after charging into a wall (3 s): the body sways and turns, the
        head lolls, the claws hang open and low, the legs stumble, and the abdomen lifts so the
        glowing sacs on its back face whoever is behind it."""
        p = t * tau
        sway, turn = math.sin(p), math.sin(p + 0.9)
        rot = lib.merge(
            gait(p, 7, 9),
            claws(-22 + 6 * math.sin(p * 2), 28 + 8 * sway, 22),
            {
                "Body": (-6, 14 * turn, 11 * sway),
                "Head": (14 + 6 * math.sin(p * 2), 16 * math.sin(p + 1.7), 12 * sway),
                "Abdomen": (-14 + 4 * math.sin(p * 2), -8 * turn, 0),
                "Tail": (-18, -10 * turn, 0),
            },
        )
        return rot, (0.22 * sway, 0, -0.16 + 0.05 * math.sin(p * 2))

    return [
        ("Idle", 60, idle), ("Walk", 32, walk), ("Run", 20, run), ("AttackSlam", 30, slam),
        ("AttackSwipe", 26, swipe), ("HitReact", 12, hit), ("Stagger", 30, stagger),
        ("DeathSide", 40, death_side), ("DeathForward", 40, death_forward), ("Rear", 40, rear),
        ("Dazed", 48, dazed),
    ]


SPEC = dict(
    name=NAME, joints=JOINTS, radii=RADII, edges=EDGES, root_joint="thorax", bones=BONES,
    materials=materials, details=details, actions=actions, budget=0.6, lumps=0.07,
    shots=[
        ("ThreeQuarter", (9.0, -10.0, 6.5), (0, -0.8, 2.0), "Idle", 0),
        ("Side", (13.0, 0.0, 3.5), (0, -0.5, 2.0), "Idle", 0),
        ("Back", (-6.0, 10.0, 7.0), (0, 1.0, 2.2), "Idle", 0),
        ("Slam", (10.0, -9.0, 5.0), (0, -1.5, 2.5), "AttackSlam", 14),
        ("Rear", (9.0, -9.0, 4.5), (0, -1.0, 2.8), "Rear", 20),
        ("DeathSide", (9.0, -8.0, 6.0), (0, 0, 1.0), "DeathSide", 40),
        ("Dazed", (-7.0, 9.0, 6.0), (0, 0.6, 2.0), "Dazed", 12),
    ],
)

if __name__ == "__main__":  # importing it (add_creature_clips.py) only borrows the actions
    lib.build(lib.Spec(**SPEC))
