"""Full-body clips for AFTERGROWTH (Config/Clips: the melee moves, the guard, draws, the watch, the
mask and the gait loops): the whole R15 rig keyed in the reference's style, not just the arms.

A BodyClip keys, over the clip's phase 0..1:
  - root:  a move of the LowerTorso from the stance (translation in studs, turn in degrees), so the
           body drops, leans and lunges;
  - waist: the UpperTorso's turn on top of the stance's shoulder turn (the coil and the unwind);
  - neck:  the head's turn on top of the stance's; the head also counters the body's yaw the way
           Util/Pose's does (NECK_COUNTER), so the eyes stay on the target;
  - feet:  {"Left": keys, "Right": keys}, each a move of the ankle from its place in the stance, in
           the LowerTorso-at-rest space (the HumanoidRootPart's frame, fixed for the clip), so a
           planted foot stays planted while the pelvis moves; the legs reach them by 2-bone IK with
           the knee over the toes;
  - blade: the weapon frame (a knife_clips.Path) in the stance's chest frame (Util/Pose's aimFrame
           at rest: the UpperTorso's position with the root's rotation), carried by the root's move;
  - left / left_weight: a point for the free hand in the same chest frame, and how much it reaches
           for it (0 = the loose fist Util/Pose holds).
Keys for root and feet are (phase, move or None, turn or None, ease); for waist and neck
(phase, turn, ease); blade keys are knife_clips.Path keys. The arms are solved against the clip's own
UpperTorso at that moment, so the twist of the torso carries the shoulders into the cut.

Every clip starts and ends on Util/Pose's armed stance (clip_holds.STANCES): all-rest keys sample it
exactly, which `blender -b --factory-startup --python body_lib.py -- check` proves.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import melee_clips  # noqa: E402,F401  (registers the machete's and the club's holds)
from anim_lib import cf, deg, from_components, pos, rot, rx, ry, rz  # noqa: E402
from clip_holds import HOLDS, STANCES  # noqa: E402
from knife_clips import Lerp, Path  # noqa: E402

WEAPONS = ("Knife", "ScrapMachete", "PipeClub")
LEGS = ("Left", "Right")
I = Matrix.Identity(4)
RIGHT_POLE = Vector((0.65, -1, 0.3))  # Util/Pose's elbow poles, root-aligned
LEFT_POLE = Vector((-0.7, -1, 0.1))
NECK_COUNTER = 0.9  # Util/Pose turns the head back by 0.9 of the shoulders' turn
BODY_REGIONS = ["leftArm", "rightArm", "waist", "stance"]


def turn(t):
    return rx(deg(t[0])) @ ry(deg(t[1])) @ rz(deg(t[2]))


def yaw_of(m):
    f = m.to_3x3() @ Vector((0, 0, -1))
    return math.atan2(-f.x, -f.z)


class Offsets:
    """A keyed move from rest: keys of (phase, move or None, turn or None, ease); positions follow a
    curve through the keys, turns slerp."""

    def __init__(self, keys):
        self.path = None
        if keys:
            norm = []
            for u, move, tn, *e in keys:
                norm.append((u, tuple(move) if move is not None else (0, 0, 0),
                             tuple(tn) if tn is not None else (0, 0, 0), *e))
            self.path = Path(norm, I)

    def at(self, u):
        return self.path.at(u) if self.path else I.copy()


class Turns(Offsets):
    """A keyed turn from rest: keys of (phase, turn, ease)."""

    def __init__(self, keys):
        super().__init__([(u, None, tn, *e) for u, tn, *e in keys] if keys else None)


class Stance:
    """Util/Pose's armed stance for a weapon: the captured joint transforms, and the frames of the
    body in the HumanoidRootPart's space."""

    def __init__(self, weapon_id):
        self.weapon_id = weapon_id
        self.t = {j: from_components(c) for j, c in STANCES[weapon_id].items()}
        self.hold = HOLDS[weapon_id]
        self.frames = body_frames(self.t)
        self.lower_torso = self.frames["LowerTorso"]
        self.chest = cf(*pos(self.frames["UpperTorso"]))  # aimFrame at rest
        self.grip = self.hold.hip_grip  # the weapon in the chest frame
        self.feet = {side: self.frames[side + "Foot"] @ A.c1(side + "Ankle") for side in LEGS}


def body_frames(poses):
    """Every part of the rig in the HumanoidRootPart's space, for a full set of joint transforms."""
    out = {"HumanoidRootPart": I.copy()}
    order = ["Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow",
             "LeftWrist", "LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle"]
    for j in order:
        parent, child = A.JOINTS[j][0], A.JOINTS[j][1]
        out[child] = A.part_from_joint(out[parent], j, poses[j])
    return out


def solve_leg(side, hip, target, pole):
    """The thigh's and the shin's rotations reaching from the hip point to the ankle target, the knee
    bent toward `pole` (HumanoidRootPart space)."""
    upper_local = pos(A.c0(side + "Knee")) - pos(A.c1(side + "Hip"))
    lower_local = pos(A.c0(side + "Ankle")) - pos(A.c1(side + "Knee"))
    a, b = upper_local.length, lower_local.length
    to = target - hip
    direction = to.normalized()
    d = min(max(to.length, abs(a - b) + 0.01), a + b - 0.001)
    along = (a * a - b * b + d * d) / (2 * d)
    height = math.sqrt(max(0.0, a * a - along * along))
    bend = pole - direction * pole.dot(direction)
    bend = bend.normalized() if bend.length > 1e-3 else Vector((0, 0, -1))
    knee = hip + direction * along + bend * height
    reach = hip + direction * d
    hinge = direction.cross(bend).normalized()
    upper = A.axis_frame((knee - hip).normalized(), hinge) @ A.axis_frame(upper_local, Vector((1, 0, 0))).inverted()
    lower = A.axis_frame((reach - knee).normalized(), hinge) @ A.axis_frame(lower_local, Vector((1, 0, 0))).inverted()
    return upper, lower


def placed(rotation, local_point, world_point):
    """A part frame with `rotation` whose `local_point` sits at `world_point`."""
    m = rotation.copy()
    m.translation = world_point - rotation.to_3x3() @ local_point
    return m


class BodyClip:
    aiming = False
    parts = {}
    body = True

    def __init__(self, name, weapon_id, duration, keys, markers, loop=False, priority="Action2", fps=60,
                 regions=None):
        self.name, self.weapon_id, self.duration, self.markers = name, weapon_id, duration, markers
        self.loop, self.priority, self.fps = loop, priority, fps
        self.regions = regions or BODY_REGIONS
        self.stance = Stance(weapon_id)
        self.hold = self.stance.hold
        self.root = Offsets(keys.get("root"))
        self.waist = Turns(keys.get("waist"))
        self.neck = Turns(keys.get("neck"))
        self.feet = {side: Offsets(keys.get("feet", {}).get(side)) for side in LEGS}
        self.blade = Path(keys["blade"], self.stance.grip) if keys.get("blade") else None
        left = keys.get("left")
        self.left = Lerp([(u, Vector(p), *e) for u, p, *e in left]) if left else None
        self.left_weight = Lerp(keys.get("left_weight") or [(0.0, 0.0), (1.0, 0.0)])

    def sample(self, t):
        u = min(max(t / self.duration, 0.0), 1.0)
        st = self.stance
        poses = {}

        # the trunk
        root_move = self.root.at(u)
        lower_torso = st.lower_torso @ root_move
        poses["Root"] = A.transform_of("Root", I, lower_torso)
        waist_turn = self.waist.at(u)
        poses["Waist"] = rot(st.t["Waist"]) @ rot(waist_turn)
        upper_torso = A.part_from_joint(lower_torso, "Waist", poses["Waist"])
        body_yaw = yaw_of(rot(root_move) @ rot(waist_turn))
        poses["Neck"] = rot(st.t["Neck"]) @ ry(-NECK_COUNTER * body_yaw) @ rot(self.neck.at(u))

        # the legs reach for the feet
        for side in LEGS:
            rest = st.feet[side]
            move = self.feet[side].at(u)
            target = rot(rest) @ rot(move)
            target.translation = pos(rest) + pos(move)
            hip = pos(lower_torso @ A.c0(side + "Hip"))
            pole = target.to_3x3() @ Vector((0, 0, -1))
            upper, lower = solve_leg(side, hip, pos(target), pole)
            thigh = placed(upper, pos(A.c1(side + "Hip")), hip)
            shin = placed(lower, pos(A.c1(side + "Knee")), pos(thigh @ A.c0(side + "Knee")))
            foot = placed(rot(target), pos(A.c1(side + "Ankle")), pos(shin @ A.c0(side + "Ankle")))
            poses[side + "Hip"] = rot(A.transform_of(side + "Hip", lower_torso, thigh))
            poses[side + "Knee"] = rot(A.transform_of(side + "Knee", thigh, shin))
            poses[side + "Ankle"] = rot(A.transform_of(side + "Ankle", shin, foot))

        # the arms, against this moment's UpperTorso
        carried = lower_torso @ st.lower_torso.inverted()
        chest = carried @ st.chest
        to_ut = upper_torso.inverted()
        ut_turn = upper_torso.to_3x3().inverted()
        blade = self.blade.at(u) if self.blade else st.grip
        weapon = to_ut @ chest @ blade
        poses.update(A.solve_right(weapon, self.hold, False, pole=ut_turn @ RIGHT_POLE))
        w = max(0.0, min(1.0, self.left_weight.at(u)))
        fist = {j: rot(st.t[j]) for j in ("LeftShoulder", "LeftElbow", "LeftWrist")}
        if w > 0 and self.left:
            point = to_ut @ chest @ self.left.at(u)
            reach = A.solve_left_point(point, self.hold, False, pole=ut_turn @ LEFT_POLE)
            for j in fist:
                poses[j] = A.lerp_cf(fist[j], reach[j], w)
        else:
            poses.update(fist)

        # the weapon goes where the hand puts it (the grip is welded to the hand)
        hand = A.arm_fk("Right", poses)["RightHand"]
        actual = hand @ A.RIGHT_GRIP_ATTACHMENT @ self.hold.tool_grip.inverted()
        return poses, actual, {}

    def ankle_point(self, side, poses):
        return pos(body_frames(poses)[side + "Foot"] @ A.c1(side + "Ankle"))


def check():
    """Every melee weapon's BodyClip with all-rest keys samples the captured stance (Root, Waist, Neck,
    legs) and the captured arm hold at its start and end; the leg IK reaches a foot target 0.4 studs
    forward of rest with the pelvis dropped 0.2 (as a step-in drops it: from standing height a
    straight leg can't reach that far)."""
    worst, where = 0.0, ""
    for wid in WEAPONS:
        clip = BodyClip(f"{wid}_Rest", wid, 0.5, {}, [])
        for t in (0.0, clip.duration):
            poses, _, _ = clip.sample(t)
            for joint, c in STANCES[wid].items():
                want, got = from_components(c), poses[joint]
                err = max(abs(want[r][k] - got[r][k]) for r in range(3) for k in range(4))
                if err > worst:
                    worst, where = err, f"{wid} t={t} {joint}"
    reach_err = 0.0
    for side in LEGS:
        drop = [(0.0, (0, -0.2, 0), None), (1.0, (0, -0.2, 0), None)]
        forward = [(0.0, (0, 0, -0.4), None), (1.0, (0, 0, -0.4), None)]
        step = BodyClip("Step", "Knife", 0.5, {"root": drop, "feet": {side: forward}}, [])
        rest_clip = BodyClip("Rest", "Knife", 0.5, {}, [])
        want = rest_clip.ankle_point(side, rest_clip.sample(0.25)[0]) + Vector((0, 0, -0.4))
        got = step.ankle_point(side, step.sample(0.25)[0])
        reach_err = max(reach_err, (want - got).length)
    ok = worst <= 0.01 and reach_err <= 0.02
    print("worst stance error", round(worst, 5), where, "| foot reach error", round(reach_err, 5))
    if ok:
        print("BODY CHECK ok")
    return ok


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "check" in args:
        sys.exit(0 if check() else 1)
