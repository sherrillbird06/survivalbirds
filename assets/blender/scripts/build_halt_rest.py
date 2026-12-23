"""The second half of the train halt kit (O0), sculpted the same way as build_halt.py: the low platform, the steps up
to a car's doors, the plank crossing, the brick ticket office, two more shelters and the painted way marks.

    blender -b --factory-startup --python assets/blender/scripts/build_halt_rest.py -- parts [name ...]
    blender -b --factory-startup --python assets/blender/scripts/build_halt_rest.py -- pieces [group ...]
    blender -b --factory-startup --python assets/blender/scripts/build_halt_rest.py -- marks

Measured from the photos in docs/references/zones/kit (1 stud = 0.28 m):
  what                      photo                        read                    built, studs
  low deck over rail head   GOST 9238                    200 mm                  0.70
  steps at a car's door     SHEET: EXTRACTION BY TRAIN   5 risers from deck      5 x 0.68, 0.9 going
  crossing                  crossing_rostokino           about 1.4 m, planks     5.00 long, planks 0.58,
                                                         along the rails         white ends 0.42
  hut                       halt_133km, door as 2.0 m    2.9 x 2.3 m, 2.4 m wall 10.18 x 8.33, wall 8.31
  brick                     GOST 379                     250 x 120 x 65 mm       0.893 x 0.429 x 0.232
  roof sheets               window_kryazhevoye, GOST     1,750 x 980 mm, 7 waves 6.25 x 3.50
  painted box, roof edge    bus_stop_sevsk               roof 1/12 of the height 0.62 over 7.5
  tiled front, wings        bus_stop_tokarivka           wing foot 0.7 of height 5.0 over 7.6
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
import brick_lib as B
import build_halt as H
import numpy as np
import part_lib as L
from brick_lib import COURSE, GROUT, JOINT, PITCH, RENDER, Brickwork, Face, Tiling, span
from build_halt import RUST, bar, bolts, concrete, edge_of, foot_moss, part, plank, runs, several, splits, spots, steel, timber, wood_paint, wood_relief
from part_lib import Part, box, extrude, soft, step, tube, wander

E, S = L.E, L.S
GROUPS, BUILD = {}, {}
LOW = H.RAIL_HEAD + 0.7


def low_down(co, reach=0.6):
    return np.exp(-np.clip(co[:, 2], 0, None) / reach)


# --- The low platform: the high one's slab cut to 8 studs, on foundation blocks ---------------------------------


def deep_y(co):
    """Points of the 8-stud slab as the 12-stud one's: the edge people stand at is the same, the back is drawn in."""
    y = co[:, 1]
    return np.stack([co[:, 0], np.where(y > -3, -3 + (y + 3) * 1.8, y), co[:, 2]], axis=1)


def low_slab(bm):
    extrude(bm, [(-6, 0.25), (2, 0.25), (2, 0.66), (1.96, 0.7), (-5.94, 0.7), (-6, 0.62)], -2.46, 2.46)


def low_dirt(seed):
    def base(bm, cell):
        along, across = (20, 4) if cell is None else (280, 10)
        y, x = (a.ravel() for a in np.meshgrid(np.linspace(-4.8, 1.85, along), np.linspace(2.41, 2.59, across), indexing="ij"))
        at = np.stack([x, y, 0 * x], axis=1)
        z = 0.625 - 0.09 * ((x - 2.5) / 0.09) ** 4 + 0.07 * soft(at, 0.9, seed + 61, 3) + 0.03 * soft(at, 4.0, seed + 67, 2)
        verts = [bm.verts.new(p) for p in np.stack([x, y, z], axis=1).tolist()]
        for i in range(along - 1):
            for j in range(across - 1):
                k = i * across + j
                bm.faces.new([verts[k], verts[k + 1], verts[k + across + 1], verts[k + across]])

    return base


LOW_SLABS = {
    1: dict(cuts=[((1.6, -6.05, 0.76), (0.8, 0.34, 0.32)), ((-2.5, 2.0, 0.6), (0.5, 0.4, 0.4))], lost=[(-1.2, 0.8, 1.1, 1.3)], patch=None, groove=((-2.4, -2.2, 0.7), (1.4, 2.0, 0.7)),
            steel=[bar([(1.0, -5.9, 0.44), (2.3, -5.9, 0.44)])]),
    2: dict(cuts=[((-0.7, -6.08, 0.77), (0.5, 0.22, 0.24))], lost=[(2.1, -1.8, 0.8, 1.5), (-1.9, 3.8, 0.6, 1.2)], patch=(-2.0, -2.6, 0.2, 0.4), groove=((0.6, -5.9, 0.7), (1.6, 1.9, 0.7)), steel=[]),
    3: dict(cuts=[((2.5, -6.0, 0.74), (0.7, 0.4, 0.4)), ((0.3, 2.05, 0.7), (0.9, 0.3, 0.3))], lost=[(0.2, 2.0, 1.5, 1.8)], patch=None, groove=((-2.4, -3.9, 0.7), (2.4, -1.6, 0.7)),
            steel=[bar([(1.7, -5.88, 0.42), (2.6, -5.9, 0.40)]), bar([(2.3, -6.1, 0.46), (2.3, -5.3, 0.46)])]),
    4: dict(cuts=[((-2.0, -6.06, 0.76), (0.4, 0.24, 0.26)), ((2.45, 1.6, 0.7), (0.3, 0.6, 0.3))], lost=[(-2.3, -2.0, 0.6, 1.1), (1.0, 4.4, 0.8, 0.8)], patch=None, groove=((-0.4, 2.0, 0.7), (-1.6, -4.4, 0.7)), steel=[]),
    # behind the front row, to stand a shelter on: nothing is painted here
    5: dict(cuts=[((2.0, -6.05, 0.74), (0.6, 0.24, 0.26)), ((-2.48, 0.6, 0.7), (0.26, 0.7, 0.24))], lost=[(-0.6, 3.4, 1.6, 1.2)], patch=None, groove=((2.4, -3.4, 0.7), (-0.6, 2.0, 0.7)), steel=[]),
    6: dict(cuts=[((-1.4, 2.05, 0.72), (0.8, 0.24, 0.26))], lost=[(1.4, -2.6, 0.9, 1.3), (-2.2, 4.8, 0.7, 0.8)], patch=(0.2, 1.0, 2.0, 3.6), groove=((-2.4, -4.6, 0.7), (-0.9, 0.2, 0.7)), steel=[]),
}


def bare(paint):
    return lambda co, n: {**paint(co, n), "one": 0 * co[:, 0], "two": 0 * co[:, 0]}


for i, s in LOW_SLABS.items():
    seed = i + 40
    over = lambda f: lambda co, *a: f(deep_y(co), *a)  # noqa: E731
    eyes = [(-1.7, 0.9), (1.7, 0.9)]
    part(f"LowSlab{i}", concrete(one="#A39D8E", two="#A19A86", coat3="#33322E", topping=True), low_slab, tris=1500, voxel=0.036, arris=0.035,
         cuts=s["cuts"] + [((x, y, 0.76), (0.27, 0.22, 0.17)) for x, y in eyes], grooves=[([(-2.5, -4.9, 0.7), (2.5, -4.9, 0.7)], 0.035, 0.05), (wander(*s["groove"], seed), 0.022, 0.07)],
         warp=lambda co, i=i: co - np.stack([0 * co[:, 0]] * 2 + [0.04 * np.exp(-((co[:, 1] + i) / 2.0) ** 2) * (co[:, 2] > 0.5)], axis=1),
         deep=over(H.slab_deep(seed, s["lost"])), deck=over(H.slab_deck(seed, s["lost"], s["patch"])), relief=over(H.slab_relief(seed, s["lost"])),
         paint=over(bare(H.slab_paint(seed, s["lost"])) if i > 4 else H.slab_paint(seed, s["lost"])), moss=over(H.slab_moss), texels=104, hidden={4: 0.25, 0: 0.5, 1: 0.35},
         extras=[(several(*[H.loop(x, y) for x, y in eyes], *s["steel"]), RUST), (low_dirt(i + 9), H.dirt)])


def block(bm):
    """A foundation block, 1.4 m long, with the grouting slot cast in each end."""
    box(bm, (-2.47, -0.42, -0.45), (2.47, 0.42, 1.145))


for i, (cuts, crack) in enumerate((
    ([((-2.3, -0.44, 1.05), (0.6, 0.2, 0.35)), ((2.47, 0, 0.3), (0.10, 0.16, 1.2))], ((0.6, -0.42, 1.14), (0.2, -0.42, -0.4))),
    ([((1.2, -0.46, 0.1), (0.9, 0.16, 0.3)), ((-2.47, 0, 0.3), (0.10, 0.16, 1.2)), ((2.4, -0.4, 1.1), (0.3, 0.2, 0.3))], ((-1.4, -0.42, 1.14), (-1.0, -0.42, 0.2))),
    ([((0.0, -0.45, 1.12), (0.7, 0.14, 0.16)), ((2.47, 0, 0.3), (0.10, 0.16, 1.2))], ((1.7, -0.42, 1.14), (2.4, -0.42, 0.1))),
)):
    part(f"LowBlock{i + 1}", concrete(tint="#857E70"), block, tris=330, voxel=0.034, arris=0.05, cuts=cuts, grooves=[(wander(*crack, i + 3, 0.07), 0.02, 0.05)], texels=104, hidden={3: 0.3, 4: 0.1, 5: 0.2},
         paint=lambda co, n: dict(damp=np.clip(runs(co, n) + 0.85 * low_down(co, 0.4) + 0.4 * step(0.9, 1.1, co[:, 2]), 0, 1), rust=0), moss=foot_moss)

part("LowRamp", concrete(tint="#8A8172"), lambda bm: extrude(bm, [(0, -0.4), (6.5, -0.4), (6.5, 0.06), (6.4, 0.10), (0.06, LOW - 0.01), (0, LOW - 0.05)], -3.98, 3.98, axis="y"),
     tris=1700, voxel=0.042, arris=0.05, texels=104, hidden={4: 0.1, 0: 0.2}, cuts=[((6.5, -2.2, 0.1), (0.7, 0.9, 0.22)), ((2.6, 4.0, 1.0), (0.9, 0.3, 0.3)), ((4.6, -4.0, 0.4), (0.7, 0.35, 0.3)), ((0.1, 1.4, 1.6), (0.25, 0.8, 0.12))],
     grooves=[([(x, -3.7, LOW - x * 0.234), (x, 3.7, LOW - x * 0.234)], 0.05, 0.05) for x in np.arange(0.7, 6.1, 0.6)] + [(wander((1.0, -3.9, 1.37), (5.0, 3.9, 0.43), 4, 0.2, 22), 0.026, 0.08)],
     paint=lambda co, n: dict(damp=np.clip(runs(co, n) + 0.6 * step(2.6, 3.9, np.abs(co[:, 1])) + 0.5 * low_down(co, 0.3), 0, 1), soot=0.35 * (n[:, 2] > 0.5)),
     moss=lambda co, n: np.clip(n[:, 2], 0, 1) * 0.55 * step(2.4, 3.9, np.abs(co[:, 1])) + 0.5 * low_down(co, 0.25) * step(1.0, 3.0, np.abs(co[:, 1])))


def low_platform(atlas):
    for name, slabs, blocks in (("Halt_Low_01", (1, 3, 2, 4), (1, 2, 3, 1)), ("Halt_Low_02", (2, 4, 3, 1), (3, 1, 2, 3)), ("Halt_Low_03", (4, 2, 1, 3), (2, 3, 1, 2)), ("Halt_LowBack_01", (5, 6, 6, 5), (3, 2, 1, 3))):
        rng = np.random.default_rng(ord(name[-1]) + len(name))
        k = L.Piece(name, atlas)
        for i in range(4):
            x = -7.5 + 5 * i
            sunk = (0, -0.03, -0.012, -0.022)[(i + slabs[0]) % 4]
            k.add(f"LowSlab{slabs[i]}", (x, 2, LOW - 0.7 + sunk), (rng.normal(0, 0.12), 0, 0))
            k.add(f"LowBlock{blocks[i]}", (x + rng.normal(0, 0.01), -3.42, 0.02 + rng.normal(0, 0.006)), (0, 0, rng.normal(0, 0.25)))
            k.add(f"LowBlock{blocks[-1 - i]}", (x + rng.normal(0, 0.01), 3.42, 0.02), (0, 0, 180 + rng.normal(0, 0.25)))
        yield k
    yield L.Piece("Halt_LowRamp_01", atlas).add("LowRamp")
    yield door_steps(atlas)
    for name, seed in (("Halt_Crossing_01", 3), ("Halt_Crossing_02", 8)):
        yield crossing(atlas, name, seed)


# --- Steps to a car's door: a frame of welded angle iron, planks on it ------------------------------------------------------

STEP_RISE, STEP_DEEP, STEPS = 0.68, 0.9, 4


def angle(bm, a, b, cell, flip=1):
    """A length of 50 mm angle iron from a to b, both along one axis."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    k = int(np.argmax(np.abs(b - a)))
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    one, two = [i for i in range(3) if i != k]
    for wide, thin in ((one, two), (two, one)):
        l, h = lo.copy(), hi.copy()
        h[wide] += 0.18
        h[thin] += 0.03
        if wide == two:  # the second leg starts where the first ends, a hair short: no two faces share a plane
            l[two] += 0.03
            l[k] += 0.004
            h[k] -= 0.004
        if flip < 0:
            l[one], h[one] = 2 * lo[one] - h[one], 2 * lo[one] - l[one]
        box(bm, tuple(l), tuple(h), 0.0, cell)


def step_frame(bm, cell):
    for x, side in ((-2.35, 1), (2.35, -1)):
        for i in range(STEPS):
            y0, z = (STEPS - 1 - i) * STEP_DEEP, STEP_RISE * (i + 1) - 0.15
            angle(bm, (x, y0 + 0.02, z - 0.18), (x, y0 + STEP_DEEP - 0.02, z - 0.18), cell, side)
            angle(bm, (x + side * 0.032, y0 + STEP_DEEP - 0.20, 0.0), (x + side * 0.032, y0 + STEP_DEEP - 0.20, z - 0.19), cell, side)
        angle(bm, (x + side * 0.06, 0.03, 0.0), (x + side * 0.06, 0.03, STEP_RISE * STEPS - 0.34), cell, side)
        box(bm, (x - 0.02, 0.05, 0.22), (x + 0.02, STEPS * STEP_DEEP - 0.1, 0.36), 0.0, cell)
    for y, z in ((0.10, 0.5), (0.10, 2.2), (2.85, 0.42)):
        box(bm, (-2.33, y, z), (2.33, y + 0.03, z + 0.16), 0.0, cell)
    tube(bm, [(2.52, 3.35, 0.0), (2.52, 3.35, 3.4), (2.52, 3.1, 3.75), (2.52, 0.45, 5.72), (2.52, 0.15, 5.6), (2.52, 0.12, 5.2), (2.52, 0.12, 0.4)], 0.062, 12 if cell else 6, 2)
    tube(bm, [(2.52, 3.35, 1.9), (2.55, 1.7, 3.05), (2.52, 0.12, 4.1)], 0.045, 10 if cell else 5, 1)


part("StepFrame", steel(paint="#6B6F66", grain=1.1), step_frame, voxel=None, cell=0.05, texels=104, relief=lambda co, n: 0.004 * soft(co, 7, 3, 3) - 0.006 * step(0.1, 0.6, soft(co, 5.0, 2, 3)),
     paint=lambda co, n: dict(one=0.72 + 0.2 * soft(co, 1.1, 4, 3) - 0.7 * low_down(co, 0.5) - 0.35 * step(4.6, 5.6, co[:, 2]), rust=0.3 * low_down(co, 0.6) + 0.12, soot=0.2))
for i in range(3):
    part(f"StepPlank{i + 1}", timber(tint=("#7F7568", "#776D5F", "#867B6C")[i]), plank(5.0, 0.43, 0.15), tris=260, voxel=0.022, arris=0.035, texels=104,
         cuts=[[((-1.0, -0.22, 0.08), (0.7, 0.09, 0.08))], [((2.5, 0.2, 0.05), (0.4, 0.14, 0.16))], [((0.6, -0.22, 0.08), (0.9, 0.08, 0.07)), ((-2.5, -0.2, 0.0), (0.25, 0.12, 0.2))]][i],
         warp=lambda co, i=i: co + np.stack([0 * co[:, 0], 0 * co[:, 0], (0.02, -0.03, 0.016)[i] * np.cos(co[:, 0] * 0.6) - 0.03 * np.exp(-((co[:, 0] / 1.4) ** 2)) * (co[:, 2] > 0.03)], axis=1),
         grooves=splits(5.0, 0.2, 0.075, i + 31), relief=wood_relief(i + 31, 0.018), paint=wood_paint(5.0, 0, 0.12, [(-2.25, 0), (2.25, 0)]),
         extras=[(bolts([(-2.25, 0.02, 0.07), (2.25, -0.02, 0.07)], 0.05, 0.03), RUST)])


def door_steps(atlas):
    k = L.Piece("Halt_DoorSteps_01", atlas).add("StepFrame")
    rng = np.random.default_rng(12)
    for i in range(STEPS):
        for j in range(2):
            y = (STEPS - 1 - i) * STEP_DEEP + 0.23 + 0.45 * j
            k.add(f"StepPlank{(i * 2 + j * 2 + i // 2) % 3 + 1}", (rng.normal(0, 0.03), y, STEP_RISE * (i + 1) - 0.075), (rng.normal(0, 0.6), rng.normal(0, 0.25), 180 * ((i + j) % 2) + rng.normal(0, 0.4)))
    return k


# --- The crossing: planks laid along the rails, whitened at both ends ----------------------------------------------------------

TIE_TOP = 0.36


def crossing_paint(seed):
    wood = wood_paint(5.0, 0, 0.18)

    def paint(co, n):
        out = wood(co, n)
        white = np.clip(0.5 + (np.abs(co[:, 0]) - 2.08 + 0.03 * soft(co, 3.0, seed, 3)) * 16, 0, 1) * (n[:, 2] > -0.3)
        out["one"] = white * (0.66 + 0.4 * soft(co, 1.2, seed + 5, 3))
        out["soot"] = 0.55 * (n[:, 2] > 0.5) * np.exp(-((co[:, 0] / 1.5) ** 2))
        return out

    return paint


for i in range(4):
    part(f"CrossPlank{i + 1}", timber(paint="#AFA997", tint=("#6B6357", "#5F574B", "#736A5D", "#665D50")[i], dark="#38322B", tar=0.45), plank(5.0, 0.57, 0.30), tris=360, voxel=0.026, arris=0.05, texels=104,
         cuts=[[((0.8, -0.3, 0.15), (0.8, 0.10, 0.12))], [((-2.5, 0.22, 0.1), (0.5, 0.2, 0.22)), ((1.4, 0.3, 0.15), (0.6, 0.09, 0.10))], [((2.5, -0.1, 0.16), (0.3, 0.3, 0.12))], [((-0.4, 0.3, 0.16), (1.1, 0.12, 0.13)), ((2.5, 0.28, 0), (0.3, 0.14, 0.3))]][i],
         warp=lambda co, i=i: co + np.stack([0 * co[:, 0], 0.02 * np.sin(co[:, 0] * 0.7 + i), 0.018 * np.sin(co[:, 0] * 1.1 + 2 * i) - 0.05 * np.exp(-((co[:, 0] / 1.5) ** 2)) * (co[:, 2] > 0.05)], axis=1),
         grooves=splits(5.0, 0.26, 0.15, i + 51, 3), relief=wood_relief(i + 51, 0.030), paint=crossing_paint(i), moss=lambda co, n: 0.42 * step(0.18, 0.28, np.abs(co[:, 1])) * step(1.2, 2.3, np.abs(co[:, 0])),
         extras=[(bolts([(-1.7, 0.05, 0.13), (1.7, -0.05, 0.13)], 0.06, 0.03), RUST)])
part("Bearer", timber(tint="#5F574B", dark="#332D27", tar=0.4), plank(4.9, 0.42, 0.26), tris=200, voxel=0.028, arris=0.04, texels=80, relief=wood_relief(61), paint=wood_paint(4.9, 0, 0.4), grooves=splits(4.9, 0.2, 0.13, 61))


def crossing(atlas, name, seed):
    """Level with the rails between them, sloping to the ground outside. The gap for the wheels' flanges stays open."""
    rng = np.random.default_rng(seed)
    k = L.Piece(name, atlas)
    order = rng.permutation(8) % 4 + 1
    lay = lambda n, y, z, lean: k.add(f"CrossPlank{n}", (rng.normal(0, 0.05), y, z), (lean + rng.normal(0, 0.5), rng.normal(0, 0.2), 180 * int(rng.integers(2)) + rng.normal(0, 0.3)))  # noqa: E731
    for j in range(8):
        lay(order[j], -2.05 + j * 0.586, H.RAIL_HEAD - 0.18 - (0.03 if j in (0, 7) else 0), 0)
    for x in (-1.7, 1.7):
        k.add("Bearer", (x, 0, TIE_TOP + 0.09), (0, 0, 90))
    slope = math.degrees(math.atan2(0.62, 2.9))
    for side in (-1, 1):
        for j in range(5):
            if name.endswith("2") and side == 1 and j == 3:
                continue  # one has gone for firewood
            y = 3.32 + j * 0.60
            z = H.RAIL_HEAD - 0.19 - (y - 3.0) * 0.214
            turned = int(rng.integers(2))
            lean = -side * slope * (-1 if turned else 1)
            k.add(f"CrossPlank{(order[j] + side) % 4 + 1}", (rng.normal(0, 0.06), side * y, z), (lean, rng.normal(0, 0.2), 180 * turned + rng.normal(0, 0.4)))
        for x in (-1.7, 1.7):
            k.add("Bearer", (x, side * 5.2, 0.12), (0, side * slope, 90), None, lambda c, side=side: side * c[:, 1] < 3.05)
    return k


GROUPS["Halt_Low"] = [f"LowSlab{i}" for i in LOW_SLABS] + ["LowBlock1", "LowBlock2", "LowBlock3", "LowRamp", "StepFrame", "StepPlank1", "StepPlank2", "StepPlank3", "CrossPlank1", "CrossPlank2", "CrossPlank3", "CrossPlank4", "Bearer"]
BUILD["Halt_Low"] = low_platform

# --- Roof sheets: asbestos cement, seven waves ---------------------------------------------------------------------------------

SHEET_LONG, SHEET_WIDE, WAVE = 6.25, 3.5, 0.5
LAP = SHEET_WIDE - WAVE  # sheets overlap by a wave, every other one on top


def sheet(seed, bites):
    """Corrugated along x, its long way in y. bites = [(x, which end, half width, how deep)]"""

    def base(bm, cell):
        across, along = (int(SHEET_WIDE / WAVE * 14) + 1, 150) if cell else (int(SHEET_WIDE / WAVE * 6) + 1, 5)
        x = np.linspace(-SHEET_WIDE / 2, SHEET_WIDE / 2, across)
        low, high = np.full(across, -SHEET_LONG / 2), np.full(across, SHEET_LONG / 2)
        at = np.stack([x, 0 * x, 0 * x], axis=1)
        for bx, end, half, deep in bites:
            cut = deep * np.clip(1 - np.abs(x - bx) / half, 0, 1) ** 0.6 * (1 + 0.5 * soft(at, 2.0, seed, 2))
            low, high = (low + cut, high) if end < 0 else (low, high - cut)
        rows = []
        for side in (0.022, -0.022):
            for t in np.linspace(0, 1, along):
                y = low + (high - low) * t
                co = np.stack([x, y, 0 * x], axis=1)
                z = 0.071 * np.cos(math.tau * x / WAVE) + side + 0.03 * soft(co, 0.25, seed + 3, 2) - 0.03 * np.sin(math.pi * t)
                rows.append([bm.verts.new((a, b, c)) for a, b, c in zip(x, y, z)])
        top, under = rows[:along], rows[along:]
        for sheet_, flip in ((top, False), (under, True)):
            for a, b in zip(sheet_, sheet_[1:]):
                for i in range(across - 1):
                    f = [a[i], a[i + 1], b[i + 1], b[i]]
                    bm.faces.new(f[::-1] if flip else f)
        rim = lambda a, b: [bm.faces.new((p, q, s, r)) for p, q, r, s in zip(a, a[1:], b, b[1:])]  # noqa: E731
        rim(under[0], top[0])
        rim(top[-1], under[-1])
        rim([r[0] for r in top], [r[0] for r in under])
        rim([r[-1] for r in under], [r[-1] for r in top])

    return base


def sheet_paint_(seed):
    def paint(co, n):
        up = n[:, 2] > 0
        valley = step(0.02, -0.05, co[:, 2]) * up
        return dict(damp=np.clip(0.55 * valley + 0.35 * step(1.0, -3.0, co[:, 1]) + 0.3 * soft(co, 0.7, seed, 4) + 0.3 * ~up, 0, 1), soot=np.clip(0.35 * valley + 0.4 * ~up, 0, 1), rust=0)

    return paint


NAILS = [(x, y) for y in (-2.45, 0.1, 2.5) for x in (-1.0, 0.5)]
for i, bites in enumerate(([(-1.6, -1, 0.7, 0.45)], [(1.5, -1, 0.5, 0.8), (0.2, 1, 0.5, 0.15)], [(-0.4, -1, 1.0, 0.25), (1.75, 1, 0.4, 0.4)])):
    crack = [wander((-0.9, -3.0, 0.07), (-0.3, 1.0, 0.07), 2, 0.1), wander((1.7, -2.2, 0.0), (0.4, -3.1, 0.05), 3, 0.08), wander((0.6, 3.1, 0.07), (1.1, -0.6, 0.07), 4, 0.1)][i]
    part(f"Slate{i + 1}", concrete(tint=("#8C897D", "#848176", "#93907F")[i], lumps=0.35), sheet(i + 5, bites), voxel=None, texels=96, hidden={4: 0.5}, grooves=[(crack, 0.02, 0.03)], paint=sheet_paint_(i + 2),
         relief=lambda co, n, i=i: 0.006 * soft(co, 9, i, 3), moss=lambda co, n, i=i: np.clip(n[:, 2], 0, 1) * (0.50 * step(0.03, -0.05, co[:, 2]) + 0.30 * step(-1.5, -3.1, co[:, 1]) + 0.35 * soft(co, 0.8, i + 9, 3)),
         extras=[(bolts([(x, y, 0.078 - 0.03 * math.sin(math.pi * (y / SHEET_LONG + 0.5))) for x, y in NAILS], 0.05, 0.035), RUST)])

# --- The ticket office -----------------------------------------------------------------------------------------------------------------

WIDE, DEEP, TALL = span(11), span(9), 31
WALL = TALL * COURSE
PLINTH = 0.35
PITCHED = math.atan2(9.6 * COURSE, WIDE / 2)  # the gable is 9.6 courses high
DOOR = (1 * PITCH - JOINT, 4 * PITCH, 0, 27)
WINDOW = (6 * PITCH - JOINT, 9 * PITCH, 12, 23)
W2, D2 = WIDE / 2, DEEP / 2


def slope(z):
    """Where the roof's line cuts the gable at a height."""
    run = np.clip((z - WALL) / math.tan(PITCHED), 0, W2 - 0.02)
    return run, WIDE - run


GABLE = dict(courses=10, ends="vv", first=TALL, clip=slope, turn=1)
KASSA = [
    Face((-W2, -D2), (W2, -D2), TALL, openings=[DOOR, WINDOW]),
    Face((W2, -D2), (W2, D2), TALL, turn=1),
    Face((W2, D2), (-W2, D2), TALL),
    Face((-W2, D2), (-W2, -D2), TALL, turn=1),
    Face((-W2, -D2), (W2, -D2), **GABLE),
    Face((W2, D2), (-W2, D2), **GABLE),
]


def kassa_marks(co, n):
    x, y, z = co.T
    sill = WINDOW[2] * COURSE
    under = np.exp(-(((x - (WINDOW[0] + WINDOW[1]) / 2 + W2) / 1.5) ** 2)) * step(sill + 0.1, sill - 0.2, z) * np.exp(-np.clip(sill - z, 0, None) / 1.6) * (n[:, 1] < -0.3)
    leak = np.exp(-(((y - 1.9) / 0.9) ** 2)) * (n[:, 0] < -0.3) * step(1.0, 8.0, z)  # the eave let go here
    damp = 0.95 * low_down(co, 0.9) + 0.65 * under + 0.75 * leak + 0.30 * step(WALL - 1.0, WALL + 0.4, z) + 0.3 * runs(co, n) + 0.25 * np.clip(n[:, 1], 0, 1)
    hinge = spots(co, [(DOOR[0] - W2 + 0.05, -D2, 1.6), (DOOR[0] - W2 + 0.05, -D2, 5.9), (WINDOW[0] - W2, -D2, 3.4), (WINDOW[1] - W2, -D2, 3.4)], 1.6)
    return dict(damp=np.clip(damp, 0, 1), rust=hinge, soot=np.clip(0.55 * low_down(co, 0.45) + 0.22 * step(-0.1, 0.5, soft(co, 0.35, 5, 3)), 0, 1), four=0)


def sign():
    return H.picture("Kassa", [("КАССА", 0.12, 1.0, 0.98)], 3.6, 1.2)


MIDDLE = (WINDOW[0] + WINDOW[1]) / 2 - W2
H.PARTS["KassaWalls"] = Brickwork("KassaWalls", lambda name, seed: B.brick(picture=(sign(), (MIDDLE - 1.8, 6.90), (MIDDLE + 1.8, 8.10)))(name, seed), KASSA, kassa_marks, seed=77, spalls=0.035,
                                  lost=[(np.array((-W2, -D2, 0.4)), 1.0), (np.array((W2, D2, 3.5)), 0.9), (np.array((WINDOW[1] - W2, -D2, 3.0)), 0.6), (np.array((-W2, 1.9, 6.5)), 1.3)], texels=104,
                                  deck=lambda co, n: ((n[:, 1] < -0.4).astype(float), 0 * co[:, 0], 0 * co[:, 0], 0 * co[:, 0]),
                                  moss=lambda co, n: 0.55 * low_down(co, 0.5) * (0.5 + 0.5 * np.clip(n[:, 1], 0, 1)) + 0.22 * np.clip(n[:, 1], 0, 1) * step(0.0, 0.4, soft(co, 0.5, 3, 3)))


def plinth(bm):
    x, y = W2 + 0.16, D2 + 0.16
    for lo, hi in (((-x, -y), (x, -y + 0.6)), ((-x, y - 0.6), (x, y)), ((-x, -y), (-x + 0.6, y)), ((x - 0.6, -y), (x, y))):
        box(bm, (*lo, -0.8), (*hi, PLINTH))


part("KassaPlinth", concrete(tint="#847D6F"), plinth, tris=1500, voxel=0.045, arris=0.06, texels=90, hidden={4: 0.1}, cuts=[((-W2, -D2 - 0.16, 0.3), (1.0, 0.25, 0.3)), ((W2 + 0.16, 1.0, 0.35), (0.2, 1.2, 0.2)), ((2.6, -D2 - 0.16, 0.36), (0.8, 0.2, 0.16))],
     grooves=[(wander((1.2, -D2 - 0.16, 0.35), (0.7, -D2 - 0.16, -0.6), 5, 0.06), 0.02, 0.06)], paint=lambda co, n: dict(damp=np.clip(0.6 + runs(co, n), 0, 1), soot=0.35), moss=lambda co, n: 0.35 + 0.35 * np.clip(n[:, 2], 0, 1))
part("Lintel", concrete(tint="#8C8577", lumps=0.6), lambda bm: box(bm, (-1.88, -0.025, 0.012), (1.88, 0.42, 2 * COURSE - 0.012)), tris=420, voxel=0.026, arris=0.04, texels=104, hidden={3: 0.2, 5: 0.2},
     cuts=[((0.7, -0.05, 0.0), (0.6, 0.12, 0.12)), ((-1.88, -0.03, 0.5), (0.25, 0.1, 0.16))], paint=lambda co, n: dict(damp=runs(co, n), rust=spots(co, [(0.6, -0.03, 0.1)], 0.4)), extras=[(bar([(0.2, 0.03, 0.05), (1.15, 0.03, 0.05)], 0.025), RUST)])
part("Ledge", concrete(tint="#8F887A", lumps=0.5), lambda bm: extrude(bm, [(-0.62, -0.02), (0.40, 0.0), (0.40, 0.18), (-0.56, 0.15), (-0.62, 0.10)], -1.62, 1.62), tris=420, voxel=0.024, arris=0.04, texels=104, hidden={3: 0.2},
     cuts=[((-1.6, -0.6, 0.1), (0.3, 0.2, 0.2)), ((0.9, -0.64, 0.14), (0.35, 0.09, 0.08))], paint=lambda co, n: dict(damp=np.clip(runs(co, n) + 0.3 * (n[:, 2] > 0.5), 0, 1), soot=0.3 * (n[:, 2] > 0.5)),
     moss=lambda co, n: 0.55 * np.clip(n[:, 2], 0, 1) * step(0.0, 0.35, co[:, 1]))
part("DoorStone", concrete(tint="#878072"), lambda bm: box(bm, (-1.8, -1.5, -0.5), (1.8, 0.0, PLINTH + 0.02)), tris=520, voxel=0.034, arris=0.06, texels=104, hidden={4: 0.1, 3: 0.3}, cuts=[((-1.8, -1.5, 0.35), (0.5, 0.4, 0.3)), ((0.7, -1.52, 0.37), (0.6, 0.14, 0.12))],
     warp=lambda co: co - np.stack([0 * co[:, 0], 0 * co[:, 0], 0.07 * np.exp(-((co[:, 0] / 0.9) ** 2)) * step(0.1, 0.35, co[:, 2]) + 0.03 * co[:, 0] / 1.8], axis=1),
     paint=lambda co, n: dict(damp=np.clip(0.3 + runs(co, n), 0, 1), soot=0.3), moss=lambda co, n: 0.6 * step(0.9, 1.8, np.abs(co[:, 0])) * np.clip(n[:, 2], 0, 1) + 0.3 * low_down(co, 0.2))

LEAF = DOOR[1] - DOOR[0]
LEAF_TALL = DOOR[3] * COURSE


def door(bm, cell):
    """Sheet steel on an angle frame, two flat bars across it, strap hinges, a hasp and its padlock."""
    w, t = LEAF / 2, LEAF_TALL
    c = cell or 1.6
    for lo, hi in (((-w, -0.10, 0), (-w + 0.16, 0.10, t)), ((w - 0.16, -0.10, 0), (w, 0.10, t)), ((-w + 0.15, -0.095, t - 0.16), (w - 0.15, 0.095, t - 0.004))):
        box(bm, lo, hi, 0.02, cell, "z" if hi[2] - lo[2] > 1 else "x")
    box(bm, (-w + 0.17, 0.0, 0.05), (w - 0.17, 0.05, t - 0.17), 0.0, c)
    for lo, hi in (((-w + 0.18, -0.035, 0.06), (w - 0.18, 0.01, 0.22)), ((-w + 0.18, -0.035, t - 0.36), (w - 0.18, 0.01, t - 0.19)), ((-w + 0.18, -0.035, 0.2), (-w + 0.34, 0.01, t - 0.34)), ((w - 0.34, -0.035, 0.2), (w - 0.18, 0.01, t - 0.34)), ((-w + 0.33, -0.035, 3.3), (w - 0.33, 0.01, 3.46))):
        box(bm, lo, hi, 0.012, cell, "z" if hi[2] - lo[2] > 1 else "x")
    for z in (1.25, 5.55):
        box(bm, (-w + 0.12, -0.062, z), (-w + 1.55, -0.03, z + 0.18), 0.0, cell)
        tube(bm, [(-w + 0.13, -0.085, z - 0.08), (-w + 0.13, -0.085, z + 0.26)], 0.055, 12 if cell else 6)
        for x in (0.45, 0.95, 1.4):
            box(bm, (-w + x - 0.03, -0.085, z + 0.06), (-w + x + 0.03, -0.06, z + 0.12), 0.0, cell)
    box(bm, (w - 0.75, -0.062, 3.62), (w - 0.02, -0.03, 3.80), 0.0, cell)
    box(bm, (w - 0.36, -0.20, 3.40), (w - 0.14, -0.10, 3.64), 0.02, cell, "y")
    tube(bm, [(w - 0.32, -0.15, 3.62), (w - 0.32, -0.15, 3.78), (w - 0.25, -0.15, 3.86), (w - 0.18, -0.15, 3.78), (w - 0.18, -0.15, 3.62)], 0.022, 8 if cell else 4)
    tube(bm, [(w - 0.52, 0.02, 4.2), (w - 0.52, -0.17, 4.25), (w - 0.52, -0.17, 4.75), (w - 0.52, 0.02, 4.8)], 0.03, 10 if cell else 5, 1)


part("KassaDoor", steel(paint="#6D757A", second="#8A8B80", grain=0.9), door, voxel=None, cell=0.05, texels=104, hidden={3: 0.3},
     warp=lambda co: co + np.stack([0 * co[:, 0], 0.035 * np.exp(-(((co[:, 0] - 0.2) / 0.8) ** 2) - ((co[:, 2] - 1.9) / 0.9) ** 2) * (np.abs(co[:, 0]) < 1.2), 0 * co[:, 0]], axis=1),
     relief=lambda co, n: 0.012 * soft(co, 0.9, 4, 2) * (np.abs(co[:, 0]) < 1.2) - 0.006 * step(0.1, 0.6, soft(co, 5.0, 2, 3)),
     paint=lambda co, n: dict(one=0.80 + 0.30 * soft(co, 1.6, 6, 5) - 0.30 * step(0.1, 0.5, soft(co * (1, 1, 0.12), 2.6, 12, 3)) - 0.45 * step(0.30, 0.55, soft(co, 1.0, 21, 5)) - 0.75 * low_down(co, 0.7) - 0.4 * np.exp(-(((co[:, 0] - 1.0) / 0.35) ** 2) - ((co[:, 2] - 3.8) / 0.5) ** 2), two=0.30 * step(4.2, 4.0, co[:, 2]) * step(-0.1, 0.4, soft(co, 0.8, 9, 3)),
                              rust=np.clip(0.55 * low_down(co, 0.8) + spots(co, [(-1.0, -0.06, 1.3), (-0.5, -0.06, 5.6), (0.9, -0.1, 3.5), (0.0, -0.03, 3.4), (0.7, -0.03, 6.8)], 1.5), 0, 1), damp=0.75 * step(-0.05, 0.45, soft(co * (1, 1, 0.10), 3.2, 14, 4)), soot=0.30 + 0.4 * low_down(co, 0.4)))

GLASS = WINDOW[1] - WINDOW[0]
GLASS_TALL = (WINDOW[3] - WINDOW[2]) * COURSE


def sash(bm, cell):
    """The window's frame: a sill rail with the ticket hatch in it, three lights above."""
    w, t = GLASS / 2, GLASS_TALL
    for lo, hi in (((-w, 0, 0.1), (-w + 0.20, 0.22, t)), ((w - 0.20, 0, 0.1), (w, 0.22, t)), ((-0.06, 0.03, 1.22), (0.06, 0.19, t - 0.18)), ((-w + 0.18, 0.005, t - 0.20), (w - 0.18, 0.215, t - 0.004)), ((-w + 0.18, 0.005, 0.12), (w - 0.18, 0.215, 0.24)), ((-w + 0.18, 0.005, 1.08), (w - 0.18, 0.215, 1.24)), ((0.05, 0.04, 2.02), (w - 0.18, 0.18, 2.12))):
        box(bm, lo, hi, 0.015, cell, "z" if hi[2] - lo[2] > 1 else "x")
    box(bm, (-w + 0.19, 0.10, 0.23), (-0.52, 0.15, 1.10), 0.0, cell)
    box(bm, (0.52, 0.10, 0.23), (w - 0.19, 0.15, 1.10), 0.0, cell)
    box(bm, (-0.54, 0.06, 0.24), (-0.44, 0.17, 1.08), 0.0, cell)
    box(bm, (0.44, 0.06, 0.24), (0.54, 0.17, 1.08), 0.0, cell)
    box(bm, (-0.45, 0.09, 0.26), (0.45, 0.13, 1.07), 0.0, cell)
    box(bm, (-0.10, 0.03, 0.60), (0.10, 0.095, 0.68), 0.01, cell)


part("KassaSash", timber(paint="#76838A", tint="#7F776A"), sash, voxel=None, cell=0.045, texels=112, hidden={3: 0.3}, relief=lambda co, n: 0.010 * E.fractal(co * (1, 1, 0.12), 12.0, 4) + 0.004 * soft(co, 9, 5, 3),
     paint=lambda co, n: dict(one=0.70 + 0.3 * soft(co, 1.6, 7, 3) - 0.45 * np.exp(-np.clip(co[:, 2] - 0.1, 0, None) / 0.25), damp=0.35 * low_down(co, 0.4), soot=0.25))


def shards(bm, cell):
    """What is left of the panes, still in the putty."""
    w, t = GLASS / 2 - 0.20, GLASS_TALL - 0.20
    for outline in ([(-w, 1.24), (-0.9, 1.24), (-1.02, 1.62), (-w, 1.95)], [(-0.06, 1.24), (-0.06, 1.72), (-0.30, 1.42), (-0.42, 1.24)], [(-w, t), (-w, 2.3), (-0.95, 2.42), (-0.72, 2.7), (-0.30, 2.5), (-0.06, 2.62), (-0.06, t)],
                    [(0.06, 1.24), (w, 1.24), (w, 2.02), (0.75, 2.02), (0.58, 1.66), (0.06, 1.86)], [(0.06, 2.12), (0.42, 2.12), (0.30, 2.35), (0.06, 2.52)], [(w, t), (w, 2.42), (0.86, 2.5), (0.6, t)]):
        extrude(bm, outline, 0.10, 0.118, "y", cell)


part("KassaGlass", H.plain("#5E6560", 0.16, 0.9), shards, voxel=None, cell=0.06, texels=80, hidden={3: 0.4})


def window_bars(bm, cell):
    """Rods let into a flat frame, two flats across; somebody has tried to spread the middle pair."""
    w, t = GLASS / 2 - 0.06, GLASS_TALL - 0.06
    sides = 10 if cell else 5
    for lo, hi in (((-w, -0.02, 0.24), (w, 0.02, 0.36)), ((-w, -0.02, 1.52), (w, 0.02, 1.64)), ((-w, -0.02, t - 0.14), (w, 0.02, t - 0.02))):
        box(bm, lo, hi, 0.0, cell)
    for i, x in enumerate(np.linspace(-w + 0.14, w - 0.14, 8)):
        bow = {3: -0.17, 4: 0.13}.get(i, 0)
        path = [(x + bow * math.sin(math.pi * s) ** 2, 0.045 + 0.05 * abs(bow) * math.sin(math.pi * s), 1.6 + (t - 1.7) * s) for s in np.linspace(0, 1, 9 if bow or cell else 2)]
        tube(bm, [(x, 0.045, 0.22), *path, (x, 0.045, t)], 0.036, sides)
    for x in (-w, w):
        for z in (0.24, t - 0.14):
            box(bm, (min(x, x * 1.06), -0.012, z), (max(x, x * 1.06), 0.012, z + 0.12), 0.0, cell)


part("KassaBars", steel(paint="#565B57", grain=1.2), window_bars, voxel=None, cell=0.04, texels=112, relief=lambda co, n: 0.005 * soft(co, 8, 3, 4), paint=lambda co, n: dict(one=0.46 + 0.3 * soft(co, 1.4, 4, 3), rust=0.25))
for i in range(3):
    part(f"Board{i + 1}", timber(tint=("#7A7062", "#83786A", "#6F6558")[i]), plank(3.1, (0.62, 0.55, 0.70)[i], 0.10), tris=150, voxel=0.018, arris=0.02, texels=96, hidden={4: 0.3},
         cuts=[[((1.55, 0.2, 0), (0.3, 0.2, 0.2))], [((-0.5, -0.28, 0), (0.5, 0.07, 0.2))], []][i], relief=wood_relief(i + 71, 0.016), grooves=splits(3.1, 0.25, 0.05, i + 71), paint=wood_paint(3.1, 0, 0.05, [(-1.3, 0.1), (1.3, -0.1)]))

# A sheet of old ply behind the boards: the shed is hollow, and daylight must not show between them.
part("KassaSheet", timber(tint="#4A443B"), plank(GLASS + 0.5, GLASS_TALL + 0.3, 0.04), tris=60, voxel=0.03, arris=0.01, texels=64, hidden={4: 0.3}, relief=wood_relief(77, 0.008), paint=wood_paint(GLASS + 0.5, 0, 0.3))

for i, (long, tint) in enumerate(((6.5, "#7A7164"), (6.5, "#70675B"))):
    part(f"Barge{i + 1}", timber(paint="#6D757A", tint=tint), plank(long, 0.62, 0.11), tris=330, voxel=0.024, arris=0.03, texels=96, cuts=[[((-3.25, -0.3, 0), (0.7, 0.2, 0.2))], [((3.25, 0.2, 0), (0.3, 0.25, 0.2)), ((-0.8, -0.31, 0), (0.7, 0.08, 0.2))]][i],
         warp=lambda co, i=i: co + np.stack([0 * co[:, 0], 0.03 * np.sin(co[:, 0] * 0.5 + i), 0.04 * np.cos(co[:, 0] * 0.6 + 2 * i)], axis=1), relief=wood_relief(i + 81), grooves=splits(long, 0.28, 0.055, i + 81),
         paint=wood_paint(long, 0.40, 0.2, [(-2.6, 0), (0, 0.1), (2.6, 0)]), extras=[(bolts([(-2.6, 0.02, 0.05), (0, 0.1, 0.05), (2.6, -0.02, 0.05)], 0.035, 0.02), RUST)])
part("Purlin", timber(tint="#786F62"), plank(9.3, 0.34, 0.22), tris=260, voxel=0.030, arris=0.03, texels=72, relief=wood_relief(91), paint=wood_paint(9.3, 0, 0.25), grooves=splits(9.3, 0.16, 0.11, 91))


def ridge(bm, cell):
    """A sheet-iron cap folded over the ridge."""
    flap, t = 0.62, math.tan(PITCHED)
    extrude(bm, [(-flap, -flap * t - 0.03), (-0.05, 0.0), (0.05, 0.0), (flap, -flap * t - 0.03), (flap, -flap * t), (0.06, 0.03), (-0.06, 0.03), (-flap, -flap * t)], -4.85, 4.85, "y", cell)


part("RidgeCap", steel(paint="#7D8280", grain=1.2), ridge, voxel=None, cell=0.05, texels=90, hidden={4: 0.3}, warp=lambda co: co + np.stack([0 * co[:, 0], 0 * co[:, 0], (0.03 * soft(co, 0.5, 3, 2) + 0.05 * step(3.6, 4.8, co[:, 1])) * 1.0], axis=1),
     paint=lambda co, n: dict(one=0.50 + 0.3 * soft(co, 0.9, 2, 4), rust=0.35, damp=0.2))


def kassa(atlas):
    """The walls are one casting; everything hung on them is its own piece of wood, steel or concrete."""
    k = L.Piece("Halt_Kassa_01", atlas).add("KassaPlinth").add("KassaWalls", (0, 0, PLINTH))
    dx = (DOOR[0] + DOOR[1]) / 2 - W2
    k.add("KassaDoor", (dx, -D2 + 0.26, PLINTH)).add("DoorStone", (dx, -D2 - 0.12, 0), (0, 0, 0.8))
    k.add("Lintel", (dx, -D2, PLINTH + DOOR[3] * COURSE)).add("Lintel", (MIDDLE, -D2, PLINTH + WINDOW[3] * COURSE), (0, 0.3, 0))
    foot = PLINTH + WINDOW[2] * COURSE
    k.add("Ledge", (MIDDLE, -D2, foot - 0.02), (0, -0.4, 0)).add("KassaSash", (MIDDLE, -D2 + 0.20, foot)).add("KassaGlass", (MIDDLE, -D2 + 0.20, foot)).add("KassaBars", (MIDDLE, -D2 + 0.08, foot))
    for i, (z, tilt) in enumerate(((0.45, 1.0), (1.18, -2.2), (1.80, 1.4), (2.50, -0.6))):
        k.add(f"Board{(1, 2, 3, 1)[i]}", (MIDDLE + 0.03 * i, -D2 + 0.462, foot + z), (90, tilt, 180 * (i % 2)))
    k.add("KassaSheet", (MIDDLE, -D2 + 0.525, foot + GLASS_TALL / 2), (90, 0, 0))
    yield k
    k = L.Piece("Halt_KassaRoof_01", atlas)  # its own mesh: together they pass the limit for one
    a = math.degrees(PITCHED)
    peak = PLINTH + WALL + W2 * math.tan(PITCHED) + 0.32  # over the brick by the purlins' thickness
    for side in (-1, 1):
        for i in range(3):
            along, low = -LAP + i * LAP, 0.055 * (i % 2)
            mid = SHEET_LONG / 2 + 0.05
            x, z = mid * math.cos(PITCHED), peak + 0.10 - mid * math.sin(PITCHED) + low
            k.add(f"Slate{(i + (side > 0) * 2) % 3 + 1}", (side * x, side * along, z), (a, 0, 90 * side))
        for run in (0.45, 2.75):
            k.add("Purlin", (side * run, 0, peak - 0.15 - run * math.tan(PITCHED)), (side * a, 0, 90))
        k.add("Purlin", (side * (W2 - 0.14), 0, PLINTH + WALL + 0.14), (90, 0, 90))  # the wall plate, on edge: no daylight at the eaves
        for end in (-1, 1):
            mid = 3.22
            k.add(f"Barge{1 if side == end else 2}", (side * mid * math.cos(PITCHED), end * (D2 + 0.58), peak - 0.12 - mid * math.sin(PITCHED)), (90 if end < 0 else -90, side * a, 0))
    k.add("RidgeCap", (0, 0, peak + 0.25))
    yield k
    yield from painted_box(atlas)


# --- The second shelter: a painted brick box under a thick slab ------------------------------------------------------------------------------------

BOX_W, BOX_D, ONE = span(13), span(6), span(1)
SIDE_TALL, BACK_TALL = 28, 19
BACK = BOX_W - 2 * ONE


def rect(w, d, courses):
    """The four faces of a solid of brick, standing on its middle."""
    w, d = w / 2, d / 2
    return [Face((-w, -d), (w, -d), courses), Face((w, -d), (w, d), courses, turn=1), Face((w, d), (-w, d), courses), Face((-w, d), (-w, -d), courses, turn=1)]


def box_marks(seed, wide, deep):
    def marks(co, n):
        x, y, z = co.T
        hold = 1.02 + 0.30 * soft(co, 0.5, seed, 4) - 1.05 * low_down(co, 0.75) - 0.35 * edge_of(x, wide / 2, 0.12) * edge_of(y, deep / 2, 0.12) - 0.35 * step(0.15, 0.5, soft(co, 0.8, seed + 3, 3))
        leak = np.exp(-(((y - 0.8) / 0.7) ** 2)) * step(2.0, 7.0, z) * (np.abs(n[:, 0]) > 0.4)
        return dict(four=np.clip(hold - 0.5 * leak, 0, 1), damp=np.clip(0.9 * low_down(co, 0.8) + 0.6 * leak + 0.45 * runs(co, n), 0, 1), rust=0, soot=np.clip(0.5 * low_down(co, 0.4) + 0.15, 0, 1))

    return marks


PAINTED = B.brick(tones=("#7C5344", "#976953"), odd="#5E4238", heart="#94644F", paint="#5D6C78", under="#99A092", grain=1.1)
H.PARTS["BoxSide"] = Brickwork("BoxSide", PAINTED, rect(ONE, BOX_D, SIDE_TALL), box_marks(3, ONE, BOX_D), seed=21, spalls=0.02, lost=[(np.array((0.44, -2.7, 1.0)), 0.8), (np.array((-0.44, 2.2, 0.4)), 0.9)], texels=104, moss=lambda co, n: 0.55 * low_down(co, 0.4))
H.PARTS["BoxBack"] = Brickwork("BoxBack", PAINTED, [Face((-BACK / 2, -ONE / 2), (BACK / 2, -ONE / 2), BACK_TALL, "vv"), Face((BACK / 2, ONE / 2), (-BACK / 2, ONE / 2), BACK_TALL, "vv", turn=1)],
                               box_marks(8, BACK, 9.0), seed=33, spalls=0.02, lost=[(np.array((2.4, -0.44, 0.6)), 1.0), (np.array((-1.0, 0.44, 3.4)), 0.8)], texels=104, moss=lambda co, n: 0.55 * low_down(co, 0.4) + 0.2 * np.clip(n[:, 1], 0, 1))
part("Coping", concrete(one="#5D6C78", tint="#8C8577"), lambda bm: extrude(bm, [(-0.60, 0.0), (0.60, 0.0), (0.60, 0.16), (0.0, 0.26), (-0.60, 0.16)], -BACK / 2, BACK / 2), tris=700, voxel=0.030, arris=0.04, texels=96, hidden={4: 0.4},
     cuts=[((-2.2, -0.6, 0.12), (0.7, 0.2, 0.2)), ((3.3, 0.6, 0.1), (0.9, 0.25, 0.2))], grooves=[(wander((0.8, -0.6, 0.15), (1.0, 0.6, 0.15), 6, 0.04), 0.03, 0.08)],
     paint=lambda co, n: dict(one=0.55 * (n[:, 2] < 0.6) + 0.15 * soft(co, 1.0, 3, 3), damp=np.clip(runs(co, n) + 0.3, 0, 1)), moss=lambda co, n: 0.55 * np.clip(n[:, 2], 0, 1))

BOX_ROOF = (13.4, 7.2)


def box_roof_paint(co, n):
    """Black and white blocks along the edge, as on every kerb and post by a Soviet road."""
    x, y, z = co.T
    face = np.abs(n[:, 2]) < 0.6
    along = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), y + 0.45, x)
    black = np.clip(0.5 + (np.abs((along / 1.8) % 1 - 0.5) - 0.25) * 30, 0, 1)
    hold = 0.80 + 0.30 * soft(co, 0.8, 4, 4)
    stain = np.exp(-(((x - 2.6) / 1.5) ** 2) - ((y - 0.8) / 1.1) ** 2)
    under = n[:, 2] < -0.6
    felt = (n[:, 2] > 0.6) * (0.95 - 0.7 * step(0.25, 0.55, soft(co, 0.4, 9, 4)))
    return dict(one=np.where(face, hold, np.where(under, 0.75 - 0.6 * stain + 0.2 * soft(co, 0.5, 6, 3), 0)), three=np.where(face, hold * black, 0), four=felt,
                damp=np.clip(runs(co, n, 0.8) + 0.9 * stain * under, 0, 1), rust=0.35 * stain * under + spots(co, [(-3.5, -3.6, 0.2), (5.9, -3.6, 0.1)], 0.6), soot=0.2 * under)


part("BoxRoof", concrete(one="#B0AA9A", coat3="#35332F"), lambda bm: box(bm, (-BOX_ROOF[0] / 2, -BOX_ROOF[1] / 2, 0), (BOX_ROOF[0] / 2, BOX_ROOF[1] / 2, 0.62)), tris=2600, voxel=0.045, arris=0.05, texels=92, hidden={5: 0.55},
     cuts=[((-3.5, -3.65, 0.05), (1.0, 0.3, 0.3)), ((6.6, -3.5, 0.3), (0.6, 0.5, 0.6)), ((2.0, -3.64, 0.62), (0.5, 0.16, 0.16)), ((-6.7, 2.0, 0.0), (0.3, 0.8, 0.3))], paint=box_roof_paint,
     relief=lambda co, n: -0.022 * (np.abs((co[:, 0] / 0.55) % 1 - 0.5) > 0.47) * (n[:, 2] < -0.7), moss=lambda co, n: np.clip(n[:, 2], 0, 1) * 0.5,
     extras=[(several(bar([(-4.4, -3.48, 0.12), (-2.6, -3.48, 0.12)]), *[bar([(x, -3.5, 0.08), (x, -3.46, 0.45)], 0.022, 4) for x in (-4.0, -3.4, -2.9)], bar([(5.7, -3.42, 0.14), (6.3, -3.40, 0.13), (6.62, -3.52, -0.08)]), bar([(6.45, -3.6, 0.42), (6.45, -2.7, 0.42)])), RUST)])
part("BoxPost", steel(paint="#5D6C78", grain=1.1), lambda bm, cell: (tube(bm, [(0, 0, 0.02), (0, 0, 1.2), (0, 0, 2.28)], 0.13, 20 if cell else 10), box(bm, (-0.3, -0.3, 0), (0.3, 0.3, 0.05), 0.0, cell), box(bm, (-0.3, -0.3, 2.25), (0.3, 0.3, 2.3), 0.0, cell)), voxel=None, cell=0.05, texels=96,
     relief=lambda co, n: 0.004 * soft(co, 6, 3, 4), paint=lambda co, n: dict(one=0.55 + 0.3 * soft(co, 1.2, 4, 3), rust=0.25))


def painted_box(atlas):
    for name, turn in (("Shelter_Box_Side_01", 0), ("Shelter_Box_Side_02", 180)):  # the same wall seen from its other side
        yield L.Piece(name, atlas).add("BoxSide", (0, 0, 0), (0, 0, turn))
    top = BACK_TALL * COURSE
    k = L.Piece("Shelter_Box_Back_01", atlas).add("BoxBack").add("Coping", (0, 0, top - 0.02), (0.4, 0, 0))
    for x in (-3.0, 3.1):
        k.add("BoxPost", (x, 0, top + 0.11), (0, 0, 20 * x))
    yield k
    yield L.Piece("Shelter_Box_Roof_01", atlas).add("BoxRoof")


L.SETTLED.update(KassaWalls=0, KassaDoor=0.45, KassaSash=0.5, BoxSide=0, BoxBack=0)
GROUPS["Halt_Brick"] = ["KassaWalls", "KassaPlinth", "Lintel", "Ledge", "DoorStone", "KassaDoor", "KassaSash", "KassaGlass", "KassaBars", "Board1", "Board2", "Board3", "KassaSheet", "Slate1", "Slate2", "Slate3", "Barge1", "Barge2", "Purlin", "RidgeCap", "BoxSide", "BoxBack", "Coping", "BoxRoof", "BoxPost"]
BUILD["Halt_Brick"] = kassa


# --- The third shelter: tiled by hand, under a roof of slate sheets ------------------------------------------------------------------------------------

TILE = 0.36  # 100 mm with its joint
IN_W, IN_D, ROWS = 31 * TILE, 15 * TILE, 20
PIER, WALL_T, BEAM = 3 * TILE, 0.45, 2
T_TALL, FRONT_TALL = ROWS * TILE, ROWS * TILE + 1.12

# Half of the back wall's picture, its middle column first, top row first. Our own, after a stitched towel: one star
# with a cross in each corner. 0 white, 1 sage, 2 charcoal, 3 wine.
STITCH = """
20000001
02000010
30200111
03020010
20302001
12030200
31203020
33120302
03312030
33120302
31203020
12030200
20302001
03020010
30200111
02000010
20000001
""".split()


def fallen(seed, holes, rate=0.012):
    """Tiles that have dropped: whole patches where the wall let go, and strays."""

    def gone(i, j):
        at = np.array([[i * 0.36, j * 0.36, seed]])
        ragged = 0.55 * soft(at, 1.6, seed, 2)[0]
        return any(math.hypot((i - x) / a, (j - y) / b) + ragged < 1 for x, y, a, b in holes) or np.random.default_rng((seed, i, j)).random() < rate * (4 if j < 3 else 1)

    return gone


def back_pattern(gone):
    def pattern(i, j):
        if gone(i, j):
            return None
        off, row = abs(i - 15), 18 - j
        if off < 8 and 0 <= row < len(STITCH):
            return int(STITCH[row][off])
        return {9: 2, 11: 2, 10: 1 if j % 2 else 0}.get(off, 0)

    return pattern


def side_pattern(gone, seed):
    return lambda i, j: None if gone(i, j) else (1 if (i + j) % 6 == 0 or (i - j) % 6 == 0 else 0)


def pier_pattern(gone):
    return lambda i, j: None if gone(i, j) else ((2 if j % 4 == 1 else 0) if i == 1 else (1 if j % 4 == 3 else 0))


def tiled_marks(seed, wide, leaks=()):
    def marks(co, n):
        x, y, z = co.T
        leak = sum(np.exp(-(((x - a) / w) ** 2)) * step(0.5, 6.5, z) for a, w in leaks) if leaks else 0
        return dict(four=np.clip(0.95 + 0.35 * soft(co, 0.5, seed, 4) - 0.9 * low_down(co, 0.9) - 0.3 * leak, 0, 1), damp=np.clip(0.75 * low_down(co, 0.8) + 0.7 * leak + 0.2, 0, 1), rust=0.35 * leak, soot=np.clip(0.6 * low_down(co, 0.5) + 0.12, 0, 1))

    return marks


TILED = B.tiles()
B2 = IN_W / 2
H.PARTS["TileBack"] = Tiling("TileBack", TILED, lambda bm, cell: box(bm, (-B2, 0, 0), (B2, WALL_T, T_TALL), 0.0, None),
                             [(Face((-B2, 0), (B2, 0), 1, "vv"), 0, ROWS, back_pattern(fallen(4, [(5, 3, 3.2, 4), (25, 13, 2.4, 3.4), (17, 0, 4, 1.6)])))],
                             [((B2, WALL_T, 0), (-IN_W, 0, 0), (0, 0, T_TALL), RENDER), ((-B2, 0.03, T_TALL), (IN_W, 0, 0), (0, WALL_T - 0.03, 0), GROUT), ((-B2, WALL_T, 0), (0, -WALL_T + 0.04, 0), (0, 0, T_TALL), GROUT), ((B2, 0.04, 0), (0, WALL_T - 0.04, 0), (0, 0, T_TALL), GROUT)],
                             tiled_marks(2, IN_W, [(3.4, 0.8), (-4.2, 0.4)]), seed=51, bevel=0.03, texels=104, hidden={0: 0.2, 1: 0.2}, moss=lambda co, n: 0.55 * low_down(co, 0.4) + 0.5 * np.clip(n[:, 2], 0, 1))


def side_wall(bm, cell):
    """Front at y = 0, tiled inside (+x) and on the pier; its top rises to the front with the roof."""
    extrude(bm, [(0, 0), (IN_D + WALL_T, 0), (IN_D + WALL_T, T_TALL), (0, FRONT_TALL)], 0, PIER, "x", None)


SLOPED = (FRONT_TALL - T_TALL) / (IN_D + WALL_T)
for n_, holes in ((1, [(3, 2, 2.4, 3), (12, 12, 2.0, 3)]), (2, [(9, 1, 3.4, 2.4)])):
    far, rise = IN_D + WALL_T, FRONT_TALL - T_TALL
    # the tiled side looks into the shelter: +x on the left wall, -x on the right one
    inner, run = (Face((PIER, 0), (PIER, IN_D), 1), (0, far, 0)) if n_ == 1 else (Face((0, IN_D), (0, 0), 1), (0, -far, 0))
    strip = [((PIER, 0, T_TALL), run, ((0, 0, rise), (0, 0, 0.01)), RENDER), ((0, far, 0), (0, -far + 0.04, 0), ((0, 0, T_TALL), (0, 0, FRONT_TALL)), RENDER), ((PIER, IN_D, 0), (0, WALL_T, 0), (0, 0, T_TALL), GROUT)] if n_ == 1 else [
        ((0, far, T_TALL), run, ((0, 0, 0.01), (0, 0, rise)), RENDER), ((PIER, 0.04, 0), (0, far - 0.04, 0), ((0, 0, FRONT_TALL), (0, 0, T_TALL)), RENDER), ((0, far, 0), (0, -WALL_T, 0), (0, 0, T_TALL), GROUT)]
    part_ = Tiling(f"TileSide{n_}", TILED, side_wall,
                   [(inner, 0, ROWS, side_pattern(fallen(6 + n_, holes), n_)), (Face((0, 0), (PIER, 0), 1), 0, ROWS + 3, pier_pattern(fallen(16 + n_, [(1, 0 if n_ == 1 else 12, 2.0, 2.4)])))],
                   [*strip, ((PIER, far, 0), (-PIER, 0, 0), (0, 0, T_TALL), RENDER), ((0, 0.02, FRONT_TALL), (PIER, 0, 0), (0, far - 0.02, -rise), GROUT)],
                   tiled_marks(6 + n_, IN_D), seed=60 + n_, bevel=0.03, texels=104, hidden={3: 0.3, 5: 0.5}, moss=lambda co, n: 0.55 * low_down(co, 0.4) + 0.3 * np.clip(n[:, 1], 0, 1))
    H.PARTS[f"TileSide{n_}"] = part_


def beam_pattern(gone):
    return lambda i, j: None if gone(i, j) else ((2, 1, 0, 1)[(i + 2 * j) % 4])


H.PARTS["TileBeam"] = Tiling("TileBeam", TILED, lambda bm, cell: box(bm, (-B2, 0, 0), (B2, 0.72, BEAM * TILE), 0.0, None),
                             [(Face((-B2, 0), (B2, 0), 1, "vv"), 0, BEAM, beam_pattern(fallen(31, [(22, 0, 2.6, 1.2)], 0.03)))],
                             [((B2, 0.72, 0), (-IN_W, 0, 0), (0, 0, BEAM * TILE), RENDER), ((-B2, 0.72, 0), (IN_W, 0, 0), (0, -0.69, 0), RENDER), ((-B2, 0.03, BEAM * TILE), (IN_W, 0, 0), (0, 0.69, 0), GROUT)],
                             lambda co, n: dict(four=0.8 + 0.3 * soft(co, 0.7, 3, 3), damp=np.clip(0.2 + 0.4 * soft(co, 0.4, 5, 3), 0, 1), rust=spots(co, [(2.4, 0, 0), (2.9, 0.1, 0)], 0.6), soot=0.2), seed=71, bevel=0.03, texels=104, hidden={5: 0.3})


def wing(foot):
    """A raking buttress of rendered concrete beside the shelter, leaning on it."""
    return lambda bm: extrude(bm, [(0, 0), (foot, 0), (foot - 0.12, 0.22), (0.42, 6.75), (0, 6.9)], 0, 0.72, "y")


for i, (foot, cuts, crack) in enumerate(((4.6, [((4.6, 0, 0.1), (0.7, 0.35, 0.4)), ((1.9, 0.0, 4.5), (0.5, 0.08, 0.7)), ((0.45, 0.72, 6.8), (0.4, 0.3, 0.3))], ((3.8, 0, 0.0), (1.2, 0, 4.6))), (1.9, [((1.9, 0.7, 0.2), (0.4, 0.4, 0.6)), ((0.9, 0.0, 3.0), (0.4, 0.15, 0.6))], ((1.4, 0, 0.2), (0.3, 0, 3.6))))):
    part(f"Wing{i + 1}", concrete(one="#8D9A90", tint="#8B8475", lumps=0.8), wing(foot), tris=800, voxel=0.036, arris=0.06, texels=92, hidden={4: 0.1, 0: 0.2}, cuts=cuts, grooves=[(wander(*crack, i + 8, 0.12, 20), 0.026, 0.09)],
         paint=lambda co, n, i=i: dict(one=np.clip(1.0 + 0.35 * soft(co, 0.5, i + 3, 4) - 1.0 * low_down(co, 0.8) - 0.5 * step(0.1, 0.5, soft(co, 0.7, i + 8, 3)), 0, 1), damp=np.clip(0.8 * low_down(co, 0.8) + 0.6 * runs(co, n), 0, 1), soot=0.2),
         moss=lambda co, n: 0.55 * low_down(co, 0.45) + 0.35 * np.clip(n[:, 2], 0, 1))

for i in range(3):
    part(f"Fascia{i + 1}", timber(paint="#8D9A90", tint=("#7B7265", "#72695C", "#81786A")[i]), plank(6.66, 0.40, 0.10), tris=230, voxel=0.022, arris=0.025, texels=88, hidden={4: 0.4},
         cuts=[[((3.33, -0.15, 0), (0.5, 0.16, 0.2))], [((-1.2, 0.2, 0), (0.7, 0.07, 0.2))], [((-3.33, 0.1, 0), (0.25, 0.3, 0.2))]][i], warp=lambda co, i=i: co + np.stack([0 * co[:, 0], 0 * co[:, 0], 0.03 * np.cos(co[:, 0] * 0.7 + 2 * i)], axis=1),
         grooves=splits(6.66, 0.18, 0.05, i + 101), relief=wood_relief(i + 101, 0.018), paint=wood_paint(6.66, 0.50, 0.15, [(-3.1, 0), (0, 0), (3.1, 0)]), extras=[(bolts([(x, 0.03 * (-1) ** k, 0.05) for k, x in enumerate((-3.1, 0, 3.1))], 0.035, 0.02), RUST)])
part("Rafter", timber(tint="#72695C"), plank(6.0, 0.34, 0.20), tris=170, voxel=0.030, arris=0.03, texels=72, relief=wood_relief(111), paint=wood_paint(6.0, 0, 0.3), grooves=splits(6.0, 0.16, 0.10, 111))
for i in range(2):
    part(f"SlimPlank{i + 1}", timber(paint=("#5D6C78", "#5D6C78")[i], tint=("#80776A", "#776E60")[i]), plank(8.0, 0.52, 0.17), tris=330, voxel=0.026, arris=0.04, texels=104, hidden={4: 0.4},
         cuts=[[((-1.6, -0.27, 0.09), (1.0, 0.09, 0.10)), ((4.0, 0.26, 0.05), (0.4, 0.14, 0.2))], [((2.2, 0.27, 0.09), (0.7, 0.09, 0.10))]][i], warp=lambda co, i=i: co + np.stack([0 * co[:, 0], 0 * co[:, 0], 0.03 * np.cos(co[:, 0] * 0.5 + 2 * i)], axis=1),
         grooves=splits(8.0, 0.24, 0.085, i + 121), relief=wood_relief(i + 121, 0.018),
         paint=lambda co, n, i=i: {**wood_paint(8.0, 0, 0.1, [(-2.9, 0), (2.9, 0)])(co, n), "one": np.clip(0.75 + 0.3 * soft(co, 0.8, i, 3) - 0.75 * (n[:, 2] > 0.4) * np.exp(-(((np.abs(co[:, 0]) - 1.6) / 1.2) ** 2)), 0, 1)}, extras=[(bolts([(-2.9, 0.05, 0.085), (2.9, -0.05, 0.085)], 0.055, 0.025), RUST)])


def bench_leg(bm, cell):
    s = 12 if cell else 6
    for y in (-0.40, 0.40):
        tube(bm, [(0, y, 0.01), (0, y * 0.9, 1.5)], 0.085, s)
        box(bm, (-0.18, y - 0.18, 0.0), (0.18, y + 0.18, 0.04), 0.0, cell)
    box(bm, (-0.10, -0.55, 1.49), (0.10, 0.55, 1.55), 0.0, cell)
    tube(bm, [(0, -0.38, 0.55), (0, 0.38, 0.55)], 0.05, s)


part("SlimLeg", steel(paint="#8E8054", grain=1.1), bench_leg, voxel=None, cell=0.04, texels=104, relief=lambda co, n: 0.004 * soft(co, 7, 3, 3), paint=lambda co, n: dict(one=0.70 + 0.3 * soft(co, 1.4, 4, 3) - 0.6 * low_down(co, 0.35), rust=0.4 * low_down(co, 0.4)))


def tiled_shelter(atlas):
    yield L.Piece("Shelter_Tile_Back_01", atlas).add("TileBack")
    # a side's origin is its pier's front left corner
    yield L.Piece("Shelter_Tile_Side_01", atlas).add("TileSide1").add("Wing1", (0.03, 2.4, 0), (0, 0, 180))
    yield L.Piece("Shelter_Tile_Side_02", atlas).add("TileSide2").add("Wing2", (PIER - 0.03, 1.7, 0))
    k = L.Piece("Shelter_Tile_Roof_01", atlas).add("TileBeam", (0, 0.02, T_TALL - BEAM * TILE))
    down = -math.degrees(math.atan(SLOPED))
    whole = IN_D + WALL_T
    for i, x in enumerate(np.linspace(-B2 - 0.5, B2 + 0.5, 5)):
        k.add("Rafter", (x, whole / 2, (T_TALL + FRONT_TALL) / 2 + 0.12), (0, -down, 90))
    for j in range(3):
        for side in (-1, 1):
            k.add(f"Fascia{(j + (side > 0)) % 3 + 1}", (side * 3.34, 0.10, T_TALL + 0.20 + 0.39 * j), (90, 0.4 * side * (j - 1), 0))
    for i in range(5):
        x = (i - 2) * LAP
        k.add(f"Slate{i % 3 + 1}", (x, whole / 2 - 0.12, (T_TALL + FRONT_TALL) / 2 + 0.33 + 0.055 * (i % 2)), (-down, 0, 180))
    yield k
    k = L.Piece("Shelter_Bench_02", atlas).add("SlimLeg", (-2.9, 0, 0)).add("SlimLeg", (2.9, 0, 0), (0, 0, 180))
    yield k.add("SlimPlank1", (0.04, -0.28, 1.63), (0, 0, 0.3)).add("SlimPlank2", (-0.03, 0.28, 1.63), (0, 0, -0.2))


GROUPS["Halt_Tiled"] = ["TileBack", "TileSide1", "TileSide2", "TileBeam", "Wing1", "Wing2", "Slate1", "Slate2", "Slate3", "Fascia1", "Fascia2", "Fascia3", "Rafter", "SlimPlank1", "SlimPlank2", "SlimLeg"]
BUILD["Halt_Tiled"] = tiled_shelter

# --- Way marks: a carriage's face and an arrow, brushed through a card stencil ---------------------------------------------------------------------------

MARK_W, MARK_H, PX = 4.0, 2.0, 256


def mark_shape(x, y, arrow):
    """How far inside the painted shape each point is, in studs. The train's face is ours: a rounded box, two panes,
    two lamps, a coupling, a rail under it. `arrow` = "right", "left" or "up"; None for the arrow's own card."""

    def round_box(cx, cy, w, h, r):
        qx, qy = np.abs(x - cx) - w + r, np.abs(y - cy) - h + r
        return -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r)

    def disc(cx, cy, r):
        return r - np.hypot(x - cx, y - cy)

    def stroke(ax, ay, bx, by, w):
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        return w - np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))

    cx = {"right": -1.05, "left": 1.05, "up": -0.75, None: 9}[arrow]
    face = round_box(cx, 0.12, 0.62, 0.66, 0.22)
    for hole in (round_box(cx - 0.27, 0.36, 0.20, 0.19, 0.05), round_box(cx + 0.27, 0.36, 0.20, 0.19, 0.05), disc(cx - 0.38, -0.20, 0.10), disc(cx + 0.38, -0.20, 0.10), round_box(cx, -0.22, 0.13, 0.06, 0.03)):
        face = np.minimum(face, -hole)
    ways = [face, round_box(cx, -0.66, 0.24, 0.07, 0.03), round_box(cx, -0.84, 0.78, 0.05, 0.02)]
    tip, tail, wing_ = {"right": ((1.70, 0), (0.10, 0), ((1.12, 0.52), (1.12, -0.52))), "left": ((-1.70, 0), (-0.10, 0), ((-1.12, 0.52), (-1.12, -0.52))), "up": ((0.95, 0.78), (0.95, -0.78), ((0.45, 0.22), (1.45, 0.22))), None: ((1.55, 0), (-1.55, 0), ((0.95, 0.58), (0.95, -0.58)))}[arrow]
    ways += [stroke(*tail, *tip, 0.125)] + [stroke(*w, *tip, 0.125) for w in wing_]
    shape = np.max(ways, axis=0)
    # the card's bridges: gaps where the stencil held together
    bridges = [(cx, 0.72, 0.025, 0.12)] + ([((tip[0] + tail[0]) / 2 - 0.1, 0.0, 0.03, 0.2)] if arrow != "up" else [(tip[0], -0.05, 0.2, 0.03)])
    for bx, by, w, h in bridges:
        shape = np.minimum(shape, -round_box(bx, by, w, h, 0.005))
    return shape


MARKS = [("Mark_Train_Right_01", "right", "#B5AF9F"), ("Mark_Train_Left_01", "left", "#B5AF9F"), ("Mark_Train_Ahead_01", "up", "#B5AF9F"), ("Mark_Arrow_01", None, "#B5AF9F"),
         ("Mark_Train_Right_02", "right", "#33322F"), ("Mark_Train_Left_02", "left", "#33322F"), ("Mark_Train_Ahead_02", "up", "#33322F"), ("Mark_Arrow_02", None, "#33322F")]


def marks():
    """Paint is all these are, so they are drawn, not baked: its edge, brush streaks, runs, and the worn places that
    let the wall show. The mesh keeps only the 0.25-stud squares that hold paint."""
    w, h = int(MARK_W * PX), int(MARK_H * PX)
    sheet_ = {k: np.zeros((h * 4, w * 2, c)) for k, c in (("Color", 3), ("Height", 1), ("Rough", 1), ("Alpha", 1))}
    y, x = np.meshgrid((np.arange(h) + 0.5) / PX - MARK_H / 2, (np.arange(w) + 0.5) / PX - MARK_W / 2, indexing="ij")
    made = []
    for i, (name, arrow, tone) in enumerate(MARKS):
        flat = np.stack([x.ravel(), y.ravel(), np.full(x.size, i * 7.3)], axis=1)
        noise = lambda f, o, stretch=(1, 1, 1), flat=flat: soft(flat * stretch, f, 11 + o, 4).reshape(h, w)  # noqa: E731
        inside = mark_shape(x + 0.012 * noise(5, 1), y + 0.012 * noise(5, 2), arrow) + 0.010 * noise(18, 3)
        for run in np.random.default_rng(i + 5).uniform(-1.6, 1.6, 5):  # too much paint on the brush: it ran
            column = np.abs(x[0] - run).argmin()
            low = np.nonzero(inside[:, column] > 0.03)[0]
            if len(low):
                foot = y[low[0], 0]
                long = 0.10 + 0.22 * abs(math.sin(run * 9))
                width = 0.016 + 0.010 * np.exp(-(((y - foot + long) / 0.03) ** 2))
                inside = np.maximum(inside, np.where((y < foot + 0.02) & (y > foot - long), width - np.abs(x - run - 0.006 * np.sin(y * 20)), -1))
        streaks = noise(3, 4, (0.35, 7, 1))
        worn = 0.55 * noise(1.1, 5) + 0.35 * noise(6, 6) + 0.25 * noise(22, 7) + 0.25 * streaks
        held = np.minimum(inside / 0.010, (0.34 - worn) / 0.05)
        alpha = np.clip(held * 0.5 + 0.5, 0, 1)
        base = np.array([int(tone[j : j + 2], 16) / 255 for j in (1, 3, 5)])
        dirt_ = np.clip(0.88 + 0.22 * noise(2.0, 8) + 0.16 * streaks + 0.10 * noise(26, 9), 0.55, 1.2)
        color = base * dirt_[..., None] + (np.array([0.36, 0.32, 0.25]) - base) * (0.25 * np.clip(noise(1.3, 10) + 0.2, 0, 1))[..., None]
        row, col = i // 2, i % 2
        at = (slice(row * h, (row + 1) * h), slice(col * w, (col + 1) * w))
        sheet_["Color"][at] = np.clip(color, 32 / 255, 234 / 255)
        sheet_["Height"][at] = (np.clip(inside / 0.03, 0, 1) * 0.012 * (alpha > 0.5) + 0.004 * streaks + 0.003 * noise(24, 12))[..., None]
        sheet_["Rough"][at] = np.clip(0.70 + 0.14 * noise(3, 13) - 0.06 * streaks, 0.5, 0.92)[..., None]
        sheet_["Alpha"][at] = alpha[..., None]
        made.append((name, alpha, row, col))
    height = sheet_["Height"][..., 0]
    dy, dx = np.gradient(height * PX)
    normal = np.stack([-dx, -dy, np.ones_like(dx)], axis=2)
    normal = normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5
    up = lambda a: a[::-1]  # noqa: E731  rows here run upwards, pictures' run down
    os.makedirs(H.OUT, exist_ok=True)
    out = os.path.join(H.OUT, "Halt_Marks")
    S.save(np.concatenate([up(sheet_["Color"]), up(sheet_["Alpha"])], axis=2), out + "_Color.png")
    S.save(up(normal), out + "_Normal.png")
    S.save(up(sheet_["Rough"][..., 0]), out + "_Roughness.png")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material = H.P.worn("Halt_Marks", H.OUT)
    cell = PX // 4
    for name, alpha, row, col in made:
        keep = alpha.reshape(h // cell, cell, w // cell, cell).max(axis=(1, 3)) > 0.3
        index, verts, faces = {}, [], []
        for r, c in zip(*np.nonzero(keep)):
            corner = []
            for dc, dr in ((0, 0), (1, 0), (1, 1), (0, 1)):
                key = (c + dc, r + dr)
                if key not in index:
                    index[key] = len(verts)
                    verts.append((key[0] / 4 - MARK_W / 2, 0.0, key[1] / 4 - MARK_H / 2))
                corner.append(index[key])
            faces.append(corner)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        uv = mesh.uv_layers.new(name="UVMap")
        for loop in mesh.loops:
            vx, _, vz = mesh.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = ((col + (vx + MARK_W / 2) / MARK_W) / 2, (row + (vz + MARK_H / 2) / MARK_H) / 4)
        mesh.materials.append(material)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, mesh))
        print(f"[piece] {name}: {len(mesh.polygons)} triangles")
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=out + ".fbx", use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", path_mode="STRIP")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S.ROOT, "assets", "blender", "Zone_Halt_Marks.blend"), compress=True)


if __name__ == "__main__":
    H.GROUPS, H.BUILD = GROUPS, BUILD
    step_, *names = sys.argv[sys.argv.index("--") + 1 :]
    if step_ == "marks":
        marks()
    elif step_ == "parts":
        for name in names or [p for group in GROUPS.values() for p in group]:
            H.PARTS[name].make()
    else:
        H.pieces(names or GROUPS)
