"""The K-91's clips (Config/Clips: Fire, FireAim, Reload, Clear): a bolt-action worked by hand.
build_weapon_clips.py builds, previews and exports them with the rest; the draw and holster are in
gun_draw_clips.py.

The right hand leaves the grip for the bolt, so the gun can't just ride on it as in the other clips:
these key the Handle on its grip motor (the Motor6D WeaponModel.motorGrip swaps in) so the gun stays
where it's keyed, held up by the left hand on the forestock, while the right hand works the knob.
The bolt is the part-built rifle's Bolt on its own Motor6D (WeaponModel): it turns up about the
bore, slides back, runs home and turns down.

  - Fire / FireAim (one round every 1.3 s, Config/Weapons rpm 46): the kick, then the bolt worked
    from 0.35 s (BoltCycle, the recorded cycle), the hand back on the grip by 1.0 s.
  - Reload (3.6 s, reloadTime): the bolt opened, the right hand to the hip pouch and back to the
    open port beside the action (the scope blocks a stripper clip from above), two thumb strokes
    (RoundsIn) pressing rounds in, the hand flicked clear, the bolt run home.
  - Clear (Upkeep.CLEAR_TIME 1.1 s): the bolt yanked open and back, knocked, run home hard.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
from anim_lib import Track, cf, deg, rx, rz  # noqa: E402
import gun_draw_clips as G  # noqa: E402  (gives the K-91 the AK's hold: the same Rifle hold in game)
from clip_holds import HOLDS  # noqa: E402

I = Matrix.Identity(4)
K91 = "K91Rifle"
BOLT_C0 = G.PARTS[K91]["Bolt"]  # the Bolt part on the Handle
KNOB = Vector((0.18, -0.04, 0))  # the knob, in the bolt's frame
BORE = Vector((-0.2, 0.0, 0.0))  # the bore axis, in the bolt's frame: the bolt turns about it
POUCH = Vector((0.85, -1.05, -0.45))  # the right hip pouch the stripper clips ride in (UpperTorso)
PORT = Vector((0.16, 0.52, 0.14))  # beside the open action, behind the scope ring: rounds go in from the right (Handle space)


def about(point, rotation):
    return cf(*point) @ rotation @ cf(*(-point))


UP = about(BORE, rz(deg(62)))  # the handle turned up
BACK = cf(0, 0, 0.36) @ UP  # and drawn back


class Keys(Track):
    """Keys whose values may be callables of the sample context, evaluated before blending."""

    def at(self, t, ctx=None):
        def val(v):
            return v(ctx) if callable(v) else v

        ks = self.keys
        if t <= ks[0][0]:
            return val(ks[0][1])
        for (t0, v0, *_), (t1, v1, *e) in zip(ks, ks[1:]):
            if t <= t1:
                ease = e[0] if e else "smooth"
                u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
                u = {"smooth": A.smooth(u), "in": u * u, "out": 1 - (1 - u) * (1 - u), "linear": u}[ease]
                a, b = val(v0), val(v1)
                if isinstance(a, Matrix):
                    return A.lerp_cf(a, b, u)
                return a + (b - a) * u
        return val(ks[-1][1])


def grip_point(hand):
    """Where the fist closes (the RightGripAttachment), for a RightHand frame."""
    return (hand @ A.RIGHT_GRIP_ATTACHMENT).translation


def fist_at(on_grip, point, turn=I):
    """The hand as it is on the grip, turned by `turn` about its fist, the fist moved to `point`."""
    g = grip_point(on_grip)
    turned = cf(*g) @ turn @ cf(*(-g)) @ on_grip
    return cf(*(point - grip_point(turned))) @ turned


# points the right hand reaches for (callables of the sample context)
def knob(c):
    return c["bolt"] @ KNOB


def pouch(c):
    return POUCH


def port(c, press=0.0):
    """The fist at the port, pressed in and down by `press` studs (the scope blocks a clip from above)."""
    return c["weapon"] @ (PORT - Vector((press * 0.6, press, 0)))


class BoltClip:
    """gun: the weapon's move from the hold; off: 0 the right hand on the grip, 1 at `reach`; reach:
    the point it goes to; turn: the hand's turn about its fist off the grip; bolt: the bolt's move
    from rest (its own frame); left: a point on the gun (Handle space) the left hand holds."""

    def __init__(self, name, aiming, duration, gun, off, reach, turn, bolt, markers, left=None):
        self.name, self.weapon_id, self.aiming, self.duration = name, K91, aiming, duration
        self.hold = HOLDS[K91]
        self.gun, self.off, self.reach, self.turn, self.bolt = gun, off, reach, turn, bolt
        self.left = left or Keys([(0, Vector(self.hold.support))])
        self.markers = markers

    def sample(self, t):
        hold = self.hold
        weapon = hold.weapon(self.aiming) @ self.gun.at(t)
        bolt = weapon @ BOLT_C0 @ self.bolt.at(t)
        ctx = {"weapon": weapon, "bolt": bolt, "t": t}
        on_grip = A.right_hand_for(weapon, hold)
        w = self.off.at(t)
        hand = on_grip
        if w > 1e-4:
            hand = A.lerp_cf(on_grip, fist_at(on_grip, self.reach.at(t, ctx), self.turn.at(t)), w)
        wrist = hand @ Vector(A.JOINTS["RightWrist"][3])
        upper, lower = A.solve_arm("Right", wrist, hold.right_pole(self.aiming))
        poses = A.pose_arm("Right", upper, lower, A.rot(hand))
        poses.update(A.solve_left_point(weapon @ self.left.at(t), hold, self.aiming))
        # the gun held where it's keyed: Handle = RightHand * C0 * T * C1:Inverse() on the grip motor
        # (C0 the RightGripAttachment, C1 the tool's Grip)
        poses["Handle"] = A.RIGHT_GRIP_ATTACHMENT.inverted() @ hand.inverted() @ weapon @ hold.tool_grip
        poses["Bolt"] = BOLT_C0.inverted() @ weapon.inverted() @ bolt
        return poses, weapon, {"Bolt": bolt}


# the fist turned over the knob: knuckles up, the palm on the knob's back
ON_KNOB = rx(deg(-35)) @ rz(deg(20))
# the hand over the action, fingers forward, the thumb down on the rounds
THUMBING = rx(deg(-70)) @ rz(deg(-30))


def k91_fire(aiming):
    kick = cf(0, 0.03, 0.08 if aiming else 0.14) @ rx(deg(6 if aiming else 10))
    cant = cf(0.02, 0.05, 0.04) @ rz(deg(-14)) @ rx(deg(4))  # rolled toward the bolt as it's worked
    gun = Keys([(0, I), (0.04, kick, "out"), (0.22, I), (0.36, cant), (0.86, cant), (1.04, I), (1.3, I)])
    off = Keys([(0, 0.0), (0.24, 0.0), (0.36, 1.0), (0.84, 1.0), (1.0, 0.0), (1.3, 0.0)])
    turn = Keys([(0, ON_KNOB)])
    reach = Keys([(0, knob)])
    bolt = Keys([(0, I), (0.38, I), (0.46, UP, "out"), (0.58, BACK, "out"), (0.7, UP, "in"), (0.78, I, "in"),
                 (1.3, I)])
    return BoltClip("K91Rifle_FireAim" if aiming else "K91Rifle_Fire", aiming, 1.3, gun, off, reach, turn, bolt,
                    [["Fire", 0.0], ["BoltCycle", 0.35]])


def _thumb(t):
    """The thumb's two strokes pressing the rounds down off the clip (studs down)."""
    total = 0.0
    for at in (1.72, 2.12):
        d = abs(t - at)
        total += 0.0 if d > 0.12 else (1 - d / 0.12) * 0.14
    return total


def k91_reload():
    tilt = cf(0.04, 0.08, 0.1) @ rz(deg(-24)) @ rx(deg(6))
    gun = Keys([(0, I), (0.3, tilt), (3.3, tilt), (3.5, I), (3.6, I)])
    off = Keys([(0, 0.0), (0.12, 0.0), (0.3, 1.0), (3.2, 1.0), (3.36, 0.0), (3.6, 0.0)])
    pressing = lambda c: port(c, _thumb(c["t"]))  # noqa: E731
    flick = lambda c: port(c) + Vector((0.45, 0.3, 0.1))  # noqa: E731
    reach = Keys([(0, knob), (0.72, knob), (1.2, pouch), (1.5, pressing), (2.35, pressing),
                  (2.47, flick, "out"), (2.62, knob), (3.6, knob)])
    turn = Keys([(0, ON_KNOB), (0.72, ON_KNOB), (1.2, I), (1.5, THUMBING), (2.35, THUMBING), (2.62, ON_KNOB),
                 (3.6, ON_KNOB)])
    bolt = Keys([(0, I), (0.34, I), (0.44, UP, "out"), (0.6, BACK, "out"), (2.75, BACK), (2.92, UP, "in"),
                 (3.04, I, "in"), (3.6, I)])
    return BoltClip("K91Rifle_Reload", False, 3.6, gun, off, reach, turn, bolt,
                    [["BoltOpen", 0.42], ["RoundsIn", 1.72], ["RoundsIn", 2.12], ["BoltClose", 2.9]])


def k91_clear():
    tilt = cf(0.03, 0.06, 0.08) @ rz(deg(-28)) @ rx(deg(8))
    gun = Keys([(0, I), (0.16, tilt), (0.8, tilt), (0.98, I), (1.1, I)])
    off = Keys([(0, 0.0), (0.06, 0.0), (0.18, 1.0), (0.86, 1.0), (0.98, 0.0), (1.1, 0.0)])
    turn = Keys([(0, ON_KNOB)])
    reach = Keys([(0, knob)])
    knocked = cf(0, -0.02, 0.42) @ UP  # yanked all the way back and knocked
    bolt = Keys([(0, I), (0.2, I), (0.28, UP, "out"), (0.38, BACK, "out"), (0.46, knocked, "out"), (0.54, BACK),
                 (0.64, UP, "in"), (0.72, I, "in"), (1.1, I)])
    return BoltClip("K91Rifle_Clear", False, 1.1, gun, off, reach, turn, bolt,
                    [["BoltOpen", 0.26], ["BoltClose", 0.64]])


CLIPS = [lambda: k91_fire(False), lambda: k91_fire(True), k91_reload, k91_clear]
