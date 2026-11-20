"""Knife melee clips (Config/Clips: Swing1-4 and Critical) for the survival knife, after Config/Melee's
moves: forehand slash, backhand slash, overhead chop, lunging thrust, and the R critical (raised,
held through the red tell, brought down).

Each move is keyed as grip positions and blade turns in the UpperTorso's space, the way
Config/Melee keys them, but drawn better than the procedural layer can: a curved path through the
keys (Catmull-Rom), a wind-up that accelerates into the strike and overshoots past it, the blade
turning ahead of the hand, and the free arm counter-swinging for balance before settling back into
the loose fist Util/Pose holds it in. The body's twist and lean stay with Util/Pose (Config/Melee
keys them), so they line up with the arms keyed here. The strike crosses in front of the chest at
Config/Melee.STRIKE_AT (0.42 of the swing) and the critical lands at 0.62 after its tell.
"""

import math

from mathutils import Matrix, Vector

import anim_lib as A
from anim_lib import deg, rx, ry, rz
from clip_holds import HOLDS, KNIFE_LEFT_REST

KNIFE = "Knife"
SWING = 60 / 140  # Config/Weapons Knife rpm: one M1 every 0.43 s
CRIT = 1.0  # Config/Melee CRIT.duration
FPS = 60


def catmull(p0, p1, p2, p3, s):
    s2, s3 = s * s, s * s * s
    return 0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s2 + (-p0 + 3 * p1 - 3 * p2 + p3) * s3)


EASE = {
    "smooth": lambda u: u * u * (3 - 2 * u),
    "in": lambda u: u * u,
    "out": lambda u: 1 - (1 - u) * (1 - u),
    "linear": lambda u: u,
}


class Path:
    """The blade through keys of (phase, at, turn, ease into this key). `None` for at/turn means the
    hold. Positions follow a Catmull-Rom curve through the keys; turns slerp."""

    def __init__(self, keys, rest):
        self.rest = rest
        self.keys = []
        for u, at, turn, *e in keys:
            frame = rest if at is None else self.frame(at, turn)
            self.keys.append((u, frame, e[0] if e else "smooth"))

    def frame(self, at, turn):
        r = A.rot(self.rest)
        return A.cf(*at) @ r @ rx(deg(turn[0])) @ ry(deg(turn[1])) @ rz(deg(turn[2]))

    def at(self, u):
        ks = self.keys
        if u <= ks[0][0]:
            return ks[0][1]
        for i in range(len(ks) - 1):
            u0, f0, _ = ks[i]
            u1, f1, ease = ks[i + 1]
            if u <= u1:
                s = EASE[ease]((u - u0) / (u1 - u0) if u1 > u0 else 1.0)
                p = [ks[max(i - 1, 0)][1], f0, f1, ks[min(i + 2, len(ks) - 1)][1]]
                position = catmull(*(m.to_translation() for m in p), s)
                m = A.lerp_cf(f0, f1, s)
                m.translation = position
                return m
        return ks[-1][1]


class Lerp:
    """A plain eased track of Vectors or floats."""

    def __init__(self, keys):
        self.keys = keys

    def at(self, u):
        ks = self.keys
        if u <= ks[0][0]:
            return ks[0][1]
        for (u0, v0, *_), (u1, v1, *e) in zip(ks, ks[1:]):
            if u <= u1:
                s = EASE[e[0] if e else "smooth"]((u - u0) / (u1 - u0) if u1 > u0 else 1.0)
                return v0 + (v1 - v0) * s
        return ks[-1][1]


def blend_rotations(a, b, w):
    return A.lerp_cf(a, b, w)


class KnifeClip:
    weapon_id = KNIFE
    aiming = False
    fps = FPS
    parts = {}

    def __init__(self, name, duration, path_keys, left_keys, left_weight, markers):
        self.name, self.duration, self.markers = name, duration, markers
        self.hold = HOLDS[KNIFE]
        self.rest = self.hold.weapon(False)
        self.path = Path(path_keys, self.rest)
        self.left = Lerp([(u, Vector(p), *e) for u, p, *e in left_keys])
        self.left_weight = Lerp(left_weight)

    def sample(self, t):
        u = t / self.duration
        weapon = self.path.at(u)
        poses = A.solve_right(weapon, self.hold, False)
        w = max(0.0, min(1.0, self.left_weight.at(u)))
        if w > 0:
            reach = A.solve_left_point(self.left.at(u), self.hold, False)
            for j in ("LeftShoulder", "LeftElbow", "LeftWrist"):
                poses[j] = blend_rotations(KNIFE_LEFT_REST[j], reach[j], w)
        else:
            poses.update({j: m.copy() for j, m in KNIFE_LEFT_REST.items()})
        # the knife goes where the hand puts it (the grip is welded to the hand)
        hand = A.arm_fk("Right", poses)["RightHand"]
        actual = hand @ A.RIGHT_GRIP_ATTACHMENT @ self.hold.tool_grip.inverted()
        return poses, actual, {}


REST = None  # the hold, in a key


def swing1():
    keys = [
        (0.0, REST, None),
        (0.2, (1.9, 0.7, 0.2), (0, -80, 12), "out"),
        (0.3, (1.6, 0.62, -0.95), (0, -45, 6), "in"),
        (0.42, (0.6, 0.45, -1.7), (0, 10, 0), "linear"),
        (0.54, (-0.45, 0.3, -1.5), (0, 65, -10), "linear"),
        (0.66, (-0.75, 0.15, -1.15), (0, 85, -16), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, (-0.6, 0.0, -0.9)), (0.2, (-0.4, 0.35, -1.35)), (0.42, (-0.75, 0.2, -0.75)),
            (0.66, (-0.9, 0.0, -0.55)), (1.0, (-0.6, 0.0, -0.9))]
    weight = [(0.0, 0.0), (0.14, 1.0), (0.72, 1.0), (0.95, 0.0)]
    return KnifeClip("Knife_Swing1", SWING, keys, left, weight, [["Strike", 0.42 * SWING]])


def swing2():
    keys = [
        (0.0, REST, None),
        (0.2, (-0.35, 0.8, -0.7), (0, 85, -14), "out"),
        (0.3, (-0.15, 0.68, -1.35), (0, 50, -8), "in"),
        (0.42, (0.9, 0.45, -1.75), (0, -10, 0), "linear"),
        (0.54, (1.85, 0.3, -1.1), (0, -60, 12), "linear"),
        (0.66, (2.15, 0.15, -0.6), (0, -78, 16), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, (-0.6, 0.0, -0.9)), (0.2, (-0.85, 0.25, -0.6)), (0.42, (-0.5, 0.3, -1.3)),
            (0.66, (-0.6, 0.2, -1.15)), (1.0, (-0.6, 0.0, -0.9))]
    weight = [(0.0, 0.0), (0.14, 1.0), (0.72, 1.0), (0.95, 0.0)]
    return KnifeClip("Knife_Swing2", SWING, keys, left, weight, [["Strike", 0.42 * SWING]])


def swing3():
    keys = [
        (0.0, REST, None),
        (0.22, (1.15, 2.2, 0.2), (85, 0, 0), "out"),
        (0.32, (1.0, 1.8, -0.8), (40, 0, 0), "in"),
        (0.42, (0.65, 0.7, -1.75), (-20, 5, 0), "linear"),
        (0.54, (0.5, -0.25, -1.6), (-55, 10, 0), "linear"),
        (0.66, (0.55, -0.5, -1.4), (-62, 12, 0), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, (-0.6, 0.0, -0.9)), (0.22, (-0.45, 0.5, -1.4)), (0.42, (-0.85, 0.1, -0.6)),
            (0.66, (-0.85, -0.05, -0.65)), (1.0, (-0.6, 0.0, -0.9))]
    weight = [(0.0, 0.0), (0.14, 1.0), (0.72, 1.0), (0.95, 0.0)]
    return KnifeClip("Knife_Swing3", SWING, keys, left, weight, [["Strike", 0.42 * SWING]])


def swing4():
    keys = [
        (0.0, REST, None),
        (0.28, (1.3, -0.45, 0.75), (-5, -10, 0), "out"),
        (0.36, (1.05, -0.1, -0.35), (-3, -5, 0), "in"),
        (0.46, (0.6, 0.4, -2.0), (0, 0, 0), "linear"),
        (0.6, (0.62, 0.38, -1.95), (0, 0, 0), "out"),
        (0.74, (0.7, 0.1, -1.5), (0, -3, 0)),
        (1.0, REST, None),
    ]
    left = [(0.0, (-0.6, 0.0, -0.9)), (0.28, (-0.3, 0.45, -1.6)), (0.46, (-0.9, 0.0, -0.4)),
            (0.74, (-0.85, 0.0, -0.55)), (1.0, (-0.6, 0.0, -0.9))]
    weight = [(0.0, 0.0), (0.16, 1.0), (0.76, 1.0), (0.96, 0.0)]
    return KnifeClip("Knife_Swing4", SWING, keys, left, weight, [["Strike", 0.42 * SWING]])


def critical():
    keys = [
        (0.0, REST, None),
        (0.3, (1.5, 2.2, 0.8), (105, -25, 20), "out"),
        (0.38, (1.55, 2.25, 0.85), (106, -25, 20)),
        (0.45, (1.58, 2.3, 0.92), (108, -25, 20), "linear"),
        (0.53, (1.15, 1.45, -0.6), (40, 0, 10), "in"),
        (0.62, (0.15, -0.45, -1.85), (-70, 30, 0), "linear"),
        (0.72, (-0.2, -0.7, -1.6), (-78, 36, -4), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, (-0.6, 0.0, -0.9)), (0.3, (-0.35, 0.6, -1.5)), (0.45, (-0.35, 0.62, -1.48)),
            (0.62, (-1.0, -0.1, -0.25)), (0.8, (-0.9, -0.05, -0.4)), (1.0, (-0.6, 0.0, -0.9))]
    weight = [(0.0, 0.0), (0.12, 1.0), (0.84, 1.0), (0.97, 0.0)]
    return KnifeClip("Knife_Critical", CRIT, keys, left, weight, [["Tell", 0.38], ["Strike", 0.62]])


CLIPS = [swing1, swing2, swing3, swing4, critical]
