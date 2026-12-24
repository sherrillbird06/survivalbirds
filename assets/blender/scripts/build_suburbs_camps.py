"""What people who are still here have put up in the Suburbs (O1), sculpted: the squatters' yard on Garden Lane and
the chop shop between the garages. Every game mesh is cut from its finished sculpt.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_camps.py -- parts | pieces | look <group> | scene <name>

References: docs/references/zones/suburbs
  washing_lovozero, washing_tula: posts of welded pipe with a cross arm, a sagging line, shirts by the hem, trousers by the
  waist, sheets doubled over; every piece hangs at its own slant
  firewood_stump: a round with its bark on for a block, split quarters thrown round it, pale faces and dark bark
  chain_block: three pipes tied at the top, a chain block between them
Everything stands on z = 0. 1 stud = 0.28 m.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_suburbs_coop as C  # noqa: F401  (its drum and engine)
import build_suburbs_room as R
import numpy as np
from build_halt import bar, part, plain, runs, several, steel
from build_suburbs_garage import foot
from part_lib import box, extrude, lathe, loft, step, tube, wander
from suburbs_lib import GROUPS, SCENES, L, carve, group, main, soft, stretched, wood

GROUPS.clear()
SCENES.clear()

PIPE = steel(paint="#6D7468", base="#4A2F24", grain=1.6, pale="#56412F")
worn = lambda seed, hold=0.6: lambda co, n: dict(one=hold + 0.4 * soft(co, 1.0, seed, 4) - 0.4 * foot(co, 0.8), rust=np.clip(0.35 + 0.4 * runs(co, n), 0, 1), soot=0.25, damp=0.4 * foot(co, 0.5))  # noqa: E731

# --- The washing line ---------------------------------------------------------------------------------------------------------

LINE, HIGH = 19.0, 7.3


def post(bm, cell):
    n = 14 if cell else 8
    tube(bm, [(0, 0, -1.0), (0.02, 0, 3.6), (0, 0, 7.6)], 0.14, n)
    tube(bm, [(0, -1.5, 7.55), (0, 1.5, 7.60)], 0.11, n)
    for y in (-1.3, 0.0, 1.3):
        tube(bm, [(0, y, 7.6), (0, y, 7.84), (0.10, y, 7.90)], 0.035, 6)


part("CampPost", PIPE, post, voxel=None, cell=0.06, texels=52, real=700, warp=lambda co: co + np.stack([0.035 * np.clip(co[:, 2], 0, 9), 0 * co[:, 0], 0 * co[:, 0]], axis=1), paint=worn(3))
sag = lambda x: HIGH - 1.0 * (1 - (2 * x / LINE) ** 2)  # noqa: E731
part("CampRope", plain("#6E675A", 0.95, 0.4), lambda bm, cell: tube(bm, [(x, 0, sag(x)) for x in np.linspace(-LINE / 2, LINE / 2, 40 if cell else 19)], 0.045, 8 if cell else 4), voxel=None, cell=0.06, texels=40, paint=lambda co, n: dict(damp=0.2))
part("CampProp", wood(tint="#6A5E4E", pale="#8A8172", dark="#30281F"), lambda bm, cell: (tube(bm, wander((0.9, 0.5, -0.3), (0.05, 0, 6.2), 4, 0.10, 10), 0.13, 12 if cell else 6), tube(bm, [(0.07, 0, 6.1), (-0.12, 0.02, 6.6)], 0.07, 8 if cell else 5), tube(bm, [(0.07, 0, 6.1), (0.22, 0.02, 6.55)], 0.07, 8 if cell else 5)), voxel=None, cell=0.05, texels=50, real=360, paint=lambda co, n: dict(two=0.5, damp=0.4 * foot(co, 0.5)))


def hung(outline, seed, doubled=0.0, swing=0.25):
    """Cloth with its top on z = 0: a sheet of cells inside `outline`, folded where it hangs from the pegs."""
    pts = np.array(outline, float)
    lo, hi = pts.min(axis=0), pts.max(axis=0)

    def inside(x, z):
        hit = False
        for (x0, z0), (x1, z1) in zip(pts, np.roll(pts, -1, axis=0)):
            if (z0 > z) != (z1 > z) and x < (x1 - x0) * (z - z0) / (z1 - z0) + x0:
                hit = not hit
        return hit

    def base(bm, cell):
        size = 0.045 if cell else 0.09
        xs, zs = np.arange(lo[0], hi[0] + size, size), np.arange(lo[1], hi[1] + size, size)
        for side in (1, -1) if doubled else (1,):
            drop = 1.0 if side > 0 else doubled
            grid = {}
            cells = {(i, j) for i in range(len(xs) - 1) for j in range(len(zs) - 1) if inside(xs[i] + size / 2, zs[j] + size / 2)}

            def hem(i, j, x, z):
                """The cut edge follows the pattern, not the cells."""
                if all((i + a, j + b) in cells for a in (-1, 0) for b in (-1, 0)):
                    return x, z
                p, best = np.array((x, z)), None
                for a, b in zip(pts, np.roll(pts, -1, axis=0)):
                    q = a + (b - a) * np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1)
                    if best is None or np.linalg.norm(q - p) < np.linalg.norm(best - p):
                        best = q
                return best

            def at(i, j, k, drop=drop, side=side, grid=grid):
                if (i, j, k) not in grid:
                    x, z = hem(i, j, xs[min(i, len(xs) - 1)], zs[min(j, len(zs) - 1)])
                    z *= drop
                    down = max(0.0, -z / (hi[1] - lo[1]))
                    y = 0.16 * down**0.7 * math.sin(x * 3.1 + seed + 0.5 * z) + 0.07 * math.sin(x * 7.3 + seed * 2) * (0.4 + down) + swing * down**1.5 + (0.05 * side if doubled else 0)
                    grid[i, j, k] = bm.verts.new((x + 0.05 * math.sin(z * 2 + seed) * down, y + 0.022 * k, z - 0.10 * abs(math.sin(x * 1.9 + seed)) * (1 - down)))
                return grid[i, j, k]

            for i, j in cells:
                bm.faces.new((at(i, j, -1), at(i + 1, j, -1), at(i + 1, j + 1, -1), at(i, j + 1, -1)))
                bm.faces.new((at(i, j + 1, 1), at(i + 1, j + 1, 1), at(i + 1, j, 1), at(i, j, 1)))
                for (di, dj), (a, b) in {(0, -1): ((0, 0), (1, 0)), (1, 0): ((1, 0), (1, 1)), (0, 1): ((1, 1), (0, 1)), (-1, 0): ((0, 1), (0, 0))}.items():
                    if (i + di, j + dj) not in cells:
                        bm.faces.new((at(i + b[0], j + b[1], -1), at(i + a[0], j + a[1], -1), at(i + a[0], j + a[1], 1), at(i + b[0], j + b[1], 1)))

    return base


stripes = lambda co: step(0.29, 0.21, np.abs((co[:, 2] / 0.34) % 1 - 0.5))  # noqa: E731
SHIRT = [(-0.85, 0), (0.85, 0), (0.95, -1.7), (1.02, -2.15), (1.62, -3.35), (1.24, -3.5), (0.74, -2.55), (0.36, -2.62), (0.0, -2.42), (-0.36, -2.62), (-0.74, -2.55), (-1.24, -3.5), (-1.62, -3.35), (-1.02, -2.15), (-0.95, -1.7)]
TROUSERS = [(-0.72, 0), (0.72, 0), (0.86, -1.2), (0.80, -3.7), (0.22, -3.72), (0.06, -1.35), (-0.06, -1.35), (-0.26, -3.66), (-0.84, -3.6), (-0.86, -1.2)]
CHILD = [(x * 0.62, z * 0.62) for x, z in SHIRT]
for i, (name, outline, coat, look, doubled, real) in enumerate((
    ("CampSheet", [(-2.2, 0), (2.2, 0), (2.2, -3.4), (-2.2, -3.5)], R.cloth("#A9A494", "#8E8A7C", dust=0.35), lambda co: dict(one=0.3 * soft(co, 0.8, 3, 3)), 0.72, 1500),
    ("CampVest", SHIRT, R.cloth("#A5A193", "#3F4A58", dust=0.35), lambda co: dict(one=stripes(co)), 0, 900),
    ("CampTrousers", TROUSERS, R.cloth("#4A4C46", "#5B5C54", dust=0.45), lambda co: dict(one=1.0 * (np.abs(np.abs(co[:, 0]) - 0.46) < 0.03)), 0, 800),
    ("CampShirt", SHIRT, R.cloth("#6A4A44", "#7C5C52", dust=0.45), lambda co: dict(one=1.0 * ((np.abs((co[:, 0] / 0.42) % 1 - 0.5) < 0.12) | (np.abs((co[:, 2] / 0.42) % 1 - 0.5) < 0.12))), 0, 900),
    ("CampSmall", CHILD, R.cloth("#8A8064", "#6E6A58", dust=0.4), lambda co: dict(one=1.0 * (co[:, 2] < -1.95)), 0, 420),
    ("CampRag", [(-0.55, 0), (0.55, 0), (0.42, -1.9), (0.1, -1.5), (-0.2, -2.1), (-0.5, -1.7)], R.cloth("#A9A494", "#8E8A7C", dust=0.4), lambda co: dict(one=0.4), 0, 320),
)):
    part(name, coat, hung(outline, 3 + i * 1.7, doubled), voxel=None, cell=0.075, arris=0.0, texels=62, real=real, relief=lambda co, n, i=i: 0.02 * soft(co, 2.2, 5 + i, 3), paint=lambda co, n, look=look: dict(damp=0.25 * step(-2.2, -3.6, co[:, 2]), soot=0.15, **look(co)))
part("CampPeg", wood(**R.RAW), lambda bm, cell: [box(bm, (s * 0.05 - 0.035, -0.07, -0.30), (s * 0.05 + 0.035, 0.07, 0.14)) for s in (-1, 1)], voxel=None, cell=0.05, texels=60, paint=lambda co, n: dict(two=0.4))

# --- Firewood ---------------------------------------------------------------------------------------------------------------

BARK = wood(tint="#5A4B3C", pale="#A08D6E", dark="#241D17")


def stump(bm, cell=None):
    t = np.linspace(0, math.tau, 40, endpoint=False)
    wob = 1 + 0.05 * np.sin(t * 3 + 1) + 0.035 * np.sin(t * 7)
    loft(bm, [[(r * w * math.cos(a), r * w * math.sin(a), z) for a, w in zip(t, wob)] for z, r in ((0, 1.22), (0.2, 1.10), (1.1, 1.0), (1.86, 0.98), (1.92, 0.94))])


bark = lambda co, n: (np.abs(n[:, 2]) < 0.6) * -0.07 * step(0.32, 0.49, np.abs((np.arctan2(co[:, 1], co[:, 0]) / 0.33 + 0.5 * soft(co, 0.9, 3, 3)) % 1 - 0.5))  # noqa: E731
rings_ = lambda co, n: (n[:, 2] > 0.6) * -0.012 * np.abs(np.sin(np.hypot(co[:, 0], co[:, 1]) * 26))  # noqa: E731
carve("CampBlock", BARK, stump, 900, voxel=0.045, arris=0.03, texels=76, hidden={4: 0.05}, cuts=[((0.3, 0.2, 1.95), (0.5, 0.05, 0.10)), ((-0.2, -0.3, 1.95), (0.06, 0.45, 0.08))], grooves=[(wander((-0.9, 0.2, 1.92), (0.9, -0.1, 1.92), 4, 0.1), 0.03, 0.12), (wander((0.05, -0.95, 1.92), (-0.1, 0.4, 1.92), 5, 0.1), 0.025, 0.1)],
      relief=lambda co, n: bark(co, n) + rings_(co, n), paint=lambda co, n: dict(two=np.where(n[:, 2] > 0.6, 0.85, 0.15), damp=0.5 * foot(co, 0.4)))


def quarter(seed, long, a0, a1):
    """A split of birch or pine: two pale cleft faces and a strip of bark."""

    def base(bm, cell=None):
        r = 0.52
        arc = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(a0, a1, 7)]
        extrude(bm, [(0.02 * math.cos((a0 + a1) / 2), 0.02), *arc], -long / 2, long / 2, "x")

    return base


for i, (long, a0, a1) in enumerate(((1.75, 0.2, 1.9), (1.6, 0.4, 1.7), (1.85, 0.0, 2.6))):
    carve(f"CampSplit{i + 1}", BARK, quarter(i, long, a0, a1), 170, voxel=0.035, arris=0.03, texels=60, warp=lambda co, i=i: co + np.stack([0 * co[:, 0], 0.015 * np.sin(co[:, 0] * 2 + i), 0.012 * np.sin(co[:, 0] * 2.6 + i)], axis=1), relief=lambda co, n, i=i: 0.018 * L.E.fractal(co + i, (0.4, 7, 7), 3), paint=lambda co, n: dict(two=np.where(np.hypot(co[:, 1], co[:, 2]) > 0.47, 0.05, 0.9), damp=0.1))
part("CampAxe", wood(tint="#7A664C", pale="#93805F", dark="#33281C"), lambda bm, cell: loft(bm, [[(x + w * u, y * 0.10, z) for u, y in ((-1, -0.6), (-0.6, -1), (0.6, -1), (1, -0.6), (1, 0.6), (0.6, 1), (-0.6, 1), (-1, 0.6))] for z, x, w in ((0.0, 0.0, 0.15), (0.4, 0.02, 0.13), (1.4, 0.10, 0.12), (2.3, 0.05, 0.13), (2.75, -0.08, 0.20), (2.85, -0.10, 0.16))]), voxel=None, cell=0.05, texels=90, real=220, paint=lambda co, n: dict(two=0.4),
     extras=[(lambda bm, cell: loft(bm, [[(x, s * w, z) for s, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))] for x, w, z0, z1 in ((-0.30, 0.13, 0.10, 0.52), (0.25, 0.14, 0.12, 0.50), (0.62, 0.07, 0.04, 0.54), (0.98, 0.008, -0.10, 0.62))]), steel(paint=None, base="#4E4842", pale="#6A625A"))])

# --- Beds on the floor, a fire ----------------------------------------------------------------------------------------------


def bedroll(bm, cell=None):
    """A straw mattress on boards, a quilt thrown back, a coat for a pillow."""
    n, m = 30, 56
    for lift, (x0, x1), (y0, y1), thick, seed in ((0.10, (-1.25, 1.25), (-3.2, 3.2), 0.5, 1), (0.52, (-1.38, 1.36), (-3.3, 1.1), 0.26, 4)):
        top, low = [], []
        for j in range(m):
            v = j / (m - 1)
            for i in range(n):
                u = i / (n - 1)
                edge = min(u, 1 - u, v * 2.4, (1 - v) * 2.4)
                z = lift + thick * min(1, edge / 0.10) ** 0.5 + 0.05 * math.sin(u * 9 + v * 5 + seed) * math.cos(v * 17 + seed) + (0.22 * math.exp(-(((v - 0.97) / 0.06) ** 2)) if seed == 4 else 0)
                x, y = x0 + (x1 - x0) * u + 0.07 * math.sin(v * 11 + seed), y0 + (y1 - y0) * v + 0.10 * math.sin(u * 7 + seed)
                top.append(bm.verts.new((x, y, z)))
                low.append(bm.verts.new((x, y, lift - 0.09 if seed == 1 else lift - 0.22)))
        q = lambda g, i, j: g[j * n + i]  # noqa: E731
        for j in range(m - 1):
            for i in range(n - 1):
                bm.faces.new((q(top, i, j), q(top, i + 1, j), q(top, i + 1, j + 1), q(top, i, j + 1)))
                bm.faces.new((q(low, i, j + 1), q(low, i + 1, j + 1), q(low, i + 1, j), q(low, i, j)))
        for j in range(m - 1):
            bm.faces.new((q(low, 0, j), q(top, 0, j), q(top, 0, j + 1), q(low, 0, j + 1)))
            bm.faces.new((q(top, n - 1, j), q(low, n - 1, j), q(low, n - 1, j + 1), q(top, n - 1, j + 1)))
        for i in range(n - 1):
            bm.faces.new((q(top, i, 0), q(low, i, 0), q(low, i + 1, 0), q(top, i + 1, 0)))
            bm.faces.new((q(low, i, m - 1), q(top, i, m - 1), q(top, i + 1, m - 1), q(low, i + 1, m - 1)))
    t = np.linspace(0, math.tau, 20, endpoint=False)  # rolled coat
    loft(bm, [[(x, 2.55 + r * 1.25 * math.cos(a), 0.86 + r * math.sin(a)) for a in t] for x, r in ((-0.95, 0.05), (-0.9, 0.26), (-0.4, 0.34), (0.3, 0.30), (0.85, 0.27), (0.9, 0.05))])


patch = lambda co: np.floor(co[:, 0] / 0.62) * 3 + np.floor(co[:, 1] / 0.62) * 5  # noqa: E731
carve("CampBed", R.cloth("#575044", "#5E463E", "#484E52", "#6C6452", dust=0.4), bedroll, 2600, voxel=0.045, arris=0.02, texels=52, hidden={4: 0.03}, relief=lambda co, n: 0.035 * soft(co, 2.0, 6, 3) - (co[:, 2] > 0.62) * (co[:, 1] < 1.2) * 0.03 * step(0.42, 0.5, np.maximum(*(np.abs((co[:, i] / 0.62) % 1 - 0.5) for i in (0, 1)))),
      paint=lambda co, n: dict(**{c: 1.0 * (co[:, 2] > 0.60) * (co[:, 1] < 1.2) * (patch(co) % 4 == k) for k, c in enumerate(("one", "two", "three"))}, damp=0.4 * foot(co, 0.3), soot=0.2))


def fire_drum(bm, cell):
    """An oil drum with its lid cut out and holes punched low, stood on bricks."""
    n = 40 if cell else 18
    lathe(bm, [(0.0, 0.42), (0.98, 0.40), (1.0, 0.44), (1.0, 1.28), (1.05, 1.34), (1.0, 1.40), (1.0, 2.12), (1.05, 2.18), (1.0, 2.24), (1.0, 3.10), (1.04, 3.14), (1.0, 3.18), (0.94, 3.12), (0.94, 1.9), (0.0, 1.8)], n)
    for a in (0.6, 2.2, 3.9, 5.3):
        c, s = math.cos(a), math.sin(a)
        before = len(bm.verts)
        box(bm, (-0.45, -0.22, 0), (0.45, 0.22, 0.42), 0.0, cell)
        bm.verts.ensure_lookup_table()
        for v in bm.verts[before:]:
            v.co = L.Matrix.Translation((c * 0.62, s * 0.62, 0)) @ (L.Matrix.Rotation(a + 0.5, 4, "Z") @ v.co)


holes_ = lambda co: sum(step(0.15, 0.11, np.hypot((np.arctan2(co[:, 1], co[:, 0]) - a + math.pi) % math.tau - math.pi, co[:, 2] - z)) for a in np.arange(-3, 3.2, 0.78) for z in (0.85, 1.72)) * (np.hypot(co[:, 0], co[:, 1]) > 0.97)  # noqa: E731
part("CampDrum", steel(paint="#4E4A42", second="#7A4A34", base="#3A2A22", pale="#6A4030", grain=1.4), fire_drum, voxel=None, cell=0.07, texels=70, real=1500, relief=lambda co, n: -0.10 * holes_(co), paint=lambda co, n: dict(one=0.5 - 0.5 * step(1.2, 2.8, co[:, 2]) + 0.3 * soft(co, 0.9, 4, 4), rust=0.5, soot=np.clip(0.25 + 0.7 * step(1.6, 3.0, co[:, 2] + 0.5 * soft(co, 0.8, 7, 3)) + holes_(co), 0, 1)))
part("CampCoals", plain("#E0672A", 0.8, 0.0), lambda bm, cell: [lathe(bm, [(0, -0.16), (r, -0.02), (r * 0.8, 0.13), (0, 0.17)], 7, at=(x, y, z)) for x, y, z, r in ((0, 0, 0, 0.24), (0.35, 0.1, -0.03, 0.2), (-0.3, 0.2, 0, 0.22), (0.1, -0.35, -0.02, 0.2), (-0.35, -0.25, -0.04, 0.18), (0.25, 0.42, -0.02, 0.19), (0.52, -0.25, -0.05, 0.16))], voxel=None, cell=0.06, texels=60, flat=True)
part("CampBurnt", wood(tint="#2D2926", pale="#77736A", dark="#100E0D"), lambda bm, cell: [tube(bm, wander(a, b, 3 + i, 0.05, 6), r, 9 if cell else 6) for i, (a, b, r) in enumerate((((-0.5, -0.3, 1.8), (0.55, 0.45, 3.7), 0.15), ((0.6, -0.2, 1.8), (-0.45, 0.5, 3.5), 0.13), ((0.1, 0.6, 1.8), (0.0, -0.75, 3.45), 0.16)))], voxel=None, cell=0.05, texels=52, real=420, relief=lambda co, n: 0.03 * soft(co, 3, 5, 3), paint=lambda co, n: dict(two=0.3))

# --- The chop shop ---------------------------------------------------------------------------------------------------------------


def hoist(bm, cell):
    """Three pipes chained at the top, a chain block, its hook hanging, the free chain looped over a leg."""
    n = 14 if cell else 7
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        tube(bm, [(c * 4.3, s * 4.3, 0), (-c * 0.62, -s * 0.62, 12.4)], 0.17, n)
        lathe(bm, [(0, 0), (0.42, 0), (0.42, 0.06), (0, 0.06)], n, at=(c * 4.3, s * 4.3, 0))
    for z in (10.5, 10.7, 10.9):
        turn = np.linspace(0, math.tau, 17)
        tube(bm, [(0.42 * math.cos(t), 0.42 * math.sin(t), z + 0.05 * math.sin(3 * t)) for t in turn], 0.06, 6)
    lathe(bm, [(0, 8.45), (0.34, 8.5), (0.46, 8.7), (0.46, 9.25), (0.34, 9.45), (0, 9.5)], n + 6)
    tube(bm, [(0, 0, 9.4), (0, 0, 10.6)], 0.05, 6)
    for x, z0 in ((0.0, 6.7), (0.24, 5.2), (-0.24, 4.6)):  # chain: links turned by turns
        zs = np.arange(z0, 8.6, 0.17)
        for i, z in enumerate(zs):
            d = (0.055, 0) if i % 2 else (0, 0.055)
            t = np.linspace(0, math.tau, 9 if cell else 6)
            tube(bm, [(x + d[0] * math.cos(a), d[1] * math.cos(a), z + 0.10 * math.sin(a)) for a in t], 0.022, 5 if cell else 3)
    tube(bm, [(0, 0, 6.7), (0, 0, 6.45), (0.16, 0, 6.25), (0.16, 0, 6.02), (0, 0, 5.9), (-0.16, 0, 6.02), (-0.18, 0, 6.18)], 0.05, 8)


part("CampHoist", steel(paint="#5E6A68", base="#4A2F24", grain=1.7, pale="#56412F"), hoist, voxel=None, cell=0.08, texels=44, real=6500, paint=worn(7, 0.5))


def car_door(bm, cell=None):
    """Off a Lada: an outer skin that bulges, a window frame, the lining torn off to show the ribs."""
    edge = [(-1.75, 0.15), (1.55, 0.0), (1.80, 0.5), (1.80, 2.3), (1.05, 4.0), (-1.70, 4.05), (-1.80, 2.3)]
    glass = [(-1.45, 2.45), (1.45, 2.45), (0.86, 3.75), (-1.42, 3.8)]
    skin = R.fret(edge, [glass], -0.11, 0.11)
    skin(bm, cell)
    pan = [(-1.55, 0.35), (1.45, 0.22), (1.6, 0.6), (1.6, 2.1), (-1.6, 2.1)]
    loft(bm, [[(x * f, y, 1.15 + (z - 1.15) * f) for x, z in pan] for f, y in ((1.0, -0.10), (0.92, -0.20), (0.4, -0.25))])
    box(bm, (-1.3, 0.10, 0.6), (1.2, 0.2, 0.85))
    box(bm, (-1.3, 0.10, 1.6), (1.3, 0.2, 1.8))
    tube(bm, [(-1.45, -0.22, 1.85), (-1.45, -0.34, 1.85), (-1.0, -0.34, 1.85), (-1.0, -0.22, 1.85)], 0.05, 8)


for i, tint in enumerate(("#7E8A86", "#6E4038")):
    carve(f"CampCarDoor{i + 1}", steel(paint=tint, base="#4A2F24", pale="#6A4330", grain=1.3), car_door, 900, voxel=0.045, arris=0.03, texels=60, relief=lambda co, n, i=i: 0.010 * soft(co, 0.9, 5 + i, 3), paint=lambda co, n, i=i: dict(one=0.80 + 0.35 * soft(co, 0.9, 4 + i, 4) - 0.6 * foot(co, 0.5) - 0.5 * (n[:, 1] > 0.5), rust=np.clip(0.6 * foot(co, 0.8) + 0.3 * runs(co, n), 0, 1), soot=0.25))


def bonnet(bm, cell=None):
    nx, ny = 26, 22
    top = [[(-2.3 + 4.6 * i / (nx - 1), -1.7 + 3.4 * j / (ny - 1)) for j in range(ny)] for i in range(nx)]
    z = lambda x, y: 0.30 - 0.05 * x * x * 0.6 - 0.05 * y * y + 0.05 * (abs(y) < 0.5)  # noqa: E731
    hi = [[bm.verts.new((x, y * (1 - 0.05 * (x > 1.6)), z(x, y))) for x, y in row] for row in top]
    lo = [[bm.verts.new((x, y * (1 - 0.05 * (x > 1.6)), z(x, y) - 0.12)) for x, y in row] for row in top]
    for a in range(nx - 1):
        for b in range(ny - 1):
            bm.faces.new((hi[a][b], hi[a + 1][b], hi[a + 1][b + 1], hi[a][b + 1]))
            bm.faces.new((lo[a][b + 1], lo[a + 1][b + 1], lo[a + 1][b], lo[a][b]))
        bm.faces.new((hi[a + 1][0], hi[a][0], lo[a][0], lo[a + 1][0]))
        bm.faces.new((hi[a][ny - 1], hi[a + 1][ny - 1], lo[a + 1][ny - 1], lo[a][ny - 1]))
    for b in range(ny - 1):
        bm.faces.new((hi[0][b], hi[0][b + 1], lo[0][b + 1], lo[0][b]))
        bm.faces.new((hi[nx - 1][b + 1], hi[nx - 1][b], lo[nx - 1][b], lo[nx - 1][b + 1]))


carve("CampBonnet", steel(paint="#A29C8A", base="#4A2F24", grain=1.2), bonnet, 520, voxel=0.045, arris=0.025, texels=56, relief=lambda co, n: 0.012 * soft(co, 0.8, 4, 3), paint=lambda co, n: dict(one=0.8 + 0.4 * soft(co, 0.8, 4, 4) - 0.4 * (n[:, 2] < -0.3), rust=0.35, soot=0.2))


def hubcap(bm, cell):
    n = 40 if cell else 20
    q = lambda r, y: (r, -y)  # noqa: E731
    before = len(bm.verts)
    lathe(bm, [q(0, 0.20), q(0.18, 0.19), q(0.24, 0.12), q(0.42, 0.10), q(0.50, 0.17), q(0.62, 0.15), q(0.68, 0.02), q(0.66, 0.0), q(0.0, 0.03)][::-1], n)
    bm.verts.ensure_lookup_table()
    for v in bm.verts[before:]:
        v.co = L.Vector((v.co.x, v.co.z, v.co.y))
    for i in range(3):  # bound with wire to a nail
        tube(bm, [(-0.72, 0.02, 0.05 * i), (-0.3, -0.21 - 0.01 * i, 0.02 + 0.06 * i), (0.3, -0.21, 0.08 * i - 0.1), (0.75, 0.02, 0.05 * i - 0.05)], 0.018, 5)
    tube(bm, [(0.0, 0.02, 0.62), (0.05, -0.03, 0.95), (0.0, 0.03, 1.05)], 0.018, 5)


part("CampHub", steel(paint="#A3A199", base="#5A4436", grain=0.6), hubcap, voxel=None, cell=0.04, texels=110, real=700, paint=lambda co, n: dict(one=0.9 + 0.2 * soft(co, 1.6, 4, 4), rust=0.4, soot=0.25))


def tarp(bm, cell):
    """A lorry's canvas slung from a garage roof to two props: x 11 wide, falling from y = 0, sagging with old rain."""
    nx, ny = (112, 84) if cell else (12, 10)
    hi, lo = [], []
    for i in range(nx):
        for j in range(ny):
            u, v = i / (nx - 1), j / (ny - 1)
            x, y = -5.5 + 11 * u, -8.2 * v
            z = 8.9 - 1.9 * v - 1.15 * math.sin(math.pi * u) * math.sin(math.pi * min(v * 1.05, 1)) - 0.45 * math.sin(math.pi * u) * v
            z += 0.05 * math.sin(u * 23 + v * 3) * (0.3 + v) + 0.04 * math.sin(v * 17 + u * 5)
            hi.append(bm.verts.new((x, y + 0.25 * v * math.sin(math.pi * u), z)))
            lo.append(bm.verts.new((x, y + 0.25 * v * math.sin(math.pi * u), z - 0.05)))
    for i in range(nx - 1):
        for j in range(ny - 1):
            a, b, c, d = i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1
            bm.faces.new((hi[d], hi[c], hi[b], hi[a]))
            bm.faces.new((lo[a], lo[b], lo[c], lo[d]))
    rim = [i * ny for i in range(nx)] + [(nx - 1) * ny + j for j in range(1, ny)] + [i * ny + ny - 1 for i in range(nx - 2, -1, -1)] + [j for j in range(ny - 2, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((hi[a], hi[b], lo[b], lo[a]))


part("CampTarp", R.cloth("#5A5C4C", "#6E6A58", "#46483E", dust=0.45, weave=14), tarp, voxel=None, cell=0.1, arris=0.0, texels=34, real=2200, relief=lambda co, n: 0.02 * soft(co, 1.6, 5, 3), paint=lambda co, n: dict(one=0.0, two=1.0 * (np.abs((co[:, 0] + 5.5) % 3.66 - 0.1) < 0.09), damp=np.clip(0.9 * np.exp(-((co[:, 0] / 2.4) ** 2) - ((co[:, 1] + 5) / 2.2) ** 2), 0, 1), soot=0.25))
part("CampTarpPole", wood(tint="#6A5E4E", pale="#8A8172", dark="#30281F"), lambda bm, cell: tube(bm, wander((0, 0, -0.4), (0, 0, 7.3), 6, 0.10, 10), 0.17, 12 if cell else 7), voxel=None, cell=0.06, texels=44, real=260, relief=lambda co, n: 0.02 * soft(co, 2, 5, 3), paint=lambda co, n: dict(two=0.45, damp=0.4 * foot(co, 0.6)))
part("CampGuy", plain("#6E675A", 0.95, 0.4), lambda bm, cell: tube(bm, [(-3, 0, 0), (3, 0, 0)], 0.04, 6 if cell else 4), voxel=None, cell=0.1, texels=30)

# --- Put together ------------------------------------------------------------------------------------------------------------------


def camps(atlas):
    k = L.Piece("Camp_Washing_01", atlas)
    k.add("CampPost", (-LINE / 2, 0, 0)).add("CampPost", (LINE / 2, 0, 0), (0, 0, 180)).add("CampRope", (0, 0, 0.45)).add("CampProp", (3.3, 0, 0))
    rng = np.random.default_rng(11)
    for name, x in (("CampVest", -7.2), ("CampTrousers", -4.9), ("CampSheet", -1.3), ("CampShirt", 5.2), ("CampSmall", 7.35)):
        slope = math.degrees(math.atan(8 * x / LINE**2))
        z = sag(x) + 0.45
        k.add(name, (x, 0, z), (0, -slope, rng.uniform(-3, 3)))
        w = {"CampSheet": 1.9, "CampSmall": 0.42}.get(name, 0.66)
        for s in (-1, 1):
            k.add("CampPeg", (x + s * w, 0, sag(x + s * w) + 0.45))
    yield k
    yield L.Piece("Camp_ChopBlock_01", atlas).add("CampBlock").add("CampAxe", (0.35, 0.05, 2.42), (0, -112, 14))
    k = L.Piece("Camp_Splits_01", atlas)  # thrown round it
    for i in range(26):
        r, a = 1.7 + 2.2 * rng.random() ** 1.3, rng.uniform(0, math.tau)
        k.add(f"CampSplit{i % 3 + 1}", (r * math.cos(a), r * math.sin(a), 0.18 + 0.35 * (i % 4 == 0)), (rng.uniform(0, 360), rng.uniform(-12, 12), rng.uniform(0, 360)))
    yield k
    k = L.Piece("Camp_Stack_01", atlas)
    for row, count in enumerate((6, 5, 4, 3)):
        for i in range(count):
            k.add(f"CampSplit{(i + row) % 3 + 1}", (0.05 * rng.normal(), -2.2 + 0.86 * (i + row / 2), 0.05 + 0.62 * row), (rng.uniform(-14, 14), 0, rng.uniform(-4, 4)))
    yield k
    yield L.Piece("Camp_Bedroll_01", atlas).add("CampBed")
    yield L.Piece("Camp_Rag_01", atlas).add("CampRag")
    yield L.Piece("Camp_FireDrum_01", atlas).add("CampDrum").add("CampBurnt")
    yield L.Piece("Camp_Coals_01", atlas).add("CampCoals")
    yield L.Piece("Camp_Hub_01", atlas).add("CampHub")
    yield L.Piece("Camp_Hoist_01", atlas).add("CampHoist")
    k = L.Piece("Camp_CarParts_01", atlas)  # leaned on a wall at y = 0
    k.add("CampCarDoor1", (-3.2, -0.9, 0.05), (-14, 0, 3)).add("CampCarDoor2", (-0.4, -1.1, 0.05), (-17, 2, -5)).add("CampCarDoor1", (-2.0, -1.5, 0.05), (-20, -3, 8)).add("CampBonnet", (3.4, -0.75, 1.78), (72, 0, 0))
    yield k
    k = L.Piece("Camp_Tarp_01", atlas).add("CampTarp")
    for s in (-1, 1):
        k.add("CampTarpPole", (s * 5.35, -8.05, 0), (0, s * -2, 90 * s))
        stretched(k, "CampGuy", (s * 5.4, -8.1, 7.0), (s * 7.0, -11.6, 0.0))
    yield k


PARTS_ = ["CampPost", "CampRope", "CampProp", "CampSheet", "CampVest", "CampTrousers", "CampShirt", "CampSmall", "CampRag", "CampPeg", "CampBlock", "CampSplit1", "CampSplit2", "CampSplit3", "CampAxe", "CampBed", "CampDrum", "CampCoals", "CampBurnt", "CampHoist", "CampCarDoor1", "CampCarDoor2", "CampBonnet", "CampHub", "CampTarp", "CampTarpPole", "CampGuy"]
group("Suburbs_Camps", PARTS_, camps, 0.75)  # the coals are orange

at_ = lambda n, x, y, turn=0, z=0: ("Suburbs_Camps", n, (x, y, z), turn)  # noqa: E731
SCENES["camp_squat"] = ([at_("Camp_Washing_01", 0, 4), at_("Camp_ChopBlock_01", -5, -4), at_("Camp_Splits_01", -5, -4), at_("Camp_Stack_01", 0.6, -4), at_("Camp_Bedroll_01", 5, -4, 70), at_("Camp_Rag_01", 9, -3, 0, 4)], (-6, -24, 7), (1, 0, 3.2), 32)
SCENES["camp_chop"] = ([at_("Camp_Hoist_01", -6, 2), at_("Camp_FireDrum_01", 1.5, -4), at_("Camp_Coals_01", 1.5, -4, 0, 2.0), at_("Camp_CarParts_01", 1, 6), at_("Camp_Tarp_01", 14, 8), at_("Camp_Hub_01", 6, -4, 0, 2)], (-6, -26, 8), (4, 0, 4.2), 30)

if __name__ == "__main__":
    main()
