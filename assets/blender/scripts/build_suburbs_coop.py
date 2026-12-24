"""The rest of the garage cooperative (O1): metal boxes, the tall workshops, the burned cells and what stands about in
the alleys. Same grid as build_suburbs_garage.py: a front stands on y = 0, looks to -y, and its cell runs back to y = 21.4.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_coop.py -- parts | pieces | look <group> | scene <name>

Looks, from docs/references/zones/suburbs:
  coop_metal_boxes, coop_rusted_metal_roofs: welded sheet boxes with low gables, each owner's own grey, green or red
  abandoned_metal_in_scrub: seams, dents and rust from the foot up; daylight between one box and the next
  abandoned_burned_cell, coop_collapsed_cell: rust-orange bare steel, rafters fallen in, boards slid out of the door
  coop_two_alleys: one workshop row stands higher than the rest
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_suburbs_garage as G
import numpy as np
from brick_lib import COURSE, Brickwork, Face, brick
from build_halt import bar, concrete, part, plain, runs, several, steel, timber
from build_suburbs_garage import CELL, DEEP, DH, DW, E1, E2, PIT, RED, TOP, WHITE, foot
from part_lib import box, extrude, lathe, loft, step, tube, wander
from build_suburbs_room import cloth
from suburbs_lib import GROUPS, H, L, SCENES, group, main, soft, stretched

GROUPS.clear()
SCENES.clear()

# --- Metal boxes ------------------------------------------------------------------------------------------------------

TW, TD, EAVE, PEAK = 5.12, 20.8, 7.3, 8.9  # half its width, how deep, its eaves and ridge
OW, OH = 4.05, 6.55  # half the doorway, its height


def dented(seed, count, wide, tall, axis=1, deep=(0.03, 0.10)):
    """Knocks by bumpers and boots: broad, shallow, most of them low."""
    rng = np.random.default_rng(seed)
    spots = [(rng.uniform(-wide, wide), tall * rng.beta(1.3, 1.9), rng.uniform(0.9, 2.2), rng.uniform(*deep)) for _ in range(count)]

    def warp(co):
        push = 0 * co[:, 0]
        for u, z, r, d in spots:
            push = push + d * np.exp(-(((co[:, 0] - u) ** 2 + (co[:, 2] - z) ** 2) / r**2))
        out = np.zeros_like(co)
        out[:, axis] = push
        return co + out

    return warp


def tin_paint(seed, hold):
    """Paint lets go from the foot up and where water runs off the seams."""

    def paint(co, n):
        low = foot(co, 1.1)
        seam = np.exp(-((((co[:, 0] / 1.7) % 1 - 0.5) / 0.09) ** 2))
        return dict(one=hold + 0.17 + 0.30 * soft(co, 0.8, seed, 4) - 0.75 * low - 0.10 * seam, two=hold + 0.16 + 0.32 * soft(co, 0.7, seed + 4, 4) - 0.6 * low, rust=np.clip(0.8 * low + 0.45 * runs(co, n) + 0.25 * seam, 0, 1), soot=0.25 + 0.3 * low)

    return paint


def tin_front(kind, open_=False):
    def base(bm, cell):
        slope = lambda x: PEAK - 0.12 - (PEAK - EAVE) * abs(x) / TW  # noqa: E731
        for s in (-1, 1):
            a, b = sorted((s * OW, s * TW))
            box(bm, (a, 0.0, 0.0), (b, 0.07, OH), 0.0, cell, "z")
            a, b = sorted((s * (OW - 0.02), s * (OW + 0.24)))
            box(bm, (a, -0.10, 0.0), (b, 0.0, OH), 0.0, cell, "z")
        extrude(bm, [(-TW, OH), (TW, OH), (TW, slope(TW)), (0, slope(0)), (-TW, slope(TW))], 0.0, 0.07, "y", cell)
        box(bm, (-OW - 0.24, -0.10, OH), (OW + 0.24, 0.0, OH + 0.24), 0.0, cell)
        if open_:
            return
        for s in (-1, 1):
            X = lambda a, b, s=s: tuple(sorted((s * a, s * b)))  # noqa: E731
            a, b = X(0.03, OW - 0.03)
            box(bm, (a, 0.03, 0.14), (b, 0.08, OH - 0.05), 0.0, cell, "z")
            for z0, z1 in ((0.14, 0.36), (OH - 0.27, OH - 0.05), (3.2, 3.42)):
                box(bm, (a, -0.05, z0), (b, 0.03, z1), 0.0, cell)
            for u0, u1 in ((0.03, 0.22), (OW - 0.25, OW - 0.03)):
                x0, x1 = X(u0, u1)
                box(bm, (x0, -0.05, 0.36), (x1, 0.03, OH - 0.27), 0.0, cell, "z")
            for z in (1.0, OH - 1.1):
                tube(bm, [(s * (OW - 0.02), -0.13, z - 0.28), (s * (OW - 0.02), -0.13, z + 0.28)], 0.085, 12 if cell else 6)
            if kind == "ribs":
                for u in np.linspace(0.75, OW - 0.75, 4):
                    x0, x1 = X(u - 0.12, u + 0.12)
                    box(bm, (x0, -0.03, 0.36), (x1, 0.03, OH - 0.27), 0.0, cell, "z")
        if kind == "wicket":  # the small door let into the right leaf
            for lo, hi in (((0.7, -0.10, 0.6), (3.3, -0.02, 0.76)), ((0.7, -0.10, 5.5), (3.3, -0.02, 5.66)), ((0.7, -0.10, 0.76), (0.86, -0.02, 5.5)), ((3.14, -0.10, 0.76), (3.3, -0.02, 5.5))):
                box(bm, lo, hi, 0.0, cell)
        box(bm, (-0.55, -0.12, 3.52), (0.55, -0.05, 3.70), 0.0, cell)
        box(bm, (-0.17, -0.26, 3.05), (0.17, -0.12, 3.36), 0.0, cell, "y")
        tube(bm, [(-0.11, -0.19, 3.34), (-0.11, -0.19, 3.56), (0.0, -0.19, 3.64), (0.11, -0.19, 3.56), (0.11, -0.19, 3.34)], 0.032, 12 if cell else 5)

    return base


TINS = [("ribs", "#8C9290", "#56646E", 0.64), ("wicket", "#5F7264", None, 0.62), ("plain", "#6E4034", "#7A7768", 0.60), ("wicket", "#7C8C91", "#5B4A3B", 0.56), ("plain", "#8A8570", None, 0.60)]
for i, (kind, over, old, hold) in enumerate(TINS):
    part(f"TinFront{i + 1}", steel(paint=old or over, second=over if old else None, base="#4A2C1F", pale="#643C27", grain=1.25), tin_front(kind), voxel=None, cell=0.09, real=2700, texels=64, seed=500 + i * 9, hidden={3: 0.12}, warp=dented(80 + i, 6, 4.4, 6.5), relief=lambda co, n: 0.004 * soft(co, 5, 3, 3), paint=tin_paint(i * 5 + 2, hold))
part("TinFrame", steel(paint="#5F7264", base="#4A2C1F", pale="#643C27", grain=1.25), tin_front("plain", True), voxel=None, cell=0.09, real=1100, texels=56, warp=dented(95, 3, 4.6, 8), paint=tin_paint(61, 0.55))


def tin_side(bm, cell):
    """Sheets butted on angle iron: three rails and a post at every joint, along x; its face looks to -y."""
    half = TD / 2
    box(bm, (-half, 0.0, 0.0), (half, 0.07, EAVE), 0.0, cell, "z")
    for z in (0.05, 3.5, EAVE - 0.26):
        box(bm, (-half, -0.10, z), (half, 0.0, z + 0.22), 0.0, cell)
    for x in np.linspace(-half + 0.11, half - 0.11, 7):
        box(bm, (x - 0.11, -0.10, 0.27), (x + 0.11, 0.0, EAVE - 0.26), 0.0, cell, "z")


def tin_back(bm, cell):
    extrude(bm, [(-TW, 0), (TW, 0), (TW, EAVE), (0, PEAK - 0.12), (-TW, EAVE)], 0.0, 0.07, "y", cell)
    for z in (0.05, 3.5):
        box(bm, (-TW, -0.10, z), (TW, 0.0, z + 0.22), 0.0, cell)
    for x in (-TW + 0.11, -1.7, 1.7, TW - 0.11):
        box(bm, (x - 0.11, -0.10, 0.27), (x + 0.11, 0.0, EAVE - 0.1), 0.0, cell, "z")


SKINS = (("#838A87", 0.60), ("#6E4636", 0.50))
for i, (tint, hold) in enumerate(SKINS):
    part(f"TinSide{i + 1}", steel(paint=tint, base="#4A2C1F", pale="#643C27", grain=1.3), tin_side, voxel=None, cell=0.16, real=1500, texels=40, seed=540 + i, warp=dented(110 + i, 9, 9.5, 7, deep=(0.05, 0.16)), paint=tin_paint(30 + i * 4, hold))
part("TinBack", steel(paint="#7C837F", base="#4A2C1F", pale="#643C27", grain=1.3), tin_back, voxel=None, cell=0.16, real=700, texels=36, warp=dented(121, 4, 4.4, 7), paint=tin_paint(44, 0.5))


def tin_roof(bm, cell):
    """Two slopes of sheet with folded seams, hung a hand past the walls; ridge along y."""
    x1, y0, y1 = TW + 0.36, -0.45, TD + 0.35
    fall = (PEAK - EAVE) / TW
    for s in (-1, 1):
        ys = [y0, y1] if cell is None else np.linspace(y0, y1, 90)
        us = [0.0, x1] if cell is None else np.linspace(0, x1, 24)
        top = [[bm.verts.new((s * u, y, PEAK - fall * u)) for u in us] for y in ys]
        low = [[bm.verts.new((s * u, y, PEAK - 0.09 - fall * u)) for u in us] for y in ys]
        for g, flip in ((top, s < 0), (low, s > 0)):
            for a, b in zip(g, g[1:]):
                for i in range(len(us) - 1):
                    f = (a[i], a[i + 1], b[i + 1], b[i])
                    bm.faces.new(f if not flip else f[::-1])
        rim = lambda g: [*g[0], *[r[-1] for r in g[1:]], *g[-1][-2::-1]]  # noqa: E731
        t, u_ = rim(top), rim(low)
        for i in range(len(t) - 1):
            f = (t[i + 1], t[i], u_[i], u_[i + 1])
            bm.faces.new(f if s > 0 else f[::-1])
        for y in np.linspace(y0 + 0.05, y1 - 0.05, 8):  # seams
            p = [(s * 0.05, y, PEAK + 0.03), (s * x1, y, PEAK + 0.03 - fall * (x1 - 0.05))]
            tube(bm, p, 0.075, 8 if cell else 4)
    tube(bm, [(0, y0, PEAK + 0.02), (0, y1, PEAK + 0.02)], 0.13, 12 if cell else 6)


def roof_sag(seed):
    def warp(co):
        dip = 0.16 * np.abs(np.sin(co[:, 1] * 1.05 + seed)) * step(0.4, 2.5, np.abs(co[:, 0])) * step(5.6, 3.5, np.abs(co[:, 0]))
        return co - np.stack([0 * dip, 0 * dip, dip + 0.05 * np.sin(co[:, 1] * 2.7 + co[:, 0] + seed)], axis=1)

    return warp


for i, (tint, hold) in enumerate((("#7A6A5C", 0.42), ("#7E8683", 0.56))):
    part(f"TinRoof{i + 1}", steel(paint=tint, base="#4A2C1F", pale="#643C27", grain=1.4), tin_roof, voxel=None, cell=0.15, arris=0.0, real=1900, texels=44, seed=560 + i, warp=roof_sag(i * 2.1), relief=lambda co, n: 0.006 * soft(co, 3, 5, 3),
         paint=lambda co, n, i=i, hold=hold: dict(one=hold + 0.12 + 0.45 * soft(co, 0.35, 21 + i * 3, 4), rust=np.clip(0.35 + 0.5 * soft(co, 0.5, 7 + i, 4), 0, 1), soot=0.35 + 0.3 * soft(co, 0.4, 3, 3), damp=0.3))


def tin_leaf(side):
    """An open leaf, hung on x = 0, both faces seen."""
    s = side

    def base(bm, cell):
        X = lambda a, b: tuple(sorted((s * (a - OW), s * (b - OW))))  # noqa: E731
        a, b = X(0.03, OW - 0.03)
        box(bm, (a, 0.0, 0.14), (b, 0.05, OH - 0.05), 0.0, cell, "z")
        for z0, z1 in ((0.14, 0.36), (OH - 0.27, OH - 0.05), (3.2, 3.42)):
            box(bm, (a, 0.05, z0), (b, 0.16, z1), 0.0, cell)
        for u0, u1 in ((0.03, 0.22), (OW - 0.25, OW - 0.03)):
            x0, x1 = X(u0, u1)
            box(bm, (x0, 0.05, 0.36), (x1, 0.16, OH - 0.27), 0.0, cell, "z")

    return base


for i, side in ((1, -1), (2, 1)):
    part(f"TinLeaf{i}", steel(paint="#5F7264", second=None, base="#4A2C1F", pale="#643C27", grain=1.25), tin_leaf(side), voxel=None, cell=0.10, real=900, texels=56, seed=580 + i, warp=dented(130 + i, 3, 3, 6), paint=tin_paint(70 + i, 0.55))

# --- The workshops ----------------------------------------------------------------------------------------------------

TALL = 45  # courses to the roof
WTOP = TALL * COURSE
WHEAD = 35  # courses to the head of the door
WH = WHEAD * COURSE


def work_front(name, coat, seed, over, real=True, texels=76):
    def marks(co, n):
        leak = np.exp(-(((np.abs(co[:, 0]) - 4.9) / 0.35) ** 2)) * step(4.0, 12.0, co[:, 2])
        return dict(damp=np.clip(0.9 * foot(co) + 0.7 * leak + 0.3 * runs(co, n), 0, 1), rust=0.4 * leak, soot=np.clip(0.55 * foot(co, 0.5) + 0.2 + 0.3 * step(9, 12, co[:, 2]), 0, 1), four=0)

    H.PARTS[name] = Brickwork(name, coat, [Face((-CELL / 2, 0), (CELL / 2, 0), TALL, "vv", openings=[(E1, E2, 0, WHEAD)])], marks, seed=seed * 31, spalls=0.07, lost=over, texels=texels, real=real, moss=lambda co, n: 0.75 * foot(co, 0.4))


work_front("WorkFront1", RED, 21, [(np.array((-4.9, 0.1, 1.2)), 0.8), (np.array((1.0, 0.1, 11.4)), 1.2)])
work_front("WorkFront2", WHITE, 22, [(np.array((4.8, 0.1, 6.0)), 0.8), (np.array((-3.4, 0.1, 10.6)), 1.0), (np.array((-4.8, 0.1, 0.8)), 0.7)])
work_front("WorkFrontStop", WHITE, 21, None or [(np.array((-4.9, 0.1, 1.2)), 0.8)], real=False, texels=4)


def work_wall(name, long, seed, texels):
    H.PARTS[name] = Brickwork(name, RED, [Face((-long / 2, 0), (long / 2, 0), TALL, "vv")], lambda co, n: dict(damp=np.clip(0.9 * foot(co, 1.4) + 0.7 * runs(co, n), 0, 1), rust=0, soot=0.5 * foot(co) + 0.25 * step(10, 12, co[:, 2]), four=0),
                              seed=seed * 13, spalls=0.05, lost=[(np.array((-long * 0.3, 0, 1.4)), 1.1), (np.array((long * 0.34, 0, 11.2)), 1.2)], texels=texels, real=True, moss=lambda co, n: 0.8 * foot(co, 0.6))


work_wall("WorkSide", DEEP, 25, 44)
work_wall("WorkBack", CELL, 26, 44)


def work_door(kind):
    """Lorry doors: two leaves of plank or sheet in a steel frame, a wicket in one, a lintel lamp long dead."""

    def base(bm, cell):
        h1 = WH - 0.08
        for s in (-1, 1):
            X = lambda a, b, s=s: tuple(sorted((s * a, s * b)))  # noqa: E731
            a, b = X(0.05, DW / 2 - 0.06)
            box(bm, (a, 0.0, 0.12), (b, 0.06, h1), 0.0, cell, "z")
            for z0, z1 in ((0.12, 0.36), (h1 - 0.24, h1), (3.1, 3.34), (6.2, 6.44)):
                box(bm, (a, -0.08, z0), (b, 0.0, z1), 0.0, cell)
            for u0, u1 in ((0.05, 0.27), (DW / 2 - 0.28, DW / 2 - 0.06)):
                x0, x1 = X(u0, u1)
                box(bm, (x0, -0.08, 0.36), (x1, 0.0, h1 - 0.24), 0.0, cell, "z")
            for z in (1.2, h1 / 2, h1 - 1.1):
                x0, x1 = X(DW / 2 - 1.3, DW / 2 + 0.05)
                box(bm, (x0, -0.13, z - 0.12), (x1, -0.06, z + 0.12), 0.0, cell)
                tube(bm, [(s * (DW / 2 + 0.03), -0.11, z - 0.3), (s * (DW / 2 + 0.03), -0.11, z + 0.3)], 0.09, 12 if cell else 6)
            if kind == "plank":
                for u in np.linspace(0.62, DW / 2 - 0.62, 6):
                    x0, x1 = X(u - 0.26, u + 0.26)
                    for z0, z1 in ((0.38, 3.08), (3.36, 6.18), (6.46, h1 - 0.26)):
                        box(bm, (x0, -0.045, z0), (x1, 0.0, z1), 0.0, cell, "z")
            if kind == "vents":
                for k in range(5):
                    x0, x1 = X(1.0, 3.1)
                    box(bm, (x0, -0.10, 7.0 + k * 0.28), (x1, -0.02, 7.14 + k * 0.28), 0.0, cell)
        for lo, hi in (((0.8, -0.12, 0.5), (3.5, -0.02, 0.68)), ((0.8, -0.12, 6.0), (3.5, -0.02, 6.18)), ((0.8, -0.12, 0.68), (0.98, -0.02, 6.0)), ((3.32, -0.12, 0.68), (3.5, -0.02, 6.0))):
            box(bm, lo, hi, 0.0, cell)
        G.lock(bm, cell)
        box(bm, (-0.7, -0.14, 3.52), (0.7, -0.07, 3.72), 0.0, cell)

    return base


for i, (kind, over, old, hold) in enumerate((("plank", "#55625A", None, 0.58), ("vents", "#6B3F33", "#7A7768", 0.62), ("sheet", "#5D6A72", None, 0.60), ("plank", "#75694C", "#55625A", 0.54))):
    part(f"WorkDoor{i + 1}", steel(paint=old or over, second=over if old else None, grain=1.25), work_door(kind), voxel=None, cell=0.10, real=3000, texels=56, seed=600 + i * 7, hidden={3: 0.12}, warp=G.dents(140 + i, 6), paint=G.door_paint(90 + i * 3, hold))


def work_leaf(side):
    """An open lorry leaf, hung on x = 0, both faces seen."""
    s, h1, w = side, WH - 0.08, DW / 2

    def base(bm, cell):
        X = lambda a, b: tuple(sorted((s * (a - w), s * (b - w))))  # noqa: E731
        a, b = X(0.05, w - 0.06)
        box(bm, (a, 0.0, 0.12), (b, 0.06, h1), 0.0, cell, "z")
        for z0, z1 in ((0.12, 0.36), (h1 - 0.24, h1), (3.1, 3.34), (6.2, 6.44)):
            box(bm, (a, 0.06, z0), (b, 0.15, z1), 0.0, cell)
        for u0, u1 in ((0.05, 0.27), (w - 0.28, w - 0.06)):
            x0, x1 = X(u0, u1)
            box(bm, (x0, 0.06, 0.36), (x1, 0.15, h1 - 0.24), 0.0, cell, "z")
        for z in (1.2, h1 / 2, h1 - 1.1):
            x0, x1 = X(w - 1.3, w + 0.05)
            box(bm, (x0, -0.06, z - 0.12), (x1, 0.0, z + 0.12), 0.0, cell)

    return base


for i, side in ((1, -1), (2, 1)):
    part(f"WorkLeaf{i}", steel(paint="#55625A", grain=1.25), work_leaf(side), voxel=None, cell=0.10, real=1100, texels=52, seed=630 + i, warp=dented(150 + i, 4, 3, 9), paint=tin_paint(80 + i, 0.57))
part("WorkLining", timber(tint="#4A443B", dark="#231F1B"), lambda bm, cell: [box(bm, (-DW / 2 - 0.12, 0, z), (DW / 2 + 0.12, 0.08, z + WH / 7), 0.0, cell) for z in np.arange(7) * WH / 7], voxel=None, cell=0.14, texels=16, paint=lambda co, n: dict(damp=foot(co)))


def tall_plaster(name, w, seed):
    part(name, concrete(tint="#8A8474", one="#A09B8B", two="#4F5C5E"), lambda bm: box(bm, (-w / 2, 0, 0), (w / 2, 0.3, WTOP + 0.05)), tris=60, voxel=0.12, arris=0.05, real=420, texels=34, hidden={3: 0.05, 0: 0.1, 1: 0.1, 4: 0.1, 5: 0.3},
         relief=lambda co, n: 0.02 * soft(co, 1.0, seed, 4), paint=lambda co, n: dict(one=0.62 + 0.4 * soft(co, 0.4, seed, 4), two=(co[:, 2] < 4.4) * (0.66 + 0.45 * soft(co, 0.5, seed + 2, 4)), damp=np.clip(foot(co, 1.0) + 0.7 * runs(co, n), 0, 1), soot=0.35 * step(7, 12, co[:, 2])))


tall_plaster("WorkPlaster1", DEEP - 0.6, 31)
tall_plaster("WorkPlaster2", CELL - 0.2, 32)
part("WorkJamb", concrete(tint="#857E70"), lambda bm: box(bm, (-0.1, 0.36, 0), (0.1, 1.1, WH)), tris=60, voxel=0.06, arris=0.04, real=160, texels=36, paint=lambda co, n: dict(damp=foot(co)))

# --- The burned cells -------------------------------------------------------------------------------------------------


def burned_front(name, coat, seed, over):
    """The fire came out of the door and up: black over the opening, bricks burst where it was hottest."""

    def marks(co, n):
        x, z = co[:, 0], co[:, 2]
        wave = 0.5 * soft(co, 0.7, seed, 4)
        plume = step(4.9, 2.2, np.abs(x) + 1.6 * wave) * step(DH - 1.2, DH + 0.2, z)
        lick = np.exp(-(((np.abs(x) - 4.35) / 0.45) ** 2)) * step(1.0, 5.0, z + wave)
        return dict(damp=np.clip(0.7 * foot(co), 0, 1), rust=0.5 * lick, soot=np.clip(1.15 * plume + 0.95 * lick + 0.3 + 0.3 * wave, 0, 1), four=0)

    H.PARTS[name] = Brickwork(name, coat, [Face((-CELL / 2, 0), (CELL / 2, 0), G.ROWS, "vv", openings=[(E1, E2, 0, G.HEAD)])], marks, seed=seed * 31, spalls=0.20, lost=over, texels=76, real=True, moss=lambda co, n: 0.5 * foot(co, 0.4))


SOOTED = brick(tones=("#6B665C", "#8F897B"), odd="#5E3F35", heart="#8A6A58", mortar="#5F594E")
SCORCHED = brick(tones=("#5A362D", "#7F5041"), odd="#352A27", heart="#8A5A46", mortar="#5F574C")
burned_front("BurnFront1", SOOTED, 41, [(np.array((-1.0, 0.1, 8.9)), 1.6), (np.array((4.6, 0.1, 6.6)), 1.1), (np.array((-4.9, 0.1, 0.9)), 0.8)])
burned_front("BurnFront2", SCORCHED, 42, [(np.array((3.0, 0.1, 9.2)), 1.8), (np.array((-4.7, 0.1, 7.0)), 1.2)])
burned_front("BurnFront3", SOOTED, 43, [(np.array((0.6, 0.1, 9.3)), 2.3), (np.array((-4.8, 0.1, 3.6)), 1.3), (np.array((4.9, 0.1, 1.0)), 1.0)])


def buckled(seed, much):
    def warp(co):
        a, b = 0.55 * co[:, 2] + seed, 0.8 * co[:, 0] + seed * 1.7
        y = much * (0.35 * np.sin(a) * np.sin(b) + 0.22 * np.sin(1.9 * a + 0.6 * b))
        return co + np.stack([0.10 * much * np.sin(a * 1.3), y, 0 * y], axis=1)

    return warp


def scorched(seed):
    """Paint burned off, the plate blued and greyed by heat, soot thickest at the top, rust only where rain has run since."""

    def paint(co, n):
        z = co[:, 2] + 1.2 * soft(co, 0.5, seed, 4)
        hot = step(1.6, 6.2, z)
        return dict(one=0.62 + 0.55 * soft(co, 0.8, seed + 2, 4) - 0.55 * hot, two=0.30 + 0.62 * hot * (0.55 + 0.9 * soft(co, 0.55, seed + 5, 4)), rust=np.clip(0.55 * foot(co, 0.8) + 0.35 * runs(co, n), 0, 1), soot=np.clip(0.25 + 0.7 * hot + 0.3 * soft(co, 0.7, seed + 9, 3), 0, 1))

    return paint


for i, side in ((1, -1), (2, 1)):  # hung on x = 0
    hang = lambda co, s=side, i=i: buckled(i * 2.3, 0.5)(co - np.array((s * 4.32, 0, 0)))  # noqa: E731
    part(f"BurnLeaf{i}", steel(paint="#4C504C", second="#2B2927", base="#40302A", pale="#553527", grain=1.5), G.leaf(("brace", "rib")[i - 1], side), voxel=None, cell=0.08, real=2400, texels=64, seed=640 + i, warp=hang, relief=lambda co, n: 0.012 * soft(co, 1.6, 6, 4), paint=scorched(i * 7))

part("BurnHead", steel(paint="#4C504C", second="#2B2927", base="#40302A", pale="#553527", grain=1.4), lambda bm, cell: (box(bm, (-DW / 2 - 0.5, -0.05, 0), (DW / 2 + 0.5, 0.0, 0.52), 0.0, cell), box(bm, (-DW / 2 - 0.5, 0.0, 0), (DW / 2 + 0.5, 1.1, 0.06), 0.0, cell)), voxel=None, cell=0.08, real=520, texels=64, paint=lambda co, n: dict(one=0.42 + 0.4 * soft(co, 0.9, 3, 4), rust=0.35))

CHAR = timber(tint="#38332E", dark="#191716")


def charred(long, seed):
    """A rafter the fire ate from its edges in: thinner towards one end, chequered with cracks."""

    def warp(co):
        t = np.clip((co[:, 0] + long / 2) / long, 0, 1)
        thin = 1 - 0.55 * step(0.45, 1.0, t) * (0.7 + 0.6 * np.clip(soft(co, 0.8, seed, 3), -0.5, 0.5))
        return np.stack([co[:, 0], co[:, 1] * thin, co[:, 2] * thin], axis=1)

    return warp


for i, long in enumerate((10.4, 6.2)):
    part(f"BurnBeam{i + 1}", CHAR, lambda bm, long=long: box(bm, (-long / 2, -0.24, -0.36), (long / 2, 0.24, 0.36)), tris=200, voxel=0.045, arris=0.09, real=520, texels=44, warp=charred(long, 51 + i),
         relief=lambda co, n: -0.055 * (np.abs(((co[:, 0] + 0.2 * soft(co, 1, 4, 2)) / 0.62) % 1 - 0.5) > 0.42) - 0.05 * (np.abs((co[:, 2] / 0.34) % 1 - 0.5) > 0.42) * (np.abs(n[:, 1]) > 0.5) + 0.03 * soft(co, 2.5, 6, 3), paint=lambda co, n: dict(soot=0.6, damp=0.3))


def slab_torn(y1, seed):
    """What the fire left of a roof slab: whole at the front, torn off along a ragged line."""

    def base(bm):
        rng = np.random.default_rng(seed)
        xs = np.linspace(-CELL / 2, CELL / 2, 12)
        ragged = [(x, y1 + rng.uniform(-1.3, 1.3)) for x in xs]
        extrude(bm, [(-CELL / 2, -0.75), (CELL / 2, -0.75), *ragged[::-1]], 0.0, 0.62, "z")

    return base


SLABBY = concrete(tint="#4A4742", dark="#2C2A27", one="#5E5A53", lumps=1.3)
for i, y1 in enumerate((6.5, 13.0)):
    part(f"BurnSlab{i + 1}", SLABBY, slab_torn(y1, 71 + i), tris=520, voxel=0.10, arris=0.14, real=1300, texels=46, relief=lambda co, n: 0.05 * soft(co, 0.9, 4, 4) + 0.10 * soft(co, 1.6, 8, 3) * (np.abs(n[:, 2]) < 0.5),
         paint=lambda co, n, y1=y1: dict(one=0.25 + 0.5 * soft(co, 0.35, 6, 4), soot=np.clip(0.4 + 0.8 * step(y1 - 4, y1, co[:, 1]) + 0.6 * (n[:, 2] < -0.5), 0, 1), damp=0.4, broken=(np.abs(n[:, 2]) < 0.5) * step(y1 - 2, y1 - 1, co[:, 1]) * 0.8), moss=lambda co, n: (n[:, 2] > 0.4) * (0.3 + 0.6 * soft(co, 0.3, 14, 4)))
for i, x in enumerate((-3.6, -1.2, 1.4, 3.7)):  # its rods, bared and bent down
    part(f"BurnRod{i + 1}", H.RUST, bar(wander((x, 0, 0), (x + 0.5 * (-1) ** i, 2.6 + 0.4 * i, -1.6 + 0.3 * i), 5 + i, 0.18), 0.05, 6), voxel=None, cell=0.06, texels=40)

for name, w in (("BurnPlaster1", DEEP - 0.6), ("BurnPlaster2", CELL - 0.2)):
    part(name, concrete(tint="#7D766A", one="#928C7F"), lambda bm, w=w: box(bm, (-w / 2, 0, 0), (w / 2, 0.3, TOP + 0.05)), tris=60, voxel=0.10, arris=0.05, real=700, texels=40, hidden={3: 0.05, 0: 0.1, 1: 0.1, 4: 0.3, 5: 0.3},
         relief=lambda co, n: 0.02 * soft(co, 1.0, 3, 4) - 0.10 * step(0.12, 0.30, soft(co, 0.45, 12, 4)), paint=lambda co, n: dict(one=0.3 + 0.4 * soft(co, 0.4, 5, 4), soot=np.clip(0.35 + 0.9 * step(1.5, 7.0, co[:, 2] + 2 * soft(co, 0.4, 8, 3)), 0, 1), damp=np.clip(foot(co, 1.4), 0, 1), broken=step(0.16, 0.30, soft(co, 0.45, 12, 4))))


def back_hole(bm):
    """The back wall, hacked or fallen through: a ragged gap you can step over the foot of."""
    w = CELL / 2 - 0.1
    rng = np.random.default_rng(77)
    gap = [(-2.7, 0.35), (-2.9, 2.0), (-2.4, 3.6), (-2.6, 5.3), (-1.5, 6.6), (-0.3, 7.1), (1.0, 6.7), (2.1, 5.9), (2.5, 4.2), (2.9, 2.6), (2.6, 0.35)]
    gap = [(x + rng.uniform(-0.2, 0.2), z + rng.uniform(-0.2, 0.2) * (z > 1)) for x, z in gap]
    cut = [(x, -0.02 if z < 0.5 else z) for x, z in gap]
    extrude(bm, [(-w, 0), cut[0], *cut[1:-1], cut[-1], (w, 0), (w, TOP + 0.05), (-w, TOP + 0.05)], 0.0, 0.34, "y")


part("BurnBack", concrete(tint="#6B463A", dark="#2B2926", one="#928C7F"), back_hole, tris=900, voxel=0.07, arris=0.08, real=1500, texels=44, relief=lambda co, n: 0.02 * soft(co, 1.0, 3, 4) + 0.10 * soft(co, 2.6, 8, 3) * (np.abs(n[:, 1]) < 0.5) - 0.10 * step(0.12, 0.30, soft(co, 0.45, 12, 4)),
     paint=lambda co, n: dict(one=0.3 + 0.4 * soft(co, 0.4, 5, 4), soot=np.clip(0.35 + 0.9 * step(1.5, 7.0, co[:, 2] + 2 * soft(co, 0.4, 8, 3)), 0, 1), damp=np.clip(foot(co, 1.4), 0, 1), broken=np.clip((np.abs(n[:, 1]) < 0.5) * (np.abs(co[:, 0]) < 4) + step(0.16, 0.30, soft(co, 0.45, 12, 4)), 0, 1)))


def heap(half, high, seed, count):
    """Ash, broken slab and bricks slid into one mound: a low hill with corners standing out of it."""

    def base(bm):
        rng = np.random.default_rng(seed)
        rings = []
        for k, (r, z) in enumerate(((1.0, -0.15), (0.92, 0.12), (0.66, 0.5), (0.36, 0.82), (0.08, 1.0))):
            rings.append([(half[0] * r * (1 + 0.16 * math.sin(3 * a + seed + k)) * math.cos(a), half[1] * r * (1 + 0.14 * math.sin(4 * a + seed)) * math.sin(a), max(z, -0.15) * high) for a in np.linspace(0, math.tau, 18, endpoint=False)])
        loft(bm, rings)
        for _ in range(count):
            a, r = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0, 0.8))
            at = np.array((half[0] * r * math.cos(a), half[1] * r * math.sin(a), high * (1 - r) * 0.95))
            size = np.array((0.46, 0.22, 0.13)) * (1 if rng.random() < 0.7 else rng.uniform(1.6, 3.4))
            turn = np.array(L.Euler(rng.uniform(-0.7, 0.7, 3) + (0, 0, rng.uniform(0, 3))).to_matrix())
            box_ = [at + turn @ (size * (sx, sy, sz)) for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
            v = [bm.verts.new(p) for p in box_]
            for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                bm.faces.new([v[i] for i in f])

    return base


for i, (half, high, count) in enumerate((((2.5, 4.4), 1.5, 90), ((1.7, 1.9), 0.9, 40))):
    part(f"BurnHeap{i + 1}", concrete(tint="#5A544B", dark="#2B2926", one="#6B463A"), heap(half, high, 81 + i, count), tris=900, voxel=0.055, arris=0.05, real=(3600, 1500)[i], texels=48, relief=lambda co, n: 0.05 * soft(co, 2.2, 4, 4),
         paint=lambda co, n: dict(one=0.40 + 0.9 * soft(co, 1.1, 6, 3), soot=np.clip(0.55 + 0.7 * soft(co, 0.6, 9, 4), 0, 1), damp=0.3), moss=lambda co, n: 0.25 + 0.5 * soft(co, 0.6, 15, 3))


def burnt_sheet(bm, cell):
    """Wavy roofing iron, crumpled."""
    n = 60 if cell else 14
    xs, ys = np.linspace(-1.7, 1.7, n), np.linspace(-3.1, 3.1, 40 if cell else 6)
    lift = lambda x, y: 0.11 * math.sin(x * 11) + 0.5 * math.exp(-(((x - 0.6) / 0.8) ** 2)) * math.sin(y * 0.9) + 0.25 * math.sin(y * 1.3 + x)  # noqa: E731
    top = [[bm.verts.new((x, y, lift(x, y) + 0.03)) for x in xs] for y in ys]
    low = [[bm.verts.new((x, y, lift(x, y) - 0.03)) for x in xs] for y in ys]
    for g, flip in ((top, False), (low, True)):
        for a, b in zip(g, g[1:]):
            for i in range(n - 1):
                f = (a[i], a[i + 1], b[i + 1], b[i])
                bm.faces.new(f[::-1] if flip else f)


part("BurnSheet", steel(paint="#55534D", second="#2B2927", base="#40302A", pale="#5C3826", grain=1.6), burnt_sheet, voxel=None, cell=0.10, arris=0.0, real=1100, texels=52, paint=lambda co, n: dict(one=0.45 + 0.6 * soft(co, 0.8, 4, 4), two=0.40 + 0.6 * soft(co, 0.6, 9, 4), rust=0.3, soot=0.5))


def springs(bm, cell):
    """The bed or car seat that burned down to its frame and coils."""
    n = 8 if cell else 4
    for a, b in (((-1.5, -2.9), (1.5, -2.9)), ((-1.5, 2.9), (1.5, 2.9)), ((-1.5, -2.9), (-1.5, 2.9)), ((1.5, -2.9), (1.5, 2.9))):
        for z in (0.12, 0.72):
            tube(bm, [(*a, z), (*b, z)], 0.05, n)
    for i in range(4):
        for j in range(7):
            x, y = -1.1 + i * 0.73, -2.5 + j * 0.83
            tube(bm, [(x + 0.24 * math.cos(t), y + 0.24 * math.sin(t), 0.12 + 0.6 * t / (3 * math.tau)) for t in np.linspace(0, 3 * math.tau, 30 if cell else 13)], 0.028, 5 if cell else 3)


part("BurnSprings", steel(base="#40302A", pale="#5C3826"), springs, voxel=None, cell=0.06, texels=36, warp=lambda co: co - np.stack([0 * co[:, 0], 0 * co[:, 0], 0.28 * np.exp(-(co[:, 1] ** 2) / 2) * (co[:, 2] / 0.7)], axis=1), paint=lambda co, n: dict(rust=0.4, soot=0.3))
part("BurnFloor", concrete(tint="#5D574D", coat3="#24221F"), G.floor, voxel=None, cell=0.10, real=900, texels=46, hidden={4: 0.05}, relief=lambda co, n: 0.03 * soft(co, 1.0, 5, 4), paint=lambda co, n: dict(damp=0.35, soot=np.clip(0.7 + 0.6 * soft(co, 0.35, 8, 4), 0, 1), three=0.46 + 0.6 * soft(co, 0.35, 11, 4)))

# --- What stands about ------------------------------------------------------------------------------------------------


def ladder(bm, cell):
    """Angle iron and bar, leaned a hand off the wall and tied over the roof's lip."""
    n = 10 if cell else 5
    for s in (-1, 1):
        tube(bm, [(s * 0.72, -0.75, 0.0), (s * 0.72, -0.62, 9.6), (s * 0.72, -0.60, 11.6), (s * 0.72, 0.35, 12.1), (s * 0.72, 0.75, 10.1)], 0.085, n)
    for z in np.arange(0.85, 11.0, 0.98):
        y = -0.75 + 0.13 * z / 9.6
        tube(bm, [(-0.72, y, z), (0.72, y, z)], 0.055, n)


def ladder_tall(bm, cell):
    """The workshops' own: two lengths wired together, and a hoop at the lip."""
    n = 10 if cell else 5
    for s in (-1, 1):
        tube(bm, [(s * 0.72, -0.80, 0.0), (s * 0.72, -0.62, 12.3), (s * 0.72, -0.60, 14.3), (s * 0.72, 0.35, 14.8), (s * 0.72, 0.75, 12.8)], 0.085, n)
        for z in (5.6, 6.9):
            tube(bm, [(s * 0.72, -0.72, z - 0.12), (s * 0.72, -0.72, z + 0.12)], 0.14, n)
    for z in np.arange(0.85, 13.7, 0.98):
        y = -0.80 + 0.18 * z / 12.3
        tube(bm, [(-0.72, y, z), (0.72, y, z)], 0.055, n)


part("LadderTall", steel(paint="#6B7469", grain=1.4), ladder_tall, voxel=None, cell=0.07, texels=34, paint=lambda co, n: dict(one=0.34 + 0.5 * soft(co, 0.8, 6, 4), rust=0.4))
part("Ladder", steel(paint="#6B7469", grain=1.4), ladder, voxel=None, cell=0.07, texels=40, paint=lambda co, n: dict(one=0.30 + 0.5 * soft(co, 0.8, 4, 4), rust=0.4))


def tyre(bm, cell):
    """Tread blocks cut across the crown, a rim lip, walls that bulge."""
    n = 60 if cell else 30
    shape = [(0.62, -0.26), (0.72, -0.31), (0.98, -0.33), (1.12, -0.25), (1.16, -0.12), (1.16, 0.12), (1.12, 0.25), (0.98, 0.33), (0.72, 0.31), (0.62, 0.26), (0.66, 0.0)]
    rings = []
    for i in range(n):
        a = math.tau * i / n
        cut = 0.045 if i % 3 == 0 else 0.0
        rings.append([bm.verts.new(((r - cut * (abs(z) < 0.26 and r > 1.1)) * math.cos(a), (r - cut * (abs(z) < 0.26 and r > 1.1)) * math.sin(a), z + 0.33)) for r, z in shape])
    for i in range(n):
        p, q = rings[i], rings[(i + 1) % n]
        for k in range(len(shape)):
            m = (k + 1) % len(shape)
            bm.faces.new((p[k], q[k], q[m], p[m]))


part("CoopTyre", plain("#2B2A28", 0.86, 0.6), tyre, voxel=None, cell=0.2, arris=0.0, texels=44)


def drum(bm, cell):
    n = 40 if cell else 18
    loft(bm, [[(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, math.tau, n, endpoint=False)] for r, z in ((0.92, 0.0), (1.0, 0.03), (1.0, 0.95), (1.05, 1.02), (1.0, 1.09), (1.0, 2.0), (1.05, 2.07), (1.0, 2.14), (1.0, 3.06), (1.04, 3.12), (0.94, 3.12), (0.93, 0.5), (0.02, 0.45))])


part("Drum", steel(paint="#4C5A60", base="#7A4427", grain=1.4), drum, voxel=None, cell=0.09, real=900, texels=60, warp=lambda co: co + np.stack([0.06 * np.sin(co[:, 2] * 1.3), 0.05 * np.sin(co[:, 2] * 2.1 + co[:, 0]), 0 * co[:, 0]], axis=1),
     paint=lambda co, n: dict(one=0.50 + 0.5 * soft(co, 0.8, 4, 4) - 0.9 * step(1.6, 2.8, co[:, 2]) - 0.4 * foot(co, 0.5), rust=0.4, soot=np.clip(0.2 + step(2.0, 3.0, co[:, 2]) + (np.hypot(co[:, 0], co[:, 1]) < 0.95), 0, 1)))
part("DrumFuel", CHAR, heap((0.8, 0.8), 0.5, 91, 14), tris=300, voxel=0.045, arris=0.03, real=520, texels=40, paint=lambda co, n: dict(soot=0.5))


def bottle(bm, cell):
    n = 32 if cell else 14
    loft(bm, [[(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, math.tau, n, endpoint=False)] for r, z in ((0.40, 0.0), (0.44, 0.06), (0.44, 0.22), (0.40, 0.26), (0.40, 4.3), (0.36, 4.62), (0.22, 4.86), (0.12, 4.95), (0.12, 5.12))])
    loft(bm, [[(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, math.tau, n, endpoint=False)] for r, z in ((0.17, 5.02), (0.19, 5.06), (0.17, 5.5), (0.10, 5.58))])


for i, tint in enumerate(("#7A3B30", "#4F6A78")):  # propane red, oxygen blue
    part(f"Bottle{i + 1}", steel(paint=tint, base="#4A2C1F", pale="#643C27", grain=1.1), bottle, voxel=None, cell=0.08, real=620, texels=60, seed=660 + i, paint=lambda co, n, i=i: dict(one=0.86 + 0.35 * soft(co, 0.9, 4 + i, 4) - 0.6 * foot(co, 0.6), rust=0.3, soot=0.2))


def puffed(half, seed, fold=0.05):
    return lambda co, n: fold * soft(co, 1.3, seed, 4) + 0.02 * soft(co, 5, seed + 2, 3)


def creased(seed, tight=0.03):
    """Cover stretched over padding: long soft folds that run from the corners, and the piping along its edges."""
    return lambda co, n: tight * soft(co * (0.6, 1, 1.6), 1.1, seed, 3) + 0.012 * np.sin(co[:, 0] * 2.1 + 5 * soft(co, 0.5, seed + 3, 3)) * np.clip(n[:, 2] + 0.4, 0, 1)


def sofa(bm):
    box(bm, (-3.25, -1.2, 0.42), (3.25, 1.3, 1.22), 0.10)
    for x0, x1 in ((-2.95, -0.02), (0.02, 2.95)):  # a back of two pads
        extrude(bm, [(0.55, 1.15), (1.25, 1.1), (1.45, 3.05), (1.12, 3.22), (0.88, 3.05)], x0, x1, "x")
    for s_ in (-1, 1):
        a, b = sorted((s_ * 2.9, s_ * 3.55))
        box(bm, (a, -1.3, 0.42), (b, 1.42, 1.95), 0.12)
        tube(bm, [(s_ * 3.22, -1.34, 1.98), (s_ * 3.22, 1.4, 1.98)], 0.36, 16)
    for x in (-3.1, 3.1):
        for y in (-1.05, 1.15):
            box(bm, (x - 0.11, y - 0.11, 0), (x + 0.11, y + 0.11, 0.5))


COVER = cloth("#5C4238", weave=20, dust=0.35)
part("SofaBody", COVER, sofa, tris=1500, voxel=0.045, arris=0.06, real=2100, texels=60, cuts=[((1.6, 0.75, 2.6), (0.42, 0.22, 0.3))], relief=creased(5), paint=lambda co, n: dict(damp=np.clip(0.3 + foot(co, 0.8), 0, 1), soot=0.3))
part("SofaSeat", COVER, lambda bm: box(bm, (-1.42, -1.25, 0), (1.42, 0.62, 0.58), 0.16), tris=420, voxel=0.045, arris=0.07, real=640, texels=60, relief=creased(8, 0.05), warp=lambda co: co - np.stack([0 * co[:, 0], 0 * co[:, 0], 0.16 * np.exp(-(co[:, 0] ** 2 + co[:, 1] ** 2)) * (co[:, 2] > 0.3)], axis=1), paint=lambda co, n: dict(damp=0.4, soot=0.3))


def fridge(bm, cell):
    """A ZIL: round-shouldered, one long handle."""
    pts = lambda r: [(-1.05 + r, 0), (1.05 - r, 0), (1.05, r), (1.05, 5.0 - 0.5), (1.05 - 0.15, 5.0 - 0.15), (1.05 - 0.5, 5.0), (-1.05 + 0.5, 5.0), (-1.05 + 0.15, 5.0 - 0.15), (-1.05, 5.0 - 0.5), (-1.05, r)]  # noqa: E731
    extrude(bm, pts(0.05), -0.75, 1.05, "y", cell)
    extrude(bm, [(x * 0.97, 0.55 + z * 0.87) for x, z in pts(0.12)], -1.0, -0.70, "y", cell)
    box(bm, (0.62, -1.16, 2.4), (0.76, -1.0, 3.9), 0.0, cell, "z")
    box(bm, (-0.4, -1.04, 4.25), (0.3, -1.0, 4.42), 0.0, cell)


part("Fridge", steel(paint="#A9A596", grain=1.1), fridge, voxel=None, cell=0.10, real=1000, texels=56, bevel=0.03, warp=dented(151, 3, 0.8, 4.5), paint=lambda co, n: dict(one=0.74 + 0.35 * soft(co, 0.7, 4, 4) - 0.7 * foot(co, 0.5), rust=np.clip(0.3 * runs(co, n) + 0.5 * foot(co, 0.6), 0, 1), soot=0.35))


def engine(bm):
    box(bm, (-0.55, -1.15, 0.55), (0.55, 1.0, 1.75))
    box(bm, (-0.42, -1.05, 1.7), (0.42, 0.9, 2.15))
    box(bm, (-0.36, -0.95, 2.1), (0.36, 0.8, 2.42), 0.1)
    box(bm, (-0.5, -1.05, 0.12), (0.5, 0.75, 0.6), 0.08)
    for r, y0, y1, z in ((0.62, 0.95, 1.55, 1.05), (0.42, 1.5, 2.4, 1.05), (0.34, -1.42, -1.2, 0.95), (0.24, -1.40, -1.2, 1.75)):
        extrude(bm, [(r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, math.tau, 18, endpoint=False)], y0, y1, "y")
    for y in (-0.8, -0.3, 0.2, 0.7):
        tube(bm, [(0.4, y, 1.95), (0.8, y, 1.9), (0.95, y, 1.55)], 0.12, 10)
    tube(bm, [(0.95, -0.9, 1.5), (0.95, 0.8, 1.5), (0.95, 1.1, 1.0)], 0.15, 10)
    box(bm, (-0.95, -0.35, 1.6), (-0.45, 0.35, 2.1), 0.05)
    lathe(bm, [(0, 2.05), (0.75, 2.1), (0.8, 2.2), (0.8, 2.5), (0.7, 2.62), (0, 2.64)], 20, at=(-0.95, 0, 0.35))


part("Engine", steel(paint="#6A6D69", base="#3E342C", pale="#54473B", grain=1.2), engine, tris=1500, voxel=0.035, arris=0.03, real=2000, texels=72, relief=lambda co, n: 0.01 * soft(co, 4, 4, 3), paint=lambda co, n: dict(one=0.62 + 0.45 * soft(co, 0.9, 4, 4), soot=np.clip(0.45 + 0.6 * soft(co, 1.0, 7, 3), 0, 1), rust=0.3))


def bench(bm, cell):
    """A fitter's bench welded from angle iron, with a vice, a drawer pulled out and a shelf below."""
    n = 10 if cell else 6
    for x in (-3.2, 3.2):
        for y in (-1.0, 1.0):
            box(bm, (x - 0.13, y - 0.13, 0), (x + 0.13, y + 0.13, 2.95), 0.0, cell, "z")
    box(bm, (-3.5, -1.25, 2.95), (3.5, 1.25, 3.12), 0.0, cell)
    box(bm, (-3.3, -1.1, 0.75), (3.3, 1.1, 0.87), 0.0, cell)
    box(bm, (0.9, -1.9, 2.35), (2.6, 0.2, 2.9), 0.0, cell)
    box(bm, (-2.6, -1.5, 3.12), (-1.8, -0.3, 3.5), 0.0, cell)
    box(bm, (-2.75, -1.45, 3.45), (-1.65, -1.1, 4.0), 0.0, cell)
    box(bm, (-2.75, -0.85, 3.45), (-1.65, -0.45, 4.0), 0.0, cell)
    tube(bm, [(-2.2, -2.1, 3.62), (-2.2, -0.4, 3.62)], 0.09, n)
    tube(bm, [(-2.2, -2.0, 3.1), (-2.2, -2.0, 4.15)], 0.045, n)


part("CoopBench", steel(paint="#4F5C5E", base="#3E342C", pale="#54473B", grain=1.3), bench, voxel=None, cell=0.10, real=1100, texels=52, paint=lambda co, n: dict(one=0.72 + 0.4 * soft(co, 0.8, 4, 4) - 0.5 * (n[:, 2] > 0.5), rust=0.25, soot=0.45))


def rack(bm, cell):
    """Shelving with what every garage kept: mufflers, wheels, boxes of bolts, cans of paint."""
    for x in (-2.4, 2.4):
        for y in (-0.6, 0.6):
            box(bm, (x - 0.08, y - 0.08, 0), (x + 0.08, y + 0.08, 6.6), 0.0, cell, "z")
    for z in (0.4, 2.3, 4.2, 6.0):
        box(bm, (-2.5, -0.7, z), (2.5, 0.7, z + 0.09), 0.0, cell)
    n = 18 if cell else 10
    tube(bm, [(-2.2, 0, 2.75), (-0.6, 0, 2.75), (0.4, 0.1, 2.72), (2.7, 0.2, 2.6)], 0.10, 8)
    tube(bm, [(-1.7, 0, 2.78), (-1.6, 0, 2.78), (-0.2, 0, 2.78), (-0.1, 0, 2.78)], [0.1, 0.36, 0.36, 0.1], n)
    for x, z, r, h in ((-1.9, 4.29, 0.28, 0.72), (-1.2, 4.29, 0.28, 0.72), (-0.55, 4.29, 0.22, 0.5), (1.9, 4.29, 0.33, 0.95), (1.5, 6.09, 0.3, 0.8), (-1.7, 6.09, 0.3, 0.6)):
        lathe(bm, [(0, z), (r, z), (r, z + h), (r * 0.9, z + h + 0.03), (0, z + h - 0.02)], n, at=(x, 0.05, 0))
    for lo, hi in (((0.1, -0.5, 4.29), (1.3, 0.5, 4.85)), ((-0.9, -0.5, 6.09), (0.8, 0.45, 6.6)), ((0.7, -0.55, 0.49), (2.2, 0.5, 1.35)), ((1.2, -0.4, 2.95), (2.1, 0.4, 3.4))):
        box(bm, lo, hi, 0.0, cell)
    for z in (0.75, 1.25):
        lathe(bm, [(0.45, z - 0.2), (0.95, z - 0.2), (1.0, z), (0.95, z + 0.2), (0.45, z + 0.2)], n + 4, at=(-1.3, 0, 0))


part("CoopRack", steel(paint="#59635E", base="#3E342C", pale="#54473B", grain=1.4), rack, voxel=None, cell=0.12, real=2200, texels=52, paint=lambda co, n: dict(one=0.66 + 0.5 * soft(co, 0.9, 4, 3), rust=0.25, soot=0.35))


def broken_wall(seed, line):
    """The diamond panel after a lorry: everything above `line(x)` is gone, its rods left standing."""

    def base(bm):
        w = 7.1
        xs = np.linspace(-w, w, 21)
        rng = np.random.default_rng(seed)
        top = [(x, min(8.6, line(x) + rng.uniform(-0.75, 0.75) * (line(x) < 8.2))) for x in xs]
        extrude(bm, [(-w, -0.5), (w, -0.5), *top[::-1]], 0.0, 0.36, "y")

    return base


HOLE = lambda x: 8.6 - 6.4 * math.exp(-(((x - 0.8) / 2.7) ** 2) ** 1.5)  # noqa: E731
part("WallHole", concrete(tint="#87816F", one="#A7A293"), broken_wall(5, HOLE), tris=900, voxel=0.07, arris=0.08, real=2600, texels=50, relief=lambda co, n: G.fence_panel(co, n) + 0.012 * soft(co, 2.0, 4, 3) + 0.05 * soft(co, 2.5, 8, 3) * (np.abs(n[:, 1]) < 0.5),
     paint=lambda co, n: dict(one=0.44 + 0.45 * soft(co, 0.6, 5, 4) - foot(co, 1.0), damp=np.clip(runs(co, n) + 0.9 * foot(co, 1.0), 0, 1), broken=0.9 * (np.abs(n[:, 1]) < 0.5) * (co[:, 2] > 0.5) * (np.abs(co[:, 0]) < 6.9)), moss=lambda co, n: 0.75 * foot(co, 0.7) + 0.4 * np.clip(n[:, 2], 0, 1),
     extras=[(several(*[bar(wander((x, 0.18, HOLE(x) - 0.5), (x + 0.4 * (-1) ** i, 0.18 - 0.9 * (i % 3), HOLE(x) + 1.3 + 0.3 * (i % 2)), 30 + i, 0.2), 0.05, 6) for i, x in enumerate((-1.5, -0.3, 0.8, 1.9, 3.1))]), H.RUST)])

# --- Put together -----------------------------------------------------------------------------------------------------


def pit_floor(k, floor="PitFloor"):
    k.add(floor).add("Pit")
    for x in PIT[:2]:
        stretched(k, "PitEdge", (x, PIT[2] - 0.1, 0.04), (x, PIT[3] + 0.1, 0.04))


def tin_body(k, skin, roof):
    k.add(f"TinSide{skin}", (-TW, TD / 2, 0), (0, 0, -90)).add(f"TinSide{skin}", (TW, TD / 2, 0), (0, 0, 90))
    return k.add("TinBack", (0, TD, 0), (0, 0, 180)).add(f"TinRoof{roof}")


def tins(atlas):
    for i in range(5):
        yield tin_body(L.Piece(f"Tin_Shut_0{i + 1}", atlas).add(f"TinFront{i + 1}"), 1 + (i in (2, 4)), 1 + (i in (0, 1, 3)))


def tins_open(atlas):
    k = tin_body(L.Piece("Tin_Open_01", atlas).add("TinFrame"), 1, 1)
    pit_floor(k)
    for y, turn in ((5.6, 2), (6.55, -3), (9.0, 7)):
        k.add("PitBoard", (0.05, y, 0.17), (0, 0, turn))
    yield k
    yield L.Piece("Tin_Leaf_01", atlas).add("TinLeaf1")
    yield L.Piece("Tin_Leaf_02", atlas).add("TinLeaf2")


def works(atlas):
    for i in (1, 2):
        k = L.Piece(f"Work_Front_0{i}", atlas).add(f"WorkFront{i}").add("WorkJamb", (-DW / 2, 0, 0)).add("WorkJamb", (DW / 2, 0, 0))
        yield k.add("HeadBeam", (0, 0, WH)).add("Apron")
    yield L.Piece("Work_FrontStop_01", atlas).add("WorkFrontStop").add("HeadBeam", (0, 0, WH)).add("Apron")
    for i in range(4):
        yield L.Piece(f"Work_Door_0{i + 1}", atlas).add(f"WorkDoor{i + 1}", (0, 0.40, 0)).add("WorkLining", (0, 0.86, 0))
    yield L.Piece("Work_Leaf_01", atlas).add("WorkLeaf1")
    yield L.Piece("Work_Leaf_02", atlas).add("WorkLeaf2")


def works_body(atlas):
    yield L.Piece("Work_Back_01", atlas).add("WorkBack", (0, DEEP, 0), (0, 0, 180))
    yield L.Piece("Work_Side_01", atlas).add("WorkSide", (-CELL / 2, DEEP / 2, 0), (0, 0, -90))
    yield L.Piece("Work_Side_02", atlas).add("WorkSide", (CELL / 2, DEEP / 2, 0), (0, 0, 90))
    k = L.Piece("Work_Inside_01", atlas)
    k.add("WorkPlaster1", (-CELL / 2 + 0.32, DEEP / 2 + 0.25, 0), (0, 0, 90)).add("WorkPlaster1", (CELL / 2 - 0.32, DEEP / 2 + 0.25, 0), (0, 0, -90)).add("WorkPlaster2", (0, DEEP - 0.62, 0))
    pit_floor(k)
    for y, turn in ((7.4, 2), (8.35, -3), (15.2, 4)):
        k.add("PitBoard", (0.05, y, 0.17), (0, 0, turn))
    yield k


def burns(atlas):
    for i in (1, 2, 3):
        k = L.Piece(f"Burn_Front_0{i}", atlas).add(f"BurnFront{i}")
        yield k.add("Jamb", (-DW / 2, 0, 0)).add("Jamb", (DW / 2, 0, 0)).add("BurnHead", (0, 0, DH)).add("Apron")
    for i in (1, 2):
        yield L.Piece(f"Burn_Leaf_0{i}", atlas).add(f"BurnLeaf{i}")
    beam = lambda k, name, a, b, roll=0: stretched(k, name, a, b, roll)  # noqa: E731
    k = L.Piece("Burn_Roof_01", atlas).add("BurnSlab1", (0, 0, TOP - 0.02))  # the front third holds
    for i, x in enumerate((-3.6, -1.2, 1.4, 3.7)):
        k.add(f"BurnRod{i + 1}", (0, 5.9 + 0.5 * (i % 2), TOP + 0.28))
    for i, y in enumerate((10.0, 13.6, 17.4)):
        beam(k, "BurnBeam1", (-5.1, y, TOP - 0.2), (5.1, y + 0.3 * (i - 1), TOP - 0.25 - 0.3 * (i == 1)), 4 * i)
    yield k
    k = L.Piece("Burn_Roof_02", atlas)  # rafters only, two of them broken through
    for i, y in enumerate((1.6, 5.0, 8.6, 16.4, 19.4)):
        beam(k, "BurnBeam1", (-5.1, y, TOP - 0.2), (5.1, y + 0.2 * (i % 3 - 1), TOP - 0.22), 5 * i)
    beam(k, "BurnBeam2", (-5.1, 11.4, TOP - 0.2), (0.2, 11.9, TOP - 2.6))
    beam(k, "BurnBeam2", (5.1, 13.6, TOP - 0.2), (0.6, 12.9, TOP - 3.4), 8)
    k.add("BurnSheet", (-2.6, 3.6, TOP + 0.35), (3, 5, 12)).add("BurnSheet", (2.9, 18.0, TOP + 0.35), (-4, -6, 80))
    yield k
    k = L.Piece("Burn_Roof_03", atlas).add("BurnSlab1", (0, 0, TOP - 0.02))  # the back slab let go at the front: a way up from inside
    k.add("BurnSlab2", (0, 21.0, 9.0), (28.5, 0, 180))
    for i, x in enumerate((-3.6, -1.2, 1.4, 3.7)):
        k.add(f"BurnRod{i + 1}", (0, 5.9 + 0.5 * (i % 2), TOP + 0.28))
    yield k
    for i in (1, 2, 3):
        k = L.Piece(f"Burn_Inside_0{i}", atlas)
        k.add("BurnPlaster1", (-CELL / 2 + 0.32, DEEP / 2 + 0.25, 0), (0, 0, 90)).add("BurnPlaster1", (CELL / 2 - 0.32, DEEP / 2 + 0.25, 0), (0, 0, -90))
        k.add("BurnBack" if i == 3 else "BurnPlaster2", (0, DEEP - 0.62, 0))
        pit_floor(k, "BurnFloor")
        if i == 1:
            k.add("BurnHeap1", (-2.9, 12.6, 0.05), (0, 0, 8)).add("BurnHeap2", (3.6, 5.4, 0.05), (0, 0, 40)).add("BurnSprings", (3.3, 14.2, 0.1), (0, 0, 7))
            stretched(k, "BurnBeam1", (-4.6, 9.4, 0.7), (3.9, 17.6, 1.5), 12)
            stretched(k, "BurnBeam2", (-4.2, 7.2, 0.5), (0.9, 4.2, 0.45), 20)
            k.add("BurnSheet", (-2.9, 6.0, 0.5), (4, -6, 24))
        elif i == 3:  # one of a pair whose back walls fell: planks over the pit, the rubble kicked aside
            k.add("BurnHeap2", (-3.7, 16.4, 0.05), (0, 0, 25)).add("BurnHeap2", (3.8, 13.8, 0.05), (0, 0, 80)).add("BurnSprings", (-3.4, 6.4, 0.1), (0, 0, -9))
            stretched(k, "BurnBeam2", (4.5, 11.0, 4.6), (3.0, 5.6, 0.4), 16)
            for y, turn in ((9.0, 3), (9.95, -4), (10.9, 1), (15.8, 2)):
                k.add("PitBoard", (0.05, y, 0.17), (0, 0, turn))
        else:
            k.add("BurnHeap2", (-3.5, 4.8, 0.05)).add("BurnHeap2", (3.6, 16.8, 0.05), (0, 0, 120)).add("BurnSheet", (3.2, 8.6, 0.55), (-3, 5, 8))
            stretched(k, "BurnBeam2", (4.4, 18.5, 3.9), (1.8, 13.4, 0.3), 12)
            stretched(k, "BurnBeam2", (-4.6, 16.4, 0.5), (-2.2, 11.4, 0.4), 30)
            k.add("PitBoard", (0.05, 8.8, 0.17), (0, 0, 9))
        yield k


def about(atlas):
    yield L.Piece("Coop_Ladder_01", atlas).add("Ladder")
    yield L.Piece("Coop_LadderTall_01", atlas).add("LadderTall")
    k = L.Piece("Coop_Tyres_01", atlas)  # steps against a wall at y = 0: 3.3, then 5.9, then the roof's lip
    rng = np.random.default_rng(3)
    for x, y, count in ((-1.25, -1.3, 9), (1.2, -1.35, 5), (0.2, -3.4, 2)):
        for j in range(count):
            k.add("CoopTyre", (x + rng.uniform(-0.12, 0.12), y + rng.uniform(-0.1, 0.1), 0.655 * j), (0, 0, rng.uniform(0, 360)))
    k.add("CoopTyre", (2.9, -2.6, 0.9), (0, 66, 30))
    yield k
    yield L.Piece("Coop_Drum_01", atlas).add("Drum").add("DrumFuel", (0, 0, 2.55))
    yield L.Piece("Coop_Drum_02", atlas).add("Drum", (0, 0, 1.0), (90, 0, 20))
    k = L.Piece("Coop_Bottles_01", atlas).add("Bottle1", (-0.5, 0, 0)).add("Bottle2", (0.42, 0.1, 0), (0, 0, 80)).add("Bottle1", (-0.1, -0.86, 0), (0, 0, 160))
    yield k.add("Bottle2", (1.0, -2.2, 0.44), (90, 0, 74))
    k = L.Piece("Coop_Sofa_01", atlas).add("SofaBody").add("SofaSeat", (-1.45, 0, 1.2)).add("SofaSeat", (1.7, -0.9, 0.62), (-32, 6, 9))
    yield k
    yield L.Piece("Coop_Fridge_01", atlas).add("Fridge")
    yield L.Piece("Coop_Engine_01", atlas).add("Engine").add("PitBoard", (0, -0.6, 0.06)).add("PitBoard", (0, 0.5, 0.06), (0, 0, 4))
    yield L.Piece("Coop_Bench_01", atlas).add("CoopBench")
    yield L.Piece("Coop_Rack_01", atlas).add("CoopRack")
    yield L.Piece("Coop_Post_01", atlas).add("GatePost")
    yield L.Piece("Coop_WallHole_01", atlas).add("WallHole").add("WallFoot", (-7.1, 0.18, 0), (0, 0, 90))
    k = L.Piece("Coop_WallDown_01", atlas).add("DiamondWall", (0, 0.4, 0.95), (95.5, 1, 3)).add("WallFoot", (-7.1, 0.18, 0), (0, 0, 90))
    yield k


SHARED = ["PitFloor", "Pit", "PitEdge", "PitBoard"]
group("Coop_Tin", [*(f"TinFront{i + 1}" for i in range(5)), "TinSide1", "TinSide2", "TinBack", "TinRoof1", "TinRoof2"], tins)
group("Coop_TinOpen", ["TinFrame", "TinSide1", "TinBack", "TinRoof1", "TinLeaf1", "TinLeaf2", *SHARED], tins_open)
group("Coop_Work", ["WorkFront1", "WorkFront2", "WorkFrontStop", *(f"WorkDoor{i + 1}" for i in range(4)), "WorkLining", "WorkLeaf1", "WorkLeaf2", "WorkJamb", "HeadBeam", "Apron"], works)
group("Coop_WorkBody", ["WorkSide", "WorkBack", "WorkPlaster1", "WorkPlaster2", *SHARED], works_body)
group("Coop_Burn", ["BurnFront1", "BurnFront2", "BurnFront3", "BurnHead", "BurnLeaf1", "BurnLeaf2", "BurnBeam1", "BurnBeam2", "BurnSlab1", "BurnSlab2", *(f"BurnRod{i + 1}" for i in range(4)), "BurnPlaster1", "BurnPlaster2", "BurnBack", "BurnHeap1", "BurnHeap2", "BurnSheet", "BurnSprings", "BurnFloor", "Jamb", "Apron", "Pit", "PitEdge", "PitBoard"], burns)
group("Coop_Yard", ["Ladder", "LadderTall", "CoopTyre", "Drum", "DrumFuel", "Bottle1", "Bottle2", "SofaBody", "SofaSeat", "Fridge", "Engine", "CoopBench", "CoopRack", "WallHole", "DiamondWall", "WallFoot", "GatePost", "PitBoard"], about)

ROW = []
for c in range(5):
    ROW += [("Coop_Tin", f"Tin_Shut_0{c + 1}", (c * CELL, 0, 0), 0)]
ROW += [("Coop_TinOpen", "Tin_Open_01", (5 * CELL, 0, 0), 0), ("Coop_TinOpen", "Tin_Leaf_01", (5 * CELL - OW, 0, 0), -110), ("Coop_TinOpen", "Tin_Leaf_02", (5 * CELL + OW, 0, 0), 100)]
SCENES["tin_row"] = (ROW, (-8, -26, 7), (26, 2, 4), 28)
SCENES["tin_above"] = (ROW, (-6, -20, 24), (26, 10, 4), 30)
WORK = []
for c in range(4):
    x = c * CELL
    WORK += [("Coop_Work", f"Work_Front_0{c % 2 + 1}", (x, 0, 0), 0), ("Garage_Shell", f"Garage_Roof_0{c % 3 + 1}", (x, 0, WTOP - TOP), 0)]
    WORK += [("Coop_Work", f"Work_Door_0{c + 1}", (x, 0, 0), 0)] if c != 2 else [("Coop_WorkBody", "Work_Inside_01", (x, 0, 0), 0)]
WORK += [("Coop_WorkBody", "Work_Side_01", (0, 0, 0), 0), ("Coop_Yard", "Coop_Bench_01", (2 * CELL + 3.4, 12, 0.1), 90), ("Coop_Yard", "Coop_Rack_01", (2 * CELL - 4.1, 14, 0.1), -90)]
SCENES["work_row"] = (WORK, (-8, -28, 7), (16, 2, 5.5), 30)
BURN = []
for c in range(3):
    x = c * CELL
    BURN += [("Coop_Burn", f"Burn_Front_0{c + 1}", (x, 0, 0), 0), ("Coop_Burn", f"Burn_Roof_0{c + 1}", (x, 0, 0), 0), ("Coop_Burn", f"Burn_Inside_0{c % 2 + 1}", (x, 0, 0), 0)]
BURN += [("Coop_Burn", "Burn_Leaf_01", (-4.32, 0.3, 0), -100), ("Coop_Burn", "Burn_Leaf_02", (CELL + 4.32, 0.3, 0), 70), ("Coop_Burn", "Burn_Leaf_01", (2 * CELL - 4.32, 0.3, 0), -130), ("Garage_Ends", "Garage_Side_01", (0, 0, 0), 0)]
SCENES["burn_row"] = (BURN, (-6, -26, 7), (12, 2, 4.5), 30)
SCENES["burn_above"] = (BURN, (-4, -14, 26), (12, 11, 3), 30)
YARD = [("Coop_Yard", n, (x, y, 0), t) for n, x, y, t in (("Coop_Ladder_01", 0, 0, 0), ("Coop_Tyres_01", 5, 0, 0), ("Coop_Drum_01", 9.5, -2, 0), ("Coop_Drum_02", 12.5, -3, 0), ("Coop_Bottles_01", 16, -2, 0), ("Coop_Sofa_01", 22, -1, 8), ("Coop_Fridge_01", 28, 0, -12), ("Coop_Engine_01", 32, -1, 35), ("Coop_Bench_01", 38, 0, 0), ("Coop_Rack_01", 45, 0, 0))]
SCENES["coop_yard"] = (YARD, (20, -34, 9), (22, 0, 3), 26)
SCENES["coop_wall"] = ([("Coop_Yard", "Coop_WallHole_01", (0, 0, 0), 0), ("Coop_Yard", "Coop_WallDown_01", (15.1, 0, 0), 0), ("Garage_Gate", "Gate_Wall_01", (-15.1, 0, 0), 0), ("Coop_Yard", "Coop_Post_01", (26, 0, 0), 0)], (0, -36, 7), (3, 0, 4), 28)

if __name__ == "__main__":
    main()
