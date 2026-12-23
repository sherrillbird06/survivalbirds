"""The garage cooperative's first cells and its gate (O1), sculpted the way build_halt.py does it.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_garage.py -- parts | pieces | look <group>

Sizes: SHEET: GARAGE ROW (1 stud = 0.28 m), looks from docs/references/zones/suburbs:
  cell 10.7 wide, 21.4 deep, 9.4 to the roof; door 8.6 x 7.5; pit 3 x 12, 5 deep
  coop_front_tula_brick: white silicate brick, red over the door, strip lintel, number plate, stub vent
  coop_alley_tula_summer: every door another paint; coop_corner_puddles: rust-red doors, tarred roof lip
A front stands on y = 0 and looks to -y; the cell runs back to y = 21.4, its middle on x = 0.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from brick_lib import COURSE, Brickwork, Face, brick
from build_halt import bar, bolts, concrete, edge_of, glyphs, letter_paint, part, picture, plain, plank, runs, several, splits, steel, timber, wood_paint, wood_relief
from part_lib import box, extrude, lathe, step, tube, wander
from suburbs_lib import SCENES, H, L, boards, group, main, soft, stretched, widths

CELL, DEEP, HEAD = 10.7, 21.4, 28
ROWS = 35
TOP = ROWS * COURSE
DW, DH = 8.6, HEAD * COURSE
E1, E2 = (CELL - DW) / 2, (CELL + DW) / 2

# --- Fronts ---------------------------------------------------------------------------------------------------


def foot(co, reach=0.9):
    return np.exp(-np.clip(co[:, 2], 0, None) / reach)


def front_marks(seed, paint=0.0):
    def marks(co, n):
        leak = np.exp(-(((np.abs(co[:, 0]) - 4.9) / 0.35) ** 2)) * step(3.0, 9.0, co[:, 2])
        return dict(damp=np.clip(0.9 * foot(co) + 0.6 * leak + 0.3 * runs(co, n), 0, 1), rust=0.35 * leak, soot=np.clip(0.55 * foot(co, 0.5) + 0.15, 0, 1), four=np.clip(paint + 0.5 * soft(co, 0.7, seed, 4) - foot(co, 0.7), 0, 1) * (paint > 0))

    return marks


WHITE = brick(tones=("#8E897C", "#B4AE9F"), odd="#8C5544", heart="#A39C8C", mortar="#827C70")
RED = brick(tones=("#6B4136", "#96604E"), odd="#4B3833", heart="#9A6852", mortar="#837B6E")
LIME = brick(tones=("#6B4136", "#96604E"), odd="#4B3833", heart="#9A6852", mortar="#837B6E", paint="#9FA39A", grain=1.0)


def front(name, coat, seed, paint=0.0, over=None, real=True, texels=92):
    """Every brick stands in the game mesh too, chipped as it was sculpted; `over` is where frost and bumpers got at it."""
    face = Face((-CELL / 2, 0), (CELL / 2, 0), ROWS, "vv", openings=[(E1, E2, 0, HEAD)])
    H.PARTS[name] = Brickwork(name, coat, [face], front_marks(seed, paint), seed=seed * 31, spalls=0.07, lost=over or [(np.array((-4.9, 0.1, 0.8)), 0.8), (np.array((4.8, 0.1, 1.6)), 0.6)], texels=texels, real=real, moss=lambda co, n: 0.75 * foot(co, 0.4))


front("FrontWhite", WHITE, 1)
front("FrontRed", RED, 2)
front("FrontLime", LIME, 3, 0.62)
front("FrontWhite2", WHITE, 11, over=[(np.array((-4.8, 0.1, 4.6)), 0.7), (np.array((2.6, 0.1, 8.7)), 1.1), (np.array((4.9, 0.1, 0.6)), 0.9)])
front("FrontRed2", RED, 12, over=[(np.array((4.7, 0.1, 5.4)), 0.8), (np.array((-3.0, 0.1, 8.9)), 1.0)])
front("FrontLime2", LIME, 13, 0.40, over=[(np.array((-4.7, 0.1, 2.4)), 1.0), (np.array((0.4, 0.1, 9.0)), 1.2)])
front("FrontStop", WHITE, 1, real=False, texels=4)  # the same wall as feet and bullets meet it

part("Jamb", concrete(tint="#857E70"), lambda bm: box(bm, (-0.1, 0.36, 0), (0.1, 1.1, DH)), tris=60, voxel=0.05, arris=0.04, real=160, texels=40, paint=lambda co, n: dict(damp=foot(co)))
part("HeadBeam", steel(paint="#5B5A54", grain=1.2), lambda bm, cell: (box(bm, (-DW / 2 - 0.5, -0.05, 0), (DW / 2 + 0.5, 0.0, 0.52), 0.0, cell), box(bm, (-DW / 2 - 0.5, 0.0, 0), (DW / 2 + 0.5, 1.1, 0.06), 0.0, cell)), voxel=None, cell=0.08, real=520, texels=64, paint=lambda co, n: dict(one=0.42 + 0.4 * soft(co, 0.9, 3, 4), rust=0.35))
part("Apron", concrete(tint="#827B6D"), lambda bm: box(bm, (-DW / 2 - 0.3, -3.4, -0.7), (DW / 2 + 0.3, 0.9, 0.12)), tris=520, voxel=0.06, arris=0.06, real=900, texels=64,
     cuts=[((-4.4, -3.4, 0.12), (1.4, 1.0, 0.35)), ((2.2, -3.5, 0.1), (1.6, 0.5, 0.3)), ((4.6, -1.0, 0.1), (0.4, 1.1, 0.3))], grooves=[(wander((-1.2, -3.4, 0.12), (0.4, 0.8, 0.12), 7, 0.2), 0.05, 0.10), (wander((-0.6, -1.4, 0.12), (4.5, -2.2, 0.12), 8, 0.2), 0.035, 0.08)],
     relief=lambda co, n: 0.03 * soft(co, 1.2, 5, 4), paint=lambda co, n: dict(damp=0.35 + 0.4 * soft(co, 0.4, 4, 3), soot=0.6 * np.exp(-((co[:, 0] / 1.6) ** 2))), moss=lambda co, n: 0.6 * step(-1.6, -3.4, co[:, 1]))

# --- Doors: each cooperative member made his own ------------------------------------------------------------------


def leaf(kind, side, w0=0.05, w1=4.24):
    """One leaf; `side` 1 is hung on the right. kind: sheet | rib | brace | wicket | tee"""
    s = side
    X = lambda a, b: tuple(sorted((s * a, s * b)))  # noqa: E731
    h0, h1 = 0.12, DH - 0.08

    def base(bm, cell):
        a, b = X(w0, w1)
        box(bm, (a, 0.0, h0), (b, 0.05, h1), 0.0, cell, "z")
        t = 0.22
        for z0, z1 in ((h0, h0 + t), (h1 - t, h1)):  # angle iron round the edge
            box(bm, (a, -0.07, z0), (b, 0.0, z1), 0.0, cell)
        for x0, x1 in (X(w0, w0 + t), X(w1 - t, w1)):
            box(bm, (x0, -0.07, h0 + t), (x1, 0.0, h1 - t), 0.0, cell, "z")
        if kind == "rib":
            for u in np.linspace(w0 + 0.55, w1 - 0.55, 6):
                x0, x1 = X(u - 0.13, u + 0.13)
                box(bm, (x0, -0.11, h0 + t), (x1, 0.0, h1 - t), 0.05 if cell else 0.0, cell, "z")
        if kind == "brace":
            for z0, z1 in ((h0 + 0.2, h1 / 2), (h1 / 2 + 0.1, h1 - 0.2)):
                p, q = np.array((w0 + 0.2, z0)), np.array((w1 - 0.2, z1))
                d = np.array((-(q - p)[1], (q - p)[0])) / np.linalg.norm(q - p) * 0.11
                extrude(bm, [(s * x, z) for x, z in (p - d, q - d, q + d, p + d)][:: s], -0.07, 0.0, "y", cell)
        if kind in ("brace", "tee", "sheet"):
            z = h1 * (0.5 if kind != "sheet" else 0.62)
            box(bm, (X(w0 + t, w1 - t)[0], -0.07, z - 0.11), (X(w0 + t, w1 - t)[1], 0.0, z + 0.11), 0.0, cell)
        if kind == "tee":
            x0, x1 = X((w0 + w1) / 2 - 0.1, (w0 + w1) / 2 + 0.1)
            box(bm, (x0, -0.07, h0 + t), (x1, 0.0, h1 - t), 0.0, cell, "z")
        if kind == "wicket" and s > 0:  # a small door let into the big one
            for z0, z1 in ((0.75, 0.93), (6.1, 6.28)):
                box(bm, (0.75, -0.09, z0), (3.45, 0.0, z1), 0.0, cell)
            for x0, x1 in ((0.75, 0.93), (3.27, 3.45)):
                box(bm, (x0, -0.09, 0.93), (x1, 0.0, 6.1), 0.0, cell, "z")
        for z in (1.1, h1 - 1.0):  # strap hinges
            x0, x1 = X(w1 - 1.1, w1 + 0.1)
            box(bm, (x0, -0.12, z - 0.12), (x1, -0.05, z + 0.12), 0.0, cell)
            tube(bm, [(s * (w1 + 0.08), -0.10, z - 0.3), (s * (w1 + 0.08), -0.10, z + 0.3)], 0.09, 12 if cell else 6)
        z = 3.5
        x0, x1 = X(0.0 if s > 0 else 0.1, 0.62)
        box(bm, (x0, -0.13, z - 0.10), (x1, -0.06, z + 0.10), 0.0, cell)

    return base


def lock(bm, cell):
    n = 14 if cell else 7
    box(bm, (-0.19, -0.30, 3.02), (0.19, -0.13, 3.34), 0.04 if cell else 0.0, cell, "y")
    tube(bm, [(-0.12, -0.21, 3.3), (-0.12, -0.21, 3.52), (0.0, -0.21, 3.62), (0.12, -0.21, 3.52), (0.12, -0.21, 3.3)], 0.035, n if cell else 5, 1 if cell else 0)


def dents(seed, count=5):
    rng = np.random.default_rng(seed)
    spots = [(rng.uniform(-3.8, 3.8), rng.uniform(0.6, 6.4), rng.uniform(0.35, 1.1), rng.uniform(0.07, 0.17)) for _ in range(count)]

    def warp(co):
        y = 0 * co[:, 0]
        for x, z, r, d in spots:
            y = y + d * np.exp(-(((co[:, 0] - x) ** 2 + (co[:, 2] - z) ** 2) / r**2))
        return co + np.stack([0 * y, y, 0 * y], axis=1)

    return warp


def door_paint(seed, hold):
    def paint(co, n):
        z = co[:, 2]
        rust = 0.75 * foot(co, 0.7) + 0.5 * np.exp(-(((np.abs(co[:, 0]) - 4.0) / 0.3) ** 2)) * step(0.1, 0.5, soft(co, 1.0, seed + 2, 3))
        return dict(one=hold + 0.40 * soft(co, 0.75, seed, 4) - 0.75 * foot(co, 0.8), two=(hold + 0.12 + 0.35 * soft(co, 0.6, seed + 5, 4) - 0.6 * foot(co, 0.5)), rust=np.clip(rust + 0.25 * runs(co, n), 0, 1), soot=0.2 + 0.2 * step(5, 7, z), four=1.0 * (n[:, 1] < -0.5))

    return paint


# kind, paint over older paint, how much holds
DOORS = [
    ("rib", "#56646E", "#6B7469", 0.60), ("sheet", "#6A3E33", None, 0.62), ("wicket", "#4F5C4F", "#7A7768", 0.66), ("brace", "#7D8078", "#4F5C4F", 0.60),
    ("tee", "#6D7F7F", "#56646E", 0.58), ("sheet", "#5B4A3B", "#6A3E33", 0.56), ("rib", "#7C6B48", None, 0.52), ("brace", "#4A545C", None, 0.64),
    ("wicket", "#77493A", "#56646E", 0.55), ("tee", "#6F7A5F", None, 0.60),
]
for i, (kind, over, old, hold) in enumerate(DOORS):
    coat = steel(paint=old or over, second=over if old else None, grain=1.25)
    part(f"GDoor{i + 1}", coat, several(leaf(kind, -1), leaf(kind, 1), lock), voxel=None, cell=0.09, real=2800, texels=72, seed=200 + i * 7, hidden={3: 0.12}, warp=dents(60 + i), relief=lambda co, n: 0.004 * soft(co, 5, 3, 3),
         paint=(lambda seed, hold, old: (lambda co, n: (lambda p: p if old else {**p, "two": 0})(door_paint(seed, hold)(co, n))))(i * 3 + 1, hold, old))
for i, side in ((1, -1), (2, 1)):  # an open pair, both faces seen, hung on x = 0
    part(f"GLeaf{i}", steel(paint="#4F5C4F", second="#6D7F7F", grain=1.25), leaf("tee", side), voxel=None, cell=0.09, real=1600, texels=64, seed=300 + i, warp=lambda co, s=side: co - np.array((s * 4.32, 0, 0)), paint=door_paint(40 + i, 0.55))

for i in range(12):
    text = str((14, 15, 37, 41, 8, 112, 63, 27, 90, 5, 118, 76)[i])
    lines = [(text, 0.5 - 0.14 * len(text), 0.46, 0.38)]
    part(f"Number{i + 1}", lambda n, s, lines=lines, i=i: L.steel(n, s, paint=("#A9A594", "#4C6272", "#A08E55")[i % 3], ink=("#2B2D2C", "#B9B5A6", "#2B2D2C")[i % 3], grain=0.8, picture=(picture(n, lines, 1.0, 0.6), (-0.5, -0.3), (0.5, 0.3))),
         lambda bm, cell: box(bm, (-0.5, -0.03, -0.3), (0.5, 0.0, 0.3), 0.0, cell), voxel=None, cell=0.04, texels=120, hidden={3: 0.1}, paint=lambda co, n: dict(one=0.85 + 0.2 * soft(co, 2, 3, 3) - 0.4 * edge_of(co[:, 0], 0.5, 0.08), four=1.0 * (n[:, 1] < -0.5), rust=0.3))

# --- Roofs, walls and the open cell's inside ---------------------------------------------------------------------------


def roof_slab(seed):
    def base(bm):
        box(bm, (-CELL / 2 - 0.02, -0.75, 0), (CELL / 2 + 0.02, DEEP / 1.0, 0.62))

    return base


for i in range(3):
    part(f"GRoof{i + 1}", concrete(tint="#4A4742", dark="#2C2A27", one="#5E5A53", lumps=1.3), roof_slab(i), tris=520, voxel=0.11, arris=0.12, real=1500, texels=50, hidden={4: 0.3, 0: 0.3, 1: 0.3, 3: 0.2},
         relief=lambda co, n, i=i: (n[:, 2] > 0.5) * (0.05 * soft(co, 0.45, i + 3, 4) + 0.05 * (np.abs(((co[:, 1] + 0.3 * soft(co, 0.4, i, 2)) / 3.4) % 1 - 0.5) > 0.485)) - 0.05 * step(0.1, 0.5, soft(co, 1.1, i + 8, 3)) * (np.abs(n[:, 2]) < 0.5),
         paint=lambda co, n, i=i: dict(one=0.28 + 0.6 * soft(co, 0.35, i + 5, 4), damp=np.clip(0.4 + 0.8 * soft(co, 0.25, i + 9, 3), 0, 1)), moss=lambda co, n, i=i: (n[:, 2] > 0.4) * (0.36 + 0.7 * soft(co, 0.3, i + 14, 4)) + 0.3 * step(0.4, -0.7, co[:, 1]))
part("Vent", steel(paint="#77766D", base="#5B4032", grain=1.1), lambda bm, cell: (tube(bm, [(0, 0, -0.3), (0, 0, 1.2), (0, 0, 2.6)], 0.27, 24 if cell else 9), lathe(bm, [(0, 2.62), (0.62, 2.70), (0.60, 2.76), (0.05, 3.08), (0, 3.1)], 24 if cell else 9)), voxel=None, cell=0.06, real=420, texels=72, paint=lambda co, n: dict(one=0.40 + 0.4 * soft(co, 1.3, 4, 4), rust=0.4))


def long_wall(name, coat, seed, paint=0.0):
    H.PARTS[name] = Brickwork(name, coat, [Face((-DEEP / 2, 0), (DEEP / 2, 0), ROWS, "vv")], lambda co, n: dict(damp=np.clip(0.9 * foot(co, 1.4) + 0.6 * runs(co, n), 0, 1), rust=0, soot=0.5 * foot(co), four=np.clip(paint + 0.5 * soft(co, 0.4, seed, 4) - foot(co, 1.0), 0, 1) * (paint > 0)),
                              seed=seed * 13, spalls=0.05, lost=[(np.array((-6.0, 0, 1.2)), 1.2), (np.array((7.0, 0, 8.6)), 1.0)], texels=56, real=True, moss=lambda co, n: 0.8 * foot(co, 0.6))


long_wall("SideWhite", WHITE, 5)
long_wall("SideLime", LIME, 6, 0.58)


def plaster(w, h, seed):
    def base(bm):
        box(bm, (-w / 2, 0, 0), (w / 2, 0.3, h))

    part(f"Plaster{seed}", concrete(tint="#8E8878", one="#A7A292", two="#54635A"), base, tris=60, voxel=0.10, arris=0.05, real=420, texels=40, hidden={3: 0.05, 0: 0.1, 1: 0.1, 4: 0.1, 5: 0.3},
         relief=lambda co, n: 0.02 * soft(co, 1.0, seed, 4), paint=lambda co, n: dict(one=0.68 + 0.4 * soft(co, 0.4, seed, 4), two=(co[:, 2] < 3.6) * (0.62 + 0.45 * soft(co, 0.5, seed + 2, 4)), damp=np.clip(foot(co, 1.0) + 0.7 * runs(co, n), 0, 1), soot=0.3 * step(6, 9, co[:, 2])))


plaster(DEEP - 0.6, TOP + 0.05, 1)
plaster(CELL - 0.2, TOP + 0.05, 2)
PIT = (-1.55, 1.55, 5.0, 17.0, -5.0)


def floor(bm, cell):
    x0, x1, y0, y1, _ = PIT
    e = CELL / 2 - 0.3
    for lo, hi in (((-e, 0.9, -0.5), (x0, DEEP - 0.3, 0.08)), ((x1, 0.9, -0.5), (e, DEEP - 0.3, 0.08)), ((x0, 0.9, -0.5), (x1, y0, 0.08)), ((x0, y1, -0.5), (x1, DEEP - 0.3, 0.08))):
        box(bm, lo, hi, 0.0, cell, "y")


part("PitFloor", concrete(tint="#7D776A", coat3="#2B2926"), floor, voxel=None, cell=0.10, real=900, texels=52, hidden={4: 0.05}, relief=lambda co, n: 0.025 * soft(co, 1.0, 5, 4),
     paint=lambda co, n: dict(damp=0.25 + 0.4 * soft(co, 0.3, 4, 3), soot=np.clip(0.5 + 0.7 * soft(co, 0.35, 8, 4), 0, 1), three=0.42 + 0.6 * soft(co, 0.35, 11, 4)))


def pit(bm, cell):
    x0, x1, y0, y1, z = PIT
    for lo, hi in (((x0 - 0.3, y0 - 0.3, z), (x0, y1 + 0.3, 0.02)), ((x1, y0 - 0.3, z), (x1 + 0.3, y1 + 0.3, 0.02)), ((x0, y0 - 0.3, z), (x1, y0, 0.02)), ((x0, y1, z), (x1, y1 + 0.3, 0.02)), ((x0, y0, z - 0.3), (x1, y1, z + 0.02))):
        box(bm, lo, hi, 0.0, cell, "y")
    for i in range(6):  # steps down at the back
        box(bm, (x0, y1 - 0.75 * (i + 1), z), (x1, y1 - 0.75 * i, -0.72 * (i + 1)), 0.0, cell)


part("Pit", concrete(tint="#77705F", coat3="#2B2926"), pit, voxel=None, cell=0.12, real=1700, texels=44, hidden={5: 1}, relief=lambda co, n: 0.03 * soft(co, 1.1, 6, 4) - 0.03 * (np.abs((co[:, 2] / 0.8) % 1 - 0.5) > 0.46) * (np.abs(n[:, 2]) < 0.5),
     paint=lambda co, n: dict(damp=np.clip(0.4 + step(-2.5, -5, co[:, 2]), 0, 1), soot=0.6, three=0.35 + 0.6 * soft(co, 0.5, 13, 4)))
part("PitEdge", steel(paint=None), lambda bm, cell: box(bm, (-6, -0.12, -0.05), (6, 0.12, 0.12), 0.0, cell), voxel=None, cell=0.08, texels=40, paint=lambda co, n: dict(rust=0.4))
part("PitBoard", timber(tint="#5E564A", dark="#2E2924"), plank(3.7, 0.9, 0.16), tris=80, voxel=0.035, arris=0.04, real=160, texels=56, relief=wood_relief(8, 0.02), grooves=splits(3.7, 0.3, 0.08, 8), paint=lambda co, n: dict(soot=0.5, damp=0.2, broken=(np.abs(n[:, 0]) > 0.7).astype(float)))

# --- The gate ------------------------------------------------------------------------------------------------------------

part("GatePost", concrete(one="#A29C8D", tint="#857E70"), lambda bm: (box(bm, (-0.75, -0.75, -1.0), (0.75, 0.75, 10.6), 0.1, axis="z"), box(bm, (-0.95, -0.95, 10.4), (0.95, 0.95, 10.9))), tris=560, voxel=0.055, arris=0.06, real=1500, texels=72,
     cuts=[((-0.75, -0.75, 3.0), (0.4, 0.4, 0.9)), ((0.9, -0.9, 10.8), (0.5, 0.5, 0.5)), ((0.75, 0.6, 0.6), (0.3, 0.4, 0.6))], extras=[(several(bar([(-0.62, -0.62, 2.2), (-0.62, -0.62, 3.8)]), bar([(0.7, 0.0, 2.0), (1.0, 0.0, 2.0)], 0.09, 6), bar([(0.7, 0.0, 7.2), (1.0, 0.0, 7.2)], 0.09, 6)), H.RUST)],
     paint=lambda co, n: dict(one=0.50 + 0.4 * soft(co, 0.7, 4, 4) - foot(co, 1.4), damp=np.clip(runs(co, n) + foot(co, 1.0), 0, 1)), moss=lambda co, n: 0.7 * foot(co, 0.8))


def gate(bm, cell):
    """A leaf of pipe and sheet, hung on x = 0: sheet below, bars above, a star left on one."""
    n = 16 if cell else 7
    w, h = 9.0, 7.4
    for a, b in (((0.12, 0.3), (w, 0.3)), ((0.12, h), (w, h)), ((0.12, 4.6), (w, 4.6)), ((0.12, 0.3), (0.12, h)), ((w, 0.3), (w, h))):
        tube(bm, [(a[0], 0, a[1]), (b[0], 0, b[1])], 0.13, n)
    box(bm, (0.2, -0.03, 0.4), (w - 0.1, 0.03, 4.5), 0.0, cell)
    for x in np.linspace(0.9, w - 0.8, 10):
        tube(bm, [(x, 0, 4.6), (x, 0, h + 0.55), (x, 0, h + 0.95)], [0.055, 0.055, 0.01], 10 if cell else 4)
    star = [(4.55 + r * math.sin(math.pi * i / 5), 2.45 + r * math.cos(math.pi * i / 5)) for i, r in ((i, 1.15 if i % 2 == 0 else 0.46) for i in range(10))]
    extrude(bm, star, -0.12, -0.03, "y", cell)


part("GateLeaf", steel(paint="#5C6B60", second=None, grain=1.25), gate, voxel=None, cell=0.09, real=4200, texels=72, warp=lambda co: co + np.stack([0 * co[:, 0], 0.10 * np.sin(co[:, 0] * 0.5) * (co[:, 2] / 7), 0 * co[:, 0]], axis=1),
     paint=lambda co, n: dict(one=0.60 + 0.42 * soft(co, 0.7, 6, 4) - 0.6 * foot(co, 0.8), rust=np.clip(0.3 * runs(co, n) + 0.5 * foot(co, 0.8), 0, 1), soot=0.2))


def arch_truss(bm, cell):
    n = 14 if cell else 6
    w = 20.6
    for z in (0.0, 1.7):
        tube(bm, [(-w / 2, 0, z), (0, 0, z + 0.12), (w / 2, 0, z)], 0.11, n)
    for i in range(12):
        x0, x1 = -w / 2 + i * w / 12, -w / 2 + (i + 1) * w / 12
        tube(bm, [(x0, 0, 1.7 * (i % 2)), (x1, 0, 1.7 * ((i + 1) % 2))], 0.055, 8 if cell else 4)


part("GateTruss", steel(paint="#5C6B60", grain=1.25), arch_truss, voxel=None, cell=0.08, texels=48, paint=lambda co, n: dict(one=0.45 + 0.4 * soft(co, 0.8, 7, 4), rust=0.35))
SIGN = "ГАРАЖНЫЙ КООПЕРАТИВ № 4"
part("GateSign", steel(paint="#8C4A3C", grain=1.0), glyphs(SIGN, 1.15, 0.12, weight=0.02, moved={3: (0.02, -0.12, -14), 14: (0.0, -0.32, 22)}), voxel=None, cell=0.06, texels=64, paint=lambda co, n: dict(one=0.62 + 0.35 * soft(co, 1.2, 5, 4), rust=0.3))


def fence_panel(co, n):
    """The diamond-faced panel every works yard had."""
    x, z = co[:, 0], co[:, 2]
    a, b = (x / 1.77) % 1 - 0.5, ((z - 0.9) / 1.77) % 1 - 0.5
    face = (n[:, 1] < -0.5) * (np.abs(x) < 6.6) * (z > 0.9) * (z < 7.95)
    return face * 0.30 * np.clip(1 - 2 * np.maximum(np.abs(a), np.abs(b)), 0, 1)


def fence_shape(bm, cell):
    w, h = 7.1, 8.6
    box(bm, (-w, 0.0, -0.5), (w, 0.36, h), 0.0, cell)
    if cell is None:
        for i in range(-4, 4):
            for j in range(4):
                if abs(i + 0.5) * 1.77 < 6.6:
                    c = ((i + 0.5) * 1.77, 0.9 + (j + 0.5) * 1.77)
                    v = [bm.verts.new((c[0] + sx * 0.885, 0.0, c[1] + sz * 0.885)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    p = bm.verts.new((c[0], -0.29, c[1]))
                    for t in range(4):
                        bm.faces.new((v[t], v[(t + 1) % 4], p))


part("DiamondWall", concrete(tint="#87816F", one="#A7A293"), fence_shape, voxel=None, cell=0.075, real=3200, texels=56, hidden={3: 0.6, 4: 0.1}, relief=lambda co, n: fence_panel(co, n) + 0.012 * soft(co, 2.0, 4, 3),
     paint=lambda co, n: dict(one=0.44 + 0.45 * soft(co, 0.6, 5, 4) - foot(co, 1.0), damp=np.clip(runs(co, n) + 0.9 * foot(co, 1.0) + 0.6 * step(7.4, 8.6, co[:, 2]), 0, 1), rust=0), moss=lambda co, n: 0.75 * foot(co, 0.7) + 0.45 * np.clip(n[:, 2], 0, 1))
part("WallFoot", concrete(tint="#857E70"), lambda bm: extrude(bm, [(-1.0, -0.6), (1.0, -0.6), (0.55, 1.5), (-0.55, 1.5)], -0.75, 0.75), tris=140, voxel=0.06, arris=0.07, real=380, texels=56, cuts=[((0.7, -0.5, 1.4), (0.4, 0.4, 0.4))], paint=lambda co, n: dict(damp=0.5), moss=lambda co, n: 0.5 * foot(co, 0.7))

# Old boards against the draught, a hand behind the closed leaves: no daylight comes through their gaps.
part("Lining", timber(tint="#4A443B", dark="#231F1B"), lambda bm, cell: [box(bm, (-DW / 2 - 0.12, 0, z), (DW / 2 + 0.12, 0.08, z + DH / 6 - 0.0), 0.0, cell) for z in np.arange(6) * DH / 6], voxel=None, cell=0.12, texels=20, relief=lambda co, n: 0.01 * soft(co, 3, 4, 3), paint=lambda co, n: dict(damp=foot(co)))

# --- Put together ----------------------------------------------------------------------------------------------------------


def shell(atlas):
    for name in ("White", "Red", "Lime", "White2", "Red2", "Lime2"):
        k = L.Piece(f"Garage_Front{name.rstrip('2')}_0{2 if name[-1] == '2' else 1}", atlas).add(f"Front{name}")
        k.add("Jamb", (-DW / 2, 0, 0)).add("Jamb", (DW / 2, 0, 0), (0, 0, 0)).add("HeadBeam", (0, 0, DH)).add("Apron")
        yield k
    yield L.Piece("Garage_FrontStop_01", atlas).add("FrontStop").add("HeadBeam", (0, 0, DH)).add("Apron")
    for i in range(3):
        k = L.Piece(f"Garage_Roof_0{i + 1}", atlas).add(f"GRoof{i + 1}", (0, 0, TOP - 0.02))
        if i < 2:
            k.add("Vent", (2.4 - 4.6 * i, 6 + 9 * i, TOP + 0.55))
        yield k
    k = L.Piece("Garage_Inside_01", atlas)  # an open cell: walls, floor and pit
    k.add("Plaster1", (-CELL / 2 + 0.32, DEEP / 2 + 0.25, 0), (0, 0, 90)).add("Plaster1", (CELL / 2 - 0.32, DEEP / 2 + 0.25, 0), (0, 0, -90)).add("Plaster2", (0, DEEP - 0.62, 0))
    k.add("PitFloor").add("Pit")
    for x in PIT[:2]:
        stretched(k, "PitEdge", (x, PIT[2] - 0.1, 0.04), (x, PIT[3] + 0.1, 0.04))
    for y, turn in ((5.6, 2), (6.55, -3), (7.5, 1), (8.9, 9)):
        k.add("PitBoard", (0.05, y, 0.17 + 0.02 * (y > 8)), (0, 0, turn))
    yield k


def ends(atlas):
    yield L.Piece("Garage_Side_01", atlas).add("SideWhite", (-CELL / 2, DEEP / 2, 0), (0, 0, -90))  # looks to -x
    yield L.Piece("Garage_Side_02", atlas).add("SideLime", (CELL / 2, DEEP / 2, 0), (0, 0, 90))


def doors(atlas):
    for i in range(len(DOORS)):
        k = L.Piece(f"Garage_Door_{i + 1:02d}", atlas).add(f"GDoor{i + 1}", (0, 0.40, 0)).add("Lining", (0, 0.86, 0))
        yield k
    yield L.Piece("Garage_Leaf_01", atlas).add("GLeaf1")
    yield L.Piece("Garage_Leaf_02", atlas).add("GLeaf2")
    for i in range(12):
        yield L.Piece(f"Garage_Number_{i + 1:02d}", atlas).add(f"Number{i + 1}")


def way_in(atlas):
    k = L.Piece("Gate_Frame_01", atlas).add("GatePost", (-10.6, 0, 0)).add("GatePost", (10.6, 0, 0), (0, 0, 180)).add("GateTruss", (0, 0, 11.0), (0, 0.5, 0)).add("GateSign", (0, -0.16, 12.95), (0, 0.5, 0))
    yield k
    yield L.Piece("Gate_Leaf_01", atlas).add("GateLeaf")
    yield L.Piece("Gate_Wall_01", atlas).add("DiamondWall").add("WallFoot", (-7.1, 0.18, 0), (0, 0, 90))


group("Garage_Ends", ["SideWhite", "SideLime"], ends)
group("Garage_Shell", ["FrontWhite", "FrontRed", "FrontLime", "FrontWhite2", "FrontRed2", "FrontLime2", "FrontStop", "Jamb", "HeadBeam", "Apron", "GRoof1", "GRoof2", "GRoof3", "Vent", "Plaster1", "Plaster2", "PitFloor", "Pit", "PitEdge", "PitBoard"], shell)
group("Garage_Doors", [f"GDoor{i + 1}" for i in range(len(DOORS))] + ["Lining", "GLeaf1", "GLeaf2"] + [f"Number{i + 1}" for i in range(12)], doors, 0.30)
group("Garage_Gate", ["GatePost", "GateLeaf", "GateTruss", "GateSign", "DiamondWall", "WallFoot"], way_in)

ROW = []
for c in range(6):
    x = c * CELL
    ROW += [("Garage_Shell", f"Garage_Front{('White', 'Red', 'White', 'Lime', 'White', 'Red')[c]}_01", (x, 0, 0), 0), ("Garage_Shell", f"Garage_Roof_0{c % 3 + 1}", (x, 0, 0), 0)]
    ROW += [("Garage_Doors", f"Garage_Number_{c + 1:02d}", (x + 3.0, -0.03, 8.4), 0)]
    ROW += [("Garage_Doors", f"Garage_Door_{c + 1:02d}", (x, 0, 0), 0)] if c != 2 else [("Garage_Shell", "Garage_Inside_01", (x, 0, 0), 0), ("Garage_Doors", "Garage_Leaf_01", (x - 4.32, 0.3, 0), -105), ("Garage_Doors", "Garage_Leaf_02", (x + 4.32, 0.3, 0), 95)]
ROW += [("Garage_Ends", "Garage_Side_01", (0, 0, 0), 0)]
SCENES["garage_row"] = (ROW, (-9, -24, 6), (24, 2, 4.5), 26)
SCENES["garage_cell"] = (ROW, (2 * CELL + 1, -13, 5.5), (2 * CELL, 8, 3), 26)
SCENES["garage_gate"] = ([("Garage_Gate", "Gate_Frame_01", (0, 0, 0), 0), ("Garage_Gate", "Gate_Leaf_01", (-9.8, 0, 0), 55), ("Garage_Gate", "Gate_Leaf_01", (9.8, 0, 0), 180 - 20), ("Garage_Gate", "Gate_Wall_01", (18.4, 0, 0), 0), ("Garage_Gate", "Gate_Wall_01", (-18.4, 0, 0), 0)], (-6, -34, 6), (1, 0, 6), 30)

if __name__ == "__main__":
    main()
