"""The block (Config/Clips Block) for the knife, the scrap machete and the pipe club, full-body,
looped over 2 s: the weapon raised across the face on a diagonal, tip up toward the left shoulder,
the weapon arm high, the free forearm braced behind the flat, knees soft, a small breathing sway.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import body_lib  # noqa: E402
from combat_clips import move  # noqa: E402

WEAPONS = ("Knife", "ScrapMachete", "PipeClub")
SECONDS = 2.0
UP = (0.0, 1.0, 0.0)  # the flat toward the attacker on a raised diagonal

# the pose: (root, waist, left foot, right foot, arm, left)
BLOCK = dict(root=((0.0, -0.1, 0.02), (0, 4, 0)), waist=(-3, 12, 0), neck=(6, 0, 0),
             lfoot=((-0.06, 0, -0.16), (0, 4, 0)), rfoot=((0.04, 0, 0.06), (0, 10, 0)),
             arm=(12, 16, 1.38, 78, 30, UP), left=("brace", 0.5))
SWAY = dict(BLOCK, root=((0.0, -0.13, 0.03), (1, 5, 0)), waist=(-2, 13, 1),
            arm=(13, 14, 1.36, 79, 29, UP))


def block(wid):
    beats = [(0.0, "smooth", dict(BLOCK)), (0.5, "smooth", dict(SWAY)), (1.0, "smooth", dict(BLOCK))]
    clip = move(f"{wid}_Block", wid, SECONDS, beats, [], loop=True)
    clip.left_weight = body_lib.Lerp([(0.0, 1.0), (1.0, 1.0)])
    return clip


def review_phases(_clip):
    return [0.0, 0.25, 0.5, 0.75]


def _make(wid):
    return lambda: block(wid)


CLIPS = [_make(wid) for wid in WEAPONS]
