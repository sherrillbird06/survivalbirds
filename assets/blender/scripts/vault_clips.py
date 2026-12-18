"""The vault and the mantle (Config/Clips Body_Vault, Body_Mantle, Body_MantleOneHand): played over
MovementController's procedural move, which carries the HumanoidRootPart along its path (up to just
over the top, across, down) while these key the body around it.

  - Vault (0.42 s, Config/Movement VAULT_TIME): a speed vault. The body gathers and drops low over the
    wall, the left hand plants on the top (from 22% to 36% of the move, world-fixed for the reference
    wall), the hips roll toward the hand and turn so the tucked legs swing through to the right, then
    they reach down for the landing and the knees take it. The right arm isn't keyed: a weapon keeps
    its hold.
  - Mantle (0.6 s, MANTLE_TIME): both hands reach up onto the top and press as the body rises past it,
    the right knee comes up and that foot plants on the top, the left leg follows and the body stands.
    MantleOneHand is the same with the left hand alone (a weapon in the right).

The game's path lifts the root until the feet clear the top by 0.25 studs, so the body has to drop
around the root for a hand to reach the top: the clips are keyed against a reference obstacle (the
vault's 3 stud wall, the mantle's 5 stud ledge, 2 studs ahead) moved along that same path, and every
key of a planted hand or foot is that world point seen from the root at that moment.
`blender -b --factory-startup --python vault_clips.py -- check` reports how far each planted hand is
from its point and how deep any part goes into the obstacle: a hand up to 0.2 (pressing on it), an
arm up to 0.3 (the rig's stud-wide forearm over the edge the hand grips, for a frame or two), the
rest of the body 0.1.

Each clip starts and ends on the rig at rest (every joint at identity: unarmed, Util/Pose leaves the
body alone), with the limbs' IK faded in and out by weight.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402
from action_clips import solve_point  # noqa: E402
from anim_lib import Track, cf, deg, pos, rot, rx, ry, rz  # noqa: E402

I = Matrix.Identity(4)
LEGS = ("Left", "Right")
LEG_JOINTS = [s + j for s in LEGS for j in ("Hip", "Knee", "Ankle")]
ARM_JOINTS = {s: [s + j for j in ("Shoulder", "Elbow", "Wrist")] for s in LEGS}
JOINTS = ["Root", "Waist", "Neck"] + ARM_JOINTS["Right"] + ARM_JOINTS["Left"] + LEG_JOINTS
REST = {j: I.copy() for j in JOINTS}
FRAMES = body_lib.body_frames(REST)
CORNERS = [Vector((x, y, z)) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]


def _sole():
    low = math.inf
    for side in LEGS:
        m, size = FRAMES[side + "Foot"], Vector(A.SIZES[side + "Foot"])
        for c in CORNERS:
            low = min(low, (m @ Vector([a * b for a, b in zip(c, size)])).y)
    return low


SOLE = _sole()  # where the feet stand at rest, in the root's space
RH = -SOLE  # the root's height over the ground (MovementController's rootHeight)
ANKLE = {s: pos(FRAMES[s + "Foot"] @ A.c1(s + "Ankle")) for s in LEGS}  # each ankle at rest
ANKLE_UP = ANKLE["Left"].y - SOLE  # the ankle over the sole
# the game's standing stance, measured in Studio (the feet against the rig's rest): a clip that ends
# standing ends here, or the feet shuffle as it fades into the idle
STAND = {"Right": Vector((0.243, 0, -0.313)), "Left": Vector((-0.265, 0, -0.025))}
PALM = 0.02  # a planted palm's gap over the surface
HAND_HALF = A.SIZES["LeftHand"][1] / 2  # the hand's flat block: its centre over the palm


# ------------------------------------------------------------------------------------------------
# MovementController.tryVault's path, for a reference obstacle (world: the root starts at the origin
# facing -Z, the ground at y = -RH)

class Move:
    def __init__(self, vaulting, height, ahead, thickness, lag=0.0):
        # lag: how far behind its clip the root runs, as a fraction of the move (the AlignPosition
        # follows the path a physics step late: measured a frame on the mantle's fast start)
        self.height, self.ahead, self.thickness, self.lag = height, ahead, thickness, lag
        over = height + 0.25  # overTop: the feet 0.25 over the top
        if vaulting:
            landing_z = -(ahead + 3.5 + 1)  # MAX_THICKNESS + 1 past the face
            mid_z = (-ahead + landing_z) / 2
            self.points = [Vector((0, 0, 0)), Vector((0, over, 0)), Vector((0, over, mid_z)),
                           Vector((0, 0, landing_z))]
        else:
            self.points = [Vector((0, 0, 0)), Vector((0, over, 0)), Vector((0, height, -(ahead + 0.6 + 1)))]
        self.top = -RH + height
        self.box = (Vector((-4, -RH, -ahead - thickness)), Vector((4, self.top, -ahead)))  # min, max

    def root(self, u):
        """The root's position at phase u: the eased alpha along the polyline."""
        u = max(u - self.lag, 0.0)
        p = 1 - (1 - u) ** 2
        lengths = [(b - a).length for a, b in zip(self.points, self.points[1:])]
        left = sum(lengths) * p
        for (a, b), seg in zip(zip(self.points, self.points[1:]), lengths):
            if left <= seg and seg > 0:
                return a.lerp(b, left / seg)
            left -= seg
        return self.points[-1].copy()

    def seen(self, point, u):
        """A world point in the root's space at phase u."""
        return Vector(point) - self.root(u)


VAULT_MOVE = Move(True, 3.6, 2.0, 0.6)  # the slice's garden fence (TownSection Picket: 3.6 tall, 0.6 thick)
MANTLE_MOVE = Move(False, 5.21, 1.0, 2.45, lag=1 / 60 / 0.6)  # the slice's yard bin (5.21 tall, 2.45 deep), Config Vault.MANTLE_AHEAD


# ------------------------------------------------------------------------------------------------

def _track(keys):
    return Track([(u, Vector(v) if not isinstance(v, (int, float)) else float(v), *e) for u, v, *e in keys])


class ClimbClip:
    """Keys over the phase 0..1:
      - root: (u, move, turn) the LowerTorso moved from rest (studs, root space) and turned (degrees:
        pitch, yaw, roll; pitch - leans forward, roll + leans left);
      - waist: (u, turn) the UpperTorso's turn on it;
      - feet / hands: {side: (u, point)} an ankle / a hand reaching for a point in the root's space;
        knees / elbows: {side: (u, pole)} the way the knee / elbow bends; leg_weight / arm_weight:
        {side: (u, w)} how far the limb goes from rest to its reach."""

    body = True
    aiming = False
    parts = {}
    weapon_id = "Body"
    hold = None
    loop = False
    priority = "Action4"
    fps = 60

    class stance:
        t = REST

    def __init__(self, name, duration, move, keys, sides, markers=None, tail=0.0, tail_speed=0.0, tail_still=0.0):
        # a tail (Config/Clips MOVE_TAIL) plays on after the move (its keys span `duration`): the last
        # pose held, the feet standing on their spots of the ground as the body walks on at
        # tail_speed after standing still for tail_still (the Humanoid lands from the move's Freefall),
        # while the clip fades out over the gait loop
        self.span, self.tail, self.tail_speed, self.tail_still = duration, tail, tail_speed, tail_still
        self.name, self.duration, self.move, self.sides = name, duration + tail, move, sides
        self.markers = markers or []
        self.regions = (["leftArm", "rightArm"] if len(sides) == 2 else ["leftArm"]) + ["waist", "stance", "gait"]
        self.export_joints = set(["Root", "Waist"] + LEG_JOINTS + [j for s in sides for j in ARM_JOINTS[s]])
        self.root_move = _track([(u, m, *e) for u, m, _, *e in keys["root"]])
        self.root_turn = _track([(u, t, *e) for u, _, t, *e in keys["root"]])
        self.waist = _track(keys["waist"])
        self.feet = {s: _track(k) for s, k in keys["feet"].items()}
        self.knees = {s: _track(k) for s, k in keys["knees"].items()}
        self.leg_weight = {s: _track(k) for s, k in keys["leg_weight"].items()}
        self.hands = {s: _track(k) for s, k in keys["hands"].items() if s in sides}
        self.elbows = {s: _track(k) for s, k in keys["elbows"].items() if s in sides}
        self.arm_weight = {s: _track(k) for s, k in keys["arm_weight"].items() if s in sides}
        self.palm = {s: _track(keys.get("palm", {}).get(s, [(0.0, 0.0)])) for s in sides}

    def walked(self, t):
        """How far the body has walked on past the move's end, t seconds into the clip."""
        return self.tail_speed * max(t - self.span - self.tail_still, 0.0)

    def sample(self, t):
        u = min(max(t / self.span, 0.0), 1.0)
        slip = Vector((0, 0, self.walked(t)))
        poses = dict(REST)
        turn = self.root_turn.at(u)
        lower_torso = FRAMES["LowerTorso"] @ cf(*self.root_move.at(u)) @ body_lib.turn(turn)
        poses["Root"] = A.transform_of("Root", I, lower_torso)
        poses["Waist"] = body_lib.turn(self.waist.at(u))
        upper_torso = A.part_from_joint(lower_torso, "Waist", poses["Waist"])

        for side in LEGS:
            w = max(0.0, min(1.0, self.leg_weight[side].at(u)))
            if w <= 0:
                continue
            target = self.feet[side].at(u) + slip
            hip = pos(lower_torso @ A.c0(side + "Hip"))
            upper, lower = body_lib.solve_leg(side, hip, target, self.knees[side].at(u).normalized())
            thigh = body_lib.placed(upper, pos(A.c1(side + "Hip")), hip)
            shin = body_lib.placed(lower, pos(A.c1(side + "Knee")), pos(thigh @ A.c0(side + "Knee")))
            foot = body_lib.placed(I, pos(A.c1(side + "Ankle")), pos(shin @ A.c0(side + "Ankle")))
            reach = {side + "Hip": rot(A.transform_of(side + "Hip", lower_torso, thigh)),
                     side + "Knee": rot(A.transform_of(side + "Knee", thigh, shin)),
                     side + "Ankle": rot(A.transform_of(side + "Ankle", shin, foot))}
            for j, m in reach.items():
                poses[j] = A.lerp_cf(REST[j], m, w)

        to_ut = upper_torso.inverted()
        ut_turn = upper_torso.to_3x3().inverted()
        for side in self.sides:
            w = max(0.0, min(1.0, self.arm_weight[side].at(u)))
            if w <= 0:
                continue
            target, pole = self.hands[side].at(u), ut_turn @ self.elbows[side].at(u).normalized()
            reach = solve_point(side, to_ut @ target, pole)
            flat = max(0.0, min(1.0, self.palm[side].at(u)))
            if flat > 0:  # the palm laid flat on the surface at the target, the wrist bent to it
                hand = to_ut @ cf(*(target + Vector((0, HAND_HALF, 0))))
                upper, lower = A.solve_arm(side, hand @ Vector(A.JOINTS[side + "Wrist"][3]), pole)
                laid = A.pose_arm(side, upper, lower, rot(hand))
                reach = {j: A.lerp_cf(reach[j], laid[j], flat) for j in ARM_JOINTS[side]}
            for j in ARM_JOINTS[side]:
                poses[j] = A.lerp_cf(REST[j], reach[j], w)
        return poses, None, {}

    def scenery(self, t):
        """The reference obstacle and the ground in the root's space at time t (for the contact sheet)."""
        u = min(max(t / self.span, 0.0), 1.0)
        lo, hi = self.move.box
        r = self.move.root(u)
        return [("Obstacle", hi - lo, cf(*((lo + hi) / 2 - r)), (0.5, 0.46, 0.4, 1)),
                ("Ground", Vector((12, 0.02, 16)), cf(0, -RH - 0.01 - r.y, -4 - r.z), (0.42, 0.43, 0.45, 1))]


def over(points, turn, waist, sides, lift):
    """The LowerTorso's move (root space) that puts the shoulders (their midpoint, for both sides) `lift`
    over the hands' points, at this turn of the hips and the waist: a planted arm comes straight down
    onto its hand."""
    lt = FRAMES["LowerTorso"] @ body_lib.turn(turn)
    ut = A.part_from_joint(lt, "Waist", body_lib.turn(waist))
    shoulders = sum((pos(ut @ A.c0(s + "Shoulder")) for s in sides), Vector()) / len(sides)
    hands = sum((Vector(points[s]) for s in sides), Vector()) / len(sides)
    return tuple(hands + Vector(lift) - shoulders)


def planted(move, point, start, end, step=0.02):
    """Keys holding a limb on a world point from phase start to end (linear between, so it stays put)."""
    n = max(1, round((end - start) / step))
    return [(start + (end - start) * k / n, move.seen(point, start + (end - start) * k / n), "linear")
            for k in range(n + 1)]


# ------------------------------------------------------------------------------------------------
# the vault

def vault():
    m = VAULT_MOVE
    hand = Vector((-0.75, m.top + PALM, -m.ahead - m.thickness / 2))  # the left palm on the rail's top
    on, off = 0.19, 0.31
    plant = planted(m, hand, on, off)
    land = m.points[-1]  # where the path sets the root down
    right_down = Vector((ANKLE["Right"].x, -RH + ANKLE_UP, land.z + 0.5))
    left_down = Vector((ANKLE["Left"].x, -RH + ANKLE_UP, land.z - 0.5))
    waist_keys = [(0.0, (0, 0, 0)), (0.1, (-6, 0, 0)), (0.25, (-10, 12, 6)), (0.5, (-6, 6, 0)), (1.0, (0, 0, 0))]
    waist = _track(waist_keys)
    # over the hand: the hips roll toward it and turn away as the legs swing through to the right,
    # the chest coming up off it as the body passes
    over_hand = []
    for k in range(5):
        u = on + (off - on) * k / 4
        turn = Vector((-40, -12, 8)).lerp(Vector((-18, -30, 8)), k / 4)
        lift = Vector((0.05, 1.9, 0.15))
        move = over({"Left": m.seen(hand, u)}, turn, waist.at(u), ["Left"], lift)
        over_hand.append((u, move, tuple(turn), "linear"))
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (0.1, (0, -0.45, 0.05), (-22, 0, 6))] + over_hand
                + [(0.38, (0.1, -1.2, 0.3), (-12, -26, 10)),
                   (0.5, (0, -0.8, 0.1), (-10, -14, 4)),
                   (0.75, (0, -0.55, 0), (-8, -4, 0)),
                   (0.86, (0, -0.7, 0.05), (-12, 0, 0)),  # the knees take the landing
                   (1.0, (0, -0.2, 0), (-6, 0, 0))],  # and it walks off
        "waist": waist_keys,
        # the right foot comes down first just past the landing point and stays on it, the left steps
        # on ahead of it: at the end the left is where the walk's is 0.555 into its cycle (planted
        # 0.5 ahead) and the right where it lifts off behind (Config/Clips GAIT_ENTRY)
        "feet": {
            "Left": [(0.0, ANKLE["Left"]), (0.1, (-0.45, -3.05, 0.35)), (0.19, (0.6, -2.55, -0.25)),
                     (0.25, (1.1, -2.35, -0.5)), (0.33, (0.95, -2.5, -0.95)), (0.5, (0.05, -3.1, -0.75)),
                     (0.75, m.seen(left_down, 0.75) + Vector((0, 0.5, 0.3))),
                     (0.88, m.seen(left_down, 0.88) + Vector((0, 0.08, 0)))] + planted(m, left_down, 0.92, 1.0),
            "Right": [(0.0, ANKLE["Right"]), (0.1, (0.5, -2.5, -0.55)), (0.19, (1.2, -2.3, -0.4)),
                      (0.25, (1.75, -2.35, -0.2)), (0.33, (1.5, -2.6, -0.85)), (0.5, (0.75, -3.0, -0.55)),
                      (0.72, m.seen(right_down, 0.72) + Vector((0, 0.3, -0.1)))] + planted(m, right_down, 0.8, 1.0),
        },
        "knees": {"Left": [(0.0, (0, 0, -1)), (0.19, (0.7, 0.2, -0.7)), (0.5, (0.3, 0, -1)), (0.75, (0, 0, -1))],
                  "Right": [(0.0, (0, 0, -1)), (0.19, (0.7, 0.3, -0.7)), (0.5, (0.3, 0, -1)), (0.75, (0, 0, -1))]},
        "leg_weight": {s: [(0.0, 0.0), (0.1, 1.0), (1.0, 1.0)] for s in LEGS},
        "hands": {"Left": [(0.0, (-1.4, -0.9, 0)), (0.1, (-1.0, -1.5, -1.3))] + plant
                  + [(0.45, (-1.5, -1.2, 0.5)), (1.0, (-1.4, -0.9, 0))]},
        "elbows": {"Left": [(0.0, (-0.7, -1, 0.1)), (on, (-0.5, 0, 1)), (off, (-0.5, 0, 1)), (0.45, (-0.7, -1, 0.1))]},
        "arm_weight": {"Left": [(0.0, 0.0), (0.1, 0.85), (on, 1.0), (off, 1.0), (0.5, 0.0), (1.0, 0.0)]},
        "palm": {"Left": [(0.0, 0.0), (0.14, 0.0), (on, 1.0), (off, 1.0), (0.4, 0.0)]},
    }
    return ClimbClip("Body_Vault", 0.42, m, keys, ["Left"], markers=[["Land", 0.42 * 0.8], ["Out", 0.42]],
                     tail=0.12, tail_speed=12, tail_still=0.05)  # walking off, 3 frames after


# ------------------------------------------------------------------------------------------------
# the mantle

def mantle(one_hand=False):
    m = MANTLE_MOVE
    # the hands hook the edge (the forearms stay in front of the face)
    palms = {s: Vector((x, m.top + PALM, -m.ahead - 0.1)) for s, x in (("Left", -0.75), ("Right", 0.75))}
    step = Vector((0.45, m.top + ANKLE_UP + 0.03, -m.ahead - 1.25))  # the right foot up on the top
    follow = Vector((-0.5, m.top + ANKLE_UP + 0.03, -m.ahead - 1.55))  # the left foot beside it
    # it ends in the game's standing stance on the top, each foot stepping into it in turn
    end = m.root(1.0)
    stand = {s: end + ANKLE[s] + STAND[s] for s in LEGS}
    on, off = 0.1, 0.28
    waist_keys = [(0.0, (0, 0, 0)), (0.08, (-8, 0, 0)), (0.28, (-16, 4, 0)), (0.52, (-8, 0, 0)), (1.0, (0, 0, 0))]
    waist = _track(waist_keys)
    # the shoulders behind and under the hands as they take the top, coming up over them to press
    pull = []
    for u, turn, lift in ((0.1, (-16, 0, 0), (0, 0.35, 1.5)), (0.16, (-24, 0, 0), (0, 0.9, 1.1)),
                          (0.22, (-32, -3, 0), (0, 1.5, 0.6)), (0.28, (-38, -6, 0), (0, 1.85, 0.25))):
        seen = {s: m.seen(p, u) for s, p in palms.items()}
        pull.append((u, over(seen, turn, waist.at(u), ["Left", "Right"], lift), turn, "linear"))
    # up in front of the face first (the body rises a stud from it), then over onto the top
    hands = {s: [(0.0, (x * 2, -0.85, 0)), (0.03, (x * 1.5, 0.7, -0.05)), (0.045, (x * 1.15, 1.75, -0.3)), (0.06, m.seen(p, 0.06) + Vector((0, 0.3, 0.2)))]
             + planted(m, p, on, off)
             + [(0.42, (x * 1.6, -1.2, 0.2)), (1.0, (x * 1.9, -0.9, 0))]
             for (s, p), x in zip(palms.items(), (-0.75, 0.75))}
    keys = {
        "root": [(0.0, (0, 0, 0), (0, 0, 0)), (m.lag + 0.005, (0, 0, 0), (0, 0, 0)),
                 (0.05, (0, -0.05, 0.5), (-8, 0, 0))] + pull
                + [(0.4, (0, -1.0, -0.3), (-30, -8, 0)),
                   (0.52, (0, -0.8, -0.2), (-20, -4, 0)),
                   (0.7, (0, -0.55, -0.1), (-12, 0, 0)),
                   (0.85, (0, -0.25, 0), (-5, 0, 0)),
                   (1.0, (0, 0, 0), (0, 0, 0))],
        "waist": waist_keys,
        "feet": {
            # the feet stay on the ground until the root, a physics step behind, starts up (m.lag)
            "Right": [(0.0, ANKLE["Right"]), (m.lag + 0.005, ANKLE["Right"]), (0.1, (0.5, -3.0, 0.25)), (0.28, (0.5, -2.6, -0.15)),
                      (0.35, (0.5, -2.0, -0.4)), (0.4, (0.5, -2.3, -1.1)), (0.5, m.seen(step, 0.5) + Vector((0, 0.3, 0.1)))]
                     + planted(m, step, 0.58, 0.74)
                     + [(0.81, m.seen(step.lerp(stand["Right"], 0.5), 0.81) + Vector((0, 0.2, 0)))]
                     + planted(m, stand["Right"], 0.88, 1.0),
            "Left": [(0.0, ANKLE["Left"]), (m.lag + 0.005, ANKLE["Left"]), (0.1, (-0.5, -3.05, 0.35)), (0.28, (-0.5, -2.95, 0.55)),
                     (0.5, (-0.5, -2.65, 0.3)), (0.62, (-0.5, -2.55, -0.45))] + planted(m, follow, 0.74, 0.88)
                    + [(0.94, m.seen(follow.lerp(stand["Left"], 0.5), 0.94) + Vector((0, 0.12, 0))),
                       (1.0, m.seen(stand["Left"], 1.0))],
        },
        "knees": {s: [(0.0, (0, 0, -1)), (1.0, (0, 0, -1))] for s in LEGS},
        "leg_weight": {s: [(0.0, 0.0), (0.08, 1.0), (1.0, 1.0)] for s in LEGS},  # held to the end: it ends in the stance
        "hands": hands,
        "elbows": {"Left": [(0.0, (-0.7, -1, 0.1)), (on, (-0.4, -1, 0.3)), (0.22, (-0.5, 0, 1)), (0.42, (-0.7, -1, 0.1))],
                   "Right": [(0.0, (0.7, -1, 0.1)), (on, (0.4, -1, 0.3)), (0.22, (0.5, 0, 1)), (0.42, (0.7, -1, 0.1))]},
        # the reach starts from the hanging arm itself (a turn blended toward the raised arm swings it
        # out through the face)
        "arm_weight": {s: [(0.0, 0.0), (0.02, 1.0), (off, 1.0), (0.48, 0.0), (1.0, 0.0)] for s in LEGS},
        "palm": {s: [(0.0, 0.0), (0.03, 0.0), (0.07, 1.0), (off, 1.0), (0.38, 0.0)] for s in LEGS},
    }
    sides = ["Left"] if one_hand else ["Left", "Right"]
    return ClimbClip("Body_MantleOneHand" if one_hand else "Body_Mantle", 0.6, m, keys, sides)


def review_phases(clip):
    return [0.12, 0.25, 0.32, 0.5, 0.9] if clip.name == "Body_Vault" else [0.07, 0.2, 0.3, 0.5, 0.75]


CLIPS = [vault, lambda: mantle(False), lambda: mantle(True)]


# ------------------------------------------------------------------------------------------------

def check():
    """How far each planted hand and foot is from its point while planted, and the deepest any part of
    the body goes into the reference obstacle."""
    ok = True
    for make in CLIPS:
        clip = make()
        worst_reach, worst_in, at_in, worst_hand, worst_arm = 0.0, 0.0, "", 0.0, 0.0
        lo, hi = clip.move.box
        for k in range(61):
            u = k / 60
            poses, _, _ = clip.sample(u * clip.span)
            frames = body_lib.body_frames(poses)
            r = clip.move.root(u)
            for side in clip.sides:
                if clip.arm_weight[side].at(u) >= 0.999 and clip.palm[side].at(u) >= 0.999:  # planted
                    hand = pos(frames[side + "Hand"]) + frames[side + "Hand"].to_3x3() @ Vector((0, -0.1, 0))
                    worst_reach = max(worst_reach, (hand - clip.hands[side].at(u)).length)
            for name, m in frames.items():
                if name == "HumanoidRootPart" or name not in A.SIZES:
                    continue
                size = Vector(A.SIZES[name])
                for c in CORNERS:
                    p = m @ Vector([a * b for a, b in zip(c, size)]) + r
                    if all(lo[i] < p[i] < hi[i] for i in range(3)):
                        depth = min(min(p[i] - lo[i], hi[i] - p[i]) for i in range(3))
                        if name.endswith("Hand"):  # a planted hand presses on the top
                            worst_hand = max(worst_hand, depth)
                        elif name.endswith("Arm"):  # the rig's stud-wide forearm on the edge it grips
                            worst_arm = max(worst_arm, depth)
                        elif depth > worst_in:
                            worst_in, at_in = depth, f"{name} u={u:.2f}"
        # each foot's travel over the ground while it stands on it (into the tail, the body walking on)
        slide = {}
        for side in LEGS:
            anchor, worst = None, 0.0
            for k in range(73):
                t = clip.duration * k / 72
                poses, _, _ = clip.sample(t)
                foot = body_lib.body_frames(poses)[side + "Foot"]
                r = clip.move.root(min(t / clip.span, 1.0)) + Vector((0, 0, -clip.walked(t)))
                sole = min((foot @ Vector([a * b for a, b in zip(c, A.SIZES[side + "Foot"])])).y for c in CORNERS) + r.y
                ground = pos(foot) + r
                if sole <= -RH + 0.06:
                    anchor = anchor or ground
                    worst = max(worst, (Vector((ground.x, 0, ground.z)) - Vector((anchor.x, 0, anchor.z))).length)
                else:
                    anchor = None
            slide[side] = worst
        print(f"{clip.name}: hand off its point {worst_reach:.3f} | a hand into the top {worst_hand:.3f}"
              f" | an arm on the edge {worst_arm:.3f} | deepest the body goes into the obstacle {worst_in:.3f} {at_in}"
              f" | feet slide L {slide['Left']:.3f} R {slide['Right']:.3f}")
        ok = ok and worst_reach <= 0.15 and worst_hand <= 0.2 and worst_arm <= 0.3 and worst_in <= 0.1
        ok = ok and (clip.name != "Body_Vault" or max(slide.values()) < 0.2)
    print("VAULT CHECK ok" if ok else "VAULT CHECK failed")
    return ok


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "check" in args:
        sys.exit(0 if check() else 1)
