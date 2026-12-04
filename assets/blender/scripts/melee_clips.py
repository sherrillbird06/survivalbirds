"""Melee clips for the makeshift weapons (Config/Clips: Swing1-4 and Critical), after Config/Melee's
moves for each, drawn the way knife_clips.py draws the knife's: a curved blade path through the keys,
a wind-up that accelerates into the strike and carries through past it, the weapon turning ahead of
the hand, and the body's twist and lean left to Util/Pose (Config/Melee keys them).

Scrap Machete (one hand, held like the knife, 60/105 s a swing): a diagonal down-cut from high on the
right, a rising backhand, an overhead chop, and a flat finisher swung from behind the hip across the
whole body; the free arm counter-swings. The critical is raised high behind the head, held through
the red tell, and brought down.

Pipe Club (one hand, 60/78 s a swing): held out by the right hip, head up, and swung wider and
heavier than the machete, the free arm counter-swinging. A flat swing from the right, the backswing
from the left, an overhead slam that ends the string; the critical is wound up over the right
shoulder and brought straight down into the ground in front.

Every clip starts and ends on the exact hold Util/Pose draws (Config/WeaponHolds: Pistol for the
machete, Club for the club) and crosses in front of the chest at Config/Melee.STRIKE_AT (0.42).
"""

import anim_lib as A
from anim_lib import cf, deg, from_components, rot, rx, ry, rz
from clip_holds import CAPTURED, HOLDS, PISTOL
from knife_clips import FPS, KnifeClip, Path

MACHETE = "ScrapMachete"
CLUB = "PipeClub"
MACHETE_SWING = 60 / 105  # Config/Weapons ScrapMachete rpm
MACHETE_CRIT = 1.1  # Config/Melee MACHETE_CRIT.duration
CLUB_SWING = 60 / 78
CLUB_CRIT = 1.3
CLUB_YAW = 18  # Config/WeaponHolds Club yaw

# the machete is held like the knife (class Pistol, the same Tool.Grip)
HOLDS[MACHETE] = PISTOL
CAPTURED[MACHETE] = CAPTURED["P9Sidearm"]

# the club's hold (Config/WeaponHolds Club): the stance's Root from the capture, the shoulders turned
# by its yaw the way Util/Pose turns them (Waist = Angles(0, -yaw, 0), as the P9's capture shows)
_root = CAPTURED["P9Sidearm"][False]["Root"]
_waist = A.components(ry(deg(-CLUB_YAW)))
CAPTURED[CLUB] = {a: {"Root": _root, "Waist": _waist} for a in (False, True)}
_club_grip = cf(0.95, -0.35, -0.85) @ rx(deg(62)) @ ry(deg(-6)) @ rz(deg(-14))
CLUB_HOLD = A.Hold(
    hip_grip=_club_grip, aim_grip=_club_grip, yaw_hip=CLUB_YAW, yaw_aim=CLUB_YAW,
    support=None, tool_grip=cf(0, -0.05, 0),
    waist_root_rotation={a: rot(from_components(_root)) @ ry(deg(-CLUB_YAW)) for a in (False, True)},
)
HOLDS[CLUB] = CLUB_HOLD

REST = None


class MacheteClip(KnifeClip):
    weapon_id = MACHETE

    def __init__(self, *args):
        super().__init__(*args)
        self.hold = HOLDS[MACHETE]


class ClubClip(KnifeClip):
    """The club in the right hand alone, from its own hold; the free arm counter-swings."""
    weapon_id = CLUB

    def __init__(self, name, duration, path_keys, left_keys, left_weight, markers):
        super().__init__(name, duration, path_keys, left_keys, left_weight, markers)
        self.hold = CLUB_HOLD
        self.rest = self.hold.weapon(False)
        self.path = Path(path_keys, self.rest)


LEFT_REST = (-0.6, 0.0, -0.9)
FREE = [(0.0, 0.0), (0.14, 1.0), (0.74, 1.0), (0.96, 0.0)]


# ---------------------------------------------------------------- Scrap Machete
def m_swing1():
    # diagonal down-cut: raised high over the right shoulder, cut down and across to the left hip
    keys = [
        (0.0, REST, None),
        (0.24, (1.95, 1.55, 0.35), (45, -70, 22), "out"),
        (0.32, (1.7, 1.3, -0.6), (25, -45, 14), "in"),
        (0.42, (0.7, 0.55, -1.7), (-10, 5, 0), "linear"),
        (0.54, (-0.35, -0.2, -1.45), (-40, 60, -10), "linear"),
        (0.7, (-0.6, -0.45, -1.1), (-48, 78, -14), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.24, (-0.35, 0.45, -1.35)), (0.42, (-0.8, 0.1, -0.7)),
            (0.7, (-0.95, -0.1, -0.45)), (1.0, LEFT_REST)]
    return MacheteClip("ScrapMachete_Swing1", MACHETE_SWING, keys, left, FREE,
                       [["Strike", 0.42 * MACHETE_SWING]])


def m_swing2():
    # rising backhand: from low on the left up and out past the right shoulder
    keys = [
        (0.0, REST, None),
        (0.24, (-0.45, -0.3, -0.85), (-30, 85, -16), "out"),
        (0.32, (-0.25, -0.05, -1.4), (-15, 55, -8), "in"),
        (0.42, (0.85, 0.5, -1.75), (10, -5, 0), "linear"),
        (0.54, (1.9, 0.95, -1.15), (28, -60, 12), "linear"),
        (0.7, (2.2, 1.15, -0.6), (34, -78, 16), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.24, (-0.9, 0.2, -0.55)), (0.42, (-0.5, 0.3, -1.3)),
            (0.7, (-0.6, 0.2, -1.1)), (1.0, LEFT_REST)]
    return MacheteClip("ScrapMachete_Swing2", MACHETE_SWING, keys, left, FREE,
                       [["Strike", 0.42 * MACHETE_SWING]])


def m_swing3():
    # overhead chop, all the weight brought down behind it
    keys = [
        (0.0, REST, None),
        (0.26, (1.05, 2.4, 0.35), (95, 0, 0), "out"),
        (0.34, (0.95, 1.95, -0.75), (50, 0, 0), "in"),
        (0.42, (0.65, 0.75, -1.8), (-15, 5, 0), "linear"),
        (0.54, (0.5, -0.35, -1.65), (-60, 10, 0), "linear"),
        (0.7, (0.55, -0.6, -1.4), (-68, 12, 0), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.26, (-0.45, 0.55, -1.45)), (0.42, (-0.85, 0.05, -0.6)),
            (0.7, (-0.85, -0.1, -0.6)), (1.0, LEFT_REST)]
    return MacheteClip("ScrapMachete_Swing3", MACHETE_SWING, keys, left, FREE,
                       [["Strike", 0.42 * MACHETE_SWING]])


def m_swing4():
    # the finisher: drawn back behind the right hip and swung flat across the whole body
    keys = [
        (0.0, REST, None),
        (0.28, (2.3, 0.55, 0.85), (0, -100, 10), "out"),
        (0.36, (1.95, 0.45, -0.45), (0, -60, 6), "in"),
        (0.44, (0.6, 0.35, -1.8), (0, 0, 0), "linear"),
        (0.56, (-0.7, 0.3, -1.4), (0, 70, -10), "linear"),
        (0.74, (-1.0, 0.25, -0.9), (0, 92, -14), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.28, (-0.3, 0.4, -1.5)), (0.44, (-0.95, 0.05, -0.35)),
            (0.74, (-0.9, 0.0, -0.5)), (1.0, LEFT_REST)]
    weight = [(0.0, 0.0), (0.16, 1.0), (0.78, 1.0), (0.96, 0.0)]
    return MacheteClip("ScrapMachete_Swing4", MACHETE_SWING, keys, left, weight,
                       [["Strike", 0.44 * MACHETE_SWING]])


def m_critical():
    keys = [
        (0.0, REST, None),
        (0.3, (1.45, 2.45, 0.95), (115, -20, 20), "out"),
        (0.42, (1.5, 2.5, 1.0), (116, -20, 20)),
        (0.5, (1.55, 2.55, 1.05), (118, -20, 20), "linear"),
        (0.58, (1.1, 1.5, -0.6), (45, 0, 10), "in"),
        (0.66, (0.05, -0.55, -1.9), (-75, 30, 0), "linear"),
        (0.78, (-0.25, -0.8, -1.6), (-82, 36, -4), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.3, (-0.35, 0.65, -1.5)), (0.5, (-0.35, 0.65, -1.48)),
            (0.66, (-1.0, -0.1, -0.25)), (0.84, (-0.9, -0.05, -0.4)), (1.0, LEFT_REST)]
    weight = [(0.0, 0.0), (0.12, 1.0), (0.86, 1.0), (0.97, 0.0)]
    return MacheteClip("ScrapMachete_Critical", MACHETE_CRIT, keys, left, weight,
                       [["Tell", 0.42 * MACHETE_CRIT], ["Strike", 0.66 * MACHETE_CRIT]])


# ---------------------------------------------------------------- Pipe Club
# Turns are about the hold, where the club stands up past the right shoulder (pitched 58 degrees):
# yaw swings it round flat, pitch lays it forward or back.
def c_swing1():
    # flat swing from the right: cocked back wide round the right side, then round in front to the left
    keys = [
        (0.0, REST, None),
        (0.26, (1.7, 0.4, 0.45), (-35, -80, 12), "out"),
        (0.34, (1.55, 0.3, -0.5), (-45, -50, 6), "in"),
        (0.42, (0.55, 0.2, -1.6), (-58, 0, 0), "linear"),
        (0.54, (-0.45, 0.1, -1.3), (-55, 55, -6), "linear"),
        (0.72, (-0.8, 0.0, -0.85), (-50, 80, -10), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.26, (-0.35, 0.35, -1.35)), (0.42, (-0.95, 0.05, -0.5)),
            (0.72, (-1.0, -0.1, -0.45)), (1.0, LEFT_REST)]
    return ClubClip("PipeClub_Swing1", CLUB_SWING, keys, left, FREE, [["Strike", 0.42 * CLUB_SWING]])


def c_swing2():
    # the backhand: from across the left side round to the right
    keys = [
        (0.0, REST, None),
        (0.26, (-0.55, 0.35, -0.7), (-45, 85, -10), "out"),
        (0.34, (-0.3, 0.3, -1.25), (-55, 55, -5), "in"),
        (0.42, (0.6, 0.2, -1.65), (-58, 0, 0), "linear"),
        (0.54, (1.5, 0.2, -1.1), (-52, -58, 6), "linear"),
        (0.72, (1.8, 0.25, -0.5), (-45, -80, 10), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.26, (-0.95, 0.2, -0.5)), (0.42, (-0.45, 0.3, -1.3)),
            (0.72, (-0.55, 0.2, -1.15)), (1.0, LEFT_REST)]
    return ClubClip("PipeClub_Swing2", CLUB_SWING, keys, left, FREE, [["Strike", 0.42 * CLUB_SWING]])


def c_swing3():
    # overhead slam: lifted high over the right shoulder, the head hanging back, brought down hard
    keys = [
        (0.0, REST, None),
        (0.28, (0.8, 1.5, 0.15), (40, 0, 0), "out"),
        (0.36, (0.75, 1.4, -0.55), (10, 0, 0), "in"),
        (0.44, (0.55, 0.6, -1.5), (-70, 0, 0), "linear"),
        (0.56, (0.45, -0.3, -1.4), (-125, 0, 0), "linear"),
        (0.74, (0.45, -0.45, -1.25), (-130, 0, 0), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.28, (-0.4, 0.5, -1.35)), (0.44, (-0.9, 0.0, -0.55)),
            (0.74, (-0.95, -0.1, -0.5)), (1.0, LEFT_REST)]
    return ClubClip("PipeClub_Swing3", CLUB_SWING, keys, left, FREE, [["Strike", 0.44 * CLUB_SWING]])


def c_critical():
    # wound up high over the right shoulder, the free hand out in front, held through the tell, then down
    keys = [
        (0.0, REST, None),
        (0.32, (0.85, 1.55, 0.3), (50, -15, 10), "out"),
        (0.5, (0.87, 1.58, 0.33), (52, -15, 10)),
        (0.6, (0.9, 1.6, 0.36), (54, -15, 10), "linear"),
        (0.66, (0.65, 1.05, -0.8), (-20, -5, 4), "in"),
        (0.72, (0.45, -0.15, -1.45), (-115, 0, 0), "linear"),
        (0.84, (0.45, -0.4, -1.3), (-132, 0, 0), "out"),
        (1.0, REST, None),
    ]
    left = [(0.0, LEFT_REST), (0.32, (-0.35, 0.55, -1.4)), (0.6, (-0.35, 0.6, -1.4)),
            (0.72, (-0.95, -0.05, -0.45)), (0.84, (-1.0, -0.1, -0.45)), (1.0, LEFT_REST)]
    weight = [(0.0, 0.0), (0.12, 1.0), (0.88, 1.0), (0.97, 0.0)]
    return ClubClip("PipeClub_Critical", CLUB_CRIT, keys, left, weight,
                    [["Tell", 0.5 * CLUB_CRIT], ["Strike", 0.72 * CLUB_CRIT]])


CLIPS = [m_swing1, m_swing2, m_swing3, m_swing4, m_critical, c_swing1, c_swing2, c_swing3, c_critical]
