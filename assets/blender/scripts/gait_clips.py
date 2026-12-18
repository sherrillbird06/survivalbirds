"""The gait loops (Config/Clips): the run, the crouch-walk and the walk, each with the arms (nothing in hand)
and without (a weapon's hold keeps them), one whole cycle of two steps.

  - Run (2 x 7 / 21 = 0.667 s a cycle at the sprint's 21 studs/s): Config/Movement's run cycle
    with a higher knee drive, the body leaning 13 degrees into it with the legs kept under it, the
    pelvis riding the run's bounce, the shoulders turning back against the stride and the arms
    pumping with bent elbows; RunLegs the same with no arm keys.
  - CrouchWalk (2 x 4.4 x 0.6 / 7 = 0.754 s a cycle at the crouch's 7 studs/s): Util/Pose's crouch
    (the 1.15 stud drop, the 16 degree lean, the knees deep) with short walking steps over it, a
    small bob and a hunched back; the arms low and loose, swinging a little. CrouchWalkLegs has no
    arm keys.
  - Walk (2 x 4.4 / 12 = 0.733 s a cycle at the walk's 12 studs/s): 12 studs/s is a jog's pace for
    a 5.1 stud body, too fast for a planted walking step to reach (a 4.4 stud step would need
    2.2 studs of foot travel each side of the hips; the leg is 1.93), so it is a light jog: a short
    flight between steps, the body leaning 6 degrees, the arms swinging bent. WalkLegs has no arm
    keys.

The legs follow Util/Pose's keyed cycle the way it samples it (Catmull-Rom through 8 key poses, the
left leg half a cycle behind the right), so each loop fades in over the procedural gait without a
pop. A loop's first and last frames are the same pose.

The feet are planted (slice piece 2, feet slide under 0.2 studs): each foot comes down ahead, moves
straight back flat on the ground at exactly the body's speed while it carries it (PLANT: a sprint's
0.09 s contact for the run, a jog's 0.16 s for the walk, overlapping steps for the crouch-walk), then
lifts and swings forward;
the legs reach each foot by IK (body_lib.solve_leg) from hips set low enough for the leg to reach
both ends of that sweep. Flat-footed the ankle stands where it does at rest, so the feet neither
float nor sink. The loops play on the players' body (build_weapon_clips.py sets AG_BODY), and
GaitController scales their speed to any other leg length. The run leaves the ground between steps (FLIGHT's height). The keyed cycle above
still drives the hips' turn, the shoulders and the arms.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402
from anim_lib import cf, deg, pos, rot, rx, ry, rz  # noqa: E402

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
WALK_CYCLE = 2 * 4.4 / 12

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
_REST_FRAMES = body_lib.body_frames(Rest.t)
REST_ANKLE = {side: A.pos(_REST_FRAMES[side + "Foot"] @ A.c1(side + "Ankle")) for side in ("Left", "Right")}
ANKLE_Y = REST_ANKLE["Right"].y  # a flat foot's ankle height (the feet stand on GROUND)
KNEE_POLE = Vector((0, -0.15, -1)).normalized()  # the knees bend forward (the body faces -Z)

# The planted feet (the player's leg is 0.822 + 0.926 = 1.748 studs, anim_lib.PLAYER_JOINTS): each
# foot carries the body for `contact` of a cycle and moves back the ground the body covers meanwhile,
# so the hips sink into bent knees far enough that it reaches both ends of that sweep. The run's
# contact is a sprint's (about 0.09 s); the crouch-walk's feet overlap (both down at once around
# each step). Heights over the flat ankle (studs).
PLANT = {
    "Run": {"speed": 21, "contact": 0.135, "low": 1.34, "ends": 1.42, "flight": FLIGHT[1], "centre": -0.05,
            "width": 0.86, "lift": 0.95, "lift_shape": 0.7, "toe": 40},
    "CrouchWalk": {"speed": 7, "contact": 0.55, "low": 0.8, "bob": 0.05, "centre": 0.0, "width": 1.0,
                   "lift": 0.3, "lift_shape": 1.0, "toe": 18},
    "Walk": {"speed": 12, "contact": 0.216, "low": 1.36, "ends": 1.43, "flight": 0.07, "centre": -0.02,
             "width": 0.92, "lift": 0.56, "lift_shape": 0.8, "toe": 26},
}
CYCLE = {"Run": RUN_CYCLE, "CrouchWalk": CROUCH_CYCLE, "Walk": WALK_CYCLE}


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
        self.duration = CYCLE[kind]
        self.regions = ["leftArm", "rightArm", "waist", "gait"] if arms else ["waist", "gait"]
        self.export_joints = set(["Root", "Waist"] + LEGS + (ARMS if arms else []))
        # each heel strike (the first key of a leg's carrying half: the right at 0, the left half a
        # cycle on), for the footsteps (Config/Audio by FloorMaterial)
        self.markers = [["FootR", 0.0], ["FootL", round(self.duration / 2, 4)]]

    def legs(self, u):
        keys, scale = (RUN, 1.0) if self.kind == "Run" else (WALK, 0.65 if self.kind == "CrouchWalk" else 1.0)
        return {side: [sample_loop(keys, u + (0.5 if side == "Left" else 0.0), j) * scale for j in range(3)]
                for side in ("Right", "Left")}

    def sample(self, t):
        u = (t / self.duration) % 1.0
        legs = self.legs(u)
        poses = dict(Rest.t)
        run = self.kind == "Run"
        walk = self.kind == "Walk"
        span = RUN_SPAN if run else WALK_SPAN * (1.0 if walk else 0.65)
        wave = max(-1.0, min(1.0, (legs["Right"][0] - legs["Left"][0]) / span))  # +1: the right leg ahead
        twist = (12 if run else 8 if walk else 5) * wave
        pelvis = twist * 0.5
        if run or walk:
            lean = 13 if run else 6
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
                elif walk:
                    forward = other * 1.1 + 6
                    elbow = 62 + max(0.0, forward) * 0.4
                else:
                    forward = other * 0.6 + 14
                    elbow = 38 + max(0.0, forward) * 0.3
                poses[side + "Shoulder"] = rx(deg(forward)) @ rz(deg((7 if run else 10) * out))
                poses[side + "Elbow"] = pitch(elbow)
                poses[side + "Wrist"] = pitch(-8 if run else -4)
        # the hips at this moment's height over the planted feet, then each foot on its path
        # (planted while it carries the body, so it never slides; swung forward through the air)
        fr = body_lib.body_frames(poses)
        hip_y = (pos(fr["LowerTorso"] @ A.c0("LeftHip")).y + pos(fr["LowerTorso"] @ A.c0("RightHip")).y) / 2
        poses["Root"] = cf(0, ANKLE_Y + self.hip_height(u) - hip_y, 0) @ poses["Root"]
        lower_torso = body_lib.body_frames(poses)["LowerTorso"]
        for side in ("Left", "Right"):
            target, foot_turn = self.foot(side, u)
            hip = pos(lower_torso @ A.c0(side + "Hip"))
            upper, lower = body_lib.solve_leg(side, hip, target, KNEE_POLE)
            thigh = body_lib.placed(upper, pos(A.c1(side + "Hip")), hip)
            shin = body_lib.placed(lower, pos(A.c1(side + "Knee")), pos(thigh @ A.c0(side + "Knee")))
            foot = body_lib.placed(foot_turn, pos(A.c1(side + "Ankle")), pos(shin @ A.c0(side + "Ankle")))
            poses[side + "Hip"] = rot(A.transform_of(side + "Hip", lower_torso, thigh))
            poses[side + "Knee"] = rot(A.transform_of(side + "Knee", thigh, shin))
            poses[side + "Ankle"] = rot(A.transform_of(side + "Ankle", shin, foot))
        return poses, None, {}

    def plant(self):
        """(contact, sweep): how much of a cycle each foot carries the body, and the ground it covers
        backward under the hips meanwhile (the body's speed times that time, so it never slides)."""
        p = PLANT[self.kind]
        return p["contact"], p["speed"] * p["contact"] * self.duration

    def hip_height(self, u):
        """The hips over the flat-footed ankle: the run sinks into each contact and rises through the
        flight between them (the walk's jog the same, lower); the crouch-walk bobs a little with each
        step."""
        p = PLANT[self.kind]
        if "flight" in p:
            contact = p["contact"] * 2  # of each step
            q = (2 * u) % 1.0
            if q < contact:
                return p["ends"] - (p["ends"] - p["low"]) * math.sin(math.pi * q / contact)
            return p["ends"] + p["flight"] * math.sin(math.pi * (q - contact) / (1 - contact))
        return p["low"] + p["bob"] * (1 - math.cos(4 * math.pi * u)) / 2

    def foot(self, side, u):
        """Where one ankle is (HumanoidRootPart space) and how its foot is turned, at u: from heel
        strike (its leg's phase 0) it moves straight back at the body's speed, flat on the ground;
        then it lifts, swings forward and comes down ahead for the next strike."""
        contact, sweep = self.plant()
        p = PLANT[self.kind]
        phase = (u + (0.5 if side == "Left" else 0.0)) % 1.0
        x = REST_ANKLE[side].x * p["width"]
        front, back = p["centre"] - sweep / 2, p["centre"] + sweep / 2  # the body goes -Z
        if phase < contact:
            return Vector((x, ANKLE_Y, front + sweep * phase / contact)), Matrix.Identity(3).to_4x4()
        s = (phase - contact) / (1 - contact)
        # a Hermite curve leaving and arriving at the stance's own speed (back over the ground), so
        # the foot is still against the ground as it lifts off and as it comes down
        m = sweep / contact * (1 - contact)
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s * s + 1, s ** 3 - 2 * s * s + s, -2 * s ** 3 + 3 * s * s, s ** 3 - s * s
        z = h00 * back + h10 * m + h01 * front + h11 * m
        lift = p["lift"] * math.sin(math.pi * s) ** p["lift_shape"]
        return Vector((x, ANKLE_Y + lift, z)), rx(deg(-p["toe"] * math.sin(math.pi * s)))


def review_phases(clip):
    return [0.0, 0.25, 0.5, 0.75]


CLIPS = [lambda: GaitClip("Body_Run", "Run", True), lambda: GaitClip("Body_RunLegs", "Run", False),
         lambda: GaitClip("Body_CrouchWalk", "CrouchWalk", True),
         lambda: GaitClip("Body_CrouchWalkLegs", "CrouchWalk", False),
         lambda: GaitClip("Body_Walk", "Walk", True), lambda: GaitClip("Body_WalkLegs", "Walk", False)]
