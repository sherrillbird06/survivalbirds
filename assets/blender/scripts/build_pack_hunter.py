"""Builds the Ashjaw pack hunter (brief section 5.3) with creature_lib (v2, 2026-11-25).

A hairless, starved hound: deep chest over a wasted waist, ribs and shoulder blades pressing
through the skin, muscled haunches, a long tapered muzzle with ragged teeth top and bottom, bony
spines along the back, torn ear stubs, claws, a whip tail. The skin is mottled grey-brown, dark in
the creases; fine wrinkles are baked from a dense copy into the game mesh's maps.

    blender -b --factory-startup --python assets/blender/scripts/build_pack_hunter.py -- .

Units are studs; -Y is forward, +Z is up. Bone names, joints and clips are unchanged from v1, so
Config/Creatures and the client animator need nothing new; re-export the clips with
export_creature_animations.py (Creature_PackHunter PackHunter).
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import creature_lib as lib  # noqa: E402
from mathutils import Vector  # noqa: E402

NAME = "Creature_PackHunter"

JOINTS = {
    "pelvis": (0, 1.4, 2.7),
    "mid": (0, 0.0, 2.8),
    "chest": (0, -1.4, 3.05),
    "neckBase": (0, -2.1, 3.35),
    "head": (0, -2.85, 3.55),
    "snoutMid": (0, -3.45, 3.38),
    "snout": (0, -4.05, 3.2),
    "jawMid": (0, -3.4, 3.0),
    "jawTip": (0, -3.85, 2.85),
    "tail1": (0, 2.0, 2.75),
    "tail2": (0, 2.9, 2.45),
    "tail3": (0, 3.7, 1.95),
}
for side, sx in (("L", 1), ("R", -1)):
    JOINTS.update({
        f"hip{side}": (0.55 * sx, 1.45, 2.45),
        f"knee{side}": (0.62 * sx, 0.95, 1.5),
        f"hock{side}": (0.62 * sx, 1.85, 0.95),
        f"hpaw{side}": (0.62 * sx, 1.55, 0.18),
        f"htoe{side}": (0.62 * sx, 1.15, 0.08),
        f"shoulder{side}": (0.62 * sx, -1.45, 2.6),
        f"elbow{side}": (0.68 * sx, -1.15, 1.45),
        f"wrist{side}": (0.68 * sx, -1.5, 0.42),
        f"fpaw{side}": (0.68 * sx, -1.85, 0.1),
    })

# Skin radii (x, y) per joint: deep chest, wasted waist, thin long limbs.
RADII = {
    "pelvis": (0.5, 0.48), "mid": (0.33, 0.42), "chest": (0.6, 0.76), "neckBase": (0.34, 0.42),
    "head": (0.34, 0.4), "snoutMid": (0.24, 0.27), "snout": (0.14, 0.16),
    "jawMid": (0.17, 0.12), "jawTip": (0.1, 0.06),
    "tail1": (0.13, 0.15), "tail2": (0.08, 0.09), "tail3": (0.025, 0.025),
}
for side in "LR":
    RADII.update({
        f"hip{side}": (0.34, 0.36), f"knee{side}": (0.17, 0.19), f"hock{side}": (0.11, 0.11),
        f"hpaw{side}": (0.11, 0.09), f"htoe{side}": (0.1, 0.05),
        f"shoulder{side}": (0.29, 0.31), f"elbow{side}": (0.15, 0.15), f"wrist{side}": (0.1, 0.1),
        f"fpaw{side}": (0.12, 0.06),
    })

EDGES = [
    ("pelvis", "mid"), ("mid", "chest"), ("chest", "neckBase"), ("neckBase", "head"),
    ("head", "snoutMid"), ("snoutMid", "snout"), ("head", "jawMid"), ("jawMid", "jawTip"),
    ("pelvis", "tail1"), ("tail1", "tail2"), ("tail2", "tail3"),
]
for side in "LR":
    EDGES += [
        ("pelvis", f"hip{side}"), (f"hip{side}", f"knee{side}"), (f"knee{side}", f"hock{side}"),
        (f"hock{side}", f"hpaw{side}"), (f"hpaw{side}", f"htoe{side}"),
        ("chest", f"shoulder{side}"), (f"shoulder{side}", f"elbow{side}"),
        (f"elbow{side}", f"wrist{side}"), (f"wrist{side}", f"fpaw{side}"),
    ]

BONES = [
    ("Hips", "pelvis", "mid", "Root"),
    ("Spine", "mid", "chest", "Hips"),
    ("Chest", "chest", "neckBase", "Spine"),
    ("Neck", "neckBase", "head", "Chest"),
    ("Head", "head", "snout", "Neck"),
    ("Jaw", "head", "jawTip", "Head"),
    ("Tail1", "tail1", "tail2", "Hips"),
    ("Tail2", "tail2", "tail3", "Tail1"),
]
for side in "LR":
    BONES += [
        (f"Thigh{side}", f"hip{side}", f"knee{side}", "Hips"),
        (f"Shin{side}", f"knee{side}", f"hock{side}", f"Thigh{side}"),
        (f"Meta{side}", f"hock{side}", f"hpaw{side}", f"Shin{side}"),
        (f"HindPaw{side}", f"hpaw{side}", f"htoe{side}", f"Meta{side}"),
        (f"UpperArm{side}", f"shoulder{side}", f"elbow{side}", "Chest"),
        (f"ForeArm{side}", f"elbow{side}", f"wrist{side}", f"UpperArm{side}"),
        (f"FrontPaw{side}", f"wrist{side}", f"fpaw{side}", f"ForeArm{side}"),
    ]

# Anatomy pushed into the skin: (centre, radii, height). Negative height sinks it.
MASSES = []
for sx in (1, -1):
    # ribs down each flank of the deep chest, the last ones shorter
    for k in range(6):
        y = -1.95 + k * 0.26
        MASSES.append(((0.64 * sx, y, 2.8 - k * 0.03), (0.11, 0.08, 0.48 - k * 0.05), 0.085))
    MASSES += [
        ((0.3 * sx, -1.5, 3.42), (0.22, 0.4, 0.16), 0.12),  # shoulder blades
        ((0.42 * sx, 1.32, 2.95), (0.17, 0.22, 0.15), 0.1),  # hip points
        ((0.6 * sx, 1.3, 2.05), (0.28, 0.42, 0.55), 0.16),  # haunches
        ((0.66 * sx, -1.32, 2.15), (0.22, 0.32, 0.48), 0.1),  # forearm muscle
        ((0.2 * sx, -2.95, 3.78), (0.12, 0.1, 0.08), 0.05),  # brow ridges
        ((0.3 * sx, -2.95, 3.42), (0.12, 0.2, 0.1), 0.05),  # cheekbones
    ]
MASSES += [
    ((0, -2.1, 3.3), (0.38, 0.32, 0.32), 0.05),  # neck
    ((0, 0.1, 2.4), (0.42, 0.6, 0.28), -0.12),  # the belly drawn in under the waist
    ((0, -1.55, 2.5), (0.45, 0.7, 0.45), 0.2),  # the deep brisket under the chest
    ((0, -2.7, 3.78), (0.3, 0.3, 0.25), 0.08),  # the back of the skull
    ((0, -0.3, 3.15), (0.12, 1.5, 0.1), 0.04),  # the spine along the back
]


def materials():
    return {
        # dark, blotched, hairless hide (linear values: these bake far lighter than they read here)
        "skin": lib.skin_material("Skin", (0.018, 0.015, 0.014), (0.11, 0.08, 0.072), roughness=(0.35, 0.68), mottle=2.4,
                                  cells=7, bump=0.35, cavity=0.4),
        "bone": lib.chitin_material("Bone", (0.32, 0.28, 0.22), (0.78, 0.72, 0.6), roughness=(0.35, 0.6), wear=0.6),
        "claw": lib.chitin_material("Claw", (0.05, 0.045, 0.04), (0.3, 0.27, 0.22), roughness=(0.2, 0.45), wear=0.5),
        "eye": lib.flat_material("Eye", (0.55, 0.58, 0.55), 0.15, emission=(0.4, 0.45, 0.42), strength=0.6),
    }


def lerp(a, b, t):
    return a + (b - a) * t


def details(body, mats):
    parts = []
    bone, claw = mats["bone"], mats["claw"]
    # Bony spines along the back, raked backward, tallest over the shoulders, with knobs between.
    for i, y in enumerate((1.25, 0.85, 0.45, 0.05, -0.35, -0.75, -1.15, -1.55, -1.9)):
        location, _ = lib.surface(body, (0, y, 6), (0, 0, -1))
        if location is None:
            continue
        height = 0.2 + 0.16 * math.sin(min(1.0, (i + 1) / 8) * math.pi)
        spine = lib.segment(bone, "Hips" if y > 0.7 else ("Spine" if y > -0.7 else "Chest"),
                            (0, y + 0.06, location.z - 0.05), (0, y + height * 0.45, location.z + height), 0.07,
                            vertices=6, tip=0.0)
        parts.append(spine)
    # Ragged teeth along the muzzle and up from the jaw, uneven lengths, a pair of long fangs.
    snout_mid, snout = Vector(JOINTS["snoutMid"]), Vector(JOINTS["snout"])
    jaw_mid, jaw_tip = Vector(JOINTS["jawMid"]), Vector(JOINTS["jawTip"])
    for side in (-1, 1):
        for i in range(7):
            t = 0.08 + 0.84 * i / 6
            centre = snout_mid.lerp(snout, t)
            half_width = lerp(RADII["snoutMid"][0], RADII["snout"][0], t) * 0.72
            underside = centre.z - lerp(RADII["snoutMid"][1], RADII["snout"][1], t) * 0.85
            depth = 0.12 + 0.07 * ((i * 7 + (side > 0) * 3) % 3) / 2 + (0.12 if i == 5 else 0)
            top = Vector((half_width * side, centre.y, underside + 0.04))
            parts.append(lib.segment(bone, "Head", top, top - Vector((0, 0.02, depth)), 0.038, vertices=6, tip=0.0))
            jaw = jaw_mid.lerp(jaw_tip, t)
            jaw_top = jaw.z + lerp(RADII["jawMid"][1], RADII["jawTip"][1], t) * 0.85
            low_depth = 0.1 + 0.05 * (i % 2) + (0.1 if i == 4 else 0)
            base = Vector((lerp(RADII["jawMid"][0], RADII["jawTip"][0], t) * 0.72 * side, jaw.y, jaw_top - 0.03))
            parts.append(lib.segment(bone, "Jaw", base, base + Vector((0, -0.02, low_depth)), 0.034, vertices=6, tip=0.0))
        # Small, sunken, milky eyes set into the skull surface.
        location, normal = lib.surface(body, (1.5 * side, -3.0, 3.8), (-side, 0, -0.12))
        if location is not None:
            eye = lib.add_part(bpy.ops.mesh.primitive_uv_sphere_add, mats["eye"], segments=12, ring_count=8, radius=0.065,
                               location=location - normal * 0.03)
            parts.append(lib.bind(eye, "Head"))
        # Torn ear stubs, laid back, seated on the skull.
        location, normal = lib.surface(body, (0.22 * side, -2.6, 6), (0, 0, -1))
        if location is not None:
            parts.append(lib.shell(mats["skin"], "Head", location + normal * 0.02 + Vector((0, 0.04, 0)), (0.16, 0.32, 0.12),
                                   rotation=(math.radians(-30), math.radians(28 * side), 0), dome=0.5, rim=0.25,
                                   seed=70 + side))
        # Claws: three on each forepaw, two on each hind paw.
        s = "L" if side > 0 else "R"
        fpaw, htoe = Vector(JOINTS[f"fpaw{s}"]), Vector(JOINTS[f"htoe{s}"])
        for k, dx in enumerate((-0.07, 0.0, 0.07)):
            base = fpaw + Vector((dx, -0.02, 0.06))
            parts.append(lib.segment(claw, f"FrontPaw{s}", base, base + Vector((dx * 0.3, -0.16, -0.08)), 0.03,
                                     vertices=6, tip=0.0))
        for dx in (-0.05, 0.05):
            base = htoe + Vector((dx, -0.02, 0.05))
            parts.append(lib.segment(claw, f"HindPaw{s}", base, base + Vector((0, -0.14, -0.06)), 0.028, vertices=6, tip=0.0))
    return parts


def legs(phase_fl, phase_fr, phase_hl, phase_hr, swing, lift):
    """Leg rotations for a gait. Phases in radians; swing/lift in degrees."""
    rot = {}
    for side, phase in (("L", phase_hl), ("R", phase_hr)):
        s, c = math.sin(phase), max(0.0, math.cos(phase))
        rot[f"Thigh{side}"] = (swing * s, 0, 0)
        rot[f"Shin{side}"] = (-lift * c, 0, 0)
        rot[f"Meta{side}"] = (lift * 0.8 * c, 0, 0)
    for side, phase in (("L", phase_fl), ("R", phase_fr)):
        s, c = math.sin(phase), max(0.0, math.cos(phase))
        rot[f"UpperArm{side}"] = (swing * 0.8 * s, 0, 0)
        rot[f"ForeArm{side}"] = (lift * c, 0, 0)
        rot[f"FrontPaw{side}"] = (-lift * 0.5 * c, 0, 0)
    return rot


def actions(rig):
    tau = math.tau
    window, merge = lib.window, lib.merge

    def idle(t):
        b = math.sin(t * tau)
        return {
            "Spine": (1.5 * b, 0, 0), "Chest": (1.0 * b, 0, 0), "Neck": (-4, 6 * math.sin(t * tau + 1), 0),
            "Head": (-3 + 2 * b, 0, 0), "Jaw": (4 + 2 * b, 0, 0), "Tail1": (0, 10 * math.sin(t * tau), 0),
            "Tail2": (0, 14 * math.sin(t * tau - 0.8), 0),
        }, (0, 0, 0.03 * b)

    def walk(t):
        p = t * tau
        rot = legs(p, p + math.pi, p + math.pi, p, 22, 35)
        rot.update({"Spine": (0, 3 * math.sin(p), 0), "Neck": (-6, 0, 0), "Head": (2 * math.sin(2 * p), 0, 0),
                    "Tail1": (-5, 8 * math.sin(p), 0)})
        return rot, (0, 0, 0.06 * math.sin(2 * p))

    def run(t):
        p = t * tau
        rot = legs(p, p + 0.4, p + math.pi, p + math.pi + 0.4, 42, 55)
        flex = math.sin(p)
        rot.update({"Hips": (6 * flex, 0, 0), "Spine": (-8 * flex, 0, 0), "Chest": (-5 * flex, 0, 0),
                    "Neck": (-14 + 6 * flex, 0, 0), "Jaw": (12, 0, 0), "Tail1": (-15 + 10 * flex, 0, 0)})
        return rot, (0, 0, 0.22 * abs(math.sin(p)))

    def bite(t):
        coil, spring, settle = window(t, 0, 0.3), window(t, 0.3, 0.55), window(t, 0.7, 1.0)
        crouch = coil * (1 - settle)
        jaw = 40 * window(t, 0.3, 0.45) * (1 - window(t, 0.55, 0.62))
        rot = {"ThighL": (-25 * crouch, 0, 0), "ThighR": (-25 * crouch, 0, 0),
               "ShinL": (-30 * crouch, 0, 0), "ShinR": (-30 * crouch, 0, 0),
               "UpperArmL": (35 * spring * (1 - settle), 0, 0), "UpperArmR": (35 * spring * (1 - settle), 0, 0),
               "Neck": (10 * spring * (1 - settle) - 8 * crouch, 0, 0), "Head": (-6 * spring, 0, 0), "Jaw": (jaw, 0, 0)}
        forward = -1.6 * spring * (1 - settle)
        return rot, (0, forward, -0.35 * crouch + 0.5 * spring * (1 - window(t, 0.45, 0.7)))

    def swipe(t):
        rear, strike, back = window(t, 0, 0.35), window(t, 0.35, 0.55), window(t, 0.6, 1.0)
        up = rear * (1 - back)
        rot = {"Hips": (-10 * up, 0, 0), "Spine": (12 * up, 0, 0), "Chest": (8 * up, 0, 0),
               "UpperArmL": (80 * up - 70 * strike * (1 - back), -25 * strike * (1 - back), 0),
               "ForeArmL": (40 * up, 0, 0), "Jaw": (25 * up, 0, 0), "Neck": (-10 * up, 0, 0)}
        return rot, (0, 0, 0.35 * up)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return {"Chest": (-8 * k, 4 * k, 0), "Neck": (-14 * k, 0, 0), "Head": (-10 * k, 0, 6 * k),
                "Jaw": (18 * k, 0, 0)}, (0, 0.2 * k, 0)

    def stagger(t):
        sway = math.sin(t * tau * 1.5) * (1 - t)
        return merge(legs(t * tau, t * tau + 1, t * tau + 2, t * tau + 3, 10 * (1 - t), 15 * (1 - t)),
                     {"Hips": (0, 0, 10 * sway), "Chest": (0, 0, -8 * sway), "Neck": (-10 * (1 - t), 0, 0),
                      "Head": (0, 0, 14 * sway)}), (0.25 * sway, 0.3 * t, -0.15 * math.sin(t * math.pi))

    def death_side(t):
        fall = window(t, 0.1, 0.6)
        limp = window(t, 0.5, 1.0)
        rot = {"Hips": (0, 0, 85 * fall), "Neck": (-20 * fall, 0, 25 * limp), "Head": (-15 * limp, 0, 0),
               "Jaw": (22 * limp, 0, 0), "ThighL": (20 * limp, 0, 0), "UpperArmL": (25 * limp, 0, 0),
               "ShinL": (-30 * limp, 0, 0), "ForeArmL": (30 * limp, 0, 0), "Tail1": (20 * limp, 0, 0)}
        return rot, (0, 0, -1.9 * fall)

    def death_forward(t):
        fold, drop = window(t, 0.0, 0.45), window(t, 0.35, 0.8)
        rot = {"UpperArmL": (-60 * fold, 0, 0), "UpperArmR": (-55 * fold, 0, 0),
               "ForeArmL": (100 * fold, 0, 0), "ForeArmR": (95 * fold, 0, 0),
               "Spine": (-10 * drop, 0, 0), "Neck": (-35 * drop, 0, 0), "Head": (-20 * drop, 0, 0),
               "Jaw": (18 * drop, 0, 0), "ThighL": (-35 * drop, 0, 0), "ThighR": (-30 * drop, 0, 0),
               "ShinL": (-60 * drop, 0, 0), "ShinR": (-55 * drop, 0, 0)}
        return rot, (0, 0, -1.2 * fold - 0.9 * drop)

    def howl(t):
        sit, lift = window(t, 0, 0.25) * (1 - window(t, 0.85, 1)), window(t, 0.2, 0.4) * (1 - window(t, 0.8, 0.95))
        jaw = 35 * window(t, 0.3, 0.42) * (1 - window(t, 0.78, 0.9))
        quiver = 2 * math.sin(t * tau * 8) * lift
        return {"ThighL": (-35 * sit, 0, 0), "ThighR": (-35 * sit, 0, 0), "ShinL": (-55 * sit, 0, 0),
                "ShinR": (-55 * sit, 0, 0), "Hips": (-12 * sit, 0, 0), "Spine": (10 * sit, 0, 0),
                "Neck": (45 * lift + quiver, 0, 0), "Head": (20 * lift, 0, 0), "Jaw": (jaw, 0, 0),
                "Tail1": (-20 * sit, 0, 0)}, (0, 0.3 * sit, -0.5 * sit)

    def leap(t):
        coil, air, land = window(t, 0, 0.25), window(t, 0.25, 0.75), window(t, 0.75, 1.0)
        arc = math.sin(air * math.pi)
        tuck = arc * (1 - land)
        return {"ThighL": (-30 * coil * (1 - air) + 40 * tuck, 0, 0), "ThighR": (-30 * coil * (1 - air) + 40 * tuck, 0, 0),
                "UpperArmL": (50 * tuck, 0, 0), "UpperArmR": (50 * tuck, 0, 0), "Neck": (8 * tuck, 0, 0),
                "Jaw": (30 * tuck, 0, 0), "Tail1": (-25 * tuck, 0, 0)}, (0, -4.5 * air, -0.3 * coil * (1 - air) + 2.2 * arc)

    return [
        ("Idle", 60, idle), ("Walk", 32, walk), ("Run", 16, run), ("AttackBite", 24, bite),
        ("AttackSwipe", 24, swipe), ("HitReact", 12, hit), ("Stagger", 30, stagger),
        ("DeathSide", 40, death_side), ("DeathForward", 40, death_forward), ("Howl", 60, howl),
        ("Leap", 30, leap),
    ]


SPEC = dict(
    name=NAME, joints=JOINTS, radii=RADII, edges=EDGES, root_joint="pelvis", bones=BONES,
    materials=materials, details=details, actions=actions, lumps=0.03, masses=MASSES, fine=0.02, tris=10000,
    shots=[
        ("ThreeQuarter", (6.5, -7.5, 4.6), (0, -0.4, 1.9), "Idle", 0),
        ("Side", (10.5, 0.0, 2.4), (0, 0, 1.7), "Idle", 0),
        ("Head", (2.6, -5.6, 3.8), (0, -3.3, 3.2), "Idle", 0),
        ("Run", (9.0, -3.0, 2.6), (0, -0.4, 1.7), "Run", 4),
        ("Bite", (8.5, -6.5, 3.0), (0, -2.0, 1.8), "AttackBite", 12),
        ("Howl", (8.0, -4.0, 3.0), (0, -0.5, 2.2), "Howl", 34),
        ("DeathSide", (7.0, -6.0, 4.5), (0, 0, 0.7), "DeathSide", 40),
    ],
)

if __name__ == "__main__":
    lib.build(lib.Spec(**SPEC))
