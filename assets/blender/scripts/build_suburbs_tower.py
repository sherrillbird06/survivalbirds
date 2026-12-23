"""The Suburbs' flag (O1): a railway water tower of brick with a boarded tank house, 84 studs tall, sculpted the way
build_halt.py does it. The steel tank was cut up for scrap; the stair still climbs to its floor.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_tower.py -- parts | pieces | look <group>

Measured from docs/references/zones/suburbs/tower_brick_timber_head.jpg (835 px tall, taken as 84 studs):
  shaft across      200 px   20.1   built 21.3 (144 headers a course)
  corbel            45 px    4.5    17 courses, out 2.9
  tank house        285 px   28.7   sixteen sides, 28.6 across the flats
  its wall          185 px   18.6   two tiers of boards, 18.4
  window            3 x 3 panes in a red frame, in the upper tier
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from suburbs_lib import *  # noqa: F403
from suburbs_lib import COURSE, SCENES, H, Headers, L, Part, Round, boards, box, group, main, sash, shards, soft, stretched, widths
from brick_lib import brick
from build_halt import bar, bolts, concrete, edge_of, part, plain, plank, runs, several, splits, steel, timber, wood_paint, wood_relief
from part_lib import extrude, step, tube

BRICKS = 72  # whole bricks' worth round the shaft
WIDE = BRICKS * 0.929 / 8
R = WIDE * 8 / math.tau
INNER = R - 1.9
ROW = 30  # courses in a panel
RISE = ROW * COURSE
SHAFT = 7 * RISE
CORBEL = 17
FLOOR = SHAFT + CORBEL * COURSE
SIDES = 16
FLAT = 14.3  # the tank house, middle to flat
SIDE = 2 * FLAT * math.tan(math.pi / SIDES)
TIER = 9.2


def wrap(r):
    def warp(co):
        a, d = (co[:, 0] - WIDE / 2) / r, r - co[:, 1]
        return np.stack([d * np.sin(a), -d * np.cos(a), co[:, 2]], axis=1)

    return warp


def wrap_in(r, wide):
    def warp(co):
        a, d = (co[:, 0] - wide / 2) / r, r + co[:, 1]
        return np.stack([d * np.sin(a), d * np.cos(a), co[:, 2]], axis=1)

    return warp


# --- Brick ------------------------------------------------------------------------------------------------

RED = brick(tones=("#5E382D", "#8C5442"), odd="#463430", heart="#97644F", mortar="#80776A")


def wall_marks(seed, foot=False, streaks=0.5):
    def marks(co, n):
        z = co[:, 2]
        low = np.exp(-z / 2.2) if foot else 0 * z
        band = step(0.05, 0.5, soft(co * (1, 1, 0.12), 0.45, seed, 4))
        return dict(damp=np.clip(streaks * band + 0.8 * low, 0, 1), rust=0, soot=np.clip(0.30 * step(0.0, 0.5, soft(co, 0.3, seed + 4, 3)) + 0.35 * low, 0, 1))

    return marks


def moss_low(co, n):
    return 0.6 * np.exp(-co[:, 2] / 1.1) + 0.15 * np.exp(-co[:, 2] / 4)


def panel(name, holes=(), foot=False, seed=1, lost=(), real=False, texels=100):
    """The lowest ring, where people stand next to it, has every brick in the game mesh too."""
    H.PARTS[name] = Round(name, RED, [Headers((0, 0), (WIDE, 0), ROW, "vv", openings=list(holes))], wall_marks(seed, foot), seed=seed * 17, spalls=0.02, lost=list(lost), texels=texels, warp=wrap(R), moss=moss_low if foot else None, real=real)


DOOR = (2.05, 6.31, 0, 28)
SLIT = (3.33, 5.03, 7, 27)
panel("TowerBrick1", seed=1)
panel("TowerBrick2", seed=2, lost=[(np.array((3.0, 0.2, 5.0)), 0.7)])
panel("TowerBrickSlit", [SLIT], seed=3)
panel("TowerBrickFoot", foot=True, real=True, seed=4, lost=[(np.array((6.2, 0.2, 1.0)), 1.0), (np.array((1.4, 0.2, 2.6)), 0.6)])
panel("TowerBrickDoor", [DOOR], foot=True, real=True, seed=5, lost=[(np.array((1.4, 0.2, 1.4)), 0.7)])
panel("RingStop", texels=4)  # the shaft as feet and bullets meet it
panel("RingStopDoor", [DOOR], texels=4)
panel("RingStopSlit", [SLIT], texels=4)

steps, at, out = [], 0, 0.0
for i, high in enumerate((1, 1, 2, 2, 1, 2, 2, 2, 2, 2)):
    out = 0.16 if i in (1,) else out + 0.31
    steps.append(Headers((0, -out), (WIDE, -out), high, "vv", first=at))
    at += high
CORBEL_OUT = out
H.PARTS["TowerCorbel"] = Round("TowerCorbel", RED, steps, lambda co, n: dict(damp=0.35 + 0.4 * step(0.0, 0.5, soft(co, 0.5, 8, 3)), rust=0, soot=np.clip(0.5 + 0.3 * soft(co, 0.7, 6, 3), 0, 1)), seed=77, spalls=0.05, texels=100, warp=wrap(R))

IN_WIDE = math.tau * INNER / 8
LIMED = brick(tones=("#7A5547", "#9A6D5A"), odd="#5E4238", heart="#A0705A", mortar="#8B8172", paint="#ABA698", grain=0.9)
for i in range(3):  # the third is the lowest ring, brick by brick
    H.PARTS[f"TowerInner{i + 1}"] = Round(f"TowerInner{i + 1}", LIMED, [Headers((0, 0), (IN_WIDE, 0), ROW, "vv")],
                                          lambda co, n, i=i: dict(four=np.clip(0.74 + 0.40 * soft(co, 0.5, 20 + i, 4) - 0.5 * np.exp(-co[:, 2] / 1.2), 0, 1), damp=np.clip(0.2 + 0.6 * soft(co * (1, 1, 0.2), 0.5, i + 3, 3), 0, 1), rust=0, soot=0.15),
                                          seed=140 + i, spalls=0.09 if i == 2 else 0.03, texels=64, warp=wrap_in(INNER, IN_WIDE), real=i == 2)


def liner(w, h, deep):
    """The plastered throat of an opening: two cheeks, a head and a sill."""

    def base(bm):
        t = 0.16
        box(bm, (-w / 2 - t, 0, -0.12), (w / 2 + t, deep, 0.02))
        box(bm, (-w / 2 - t, 0, h - 0.02), (w / 2 + t, deep, h + 0.14))
        box(bm, (-w / 2 - t, 0, -0.1), (-w / 2 + 0.02, deep, h + 0.1))
        box(bm, (w / 2 - 0.02, 0, -0.1), (w / 2 + t, deep, h + 0.1))

    return base


LIME = concrete(tint="#A49D8E", one="#ABA698")
part("SlitLiner", LIME, liner(1.70, 20 * COURSE, 1.62), tris=320, voxel=0.05, arris=0.04, real=320, texels=56, paint=lambda co, n: dict(one=0.6, damp=runs(co, n)))
part("DoorLiner", LIME, liner(4.26, 28 * COURSE, 1.62), tris=360, voxel=0.06, arris=0.05, real=420, texels=56, paint=lambda co, n: dict(one=0.55 - 0.5 * np.exp(-co[:, 2] / 1.0), damp=np.clip(runs(co, n) + np.exp(-co[:, 2] / 0.9), 0, 1)))
part("SlitSill", concrete(tint="#8A8375"), lambda bm: extrude(bm, [(-0.5, 0.0), (0.4, 0.0), (0.4, 0.24), (0.2, 0.24), (-0.5, 0.14)], -1.15, 1.15), tris=220, voxel=0.03, arris=0.03, real=260, texels=80,
     cuts=[((0.8, -0.5, 0.1), (0.3, 0.12, 0.14))], paint=lambda co, n: dict(damp=0.5))
part("DoorLintel", concrete(tint="#857F72"), lambda bm: box(bm, (-2.85, -0.05, 0), (2.85, 0.42, 0.62)), tris=320, voxel=0.04, arris=0.04, real=420, texels=80, cuts=[((1.9, -0.08, 0.05), (0.7, 0.2, 0.18))], paint=lambda co, n: dict(damp=0.35, soot=0.2))
part("TowerStep", concrete(tint="#8A8375"), lambda bm: box(bm, (-2.6, -1.9, -0.5), (2.6, 0.2, 0.36)), tris=420, voxel=0.05, arris=0.05, real=520, texels=80, cuts=[((-2.5, -1.9, 0.36), (0.6, 0.5, 0.3)), ((1.0, -1.95, 0.4), (0.7, 0.2, 0.2))], paint=lambda co, n: dict(damp=0.4), moss=lambda co, n: 0.5 * np.clip(-co[:, 1] - 0.6, 0, 1))


PEEL = lambda co, n: dict(one=0.52 + 0.35 * soft(co, 1.6, 5, 4), damp=0.2)  # noqa: E731
part("SlitSash", timber(paint="#8A8579", tint="#80776A"), sash(2, 5, 1.66, 5.3), voxel=None, cell=0.05, texels=80, relief=wood_relief(5, 0.008), paint=PEEL)
part("RedSash", timber(paint="#7E4338", tint="#80776A"), sash(3, 3, 2.9, 3.3, 0.12, 0.24, 0.22), voxel=None, cell=0.05, real=900, texels=100, relief=wood_relief(6, 0.008), paint=PEEL)


GLASS = plain("#4E5755", 0.18, 0.8)
part("SlitGlass", GLASS, shards(1.6, 5.2, 3, 2, 5), voxel=None, cell=0.2, texels=40)
part("RedGlass", GLASS, shards(2.8, 3.2, 8, 3, 3, 0.8), voxel=None, cell=0.2, texels=40)

# --- Boards ------------------------------------------------------------------------------------------------

GREY = timber(tint="#7C776D", dark="#3F3B35")


def board_paint(seed, wet=0.3):
    def paint(co, n):
        streak = step(0.0, 0.5, L.E.fractal(co + seed * 2.3, (0.12, 1.6, 1.6), 4))
        return dict(damp=np.clip(wet * streak + 0.7 * np.exp(-np.abs(co[:, 0]) / 0.5), 0, 1), broken=(np.abs(n[:, 0]) > 0.7).astype(float) * 0.7, soot=0.35 * streak)

    return paint


def cladding(name, seed, **k):
    part(name, GREY, boards(TIER, widths(SIDE - 0.02, 0.56, seed), 0.13, seed, **k), voxel=None, cell=0.09, texels=96, relief=wood_relief(seed, 0.020), paint=board_paint(seed), hidden={3: 0.6, 4: 0.3, 5: 0.3, 0: 0.5, 1: 0.5})


cladding("TankBoards1", 11)
cladding("TankBoards2", 12)
cladding("TankBoards3", 13, lost={2: 6.6})
cladding("TankBoards4", 14, lost={7: 2.2, 4: 7.5})
cladding("TankBoardsWin", 15, hole=(3.6, 6.9, SIDE / 2 - 1.45, SIDE / 2 + 1.45))
cladding("TankBoardsGap", 16, lost={3: 0.9, 4: 1.4, 5: 0.7})
for i in range(2):
    part(f"Beam{i + 1}", timber(tint=("#6E675B", "#777064")[i], dark="#3C362E"), plank(10, 0.52, 0.52), tris=70, voxel=0.045, arris=0.05, texels=64, relief=wood_relief(30 + i, 0.03), grooves=splits(10, 0.2, 0.26, 33 + i), paint=wood_paint(10, 0, 0.15))
    part(f"Strake{i + 1}", timber(tint=("#7A7468", "#6F695E")[i]), plank(5.9, 0.62, 0.14), tris=70, voxel=0.028, arris=0.03, texels=90, relief=wood_relief(36 + i, 0.018), grooves=splits(5.9, 0.25, 0.07, 38 + i), paint=wood_paint(5.9, 0, 0.3, [(-2.6, 0), (2.6, 0.05)]))
for i in range(3):
    part(f"FloorBoard{i + 1}", timber(tint=("#756C5E", "#6B6356", "#7F7566")[i], dark="#3C362E"), plank(8, 0.92, 0.18), tris=150, voxel=0.045, arris=0.04, texels=72, hidden={4: 0.6}, relief=wood_relief(42 + i, 0.022), grooves=splits(8, 0.36, 0.09, 45 + i),
         paint=wood_paint(8, 0, 0.12, [(-3.8, 0.2), (-3.8, -0.2), (3.8, 0.2)]))

# --- The roof -------------------------------------------------------------------------------------------------

EAVE, HUB, PITCH_ = FLAT + 1.0, 2.0, 0.20


def roof_sheet(bm, cell):
    """One of sixteen: sheet iron from hub to eave, its seams stood up."""
    t = math.tan(math.pi / SIDES)
    rows = np.linspace(HUB, EAVE, 4 if cell is None else 130)
    cols = np.linspace(-1, 1, 3 if cell is None else 60)
    for lift in (0.0, -0.06):
        verts = [[bm.verts.new((c * r * t, -r, (EAVE - r) * PITCH_ + lift)) for c in cols] for r in rows]
        for a, b in zip(verts, verts[1:]):
            for i in range(len(cols) - 1):
                face = [a[i], b[i], b[i + 1], a[i + 1]]
                bm.faces.new(face if lift else face[::-1])
    for x in (-1, 0.0):
        a, b = L.Vector((x * EAVE * t, -EAVE, 0.05)), L.Vector((x * HUB * t, -HUB, (EAVE - HUB) * PITCH_ + 0.05))
        tube(bm, [a, b], 0.075, 4)


part("TankRoof", steel(paint="#6A6158", base="#5B4032", level=0.85, grain=1.0), roof_sheet, voxel=None, cell=0.1, texels=72, hidden={4: 0.5}, relief=lambda co, n: 0.02 * soft(co, 0.7, 4, 3),
     paint=lambda co, n: dict(one=0.46 + 0.4 * soft(co, 0.5, 5, 4), rust=0.3 + 0.3 * soft(co, 0.6, 8, 3), soot=0.2))


def flat_sheet(bm, cell):
    nx, ny = (3, 3) if cell is None else (90, 110)
    for z in (0.0, -0.06):
        v = [[bm.verts.new((x, y, z)) for y in np.linspace(-5.2, 5.2, ny)] for x in np.linspace(-4.2, 4.2, nx)]
        for a, b in zip(v, v[1:]):
            for i in range(ny - 1):
                f = [a[i], b[i], b[i + 1], a[i + 1]]
                bm.faces.new(f if z == 0 else f[::-1])
    for x in (-4.2, -1.4, 1.4, 4.2):
        tube(bm, [(x, -5.2, 0.05), (x, 5.2, 0.05)], 0.075, 4)


part("LanternRoof", steel(paint="#6A6158", base="#5B4032", level=0.85, grain=1.0), flat_sheet, voxel=None, cell=0.1, texels=56, hidden={4: 0.5}, relief=lambda co, n: 0.02 * soft(co, 0.7, 14, 3), paint=lambda co, n: dict(one=0.45 + 0.4 * soft(co, 0.5, 15, 4), rust=0.35))

# --- Inside ----------------------------------------------------------------------------------------------------

STEPS = 72
UP, TURN = FLOOR / STEPS, math.radians(10.4)
NEAR, FAR = 3.7, INNER - 0.25
for i in range(2):
    part(f"StairTread{i + 1}", timber(tint=("#6F6658", "#796F60")[i], dark="#3C362E"), plank(FAR - NEAR, 1.42, 0.2), tris=130, voxel=0.04, arris=0.05, texels=60, relief=wood_relief(52 + i, 0.02), grooves=splits(FAR - NEAR, 0.5, 0.1, 55 + i), paint=wood_paint(FAR - NEAR, 0, 0.12, [(-2, 0.3), (2, 0.3)]))
IRON = steel(paint="#4C4F4C", grain=1.2)
flat = lambda w, t, long: (lambda bm, cell: box(bm, (-long / 2, -t / 2, -w / 2), (long / 2, t / 2, w / 2), 0.0, cell))  # noqa: E731
worn = lambda s: (lambda co, n: dict(one=0.44 + 0.35 * soft(co, 1.2, s, 3), rust=0.3))  # noqa: E731
part("FlatBar", IRON, flat(0.5, 0.09, 1.6), voxel=None, cell=0.06, texels=56, relief=lambda co, n: 0.004 * soft(co, 6, 3, 3), paint=worn(4))
part("RailRod", IRON, lambda bm, cell: tube(bm, [(-1.5, 0, 0), (0, 0, 0), (1.5, 0, 0)], 0.075, 12 if cell else 5), voxel=None, cell=0.06, texels=56, paint=worn(6))
part("Riser", steel(paint="#59615E", grain=1.1), lambda bm, cell: (tube(bm, [(0, 0, z) for z in np.linspace(0, 10, 60 if cell else 2)], 0.75, 40 if cell else 12), tube(bm, [(0, 0, 9.55), (0, 0, 9.75)], 1.05, 40 if cell else 12), tube(bm, [(0, 0, 9.8), (0, 0, 10)], 1.05, 40 if cell else 12)), voxel=None, cell=0.1, texels=56,
     relief=lambda co, n: 0.01 * soft(co, 1.4, 3, 4), paint=lambda co, n: dict(one=0.5 + 0.35 * soft(co, 0.7, 14, 4), rust=0.35))


def plank_door(bm, cell):
    boards(7.3, widths(4.0, 0.62, 61), 0.16, 61, ragged=0.05, sway=0.01)(bm, cell)


part("TowerDoor", timber(paint="#4F5B50", tint="#7A7266"), plank_door, voxel=None, cell=0.06, real=1500, texels=80, relief=wood_relief(61, 0.014), paint=lambda co, n: dict(one=0.55 + 0.35 * soft(co, 1.0, 9, 4) - 0.6 * np.exp(-co[:, 0] / 0.6), damp=np.exp(-co[:, 0] / 0.6)))
part("DoorLedger", timber(paint="#4F5B50", tint="#7A7266"), plank(3.9, 0.6, 0.14), tris=140, voxel=0.03, arris=0.03, real=280, texels=70, relief=wood_relief(63, 0.014), paint=wood_paint(3.9, 0.5, 0.2, [(-1.7, 0), (0, 0), (1.7, 0)]))
part("StrapHinge", steel(paint="#4A4C49"), lambda bm, cell: box(bm, (0, -0.03, -0.11), (3.0, 0.03, 0.11), 0.0, cell), voxel=None, cell=0.05, real=220, texels=80, paint=worn(9), extras=[(H.bolt_heads([(0.4, 0), (1.5, 0), (2.7, 0)], -0.03), H.RUST)])

# --- Put together -------------------------------------------------------------------------------------------------

SLITS = {(1, 2): 0, (2, 5): 0, (3, 1): 0, (4, 4): 0, (5, 7): 0}  # row, panel: they follow the stair up


def shaft(atlas):
    k = L.Piece("Tower_Shaft_01", atlas)
    for row in range(1, 7):
        for i in range(8):
            name = "TowerBrickSlit" if (row, i) in SLITS else f"TowerBrick{(i * 3 + row * 5) % 7 % 2 + 1}"
            k.add(name, (0, 0, row * RISE), (0, 0, 45 * i))
            if name == "TowerBrickSlit":
                z = row * RISE + SLIT[2] * COURSE
                a = math.radians(45 * i) + ((SLIT[0] + SLIT[1]) / 2 - WIDE / 2) / R
                face = lambda deep, z, a=a: ((R - deep) * math.sin(a), -(R - deep) * math.cos(a), z)  # noqa: E731
                turn = (0, 0, math.degrees(a))
                k.add("SlitLiner", face(0.32, z), turn).add("SlitSill", face(0.0, z - 0.04), turn).add("SlitSash", face(0.75, z), turn).add("SlitGlass", face(0.75, z), turn)
    for i in range(8):
        k.add("TowerCorbel", (0, 0, SHAFT), (0, 0, 45 * i))
    k.add("DoorLiner", (0, -R + 0.32, 0)).add("DoorLintel", (0, -R - 0.08, DOOR[3] * COURSE)).add("TowerStep", (0, -R, -0.06))
    yield k
    for i in range(8):  # the lowest ring, brick by brick, in and out
        k = L.Piece(f"Tower_Foot_0{i + 1}", atlas).add("TowerBrickFoot" if i else "TowerBrickDoor", (0, 0, 0), (0, 0, 45 * i))
        yield k if i == 4 else k.add("TowerInner3", (0, 0, 0), (0, 0, 45 * i))
    corbel = lambda co: np.stack([co[:, 0], co[:, 1], SHAFT + (co[:, 2] - SHAFT) * CORBEL / ROW], axis=1)  # noqa: E731
    for i in range(8):  # columns, up to the tank's floor: as one ring, its exact collision closed over the stair inside
        k = L.Piece(f"Tower_Ring_0{i + 1}", atlas)
        for row in range(7):
            k.add("RingStopDoor" if row == i == 0 else "RingStopSlit" if (row, i) in SLITS else "RingStop", (0, 0, row * RISE), (0, 0, 45 * i))
        yield k.add("RingStop", (0, 0, SHAFT), (0, 0, 45 * i), bend=corbel)
    k = L.Piece("Tower_LowBrick_01", atlas)  # what is left standing when the zone has streamed out
    for row in range(7):
        for i in range(8):
            k.add(f"TowerBrick{(i * 3 + row * 5) % 7 % 2 + 1}", (0, 0, row * RISE), (0, 0, 45 * i))
    for i in range(8):
        k.add("TowerCorbel", (0, 0, SHAFT), (0, 0, 45 * i))
    yield k
    k = L.Piece("Tower_Inner_01", atlas)
    for row in range(1, 8):
        for i in range(8):
            squash = (lambda co: np.where(co > SHAFT, np.stack([co[:, 0], co[:, 1], SHAFT + (co[:, 2] - SHAFT) * CORBEL / ROW], axis=1), co)) if row == 7 else None  # noqa: E731
            k.add(f"TowerInner{(i + row) % 2 + 1}", (0, 0, row * RISE), (0, 0, 45 * i), bend=squash)
    yield k


def ring(i):
    """The corners of the tank house, corner i to corner i + 1."""
    r = FLAT / math.cos(math.pi / SIDES)
    a = [math.tau * (i + d) / SIDES - math.pi / 2 - math.pi / SIDES for d in (0, 1)]
    return [np.array((r * math.cos(t), r * math.sin(t))) for t in a]


LOWER = {0: "TankBoards3", 3: "TankBoards4", 6: "TankBoardsGap", 10: "TankBoards3", 13: "TankBoards4"}
UPPER = {1: "TankBoardsWin", 5: "TankBoardsWin", 9: "TankBoardsWin", 12: "TankBoards4", 7: "TankBoards3"}


def lantern(k):
    """The stair's own box, up through the roof and level with the wall on the side things were hauled from."""
    top = FLOOR + 2 * TIER - 0.2
    lo, hi, w, back = top - 0.6, 84.0, 3.6, -FLAT + 9.4
    x0 = 0.0
    for x, turn, long in ((x0, 0, 2 * w), (x0, 180, 2 * w)):
        face = -FLAT - 0.10 if turn == 0 else back
        fit = lambda co, x=x, long=long: np.stack([x + (co[:, 0] - x) * long / SIDE, co[:, 1], np.where(co[:, 2] > lo, lo + (co[:, 2] - lo) * ((hi - lo - (0 if turn == 0 else 1.2)) / TIER), co[:, 2])], axis=1)  # noqa: E731, B023
        k.add("TankBoards1" if turn == 0 else "TankBoards2", (x + (SIDE / 2 if turn == 0 else -SIDE / 2), face, lo), (0, -90, turn), bend=fit)
    deep, cy = back + FLAT + 0.1, (back - FLAT - 0.1) / 2
    for side in (-1, 1):
        fit = lambda co: np.stack([co[:, 0], cy + (co[:, 1] - cy) * deep / SIDE, lo + (co[:, 2] - lo) * (hi - lo - 0.55) / TIER], axis=1)  # noqa: E731
        k.add("TankBoards2" if side < 0 else "TankBoards1", (side * w, cy + side * SIDE / 2, lo), (0, -90, 90 * side), bend=fit)
        for y in (-FLAT + 0.3, back - 0.4):
            stretched(k, "Beam1", (side * (w - 0.45), y, lo), (side * (w - 0.45), y, hi - 0.3 - (0 if y < cy else 0.8)))
    k.add("LanternRoof", (0, cy, hi - 0.18), (-math.degrees(math.atan2(1.2, deep)), 0, 0))


def tank(atlas):
    k = L.Piece("Tower_House_01", atlas)
    for i in range(SIDES):
        a = 360 * i / SIDES
        rad = math.radians(a)
        out = lambda r, u=0.0, rad=rad: (r * math.sin(rad) + u * math.cos(rad), -r * math.cos(rad) + u * math.sin(rad))  # noqa: E731
        for tier, names in ((0, LOWER), (1, UPPER)):
            name = names.get(i, f"TankBoards{(i + tier) % 2 + 1}")
            r = FLAT + (0.10 if tier == 0 else -0.04)
            # boards lie along x with their width in z: stand them up, face kept outward
            k.add(name, (*out(r, SIDE / 2 - 0.01), FLOOR - 0.35 + tier * (TIER - 0.1)), (0, -90, a))
            if name == "TankBoardsWin":
                z = FLOOR - 0.35 + TIER - 0.1 + 3.6
                k.add("RedSash", (*out(r - 0.02), z), (0, 0, a)).add("RedGlass", (*out(r - 0.10), z), (0, 0, a))
        k.add(f"Strake{i % 2 + 1}", (*out(FLAT + 0.22), FLOOR + TIER - 0.42), (90, 0, a))
        p, q = ring(i)
        k.add("Strake2", (*out(FLAT + 0.05), FLOOR + 2 * TIER - 0.55), (90, 0, a))
        stretched(k, f"Beam{i % 2 + 1}", (*(p * 0.965), FLOOR - 0.3), (*(p * 0.965), FLOOR + 2 * TIER - 0.4), 90 * (i % 3))
        for z in (0.3, TIER - 0.3, 2 * TIER - 0.7):
            stretched(k, f"Beam{(i + 1) % 2 + 1}", (*(p * 0.955), FLOOR + z), (*(q * 0.955), FLOOR + z), 0)
    yield k
    k = L.Piece("Tower_Roof_01", atlas)
    top = FLOOR + 2 * TIER - 0.2
    for i in range(SIDES):
        a = 360 * i / SIDES
        k.add("TankRoof", (0, 0, top), (0, 0, a))
        p, _ = ring(i)
        stretched(k, f"Beam{i % 2 + 1}", (*(p * 1.03), top - 0.42), (*(p * 0.12), top + (EAVE - HUB) * PITCH_ - 0.42), 0)
    lantern(k)
    yield k
    low = L.Piece("Tower_LowTimber_01", atlas)
    for i in range(SIDES):
        a = 360 * i / SIDES
        u, r = SIDE / 2 - 0.01, FLAT + 0.05
        rad = math.radians(a)
        low.add("TankRoof", (0, 0, top), (0, 0, a))
        for tier, names in ((0, LOWER), (1, UPPER)):
            low.add(names.get(i, f"TankBoards{(i + tier) % 2 + 1}"), (r * math.sin(rad) + u * math.cos(rad), -r * math.cos(rad) + u * math.sin(rad), FLOOR - 0.35 + tier * (TIER - 0.1)), (0, -90, a))
    lantern(low)
    yield low
    k = L.Piece("Tower_Floor_01", atlas)
    pitch = 0.95
    rows = int(2 * (FLAT - 0.3) / pitch)
    for j in range(rows):
        y = -(FLAT - 0.3) + (j + 0.5) * pitch
        half = math.sqrt(max(0, (FLAT + 0.05) ** 2 - y * y)) - 0.25
        cuts = [(-half, half)]
        if HOLE[2] < y < HOLE[3]:
            cuts = [(-half, HOLE[0]), (HOLE[1], half)]
        for a, b in cuts:
            n = max(1, round((b - a) / 9))
            for m in range(n):
                p, q = a + (b - a) * m / n, a + (b - a) * (m + 1) / n
                if q - p > 0.4:
                    stretched(k, f"FloorBoard{(j * 2 + m) % 3 + 1}", (p + 0.015, y, FLOOR), (q - 0.015, y, FLOOR), 180 * ((j + m) % 2))
    for x in (-10.5, -5.2, 0.0, 5.2, 10.5):
        half = math.sqrt(INNER**2 - min(abs(x), 8) ** 2) if abs(x) < 8 else 7
        for a, b in ([(-half, half)] if not HOLE[0] < x < HOLE[1] else [(-half, HOLE[2]), (HOLE[3], half)]):
            if b - a > 1:
                stretched(k, "Beam1", (x, a, FLOOR - 0.36), (x, b, FLOOR - 0.36))
    yield k


LAST = STEPS * TURN  # the angle the stair comes out at
START = math.pi - LAST  # so that it comes out on the west (-x) side, clear of the middle


def spot(r, a, z):
    return np.array((r * math.cos(a), r * math.sin(a), z))


# the hatch: over the last quarter turn, where a head would meet the floor
_arc = [spot(r, START + TURN * s, 0) for s in np.linspace(STEPS - 9.0, STEPS + 0.2, 20) for r in (NEAR - 0.2, FAR + 0.2)]
HOLE = (min(p[0] for p in _arc), max(p[0] for p in _arc), min(p[1] for p in _arc), max(p[1] for p in _arc))


def stair(atlas):
    k = L.Piece("Tower_Stair_01", atlas)
    for s in range(1, STEPS + 1):
        a, z = START + TURN * s, UP * s - 0.10
        k.add(f"StairTread{s % 2 + 1}", tuple(spot((NEAR + FAR) / 2, a, z)), (0, 0, math.degrees(a)))
        for r in (NEAR + 0.05, FAR - 0.05):
            stretched(k, "FlatBar", spot(r, a - TURN, z - UP - 0.2), spot(r, a, z - 0.2))
        if s % 3 == 0:
            stretched(k, "RailRod", spot(NEAR + 0.05, a, z), spot(NEAR + 0.05, a, z + 3.1))
            if s >= 6:
                stretched(k, "RailRod", spot(NEAR + 0.05, a - 3 * TURN, z - 3 * UP + 3.1), spot(NEAR + 0.05, a, z + 3.1))
    for i in range(6):
        k.add("Riser", (0, 0, i * 10.0), (0, 0, 40 * i))
    yield k
    k = L.Piece("Tower_Door_01", atlas)  # its origin is the hinge
    k.add("TowerDoor", (4.0, 0, 0.1), (0, -90, 0))
    for z in (1.2, 6.2):
        k.add("DoorLedger", (2.0, 0.24, z), (90, 0, 0)).add("StrapHinge", (0.02, -0.03, z))
    yield k


group("Tower_Brick", ["TowerBrick1", "TowerBrick2", "TowerBrickSlit", "TowerBrickFoot", "TowerBrickDoor", "TowerCorbel", "TowerInner1", "TowerInner2", "TowerInner3", "RingStop", "RingStopDoor", "RingStopSlit", "SlitLiner", "DoorLiner", "SlitSill", "DoorLintel", "TowerStep", "SlitSash", "SlitGlass"], shaft)
group("Tower_Timber", ["TankBoards1", "TankBoards2", "TankBoards3", "TankBoards4", "TankBoardsWin", "TankBoardsGap", "Beam1", "Beam2", "Strake1", "Strake2", "FloorBoard1", "FloorBoard2", "FloorBoard3", "TankRoof", "LanternRoof", "RedSash", "RedGlass", "StairTread1", "StairTread2", "FlatBar", "RailRod", "Riser", "TowerDoor", "DoorLedger", "StrapHinge"], lambda atlas: (*tank(atlas), *stair(atlas)))

WHOLE = [("Tower_Brick", n, (0, 0, 0), 0) for n in ("Tower_Shaft_01", "Tower_Inner_01", *(f"Tower_Foot_0{i + 1}" for i in range(8)))] + [("Tower_Timber", n, (0, 0, 0), 0) for n in ("Tower_House_01", "Tower_Roof_01", "Tower_Floor_01", "Tower_Stair_01")] + [("Tower_Timber", "Tower_Door_01", (-2.1, -R + 0.5, 0), 100)]
SCENES["tower_whole"] = (WHOLE, (38, -128, 14), (0, 0, 42), 42, (900, 1000))
SCENES["tower_head"] = (WHOLE, (26, -58, 62), (0, 0, 70), 45)
SCENES["tower_room"] = (WHOLE, (9, 8, FLOOR + 5), (-6, -6, FLOOR + 5), 20)

if __name__ == "__main__":
    main()
