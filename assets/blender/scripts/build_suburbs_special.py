"""Two of the Suburbs' buildings that are like no other (O1), sculpted: the brick village shop on Field Lane and the
house that burned. Every game mesh is cut from its finished sculpt.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_special.py -- parts | pieces | look <group> | scene <name>

References: docs/references/zones/suburbs
  shop_ferapontovo: one broad brick gable, white-framed windows in a group of three, an iron door under a small hood
  with scrolled brackets, a board that says only what it is, a white plinth
  burned_wood, burned_slud: black square logs still standing, window holes, roof poles at every angle, the brick stove
  and its chimney clear of it all, weeds round the foot
Both stand on z = 0 with their front to -y. 1 stud = 0.28 m.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_suburbs_coop as C
import build_suburbs_house as B
import build_suburbs_room as R
import numpy as np
import sculpt_suburbs_house as S
from brick_lib import COURSE, Brickwork, Face, brick
from build_halt import bar, bolts, concrete, edge_of, enamel_sheet, glyphs, part, picture, plain, plank, runs, several, splits, steel, timber, wood_relief
from build_suburbs_garage import foot
from part_lib import box, extrude, lathe, loft, step, tube, wander
from suburbs_lib import GROUPS, H, L, SCENES, carve, fret, group, main, ring, shards, soft, stretched, wood

GROUPS.clear()
SCENES.clear()

# --- The shop: brick ---------------------------------------------------------------------------------------------------

W, D = 24.0, 30.0
PL = 5 * COURSE  # the plinth's top, where the bricks start
ROWS, RISE = 36, 6.4  # courses up to the eaves; how much higher the ridge is
WALL = ROWS * COURSE
SILL, HEAD, DOOR = 10, 26, 28  # in courses
DOORWAY = (-7.6, -2.4)
SHOPWIN = (1.6, 5.4, 9.2)
NARROW = (8.0, 22.0)  # along each side
FL, CE = 1.40, 10.3
CROSS = 4.0  # the wall between the hall and the store
GAP = (4.6, 8.2)  # the way through it
slats = lambda *rows: several(R.boxes(*rows))  # noqa: E731
z_of = lambda course: PL + course * COURSE  # noqa: E731

SHOPRED = brick(tones=("#74473A", "#A0654F"), odd="#4E3832", heart="#A56F58", mortar="#8D867A")


def shop_wall(name, long, holes, seed, gable, turn, lost, real=True, texels=62):
    top = ROWS + (int(RISE / COURSE) if gable else 0)
    clip = (lambda z: (max(0.0, (z - WALL) * (long / 2) / RISE), long - max(0.0, (z - WALL) * (long / 2) / RISE))) if gable else None
    face = Face((-long / 2, 0), (long / 2, 0), top, "xx", openings=[(a + long / 2, b + long / 2, lo, hi) for a, b, lo, hi in holes], clip=clip, turn=turn)

    def marks(co, n):
        x, z = co[:, 0], co[:, 2]
        under = sum(np.exp(-(((np.abs(x - (a + b) / 2) - (b - a) / 2) / 0.4) ** 2)) * step(lo * COURSE + 0.3, lo * COURSE - 3.0, z) * (z < lo * COURSE + 0.2) for a, b, lo, hi in holes if lo) if holes else 0
        eave = (not gable) * step(WALL - 1.6, WALL, z)
        return dict(damp=np.clip(0.8 * foot(co) + 0.6 * under + 0.3 * runs(co, n) + 0.3 * eave, 0, 1), rust=0.0, soot=np.clip(0.4 * foot(co, 0.5) + 0.12 + 0.25 * eave + 0.25 * under, 0, 1), four=0)

    H.PARTS[name] = Brickwork(name, SHOPRED, [face], marks, seed=seed, spalls=0.045, lost=[(np.array((x, 0.1, z)), r) for x, z, r in lost], texels=texels, real=real, moss=lambda co, n: 0.6 * foot(co, 0.35))


FRONT = [(*DOORWAY, 0, DOOR), *((x - 1.5, x + 1.5, SILL, HEAD) for x in SHOPWIN)]
SIDE = [(u - D / 2 - 0.85, u - D / 2 + 0.85, SILL, HEAD) for u in NARROW]
BACK = [(-6.0, -2.0, 0, DOOR)]
shop_wall("ShopFront", W, FRONT, 811, True, 0, [(-11.4, 1.0, 0.9), (-1.6, 7.9, 0.7), (11.3, 8.6, 0.9), (3.0, 13.2, 0.8)])
shop_wall("ShopSide", D, SIDE, 812, False, 1, [(-14.2, 0.8, 1.0), (3.0, 0.6, 1.2), (7.2, 1.8, 0.9), (13.8, 8.9, 0.8)])
shop_wall("ShopBack", W, BACK, 813, True, 0, [(-9.6, 0.7, 1.2), (4.2, 0.9, 1.4), (9.8, 5.0, 1.0)], texels=52)

# --- The shop: what is white, wood or tin ------------------------------------------------------------------------------


def rim(long, deep, gaps=()):
    """A plinth run, broken where a doorway is."""

    def base(bm, cell=None):
        xs = [-long / 2, *[g for gap in gaps for g in gap], long / 2]
        for a, b in zip(xs[::2], xs[1::2]):
            extrude(bm, [(-0.16, -1.2), (deep, -1.2), (deep, PL), (0.0, PL), (-0.16, PL - 0.16)], a, b, "x")

    return base


FOOTING = concrete(tint="#7F796C", one="#B3AE9F", lumps=0.8)
washed = lambda co, n: dict(one=0.95 - 0.75 * foot(co, 0.35) + 0.4 * soft(co, 0.7, 4, 4), damp=np.clip(foot(co, 0.5) + 0.4 * runs(co, n), 0, 1), soot=0.35 * foot(co, 0.4))  # noqa: E731
for name, long, gaps, cuts in (
    ("ShopPlinthF", W + 0.32, (DOORWAY,), [((3.4, -0.2, 1.2), (0.7, 0.25, 0.4)), ((11.9, -0.2, 0.2), (0.6, 0.4, 0.5))]),
    ("ShopPlinthS", D, (), [((-6.0, -0.2, 1.1), (1.1, 0.25, 0.4)), ((9.0, -0.2, 0.2), (0.9, 0.25, 0.4))]),
    ("ShopPlinthB", W + 0.32, (BACK[0][:2],), [((5.0, -0.2, 1.2), (0.8, 0.25, 0.4))]),
):
    part(name, FOOTING, rim(long, 0.45, gaps), tris=700, voxel=0.07, arris=0.05, real=1100, texels=44, hidden={3: 0.1, 4: 0.1}, cuts=cuts, grooves=[(wander((x, -0.16, PL), (x + 0.4, -0.16, -0.4), 5 + i, 0.12), 0.03, 0.08) for i, x in enumerate((-9.6, 1.9, 7.4))],
         relief=lambda co, n: 0.02 * soft(co, 1.4, 5, 4), paint=washed, moss=lambda co, n: 0.55 * foot(co, 0.35))

part("ShopSteps", concrete(tint="#7D776A", lumps=0.9), lambda bm: (box(bm, (-9.2, -3.6, -1.0), (-0.8, 0.5, 1.36)), box(bm, (-9.2, -4.9, -1.0), (-0.8, -3.4, 0.68))), tris=700, voxel=0.07, arris=0.07, real=1500, texels=56, hidden={3: 0.1, 4: 0.05},
     cuts=[((-9.1, -4.9, 0.66), (0.9, 0.5, 0.4)), ((-3.0, -3.6, 1.36), (1.1, 0.3, 0.25)), ((-0.8, -3.6, 1.3), (0.4, 0.7, 0.5)), ((-5.5, -4.9, 0.68), (0.5, 0.2, 0.2))], grooves=[(wander((-6.4, -3.6, 1.36), (-5.6, 0.4, 1.36), 4, 0.2), 0.04, 0.12)],
     relief=lambda co, n: 0.03 * soft(co, 1.1, 5, 4) - 0.05 * np.exp(-(((co[:, 0] + 5) / 1.6) ** 2)) * (n[:, 2] > 0.6), paint=lambda co, n: dict(damp=0.35 + 0.4 * soft(co, 0.4, 4, 3), soot=0.35 * np.exp(-(((co[:, 0] + 5) / 1.6) ** 2))), moss=lambda co, n: 0.55 * step(0.4, -0.2, co[:, 2]) + 0.35 * (np.abs(co[:, 0] + 5) > 3.2) * (n[:, 2] > 0.5))

WHITEWOOD = wood(tint="#6B5E4F", pale="#8F8676", dark="#30281F", paint="#B4AF9F")


def scallop(a, b, z, step_, drop_):
    """The lower edge of a board cut in half-rounds."""
    count = max(1, round((b - a) / step_))
    w = (b - a) / count
    return [(a + w * (i + 0.5) - w / 2 * math.cos(t), z - drop_ * math.sin(t)) for i in range(count) for t in np.linspace(0, math.pi, 7)[: 6 + (i == count - 1)]]


def shop_frame():
    """One white frame for all three windows: jambs with sawn edges, a scalloped sill board, a cornice with knobs."""
    h, parts = (HEAD - SILL) * COURSE, []
    for i, x in enumerate(SHOPWIN):
        for s in (-1, 1):
            e = x + s * 1.44
            zs = np.linspace(-0.05, h + 0.05, 40)
            edge = [(e + s * (0.50 + 0.09 * abs(math.sin(z * math.pi / 0.72))), z) for z in zs]
            line = [(e, -0.05), *(edge if s > 0 else edge), (e, h + 0.05)]
            parts.append(fret(line if s > 0 else line[::-1], [ring(e + s * 0.27, z, 0.10, 4) for z in np.linspace(0.75, h - 0.75, 5)], -0.17, 0.02))
            parts.append(lambda bm, cell, e=e, s=s: box(bm, (min(e, e - s * 0.10), -0.10, -0.05), (max(e, e - s * 0.10), 0.36, h)))  # the reveal, boarded
        parts.append(lambda bm, cell, x=x: box(bm, (x - 1.5, -0.10, h - 0.09), (x + 1.5, 0.36, h + 0.02)))
    a, b = SHOPWIN[0] - 2.1, SHOPWIN[-1] + 2.1
    parts.append(fret([(a, -0.02), (a, -0.34), *scallop(a, b, -0.34, 0.62, 0.24), (b, -0.34), (b, -0.02)], [ring(x, -0.24, 0.07, 8) for x in np.arange(a + 0.31, b, 0.62)], -0.20, -0.02))
    parts.append(lambda bm, cell: extrude(bm, [(-0.42, -0.02), (-0.36, 0.05), (0.30, 0.10), (0.30, -0.06), (-0.40, -0.08)], a - 0.12, b + 0.12, "x"))
    parts.append(fret([(a, h + 0.70), (a, h + 0.24), *scallop(a, b, h + 0.24, 0.62, 0.18), (b, h + 0.24), (b, h + 0.70)], [ring(x, h + 0.46, 0.11, 4) for x in np.arange(a + 0.31, b, 0.62)], -0.21, -0.02))
    parts.append(lambda bm, cell: extrude(bm, [(0, h + 0.66), (-0.24, h + 0.66), (-0.30, h + 0.74), (-0.46, h + 0.82), (-0.48, h + 0.92), (0, h + 1.0)], a - 0.16, b + 0.16, "x"))
    for x in (a + 0.5, *((p + q) / 2 for p, q in zip(SHOPWIN, SHOPWIN[1:])), b - 0.5):
        parts.append(lambda bm, cell, x=x: lathe(bm, [(0, h + 0.90), (0.10, h + 0.92), (0.07, h + 1.02), (0.16, h + 1.14), (0.12, h + 1.28), (0, h + 1.36)], 12, at=(x, -0.24, 0)))
    return several(*parts)


carve("ShopFrame", WHITEWOOD, shop_frame(), 7200, voxel=0.030, arris=0.018, texels=70, hidden={3: 0.15}, paint=S.trim_paint(820, 0.72))
part("ShopGlass", S.GLASS, shards(2.4, 3.7, 9, 2, 3, 0.55), voxel=None, cell=0.3, texels=30, flat=True)
part("ShopRough", timber(tint="#746A5B", dark="#363028"), plank(3.7, 0.74, 0.12), tris=100, voxel=0.028, arris=0.03, real=170, texels=60, relief=wood_relief(822, 0.02), grooves=splits(3.7, 0.3, 0.06, 822))


def grille(bm, cell):
    """Bars over a side window, bent from rod: rays out of one low corner, as every shop had."""
    n = 8 if cell else 5
    w, h = 0.78, (HEAD - SILL) * COURSE - 0.1
    tube(bm, [(-w, 0, 0.05), (w, 0, 0.05), (w, 0, h), (-w, 0, h), (-w, 0, 0.05)], 0.05, n)
    for r in (0.55, 1.1):
        tube(bm, [(-w + r * math.cos(t), 0.02, 0.05 + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)], 0.035, n)
    for t in np.linspace(0.12, math.pi / 2 - 0.12, 6):
        far = min(2 * w / max(math.cos(t), 1e-3), (h - 0.05) / math.sin(t))
        tube(bm, [(-w + 0.1 * math.cos(t), 0, 0.05 + 0.1 * math.sin(t)), (-w + far * math.cos(t), 0, 0.05 + far * math.sin(t))], 0.04, n)


part("ShopGrille", steel(paint="#A29D8F", grain=1.4), grille, voxel=None, cell=0.06, texels=64, paint=lambda co, n: dict(one=0.62 + 0.4 * soft(co, 1.4, 4, 4), rust=0.4))
part("ShopSash", WHITEWOOD, slats(((-0.85, 0, 0), (0.85, 0.16, 0.16)), ((-0.85, 0, 4.13), (0.85, 0.16, 4.29)), ((-0.85, 0, 0), (-0.69, 0.16, 4.29)), ((0.69, 0, 0), (0.85, 0.16, 4.29)), ((-0.8, 0.02, 2.75), (0.8, 0.14, 2.87)), ((-1.0, -0.62, -0.10), (1.0, 0.1, 0.0))),
     voxel=0.03, arris=0.018, real=360, texels=56, paint=S.trim_paint(823))
part("ShopDim", S.GLASS, lambda bm, cell: box(bm, (-0.72, 0.07, 0.12), (0.72, 0.09, 4.2)), voxel=None, cell=0.4, texels=24, flat=True)

SLOPE = math.atan2(RISE, W / 2)
PEAK = z_of(ROWS) + RISE + 0.42
OUT, FAR = 13.2, 16.3  # the eaves from the ridge, the overhang from the middle


def slope_of(seed):
    """One slope of sheet iron, its seams folded and standing; +x falls, the ridge at x = 0."""

    def base(bm, cell):
        fall = math.tan(SLOPE)
        ys = np.linspace(-FAR, FAR, 2 if cell is None else 220)
        us = np.linspace(-0.1, OUT, 2 if cell is None else 80)
        z = lambda u: -fall * max(u, 0)  # noqa: E731
        top = [[bm.verts.new((u, y, z(u))) for u in us] for y in ys]
        low = [[bm.verts.new((u, y, z(u) - 0.09)) for u in us] for y in ys]
        for g, flip in ((top, False), (low, True)):
            for a, b in zip(g, g[1:]):
                for i in range(len(us) - 1):
                    f = (a[i], a[i + 1], b[i + 1], b[i])
                    bm.faces.new(f[::-1] if flip else f)
        ring_ = lambda g: [*g[0], *[r[-1] for r in g[1:]], *g[-1][-2::-1], *[r[0] for r in g[-2:0:-1]]]  # noqa: E731
        t, u = ring_(top), ring_(low)
        for i in range(len(t)):
            j = (i + 1) % len(t)
            bm.faces.new((t[j], t[i], u[i], u[j]))
        for i, y in enumerate(np.linspace(-FAR + 0.06, FAR - 0.06, 15)):
            tube(bm, [(0.05, y, z(0.05) + 0.04), (OUT, y, z(OUT) + 0.04)], 0.07, 8 if cell else 4)
        for y0, y1, u in ((y0 + 0.1, y0 + 2.2, 4.4 + 4.2 * ((i * 5 + seed) % 7) / 7) for i, y0 in enumerate(np.linspace(-FAR + 0.06, FAR - 0.06, 15)[:-1])):
            tube(bm, [(u, y0, z(u) + 0.01), (u, y1, z(u) + 0.01)], 0.045, 6 if cell else 4)

    def warp(co):
        u, y = co[:, 0], co[:, 1]
        dip = 0.10 * np.abs(np.sin(y * 1.40 + seed)) * step(0.5, 3, u) + 0.05 * np.sin(y * 2.2 + u * 0.8 + seed)
        lift = 1.5 * step(8.6, 13.2, u) ** 2 * np.exp(-(((y - (9.0 if seed % 2 else -12.5)) / 1.15) ** 2))  # a sheet the wind has got under
        return co + np.stack([-0.35 * lift, 0 * u, lift - dip], axis=1)

    return base, warp


for i, tint in enumerate(("#767C78", "#6F736E")):
    base, warp = slope_of(831 + i)
    part(f"ShopRoof{i + 1}", steel(paint=tint, base="#4A2C1F", pale="#643C27", grain=1.2), base, voxel=None, cell=0.15, arris=0.0, real=3000, texels=28, warp=warp, relief=lambda co, n: 0.006 * soft(co, 3, 5, 3),
         paint=lambda co, n, i=i: dict(one=0.66 + 0.45 * soft(co, 0.35, 21 + i * 3, 4) - 0.35 * step(9.5, 13, co[:, 0]), rust=np.clip(0.3 + 0.5 * soft(co, 0.5, 7 + i, 4), 0, 1), soot=0.3 + 0.3 * soft(co, 0.4, 3, 3), damp=0.3))
part("ShopRidge", steel(paint="#6F736E", base="#4A2C1F", grain=1.2), lambda bm, cell: [box(bm, (-0.05, -FAR, -0.02), (0.05, FAR, 0.16), 0.0, cell, "y"), tube(bm, [(0, -FAR, 0.12), (0, FAR, 0.12)], 0.12, 10 if cell else 6)],
     voxel=None, cell=0.12, real=400, texels=40, paint=lambda co, n: dict(one=0.6 + 0.4 * soft(co, 0.6, 4, 4), rust=0.5))
long_ = OUT / math.cos(SLOPE)
part("ShopBarge", WHITEWOOD, lambda bm, cell=None: extrude(bm, [(-long_ / 2, -0.42), *scallop(-long_ / 2, long_ / 2, -0.42, 0.9, 0.14), (long_ / 2, -0.42), (long_ / 2, 0.36), (-long_ / 2, 0.36)], -0.07, 0.07, "y"), voxel=0.04, arris=0.025, real=900, texels=46, hidden={3: 0.3}, relief=S.GRAIN(835), paint=S.trim_paint(836, 0.55))
part("ShopSoffit", timber(tint="#6A5F50", dark="#332C25"), lambda bm, cell: [box(bm, (-FAR + 0.15, -0.62 + 0.42 * i, 0), (FAR - 0.15, -0.24 + 0.42 * i, 0.10), 0.0, cell) for i in range(3)], voxel=None, cell=0.12, real=260, texels=30, hidden={5: 0.1}, relief=wood_relief(837, 0.02), paint=lambda co, n: dict(damp=0.4, soot=0.3))


def hood(bm, cell):
    """A little gable of sheet over the door on two scrolled brackets."""
    n, w, peak, eave, out = (10 if cell else 6), 3.75, 1.9, 0.35, -3.7
    for s in (-1, 1):
        a, b = (0.0, peak), (s * w, eave)
        q = [(a[0], a[1]), (b[0], b[1]), (b[0], b[1] - 0.07), (a[0], a[1] - 0.07)]
        extrude(bm, q if s < 0 else q[::-1], out, 0.0, "y", cell)
        for y in (out + 0.05, out / 2, -0.08):
            tube(bm, [(0, y, peak + 0.03), (s * w, y, eave + 0.03)], 0.055, n)
        tube(bm, [(s * w, out, eave - 0.03), (s * w, 0, eave - 0.03)], 0.07, n)
        x = s * (w - 0.25)  # its bracket: an upright, a stay, scrolls between
        tube(bm, [(x, -0.06, eave), (x, -0.06, -2.6)], 0.07, n)
        tube(bm, [(x, -0.06, -2.6), (x, -1.1, -1.7), (x, -2.4, -0.55), (x, out + 0.2, eave - 0.06)], 0.06, n, 3)
        for cy, cz, r, a0, a1 in ((-0.85, -0.55, 0.62, -30, 420), (-1.95, -0.02, 0.32, 200, 620)):
            turn = np.radians(np.linspace(a0, a1, 34 if cell else 16))
            tube(bm, [(x, cy + r * (1 - 0.78 * i / (len(turn) - 1)) * math.cos(t), cz + r * (1 - 0.78 * i / (len(turn) - 1)) * math.sin(t)) for i, t in enumerate(turn)], 0.04, n)
        for i, (cx, cz, r) in enumerate(((s * 0.75, 0.86, 0.42), (s * 1.75, 0.62, 0.26), (s * 2.5, 0.48, 0.15))):  # and along its face
            turn = np.linspace(0, 2.6 * math.pi, 30 if cell else 15)
            tube(bm, [(cx + s * r * (1 - 0.75 * j / (len(turn) - 1)) * math.cos(t), out + 0.06, cz + r * (1 - 0.75 * j / (len(turn) - 1)) * math.sin(t)) for j, t in enumerate(turn)], 0.035, n)
    tube(bm, [(-w, out + 0.05, eave), (w, out + 0.05, eave)], 0.07, n)
    tube(bm, [(0, out + 0.05, eave), (0, out + 0.05, peak + 0.35)], 0.05, n)


part("ShopHood", steel(paint="#4C514E", base="#4A2F24", grain=1.5), hood, voxel=None, cell=0.09, real=5200, texels=60, paint=lambda co, n: dict(one=0.66 + 0.4 * soft(co, 1.0, 4, 4) - 0.25 * (n[:, 2] > 0.5), rust=0.4, soot=0.35 * (n[:, 2] < -0.3)))
part("ShopDoorFrame", steel(paint="#8F8B7E", grain=1.2), lambda bm, cell: [box(bm, lo, hi, 0.0, cell) for lo, hi in (((-2.6, 0.05, 0), (-2.44, 0.42, 7.5)), ((2.44, 0.05, 0), (2.6, 0.42, 7.5)), ((-2.6, 0.05, 7.32), (2.6, 0.42, 7.5)), ((-2.6, -0.02, -0.04), (2.6, 0.6, 0.06)))], voxel=None, cell=0.1, real=260, texels=50, paint=lambda co, n: dict(one=0.6 + 0.4 * soft(co, 1, 4, 4), rust=0.35))


def iron_leaf(bm, cell):
    """Hung on x = 0, its face to -y: plate on an angle frame, stiffened, a slot, a hasp cut through."""
    n = 8 if cell else 6
    box(bm, (0.02, -0.02, 0.02), (2.40, 0.03, 7.24), 0.0, cell, "z")
    for lo, hi in (((0.02, -0.12, 0.02), (0.20, -0.02, 7.24)), ((2.22, -0.12, 0.02), (2.40, -0.02, 7.24)), ((0.2, -0.12, 0.02), (2.22, -0.02, 0.22)), ((0.2, -0.12, 7.04), (2.22, -0.02, 7.24)), ((0.2, -0.10, 3.45), (2.22, -0.02, 3.65)), ((1.5, -0.09, 4.6), (2.1, -0.02, 4.85))):
        box(bm, lo, hi, 0.0, cell)
    for z0, z1 in ((0.45, 3.2), (3.9, 6.8)):  # pressed fields
        pts = lambda e, d: [(0.45 + e, d, z0 + e), (1.98 - e, d, z0 + e), (1.98 - e, d, z1 - e), (0.45 + e, d, z1 - e)]  # noqa: E731, B023
        loft(bm, [pts(0, -0.0), pts(0.06, -0.09), pts(0.16, -0.10), pts(0.24, -0.03)])
    tube(bm, [(2.12, -0.12, 3.9), (2.12, -0.34, 3.9), (2.12, -0.34, 4.5), (2.12, -0.12, 4.5)], 0.05, n)
    for z in (0.8, 3.6, 6.4):
        tube(bm, [(0.0, -0.10, z - 0.25), (0.0, -0.10, z + 0.25)], 0.09, n)


part("ShopLeaf", steel(paint="#5B3430", second="#4A5A56", grain=1.35), iron_leaf, voxel=None, cell=0.07, real=1000, texels=72, warp=lambda co: co + np.stack([0 * co[:, 0], 0.05 * np.sin(co[:, 0] * 1.4) * np.sin(co[:, 2] * 0.9), 0 * co[:, 0]], axis=1), paint=lambda co, n: dict(one=0.72 + 0.36 * soft(co, 0.8, 4, 4) - 0.6 * foot(co, 0.7) - 0.4 * np.exp(-(((co[:, 0] - 2.1) / 0.3) ** 2) - ((co[:, 2] - 4.2) / 0.5) ** 2), two=0.35 + 0.4 * soft(co, 0.7, 9, 4), rust=np.clip(0.7 * foot(co, 1.0) + 0.4 * runs(co, n), 0, 1), soot=0.25))
part("ShopSignBoard", steel(paint="#A9A594", base="#573A2A", grain=1.1), enamel_sheet(7.6, 1.55, 0.12), voxel=None, cell=0.10, real=500, texels=64, hidden={3: 0.1}, paint=lambda co, n: dict(one=0.88 + 0.25 * soft(co, 0.9, 4, 4) - 0.5 * np.maximum(edge_of(co[:, 0], 3.8, 0.16), edge_of(co[:, 2], 0.78, 0.10)), rust=0.45, soot=0.2))
part("ShopSignText", steel(paint="#7E3A30", grain=1.0), glyphs("МАГАЗИН", 0.92, 0.10, weight=0.022, moved={5: (0.02, -0.10, -7)}), voxel=None, cell=0.05, texels=64, paint=lambda co, n: dict(one=0.70 + 0.35 * soft(co, 1.1, 5, 4), rust=0.3))
HOURS = [("МАГАЗИН", 0.13, 0.30, 0.20), ("с 8 до 20", 0.13, 0.62, 0.20), ("обед 13–14", 0.13, 0.92, 0.17), ("вс  выходной", 0.13, 1.20, 0.15)]
part("ShopHours", lambda n, s: L.steel(n, s, paint="#A9A594", ink="#34383A", grain=0.7, picture=(picture(n, HOURS, 1.5, 1.4), (-0.75, -0.7), (0.75, 0.7))), lambda bm, cell: box(bm, (-0.75, -0.04, -0.7), (0.75, 0.0, 0.7), 0.0, cell), voxel=None, cell=0.04, texels=130, hidden={3: 0.1},
     paint=lambda co, n: dict(one=0.88 + 0.2 * soft(co, 2, 3, 3) - 0.4 * edge_of(co[:, 0], 0.75, 0.08), four=1.0 * (n[:, 1] < -0.5), rust=0.3))

# --- The shop: inside -----------------------------------------------------------------------------------------------------


def lining(w, z0, z1, holes, deep=0.52):
    """Plaster on its wall, y from 0 into the room, with the doors and windows left out."""
    return several(fret([(-w / 2, z0), (w / 2, z0), (w / 2, z1), (-w / 2, z1)], [[(a, lo), (b, lo), (b, hi), (a, hi)] for a, b, lo, hi in holes], 0.0, deep))


LIMEWALL = concrete(tint="#8A8475", one="#ABA695", two="#5C7269")


def lined(seed):
    def paint(co, n):
        x, y, z = co.T
        low = (z < FL + 4.4 + 0.03 * np.sin(x * 2)) * 1.0
        off = step(0.30, 0.42, soft(co, 0.5, seed, 4))
        return dict(one=np.clip(0.85 - 0.9 * off + 0.2 * soft(co, 0.4, seed + 2, 4), 0, 1), two=low * np.clip(0.95 - 1.1 * off, 0, 1), damp=np.clip(0.7 * np.exp(-np.clip(z - FL, 0, None) / 1.0) + 0.6 * runs(co, n), 0, 1), soot=0.25 * step(6, 10, z), broken=off * 0.8)

    return paint


peeled = lambda seed: lambda co, n: 0.02 * soft(co, 1.0, seed, 4) - 0.07 * step(0.32, 0.42, soft(co, 0.5, seed, 4)) * (np.abs(n[:, 1]) > 0.5)  # noqa: E731
rows_ = lambda holes: [(a, b, z_of(lo) if lo else FL - 0.4, z_of(hi)) for a, b, lo, hi in holes]  # noqa: E731
for i, (name, w, holes) in enumerate((("ShopLineF", W - 1.0, FRONT), ("ShopLineS", D - 1.9, SIDE), ("ShopLineB", W - 1.0, BACK))):
    part(name, LIMEWALL, lining(w, FL - 0.4, CE + 0.05, rows_(holes)), voxel=0.09, arris=0.05, tris=600, real=1100, texels=40, hidden={2: 0.05, 5: 0.1, 4: 0.1}, relief=peeled(840 + i), paint=lined(840 + i))
part("ShopCross", LIMEWALL, lining(W - 2.0, FL - 0.4, CE + 0.05, [(*GAP, FL - 0.4, FL + 7.2)], 0.6), voxel=0.09, arris=0.06, tris=600, real=1200, texels=40, hidden={5: 0.1, 4: 0.1}, relief=peeled(846), paint=lined(846))


def tile_joint(co):
    a, b = (np.abs((co[:, i] / 0.42) % 1 - 0.5) for i in (0, 1))
    return step(0.45, 0.475, np.maximum(a, b)) * (co[:, 1] < CROSS)


gone = lambda co: step(0.38, 0.44, soft(np.round(co / 0.42) * 0.42 * (1, 1, 0), 0.45, 851, 3)) * (co[:, 1] < CROSS)  # whole tiles  # noqa: E731
part("ShopFloor", concrete(tint="#7D7567", one="#8C6A55", two="#A39A85", coat3="#2B2926"), lambda bm, cell: box(bm, (-W / 2 + 0.5, -D / 2 + 0.3, FL - 0.5), (W / 2 - 0.5, D / 2 - 0.5, FL), 0.0, cell), voxel=None, cell=0.10, real=2600, texels=50, hidden={0: 0.02, 1: 0.02, 2: 0.05, 3: 0.02, 4: 0.02},
     relief=lambda co, n: (n[:, 2] > 0.5) * (0.02 * soft(co, 1.0, 5, 4) - 0.03 * tile_joint(co) - 0.07 * gone(co)),
     paint=lambda co, n: dict(one=(co[:, 1] < CROSS) * (1 - gone(co)) * (1 - tile_joint(co)), two=(co[:, 1] < CROSS) * (1 - gone(co)) * (1 - tile_joint(co)) * (((np.floor(co[:, 0] / 0.42) + np.floor(co[:, 1] / 0.42)) % 2) > 0.5), damp=0.3 + 0.4 * soft(co, 0.3, 4, 3), soot=np.clip(0.35 + 0.6 * soft(co, 0.3, 8, 4), 0, 1), three=0.25 + 0.6 * soft(co, 0.4, 11, 4)))
part("ShopCeil", concrete(tint="#87816F", one="#ABA695"), lambda bm, cell: box(bm, (-W / 2 + 0.5, -D / 2 + 0.5, CE), (W / 2 - 0.5, D / 2 - 0.5, CE + 0.3), 0.0, cell), voxel=None, cell=0.14, real=900, texels=26, hidden={5: 0.02, 0: 0.02, 1: 0.02, 2: 0.02, 3: 0.02},
     relief=lambda co, n: 0.02 * soft(co, 0.8, 5, 4) + (n[:, 2] < -0.5) * (0.10 * step(0.485, 0.495, np.abs((co[:, 1] / 4.29) % 1 - 0.5)) + 0.06 * step(0.35, 0.45, soft(co, 0.35, 861, 4))) * -1,
     paint=lambda co, n: dict(one=np.clip(0.9 - 1.1 * step(0.35, 0.45, soft(co, 0.35, 861, 4)), 0, 1), damp=np.clip(1.2 * np.exp(-((co[:, 0] - 6) ** 2 + (co[:, 1] + 7) ** 2) / 14), 0, 1), soot=0.25))

SHOPWOOD = wood(tint="#6B5A45", pale="#8A7A62", dark="#2C241B", paint="#5F726C")


def counter(bm, cell=None):
    """9 studs of counter, its front to -y: a kick, fielded ply panels, a worn top with a nosing; open shelves behind."""
    box(bm, (-4.4, -0.85, 0), (4.4, 0.9, 0.35))
    box(bm, (-4.5, -1.0, 0.35), (4.5, -0.85, 3.2))
    for x in (-4.5, -1.5, 1.5, 4.36):
        box(bm, (x, -0.95, 0.35), (x + 0.14, 1.0, 3.2))
    box(bm, (-4.4, -0.9, 1.7), (4.4, 0.95, 1.82))
    extrude(bm, [(-1.25, 3.24), (-1.18, 3.20), (1.10, 3.20), (1.15, 3.42), (-1.18, 3.42), (-1.27, 3.36)], -4.65, 4.65, "x")
    for i in range(4):
        x = -3.32 + 2.22 * i
        pts = lambda e, y, x=x: [(x - 0.96 + e, y, 0.6 + e), (x + 0.96 - e, y, 0.6 + e), (x + 0.96 - e, y, 2.95 - e), (x - 0.96 + e, y, 2.95 - e)]  # noqa: E731
        loft(bm, [pts(0, -0.99), pts(0.02, -1.09), pts(0.14, -1.09), pts(0.20, -1.03)])


carve("ShopCounter", SHOPWOOD, counter, 2600, voxel=0.035, arris=0.03, texels=62, hidden={4: 0.05}, cuts=[((-4.6, -1.2, 3.4), (0.3, 0.3, 0.2)), ((2.0, -1.05, 0.5), (0.5, 0.2, 0.25))], relief=R.GRAIN(870), paint=lambda co, n: dict(one=(co[:, 2] < 3.2) * (0.74 + 0.4 * soft(co, 0.9, 5, 3) - 0.5 * foot(co, 0.5)), two=0.35 + 0.4 * (n[:, 2] > 0.5), damp=0.4 * foot(co, 0.4), soot=0.25 * (n[:, 2] > 0.5)))


def vitrine(bm, cell):
    """The cold counter: enamelled base with a grating, steel top and end cheeks; its glass is a part of its own."""
    n = 8 if cell else 5
    box(bm, (-2.4, -1.1, 0.0), (2.4, 1.1, 0.4), 0.0, cell)
    box(bm, (-2.5, -1.25, 0.4), (2.5, 1.2, 1.9), 0.0, cell)
    for s in (-1, 1):
        x = s * 2.44
        extrude(bm, [(-1.25, 1.9), (1.2, 1.9), (1.2, 4.0), (-0.1, 4.0), (-1.2, 2.5)], min(x, x - s * 0.12), max(x, x - s * 0.12), "x", cell)
    box(bm, (-2.5, -0.15, 3.98), (2.5, 1.2, 4.10), 0.0, cell)
    box(bm, (-2.3, -0.9, 2.55), (2.3, 1.0, 2.62), 0.0, cell)
    for i in range(9):
        box(bm, (-1.9, -1.30, 0.62 + 0.11 * i), (0.2, -1.24, 0.68 + 0.11 * i), 0.0, cell)
    for x in (-2.44, 0, 2.44):
        tube(bm, [(x, -1.2, 2.5), (x, -0.12, 4.02)], 0.05, n)
    tube(bm, [(-2.44, -1.2, 2.5), (2.44, -1.2, 2.5)], 0.05, n)


part("ShopVitrine", steel(paint="#A9A698", base="#4E3528", grain=1.2), vitrine, voxel=None, cell=0.09, real=1300, texels=60, paint=lambda co, n: dict(one=0.86 + 0.28 * soft(co, 0.9, 5, 4) - 0.55 * foot(co, 0.5), rust=np.clip(0.4 * foot(co, 0.8) + 0.3 * runs(co, n), 0, 1), soot=0.3, damp=0.2))
part("ShopVitrineGlass", S.GLASS, lambda bm, cell: [extrude(bm, [(y, z) for y, z in ((-1.18, 2.56), (-0.16, 3.98), (-0.13, 3.96), (-1.15, 2.54))], a, b, "x") for a, b in ((-2.36, -0.06),)] + [extrude(bm, [(-1.18, 2.56), (-0.78, 3.12), (-0.75, 3.10), (-1.15, 2.54)], 0.06, 1.5, "x")], voxel=None, cell=0.4, texels=30, flat=True)


def shelving(bm, cell=None):
    """Shelves for bread and tins, the lower two aslant; a back of thin boards."""
    for x in (-3.0, 0.0, 2.86):
        box(bm, (x, -1.2, 0), (x + 0.14, 0, 7.4))
    box(bm, (-3.0, -0.08, 0.3), (3.0, 0.0, 7.4))
    for z in (4.6, 5.9, 7.3):
        box(bm, (-3.0, -1.2, z), (3.0, 0, z + 0.12))
    for z in (0.9, 2.6):
        extrude(bm, [(-1.35, z), (-0.05, z + 0.55), (-0.05, z + 0.67), (-1.35, z + 0.12)], -3.0, 3.0, "x")
        box(bm, (-3.0, -1.42, z), (3.0, -1.32, z + 0.34))


carve("ShopShelves", SHOPWOOD, shelving, 1500, voxel=0.040, arris=0.022, texels=50, hidden={3: 0.05}, relief=R.GRAIN(872), paint=lambda co, n: dict(one=0.6 + 0.4 * soft(co, 0.9, 7, 3), two=0.4, soot=np.clip(0.35 * np.clip(n[:, 2], 0, 1), 0, 1), damp=0.4 * foot(co, 0.4)))


def bottle(bm, cell, x, y, z, r=0.16, h=0.95, lying=None):
    n = 16 if cell else 8
    profile = [(0, 0), (r, 0.0), (r, h * 0.55), (r * 0.75, h * 0.68), (r * 0.36, h * 0.78), (r * 0.36, h * 0.97), (r * 0.44, h * 0.97), (r * 0.44, h), (0, h)]
    before = len(bm.verts)
    lathe(bm, profile, n)
    bm.verts.ensure_lookup_table()
    m = L.Matrix.Translation((x, y, z + (r if lying is not None else 0))) @ (L.Matrix.Rotation(lying, 4, "Z") @ L.Matrix.Rotation(math.pi / 2, 4, "X") if lying is not None else L.Matrix.Identity(4))
    for v in bm.verts[before:]:
        v.co = m @ v.co


STAND = [(-2.4, 0.0), (-2.0, 0.12), (-1.66, -0.05), (-0.7, 0.1), (0.9, 0.02), (1.3, 0.14), (2.2, -0.06)]
part("ShopBottles", plain("#4B5644", 0.16, 0.5), several(*[lambda bm, cell, x=x, y=y, i=i: bottle(bm, cell, x, y, 0, 0.16 + 0.03 * (i % 2), 0.95 + 0.12 * (i % 3)) for i, (x, y) in enumerate(STAND)], lambda bm, cell: bottle(bm, cell, 0.0, 0.3, 0, lying=1.1)), voxel=None, cell=0.03, texels=70, real=1100, paint=R.dusty)
TINS = [(-2.5, 0.0, 0), (-2.05, 0.1, 0), (-2.3, 0.05, 0.42), (-1.2, 0.0, 0), (0.6, 0.1, 0), (1.05, 0.0, 0), (1.5, 0.12, 0), (1.25, 0.05, 0.42), (2.4, 0.0, 0)]
part("ShopTins", steel(paint="#8C8674", base="#5A3D2B", grain=1.0), lambda bm, cell: [lathe(bm, [(0, z), (0.2, z), (0.215, z + 0.02), (0.2, z + 0.05), (0.2, z + 0.36), (0.215, z + 0.39), (0.2, z + 0.41), (0.17, z + 0.39), (0, z + 0.39)], 18 if cell else 10, at=(x, y, 0)) for x, y, z in TINS], voxel=None, cell=0.04, texels=70, real=900, paint=lambda co, n: dict(one=0.35 + 0.6 * soft(np.round(co * (2.2, 0, 2.4)), 0.9, 3, 1), rust=0.5, soot=0.3))


def scales(bm, cell):
    """The shop's dial scales: a cast body, a fan of a dial, two pans."""
    n = 24 if cell else 14
    loft(bm, [[(x * w, y * d, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, d, z in ((1.15, 0.55, 0.1), (1.15, 0.55, 0.3), (0.95, 0.42, 0.5), (0.45, 0.25, 0.62))])
    for x in (-0.95, 0.95):
        for y in (-0.42, 0.42):
            lathe(bm, [(0, 0), (0.09, 0), (0.09, 0.12), (0, 0.12)], 10, at=(x, y, 0))
    fan = [(0.0, 0.55), *[(0.0 + 1.0 * math.cos(t), 1.05 + 1.0 * math.sin(t)) for t in np.linspace(math.radians(35), math.radians(145), 15 if cell else 9)]]
    extrude(bm, fan, -0.10, 0.10, "y", cell)
    extrude(bm, [(x * 0.9, 1.05 + (z - 1.05) * 0.9 + 0.02) for x, z in fan], -0.13, -0.10, "y", cell)
    for x, r in ((-0.82, 0.50), (0.82, 0.56)):
        lathe(bm, [(0, 0.5), (0.07, 0.5), (0.07, 0.74), (r * 0.6, 0.76), (r, 0.86), (r, 0.90), (r * 0.62, 0.81), (0, 0.80)], n, at=(x, 0, 0))


part("ShopScales", steel(paint="#7E8A86", base="#54473B", grain=0.8), scales, voxel=None, cell=0.03, texels=110, real=1300, paint=lambda co, n: dict(one=0.82 + 0.3 * soft(co, 1.6, 4, 4), rust=0.25, soot=0.3))


def abacus(bm, cell):
    n = 12 if cell else 6
    for lo, hi in (((-0.95, -0.62, 0), (0.95, -0.52, 0.18)), ((-0.95, 0.52, 0), (0.95, 0.62, 0.18)), ((-0.95, -0.62, 0), (-0.85, 0.62, 0.18)), ((0.85, -0.62, 0), (0.95, 0.62, 0.18))):
        box(bm, lo, hi, 0.0, cell)
    rng = np.random.default_rng(5)
    for i, y in enumerate(np.linspace(-0.42, 0.42, 8)):
        tube(bm, [(-0.9, y, 0.10), (0.9, y, 0.10)], 0.012, 5)
        left = rng.integers(0, 8)
        for j in range(4 if i == 2 else 10):
            x = -0.78 + 0.075 * j if j < left else 0.78 - 0.075 * ((4 if i == 2 else 10) - 1 - j)
            before = len(bm.verts)
            lathe(bm, [(0, -0.032), (0.045, -0.02), (0.055, 0), (0.045, 0.02), (0, 0.032)], n)
            bm.verts.ensure_lookup_table()
            for v in bm.verts[before:]:
                v.co = L.Vector((x + v.co.z, y + v.co.y, 0.10 + v.co.x))


part("ShopAbacus", wood(**R.OAK), abacus, voxel=None, cell=0.03, texels=110, real=2200, paint=R.dusty)
PRICES = [("ЦЕНЫ", 1.05, 0.52, 0.40)]
for i, (what, was) in enumerate((("ХЛЕБ", ("8", "20", "55")), ("СОЛЬ", ("3", "12", "30")), ("КРУПА", ("14", "40", "НЕТ")), ("СПИЧКИ", ("1", "9", "25")), ("ВОДКА", ("30", "90", "НЕТ")))):
    y = 1.05 + 0.52 * i
    PRICES.append((what, 0.14, y, 0.28))
    for j, price in enumerate(was):  # each week's price struck out and a higher one written after it
        PRICES.append((price, 1.55 + 0.58 * j, y + 0.03 * (j % 2), 0.27))
        if j < 2:
            PRICES.append(("—" * 2, 1.45 + 0.58 * j, y - 0.0, 0.26))
part("ShopPrices", lambda n, s: L.steel(n, s, paint="#3C4743", ink="#C9C4B4", grain=0.5, picture=(picture(n, PRICES, 3.3, 3.5), (-1.65, -1.75), (1.65, 1.75))), lambda bm, cell: box(bm, (-1.65, -0.05, -1.75), (1.65, 0.0, 1.75), 0.0, cell), voxel=None, cell=0.05, texels=110, hidden={3: 0.05},
     paint=lambda co, n: dict(one=0.96 + 0.12 * soft(co, 1.2, 3, 3), four=1.0 * (n[:, 1] < -0.5), soot=0.2 + 0.25 * soft(co, 0.8, 6, 3)))
part("ShopPricesFrame", wood(**R.OAK), slats(((-1.85, -0.14, 1.72), (1.85, 0.0, 1.92)), ((-1.85, -0.14, -1.92), (1.85, 0.0, -1.72)), ((-1.85, -0.14, -1.92), (-1.62, 0.0, 1.92)), ((1.62, -0.14, -1.92), (1.85, 0.0, 1.92))), voxel=0.03, arris=0.03, real=260, texels=60, paint=R.dusty)


def sack(seed, tall):
    """A sack that has slumped, its neck tied or its side split."""

    def base(bm, cell=None):
        rng = np.random.default_rng(seed)
        rows = []
        for z, r in ((0.0, 0.82), (0.12, 1.02), (0.5, 1.10), (tall * 0.55, 1.0), (tall * 0.8, 0.78), (tall * 0.95, 0.35), (tall, 0.22), (tall + 0.25, 0.36), (tall + 0.3, 0.05)):
            t = np.linspace(0, math.tau, 26, endpoint=False)
            wob = 1 + 0.05 * np.sin(t * 3 + seed) + 0.04 * np.sin(t * 5 + z * 2 + rng.uniform(0, 1))
            rows.append([(r * w * math.cos(a) * 1.05 + 0.10 * z, r * w * math.sin(a) * 0.72, z) for a, w in zip(t, wob)])
        loft(bm, rows)

    return base


SACK = R.cloth("#8B7D63", "#A79A80", dust=0.5, weave=18)
for i, tall in enumerate((2.0, 1.5)):
    carve(f"ShopSack{i + 1}", SACK, sack(880 + i, tall), 900, voxel=0.045, arris=0.02, texels=56, hidden={4: 0.05}, relief=lambda co, n, i=i: 0.05 * np.sin(6 * np.arctan2(co[:, 1], co[:, 0]) + 2 * co[:, 2] + i) * step(0.6, 1.6, co[:, 2]) + 0.03 * soft(co, 1.6, 7 + i, 3), paint=lambda co, n: dict(one=0.4 + 0.4 * soft(co, 0.7, 4, 3), damp=0.5 * foot(co, 0.4), soot=0.25))

# --- The shop put together ---------------------------------------------------------------------------------------------------


def four_walls(k, front, side, back, z, sink=0.0):
    k.add(front, (0, -D / 2 + sink, z)).add(back, (0, D / 2 - sink, z), (0, 0, 180))
    return k.add(side, (W / 2 - sink, 0, z), (0, 0, 90)).add(side, (-W / 2 + sink, 0, z), (0, 0, -90))


def shop_bricks(atlas):
    yield L.Piece("Shop_Front_01", atlas).add("ShopFront", (0, -D / 2, PL))
    yield L.Piece("Shop_Right_01", atlas).add("ShopSide", (W / 2, 0, PL), (0, 0, 90))
    yield L.Piece("Shop_Left_01", atlas).add("ShopSide", (-W / 2, 0, PL), (0, 0, -90))
    yield L.Piece("Shop_Back_01", atlas).add("ShopBack", (0, D / 2, PL), (0, 0, 180))


def shop_base(atlas):
    k = four_walls(L.Piece("Shop_Base_01", atlas), "ShopPlinthF", "ShopPlinthS", "ShopPlinthB", 0)
    k.add("ShopSteps", (0, -D / 2, 0))
    back = -sum(BACK[0][:2]) / 2  # the same steps, narrower, at the back door
    k.add("ShopSteps", (back + sum(DOORWAY) / 2, D / 2, 0), (0, 0, 180), bend=lambda co: np.stack([back + (co[:, 0] - back) * 0.62, co[:, 1], co[:, 2]], axis=1))
    yield k


def shop_roof(atlas):
    k = L.Piece("Shop_Roof_01", atlas)
    k.add("ShopRoof1", (0, 0, PEAK)).add("ShopRoof2", (0, 0, PEAK), (0, 0, 180)).add("ShopRidge", (0, 0, PEAK))
    down = np.array((math.cos(SLOPE), 0, -math.sin(SLOPE)))
    for y, turn in ((-FAR + 0.05, 1), (FAR - 0.05, -1)):
        for s in (-1, 1):
            a, b = np.array((0, y, PEAK - 0.46)), np.array((0, y, PEAK - 0.46)) + down * (s, 1, 1) * long_
            stretched(k, "ShopBarge", *((a, b) if s * turn > 0 else (b, a)))
    for s in (-1, 1):
        k.add("ShopSoffit", (s * (W / 2 + 0.60), 0, PEAK - (W / 2 + 0.6) * math.tan(SLOPE) - 0.36), (s * math.degrees(SLOPE), 0, 90))
    k.add("SChimney", (6.4, 9.0, PEAK - 6.4 * math.tan(SLOPE) - 1.5)).add("SChimneyCap", (6.4, 9.0, PEAK - 6.4 * math.tan(SLOPE) - 1.5 + 24 * COURSE))
    yield k


def shop_trim(atlas):
    k = L.Piece("Shop_Trim_01", atlas).add("ShopFrame", (0, -D / 2, z_of(SILL)))
    for i, x in enumerate(SHOPWIN):
        k.add("SCasement", (x, -D / 2 + 0.30, z_of(SILL) + 0.12))
        if i == 1:
            k.add("ShopGlass", (x, -D / 2 + 0.30, z_of(SILL) + 0.3))
        else:
            k.add("SPane1" if i == 0 else "SPane2", (x, -D / 2 + 0.30, z_of(SILL) + 0.3))
    for z, lean, x in ((5.0, 3, 9.2), (6.3, -4, 9.25), (7.4, 2, 9.15), (5.8, -6, 5.4)):  # boarded from inside
        k.add("ShopRough", (x, -D / 2 + 1.02, z), (90, lean, 0))
    mid = sum(DOORWAY) / 2
    k.add("ShopDoorFrame", (mid, -D / 2, PL)).add("ShopHood", (mid, -D / 2, 9.35)).add("ShopHours", (DOORWAY[1] + 1.05, -D / 2 - 0.02, 5.7), (0, 2, 0))
    k.add("ShopLeaf", (DOORWAY[0] + 0.14, -D / 2 + 0.12, PL + 0.06))  # one leaf shut
    k.add("ShopLeaf", (DOORWAY[1] - 0.14, -D / 2 + 0.10, PL + 0.06), (0, 0, 74))  # the other left open
    k.add("ShopSignBoard", (2.4, -D / 2 - 0.10, 11.6), (0, 0.6, 0)).add("ShopSignText", (2.4, -D / 2 - 0.18, 11.14), (0, 0.6, 0))
    yield k
    k = L.Piece("Shop_Trim_02", atlas)  # the side windows and the back door
    for s in (-1, 1):
        for u in NARROW:
            at = (s * W / 2, u - D / 2, z_of(SILL))
            k.add("ShopSash", (at[0] - s * 0.24, at[1], at[2]), (0, 0, 90 * s)).add("ShopDim", (at[0] - s * 0.24, at[1], at[2]), (0, 0, 90 * s)).add("ShopGrille", (at[0] + s * 0.02, at[1], at[2]), (0, 0, 90 * s))
    b0, b1 = -BACK[0][1], -BACK[0][0]
    k.add("ShopDoorFrame", ((b0 + b1) / 2, D / 2, PL), (0, 0, 180), bend=lambda co: np.stack([(b0 + b1) / 2 + (co[:, 0] - (b0 + b1) / 2) * 4.0 / 5.2, co[:, 1], co[:, 2]], axis=1))
    for x, turn in ((b1 - 0.12, 180), ):
        k.add("ShopLeaf", (x, D / 2 - 0.12, PL + 0.06), (0, 0, turn), bend=lambda co: np.stack([b1 - 0.12 + (co[:, 0] - (b1 - 0.12)) * 1.88 / 2.40, co[:, 1], co[:, 2]], axis=1))
        k.add("ShopLeaf", (b0 + 1.99, D / 2 - 0.12, PL + 0.06), (0, 0, turn), bend=lambda co: np.stack([b0 + 1.99 + (co[:, 0] - (b0 + 1.99)) * 1.86 / 2.40, co[:, 1], co[:, 2]], axis=1))
    yield k


def shop_inside(atlas):
    k = four_walls(L.Piece("Shop_Inside_01", atlas), "ShopLineF", "ShopLineS", "ShopLineB", 0, 0.43)
    yield k.add("ShopCross", (0, CROSS, 0)).add("ShopFloor").add("ShopCeil")
    k = L.Piece("Shop_Counter_01", atlas).add("ShopCounter", (-1.2, -3.4, FL)).add("ShopVitrine", (6.1, -3.4, FL)).add("ShopVitrineGlass", (6.1, -3.4, FL))
    top = FL + 3.42
    k.add("ShopScales", (-0.2, -3.2, top), (0, 0, 172)).add("ShopAbacus", (-2.6, -3.5, top), (0, 0, 12)).add("ShopBottles", (0.9, -3.0, top), (0, 0, 4), bend=lambda co: np.stack([0.9 + (co[:, 0] - 0.9) * 0.55, co[:, 1], co[:, 2]], axis=1))
    k.add("ShopTins", (5.9, -3.2, FL + 2.62), (0, 0, 3), bend=lambda co: np.stack([5.9 + (co[:, 0] - 5.9) * 0.7, co[:, 1], co[:, 2]], axis=1))
    yield k
    k = L.Piece("Shop_Shelves_01", atlas)
    for x, turn in ((-7.8, 0), (-1.5, 0)):
        k.add("ShopShelves", (x, CROSS - 0.02, FL), (0, 0, turn))
    k.add("ShopBottles", (-7.8, CROSS - 0.62, FL + 6.02)).add("ShopTins", (-1.5, CROSS - 0.62, FL + 4.72), (0, 0, 2)).add("ShopTins", (-7.9, CROSS - 0.62, FL + 4.72), (0, 0, 180)).add("ShopBottles", (-1.3, CROSS - 0.62, FL + 7.42), (0, 0, 180))
    k.add("ShopPrices", (3.0, CROSS - 0.06, FL + 5.6), (0, -1.5, 0)).add("ShopPricesFrame", (3.0, CROSS - 0.02, FL + 5.6), (0, -1.5, 0))
    # the store: one rack pulled over, what the scavengers slit and left
    k.add("ShopShelves", (-3.4, 12.7, FL + 1.38), (0, -90, 0)).add("ShopShelves", (0.5, D / 2 - 0.98, FL))
    k.add("ShopTins", (0.6, D / 2 - 1.6, FL + 5.98 + 0.04)).add("ShopSack1", (8.8, 12.0, FL), (0, 0, 20)).add("ShopSack2", (10.0, 9.8, FL), (0, 0, 75)).add("ShopSack2", (7.0, 12.6, FL), (0, 0, 160)).add("ShopBottles", (9.8, 6.4, FL), (0, 0, 80))
    yield k


def shop_stop(bm, cell=None):
    """What feet and bullets meet: walls with their holes, a cross in each window, the floor, steps, roof and counter."""
    def run(along, at, flip, holes, deep=0.95):
        """a wall through `at` on the other axis, its body on the side of `flip`"""
        lo, hi = -along / 2, along / 2
        cuts = sorted(holes)
        spans = [(a, b) for a, b in zip([lo, *[h[1] for h in cuts]], [*[h[0] for h in cuts], hi])]
        for a, b in spans:
            yield (a, b, 0.0, z_of(ROWS))
        for a, b, z0, z1 in cuts:
            yield (a, b, 0.0, z0)
            yield (a, b, z1, z_of(ROWS))

    def put(row, axis, y0, y1):
        a, b, z0, z1 = row
        if z1 - z0 > 0.02:
            box(bm, (a, y0, z0) if axis == "x" else (y0, a, z0), (b, y1, z1) if axis == "x" else (y1, b, z1))

    zs = lambda holes, s=1: [(min(s * a, s * b), max(s * a, s * b), z_of(lo) if lo else FL, z_of(hi)) for a, b, lo, hi in holes]  # noqa: E731
    for holes, along, axis, y0, y1 in ((zs(FRONT), W, "x", -D / 2, -D / 2 + 0.95), (zs(BACK, -1), W, "x", D / 2 - 0.95, D / 2), (zs(SIDE), D, "y", W / 2 - 0.95, W / 2), (zs(SIDE), D, "y", -W / 2, -W / 2 + 0.95)):
        for row in run(along, 0, 1, holes):
            put(row, axis, y0, y1)
        for a, b, z0, z1 in holes:
            if z0 > FL + 0.1:  # sashes: a shot goes through, nobody does
                m = (y0 + y1) / 2
                put(((a + b) / 2 - 0.08, (a + b) / 2 + 0.08, z0, z1), axis, m - 0.08, m + 0.08)
                put((a, b, (z0 + z1) / 2 - 0.08, (z0 + z1) / 2 + 0.08), axis, m - 0.08, m + 0.08)
    for row in ((-W / 2 + 0.9, GAP[0], FL - 0.4, CE), (GAP[1], W / 2 - 0.9, FL - 0.4, CE), (*GAP, FL + 7.2, CE)):
        put(row, "x", CROSS, CROSS + 0.6)
    box(bm, (-W / 2 + 0.1, -D / 2 + 0.05, 0.0), (W / 2 - 0.1, D / 2 - 0.05, FL))
    box(bm, (-W / 2 + 0.1, -D / 2 + 0.1, CE), (W / 2 - 0.1, D / 2 - 0.1, CE + 0.3))
    box(bm, (-9.2, -D / 2 - 3.6, -1.0), (-0.8, -D / 2 + 0.2, 1.36))
    box(bm, (-9.2, -D / 2 - 4.9, -1.0), (-0.8, -D / 2 - 3.4, 0.68))
    box(bm, (1.4, D / 2 - 0.2, -1.0), (6.6, D / 2 + 3.6, 1.36))
    box(bm, (1.4, D / 2 + 3.4, -1.0), (6.6, D / 2 + 4.9, 0.68))
    box(bm, (DOORWAY[0], -D / 2 + 0.1, FL), (DOORWAY[0] + 2.55, -D / 2 + 0.25, PL + 7.3))  # the leaf that is shut
    box(bm, (-BACK[0][1], D / 2 - 0.3, FL), (-BACK[0][0], D / 2 - 0.1, PL + 7.3))
    for s in (-1, 1):  # the roof, a slab to each slope
        q = [(0.0, PEAK), (s * OUT, PEAK - OUT * math.tan(SLOPE)), (s * OUT, PEAK - OUT * math.tan(SLOPE) - 0.4), (0.0, PEAK - 0.4)]
        extrude(bm, q if s < 0 else q[::-1], -FAR, FAR, "y")
    box(bm, (-5.85, -4.6, FL), (3.45, -2.3, FL + 3.4))
    box(bm, (3.6, -4.6, FL), (8.6, -2.2, FL + 4.1))
    for x in (-7.8, -1.5):
        box(bm, (x - 3.0, CROSS - 1.3, FL), (x + 3.0, CROSS, FL + 7.4))
    box(bm, (-2.5, D / 2 - 2.3, FL), (3.5, D / 2 - 0.9, FL + 7.4))
    box(bm, (-10.9, 11.2, FL), (-3.4, 14.1, FL + 1.4))


part("ShopStop", plain("#7A766C", 0.9, 0.2), shop_stop, voxel=None, cell=None, texels=2)
BRICKED = ["ShopFront", "ShopSide", "ShopBack"]
OUTSIDE = ["ShopPlinthF", "ShopPlinthS", "ShopPlinthB", "ShopSteps", "ShopRoof1", "ShopRoof2", "ShopRidge", "ShopBarge", "ShopSoffit", "SChimney", "SChimneyCap"]
TRIM = ["ShopFrame", "ShopGlass", "ShopRough", "ShopGrille", "ShopSash", "ShopDim", "ShopHood", "ShopDoorFrame", "ShopLeaf", "ShopSignBoard", "ShopSignText", "ShopHours", "SCasement", "SPane1", "SPane2"]
INSIDE = ["ShopLineF", "ShopLineS", "ShopLineB", "ShopCross", "ShopFloor", "ShopCeil", "ShopCounter", "ShopVitrine", "ShopVitrineGlass", "ShopShelves", "ShopBottles", "ShopTins", "ShopScales", "ShopAbacus", "ShopPrices", "ShopPricesFrame", "ShopSack1", "ShopSack2"]
group("Shop_Brick", BRICKED, shop_bricks)
group("Shop_Base", OUTSIDE[:4], shop_base)
group("Shop_Roof", OUTSIDE[4:], shop_roof)
group("Shop_Trim", TRIM, shop_trim)
group("Shop_In", INSIDE, shop_inside)
group("Shop_Stop", ["ShopStop"], lambda atlas: iter([L.Piece("Shop_Stop_01", atlas).add("ShopStop")]))

# --- The burned house: logs ----------------------------------------------------------------------------------------------------

BW, BD = 22.0, 32.0
CHARLOG = wood(tint="#2D2926", pale="#77736A", dark="#100E0D")
FLOOR, BASE, LOG, COUNT = S.FLOOR, S.BASE, S.COURSE, S.COUNT


def scales(co, seed, grain=0.46, across=0.42):
    """How deep a crack is at each spot, 0 to 1, and a number of its own for every scale between them."""
    a = np.arctan2(co[:, 2], co[:, 1])
    bent = 0.30 * soft(co, 1.3, seed, 3) + 0.10 * soft(co, 7.0, seed + 1, 2)
    v = a / across + 0.22 * soft(co, 1.0, seed + 3, 3) + 0.07 * soft(co, 8.0, seed + 4, 2)
    row = np.floor(v)
    own = np.abs(np.sin(row * 12.99 + seed) * 43758.5) % 1
    size = grain * (0.7 + 0.9 * own)  # no two strips crack at the same pitch
    u = co[:, 0] / size + own * 7 + bent
    other = np.abs(np.sin(np.floor(u) * 78.23 + row * 37.7 + seed) * 43758.5) % 1
    du, dv = 0.5 - np.abs(u % 1 - 0.5), 0.5 - np.abs(v % 1 - 0.5)
    main = np.maximum(step(0.13, 0.02, du * size / 0.42), 0.8 * step(0.12, 0.02, dv))
    half = step(0.10, 0.02, np.abs(u % 1 - 0.35 - 0.3 * other) * size / 0.42) * (other > 0.45) * 0.55  # and some split again
    return np.maximum(main, half), other, np.minimum(du * 2, dv * 2)


def crazed(co, n, r, seed):
    """Charcoal's scales: deep cracks across the grain, finer ones along it, each scale domed; an end checks from its heart."""
    crack, other, dome = scales(co, seed)
    side = -0.075 * crack + 0.028 * np.sqrt(np.clip(dome, 0, 1)) + 0.03 * (other - 0.5) + 0.006 * soft(co, 14, seed, 2)
    a, out = np.arctan2(co[:, 2], co[:, 1]), np.hypot(co[:, 1], co[:, 2])
    turn = a / 1.05 + 0.55 * np.sin(2 * a + seed) + 0.5 * soft(co, 2.6, seed + 6, 3)
    own = np.abs(np.sin(np.floor(turn) * 41.3 + seed) * 43758.5) % 1  # some run from the heart to the bark, others stop short
    spokes = np.abs(turn % 1 - 0.5) * 1.05
    end = -0.07 * step(0.09, 0.01, spokes * out / 0.4) * step(0.03, 0.12, out) * step(0.20 + 0.45 * own, 0.10 + 0.40 * own, out) + 0.006 * np.sin(out * 85 + 3 * soft(co, 3, seed, 2)) + 0.03 * soft(co, 4, seed + 7, 3)
    return np.where(np.abs(n[:, 0]) < 0.7, side, end)


def eaten(long, seed, both=False):
    """What the fire took: hollows along the top, and the far end drawn out to a point."""

    def warp(co):
        x = co[:, 0]
        end = step(0.16, 0.50, x / long) if not both else np.maximum(step(0.10, 0.50, x / long), step(-0.10, -0.50, x / long))
        thin = 1 - 0.62 * end * (0.8 + 0.5 * np.clip(soft(co * (1, 0, 0), 0.6, seed, 3), -0.5, 0.5)) - 0.10 * np.clip(soft(co * (1, 0, 0), 0.35, seed + 5, 3), 0, 1)
        return np.stack([x, co[:, 1] * thin, co[:, 2] * thin - 0.12 * end], axis=1)

    return warp


def char_paint(seed):
    def paint(co, n):
        crack, other, _ = scales(co, seed)
        ash = 0.45 * step(0.25, 0.6, soft(co, 0.7, seed, 4) + 0.35 * np.clip(n[:, 2], 0, 1))
        return dict(two=np.clip((0.06 + 0.30 * other + ash) * (1 - 0.9 * crack), 0, 1), damp=np.clip(0.15 + 0.6 * crack, 0, 1), broken=0.0)

    return paint


CHARS = {}
for name, long, r, real, both in (("BLogA", 22, 0.50, 1100, False), ("BLogB", 22, 0.48, 1100, False), ("BLogC", 11, 0.49, 620, False), ("BLogD", 11, 0.47, 620, True), ("BLogE", 5, 0.49, 320, False), ("BLogF", 5, 0.47, 320, True)):
    seed = 900 + len(CHARS)
    CHARS[name] = (long, both)
    part(name, CHARLOG, S.log(long, r, r * 0.95, seed, hewn=False, knots=1, slabs=1), voxel=None, cell=0.032, arris=0.0, texels=85, real=real, warp=eaten(long, seed, both), relief=lambda co, n, r=r, seed=seed: crazed(co, n, r, seed), paint=char_paint(seed))
for i in range(2):
    part(f"BPole{i + 1}", CHARLOG, S.log(17, 0.27, 0.19, 920 + i, hewn=False, knots=3, slabs=0), voxel=None, cell=0.05, arris=0.0, texels=44, real=520, warp=eaten(17, 920 + i), relief=lambda co, n, i=i: 0.6 * crazed(co, n, 0.25, 920 + i), paint=char_paint(920 + i))
part("BStub", CHARLOG, S.log(1.5, 0.48, 0.40, 930, hewn=False, knots=0, slabs=0), voxel=None, cell=0.03, arris=0.06, texels=85, real=220, relief=lambda co, n: crazed(co, n, 0.45, 930), paint=char_paint(930))


def scorched_frame(bm, cell=None):
    w, h = 1.75, S.WIN_H / 2 + 0.1
    for s in (-1, 1):
        box(bm, (min(s * w, s * (w - 0.45)), -0.62, -h), (max(s * w, s * (w - 0.45)), 0.42, h + (0.1 if s < 0 else -0.5)))
    box(bm, (-w - 0.1, -0.70, -h - 0.35), (w + 0.1, 0.45, -h + 0.02))
    box(bm, (-w - 0.05, -0.62, h - 0.05), (w * 0.35, 0.42, h + 0.28))


FLATCHAR = lambda seed: lambda co, n: -0.04 * step(0.40, 0.49, np.maximum(np.abs((co[:, 0] / 0.42 + 0.3 * soft(co, 1, seed, 2)) % 1 - 0.5), np.abs((co[:, 2] / 0.42 + 0.3 * soft(co, 1, seed + 1, 2)) % 1 - 0.5))) + 0.02 * soft(co, 2, seed, 3)  # noqa: E731
carve("BFrame", CHARLOG, scorched_frame, 700, voxel=0.035, arris=0.06, texels=80, relief=FLATCHAR(935), paint=char_paint(935))

STANDS = {  # how many courses are left, along each wall
    "Front": [(0, 9.3), (2.5, 8.6), (5, 6.2), (9, 4.4), (14, 3.4), (18, 1.6), (22, 1.3)],
    "Right": [(0, 1.3), (6, 2.6), (11, 2.2), (14, 0.0), (19.5, 0.0), (21, 1.7), (25, 3.0), (29, 5.0), (32, 6.6)],
    "Back": [(0, 6.6), (5, 7.4), (10, 10.2), (15, 12.6), (18, 14), (22, 14)],
    "Left": [(0, 14), (5, 13.2), (11, 11.4), (15, 11.6), (20, 11.2), (22, 7.8), (27, 8.6), (32, 9.3)],
}


def burned_walls(atlas):
    rng = np.random.default_rng(77)
    x, y0, y1 = BW / 2, -BD / 2, BD / 2
    walls = {"Front": ((-x, y0), (x, y0), 0), "Right": ((x, y0), (x, y1), 1), "Back": ((x, y1), (-x, y1), 0), "Left": ((-x, y1), (-x, y0), 1)}
    wz = (S.WIN_Z, S.WIN_Z + S.WIN_H)
    windows = {"Left": [25.8, 17.4], "Front": [x + u for u in B.windows_front(BW)], "Right": [6.2, 14.6]}
    for names, part_, rows in ((("Front", "Right"), 1, range(COUNT)), (("Back",), 1, range(6)), (("Back",), 2, range(6, COUNT)), (("Left",), 1, range(6)), (("Left",), 2, range(6, COUNT))):
        k = L.Piece(f"Burned_{names[0]}_0{part_}", atlas)
        for name in names:
            p, q, half = walls[name]
            p, q = np.array(p, float), np.array(q, float)
            long = np.linalg.norm(q - p)
            way = (q - p) / long
            yaw = math.degrees(math.atan2(way[1], way[0]))
            us = np.arange(0, long + 0.01, 0.25)
            stands = np.interp(us, *zip(*STANDS[name]))
            for i in rows:
                z = BASE + LOG * (i + 0.5 + 0.5 * half)
                keep = stands + 0.35 * np.sin(us * 1.7 + i * 2.1) > i + 0.4
                for c in windows.get(name, ()):
                    if wz[0] - 0.15 < z < wz[1] + 0.15:
                        keep &= np.abs(us - c) > 1.55
                if name == "Right" and FLOOR < z < FLOOR + S.DOOR_H:
                    keep &= np.abs(us - 26.75) > 1.75
                tips = set()
                edges = np.flatnonzero(np.diff(np.concatenate([[0], keep.astype(int), [0]])))
                for a, b in edges.reshape(-1, 2):
                    a, b = us[a], us[b - 1]
                    whole = lambda u, z=z, name=name: u < 0.3 or u > long - 0.3 or any(abs(abs(u - c) - 1.6) < 0.35 for c in windows.get(name, ()) if wz[0] - 0.15 < z < wz[1] + 0.15)  # noqa: E731, B023
                    if b - a < (1.1 if whole(a) or whole(b) else 4.5):  # nothing would hold a short end up there
                        continue
                    tips |= {end for end, near in ((0, a < 0.3), (1, b > long - 0.3)) if near}
                    both = not whole(a) and not whole(b)
                    name_ = min((n for n, (_, two) in CHARS.items() if two == both), key=lambda n: abs(math.log(CHARS[n][0] / (b - a))) + 0.02 * rng.random())
                    pa, pb = (*(p + way * a), z), (*(p + way * b), z)
                    if whole(b) and not whole(a):
                        pa, pb = pb, pa
                    stretched(k, name_, pa, pb, rng.uniform(0, 360))
                for u, turn in ((0, yaw + 180), (long, yaw)):
                    if (0 if u == 0 else 1) in tips:
                        k.add("BStub", (*(p + way * (u + (0.6 if u else -0.6))), z), (rng.uniform(0, 360), 0, turn))
            for c in windows.get(name, ()):
                if name == "Left" and part_ == 1:
                    k.add("BFrame", (*(p + way * c), S.WIN_Z + S.WIN_H / 2), (0, 0, yaw))
        yield k


# --- The burned house: the stove, what fell, what is left of the floor -----------------------------------------------------------


def smoked(co, n):
    x, y, z = co.T
    out = R.stove_paint(co, n)
    bare = np.maximum(R.lost_lime(co, n), step(0.05, 0.25, soft(co, 0.35, 41, 4)) * (np.abs(n[:, 2]) < 0.6))
    out.update(one=0.85 - 0.8 * bare, two=bare * R.joint(co, n), soot=np.clip(0.42 + 0.7 * soft(co, 0.4, 44, 4) + 0.35 * step(4, 8, z) + 0.3 * out["soot"], 0, 1), damp=0.5 * runs(co, n) + 0.4 * foot(co, 0.6))
    return out


carve("BStove", R.lime(tint="#9C978A", under="#6F4A3C", dark="#33261F"), lambda bm, cell: R.stove(bm), 11000, voxel=0.045, arris=0.05, texels=56, hidden={4: 0.05}, cuts=[((-4.0, -6.4, 5.3), (0.9, 0.9, 0.7)), ((4.0, -6.4, 4.7), (1.3, 0.8, 0.7)), ((4.0, -1.0, 4.8), (0.8, 1.0, 0.5)), ((-4.0, -6.4, 0.9), (0.6, 0.6, 0.7))],
      relief=lambda co, n: 0.07 * soft(co, 0.8, 5, 3) + 0.02 * soft(co, 3.2, 6, 3) - np.maximum(R.lost_lime(co, n), step(0.05, 0.25, soft(co, 0.35, 41, 4)) * (np.abs(n[:, 2]) < 0.6)) * (0.10 + 0.055 * R.joint(co, n)), paint=smoked)
SOOTRED = brick(tones=("#5E4036", "#7C5546"), odd="#3A302B", heart="#86594A", mortar="#7A7266")


def sooted(name, x0, x1, y0, y1, courses, seed, lost, burnt):
    """Four walls of real bricks round a stack or a pier."""
    q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    marks = lambda co, n: dict(damp=0.2, rust=0.0, soot=np.clip(burnt(co) + 0.35 * soft(co, 0.7, seed, 4), 0, 1), four=0)  # noqa: E731
    H.PARTS[name] = Brickwork(name, SOOTRED, [Face(a, b, courses, "xx", turn=i % 2) for i, (a, b) in enumerate(zip(q, q[1:] + q[:1]))], marks, seed=seed, spalls=0.10, lost=[(np.array(at), r) for at, r in lost], texels=60, real=True, moss=lambda co, n: 0 * co[:, 0])


sooted("BStack", -S.STACK, S.STACK, -S.STACK, S.STACK, 34, 941, [((1.0, -1.0, 8.8), 0.9), ((-1.0, -1.0, 3.0), 0.5)], lambda co: 0.25 + 0.4 * step(6, 9, co[:, 2]))
sooted("BPier", -4.05, 4.05, -3.3, 3.3, 14, 942, [((-3.8, -3.3, 3.2), 0.7), ((2.0, -3.3, 0.4), 1.2)], lambda co: 0.35 + 0.3 * step(1.0, 3.6, co[:, 2]))

ROCKSOOT = S.lichen(tint="#5C5851", pale="#7D786E", dark="#26231F")
for i in range(2):
    carve(f"BPlinth{i + 1}", ROCKSOOT, S.rubble(950 + i), 1350, voxel=0.045, arris=0.03, texels=48, hidden={4: 0.05}, relief=lambda co, n: 0.035 * soft(co, 1.4, 8, 3), paint=lambda co, n, i=i: dict(two=np.clip(0.45 + 0.8 * soft(np.round(co * (0.9, 0, 1.4)), 0.8, i, 1), 0, 1), damp=np.clip(S.low(co) + 0.2, 0, 1), soot=np.clip(0.3 + 0.5 * step(0.2, 1.3, co[:, 2]), 0, 1)), moss=lambda co, n: 0.6 * S.low(co))


def burnt_boards(seed, count, long):
    """Floor the fire stopped in: whole at -x, each board charred off at its own length."""

    def base(bm, cell=None):
        rng = np.random.default_rng(seed)
        for i in range(count):
            y = (i - count / 2) * 0.86
            reach = long * (0.62 + 0.38 * math.sin(i * 1.1 + seed) ** 2) + rng.uniform(-0.8, 0.6)
            pts = [(-long / 2, y), (-long / 2 + reach - 0.7, y), (-long / 2 + reach, y + rng.uniform(0.2, 0.6)), (-long / 2 + reach - rng.uniform(0.3, 0.9), y + 0.82), (-long / 2, y + 0.82)]
            extrude(bm, pts, -0.11 + rng.uniform(-0.02, 0.02), 0.11, "z")

    return base


for i, (count, long) in enumerate(((9, 9.0), (6, 7.0))):
    carve(f"BBoards{i + 1}", CHARLOG, burnt_boards(960 + i, count, long), 1500, voxel=0.045, arris=0.05, texels=48, relief=lambda co, n: 0.03 * soft(co, 1.6, 6, 3) - 0.035 * step(0.42, 0.49, np.abs((co[:, 0] / 0.5 + 0.4 * soft(co, 0.9, 3, 2)) % 1 - 0.5)), paint=lambda co, n, long=long: dict(two=np.clip(0.75 - 0.9 * step(-long * 0.3, long * 0.2, co[:, 0]) + 0.3 * soft(co, 0.7, 4, 3), 0, 1), damp=0.3))


def fallen(seed, wide, deep, tall, sticks):
    """Ash, clods and charred ends that came down together."""

    def base(bm, cell=None):
        rng = np.random.default_rng(seed)
        n = 34
        g = [[None] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                u, v = 2 * i / (n - 1) - 1, 2 * j / (n - 1) - 1
                r = math.hypot(u, v) * (1 + 0.16 * math.sin(3 * math.atan2(v, u) + seed))
                g[i][j] = (u * wide, v * deep, max(-0.30, tall * (1 - r**1.6) * (0.75 + 0.35 * math.sin(u * 5 + seed) * math.cos(v * 4))))
        top = [[bm.verts.new(p) for p in row] for row in g]
        low = [[bm.verts.new((p[0], p[1], -0.45)) for p in row] for row in g]
        for a in range(n - 1):
            for b in range(n - 1):
                bm.faces.new((top[a][b], top[a + 1][b], top[a + 1][b + 1], top[a][b + 1]))
                bm.faces.new((low[a][b + 1], low[a + 1][b + 1], low[a + 1][b], low[a][b]))
        for a in range(n - 1):
            bm.faces.new((top[a + 1][0], top[a][0], low[a][0], low[a + 1][0]))
            bm.faces.new((top[a][n - 1], top[a + 1][n - 1], low[a + 1][n - 1], low[a][n - 1]))
            bm.faces.new((top[0][a], top[0][a + 1], low[0][a + 1], low[0][a]))
            bm.faces.new((top[n - 1][a + 1], top[n - 1][a], low[n - 1][a], low[n - 1][a + 1]))
        for _ in range(sticks):
            r, t = math.sqrt(rng.random()) * 0.8, rng.uniform(0, math.tau)
            x, y = r * wide * math.cos(t), r * deep * math.sin(t)
            z, long, a, b = tall * (1 - r**1.6) * 0.85 + 0.05, rng.uniform(1.0, 3.4), rng.uniform(0, math.pi), rng.uniform(-0.35, 0.35)
            before = len(bm.verts)
            w, h = rng.uniform(0.10, 0.36), rng.uniform(0.08, 0.2)
            box(bm, (-long / 2, -w, -h), (long / 2, w, h))
            bm.verts.ensure_lookup_table()
            m = L.Matrix.Translation((x, y, z)) @ L.Matrix.Rotation(a, 4, "Z") @ L.Matrix.Rotation(b, 4, "Y") @ L.Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, "X")
            for v in bm.verts[before:]:
                v.co = m @ v.co

    return base


for i, (wide, deep, tall, sticks) in enumerate(((4.6, 5.4, 1.7, 34), (3.4, 3.0, 1.1, 20))):
    carve(f"BHeap{i + 1}", CHARLOG, fallen(970 + i, wide, deep, tall, sticks), 3600 - 1400 * i, voxel=0.06, arris=0.05, texels=44, hidden={4: 0.02}, relief=lambda co, n: 0.06 * soft(co, 1.8, 6, 4) - 0.03 * step(0.42, 0.49, np.abs((co[:, 0] / 0.45 + 0.6 * soft(co, 0.9, 3, 2)) % 1 - 0.5)), paint=lambda co, n: dict(two=np.clip(0.25 + 0.9 * soft(co, 0.45, 4, 4), 0, 1), damp=0.35), moss=lambda co, n: 0.35 * (n[:, 2] > 0.6) * (soft(co, 0.4, 12, 3) > 0.2))

STOVE = (3.6, 4.6)  # the stove's back, in the middle of its width


def burned_inside(atlas):
    x, y0, y1 = BW / 2, -BD / 2, BD / 2
    k = L.Piece("Burned_Stove_01", atlas)
    k.add("BPier", (STOVE[0], STOVE[1] - 3.2, FLOOR - 14 * COURSE))
    k.add("BStove", (*STOVE, FLOOR))
    yield k
    yield L.Piece("Burned_Stack_01", atlas).add("BStack", (STOVE[0] - 1.8, STOVE[1] - 2.15, FLOOR + 8.8)).add("SChimneyCap", (STOVE[0] - 1.8, STOVE[1] - 2.15, FLOOR + 8.8 + 34 * COURSE))
    k = L.Piece("Burned_Base_01", atlas)
    spans = (((-x, y0), (0, y0)), ((0, y0), (x, y0)), ((x, y0), (x, y0 + BD / 3)), ((x, y0 + BD / 3), (x, y0 + 2 * BD / 3)), ((x, y0 + 2 * BD / 3), (x, y1)), ((x, y1), (0, y1)), ((0, y1), (-x, y1)), ((-x, y1), (-x, y0 + 2 * BD / 3)), ((-x, y0 + 2 * BD / 3), (-x, y0 + BD / 3)), ((-x, y0 + BD / 3), (-x, y0)))
    for i, (a, b) in enumerate(spans):
        stretched(k, f"BPlinth{i % 2 + 1}", (*a, 0), (*b, 0))
    yield k
    k = L.Piece("Burned_Inside_01", atlas)
    k.add("BHeap1", (-3.8, -7.0, 0), (0, 0, 20)).add("BHeap2", (6.2, -9.5, 0), (0, 0, 70)).add("BHeap2", (-1.6, 11.2, 0), (0, 0, 130))
    for y, a, b in ((8.0, -10.6, 9.0), (10.8, -10.6, 3.4), (13.6, -10.6, 10.6), (3.2, -10.6, -2.0), (-0.6, -10.6, -4.8)):  # joists
        stretched(k, "BLogC", (a, y, FLOOR - 0.75), (b, y + 0.2, FLOOR - 0.75 - 0.08 * (b - a) / 5), 40 * y)
    k.add("BBoards1", (-6.0, 11.0, FLOOR - 0.12), (0, 0.6, 0)).add("BBoards2", (-6.9, 3.0, FLOOR - 0.12), (0, 0.8, 0))
    yield k
    k = L.Piece("Burned_Fallen_01", atlas)  # rafters that came down across the rooms
    pole = lambda i, a, b, r=0: stretched(k, f"BPole{i}", a, b, r)  # noqa: E731
    pole(1, (-10.6, 14.6, 13.6), (2.6, 9.0, 1.2))
    pole(2, (-10.8, 9.0, 12.4), (-2.4, -2.6, 0.9), 70)
    pole(1, (-10.9, 1.0, 11.8), (-1.0, -9.4, 1.2), 140)
    pole(2, (-7.0, -15.6, 7.2), (1.8, -5.0, 0.7), 200)
    pole(1, (-4.0, 15.8, 12.4), (9.6, 6.0, 1.6), 20)
    pole(2, (-9.6, 12.8, 14.2), (-9.4, -3.0, 11.0), 100)
    pole(1, (10.6, 15.0, 6.8), (6.6, 8.2, 1.0), 50)
    pole(2, (-9.6, -11.0, 0.8), (4.6, -13.2, 1.5), 10)
    k.add("BurnSprings", (-8.0, -11.4, 0.25), (4, 0, 12)).add("BurnSheet", (8.0, -4.6, 0.35), (4, -5, 33)).add("BurnSheet", (-2.4, 7.4, 1.5), (16, 12, 80))
    yield k


def burned_stop(bm, cell=None):
    x, y0, y1 = BW / 2, -BD / 2, BD / 2
    walls = {"Front": ((-x, y0), (1, 0)), "Right": ((x, y0), (0, 1)), "Back": ((x, y1), (-1, 0)), "Left": ((-x, y1), (0, -1))}
    for name, (p, way) in walls.items():
        long = BW if way[0] else BD
        cuts = np.linspace(0, long, round(long / 2) + 1)
        for a, b in zip(cuts, cuts[1:]):
            top = BASE + LOG * float(np.interp((a + b) / 2, *zip(*STANDS[name])))
            holes = [c for c in {"Left": [25.8, 17.4]}.get(name, ()) if abs((a + b) / 2 - c) < 1.4]
            for z0, z1 in ([(0, S.WIN_Z), (S.WIN_Z + S.WIN_H, top)] if holes else [(0, top)]):
                if z1 - z0 < 0.1:
                    continue
                ends = [(p[0] + way[0] * u, p[1] + way[1] * u) for u in (a, b)]
                lo, hi = np.min(ends, axis=0), np.max(ends, axis=0)
                pad = (0, 0.45) if way[0] else (0.45, 0)
                box(bm, (lo[0] - pad[0], lo[1] - pad[1], z0), (hi[0] + pad[0], hi[1] + pad[1], z1))
    sx, sy = STOVE
    box(bm, (sx - 4.1, sy - 6.5, 0), (sx + 4.1, sy + 0.1, FLOOR + 4.8))
    box(bm, (sx - 4.0, sy - 6.4, FLOOR + 4.8), (sx + 0.6, sy, FLOOR + 5.6))
    box(bm, (sx - 3.0, sy - 3.4, FLOOR + 5.6), (sx - 0.6, sy - 0.9, FLOOR + 8.8 + 34 * COURSE))
    box(bm, (-10.5, 7.2, FLOOR - 0.3), (-3.6, 14.8, FLOOR))
    box(bm, (-10.4, 0.5, FLOOR - 0.3), (-5.2, 5.5, FLOOR))
    for cx, cy, w, d, h in ((-3.8, -7.0, 2.6, 3.0, 1.1), (6.2, -9.5, 1.7, 1.9, 0.7), (-1.6, 11.2, 1.8, 1.7, 0.7)):  # the heaps, low enough to walk over
        loft(bm, [[(cx + s * w * f, cy + t * d * f, z) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for f, z in ((1.6, -0.3), (1.0, h * 0.8), (0.5, h))])


part("BurnedStop", plain("#4A4640", 0.9, 0.2), burned_stop, voxel=None, cell=None, texels=2)
group("Burned_Logs", [*CHARS, "BStub", "BFrame"], burned_walls)
group("Burned_Inside", ["BStove", "BStack", "SChimneyCap", "BPier", "BPlinth1", "BPlinth2", "BBoards1", "BBoards2", "BHeap1", "BHeap2", "BLogC", "BPole1", "BPole2", "BurnSprings", "BurnSheet"], burned_inside)
group("Burned_Stop", ["BurnedStop"], lambda atlas: iter([L.Piece("Burned_Stop_01", atlas).add("BurnedStop")]))

at0 = lambda g, *names: [(g, n, (0, 0, 0), 0) for n in names]  # noqa: E731
SHOP = [*at0("Shop_Brick", "Shop_Front_01", "Shop_Right_01", "Shop_Left_01", "Shop_Back_01"), *at0("Shop_Base", "Shop_Base_01"), *at0("Shop_Roof", "Shop_Roof_01"), *at0("Shop_Trim", "Shop_Trim_01", "Shop_Trim_02"), *at0("Shop_In", "Shop_Inside_01", "Shop_Counter_01", "Shop_Shelves_01")]
SCENES["shop"] = (SHOP, (-20, -46, 8), (-0.5, -8, 7.5), 34)
SCENES["shop_door"] = (SHOP, (4.5, -27, 6.5), (-3.0, -14, 6.5), 30)
SCENES["shop_back"] = (SHOP, (26, 38, 9), (2, 8, 7), 30)
SCENES["shop_in"] = (SHOP, (-6.4, -12.6, 6.4), (2.2, 2, 4.4), 21, (1500, 900), (52, -38), [(0, -10, 8.5, 900, 2.0), (6, -6, 9, 500, 2.0)])
SCENES["shop_store"] = (SHOP, (6.4, 5.4, 6.2), (-2, 13, 3.4), 21, (1500, 900), (52, -38), [(0, 9, 8.8, 900, 2.0)])
BURNED = [*at0("Burned_Logs", "Burned_Front_01", "Burned_Back_01", "Burned_Back_02", "Burned_Left_01", "Burned_Left_02"), *at0("Burned_Inside", "Burned_Stove_01", "Burned_Stack_01", "Burned_Base_01", "Burned_Inside_01", "Burned_Fallen_01")]
SCENES["burned"] = (BURNED, (26, -36, 9), (0, 0, 6.5), 32)
SCENES["burned_left"] = (BURNED, (-32, -30, 8), (0, 0, 7), 32)
SCENES["burned_in"] = (BURNED, (9.5, -13.5, 6.6), (-3, 3, 4.5), 22)

if __name__ == "__main__":
    main()
