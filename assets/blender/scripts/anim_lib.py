"""Weapon clip authoring for AFTERGROWTH (Config/Clips): Roblox CFrame maths, the game's R15 joints
and its arm solver (ported from src/shared/Util/Pose.luau), keyed clips sampled at 30 fps, JSON for
the Studio builder, and Blender preview strips.

Everything here is in Roblox space (+Y up, -Z forward, +X right), in the UpperTorso's frame: the
clip owns the arms (and the gun's moving parts); the game keeps the torso, the shoulder turn, the
aim and the legs (Util/Pose), so arms keyed against the UpperTorso stay right under all of that.

A clip starts and ends on exactly the hold Util/Pose draws, because the same solver produces it
from the same inputs (Config/WeaponHolds), so the fade in and out has nothing to cover.
"""

import json
import math
import os

from mathutils import Matrix, Quaternion, Vector

FPS = 30


# --------------------------------------------------------------------------------------------
# CFrames as 4x4 matrices
# --------------------------------------------------------------------------------------------

def cf(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation(Vector((x, y, z)))


def rx(a):
    return Matrix.Rotation(a, 4, "X")


def ry(a):
    return Matrix.Rotation(a, 4, "Y")


def rz(a):
    return Matrix.Rotation(a, 4, "Z")


def angles(ax, ay, az):
    """CFrame.Angles(ax, ay, az): applied Z, then Y, then X."""
    return rx(ax) @ ry(ay) @ rz(az)


def deg(d):
    return math.radians(d)


def from_components(c):
    """CFrame:GetComponents() order: x, y, z, then the rotation row by row."""
    m = Matrix(((c[3], c[4], c[5], c[0]), (c[6], c[7], c[8], c[1]), (c[9], c[10], c[11], c[2]), (0, 0, 0, 1)))
    return m


def components(m):
    return [round(v, 5) for v in (m[0][3], m[1][3], m[2][3], m[0][0], m[0][1], m[0][2], m[1][0], m[1][1],
                                  m[1][2], m[2][0], m[2][1], m[2][2])]


def pos(m):
    return m.to_translation()


def rot(m):
    return m.to_3x3().to_4x4()


def from_matrix(p, x, y, z):
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], y[i], z[i], p[i]
    return m


def lerp_cf(a, b, t):
    """CFrame:Lerp: positions linearly, rotations by slerp."""
    qa, qb = a.to_quaternion(), b.to_quaternion()
    q = qa.slerp(qb, t)
    m = q.to_matrix().to_4x4()
    m.translation = a.to_translation().lerp(b.to_translation(), t)
    return m


def axis_frame(axis, side):
    """Util/Pose axisFrame: Y along `axis`, X as close to `side` as it can be."""
    y = axis.normalized()
    x = side - y * side.dot(y)
    if x.length > 1e-4:
        x = x.normalized()
    else:
        x = Vector((1, 0, 0)) if abs(y.x) < 0.9 else Vector((0, 0, 1))
    x = (x - y * x.dot(y)).normalized()
    return from_matrix(Vector((0, 0, 0)), x, y, x.cross(y))


# --------------------------------------------------------------------------------------------
# the game's two R15 bodies: a clip is solved on the body it plays on
# --------------------------------------------------------------------------------------------

# joint: (parent part, child part, C0 position, C1 position); every rig attachment is unrotated.
# NPCs (CreateHumanoidModelFromDescription's default body, HipHeight 2.19; captured from Studio
# 2026-11-19, the legs 2026-12-03 by scripts/studio/capture_stance.luau)
NPC_JOINTS = {
    "Root": ("HumanoidRootPart", "LowerTorso", (0, -1.0, 0), (0, -0.20025, 0)),
    "Waist": ("LowerTorso", "UpperTorso", (0, 0.2003, 0), (0, -0.849, 0)),
    "Neck": ("UpperTorso", "Head", (0, 0.84903, 0), (0, -0.5758, 0)),
    "RightShoulder": ("UpperTorso", "RightUpperArm", (0.9716, 0.5975, 0), (-0.5005, 0.4189, 0)),
    "RightElbow": ("RightUpperArm", "RightLowerArm", (0, -0.355, 0), (0, 0.2747, 0)),
    "RightWrist": ("RightLowerArm", "RightHand", (0, -0.5322, 0), (0, 0.1316, 0)),
    "LeftShoulder": ("UpperTorso", "LeftUpperArm", (-0.9716, 0.5975, 0), (0.5005, 0.4189, 0)),
    "LeftElbow": ("LeftUpperArm", "LeftLowerArm", (0.0005, -0.3549, 0), (0.0005, 0.2748, 0)),
    "LeftWrist": ("LeftLowerArm", "LeftHand", (0.0005, -0.5322, 0), (0.0005, 0.1316, 0)),
    "LeftHip": ("LowerTorso", "LeftUpperLeg", (-0.49785, -0.20025, 0), (0, 0.47139, 0)),
    "LeftKnee": ("LeftUpperLeg", "LeftLowerLeg", (0, -0.44935, 0), (0, 0.41319, 0)),
    "LeftAnkle": ("LeftLowerLeg", "LeftFoot", (0, -0.59649, 0), (0, 0.10602, 0)),
    "RightHip": ("LowerTorso", "RightUpperLeg", (0.49785, -0.20025, 0), (0, 0.47139, 0)),
    "RightKnee": ("RightUpperLeg", "RightLowerLeg", (0, -0.44917, 0), (0, 0.41336, 0)),
    "RightAnkle": ("RightLowerLeg", "RightFoot", (0, -0.59649, 0), (0, 0.10602, 0)),
}
NPC_SIZES = {
    "UpperTorso": (1.943, 1.698, 1.004), "LowerTorso": (1.943, 0.4, 1.004), "Head": (1.159, 1.182, 1.161),
    "RightUpperArm": (1.001, 1.2416, 1.0019), "RightLowerArm": (1.001, 1.1175, 1.0019),
    "RightHand": (0.984, 0.3158, 1.028), "LeftUpperArm": (1.001, 1.2416, 1.0019),
    "LeftLowerArm": (1.001, 1.1175, 1.0019), "LeftHand": (0.984, 0.3158, 1.028),
    "LeftUpperLeg": (0.9928, 1.3629, 0.9727), "LeftLowerLeg": (0.9928, 1.3007, 0.9728),
    "LeftFoot": (1.0089, 0.312, 1.0011), "RightUpperLeg": (0.9928, 1.3629, 0.9727),
    "RightLowerLeg": (0.9928, 1.3007, 0.9728), "RightFoot": (1.0089, 0.312, 1.0011),
}
# players: the blocky R15 body (HipHeight 2), captured from a playtest's character 2026-12-17 (its
# AnimationConstraints' attachments); legs 0.822 + 0.926 studs against the NPCs' 0.921 + 1.01
PLAYER_JOINTS = {
    "Root": ("HumanoidRootPart", "LowerTorso", (0, -1.0, 0), (0, -0.19997, 0)),
    "Waist": ("LowerTorso", "UpperTorso", (0, 0.20002, 0), (0, -0.79999, 0)),
    "Neck": ("UpperTorso", "Head", (0, 0.80002, 0), (0, -0.586, 0)),
    "RightShoulder": ("UpperTorso", "RightUpperArm", (1.0, 0.56302, 0), (-0.5, 0.39433, 0)),
    "RightElbow": ("RightUpperArm", "RightLowerArm", (0, -0.33417, 0), (0, 0.25858, 0)),
    "RightWrist": ("RightLowerArm", "RightHand", (0, -0.50093, 0), (0, 0.12505, 0)),
    "LeftShoulder": ("UpperTorso", "LeftUpperArm", (-1.0, 0.56302, 0), (0.5, 0.39433, 0)),
    "LeftElbow": ("LeftUpperArm", "LeftLowerArm", (0.00048, -0.33406, 0), (0.00048, 0.25869, 0)),
    "LeftWrist": ("LeftLowerArm", "LeftHand", (0.00048, -0.50093, 0), (0.00048, 0.12505, 0)),
    "LeftHip": ("LowerTorso", "LeftUpperLeg", (-0.5, -0.19997, 0), (0, 0.42078, 0)),
    "LeftKnee": ("LeftUpperLeg", "LeftLowerLeg", (0, -0.4011, 0), (0, 0.37902, 0)),
    "LeftAnkle": ("LeftLowerLeg", "LeftFoot", (0, -0.54716, 0), (0, 0.10194, 0)),
    "RightHip": ("LowerTorso", "RightUpperLeg", (0.5, -0.19997, 0), (0, 0.42078, 0)),
    "RightKnee": ("RightUpperLeg", "RightLowerLeg", (0, -0.40095, 0), (0, 0.37917, 0)),
    "RightAnkle": ("RightLowerLeg", "RightFoot", (0, -0.54716, 0), (0, 0.10194, 0)),
}
PLAYER_SIZES = {
    "UpperTorso": (2.0, 1.6, 1.0), "LowerTorso": (2.0, 0.4, 1.0), "Head": (1.196, 1.203, 1.198),
    "RightUpperArm": (1.0, 1.1687, 1.0), "RightLowerArm": (1.0, 1.0519, 1.0), "RightHand": (1.0, 0.3, 1.0),
    "LeftUpperArm": (1.0, 1.1687, 1.0), "LeftLowerArm": (1.0, 1.0519, 1.0), "LeftHand": (1.0, 0.3, 1.0),
    "LeftUpperLeg": (1.0, 1.2166, 1.0), "LeftLowerLeg": (1.0, 1.1931, 1.0), "LeftFoot": (1.0, 0.3, 1.0),
    "RightUpperLeg": (1.0, 1.2166, 1.0), "RightLowerLeg": (1.0, 1.1931, 1.0), "RightFoot": (1.0, 0.3, 1.0),
}
BODIES = {"npc": (NPC_JOINTS, NPC_SIZES), "player": (PLAYER_JOINTS, PLAYER_SIZES)}
# the body this run solves on: AG_BODY, which build_weapon_clips.py sets from the clips asked for
# (Npc_ clips on the NPCs' body, everything else on the players'); the NPCs' body if unset, as the
# clips exported before 2026-12-17 were
BODY = os.environ.get("AG_BODY", "npc")
JOINTS, SIZES = BODIES[BODY]
RIGHT_GRIP_ATTACHMENT = cf(0, -0.1578, 0) @ rx(deg(-90))  # on RightHand


def c0(j):
    return cf(*JOINTS[j][2])


def c1(j):
    return cf(*JOINTS[j][3])


def part_from_joint(parent_cf, joint, transform):
    """Part1 = Part0 * C0 * Transform * C1:Inverse()"""
    return parent_cf @ c0(joint) @ transform @ c1(joint).inverted()


def transform_of(joint, parent_cf, child_cf):
    return c0(joint).inverted() @ parent_cf.inverted() @ child_cf @ c1(joint)


# --------------------------------------------------------------------------------------------
# Util/Pose's arm solver, ported line for line (UpperTorso space)
# --------------------------------------------------------------------------------------------

def solve_arm(side, wrist, pole):
    s0, s1 = c0(side + "Shoulder"), c1(side + "Shoulder")
    e0, e1 = c0(side + "Elbow"), c1(side + "Elbow")
    w0 = c0(side + "Wrist")
    upper_local = pos(e0) - pos(s1)
    lower_local = pos(w0) - pos(e1)
    a, b = upper_local.length, lower_local.length
    shoulder = pos(s0)
    to_wrist = wrist - shoulder
    length = to_wrist.length
    direction = to_wrist / length
    d = min(max(length, abs(a - b) + 0.02), a + b - 0.02)
    along = (a * a - b * b + d * d) / (2 * d)
    height = math.sqrt(max(0.0, a * a - along * along))
    bend = pole - direction * pole.dot(direction)
    bend = bend.normalized() if bend.length > 1e-3 else Vector((0, -1, 0))
    elbow = shoulder + direction * along + bend * height
    reach = shoulder + direction * d
    upper_axis = (elbow - shoulder).normalized()
    lower_axis = (reach - elbow).normalized()
    hinge = upper_axis.cross(lower_axis)
    hinge = hinge.normalized() if hinge.length > 1e-3 else Vector((1, 0, 0))
    upper = axis_frame(upper_axis, hinge) @ axis_frame(upper_local, Vector((1, 0, 0))).inverted()
    lower = axis_frame(lower_axis, hinge) @ axis_frame(lower_local, Vector((1, 0, 0))).inverted()
    return upper, lower


def pose_arm(side, upper, lower, hand=None):
    """Joint transforms (rotation-only) for an arm, as Util/Pose's poseArm sets them."""
    sh = rot(c0(side + "Shoulder")).inverted() @ upper @ rot(c1(side + "Shoulder"))
    el = rot(c0(side + "Elbow")).inverted() @ upper.inverted() @ lower @ rot(c1(side + "Elbow"))
    wrist_rotation = (lower.inverted() @ hand) if hand is not None else Matrix.Identity(4)
    wr = rot(c0(side + "Wrist")).inverted() @ wrist_rotation @ rot(c1(side + "Wrist"))
    return {side + "Shoulder": rot(sh), side + "Elbow": rot(el), side + "Wrist": rot(wr)}


def arm_fk(side, transforms, ut=None):
    """Where the arm's parts are (UpperTorso space) for its three joint transforms."""
    ut = ut if ut is not None else Matrix.Identity(4)
    up = part_from_joint(ut, side + "Shoulder", transforms[side + "Shoulder"])
    low = part_from_joint(up, side + "Elbow", transforms[side + "Elbow"])
    hand = part_from_joint(low, side + "Wrist", transforms[side + "Wrist"])
    return {side + "UpperArm": up, side + "LowerArm": low, side + "Hand": hand}


# --------------------------------------------------------------------------------------------
# holds (Config/WeaponHolds) and the frames Util/Pose builds from them
# --------------------------------------------------------------------------------------------

class Hold:
    def __init__(self, hip_grip, aim_grip, yaw_hip, yaw_aim, support, tool_grip, waist_root_rotation):
        self.hip_grip, self.aim_grip = hip_grip, aim_grip
        self.yaw_hip, self.yaw_aim = yaw_hip, yaw_aim
        self.support = support
        self.tool_grip = tool_grip
        # the UpperTorso's rotation relative to the root at this stance (Root * Waist transforms,
        # captured from Util/Pose): the aim frame is the root's rotation at the chest
        self.ut_rel_root = waist_root_rotation

    def weapon(self, aiming):
        """The Handle (gun origin) in UpperTorso space: upperTorso:Inverse() * aimFrame * grip."""
        grip = self.aim_grip if aiming else self.hip_grip
        return self.ut_rel_root[aiming].inverted() @ grip

    def right_pole(self, aiming):
        return self.ut_rel_root[aiming].to_3x3().inverted() @ Vector((0.65, -1, 0.3))

    def left_pole(self, aiming):
        return self.ut_rel_root[aiming].to_3x3().inverted() @ Vector((-0.7, -1, 0.1))


def right_hand_for(weapon, hold):
    """rightHand = weapon * tool.Grip * gripAttachment.CFrame:Inverse()"""
    return weapon @ hold.tool_grip @ RIGHT_GRIP_ATTACHMENT.inverted()


def solve_right(weapon, hold, aiming, pole=None):
    hand = right_hand_for(weapon, hold)
    wrist = hand @ Vector(JOINTS["RightWrist"][3])
    upper, lower = solve_arm("Right", wrist, pole if pole is not None else hold.right_pole(aiming))
    return pose_arm("Right", upper, lower, rot(hand))


def solve_left_point(target, hold, aiming, pole=None):
    """Util/Pose's support hand: the wrist short of the target along the line from the shoulder, the
    hand straight on from the forearm."""
    shoulder = pos(c0("LeftShoulder"))
    hand_length = Vector(JOINTS["LeftWrist"][3]).length + 0.1
    to_target = target - shoulder
    wrist = target - (to_target.normalized() if to_target.length > 1e-3 else Vector()) * hand_length
    upper, lower = solve_arm("Left", wrist, pole if pole is not None else hold.left_pole(aiming))
    return pose_arm("Left", upper, lower, None)


def solve_left_frame(hand, hold, aiming, pole=None):
    """The left hand at a full frame (position and rotation), for holding a magazine or a slide."""
    wrist = hand @ Vector(JOINTS["LeftWrist"][3])
    upper, lower = solve_arm("Left", wrist, pole if pole is not None else hold.left_pole(aiming))
    return pose_arm("Left", upper, lower, rot(hand))


# --------------------------------------------------------------------------------------------
# keyed tracks
# --------------------------------------------------------------------------------------------

def smooth(t):
    return t * t * (3 - 2 * t)


class Track:
    """Keys of (time, value, ease) where value is a Matrix (CFrame), Vector or float. Between keys the
    value eases with the later key's ease: 'smooth', 'in' (accelerate), 'out' (decelerate), 'linear',
    'step' (jump at the key)."""

    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0, *_), (t1, v1, *e) in zip(ks, ks[1:]):
            if t <= t1:
                ease = e[0] if e else "smooth"
                u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
                if ease == "step":
                    return v0 if u < 1 else v1
                u = {"smooth": smooth(u), "in": u * u, "out": 1 - (1 - u) * (1 - u), "linear": u}[ease]
                if isinstance(v0, Matrix):
                    return lerp_cf(v0, v1, u)
                return v0 + (v1 - v0) * u
        return ks[-1][1]


# --------------------------------------------------------------------------------------------
# export
# --------------------------------------------------------------------------------------------

POSE_OF_JOINT = {j: child for j, (_, child, _, _) in JOINTS.items()}


def write_clip(path, name, frames, markers, parts, fps=FPS, loop=False, priority="Action2", regions=None):
    """frames: [(t, {joint or part name: transform Matrix})]. Joint names are turned into the pose
    names Roblox matches (the child part's name); gun parts are already part names. `loop` and
    `priority` go into the KeyframeSequence; `regions` is for information only (Config/Clips.OWNS is
    the authority)."""
    data = {"name": name, "fps": fps, "loop": loop, "priority": priority, "regions": regions or [],
            "markers": markers, "parts": parts, "frames": []}
    for t, poses in frames:
        out = {}
        for k, m in poses.items():
            out[POSE_OF_JOINT.get(k, k)] = components(m)
        data["frames"].append({"t": round(t, 4), "poses": out})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path
