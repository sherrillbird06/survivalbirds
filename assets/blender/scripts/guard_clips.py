"""The guard (Config/Clips: Block, Parry, Deflect, Blocked, Recoil) for the knife, the scrap machete
and the pipe club, full-body, after the owner's reference (movement feel only):

  - Block (looped, 2 s): the weapon raised across the face on a diagonal, tip up toward the left
    shoulder, the weapon arm high, the free forearm braced behind the flat, knees soft, a small
    breathing sway;
  - Parry (0.35 s, as the guard goes up): the weapon snaps out across the line by 0.1 s, holds
    through 0.22 s, settles into the block by 0.35 s;
  - Deflect (0.3 s, your guard parried a hit): a sharp outward beat and a planted half-step, back
    to the block;
  - Blocked (0.3 s, a hit landed on your block): shoved back at the hips, the guard pressed toward
    the face, back to the block;
  - Recoil (1.1 s = Config/Guard.PARRY_STUN, fitted to the stun left; you were parried): the weapon
    arm thrown up and back past the head, the chest arched, a stagger step back, then back into
    the stance.

Block, Deflect and Blocked start and end on the block pose (the guard holds between them); Parry
starts on the stance and Recoil ends on it.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import body_lib  # noqa: E402
from combat_clips import REST, move  # noqa: E402

WEAPONS = ("Knife", "ScrapMachete", "PipeClub")
TIMES = {"Block": 2.0, "Parry": 0.35, "Deflect": 0.3, "Blocked": 0.3, "Recoil": 1.1}  # Config/Clips.TIMES
UP = (0.0, 1.0, 0.0)  # the flat toward the attacker on a raised diagonal

# the guard: (root, waist, left foot, right foot, arm, left)
BLOCK = dict(root=((0.0, -0.1, 0.02), (0, 4, 0)), waist=(-3, 12, 0), neck=(6, 0, 0),
             lfoot=((-0.06, 0, -0.16), (0, 4, 0)), rfoot=((0.04, 0, 0.06), (0, 10, 0)),
             arm=(12, 16, 1.38, 78, 30, UP), left=("brace", 0.5))
SWAY = dict(BLOCK, root=((0.0, -0.13, 0.03), (1, 5, 0)), waist=(-2, 13, 1),
            arm=(13, 14, 1.36, 79, 29, UP))


def stance_ends(beats):
    rest = {k: REST for k in ("root", "waist", "neck", "lfoot", "rfoot", "arm")}
    return [(0.0, "smooth", dict(rest))] + beats


def block(wid):
    beats = [(0.0, "smooth", dict(BLOCK)), (0.5, "smooth", dict(SWAY)), (1.0, "smooth", dict(BLOCK))]
    clip = move(f"{wid}_Block", wid, TIMES["Block"], beats, [], loop=True)
    clip.left_weight = body_lib.Lerp([(0.0, 1.0), (1.0, 1.0)])
    return clip


def parry(wid):
    snap = dict(BLOCK, root=((0.0, -0.12, -0.1), (-4, 8, 0)), waist=(-6, 22, -2),
                arm=(8, 10, 1.66, 90, 18, UP), lfoot=((-0.06, 0, -0.2), (0, 4, 0)))
    beats = stance_ends([
        # the lead foot steps in off the ground (a flat slide forward reads as the foot dragging)
        (0.05 / 0.35, "smooth", dict(lfoot=((-0.03, 0.14, -0.1), (-6, 2, 0)))),
        (0.1 / 0.35, "out", snap),
        (0.22 / 0.35, "smooth", dict(snap, arm=(9, 11, 1.64, 88, 19, UP))),
        (1.0, "smooth", dict(BLOCK)),
    ])
    clip = move(f"{wid}_Parry", wid, TIMES["Parry"], beats, [["Snap", 0.1]])
    clip.left_weight = body_lib.Lerp([(0.0, 0.0), (0.25, 1.0), (1.0, 1.0)])
    return clip


def deflect(wid):
    beat = dict(BLOCK, root=((0.02, -0.16, -0.12), (-5, -2, 0)), waist=(-4, -6, 3),
                arm=(-14, 30, 1.7, 30, 52, UP), left=(70, -10, 1.35),
                lfoot=((-0.08, 0.0, -0.3), (0, 4, 0)))
    beats = [
        (0.0, "smooth", dict(BLOCK)),
        (0.2, "smooth", dict(lfoot=((-0.07, 0.15, -0.24), (-6, 4, 0)))),
        (0.38, "out", beat),
        (0.55, "smooth", dict(beat, arm=(-12, 30, 1.66, 34, 50, UP))),
        (0.78, "smooth", dict(lfoot=((-0.07, 0.12, -0.23), (-4, 4, 0)))),  # back to the guard, lifted
        (1.0, "smooth", dict(BLOCK)),
    ]
    clip = move(f"{wid}_Deflect", wid, TIMES["Deflect"], beats, [])
    clip.left_weight = body_lib.Lerp([(0.0, 1.0), (0.3, 0.6), (0.6, 0.6), (1.0, 1.0)])
    return clip


def blocked(wid):
    pushed = dict(BLOCK, root=((0.02, -0.16, 0.28), (7, 2, 0)), waist=(6, 10, -2), neck=(-4, 0, 0),
                  arm=(14, 22, 1.1, 80, 32, UP))
    beats = [
        (0.0, "smooth", dict(BLOCK)),
        (0.3, "out", pushed),
        (1.0, "smooth", dict(BLOCK)),
    ]
    clip = move(f"{wid}_Blocked", wid, TIMES["Blocked"], beats, [], priority="Action3")
    clip.left_weight = body_lib.Lerp([(0.0, 1.0), (1.0, 1.0)])
    return clip


def recoil(wid):
    thrown = dict(root=((0.04, -0.04, 0.2), (8, -6, 2)), waist=(18, -14, 4), neck=(-10, 0, 0),
                  arm=(-24, 104, 1.72, -160, 62), left=(118, -28, 1.6),
                  lfoot=((0, 0, 0), (0, 0, 0)), rfoot=((0.02, 0.12, 0.2), (8, 0, 0)))
    staggered = dict(thrown, root=((0.05, -0.12, 0.3), (6, -8, 2)), waist=(14, -12, 4),
                     arm=(-26, 100, 1.68, -164, 58), rfoot=((0.04, 0, 0.38), (0, -6, 0)))
    beats = stance_ends([
        (0.14, "out", thrown),
        (0.34, "smooth", staggered),
        (0.55, "smooth", dict(staggered, root=((0.05, -0.14, 0.3), (4, -6, 1)), waist=(9, -10, 3),
                              arm=(-20, 80, 1.6, -150, 48))),
        (0.78, "smooth", dict(rfoot=((0.03, 0.08, 0.2), (-4, -3, 0)))),
        (1.0, "smooth", {k: REST for k in ("root", "waist", "neck", "lfoot", "rfoot", "arm")}),
    ])
    clip = move(f"{wid}_Recoil", wid, TIMES["Recoil"], beats, [], priority="Action3")
    clip.left_weight = body_lib.Lerp([(0.0, 0.0), (0.12, 1.0), (0.55, 1.0), (0.9, 0.0)])
    return clip


def review_phases(clip):
    kind = clip.name.split("_")[1]
    return {"Block": [0.0, 0.25, 0.5, 0.75], "Parry": [0.15, 0.29, 0.63, 1.0],
            "Deflect": [0.2, 0.38, 0.55, 0.8], "Blocked": [0.15, 0.3, 0.6, 0.9],
            "Recoil": [0.14, 0.34, 0.55, 0.8]}[kind]


def _make(kind, wid):
    return lambda: kind(wid)


CLIPS = [_make(kind, wid) for wid in WEAPONS for kind in (block, parry, deflect, blocked, recoil)]
