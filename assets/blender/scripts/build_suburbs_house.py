"""The Suburbs' log houses (O1), sculpted the way build_halt.py does it. Three plans off one set of logs, with a room
that can be furnished and an entry behind it.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_house.py -- parts | pieces | look <group>

Sizes: SHEET: IZBA and SHEET: LOG TERRACE HOUSE (1 stud = 0.28 m), checked against docs/references/zones/suburbs
(izba_grey_long, dacha_lane_track) and docs/references/suburbs (the Tomsk row):
  room 21 x 21, entry 10 deep; logs 0.96-1.06 across, 14 courses of 0.86, ends 0.7-1.1 past the corner
  floor 3.7 up, five steps; roof 38 degrees; three road windows 3.0 x 4.2 in carved surrounds with a crown
Walls are hewn flat inside, as they were, and painted there; outside the logs are bare and silvered.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from brick_lib import COURSE as BRICK
from brick_lib import Brickwork, Face, brick, span
from build_halt import bar, bolts, concrete, edge_of, part, plain, plank, runs, several, splits, steel, timber, wood_paint, wood_relief
from part_lib import box, extrude, lathe, loft, step, tube, wander
from suburbs_lib import SCENES, H, L, boards, group, main, sash, shards, soft, stretched, upright, widths

COURSE, COUNT = 0.86, 14
BASE = 1.35  # the plinth's top
EAVES = BASE + COURSE * COUNT
FLOOR, CEIL = 3.7, 12.55
SLOPE = math.radians(38)
WIN_W, WIN_H, WIN_Z = 3.0, 4.2, 6.15
DOOR_W, DOOR_H = 3.5, 7.0

# --- Logs --------------------------------------------------------------------------------------------------


def log(long, r0, r1, seed, sides=10, every=6.0):
    """Tapered, a little bent, never round, hewn flat on its +y side; end faces dished and off square."""
    rng = np.random.default_rng(seed)
    bow = rng.uniform(-0.05, 0.05, 2)
    slant = rng.uniform(-0.05, 0.05, 4)

    def base(bm, cell):
        n = max(2, round(long / every)) if cell is None else round(long / 0.07)
        m = sides if cell is None else 66
        t = np.linspace(0, math.tau, m, endpoint=False) + math.pi / m
        rings = []
        for i in range(n + 1):
            s = i / n
            x = long * (s - 0.5)
            r = r0 + (r1 - r0) * s
            at = np.stack([np.full(m, x * 0.12), np.cos(t + x * 0.02), np.sin(t + x * 0.02)], axis=1)
            r = r * (1 + 0.085 * soft(at, 0.9, seed, 3))
            y, z = r * np.cos(t), r * np.sin(t)
            y = np.minimum(y, 0.33 + 0.01 * np.sin(x * 1.7 + z * 5))
            swell = math.sin(math.pi * s)
            lean = (slant[0] * y + slant[1] * z) * (s < 1e-6) + (slant[2] * y + slant[3] * z) * (s > 1 - 1e-6)
            rings.append(np.stack([x + lean, y + bow[0] * swell, z + bow[1] * swell], axis=1))
        if cell is not None:  # the cut ends, ring by ring, so they can crack
            for end, k in ((0, -1), (len(rings) - 1, 1)):
                outer = rings[0] if k < 0 else rings[-1]
                mid = outer.mean(axis=0)
                caps = [mid + (outer - mid) * f for f in np.linspace(1, 0.03, 16)[1:]]
                rings = [*caps[::-1], *rings] if k < 0 else [*rings, *caps]
        loft(bm, rings)

    return base


def log_grooves(long, r, seed, count):
    """Drying cracks along the side that is seen, and the star in the cut ends."""
    rng = np.random.default_rng(seed + 90)
    out = []
    for _ in range(count):
        a = math.radians(rng.uniform(140, 235))
        a0 = rng.uniform(-long / 2, long * 0.15)
        reach = long * rng.uniform(0.25, 0.5)
        spot = lambda x, a=a: (x, 0.99 * r * math.cos(a), 0.99 * r * math.sin(a))  # noqa: E731
        out.append((wander(spot(a0), spot(a0 + reach), seed + _, 0.03, 12), rng.uniform(0.02, 0.04), rng.uniform(0.05, 0.10)))
    for end in (-1, 1):
        for _ in range(3):
            a = rng.uniform(0, math.tau)
            out.append(([(end * long / 2, 0, 0), (end * long / 2, 0.8 * r * math.cos(a), 0.8 * r * math.sin(a))], 0.018, 0.06))
    return out


def log_paint(long, seed, low):
    def paint(co, n):
        x, y, z = co.T
        inside = step(0.28, 0.32, y) * (n[:, 1] > 0.55)
        held = 0.72 + 0.45 * soft(co, 0.5, seed, 4)
        joint = step(0.30, 0.46, np.abs(z)) * (y < 0.28)
        ends = np.abs(n[:, 0]) > 0.7
        return dict(one=inside * held, damp=np.clip((0.75 if low else 0.18) + 0.35 * soft(co, 0.35, seed + 3, 3) + 0.4 * edge_of(x, long / 2, 0.7), 0, 1) * (1 - inside), soot=np.clip(0.75 * joint, 0, 1), broken=0.75 * ends)

    return paint


SILVER = timber(paint="#8E9C96", tint="#81796C", dark="#443D34")
LOGS = {}
for name, long, r0, r1, sides, seed, low in (("LogA", 24, 0.53, 0.49, 10, 3, 0), ("LogB", 24, 0.51, 0.50, 10, 4, 0), ("LogC", 24, 0.52, 0.47, 10, 5, 0), ("LogLow", 24, 0.55, 0.52, 10, 6, 1), ("LogD", 12, 0.52, 0.49, 10, 7, 0), ("LogE", 12, 0.51, 0.49, 10, 8, 0), ("LogF", 5, 0.51, 0.50, 10, 9, 0), ("LogG", 5, 0.52, 0.49, 10, 10, 0)):
    LOGS[name] = long
    part(name, SILVER, log(long, r0, r1, seed), voxel=None, cell=0.07, texels=78, seed=seed * 7, relief=wood_relief(seed, 0.024), grooves=log_grooves(long, r0, seed, 3 if long > 8 else 1), paint=log_paint(long, seed, low),
         moss=(lambda co, n: 0.45 * step(0.1, 0.4, -co[:, 1]) * (0.6 + soft(co, 0.6, 5, 3)) * np.clip(n[:, 2] + 0.5, 0, 1)) if low else None)


def lay(k, a, b, i, seed, low=False):
    """One log from a to b with its flat side on the left; butt and top ends take turns."""
    long = float(np.linalg.norm(np.subtract(b, a)))
    names = ["LogLow"] if low and long > 14 else ["LogA", "LogB", "LogC"] if long > 15 else ["LogD", "LogE"] if long > 7 else ["LogF", "LogG"]
    name = names[(i * 7 + seed) % len(names)]
    if i % 2:
        stretched(k, name, b, a, 180)
    else:
        stretched(k, name, a, b, 0)


def wall(k, p, q, half, holes=(), seed=0, reach=(True, True), top=COUNT, skip=()):
    """Courses from p to q (x, y), inside on the left. `half` = 1 lifts it half a course, for walls that cross."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    long = np.linalg.norm(q - p)
    way = (q - p) / long
    rng = np.random.default_rng(seed + 400)
    for i in range(top):
        if i in skip:
            continue
        z = BASE + COURSE * (i + 0.5 + 0.5 * half)
        cuts = [(-rng.uniform(0.7, 1.1) if reach[0] else 0.0, long + (rng.uniform(0.7, 1.1) if reach[1] else 0.0))]
        for u0, u1, z0, z1 in holes:
            if z0 - 0.15 < z < z1 + 0.15:
                cuts = [c for s, e in cuts for c in ((s, min(e, u0)), (max(s, u1), e)) if c[1] - c[0] > 0.3]
        for j, (s, e) in enumerate(cuts):
            if e - s > 27:  # no tree is that long: two, butted over the cross wall
                m = SPLICE
                lay(k, (*(p + way * s), z), (*(p + way * m), z), i + j, seed, i < 1)
                lay(k, (*(p + way * m), z), (*(p + way * e), z), i + j + 1, seed, i < 1)
            else:
                lay(k, (*(p + way * s), z), (*(p + way * e), z), i + j, seed, i < 1)


SPLICE = 21.5

# --- Windows ---------------------------------------------------------------------------------------------------

TRIM = timber(paint="#A9A698", tint="#7C7467")


def arch(points):
    """Half an outline given from the middle outwards, mirrored."""
    return [(-x, z) for x, z in points[::-1] if x > 0] + [(x, z) for x, z in points]


def curl(cx, cz, r, a0, a1, n=6):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


CROWNS = [
    [(0, 1.55), (0.22, 1.30), *curl(0.75, 1.10, 0.42, 150, 20), (1.32, 0.80), *curl(1.62, 0.55, 0.30, 110, -20), (2.02, 0.25), (2.02, 0.0)],
    [(0, 1.70), (0.55, 1.22), (1.10, 0.98), (1.10, 0.74), (1.62, 0.52), (2.02, 0.30), (2.02, 0.0)],
    [*curl(0, 0.35, 0.95, 90, 25, 7), *curl(1.36, 0.42, 0.36, 160, 10, 6), (2.02, 0.28), (2.02, 0.0)],
]


def rosette(bm, x, z, r, y, cell):
    n = 20 if cell else 8
    rows = [[(x + f * r * math.cos(a), y - d, z + f * r * math.sin(a)) for a in np.linspace(0, math.tau, n, endpoint=False)] for f, d in ((1, -0.01), (0.86, 0.05), (0.5, 0.05), (0.38, 0.09), (0.05, 0.09))]
    loft(bm, rows)


def surround(style):
    """Side boards, a sill with a drip, an apron, and a head of frieze, cornice and crown, all standing off the logs."""
    crown = CROWNS[style]

    def base(bm, cell):
        w, h = WIN_W / 2, WIN_H
        for side in (-1, 1):
            a, b = sorted((side * (w - 0.04), side * (w + 0.52)))
            box(bm, (a, -0.10, -0.1), (b, 0.0, h + 0.12), 0.0, cell, "z")
            c = side * (w + 0.24)
            box(bm, (c - 0.13, -0.17, 0.35), (c + 0.13, -0.10, h - 0.3), 0.0, cell, "z")
            for z in np.linspace(0.62, h - 0.55, 5):  # diamonds nailed on
                extrude(bm, [(c - 0.12, z), (c, z - 0.24), (c + 0.12, z), (c, z + 0.24)], -0.225, -0.165, "y", cell)
        box(bm, (-w - 0.72, -0.40, -0.24), (w + 0.72, 0.0, -0.08), 0.0, cell)  # sill
        extrude(bm, arch([(0, -0.95), (0.35, -0.80), (0.75, -0.92), (1.15, -0.74), (1.55, -0.86), (w + 0.45, -0.60), (w + 0.45, -0.24)]), -0.09, -0.01, "y", cell)
        box(bm, (-w - 0.52, -0.12, h + 0.12), (w + 0.52, 0.0, h + 0.72), 0.0, cell)  # frieze
        for i in range(9):
            x = -w - 0.30 + i * (2 * w + 0.60) / 8
            box(bm, (x - 0.09, -0.19, h + 0.20), (x + 0.09, -0.12, h + 0.62), 0.0, cell, "z")
        extrude(bm, [(-0.44, h + 0.80), (0.0, h + 0.72), (0.0, h + 0.94), (-0.34, h + 0.94), (-0.44, h + 0.88)], -w - 0.78, w + 0.78, "x", cell)  # cornice
        extrude(bm, [(x, z + h + 0.94) for x, z in arch(crown)], -0.15, -0.04, "y", cell)
        rosette(bm, 0, h + 0.94 + 0.55, 0.30, -0.15, cell)
        for side in (-1, 1):
            rosette(bm, side * 0.98, h + 0.94 + 0.38, 0.17, -0.15, cell)

    return base


def trim_paint(seed):
    return lambda co, n: dict(one=0.55 + 0.36 * soft(co, 1.4, seed, 4) - 0.25 * (n[:, 2] > 0.6), damp=np.clip(runs(co, n, 0.6) + 0.35 * (n[:, 2] > 0.6), 0, 1), soot=0.25)


for i in range(3):
    part(f"Surround{i + 1}", TRIM, surround(i), voxel=None, cell=0.05, texels=92, hidden={3: 0.2}, relief=lambda co, n: 0.006 * soft(co, 5, 3, 3), paint=trim_paint(20 + i))


def window_box(bm, cell):
    """The boards that line the logs' cut ends, and the casing inside."""
    w, h = WIN_W / 2, WIN_H
    for side in (-1, 1):
        a, b = sorted((side * w, side * (w - 0.10)))
        box(bm, (a, -0.45, 0), (b, 0.46, h), 0.0, cell, "z")
        a, b = sorted((side * (w - 0.04), side * (w + 0.45)))
        box(bm, (a, 0.42, -0.1), (b, 0.50, h + 0.45), 0.0, cell, "z")
    box(bm, (-w, -0.45, h - 0.1), (w, 0.46, h), 0.0, cell)
    box(bm, (-w - 0.3, -0.40, 0), (w + 0.3, 0.95, 0.12), 0.0, cell)
    box(bm, (-w - 0.04, 0.42, h - 0.04), (w + 0.04, 0.505, h + 0.45), 0.0, cell)


part("WindowBox", TRIM, window_box, voxel=None, cell=0.07, texels=56, paint=trim_paint(30))


def casement(bm, cell):
    """Two leaves under a fixed light, as in every village house."""
    w, h = WIN_W - 0.2, WIN_H - 0.22
    box(bm, (-w / 2, 0, 0), (w / 2, 0.16, 0.18), 0.0, cell)
    box(bm, (-w / 2, 0, h - 0.18), (w / 2, 0.16, h), 0.0, cell)
    for x in (-w / 2, w / 2 - 0.18):
        box(bm, (x, 0, 0.18), (x + 0.18, 0.16, h - 0.18), 0.0, cell, "z")
    box(bm, (-w / 2 + 0.18, -0.02, h * 0.66), (w / 2 - 0.18, 0.15, h * 0.66 + 0.2), 0.0, cell)
    box(bm, (-0.14, -0.02, 0.18), (0.14, 0.15, h * 0.66), 0.0, cell, "z")
    box(bm, (-0.05, 0.03, h * 0.66 + 0.2), (0.05, 0.12, h - 0.18), 0.0, cell, "z")
    for side in (-1, 1):
        a, b = sorted((side * 0.14, side * (w / 2 - 0.18)))
        box(bm, (a, 0.03, h * 0.33), (b, 0.12, h * 0.33 + 0.1), 0.0, cell)


part("Casement", TRIM, casement, voxel=None, cell=0.05, texels=84, relief=wood_relief(6, 0.006), paint=trim_paint(33))
GLASS = plain("#59625F", 0.16, 0.75)
for i, keep in enumerate((1.0, 0.75, 0.45)):
    part(f"Pane{i + 1}", GLASS, shards(WIN_W - 0.5, WIN_H - 0.5, 5 + i, 2, 3, keep), voxel=None, cell=0.2, texels=36)


def curtain(seed, torn):
    """Net curtain, a hand's breadth from the glass, gone grey."""
    rng = np.random.default_rng(seed)
    phase = rng.uniform(0, 6)

    def base(bm, cell):
        nx, nz = (15, 4) if cell is None else (150, 90)
        w, h = WIN_W / 2 - 0.12, WIN_H - 0.35
        xs = np.linspace(-w, w * (0.2 if torn else 1), nx)
        for flip in (0, 1):
            grid = []
            for t in np.linspace(0, 1, nz):
                foot = 0.35 + (0.7 * abs(math.sin(3.1 * phase)) if torn else 0)
                grid.append([bm.verts.new((x * (1 - 0.12 * (1 - t)), 0.30 + 0.07 * math.sin(x * 7.5 + phase) * (1.15 - 0.4 * t) + 0.012 * flip, foot + (h - foot) * t + 0.05 * math.sin(x * 4 + phase) * (1 - t))) for x in xs])
            for a, b in zip(grid, grid[1:]):
                for i in range(nx - 1):
                    f = [a[i], a[i + 1], b[i + 1], b[i]]
                    bm.faces.new(f if not flip else f[::-1])

    return base


for i in range(2):
    part(f"Curtain{i + 1}", plain("#A39D8C", 0.9, 0.55), curtain(7 + i, i == 1), voxel=None, cell=0.05, texels=56, paint=lambda co, n: dict(damp=0.4))


def shutter(bm, cell):
    w, h = WIN_W / 2 + 0.05, WIN_H + 0.1
    boards(h, widths(w, 0.5, 71), 0.10, 71, gap=0.02, ragged=0.02, sway=0.005)(bm, cell)


part("Shutter", TRIM, shutter, voxel=None, cell=0.05, texels=84, relief=wood_relief(71, 0.012), paint=lambda co, n: dict(one=0.55 + 0.36 * soft(co, 1.2, 14, 4) - 0.3 * np.exp(-co[:, 0] / 0.5), damp=0.2 + 0.5 * np.exp(-co[:, 0] / 0.5)))
part("ShutterBar", TRIM, plank(1.45, 0.42, 0.10), tris=80, voxel=0.024, arris=0.02, texels=84, paint=wood_paint(1.45, 0.55, 0.15, [(-0.55, 0), (0.55, 0)]))
part("RoughBoard1", timber(tint="#7D7364"), plank(4.6, 0.62, 0.11), tris=100, voxel=0.024, arris=0.02, texels=84, relief=wood_relief(75, 0.02), grooves=splits(4.6, 0.25, 0.055, 75), paint=wood_paint(4.6, 0, 0.15, [(-2.0, 0.1), (2.0, -0.05)]))
part("RoughBoard2", timber(tint="#70675A"), plank(4.6, 0.74, 0.11), tris=100, voxel=0.024, arris=0.02, texels=84, relief=wood_relief(76, 0.02), grooves=splits(4.6, 0.3, 0.055, 76), paint=wood_paint(4.6, 0, 0.15, [(-2.0, -0.1), (2.0, 0.1)]))

# --- Gable and roof ---------------------------------------------------------------------------------------------------

SPAN = 22.0
RISE = SPAN / 2 * math.tan(SLOPE)
GH = (SPAN / 2 + 0.35) * math.tan(SLOPE)


def gable(window, seed, gap=0.024, uneven=0.025):
    wide = widths(SPAN + 0.7, 0.68, seed)
    rng = np.random.default_rng(seed)

    def base(bm, cell):
        x = -SPAN / 2 - 0.35
        for i, w in enumerate(wide):
            a, b = x + gap / 2, x + w - gap / 2
            x += w
            if i in (4, 21) and window:
                continue
            top = lambda u: GH - abs(u) * math.tan(SLOPE)  # noqa: E731
            y = rng.uniform(-uneven, uneven)
            foot = -rng.uniform(0.3, 0.45)
            peak = [(0.0, top(0))] if a < 0 < b else []
            if window and b > -1.25 and a < 1.25:
                spans = [(foot, 2.0, 2.0), (4.7, None, None)]
            else:
                spans = [(foot, None, None)]
            for lo, ha, _ in spans:
                line = [(a, lo), (b, lo)] + ([(b, max(top(b), lo + 0.02)), *peak, (a, max(top(a), lo + 0.02))] if ha is None else [(b, ha), (a, ha)])
                if (ha or min(top(a), top(b))) - lo > 0.05:
                    extrude(bm, line, y - 0.06, y + 0.06, "y", cell)

    return base


def stand_relief(seed, amount=0.02, sawn=False):
    """Grain standing up along the wood; `sawn` boards have it on their faces only, so their edges stay straight."""
    grain = lambda co: amount * (L.E.fractal(co + seed * 3.1, (9, 9, 0.5), 4) + 0.6 * L.E.fractal(co + seed, (3.5, 3.5, 0.25), 3))  # noqa: E731
    return lambda co, n: grain(co) * (np.abs(n[:, 2]) < 0.6) * (step(0.80, 0.98, np.abs(n[:, 1])) if sawn else 1)


def gable_paint(co, n):
    streak = step(0.0, 0.5, L.E.fractal(co + 4.4, (1.8, 1.8, 0.14), 4))
    return dict(damp=np.clip(0.55 * streak + 0.4 * np.exp(-np.clip(co[:, 2] + 0.4, 0, None) / 0.6), 0, 1), soot=0.3 * streak)


part("GableA", upright(tint="#6B5F52", dark="#352E27"), gable(True, 81), voxel=None, cell=0.09, texels=60, hidden={3: 0.4}, relief=stand_relief(81), paint=gable_paint)
part("GableB", upright(tint="#6B5F52", dark="#352E27"), gable(False, 82), voxel=None, cell=0.09, texels=52, hidden={3: 0.4}, relief=stand_relief(82), paint=gable_paint)


def attic(bm, cell):
    sash(2, 2, 2.4, 2.8, 0.09, 0.2, 0.2)(bm, cell)
    box(bm, (-1.55, -0.14, -0.3), (1.55, 0.02, 0.04), 0.0, cell)
    extrude(bm, arch([(0, 3.62), (0.5, 3.35), (1.6, 3.05), (1.6, 2.78)]), -0.12, 0.0, "y", cell)
    for side in (-1, 1):
        a, b = sorted((side * 1.18, side * 1.55))
        box(bm, (a, -0.10, 0.04), (b, 0.0, 2.8), 0.0, cell, "z")


part("Attic", TRIM, attic, voxel=None, cell=0.05, texels=84, hidden={3: 0.4}, paint=trim_paint(41))
part("AtticGlass", GLASS, shards(2.1, 2.5, 12, 2, 2, 0.8), voxel=None, cell=0.2, texels=36)

BAY, LAP, DOWN = 3.36, 0.36, 16.6


def bay(seed, holes=(), tin=False):
    """A strip of roof from ridge to eave: three slate sheets lapped, or one run of seamed iron."""

    def base(bm, cell):
        waves = 7
        nx = (waves * 2 + 1) if cell is None else 100
        xs = np.linspace(-BAY / 2, BAY / 2, nx)
        rows = 3
        for s in range(rows):
            y0, y1 = -s * DOWN / rows, -(s + 1) * DOWN / rows - (0.45 if s < rows - 1 else 0.0)
            ny = 2 if cell is None else 80
            slip = 0.22 * ((seed * 7 + s) % 5 == 0)
            for under in (0, 1):
                grid = []
                for y in np.linspace(y0, y1, ny):
                    t = (y - y0) / (y1 - y0)
                    lift = 0.07 * (1 - t) * 0 + 0.075 * (rows - 1 - s) * 0 - 0.06 * t * 0 + 0.055 * t
                    grid.append([bm.verts.new((x, y - slip, 0.085 * math.cos(math.tau * waves * (x + BAY / 2) / BAY) + lift + 0.04 * ((s + seed) % 2) - 0.05 * under)) for x in xs])
                for a, b in zip(grid, grid[1:]):
                    for i in range(nx - 1):
                        mid = ((xs[i] + xs[i + 1]) / 2, (a[i].co.y + b[i].co.y) / 2)
                        if any(abs(mid[0] - hx) < hw and hy0 > mid[1] > hy1 for hx, hw, hy0, hy1 in holes) and (cell is not None or y0 >= holes[0][2] - 0.01 >= y1):
                            continue
                        f = [a[i], b[i], b[i + 1], a[i + 1]]
                        bm.faces.new(f if not under else f[::-1])
            edge = [(x, y1 - slip, 0.085 * math.cos(math.tau * waves * (x + BAY / 2) / BAY) + 0.055 + 0.04 * ((s + seed) % 2)) for x in xs]
            v = [bm.verts.new(p) for p in edge] + [bm.verts.new((p[0], p[1], p[2] - 0.05)) for p in edge]
            for i in range(nx - 1):
                bm.faces.new([v[i], v[i + nx], v[i + nx + 1], v[i + 1]])

    return base


def roof_paint(seed):
    def paint(co, n):
        up = n[:, 2] > 0
        streak = step(0.0, 0.5, L.E.fractal(co + seed, (1.6, 0.16, 1.6), 4))
        return dict(damp=np.clip(0.55 * streak + 0.35 * soft(co, 0.4, seed, 3), 0, 1) * up, soot=0.4 * streak * up + 0.5 * ~up)

    return paint


def roof_moss(seed, much):
    return lambda co, n: (n[:, 2] > 0) * (much + 0.6 * soft(co, 0.45, seed + 9, 4) + 0.25 * step(-11, -16, co[:, 1]))


for i, much in enumerate((0.16, 0.30, 0.46)):
    part(f"SlateBay{i + 1}", concrete(tint="#7F7D75", dark="#4A4842", lumps=0.4), bay(i + 1), voxel=None, cell=0.05, texels=62, hidden={4: 0.45}, relief=lambda co, n: 0.008 * soft(co, 1.5, 4, 3), paint=roof_paint(i + 3), moss=roof_moss(i + 2, much))
part("SlateLost", concrete(tint="#7F7D75", dark="#4A4842", lumps=0.4), bay(4, [(0, 9, -DOWN / 3, -2 * DOWN / 3 - 0.45)]), voxel=None, cell=0.05, texels=62, hidden={4: 0.45}, paint=roof_paint(9), moss=roof_moss(6, 0.4))
part("Batten", timber(tint="#665D50", dark="#363028"), plank(12, 0.5, 0.14), tris=60, voxel=0.04, arris=0.03, texels=40, relief=wood_relief(85, 0.02), paint=wood_paint(12, 0, 0.25))
part("Rafter16", timber(tint="#665D50", dark="#363028"), plank(16.8, 0.34, 0.5), tris=60, voxel=0.05, arris=0.04, texels=40, relief=wood_relief(86, 0.02), paint=wood_paint(16.8, 0, 0.2))


def barge(bm, cell):
    """The board along the gable's slope, its lower edge sawn in waves."""
    long = DOWN + 0.3
    n = 36
    foot = [(-long / 2 + long * i / (n * 2), -0.30 - 0.14 * (i % 2)) for i in range(n * 2 + 1)] if cell else [(-long / 2, -0.37), (long / 2, -0.37)]
    extrude(bm, [*foot, (long / 2, 0.36), (-long / 2, 0.36)], -0.07, 0.07, "y", None if cell is None else 0.08)


part("Barge16", TRIM, barge, voxel=None, cell=0.05, texels=64, relief=wood_relief(87, 0.008), paint=trim_paint(44))


def ridge(bm, cell):
    t = math.tan(SLOPE)
    f = 0.75
    extrude(bm, [(-f, -f * t - 0.04), (-0.05, 0.0), (0.05, 0.0), (f, -f * t - 0.04), (f, -f * t + 0.02), (0.06, 0.06), (-0.06, 0.06), (-f, -f * t + 0.02)], -4.0, 4.0, "y", cell)


part("Ridge8", steel(paint="#77756D", base="#5B4032", grain=1.1), ridge, voxel=None, cell=0.06, texels=64, hidden={4: 0.3}, relief=lambda co, n: 0.02 * soft(co, 0.8, 3, 3), paint=lambda co, n: dict(one=0.42 + 0.4 * soft(co, 0.8, 4, 4), rust=0.4))

# --- Below, inside and by the door ----------------------------------------------------------------------------------------

part("Plinth", concrete(tint="#87806F", one="#A8A294"), lambda bm: box(bm, (-5.5, -0.42, -1.2), (5.5, 0.42, BASE + 0.05)), tris=420, voxel=0.06, arris=0.07, texels=72, hidden={3: 0.4, 4: 0.1},
     cuts=[((-2.6, -0.45, 1.3), (0.8, 0.2, 0.25)), ((3.2, -0.45, 0.3), (0.6, 0.12, 0.35))], grooves=[(wander((1.2, -0.42, 1.4), (0.7, -0.42, -0.4), 12, 0.12), 0.03, 0.08)],
     relief=lambda co, n: 0.05 * np.abs(soft(co, 1.6, 8, 3)), paint=lambda co, n: dict(one=0.46 + 0.4 * soft(co, 0.8, 5, 4) - 0.6 * np.exp(-np.clip(co[:, 2], 0, None) / 0.4), damp=np.clip(runs(co, n) + np.exp(-np.clip(co[:, 2], 0, None) / 0.5), 0, 1)), moss=lambda co, n: 0.7 * np.exp(-np.clip(co[:, 2], 0, None) / 0.35))
OIL = dict(tint="#75695A", dark="#3A332B")
part("FloorField", timber(paint="#6E4436", **OIL), boards(10.6, widths(10.6, 0.78, 91), 0.2, 91, gap=0.03, ragged=0.0, sway=0.012), voxel=None, cell=0.09, texels=72, hidden={3: 0.2, 0: 0.2, 1: 0.2, 4: 0.3, 5: 0.3}, relief=wood_relief(91, 0.014),
     paint=lambda co, n: dict(one=(n[:, 1] < -0.5) * (0.56 + 0.45 * soft(co, 0.35, 9, 4) - 0.35 * np.exp(-(((co[:, 2] - 5.3) / 2.2) ** 2))), damp=0.12))
part("CeilField", timber(paint="#A9A596", tint="#80776A"), boards(10.6, widths(10.6, 0.85, 93), 0.16, 93, gap=0.03, ragged=0.0, sway=0.012), voxel=None, cell=0.09, texels=52, hidden={3: 0.2, 0: 0.2, 1: 0.2, 4: 0.3, 5: 0.3}, relief=wood_relief(93, 0.012),
     paint=lambda co, n: dict(one=(n[:, 1] < -0.5) * (0.62 + 0.4 * soft(co, 0.4, 19, 4)), damp=np.clip(0.9 * np.exp(-(((co[:, 0] - 3) / 1.6) ** 2) - ((co[:, 2] - 7) / 1.3) ** 2), 0, 1), rust=0.35 * np.exp(-(((co[:, 0] - 3) / 1.9) ** 2) - ((co[:, 2] - 7) / 1.6) ** 2)))
part("Matitsa", timber(paint="#A9A596", tint="#80776A"), plank(22, 0.75, 0.8), tris=60, voxel=0.06, arris=0.06, texels=44, relief=wood_relief(94, 0.02), paint=wood_paint(22, 0.6, 0.1))
part("Skirting", timber(paint="#6E4436", **OIL), plank(10.6, 0.5, 0.12), tris=40, voxel=0.035, arris=0.03, texels=52, paint=wood_paint(10.6, 0.55, 0.1))


def panel_door(bm, cell):
    w, h = DOOR_W - 0.12, DOOR_H - 0.12
    box(bm, (0, 0, 0), (w, 0.14, h), 0.0, cell, "z")
    for x0, x1, z0, z1 in ((0, 0.5, 0, h), (w - 0.5, w, 0, h), (0.5, w - 0.5, 0, 0.75), (0.5, w - 0.5, h * 0.45, h * 0.45 + 0.6), (0.5, w - 0.5, h - 0.6, h)):
        for y0, y1 in ((-0.06, 0.0), (0.14, 0.20)):
            box(bm, (x0, y0, z0), (x1, y1, z1), 0.0, cell, "z")


PEELING = lambda s: (lambda co, n: dict(one=0.60 + 0.38 * soft(co, 1.0, s, 4) - 0.5 * np.exp(-co[:, 2] / 0.5), damp=0.6 * np.exp(-co[:, 2] / 0.6)))  # noqa: E731
part("HouseDoor", timber(paint="#5F4336", tint="#7B7062"), panel_door, voxel=None, cell=0.06, texels=76, relief=stand_relief(97, 0.006), paint=PEELING(97), extras=[(several(bar([(3.05, -0.06, 3.1), (3.05, -0.26, 3.1), (2.75, -0.26, 3.1)], 0.05, 6), bar([(3.05, 0.2, 3.1), (3.05, 0.4, 3.1), (2.75, 0.4, 3.1)], 0.05, 6)), H.RUST)])


def door_frame(bm, cell):
    w, h = DOOR_W / 2, DOOR_H
    for side in (-1, 1):
        a, b = sorted((side * w, side * (w - 0.1)))
        box(bm, (a, -0.52, 0), (b, 0.46, h), 0.0, cell, "z")
        a, b = sorted((side * (w - 0.04), side * (w + 0.5)))
        for y0, y1 in ((-0.62, -0.50), (0.42, 0.50)):
            box(bm, (a, y0, 0), (b, y1, h + 0.45), 0.0, cell, "z")
    box(bm, (-w, -0.52, h - 0.1), (w, 0.46, h), 0.0, cell)
    box(bm, (-w, -0.56, -0.02), (w, 0.50, 0.14), 0.0, cell)
    for y0, y1 in ((-0.625, -0.495), (0.415, 0.505)):
        box(bm, (-w - 0.04, y0, h - 0.04), (w + 0.04, y1, h + 0.45), 0.0, cell)


part("DoorFrame", TRIM, door_frame, voxel=None, cell=0.07, texels=60, paint=trim_paint(50))
part("PorchBoard", timber(tint="#7D7466"), plank(5.6, 0.95, 0.2), tris=90, voxel=0.03, arris=0.04, texels=72, relief=wood_relief(101, 0.02), grooves=splits(5.6, 0.35, 0.1, 101), paint=wood_paint(5.6, 0, 0.3, [(-2.5, 0.2), (2.5, -0.2)]), moss=lambda co, n: 0.35 * np.clip(n[:, 2], 0, 1) * edge_of(co[:, 0], 2.8, 1.0))
part("PorchPost", timber(paint="#A9A698", tint="#7C7467"), plank(8.4, 0.5, 0.5), tris=90, voxel=0.035, arris=0.05, texels=64, relief=wood_relief(103, 0.016), paint=wood_paint(8.4, 0.5, 0.2))
part("PorchRail", timber(paint="#A9A698", tint="#7C7467"), plank(5.0, 0.36, 0.2), tris=60, voxel=0.028, arris=0.03, texels=64, paint=wood_paint(5.0, 0.5, 0.2))

STACK = span(2.5)


def stack(w, courses, first=0):
    w /= 2
    return [Face((-w, -w), (w, -w), courses, first=first), Face((w, -w), (w, w), courses, turn=1, first=first), Face((w, w), (-w, w), courses, first=first), Face((-w, w), (-w, -w), courses, turn=1, first=first)]


H.PARTS["Chimney"] = Brickwork("Chimney", brick(tones=("#6B4236", "#946050"), odd="#453833", heart="#97644F", mortar="#8B8172", paint="#A6A093", grain=0.9), stack(STACK, 24),
                               lambda co, n: dict(four=np.clip(0.42 + 0.5 * soft(co, 0.7, 3, 4) - 0.6 * step(4.6, 6.2, co[:, 2]), 0, 1), damp=0.3, rust=0, soot=np.clip(0.2 + 0.9 * step(4.8, 6.4, co[:, 2]), 0, 1)), seed=61, spalls=0.05, texels=84)
part("ChimneyCap", concrete(tint="#7C766A"), lambda bm: box(bm, (-1.45, -1.45, 0), (1.45, 1.45, 0.34)), tris=200, voxel=0.045, arris=0.05, texels=60, cuts=[((1.4, -1.4, 0.3), (0.4, 0.4, 0.3))], paint=lambda co, n: dict(soot=0.5, damp=0.3))

# --- The houses ----------------------------------------------------------------------------------------------------------


def windows_front(w):
    return [-w * 0.29, 0.0, w * 0.29]


def frame(p, yaw):
    """Places a part on a wall: u along it, d into the room, z up."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return lambda u, d, z: (p[0] + u * c - d * s, p[1] + u * s + d * c, z)


def window(k, at, yaw, u, style, seed, state):
    """state: whole | broken | boarded | shut"""
    rng = np.random.default_rng(seed)
    k.add(f"Surround{style + 1}", at(u, -0.52, WIN_Z), (0, 0, yaw)).add("WindowBox", at(u, 0, WIN_Z), (0, 0, yaw))
    k.add("Casement", at(u, -0.22, WIN_Z + 0.12), (0, 0, yaw))
    k.add(f"Pane{1 if state != 'broken' else rng.integers(2, 4)}", at(u, -0.20, WIN_Z + 0.36), (0, 0, yaw))
    if state in ("whole", "broken") and rng.random() < 0.75:
        k.add(f"Curtain{1 + (rng.random() < 0.4)}", at(u, 0.0, WIN_Z), (0, 0, yaw))
    if state == "boarded":
        for j, z in enumerate((0.5, 1.45, 2.5, 3.5)):
            k.add(f"RoughBoard{(j + seed) % 2 + 1}", at(u + rng.uniform(-0.15, 0.15), -0.72 - 0.02 * (j % 2), WIN_Z + z), (90, rng.uniform(-7, 7), yaw))
    for side in (-1, 1):  # shutters: folded back on the wall, or shut over it
        if state == "boarded" or (state == "broken" and rng.random() < 0.45):
            continue
        shut = state == "shut"
        hang = 0 if rng.random() < 0.75 or shut else rng.uniform(4, 9) * side
        x = u + side * (WIN_W / 2 + 0.62) if not shut else u + side * (WIN_W / 2)
        out = side if not shut else -side
        # boards stand: x -> up, z -> along the wall
        z0 = WIN_Z - 0.05 - (0.25 if hang else 0)
        k.add("Shutter", at(x + (WIN_W / 2 + 0.05 if out > 0 else 0.0), -0.76 if shut else -0.68, z0), (0, -90 + hang, yaw))
        for z in (0.65, 3.6):
            k.add("ShutterBar", at(x + out * (WIN_W / 4) + math.sin(math.radians(hang)) * z, -0.93 if shut else -0.74, z0 + z), (90, hang, yaw))


def house(atlas, name, w, d, seed, style, states, lost=(), porch=1, ends=()):
    """Front (the road) to -y; the room is the front part, the entry behind; the door on the side `porch` points to."""
    global SPLICE
    rng = np.random.default_rng(seed)
    entry = d - 21.5
    x, y0, y1, ym = w / 2, -d / 2, d / 2, -d / 2 + 21.5
    wz = (WIN_Z, WIN_Z + WIN_H)
    hole = lambda u, half=WIN_W / 2: (u - half, u + half, *wz)  # noqa: E731
    fronts = windows_front(w)
    peak = EAVES + 0.45 + x * math.tan(SLOPE)
    sides = [6.2, 14.6]
    door = (21.5 + entry * 0.5 - DOOR_W / 2, 21.5 + entry * 0.5 + DOOR_W / 2, FLOOR, FLOOR + DOOR_H)
    if "Walls" in ends:
        k = L.Piece(f"House_{name}_Walls", atlas)
        wall(k, (-x, y0), (x, y0), 0, [hole(x + u) for u in fronts], seed)
        wall(k, (x, y0), (x, y1), 1, [hole(u) for u in sides] + ([door] if porch > 0 else []), seed + 1)
        wall(k, (x, y1), (-x, y1), 0, [], seed + 2)
        flip = lambda a, b: (d - b, d - a)  # noqa: E731
        SPLICE = d - 21.5
        wall(k, (-x, y1), (-x, y0), 1, [(*flip(*hole(u)[:2]), *wz) for u in sides] + ([(*flip(*door[:2]), *door[2:])] if porch < 0 else []), seed + 3)
        SPLICE = 21.5
        yield k
    if "Trim" in ends:
        k = L.Piece(f"House_{name}_Trim", atlas)
        n = 0
        for u in fronts:
            window(k, frame((0, y0), 0), 0, u, style, seed * 10 + n, states[n % len(states)])
            n += 1
        for u in sides:
            window(k, frame((x, y0), 90), 90, u, style, seed * 10 + n, states[n % len(states)])
            window(k, frame((-x, y0), -90), -90, -u, style, seed * 10 + n + 1, states[(n + 1) % len(states)])
            n += 2
        at = frame((porch * x, y0), 90 * porch)
        k.add("DoorFrame", at(porch * (door[0] + door[1]) / 2, 0, FLOOR), (0, 0, 90 * porch))
        yield k
    if "Inside" in ends:
        k = L.Piece(f"House_{name}_Inside", atlas)
        # the cross wall, door by the stove
        dx = -porch * (x - 4.6)
        wall(k, (x, ym), (-x, ym), 0, [(x - dx - DOOR_W / 2, x - dx + DOOR_W / 2, FLOOR, FLOOR + DOOR_H)], seed + 5, (False, False))
        k.add("DoorFrame", (dx, ym, FLOOR), (0, 0, 180))
        for part_, z, turn in (("FloorField", FLOOR, 90), ("CeilField", CEIL, -90)):
            # they meet down the middle and along the beam: a gap there is a hole in the floor
            w = x - 0.35
            for cx in (-w / 2, w / 2):
                for cy, sy in ((y0 + 10.75 / 2, 10.75), (y0 + 10.75 * 1.5, 10.75), ((ym + y1) / 2, entry - 0.2)):
                    def fit(co, cx=cx, cy=cy, sy=sy, w=w):
                        return np.stack([cx + (co[:, 0] - cx) * w / 10.6, cy + (co[:, 1] - cy) * sy / 10.6, co[:, 2]], axis=1)

                    # boards show their face to -y: lay that face up for a floor, down for a ceiling
                    k.add(part_, (cx - 5.3, cy + (-5.3 if turn > 0 else 5.3), z), (-turn, 0, 0), bend=fit)
        stretched(k, "Matitsa", (-x + 0.3, y0 + 10.75, CEIL - 0.4), (x - 0.3, y0 + 10.75, CEIL - 0.4))
        for a, b in (((-x + 0.42, y0 + 0.42), (x - 0.42, y0 + 0.42)), ((x - 0.42, y0 + 0.42), (x - 0.42, ym - 0.42)), ((-x + 0.42, ym - 0.42), (-x + 0.42, y0 + 0.42))):
            stretched(k, "Skirting", (*a, FLOOR + 0.22), (*b, FLOOR + 0.22), 90)
        yield k
    if "Roof" in ends:
        k = L.Piece(f"House_{name}_Roof", atlas)
        scale = w / SPAN
        grow = lambda co: np.stack([co[:, 0] * scale, co[:, 1], EAVES + 0.05 + (co[:, 2] - EAVES - 0.05) * scale], axis=1)  # noqa: E731
        k.add("GableA", (0, y0 - 0.15, EAVES + 0.05), bend=grow).add("GableB", (0, y1 + 0.15, EAVES + 0.05), (0, 0, 180), bend=grow)
        k.add("Attic", (0, y0 - 0.22, EAVES + 0.05 + 2.0 * scale)).add("AtticGlass", (0, y0 - 0.24, EAVES + 0.2 + 2.0 * scale))
        half = d / 2 + 1.7
        count = round(2 * half / (BAY - LAP))
        pitch = 2 * half / count
        deg = math.degrees(SLOPE)
        long = (x + 1.7) / math.cos(SLOPE)
        for side in (-1, 1):
            ax = np.array((side * math.cos(SLOPE), 0, -math.sin(SLOPE)))
            for i in range(count):
                y = -half + (i + 0.5) * pitch
                pick = "SlateLost" if (side, i) in lost else f"SlateBay{(i * 5 + seed + (side > 0)) % 7 % 3 + 1}"
                top = np.array((side * 0.12, y, peak + 0.42 + 0.05 * (i % 2)))
                down = lambda co, top=top, ax=ax: co + ((co - top) @ ax)[:, None] * ax * (long / DOWN - 1)  # noqa: E731
                k.add(pick, tuple(top), (deg + 0.25 * rng.uniform(-1, 1), 0, 90 * side), bend=down)
            for t in np.linspace(0.8, long - 0.35, 7):
                p = np.array((0, 0, peak + 0.18)) + ax * t
                stretched(k, "Batten", (p[0], -half + 0.15, p[2]), (p[0], 0, p[2]), side * deg)
                stretched(k, "Batten", (p[0], 0, p[2]), (p[0], half - 0.15, p[2]), side * deg)
            for y in np.linspace(-half + 0.5, half - 0.5, 8):
                q = np.array((side * 0.1, y, peak - 0.18))
                stretched(k, "Rafter16", q, q + ax * (long - 0.1))
            for y in (-half, half):
                q = np.array((0, y, peak + 0.12))
                stretched(k, "Barge16", q, q + ax * (long + 0.1))
        for y in np.linspace(-half + 3.9, half - 3.9, 5):
            k.add("Ridge8", (0, float(y), peak + 0.62))
        yield k
    if "Base" in ends:
        k = L.Piece(f"House_{name}_Base", atlas)
        for a, b in (((-x, y0), (0, y0)), ((0, y0), (x, y0)), ((x, y0), (x, y0 + d / 3)), ((x, y0 + d / 3), (x, y0 + 2 * d / 3)), ((x, y0 + 2 * d / 3), (x, y1)), ((x, y1), (0, y1)), ((0, y1), (-x, y1)), ((-x, y1), (-x, y0 + 2 * d / 3)), ((-x, y0 + 2 * d / 3), (-x, y0 + d / 3)), ((-x, y0 + d / 3), (-x, y0))):
            n = len(k.co)
            stretched(k, "Plinth", (*a, 0), (*b, 0))
            if a[0] == b[0]:  # the side walls start half a course up
                k.co[n] = np.where((k.co[n][:, 2] > 0.3)[:, None], k.co[n] + (0, 0, COURSE / 2), k.co[n])
        cx, cy = porch * (x - 5.2), ym - 5.6  # over the stove
        k.add("Chimney", (cx, cy, peak - abs(cx) * math.tan(SLOPE) - 1.2)).add("ChimneyCap", (cx, cy, peak - abs(cx) * math.tan(SLOPE) - 1.2 + 24 * BRICK))
        # the porch
        yc = y0 + (door[0] + door[1]) / 2
        for i in range(5):
            px = porch * (x + 1.05 + i * 1.0)
            stretched(k, "PorchBoard", (px, yc - 2.9, FLOOR - 0.12), (px, yc + 2.9, FLOOR - 0.12), 0)
        for i in range(1, 5):
            px = porch * (x + 5.2 + (i - 0.5) * 0.98)
            stretched(k, "PorchBoard", (px, yc - 1.9, FLOOR - 0.12 - i * 0.72), (px, yc + 1.9, FLOOR - 0.12 - i * 0.72), 0)
        for s in (-1, 1):
            stretched(k, "PorchRail", (porch * (x + 4.9), yc + s * 1.75, FLOOR - 0.45), (porch * (x + 9.0), yc + s * 1.75, FLOOR - 0.45 - 4.2 * 0.735), 90)
            stretched(k, "PorchPost", (porch * (x + 5.1), yc + s * 2.7, -0.4), (porch * (x + 5.1), yc + s * 2.7, FLOOR + 6.9))
            stretched(k, "PorchRail", (porch * (x + 0.5), yc + s * 2.7, FLOOR + 2.7), (porch * (x + 5.1), yc + s * 2.7, FLOOR + 2.7))
            stretched(k, "PorchRail", (porch * (x + 0.5), yc + s * 2.7, FLOOR + 7.6), (porch * (x + 5.5), yc + s * 2.7, FLOOR + 6.7), 90)
            for j in range(1, 6):
                px = porch * (x + 0.6 + j * 0.75)
                stretched(k, "PorchRail", (px, yc + s * 2.7, FLOOR), (px, yc + s * 2.7, FLOOR + 2.6))
        stretched(k, "PorchRail", (porch * (x + 5.1), yc - 3.1, FLOOR + 6.75), (porch * (x + 5.1), yc + 3.1, FLOOR + 6.75), 90)
        for i in range(2):
            yb = yc + (i - 0.5) * 3.3
            top = np.array((porch * (x + 0.35), yb, FLOOR + 8.35 + 0.05 * i))
            a = math.atan2(1.15, 6.0)
            ax = np.array((porch * math.cos(a), 0, -math.sin(a)))
            k.add("SlateBay2" if i else "SlateBay3", tuple(top), (math.degrees(a), 0, 90 * porch), bend=lambda co, top=top, ax=ax: co + ((co - top) @ ax)[:, None] * ax * (6.4 / DOWN - 1))
        yield k


def door(atlas):
    k = L.Piece("House_Door_01", atlas)  # its origin is the hinge
    yield k.add("HouseDoor", (0, 0, 0.1))


HOUSES = [
    ("A", 22, 32, 3, 0, ("whole", "broken", "whole", "shut", "whole", "broken", "whole"), (), 1),
    ("B", 25, 35, 5, 1, ("boarded", "whole", "boarded", "broken", "boarded", "boarded", "whole"), ((1, 6),), -1),
    ("C", 22, 34, 8, 2, ("broken", "whole", "whole", "whole", "shut", "whole", "shut"), ((-1, 3), (-1, 4)), 1),
]
TIMBERS = [*LOGS, "FloorField", "CeilField", "Matitsa", "Skirting", "DoorFrame", "HouseDoor", "PorchBoard", "PorchPost", "PorchRail"]
COVER = ["SlateBay1", "SlateBay2", "SlateBay3", "SlateLost", "GableA", "GableB", "Attic", "AtticGlass", "Batten", "Rafter16", "Barge16", "Ridge8", "Plinth", "Chimney", "ChimneyCap", "PorchBoard", "PorchPost", "PorchRail"]
OPENINGS = ["Surround1", "Surround2", "Surround3", "WindowBox", "Casement", "Pane1", "Pane2", "Pane3", "Curtain1", "Curtain2", "Shutter", "ShutterBar", "RoughBoard1", "RoughBoard2", "DoorFrame"]


def only(*ends):
    """Each sheet makes the pieces it covers: the walls and floors, the roof and plinth, the windows."""

    def build(atlas):
        for plan in HOUSES:
            yield from house(atlas, *plan, ends)
        if "Walls" in ends:
            yield from door(atlas)

    return build


group("House_Logs", TIMBERS, only("Walls", "Inside"))
group("House_Cover", COVER, only("Roof", "Base"))
group("House_Trim", OPENINGS, only("Trim"))

ROWS = lambda n: [("House_Logs", f"House_{n}_Walls", (0, 0, 0), 0), ("House_Logs", f"House_{n}_Inside", (0, 0, 0), 0), ("House_Cover", f"House_{n}_Roof", (0, 0, 0), 0), ("House_Cover", f"House_{n}_Base", (0, 0, 0), 0), ("House_Trim", f"House_{n}_Trim", (0, 0, 0), 0)]  # noqa: E731
SCENES["house_A"] = (ROWS("A"), (34, -48, 7), (2, 0, 9), 34)
SCENES["house_B"] = (ROWS("B"), (-36, -46, 7), (-2, 0, 9), 34)
SCENES["house_C"] = (ROWS("C"), (14, -36, 6), (2, 0, 10), 28)

if __name__ == "__main__":
    main()
