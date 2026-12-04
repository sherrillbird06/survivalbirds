"""The gait loops (Config/Clips): the run and the crouch-walk, each with the arms (nothing in hand)
and without (a weapon's hold keeps them), one whole cycle of two steps.

  - Run (2 x 7 / 21 = 0.667 s a cycle at the sprint's 21 studs/s): Config/Movement's run cycle
    with a higher knee drive, the body leaning 13 degrees into it with the legs kept under it, the
    pelvis riding the run's bounce, the shoulders turning back against the stride and the arms
    pumping with bent elbows; RunLegs the same with no arm keys.
  - CrouchWalk (2 x 4.4 x 0.6 / 7 = 0.754 s a cycle at the crouch's 7 studs/s): Util/Pose's crouch
    (the 1.15 stud drop, the 16 degree lean, the knees deep) with short walking steps over it, a
    small bob and a hunched back; the arms low and loose, swinging a little. CrouchWalkLegs has no
    arm keys.

The legs follow Util/Pose's keyed cycle the way it samples it (Catmull-Rom through 8 key poses, the
left leg half a cycle behind the right), so each loop fades in over the procedural gait without a
pop. A loop's first and last frames are the same pose.

The body's height is set every frame so the lowest corner of either foot is as low as the feet are
standing at rest (the rig's own forward kinematics): a rig stands on the ground at rest whatever
its legs' length (the player's own body proportions; Humanoid.HipHeight follows them), so the feet
neither float nor sink into the floor whatever the legs are doing. The run also leaves the ground
between steps (FLIGHT).
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402
from anim_lib import cf, deg, rx, ry, rz  # noqa: E402

I = Matrix.Identity(4)
JOINTS = ["Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow",
          "LeftWrist", "LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle"]
LEGS = ["LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle"]
ARMS = ["RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist"]

# Config/Movement.GAIT: { hip, knee, ankle } per key, near (carrying the body) then far (swinging)
WALK = [(20, -4, 4), (12, -16, 6), (-2, -6, 2), (-14, -4, -10),
        (-18, -16, -6), (-4, -40, -4), (16, -48, 8), (24, -20, 6)]
RUN = [(28, -12, 12), (16, -38, 14), (-4, -26, 6), (-30, -8, -28),
       (-26, -70, -14), (8, -115, -20), (54, -96, -6), (58, -50, 6)]  # the knee driven higher
RUN_SPAN = RUN[0][0] - RUN[4][0]
WALK_SPAN = WALK[0][0] - WALK[4][0]

RUN_CYCLE = 2 * 7 / 21  # Config/Clips.GAIT
CROUCH_CYCLE = 2 * 4.4 * 0.6 / 7

CROUCH_BASE = (80, -130, 54)  # { hip, knee, ankle } under the walking steps: deeper than Util/Pose's crouch (68, -109, 46), whose 1.15 drop sinks the feet
FLIGHT = (0.65, 0.18)  # the run leaves the ground from this far through each step, this high (studs)
CORNERS = [Vector((x, y, z)) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]


def smooth(a, b, c, d, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3)


def sample_loop(keys, phase, j):
    n = len(keys)
    x = (phase % 1.0) * n
    i = math.floor(x)

    def at(k):
        return keys[k % n][j]

    return smooth(at(i - 1), at(i), at(i + 1), at(i + 2), x - i)


def pitch(d):
    return rx(deg(d))


def lowest_foot(poses):
    """The lowest corner of either foot, in the root part's space, for a full set of joint transforms."""
    frames = body_lib.body_frames(poses)
    low = math.inf
    for side in ("Left", "Right"):
        size = Vector(A.SIZES[side + "Foot"])
        m = frames[side + "Foot"]
        for corner in CORNERS:
            low = min(low, (m @ Vector([c * k for c, k in zip(corner, size)])).y)
    return low


def flight(u):
    """How far the run is off the ground: an arc from FLIGHT[0] of each step to the next contact."""
    p = (2 * u) % 1.0
    start, height = FLIGHT
    return height * math.sin(math.pi * (p - start) / (1 - start)) if p > start else 0.0


class Rest:
    t = {j: I.copy() for j in JOINTS}


GROUND = lowest_foot(Rest.t)  # where the feet stand at rest, in the root part's space


class GaitClip:
    body = True
    aiming = False
    parts = {}
    weapon_id = "Body"
    hold = None
    markers = []
    loop = True
    priority = "Movement"
    fps = 60
    stance = Rest()

    def __init__(self, name, kind, arms):
        self.name, self.kind, self.arms = name, kind, arms
        self.duration = RUN_CYCLE if kind == "Run" else CROUCH_CYCLE
        self.regions = ["leftArm", "rightArm", "waist", "gait"] if arms else ["waist", "gait"]
        self.export_joints = set(["Root", "Waist"] + LEGS + (ARMS if arms else []))

    def legs(self, u):
        keys, scale = (RUN, 1.0) if self.kind == "Run" else (WALK, 0.65)
        return {side: [sample_loop(keys, u + (0.5 if side == "Left" else 0.0), j) * scale for j in range(3)]
                for side in ("Right", "Left")}

    def sample(self, t):
        u = (t / self.duration) % 1.0
        legs = self.legs(u)
        poses = dict(Rest.t)
        run = self.kind == "Run"
        span = RUN_SPAN if run else WALK_SPAN * 0.65
        wave = max(-1.0, min(1.0, (legs["Right"][0] - legs["Left"][0]) / span))  # +1: the right leg ahead
        twist = (12 if run else 5) * wave
        pelvis = twist * 0.5
        if run:
            lean = 13
            poses["Root"] = ry(deg(pelvis)) @ pitch(-lean)
            poses["Waist"] = ry(deg(-twist)) @ pitch(-3)
            base = (lean, 0, 0)  # the legs kept upright under the lean
        else:
            poses["Root"] = cf(0, -1.15, 0) @ ry(deg(pelvis)) @ pitch(-16)
            poses["Waist"] = ry(deg(-twist)) @ pitch(-8)
            base = CROUCH_BASE
        for side in ("Left", "Right"):
            hip, knee, ankle = legs[side]
            poses[side + "Hip"] = pitch(hip + base[0])
            poses[side + "Knee"] = pitch(knee + base[1])
            poses[side + "Ankle"] = pitch(ankle + base[2])
        if self.arms:
            for side in ("Left", "Right"):
                other = legs["Right" if side == "Left" else "Left"][0]
                out = -1 if side == "Left" else 1
                if run:
                    forward = other * 1.25 + 6
                    elbow = 92 + max(0.0, forward) * 0.45
                else:
                    forward = other * 0.6 + 14
                    elbow = 38 + max(0.0, forward) * 0.3
                poses[side + "Shoulder"] = rx(deg(forward)) @ rz(deg((7 if run else 10) * out))
                poses[side + "Elbow"] = pitch(elbow)
                poses[side + "Wrist"] = pitch(-8 if run else -4)
        # stand the lowest foot on the ground (the run off it between steps)
        rise = GROUND + (flight(u) if run else 0.0) - lowest_foot(poses)
        poses["Root"] = cf(0, rise, 0) @ poses["Root"]
        return poses, None, {}


def review_phases(clip):
    return [0.0, 0.25, 0.5, 0.75]


CLIPS = [lambda: GaitClip("Body_Run", "Run", True), lambda: GaitClip("Body_RunLegs", "Run", False),
         lambda: GaitClip("Body_CrouchWalk", "CrouchWalk", True),
         lambda: GaitClip("Body_CrouchWalkLegs", "CrouchWalk", False)]
