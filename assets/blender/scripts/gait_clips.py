"""The gait loops (Config/Clips GAIT): the jog (Walk, 12 studs/s), the sprint (Run, 21) and the
crouched run (CrouchWalk, 7), each with the arms (nothing in hand) and without (Legs: a weapon's hold
keeps the arms), one whole cycle of two steps, built to the reference pack's "Fluid animation" sheet.

Cadence comes first (sheet A): the cycle is a whole number of 60 fps frames near the sheet's steps
per second, and the stride is what the speed covers in it. Contact is what the legs can reach with
the foot planted (the owner's call, 2026-12-18: the sheet's 0.19 s jog contact would sweep 2.28 studs
under a 1.748 stud leg; the planted foot keeps the cadence and leaves the ground for longer).

How a loop is made:
  - feet (C7): while a foot carries the body its toe edge stays put on the ground (it moves back at
    exactly the body's speed in the HumanoidRootPart's space); the foot lands a little toe-down,
    the heel drops to the floor at Down and rises through the push, rolling about that edge, with no
    jolt where the roll starts or ends. In the air the thigh and the knee are keyed (each passes one
    key between the contacts' angles on smooth quintic curves); near each contact the swing hands
    over to the stance carried on (the toe still going back at the body's speed and turning at its
    contact rate), so the leg meets and leaves the ground with the stance's own speeds. A lift bump
    carries the foot clear; the crouch also keeps its sole off the floor through the swing.
  - hips (C3, D8): the centre of mass rises and falls as the ground pushes it (a smooth force under
    each planted foot, gravity in the air), so it flies a true parabola, drops fast into Down and
    rises slowly; the Root's height is solved each frame so the rig's own centre of mass follows it.
  - pelvis, chest, head and arms (B, C1, C2, C6): each a few harmonics, each timed after the part
    that drives it (chest after pelvis, head after chest, upper arm after the opposite thigh, then
    forearm, then hand), the chest turning against the pelvis (C2), the head steadied.
  - a spring pass (C5) over the waist, neck, shoulders, elbows and wrists, run three cycles and
    blended over the keys; the two steps differ a little (C4).
  - the legs reach the feet by IK; every frame is baked (C9), the last equal to the first.

`blender -b --factory-startup --python gait_clips.py -- check` prints the section D table per loop.
"""

import math
import os
import sys

os.environ.setdefault("AG_BODY", "player")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Euler, Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402
from anim_lib import deg, pos, rot, rx, ry, rz  # noqa: E402

I = Matrix.Identity(4)
FPS = 60
JOINTS = ["Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow",
          "LeftWrist", "LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle"]
LEGS = ["LeftHip", "LeftKnee", "LeftAnkle", "RightHip", "RightKnee", "RightAnkle"]
ARMS = ["RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist"]
SIDES = ("Right", "Left")
LEG = 0.822 + 0.926  # L, the player's leg (anim_lib.PLAYER_JOINTS)
CORNERS = [Vector((x, y, z)) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]
KNEE_POLE = Vector((0, -0.15, -1)).normalized()  # the knees bend forward (the body faces -Z)
TOE = Vector((0, -0.15, -0.5))  # the foot's toe edge (front, bottom), foot space
ANKLE_IN_FOOT = Vector((0, A.JOINTS["RightAnkle"][3][1], 0))
FROM_TOE = ANKLE_IN_FOOT - TOE  # the ankle from the toe edge, foot space
THIGH = (A.pos(A.c0("RightKnee")) - A.pos(A.c1("RightHip"))).length
SHIN = (A.pos(A.c0("RightAnkle")) - A.pos(A.c1("RightKnee"))).length
# share of the body's mass (sheet D8), the torso's 50 split by volume
MASS = {"UpperTorso": 40, "LowerTorso": 10, "Head": 8, "LeftUpperLeg": 10, "RightUpperLeg": 10,
        "LeftLowerLeg": 4.5, "RightLowerLeg": 4.5, "LeftFoot": 1.5, "RightFoot": 1.5, "LeftUpperArm": 3,
        "RightUpperArm": 3, "LeftLowerArm": 2, "RightLowerArm": 2, "LeftHand": 0.6, "RightHand": 0.6}
MASS_SUM = sum(MASS.values())

REST = {j: I.copy() for j in JOINTS}
REST_FRAMES = body_lib.body_frames(REST)


def lowest_corner(frame, part):
    size = Vector(A.SIZES[part])
    return min((frame @ Vector([c * k for c, k in zip(corner, size)])).y for corner in CORNERS)


GROUND = min(lowest_corner(REST_FRAMES[s + "Foot"], s + "Foot") for s in SIDES)
REST_ANKLE_X = {s: A.pos(REST_FRAMES[s + "Foot"] @ A.c1(s + "Ankle")).x for s in SIDES}
STAND_HIP_Y = A.pos(REST_FRAMES["LowerTorso"] @ A.c0("RightHip")).y

# One loop per kind. Angles in degrees, lengths in studs unless marked L.
#   frames: the cycle; contact: of a cycle each foot carries the body; centre: the middle of the
#   ankle's travel over a contact (+Z behind the HumanoidRootPart); land_tilt / push_tilt: the foot's toe-down tilt as it
#   lands and leaves; flat: the stretch of the contact the heel is down; reach: the most the stance
#   leg straightens (of its length) or drop: the pelvis's mean drop under standing (L); g and force:
#   the centre of mass's gravity and the shape of the push under each foot; swing_knee and
#   swing_thigh: the swing's key for each (deg, where in the swing, sharpness); land_ease /
#   push_ease: the tilt's speed at the ends of the roll (of its mean); blend: how much of the swing
#   (after leaving, before landing) hands over to the stance carried on; carry: how long (phase) the
#   carried foot's turn eases off; rise: how fast the carried toe rises; clear: the sole's least
#   height mid-swing (crouch); lift: the ankle raised as the leg reaches (studs, peak); toe: the
#   toe's lift (deg, peak); chest_lag: the chest after the pelvis (steps).
SPEC = {
    "Walk": {
        "speed": 12, "frames": 38, "contact": 0.23, "centre": 0.1, "land_tilt": 12, "land_ease": 2.2, "push_tilt": 30, "push_ease": 1.5,
        "flat": (0.2, 0.45), "reach": 0.988, "g": 19, "force": (2, 3), "width": 0.9,
        "blend": (0.12, 0.1), "carry": (0.12, 0.08), "rise": 40, "swing_knee": (100, 0.4, 1.0),
        "swing_thigh": (54, 0.72, 1.0), "lift": (0.15, 0.8), "toe": (-14, 0.62),
        "lean": 12, "pelvis_pitch": 1.6, "side": 0.034, "yaw": 6, "roll": 4.5, "surge": 0.02,
        "chest_yaw": 7.0, "chest_phase": 154, "head_nod": 3,
        "arm_lags": (0.03, 0.22, 0.29), "arm_fwd": 24, "arm_back": 34, "arm_out": 8, "arm_in": -40, "arm_cross": 6,
        "elbow": (87, 6.5), "wrist": (-6, 8),
    },
    "Run": {
        "speed": 21, "frames": 28, "contact": 0.19, "centre": 0.08, "land_tilt": 12, "land_ease": 2.0, "push_tilt": 32, "push_ease": 1.5,
        "flat": (0.28, 0.42), "reach": 0.995, "g": 25.6, "force": (2, 3), "width": 0.92,
        "blend": (0.12, 0.1), "carry": (0.12, 0.08), "rise": 40, "swing_knee": (125, 0.38, 1.0),
        "swing_thigh": (60, 0.72, 1.0), "lift": (0.15, 0.8), "toe": (-16, 0.64),
        "lean": 17, "pelvis_pitch": 2.0, "side": 0.028, "yaw": 7.0, "roll": 3.5, "surge": 0.025,
        "chest_yaw": 9.1, "chest_phase": 165, "chest_lag": 0.16, "head_nod": 3,
        "arm_lags": (0.0, 0.22, 0.34), "arm_fwd": 46, "arm_back": 43, "arm_out": 9, "arm_in": -38, "arm_cross": 8,
        "elbow": (84, 12), "wrist": (-8, 10),
    },
    "CrouchWalk": {
        "speed": 7, "frames": 42, "contact": 0.53, "centre": 0.0, "land_tilt": 8, "land_ease": 1.0, "push_tilt": 12, "push_ease": 1.5,
        "flat": (0.25, 0.62), "drop": 0.48, "g": 6, "force": (2, 2), "width": 0.96,
        "blend": (0.15, 0.08), "carry": (0.1, 0.08), "rise": 20, "clear": 0.12, "swing_knee": (115, 0.35, 1.0),
        "swing_thigh": (42, 0.6, 1.0), "lift": (0.08, 0.75), "toe": (-10, 0.55),
        "lean": 38, "pelvis_pitch": 1.0, "side": 0.04, "yaw": 3, "roll": 2.5, "surge": 0.01,
        "chest_yaw": 0.6, "chest_phase": 60, "head_nod": 2.5,
        "arm_lags": (0.03, 0.12, 0.26), "arm_fwd": 34, "arm_back": -4, "arm_out": 4, "arm_in": -35, "arm_cross": 6,
        "elbow": (80, 8), "wrist": (-4, 5),
    },
}
ANKLE_FLAT = GROUND + 0.252  # the ankle's height with the foot flat on the ground
ASYM_TIME = 0.7  # the left foot lands this many frames late (C4)
ASYM_AMP = 0.045  # arms and spine of the second step differ this much (C4)
SPRING = {"f": 3.0, "z": 0.5, "r": 1.5, "blend": 0.45}  # C5


def wave(theta, h2=0.0, p2=0.0, h3=0.0, p3=0.0):
    """A fundamental with its 2nd and 3rd harmonics (C3: never one pure sine). Side-to-side motion
    per cycle (yaw, roll, sway) takes only odd harmonics, so the second step mirrors the first."""
    return math.cos(theta) + h2 * math.cos(2 * theta + p2) + h3 * math.cos(3 * theta + p3)


def bump(s, m, n):
    """s^m (1-s)^n scaled to peak at 1: zero with its first derivatives at the ends."""
    if s <= 0 or s >= 1:
        return 0.0
    peak = m / (m + n)
    return (s ** m * (1 - s) ** n) / (peak ** m * (1 - peak) ** n)


def bump_exponents(peak, order=3):
    """m, n, both at least `order` (smooth to the 2nd derivative at the ends), peaking at `peak`."""
    if peak <= 0.5:
        return order, order * (1 - peak) / peak
    return order * peak / (1 - peak), order


def ease(x, k=1.5):
    """0 to 1 leaving 0 with no speed, acceleration or jerk and arriving at speed k (of the mean) with
    no acceleration or jerk, so a foot rolls onto and off the ground still turning but without a jolt."""
    if k not in _EASE:
        rows = Matrix(((1, 1, 1, 1), (4, 5, 6, 7), (12, 20, 30, 42), (24, 60, 120, 210)))
        _EASE[k] = list(rows.inverted() @ Vector((1, k, 0, 0)))
    a, b, c, d = _EASE[k]
    return x ** 4 * (a + x * (b + x * (c + x * d)))


_EASE = {}


def smoothstep(x):
    """0 to 1 with no speed or acceleration at either end."""
    return x * x * x * (10 - 15 * x + 6 * x * x)


def quintic(s, p0, v0, a0, p1, v1, a1):
    s2, s3, s4, s5 = s * s, s ** 3, s ** 4, s ** 5
    h0 = 1 - 10 * s3 + 15 * s4 - 6 * s5
    h1 = s - 6 * s3 + 8 * s4 - 3 * s5
    h2 = 0.5 * s2 - 1.5 * s3 + 1.5 * s4 - 0.5 * s5
    h3 = 0.5 * s3 - s4 + 0.5 * s5
    h4 = -4 * s3 + 7 * s4 - 3 * s5
    h5 = 10 * s3 - 15 * s4 + 6 * s5
    return h0 * p0 + h1 * v0 + h2 * a0 + h3 * a1 + h4 * v1 + h5 * p1


def through_key(s, start, key, end):
    """A swing curve from one contact's value to the next through one key (degrees, where in the
    swing, sharpness: its bend there against a parabola's), leaving and arriving at rest (the
    stance carried on supplies the speeds near the contacts). C2 throughout."""
    value, at, sharp = key
    value = math.radians(value)
    bend = -sharp * ((value - start) / (at * at) + (value - end) / ((1 - at) * (1 - at)))
    if s <= at:
        return quintic(s / at, start, 0.0, 0.0, value, 0.0, bend * at * at)
    k = 1 - at
    return quintic((s - at) / k, value, 0.0, bend * k * k, end, 0.0, 0.0)


def euler_of(m):
    return m.to_3x3().to_euler("XYZ")


def matrix_of(e):
    return Euler(e, "XYZ").to_matrix().to_4x4()


class Gait:
    """One loop's every frame, baked."""

    def __init__(self, kind, spec=None):
        self.kind = kind
        self.p = dict(SPEC[kind], **(spec or {}))
        self.n = self.p["frames"]
        self.cycle = self.n / FPS
        self.speed = self.p["speed"]
        self.contact = self.p["contact"]
        self.left_at = 0.5 + ASYM_TIME / self.n
        self.sweep = self.speed * self.contact * self.cycle
        self.com_target = self._com_curve()
        self._bake()

    def offset(self, side):
        return 0.0 if side == "Right" else self.left_at

    # ---------------------------------------------------------------- feet

    def tilt(self, p):
        """The planted foot's toe-down tilt (deg) at p (0..contact): landing tilted, the heel down
        through `flat`, rising through the push (C7)."""
        c = self.contact
        f0, f1 = self.p["flat"][0] * c, self.p["flat"][1] * c
        if p < f0:
            return self.p["land_tilt"] * ease(1 - p / f0, self.p["land_ease"])
        if p <= f1:
            return 0.0
        return self.p["push_tilt"] * ease((p - f1) / (c - f1), self.p["push_ease"])

    def ankle_back(self, tilt):
        """How far the ankle sits behind the toe edge with the foot tilted `tilt` degrees toe-down."""
        t = math.radians(tilt)
        return FROM_TOE.z * math.cos(t) - FROM_TOE.y * math.sin(t)

    @property
    def land(self):
        """Where the toe edge comes down: the ankle's travel over the contact centred on `centre`."""
        travel = self.sweep - (self.ankle_back(self.p["land_tilt"]) - self.ankle_back(self.p["push_tilt"]))
        return self.p["centre"] - travel / 2 - self.ankle_back(self.p["land_tilt"])

    def pivot(self, side, p):
        return Vector((REST_ANKLE_X[side] * self.p["width"], GROUND, self.land + self.speed * p * self.cycle))

    def stance(self, side, p):
        """Ankle and tilt while planted: the toe edge moves back at exactly the body's speed."""
        turn = rx(deg(-self.tilt(p)))
        return self.pivot(side, p) + turn.to_3x3() @ FROM_TOE, self.tilt(p)

    # ---------------------------------------------------------------- the swing, as a leg is keyed

    def set_heights(self, heights):
        """The Root's height per frame, and its trigonometric interpolant (so the hips have a
        position and speed at any phase)."""
        self.heights = heights
        n = len(heights)
        self._hc = []
        for k in range(n // 2 + 1):
            re = sum(h * math.cos(2 * math.pi * k * i / n) for i, h in enumerate(heights)) * 2 / n
            im = sum(h * math.sin(2 * math.pi * k * i / n) for i, h in enumerate(heights)) * 2 / n
            if k == 0 or 2 * k == n:
                re, im = re / 2, im / 2
            self._hc.append((re, im))
        self._ends_cache = {}

    def height_at(self, phi):
        tau = 2 * math.pi
        return sum(re * math.cos(tau * k * phi) + im * math.sin(tau * k * phi) for k, (re, im) in enumerate(self._hc))

    def root_at(self, phi):
        tr = self.trunk(phi)
        pp, py, pr = tr["pelvis"][1]
        root = ry(deg(py)) @ rx(deg(pp)) @ rz(deg(pr))
        shift = tr["pelvis"][0]
        root.translation = Vector((shift.x, self.height_at(phi), shift.z))
        return root

    def hip_at(self, side, phi):
        lower_torso = A.c0("Root") @ self.root_at(phi) @ A.c1("Root").inverted()
        return pos(lower_torso @ A.c0(side + "Hip"))

    def leg_angles(self, side, phi, ankle):
        """The thigh's forward swing from hanging (in the side view) and the knee's bend (radians)
        reaching `ankle`; the knee from the true distance, so the foot's line off the hip counts."""
        hip = self.hip_at(side, phi)
        dy, dz = ankle.y - hip.y, ankle.z - hip.z
        d = min((ankle - hip).length, THIGH + SHIN - 1e-4)
        knee = math.pi - math.acos((THIGH ** 2 + SHIN ** 2 - d * d) / (2 * THIGH * SHIN))
        along = math.acos(max(-1.0, min(1.0, (THIGH ** 2 + d * d - SHIN ** 2) / (2 * THIGH * d))))
        return math.atan2(-dz, -dy) + along, knee

    def leg_fk(self, side, phi, thigh, knee):
        """The ankle's height and depth for a thigh swing and knee bend: leg_angles undone."""
        hip = self.hip_at(side, phi)
        dx = REST_ANKLE_X[side] * self.p["width"] - hip.x
        d = math.sqrt(THIGH ** 2 + SHIN ** 2 + 2 * THIGH * SHIN * math.cos(knee))
        along = math.acos(max(-1.0, min(1.0, (THIGH ** 2 + d * d - SHIN ** 2) / (2 * THIGH * d))))
        flat = math.sqrt(max(d * d - dx * dx, 1e-6))
        line = thigh - along
        return hip.y - flat * math.cos(line), hip.z - flat * math.sin(line)

    def _ends(self, side):
        """The thigh and the knee where the stance leaves the ground and where it lands again."""
        if side not in self._ends_cache:
            self._ends_cache[side] = [
                self.leg_angles(side, self.offset(side) + p, self.stance(side, p)[0]) for p in (self.contact, 0.0)
            ]
        return self._ends_cache[side]

    def carried(self, side, p):
        """The stance carried on past its contact (p < 0 before landing, p > contact after leaving):
        the toe edge still going back at the body's speed, rising off the ground as the cube of the
        time away, the foot still turning at its contact rate and easing off. Near each contact the
        swing follows this, so the leg meets and leaves the ground with the stance's own speeds."""
        c = self.contact
        if p <= 0:
            away, tilt, rate, ease_t = -p, self.p["land_tilt"], self.land_rate, self.p["carry"][1]
        else:
            away, tilt, rate, ease_t = p - c, self.p["push_tilt"], self.push_rate, self.p["carry"][0]
        reach = min(away, ease_t)
        tilt += rate * (reach - reach ** 3 / (3 * ease_t * ease_t))
        rise = self.p["rise"] * (away / (1 - c)) ** 3
        pivot = self.pivot(side, p) + Vector((0, rise, 0))
        return pivot + rx(deg(-tilt)).to_3x3() @ FROM_TOE, tilt

    @property
    def land_rate(self):
        """How fast (deg per unit of phase) the landed foot's tilt falls as the heel comes down."""
        return self.p["land_ease"] * self.p["land_tilt"] / (self.p["flat"][0] * self.contact)

    @property
    def push_rate(self):
        """How fast the foot's tilt is still rising as the toe leaves the ground."""
        return self.p["push_ease"] * self.p["push_tilt"] / ((1 - self.p["flat"][1]) * self.contact)

    def swing(self, side, s):
        """The swing as a leg is keyed: the thigh and the knee each pass one key (their most forward
        and most bent, `swing_thigh` and `swing_knee`) between the contacts' values; within `blend`
        of each contact it hands over (C2) to the stance carried on (see `carried`)."""
        (thigh0, knee0), (thigh1, knee1) = self._ends(side)
        thigh = through_key(s, thigh0, self.p["swing_thigh"], thigh1)
        knee = through_key(s, knee0, self.p["swing_knee"], knee1)
        toe_d, toe_peak = self.p["toe"]
        tilt = self.p["push_tilt"] + (self.p["land_tilt"] - self.p["push_tilt"]) * smoothstep(s)
        tilt += toe_d * bump(s, *bump_exponents(toe_peak))
        c = self.contact
        phi = self.offset(side) + c + s * (1 - c)
        y, z = self.leg_fk(side, phi, thigh, knee)
        lift, peak = self.p["lift"]
        y += lift * bump(s, *bump_exponents(peak))  # the foot carried clear of the ground as the leg reaches
        clear = self.p.get("clear", 0.0)
        if clear > 0:
            # the sole kept `clear` above the ground through the middle of the swing (a low crouch's
            # keyed leg would otherwise sweep through the floor), blended in and out with no jolt
            floor = ANKLE_FLAT + 0.02 + clear * bump(s, 2, 2)
            k = 0.06
            lifted = (y + floor + math.sqrt((y - floor) ** 2 + k * k)) / 2
            w = smoothstep(min(1.0, max(0.0, (s - 0.03) / 0.2))) * smoothstep(min(1.0, max(0.0, (0.99 - s) / 0.12)))
            y += (lifted - y) * w
        ankle = Vector((REST_ANKLE_X[side] * self.p["width"], y, z))
        out_b, in_b = self.p["blend"]
        if s < out_b:
            w = 1 - smoothstep(s / out_b)
            carried, carried_tilt = self.carried(side, c + s * (1 - c))
            ankle = ankle.lerp(carried, w)
            tilt += (carried_tilt - tilt) * w
        if s > 1 - in_b:
            w = smoothstep((s - (1 - in_b)) / in_b)
            carried, carried_tilt = self.carried(side, (s - 1) * (1 - c))
            ankle = ankle.lerp(carried, w)
            tilt += (carried_tilt - tilt) * w
        return ankle, tilt

    def foot(self, side, phi):
        p = (phi - self.offset(side)) % 1.0
        if p < self.contact:
            ankle, tilt = self.stance(side, p)
        else:
            ankle, tilt = self.swing(side, (p - self.contact) / (1 - self.contact))
        return ankle, rx(deg(-tilt))

    def planted(self, side, phi):
        return (phi - self.offset(side)) % 1.0 < self.contact

    # ---------------------------------------------------------------- centre of mass

    def _com_curve(self):
        """The centre of mass's height over the cycle (mean 0): gravity, and under each planted foot a
        smooth push peaking early (force exponents), scaled so the cycle's impulses balance."""
        steps = 4000
        dt = self.cycle / steps
        m, n = self.p["force"]
        g = self.p["g"]
        push = []
        for i in range(steps):
            phi = i / steps
            f = 0.0
            for side in SIDES:
                p = (phi - self.offset(side)) % 1.0
                if p < self.contact:
                    f += bump(p / self.contact, m, n)
            push.append(f)
        k = g * steps / sum(push)
        acc = [-g + k * f for f in push]
        v, vs = 0.0, []
        for a in acc:
            vs.append(v)
            v += a * dt
        mean_v = sum(vs) / steps
        y, ys = 0.0, []
        for vv in vs:
            ys.append(y)
            y += (vv - mean_v) * dt
        mean_y = sum(ys) / steps
        return [yy - mean_y for yy in ys]

    def com_at(self, phi):
        curve = self.com_target
        x = (phi % 1.0) * len(curve)
        i = int(x)
        f = x - i
        return curve[i % len(curve)] * (1 - f) + curve[(i + 1) % len(curve)] * f

    # ---------------------------------------------------------------- the trunk and arms, keyed

    def trunk(self, phi):
        """Pelvis translation and rotation (HumanoidRootPart space, no height), chest and head world
        rotations, in degrees: each driven after the part under it (C1, C2, C6)."""
        p = self.p
        tau = 2 * math.pi
        c = self.contact
        asym = 1 + ASYM_AMP * math.cos(tau * phi + 0.7)
        down = 0.4 * c  # Down: 40% into each contact
        step = 2 * phi
        # pelvis
        yaw = p["yaw"] * wave(tau * (phi + 0.03), h3=0.08, p3=1.1)
        roll = p["roll"] * wave(tau * (phi - down), h3=0.12, p3=0.9)
        side = p["side"] * LEG * wave(tau * (phi - c / 2 - p.get("side_lag", 0.02)), h3=0.1, p3=0.5)
        surge = p["surge"] * LEG * wave(tau * (step - 2 * down - 0.05), 0.2, 0.6)
        pitch = -p["lean"] * 0.55 - p["pelvis_pitch"] * wave(tau * (step - 2 * down), 0.25, 0.8) * asym
        # chest: pitch and roll a tenth of a step after the pelvis; the yaw against it (C2)
        lag = p.get("chest_lag", 0.1) / 2  # of a cycle
        against = math.radians(180 - p["chest_phase"])
        chest_yaw = -p["chest_yaw"] * asym * wave(tau * (phi + 0.03) - against, h3=0.06, p3=0.9)
        chest_pitch = -p["lean"] - 1.1 * p["pelvis_pitch"] * wave(tau * (step - 2 * down - 2 * lag), 0.2, 0.9) * asym
        chest_roll = -0.55 * p["roll"] * wave(tau * (phi - down - lag), h3=0.1, p3=0.4)
        # head: steadied in yaw and lean, nodding after each contact, a sixth of a step after the chest
        hl = 0.16 / 2
        head_yaw = -0.25 * p["chest_yaw"] * wave(tau * (phi + 0.03 - hl) - against)
        head_pitch = -0.25 * p["lean"] - p["head_nod"] * wave(tau * (step - 2 * hl - 2 * down), 0.3, 0.7) * asym
        head_roll = 0.2 * chest_roll
        return {
            "pelvis": (Vector((side, 0.0, surge)), (pitch, yaw, roll)),
            "chest": (chest_pitch, chest_yaw, chest_roll),
            "head": (head_pitch, head_yaw, head_roll),
        }

    def arm(self, side, phi):
        """Shoulder (pitch forward +, out, across), elbow bend and wrist pitch, keyed: the upper arm a
        tenth of a step after the opposite thigh's forward extreme, the forearm and hand later (C1)."""
        p = self.p
        tau = 2 * math.pi
        amp = 1.0 if side == "Right" else 1.0 - ASYM_AMP
        extreme = self.thigh_peak["Left" if side == "Right" else "Right"]  # the opposite thigh, furthest forward
        lag, forearm, hand = p["arm_lags"]  # of a cycle, after that thigh: the upper arm, the elbow, the wrist
        theta = tau * (phi - extreme - lag)
        swing = wave(theta, 0.08, 0.6, 0.04, 1.3)
        fwd, back = p["arm_fwd"] * amp, p["arm_back"] * amp
        shoulder = (fwd + back) / 2 * swing + (fwd - back) / 2
        out = p["arm_out"] + 2.0 * wave(theta * 2 + 0.4)
        # the forearm turns in across the chest as the arm comes forward of the body, and swings back
        # along the side (references: Breakpoint, Deepwoken)
        forward = 0.5 + 0.5 * swing  # follows the swing itself, so it adds no corner to the shoulder curve
        cross = p.get("arm_in", 0.0) * forward + p["arm_cross"] * wave(theta + 0.3)
        e_mean, e_amp = p["elbow"]
        elbow = e_mean + e_amp * amp * wave(tau * (phi - extreme - forearm), 0.1, 0.4)
        w_mean, w_amp = p["wrist"]
        wrist = w_mean + w_amp * wave(tau * (phi - extreme - hand), 0.12, 0.5)
        return shoulder, out, cross, elbow, wrist

    # ---------------------------------------------------------------- frames

    def _keyed_upper(self):
        """Every frame's waist and arm rotations (Euler XYZ) before the spring pass, with the pelvis,
        chest and head world rotations."""
        rows = []
        for i in range(self.n):
            phi = i / self.n
            tr = self.trunk(phi)
            pp, py, pr = tr["pelvis"][1]
            pelvis = ry(deg(py)) @ rx(deg(pp)) @ rz(deg(pr))
            cp, cy, cr = tr["chest"]
            chest = ry(deg(cy)) @ rx(deg(cp)) @ rz(deg(cr))
            hp, hy, hr = tr["head"]
            head = ry(deg(hy)) @ rx(deg(hp)) @ rz(deg(hr))
            row = {"pelvis": pelvis, "head_world": head, "Waist": euler_of(pelvis.inverted() @ chest)}
            for side in SIDES:
                out = -1 if side == "Left" else 1
                shoulder, abd, cross, elbow, wrist = self.arm(side, phi)
                row[side + "Shoulder"] = euler_of(rx(deg(shoulder)) @ ry(deg(-cross * out)) @ rz(deg(abd * out)))
                row[side + "Elbow"] = euler_of(rx(deg(elbow)))
                row[side + "Wrist"] = euler_of(rx(deg(wrist)))
            rows.append(row)
        return rows

    def _spring(self, rows, joint):
        """C5: a second-order spring (f, z, r) following the keyed curve, three cycles, the last kept,
        blended over the keys."""
        f, z, r, blend = SPRING["f"], SPRING["z"], SPRING["r"], SPRING["blend"]
        k1 = z / (math.pi * f)
        k2 = 1 / ((2 * math.pi * f) ** 2)
        k3 = r * z / (2 * math.pi * f)
        sub = 8
        dt = 1 / FPS / sub
        out = [[0.0, 0.0, 0.0] for _ in rows]
        for axis in range(3):
            xs = [row[joint][axis] for row in rows]
            y, yd, prev = xs[0], 0.0, xs[0]
            for cyc in range(3):
                for i in range(self.n):
                    x0, x1 = xs[i], xs[(i + 1) % self.n]
                    for k in range(1, sub + 1):
                        x = x0 + (x1 - x0) * k / sub
                        xd = (x - prev) / dt
                        prev = x
                        y += dt * yd
                        yd += dt * (x + k3 * xd - y - k1 * yd) / k2
                    if cyc == 2:
                        out[(i + 1) % self.n][axis] = y
        for i, row in enumerate(rows):
            keyed = row[joint]
            row[joint] = Euler([keyed[a] * (1 - blend) + out[i][a] * blend for a in range(3)], "XYZ")

    def _legs(self, poses, phi):
        lower_torso = body_lib.body_frames(poses)["LowerTorso"]
        for side in SIDES:
            target, foot_turn = self.foot(side, phi)
            hip = pos(lower_torso @ A.c0(side + "Hip"))
            upper, lower = body_lib.solve_leg(side, hip, target, KNEE_POLE)
            thigh = body_lib.placed(upper, pos(A.c1(side + "Hip")), hip)
            shin = body_lib.placed(lower, pos(A.c1(side + "Knee")), pos(thigh @ A.c0(side + "Knee")))
            foot = body_lib.placed(foot_turn, pos(A.c1(side + "Ankle")), pos(shin @ A.c0(side + "Ankle")))
            poses[side + "Hip"] = rot(A.transform_of(side + "Hip", lower_torso, thigh))
            poses[side + "Knee"] = rot(A.transform_of(side + "Knee", thigh, shin))
            poses[side + "Ankle"] = rot(A.transform_of(side + "Ankle", shin, foot))

    def _pose(self, i, row):
        phi = i / self.n
        poses = dict(REST)
        root = row["pelvis"].copy()
        root.translation = self.root_at(phi).translation
        root.translation.y = self.heights[i]
        poses["Root"] = root
        poses["Waist"] = matrix_of(row["Waist"])
        poses["Neck"] = matrix_of(row["Neck"])
        for j in ARMS:
            poses[j] = matrix_of(row[j])
        self._legs(poses, phi)
        return poses

    def _upper(self):
        rows = self._keyed_upper()
        self._spring(rows, "Waist")
        for row in rows:  # the head steadied against the sprung chest
            chest = row["pelvis"] @ matrix_of(row["Waist"])
            row["Neck"] = euler_of(chest.inverted() @ row["head_world"])
        for joint in ["Neck"] + ARMS:
            self._spring(rows, joint)
        return rows

    def _thigh_peaks(self, poses):
        """Where in the cycle each thigh's swing (its fundamental) is furthest forward."""
        peaks = {}
        for side in SIDES:
            pitch = []
            for pz in poses:
                axis = -body_lib.body_frames(pz)[side + "UpperLeg"].col[1].xyz
                pitch.append(math.atan2(-axis.z, -axis.y))
            re = sum(x * math.cos(2 * math.pi * i / self.n) for i, x in enumerate(pitch))
            im = sum(x * math.sin(2 * math.pi * i / self.n) for i, x in enumerate(pitch))
            peaks[side] = (math.atan2(im, re) / (2 * math.pi)) % 1.0
        return peaks

    def _bake(self):
        # the arms follow the thighs, so first a pass to find when each thigh is furthest forward
        self.thigh_peak = {"Right": self.left_at - 0.03, "Left": 0.97}
        rows = self._upper()
        # the Root's height: the centre of mass on its curve, the stance legs within reach
        reach = "reach" in self.p
        self.set_heights([self.com_at(i / self.n) - (0.0 if reach else self.p["drop"] * LEG) for i in range(self.n)])
        for step in range(12):
            if step == 4:
                self.thigh_peak = self._thigh_peaks(poses)
                rows = self._upper()
            poses = [self._pose(i, rows[i]) for i in range(self.n)]
            coms = [self.com(pz).y for pz in poses]
            mean_com = sum(coms) / self.n
            heights = [self.heights[i] + (mean_com + self.com_at(i / self.n)) - coms[i] for i in range(self.n)]
            if reach:
                worst = self.most_stretch()
                heights = [h - (worst - self.p["reach"]) * LEG for h in heights]
            else:
                hips = sum(self.hip_y(pz) for pz in poses) / self.n
                heights = [h + (STAND_HIP_Y - self.p["drop"] * LEG - hips) for h in heights]
            self.set_heights(heights)
        self.rows = rows
        self.poses = [self._pose(i, rows[i]) for i in range(self.n)]

    # ---------------------------------------------------------------- measures

    def com(self, poses):
        frames = body_lib.body_frames(poses)
        total = Vector((0, 0, 0))
        for part, mass in MASS.items():
            total += pos(frames[part]) * mass
        return total / MASS_SUM

    def hip_y(self, poses):
        lt = body_lib.body_frames(poses)["LowerTorso"]
        return (pos(lt @ A.c0("LeftHip")).y + pos(lt @ A.c0("RightHip")).y) / 2

    def stretch(self, poses, phi):
        lt = body_lib.body_frames(poses)["LowerTorso"]
        worst = 0.0
        for side in SIDES:
            if self.planted(side, phi):
                target, _ = self.foot(side, phi)
                worst = max(worst, (target - pos(lt @ A.c0(side + "Hip"))).length / LEG)
        return worst

    def most_stretch(self):
        """The most a planted leg straightens over its whole contact (of its length), between frames too."""
        worst = 0.0
        for side in SIDES:
            for k in range(101):
                p = self.contact * k / 100
                ankle, _ = self.stance(side, p)
                worst = max(worst, (ankle - self.hip_at(side, self.offset(side) + p)).length / LEG)
        return worst

    def sample(self, t):
        return self.poses[int(round(t * FPS)) % self.n]


_CACHE = {}


def gait(kind):
    if kind not in _CACHE:
        _CACHE[kind] = Gait(kind)
    return _CACHE[kind]


class GaitClip:
    body = True
    aiming = False
    parts = {}
    weapon_id = "Body"
    hold = None
    loop = True
    priority = "Movement"
    fps = FPS
    stance = None

    def __init__(self, name, kind, arms):
        self.name, self.kind, self.arms = name, kind, arms
        g = gait(kind)
        self.duration = g.cycle
        self.regions = ["leftArm", "rightArm", "waist", "gait"] if arms else ["waist", "gait"]
        self.export_joints = set(["Root", "Waist", "Neck"] + LEGS + (ARMS if arms else []))
        # each landing, for the footsteps (Config/Audio by FloorMaterial)
        self.markers = [["FootR", 0.0], ["FootL", round(g.left_at * g.cycle, 4)]]

    def sample(self, t):
        return dict(gait(self.kind).sample(t)), None, {}


def review_phases(clip):
    return [0.0, 0.25, 0.5, 0.75]


CLIPS = [lambda: GaitClip("Body_Run", "Run", True), lambda: GaitClip("Body_RunLegs", "Run", False),
         lambda: GaitClip("Body_CrouchWalk", "CrouchWalk", True),
         lambda: GaitClip("Body_CrouchWalkLegs", "CrouchWalk", False),
         lambda: GaitClip("Body_Walk", "Walk", True), lambda: GaitClip("Body_WalkLegs", "Walk", False)]


if __name__ == "__main__":
    import gait_checks

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    kinds = [a for a in args if a in SPEC] or list(SPEC)
    ok = True
    for kind in kinds:
        ok = gait_checks.report(gait(kind)) and ok
    print("GAIT CHECK", "ok" if ok else "FAILED")
