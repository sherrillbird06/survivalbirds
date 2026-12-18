"""Slice piece 2's clips (docs/superpowers/plans/2026-12-17-slice-piece2-animations.md): the dive roll and
the slide (MovementController's timed moves), the hit reactions, the interactions (searching, picking up,
opening a pack, doors and gates) and the enemies' melee attacks.

Every clip is keyed over the phase 0..1 by a Move2 (below) on the unarmed R15 rig at rest (the same
rig and space as vault_clips: the HumanoidRootPart at the origin facing -Z, the ground at y = SOLE):
  - root: (u, move, turn[, ease]) the LowerTorso moved (studs) and turned (degrees: pitch, yaw, roll;
    pitch - leans forward) from rest;
  - ground: (u, weight) how far the body is dropped or lifted so its lowest corner touches the ground
    (the roll and the slide stay on the floor whatever the tuck);
  - waist / neck: (u, turn) the UpperTorso's and the Head's turns;
  - fk: {joint: (u, turn)} joint rotations (degrees, x then y then z) for limbs posed by angle;
  - feet / hands: {side: (u, point)} a limb reaching for a point by 2-bone IK, in the root's space
    (a planted foot) or, with feet_space / hands_space "lt" / "ut", carried with the LowerTorso /
    UpperTorso (a tucked leg, a hand on the chest); knees / elbows are the poles, *_weight how far
    the limb goes from its fk pose to the reach.

Timed moves are played at the speed that fits their Config time (Config/Movement: roll 0.42, slide
0.7); the interactions at the speed that fits what's left of the prompt's hold; the enemies' attacks
at 1, their HitStart on Config/Melee TELLS (windup 0.45, heavyWindup 0.7).

  blender -b --factory-startup --python assets/blender/scripts/build_weapon_clips.py -- . export Body_Roll
  blender -b --factory-startup --python assets/blender/scripts/piece2_clips.py -- check
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402
from action_clips import solve_point  # noqa: E402
from anim_lib import cf, pos, rot  # noqa: E402
from vault_clips import ARM_JOINTS, CORNERS, FRAMES, LEG_JOINTS, LEGS, REST, SOLE, STAND, _track  # noqa: E402

I = Matrix.Identity(4)
ALL = ["Root", "Waist", "Neck"] + ARM_JOINTS["Right"] + ARM_JOINTS["Left"] + LEG_JOINTS
TRUNK_LEGS = ["Root", "Waist", "Neck"] + LEG_JOINTS
MELEE = {"Config/Melee TELLS windup": 0.45, "heavyWindup": 0.7}
HIT_FRAMES = 3  # the hit is live for 3 frames at 60 FPS (the sheet: 2-4)


def _vec_keys(keys):
    return _track([(u, v, *e) for u, v, *e in keys]) if keys else None


class Move2:
    body = True
    aiming = False
    parts = {}
    weapon_id = "Body"
    hold = None
    fps = 60

    class stance:
        t = REST

    def __init__(self, name, duration, keys, markers=None, priority="Action4", loop=False, joints=None,
                 regions=None, tail=0.0, tail_speed=0.0):
        # a tail (Config/Clips MOVE_TAIL) plays on after the move (its keys span `duration`): the last
        # pose held, but the feet standing on their spots of the ground as the body goes on at
        # tail_speed, while the clip fades out under the gait loop
        self.move, self.tail, self.tail_speed = duration, tail, tail_speed
        self.name, self.duration, self.priority, self.loop = name, duration + tail, priority, loop
        self.markers = [[m, round(t, 4)] for m, t in (markers or [])]
        self.export_joints = set(joints or ALL)
        self.regions = regions or ["leftArm", "rightArm", "waist", "stance", "gait"]
        root = keys.get("root") or [(0.0, (0, 0, 0), (0, 0, 0)), (1.0, (0, 0, 0), (0, 0, 0))]
        self.root_move = _track([(u, m, *e) for u, m, _, *e in root])
        self.root_turn = _track([(u, t, *e) for u, _, t, *e in root])
        self.ground = _track(keys.get("ground") or [(0.0, 0.0), (1.0, 0.0)])
        self.waist = _track(keys.get("waist") or [(0.0, (0, 0, 0)), (1.0, (0, 0, 0))])
        self.neck = _track(keys.get("neck") or [(0.0, (0, 0, 0)), (1.0, (0, 0, 0))])
        self.fk = {j: _track(k) for j, k in (keys.get("fk") or {}).items()}
        self.feet_space = keys.get("feet_space", "root")
        self.hands_space = keys.get("hands_space", "root")
        self.feet = {s: _vec_keys(k) for s, k in (keys.get("feet") or {}).items()}
        self.knees = {s: _vec_keys(k) for s, k in (keys.get("knees") or {}).items()}
        self.leg_weight = {s: _track(k) for s, k in (keys.get("leg_weight") or {}).items()}
        self.hands = {s: _vec_keys(k) for s, k in (keys.get("hands") or {}).items()}
        self.elbows = {s: _vec_keys(k) for s, k in (keys.get("elbows") or {}).items()}
        self.arm_weight = {s: _track(k) for s, k in (keys.get("arm_weight") or {}).items()}

    def travelled(self, t):
        """How far the root has gone t seconds in: the move's burst, then the tail at tail_speed."""
        speeds = getattr(self, "travel", None)
        if speeds is None:
            return 0.0
        if t <= self.move:
            return _travel(t, self.move, speeds)
        return _travel(self.move, self.move, speeds) + self.tail_speed * (t - self.move)

    def _pose(self, u, dy, slip=0.0):
        poses = dict(REST)
        for j, track in self.fk.items():
            poses[j] = body_lib.turn(track.at(u))
        move = Vector(self.root_move.at(u)) + Vector((0, dy, 0))
        lower_torso = FRAMES["LowerTorso"] @ cf(*move) @ body_lib.turn(self.root_turn.at(u))
        poses["Root"] = A.transform_of("Root", I, lower_torso)
        poses["Waist"] = body_lib.turn(self.waist.at(u))
        poses["Neck"] = body_lib.turn(self.neck.at(u))
        upper_torso = A.part_from_joint(lower_torso, "Waist", poses["Waist"])

        lt_rot = lower_torso.to_3x3()
        for side, track in self.feet.items():
            w = max(0.0, min(1.0, self.leg_weight[side].at(u))) if side in self.leg_weight else 1.0
            if w <= 0 or track is None:
                continue
            target, pole = Vector(track.at(u)), Vector(self.knees[side].at(u)) if side in self.knees else Vector((0, 0, -1))
            target = target + Vector((0, 0, slip))
            if self.feet_space == "lt":
                target, pole = lower_torso @ target, lt_rot @ pole
            hip = pos(lower_torso @ A.c0(side + "Hip"))
            upper, lower = body_lib.solve_leg(side, hip, target, pole.normalized())
            thigh = body_lib.placed(upper, pos(A.c1(side + "Hip")), hip)
            shin = body_lib.placed(lower, pos(A.c1(side + "Knee")), pos(thigh @ A.c0(side + "Knee")))
            foot = body_lib.placed(I, pos(A.c1(side + "Ankle")), pos(shin @ A.c0(side + "Ankle")))
            reach = {side + "Hip": rot(A.transform_of(side + "Hip", lower_torso, thigh)),
                     side + "Knee": rot(A.transform_of(side + "Knee", thigh, shin)),
                     side + "Ankle": rot(A.transform_of(side + "Ankle", shin, foot))}
            for j, m in reach.items():
                poses[j] = A.lerp_cf(poses[j], m, w)

        to_ut = upper_torso.inverted()
        ut_turn = upper_torso.to_3x3().inverted()
        for side, track in self.hands.items():
            w = max(0.0, min(1.0, self.arm_weight[side].at(u))) if side in self.arm_weight else 1.0
            if w <= 0 or track is None:
                continue
            target = Vector(track.at(u))
            pole = Vector(self.elbows[side].at(u)) if side in self.elbows else Vector((0, -1, 0.2))
            if self.hands_space == "ut":
                local, pole = target, pole
            else:
                local, pole = to_ut @ target, ut_turn @ pole
            reach = solve_point(side, local, pole.normalized())
            for j in ARM_JOINTS[side]:
                poses[j] = A.lerp_cf(poses[j], reach[j], w)
        return poses

    def lowest(self, poses):
        frames = body_lib.body_frames(poses)
        low = math.inf
        for name, m in frames.items():
            if name == "HumanoidRootPart" or name not in A.SIZES:
                continue
            size = Vector(A.SIZES[name])
            for c in CORNERS:
                low = min(low, (m @ Vector([a * b for a, b in zip(c, size)])).y)
        return low

    def sample(self, t):
        u = min(max(t / self.move, 0.0), 1.0)
        slip = self.tail_speed * max(t - self.move, 0.0)
        g = max(0.0, min(1.0, self.ground.at(u)))
        dy = 0.0
        if g > 0:
            dy = (SOLE - self.lowest(self._pose(u, 0.0, slip))) * g
        # nothing goes under the floor: the pelvis lifts until the lowest corner is on it (a planted
        # foot's IK re-solves under the lifted pelvis, so it stays where it stands)
        poses = self._pose(u, dy, slip)
        for _ in range(12):
            sink = SOLE - self.lowest(poses)
            if sink <= 0.005:
                break
            dy += sink
            poses = self._pose(u, dy, slip)
        return poses, None, {}

    def scenery(self, t):
        return [("Ground", Vector((14, 0.02, 14)), cf(0, SOLE - 0.01, -2), (0.42, 0.43, 0.45, 1))]


# ------------------------------------------------------------------------------------------------
# the dive roll (Config/Movement Roll: 0.42 s at 26 studs/s easing to 13; the root is carried by
# MovementController's LinearVelocity, the clip tumbles the body over it, shoulder to hips to feet)

SLIDE_SPEED = (30, 8)  # Config/Movement Slide: SPEED easing to END_SPEED over DURATION
ROLL_SPEED = (26, 13)  # Config/Movement Roll: SPEED easing to half of it over DURATION (MovementController)


def _travel(t, duration, speeds):
    """How far the root has gone (studs) t seconds into a burst easing linearly from speeds[0] to
    speeds[1] over duration (MovementController.burst)."""
    a, b = speeds
    return a * t + (b - a) * t * t / (2 * duration)


def _rest_ankle(side):
    return pos(FRAMES[side + "Foot"] @ A.c1(side + "Ankle"))


def _carried(side, duration, speeds, land, lift, ahead, after=None):
    """A foot that comes down `ahead` studs in front of its rest place at phase `land` and stays on that
    spot of the ground while the body moves over it (so in the root's space it moves back by the
    root's travel) until `lift`; then, if `after` is given, (offset from rest, at phase 1) it steps."""
    rest = pos(FRAMES[side + "Foot"] @ A.c1(side + "Ankle"))
    t0 = land * duration

    def spot(u, rise=0.0):  # the landing spot in the root's space at phase u, raised `rise`
        back = _travel(u * duration, duration, speeds) - _travel(t0, duration, speeds)
        return tuple(rest + Vector((0, rise, -ahead + back)))

    # it comes down onto the spot already moving back with the ground (so it lands still)
    keys = [(0.0, tuple(rest)), (land - 0.05, spot(land - 0.05, 0.3)), (land - 0.025, spot(land - 0.025, 0.08), "linear"),
            (land, spot(land), "linear")]
    steps = 12
    for i in range(1, steps + 1):
        u = land + (lift - land) * i / steps
        keys.append((u, spot(u), "linear"))
    if after is not None:
        # and lifts straight up off it before stepping on
        keys.append((lift + 0.02, spot(lift + 0.02, 0.15), "out"))
        keys.append((1.0, tuple(rest + Vector(after))))
    return keys


def _pushed(side, duration, speeds, lift):
    """A foot pushing off: it stays on its spot of the ground from the start while the body launches
    away over it (in the root's space it moves back by the root's travel), until `lift`."""
    rest = pos(FRAMES[side + "Foot"] @ A.c1(side + "Ankle"))
    steps = 6
    keys = [(lift * i / steps, tuple(rest + Vector((0, 0, _travel(lift * i / steps * duration, duration, speeds)))),
             "linear") for i in range(steps + 1)]
    # then it peels up off the floor, trailing, before the tuck takes the leg (leg_weight)
    up = lift + 0.08
    keys.append((up, tuple(rest + Vector((0, 0.7, _travel(up * duration, duration, speeds) * 0.8))), "out"))
    return keys


def roll():
    tuck_hip, tuck_knee = (105, 0, 0), (-135, 0, 0)
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)),
                 (0.1, (0, -0.7, -0.2), (-28, 0, 4), "out"),
                 (0.3, (0, 0, -0.3), (-120, 4, 8)),
                 (0.5, (0, 0, 0), (-215, 0, 6), "linear"),
                 (0.7, (0, 0, 0.1), (-300, -2, 2), "linear"),
                 (0.86, (0, -1.3, 0), (-372, 0, 0), "out"),
                 (1.0, (0, 0, 0), (-360, 0, 0))],
        "ground": [(0.0, 0.0), (0.16, 1.0), (0.82, 1.0), (1.0, 0.0)],
        "waist": [(0.0, (0, 0, 0)), (0.12, (-12, 0, 0)), (0.3, (-30, 0, 0)), (0.75, (-28, 0, 0)),
                  (0.88, (-8, 0, 0)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.15, (-25, 0, 0)), (0.75, (-30, 0, 0)), (0.9, (10, 0, 0)), (1.0, (0, 0, 0))],
        "fk": {
            "LeftHip": [(0.0, (0, 0, 0)), (0.12, (35, 0, 0)), (0.3, tuck_hip), (0.72, tuck_hip),
                        (0.86, (70, 0, -4)), (1.0, (0, 0, 0))],
            "RightHip": [(0.0, (0, 0, 0)), (0.12, (50, 0, 0)), (0.3, tuck_hip), (0.72, tuck_hip),
                         (0.86, (40, 0, 4)), (1.0, (0, 0, 0))],
            "LeftKnee": [(0.0, (0, 0, 0)), (0.12, (-60, 0, 0)), (0.3, tuck_knee), (0.72, tuck_knee),
                         (0.86, (-110, 0, 0)), (1.0, (0, 0, 0))],
            "RightKnee": [(0.0, (0, 0, 0)), (0.12, (-70, 0, 0)), (0.3, tuck_knee), (0.72, tuck_knee),
                          (0.86, (-80, 0, 0)), (1.0, (0, 0, 0))],
            "LeftAnkle": [(0.0, (0, 0, 0)), (0.86, (30, 0, 0)), (1.0, (0, 0, 0))],
            "RightAnkle": [(0.0, (0, 0, 0)), (0.86, (25, 0, 0)), (1.0, (0, 0, 0))],
            # the arms reach for the floor, then wrap the knees through the tumble
            "LeftShoulder": [(0.0, (0, 0, 0)), (0.12, (95, 0, 15)), (0.3, (80, 0, 25)), (0.72, (80, 0, 25)),
                             (0.86, (40, 0, 20)), (1.0, (0, 0, 0))],
            "RightShoulder": [(0.0, (0, 0, 0)), (0.12, (95, 0, -15)), (0.3, (80, 0, -25)), (0.72, (80, 0, -25)),
                              (0.86, (40, 0, -20)), (1.0, (0, 0, 0))],
            "LeftElbow": [(0.0, (0, 0, 0)), (0.12, (20, 0, 0)), (0.3, (95, 0, 0)), (0.72, (95, 0, 0)),
                          (0.86, (40, 0, 0)), (1.0, (0, 0, 0))],
            "RightElbow": [(0.0, (0, 0, 0)), (0.12, (20, 0, 0)), (0.3, (95, 0, 0)), (0.72, (95, 0, 0)),
                           (0.86, (40, 0, 0)), (1.0, (0, 0, 0))],
        },
    }
    # coming out of it the feet land ahead and stay where they land while the body, still going at
    # 14-17 studs/s, rolls up over them (the right first, then the left; the right steps on out)
    # and going into it they push off from where they stand as the body launches (the right first)
    keys["feet"] = {
        "Right": _pushed("Right", 0.42, ROLL_SPEED, 0.08)
        + _carried("Right", 0.42, ROLL_SPEED, 0.72, 0.86, 0.95, after=(0, 0.25, -0.35))[1:],
        "Left": _pushed("Left", 0.42, ROLL_SPEED, 0.12) + _carried("Left", 0.42, ROLL_SPEED, 0.82, 1.0, 0.6)[1:],
    }
    keys["knees"] = _knees()
    keys["leg_weight"] = {"Right": [(0.0, 1.0), (0.16, 1.0), (0.26, 0.0), (0.62, 0.0), (0.72, 1.0, "out"), (1.0, 1.0)],
                          "Left": [(0.0, 1.0), (0.2, 1.0), (0.3, 0.0), (0.7, 0.0), (0.82, 1.0, "out"), (1.0, 1.0)]}
    keys["root"][-1] = (1.0, (0, -0.12, 0), (-360, 0, 0))  # a little low, so the left leg reaches back
    # it owns the legs as a gait loop does (Config/Clips MOVE_BOTH), so the pose layer's stride never
    # takes them back at speed
    # Out: the gait loop takes over from here (ClipController fades the roll out as GaitController
    # brings the walk or the run in at Config/Clips GAIT_ENTRY, its feet where these are)
    clip = Move2("Body_Roll", 0.42, keys, markers=[("FootR", 0.42 * 0.72), ("Land", 0.42 * 0.82), ("Out", 0.42)],
                 regions=["leftArm", "rightArm", "waist", "gait"], tail=0.12, tail_speed=12)  # into the walk
    clip.travel = ROLL_SPEED
    return clip


# ------------------------------------------------------------------------------------------------
# the slide (Config/Movement Slide: 0.7 s from 30 studs/s down to 8, ending crouched): dropped onto the
# left hip, the right leg out in front, the left folded under it, the left hand trailing on the floor
# and the right arm up for balance; it comes up into the crouch

def slide():
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)),
                 (0.14, (0, 0, 0.2), (22, 0, -14), "out"),
                 (0.5, (0, 0, 0.25), (26, 0, -16)),
                 (0.78, (0, 0, 0.2), (20, 0, -12)),
                 (1.0, (0, -1.05, 0), (-8, 0, 0))],
        "ground": [(0.0, 0.0), (0.14, 1.0), (0.8, 1.0), (1.0, 0.0)],
        "waist": [(0.0, (0, 0, 0)), (0.14, (-14, 8, 4)), (0.78, (-12, 6, 4)), (1.0, (8, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.14, (-18, -6, -6)), (0.78, (-14, -4, -4)), (1.0, (0, 0, 0))],
        "fk": {
            "RightHip": [(0.0, (0, 0, 0)), (0.14, (78, 0, 4)), (0.78, (74, 0, 4)), (1.0, (40, 0, 0))],
            "RightKnee": [(0.0, (0, 0, 0)), (0.14, (-12, 0, 0)), (0.78, (-16, 0, 0)), (1.0, (-75, 0, 0))],
            "RightAnkle": [(0.0, (0, 0, 0)), (0.14, (-10, 0, 0)), (1.0, (35, 0, 0))],
            "LeftHip": [(0.0, (0, 0, 0)), (0.14, (30, -25, -30)), (0.78, (28, -25, -30)), (1.0, (10, 0, 0))],
            "LeftKnee": [(0.0, (0, 0, 0)), (0.14, (-115, 0, 0)), (0.78, (-110, 0, 0)), (1.0, (-75, 0, 0))],
            "LeftAnkle": [(0.0, (0, 0, 0)), (1.0, (30, 0, 0))],
            "LeftShoulder": [(0.0, (0, 0, 0)), (0.14, (-25, 0, 35)), (0.78, (-20, 0, 30)), (1.0, (10, 0, 10))],
            "LeftElbow": [(0.0, (0, 0, 0)), (0.14, (10, 0, 0)), (1.0, (15, 0, 0))],
            "RightShoulder": [(0.0, (0, 0, 0)), (0.14, (70, 0, -30)), (0.78, (60, 0, -25)), (1.0, (10, 0, -10))],
            "RightElbow": [(0.0, (0, 0, 0)), (0.14, (45, 0, 0)), (1.0, (15, 0, 0))],
        },
    }
    # rising out of it the right foot plants ahead and the body (still going 11-8 studs/s) comes up
    # over it while the left swings through to step on: at the end the feet are where the
    # crouch-walk's are 0.45 into its cycle (Config/Clips GAIT_ENTRY), so it picks up from there
    keys["feet"] = {
        "Right": _carried("Right", 0.7, SLIDE_SPEED, 0.8, 1.0, 0.51),
        "Left": [(0.0, tuple(_rest_ankle("Left"))), (0.84, tuple(_rest_ankle("Left") + Vector((0, 0.45, 0.3)))),
                 (1.0, tuple(_rest_ankle("Left") + Vector((0, 0.1, -1.6))))],
    }
    keys["knees"] = _knees()
    keys["leg_weight"] = {"Right": [(0.0, 0.0), (0.7, 0.0), (0.8, 1.0, "out"), (1.0, 1.0)],
                          "Left": [(0.0, 0.0), (0.8, 0.0), (0.9, 1.0), (1.0, 1.0)]}
    clip = Move2("Body_Slide", 0.7, keys, markers=[("Land", 0.7 * 0.14), ("Rise", 0.7 * 0.8), ("Out", 0.7)],
                 regions=["leftArm", "waist", "gait"], tail=0.12, tail_speed=7)  # into the crouch-walk
    clip.travel = SLIDE_SPEED
    clip.planted_from = 0.78  # before the rise the body slides on its hip: its feet ride with it
    return clip


# ------------------------------------------------------------------------------------------------
# being hit (Action3, faded in 0.06): the trunk and the legs only, so a weapon keeps its hold and the
# torso's jolt carries it; the feet stay where they stand unless the hit is heavy enough to step back

def _standing(side):
    """Where an ankle stands in game while the body stands still: the stock idle's feet (measured
    in a playtest: vault_clips.STAND), not the rig's rest, so a clip that holds the feet planted
    starts and ends on the spot they stand on (the rest was 0.25-0.4 studs off: the feet slid)."""
    return pos(FRAMES[side + "Foot"] @ A.c1(side + "Ankle")) + STAND[side]


def _planted(side, keys=None):
    ankle = _standing(side)
    return keys or [(0.0, tuple(ankle)), (1.0, tuple(ankle))]


def hit_light():
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.18, (0, -0.12, 0.12), (8, 6, -3), "out"),
                 (0.55, (0, -0.04, 0.04), (2, 2, -1)), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.16, (16, 10, -4), "out"), (0.5, (3, 2, 0)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.14, (18, -6, 4), "out"), (0.45, (4, -2, 0)), (1.0, (0, 0, 0))],
        "feet": {s: _planted(s) for s in LEGS},
        "knees": {s: [(0.0, (0, 0, -1)), (1.0, (0, 0, -1))] for s in LEGS},
    }
    return Move2("Body_HitLight", 0.35, keys, markers=[("Impact", 0.0)], priority="Action3",
                 joints=TRUNK_LEGS, regions=["waist", "stance"])


def hit_heavy():
    rest_r = _standing("Right")
    back = rest_r + Vector((0.1, 0, 1.1))
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.14, (0, -0.3, 0.35), (14, 10, -5), "out"),
                 (0.4, (0, -0.55, 0.7), (8, 6, -3)), (0.7, (0, -0.2, 0.3), (3, 2, 0)), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.12, (28, 14, -6), "out"), (0.45, (10, 6, -2)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.1, (26, -10, 6), "out"), (0.45, (6, -3, 0)), (1.0, (0, 0, 0))],
        "feet": {"Left": _planted("Left"),
                 "Right": [(0.0, tuple(rest_r)), (0.12, tuple(rest_r)), (0.24, tuple(rest_r + Vector((0.05, 0.5, 0.6)))),
                           (0.34, tuple(back)), (0.75, tuple(back)), (0.9, tuple(rest_r + Vector((0, 0.35, 0.5)))),
                           (1.0, tuple(rest_r))]},
        "knees": {s: [(0.0, (0, 0, -1)), (1.0, (0, 0, -1))] for s in LEGS},
    }
    return Move2("Body_HitHeavy", 0.7, keys, markers=[("Impact", 0.0), ("FootR", 0.7 * 0.34)],
                 priority="Action3", joints=TRUNK_LEGS, regions=["waist", "stance"])


# ------------------------------------------------------------------------------------------------
# the interactions (Action, faded 0.15): the feet stay planted, the hands reach for where the object's
# handle is when the character stands 2 studs in front of it, facing it. InteractController's IKControl
# then puts the hand on the real handle between Contact and Release, so the clip carries the body and
# the arm's line and the IK the last stud.

def _ankles():
    return {s: _planted(s) for s in LEGS}


def _knees():
    return {s: [(0.0, (0, 0, -1)), (1.0, (0, 0, -1))] for s in LEGS}


# Seconds a kneeling search or pack takes to stand back up after its hold (Config/Clips MOVE_TAIL): a clip
# that ended on its kneel dragged the stepped foot home along the floor as it faded out (0.6 studs, measured).
RISE = 0.35
HANDS_DOWN = {"Right": (1.3, -0.9, -0.3), "Left": (-1.3, -0.9, -0.3)}


def _then_rise(keys, hold):
    """`keys` (spanning the hold) squeezed into its first `hold` seconds, then up over RISE: the trunk
    rises, the hands come down, and each foot off its standing spot is lifted back onto it, the back one
    first, the front one after."""
    k = hold / (hold + RISE)

    def scaled(track):
        return [(u * k, *rest) for u, *rest in track]

    out = {name: ({s: scaled(t) for s, t in value.items()} if isinstance(value, dict) else scaled(value))
           for name, value in keys.items()}

    def at(f):
        return k + (1.0 - k) * f

    out["root"] = out["root"] + [(at(0.45), (0, -0.55, 0.05), (-8, 0, 0)), (1.0, (0, 0, 0), (0, 0, 0))]
    out["waist"] = out["waist"] + [(at(0.5), (-6, 0, 0)), (1.0, (0, 0, 0))]
    out["neck"] = out["neck"] + [(at(0.5), (-8, 0, 0)), (1.0, (0, 0, 0))]
    for side in LEGS:
        # a knee that was down on the floor turns forward again as the hip comes up
        out["knees"][side] = out["knees"][side] + [(at(0.3), (0, 0, -1)), (1.0, (0, 0, -1))]
        out["hands"][side] = out["hands"][side] + [(at(0.7), HANDS_DOWN[side])]
        out["arm_weight"][side] = out["arm_weight"][side] + [(at(0.3), 1.0), (at(0.75), 0.0), (1.0, 0.0)]
    stepped = []
    for side, track in out["feet"].items():
        home, last = _standing(side), Vector(track[-1][1])
        if (last - home).length > 0.01:
            stepped.append((last.z, side, last, home))
    # the foot further back (+Z) comes up first; each step is lifted clear of the floor
    windows = [(0.15, 0.6), (0.5, 0.92)] if len(stepped) > 1 else [(0.3, 0.85)]
    for (_, side, last, home), (a, b) in zip(sorted(stepped, reverse=True), windows):
        over = (last + home) / 2 + Vector((0, 0.3, 0))
        out["feet"][side] = out["feet"][side] + [(at(a), tuple(last)), (at((a + b) / 2), tuple(over)),
                                                   (at(b), tuple(home)), (1.0, tuple(home))]
    return out


def search_mid():
    """Drawers, cupboards, shelves at waist height: lean in, both hands into it, rummage, take."""
    reach_r, reach_l = (0.55, -0.9, -2.15), (-0.45, -0.95, -2.2)
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.2, (0, -0.25, -0.15), (-14, 0, 0)), (0.5, (0, -0.3, -0.2), (-16, 4, 0)),
                 (0.75, (0, -0.28, -0.2), (-15, -4, 0)), (1.0, (0, -0.2, -0.1), (-10, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.2, (-12, 0, 0)), (0.6, (-14, 6, 0)), (0.85, (-12, -5, 0)), (1.0, (-8, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.2, (-18, 0, 0)), (1.0, (-14, 0, 0))],
        "feet": _ankles(), "knees": _knees(),
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (0.22, reach_r), (0.45, (0.35, -1.0, -2.35)),
                            (0.65, (0.6, -0.85, -2.25)), (0.85, (0.45, -0.95, -2.3)), (1.0, (0.9, -0.6, -1.3))],
                  "Left": [(0.0, (-1.3, -0.9, -0.3)), (0.28, reach_l), (0.5, (-0.25, -0.9, -2.3)),
                           (0.7, (-0.55, -1.0, -2.2)), (1.0, (-0.6, -0.9, -1.8))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (1.0, (1, -1, 0.3))], "Left": [(0.0, (-1, -1, 0.3)), (1.0, (-1, -1, 0.3))]},
        "arm_weight": {s: [(0.0, 0.0), (0.12, 1.0), (1.0, 1.0)] for s in LEGS},
    }
    return Move2("Body_SearchMid", 1.0, keys, markers=[("Contact", 0.22), ("Grab", 0.85)], priority="Action")


def search_low():
    """Boxes and low cupboards: drop to a crouch, open it with both hands, dig, take, stand up."""
    lr, ll = _standing("Right"), _standing("Left")
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.25, (0, -1.5, 0.15), (-24, 0, 0)), (0.6, (0, -1.6, 0.1), (-26, 5, 0)),
                 (0.85, (0, -1.55, 0.1), (-24, -4, 0)), (1.0, (0, -1.45, 0.1), (-20, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.25, (-14, 0, 0)), (0.6, (-16, 6, 0)), (1.0, (-12, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.25, (-22, 0, 0)), (1.0, (-18, 0, 0))],
        "feet": {"Right": [(0.0, tuple(lr)), (1.0, tuple(lr))],
                 "Left": [(0.0, tuple(ll)), (0.12, tuple(ll + Vector((0, 0.3, 0.3)))), (0.25, tuple(ll + Vector((0, 0, 0.6)))),
                          (1.0, tuple(ll + Vector((0, 0, 0.6))))]},
        "knees": _knees(),
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (0.3, (0.6, -2.35, -2.0)), (0.55, (0.3, -2.55, -2.1)),
                            (0.85, (0.45, -2.45, -2.05)), (1.0, (0.8, -2.0, -1.4))],
                  "Left": [(0.0, (-1.3, -0.9, -0.3)), (0.32, (-0.6, -2.35, -2.0)), (0.6, (-0.3, -2.5, -2.15)),
                           (1.0, (-0.6, -2.3, -1.7))]},
        "elbows": {"Right": [(0.0, (1, -0.5, 0.5)), (1.0, (1, -0.5, 0.5))], "Left": [(0.0, (-1, -0.5, 0.5)), (1.0, (-1, -0.5, 0.5))]},
        "arm_weight": {s: [(0.0, 0.0), (0.15, 1.0), (1.0, 1.0)] for s in LEGS},
    }
    return Move2("Body_SearchLow", 1.0 + RISE, _then_rise(keys, 1.0), markers=[("Contact", 0.3), ("Grab", 0.85)],
                 priority="Action")


def search_pull():
    """Fridges, wardrobes and cabinets: the right hand takes the handle and swings the door open, stepping
    back with it, then the left reaches in."""
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.18, (0, -0.1, -0.15), (-8, -6, 0)), (0.42, (0, -0.12, 0.25), (-4, 10, 0)),
                 (0.7, (0, -0.25, -0.15), (-14, 6, 0)), (1.0, (0, -0.15, 0), (-8, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.18, (-6, -8, 0)), (0.42, (0, 18, 0)), (0.7, (-10, 8, 0)), (1.0, (-6, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.2, (-8, 0, 0)), (0.7, (-14, -8, 0)), (1.0, (-8, 0, 0))],
        "feet": _ankles(), "knees": _knees(),
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (0.18, (0.75, 0.05, -2.0)), (0.42, (1.7, 0.05, -0.9)),
                            (0.6, (1.7, 0.0, -0.95)), (0.8, (1.5, -0.2, -1.0)), (1.0, (1.3, -0.6, -0.6))],
                  "Left": [(0.0, (-1.3, -0.9, -0.3)), (0.45, (-1.1, -0.7, -0.6)), (0.68, (-0.2, -0.3, -2.3)),
                           (0.85, (-0.35, -0.4, -2.2)), (1.0, (-0.8, -0.7, -1.2))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.2)), (1.0, (1, -1, 0.2))], "Left": [(0.0, (-1, -1, 0.2)), (1.0, (-1, -1, 0.2))]},
        "arm_weight": {"Right": [(0.0, 0.0), (0.1, 1.0), (1.0, 1.0)], "Left": [(0.0, 0.0), (0.4, 0.2), (0.6, 1.0), (1.0, 1.0)]},
    }
    return Move2("Body_SearchPull", 1.0, keys, markers=[("Contact", 0.18), ("Release", 0.6), ("Grab", 0.85)],
                 priority="Action")


# Seconds a pickup takes to get down to the drop and close the hand on it (Config/Interact MARKS Pickup:
# the item leaves the ground at its Grab, 0.27 s, as it did before the dip); the rise follows (RISE).
PICKUP_DOWN = 0.4
PICKUP_GRAB = 0.27


def pickup():
    """Picking up a drop: a quick dip onto the right knee (the open-pack stance), the left foot forward, the
    right hand down to it and closing at the Grab, then up. A squat on both flat feet couldn't get there:
    the back of the bent shin went 0.26 under the floor, and lifting it clear left the hand 1.1 studs
    over the drop (measured in a playtest)."""
    rr, ll = _standing("Right"), _standing("Left")
    grab = PICKUP_GRAB / PICKUP_DOWN
    keys = {
        # a deep lean over the knee: the pelvis stops where the right knee meets the floor, so the trunk takes
        # the hand down to the drop (1.0 over the floor; the hand IK closes the rest)
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.55, (0, -1.65, 0.3), (-40, 0, 0)), (1.0, (0, -1.6, 0.3), (-36, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.55, (-35, -6, 0)), (1.0, (-29, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.5, (-25, 0, 0)), (1.0, (-20, 0, 0))],
        # the front foot is down just before the hip bottoms out (as in the pack), 0.55 ahead: further, the
        # floor lift ran away on the front shin and held the hips 0.5 over the kneel
        "feet": {"Left": [(0.0, tuple(ll)), (0.18, tuple(ll + Vector((0, 0.3, -0.35)))), (0.45, tuple(ll + Vector((0, 0, -0.55)))),
                          (1.0, tuple(ll + Vector((0, 0, -0.55))))],
                 "Right": [(0.0, tuple(rr)), (0.55, tuple(rr + Vector((0, 0.35, 0.9)))), (1.0, tuple(rr + Vector((0, 0.35, 0.9))))]},
        "knees": {"Left": [(0.0, (0, 0, -1)), (1.0, (0, 0, -1))], "Right": [(0.0, (0, 0, -1)), (0.55, (0, -1, -0.4)), (1.0, (0, -1, -0.4))]},
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (grab, (0.15, -2.6, -1.45)), (0.85, (0.2, -2.45, -1.4)),
                            (1.0, (0.45, -2.0, -1.1))],
                  "Left": [(0.0, (-1.3, -0.9, -0.3)), (0.55, (-0.85, -2.15, -1.3)), (1.0, (-0.85, -2.15, -1.3))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (1.0, (1, -1, 0.3))], "Left": [(0.0, (-1, -1, 0.3)), (1.0, (-1, -1, 0.3))]},
        "arm_weight": {"Right": [(0.0, 0.0), (0.12, 1.0), (1.0, 1.0)], "Left": [(0.0, 0.0), (0.3, 1.0), (1.0, 1.0)]},
    }
    return Move2("Body_Pickup", PICKUP_DOWN + RISE, _then_rise(keys, PICKUP_DOWN), markers=[("Grab", PICKUP_GRAB)],
                 priority="Action")


def open_pack():
    """A dead player's pack (hold 0.6 s): down on the right knee, the left hand holds it, the right pulls the
    zip across, then up."""
    rr, ll = _standing("Right"), _standing("Left")
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.3, (0, -1.7, 0.3), (-18, 0, 0)), (1.0, (0, -1.75, 0.3), (-20, 4, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.3, (-16, 0, 0)), (0.6, (-18, -8, 0)), (1.0, (-16, 6, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.3, (-25, 0, 0)), (1.0, (-25, 0, 0))],
        # the front foot is down (0.25) just before the hip bottoms out (0.3): landing both at once
        # pushed the left shin through the floor for half a frame
        # 0.55 ahead, not further: with the foot 0.8 ahead the floor lift ran away on the front shin and
        # held the hips 1.45 over the kneel
        "feet": {"Left": [(0.0, tuple(ll)), (0.12, tuple(ll + Vector((0, 0.3, -0.3)))), (0.25, tuple(ll + Vector((0, 0, -0.55)))),
                          (1.0, tuple(ll + Vector((0, 0, -0.55))))],
                 "Right": [(0.0, tuple(rr)), (0.3, tuple(rr + Vector((0, 0.35, 0.9)))), (1.0, tuple(rr + Vector((0, 0.35, 0.9))))]},
        "knees": {"Left": [(0.0, (0, 0, -1)), (1.0, (0, 0, -1))], "Right": [(0.0, (0, 0, -1)), (0.3, (0, -1, -0.4)), (1.0, (0, -1, -0.4))]},
        "hands": {"Left": [(0.0, (-1.3, -0.9, -0.3)), (0.35, (-0.45, -2.75, -2.0)), (1.0, (-0.45, -2.75, -2.0))],
                  "Right": [(0.0, (1.3, -0.9, -0.3)), (0.38, (0.55, -2.6, -2.05)), (0.45, (0.5, -2.6, -2.05)),
                            (0.85, (-0.55, -2.6, -2.1)), (1.0, (-0.4, -2.5, -1.9))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (1.0, (1, -1, 0.3))], "Left": [(0.0, (-1, -1, 0.3)), (1.0, (-1, -1, 0.3))]},
        "arm_weight": {s: [(0.0, 0.0), (0.15, 1.0), (1.0, 1.0)] for s in LEGS},
    }
    return Move2("Body_OpenPack", 0.6 + RISE, _then_rise(keys, 0.6),
                 markers=[("Contact", 0.6 * 0.45), ("Release", 0.6 * 0.85)], priority="Action")


def door(opening):
    """A door or a gate (hinged, swung through about 85 degrees in 0.7 s): the right hand takes the handle
    and walks it through the arc. Opening (pushing) shoves it away with a step in; closing (pulling) draws
    it to with a step back. The stepped foot comes home before the end: ending on the step, the fade-out
    dragged it 0.6 along the ground (measured in a playtest)."""
    rr = _standing("Right")
    step = Vector((0.1, 0, -0.7)) if opening else Vector((0.1, 0, 0.6))
    grip, through = (0.65, -0.15, -1.9), ((0.9, -0.1, -2.9) if opening else (1.1, -0.15, -0.9))
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.25, (0, -0.1, -0.1), (-6, -6, 0)),
                 (0.6, (0, -0.12, step.z * 0.6), (-8 if opening else 2, 8, 0)), (0.72, (0, -0.08, step.z * 0.5), (-3, 4, 0)),
                 (0.95, (0, 0, 0), (0, 0, 0)), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.25, (-4, -10, 0)), (0.6, (-6, 14, 0)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.25, (-6, 0, 0)), (1.0, (0, 0, 0))],
        "feet": {"Left": _planted("Left"),
                 "Right": [(0.0, tuple(rr)), (0.3, tuple(rr)), (0.45, tuple(rr + step * 0.5 + Vector((0, 0.35, 0)))),
                           (0.6, tuple(rr + step)), (0.72, tuple(rr + step)), (0.84, tuple(rr + step * 0.5 + Vector((0, 0.3, 0)))),
                           (0.95, tuple(rr)), (1.0, tuple(rr))]},
        "knees": _knees(),
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (0.25, grip), (0.65, through), (0.85, through), (1.0, (1.3, -0.9, -0.4))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (1.0, (1, -1, 0.3))]},
        "arm_weight": {"Right": [(0.0, 0.0), (0.12, 1.0), (0.8, 1.0), (1.0, 0.0)]},
    }
    name = "Body_DoorOpen" if opening else "Body_DoorClose"
    return Move2(name, 0.7, keys, markers=[("Contact", 0.7 * 0.25), ("Release", 0.7 * 0.78)], priority="Action")


# ------------------------------------------------------------------------------------------------
# a house's front door, a steel garage leaf, a body (docs/references/slice/animation-video-notes.md,
# "Doors, garage leaves and bodies"). The body stands 2 studs out from the leaf, faced square to it, as
# at a gate. A front door has a lever at 1 m (2.83 studs over the floor): the hand takes it, presses it
# down (the leaf gives only then), and the weight goes into the push or back out of the pull, the other
# hand on the panel (TLOU2). A garage leaf is steel and drags: both hands, the legs set before it gives,
# then walked (TLOU2's heavy door; the post-Soviet garages in the notes). A body is gone through from a
# deep lunge beside it, one hand rolling its shoulder, the other patting down and into a pocket (RDR2).

LEVER = (0.6, -0.36, -1.8)  # the lever, 0.6 right of the middle (as a gate's handle), 2.83 over the floor


def _walk_home(feet, a, b, lift=0.3):
    """Each stepped foot (its last key off its standing spot) lifted back home between u = a and b, the
    one further back first."""
    stepped = [(Vector(track[-1][1]), side) for side, track in feet.items()
               if (Vector(track[-1][1]) - _standing(side)).length > 0.01]
    stepped.sort(key=lambda s: -s[0].z)
    span = (b - a) / max(1, len(stepped))
    for k, (last, side) in enumerate(stepped):
        home, s, e = _standing(side), a + span * k, a + span * (k + 1)
        over = (last + home) / 2 + Vector((0, lift, 0))
        feet[side] = feet[side] + [(s, tuple(last)), ((s + e) / 2, tuple(over)), (e, tuple(home)), (1.0, tuple(home))]
    return feet


def house_door(pushing):
    """A front door by its lever: take it (Contact), press it down (Unlatch: the leaf gives), then push it
    away with a step in and the left palm on the panel, or pull it out of the way with a step back and to
    the right, the left hand sending it on. The hand lets go as the leaf swings out of reach."""
    rr, ll = _standing("Right"), _standing("Left")
    pressed = (LEVER[0], LEVER[1] - 0.14, LEVER[2] - 0.02)
    if pushing:
        step, ride = Vector((0.05, 0, -0.75)), (0.45, -0.45, -2.55)
        body, turn = (0, -0.15, -0.45), (-11, 8, 0)
        left = [(0.0, (-1.3, -0.9, -0.3)), (0.4, (-0.9, -0.5, -1.2)), (0.5, (-0.2, 0.05, -2.15)),
                (0.66, (-0.05, 0.0, -2.4)), (0.8, (-0.9, -0.6, -1.0)), (1.0, (-1.3, -0.9, -0.3))]
        left_w = [(0.0, 0.0), (0.38, 0.0), (0.5, 1.0), (0.68, 1.0), (0.86, 0.0), (1.0, 0.0)]
    else:
        # out of the leaf's way: it swings toward the body round a hinge 3.2 to the lever's left, so
        # both feet go back and to the right of its arc
        step, ride = Vector((0.85, 0, 0.6)), (0.2, -0.42, -1.25)
        body, turn = (0.45, -0.12, 0.4), (5, 12, 0)
        left = [(0.0, (-1.3, -0.9, -0.3)), (0.5, (-0.9, -0.6, -1.0)), (0.62, (-0.45, -0.2, -0.95)),
                (0.74, (-0.85, -0.2, -1.2)), (0.86, (-1.0, -0.7, -0.8)), (1.0, (-1.3, -0.9, -0.3))]
        left_w = [(0.0, 0.0), (0.5, 0.0), (0.62, 1.0), (0.76, 1.0), (0.9, 0.0), (1.0, 0.0)]
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.18, (0, -0.05, -0.05), (-4, -5, 0)),
                 (0.3, (0, -0.12, -0.08), (-6, -6, 0)), (0.56, body, turn, "out"),
                 (0.7, tuple(v * 0.7 for v in body), tuple(v * 0.5 for v in turn)), (0.95, (0, 0, 0), (0, 0, 0)),
                 (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.18, (-3, -9, 0)), (0.3, (-6, -7, 0)), (0.56, (-8 if pushing else 2, 12, 0)),
                  (0.8, (-2, 4, 0)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.14, (-10, -8, 0)), (0.32, (-8, -6, 0)), (0.6, (-2, 6, 0)), (1.0, (0, 0, 0))],
        "feet": _walk_home({"Left": _planted("Left") if pushing else
                            [(0.0, tuple(ll)), (0.48, tuple(ll)), (0.56, tuple(ll + Vector((0.25, 0.35, 0.35)))),
                             (0.64, tuple(ll + Vector((0.5, 0, 0.7))))],
                            "Right": [(0.0, tuple(rr)), (0.34, tuple(rr)),
                                      (0.45, tuple(rr + step * 0.5 + Vector((0, 0.35, 0)))), (0.56, tuple(rr + step))]},
                           0.72, 0.94),
        "knees": _knees(),
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (0.18, LEVER), (0.3, pressed), (0.58, ride), (0.62, ride),
                            (0.8, (1.2, -0.7, -0.6)), (1.0, (1.3, -0.9, -0.3))],
                  "Left": left},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (1.0, (1, -1, 0.3))], "Left": [(0.0, (-1, -1, 0.3)), (1.0, (-1, -1, 0.3))]},
        "arm_weight": {"Right": [(0.0, 0.0), (0.1, 1.0), (0.7, 1.0), (0.92, 0.0), (1.0, 0.0)], "Left": left_w},
    }
    name = "Body_HouseDoorPush" if pushing else "Body_HouseDoorPull"
    markers = [("Contact", 0.18), ("Unlatch", 0.3), ("FootR", 0.56), ("Release", 0.62)]
    return Move2(name, 1.0, keys, markers=markers + ([] if pushing else [("FootL", 0.64)]),
                 priority="Action")


GARAGE_PUSH, GARAGE_PULL = 1.3, 1.5


def garage_push():
    """A steel garage leaf driven away: both palms flat on it at chest height, the legs set and the
    shoulders lean in until it gives (Give), two steps behind it, a last shove with the arms out
    (Release), then up and back."""
    d, rr, ll = GARAGE_PUSH, _standing("Right"), _standing("Left")
    lf, rf = ll + Vector((0.05, 0, -0.55)), rr + Vector((0, 0, -0.7))
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.14, (0, -0.15, 0.05), (-4, 0, 0)), (0.25, (0, -0.25, -0.1), (-10, 0, 0)),
                 (0.4, (0, -0.3, -0.25), (-20, 0, 0), "in"), (0.56, (0, -0.25, -0.5), (-18, -3, 0)),
                 (0.7, (0, -0.22, -0.75), (-16, 3, 0)), (0.76, (0, -0.15, -0.8), (-10, 0, 0), "out"),
                 (0.9, (0, -0.05, -0.35), (-3, 0, 0)), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.25, (-6, 0, 0)), (0.4, (-10, 0, 0)), (0.56, (-8, 6, 0)), (0.7, (-8, -6, 0)),
                  (0.76, (-4, 0, 0)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.2, (-6, 0, 0)), (0.4, (8, 0, 0)), (0.76, (4, 0, 0)), (1.0, (0, 0, 0))],
        "feet": _walk_home({"Left": [(0.0, tuple(ll)), (0.42, tuple(ll)), (0.48, tuple((ll + lf) / 2 + Vector((0, 0.3, 0)))),
                                     (0.54, tuple(lf))],
                            "Right": [(0.0, tuple(rr)), (0.56, tuple(rr)), (0.62, tuple((rr + rf) / 2 + Vector((0, 0.3, 0)))),
                                      (0.68, tuple(rf))]},
                           0.8, 0.98),
        "knees": _knees(),
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (0.25, (0.45, 0.0, -1.85)), (0.4, (0.45, 0.0, -2.05)),
                            (0.7, (0.45, 0.0, -2.6)), (0.76, (0.45, 0.05, -2.95)), (0.88, (1.0, -0.6, -1.0)),
                            (1.0, (1.3, -0.9, -0.3))],
                  "Left": [(0.0, (-1.3, -0.9, -0.3)), (0.25, (-0.45, 0.05, -1.85)), (0.4, (-0.45, 0.05, -2.05)),
                           (0.7, (-0.45, 0.05, -2.6)), (0.76, (-0.45, 0.1, -2.95)), (0.88, (-1.0, -0.6, -1.0)),
                           (1.0, (-1.3, -0.9, -0.3))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.2)), (1.0, (1, -1, 0.2))], "Left": [(0.0, (-1, -1, 0.2)), (1.0, (-1, -1, 0.2))]},
        "arm_weight": {s: [(0.0, 0.0), (0.12, 1.0), (0.8, 1.0), (0.96, 0.0), (1.0, 0.0)] for s in LEGS},
    }
    return Move2("Body_GaragePush", d, keys, markers=[("Contact", d * 0.25), ("Give", d * 0.4), ("FootL", d * 0.54),
                                                     ("FootR", d * 0.68), ("Release", d * 0.76)], priority="Action")


def garage_pull():
    """A steel garage leaf heaved open toward the body: both hands round its free edge (to the body's
    left, its hinge off to the right), the legs set and the weight back until it gives (Give), then
    walked back and to the left as the edge comes round, the left hand letting go as it swings past and
    the right carrying it on until it lets go (Release)."""
    d, rr, ll = GARAGE_PULL, _standing("Right"), _standing("Left")
    back = Vector((-0.35, 0, 0.8))
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.2, (0, -0.1, -0.1), (-8, 4, 0)), (0.38, (0, -0.3, -0.05), (6, 6, 0), "in"),
                 (0.55, (-0.15, -0.28, 0.3), (8, 8, 0)), (0.75, (-0.35, -0.25, 0.8), (8, 10, 0)),
                 (0.82, (-0.35, -0.15, 0.8), (0, 4, 0), "out"), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.2, (-6, -10, 0)), (0.38, (4, -8, 0)), (0.75, (6, 4, 0)), (0.85, (-2, -6, 0)),
                  (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.18, (-8, -10, 0)), (0.4, (-4, -6, 0)), (0.8, (-2, -10, 0)), (1.0, (0, 0, 0))],
        "feet": _walk_home({"Left": [(0.0, tuple(ll)), (0.4, tuple(ll)), (0.47, tuple(ll + back * 0.5 + Vector((0, 0.3, 0)))),
                                     (0.54, tuple(ll + back))],
                            "Right": [(0.0, tuple(rr)), (0.58, tuple(rr)), (0.65, tuple(rr + back * 0.5 + Vector((0, 0.3, 0)))),
                                      (0.72, tuple(rr + back))]},
                           0.84, 0.99),
        "knees": _knees(),
        "hands": {"Right": [(0.0, (1.3, -0.9, -0.3)), (0.2, (0.0, -0.25, -1.8)), (0.38, (0.02, -0.28, -1.75)),
                            (0.55, (0.07, -0.28, -1.28)), (0.78, (0.36, -0.25, -0.65)), (0.86, (1.0, -0.6, -0.3)),
                            (1.0, (1.3, -0.9, -0.3))],
                  "Left": [(0.0, (-1.3, -0.9, -0.3)), (0.22, (-0.05, -0.75, -1.8)), (0.38, (-0.02, -0.78, -1.75)),
                           (0.45, (0.0, -0.78, -1.6)), (0.62, (-0.8, -0.8, -0.6)), (1.0, (-1.3, -0.9, -0.3))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.2)), (1.0, (1, -1, 0.2))], "Left": [(0.0, (-1, -1, 0.2)), (1.0, (-1, -1, 0.2))]},
        "arm_weight": {"Right": [(0.0, 0.0), (0.12, 1.0), (0.82, 1.0), (0.95, 0.0), (1.0, 0.0)],
                       "Left": [(0.0, 0.0), (0.14, 1.0), (0.42, 1.0), (0.6, 0.0), (1.0, 0.0)]},
    }
    return Move2("Body_GaragePull", d, keys, markers=[("Contact", d * 0.2), ("Give", d * 0.38), ("FootL", d * 0.54),
                                                     ("FootR", d * 0.72), ("Release", d * 0.8)], priority="Action")


def loot_body():
    """A body lying across in front (its chest 0.7 over the floor, 1.5 ahead): down on the right knee (the
    pickup's stance), the left foot forward by its shoulder; the left hand takes the collar and rolls the
    shoulder up (Contact), the right pats down the chest and digs into the hip pocket, and takes (Grab).
    Then up (RISE). Hold 1 s, as a search."""
    rr, ll = _standing("Right"), _standing("Left")
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.25, (0, -1.65, 0.3), (-40, 0, 0)), (0.45, (0, -1.65, 0.3), (-42, 0, 0)),
                 (0.7, (0, -1.65, 0.3), (-40, 0, 0)), (1.0, (0, -1.6, 0.3), (-36, 0, 0))],
        # the twist from the collar to the pocket is the trunk's: a pelvis turned over the kneeling legs
        # drives the front shin into the floor
        "waist": [(0.0, (0, 0, 0)), (0.25, (-30, -8, 0)), (0.45, (-32, -12, 0)), (0.7, (-30, 16, 0)), (1.0, (-26, 8, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.25, (-22, 0, 0)), (0.5, (-24, -6, 0)), (0.75, (-24, 8, 0)), (1.0, (-20, 0, 0))],
        "feet": {"Left": [(0.0, tuple(ll)), (0.1, tuple(ll + Vector((0, 0.3, -0.3)))), (0.22, tuple(ll + Vector((0, 0, -0.55)))),
                          (1.0, tuple(ll + Vector((0, 0, -0.55))))],
                 "Right": [(0.0, tuple(rr)), (0.25, tuple(rr + Vector((0, 0.35, 0.9)))), (1.0, tuple(rr + Vector((0, 0.35, 0.9))))]},
        "knees": {"Left": [(0.0, (0, 0, -1)), (1.0, (0, 0, -1))], "Right": [(0.0, (0, 0, -1)), (0.25, (0, -1, -0.4)),
                                                                            (1.0, (0, -1, -0.4))]},
        "hands": {"Left": [(0.0, (-1.3, -0.9, -0.3)), (0.25, (-0.5, -2.5, -1.5)), (0.4, (-0.45, -2.2, -1.38)),
                           (0.75, (-0.45, -2.25, -1.4)), (0.85, (-0.5, -2.5, -1.5)), (1.0, (-0.75, -2.2, -1.4))],
                  "Right": [(0.0, (1.3, -0.9, -0.3)), (0.38, (0.1, -2.5, -1.6)), (0.46, (0.1, -2.36, -1.6)),
                            (0.52, (0.15, -2.52, -1.55)), (0.62, (0.45, -2.58, -1.25)), (0.7, (0.4, -2.66, -1.3)),
                            (0.78, (0.5, -2.62, -1.2)), (0.85, (0.48, -2.6, -1.22)), (1.0, (0.75, -2.1, -1.05))]},
        "elbows": {"Right": [(0.0, (1, -0.6, 0.4)), (1.0, (1, -0.6, 0.4))], "Left": [(0.0, (-1, -0.6, 0.4)), (1.0, (-1, -0.6, 0.4))]},
        "arm_weight": {"Left": [(0.0, 0.0), (0.15, 1.0), (1.0, 1.0)], "Right": [(0.0, 0.0), (0.2, 1.0), (1.0, 1.0)]},
    }
    return Move2("Body_LootBody", 1.0 + RISE, _then_rise(keys, 1.0), markers=[("Contact", 0.25), ("Grab", 0.85)],
                 priority="Action")


# ------------------------------------------------------------------------------------------------
# the enemies' melee (MELEE AND ENEMY ATTACK TIMING): opening pose, tell, hit live 3 frames, end pose,
# return. Played on the server on the NPC's own Animator from the tell (TellAt), at speed 1, so HitStart
# lands on Config/Melee TELLS' windup. The scavengers' machete is a Tool in the right hand (the grip on
# the RightGripAttachment), the ferals claw with both hands.

def _attack_markers(hit, end_pose):
    return [("WindupStart", 0.0), ("HitStart", hit), ("HitEnd", hit + HIT_FRAMES / 60), ("RecoverEnd", end_pose)]


def npc_cut():
    """The light cut: the blade drawn back high over the right shoulder (the shoulders turned away, the
    weight on the back foot), held, then a diagonal cut down across to the left hip, stepping in."""
    d, hit = 1.0, MELEE["Config/Melee TELLS windup"]
    rr, ll = pos(FRAMES["RightFoot"] @ A.c1("RightAnkle")), pos(FRAMES["LeftFoot"] @ A.c1("LeftAnkle"))
    u_hit = hit / d
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.15, (0, -0.25, 0.25), (6, 20, 0)), (0.38, (0, -0.3, 0.35), (8, 28, 0)),
                 (u_hit, (0, -0.55, -0.35), (-14, -10, 0), "in"), (0.52, (0, -0.6, -0.5), (-18, -22, 0), "out"),
                 (0.72, (0, -0.55, -0.45), (-16, -20, 0)), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.15, (-4, 22, 4)), (0.38, (-6, 34, 6)), (u_hit, (-10, -14, 0), "in"),
                  (0.52, (-14, -30, -4), "out"), (0.72, (-12, -26, -4)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.15, (0, -18, 0)), (0.38, (4, -28, 0)), (u_hit, (-4, 10, 0)), (0.72, (-6, 22, 0)),
                 (1.0, (0, 0, 0))],
        "feet": {"Right": [(0.0, tuple(rr)), (0.15, tuple(rr + Vector((0.1, 0, 0.5)))), (1.0, tuple(rr + Vector((0.1, 0, 0.5))))],
                 "Left": [(0.0, tuple(ll)), (0.38, tuple(ll)), (0.42, tuple(ll + Vector((0, 0.4, -0.5)))),
                          (u_hit, tuple(ll + Vector((0, 0, -0.9)))), (0.8, tuple(ll + Vector((0, 0, -0.9)))), (1.0, tuple(ll))]},
        "knees": _knees(),
        "hands_space": "ut",
        "hands": {"Right": [(0.0, (1.45, -1.6, 0.1)), (0.15, (1.6, 1.4, 0.9)), (0.38, (1.5, 1.8, 1.1)),
                            (u_hit, (0.7, -0.2, -2.1), "in"), (0.52, (-0.9, -1.4, -1.5), "out"),
                            (0.72, (-1.0, -1.5, -1.3)), (1.0, (1.45, -1.6, 0.1))],
                  "Left": [(0.0, (-1.45, -1.6, 0.1)), (0.15, (-0.8, 0.0, -1.4)), (0.38, (-0.7, 0.2, -1.6)),
                           (u_hit, (-1.4, -0.8, 0.2)), (0.72, (-1.5, -1.0, 0.4)), (1.0, (-1.45, -1.6, 0.1))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (0.38, (1, 0.2, 1)), (u_hit, (1, -1, 0)), (1.0, (1, -1, 0.3))],
                   "Left": [(0.0, (-1, -1, 0.3)), (1.0, (-1, -1, 0.3))]},
        "arm_weight": {s: [(0.0, 0.0), (0.08, 1.0), (0.9, 1.0), (1.0, 0.0)] for s in LEGS},
    }
    return Move2("Npc_Cut", d, keys, markers=_attack_markers(hit, 0.72), priority="Action2")


def npc_heavy():
    """The heavy blow (red tell, goes through a guard): both hands on the grip raised straight overhead, the
    back arched and the lead foot lifted, held long, then brought straight down with the whole body;
    a long end pose bent over the blade (0.5 s, the sheet's heavy recovery)."""
    d, hit = 1.5, MELEE["heavyWindup"]
    rr, ll = pos(FRAMES["RightFoot"] @ A.c1("RightAnkle")), pos(FRAMES["LeftFoot"] @ A.c1("LeftAnkle"))
    u_hit, u_end = hit / d, (hit + HIT_FRAMES / 60 + 0.5) / d
    over = (0.2, 2.6, 0.7)
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.2, (0, 0.1, 0.45), (14, 6, 0)), (0.42, (0, 0.15, 0.5), (16, 6, 0)),
                 (u_hit, (0, -0.9, -0.6), (-30, 0, 0), "in"), (u_hit + 0.06, (0, -1.0, -0.7), (-34, 0, 0), "out"),
                 (u_end, (0, -0.9, -0.65), (-30, 0, 0)), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.2, (14, 4, 0)), (0.42, (18, 4, 0)), (u_hit, (-24, 0, 0), "in"),
                  (u_end, (-22, 0, 0)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.2, (-14, 0, 0)), (0.42, (-16, 0, 0)), (u_hit, (10, 0, 0)), (u_end, (14, 0, 0)),
                 (1.0, (0, 0, 0))],
        "feet": {"Right": [(0.0, tuple(rr)), (0.2, tuple(rr + Vector((0.1, 0, 0.7)))), (1.0, tuple(rr + Vector((0.1, 0, 0.7))))],
                 "Left": [(0.0, tuple(ll)), (0.2, tuple(ll + Vector((0, 0.5, -0.2)))), (0.42, tuple(ll + Vector((0, 0.55, -0.3)))),
                          (u_hit, tuple(ll + Vector((0, 0, -1.1)))), (u_end, tuple(ll + Vector((0, 0, -1.1)))), (1.0, tuple(ll))]},
        "knees": _knees(),
        "hands_space": "ut",
        "hands": {"Right": [(0.0, (1.45, -1.6, 0.1)), (0.2, over), (0.42, (0.2, 2.75, 0.8)), (u_hit, (0.15, -0.6, -2.4), "in"),
                            (u_end, (0.15, -1.2, -2.0)), (1.0, (1.45, -1.6, 0.1))],
                  "Left": [(0.0, (-1.45, -1.6, 0.1)), (0.2, (-0.1, 2.45, 0.65)), (0.42, (-0.1, 2.6, 0.75)),
                           (u_hit, (-0.15, -0.75, -2.25), "in"), (u_end, (-0.15, -1.35, -1.85)), (1.0, (-1.45, -1.6, 0.1))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (0.2, (1, 0, 0.6)), (u_hit, (1, -1, 0)), (1.0, (1, -1, 0.3))],
                   "Left": [(0.0, (-1, -1, 0.3)), (0.2, (-1, 0, 0.6)), (u_hit, (-1, -1, 0)), (1.0, (-1, -1, 0.3))]},
        "arm_weight": {s: [(0.0, 0.0), (0.08, 1.0), (0.92, 1.0), (1.0, 0.0)] for s in LEGS},
    }
    return Move2("Npc_Heavy", d, keys, markers=_attack_markers(hit, hit + HIT_FRAMES / 60 + 0.5), priority="Action2")


def npc_claw(heavy):
    """The ferals: a crouch with both arms flung wide and back (the tell), then a lunge raking both hands
    across; the heavy one is a pounce, both hands brought down from overhead."""
    d = 1.5 if heavy else 1.0
    hit = MELEE["heavyWindup"] if heavy else MELEE["Config/Melee TELLS windup"]
    rr, ll = pos(FRAMES["RightFoot"] @ A.c1("RightAnkle")), pos(FRAMES["LeftFoot"] @ A.c1("LeftAnkle"))
    u_hit = hit / d
    end = hit + HIT_FRAMES / 60 + (0.5 if heavy else 0.22)
    u_end = end / d
    wide = ((1.9, 0.9, 1.0), (-1.9, 0.9, 1.0)) if not heavy else ((0.9, 2.3, 0.5), (-0.9, 2.3, 0.5))
    rake = ((-0.6, -0.9, -2.3), (0.6, -0.9, -2.3)) if not heavy else ((0.5, -1.6, -2.4), (-0.5, -1.6, -2.4))
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.2 * 0.45 / u_hit * u_hit, (0, -0.8, 0.3), (-22, 0, 0)),
                 (u_hit * 0.85, (0, -0.95, 0.4), (-26, 0, 0)), (u_hit, (0, -0.7, -0.8), (-34, 0, 0), "in"),
                 (u_end, (0, -0.75, -0.8), (-36, 0, 0)), (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": [(0.0, (0, 0, 0)), (0.2, (12, 0, 0)), (u_hit * 0.85, (16, 0, 0)), (u_hit, (-20, 0, 0), "in"),
                  (u_end, (-18, 0, 0)), (1.0, (0, 0, 0))],
        "neck": [(0.0, (0, 0, 0)), (0.2, (-20, 0, 0)), (u_hit, (6, 0, 0)), (1.0, (0, 0, 0))],
        "feet": {"Right": [(0.0, tuple(rr)), (0.2, tuple(rr + Vector((0.15, 0, 0.4)))), (1.0, tuple(rr + Vector((0.15, 0, 0.4))))],
                 "Left": [(0.0, tuple(ll)), (u_hit * 0.85, tuple(ll)), (u_hit, tuple(ll + Vector((-0.1, 0.0, -1.0)))),
                          (u_end, tuple(ll + Vector((-0.1, 0.0, -1.0)))), (1.0, tuple(ll))]},
        "knees": _knees(),
        "hands_space": "ut",
        "hands": {"Right": [(0.0, (1.45, -1.6, 0.1)), (0.2, wide[0]), (u_hit * 0.85, wide[0]), (u_hit, rake[0], "in"),
                            (u_end, rake[0]), (1.0, (1.45, -1.6, 0.1))],
                  "Left": [(0.0, (-1.45, -1.6, 0.1)), (0.2, wide[1]), (u_hit * 0.85, wide[1]), (u_hit, rake[1], "in"),
                           (u_end, rake[1]), (1.0, (-1.45, -1.6, 0.1))]},
        "elbows": {"Right": [(0.0, (1, -1, 0.3)), (1.0, (1, -1, 0.3))], "Left": [(0.0, (-1, -1, 0.3)), (1.0, (-1, -1, 0.3))]},
        "arm_weight": {s: [(0.0, 0.0), (0.08, 1.0), (0.92, 1.0), (1.0, 0.0)] for s in LEGS},
    }
    return Move2("Npc_ClawHeavy" if heavy else "Npc_Claw", d, keys, markers=_attack_markers(hit, end),
                 priority="Action2")


CLIPS = [roll, slide, hit_light, hit_heavy, search_mid, search_low, search_pull, pickup, open_pack,
         lambda: door(True), lambda: door(False), npc_cut, npc_heavy, lambda: npc_claw(False), lambda: npc_claw(True),
         lambda: house_door(True), lambda: house_door(False), garage_push, garage_pull, loot_body]


def check():
    """The roll and the slide never sink into the floor; the attacks' phases meet the sheet's minimums;
    planted feet stay put."""
    ok = True
    for make in CLIPS:
        clip = make()
        worst_sink = 0.0
        for k in range(61):
            poses, _, _ = clip.sample(clip.duration * k / 60)
            worst_sink = max(worst_sink, SOLE - clip.lowest(poses))
        line = f"{clip.name}: {clip.duration:.2f} s, sinks {worst_sink:.3f}"
        ok = ok and worst_sink <= 0.12
        speeds = getattr(clip, "travel", None)
        if speeds:
            # each foot's travel over the ground (the root carried at speeds) while it is down
            slide = {}
            for side in ("Left", "Right"):
                anchor, worst = None, 0.0
                for k in range(61):
                    if clip.duration * k / 60 < getattr(clip, "planted_from", 0.0) * clip.move:
                        continue
                    t = clip.duration * k / 60
                    poses, _, _ = clip.sample(t)
                    frame = body_lib.body_frames(poses)[side + "Foot"]
                    sole = SOLE + 0.06
                    low = min((frame @ Vector([a * b for a, b in zip(c, A.SIZES[side + "Foot"])])).y for c in CORNERS)
                    ground = pos(frame) - Vector((0, 0, clip.travelled(t)))
                    if low <= sole:
                        anchor = anchor or ground
                        worst = max(worst, (Vector((ground.x, 0, ground.z)) - Vector((anchor.x, 0, anchor.z))).length)
                    else:
                        anchor = None
                slide[side] = worst
            line += f" | feet slide L {slide['Left']:.3f} R {slide['Right']:.3f}"
            ok = ok and max(slide.values()) < 0.2
        marks = dict(clip.markers)
        if "HitStart" in marks:
            tell = marks["HitStart"] - marks["WindupStart"]
            live = marks["HitEnd"] - marks["HitStart"]
            recover = clip.duration - marks["HitEnd"]
            line += f" | tell+hit start {tell:.3f} | live {live * 60:.1f} frames | end pose+return {recover:.3f}"
            ok = ok and tell >= 0.34 and 2 <= round(live * 60) <= 4 and recover >= 0.17
        print(line)
    print("PIECE2 CHECK ok" if ok else "PIECE2 CHECK failed")
    return ok


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "check" in args:
        sys.exit(0 if check() else 1)
