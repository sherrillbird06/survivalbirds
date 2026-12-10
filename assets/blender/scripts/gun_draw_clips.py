"""The guns drawn from where they ride and put back there (Config/Clips: Draw, Holster), for the AK
(R4Carbine) and the P9. build_weapon_clips.py builds, previews and exports them with the rest.

The gun is keyed as a whole frame in UpperTorso space, from the frame it hangs at when slung
(CombatService SLUNG: the rifle across the back, the pistol in the right thigh holster) to the hold
Util/Pose draws, so the clip starts and ends exactly where the game puts it. The right arm is solved
onto its grip (Util/Pose's own IK) with a keyed elbow pole; the left hand reaches for a keyed point
and meets the gun as it comes up. The draw is fitted to the procedural draw's time (Actions
DrawBack, DrawHip), the holster to Clips.HOLSTER_TIME.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
from anim_lib import Track, cf, deg, rx, ry, rz  # noqa: E402
from clip_holds import CAPTURED, HOLDS  # noqa: E402

I = Matrix.Identity(4)
AK, P9, K91 = "R4Carbine", "P9Sidearm", "K91Rifle"
# the gun's moving parts on the Handle (build_weapon_clips.PARTS): held at rest through a draw
PARTS = {
    AK: {"Magazine": cf(0, -0.2712, -0.8357), "Bolt": cf(0.1402, 0.4001, -0.5855)},
    P9: {"Slide": cf(0, 0.2967, -0.3515), "Magazine": cf(0, -0.0258, 0.0017), "Hammer": cf(0, 0.3047, 0.081)},
    K91: {"Bolt": cf(0.2, 0.42, 0.05)},
}
# the K-91 is a rifle like the AK: the same hold (Config/WeaponHolds Rifle) and stance
HOLDS.setdefault(K91, HOLDS[AK])
CAPTURED.setdefault(K91, CAPTURED[AK])
# where the left hand hangs before it comes to the gun (UpperTorso space, by the left thigh)
LEFT_HANG = Vector((-1.05, -1.05, -0.12))


class Keys(Track):
    """Frames, points or poles keyed in time, blended smooth unless a key says otherwise."""

    def at(self, t, ctx=None):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0, *_), (t1, v1, *e) in zip(ks, ks[1:]):
            if t <= t1:
                ease = e[0] if e else "smooth"
                u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
                u = {"smooth": A.smooth(u), "in": u * u, "out": 1 - (1 - u) * (1 - u), "linear": u}[ease]
                if isinstance(v0, Matrix):
                    return A.lerp_cf(v0, v1, u)
                return v0 + (v1 - v0) * u
        return ks[-1][1]


class DrawClip:
    def __init__(self, name, weapon_id, duration, gun, pole, left, markers):
        self.name, self.weapon_id, self.duration = name, weapon_id, duration
        self.aiming = False
        self.hold = HOLDS[weapon_id]
        self.gun, self.pole, self.left, self.markers = gun, pole, left, markers

    def sample(self, t):
        weapon = self.gun.at(t)
        poses = A.solve_right(weapon, self.hold, False, self.pole.at(t))
        poses.update(A.solve_left_point(self.left.at(t), self.hold, False))
        parts = {}
        for name, c0 in PARTS[self.weapon_id].items():
            parts[name] = weapon @ c0
            poses[name] = I.copy()  # the moving parts sit at rest on the gun
        return poses, weapon, parts


def _waist(weapon_id):
    return A.rot(A.from_components(CAPTURED[weapon_id][False]["Waist"]))


def slung_rifle():
    """The rifle's Handle across the back (CombatService SLUNG.Rifle), on the UpperTorso."""
    return cf(0.3, -0.4, 0.68) @ rz(deg(38)) @ rx(deg(90))


def slung_pistol():
    """The pistol's Handle in the thigh holster (CombatService SLUNG.Pistol), seen from the
    UpperTorso at the pistol's stance: the right leg hangs straight from the hip."""
    lower_torso = A.c1("Waist") @ _waist(P9).inverted() @ A.c0("Waist").inverted()
    right_leg = lower_torso @ A.c0("RightHip") @ A.c1("RightHip").inverted()
    return right_leg @ cf(0.62, -0.05, 0.05) @ rx(deg(-90))


def support(weapon_id):
    """Where the left hand holds the gun at the hold (Util/Pose's support point)."""
    return HOLDS[weapon_id].weapon(False) @ Vector(HOLDS[weapon_id].support)


def moved(frame, dx=0.0, dy=0.0, dz=0.0):
    """A frame shifted in UpperTorso space, its rotation kept."""
    return cf(dx, dy, dz) @ frame


def ak_frames(weapon_id=AK):
    hold = HOLDS[weapon_id].weapon(False)
    back = slung_rifle()
    # pulled out from the back to the right side, the muzzle swinging up and over to the right
    out = cf(0.95, -0.3, 0.72) @ rz(deg(-25)) @ rx(deg(90))
    # round the right side, the muzzle low and forward at the right hip
    side = cf(1.3, -0.35, -0.05) @ A.rot(hold) @ rx(deg(-40)) @ ry(deg(-20))
    # nearly up, a touch low
    near = hold @ cf(0, -0.1, 0.06) @ rx(deg(-8))
    return back, out, side, near, hold


def ak_draw(weapon_id=AK, length=0.5):
    back, out, side, near, hold = ak_frames(weapon_id)
    k = length / 0.5
    gun = Keys([(0, back), (0.13 * k, out), (0.28 * k, side), (0.42 * k, near), (length, hold)])
    pole = Keys([(0, Vector((1, -0.1, 0.9))), (0.13 * k, Vector((1, -0.2, 0.6))), (0.28 * k, Vector((1, -0.7, 0.3))),
                 (length, HOLDS[weapon_id].right_pole(False))])
    left = Keys([(0, LEFT_HANG), (0.24 * k, LEFT_HANG), (0.4 * k, support(weapon_id)), (length, support(weapon_id))])
    return DrawClip(f"{weapon_id}_Draw", weapon_id, length, gun, pole, left, [["Grab", 0.03]])


def ak_holster(weapon_id=AK, length=0.5):
    back, out, side, near, hold = ak_frames(weapon_id)
    k = length / 0.5
    gun = Keys([(0, hold), (0.08 * k, near), (0.22 * k, side), (0.37 * k, out), (length, back, "out")])
    pole = Keys([(0, HOLDS[weapon_id].right_pole(False)), (0.22 * k, Vector((1, -0.7, 0.3))),
                 (0.37 * k, Vector((1, -0.2, 0.6))), (length, Vector((1, -0.1, 0.9)))])
    left = Keys([(0, support(weapon_id)), (0.08 * k, support(weapon_id)), (0.24 * k, LEFT_HANG), (length, LEFT_HANG)])
    return DrawClip(f"{weapon_id}_Holster", weapon_id, length, gun, pole, left, [["Seat", length - 0.03]])


def p9_frames():
    hold = HOLDS[P9].weapon(False)
    holster = slung_pistol()
    lifted = moved(holster, 0.05, 0.42, -0.04)  # straight up out of the holster
    # turned forward at the hip, the muzzle coming up level
    turned = cf(0.85, -0.55, -0.55) @ A.rot(hold) @ rx(deg(-25))
    near = hold @ cf(0, -0.08, 0.1) @ rx(deg(-6))
    return holster, lifted, turned, near, hold


def p9_draw():
    holster, lifted, turned, near, hold = p9_frames()
    gun = Keys([(0, holster), (0.1, lifted, "out"), (0.22, turned), (0.34, near), (0.42, hold)])
    pole = Keys([(0, Vector((1, 0.3, 0.4))), (0.1, Vector((1, 0.1, 0.4))), (0.22, Vector((1, -0.6, 0.2))),
                 (0.42, HOLDS[P9].right_pole(False))])
    left = Keys([(0, LEFT_HANG), (0.18, LEFT_HANG), (0.33, support(P9)), (0.42, support(P9))])
    return DrawClip("P9Sidearm_Draw", P9, 0.42, gun, pole, left, [["Grab", 0.03]])


def p9_holster():
    holster, lifted, turned, near, hold = p9_frames()
    gun = Keys([(0, hold), (0.07, near), (0.18, turned), (0.3, lifted), (0.4, holster, "in")])
    pole = Keys([(0, HOLDS[P9].right_pole(False)), (0.18, Vector((1, -0.6, 0.2))), (0.3, Vector((1, 0.1, 0.4))),
                 (0.4, Vector((1, 0.3, 0.4)))])
    left = Keys([(0, support(P9)), (0.06, support(P9)), (0.2, LEFT_HANG), (0.4, LEFT_HANG)])
    return DrawClip("P9Sidearm_Holster", P9, 0.4, gun, pole, left, [["Seat", 0.38]])


CLIPS = [ak_draw, ak_holster, p9_draw, p9_holster,
         lambda: ak_draw(K91, 0.5), lambda: ak_holster(K91, 0.55)]  # the K-91 rides on the back too
