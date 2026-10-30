"""Builds the Gloamcrawler, the light-shy spider-like crawler (brief section 5.3), with creature_lib.

    blender -b --factory-startup --python assets/blender/scripts/build_crawler.py -- .

Dog-sized (about 4 studs across the legs): an armoured front body with a cluster of pale,
light-starved eyes and hooked mandibles, a swollen ridged abdomen, and eight high-kneed legs.
Legs point outward, so they swing with yaw and lift with roll (left negative, right positive).
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import creature_lib as lib  # noqa: E402
from mathutils import Vector  # noqa: E402

NAME = "Creature_Crawler"
LEG_Y = (-0.65, -0.4, -0.15, 0.1)

JOINTS = {
    "ceph": (0, -0.3, 1.5),
    "head": (0, -0.9, 1.45),
    "waist": (0, 0.25, 1.55),
    "abdomen": (0, 1.1, 1.75),
    "abdTip": (0, 1.9, 1.5),
}
for side, sx in (("L", 1), ("R", -1)):
    JOINTS.update({f"mandBase{side}": (0.15 * sx, -1.05, 1.35), f"mandTip{side}": (0.06 * sx, -1.5, 1.12)})
    for i, y in enumerate(LEG_Y):
        JOINTS.update({
            f"legBase{i}{side}": (0.42 * sx, y, 1.45),
            f"knee{i}{side}": (1.3 * sx, y * 1.6, 2.3),
            f"foot{i}{side}": (2.0 * sx, y * 2.4 + (i - 1.5) * 0.25, 0.05),
        })

RADII = {
    "ceph": (0.6, 0.42), "head": (0.36, 0.28), "waist": (0.25, 0.22), "abdomen": (0.85, 0.75), "abdTip": (0.35, 0.3),
}
for side in "LR":
    RADII.update({f"mandBase{side}": (0.07, 0.07), f"mandTip{side}": (0.03, 0.03)})
    for i in range(len(LEG_Y)):
        RADII.update({f"legBase{i}{side}": (0.12, 0.12), f"knee{i}{side}": (0.08, 0.08), f"foot{i}{side}": (0.03, 0.03)})

EDGES = [("abdTip", "abdomen"), ("abdomen", "waist"), ("waist", "ceph"), ("ceph", "head")]
BONES = [
    ("Body", "ceph", "head", "Root"),
    ("Abdomen", "waist", "abdTip", "Body"),
]
for side in "LR":
    EDGES += [("head", f"mandBase{side}"), (f"mandBase{side}", f"mandTip{side}")]
    BONES += [(f"Mandible{side}", f"mandBase{side}", f"mandTip{side}", "Body")]
    for i in range(len(LEG_Y)):
        EDGES += [("ceph", f"legBase{i}{side}"), (f"legBase{i}{side}", f"knee{i}{side}"),
                  (f"knee{i}{side}", f"foot{i}{side}")]
        BONES += [(f"Leg{i}{side}", f"legBase{i}{side}", f"knee{i}{side}", "Body"),
                  (f"Shin{i}{side}", f"knee{i}{side}", f"foot{i}{side}", f"Leg{i}{side}")]


def materials():
    return {
        "skin": lib.skin_material("Skin", (0.04, 0.03, 0.04), (0.22, 0.17, 0.2), roughness=(0.3, 0.5), mottle=6, cells=30),
        "chitin": lib.flat_material("Chitin", (0.07, 0.06, 0.07), 0.25),
        "eye": lib.flat_material("Eye", (0.85, 0.85, 0.75), 0.1, emission=(0.65, 0.65, 0.5), strength=1.2),
    }


def details(body, mats):
    parts = []
    chitin = mats["chitin"]
    parts.append(lib.plate(chitin, "Body", (0, -0.35, 1.88), (1.0, 1.0, 0.18), bevel=0.06))
    for k, y in enumerate((0.75, 1.1, 1.45)):
        parts.append(lib.plate(chitin, "Abdomen", (0, y, 2.28 - 0.14 * k), (1.1 - 0.15 * k, 0.28, 0.16), bevel=0.05))
    # Eye cluster: six pale eyes on the front of the head.
    for k, (x, z) in enumerate(((-0.14, 1.66), (0.14, 1.66), (-0.24, 1.56), (0.24, 1.56), (-0.07, 1.74), (0.07, 1.74))):
        location, normal = lib.surface(body, (x, -3, z), (0, 1, 0))
        if location is not None:
            eye = lib.add_part(bpy.ops.mesh.primitive_uv_sphere_add, mats["eye"], segments=8, ring_count=5,
                               radius=0.07 if k < 2 else 0.05, location=location + normal * 0.01)
            parts.append(lib.bind(eye, "Body"))
    # Spurs on every knee.
    for side in "LR":
        for i in range(len(LEG_Y)):
            knee = Vector(JOINTS[f"knee{i}{side}"])
            parts.append(lib.segment(chitin, f"Leg{i}{side}", knee, knee + Vector((0, 0.1, 0.35)), 0.05, vertices=5, tip=0.0))
    return parts


def gait(phase, swing, lift):
    """Alternating tetrapod: legs 0 and 2 on the left move with 1 and 3 on the right."""
    rot = {}
    for side, sign in (("L", -1), ("R", 1)):
        for i in range(len(LEG_Y)):
            group = (i + (0 if side == "L" else 1)) % 2
            p = phase + group * math.pi
            s, c = math.sin(p), max(0.0, math.cos(p))
            rot[f"Leg{i}{side}"] = (0, -sign * swing * s, sign * lift * c)
            rot[f"Shin{i}{side}"] = (0, 0, -sign * lift * 0.5 * c)
    return rot


def mandibles(open_deg):
    return {"MandibleL": (0, -open_deg, 0), "MandibleR": (0, open_deg, 0)}


def actions(rig):
    tau = math.tau
    w = lib.window

    def idle(t):
        b = math.sin(t * tau)
        rot = lib.merge(gait(0, 0, 0), mandibles(8 + 6 * math.sin(t * tau * 3)), {"Abdomen": (3 * b, 2 * b, 0),
                        "Body": (2 * b, 0, 0)})
        return rot, (0, 0, 0.04 * b)

    def walk(t):
        p = t * tau
        return lib.merge(gait(p, 18, 24), {"Abdomen": (0, 4 * math.sin(p), 0)}), (0, 0, 0.04 * math.sin(2 * p))

    def run(t):
        p = t * tau
        return lib.merge(gait(p, 30, 32), mandibles(15), {"Body": (-5, 0, 0)}), (0, 0, -0.12 + 0.08 * abs(math.sin(p)))

    def bite(t):
        rear, strike, back = w(t, 0, 0.35), w(t, 0.35, 0.55), w(t, 0.65, 1.0)
        up = rear * (1 - strike)
        lunge = strike * (1 - back)
        rot = lib.merge(mandibles(35 * up - 20 * lunge), {"Body": (25 * up - 10 * lunge, 0, 0),
                        "Leg0L": (0, 0, 40 * up), "Leg0R": (0, 0, -40 * up)})
        return rot, (0, -1.2 * lunge, 0.35 * up)

    def recoil(t):
        flinch = w(t, 0, 0.2) * (1 - w(t, 0.7, 1.0))
        shiver = math.sin(t * tau * 6) * flinch
        rot = lib.merge(mandibles(25 * flinch), {"Body": (30 * flinch, 4 * shiver, 0), "Abdomen": (-15 * flinch, 0, 0),
                        "Leg0L": (0, -20 * flinch, 50 * flinch), "Leg0R": (0, 20 * flinch, -50 * flinch),
                        "Leg1L": (0, 0, 30 * flinch), "Leg1R": (0, 0, -30 * flinch)})
        return rot, (0, 0.8 * flinch, 0.25 * flinch)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return lib.merge(mandibles(20 * k), {"Body": (12 * k, 6 * k, 0)}), (0, 0.2 * k, 0)

    def death_side(t):
        curl = w(t, 0.0, 0.6)
        rot = {"Body": (0, 0, 160 * w(t, 0.1, 0.5))}
        for side, sign in (("L", -1), ("R", 1)):
            for i in range(len(LEG_Y)):
                rot[f"Leg{i}{side}"] = (0, 0, sign * 55 * curl)
                rot[f"Shin{i}{side}"] = (0, 0, sign * 60 * curl)
        return rot, (0, 0, 0.4 * math.sin(curl * math.pi) - 0.6 * curl)

    def leap(t):
        coil, air, land = w(t, 0, 0.25), w(t, 0.25, 0.75), w(t, 0.75, 1.0)
        arc = math.sin(air * math.pi)
        rot = lib.merge(mandibles(30 * arc * (1 - land)), {"Leg0L": (0, -30 * arc, 30 * arc), "Leg0R": (0, 30 * arc, -30 * arc)})
        return rot, (0, -4.0 * air, -0.3 * coil * (1 - air) + 1.8 * arc)

    return [
        ("Idle", 60, idle), ("Walk", 24, walk), ("Run", 14, run), ("AttackBite", 22, bite),
        ("Recoil", 30, recoil), ("HitReact", 12, hit), ("DeathSide", 36, death_side), ("Leap", 26, leap),
    ]


lib.build(lib.Spec(
    name=NAME, joints=JOINTS, radii=RADII, edges=EDGES, root_joint="ceph", bones=BONES,
    materials=materials, details=details, actions=actions, budget=0.32, lumps=0.03,
    root_bone=((0, 0.4, 0), (0, -0.6, 0)),
    shots=[
        ("ThreeQuarter", (5.5, -6.5, 4.0), (0, -0.3, 1.3), "Idle", 0),
        ("Side", (8.0, 0.0, 2.2), (0, 0.2, 1.2), "Idle", 0),
        ("Head", (1.5, -3.6, 2.0), (0, -1.0, 1.5), "Idle", 0),
        ("Bite", (6.0, -6.0, 3.0), (0, -1.0, 1.6), "AttackBite", 10),
        ("Recoil", (6.0, -6.0, 3.0), (0, 0, 1.6), "Recoil", 12),
        ("DeathSide", (6.0, -5.0, 3.5), (0, 0, 0.6), "DeathSide", 36),
    ],
))
