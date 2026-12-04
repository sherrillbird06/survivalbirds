"""The arms' actions (Config/Clips): each blade's draw out of its holster, reading the watch on the
left wrist, and the gas mask on and off (with both hands, or the left alone with a weapon in the
right).

  - Draw (Knife and ScrapMachete 0.42 s from the sheath on the left hip, PipeClub 0.5 s off the back,
    fitted to Config/Actions DrawSheath / DrawBack): the right hand starts on the weapon where it
    rides in its holster, pulls it free along the holster's line, swings it round in a short
    flourish and settles on the hold; for the sheath the left hand steadies the scabbard as the blade
    comes out. Owns the arms.
  - WatchRaise (0.44 s), WatchHold (looped, 3 s), WatchLower (0.26 s): the left forearm comes up level
    across the chest to Util/Pose's own reading pose (captured from the game, so the watch's face
    looks at the eyes), the forearm turning the face in a beat after the arm arrives and settling;
    held with the breath; dropped. Owns the left arm (the head's tip stays with the pose layer).
  - MaskOn (1.2 s): both hands come up with the mask, press it onto the face at 0.6 s (the Swap
    marker: Config/Masks.SWAP_AT plus the redress's coalesce), pull the straps back over the crown,
    and come down. MaskOff (1.0 s): the hands go up to the straps behind the head, lift them over,
    draw the mask off the face at 0.6 s and bring it down. The OneHand variants do the same with the
    left hand alone. Own the arms (both) or the left arm.

Clips with no weapon are the "Body" set (AG_Clip_Body_<clip>). Each keys only the arms it owns; the
rest of the rig is left to the pose layer and the Animator.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import melee_clips  # noqa: E402,F401  (registers the machete's and the club's holds)
from anim_lib import Track, cf, deg, from_components, pos, rot, rx, ry, rz  # noqa: E402
from clip_holds import HOLDS, STANCES  # noqa: E402

I = Matrix.Identity(4)
ARM_JOINTS = {side: [side + j for j in ("Shoulder", "Elbow", "Wrist")] for side in ("Left", "Right")}
ALL_JOINTS = ["Root", "Waist", "Neck"] + ARM_JOINTS["Right"] + ARM_JOINTS["Left"] + [
    s + j for s in ("Left", "Right") for j in ("Hip", "Knee", "Ankle")]

# Config/Melee slings: the part each blade rides on, and the Handle's frame on it
SLINGS = {
    "Knife": ("LowerTorso", cf(-1.08, 0.1, 0.15) @ rx(deg(-80))),
    "ScrapMachete": ("LowerTorso", cf(-1.12, 0.15, 0.22) @ rx(deg(-72))),
    "PipeClub": ("UpperTorso", A.from_matrix(Vector((0.55, 0.55, 0.64)), Vector((0, 0, -1)),
                                             Vector((-0.894, 0.447, 0)), Vector((0.447, 0.894, 0)))),
}
DRAW_TIME = {"Knife": 0.42, "ScrapMachete": 0.42, "PipeClub": 0.5}  # Config/Actions DrawSheath, DrawBack
PULL = {"Knife": 0.55, "ScrapMachete": 0.8, "PipeClub": 0.9}  # how far it slides out along its line

# Util/Pose's watch-reading left arm, captured from the game (frames 7, 14, 20 and 27 of the raise at
# 60 fps; 27 on is the held pose)
WATCH = {
    7: {"LeftShoulder": [0, 0, 0, 0.98093, -0.19437, -0.00017, 0.13864, 0.70031, -0.70024, 0.13623, 0.68687, 0.7139],
        "LeftElbow": [0, 0, 0, -0.57415, -0.25615, -0.77765, -0.69494, 0.65466, 0.29745, 0.43291, 0.7112, -0.55388],
        "LeftWrist": [0, 0, 0, 1, 0, 0, 0, 0.97043, 0.24138, 0, -0.24138, 0.97043]},
    14: {"LeftShoulder": [0, 0, 0, 0.95047, -0.31081, 0, 0.1527, 0.46695, -0.871, 0.27071, 0.82786, 0.49128],
         "LeftElbow": [0, 0, 0, -0.42421, -0.56443, -0.70815, -0.84232, 0.53306, 0.0797, 0.3325, 0.63029, -0.70155],
         "LeftWrist": [0, 0, 0, 1, 0, 0, 0, 0.9703, 0.24192, 0, -0.24192, 0.9703]},
    20: {"LeftShoulder": [0, 0, 0, 0.92698, -0.3751, 0, 0.13101, 0.32377, -0.93702, 0.35148, 0.8686, 0.34927],
         "LeftElbow": [0, 0, 0, -0.21957, -0.72958, -0.64769, -0.90292, 0.40341, -0.14832, 0.3695, 0.55224, -0.74733],
         "LeftWrist": [0, 0, 0, 1, 0, 0, 0, 0.9703, 0.24192, 0, -0.24192, 0.9703]},
    27: {"LeftShoulder": [0, 0, 0, 0.93687, -0.34967, 0, 0.13051, 0.34967, -0.92774, 0.3244, 0.86917, 0.37323],
         "LeftElbow": [0, 0, 0, -0.29148, -0.68078, -0.672, -0.88916, 0.45188, -0.07211, 0.35275, 0.5765, -0.73703],
         "LeftWrist": [0, 0, 0, 1, 0, 0, 0, 0.9703, 0.24192, 0, -0.24192, 0.9703]},
}

# the head in the UpperTorso's space (Neck C0 over C1): the face is its -z side
HEAD = Vector((0, 0.84903 + 0.5758, 0))
FACE_Z = -0.62


class Rest:
    def __init__(self, poses):
        self.t = poses


def stance_of(weapon_id):
    if weapon_id in STANCES:
        return {j: from_components(c) for j, c in STANCES[weapon_id].items()}
    return {j: I.copy() for j in ALL_JOINTS}  # unarmed: Util/Pose leaves every joint alone


def solve_point(side, target, pole):
    """Util/Pose's reach for a point: the wrist short of it along the line from the shoulder, the hand
    straight on from the forearm."""
    shoulder = pos(A.c0(side + "Shoulder"))
    hand_length = Vector(A.JOINTS[side + "Wrist"][3]).length + 0.1
    to = target - shoulder
    wrist = target - (to.normalized() if to.length > 1e-3 else Vector()) * hand_length
    upper, lower = A.solve_arm(side, wrist, pole)
    return A.pose_arm(side, upper, lower, None)


def blend(a, b, w):
    return {j: A.lerp_cf(a[j], b[j], w) for j in a}


def further(a, b, k):
    """The rotation b, carried on past a by k of the turn from a to b (an overshoot)."""
    qa, qb = rot(a).to_quaternion(), rot(b).to_quaternion()
    if qa.dot(qb) < 0:
        qb = -qb
    axis, angle = (qa.inverted() @ qb).to_axis_angle()
    return (qb @ Quaternion(axis, angle * k)).to_matrix().to_4x4()


class ArmClip:
    """An arms-only clip. Each arm's pose is its base (the rest stance, or keyed joint rotations) blended
    toward a reach by a keyed weight: the right hand holding the weapon at a keyed frame (UpperTorso
    space), or either hand reaching for a keyed point."""

    body = True
    aiming = False
    parts = {}

    def __init__(self, name, weapon_id, duration, markers, sides, priority="Action2", loop=False, fps=60,
                 joints=None, weapon=None, points=None, poles=None, weights=None):
        self.name, self.weapon_id, self.duration, self.markers = name, weapon_id, duration, markers
        self.priority, self.loop, self.fps = priority, loop, fps
        self.sides = sides
        self.export_joints = {j for s in sides for j in ARM_JOINTS[s]}
        self.regions = ["leftArm", "rightArm"] if len(sides) == 2 else ["leftArm"]
        self.stance = Rest(stance_of(weapon_id))
        self.hold = HOLDS.get(weapon_id)
        self.joints = {j: Track(k) for j, k in (joints or {}).items()}
        self.weapon = Track(weapon) if weapon else None
        self.points = {s: Track(k) for s, k in (points or {}).items()}
        self.poles = {s: Track(k) for s, k in (poles or {}).items()}
        self.weights = {s: Track(k) for s, k in (weights or {}).items()}

    def sample(self, t):
        u = min(max(t / self.duration, 0.0), 1.0)
        poses = dict(self.stance.t)
        for j, track in self.joints.items():
            poses[j] = track.at(u)
        for side in self.sides:
            w = self.weights[side].at(u) if side in self.weights else 0.0
            if w <= 0:
                continue
            pole = self.poles[side].at(u)
            if side == "Right" and self.weapon:
                reach = A.solve_right(self.weapon.at(u), self.hold, False, pole=pole)
            else:
                reach = solve_point(side, self.points[side].at(u), pole)
            base = {j: poses[j] for j in ARM_JOINTS[side]}
            poses.update(blend(base, reach, min(1.0, w)))
        weapon = None
        if self.hold:
            hand = A.arm_fk("Right", poses)["RightHand"]
            weapon = hand @ A.RIGHT_GRIP_ATTACHMENT @ self.hold.tool_grip.inverted()
        return poses, weapon, {}


# ------------------------------------------------------------------------------------------------
# draws


def draw(wid):
    rest = stance_of(wid)
    hold = HOLDS[wid]
    ut = A.part_from_joint(A.part_from_joint(I, "Root", rest["Root"]), "Waist", rest["Waist"])
    lt = A.part_from_joint(I, "Root", rest["Root"])
    part, offset = SLINGS[wid]
    holster = ut.inverted() @ (lt if part == "LowerTorso" else ut) @ offset  # the Handle, UT space
    hand = A.arm_fk("Right", rest)["RightHand"]
    held = hand @ A.RIGHT_GRIP_ATTACHMENT @ hold.tool_grip.inverted()  # the hold, UT space
    pulled = holster @ cf(0, 0, PULL[wid])  # slid out handle-first along its own line
    if part == "LowerTorso":
        # across the body from the left hip: out of the sheath, swept up and round the front edge-out
        # with a turn of the wrist, then down onto the hold
        swing = cf(0.35, 0.55, -1.25) @ rx(deg(35)) @ ry(deg(-25)) @ rz(deg(-30))
        over = held @ cf(0.05, 0.12, -0.08) @ rx(deg(14))
        weapon = [(0.0, holster), (0.3, pulled, "out"), (0.58, swing), (0.8, over), (1.0, held)]
        poles = [(0.0, Vector((1, -0.4, 0.4))), (0.3, Vector((1, -0.3, 0.5))), (0.58, Vector((1, -0.6, 0.2))),
                 (1.0, Vector((0.65, -1, 0.3)))]
        scabbard = Vector((-1.0, -1.05, -0.3))
        points = {"Left": [(0.0, scabbard), (0.3, scabbard + Vector((0, 0.05, -0.05))), (0.55, scabbard),
                           (1.0, scabbard)]}
        left_w = [(0.0, 0.0), (0.12, 1.0), (0.35, 1.0), (0.62, 0.0), (1.0, 0.0)]
        extra = {"points": points, "weights": {"Right": [(0.0, 1.0), (0.85, 1.0), (1.0, 0.0)], "Left": left_w},
                 "poles": {"Right": poles, "Left": [(0.0, Vector((-1, -0.5, 0.3))), (1.0, Vector((-1, -0.5, 0.3)))]}}
        sides = ["Right", "Left"]
    else:
        # up and over the right shoulder off the back, brought over the top and down in front with the
        # head swinging through, onto the hold
        top = cf(0.85, 1.75, 0.1) @ rx(deg(150))
        over = held @ cf(0.05, 0.15, -0.1) @ rx(deg(18))
        weapon = [(0.0, holster), (0.3, pulled, "out"), (0.52, top), (0.78, over), (1.0, held)]
        poles = [(0.0, Vector((1, 0.6, -0.4))), (0.3, Vector((1, 0.6, -0.3))), (0.52, Vector((1, 0.3, 0.2))),
                 (1.0, Vector((0.65, -1, 0.3)))]
        extra = {"weights": {"Right": [(0.0, 1.0), (0.85, 1.0), (1.0, 0.0)]}, "poles": {"Right": poles}}
        sides = ["Right", "Left"]
    return ArmClip(f"{wid}_Draw", wid, DRAW_TIME[wid], [], sides, weapon=weapon, **extra)


# ------------------------------------------------------------------------------------------------
# the watch


def _watch(frame):
    return {j: from_components(c) for j, c in WATCH[frame].items()}


def watch_raise():
    f7, f14, f20, f27 = _watch(7), _watch(14), _watch(20), _watch(27)
    rest = {j: I.copy() for j in ARM_JOINTS["Left"]}
    # the arm arrives a touch ahead of the turn of the forearm, which carries on past and settles
    late = dict(f20, LeftElbow=A.lerp_cf(f14["LeftElbow"], f20["LeftElbow"], 0.5))
    over = {"LeftShoulder": further(f20["LeftShoulder"], f27["LeftShoulder"], 0.25),
            "LeftElbow": further(f14["LeftElbow"], f27["LeftElbow"], 0.18), "LeftWrist": f27["LeftWrist"]}
    beats = [(0.0, rest, "linear"), (0.27, f7, "in"), (0.52, f14, "linear"), (0.72, late, "linear"),
             (0.86, over, "out"), (1.0, f27, "smooth")]
    joints = {j: [(u, pose[j], e) for u, pose, e in beats] for j in ARM_JOINTS["Left"]}
    return ArmClip("Body_WatchRaise", "Body", 0.44, [], ["Left"], priority="Action", joints=joints)


def watch_hold():
    f27 = _watch(27)
    # the breath: the arm rises and settles a degree or two, the forearm turning with it
    up = {"LeftShoulder": f27["LeftShoulder"] @ rx(deg(-1.6)), "LeftElbow": f27["LeftElbow"] @ ry(deg(1.5)),
          "LeftWrist": f27["LeftWrist"] @ rx(deg(1.5))}
    down = {"LeftShoulder": f27["LeftShoulder"] @ rx(deg(0.8)), "LeftElbow": f27["LeftElbow"] @ ry(deg(-0.8)),
            "LeftWrist": f27["LeftWrist"]}
    beats = [(0.0, f27), (0.4, up), (0.75, down), (1.0, f27)]
    joints = {j: [(u, pose[j], "smooth") for u, pose in beats] for j in ARM_JOINTS["Left"]}
    return ArmClip("Body_WatchHold", "Body", 3.0, [], ["Left"], priority="Action", loop=True, joints=joints)


def watch_lower():
    f14, f27 = _watch(14), _watch(27)
    rest = {j: I.copy() for j in ARM_JOINTS["Left"]}
    turned = dict(f27, LeftElbow=A.lerp_cf(f27["LeftElbow"], f14["LeftElbow"], 0.6))
    beats = [(0.0, f27, "linear"), (0.35, turned, "in"), (1.0, rest, "out")]
    joints = {j: [(u, pose[j], e) for u, pose, e in beats] for j in ARM_JOINTS["Left"]}
    return ArmClip("Body_WatchLower", "Body", 0.26, [], ["Left"], priority="Action", joints=joints)


# ------------------------------------------------------------------------------------------------
# the gas mask

SWAP = 0.6  # seconds: the mask changes on the face (Config/Masks.SWAP_AT + the redress's coalesce)


def _mirror(v):
    return Vector((-v.x, v.y, v.z))


# where the left hand goes (UpperTorso space); the right mirrors it
HELD_LOW = Vector((-0.55, 0.35, -1.0))  # the mask in front of the chest
AT_FACE = Vector((-0.42, HEAD.y - 0.05, FACE_Z - 0.32))  # its sides pressed to the cheeks
STRAP_UP = Vector((-0.4, HEAD.y + 0.55, -0.05))  # the straps lifted over the crown
STRAP_BACK = Vector((-0.42, HEAD.y + 0.2, 0.45))  # pulled down behind the head
DOWN = Vector((-1.25, -0.9, -0.25))  # hanging at the side, on the way back to rest
LEFT_POLE = Vector((-1, -0.6, 0.15))
LEFT_POLE_UP = Vector((-1, 0.35, 0.2))  # elbows out and up for the straps


def mask_clip(name, duration, keys, one_hand):
    """keys: (seconds, left-hand point, left pole, weight, ease) — the right hand mirrors the left."""
    sides = ["Left"] if one_hand else ["Left", "Right"]
    points, poles, weights = {}, {}, {}
    for side in sides:
        f = (lambda v: v) if side == "Left" else _mirror
        points[side] = [(s / duration, f(p), e) for s, p, _, _, e in keys]
        poles[side] = [(s / duration, f(pl), e) for s, _, pl, _, e in keys]
        weights[side] = [(s / duration, w, e) for s, _, _, w, e in keys]
    return ArmClip(name, "Body", duration, [["Swap", SWAP]], sides, priority="Action", points=points,
                   poles=poles, weights=weights)


def mask_on(one_hand=False):
    keys = [(0.0, DOWN, LEFT_POLE, 0.0, "linear"),
            (0.25, HELD_LOW, LEFT_POLE, 1.0, "out"),
            (0.45, AT_FACE + Vector((0, -0.05, -0.18)), LEFT_POLE, 1.0, "smooth"),
            (SWAP, AT_FACE, LEFT_POLE, 1.0, "out"),
            (0.72, AT_FACE + Vector((0.02, 0.06, 0.02)), LEFT_POLE, 1.0, "smooth"),
            (0.86, STRAP_UP, LEFT_POLE_UP, 1.0, "smooth"),
            (0.98, STRAP_BACK, LEFT_POLE_UP, 1.0, "out"),
            (1.2, DOWN, LEFT_POLE, 0.0, "smooth")]
    return mask_clip("Body_MaskOnOneHand" if one_hand else "Body_MaskOn", 1.2, keys, one_hand)


def mask_off(one_hand=False):
    keys = [(0.0, DOWN, LEFT_POLE, 0.0, "linear"),
            (0.22, STRAP_BACK, LEFT_POLE_UP, 1.0, "out"),
            (0.38, STRAP_UP, LEFT_POLE_UP, 1.0, "smooth"),
            (0.5, AT_FACE + Vector((0, 0.04, 0.02)), LEFT_POLE, 1.0, "smooth"),
            (SWAP, AT_FACE + Vector((0, -0.04, -0.22)), LEFT_POLE, 1.0, "in"),
            (0.78, HELD_LOW, LEFT_POLE, 1.0, "out"),
            (1.0, DOWN, LEFT_POLE, 0.0, "smooth")]
    return mask_clip("Body_MaskOffOneHand" if one_hand else "Body_MaskOff", 1.0, keys, one_hand)


def review_phases(clip):
    kind = clip.name.split("_")[1]
    return {"Draw": [0.0, 0.3, 0.58, 0.8], "WatchRaise": [0.27, 0.6, 0.86, 1.0],
            "WatchHold": [0.0, 0.4, 0.75, 1.0], "WatchLower": [0.0, 0.35, 0.6, 1.0],
            "MaskOn": [0.21, 0.5, 0.72, 0.82], "MaskOnOneHand": [0.21, 0.5, 0.72, 0.82],
            "MaskOff": [0.22, 0.38, 0.6, 0.78], "MaskOffOneHand": [0.22, 0.38, 0.6, 0.78]}[kind]


def _make(f, *args):
    return lambda: f(*args)


CLIPS = [_make(draw, w) for w in ("Knife", "ScrapMachete", "PipeClub")] + [
    watch_raise, watch_hold, watch_lower, _make(mask_on, False), _make(mask_on, True), _make(mask_off, False),
    _make(mask_off, True)]
