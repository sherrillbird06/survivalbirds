"""The train halt kit (O0), fully sculpted: every slab, tread, baluster, sleeper, rail, bolt and board
is its own shaped part (part_lib), and the kit's pieces are put together from them.

    blender -b --factory-startup --python assets/blender/scripts/build_halt.py -- parts [name ...]
    blender -b --factory-startup --python assets/blender/scripts/build_halt.py -- pieces

`parts` sculpts and bakes (build/o0/parts, about half a minute each); `pieces` packs the three atlases,
writes assets/export/Zone_Kit/halt and assets/blender/Zone_Halt_*.blend, and prints every piece's parts.

Measured from the photos in docs/references/zones/kit (1 stud = 0.28 m):
  what                      photo                          read                 built, studs
  deck over rail head       halt_63km, GOST 9238           1.10 m               3.90
  deck edge, seen face      halt_63km, by the steps        0.33 m               1.20
  trestle cap, haunched     halt_63km, under the end       ends 45% as deep     1.00, ends 0.45
  steps                     halt_63km, near flight         8 treads, 0.15 m     8 x 0.533, going 0.92
  two flights abreast       halt_63km                      1.4 m each           4.90 each
  fence post                halt_63km, by the steps        1.2 m, capped        4.30 x 0.44
  fence panel               halt_63km, second panel        10 balusters, a gap  10, pitch 0.45
                                                           as wide as a bar     bar 0.25
  name board over table     halt_117km                     0.42 of its height   1.55 over 3.80
  board posts               halt_117km                     80-90 mm square      0.32
  sleepers                  halt_5km, GOST 78              2.7 m, 0.55 m apart  9.60, 2.00 apart
  rail                      R50                            152 x 132 x 70 mm    0.543 x 0.47 x 0.25
  shelter, inside height    bus_stop_varenka, by the bench 5 bench heights      8.00, bench 1.72
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
import part_lib as L
import plant_lib as P
import sheet_lib as S
from part_lib import Part, box, extrude, lathe, soft, step, tube, wander

OUT = os.path.join(S.ROOT, "assets", "export", "Zone_Kit", "halt")
RAIL_HEAD = 0.9  # over the ballast top the pieces stand on
DECK = 0.7  # slab thickness at the bearing
HIGH = RAIL_HEAD + 3.9
TOP = HIGH - DECK  # the trestle's seat
RISE, GOING, TREADS = HIGH / 9, 0.92, 8
GAUGE = 5.43  # 1,520 mm

PARTS = {}


def part(name, *a, **k):
    PARTS[name] = Part(name, *a, **k)


def fade(x, low, high):
    return np.clip((x - low) / (high - low), 0, 1)


def runs(co, n, amount=1.0):
    """Rain down upright faces, wet undersides."""
    upright = 1 - np.abs(n[:, 2])
    streak = step(0.0, 0.5, L.E.fractal(co + 3.3, (1.8, 1.8, 0.14), 4))
    return np.clip((streak * upright * 0.55 + np.clip(-n[:, 2], 0, 1) * 0.5) * amount, 0, 1)


def edge_of(x, half, reach):
    """1 at the ends of a span, 0 further in than `reach`."""
    return 1 - step(0, reach, half - np.abs(x))


def spots(co, places, reach):
    """Rust that weeps down from a few points."""
    out = np.zeros(len(co))
    for x, y, z in places:
        side = np.hypot(co[:, 0] - x, co[:, 1] - y)
        below = z - co[:, 2]
        out = np.maximum(out, np.exp(-((side / 0.20) ** 2)) * step(-0.12, 0.0, below) * np.clip(1 - below / reach, 0, 1))
    return out


def concrete(**k):
    return lambda name, seed: L.concrete(name, seed, **k)


def steel(**k):
    return lambda name, seed: L.steel(name, seed, **k)


def timber(**k):
    return lambda name, seed: L.timber(name, seed, **k)


def plain(*a, **k):
    return lambda name, seed: L.plain(name, seed, *a, **k)


RUST = steel()


def bar(points, r=0.035, sides=5, smooth=0):
    """A ribbed bar: plain in the game mesh, ribbed in the sculpt."""

    def base(bm, cell):
        if cell is None:
            return tube(bm, points, r, sides, smooth)
        path = [np.asarray(p, float) for p in points]
        fine = [path[0]]
        for a, b in zip(path, path[1:]):
            count = max(2, int(np.linalg.norm(b - a) / 0.03))
            fine += [a + (b - a) * i / count for i in range(1, count + 1)]
        tube(bm, fine, [r * (1.12 if i % 3 == 0 else 0.92) for i in range(len(fine))], 10)

    return base


def several(*bases):
    def base(bm, cell):
        for one in bases:
            one(bm, cell)

    return base


# --- The platform ------------------------------------------------------------------------------------


def slab_base(bm):
    """A ribbed deck slab: a thin plate, a deep rib along each long side, a shallow one at each joint."""
    h = 2.46
    extrude(bm, [(-6, -0.5), (-5.62, -0.5), (-5.42, 0.28), (5.42, 0.28), (5.62, -0.5), (6, -0.5), (6, 0.66), (5.96, DECK), (-5.94, DECK), (-6, 0.62)], -h, h)
    for x in (-h, 0.0, h - 0.36):
        box(bm, (x, -5.5, 0.0), (x + 0.36, 5.5, 0.4))


def slab_paint(seed, hazard=False, bars=()):
    def paint(co, n):
        x, y, z = co.T
        up, face = n[:, 2] > 0.55, n[:, 1] < -0.55
        worn = 0.16 * soft(co, 0.55, seed, 3)
        band = np.minimum(y + 4.62, -3.96 - y)
        two = np.where(up, np.clip(0.5 + band * 14, 0, 1) * (0.56 + worn * 1.6), 0)
        nose = np.where(face | (up & (y < -5.35)), np.where(up, np.clip(0.5 + (-5.52 - y) * 14, 0, 1) * 0.45, 0.60 + worn), 0)
        three = np.zeros(len(co))
        if hazard:
            phase = np.abs(((x + z) / 0.9) % 1 - 0.5) - 0.25
            nose = np.where(face, 0, nose)
            two = np.where(face, 0.78 + worn, two)
            three = np.where(face, np.clip(0.5 + phase * 12, 0, 1) * 0.85, 0)
        screed = np.where(up, np.clip(0.5 + (y + 4.9) * 10, 0, 1) * np.clip(0.95 - 0.55 * step(0.12, 0.5, soft(co, 0.42, seed + 9, 4)) - 0.35 * edge_of(x, 2.46, 0.35), 0, 1), 0)
        pool = step(0.0, 0.45, soft(co, 0.35, seed + 4, 4)) * up * 0.6
        damp = np.clip(runs(co, n) + pool + 0.45 * up * edge_of(x, 2.46, 0.5) + 0.35 * face * step(0.1, -0.5, z), 0, 1)
        # the narrow faces inside a joint hold years of black dirt; bare, they shine as a white line
        joint = step(0.35, 0.65, np.abs(n[:, 0])) * step(2.30, 2.42, np.abs(x)) * step(-0.5, 0.2, z)
        nose, two, three = nose * (1 - joint), two * (1 - joint), three * (1 - joint)
        screed, damp = np.maximum(screed, 0.95 * joint), np.maximum(damp, joint)
        return dict(one=nose, two=two, three=three, four=screed, damp=damp, rust=spots(co, bars, 1.3))

    return paint


def slab_moss(co, n):
    """Moss in the joints between slabs and along the back, where nobody walks; none on the stripe."""
    x, y, _ = co.T
    up = np.clip(n[:, 2], 0, 1)
    return up * (0.52 * edge_of(x, 2.46, 0.30) * step(-4.0, 1.0, y) + 0.55 * step(4.6, 5.9, y) + 0.12) - 0.05


def loop(x, y):
    """A lifting eye hammered flat into its pocket."""
    return bar([(x - 0.17, y, 0.60), (x - 0.15, y + 0.04, 0.70), (x, y + 0.13, 0.725), (x + 0.15, y + 0.04, 0.70), (x + 0.17, y, 0.60)], 0.03, 5)


SLABS = {
    # broken edges, cracks, bars showing
    1: dict(cuts=[((-2.55, -6.0, 0.80), (0.75, 0.42, 0.42)), ((2.5, 1.9, 0.76), (0.20, 0.85, 0.16)), ((0.9, -6.08, -0.42), (0.8, 0.22, 0.28))],
            grooves=[(wander((-2.4, 2.6, 0.7), (1.1, 6.0, 0.7), 3), 0.022, 0.07)], bars=[(0.9, -6.0, -0.3)],
            steel=[bar([(0.1, -5.9, -0.37), (1.7, -5.9, -0.37)])]),
    2: dict(cuts=[((0.6, -6.06, 0.74), (1.15, 0.30, 0.40)), ((-2.52, -1.6, 0.76), (0.22, 0.6, 0.18)), ((2.5, 5.9, 0.7), (0.6, 0.55, 0.5)), ((-1.0, 3.0, 0.80), (0.7, 0.9, 0.17))],
            grooves=[(wander((0.4, -5.9, 0.7), (-0.6, -1.0, 0.7), 5, 0.16), 0.02, 0.06)], bars=[(0.3, -6.0, 0.35), (1.1, -6.0, 0.35)],
            steel=[bar([(-0.4, -5.9, 0.42), (1.6, -5.9, 0.42)]), bar([(0.4, -5.95, 0.42), (0.4, -5.3, 0.42)]), bar([(1.05, -6.1, 0.38), (1.05, -5.3, 0.42)])]),
    3: dict(cuts=[((2.55, -5.2, 0.78), (0.30, 0.85, 0.34)), ((-2.52, 3.6, 0.76), (0.2, 1.1, 0.16)), ((1.2, 0.4, 0.82), (0.95, 0.65, 0.18)), ((-1.6, -6.05, 0.75), (0.32, 0.18, 0.2))],
            grooves=[(wander((-2.4, -2.0, 0.7), (2.4, -3.1, 0.7), 8, 0.14), 0.024, 0.08)], bars=[], steel=[]),
    4: dict(cuts=[((-2.5, -6.02, 0.74), (0.55, 0.35, 0.35)), ((1.5, -6.06, -0.45), (0.6, 0.25, 0.3)), ((2.52, 3.2, 0.77), (0.2, 0.7, 0.18))],
            grooves=[(wander((2.4, 0.3, 0.7), (0.2, 6.0, 0.7), 12, 0.15), 0.02, 0.06)], bars=[(1.5, -6.0, -0.3)], steel=[bar([(0.9, -5.9, -0.38), (2.2, -5.9, -0.38)])]),
}
for i, s in SLABS.items():
    pockets = [((x, y, 0.76), (0.27, 0.22, 0.17)) for x, y in ((-1.7, 4.4), (1.7, 4.4), (1.7, -3.2))]
    part(f"Slab{i}", concrete(one="#A39D8E", two="#957B3C", coat3="#33322E"), slab_base, tris=2200, voxel=0.036, arris=0.035,
         cuts=s["cuts"] + pockets, grooves=[([(-2.5, -4.9, 0.7), (2.5, -4.9, 0.7)], 0.035, 0.05)] + s["grooves"],
         warp=lambda co, i=i: co - np.stack([0 * co[:, 0]] * 2 + [0.035 * np.exp(-((co[:, 1] - (i - 2)) / 2.6) ** 2) * (co[:, 2] > 0.5)], axis=1),
         paint=slab_paint(i, i == 4, s["bars"]), moss=slab_moss, texels=104,
         extras=[(several(*[loop(x, y) for x, y in ((-1.7, 4.4), (1.7, 4.4), (1.7, -3.2))], *s["steel"]), RUST)])


def trestle_base(bm):
    extrude(bm, [(-5, TOP - 0.45), (-3.85, TOP - 1.0), (3.85, TOP - 1.0), (5, TOP - 0.45), (5, TOP), (-5, TOP)], -0.72, 0.72)
    for y in (-3.05, 3.05):
        box(bm, (-0.5, y - 0.5, -1.0), (0.5, y + 0.5, TOP - 0.8), 0.09, axis="z")
        for z, grow in ((-1.0, 0.95), (0.0, 0.80)):  # the cup it stands in
            box(bm, (-grow, y - grow, z - 0.5), (grow, y + grow, z + 0.28), 0.12, axis="z")


def trestle_paint(seed, bars):
    def paint(co, n):
        z = co[:, 2]
        end = np.abs(co[:, 1]) > 3.8
        phase = np.abs(((co[:, 1] + z) / 0.8) % 1 - 0.5) - 0.25
        band = np.where(end & (np.abs(n[:, 2]) < 0.75) & (z > TOP - 1), 0.46 + 0.2 * soft(co, 0.7, seed, 3), 0)
        damp = np.clip(runs(co, n, 0.9) + 0.75 * np.exp(-np.clip(z, 0, None) / 0.55) + 0.4 * step(TOP - 0.35, TOP, z), 0, 1)
        return dict(two=band, three=np.where(band > 0, np.clip(0.5 + phase * 12, 0, 1) * 0.55, 0), damp=damp, rust=spots(co, bars, 2.0))

    return paint


def foot_moss(co, n):
    return 0.62 * np.exp(-np.clip(co[:, 2], 0, None) / 0.35) * (0.4 + 0.6 * np.clip(n[:, 2], 0, 1)) + 0.12 * np.clip(n[:, 1], 0, 1)


def cage(x, y, lo, hi, reach=0.36):
    """What shows where a post has burst: two bars and the ties round them."""
    ties = [bar([(x - reach * s, y, z), (x, y, z), (x, y + reach * t, z)], 0.02, 4) for z in np.arange(lo + 0.2, hi, 0.45) for s, t in ((np.sign(x), -np.sign(y)),)]
    return several(bar([(x, y, lo), (x * 1.04, y * 1.005, (lo + hi) / 2), (x, y, hi)], 0.045), *ties)


for i, (cuts, bars, cages) in enumerate((
    ([((0.55, -3.6, 1.5), (0.26, 0.28, 1.0)), ((-0.72, -4.6, TOP - 0.1), (0.4, 0.6, 0.3)), ((0.75, 1.2, TOP - 1.0), (0.24, 0.9, 0.22))], [(0.45, -3.5, 1.4)], [(0.41, -3.46, 0.6, 2.4)]),
    ([((-0.52, 3.58, 0.9), (0.25, 0.26, 0.75)), ((0.7, 4.7, TOP - 0.1), (0.35, 0.45, 0.35)), ((0.5, -2.5, 2.3), (0.16, 0.2, 0.5)), ((-0.75, -2.0, TOP - 1.0), (0.26, 1.1, 0.24))], [(-0.45, 3.5, 0.9)], [(-0.41, 3.46, 0.3, 1.6)]),
)):
    part(f"Trestle{i + 1}", concrete(two="#957B3C", coat3="#33322E"), trestle_base, tris=2400, voxel=0.036, arris=0.035, cuts=cuts, texels=104,
         grooves=[(wander((0.73, 0.4, TOP), (0.73, -0.3, TOP - 1.0), i + 4, 0.07), 0.018, 0.05)], paint=trestle_paint(i, bars), moss=foot_moss,
         extras=[(several(*[cage(*c) for c in cages]), RUST)])


def tread_base(bm):
    r, g = RISE, GOING
    extrude(bm, [(0.02, r - 0.17), (0.10, r - 0.21), (0.10, 0.0), (0.27, 0.0), (0.31, r - 0.21), (g + 0.08, r - 0.21), (g + 0.08, r), (0.05, r), (0.0, r - 0.05)], -2.45, 2.45)


def tread_warp(seed):
    lane = 0.3 * math.sin(seed * 2.1)

    def warp(co):
        """Feet wear the nosing hollow where they fall."""
        dish = 0.055 * np.exp(-(((co[:, 0] - lane) / 1.0) ** 2)) * np.exp(-co[:, 1] / 0.45) * step(0.25, RISE, co[:, 2])
        return co - np.stack([0 * dish, 0 * dish, dish], axis=1)

    return warp


for i, cuts in enumerate((
    [((-1.9, 0.0, RISE), (0.4, 0.13, 0.12)), ((0.7, -0.02, RISE), (0.35, 0.09, 0.1))],
    [((2.45, 0.05, RISE - 0.05), (0.6, 0.32, 0.28)), ((-0.8, 0.0, RISE), (0.25, 0.1, 0.09))],
    [((0.2, -0.02, RISE), (0.85, 0.16, 0.13)), ((-2.45, 0.5, RISE), (0.2, 0.4, 0.12))],
    [((-2.4, 0.0, RISE - 0.02), (0.75, 0.42, 0.34)), ((1.6, 0.0, RISE), (0.3, 0.1, 0.12))],
)):
    part(f"Tread{i + 1}", concrete(tint="#8A8172"), tread_base, tris=560, voxel=0.03, arris=0.045, cuts=cuts, warp=tread_warp(i + 1), texels=104,
         paint=lambda co, n: dict(damp=np.clip(runs(co, n) + 0.5 * (n[:, 2] > 0.5) * step(0.5, 0.95, co[:, 1]) + 0.35 * edge_of(co[:, 0], 2.45, 0.7), 0, 1), soot=0.45 * (n[:, 2] > 0.5) * edge_of(co[:, 0], 2.45, 1.2)),
         moss=lambda co, n: np.clip(n[:, 2], 0, 1) * (0.58 * step(0.72, 0.95, co[:, 1]) + 0.42 * edge_of(co[:, 0], 2.45, 0.5)),
         extras=[(bar([(-2.4, 0.13, RISE - 0.10), (2.4, 0.13, RISE - 0.10)], 0.03), RUST)] if i in (1, 3) else ())


def stringer_base(bm):
    top = []
    for i in range(TREADS):
        z = i * RISE + RISE - 0.21
        top += [(i * GOING + 0.29, z), ((i + 1) * GOING + 0.29, z)]
    end = top[-1][0]
    extrude(bm, [(0.29, -0.7)] + top + [(end, top[-1][1] - 1.0), (1.6, -0.7)], -0.2, 0.2)


part("Stringer", concrete(one="#A39D8E"), stringer_base, tris=900, arris=0.045, texels=104,
     cuts=[((0.2, 2.3, 1.0), (0.2, 0.35, 0.4)), ((-0.2, 5.2, 2.5), (0.16, 0.6, 0.3))],
     paint=lambda co, n: dict(one=(np.abs(n[:, 0]) > 0.6) * (0.50 + 0.2 * soft(co, 0.8, 2, 3)), damp=np.clip(runs(co, n) + 0.8 * np.exp(-np.clip(co[:, 2], 0, None) / 0.5), 0, 1), rust=spots(co, [(0.2, 2.3, 1.0)], 0.9)),
     moss=foot_moss, extras=[(bar([(0.12, 1.7, 0.72), (0.12, 2.9, 1.42)], 0.04), RUST)])


# --- The fence, cast in concrete ------------------------------------------------------------------------

CREAM = "#A89E82"


def post_base(bm):
    box(bm, (-0.22, -0.22, -0.4), (0.22, 0.22, 4.08), 0.045, axis="z")
    for lo, hi, z0, z1 in ((0.28, 0.28, 4.05, 4.20), (0.24, 0.24, 4.18, 4.26), (0.15, 0.15, 4.24, 4.33)):
        box(bm, (-lo, -lo, z0), (hi, hi, z1), 0.03, axis="z")


def post_paint(seed):
    def paint(co, n):
        z = co[:, 2]
        front = (n[:, 1] < -0.6) & (z < 4.0)
        hold = 0.62 + 0.22 * soft(co, 0.9, seed, 3) - 0.45 * np.exp(-np.clip(z, 0, None) / 0.5)
        return dict(one=np.where(front, 0, hold), two=np.where(front, hold, 0), damp=np.clip(runs(co, n, 0.7) + 0.7 * np.exp(-np.clip(z, 0, None) / 0.5), 0, 1), rust=spots(co, [(-0.2, -0.2, 2.4)] if seed == 2 else [], 1.6))

    return paint


for i, (cuts, extra) in enumerate((
    ([((0.24, -0.2, 0.3), (0.13, 0.14, 0.5)), ((-0.25, 0.24, 4.12), (0.14, 0.12, 0.12))], ()),
    ([((-0.24, -0.24, 1.9), (0.17, 0.17, 0.9)), ((0.26, 0.2, 4.15), (0.2, 0.2, 0.16))], [(cage(-0.14, -0.14, 1.1, 2.7, 0.2), RUST)]),
    ([((0.2, 0.24, 2.9), (0.12, 0.12, 0.4)), ((-0.22, -0.2, 0.1), (0.15, 0.14, 0.35)), ((0.26, -0.26, 4.14), (0.12, 0.12, 0.1))], ()),
)):
    part(f"FencePost{i + 1}", concrete(one=CREAM, two="#44473F"), post_base, tris=420, voxel=0.024, arris=0.03, cuts=cuts, paint=post_paint(i + 1), extras=extra,
         warp=lambda co, i=i: co + np.stack([0.012 * (i - 1) * co[:, 2], 0.008 * np.sin(co[:, 2] * 0.8 + i), 0 * co[:, 0]], axis=1),
         moss=lambda co, n: 0.45 * np.clip(n[:, 2], 0, 1) + 0.3 * np.exp(-np.clip(co[:, 2], 0, None) / 0.3))


def panel_paint(seed, hold=0.64):
    return lambda co, n: dict(one=hold + 0.24 * soft(co, 1.1, seed, 3) - 0.10 * (n[:, 2] > 0.6), damp=runs(co, n, 0.8))


for i, cuts in enumerate((
    [((0.4, -0.16, 0.16), (0.5, 0.10, 0.10)), ((-1.7, 0.15, -0.15), (0.3, 0.1, 0.1))],
    [((-0.9, -0.15, 0.17), (0.25, 0.09, 0.08)), ((1.3, 0.14, 0.16), (0.6, 0.10, 0.12))],
    [((1.8, -0.15, -0.16), (0.45, 0.12, 0.12)), ((-0.2, 0.16, 0.16), (0.2, 0.08, 0.08))],
)):
    part(f"FenceRail{i + 1}", concrete(one=CREAM), lambda bm: box(bm, (-2.34, -0.15, -0.16), (2.34, 0.15, 0.16), 0.035), tris=300, voxel=0.024, arris=0.028, cuts=cuts,
         paint=panel_paint(i + 20), warp=lambda co, i=i: co - np.stack([0 * co[:, 0], 0.01 * np.sin(co[:, 0] + i), 0.02 * np.cos(co[:, 0] * 0.65)], axis=1),
         extras=[(bar([(0.0, -0.10, 0.10), (0.85, -0.10, 0.10)], 0.022, 4), RUST)] if i == 0 else (), moss=lambda co, n: 0.40 * np.clip(n[:, 2], 0, 1))

for i, cuts in enumerate((
    [((0.13, -0.09, 1.9), (0.06, 0.07, 0.3))],
    [((-0.13, -0.09, 0.7), (0.08, 0.08, 0.35)), ((0.12, 0.09, 2.2), (0.05, 0.06, 0.2))],
    [((0.12, 0.08, 1.2), (0.07, 0.07, 0.5))],
    [((-0.12, -0.1, 2.0), (0.10, 0.09, 0.22)), ((0.13, -0.08, 0.4), (0.05, 0.06, 0.25))],
    [],
)):
    part(f"Baluster{i + 1}", concrete(one=CREAM), lambda bm: box(bm, (-0.125, -0.085, 0), (0.125, 0.085, 2.72), 0.03, axis="z"), tris=150, voxel=0.02, arris=0.022, cuts=cuts,
         paint=panel_paint(i + 30, 0.60), warp=lambda co, i=i: co + np.stack([0.012 * np.sin(co[:, 2] * 1.1 + i * 2), 0.010 * np.sin(co[:, 2] * 0.9 + i), 0 * co[:, 0]], axis=1),
         extras=[(bar([(-0.075, -0.05, 0.35), (-0.078, -0.05, 0.7), (-0.075, -0.05, 1.05)], 0.03, 5), RUST)] if i == 1 else ())

for name, top, bend_ in (("Stub1", 0.85, (0.35, -0.25)), ("Stub2", 0.45, (-0.2, 0.4))):  # what is left of a broken bar
    part(name, concrete(one=CREAM), lambda bm, top=top: box(bm, (-0.125, -0.085, 0), (0.125, 0.085, top), 0.03, axis="z"), tris=130, voxel=0.02, arris=0.022,
         cuts=[((0.03, 0.0, top + 0.02), (0.2, 0.16, 0.16)), ((-0.1, 0.05, top - 0.12), (0.12, 0.1, 0.14))], paint=panel_paint(40, 0.5),
         extras=[(bar([(0, 0, 0.1), (0, 0, top), (bend_[0] * 0.3, bend_[1] * 0.3, top + 0.35), (bend_[0], bend_[1], top + 0.62)], 0.026, 5), RUST)])


# --- The shelter -------------------------------------------------------------------------------------------


def wall_base(half, window=None):
    def base(bm):
        """A cast panel: smooth inside (-y), ribbed outside (+y)."""
        if window is None:
            box(bm, (-half, -0.25, -0.3), (half, 0.06, 8.0))
        else:
            x0, x1, z0, z1 = window
            for lo, hi in (((-half, -0.3), (x0, 8.0)), ((x1, -0.3), (half, 8.0)), ((x0 - 0.1, -0.3), (x1 + 0.1, z0)), ((x0 - 0.1, z1), (x1 + 0.1, 8.0))):
                box(bm, (lo[0], -0.25, lo[1]), (hi[0], 0.06, hi[1]))
            for lo, hi in (((x0 - 0.28, z0 - 0.28), (x0, z1 + 0.28)), ((x1, z0 - 0.28), (x1 + 0.28, z1 + 0.28)), ((x0 - 0.28, z1), (x1 + 0.28, z1 + 0.28))):
                box(bm, (lo[0], 0.0, lo[1]), (hi[0], 0.30, hi[1]))
            extrude(bm, [(-0.33, z0 - 0.04), (-0.33, z0 - 0.2), (0.44, z0 - 0.26), (0.44, z0 - 0.12), (0.2, z0 + 0.02), (-0.2, z0 + 0.02)], x0 - 0.36, x1 + 0.36)
        for z0, z1 in ((-0.3, 0.45), (2.62, 2.92), (5.30, 5.60), (7.62, 8.0)):
            box(bm, (-half, 0.0, z0), (half, 0.25, z1), 0.05)
        uprights = [-half, half - 0.42] + ([-0.21] if window is None else [])
        for x in uprights:
            box(bm, (x, 0.0, -0.3), (x + 0.42, 0.25, 8.0), 0.05, axis="z")

    return base


def wall_paint(seed, half, bars=(), window=None):
    def paint(co, n):
        x, z = co[:, 0], co[:, 2]
        inner = n[:, 1] < 0.3
        leak = np.exp(-(((x - half * 0.55 * math.sin(seed)) / 0.8) ** 2)) * step(1.0, 8.0, z)
        hold = 0.86 + 0.26 * soft(co, 0.45, seed, 4) - 0.75 * np.exp(-np.clip(z, 0, None) / 0.8) - 0.40 * leak - 0.12 * edge_of(x, half, 0.35)
        if window:
            x0, x1, z0, z1 = window
            under = (x > x0 - 0.2) & (x < x1 + 0.2) & (z < z0)
            hold = hold - 0.22 * under * np.exp(-(z0 - z) / 0.9)
        dado = np.clip(0.5 + (3.35 - z) * 14, 0, 1)
        lined = np.clip(0.5 + (0.05 - np.abs(z - 3.42)) * 30, 0, 1)  # the painter's line over the dado
        weather = 0.10 * ~inner
        one = np.minimum(hold - weather, 1.0)
        return dict(one=one, two=np.minimum(one * dado * 1.02, one), three=np.where(inner, np.minimum(lined, one), 0),
                    damp=np.clip(runs(co, n, 0.7) + 0.7 * leak + 0.8 * np.exp(-np.clip(z, 0, None) / 0.5), 0, 1),
                    rust=spots(co, bars, 2.2), soot=0.5 * inner * step(6.4, 8.0, z))

    return paint


def wall_moss(co, n):
    return ~(n[:, 1] < 0.3) * (0.62 * np.exp(-np.clip(co[:, 2], 0, None) / 0.45) + 0.40 * np.clip(n[:, 2], 0, 1)) + 0.0


WALL_COATS = concrete(one="#ABA48F", two="#53624F", coat3="#6E5A44")
WINDOW = (-1.3, 1.1, 3.7, 6.1)
for name, half, window, cuts, grooves, bars, metal in (
    ("Wall1", 3.5, None, [((-3.5, -0.28, 0.1), (0.7, 0.24, 1.0)), ((2.0, -0.28, 7.95), (0.7, 0.2, 0.35)), ((1.2, -0.30, 1.6), (0.8, 0.13, 0.55))],
     [(wander((2.0, -0.25, 7.8), (0.6, -0.25, 3.0), 3, 0.2, 22), 0.02, 0.06)], [(-3.2, -0.25, 0.6)],
     [bar([(-3.36, -0.15, -0.2), (-3.36, -0.15, 1.3)]), bar([(-3.5, -0.13, 0.35), (-2.7, -0.13, 0.35)], 0.028)]),
    ("Wall2", 3.5, None, [((3.5, 0.24, 1.7), (0.4, 0.22, 0.9)), ((-0.8, -0.31, 0.2), (1.3, 0.16, 0.75)), ((-2.6, -0.30, 4.6), (0.55, 0.11, 0.4))],
     [(wander((-3.4, -0.25, 5.8), (-1.2, -0.25, 1.0), 6, 0.2, 22), 0.02, 0.06)], [(3.3, 0.25, 1.7), (-0.8, -0.25, 0.5)],
     [bar([(3.36, 0.14, 0.9), (3.36, 0.14, 2.5)]), bar([(-1.9, -0.18, 0.4), (0.3, -0.18, 0.4)], 0.028)]),
    ("Side1", 3.0, WINDOW, [((-3.0, -0.25, 0.5), (0.45, 0.28, 1.2)), ((1.12, -0.28, 3.66), (0.5, 0.2, 0.35)), ((-1.3, 0.30, 6.2), (0.35, 0.16, 0.35)), ((3.0, 0.2, 6.9), (0.3, 0.3, 0.6))],
     [(wander((1.1, -0.25, 3.7), (2.4, -0.25, 0.2), 9, 0.16, 18), 0.022, 0.06)], [(-2.85, -0.2, 0.8), (1.1, 0.3, 3.6), (-1.3, 0.3, 3.6)],
     [bar([(-2.84, -0.12, -0.2), (-2.84, -0.12, 1.6)]), bar([(-3.0, -0.10, 0.9), (-2.3, -0.10, 0.9)], 0.028)]),
):
    part(name, WALL_COATS, wall_base(half, window), tris=2600, voxel=0.036, arris=0.035, cuts=cuts, grooves=grooves, texels=104,
         paint=wall_paint(len(name) + half * 3 + (name == "Wall2"), half, bars, window), moss=wall_moss, extras=[(several(*metal), RUST)])


def roof_base(bm):
    extrude(bm, [(-4.5, -0.34), (-4.12, -0.34), (-4.02, 0.0), (4.5, 0.0), (4.5, 0.5), (-4.44, 0.58), (-4.5, 0.52)], -3.995, 3.995)


def roof_relief(co, n):
    """Board marks under it, two laps of felt on top."""
    x, y, z = co.T
    boards = -0.025 * (np.abs((y / 0.55) % 1 - 0.5) > 0.47) * (n[:, 2] < -0.7)
    lap = sum(0.045 * step(0.0, 0.03, y + d + 0.05 * np.sin(x * 1.7 + d)) * step(1.2, 0.2, y + d) for d in (3.0, 0.0, -3.0))
    return boards + lap * (n[:, 2] > 0.7)


def roof_paint(seed, stain, bars):
    sx, sy, wide = stain

    def paint(co, n):
        x, y, z = co.T
        up, under, face = n[:, 2] > 0.6, n[:, 2] < -0.6, np.abs(n[:, 2]) <= 0.6
        felt = np.where(up, np.clip(0.5 + (4.25 - np.abs(y) + 0.12 * soft(co, 1.5, seed + 3, 4)) * 6, 0, 1) * (1.0 - 0.6 * step(0.25, 0.55, soft(co, 0.4, seed + 5, 4))), 0)
        off = np.hypot(x - sx, y - sy)
        ring = np.exp(-((off + 0.2 * soft(co, 0.8, seed + 7, 3) - wide) ** 2) / 0.02) + 0.6 * step(wide, 0.4, off)
        return dict(one=np.where(under, 0.62 + 0.3 * soft(co, 0.5, seed + 2, 4) - 0.6 * ring, 0), two=np.where(face, 0.52 + 0.25 * soft(co, 0.8, seed + 4, 3), 0), four=felt,
                    damp=np.clip(runs(co, n, 0.8) + 0.8 * ring * under + 0.5 * up * step(0, 0.4, soft(co, 0.4, seed + 9, 4)), 0, 1), rust=spots(co, bars, 0.8) + 0.4 * ring * under)

    return paint


ROOFS = {  # what broke, the bars that show, and where the leak has stained the ceiling (x, y, how wide)
    1: dict(cuts=[((-1.4, -4.55, -0.30), (1.4, 0.32, 0.30)), ((3.3, -4.5, 0.5), (0.7, 0.3, 0.28)), ((-3.9, 2.4, 0.0), (0.3, 0.9, 0.2))], stain=(1.3, -0.6, 1.3), rust=[(-1.4, -4.4, 0.1)],
            steel=[bar([(-2.7, -4.38, -0.22), (-0.1, -4.38, -0.22)]), *[bar([(x, -4.40, -0.24), (x, -4.38, 0.2)], 0.022, 4) for x in (-2.0, -1.4, -0.8)]]),
    2: dict(cuts=[((3.95, -4.5, 0.05), (0.95, 0.50, 0.75)), ((-0.6, -4.58, 0.52), (0.45, 0.22, 0.17)), ((0.4, 4.5, 0.1), (1.5, 0.28, 0.22))], stain=(-1.9, 1.4, 1.8), rust=[(3.4, -4.4, 0.0), (3.7, -4.3, -0.2)],
            steel=[bar([(2.6, -4.34, -0.16), (3.5, -4.33, -0.18), (4.05, -4.46, -0.42)]), bar([(2.7, -4.30, 0.24), (3.7, -4.31, 0.22)]), bar([(3.3, -4.36, -0.18), (3.3, -4.30, 0.26)], 0.022, 4), bar([(3.62, -4.6, 0.02), (3.62, -3.6, 0.02)])]),
}
for i, r in ROOFS.items():
    part(f"Roof{i}", concrete(one="#A7A190", two="#566353"), roof_base, tris=2600, voxel=0.040, arris=0.035, texels=96, relief=roof_relief, paint=roof_paint(11 * (i - 1), r["stain"], r["rust"]),
         cuts=r["cuts"], grooves=[([(-4, -3.8, 0.0), (4, -3.8, 0.0)], 0.05, 0.06)],
         moss=lambda co, n: np.clip(n[:, 2], 0, 1) * (0.30 + 0.32 * step(1.5, 4.2, co[:, 1]) + 0.22 * edge_of(co[:, 0], 3.98, 0.6)), extras=[(several(*r["steel"]), RUST)])


def grille(bm, cell):
    """The rising sun every Soviet window wore: a frame and bars fanned from a corner."""
    sides = 10 if cell else 4
    x0, x1, z0, z1 = -1.2, 1.2, -1.2, 1.2
    for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        flat = a[1] == b[1]  # the uprights stand between the two flat bars
        grow = (0.05, 0.05) if flat else (0.043, -0.045)
        deep = 0.03 if flat else 0.037
        box(bm, (min(a[0], b[0]) - grow[0], -deep, min(a[1], b[1]) - grow[1]), (max(a[0], b[0]) + grow[0], deep, max(a[1], b[1]) + grow[1]), cell=cell, axis="x" if flat else "z")
    for i, a in enumerate((9, 27, 45, 63, 81)):
        way = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        far = min(2.4 / max(way[0], 1e-6), 2.4 / max(way[1], 1e-6))
        kink = 0.22 if i == 2 else 0.0
        points = [(x0 + way[0] * t, -kink * math.sin(math.pi * (t - 0.6) / (far - 0.6)) if kink else 0, z0 + way[1] * t) for t in np.linspace(0.6, far, 9 if kink or cell else 2)]
        tube(bm, points, 0.035, sides)
    arc = [(x0 + 0.62 * math.cos(t), 0, z0 + 0.62 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 16 if cell else 6)]
    tube(bm, arc, 0.035, sides)


part("Grille", steel(paint="#6E6B60", level=0.8), grille, voxel=None, cell=0.04, relief=lambda co, n: 0.006 * soft(co, 6, 3, 4),
     paint=lambda co, n: dict(one=0.55 + 0.25 * soft(co, 1.4, 4, 3), rust=0.2))


def plank(length, width, thick):
    return lambda bm: box(bm, (-length / 2, -width / 2, -thick / 2), (length / 2, width / 2, thick / 2), 0.02)


def wood_relief(seed, amount=0.022):
    def relief(co, n):
        along = np.abs(n[:, 0]) < 0.6
        return along * amount * (L.E.fractal(co + seed * 3.1, (0.5, 9, 9), 4) + 0.6 * L.E.fractal(co + seed, (0.25, 3.5, 3.5), 3))

    return relief


def wood_paint(length, one=0.0, damp=0.0, runs_=()):
    def paint(co, n):
        ends = (np.abs(n[:, 0]) > 0.7) & (length / 2 - np.abs(co[:, 0]) < 0.12)
        near = edge_of(co[:, 0], length / 2, 0.5)
        return dict(one=(one + 0.25 * soft(co, 1.0, length, 3) - 0.35 * near) * (one > 0), broken=ends.astype(float), damp=np.clip(damp + 0.5 * near, 0, 1), rust=spots_flat(co, runs_))

    return paint


def spots_flat(co, places):
    out = np.zeros(len(co))
    for x, y in places:
        out = np.maximum(out, np.exp(-(((co[:, 0] - x) / 0.22) ** 2) - ((co[:, 1] - y) / 0.10) ** 2))
    return out


def splits(length, half, z, seed, count=2):
    """Checks that run in from the ends with the grain."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(count):
        end = -1 if i % 2 else 1
        y = rng.uniform(-0.7, 0.7) * half
        reach = rng.uniform(0.18, 0.5) * length
        out.append((wander((end * length / 2, y, z), (end * (length / 2 - reach), y + rng.uniform(-0.12, 0.12) * half, z), seed + i, 0.02, 10), rng.uniform(0.016, 0.028), rng.uniform(0.05, 0.09)))
    return out


def bolts(places, r=0.06, up=0.045):
    """Coach-bolt heads on washers, facing +z."""
    def base(bm, cell):
        for x, y, z in places:
            lathe(bm, [(0, z - 0.02), (r * 1.5, z - 0.02), (r * 1.5, z + 0.012), (r, z + 0.014), (r * 0.9, z + up * 0.7), (r * 0.5, z + up), (0, z + up)], 16 if cell else 6, (x, y, 0))

    return base


for i in range(3):
    part(f"BenchPlank{i + 1}", timber(paint="#53624F", tint="#857C6E"), plank(10.2, 0.42, 0.17), tris=420, voxel=0.024, arris=0.03,
         cuts=[[((5.1, -0.2, 0.05), (0.5, 0.16, 0.16))], [((-1.2, -0.23, 0.08), (0.5, 0.08, 0.10))], [((-5.1, 0.2, 0.0), (0.35, 0.18, 0.2)), ((2.4, 0.22, 0.08), (0.4, 0.07, 0.1))]][i],
         warp=lambda co, i=i: co + np.stack([0 * co[:, 0], (0.03, -0.02, 0.04)[i] * np.sin(co[:, 0] * 0.35 + i), -0.05 * (1 - np.abs((np.abs(co[:, 0]) / 2.1) % 2 - 1)) + 0.03 * co[:, 1] * (i - 1)], axis=1),
         grooves=splits(10.2, 0.2, 0.085, i + 3), relief=wood_relief(i, 0.016), paint=wood_paint(10.2, 0.60, 0.1, [(-4.2, 0), (0, 0), (4.2, 0)]),
         extras=[(bolts([(-4.2, 0.02, 0.085), (0, -0.02, 0.05), (4.2, 0.01, 0.085)]), RUST)])

part("BenchLeg", concrete(one="#53624F"), lambda bm: extrude(bm, [(-0.62, -0.1), (0.62, -0.1), (0.62, 0.12), (0.42, 0.3), (0.42, 1.2), (0.60, 1.36), (0.60, 1.52), (-0.60, 1.52), (-0.60, 1.36), (-0.42, 1.2), (-0.42, 0.3), (-0.62, 0.12)], -0.16, 0.16),
     tris=420, voxel=0.024, arris=0.03, cuts=[((0.16, -0.6, 1.5), (0.14, 0.2, 0.18)), ((-0.16, 0.62, 0.05), (0.2, 0.2, 0.18))],
     paint=lambda co, n: dict(one=0.58 + 0.25 * soft(co, 1.0, 6, 3) - 0.6 * np.exp(-np.clip(co[:, 2], 0, None) / 0.35), damp=np.clip(runs(co, n) + 0.6 * np.exp(-co[:, 2] / 0.3), 0, 1)))


# --- The track --------------------------------------------------------------------------------------------------

SEAT = GAUGE / 2 + 0.125  # the rail's middle line

for i in range(5):
    rng = np.random.default_rng(60 + i)
    part(f"Sleeper{i + 1}", timber(tint="#6A6155", dark="#38312A", tar=0.55), plank(9.6, 0.88, 0.56), tris=760, voxel=0.034, arris=0.07, texels=104,
         cuts=[((s * 4.8, rng.uniform(-0.4, 0.4), 0.28), (rng.uniform(0.3, 0.8), rng.uniform(0.16, 0.34), rng.uniform(0.12, 0.3))) for s in (-1, 1)] + [((rng.uniform(-1.6, 1.6), rng.choice((-0.46, 0.46)), 0.28), (rng.uniform(0.6, 1.3), 0.14, 0.14))],
         warp=lambda co, a=rng.uniform(-0.05, 0.05), b=rng.uniform(-0.03, 0.03): co + np.stack([0 * co[:, 0], a * np.sin(co[:, 0] * 0.33 + 0.4), b * np.cos(co[:, 0] * 0.4)], axis=1),
         grooves=splits(9.6, 0.4, 0.28, 70 + i * 5, 5), relief=wood_relief(i + 5, 0.034),
         paint=wood_paint(9.6, 0, 0.35, [(-SEAT, 0), (SEAT, 0)]), moss=lambda co, n, s=i: np.clip(n[:, 2], 0, 1) * (0.34 * edge_of(co[:, 0], 4.8, 1.6) + 0.12))

RAIL = [(-0.235, 0), (0.235, 0), (0.235, 0.035), (0.14, 0.066), (0.05, 0.10), (0.03, 0.15), (0.028, 0.37), (0.05, 0.405), (0.12, 0.43), (0.125, 0.46), (0.122, 0.515), (0.09, 0.538), (0.0, 0.543),
        (-0.09, 0.538), (-0.122, 0.515), (-0.125, 0.46), (-0.12, 0.43), (-0.05, 0.405), (-0.028, 0.37), (-0.03, 0.15), (-0.05, 0.10), (-0.14, 0.066), (-0.235, 0.035)]
for i in range(2):
    part(f"Rail{i + 1}", steel(base="#5E3C27", polish="#8F857A"), lambda bm, cell: extrude(bm, RAIL, -4.99, 4.99, cell=cell or 3.4), voxel=None, cell=0.036, texels=104,
         relief=lambda co, n, i=i: -0.016 * step(0.15, 0.6, soft(co, 3.0, i, 4)) + 0.007 * soft(co, 9.0, i + 2, 3),
         warp=lambda co, i=i: co + np.stack([0 * co[:, 0], (0.012, -0.015)[i] * np.sin(co[:, 0] * 0.62), 0 * co[:, 0]], axis=1),
         paint=lambda co, n: dict(three=step(0.50, 0.54, co[:, 2]) * (0.62 - 0.9 * np.abs(co[:, 1] + 0.02) / 0.125 * 0.3), soot=0.6 * step(0.12, 0.0, co[:, 2])))


def tie_plate(bm, cell):
    c = cell and 0.03
    box(bm, (-0.31, -0.58, 0.0), (0.31, 0.58, 0.05), 0.012, c)
    for y in (-0.29, 0.29):
        box(bm, (-0.295, y - 0.04, 0.03), (0.295, y + 0.04, 0.085), 0.012, c)
    for x, y in ((0.16, -0.37), (-0.17, 0.37), (0.12, 0.40), (-0.12, -0.50)):  # dog spikes, one half drawn
        tall = 0.26 if (x, y) == (-0.17, 0.37) else 0.15
        box(bm, (x - 0.035, y - 0.035, 0.02), (x + 0.035, y + 0.035, tall - 0.03), cell=c)
        inward = 0.07 if abs(y) < 0.45 else 0.02
        lo, hi = (y - 0.055 - (inward if y > 0 else 0), y + 0.055 + (inward if y < 0 else 0))
        box(bm, (x - 0.06, lo, tall - 0.055), (x + 0.06, hi, tall), 0.014, c)


part("TiePlate", RUST, tie_plate, voxel=None, relief=lambda co, n: -0.010 * step(0.1, 0.6, soft(co, 5.0, 2, 3)), paint=lambda co, n: dict(soot=0.5 * (n[:, 2] > 0.5)))


def fishplate(bm, cell):
    c = cell and 0.03
    extrude(bm, [(0.03, 0.10), (0.13, 0.07), (0.15, 0.10), (0.075, 0.16), (0.075, 0.34), (0.12, 0.40), (0.10, 0.425), (0.03, 0.40)], -1.35, 1.35, cell=c)
    for x in (-1.0, -0.36, 0.36, 1.0):
        s = 16 if cell else 6
        tube(bm, [(x, 0.06, 0.25), (x, 0.115, 0.25)], 0.085, s)
        tube(bm, [(x, 0.10, 0.25), (x, 0.19, 0.25)], 0.062, 6)
        tube(bm, [(x, 0.18, 0.25), (x, 0.25, 0.25)], 0.034, s)


part("Fishplate", RUST, fishplate, voxel=None, relief=lambda co, n: -0.010 * step(0.1, 0.6, soft(co, 5.0, 4, 3)), paint=lambda co, n: dict(rust=0.4))


# --- The boards --------------------------------------------------------------------------------------------------------

WIDE, TALL, NAME = 7.6, 3.8, 1.55
GREY = "#5B605C"


def picture(name, lines, wide, tall, extra=None, px=256):
    """Lettering as a map in the cache. lines = [(text, x, foot from the top, size)] in studs."""
    import blf
    import imbuf

    w, h = int(wide * px), int(tall * px)
    os.makedirs(L.CACHE, exist_ok=True)
    path = os.path.join(L.CACHE, name + "_letters.png")
    sheet = imbuf.new((w, h))
    blf.color(0, 1, 1, 1, 1)
    with blf.bind_imbuf(0, sheet):
        for text, x, y, size in lines:
            blf.size(0, size * px)
            blf.position(0, x * px, h - y * px, 0)
            blf.draw_buffer(0, text)
    imbuf.write(sheet, filepath=path)
    out = S.load(path)
    out = out[..., 3] if out.shape[2] == 4 and out[..., 3].min() < 0.5 else out[..., 0]
    if extra is not None:
        out = np.maximum(out, extra(h, w))
    S.save(out, path)
    return path


def ruled(h, w):
    """The timetable's rows and columns; the rows stay empty for the game to write in."""
    out = np.zeros((h, w))
    top, foot = int(h * 0.20), int(h * 0.94)
    for i in range(11):
        y = top + (foot - top) * i // 10
        out[y : y + 5, int(w * 0.04) : int(w * 0.96)] = 0.8
    for x in (0.04, 0.17, 0.52, 0.67, 0.82, 0.957):
        out[top:foot, int(w * x) : int(w * x) + 5] = 0.8
    return out


def table_picture():
    row = TALL * 0.074
    heads = ((0.05, "№"), (0.18, "НАПРАВЛЕНИЕ"), (0.53, "ПРИБ."), (0.68, "ОТПР."), (0.83, "ПУТЬ"))
    lines = [("РАСПИСАНИЕ ДВИЖЕНИЯ ПОЕЗДОВ", 0.62, 0.52, 0.33)] + [(t, WIDE * x, TALL * 0.2 + row * 0.75, row * 0.55) for x, t in heads]
    return picture("Table", lines, WIDE, TALL, ruled)


def sheet_base(wide, tall):
    return lambda bm, cell: box(bm, (-wide / 2, -0.025, -tall / 2), (wide / 2, 0.025, tall / 2), 0.0, cell or max(0.55, wide / 9))


def dented(dents, curl=None):
    """Sheet steel remembers: each dent = (x, z, radius, depth); `curl` = (x side, z side, amount)."""

    def warp(co):
        y = np.zeros(len(co))
        for x, z, r, d in dents:
            y += d * np.exp(-(((co[:, 0] - x) ** 2 + (co[:, 2] - z) ** 2) / r**2))
        if curl:
            far = np.clip((co[:, 0] * curl[0] + co[:, 2] * curl[1]) - curl[3], 0, None)
            y -= curl[2] * far**1.6
        return co + np.stack([0 * y, y, 0 * y], axis=1)

    return warp


def sheet_paint(wide, tall, hold=0.86, drips=()):
    def paint(co, n):
        x, z = co[:, 0], co[:, 2]
        rim = np.maximum(edge_of(x, wide / 2, 0.45), edge_of(z, tall / 2, 0.35))
        front = n[:, 1] < 0
        bolt = np.zeros(len(co))
        for bx, bz in drips:
            bolt = np.maximum(bolt, np.exp(-(((x - bx) ** 2 + (z - bz) ** 2) / 0.03)))
        return dict(four=(n[:, 1] < -0.1).astype(float), one=np.where(front, hold, hold - 0.12) + 0.22 * soft(co, 0.8, wide, 4) - 0.34 * rim - 0.5 * bolt, rust=np.clip(spots(co, [(bx, -0.02, bz) for bx, bz in drips], 1.1) + 0.25 * rim, 0, 1), soot=0.3)

    return paint


def fixings(wide, tall, nx, nz):
    xs, zs = np.linspace(-wide / 2 + 0.16, wide / 2 - 0.16, nx), np.linspace(-tall / 2 + 0.16, tall / 2 - 0.16, nz)
    return [(x, z) for x in xs for z in zs if nz <= 2 or nx <= 2 or x in (xs[0], xs[-1]) or z in (zs[0], zs[-1])]


def heads(places, y=-0.025, r=0.05):
    """Rivet heads on the front of a sheet."""

    def base(bm, cell):
        for x, z in places:
            tube(bm, [(x, y + 0.02, z), (x, y - 0.012, z), (x, y - 0.03, z)], [r, r, r * 0.55], 12 if cell else 5)

    return base


part("Table", lambda name, seed: L.steel(name, seed, paint="#AFA995", picture=(table_picture(), (-WIDE / 2, -TALL / 2), (WIDE / 2, TALL / 2)), ink="#2A2C2B"), sheet_base(WIDE, TALL), voxel=None, cell=0.05,
     warp=dented([(-2.2, 0.9, 0.7, 0.10), (1.6, -0.8, 0.9, 0.12), (2.9, 1.1, 0.4, 0.07)], (1, -1, 0.30, 4.9)), paint=sheet_paint(WIDE, TALL, 0.92, fixings(WIDE, TALL, 5, 3)), extras=[(heads(fixings(WIDE, TALL, 5, 3)), RUST)])
part("Name", lambda name, seed: L.steel(name, seed, paint="#B2AC9B", picture=(picture("Name", [("ПЛАТФОРМА 63 км", 0.62, 1.03, 0.70)], WIDE, NAME), (-WIDE / 2, -NAME / 2), (WIDE / 2, NAME / 2)), ink="#23282A"), sheet_base(WIDE, NAME), voxel=None, cell=0.05,
     warp=dented([(-1.0, -0.2, 0.5, 0.08), (2.4, 0.3, 0.6, 0.10)], (-1, -1, 0.25, 4.0)), paint=sheet_paint(WIDE, NAME, 0.90, fixings(WIDE, NAME, 5, 2)), extras=[(heads(fixings(WIDE, NAME, 5, 2)), RUST)])
for number, seed in (("63", 1), ("64", 2)):
    part(f"Km{number}", lambda name, s, number=number: L.steel(name, s, paint="#BDB9AD", picture=(picture("Km" + number, [(number, 0.27, 1.22, 1.02)], 1.7, 1.7), (-0.85, -0.85), (0.85, 0.85)), ink="#1F1F1D"), sheet_base(1.7, 1.7), voxel=None, cell=0.04,
         warp=dented([(0.3, -0.3, 0.35, 0.05)], (1 if seed == 1 else -1, 1, 0.5, 1.0)), paint=sheet_paint(1.7, 1.7, 0.92, fixings(1.7, 1.7, 2, 2)), extras=[(heads(fixings(1.7, 1.7, 2, 2)), RUST)])


def angle(length):
    return lambda bm, cell: extrude(bm, [(0, 0), (0.20, 0), (0.20, 0.03), (0.03, 0.03), (0.03, 0.20), (0, 0.20)], -length / 2, length / 2, cell=cell or 2.6)


def frame_paint(hold):
    return lambda co, n: dict(one=hold + 0.28 * soft(co, 1.0, 3, 4), rust=0.25, soot=0.25)


for name, length in (("AngleLong1", WIDE + 0.16), ("AngleLong2", WIDE + 0.16), ("AngleTall", TALL), ("AngleShort", NAME)):
    part(name, steel(paint="#A9A28E"), angle(length), voxel=None, cell=0.036, seed=len(name) * 7 + int(name[-1] == "2"), relief=lambda co, n: 0.004 * soft(co, 7, 3, 3), paint=frame_paint(0.70),
         warp=lambda co, k=(0.03 if name[-1] == "2" else 0.018): co + np.stack([0 * co[:, 0], k * np.sin(co[:, 0] * 0.9), 0.6 * k * np.cos(co[:, 0] * 0.7)], axis=1))
for i in range(2):
    part(f"BoardPost{i + 1}", steel(paint=GREY), lambda bm, cell: box(bm, (-0.16, -0.16, 0.03), (0.16, 0.16, 9.35), 0.025, cell or 3.2, "z"), voxel=None, cell=0.05,
         relief=lambda co, n: 0.004 * soft(co, 5, 3, 3), warp=lambda co, i=i: co + np.stack([(0.05, -0.03)[i] * np.sin(co[:, 2] * 0.34), (0.02, 0.04)[i] * np.sin(co[:, 2] * 0.34), 0 * co[:, 0]], axis=1),
         paint=lambda co, n: dict(one=0.80 + 0.22 * soft(co, 0.7, 5, 4) - 0.9 * np.exp(-co[:, 2] / 0.5), rust=np.clip(0.5 * np.exp(-co[:, 2] / 0.8) + spots(co, [(0.16, 0, z) for z in (3.3, 6.2, 7.6, 8.8)], 0.8), 0, 1)))


def base_plate(bm, cell):
    box(bm, (-0.42, -0.42, 0.0), (0.42, 0.42, 0.07), 0.015, cell and 0.03)
    for a in range(4):  # gussets
        c, s = round(math.cos(a * math.pi / 2)), round(math.sin(a * math.pi / 2))
        lo, hi = (0.15 * c, 0.15 * s), (0.36 * c, 0.36 * s)
        w = 0.02
        ring = [(lo[0] - w * s, lo[1] - w * c), (hi[0] - w * s, hi[1] - w * c), (hi[0] + w * s, hi[1] + w * c), (lo[0] + w * s, lo[1] + w * c)]
        L.loft(bm, [[(*p, 0.05) for p in ring], [((p[0] * 0.55 if abs(p[0]) > 0.3 else p[0]), (p[1] * 0.55 if abs(p[1]) > 0.3 else p[1]), 0.36) for p in ring]])
    bolts([(x, y, 0.07) for x in (-0.31, 0.31) for y in (-0.31, 0.31)], 0.055, 0.09)(bm, cell)


part("BasePlate", steel(paint=GREY), base_plate, voxel=None, paint=lambda co, n: dict(one=0.45 + 0.2 * soft(co, 2, 3, 3), rust=0.5, soot=0.4))
part("StandOff", steel(paint=GREY), lambda bm, cell: box(bm, (-0.09, -0.05, -0.05), (0.09, 0.05, 0.05), 0.012, cell), voxel=None, cell=0.03, paint=frame_paint(0.6))

part("KmPost", concrete(one="#ACA798", two="#2F2E2B"), lambda bm: box(bm, (-0.25, -0.25, -0.8), (0.25, 0.25, 7.95), 0.05, axis="z"), tris=520, arris=0.04, voxel=0.028,
     cuts=[((0.26, -0.24, 0.9), (0.18, 0.17, 0.6)), ((-0.2, 0.2, 8.0), (0.25, 0.2, 0.22)), ((0.26, 0.24, 4.2), (0.12, 0.12, 0.5))], grooves=[(wander((-0.25, -0.25, 3.0), (0.25, -0.25, 2.5), 2, 0.05), 0.016, 0.04)],
     warp=lambda co: co + np.stack([0.016 * np.clip(co[:, 2], 0, None), 0.02 * np.sin(co[:, 2] * 0.5), 0 * co[:, 0]], axis=1),
     paint=lambda co, n: dict(one=0.74 + 0.25 * soft(co, 0.8, 3, 4), two=np.clip(0.5 + (1.15 - co[:, 2]) * 14, 0, 1) * 0.72, damp=np.clip(runs(co, n, 0.8) + 0.7 * np.exp(-np.clip(co[:, 2], 0, None) / 0.4), 0, 1), rust=spots(co, [(0.25, -0.2, 1.2), (0.3, 0.5, 6.2), (-0.2, 0.5, 6.2)], 1.6)),
     moss=lambda co, n: 0.6 * np.exp(-np.clip(co[:, 2], 0, None) / 0.4) + 0.4 * np.clip(n[:, 2], 0, 1), extras=[(cage(0.16, -0.16, 0.45, 1.5, 0.2), RUST)])


# --- The lamp ---------------------------------------------------------------------------------------------------------------

POLE = 17.6
part("Pole", timber(tint="#7B7265", dark="#40382F"), lambda bm: tube(bm, [(0, 0, 0), (6, 0, 0), (12, 0, 0), (POLE, 0, 0)], [0.36, 0.33, 0.29, 0.25], 18), tris=1100, voxel=0.034, arris=0.03, texels=104,
     warp=lambda co: co + np.stack([0 * co[:, 0], 0.10 * np.sin(co[:, 0] * 0.19), 0.07 * np.sin(co[:, 0] * 0.31 + 1)], axis=1), relief=wood_relief(4, 0.03),
     grooves=[(wander((a, 0.33 * math.cos(t), 0.33 * math.sin(t)), (b, 0.29 * math.cos(t + 0.5), 0.29 * math.sin(t + 0.5)), i, 0.03, 26), w, d) for i, (a, b, t, w, d) in enumerate(((0, 7.5, 0.4, 0.03, 0.10), (3, 13, 2.4, 0.026, 0.09), (8, 17.4, 4.2, 0.024, 0.08), (11, 17.6, 5.6, 0.02, 0.07)))],
     paint=lambda co, n: dict(broken=((np.abs(n[:, 0]) > 0.7) & ((co[:, 0] < 0.15) | (co[:, 0] > POLE - 0.15))).astype(float), damp=0.6 * step(4, 0, co[:, 0]) + 0.3 * step(POLE - 1.5, POLE, co[:, 0]), rust=np.clip(sum(np.exp(-(((co[:, 0] - x) / 0.3) ** 2)) for x in (1.3, 5.4, 14.6, 16.4)) * 0.6, 0, 1)),
     moss=lambda co, n: 0.5 * step(3.0, 0.0, co[:, 0]) * np.clip(n[:, 1] + 0.3, 0, 1))
part("PoleStub", concrete(), lambda bm: L.loft(bm, [[(x * k, y * k, z) for x, y in ((-0.22, -0.28), (0.22, -0.28), (0.28, -0.22), (0.28, 0.22), (0.22, 0.28), (-0.22, 0.28), (-0.28, 0.22), (-0.28, -0.22))] for z, k in ((-0.8, 1.05), (7.4, 0.85))]),
     tris=420, voxel=0.028, arris=0.04, cuts=[((0.28, 0.26, 1.2), (0.2, 0.2, 0.8)), ((-0.2, 0.25, 7.4), (0.3, 0.2, 0.3))], extras=[(cage(0.18, 0.17, 0.5, 2.0, 0.2), RUST)],
     paint=lambda co, n: dict(damp=np.clip(runs(co, n) + 0.7 * np.exp(-np.clip(co[:, 2], 0, None) / 0.6), 0, 1), rust=np.clip(spots(co, [(0.25, 0.25, 1.4)], 1.2) + 0.7 * sum(np.exp(-(((co[:, 2] - z) / 0.35) ** 2)) for z in (2.2, 6.2)), 0, 1)),
     moss=lambda co, n: 0.62 * np.exp(-np.clip(co[:, 2], 0, None) / 0.6))


def wire_band(bm, cell):
    """Six turns of fence wire round pole and stub, twisted tight with a bar."""
    sides, turns, per = (8, 6, 28) if cell else (3, 6, 10)
    points = []
    for i in range(turns * per + 1):
        t = math.tau * i / per
        x, y = math.cos(t), math.sin(t)
        points.append((0.39 * x, 0.36 * y + (0.62 if y > 0 else 0.0) * min(1, abs(y) * 3), -0.17 + 0.34 * i / (turns * per)))
    tube(bm, points, 0.028, sides)
    tube(bm, [(0.36, 0.30, 0.0), (0.50, 0.32, 0.02), (0.62, 0.34, -0.03), (0.70, 0.30, 0.05)], [0.05, 0.05, 0.045, 0.02], sides + 2)


part("WireBand", RUST, wire_band, voxel=None, paint=lambda co, n: dict(rust=0.4))
part("CrossArm", timber(tint="#7B7265"), plank(3.2, 0.34, 0.30), tris=260, voxel=0.024, arris=0.03, relief=wood_relief(8, 0.02), grooves=splits(3.2, 0.15, 0.15, 21, 2), paint=wood_paint(3.2, 0, 0.3, [(0, 0)]), extras=[(bolts([(0, 0, 0.15)], 0.08, 0.07), RUST)])


def insulator_pin(bm, cell):
    tube(bm, [(0, 0, -0.25), (0, 0, 0.36)], 0.035, 8 if cell else 5)


part("Insulator", plain("#A39C8C", 0.35, 0.35), lambda bm, cell: lathe(bm, [(0, 0.2), (0.10, 0.2), (0.17, 0.22), (0.175, 0.30), (0.12, 0.35), (0.15, 0.40), (0.155, 0.47), (0.09, 0.52), (0.08, 0.57), (0.11, 0.62), (0.10, 0.70), (0.05, 0.74), (0, 0.745)], 28 if cell else 9), voxel=None, extras=[(insulator_pin, RUST)])

HEAD = (0.0, -3.2, 17.2)
ARM = [(0.0, 0.0, 16.4), (0.0, -0.9, 17.5), (0.0, -2.2, 18.25), (0.0, -3.1, 18.2), (0.0, -3.2, 17.6)]


def arm(bm, cell):
    tube(bm, ARM, 0.075, 14 if cell else 7, 3 if cell else 2)
    tube(bm, [(0, -0.2, 15.2), (0, -0.9, 15.9), (0, -1.75, 17.75)], 0.045, 10 if cell else 5, 3 if cell else 1)
    for z, r in ((15.2, 0.33), (16.4, 0.32)):
        lathe(bm, [(r - 0.08, z - 0.09), (r, z - 0.09), (r, z + 0.09), (r - 0.08, z + 0.09)], 32 if cell else 12)
        tube(bm, [(r - 0.03, 0, z), (r + 0.16, 0, z)], 0.045, 6)


part("LampArm", steel(paint="#4C5548"), arm, voxel=None, relief=lambda co, n: 0.005 * soft(co, 6, 2, 3), paint=lambda co, n: dict(one=0.52 + 0.3 * soft(co, 0.9, 2, 4), rust=0.35))


def shade(bm, cell):
    s = 48 if cell else 20
    lathe(bm, [(0, 0.44), (0.16, 0.42), (0.20, 0.30), (0.21, 0.10), (0.26, 0.05), (0.55, -0.08), (0.92, -0.34), (1.04, -0.55), (1.08, -0.60), (1.06, -0.64), (1.00, -0.60), (0.88, -0.36), (0.52, -0.12), (0.2, -0.04), (0, -0.03)], s)
    if cell is None:
        return


def shade_paint(co, n):
    r = np.hypot(co[:, 0], co[:, 1])
    out = (n[:, 0] * co[:, 0] + n[:, 1] * co[:, 1]) / np.maximum(r, 1e-6)
    inside = (n[:, 2] < -0.25) & (r < 1.05) | ((out < -0.2) & (co[:, 2] < 0))
    hold = 0.80 + 0.25 * soft(co, 1.3, 5, 4) - 0.6 * step(0.98, 1.08, r)
    return dict(one=np.where(inside, 0, hold), two=np.where(inside, hold + 0.08, 0), rust=0.55 * step(0.85, 1.08, r))


part("LampShade", steel(paint="#4C5548", second="#B7B3A7"), shade, voxel=None, relief=lambda co, n: 0.004 * soft(co, 5, 2, 3), paint=shade_paint,
     warp=lambda co: co + np.stack([0 * co[:, 0], 0 * co[:, 0], 0.10 * np.exp(-(((co[:, 0] - 0.9) ** 2 + (co[:, 1] + 0.4) ** 2) / 0.10))], axis=1))


def guard(bm, cell):
    s = 8 if cell else 3
    for a in range(5):
        t = a * math.tau / 5
        way = np.array([math.cos(t), math.sin(t), 0])
        tube(bm, [tuple(way * r + (0, 0, z)) for r, z in ((0.40, -0.12), (0.46, -0.45), (0.36, -0.78), (0.10, -0.98))], 0.02, s, 2 if cell else 1)
    for r, z in ((0.46, -0.44), (0.12, -0.97)):
        tube(bm, [(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(0, math.tau, 25 if cell else 11)], 0.02, s)


part("LampGuard", RUST, guard, voxel=None)


def cable(bm, cell):
    s, k = (10, 3) if cell else (4, 1)
    tube(bm, [(0, -3.0, 18.05), (0.10, -2.2, 18.1), (0.14, -1.5, 17.35), (0.16, -0.7, 17.15), (0.40, -0.12, 16.6), (0.43, -0.05, 12), (0.42, 0.06, 7), (0.46, -0.04, 2.8), (0.76, -0.35, 1.97), (1.16, -0.46, 2.14), (1.37, -0.56, 1.83)], 0.042, s, k)
    tube(bm, [(0.20, 0.10, 16.9), (0.42, 0.12, 16.3), (0.46, 0.06, 12), (0.45, 0.17, 7), (0.48, 0.07, 2.95), (0.62, 0.12, 2.0), (1.02, 0.42, 2.20), (1.30, 0.49, 1.83)], 0.038, s, k)


part("Cable", plain("#2C2B29", 0.6, 0.45), cable, voxel=None)
for i, long in enumerate((1.96, 1.94, 1.50, 1.46, 0.97, 0.96)):  # the box's sides, lid and ends
    nails = [(-long / 2 + 0.16, 0.12), (long / 2 - 0.16, -0.1)]
    part(f"BoxPlank{i + 1}", timber(tint="#857B6B"), plank(long, 0.46, 0.09), tris=230, voxel=0.015, arris=0.010, relief=wood_relief(i + 11, 0.014),
         cuts=[((long / 2 * (-1) ** (i // 2), 0.20, 0.02), (0.10, 0.09, 0.12))][: i % 2],
         warp=lambda co, i=i: co + np.stack([0 * co[:, 0], 0 * co[:, 0], (0.02, -0.02, 0.015, 0.03, 0.01, -0.01)[i] * np.sin(co[:, 0] * 1.6)], axis=1),
         grooves=splits(long, 0.2, 0.045, 31 + i, 1), paint=wood_paint(long, 0, 0.35, nails), extras=[(bolts([(*n, 0.045) for n in nails], 0.028, 0.015), RUST)])


def battery(bm):
    box(bm, (-0.31, -0.52, 0.0), (0.31, 0.52, 0.62), 0.03, axis="z")
    for y in np.linspace(-0.46, 0.46, 12):
        for x in (-0.33, 0.29):
            box(bm, (x, y - 0.018, 0.05), (x + 0.04, y + 0.018, 0.52))
    box(bm, (-0.335, -0.545, 0.55), (0.335, 0.545, 0.66), 0.03, axis="z")
    for i in range(6):
        lathe(bm, [(0, 0.6), (0.062, 0.6), (0.062, 0.71), (0.045, 0.735), (0, 0.735)], 16, (0.02, -0.40 + 0.16 * i, 0))
    for y in (-0.42, 0.42):
        box(bm, (0.14, y - 0.07, 0.6), (0.29, y + 0.07, 0.70), 0.02, axis="z")


part("Battery", plain("#2B2A28", 0.55, 0.55), battery, tris=900, voxel=0.016, arris=0.012,
     extras=[(lambda bm, cell: [lathe(bm, [(0, 0.66), (0.055, 0.66), (0.045, 0.82), (0, 0.825)], 16 if cell else 7, (0.215, y, 0)) for y in (-0.42, 0.42)] and None, steel(base="#8B867C")),
             (lambda bm, cell: [box(bm, (0.16, y - 0.05, 0.75), (0.27, y + 0.12 * (1 if y > 0 else -1) + 0.05, 0.81), 0.012, cell and 0.03) if y > 0 else box(bm, (0.16, y - 0.17, 0.75), (0.27, y + 0.05, 0.81), 0.012, cell and 0.03) for y in (-0.42, 0.42)] and None, plain("#6B3A30", 0.6, 0.4))])
part("Bulb", plain("#D8D2C4", 0.4, 0.1), lambda bm, cell: lathe(bm, [(0, -0.30), (0.12, -0.27), (0.20, -0.14), (0.20, -0.02), (0.12, 0.14), (0.09, 0.26), (0, 0.27)], 24 if cell else 10), voxel=None)


# --- Putting the pieces together ----------------------------------------------------------------------------------------------

GROUPS = {
    "Halt_Platform": [f"Slab{i}" for i in SLABS] + ["Trestle1", "Trestle2", "Stringer"] + [f"Tread{i}" for i in range(1, 5)],
    "Halt_Shelter": ["Wall1", "Wall2", "Side1", "Roof1", "Roof2", "Grille"],
}
GROUPS["Halt_Trim"] = [p for p in PARTS if p not in GROUPS["Halt_Platform"] + GROUPS["Halt_Shelter"]]


def platform(atlas):
    for i in SLABS:
        yield L.Piece(f"Halt_Slab_0{i}", atlas).add(f"Slab{i}")
    for i in (1, 2):
        yield L.Piece(f"Halt_Trestle_0{i}", atlas).add(f"Trestle{i}")
    rng = np.random.default_rng(5)
    k = L.Piece("Halt_Steps_01", atlas)
    for x in (-1.85, 1.85):
        k.add("Stringer", (x, 0, 0), (0, 0, 0))
    for i, v in enumerate((1, 3, 2, 4, 1, 2, 3, 1)):
        k.add(f"Tread{v}", (rng.normal(0, 0.025), i * GOING + rng.normal(0, 0.012), i * RISE), (rng.normal(0, 0.5), rng.normal(0, 0.45), rng.normal(0, 0.35)))
    yield k


def shelter(atlas):
    yield L.Piece("Shelter_Wall_01", atlas).add("Wall1")
    yield L.Piece("Shelter_Wall_02", atlas).add("Wall2")
    yield L.Piece("Shelter_Side_01", atlas).add("Side1").add("Grille", (-0.1, 0.02, 4.9), (0, 0.6, 0))
    yield L.Piece("Shelter_Roof_01", atlas).add("Roof1")
    yield L.Piece("Shelter_Roof_02", atlas).add("Roof2")


def fence(atlas, name, seed, broken=None, gone=None):
    """Twenty studs: posts five apart, cast panels of ten bars. `broken` has lost bars and leans,
    `gone` has fallen out of its posts."""
    rng = np.random.default_rng(seed)
    k = L.Piece(name, atlas)
    for i in range(4):  # the next piece brings the post at the far end
        x = -10 + i * 5
        k.add(f"FencePost{rng.integers(1, 4)}", (x, 0, 0), (rng.normal(0, 0.7), rng.normal(0, 0.7), 0))
        if i == gone:
            k.add("Stub2", (x + 0.33, 0, 0.6), (0, 78, 0))
            continue
        tip = 5.0 if i == broken else rng.normal(0, 0.5)
        lean = lambda co, a=math.radians(tip): np.stack([co[:, 0], co[:, 1] - np.sin(a) * co[:, 2], co[:, 2]], axis=1)  # noqa: E731
        for z, v in ((0.72, rng.integers(1, 4)), (3.52, rng.integers(1, 4))):
            if i == broken and z > 1:
                k.add(f"FenceRail{v}", (x + 2.5, 0, z - 0.55), (0, 13, 0), lean)
            else:
                k.add(f"FenceRail{v}", (x + 2.5, 0, z), (180 * int(rng.integers(2)), rng.normal(0, 0.25), 0), lean)
        for j in range(10):
            at = (x + 0.48 + j * 0.45 + rng.normal(0, 0.012), rng.normal(0, 0.008), 0.76)
            if i == broken and j > 3:
                if j in (4, 6, 9):
                    k.add("Stub1" if j != 6 else "Stub2", at, (0, 0, rng.uniform(0, 360) if j == 6 else 0), lean)
                continue
            if i != broken and rng.random() < 0.05:
                k.add("Stub1", at, (0, 0, 180 * int(rng.integers(2))), lean)
                continue
            k.add(f"Baluster{rng.integers(1, 6)}", at, (0, rng.normal(0, 0.35), 180 * int(rng.integers(2))), lean)
    return k


def stair_rail(atlas):
    """The panel that runs down beside the steps: same casts, laid to the stairs' slope."""
    k = L.Piece("Halt_StairRail_01", atlas)
    slope = RISE / GOING
    low, high = -0.35, TREADS * GOING + 0.3  # the top post stands on the deck
    k.add("FencePost2", (0, low, 0.0), (0, 0, 90))
    k.add("FencePost1", (0, high, HIGH), (0, 0, 90))
    tilt = math.degrees(math.atan(slope))
    middle = (low + high) / 2
    for lift, v in ((0.95, (1, 2)), (3.25, (3, 1))):
        for s, part_ in zip((-1, 1), v):
            y = middle + s * 2.0
            k.add(f"FenceRail{part_}", (0, y, (y - low) * slope + lift), (0, -tilt, 90))
    rng = np.random.default_rng(8)
    for j in range(15):
        y = low + 0.5 + j * (high - low - 1.0) / 14
        k.add(f"Baluster{rng.integers(1, 6)}", (rng.normal(0, 0.008), y, (y - low) * slope + 0.72), (rng.normal(0, 0.4), 0, 90))
    return k


def km_post(atlas):
    k = L.Piece("Halt_KmPost_01", atlas).add("KmPost")
    k.add("Km63", (-0.19, 0, 6.95), (0, 0, -90)).add("Km64", (0.42, 0, 6.95), (0, 0, 90))
    return k


RIM, SIDE = -0.145, -0.14  # how far the frame's lower and upright angles stand before the sheets


def board(atlas):
    k = L.Piece("Halt_Board_01", atlas)
    side = WIDE / 2 + 0.33
    for i, x in enumerate((-side, side)):
        k.add(f"BoardPost{i + 1}", (x, 0, 0)).add("BasePlate", (x, 0, 0), (0, 0, 90 * i))
    for middle, tall, sheet, upright in ((4.75, TALL, "Table", "AngleTall"), (8.05, NAME, "Name", "AngleShort")):
        k.add(sheet, (0, -0.03, middle))
        z0, z1 = middle - tall / 2, middle + tall / 2
        k.add("AngleLong1", (0, RIM, z0 - 0.03)).add("AngleLong2", (0, 0.11, z1 + 0.03), (180, 0, 0))
        k.add(upright, (-WIDE / 2 - 0.03, SIDE, middle), (90, -90, 0)).add(upright, (WIDE / 2 + 0.03, SIDE, middle), (90, 90, 0))
        for x in (-1, 1):
            for z in (z0 + 0.35, z1 - 0.35):
                k.add("StandOff", (x * (WIDE / 2 + 0.11), 0.02, z))
    return k


def lamp(atlas):
    k = L.Piece("Halt_Lamp_01", atlas)
    k.add("Pole", (0, 0, 0.9), (0, -90, 0)).add("PoleStub", (0.02, 0.60, 0))
    for z in (2.2, 6.2):
        k.add("WireBand", (0.0, 0.0, z), (0, 0, 0))
    k.add("CrossArm", (0, 0.40, 14.0), (90, 0, 0))
    for x in (-1.3, 1.3):
        k.add("Insulator", (x, 0.40, 14.28), (0, 0, 40 * x))
    k.add("LampArm").add("LampShade", HEAD).add("LampGuard", HEAD).add("Cable")
    for i, (x, z) in enumerate(((0.62, 0.23), (1.62, 0.23), (0.62, 0.72), (1.62, 0.70))):
        k.add(f"BoxPlank{i % 2 + 1}", (x, -0.03, z), (90, 0, 90))
    for i, y in enumerate((-0.92, 0.88)):
        k.add(f"BoxPlank{i + 5}", (1.12, y, 0.26), (90, 0, 0))
    for i, y in enumerate((-0.72, -0.24, 0.24, 0.72)):
        k.add(f"BoxPlank{i % 2 + 3}", (1.12, y, 1.0 + 0.012 * (i % 2)), (0, 0, 2.0 * (-1) ** i + 180 * (i // 2)))
    return k.add("Battery", (1.12, -0.05, 1.05), (0, 0, 4))


def bench(atlas):
    k = L.Piece("Shelter_Bench_01", atlas)
    for i, x in enumerate((-4.2, 0, 4.2)):
        k.add("BenchLeg", (x, 0, 0), (0, 0, 180 * (i % 2)))
    for i, y in enumerate((-0.44, 0.02, 0.47)):
        k.add(f"BenchPlank{i + 1}", (0.05 * i, y, 1.61), (0, 0, 0))
    return k


def track(atlas):
    rng = np.random.default_rng(6)
    k = L.Piece("Halt_Track_01", atlas)
    base = RAIL_HEAD - 0.543
    for i in range(10):
        x = -9 + i * 2 + rng.normal(0, 0.06)
        k.add(f"Sleeper{(i * 3) % 5 + 1}", (x, rng.normal(0, 0.10), base - 0.05 - 0.27), (0, 0, 90 + rng.normal(0, 0.8) + 180 * int(rng.integers(2))))
        for side in (-1, 1):
            k.add("TiePlate", (x, side * SEAT, base - 0.045), (0, 0, 180 * int(rng.integers(2))))
    for side in (-1, 1):
        k.add("Rail1", (-5, side * SEAT, base), (0, 0, 0 if side > 0 else 180)).add("Rail2", (5, side * SEAT, base), (0, 0, 180 if side > 0 else 0))
        k.add("Fishplate", (0, side * SEAT, base)).add("Fishplate", (0, side * SEAT, base), (0, 0, 180))
    return k


def trim(atlas):
    yield fence(atlas, "Halt_Fence_01", 1)
    yield fence(atlas, "Halt_Fence_02", 2, broken=2)
    yield fence(atlas, "Halt_Fence_03", 3, gone=1)
    yield stair_rail(atlas)
    yield km_post(atlas)
    yield board(atlas)
    yield lamp(atlas)
    yield L.Piece("Halt_Lamp_Bulb", atlas).add("Bulb")
    yield bench(atlas)
    yield track(atlas)


BUILD = {"Halt_Platform": platform, "Halt_Shelter": shelter, "Halt_Trim": trim}


def glow():
    """The lamp's far glow: a white dot that fades out, tinted in the game."""
    y, x = np.mgrid[0:128, 0:128]
    r = np.clip(np.hypot(x - 63.5, y - 63.5) / 63.5, 0, 1)
    S.save(np.dstack([np.ones((128, 128, 3)), np.clip(np.exp(-9 * r * r) * (1 - r), 0, 1)]), os.path.join(OUT, "Halt_Glow.png"))


def pieces(groups):
    glow()
    for group in groups:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        atlas = L.Atlas(group, GROUPS[group])
        atlas.save(OUT)
        material = P.worn(group, OUT)
        made = list(BUILD[group](atlas))
        for piece in made:
            for row in piece.rows:
                print("PARTS", piece.name, *row, sep=" | ")
        objects = [piece.finish(material) for piece in made]
        bpy.context.view_layer.update()
        for obj in bpy.context.scene.objects:
            obj.select_set(obj in objects)
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(OUT, group + ".fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
            global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", path_mode="STRIP",
        )
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S.ROOT, "assets", "blender", f"Zone_{group}.blend"), compress=True)


if __name__ == "__main__":
    step_, *names = sys.argv[sys.argv.index("--") + 1 :]
    if step_ == "parts":
        for name in names or PARTS:
            PARTS[name].make()
    else:
        pieces(names or GROUPS)
