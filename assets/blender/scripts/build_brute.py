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
            f"knee{leg}{side}": (2.5 * sx, y + (i - 1) * 0.5, 3.15),
            f"foot{leg}{side}": (4.35 * sx, y + (i - 1) * 1.15, 0.12),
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
        "skin": lib.skin_material("Skin", (0.1, 0.11, 0.12), (0.44, 0.46, 0.46), roughness=(0.28, 0.5), mottle=4, cells=14,
                                  bump=0.3, cavity=0.45),
        "chitin": lib.chitin_material("Chitin", (0.055, 0.048, 0.042), (0.38, 0.31, 0.24), roughness=(0.16, 0.5), wear=0.55),
        "tip": lib.chitin_material("ChitinTip", (0.03, 0.028, 0.026), (0.2, 0.17, 0.14), roughness=(0.12, 0.3), wear=0.4),
        "sac": lib.flat_material("Sac", (0.55, 0.25, 0.06), 0.3, emission=(0.95, 0.45, 0.1), strength=2.5),
        "eye": lib.flat_material("Eye", (0.02, 0.02, 0.02), 0.1, emission=(0.6, 0.55, 0.2), strength=1.0),
    }


def along(material, bone, a, b, width, thickness, lift=0.0, dome=0.6, ridges=0, rim=0.0, seed=1, out=None):
    """A shell laid along a limb segment from a to b, lifted off its centreline toward `out`."""
    a, b = Vector(a), Vector(b)
    direction = (b - a)
    up = Vector(out) if out is not None else Vector((0, 0, 1))
    side = direction.cross(up).normalized()
    normal = side.cross(direction).normalized()
    centre = (a + b) / 2 + normal * lift
    rotation = direction.to_track_quat("Y", "Z")
    matrix = rotation.to_matrix()
    # make the shell's +z face `normal`
    z_axis = matrix.col[2]
    roll = math.atan2(z_axis.cross(normal).dot(direction.normalized()), z_axis.dot(normal))
    from mathutils import Matrix
    euler = (Matrix.Rotation(roll, 3, direction.normalized()) @ matrix).to_euler()
    return lib.shell(material, bone, centre, (width, direction.length * 1.05, thickness), rotation=euler, dome=dome,
                     ridges=ridges, rim=rim, seed=seed)


def details(body, mats):
    parts = []
    chitin, tip = mats["chitin"], mats["tip"]
    # The carapace: a broad domed back in three ridged bands over thorax and front, a heavy
    # frontal shield standing up like a ram, and skirts over the leg roots. Ragged rims.
    parts.append(lib.shell(chitin, "Body", (0, -0.75, 3.02), (3.5, 3.3, 1.15), rotation=(math.radians(5), 0, 0), dome=0.75,
                           ridges=3, ridge_depth=0.06, rim=0.06, seed=3))
    parts.append(lib.shell(chitin, "Body", (0, -2.2, 2.62), (3.2, 1.0, 1.75), rotation=(math.radians(-72), 0, 0), dome=0.6,
                           ridges=2, ridge_depth=0.05, rim=0.08, seed=5))
    for sx in (1, -1):
        parts.append(lib.shell(chitin, "Body", (1.48 * sx, -0.7, 2.55), (0.95, 2.9, 0.65),
                               rotation=(0, math.radians(62 * sx), 0), dome=0.55, rim=0.1, seed=7 + sx))
    parts.append(lib.shell(chitin, "Head", (0, -2.55, 2.3), (1.05, 0.8, 0.45), dome=0.7, seed=11))
    # Abdomen: paired side plates in segments, leaving the back open where the sacs sit.
    for k, y in enumerate((1.25, 1.8, 2.35)):
        for sx in (1, -1):
            parts.append(lib.shell(chitin, "Abdomen" if y < 2 else "Tail", (0.62 * sx, y, 2.28 - 0.08 * k),
                                   (0.85 - 0.1 * k, 0.62, 0.5), rotation=(0, math.radians(38 * sx), 0), dome=0.6,
                                   rim=0.06, seed=20 + k * 2 + (sx > 0)))
    # Legs: each segment plated, a dark hooked point at the end.
    for side, sx in (("L", 1), ("R", -1)):
        for leg in LEGS:
            base, knee, foot = (JOINTS[f"{j}{leg}{side}"] for j in ("base", "knee", "foot"))
            out = (sx, 0, 0.6)
            parts.append(along(chitin, f"Leg{leg}{side}", base, knee, 0.42, 0.34, lift=0.08, dome=0.55, ridges=1, seed=30))
            parts.append(along(chitin, f"Foot{leg}{side}", knee, Vector(foot) + Vector((0, 0, 0.35)), 0.3, 0.26, lift=0.05,
                               dome=0.55, seed=31, out=out))
            parts.append(lib.segment(tip, f"Foot{leg}{side}", Vector(foot) + Vector((0, 0, 0.42)), Vector(foot), 0.09,
                                     vertices=8, tip=0.015))
        # Crusher claws: plated arm and forearm, a swollen palm with a fixed finger and a hinged
        # finger, blunt teeth along the bite.
        shoulder, elbow, wrist, point = (Vector(JOINTS[f"{j}{side}"]) for j in ("shoulder", "elbow", "wrist", "tip"))
        parts.append(along(chitin, f"ClawArm{side}", shoulder, elbow, 0.62, 0.5, lift=0.1, dome=0.6, ridges=1, seed=40))
        parts.append(along(chitin, f"ClawFore{side}", elbow, wrist, 0.7, 0.55, lift=0.1, dome=0.6, ridges=1, seed=41))
        palm_end = wrist.lerp(point, 0.45)
        parts.append(along(chitin, f"Pincer{side}", wrist - (point - wrist) * 0.1, palm_end, 1.05, 0.8, lift=0.05,
                           dome=0.72, rim=0.04, seed=42))
        parts.append(lib.segment(tip, f"Pincer{side}", palm_end + Vector((0, 0, 0.12)), point + Vector((0, 0, 0.05)), 0.24,
                                 vertices=10, tip=0.04))
        parts.append(lib.segment(tip, f"Pincer{side}", palm_end + Vector((-0.1 * sx, 0.05, -0.28)),
                                 point + Vector((-0.12 * sx, 0.2, -0.42)), 0.18, vertices=10, tip=0.03))
        for k in range(3):
            at = palm_end.lerp(point, 0.25 + k * 0.22)
            parts.append(lib.segment(tip, f"Pincer{side}", at + Vector((0, 0, -0.05)), at + Vector((0, 0, -0.2)), 0.06,
                                     vertices=6, tip=0.015))
        # Eyestalks.
        base = Vector((0.28 * sx, -2.3, 2.3))
        top = Vector((0.4 * sx, -2.55, 2.95))
        parts.append(lib.segment(chitin, "Head", base, top, 0.06, vertices=8))
        eye = lib.add_part(bpy.ops.mesh.primitive_uv_sphere_add, mats["eye"], segments=12, ring_count=8, radius=0.12,
                           location=top)
        parts.append(lib.bind(eye, "Head"))
        # Mandibles under the shield.
        parts.append(lib.segment(tip, "Head", Vector((0.22 * sx, -2.55, 1.95)), Vector((0.08 * sx, -2.95, 1.75)), 0.08,
                                 vertices=6, tip=0.015))
    # Weak spot: swollen glowing sacs on the back of the abdomen, between the plates.
    for location, radii, bone, seed in (((0.42, 1.72, 2.72), (0.36, 0.42, 0.3), "Abdomen", 61),
                                        ((-0.42, 1.72, 2.72), (0.36, 0.42, 0.3), "Abdomen", 62),
                                        ((0, 2.3, 2.42), (0.32, 0.36, 0.28), "Tail", 63)):
        parts.append(lib.blob(mats["sac"], bone, location, radii, rough=0.12, seed=seed))
    return parts


MASSES = [
    ((0, 1.25, 2.35), (1.15, 0.35, 0.75), 0.12),  # abdomen segments
    ((0, 1.8, 2.3), (1.0, 0.32, 0.65), 0.1),
    ((0, 2.35, 2.15), (0.8, 0.3, 0.55), 0.08),
    ((0, -2.2, 1.9), (0.9, 0.6, 0.45), 0.1),  # mouthparts under the shield
]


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
    materials=materials, details=details, actions=actions, budget=0.6, lumps=0.05, masses=MASSES, fine=0.025,
    tris=11000,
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
