"""Authored weapon clips for the AK (R4Carbine) and the P9 (Config/Clips: Reload, Clear, Fire, FireAim).

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_clips.py -- . [preview|export] [clip]

Each clip keys three things and the solver does the rest every 1/30 s:
  - the gun: a move away from the hold, about the grip (the right hand rides on it, solved by the
    game's own arm IK so it never slips off);
  - the left hand: a point it reaches for (on the gun, on a magazine it carries, at the belt);
  - the gun's moving parts on their Motor6Ds from the Handle (magazine, bolt, slide, hammer).
Clips start and end on the exact hold Util/Pose draws. `preview` renders contact sheets to
assets/blender/previews/clips; `export` writes assets/animations/<clip>.json for the Studio builder.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# a clip is solved on the body it plays on (anim_lib.BODIES): Npc_ clips on the NPCs', the rest on
# the players'. One run is one body, so the Npc_ clips export in a run of their own (`export Npc_`).
_ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
os.environ.setdefault("AG_BODY", "npc" if len(_ARGS) > 2 and _ARGS[2].startswith("Npc_") else "player")
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
from anim_lib import Track, cf, deg, rx, ry, rz  # noqa: E402
from clip_holds import HOLDS  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
MODE = ARGS[1] if len(ARGS) > 1 else "preview"
ONLY = ARGS[2] if len(ARGS) > 2 else None

# gun parts: their Motor6D C0 on the Handle (assets/export/weapons/*.json centres)
PARTS = {
    "R4Carbine": {"Magazine": cf(0, -0.2712, -0.8357), "Bolt": cf(0.1402, 0.4001, -0.5855)},
    "P9Sidearm": {"Slide": cf(0, 0.2967, -0.3515), "Magazine": cf(0, -0.0258, 0.0017),
                  "Hammer": cf(0, 0.3047, 0.081)},
    "K91Rifle": {"Bolt": cf(0.2, 0.42, 0.05)},  # the part-built rifle's Bolt (Config/Weapons, WeaponModel)
}
I = Matrix.Identity(4)
BELT = Vector((-0.78, -1.12, -0.5))  # the left hip pouch, UpperTorso space


def about(point, rotation):
    """A rotation about `point` (in the frame it is applied in)."""
    p = Vector(point)
    return cf(*p) @ rotation @ cf(*(-p))


class Clip:
    def __init__(self, name, weapon_id, aiming, duration, gun, left, parts, markers):
        self.name, self.weapon_id, self.aiming, self.duration = name, weapon_id, aiming, duration
        self.hold = HOLDS[weapon_id]
        self.gun, self.left, self.parts, self.markers = gun, left, parts, markers

    def sample(self, t):
        hold = self.hold
        base = hold.weapon(self.aiming)
        weapon = base @ self.gun.at(t)
        ctx = {"weapon": weapon, "t": t, "parts": {}}
        part_frames = {}
        for name, track in self.parts.items():
            frame = track.at(t, ctx)  # UpperTorso space
            part_frames[name] = frame
            ctx["parts"][name] = frame
        poses = A.solve_right(weapon, hold, self.aiming)
        poses.update(A.solve_left_point(self.left.at(t, ctx), hold, self.aiming))
        for name, frame in part_frames.items():
            c0 = PARTS[self.weapon_id][name]
            poses[name] = c0.inverted() @ weapon.inverted() @ frame
        return poses, weapon, part_frames


class Keys(Track):
    """A Track whose values may be callables of the sample context, evaluated before blending."""

    def at(self, t, ctx=None):
        ks = self.keys

        def val(v):
            return v(ctx) if callable(v) else v

        if t <= ks[0][0]:
            return val(ks[0][1])
        for (t0, v0, *_), (t1, v1, *e) in zip(ks, ks[1:]):
            if t <= t1:
                ease = e[0] if e else "smooth"
                u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
                if ease == "step":
                    return val(v0) if u < 1 else val(v1)
                u = {"smooth": A.smooth(u), "in": u * u, "out": 1 - (1 - u) * (1 - u), "linear": u}[ease]
                a, b = val(v0), val(v1)
                if isinstance(a, Matrix):
                    return A.lerp_cf(a, b, u)
                return a + (b - a) * u
        return val(ks[-1][1])


# helpers that build key values from the sample context
def on_gun(local):
    return lambda c: c["weapon"] @ Vector(local)


def part_rest(weapon_id, name, extra=I):
    c0 = PARTS[weapon_id][name]
    return lambda c: c["weapon"] @ c0 @ extra


def at_part(name, local):
    return lambda c: c["parts"][name] @ Vector(local)


def belt_frame(tilt=I):
    return lambda c: cf(*BELT) @ tilt


def support(hold):
    return on_gun(hold.support)


# --------------------------------------------------------------------------------------------
# AK (R4Carbine)
# --------------------------------------------------------------------------------------------

AK = "R4Carbine"
AK_LUG = (0, 0.42, -0.14)  # the magazine's front lug, in the magazine's frame: it rocks about this
AK_KNOB = (0.185, 0.408, -0.696)  # the charging handle's knob on the Handle
AK_GRAB = (-0.11, 0.05, -0.02)  # where the left hand holds a magazine (its left face), magazine frame


def ak_reload():
    h = HOLDS[AK]
    tilt = cf(-0.06, 0.1, 0.12) @ rz(deg(-28)) @ rx(deg(7))
    rocked = about(AK_LUG, rx(deg(22)))
    gun = Keys([(0, I), (0.3, tilt), (1.95, tilt), (2.25, I), (2.4, I)])
    mag = Keys([
        (0, part_rest(AK, "Magazine")),
        (0.42, part_rest(AK, "Magazine")),
        (0.6, part_rest(AK, "Magazine", rocked @ cf(0, -0.12, 0.02)), "out"),
        (1.0, belt_frame(rx(deg(-15)) @ rz(deg(10)))),
        (1.2, belt_frame(rx(deg(-10)) @ rz(deg(6)))),
        (1.52, part_rest(AK, "Magazine", rocked @ cf(0, -0.04, 0))),
        (1.72, part_rest(AK, "Magazine"), "in"),
        (2.4, part_rest(AK, "Magazine")),
    ])
    bolt = Keys([(0, part_rest(AK, "Bolt")), (2.4, part_rest(AK, "Bolt"))])
    left = Keys([
        (0, support(h)),
        (0.18, on_gun((-0.15, -0.1, -0.95))),
        (0.42, at_part("Magazine", AK_GRAB)),
        (1.72, at_part("Magazine", AK_GRAB), "linear"),
        (1.8, at_part("Magazine", (-0.02, -0.62, 0.0))),
        (1.87, at_part("Magazine", (-0.02, -0.5, 0.0)), "in"),
        (2.05, on_gun((-0.12, -0.15, -1.0))),
        (2.25, support(h)),
        (2.4, support(h)),
    ])
    return Clip("R4Carbine_Reload", AK, False, 2.4, gun, left, {"Magazine": mag, "Bolt": bolt},
                [["MagOut", 0.5], ["MagIn", 1.72], ["Slap", 1.87]])


def ak_clear():
    h = HOLDS[AK]
    cant = cf(0.06, 0.12, 0.14) @ rz(deg(32)) @ rx(deg(8))
    gun = Keys([(0, I), (0.25, cant), (1.15, cant), (1.42, I), (1.6, I)])
    back = cf(0, 0, 0.27)
    bolt = Keys([
        (0, part_rest(AK, "Bolt")), (0.62, part_rest(AK, "Bolt")),
        (0.78, part_rest(AK, "Bolt", back), "out"), (0.9, part_rest(AK, "Bolt", back)),
        (0.95, part_rest(AK, "Bolt"), "in"), (1.6, part_rest(AK, "Bolt")),
    ])
    mag = Keys([(0, part_rest(AK, "Magazine")), (1.6, part_rest(AK, "Magazine"))])
    knob = (0.05, 0.02, -0.11)  # the knob, relative to the bolt carrier's centre
    left = Keys([
        (0, support(h)),
        (0.22, on_gun((0.0, 0.55, -0.9))),
        (0.55, at_part("Bolt", (knob[0] + 0.08, knob[1] + 0.06, knob[2]))),
        (0.62, at_part("Bolt", (knob[0] + 0.06, knob[1] + 0.03, knob[2]))),
        (0.9, at_part("Bolt", (knob[0] + 0.06, knob[1] + 0.03, knob[2])), "linear"),
        (0.95, on_gun((0.25, 0.47, -0.42)), "linear"),
        (1.1, on_gun((0.2, 0.62, -0.5))),
        (1.38, support(h)),
        (1.6, support(h)),
    ])
    return Clip("R4Carbine_Clear", AK, False, 1.6, gun, left, {"Magazine": mag, "Bolt": bolt},
                [["BoltBack", 0.78], ["BoltRelease", 0.95]])


def ak_fire(aiming):
    h = HOLDS[AK]
    kick = cf(0, 0.012, 0.07 if aiming else 0.12) @ rx(deg(2.0 if aiming else 3.5)) @ rz(deg(0.6))
    end = 0.18 if aiming else 0.22
    gun = Keys([(0, I), (0.035, kick, "out"), (end, I)])
    bolt = Keys([(0, part_rest(AK, "Bolt")), (0.03, part_rest(AK, "Bolt", cf(0, 0, 0.28)), "linear"),
                 (0.075, part_rest(AK, "Bolt"), "in"), (end, part_rest(AK, "Bolt"))])
    mag = Keys([(0, part_rest(AK, "Magazine")), (end, part_rest(AK, "Magazine"))])
    left = Keys([(0, support(h)), (end, support(h))])
    return Clip("R4Carbine_FireAim" if aiming else "R4Carbine_Fire", AK, aiming, end, gun, left,
                {"Magazine": mag, "Bolt": bolt}, [["Fire", 0.0]])


# --------------------------------------------------------------------------------------------
# P9 (P9Sidearm)
# --------------------------------------------------------------------------------------------

P9 = "P9Sidearm"
P9_GRAB = (-0.09, -0.08, 0.0)  # left hand on a magazine, magazine frame
P9_HAMMER_PIVOT = (0, -0.045, -0.01)  # in the hammer's frame


def p9_reload():
    h = HOLDS[P9]
    tilt = cf(0.06, 0.14, 0.28) @ rz(deg(-14)) @ rx(deg(18))
    gun = Keys([(0, I), (0.2, tilt), (1.25, tilt), (1.45, I), (1.6, I)])
    mag = Keys([
        (0, part_rest(P9, "Magazine")),
        (0.24, part_rest(P9, "Magazine")),
        (0.44, part_rest(P9, "Magazine", cf(0, -0.6, 0.06) @ rx(deg(12))), "in"),
        (0.47, belt_frame(rx(deg(-10))), "step"),
        (0.55, belt_frame(rx(deg(-10)))),
        (0.85, part_rest(P9, "Magazine", cf(0, -0.28, 0.0))),
        (1.0, part_rest(P9, "Magazine"), "in"),
        (1.6, part_rest(P9, "Magazine")),
    ])
    hold_still = {n: Keys([(0, part_rest(P9, n)), (1.6, part_rest(P9, n))]) for n in ("Slide", "Hammer")}
    left = Keys([
        (0, support(h)),
        (0.22, on_gun((-0.3, -0.35, 0.1))),
        (0.47, lambda c: Vector(BELT) + Vector((0.0, 0.18, 0.0))),
        (0.55, at_part("Magazine", P9_GRAB)),
        (1.0, at_part("Magazine", P9_GRAB), "linear"),
        (1.06, at_part("Magazine", (0.0, -0.36, 0.0))),
        (1.12, at_part("Magazine", (0.0, -0.26, 0.0)), "in"),
        (1.3, on_gun((-0.1, -0.2, 0.15))),
        (1.45, support(h)),
        (1.6, support(h)),
    ])
    parts = {"Magazine": mag, **hold_still}
    return Clip("P9Sidearm_Reload", P9, False, 1.6, gun, left, parts,
                [["MagOut", 0.28], ["MagIn", 1.0], ["Slap", 1.12]])


def p9_clear():
    h = HOLDS[P9]
    tilt = cf(0.04, 0.1, 0.18) @ rx(deg(12)) @ rz(deg(-10))
    gun = Keys([(0, I), (0.15, tilt), (0.82, tilt), (0.98, I), (1.1, I)])
    back = cf(0, 0, 0.22)
    slide = Keys([(0, part_rest(P9, "Slide")), (0.4, part_rest(P9, "Slide")),
                  (0.52, part_rest(P9, "Slide", back), "out"), (0.58, part_rest(P9, "Slide", back)),
                  (0.62, part_rest(P9, "Slide"), "in"), (1.1, part_rest(P9, "Slide"))])
    cocked = about(P9_HAMMER_PIVOT, rx(deg(-35)))
    hammer = Keys([(0, part_rest(P9, "Hammer")), (0.45, part_rest(P9, "Hammer")),
                   (0.52, part_rest(P9, "Hammer", cocked)), (1.1, part_rest(P9, "Hammer", cocked))])
    mag = Keys([(0, part_rest(P9, "Magazine")), (1.1, part_rest(P9, "Magazine"))])
    grip_slide = (-0.06, 0.06, 0.3)  # the slide's rear, slide frame
    left = Keys([
        (0, support(h)),
        (0.12, on_gun((0.0, -0.36, 0.02))),
        (0.18, on_gun((0.0, -0.25, 0.02)), "in"),
        (0.32, at_part("Slide", (grip_slide[0] - 0.05, grip_slide[1] + 0.06, grip_slide[2]))),
        (0.4, at_part("Slide", grip_slide)),
        (0.58, at_part("Slide", grip_slide), "linear"),
        (0.66, on_gun((-0.1, 0.32, 0.45)), "out"),
        (0.85, on_gun((-0.12, -0.05, 0.15))),
        (0.98, support(h)),
        (1.1, support(h)),
    ])
    return Clip("P9Sidearm_Clear", P9, False, 1.1, gun, left, {"Slide": slide, "Hammer": hammer, "Magazine": mag},
                [["Tap", 0.18], ["SlideBack", 0.52], ["SlideRelease", 0.62]])


def p9_fire(aiming):
    h = HOLDS[P9]
    kick = cf(0, 0.02, 0.05 if aiming else 0.08) @ rx(deg(5.0 if aiming else 9.0))
    end = 0.18 if aiming else 0.2
    gun = Keys([(0, I), (0.03, kick, "out"), (end, I)])
    slide = Keys([(0, part_rest(P9, "Slide")), (0.02, part_rest(P9, "Slide", cf(0, 0, 0.17)), "linear"),
                  (0.07, part_rest(P9, "Slide"), "in"), (end, part_rest(P9, "Slide"))])
    hammer = Keys([(0, part_rest(P9, "Hammer")),
                   (0.03, part_rest(P9, "Hammer", about(P9_HAMMER_PIVOT, rx(deg(-30))))),
                   (0.08, part_rest(P9, "Hammer")), (end, part_rest(P9, "Hammer"))])
    mag = Keys([(0, part_rest(P9, "Magazine")), (end, part_rest(P9, "Magazine"))])
    left = Keys([(0, support(h)), (end, support(h))])
    return Clip("P9Sidearm_FireAim" if aiming else "P9Sidearm_Fire", P9, aiming, end, gun, left,
                {"Slide": slide, "Hammer": hammer, "Magazine": mag}, [["Fire", 0.0]])


import gun_draw_clips  # noqa: E402
import k91_clips  # noqa: E402
import knife_clips  # noqa: E402
import melee_clips  # noqa: E402

import body_lib  # noqa: E402

# the full-body modules (combat_clips, guard_clips, action_clips, gait_clips, vault_clips, piece2_clips) add their clips here
BODY_MODULES = []
for _module in ("combat_clips", "guard_clips", "action_clips", "gait_clips", "vault_clips", "piece2_clips"):
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), _module + ".py")):
        BODY_MODULES.append(__import__(_module))
_bodied = {make().name for m in BODY_MODULES for make in m.CLIPS}


def _rest(wid):
    return lambda: body_lib.BodyClip(f"{wid}_Rest", wid, 0.5, {}, [])


CLIPS = [ak_reload, ak_clear, lambda: ak_fire(False), lambda: ak_fire(True), p9_reload, p9_clear,
         lambda: p9_fire(False), lambda: p9_fire(True)]
CLIPS += [make for make in knife_clips.CLIPS + melee_clips.CLIPS if make().name not in _bodied]
CLIPS += [make for m in BODY_MODULES for make in m.CLIPS]
CLIPS += gun_draw_clips.CLIPS  # the guns drawn from where they ride and put back
CLIPS += k91_clips.CLIPS  # the bolt-action, worked by hand
TEST_CLIPS = [_rest(w) for w in body_lib.WEAPONS]  # preview-only: the stance each body clip starts on


def frames_of(clip):
    fps = getattr(clip, "fps", A.FPS)
    times = [i / fps for i in range(int(clip.duration * fps + 1e-6) + 1)]
    if clip.duration - times[-1] > 1e-4:
        times.append(clip.duration)  # always end exactly on the hold
    keyed = getattr(clip, "export_joints", None)  # an arms-only clip keys only the arms it owns
    out = []
    for t in times:
        poses, _, _ = clip.sample(t)
        if keyed is not None:
            poses = {k: v for k, v in poses.items() if k in keyed}
        out.append((t, poses))
    return out


def main():
    clips = [make() for make in (TEST_CLIPS if MODE == "rest" else CLIPS)]
    if ONLY:
        clips = [c for c in clips if ONLY in c.name]
    # the other body's clips wait for a run on that body
    clips = [c for c in clips if c.name.startswith("Npc_") == (A.BODY == "npc")]
    if MODE == "export":
        for clip in clips:
            path = A.write_clip(os.path.join(ROOT, "assets", "animations", f"{clip.name}.json"), clip.name,
                                frames_of(clip), clip.markers, list(PARTS.get(clip.weapon_id, {}).keys()),
                                fps=getattr(clip, "fps", A.FPS), loop=getattr(clip, "loop", False),
                                priority=getattr(clip, "priority", "Action2"),
                                regions=getattr(clip, "regions", None))
            print("WROTE", path)
        return
    import clip_preview
    for clip in clips:
        clip_preview.sheet(ROOT, clip)


if __name__ == "__main__":
    main()
