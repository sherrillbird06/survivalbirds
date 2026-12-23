"""The Suburbs' log houses as sculpts (O1, second pass). Every game mesh here is cut from the finished sculpt, so the hewn
faces, drying cracks, knots, carving, split boards and moss are geometry; the maps only carry colour and fine grain.
The plain shells of build_suburbs_house.py stay as what you bump into and as the view from far away: same plan, same sizes.

    blender -b --factory-startup --python assets/blender/scripts/sculpt_suburbs_house.py -- parts | pieces | look <group> | scene <name>

References: docs/references/suburbs/4 (Tomsk: dark logs, pale pierced surrounds, turned side columns), 1 (the forester's
house: checked log ends, plain back walls), docs/references/zones/suburbs/izba_grey_long (plank gable), izba_room_wide (floor, beams).
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_suburbs_house as B
import numpy as np
from brick_lib import COURSE as BRICK
from build_halt import bar, bolts, edge_of, part, plain, runs, several, splits, steel
from build_suburbs_house import BASE, CEIL, COUNT, COURSE, DOOR_H, DOOR_W, EAVES, FLOOR, SLOPE, SPAN, WIN_H, WIN_W, WIN_Z, arch, curl, frame
from part_lib import box, extrude, lathe, loft, soft, step, tube, wander
from suburbs_lib import GROUPS, SCENES, L, carve, cloth_faces, drop, fret, group, lathe_y, lichen, main, ring, shards, stretched, widths, wood

GROUPS.clear()
SCENES.clear()

LOGWOOD = wood(tint="#5C5046", pale="#8A8175", dark="#2A231D", paint="#838B84")
SAWN = wood(tint="#655849", pale="#8E8475", dark="#30281F")
CARVED = wood(tint="#6B5E4F", pale="#8F8676", dark="#30281F", paint="#B4AF9F")
FLOORWOOD = wood(tint="#6E5F4D", pale="#8C7F6B", dark="#2E261E", paint="#6A4034")
CEILWOOD = wood(tint="#6A5D4D", pale="#8A7E6C", dark="#2E261E", paint="#ABA797")

# --- Logs --------------------------------------------------------------------------------------------------


def log(long, r0, r1, seed, hewn=True, knots=4, slabs=2):
    """Barked with a drawknife and hewn with an axe: long flats that wander, knots, slivers weathered off."""
    rng = np.random.default_rng(seed)
    bow, phase = rng.uniform(-0.06, 0.06, 2), rng.uniform(0, 6, 3)
    eyes = [(rng.uniform(-0.45, 0.45) * long, rng.uniform(1.8, 4.4), rng.uniform(0.16, 0.26)) for _ in range(knots)]
    lost = [(rng.uniform(-0.4, 0.3) * long, rng.uniform(0.12, 0.30) * long, rng.uniform(2.0, 4.3), rng.uniform(0.25, 0.5), rng.uniform(0.03, 0.055)) for _ in range(slabs)]

    def base(bm, cell):
        n = max(2, round(long / 6)) if cell is None else round(long / 0.055)
        m = 12 if cell is None else 80
        t = np.linspace(0, math.tau, m, endpoint=False) + math.pi / m
        rings = []
        for i in range(n + 1):
            s = i / n
            x = long * (s - 0.5)
            r = np.full(m, r0 + (r1 - r0) * s)
            at = np.stack([np.full(m, x * 0.12), np.cos(t), np.sin(t)], axis=1)
            r = r * (1 + 0.07 * soft(at, 0.9, seed, 3))
            nf = 8
            turn = (t + phase[0] + 0.25 * math.sin(x * 0.31 + phase[1])) % (math.tau / nf) - math.pi / nf
            r = r * (1 + 0.75 * (math.cos(math.pi / nf) / np.cos(turn) - 1))  # the axe's flats
            r = r - 0.020 * np.abs(np.sin(x * 1.9 + np.floor((t + phase[0]) / (math.tau / nf)) * 2.1))  # and its bites
            for kx, ka, size in eyes:
                d = np.hypot((x - kx) / 1.5, (t - ka) * 0.5) / size
                r = r + 0.085 * np.exp(-(d**2)) - 0.07 * np.exp(-((d / 0.35) ** 2))
            for lx, half, la, wide, deep in lost:
                edge = 0.10 * math.sin(x * 2.6 + la) + 0.03 * math.sin(x * 7.3)
                r = r - deep * step(half, half - 0.25, abs(x - lx)) * step(wide, wide - 0.06, np.abs(t - la) + edge)
            y, z = r * np.cos(t), r * np.sin(t)
            if hewn:
                y = np.minimum(y, 0.33 + 0.018 * np.abs(math.sin(x * 1.45 + phase[2])) + 0.008 * np.sin(z * 9 + x))
            swell = math.sin(math.pi * s)
            rings.append(np.stack([np.full(m, x), y + bow[0] * swell, z + bow[1] * swell], axis=1))
        if cell is not None:
            for end, k in ((0, -1), (len(rings) - 1, 1)):
                outer = rings[0] if k < 0 else rings[-1]
                mid = outer.mean(axis=0)
                caps = [mid + (outer - mid) * f for f in np.linspace(1, 0.03, 14)[1:]]
                rings = [*caps[::-1], *rings] if k < 0 else [*rings, *caps]
        loft(bm, rings)

    return base


def checks(long, r, seed, count):
    """Drying cracks: they run with the grain, open in the middle, and are deep enough to hold a shadow."""
    rng = np.random.default_rng(seed + 90)
    out = []
    for i in range(count):
        a = math.radians(rng.uniform(135, 240))
        reach = long * rng.uniform(0.22, 0.5)
        a0 = rng.uniform(-long / 2, long / 2 - reach)
        spot = lambda x, a=a: (x, 0.97 * r * math.cos(a), 0.97 * r * math.sin(a))  # noqa: E731
        out.append((wander(spot(a0), spot(a0 + reach), seed + i, 0.05, 14), rng.uniform(0.035, 0.06), rng.uniform(0.12, 0.2)))
    return out


def log_paint(long, seed, low=False):
    def paint(co, n):
        x, y, z = co.T
        inside = step(0.26, 0.31, y) * (n[:, 1] > 0.3)
        up = np.clip(n[:, 2], 0, 1)
        return dict(one=inside * (0.80 + 0.34 * soft(co, 0.45, seed, 3)), two=np.clip(0.30 + 0.5 * up + 0.35 * soft(co, 0.3, seed + 5, 3), 0, 1) * (1 - inside), damp=np.clip((0.7 if low else 0.1) + 0.3 * np.clip(-n[:, 2], 0, 1) + 0.3 * soft(co, 0.35, seed + 3, 2), 0, 1) * (1 - inside), broken=1.0 * (np.abs(n[:, 0]) > 0.75))

    return paint


LONG, MID, SHORT, LOW = [], [], [], []
for home, name, long, r0, r1, seed, real in (
    (LONG, "SLogA", 24, 0.54, 0.49, 3, 820), (LONG, "SLogB", 24, 0.51, 0.52, 4, 820), (LONG, "SLogC", 24, 0.53, 0.47, 5, 820), (LONG, "SLogD", 24, 0.50, 0.50, 11, 820), (LOW, "SLogLow", 24, 0.56, 0.53, 6, 820),
    (MID, "SLogE", 12, 0.53, 0.49, 7, 430), (MID, "SLogF", 12, 0.51, 0.50, 8, 430), (MID, "SLogG", 12, 0.50, 0.52, 12, 430), (SHORT, "SLogH", 5, 0.52, 0.50, 9, 210), (SHORT, "SLogI", 5, 0.53, 0.49, 10, 210), (SHORT, "SLogJ", 5, 0.50, 0.51, 13, 210),
):
    home.append(name)
    part(name, LOGWOOD, log(long, r0, r1, seed, knots=max(1, long // 5), slabs=1), voxel=None, cell=0.055, arris=0.0, texels=74, seed=seed * 7, real=real, relief=lambda co, n, seed=seed: 0.012 * L.E.fractal(co + seed * 3.1, (0.35, 5, 5), 3) * (np.abs(n[:, 0]) < 0.6),
         grooves=checks(long, r0, seed, 4 if long > 15 else 3 if long > 7 else 1), paint=log_paint(long, seed, home is LOW))

STUBS = []
for i in range(5):  # the ends that stand past the corner: axe-cut, split by thirty winters
    rng = np.random.default_rng(60 + i)
    star = [([(0.72, 0, 0), (0.72, 0.9 * math.cos(a) * 0.5, 0.9 * math.sin(a) * 0.5)], (0.06, 0.018, 0.03)[j % 3], (0.30, 0.10, 0.16)[j % 3]) for j, a in enumerate(rng.uniform(0, 6) + np.array((0, 1.7, 3.0, 4.6))[: 3 + i % 2] + rng.uniform(-0.3, 0.3, 3 + i % 2))]
    STUBS.append(f"SStub{i + 1}")
    part(STUBS[-1], LOGWOOD, log(1.44, 0.52 - 0.012 * i, 0.50, 70 + i, hewn=False, knots=1, slabs=0), voxel=None, cell=0.04, arris=0.05, texels=80, real=280, hidden={0: 0.05}, grooves=star,
         relief=lambda co, n, i=i: (np.abs(n[:, 0]) > 0.6) * (0.05 * soft(co, 1.6, 60 + i, 2) + 0.10 * co[:, 1] * (-1) ** i), paint=lambda co, n, i=i: dict(two=0.35 + 0.4 * np.clip(n[:, 2], 0, 1), damp=0.2, broken=1.0 * (np.abs(n[:, 0]) > 0.6)))


def tow(bm, cell):
    """Flax tow rammed between the courses, hanging out in tufts."""
    rng = np.random.default_rng(5)
    n = 13 if cell is None else 240
    r = 0.06 + 0.035 * np.abs(np.interp(np.linspace(0, 12, n), np.arange(13), rng.uniform(-1, 1, 13))) ** 1.5
    tube(bm, [(x, 0.02 * math.sin(x * 3.1), 0.02 * math.sin(x * 1.3) - (r[i] - 0.06) * 0.4) for i, x in enumerate(np.linspace(-6, 6, n))], list(r), 4 if cell is None else 10)


part("STow", plain("#6C6452", 0.95, 0.35), tow, voxel=None, cell=0.05, arris=0.0, texels=40, relief=lambda co, n: 0.02 * soft(co, 5, 3, 3), paint=lambda co, n: dict(damp=0.3))


def pick(names, i, seed):
    return names[(i * 7 + seed * 3) % len(names)]


def lay(k, a, b, i, seed, low=False):
    long = float(np.linalg.norm(np.subtract(b, a)))
    name = pick(LOW if low and long > 14 else LONG if long > 15 else MID if long > 7 else SHORT, i, seed)
    if i % 2:
        stretched(k, name, b, a, 180)
    else:
        stretched(k, name, a, b, 0)


def wall(k, p, q, half, holes=(), seed=0, splice=21.5):
    """build_suburbs_house.wall, its logs stopping at the corner: the ends past it are parts of their own."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    long = np.linalg.norm(q - p)
    way = (q - p) / long
    for i in range(COUNT):
        z = BASE + COURSE * (i + 0.5 + 0.5 * half)
        cuts = [(-0.15, long + 0.15)]
        for u0, u1, z0, z1 in holes:
            if z0 - 0.15 < z < z1 + 0.15:
                cuts = [c for s, e in cuts for c in ((s, min(e, u0)), (max(s, u1), e)) if c[1] - c[0] > 0.3]
        for j, (s, e) in enumerate(cuts):
            for a, b in ((s, splice), (splice, e)) if e - s > 27 else ((s, e),):
                lay(k, (*(p + way * a), z), (*(p + way * b), z), i + j, seed, i < 1)
                j += 1


def corners(k, joints, p, q, half, holes, seed):
    """Both walls' stubs, and the tow along the joints."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    long = np.linalg.norm(q - p)
    way = (q - p) / long
    out = np.array((way[1], -way[0]))
    yaw = math.degrees(math.atan2(way[1], way[0]))
    rng = np.random.default_rng(seed + 700)
    for i in range(COUNT):
        z = BASE + COURSE * (i + 0.5 + 0.5 * half)
        for end, (at, turn) in enumerate(((p - way * 0.60, yaw + 180), (q + way * 0.60, yaw))):
            push = rng.uniform(-0.12, 0.28)
            k.add(STUBS[rng.integers(0, len(STUBS))], (*(at + way * push * (1 if end else -1)), z), (rng.uniform(0, 360), rng.uniform(-1.5, 1.5), turn + rng.uniform(-2, 2)))
        if i and rng.random() < 0.8:
            zj = z - COURSE / 2
            cuts = [(0.6, long - 0.6)]
            for u0, u1, z0, z1 in holes:
                if z0 - 0.6 < zj < z1 + 1.8:
                    cuts = [c for s, e in cuts for c in ((s, min(e, u0 - 0.6)), (max(s, u1 + 0.6), e)) if c[1] - c[0] > 2]
            for s, e in cuts:
                s, e = s + rng.uniform(0, 0.25) * (e - s), e - rng.uniform(0, 0.25) * (e - s)
                a, b = p + way * s + out * 0.21, p + way * e + out * 0.21
                stretched(joints, "STow", (*a, zj), (*b, zj), rng.uniform(-20, 20))


# --- Carving ------------------------------------------------------------------------------------------------


def column(x, y, z0, z1, r, twist):
    """A turned half column: beads, urns, or a rope."""
    long = z1 - z0
    if twist:

        def base(bm, cell):
            rows = []
            for s in np.linspace(0, 1, 60):
                a = np.linspace(0, math.tau, 24, endpoint=False)
                q = r * (0.82 + 0.2 * np.cos(3 * (a + s * long * 2.4)))
                rows.append(np.stack([x + q * np.cos(a), y + q * np.sin(a), np.full(24, z0 + s * long)], axis=1))
            loft(bm, rows)

        return base
    count = round(long / 0.62)
    line = [(0, z0)]
    for i in range(count):
        z, h = z0 + i * long / count, long / count
        line += [(r * 0.62, z), (r, z + 0.10 * h), (r * 0.62, z + 0.22 * h), (r * 0.55, z + 0.30 * h), (r * 0.98, z + 0.62 * h), (r * 0.70, z + 0.88 * h)]
    line += [(r * 0.62, z1), (0, z1)]
    return lambda bm, cell: lathe(bm, line, 20, (x, y, 0))


def sun(x, z, r, y, rays):
    """A rising sun cut in relief: a boss, and rays that stand off the board."""

    def base(bm, cell):
        lathe_y(bm, [(0, 0.0), (r * 0.36, 0.0), (r * 0.36, 0.06), (r * 0.26, 0.12), (0, 0.14)], x, y, z)
        for a in np.linspace(0, math.tau, rays, endpoint=False):
            c, s = math.cos(a), math.sin(a)
            petal = [(0.44, -0.05), (0.78, -0.15), (1.0, 0.0), (0.78, 0.15), (0.44, 0.05)]
            extrude(bm, [(x + r * (u * c - v * s), z + r * (u * s + v * c)) for u, v in petal], y - 0.075, y + 0.02, "y")

    return base


CROWNS = [
    ([(0, 1.72), (0.20, 1.62), (0.34, 1.36), *curl(0.80, 1.05, 0.46, 125, 10, 8), (1.30, 0.86), *curl(1.60, 0.56, 0.34, 120, -20, 7), (2.10, 0.30), (2.10, 0)], [ring(s * 0.80, 1.04, 0.17) for s in (-1, 1)] + [ring(s * 1.60, 0.54, 0.12) for s in (-1, 1)] + [drop(s * 1.20, 0.38, 0.13) for s in (-1, 1)], (0.0, 0.74, 0.42, 14)),
    ([(0, 1.80), (0.18, 1.52), (0.62, 1.34), (0.70, 1.12), (1.12, 1.00), (1.20, 0.78), (1.62, 0.64), (1.70, 0.42), (2.10, 0.30), (2.10, 0)], [ring(s * 0.72, 0.72, 0.14, 4) for s in (-1, 1)] + [ring(s * 1.18, 0.46, 0.13, 4) for s in (-1, 1)] + [ring(s * 1.62, 0.26, 0.09, 4) for s in (-1, 1)] + [ring(0, 1.36, 0.12, 4)], (0.0, 0.66, 0.44, 8)),
    ([*curl(0, 0.52, 1.02, 90, 22, 9), *curl(1.42, 0.46, 0.42, 150, 5, 8), (2.10, 0.30), (2.10, 0)], [ring(s * 1.42, 0.44, 0.19) for s in (-1, 1)] + [drop(1.0 * math.cos(a) * 0.78, 0.52 + math.sin(a) * 0.78, 0.09) for a in np.radians((40, 65, 90, 115, 140))], (0.0, 0.42, 0.44, 18)),
]


def surround(style):
    crown, holes, (sx, sz, sr, rays) = CROWNS[style]
    w, h = WIN_W / 2, WIN_H
    top = h + 0.98
    parts = []
    for side in (-1, 1):
        a, b = sorted((side * (w - 0.04), side * (w + 0.54)))
        c = side * (w + 0.26)
        parts += [lambda bm, cell, a=a, b=b: box(bm, (a, -0.10, -0.1), (b, 0.0, h + 0.12)),
                  lambda bm, cell, a=a, b=b: (box(bm, (a - 0.03, -0.19, -0.08), (b + 0.03, 0, 0.34)), box(bm, (a - 0.03, -0.19, h - 0.22), (b + 0.03, 0, h + 0.10))),
                  column(c, -0.13, 0.34, h - 0.22, 0.17, style == 1)]
        for z in (0.13, h - 0.06):  # corner blocks, a four-leaf cut in each
            parts.append(sun(c, z, 0.17, -0.19, 4))
    # apron: scalloped and pierced
    lobe = (w + 0.5) / 3.5  # one lobe hangs in the middle, three to each side, shallower outwards
    foot = [(lobe / 2 * math.sin(t), -0.80 - 0.30 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 5)]
    for i in range(1, 4):
        foot += [(lobe * i - lobe / 2 * math.cos(t), -0.80 - (0.28 - 0.04 * i) * math.sin(t)) for t in np.linspace(0, math.pi, 8)[1:]]
    parts.append(fret(arch([*foot, (w + 0.5, -0.24)]), [(drop if style != 1 else ring)(x * lobe, -0.66, *((0.11,) if style != 1 else (0.11, 10))) for x in range(-3, 4)], -0.13, -0.03))
    parts.append(lambda bm, cell: extrude(bm, [(-0.46, -0.10), (-0.40, -0.20), (-0.30, -0.26), (0.0, -0.30), (0.0, -0.04), (-0.40, -0.04)], -w - 0.76, w + 0.76, "x"))  # sill, with its drip
    # frieze: a pierced board standing off its backing
    parts.append(lambda bm, cell: box(bm, (-w - 0.54, -0.07, h + 0.10), (w + 0.54, 0.0, h + 0.76)))
    xs = np.linspace(-w - 0.28, w + 0.28, 9)
    pattern = {0: [ring(x, h + 0.43, 0.13, 10) if i % 2 else ring(x, h + 0.43, 0.20, 4) for i, x in enumerate(xs)], 1: [ring(x, h + 0.43 + s * 0.15, 0.10, 4) for x in xs for s in (-1, 1)], 2: [drop(x, h + 0.40, 0.14) for x in xs]}[style]
    parts.append(fret([(-w - 0.54, h + 0.12), (w + 0.54, h + 0.12), (w + 0.54, h + 0.76), (-w - 0.54, h + 0.76)], pattern, -0.20, -0.12))
    # cornice, dentils under it
    parts.append(lambda bm, cell: extrude(bm, [(0, h + 0.74), (-0.22, h + 0.74), (-0.26, h + 0.80), (-0.36, h + 0.84), (-0.48, h + 0.92), (-0.48, h + 1.0), (0, h + 1.02)], -w - 0.84, w + 0.84, "x"))
    parts.append(lambda bm, cell: [box(bm, (x - 0.055, -0.31, h + 0.70), (x + 0.055, -0.18, h + 0.80)) for x in np.linspace(-w - 0.5, w + 0.5, 15)])
    parts.append(fret([(x, z + top) for x, z in arch(crown)], [[(x, z + top) for x, z in hole] for hole in holes], -0.17, -0.05))
    parts.append(sun(sx, top + sz, sr, -0.17, rays))
    return several(*parts)


def trim_paint(seed, hold=0.78):
    return lambda co, n: dict(one=hold + 0.30 * soft(co, 0.8, seed, 3) - 0.35 * np.clip(n[:, 2], 0, 1), two=0.5, damp=np.clip(runs(co, n, 0.4), 0, 1))


SURROUNDS = [f"SSurround{i + 1}" for i in range(3)]
for i, name in enumerate(SURROUNDS):
    carve(name, CARVED, surround(i), 3400, voxel=0.024, arris=0.018, texels=84, hidden={3: 0.1}, paint=trim_paint(20 + i))

carve("SWindowBox", CARVED, B.window_box, 260, voxel=0.04, arris=0.03, texels=48, paint=trim_paint(30))


def casement(bm, cell):
    """Two leaves under a fixed light: rebated bars, putty, hinges, a latch."""
    w, h = WIN_W - 0.2, WIN_H - 0.22
    t = h * 0.66
    for lo, hi in (((-w / 2, 0, 0), (w / 2, 0.16, 0.16)), ((-w / 2, 0, h - 0.16), (w / 2, 0.16, h)), ((-w / 2, 0, 0), (-w / 2 + 0.16, 0.16, h)), ((w / 2 - 0.16, 0, 0), (w / 2, 0.16, h)), ((-w / 2, -0.05, t), (w / 2, 0.16, t + 0.18)), ((-0.05, 0.02, t), (0.05, 0.12, h))):
        box(bm, lo, hi)
    for s in (-1, 1):
        a, b = sorted((s * 0.03, s * (w / 2 - 0.19)))
        box(bm, (a, -0.03, 0.19), (a + 0.15, 0.12, t - 0.03))
        box(bm, (b - 0.15, -0.03, 0.19), (b, 0.12, t - 0.03))
        box(bm, (a, -0.03, 0.19), (b, 0.12, 0.36))
        box(bm, (a, -0.03, t - 0.18), (b, 0.12, t - 0.03))
        box(bm, (a, 0.0, h * 0.35), (b, 0.10, h * 0.35 + 0.09))
        for z in (0.5, t - 0.5):
            tube(bm, [(s * (w / 2 - 0.17), -0.05, z - 0.11), (s * (w / 2 - 0.17), -0.05, z + 0.11)], 0.035, 8)
    tube(bm, [(0.1, -0.05, 1.15), (0.1, -0.12, 1.15), (0.1, -0.12, 1.42)], 0.03, 8)


carve("SCasement", CARVED, casement, 620, voxel=0.022, arris=0.014, texels=78, paint=trim_paint(33))
GLASS = plain("#4E5856", 0.14, 0.55)
for i, keep in enumerate((1.0, 0.7, 0.4)):
    part(f"SPane{i + 1}", GLASS, shards(WIN_W - 0.5, WIN_H - 0.5, 5 + i, 2, 3, keep), voxel=None, cell=0.3, texels=30, flat=True)


def curtain(seed, torn):
    """Net on a string: gathered at the top, folds that open downwards, a scalloped hem."""
    phase = np.random.default_rng(seed).uniform(0, 6)

    def base(bm, cell):
        nx, nz = (20, 8) if cell is None else (170, 80)
        w, h = WIN_W / 2 - 0.12, WIN_H - 0.35
        sheets = []
        for flip in (0, 1):
            g = []
            for t in np.linspace(0, 1, nz):
                row = []
                for u in np.linspace(0, 1, nx):
                    x = -w + u * w * (1.25 if torn else 2.0)
                    foot = 0.32 + 0.07 * abs(math.sin(u * 22)) + (0.9 * max(0, math.sin(u * 5 + phase)) if torn else 0)
                    fold = 0.10 * math.sin(u * 30 + phase + 1.2 * math.sin(u * 7)) * (0.55 + 0.6 * (1 - t))
                    row.append(bm.verts.new((x * (1 - 0.06 * math.sin(math.pi * t)), 0.30 + fold + 0.02 * flip, foot + (h - foot) * t - 0.07 * math.sin(math.pi * u) * t)))
                g.append(row)
            sheets.append(g)
        cloth_faces(bm, *sheets)
        tube(bm, [(-w - 0.1, 0.31, h), (0, 0.31, h - 0.07), (w + 0.1, 0.31, h)], 0.018, 6)

    return base


for i in range(2):
    part(f"SCurtain{i + 1}", plain("#A7A190", 0.92, 0.4), curtain(7 + i, i == 1), voxel=None, cell=0.05, arris=0.0, texels=46, real=520)


def shutter(bm, cell):
    """x runs up the leaf. Three boards, two battens let into them, a carved lozenge, strap hinges."""
    w, h = WIN_W / 2 + 0.05, WIN_H + 0.1
    z = 0.0
    for i, b in enumerate(widths(w, 0.5, 71)):
        box(bm, (0.03 * i, -0.01 * (i % 2), z + 0.022), (h - 0.04 * (i % 2), 0.11, z + b - 0.022))
        z += b
    for x in (0.45, h - 0.85):
        extrude(bm, [(x, -0.10), (x + 0.04, -0.13), (x + 0.36, -0.13), (x + 0.40, -0.10), (x + 0.40, 0.02), (x, 0.02)], 0.03, w - 0.03, "z")
        box(bm, (x + 0.12, -0.165, 0.0), (x + 0.28, -0.12, w * 0.72))
    mid, half = h / 2, 0.52
    for f, d in ((1.0, 0.055), (0.62, 0.11)):
        extrude(bm, [(mid - half * f, w / 2), (mid, w / 2 - 0.5 * f), (mid + half * f, w / 2), (mid, w / 2 + 0.5 * f)], -d, 0.02, "y")


# Four leaves that weathered apart: each split elsewhere and kept its paint elsewhere.
SHUTTERS = [f"SShutter{i + 1}" for i in range(4)]
for i, (split, at, rot, hold) in enumerate((((0.0, 1.7), 0.75, 0.30, 0.76), ((2.6, 4.9), 0.42, 0.10, 0.86), ((0.0, 0.9), 0.36, 0.55, 0.70), ((1.2, 3.4), 0.95, 0.18, 0.62))):
    carve(SHUTTERS[i], CARVED, shutter, 640, crisp=True, voxel=0.022, arris=0.02, texels=62, hidden={3: 0.5}, relief=lambda co, n, i=i: 0.010 * L.E.fractal(co + 4 + 3 * i, (0.5, 7, 7), 3), grooves=[(wander((split[0], -0.01, at), (split[1], -0.01, at + 0.05), 3 + i, 0.03), 0.02, 0.09)],
          paint=lambda co, n, i=i, rot=rot, hold=hold: dict(one=hold + 0.34 * soft(co, 0.7, 14 + 9 * i, 3) - 0.6 * np.exp(-co[:, 0] / rot), two=0.5, damp=0.6 * np.exp(-co[:, 0] / (rot + 0.1))))


def rough(long, wide, thick, seed, bite=0.18):
    """A board that has lain outdoors: cupped, split at the ends, its corners gone, nails left in it."""
    rng = np.random.default_rng(seed)
    x, y = long / 2, wide / 2
    j = lambda: rng.uniform(0.02, bite)  # noqa: E731
    line = [(-x + j(), -y), (0, -y + 0.02), (x - j(), -y), (x - j() * 0.4, -y * 0.3), (x - j(), y * 0.2), (x, y * 0.6), (x - j(), y), (0, y - 0.02), (-x + j(), y), (-x, y * 0.4), (-x + j(), -y * 0.1)]
    nails = bolts([(s * (x - 0.35), t * y * 0.5, thick / 2) for s in (-1, 1) for t in (-1, 1)], 0.03, 0.03)
    return several(lambda bm, cell: extrude(bm, line, -thick / 2, thick / 2, "z"), nails)


def cup(amount, wide):
    return lambda co: co + np.stack([co[:, 0] * 0, co[:, 0] * 0, amount * ((co[:, 1] / wide) ** 2) * 4], axis=1)


GRAIN = lambda seed, amount=0.016: (lambda co, n: (np.abs(n[:, 0]) < 0.6) * amount * L.E.fractal(co + seed * 3.1, (0.4, 7, 7), 3))  # noqa: E731
BARE = lambda seed: (lambda co, n: dict(two=np.clip(0.45 + 0.4 * soft(co, 0.4, seed, 3), 0, 1), damp=0.2, broken=1.0 * (np.abs(n[:, 0]) > 0.75)))  # noqa: E731
for i, wide in enumerate((0.62, 0.76)):
    carve(f"SRough{i + 1}", SAWN, rough(4.6, wide, 0.12, 75 + i), 230, voxel=0.028, arris=0.02, texels=70, relief=GRAIN(75 + i), warp=cup(0.05, wide), grooves=splits(4.6, wide / 2, 0.06, 75 + i, 3), paint=BARE(75 + i))

# --- Gable and roof ---------------------------------------------------------------------------------------------------

for name, window, seed in (("SGableA", True, 81), ("SGableB", False, 82)):
    part(name, wood(tint="#54473B", pale="#80776A", dark="#251E18", up=True), B.gable(window, seed, 0.05, 0.035), voxel=None, crisp=True, cell=0.075, arris=0.02, texels=46, hidden={3: 0.3}, real=3600, relief=B.stand_relief(seed, 0.018, sawn=True),
         grooves=[(wander((x, -0.07, z), (x + 0.05, -0.07, z + 2.2), int(x * 9) + 90, 0.03, 8), 0.022, 0.09) for x, z in ((-7.1, -0.4), (-4.3, 0.2), (-1.9, 5.1), (2.6, -0.3), (3.4, 3.0), (6.2, -0.4), (8.0, 0.1))],
         paint=lambda co, n: dict(two=np.clip(0.25 + 0.4 * soft(co * (1, 1, 0.3), 0.7, 5, 3), 0, 1), damp=np.clip(0.8 * np.exp(-np.clip(co[:, 2] + 0.4, 0, None) / 0.7), 0, 1)))


def attic(bm, cell):
    B.attic(bm, None)
    fret(arch([(0, 3.72), (0.35, 3.44), (0.95, 3.30), (1.65, 3.02), (1.65, 2.76)]), [ring(0, 3.24, 0.14), *[drop(s * 0.62, 3.0, 0.09) for s in (-1, 1)]], -0.20, -0.10)(bm, cell)


carve("SAttic", CARVED, attic, 620, voxel=0.03, arris=0.02, texels=64, hidden={3: 0.2}, paint=trim_paint(41))
part("SAtticGlass", GLASS, shards(2.1, 2.5, 12, 2, 2, 0.8), voxel=None, cell=0.3, texels=30, flat=True)

BAY, DOWN = B.BAY, B.DOWN


def sheets(seed, long=DOWN, rows=3, lost=()):
    """Asbestos slate: each sheet its own, lapped, slipped, its corners broken off, nails through the crests."""
    rng = np.random.default_rng(seed + 40)
    waves = 7
    plan = []
    for s in range(rows):
        if s in lost:
            continue
        bites = [(rng.choice((-1, 1)) * BAY / 2, rng.choice((0.0, 1.0)), rng.uniform(0.25, 0.75)) for _ in range(rng.integers(1, 4))]
        plan.append((s, 0.3 * (rng.random() < 0.3), rng.uniform(-0.02, 0.02), bites))

    def base(bm, cell):
        nx, step_ = (15, 1.2) if cell is None else (99, 0.055)
        xs = np.linspace(-BAY / 2, BAY / 2, nx)
        for s, slip, skew, bites in plan:
            y0, y1 = -s * long / rows, -(s + 1) * long / rows - (0.45 if s < rows - 1 else 0.0)
            ys = np.linspace(y0, y1, max(3, round((y0 - y1) / step_)))
            keep = np.ones((len(ys) - 1, nx - 1), bool)
            if cell is not None:
                for bx, by, r in bites:
                    cx, cy = (xs[:-1] + xs[1:]) / 2 - bx, ((ys[:-1] + ys[1:]) / 2 - (y0 + (y1 - y0) * by))[:, None]
                    a = np.arctan2(cy, cx[None])
                    keep &= np.hypot(cx[None], cy) > r * (1 + 0.28 * np.sin(a * 3 + r * 40) + 0.16 * np.sin(a * 11 + r * 90))
            skins = []
            for under in (0, 1):
                skins.append([[bm.verts.new((x + skew * (y - y0), y - slip, 0.10 * math.cos(math.tau * waves * (x + BAY / 2) / BAY) + 0.075 * (y - y0) / (y1 - y0) + 0.05 * ((s + seed) % 2) - 0.065 * under)) for x in xs] for y in ys])
            solid_grid(bm, *skins, keep)
            if cell is not None:
                for c in (1, 3, 5):
                    for t in (0.12, 0.86):
                        lathe(bm, [(0, -0.02), (0.10, -0.02), (0.10, 0.015), (0.05, 0.02), (0.045, 0.055), (0, 0.065)], 10, (-BAY / 2 + BAY * c / waves, y0 + (y1 - y0) * t - slip, 0.10 + 0.075 * t + 0.05 * ((s + seed) % 2)))
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)

    return base


def solid_grid(bm, top, under, keep):
    rows, cols = keep.shape
    for i in range(rows):
        for j in range(cols):
            if not keep[i, j]:
                continue
            a, b = top, under
            bm.faces.new((a[i][j], a[i + 1][j], a[i + 1][j + 1], a[i][j + 1]))
            bm.faces.new((b[i][j + 1], b[i + 1][j + 1], b[i + 1][j], b[i][j]))
            for di, dj, p, q in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)), (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                m, n = i + di, j + dj
                if not (0 <= m < rows and 0 <= n < cols and keep[m, n]):
                    bm.faces.new((a[q[0]][q[1]], a[p[0]][p[1]], b[p[0]][p[1]], b[q[0]][q[1]])[::-1])


SLATE = lichen(tint="#77746B", pale="#918D82", dark="#3B3933")
roof_paint = lambda s: (lambda co, n: dict(two=np.clip(0.5 + 0.45 * soft(co, 0.35, s, 3), 0, 1), damp=np.clip(0.45 * step(0.0, 0.5, L.E.fractal(co + s, (1.6, 0.16, 1.6), 3)) + 0.4 * np.clip(-n[:, 2], 0, 1), 0, 1)))  # noqa: E731
BAYS = ["SBay1", "SBay2", "SBay3", "SBay4"]
for i, name in enumerate(BAYS):
    part(name, SLATE, sheets(i + 1), voxel=None, cell=0.05, arris=0.0, texels=46, hidden={4: 0.3}, real=1080, paint=roof_paint(i + 3))
part("SBayLost", SLATE, sheets(6, lost=(1,)), voxel=None, cell=0.05, arris=0.0, texels=46, hidden={4: 0.3}, real=900, paint=roof_paint(9))
part("SPorchBay", SLATE, sheets(8, 6.4, 1), voxel=None, cell=0.05, arris=0.0, texels=46, hidden={4: 0.4}, real=520, paint=roof_paint(11))

MOSSES = []
for i, (r, h) in enumerate(((0.55, 0.17), (0.38, 0.15), (0.75, 0.15))):  # cushions of moss, the size of a hand to the size of a cap

    def pad(bm, cell, r=r, h=h, i=i):
        n = 40
        rows = []
        for f in np.linspace(1.0, 0.03, 14):
            a = np.linspace(0, math.tau, n, endpoint=False)
            out = r * f * (1 + 0.22 * np.sin(a * 2 + i) + 0.12 * np.sin(a * 5 + 2 * i))
            rows.append(np.stack([out * np.cos(a), 1.35 * out * np.sin(a), np.full(n, h * (1 - f**3) - 0.05)], axis=1))
        loft(bm, rows)

    MOSSES.append(f"SMoss{i + 1}")
    part(MOSSES[-1], lichen(tint="#454C2F", pale="#666C44", dark="#262A1B", rough=0.98), pad, voxel=None, cell=0.05, arris=0.0, texels=70, hidden={4: 0.1}, real=90, relief=lambda co, n, i=i: 0.05 * np.abs(soft(co, 2.6, i, 3)), paint=lambda co, n: dict(two=np.clip(n[:, 2] - 0.3 + 0.5 * soft(co, 3, 4, 2), 0, 1)))

carve("SBatten", SAWN, rough(12, 0.5, 0.15, 85), 120, voxel=0.045, arris=0.03, texels=30, relief=GRAIN(85), paint=BARE(85))
carve("SRafter", SAWN, lambda bm, cell: extrude(bm, [(-8.4, -0.24), (7.7, -0.24), (7.9, -0.10), (8.15, -0.06), (8.4, 0.10), (8.4, 0.25), (-8.4, 0.25)], -0.17, 0.17, "y"), 200, voxel=0.05, arris=0.04, texels=30, relief=GRAIN(86), paint=BARE(86))


def barge(bm, cell):
    """The board along the gable's slope: scallops, a hole over each, a second board behind the first."""
    long = DOWN + 0.3
    n = 19
    pitch = long / n
    foot = [p for i in range(n) for p in curl(-long / 2 + (i + 0.5) * pitch, -0.22, pitch * 0.46, 180, 360, 6)]
    fret([*foot, (long / 2, 0.36), (-long / 2, 0.36)], [ring(-long / 2 + (i + 0.5) * pitch, -0.20, 0.13, 8) for i in range(n)], -0.07, 0.05)(bm, cell)
    box(bm, (-long / 2, -0.15, 0.10), (long / 2, -0.05, 0.40))


carve("SBarge", CARVED, barge, 1500, voxel=0.034, arris=0.02, texels=48, hidden={3: 0.4}, paint=trim_paint(44, 0.7))
carve("SPendant", CARVED, several(fret(arch([(0, -2.5), (0.22, -2.25), (0.16, -1.95), (0.42, -1.70), (0.34, -1.35), (0.44, -1.0), (0.44, 0.35)]), [drop(0, -1.95, 0.10), *[ring(s * 0.2, -1.55, 0.07, 8) for s in (-1, 1)], *[ring(0, z, 0.10, 4) for z in (-1.25,)]], -0.12, -0.02), sun(0, -0.35, 0.40, -0.12, 12)), 700, voxel=0.022, arris=0.015, texels=80, hidden={3: 0.1}, paint=trim_paint(45))


def ridge(bm, cell):
    t, f = math.tan(SLOPE), 0.80
    extrude(bm, [(-f - 0.03, -f * t - 0.07), (-f, -f * t - 0.03), (-0.06, 0.0), (0.06, 0.0), (f, -f * t - 0.03), (f + 0.03, -f * t - 0.07), (f + 0.03, -f * t), (0.08, 0.09), (-0.08, 0.09), (-f - 0.03, -f * t)], -4.05, 4.05, "y")


carve("SRidge", steel(paint="#6E6C65", base="#553B2D", grain=0.8), ridge, 380, voxel=0.045, arris=0.02, texels=48, hidden={4: 0.2}, relief=lambda co, n: 0.05 * soft(co, 0.7, 3, 3), paint=lambda co, n: dict(one=0.4 + 0.4 * soft(co, 0.6, 4, 3), rust=0.4))

# --- Plinth, chimney, porch -------------------------------------------------------------------------------------------


def rubble(seed):
    """Field stones laid in mortar, big ones low."""
    rng = np.random.default_rng(seed)

    def base(bm, cell):
        box(bm, (-5.5, -0.34, -1.2), (5.5, 0.42, BASE + 0.05))
        z = -0.55
        for tall in (0.78, 0.66, 0.50):
            x = -5.5 - rng.uniform(0, 0.4)
            while x < 5.4:
                w = rng.uniform(0.65, 1.55)
                a, b = max(x, -5.5) + 0.03, min(x + w, 5.5) - 0.03
                x += w
                if b - a < 0.25:
                    continue
                t = np.linspace(0, math.tau, 18, endpoint=False)
                c, s = np.cos(t), np.sin(t)
                sq = lambda v: np.sign(v) * np.abs(v) ** 0.55  # noqa: E731
                wob = 1 + 0.07 * np.sin(t * 3 + rng.uniform(0, 6)) + 0.05 * np.sin(t * 5 + rng.uniform(0, 6))
                rows = []
                for f, d in ((1.0, -0.30), (1.0, -0.40), (0.92, -0.47), (0.68, -0.52 - rng.uniform(0, 0.05)), (0.05, -0.53)):
                    rows.append(np.stack([(a + b) / 2 + (b - a) / 2 * f * sq(c) * wob, np.full(18, d + rng.uniform(-0.02, 0.02)), z + tall / 2 + (tall / 2 - 0.02) * f * sq(s) * wob], axis=1))
                loft(bm, rows)
            z += tall

    return base


ROCK = lichen(tint="#716C62", pale="#8E897C", dark="#37332C")
low = lambda co: np.exp(-np.clip(co[:, 2], 0, None) / 0.45)  # noqa: E731
STONES = ["SPlinth1", "SPlinth2"]
for i, name in enumerate(STONES):
    carve(name, ROCK, rubble(140 + i), 1350, voxel=0.045, arris=0.03, texels=52, hidden={3: 0.1, 4: 0.05}, relief=lambda co, n: 0.035 * soft(co, 1.4, 8, 3), paint=lambda co, n, i=i: dict(two=np.clip(0.5 + 0.8 * soft(np.round(co * (0.9, 0, 1.4)), 0.8, i, 1), 0, 1), damp=np.clip(low(co) + 0.2, 0, 1)), moss=lambda co, n: 0.75 * low(co) * (0.5 + 0.8 * soft(co, 0.7, 6, 3)) + 0.35 * np.clip(n[:, 2], 0, 1))


def brickwork(half, courses, seed, gone=0.05):
    """Single bricks on a mortar core: each a little out of line, corners knocked off, some missing."""
    rng = np.random.default_rng(seed)
    L_, D_, H_ = 0.93, 0.45, BRICK

    def base(bm, cell):
        box(bm, (-half + 0.05, -half + 0.05, 0), (half - 0.05, half - 0.05, courses * H_))
        count = max(2, round(2 * half / (L_ * 0.93)))
        for c in range(courses):
            for side in range(4):
                a = side * math.pi / 2
                shift = 0.5 * (c % 2)
                for j in range(count + 1):
                    u0, u1 = -half + (j - shift) * 2 * half / count, -half + (j + 1 - shift) * 2 * half / count
                    u0, u1 = max(u0, -half) + 0.02, min(u1, half) - 0.02
                    if u1 - u0 < 0.12 or rng.random() < gone:
                        continue
                    out = half + rng.uniform(-0.015, 0.02)
                    before = len(bm.verts)
                    box(bm, (u0, -out, c * H_ + 0.02), (u1, -out + D_ * 0.6, (c + 1) * H_ - 0.02))
                    bm.verts.ensure_lookup_table()
                    m = L.Matrix.Rotation(a, 3, "Z") @ L.Matrix.Rotation(rng.uniform(-0.012, 0.012), 3, "Y")
                    for v in bm.verts[before:]:
                        v.co = m @ v.co

    return base


STACK = B.STACK / 2
BRICKS = lichen(tint="#6B4336", pale="#8A5B48", dark="#3B2A23", mortar="#857C6D")
carve("SChimney", BRICKS, brickwork(STACK, 24, 61), 3000, voxel=0.032, arris=0.022, texels=64, relief=lambda co, n: 0.012 * soft(co, 3, 4, 3), paint=lambda co, n: dict(one=np.clip((STACK - 0.02 - np.maximum(np.abs(co[:, 0]), np.abs(co[:, 1]))) / 0.03, 0, 1) * (np.abs(n[:, 2]) < 0.9), two=np.clip(0.5 + 0.9 * soft(np.round(co * (1.1, 1.1, 3.7)), 0.9, 4, 1), 0, 1), soot=step(4.6, 6.4, co[:, 2])))
carve("SChimneyCap", ROCK, lambda bm, cell: (box(bm, (-1.45, -1.45, 0), (1.45, 1.45, 0.30)), box(bm, (-1.3, -1.3, -0.12), (1.3, 1.3, 0.05))), 260, voxel=0.045, arris=0.06, texels=48, cuts=[((1.4, -1.4, 0.3), (0.5, 0.45, 0.3))], paint=lambda co, n: dict(soot=0.5, two=0.4))

carve("SPorchBoard", SAWN, rough(5.6, 0.95, 0.22, 101, 0.1), 260, voxel=0.032, arris=0.035, texels=58, relief=GRAIN(101, 0.022), warp=cup(-0.05, 0.95), grooves=splits(5.6, 0.45, 0.11, 101, 3), paint=BARE(101))
carve("SPorchBoardB", SAWN, rough(5.6, 0.95, 0.22, 104, 0.3), 260, voxel=0.032, arris=0.035, texels=58, relief=GRAIN(104, 0.022), warp=cup(0.06, 0.95), grooves=splits(5.6, 0.45, 0.11, 104, 3), paint=BARE(104))


def post(bm, cell):
    """x runs up: a square foot, a chamfered shaft with two turned necks, a cap."""
    rows = []
    for x, r, round_ in ((-4.2, 0.25, 0), (-2.3, 0.25, 0), (-2.2, 0.17, 1), (-2.05, 0.24, 1), (-1.9, 0.15, 1), (-1.6, 0.20, 1), (0.6, 0.24, 1), (1.5, 0.17, 1), (1.65, 0.25, 1), (1.8, 0.17, 1), (1.95, 0.25, 0), (3.9, 0.25, 0), (3.95, 0.33, 0), (4.2, 0.33, 0)):
        a = np.linspace(0, math.tau, 24, endpoint=False) + math.pi / 24
        q = 1.0 if round_ else 1 / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a)))
        rows.append(np.stack([np.full(24, x), r * q * np.cos(a), r * q * np.sin(a)], axis=1))
    loft(bm, rows)


carve("SPorchPost", CARVED, post, 560, voxel=0.03, arris=0.03, texels=58, relief=GRAIN(103, 0.010), grooves=[(wander((-4.0, -0.25, 0.05), (-0.8, -0.23, -0.02), 3, 0.03), 0.025, 0.1)], paint=trim_paint(103, 0.66))
carve("SRail", CARVED, lambda bm, cell: extrude(bm, [(-0.17, -0.06), (-0.12, 0.08), (0.12, 0.08), (0.17, -0.06), (0.10, -0.10), (-0.10, -0.10)], -2.5, 2.5, "x"), 130, voxel=0.028, arris=0.02, texels=52, relief=GRAIN(105, 0.010), paint=trim_paint(105, 0.6))
carve("SBaluster", CARVED, fret(arch([(0, -1.3), (0.24, -1.3), (0.24, -1.05), (0.12, -0.85), (0.27, -0.45), (0.27, -0.2), (0.12, 0.0), (0.27, 0.2), (0.27, 0.45), (0.12, 0.85), (0.24, 1.05), (0.24, 1.3)]), [ring(0, -0.33, 0.10, 4), ring(0, 0.33, 0.10, 4)], -0.05, 0.05), 260, voxel=0.024, arris=0.014, texels=60, paint=trim_paint(106, 0.66))
carve("SBracket", CARVED, fret([(0, 0), (1.5, 0), (1.5, -0.16), *curl(1.0, -0.55, 0.40, 80, 190, 7), *curl(0.42, -1.05, 0.38, 70, 180, 6), (0.0, -1.6)], [ring(0.42, -0.36, 0.16, 8), ring(0.92, -0.30, 0.09, 8), ring(0.26, -0.80, 0.10, 8)], -0.06, 0.06), 320, voxel=0.024, arris=0.014, texels=60, paint=trim_paint(107, 0.7))
carve("SStringer", SAWN, lambda bm, cell: box(bm, (-3, -0.12, -0.3), (3, 0.12, 0.3)), 130, voxel=0.045, arris=0.05, texels=40, relief=GRAIN(108, 0.02), paint=BARE(108))

# --- Inside -----------------------------------------------------------------------------------------------------------


def floor(seed, mean, thick, lap=False):
    """Boards laid one by one: gaps you can see down, cupped, their nails standing proud, worn where people walked."""
    rng = np.random.default_rng(seed)
    wide = widths(10.6, mean, seed)
    rise = [(rng.uniform(-0.015, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(0.02, 0.05), rng.uniform(-3, 3)) for _ in wide]

    def base(bm, cell):
        z = 0.0
        for i, (w, (y, tip, gap, joint)) in enumerate(zip(wide, rise)):
            y -= 0.09 * (i % 2) * lap
            runs_ = [(0.0, 5.3 + joint - 0.012), (5.3 + joint + 0.012, 10.6)] if i % 3 == 1 else [(0.0, 10.6)]
            for a, b in runs_:
                box(bm, (a, y, z + gap / 2 - 0.10 * lap), (b, y + thick, z + w - gap / 2 + 0.10 * lap), 0.0, cell)
                if cell is not None:
                    for x in (*np.arange(1.2, 10, 2.7), *((a + 0.15, b - 0.15) if len(runs_) > 1 else ())):
                        if a < x < b:
                            for f in (0.25, 0.75):
                                lathe_y(bm, [(0.05, -0.02), (0.05, 0.012), (0.02, 0.022)], x, y, z + w * f, 8)
            z += w

    return base


walked = lambda co: np.exp(-(((co[:, 2] - 5.3) / 2.0) ** 2))  # noqa: E731
part("SFloor", FLOORWOOD, floor(91, 0.78, 0.2), voxel=None, cell=0.075, arris=0.025, texels=58, hidden={3: 0.1, 0: 0.2, 1: 0.2, 4: 0.3, 5: 0.3}, real=2900, relief=lambda co, n: (n[:, 1] < -0.5) * (0.014 * L.E.fractal(co + 9, (0.4, 6, 6), 3) - 0.03 * walked(co) * (0.6 + 0.5 * soft(co, 0.5, 4, 2))),
     paint=lambda co, n: dict(one=(n[:, 1] < -0.5) * (0.82 + 0.3 * soft(co, 0.4, 9, 3) - 0.62 * walked(co)), two=0.4, damp=0.1))
part("SCeil", CEILWOOD, floor(93, 0.9, 0.14, True), voxel=None, cell=0.09, arris=0.02, texels=40, hidden={3: 0.1, 0: 0.2, 1: 0.2, 4: 0.3, 5: 0.3}, real=1500, relief=lambda co, n: 0.010 * L.E.fractal(co + 5, (0.4, 6, 6), 3),
     paint=lambda co, n: dict(one=(n[:, 1] < -0.5) * (0.84 + 0.25 * soft(co, 0.4, 19, 3) - 0.5 * np.exp(-(((co[:, 0] - 3) / 1.5) ** 2) - ((co[:, 2] - 7) / 1.3) ** 2)), two=0.3, damp=0.8 * np.exp(-(((co[:, 0] - 3) / 1.6) ** 2) - ((co[:, 2] - 7) / 1.3) ** 2)))


def beam(bm, cell):
    """The matitsa that carries the ceiling: square at the walls, chamfered between with cut stops, an iron ring for a cradle."""
    rows = []
    for x, c in ((-11, 0.02), (-8.6, 0.02), (-8.2, 0.16), (8.2, 0.16), (8.6, 0.02), (11, 0.02)):
        y, z = 0.375, 0.40
        rows.append([(x, y - c, -z), (x, y, -z + c), (x, y, z), (x, -y, z), (x, -y, -z + c), (x, -y + c, -z)])
    loft(bm, rows)
    tube(bm, [(4.0 + 0.13 * math.cos(a), 0, -0.52 + 0.13 * math.sin(a)) for a in np.linspace(0, math.tau, 13)], 0.025, 8)


carve("SBeam", CEILWOOD, beam, 420, voxel=0.05, arris=0.04, texels=40, relief=GRAIN(94, 0.025), grooves=[(wander((-6, -0.375, 0.1), (1, -0.375, 0.0), 3, 0.05), 0.035, 0.14), (wander((2, 0.375, 0.0), (8, 0.375, 0.1), 5, 0.05), 0.03, 0.12)], paint=lambda co, n: dict(one=0.72 + 0.3 * soft(co, 0.5, 4, 3), two=0.3))
carve("SSkirting", FLOORWOOD, lambda bm, cell: extrude(bm, [(-0.06, -0.25), (0.06, -0.25), (0.06, 0.12), (0.0, 0.18), (-0.02, 0.25), (-0.06, 0.25)], -5.3, 5.3, "x"), 90, voxel=0.035, arris=0.02, texels=40, paint=lambda co, n: dict(one=0.75 + 0.3 * soft(co, 0.7, 5, 3), two=0.4))


def door_frame(bm, cell):
    """Jambs, a worn sill, and architraves with a moulding and corner blocks on both sides."""
    w, h = DOOR_W / 2, DOOR_H
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w - 0.1)))
        box(bm, (a, -0.52, 0), (b, 0.46, h))
        for y0, y1 in ((-0.62, -0.50), (0.42, 0.50)):
            out = -1 if y0 < 0 else 1
            a, b = sorted((s * (w - 0.04), s * (w + 0.5)))
            box(bm, (a, y0, 0), (b, y1, h))
            for u in (0.12, 0.34):
                a, b = sorted((s * (w + u - 0.05), s * (w + u + 0.05)))
                box(bm, (a, min(y0, y1 + 0.05 * out), 0.6), (b, max(y1, y0 + 0.05 * out) if out < 0 else y1 + 0.05, h))
    for y0, y1 in ((-0.62, -0.50), (0.42, 0.50)):
        box(bm, (-w - 0.5, y0, h), (w + 0.5, y1, h + 0.46))
        out = y0 - 0.09 if y0 < 0 else y1 + 0.09
        box(bm, (-w - 0.6, min(out, y1), h + 0.40), (w + 0.6, max(out, y0), h + 0.52))
    box(bm, (-w, -0.52, h - 0.1), (w, 0.46, h))
    box(bm, (-w, -0.58, -0.04), (w, 0.52, 0.15))


carve("SDoorFrame", CARVED, door_frame, 720, voxel=0.036, arris=0.022, texels=50, relief=lambda co, n: -0.09 * np.exp(-((co[:, 0] / 0.9) ** 2)) * (co[:, 2] < 0.3) * (n[:, 2] > 0.5), paint=trim_paint(50, 0.74))


def leaf(bm, cell):
    """Four fielded panels in a frame, both sides, a box lock and a china knob gone grey."""
    w, h = DOOR_W - 0.12, DOOR_H - 0.12
    box(bm, (0.2, 0.03, 0.2), (w - 0.2, 0.11, h - 0.2))
    mid = h * 0.45
    for lo, hi in (((0, -0.06, 0), (0.48, 0.20, h)), ((w - 0.48, -0.06, 0), (w, 0.20, h)), ((0, -0.06, 0), (w, 0.20, 0.72)), ((0, -0.06, mid), (w, 0.20, mid + 0.55)), ((0, -0.06, h - 0.55), (w, 0.20, h)), ((w / 2 - 0.2, -0.06, 0), (w / 2 + 0.2, 0.20, h))):
        box(bm, lo, hi)
    for x0, x1 in ((0.48, w / 2 - 0.2), (w / 2 + 0.2, w - 0.48)):
        for z0, z1 in ((0.72, mid), (mid + 0.55, h - 0.55)):
            for y, d in ((0.03, -1), (0.11, 1)):
                rim, top = [(x0 + 0.10, z0 + 0.10), (x1 - 0.10, z0 + 0.10), (x1 - 0.10, z1 - 0.10), (x0 + 0.10, z1 - 0.10)], [(x0 + 0.24, z0 + 0.24), (x1 - 0.24, z0 + 0.24), (x1 - 0.24, z1 - 0.24), (x0 + 0.24, z1 - 0.24)]
                loft(bm, [[(x, y - d * 0.02, z) for x, z in rim], [(x, y, z) for x, z in rim], [(x, y + d * 0.07, z) for x, z in top]][:: 1 if d < 0 else -1])


KNOB = lambda bm, cell: [lathe_y(bm, [(0, 0), (0.05, 0), (0.05, 0.12), (0.11, 0.17), (0.12, 0.24), (0.07, 0.29), (0, 0.30)], 3.08, y, 3.1, 18) for y in (-0.06,)] + [box(bm, (2.86, 0.20, 2.8), (3.30, 0.30, 3.4))]  # noqa: E731
carve("SHouseDoor", wood(tint="#6A5C4C", pale="#8A7F6D", dark="#2C241C", paint="#563A30", up=True), leaf, 1300, voxel=0.03, arris=0.02, texels=64, relief=B.stand_relief(97, 0.008, sawn=True), paint=lambda co, n: dict(one=0.86 + 0.28 * soft(co, 0.7, 97, 3) - 0.7 * np.exp(-co[:, 2] / 0.4), two=0.4, damp=0.6 * np.exp(-co[:, 2] / 0.5)), extras=[(KNOB, B.H.RUST)])

# --- The houses -------------------------------------------------------------------------------------------------------


def slim(edge, yaw, fit):
    """Narrows a leaf towards its hinge."""
    way = np.array((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0))
    return lambda co: co + ((co - edge) @ way)[:, None] * way * (fit - 1)


def window(k, at, yaw, u, style, seed, state, fit=1.0):
    """As in build_suburbs_house, with the same luck, so both kits hang the same shutter off the same hinge."""
    rng = np.random.default_rng(seed)
    k.add(SURROUNDS[style], at(u, -0.50, WIN_Z), (0, 0, yaw)).add("SWindowBox", at(u, 0, WIN_Z), (0, 0, yaw))
    k.add("SCasement", at(u, -0.22, WIN_Z + 0.12), (0, 0, yaw))
    k.add(f"SPane{1 if state != 'broken' else rng.integers(2, 4)}", at(u, -0.20, WIN_Z + 0.36), (0, 0, yaw))
    if state in ("whole", "broken") and rng.random() < 0.75:
        k.add(f"SCurtain{1 + (rng.random() < 0.4)}", at(u, 0.0, WIN_Z), (0, 0, yaw))
    if state == "boarded":
        for j, z in enumerate((0.5, 1.45, 2.5, 3.5)):
            k.add(f"SRough{(j + seed) % 2 + 1}", at(u + rng.uniform(-0.15, 0.15), -0.80 - 0.02 * (j % 2), WIN_Z + z), (90, rng.uniform(-7, 7), yaw))
    for side in (-1, 1):
        if state == "boarded" or (state == "broken" and rng.random() < 0.45):
            continue
        shut = state == "shut"
        hang = 0 if rng.random() < 0.75 or shut else rng.uniform(4, 9) * side
        x = u + side * (WIN_W / 2 + 0.66) if not shut else u + side * (WIN_W / 2)
        out = side if not shut else -side
        z0 = WIN_Z - 0.05 - (0.25 if hang else 0)
        k.add(SHUTTERS[(seed * 5 + (side > 0) * 3 + int(abs(u) * 2)) % 4], at(x + (WIN_W / 2 + 0.05 if out > 0 else 0.0), -0.84 if shut else -0.66, z0), (0, -90 + hang, yaw), bend=slim(at(u + side * (WIN_W / 2 + 0.66), 0, 0), yaw, fit) if not shut else None)


def house(atlas, name, w, d, seed, style, states, lost=(), porch=1, ends=()):
    rng = np.random.default_rng(seed)
    entry = d - 21.5
    x, y0, y1, ym = w / 2, -d / 2, d / 2, -d / 2 + 21.5
    wz = (WIN_Z, WIN_Z + WIN_H)
    hole = lambda u, half=WIN_W / 2: (u - half, u + half, *wz)  # noqa: E731
    fronts, sides = B.windows_front(w), [6.2, 14.6]
    peak = EAVES + 0.45 + x * math.tan(SLOPE)
    door = (21.5 + entry * 0.5 - DOOR_W / 2, 21.5 + entry * 0.5 + DOOR_W / 2, FLOOR, FLOOR + DOOR_H)
    flip = lambda a, b: (d - b, d - a)  # noqa: E731
    walls = {
        "Front": ((-x, y0), (x, y0), 0, [hole(x + u) for u in fronts], seed, 21.5),
        "Right": ((x, y0), (x, y1), 1, [hole(u) for u in sides] + ([door] if porch > 0 else []), seed + 1, 21.5),
        "Back": ((x, y1), (-x, y1), 0, [], seed + 2, 21.5),
        "Left": ((-x, y1), (-x, y0), 1, [(*flip(*hole(u)[:2]), *wz) for u in sides] + ([(*flip(*door[:2]), *door[2:])] if porch < 0 else []), seed + 3, d - 21.5),
    }
    make = lambda end: L.Piece(f"Izba_{name}_{end}", atlas)  # noqa: E731
    if "Walls" in ends:
        ends_, joints = {"Front": make("EndsLong"), "Right": make("EndsSide")}, make("Joints")
        ends_.update(Back=ends_["Front"], Left=ends_["Right"])
        for end, (p, q, half, holes, s, splice) in walls.items():
            piece = make(end)
            wall(piece, p, q, half, holes, s, splice)
            yield piece
            corners(ends_[end], joints, p, q, half, holes, s)
        for i in range(COUNT):  # the cross wall's logs come through both long walls, over the splice
            for side in (-1, 1):
                joints.add(STUBS[(i * 3 + side + seed) % 5], (side * (x + 0.60 + 0.12 * math.sin(i * 2.3 + side)), ym, BASE + COURSE * (i + 0.5)), (i * 77 % 360, 0, 0 if side > 0 else 180))
        yield from (ends_["Front"], ends_["Right"], joints)
        k = make("Cross")
        dx = -porch * (x - 4.6)
        wall(k, (x, ym), (-x, ym), 0, [(x - dx - DOOR_W / 2, x - dx + DOOR_W / 2, FLOOR, FLOOR + DOOR_H)], seed + 5)
        k.add("SDoorFrame", (dx, ym, FLOOR), (0, 0, 180))
        yield k
        for end, part_, z, turn in (("Floor", "SFloor", FLOOR, 90), ("Ceil", "SCeil", CEIL, -90)):
            k = make(end)
            half = x - 0.35
            for cx in (-half / 2, half / 2):
                for cy, sy in ((y0 + 10.75 / 2, 10.75), (y0 + 10.75 * 1.5, 10.75), ((ym + y1) / 2, entry - 0.2)):
                    fit = lambda co, cx=cx, cy=cy, sy=sy: np.stack([cx + (co[:, 0] - cx) * half / 10.6, cy + (co[:, 1] - cy) * sy / 10.6, co[:, 2]], axis=1)  # noqa: E731
                    k.add(part_, (cx - 5.3, cy + (-5.3 if turn > 0 else 5.3), z), (-turn, 0, 0), bend=fit)
            if end == "Ceil":
                stretched(k, "SBeam", (-x + 0.3, y0 + 10.75, CEIL - 0.4), (x - 0.3, y0 + 10.75, CEIL - 0.4))
            else:
                for a, b in (((-x + 0.42, y0 + 0.42), (x - 0.42, y0 + 0.42)), ((x - 0.42, y0 + 0.42), (x - 0.42, ym - 0.42)), ((-x + 0.42, ym - 0.42), (-x + 0.42, y0 + 0.42))):
                    stretched(k, "SSkirting", (*a, FLOOR + 0.24), (*b, FLOOR + 0.24), 90)
            yield k
    if "Trim" in ends:
        n = 0
        k = make("WinFront")
        for u in fronts:
            window(k, frame((0, y0), 0), 0, u, style, seed * 10 + n, states[n % len(states)], min(1.0, ((fronts[1] - fronts[0] - WIN_W - 1.32) / 2 - 0.06) / (WIN_W / 2 + 0.05)))
            n += 1
        yield k
        right, left = make("WinRight"), make("WinLeft")
        for u in sides:
            window(right, frame((x, y0), 90), 90, u, style, seed * 10 + n, states[n % len(states)])
            window(left, frame((-x, y0), -90), -90, -u, style, seed * 10 + n + 1, states[(n + 1) % len(states)])
            n += 2
        at = frame((porch * x, y0), 90 * porch)
        (right if porch > 0 else left).add("SDoorFrame", at(porch * (door[0] + door[1]) / 2, 0, FLOOR), (0, 0, 90 * porch))
        yield from (right, left)
    if "Roof" in ends:
        k = make("Gables")
        scale = w / SPAN
        grow = lambda co: np.stack([co[:, 0] * scale, co[:, 1], EAVES + 0.05 + (co[:, 2] - EAVES - 0.05) * scale], axis=1)  # noqa: E731
        k.add("SGableA", (0, y0 - 0.15, EAVES + 0.05), bend=grow).add("SGableB", (0, y1 + 0.15, EAVES + 0.05), (0, 0, 180), bend=grow)
        k.add("SAttic", (0, y0 - 0.22, EAVES + 0.05 + 2.0 * scale)).add("SAtticGlass", (0, y0 - 0.24, EAVES + 0.2 + 2.0 * scale))
        half = d / 2 + 1.7
        count = round(2 * half / (BAY - B.LAP))
        pitch = 2 * half / count
        deg = math.degrees(SLOPE)
        long = (x + 1.7) / math.cos(SLOPE)
        slopes, bones = [], make("Frame")
        for side in (-1, 1):
            slope = make("RoofLeft" if side < 0 else "RoofRight")
            slopes.append(slope)
            ax = np.array((side * math.cos(SLOPE), 0, -math.sin(SLOPE)))
            up = np.array((side * math.sin(SLOPE), 0, math.cos(SLOPE)))
            top_at = lambda y, i=0: np.array((side * 0.12, y, peak + 0.42 + 0.05 * (i % 2)))  # noqa: E731,B023
            for i in range(count):
                y = -half + (i + 0.5) * pitch
                name_ = "SBayLost" if (side, i) in lost else BAYS[(i * 5 + seed + (side > 0)) % 7 % 4]
                top = top_at(y, i)
                down = lambda co, top=top, ax=ax: co + ((co - top) @ ax)[:, None] * ax * (long / DOWN - 1)  # noqa: E731
                slope.add(name_, tuple(top), (deg + 0.25 * rng.uniform(-1, 1), 0, 90 * side), bend=down)
            # moss: it creeps up from the eave and along the laps, thicker on the shaded slope
            for _ in range(34 if side < 0 else 16):
                y, t = rng.uniform(-half + 0.6, half - 0.6), long * (1 - rng.beta(1.0, 1.9)) - 0.4
                here = int((y + half) / pitch)
                if (side, here) in lost and long * 0.3 < t < long * 0.7:
                    continue
                crest = round((y + half) / (BAY / 7)) * (BAY / 7) - half + BAY / 14
                p = top_at(crest, here) + ax * t + up * 0.01
                slope.add(MOSSES[rng.integers(0, 3)], tuple(p), (0, side * deg, 0), bend=lambda co, p=p, s=rng.uniform(0.5, 1.25): p + (co - p) * s)
            for t in np.linspace(0.8, long - 0.35, 7):
                p = np.array((0, 0, peak + 0.16)) + ax * t
                stretched(bones, "SBatten", (p[0], -half + 0.15, p[2]), (p[0], 0, p[2]), side * deg)
                stretched(bones, "SBatten", (p[0], 0, p[2]), (p[0], half - 0.15, p[2]), side * deg)
            for y in np.linspace(-half + 0.5, half - 0.5, 8):
                q = np.array((side * 0.1, y, peak - 0.18))
                stretched(bones, "SRafter", q, q + ax * (long - 0.1))
            for y in (-half, half):  # the good face of the board looks out
                q = np.array((0, y, peak + 0.12))
                a, b = q, q + ax * (long + 0.1)
                stretched(k, "SBarge", *((a, b) if (side > 0) == (y < 0) else (b, a)))
        for y, turn in ((-half - 0.06, 0), (half + 0.06, 180)):
            k.add("SPendant", (0, y, peak + 0.2), (0, 0, turn))
        for y in np.linspace(-half + 3.9, half - 3.9, 5):
            bones.add("SRidge", (0, float(y), peak + 0.64))
        for piece in (bones, *slopes):  # thirty snows on the ridge
            piece.co[:] = [co - np.stack([co[:, 0] * 0, co[:, 0] * 0, 0.26 * np.cos(np.clip(co[:, 1] / half, -1, 1) * math.pi / 2) + 0.05 * np.sin(co[:, 1] * 0.55 + seed)], axis=1) for co in piece.co]
        yield from (k, bones, *slopes)
    if "Base" in ends:
        k = make("Base")
        spans = (((-x, y0), (0, y0)), ((0, y0), (x, y0)), ((x, y0), (x, y0 + d / 3)), ((x, y0 + d / 3), (x, y0 + 2 * d / 3)), ((x, y0 + 2 * d / 3), (x, y1)), ((x, y1), (0, y1)), ((0, y1), (-x, y1)), ((-x, y1), (-x, y0 + 2 * d / 3)), ((-x, y0 + 2 * d / 3), (-x, y0 + d / 3)), ((-x, y0 + d / 3), (-x, y0)))
        for i, (a, b) in enumerate(spans):
            n = len(k.co)
            way = np.sign(np.subtract(b, a))
            a, b = (np.add(p, way * out * 0.40 * (abs(abs(p[0]) - x) + abs(abs(p[1]) - y1) < 0.01)) for p, out in ((a, -1), (b, 1)))
            stretched(k, STONES[i % 2], (*a, 0), (*b, 0))
            if a[0] == b[0]:
                k.co[n] = np.where((k.co[n][:, 2] > 0.3)[:, None], k.co[n] + (0, 0, COURSE / 2), k.co[n])
        yield k
        k = make("Porch")
        cx, cy = porch * (x - 5.2), ym - 5.6
        z = peak - abs(cx) * math.tan(SLOPE) - 1.2
        k.add("SChimney", (cx, cy, z)).add("SChimneyCap", (cx, cy, z + 24 * BRICK), (0, 0, 90 * (seed % 4)))
        yc = y0 + (door[0] + door[1]) / 2
        deck = lambda i: "SPorchBoardB" if (i * 3 + seed) % 5 in (1, 4) else "SPorchBoard"  # noqa: E731
        for i in range(5):
            px = porch * (x + 1.05 + i * 1.0)
            ends_ = (yc - 2.9, yc + 2.9) if i % 2 else (yc + 2.9, yc - 2.9)
            stretched(k, deck(i), (px, ends_[0], FLOOR - 0.12), (px, ends_[1], FLOOR - 0.12))
        for i in range(1, 5):
            px = porch * (x + 5.2 + (i - 0.5) * 0.98)
            ends_ = (yc - 1.9, yc + 1.9) if i % 2 else (yc + 1.9, yc - 1.9)
            stretched(k, deck(i + 5), (px, ends_[0], FLOOR - 0.12 - i * 0.72), (px, ends_[1], FLOOR - 0.12 - i * 0.72))
        for s in (-1, 1):
            rail = yc + s * 2.7
            stretched(k, "SStringer", (porch * (x + 4.9), yc + s * 1.75, FLOOR - 0.62), (porch * (x + 9.0), yc + s * 1.75, FLOOR - 0.62 - 4.2 * 0.735))
            stretched(k, "SStringer", (porch * (x + 0.4), rail, FLOOR - 0.42), (porch * (x + 5.5), rail, FLOOR - 0.42))
            stretched(k, "SPorchPost", (porch * (x + 5.1), rail, -0.4), (porch * (x + 5.1), rail, FLOOR + 6.9), 20 * s)
            stretched(k, "SRail", (porch * (x + 0.5), rail, FLOOR + 2.75), (porch * (x + 5.1), rail, FLOOR + 2.75))
            stretched(k, "SRail", (porch * (x + 0.5), rail, FLOOR + 0.35), (porch * (x + 5.1), rail, FLOOR + 0.35))
            stretched(k, "SRail", (porch * (x + 0.5), rail, FLOOR + 7.6), (porch * (x + 5.6), rail, FLOOR + 6.75))
            for j in range(6):
                if (s, j) == (1, 3 + seed % 2):  # one kicked out
                    continue
                k.add("SBaluster", (porch * (x + 1.0 + j * 0.68), rail, FLOOR + 1.52), (0, 5 * ((j * 7 + seed) % 3 - 1), 0))
            k.add("SBracket", (porch * (x + 5.1), rail - s * 0.24, FLOOR + 6.6), (0, 0, -90 * s))
        stretched(k, "SRail", (porch * (x + 5.1), yc - 3.1, FLOOR + 6.78), (porch * (x + 5.1), yc + 3.1, FLOOR + 6.78))
        a = math.atan2(1.15, 6.0)
        for i in range(2):
            top = (porch * (x + 0.35), yc + (i - 0.5) * 3.2, FLOOR + 8.32 + 0.06 * i)
            k.add("SPorchBay", top, (math.degrees(a), 0, 90 * porch))
        yield k


def only(*ends):
    def build(atlas):
        for plan in B.HOUSES:
            yield from house(atlas, *plan, ends)
        if "Walls" in ends:
            yield L.Piece("Izba_Door_01", atlas).add("SHouseDoor", (0, 0, 0.1))

    return build


group("Izba_Logs", [*LONG, *LOW, *MID, *SHORT, *STUBS, "STow", "SFloor", "SCeil", "SBeam", "SSkirting", "SDoorFrame", "SHouseDoor"], only("Walls"))
group("Izba_Trim", [*SURROUNDS, "SWindowBox", "SCasement", "SPane1", "SPane2", "SPane3", "SCurtain1", "SCurtain2", *SHUTTERS, "SRough1", "SRough2", "SDoorFrame"], only("Trim"))
group("Izba_Cover", [*BAYS, "SBayLost", "SPorchBay", *MOSSES, "SGableA", "SGableB", "SAttic", "SAtticGlass", "SBatten", "SRafter", "SBarge", "SPendant", "SRidge", *STONES, "SChimney", "SChimneyCap", "SPorchBoard", "SPorchBoardB", "SPorchPost", "SRail", "SBaluster", "SBracket", "SStringer"], only("Roof", "Base"))

ALL = {"Izba_Logs": ("Front", "Right", "Back", "Left", "EndsLong", "EndsSide", "Joints", "Cross", "Floor", "Ceil"), "Izba_Trim": ("WinFront", "WinRight", "WinLeft"), "Izba_Cover": ("Gables", "Frame", "RoofLeft", "RoofRight", "Base", "Porch")}
ROWS = lambda n: [(sheet, f"Izba_{n}_{end}", (0, 0, 0), 0) for sheet, ends in ALL.items() for end in ends]  # noqa: E731
SCENES["izba_A"] = (ROWS("A"), (30, -44, 6.5), (1, -4, 9.5), 32)
SCENES["izba_A_near"] = (ROWS("A"), (3, -25.5, 8), (0.6, -17, 8.4), 30)
SCENES["izba_A_corner"] = (ROWS("A"), (19, -25, 7), (10.4, -15, 7.2), 34)
SCENES["izba_A_porch"] = (ROWS("A"), (30, -4, 7), (13, 10.5, 7), 30)
SCENES["izba_B"] = (ROWS("B"), (-32, -44, 6.5), (-1, -4, 9.5), 32)
SCENES["izba_C"] = (ROWS("C"), (14, -36, 6), (2, 0, 10), 28)

if __name__ == "__main__":
    main()
