"""The melee moves (Config/Clips: Swing1-4 and Critical) for the knife, the scrap machete and the pipe
club, full-body, moving the way the owner's reference fights (a Deepwoken-style one-handed sword
demo; movement feel only, nothing of its look):

  - a short wind-up: the weapon drawn back, the weight on the back foot, the shoulders coiled away;
  - the strike: the weapon swept across the whole width of the body at full arm's reach, the
    shoulders unwinding through it, the lead foot stepping in, the knees bending, the body dropping
    and leaning into the cut, the free arm flung back the other way;
  - the follow-through: the weapon low and wide past the far hip;
  - the recovery: back into Util/Pose's stance.

Swing1 is a forehand (right to left), Swing2 a rising backhand (low left to high right), Swing3 a
diagonal chop (high right to low left), Swing4 (knife and machete) a lunging thrust. The critical
coils and holds through the red tell (the weapon cocked high behind the right shoulder, crouched,
turned away), then lunges long into one big low sweep that lands on the Strike marker.

Each move is keyed as beats: the body (root move and turn, waist turn, each foot's move) and the
weapon as the right arm's direction and reach from its shoulder, with the weapon's own direction;
the edge is turned to lead the way the weapon travels. body_lib turns these into a BodyClip.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402
from anim_lib import deg, from_components, ry  # noqa: E402
from clip_holds import STANCES  # noqa: E402
from knife_clips import Path  # noqa: E402

FPS = 60
STRIKE = 0.42  # Config/Melee.STRIKE_AT
REST = "rest"
RIGHT_SHOULDER = Vector(A.JOINTS["RightShoulder"][2])
LEFT_SHOULDER = Vector(A.JOINTS["LeftShoulder"][2])

# Config/Weapons rpm and Config/Melee crits: (swing seconds, crit seconds, crit Tell, crit Strike)
TIMING = {
    "Knife": (60 / 140, 1.0, 0.38, 0.62),
    "ScrapMachete": (60 / 105, 1.1, 0.42, 0.66),
    "PipeClub": (60 / 78, 1.3, 0.5, 0.72),
}

# how each weapon moves: reach (arm extension), arc (how far round the sweeps go), step (the lead
# foot's step-in), drop (the body's), lean (degrees), wind (where the wind-up peaks), follow (where
# the follow-through ends), coil (the waist's coil, degrees)
STYLE = {
    "Knife": dict(reach=0.93, arc=0.85, step=0.4, drop=0.15, lean=8, wind=0.22, follow=0.68, coil=26),
    "ScrapMachete": dict(reach=1.0, arc=1.0, step=0.5, drop=0.2, lean=10, wind=0.24, follow=0.7, coil=30),
    "PipeClub": dict(reach=1.0, arc=1.15, step=0.55, drop=0.23, lean=12, wind=0.32, follow=0.78, coil=34),
}


def direction(yaw, pitch):
    """A unit vector in the chest frame: yaw 0 is straight ahead, positive to the left; pitch up."""
    y, p = deg(yaw), deg(pitch)
    return Vector((-math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p)))


class AimPath(Path):
    """A knife_clips.Path whose keys give the weapon's direction and roll instead of turns: `turn` is
    (point, up), the weapon's -Z along `point` and its +Y as near `up` as it can be."""

    def frame(self, at, turn):
        point, up = turn
        z = -point.normalized()
        y = up - z * up.dot(z)
        y = y.normalized() if y.length > 1e-3 else Vector((0, 1, 0))
        x = y.cross(z)
        return A.from_matrix(Vector(at), x, y, z)


BRACE = Vector((0, -0.05, 0.16))  # behind the weapon, toward the body
# how high a stepping foot comes off the ground at the step's middle: high enough that it leaves
# the ground before it travels (a lower lift reads as the foot dragging, 0.1-0.17 studs in game)
LIFT, LIFT_BACK = 0.3, 0.22


def move(name, wid, duration, beats, markers, loop=False, priority="Action2"):
    """A BodyClip from beats of (phase, ease, {track: value}). Tracks a beat leaves out aren't keyed
    there; REST keys the stance. root: ((dx, dy, dz), (pitch, yaw, roll)); waist and neck: (pitch, yaw,
    roll); lfoot / rfoot: ((dx, dy, dz), (pitch, yaw, roll)); arm: (yaw, pitch, reach, weapon yaw,
    weapon pitch[, up]); left: (yaw, pitch, reach) or ("brace", along the weapon), how much it reaches
    set by the caller."""
    stance_yaw = math.degrees(body_lib.yaw_of(from_components(STANCES[wid]["Waist"])))

    def track(name_, shape):
        out = []
        for u, ease, kw in beats:
            if name_ in kw:
                out.append(shape(u, ease, kw[name_]))
        return out

    def offset(u, ease, v):
        return (u, None, None, ease) if v == REST else (u, v[0], v[1], ease)

    def turn_key(u, ease, v):
        return (u, (0, 0, 0) if v == REST else v, ease)

    keys = {
        "root": track("root", offset),
        "waist": track("waist", turn_key),
        "neck": track("neck", turn_key),
        "feet": {"Left": track("lfoot", offset), "Right": track("rfoot", offset)},
    }
    waist = body_lib.Turns(keys["waist"])

    def body_yaw(u):
        return stance_yaw + math.degrees(body_lib.yaw_of(waist.at(u)))

    # the weapon: grips from the arm's direction and reach, the edge leading its travel
    arm = [(u, ease, kw["arm"]) for u, ease, kw in beats if "arm" in kw]
    grips = []
    for u, ease, v in arm:
        if v == REST:
            grips.append(None)
        else:
            shoulder = ry(deg(body_yaw(u))).to_3x3() @ RIGHT_SHOULDER
            grips.append(shoulder + direction(v[0], v[1]) * v[2])
    blade = []
    for i, (u, ease, v) in enumerate(arm):
        if v == REST:
            blade.append((u, None, None, ease))
            continue
        before = grips[i - 1] if i > 0 and grips[i - 1] is not None else None
        after = grips[i + 1] if i + 1 < len(grips) and grips[i + 1] is not None else None
        travel = (after - before) if before is not None and after is not None else (
            (after - grips[i]) if after is not None else (grips[i] - before) if before is not None else Vector())
        point = direction(v[3], v[4])
        if len(v) > 5:  # an explicit roll: the weapon's +Y as near this as it can be
            up = Vector(v[5])
        else:
            up = -travel if travel.length > 1e-3 else Vector((0, 1, 0))
        blade.append((u, tuple(grips[i]), (point, up), ease))
    left = []
    grip_at = {u: g for (u, _, _), g in zip(arm, grips)}
    for u, ease, kw in beats:
        if "left" in kw and kw["left"] != REST:
            if kw["left"][0] == "brace":  # the free hand behind the weapon's flat, `along` from the grip
                v = kw["arm"]
                point = grip_at[u] + direction(v[3], v[4]) * kw["left"][1] + BRACE
                left.append((u, tuple(point), ease))
                continue
            yaw, pitch, reach = kw["left"]
            shoulder = ry(deg(body_yaw(u))).to_3x3() @ LEFT_SHOULDER
            left.append((u, tuple(shoulder + direction(yaw, pitch) * reach), ease))
    keys["left"] = left or None
    clip = body_lib.BodyClip(name, wid, duration, keys, markers, loop=loop, priority=priority, fps=FPS)
    stance = clip.stance
    clip.blade = AimPath(blade, stance.grip)
    return clip


def start_end():
    rest = {k: REST for k in ("root", "waist", "neck", "lfoot", "rfoot", "arm")}
    return (0.0, "smooth", dict(rest)), (1.0, "smooth", dict(rest))


def free_arm(on, off):
    """The free arm reaches (weight 1) from `on` to `off`, the loose fist either side."""
    return [(0.0, 0.0), (on, 1.0), (off, 1.0), (min(off + 0.2, 0.98), 0.0)]


# --------------------------------------------------------------------------------------------
# the M1s
# --------------------------------------------------------------------------------------------

def forehand(wid, name):
    s = STYLE[wid]
    dur = TIMING[wid][0]
    w, f, r, a = s["wind"], s["follow"], s["reach"], s["arc"]
    step, drop, lean, coil = s["step"], s["drop"], s["lean"], s["coil"]
    first, last = start_end()
    beats = [
        first,
        (w, "out", dict(root=((0.08, 0.02, 0.12), (3, -8, 0)), waist=(0, -coil, 2),
                        arm=(-105 * a, 12, 1.45 * r, -150 * a, 22), left=(18, 4, 1.45),
                        lfoot=((0, 0, 0.02), (0, 0, 0)))),
        (w + (STRIKE - w) * 0.45, "in", dict(arm=(-62 * a, 6, 1.8 * r, -100 * a, 4),
                                             lfoot=((-0.02, LIFT, -step * 0.55), (-8, 0, 0)))),
        (STRIKE, "linear", dict(root=((-0.04, -drop * 0.7, -step * 0.45), (-lean * 0.6, 0, 0)),
                                waist=(-4, 6, 0), arm=(24, -4, 1.88 * r, 12, -6),
                                lfoot=((-0.04, 0, -step), (0, 6, 0)), rfoot=((0, 0, 0), (0, 10, 0)),
                                left=(95, -12, 1.5))),
        (0.55, "linear", dict(arm=(68 * a, -16, 1.86 * r, 82 * a, -14))),
        (f, "out", dict(root=((-0.08, -drop, -step * 0.6), (-lean, 12, -3)), waist=(-8, coil + 12, -5),
                        arm=(105 * a, -32, 1.72 * r, 132 * a, -22), left=(140, -22, 1.6),
                        lfoot=((-0.04, 0, -step), (0, 8, 0)), rfoot=((0, 0, 0), (0, 16, 0)))),
        (f + (1 - f) * 0.5, "smooth", dict(lfoot=((-0.02, LIFT_BACK, -step * 0.45), (-4, 4, 0)))),
        last,
    ]
    clip = move(name, wid, dur, beats, [["Strike", STRIKE * dur]])
    clip.left_weight = body_lib.Lerp(free_arm(w * 0.6, f))
    return clip


def backhand(wid, name):
    s = STYLE[wid]
    dur = TIMING[wid][0]
    w, f, r, a = s["wind"], s["follow"], s["reach"], s["arc"]
    step, drop, lean, coil = s["step"], s["drop"], s["lean"], s["coil"]
    first, last = start_end()
    beats = [
        first,
        (w, "out", dict(root=((-0.04, -drop * 0.4, 0.05), (-4, 8, 2)), waist=(-6, coil + 6, -4),
                        arm=(98 * a, -34, 1.4 * r, 140 * a, -40), left=(-20, 0, 1.2),
                        rfoot=((0, 0, 0.02), (0, 0, 0)))),
        (w + (STRIKE - w) * 0.45, "in", dict(arm=(62 * a, -24, 1.75 * r, 85 * a, -28),
                                             rfoot=((0.03, LIFT, -step * 0.4), (-8, 0, 0)))),
        (STRIKE, "linear", dict(root=((0.02, -drop * 0.5, -step * 0.35), (-lean * 0.5, 0, 0)),
                                waist=(-2, -6, 0), arm=(12, 2, 1.88 * r, 32, -6),
                                rfoot=((0.04, 0, -step * 0.75), (0, -8, 0)), lfoot=((0, 0, 0), (0, -8, 0)),
                                left=(70, -6, 1.5))),
        (0.55, "linear", dict(arm=(-46 * a, 22, 1.86 * r, -42 * a, 30))),
        (f, "out", dict(root=((0.06, -drop * 0.6, -step * 0.4), (-lean * 0.6, -10, 3)),
                        waist=(4, -coil - 10, 6), arm=(-82 * a, 38, 1.76 * r, -100 * a, 48),
                        left=(120, -18, 1.55), rfoot=((0.04, 0, -step * 0.75), (0, -10, 0)),
                        lfoot=((0, 0, 0), (0, -12, 0)))),
        (f + (1 - f) * 0.5, "smooth", dict(rfoot=((0.02, LIFT_BACK, -step * 0.35), (-4, -4, 0)))),
        last,
    ]
    clip = move(name, wid, dur, beats, [["Strike", STRIKE * dur]])
    clip.left_weight = body_lib.Lerp(free_arm(w * 0.6, f))
    return clip


def chop(wid, name):
    s = STYLE[wid]
    dur = TIMING[wid][0]
    w, f, r, a = s["wind"], s["follow"], s["reach"], s["arc"]
    step, drop, lean, coil = s["step"], s["drop"], s["lean"], s["coil"]
    first, last = start_end()
    beats = [
        first,
        (w, "out", dict(root=((0.06, 0.04, 0.1), (5, -6, 0)), waist=(8, -coil * 0.8, 4),
                        arm=(-42 * a, 62, 1.35 * r, -150, 48), left=(14, 10, 1.45),
                        lfoot=((0, 0, 0.02), (0, 0, 0)))),
        (w + (STRIKE - w) * 0.45, "in", dict(arm=(-18 * a, 46, 1.72 * r, -40, 30),
                                             lfoot=((-0.02, LIFT, -step * 0.55), (-8, 0, 0)))),
        (STRIKE, "linear", dict(root=((-0.03, -drop * 0.8, -step * 0.45), (-lean * 0.8, 2, 0)),
                                waist=(-8, 6, -3), arm=(20, 4, 1.88 * r, 8, -24),
                                lfoot=((-0.03, 0, -step), (0, 6, 0)), rfoot=((0, 0, 0), (0, 8, 0)),
                                left=(110, -14, 1.5))),
        (0.55, "linear", dict(arm=(52 * a, -30, 1.86 * r, 58 * a, -52))),
        (f, "out", dict(root=((-0.06, -drop * 1.15, -step * 0.6), (-lean * 1.2, 10, -4)),
                        waist=(-14, coil, -8), arm=(76 * a, -52, 1.72 * r, 86 * a, -60),
                        left=(150, -26, 1.6), lfoot=((-0.03, 0, -step), (0, 8, 0)),
                        rfoot=((0, 0, 0), (0, 14, 0)))),
        (f + (1 - f) * 0.5, "smooth", dict(lfoot=((-0.02, LIFT_BACK, -step * 0.45), (-4, 4, 0)))),
        last,
    ]
    clip = move(name, wid, dur, beats, [["Strike", STRIKE * dur]])
    clip.left_weight = body_lib.Lerp(free_arm(w * 0.6, f))
    return clip


def thrust(wid, name):
    s = STYLE[wid]
    dur = TIMING[wid][0]
    w, r = s["wind"] + 0.04, s["reach"]
    step, drop, lean, coil = s["step"] * 1.5, s["drop"] * 1.3, s["lean"] * 1.2, s["coil"]
    first, last = start_end()
    beats = [
        first,
        (w, "out", dict(root=((0.06, 0.0, 0.16), (2, -10, 0)), waist=(0, -coil * 1.1, 2),
                        arm=(-62, -22, 1.0 * r, -6, -2), left=(6, 6, 1.55),
                        lfoot=((0, 0, 0.03), (0, 0, 0)))),
        (w + (STRIKE - w) * 0.5, "in", dict(arm=(-25, -10, 1.45 * r, -3, -1),
                                            lfoot=((-0.02, LIFT, -step * 0.55), (-8, 0, 0)))),
        (STRIKE, "linear", dict(root=((-0.04, -drop, -step * 0.7), (-lean, 6, 0)), waist=(-4, 18, 0),
                                arm=(6, -3, 1.96 * r, 2, -3), lfoot=((-0.04, 0, -step), (0, 4, 0)),
                                rfoot=((0, 0, 0), (0, 12, 0)), left=(150, -10, 1.6))),
        (0.58, "out", dict(root=((-0.04, -drop, -step * 0.72), (-lean, 6, 0)), waist=(-4, 20, 0),
                           arm=(7, -4, 1.96 * r, 3, -4), left=(152, -12, 1.6))),
        (0.76, "smooth", dict(arm=(-10, -10, 1.5 * r, -3, -4), lfoot=((-0.02, LIFT_BACK, -step * 0.5), (-4, 2, 0)))),
        last,
    ]
    clip = move(name, wid, dur, beats, [["Strike", STRIKE * dur]])
    clip.left_weight = body_lib.Lerp(free_arm(w * 0.5, 0.62))
    return clip


# --------------------------------------------------------------------------------------------
# the critical
# --------------------------------------------------------------------------------------------

def critical(wid, name):
    s = STYLE[wid]
    _, dur, tell_t, strike_t = TIMING[wid]
    tell, strike = tell_t, strike_t  # phases (the durations make seconds = phase * duration)
    r, a = s["reach"], s["arc"]
    lunge = {"Knife": 0.9, "ScrapMachete": 1.0, "PipeClub": 1.1}[wid]
    coil = 40
    first, last = start_end()
    settle = strike + 0.18
    back = (settle + 1) / 2
    coiled = dict(root=((0.12, -0.3, 0.2), (4, -10, 0)), waist=(4, -coil, 4),
                  arm=(-82 * a, 50, 1.3 * r, -168, 34), left=(8, 6, 1.55),
                  lfoot=((0.0, 0, -0.18), (0, 0, 0)), rfoot=((0.04, 0, 0.16), (0, -10, 0)))
    held = dict(coiled, waist=(5, -coil - 5, 5), arm=(-86 * a, 54, 1.28 * r, -172, 38),
                root=((0.13, -0.32, 0.22), (5, -11, 0)))
    coil_at = tell - 0.14
    beats = [
        first,
        # into the coil: the lead foot steps forward, then the back foot back, each off the ground
        (coil_at * 0.3, "smooth", dict(lfoot=((0.0, 0.12, -0.09), (0, 0, 0)))),
        (coil_at * 0.45, "smooth", dict(rfoot=((0, 0, 0), (0, 0, 0)))),
        (coil_at * 0.6, "smooth", dict(lfoot=((0.0, 0, -0.18), (0, 0, 0)))),
        (coil_at * 0.72, "smooth", dict(rfoot=((0.02, 0.14, 0.08), (0, -5, 0)))),
        (coil_at, "out", coiled),
        (tell + 0.06, "smooth", held),
        (strike - 0.12, "in", dict(arm=(-70 * a, 30, 1.6 * r, -120 * a, 14),
                                   lfoot=((-0.02, 0.2, -lunge * 0.5), (-10, 0, 0)),
                                   root=((0.06, -0.3, -lunge * 0.2), (0, -6, 0)))),
        (strike, "linear", dict(root=((-0.06, -0.38, -lunge * 0.62), (-14, 4, 0)), waist=(-10, 12, -4),
                                arm=(26, -26, 1.92 * r, 18, -28), lfoot=((-0.05, 0, -lunge), (0, 6, 0)),
                                rfoot=((0.04, 0, 0.16), (0, 14, 0)), left=(120, -16, 1.6))),
        (strike + 0.1, "out", dict(root=((-0.08, -0.4, -lunge * 0.66), (-15, 12, -3)),
                                   waist=(-12, 38, -8), arm=(92 * a, -40, 1.75 * r, 128 * a, -34),
                                   left=(150, -22, 1.6), lfoot=((-0.05, 0, -lunge), (0, 8, 0)),
                                   rfoot=((0.04, 0, 0.16), (0, 18, 0)))),
        (strike + 0.18, "smooth", dict(waist=(-12, 40, -8), arm=(96 * a, -42, 1.72 * r, 134 * a, -36))),
        # back to the stance: the lead foot steps back, then the back foot forward, each lifted
        (settle, "smooth", dict(lfoot=((-0.05, 0, -lunge), (0, 8, 0)), rfoot=((0.04, 0, 0.16), (0, 18, 0)))),
        ((settle + back) / 2, "smooth", dict(lfoot=((-0.03, LIFT_BACK, -lunge * 0.5), (-5, 4, 0)))),
        (back, "smooth", dict(lfoot=((0, 0, 0), (0, 0, 0)), rfoot=((0.04, 0, 0.16), (0, 18, 0)))),
        ((back + 1) / 2, "smooth", dict(rfoot=((0.02, 0.14, 0.08), (0, 9, 0)))),
        last,
    ]
    clip = move(name, wid, dur, beats, [["Tell", tell * dur], ["Strike", strike * dur]])
    clip.left_weight = body_lib.Lerp(free_arm(tell - 0.24, strike + 0.18))
    return clip


def _make(kind, wid, n):
    return lambda: kind(wid, f"{wid}_{n}")


CLIPS = []
for _wid, _kinds in (("Knife", [forehand, backhand, chop, thrust]), ("ScrapMachete", [forehand, backhand, chop, thrust]),
                     ("PipeClub", [forehand, backhand, chop])):
    for _i, _kind in enumerate(_kinds):
        CLIPS.append(_make(_kind, _wid, f"Swing{_i + 1}"))
    CLIPS.append(_make(critical, _wid, "Critical"))


def review_phases(clip):
    """The beats worth looking at in a preview: the wind-up's peak, the strike, the follow-through."""
    wid, kind = clip.weapon_id, clip.name.split("_")[1]
    if kind == "Critical":
        _, _, tell, strike = TIMING[wid]
        return [tell - 0.14, strike - 0.12, strike, strike + 0.1]
    s = STYLE[wid]
    return [s["wind"], STRIKE, 0.55, s["follow"]]
