"""What people left in the Suburbs' log houses (O1), sculpted: every game mesh is cut from its finished sculpt, so
mouldings, turned legs, folds, fringe and broken plaster are shapes. The maps carry colour and fine grain only.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_room.py -- parts | pieces | look <group>

Sizes: SHEET: IZBA (1 stud = 0.28 m; a table is 2.75 high, a seat 1.6). Looks: docs/references/zones/suburbs
  izba_room_table: white cloth with a stitched border and fringe, samovar, oil lamp, bench under the windows
  izba_room_wide: bentwood chairs, chest of drawers, wardrobe, low bed, striped runners, wall carpet, clock, photographs
Furniture stands on z = 0 with its front to -y and its back to y = 0; things on a wall hang from their own middle.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from build_halt import bolts, part, plain, several, steel
from part_lib import Coat, box, extrude, hexes, lathe, loft, step, tube, wander
from suburbs_lib import SCENES, H, L, carve, cloth_faces, cut, drop, fret, group, lathe_y, lime, main, ring, shards, soft, solid, stretched, wood


def foot(co, reach=0.9):
    return np.exp(-np.clip(co[:, 2], 0, None) / reach)


def cloth(tint, *dyes, dust=0.45, weave=26):
    """Woven stuff in flat, faded colours: dyes laid by the paint channels, dust on what lies flat."""

    def coat(name, seed):
        k = Coat(name, seed)
        _, cavity, damp, _, _ = k.attribute("Wear")
        channels = k.attribute("Paint")
        _, _, _, soot, _ = k.attribute("Hurt")
        color = hexes(tint)[0]
        for dye, amount in zip(dyes, channels):
            color = k.mix(k.ramp(amount, 0.45, 0.55), color, hexes(dye)[0])
        thread = k.noise(weave, 3, (1, 4, 1))
        color = k.mix(1.0, color, k.ramp(thread, 0.3, 0.7, 0.92, 1.04), "MULTIPLY")
        color = k.mix(k.mul(k.ramp(k.noise(0.7, 3), 0.35, 0.75), dust * 0.4), color, hexes("#857D6E")[0])
        color = k.mix(k.mul(k.add(soot, damp), 0.45), color, hexes("#4E463A")[0])
        color = k.mix(k.mul(cavity, 0.35), color, hexes("#2A2520")[0])
        k.raise_by(thread, 0.005)
        return k.finish(color, 0.93)

    return coat


def rod(points, r=0.035, sides=8, smooth=0):
    return lambda bm, cell: tube(bm, points, r, sides, smooth)


OAK = dict(tint="#5E4835", pale="#7C6750", dark="#2B2018")
RAW = dict(tint="#74664F", pale="#918571", dark="#372E22")
dusty = lambda co, n: dict(two=0.35, soot=np.clip(0.30 * np.clip(n[:, 2], 0, 1), 0, 1), damp=0.5 * foot(co, 0.35))  # noqa: E731
GRAIN = lambda seed, long=0, amount=0.008: (lambda co, n: amount * L.E.fractal(co + seed * 3.1, tuple(0.5 if i == long else 7 for i in range(3)), 3))  # noqa: E731


def painted(hold, seed):
    return lambda co, n: {**dusty(co, n), "one": hold + 0.26 * soft(co, 0.9, seed, 3) - 0.45 * foot(co, 0.3)}


def boxes(*rows):
    return lambda bm, cell: [box(bm, r[0], r[1]) for r in rows]


def panel(x0, x1, z0, z1, y, rim=0.10, rise=0.07):
    """A fielded panel on a front that faces -y."""

    def base(bm, cell):
        at = lambda e, d: [(x, y - d, z) for x, z in ((x0 + e, z0 + e), (x1 - e, z0 + e), (x1 - e, z1 - e), (x0 + e, z1 - e))]  # noqa: E731
        loft(bm, [at(0, -0.03), at(0, 0.0), at(rim, rise), at(rim * 1.5, rise)])

    return base


def framed(x0, x1, z0, z1, y, bar_=0.26, thick=0.10, panels=1):
    """A door leaf: stiles and rails, fielded panels sunk between them."""
    zs = np.linspace(z0 + bar_, z1 - bar_ + bar_ * 0.8, panels + 1)
    rails = [((x0, y - thick, z - bar_ * 0.8), (x1, y, z)) for z in zs[1:-1]]
    return several(boxes(((x0, y - thick * 0.35, z0), (x1, y, z1)), ((x0, y - thick, z0), (x0 + bar_, y, z1)), ((x1 - bar_, y - thick, z0), (x1, y, z1)), ((x0, y - thick, z0), (x1, y, z0 + bar_)), ((x0, y - thick, z1 - bar_), (x1, y, z1)), *rails),
                   *[panel(x0 + bar_ + 0.04, x1 - bar_ - 0.04, a + 0.04, b - bar_ * 0.8 - 0.04, y - thick * 0.35, 0.10, thick * 0.55) for a, b in zip(zs, zs[1:])])


def moulding(x, y, z, profile):
    """A cornice run round three sides: profile = (out, up) pairs from the bottom."""

    def base(bm, cell):
        loft(bm, [[(-x - o, 0, z + u), (-x - o, -y - o, z + u), (x + o, -y - o, z + u), (x + o, 0, z + u)] for o, u in profile])

    return base


def turned(x, y, h, r=0.16):
    return lambda bm, cell: lathe(bm, [(0, 0), (r * 0.7, 0), (r * 0.95, 0.08), (r * 0.7, 0.2), (r * 0.8, 0.28), (r * 1.25, 0.42), (r * 0.7, 0.56), (r * 0.75, 0.62), (r * 1.05, h * 0.42), (r * 0.95, h * 0.60), (r * 0.7, h * 0.66), (r * 1.3, h * 0.70), (r * 0.7, h * 0.74), (r * 0.7, h * 0.76), (0, h * 0.76)], 24, (x, y, 0))


# --- The stove: a brick mass, limed every spring, that half the room is built round ----------------------------------


def stove(bm):
    obj = solid("Stove", lambda b: box(b, (-4.0, -6.4, 0), (4.0, 0, 5.6)))
    cut(obj, lambda b: box(b, (0.6, -6.5, 4.9), (4.1, 0.1, 6.0)), "DIFFERENCE")  # the warm ledge people slept on
    cut(obj, lambda b: box(b, (-3.0, -3.4, 5.0), (-0.6, -0.9, 8.85)), "UNION")
    for lo, hi in (((-3.18, -3.58, 6.1), (-0.42, -0.72, 6.45)), ((-3.18, -3.58, 8.2), (-0.42, -0.72, 8.6)), ((-4.14, -6.54, 5.25), (0.62, 0, 5.62)), ((0.55, -6.54, 4.62), (4.14, 0, 4.92)), ((-4.12, -6.52, 0), (4.12, 0, 0.42))):
        cut(obj, lambda b, lo=lo, hi=hi: box(b, lo, hi), "UNION")
    cut(obj, lambda b: box(b, (-4.2, -6.9, 2.35), (1.4, -6.3, 2.75)), "UNION")
    vault = lambda g: [(-2.9 - g, 2.75), (-0.3 + g, 2.75), (-0.3 + g, 3.9), *[(-1.6 + (1.3 + g) * math.cos(t), 3.9 + (0.85 + g) * math.sin(t)) for t in np.linspace(0.3, math.pi - 0.3, 9)], (-2.9 - g, 3.9)]  # noqa: E731
    cut(obj, lambda b: extrude(b, vault(0.28), -6.56, -6.2, "y"), "UNION")
    cut(obj, lambda b: extrude(b, vault(0.0), -7, -2.6, "y"))
    cut(obj, lambda b: extrude(b, [(-2.6, 0.5), (-0.6, 0.5), (-0.6, 1.4), (-1.0, 1.8), (-2.2, 1.8), (-2.6, 1.4)], -7, -3.8, "y"))
    for z in (3.35, 2.0):
        cut(obj, lambda b, z=z: extrude(b, [(1.95, z), (2.65, z), (2.65, z + 0.55), (2.3, z + 0.8), (1.95, z + 0.55)], -6.7, -5.8, "y"))
    for side, y, z in ((-1, -4.6, 2.9), (-1, -2.5, 2.9), (1, -4.4, 2.5), (1, -2.3, 2.5)):  # and in its sides, for mittens and matches
        hole = [(y - 0.36, z), (y + 0.36, z), (y + 0.36, z + 0.62), (y, z + 0.88), (y - 0.36, z + 0.62)]
        cut(obj, lambda b, side=side, hole=hole: loft(b, [[(side * d, v, w) for v, w in (hole if side > 0 else hole[::-1])] for d in (3.35, 4.4)]), "DIFFERENCE")
    bm.from_mesh(obj.data)
    L.bpy.data.objects.remove(obj)


def lost_lime(co, n):
    """Where the coat fell: low corners, round the mouth, down the hot crack."""
    x, y, z = co.T
    corner = np.exp(-((np.minimum(np.abs(np.abs(x) - 4), 3) / 0.7) ** 2)) * np.exp(-((z - 1.2) / 1.3) ** 2) * np.exp(-((np.maximum(y + 5.0, 0) / 2.2) ** 2))
    flank = (np.abs(x) > 3.6) * np.exp(-(((y + 3.4 + 0.5 * (z - 3.6)) / 1.0) ** 2) - ((z - 3.9) / 0.75) ** 2)
    crack = np.exp(-(((x - 0.7 - 0.35 * (z - 4.4)) / 0.35) ** 2)) * (z > 3.4) * (y < -6)
    return step(0.50, 0.56, 0.75 * corner + 0.45 * crack + 0.42 * flank + 0.62 * soft(co, 0.42, 14, 4)) * (np.abs(n[:, 2]) < 0.6)


def joint(co, n):
    u = np.where(np.abs(n[:, 0]) > 0.7, co[:, 1], co[:, 0])
    row = np.floor(co[:, 2] / 0.27)
    v = np.abs(co[:, 2] / 0.27 - row - 0.5) * 0.27
    w = np.abs((u / 0.93 + 0.5 * (row % 2)) % 1 - 0.5) * 0.93
    return np.maximum(step(0.09, 0.115, v), step(0.42, 0.445, w))


def stove_paint(co, n):
    x, y, z = co.T
    mouth = np.exp(-(((x + 1.6) / 1.25) ** 2) - ((z - 4.6) / 1.1) ** 2) * (y < -2.4)
    deep = (y > -6.2) & (y < -2.7) & (np.abs(x + 1.6) < 1.35) & (z > 0.3) & (z < 4.8)
    bare = lost_lime(co, n)
    return dict(one=np.where(deep, 0.2, 0.9 - 0.8 * bare), two=bare * joint(co, n), soot=np.clip(0.85 * mouth + 0.9 * deep + 0.12 * np.clip(n[:, 2], 0, 1), 0, 1), damp=0.45 * foot(co, 0.4))


carve("Stove", lime(), lambda bm, cell: stove(bm), 12000, voxel=0.04, arris=0.03, texels=60, hidden={3: 0.1, 4: 0.05}, cuts=[((-4.0, -6.4, 0.9), (0.5, 0.5, 0.6)), ((0.7, -6.5, 5.5), (0.4, 0.5, 0.35)), ((3.9, -6.3, 3.4), (0.35, 0.4, 0.7))],
      grooves=[(wander((-0.4, -6.4, 4.4), (1.6, -6.4, 5.6), 5, 0.15), 0.035, 0.12), (wander((-1.6, -6.4, 2.3), (-1.2, -6.4, 0.0), 6, 0.12), 0.03, 0.10), (wander((3.2, -6.4, 4.6), (2.9, -6.4, 2.2), 7, 0.12), 0.025, 0.08),
               (wander((-4.0, -5.6, 5.2), (-4.0, -4.7, 3.7), 8, 0.12), 0.03, 0.10), (wander((-4.0, -2.4, 2.9), (-4.0, -1.5, 0.4), 9, 0.14), 0.03, 0.10), (wander((4.0, -5.2, 4.6), (4.0, -4.4, 3.3), 10, 0.12), 0.03, 0.10)],
      relief=lambda co, n: 0.075 * soft(co, 0.8, 5, 3) + 0.022 * soft(co, 3.2, 6, 3) - lost_lime(co, n) * (0.11 + 0.055 * joint(co, n)), paint=stove_paint)
carve("StoveIron", steel(paint=None), several(framed(1.7, 3.1, 0.7, 1.95, -6.40, 0.16, 0.12), boxes(((1.6, -6.46, 0.6), (3.2, -6.36, 2.05))), rod([(2.92, -6.50, 1.35), (2.92, -6.72, 1.35), (2.66, -6.72, 1.35)], 0.045, 8), *[rod([(1.72, -6.56, z - 0.12), (1.72, -6.56, z + 0.12)], 0.06, 8) for z in (0.95, 1.7)], lambda bm, cell: lathe_y(bm, [(0, 0.10), (0.16, 0.10), (0.20, 0.13), (0.16, 0.16), (0.06, 0.14), (0, 0.17)], 2.4, -6.42, 1.32), boxes(((-0.2, -6.0, 5.56), (0.55, -3.6, 5.66)))), 520, voxel=0.028, arris=0.012, texels=80)
carve("StoveBoard", wood(**OAK), boxes(((-4.15, -0.35, -0.09), (4.15, 0.35, 0.09))), 120, voxel=0.03, arris=0.04, texels=64, relief=GRAIN(3, 0, 0.02), paint=dusty)

# --- Furniture --------------------------------------------------------------------------------------------------------------


def table(bm, cell):
    for i, (y, w) in enumerate(((-3.3, 0.86), (-2.43, 0.80), (-1.62, 0.88), (-0.73, 0.73))):  # four boards, each moved its own way
        box(bm, (-2.92, y + 0.012, 2.58 + 0.012 * (i % 2)), (2.92, y + w - 0.012, 2.75 + 0.012 * (i % 2)))
    for s in (-1, 1):
        a, b = sorted((s * 2.90, s * 3.2))
        box(bm, (a, -3.32, 2.57), (b, 0.0, 2.755))
    sweep = lambda half: [(-half, 2.58), (-half, 1.95), (-half + 0.35, 1.98), (-half + 0.7, 2.18), (half - 0.7, 2.18), (half - 0.35, 1.98), (half, 1.95), (half, 2.58)]  # noqa: E731
    for y in (-3.0, -0.42):
        extrude(bm, sweep(2.75), y, y + 0.12, "y")
    for x in (-2.82, 2.70):
        box(bm, (x, -2.9, 2.0), (x + 0.12, -0.35, 2.58))
    box(bm, (-0.75, -3.07, 2.24), (0.75, -2.95, 2.54))
    lathe_y(bm, [(0, 0), (0.05, 0), (0.05, 0.06), (0.10, 0.10), (0.10, 0.15), (0, 0.17)], 0, -3.05, 2.38)
    for x in (-2.7, 2.7):
        for y in (-2.85, -0.45):
            turned(x, y, 2.58, 0.17)(bm, cell)
            box(bm, (x - 0.19, y - 0.19, 1.90), (x + 0.19, y + 0.19, 2.6))


carve("KitchenTable", wood(paint="#5E4231", **OAK), table, 2300, voxel=0.03, arris=0.025, texels=66, hidden={4: 0.4}, relief=GRAIN(5), paint=lambda co, n: {**dusty(co, n), "one": 0.80 + 0.2 * soft(co, 0.8, 5, 3) - 0.5 * (co[:, 2] > 2.7) * np.exp(-((co[:, 0] / 2.0) ** 2))})


def draped(bm, cell):
    """A cloth hung over the table: it breaks over the edge, falls in folds that open downwards, and ends in a fringe."""
    nx, ny = 230, 160
    skins, hem = [], []
    for flip in (0, 1):
        g = []
        for v in np.linspace(-1, 1, ny):
            row = []
            for u in np.linspace(-1, 1, nx):
                x, y = u * 4.25, v * 2.75
                ox, oy = max(0, abs(x) - 3.22), max(0, abs(y) - 1.68)
                fall = min(max(ox, oy) + 0.25 * min(ox, oy), 1.35)
                s = x if oy > ox else y
                wave = 0.13 * math.sin(5.2 * s + 1.0 + 0.6 * math.sin(1.3 * s)) * min(1, fall) ** 1.3 + 0.03 * math.sin(11.7 * s) * min(1, fall)
                px = math.copysign(min(abs(x), 3.22) + (0.10 + wave) * (ox > 0), x)
                py = math.copysign(min(abs(y), 1.68) + (0.10 + wave) * (oy > 0), y)
                rise = 0.035 * max(0, math.sin(x * 1.7 + 1.9 * math.sin(y * 1.4))) ** 4 * (fall == 0)
                at = (px * (1 - 0.006 * flip), py * (1 - 0.01 * flip) - 1.65, 2.80 + rise - fall - 0.022 * flip)
                row.append(bm.verts.new(at))
            g.append(row)
        skins.append(g)
    cloth_faces(bm, *skins)
    g = skins[0]
    rim = [*g[0], *[r[-1] for r in g[1:]], *g[-1][-2::-1], *[r[0] for r in g[-2:0:-1]]]
    for i in range(0, len(rim), 5):
        x, y, z = rim[i].co
        hem.append((x, y, z))
        tube(bm, [(x, y, z + 0.03), (x, y, z - 0.10), (x + 0.01 * math.sin(i), y, z - 0.24)], [0.014, 0.022, 0.034], 5)


def stitched(co, n):
    """A vine of leaves and berries along the hem."""
    z = co[:, 2]
    s = np.where(np.abs(co[:, 0]) > 3.2, co[:, 1], co[:, 0])
    t = (z - 1.95) - 0.10 * np.sin(s * 4.2)
    stem = np.abs(t) < 0.022
    leaf = np.hypot((s * 2.1) % 1 - 0.5, (np.abs(t) - 0.13) * 3.2) < 0.24
    berry = np.hypot((s * 2.1 + 0.5) % 1 - 0.5, (t - 0.13) * 2.6) < 0.17
    low = z < 2.5
    return dict(one=1.0 * (low & (stem | leaf)), two=1.0 * (low & berry), soot=0.25 * (z > 2.7) + 0.3 * step(0.2, 0.5, soft(co, 0.8, 4, 4)))


part("TableCloth", cloth("#B1AC9C", "#33343A", "#7A3A34", dust=0.25), draped, voxel=None, cell=0.05, texels=80, real=3400, relief=lambda co, n: 0.018 * np.maximum(stitched(co, n)["one"], stitched(co, n)["two"]), paint=stitched)
carve("LongBench", wood(paint="#6B4236", **OAK), several(boxes(((-4.0, -1.35, 1.44), (4.0, -0.69, 1.62)), ((-4.0, -0.66, 1.43), (4.0, 0, 1.61))), lambda bm, cell: extrude(bm, [(-3.9, 1.45), (-3.9, 1.1), *[(x, 1.12 + 0.10 * abs(math.sin(x * 1.21))) for x in np.linspace(-3.7, 3.7, 40)], (3.9, 1.1), (3.9, 1.45)], -1.27, -1.15, "y"),
      *[lambda bm, cell, x=x: extrude(bm, [(-1.12, 1.45), (-1.12, 1.1), (-0.95, 0.7), (-1.18, 0.12), (-1.18, 0), (-0.85, 0), (-0.66, 0.35), (-0.47, 0), (-0.14, 0), (-0.14, 0.12), (-0.37, 0.7), (-0.2, 1.1), (-0.2, 1.45)], x - 0.09, x + 0.09, "x") for x in (-3.3, 0, 3.3)]), 1000, voxel=0.034, arris=0.035, texels=66, hidden={4: 0.3, 3: 0.3}, relief=GRAIN(6, 0, 0.014), paint=lambda co, n: {**dusty(co, n), "one": 0.76 + 0.3 * soft(co, 0.7, 6, 3) - 0.35 * (co[:, 2] > 1.55)})


def chair(bm, cell):
    """Bentwood: a dished round seat in its hoop, splayed legs, a hoop for a back."""
    n = 14
    lathe(bm, [(0, 1.52), (0.66, 1.52), (0.76, 1.50), (0.80, 1.57), (0.77, 1.66), (0.68, 1.67), (0.60, 1.62), (0, 1.58)], 44)
    for x, y in ((-0.55, -0.5), (0.55, -0.5)):
        tube(bm, [(x * 1.32, y * 1.42, 0), (x * 1.08, y * 1.14, 0.9), (x, y, 1.55)], [0.055, 0.08, 0.095], n)
    hoop = [(-0.72, 0.85, 0), (-0.62, 0.62, 1.5), (-0.66, 0.85, 2.7), (-0.42, 0.98, 3.35), (0, 1.02, 3.48), (0.42, 0.98, 3.35), (0.66, 0.85, 2.7), (0.62, 0.62, 1.5), (0.72, 0.85, 0)]
    tube(bm, hoop, 0.085, n, 2)
    tube(bm, [(-0.36, 0.60, 1.62), (-0.40, 0.80, 2.5), (-0.2, 0.93, 3.0), (0.2, 0.93, 3.0), (0.40, 0.80, 2.5), (0.36, 0.60, 1.62)], 0.058, n, 2)
    tube(bm, [(0.56 * math.cos(t), 0.56 * math.sin(t), 0.82) for t in np.linspace(0, math.tau, 25)], 0.05, n)


part("Chair", wood(paint="#46301F", **OAK), chair, voxel=None, cell=0.05, texels=84, real=1500, paint=painted(0.80, 7))


def iron_bed(bm, cell):
    n = 14
    ball = lambda x, y, z, r: lathe(bm, [(0, z - r), (r * 0.6, z - r * 0.8), (r, z), (r * 0.6, z + r * 0.8), (0, z + r)], 14, (x, y, 0))  # noqa: E731
    for y, h in ((-6.6, 2.7), (0.0, 3.7)):
        tube(bm, [(-1.6, y, 0), (-1.6, y, h - 0.3), (-1.3, y, h), (1.3, y, h), (1.6, y, h - 0.3), (1.6, y, 0)], 0.085, n, 2)
        for x in np.linspace(-1.0, 1.0, 5):
            tube(bm, [(x, y, 1.1), (x, y, h)], 0.042, 10)
            ball(x, y, (1.1 + h) / 2 + 0.35 * math.cos(x * 1.5), 0.105)
        tube(bm, [(-1.6, y, 1.1), (1.6, y, 1.1)], 0.06, n)
        for s in (-1, 1):
            ball(s * 1.6, y, h - 0.42, 0.15)
            ball(s * 1.6, y, 0.12, 0.14)
            lathe(bm, [(0.05, 1.0), (0.16, 1.02), (0.16, 1.22), (0.05, 1.24)], 14, (s * 1.6, y, 0))
    for x in (-1.55, 1.55):
        box(bm, (x - 0.05, -6.6, 0.95), (x + 0.05, 0, 1.25))
    for y in np.linspace(-6.0, -0.6, 7):
        box(bm, (-1.5, y - 0.12, 1.12), (1.5, y + 0.12, 1.17))


part("Bed", steel(paint="#66716F", grain=0.6), iron_bed, voxel=None, cell=0.06, texels=66, real=2400, paint=lambda co, n: dict(one=0.84 + 0.25 * soft(co, 1.3, 8, 3), rust=0.2, soot=0.15))


def bedding(bm, cell):
    box(bm, (-1.52, -6.5, 1.18), (1.52, -0.1, 1.74), 0.14)
    for z in (1.26, 1.68):  # the ticking's piped seams
        tube(bm, [(-1.53, -6.5, z), (-1.53, -0.12, z), (1.53, -0.12, z), (1.53, -6.5, z), (-1.53, -6.5, z)], 0.04, 8)
    extrude(bm, [(-1.72, -5.6), (1.1, -6.2), (1.74, -4.0), (1.62, -2.1), (-0.5, -2.5), (-1.72, -2.9)], 0.82, 1.94, "z")
    tube(bm, [(-1.75, -2.95, 1.86), (-0.5, -2.52, 2.0), (0.7, -2.30, 2.02), (1.68, -2.12, 1.86)], [0.10, 0.17, 0.19, 0.11], 14)  # turned back in a roll
    puff = lambda f, z: [(1.12 * f * (1 + 0.10 * math.cos(4 * t)) * math.cos(t) * 1.02, -1.05 + 0.72 * f * (1 + 0.14 * math.cos(4 * t + math.pi)) * math.sin(t), z) for t in np.linspace(0, math.tau, 40, endpoint=False)]  # noqa: E731
    loft(bm, [puff(0.55, 1.66), puff(0.95, 1.80), puff(1.0, 1.94), puff(0.92, 2.12), puff(0.62, 2.26), puff(0.2, 2.22)])


def rumple(co, n):
    x, y, z = co.T
    blanket = step(-2.0, -2.3, y) * (z > 0.9)
    fold = np.sin(y * 3.4 + 2.2 * np.sin(x * 1.1 + 0.6) + 1.5 * soft(co, 0.5, 4, 2))
    pillow = (y > -1.85) & (z > 1.76)
    dent = np.exp(-((x + 0.15) / 0.5) ** 2 - ((y + 1.05) / 0.4) ** 2)
    return blanket * (0.075 * np.abs(fold) ** 0.6 * np.sign(fold) + 0.05 * soft(co, 1.3, 9, 2)) + pillow * (-0.16 * dent + 0.03 * np.sin(6 * np.arctan2(y + 1.05, x)) * step(0.3, 0.9, np.hypot(x, y + 1.05))) + 0.03 * soft(co, 1.6, 6, 3)


def bed_dyes(co, n):
    blanket = (co[:, 1] < -2.05) & ((co[:, 2] > 1.74) | (np.abs(co[:, 0]) > 1.52))
    pillow = (co[:, 1] > -1.85) & (co[:, 2] > 1.76)
    stripe = np.abs((co[:, 0] * 2.4) % 1 - 0.5) < 0.12
    return dict(one=1.0 * blanket, two=1.0 * (blanket & (np.abs((co[:, 1] + 6.2) % 1.5 - 0.75) < 0.13)), three=1.0 * (~blanket & ~pillow & stripe), soot=0.3 + 0.3 * step(0.1, 0.5, soft(co, 0.8, 5, 4)), damp=0.3 * step(0.2, 0.5, soft(co, 0.5, 7, 3)))


carve("Bedding", cloth("#A09887", "#565047", "#7E6E4C", "#5C6570"), bedding, 3000, voxel=0.045, arris=0.07, texels=66, hidden={4: 0.1}, relief=rumple, paint=bed_dyes)


def wardrobe(bm, cell):
    boxes(((-2.3, -2.0, 0.35), (-2.12, 0, 6.8)), ((2.12, -2.0, 0.35), (2.3, 0, 6.8)), ((-2.2, -0.12, 0.35), (2.2, 0, 6.8)), ((-2.2, -2.0, 0.35), (2.2, -0.1, 0.52)), ((-2.2, -1.9, 4.9), (2.2, -0.1, 5.02)), ((-2.2, -2.0, 6.6), (2.2, 0, 6.8)))(bm, cell)
    moulding(2.28, 1.98, 6.7, [(0, 0), (0.03, 0.05), (0.03, 0.12), (0.10, 0.18), (0.20, 0.24), (0.22, 0.32), (0.27, 0.34), (0.27, 0.45), (0.0, 0.47)])(bm, cell)
    moulding(2.28, 1.98, 0.12, [(0.10, 0), (0.10, 0.22), (0.05, 0.30), (0.0, 0.36)])(bm, cell)
    fret([(-1.3, 7.1), (1.3, 7.1), (1.18, 7.3), (0.85, 7.36), (0.6, 7.62), (0.25, 7.66), (0, 7.82), (-0.25, 7.66), (-0.6, 7.62), (-0.85, 7.36), (-1.18, 7.3)], [ring(0, 7.42, 0.12, 8), *[drop(s * 0.42, 7.36, 0.09) for s in (-1, 1)]], -2.1, -1.98)(bm, cell)
    for x in (-2.15, 2.15):
        for y in (-1.85, -0.2):
            lathe(bm, [(0, 0), (0.12, 0), (0.22, 0.10), (0.20, 0.22), (0.12, 0.26), (0, 0.26)], 16, (x, y, 0))
    framed(-2.12, -0.01, 0.54, 6.58, -2.0, 0.26, 0.12, 2)(bm, cell)


VARNISH = wood(paint="#4A2F20", **OAK)
carve("Wardrobe", VARNISH, wardrobe, 2100, voxel=0.036, arris=0.022, texels=54, hidden={3: 0.1, 4: 0.2}, relief=GRAIN(9, 2, 0.006), paint=painted(0.86, 9))
carve("WardrobeDoor", VARNISH, several(framed(-2.12, 0.0, 0.04, 6.08, 0.09, 0.26, 0.12, 2), rod([(-1.99, -0.02, 2.9), (-1.99, -0.16, 2.95), (-1.99, -0.16, 3.25), (-1.99, -0.02, 3.3)], 0.035, 8)), 800, voxel=0.03, arris=0.02, texels=60, relief=GRAIN(10, 2, 0.006), paint=painted(0.84, 10))


def commode(bm, cell):
    boxes(((-1.8, -1.85, 0.42), (-1.66, 0, 3.0)), ((1.66, -1.85, 0.42), (1.8, 0, 3.0)), ((-1.8, -0.12, 0.42), (1.8, 0, 3.0)), *[((-1.8, -1.85, z), (1.8, 0, z + 0.10)) for z in (0.42, 1.25, 2.12, 2.92)])(bm, cell)
    moulding(1.8, 1.85, 2.94, [(0, 0), (0.05, 0.04), (0.10, 0.10), (0.18, 0.13), (0.20, 0.18), (0.18, 0.26), (0.0, 0.28)])(bm, cell)
    for x in (-1.73, 1.73):  # reeded corner posts
        lathe(bm, [(0, 0), (0.10, 0), (0.17, 0.08), (0.17, 0.18), (0.09, 0.26), (0.15, 0.36), (0.13, 0.42), (0.11, 0.5), (0.12, 1.6), (0.11, 2.8), (0.14, 2.92), (0, 2.94)], 18, (x, -1.86, 0))
        lathe(bm, [(0, 0), (0.10, 0), (0.17, 0.08), (0.17, 0.18), (0.09, 0.26), (0.15, 0.44), (0, 0.44)], 14, (x, -0.18, 0))
    fret([(-1.6, 0.46), (-1.6, 0.30), *[(x, 0.32 - 0.10 * abs(math.cos(x * 2.95))) for x in np.linspace(-1.5, 1.5, 40)], (1.6, 0.30), (1.6, 0.46)], [], -1.88, -1.78)(bm, cell)
    for z, y in ((0.55, -1.84), (1.38, -2.62), (2.25, -1.84)):  # three drawers, the middle one pulled
        box(bm, (-1.58, y - 0.06, z), (1.58, y + 0.08, z + 0.68))
        panel(-1.50, 1.50, z + 0.07, z + 0.61, y - 0.05, 0.09, 0.06)(bm, cell)
        for x in (-0.85, 0.85):
            lathe_y(bm, [(0, 0), (0.13, 0), (0.13, 0.03), (0.05, 0.05), (0.05, 0.10), (0.10, 0.14), (0.09, 0.20), (0, 0.22)], x, y - 0.10, z + 0.34, 16)
    boxes(((-1.52, -2.6, 1.42), (-1.42, -1.7, 1.98)), ((1.42, -2.6, 1.42), (1.52, -1.7, 1.98)), ((-1.5, -2.6, 1.40), (1.5, -1.7, 1.48)))(bm, cell)


carve("Commode", wood(paint="#64432B", **OAK), commode, 2400, voxel=0.027, arris=0.02, texels=70, hidden={3: 0.1, 4: 0.2}, relief=GRAIN(11, 0, 0.006), paint=painted(0.84, 11))


def bands(bm, cell):
    for x in (-1.3, 0, 1.3):
        extrude(bm, [(-2.02, 0.2), (-2.02, 1.80), (-1.47, 2.04), (-0.44, 2.04), (0.05, 1.82), (0.05, 1.70), (-0.45, 1.94), (-1.44, 1.94), (-1.92, 1.74), (-1.92, 0.2)], x - 0.14, x + 0.14, "x")
        for z in (0.4, 0.8, 1.2):
            for u in (-0.08, 0.08):
                lathe_y(bm, [(0.045, -0.02), (0.045, 0.01), (0.02, 0.03)], x + u, -2.02, z, 8)
    box(bm, (-0.27, -2.12, 1.0), (0.27, -1.98, 1.6))
    box(bm, (-0.10, -2.18, 1.35), (0.10, -2.0, 1.78))
    for s in (-1, 1):
        tube(bm, [(s * 1.98, -1.25, 1.0), (s * 2.16, -1.2, 0.86), (s * 2.16, -0.75, 0.86), (s * 1.98, -0.7, 1.0)], 0.045, 8)


carve("Chest", wood(paint="#4F5F55", **OAK), several(boxes(((-1.95, -1.9, 0.15), (1.95, 0, 0.60)), ((-1.94, -1.88, 0.62), (1.94, 0, 1.08)), ((-1.95, -1.9, 1.10), (1.95, 0, 1.55)), ((-1.9, -1.85, 0.2), (1.9, -0.05, 1.5)), ((-2.02, -1.98, 0), (2.02, 0.02, 0.2))),
      lambda bm, cell: extrude(bm, [(-1.98, 1.60), (0.02, 1.60), (0.02, 1.80), (-0.45, 2.0), (-1.45, 2.0), (-1.98, 1.80)], -2.02, 2.02, "x")), 800, voxel=0.03, arris=0.03, texels=74, relief=GRAIN(12, 0, 0.012), paint=painted(0.76, 12), extras=[(bands, H.RUST)])
bracket = lambda x: (lambda bm, cell: extrude(bm, [(0, -0.55), (-0.12, -0.5), (-0.2, -0.3), (-0.42, -0.24), (-0.5, -0.1), (-0.72, 0.0), (-0.72, 0.1), (0, 0.1)], x - 0.05, x + 0.05, "x"))  # noqa: E731
carve("WallShelf", wood(paint="#A19D8E", **RAW), several(boxes(((-2.08, -0.88, 0), (2.08, 0, 0.11)), ((-2.08, -0.88, 1.36), (2.08, 0, 1.47)), ((-1.95, -0.07, -0.3), (1.95, 0, 2.05))), bracket(-1.5), bracket(1.5), *[lambda bm, cell, x=x: extrude(bm, [(0, 0.05), (-0.84, 0.05), (-0.72, 0.4), (-0.80, 0.7), (-0.72, 1.0), (-0.84, 1.4), (-0.80, 1.55), (-0.5, 1.75), (-0.3, 2.1), (0, 2.2)], x - 0.055, x + 0.055, "x") for x in (-1.95, 1.95)], fret([(-1.95, 1.95), *[(x, 2.12 + 0.13 * abs(math.sin(x * 2.4))) for x in np.linspace(-1.9, 1.9, 48)], (1.95, 1.95)], [], -0.09, -0.01), rod([(-1.95, -0.80, 0.42), (1.95, -0.80, 0.42)], 0.035, 8)), 800, voxel=0.026, arris=0.018, texels=66, paint=painted(0.76, 13))

# --- Cloth on the floor and walls -----------------------------------------------------------------------------------------------


def mat(w, d, seed, thick=0.06):
    """A rug that has been walked across: rucked where a boot caught it, its edges lifted, a fringe at each end."""
    rng = np.random.default_rng(seed)
    a, b = rng.uniform(0, 6, 2)
    ruck = rng.uniform(-0.25, 0.25) * d

    def base(bm, cell):
        nx, ny = round(w / 0.05), round(d / 0.05)
        lift = lambda x, y: 0.24 * math.exp(-(((y - ruck - 0.35 * x) / 0.22) ** 2)) * (0.55 + 0.45 * math.sin(x * 1.1 + b)) + 0.10 * math.exp(-(((y - ruck - 0.35 * x - 0.65) / 0.25) ** 2)) + 0.12 * (abs(x) / (w / 2)) ** 6 * max(0, math.sin(y * 0.9 + a)) ** 2 + 0.02 * math.sin(y * 2.3 + x + b)  # noqa: E731
        g = [[[bm.verts.new((x + 0.07 * math.sin(y * 1.3 + a), y, lift(x, y) + 0.03 + (thick if k == 0 else 0))) for x in np.linspace(-w / 2, w / 2, nx)] for y in np.linspace(-d / 2, d / 2, ny)] for k in (0, 1)]
        cloth_faces(bm, *g)
        for row, s in ((g[0][0], -1), (g[0][-1], 1)):
            for i in range(1, nx, 3):
                x, y, z = row[i].co
                lean = 0.05 * math.sin(i * 2.7 + a)
                tube(bm, [(x, y - s * 0.03, z - 0.03), (x + lean, y + s * 0.13, z - 0.04), (x + 1.6 * lean, y + s * 0.30, 0.03)], [0.020, 0.030, 0.045], 5)

    return base


def trodden(co, d):
    return dict(soot=np.clip(0.25 + 0.5 * np.exp(-((co[:, 0] / 0.8) ** 2)) * (0.6 + 0.6 * soft(co, 0.7, 3, 3)), 0, 1), damp=0.2)


def runner_dyes(seed):
    rng = np.random.default_rng(seed)
    bands = [(rng.uniform(-5, 5), rng.uniform(0.05, 0.28), rng.integers(0, 3)) for _ in range(26)]

    def dyes(co, n):
        out = [np.zeros(len(co)) for _ in range(3)]
        for y, h, c in bands:
            out[c] = np.maximum(out[c], 1.0 * (np.abs(co[:, 1] - y) < h))
        return dict(one=out[0], two=out[1] * (out[2] == 0), three=out[2], **trodden(co, 10))

    return dyes


def kilim(co, n):
    """Stepped diamonds in squares, as on the reference's floor."""
    v = ((co[:, 1] + 20) / 2.6) % 1 - 0.5
    u = co[:, 0] / 3.0
    r = np.round((np.abs(u) * 1.15 + np.abs(v)) * 14) / 14
    cell_ = np.floor((co[:, 1] + 20) / 2.6) % 2
    return dict(one=1.0 * ((r > 0.36) & (cell_ == 0)), two=1.0 * ((r < 0.30) & (r > 0.18)), three=1.0 * ((r < 0.10) | ((r > 0.36) & (cell_ == 1))), **trodden(co, 9))


weft = lambda co, n: 0.012 * np.sin(co[:, 1] * 30) * (n[:, 2] > 0.5)  # noqa: E731
part("Runner", cloth("#958D7C", "#6A4640", "#4F5A60", "#77694D", dust=0.3), mat(2.4, 10.0, 21), voxel=None, cell=0.05, texels=66, hidden={4: 0.05}, real=1300, relief=weft, paint=runner_dyes(4))
part("Kilim", cloth("#8E8672", "#3F4656", "#7B4A44", "#77693F", dust=0.3), mat(3.4, 7.8, 22), voxel=None, cell=0.05, texels=70, hidden={4: 0.05}, real=1500, relief=weft, paint=kilim)


def carpet_dyes(co, n):
    x, z = np.abs(co[:, 0]), np.abs(co[:, 2])
    edge = np.minimum(3.3 - x, 2.1 - z)
    r = np.hypot(x / 1.35, z)
    petal = np.cos(8 * np.arctan2(co[:, 2], co[:, 0] / 1.35))
    small = np.hypot((co[:, 0] * 1.1) % 1 - 0.5, (co[:, 2] * 1.1) % 1 - 0.5) < 0.2
    return dict(one=1.0 * ((edge < 0.62) & (edge > 0.14)), two=1.0 * ((np.abs(r - 0.75 - 0.14 * petal) < 0.09) | (np.abs(edge - 0.62) < 0.05) | ((edge < 0.5) & (edge > 0.26) & small)), three=1.0 * ((r < 0.34 + 0.08 * petal) | ((r > 1.15) & (edge > 0.7) & small)), soot=0.3, damp=0.4 * step(0.3, 0.6, soft(co, 0.5, 6, 3)))


def hanging(bm, cell):
    """Nailed at seven points: it sags between them, hangs in flutes and keeps its fringe."""
    nx, nz = 150, 96
    skins = []
    for flip in (0, 1):
        g = []
        for z in np.linspace(-2.1, 2.1, nz):
            t = (z + 2.1) / 4.2
            row = []
            for x in np.linspace(-3.3, 3.3, nx):
                span = abs(math.sin((x + 3.3) / 6.6 * math.pi * 6))
                row.append(bm.verts.new((x, -0.14 - 0.10 * span * t - 0.09 * math.sin(x * 2.1 + 0.7) * (1 - t) - 0.06 * (1 - flip), z - 0.17 * span * t**3)))
            g.append(row)
        skins.append(g)
    cloth_faces(bm, *skins)
    for i in range(1, nx, 3):
        x, y, z = skins[0][0][i].co
        tube(bm, [(x, y + 0.03, z + 0.03), (x + 0.02 * math.sin(i), y + 0.03, z - 0.14), (x + 0.04 * math.sin(i), y + 0.04, z - 0.30)], [0.02, 0.03, 0.042], 5)
    for i in range(7):
        lathe_y(bm, [(0.0, -0.1), (0.07, 0.0), (0.07, 0.03), (0.0, 0.06)], -3.25 + i * 6.5 / 6, -0.20, 2.0, 10)


part("WallCarpet", cloth("#5D302C", "#2E3438", "#8A7A55", "#74443A", dust=0.25), hanging, voxel=None, cell=0.05, texels=66, hidden={3: 0.05}, real=1900, relief=lambda co, n: 0.02 * (n[:, 1] < -0.4) * np.maximum(carpet_dyes(co, n)["two"], carpet_dyes(co, n)["three"]), paint=carpet_dyes)

# --- Small things -------------------------------------------------------------------------------------------------------------------


def samovar(bm, cell):
    lathe(bm, [(0, 0.10), (0.34, 0.10), (0.36, 0.16), (0.22, 0.20), (0.15, 0.30), (0.17, 0.36), (0.30, 0.46), (0.40, 0.72), (0.46, 1.08), (0.44, 1.22), (0.51, 1.28), (0.51, 1.32), (0.40, 1.38), (0.24, 1.44), (0.20, 1.50), (0.20, 1.64), (0.28, 1.70), (0.28, 1.75), (0.18, 1.75), (0, 1.72)], 48)
    box(bm, (-0.34, -0.34, 0.03), (0.34, 0.34, 0.12))
    for x in (-0.28, 0.28):
        for y in (-0.28, 0.28):
            lathe(bm, [(0, 0), (0.06, 0), (0.08, 0.04), (0.05, 0.08), (0, 0.08)], 12, (x, y, 0))
    tube(bm, [(0, -0.36, 0.60), (0, -0.58, 0.60), (0, -0.66, 0.57), (0, -0.67, 0.46)], [0.055, 0.05, 0.05, 0.04], 12)
    lathe(bm, [(0, 0.55), (0.06, 0.55), (0.06, 0.70), (0.03, 0.72), (0.03, 0.78), (0, 0.78)], 12, (0, -0.56, 0))
    tube(bm, [(-0.09, -0.56, 0.80), (-0.03, -0.56, 0.86), (0.03, -0.56, 0.86), (0.09, -0.56, 0.80), (0, -0.56, 0.76), (-0.09, -0.56, 0.80)], 0.018, 8)
    for s in (-1, 1):
        tube(bm, [(s * 0.42, 0, 1.14), (s * 0.60, 0, 1.20), (s * 0.68, 0, 1.06), (s * 0.60, 0, 0.92), (s * 0.42, 0, 0.90)], [0.03, 0.035, 0.055, 0.035, 0.03], 12)
    for z in (0.66, 1.02):
        lathe(bm, [(0.36 + 0.15 * (z - 0.5), z - 0.02), (0.41 + 0.16 * (z - 0.5), z), (0.36 + 0.15 * (z - 0.5), z + 0.02)], 48)


part("Samovar", steel(paint=None, base="#7A6A4C", polish="#9A8E6C"), samovar, voxel=None, cell=0.03, texels=120, real=1500, relief=lambda co, n: -0.03 * np.exp(-((co[:, 0] - 0.3) / 0.12) ** 2 - ((co[:, 2] - 0.9) / 0.14) ** 2) * (co[:, 1] < 0), paint=lambda co, n: dict(three=0.35, soot=0.2, rust=0.05))
part("OilLamp", plain("#7B776A", 0.3, 0.4), several(lambda bm, cell: lathe(bm, [(0, 0), (0.25, 0), (0.25, 0.03), (0.20, 0.07), (0.09, 0.12), (0.07, 0.18), (0.10, 0.21), (0.07, 0.24), (0.10, 0.28), (0.25, 0.37), (0.27, 0.45), (0.23, 0.53), (0.12, 0.58), (0.12, 0.66), (0.10, 0.68), (0.18, 0.82), (0.15, 0.98), (0.09, 1.10), (0.085, 1.40), (0.065, 1.40), (0.06, 1.1), (0, 1.1)], 36), rod([(0.10, 0, 0.62), (0.24, 0, 0.62)], 0.018, 8), lambda bm, cell: lathe(bm, [(0, 0.58), (0.05, 0.58), (0.05, 0.66), (0, 0.66)], 12, (0.25, 0, 0))), voxel=None, cell=0.03, texels=110, real=620)


def jar(bm, cell, x, y, h=0.85, r=0.27):
    lathe(bm, [(0, 0), (r * 0.9, 0), (r, 0.03), (r, h * 0.66), (r * 0.93, h * 0.78), (r * 0.72, h * 0.86), (r * 0.72, h), (0, h)], 28, (x, y, 0))


JARS = ((-0.95, -0.4, 0.95), (-0.32, -0.48, 0.95), (0.28, -0.38, 0.72), (0.82, -0.45, 0.95))
part("Jars", plain("#5B5F47", 0.2, 0.5), several(*[lambda bm, cell, j=j: jar(bm, cell, *j) for j in JARS]), voxel=None, cell=0.03, texels=90, real=900, paint=dusty,
     extras=[(several(*[lambda bm, cell, j=j: lathe(bm, [(0, j[2] - 0.06), (0.225, j[2] - 0.06), (0.235, j[2] - 0.02), (0.215, j[2]), (0.225, j[2] + 0.03), (0.20, j[2] + 0.05), (0.17, j[2] + 0.035), (0, j[2] + 0.03)], 26, (j[0], j[1], 0)) for j in JARS]), H.RUST)])


def pot(x, y, r, h, lid=False):
    return lambda bm, cell: lathe(bm, [(0, 0), (r * 0.88, 0), (r * 0.98, 0.04), (r, 0.10), (r, h - 0.02), (r * 1.06, h), (r * 1.07, h + 0.03), (r * 0.98, h + 0.045), *([(r * 0.9, h + 0.07), (r * 0.5, h + 0.13), (0.06, h + 0.16), (0.05, h + 0.20), (0.10, h + 0.24), (0.08, h + 0.29), (0, h + 0.30)] if lid else [(r * 0.93, h), (r * 0.92, 0.10), (0, 0.08)])], 36, (x, y, 0))


ENAMEL = steel(paint="#74868A", base="#3B2E28", grain=0.4)
part("Pots", ENAMEL, several(pot(-0.55, -0.6, 0.48, 0.62, True), pot(0.55, -0.5, 0.38, 0.45), *[rod([(x + s * r, y, h), (x + s * (r + 0.13), y, h), (x + s * (r + 0.13), y, h - 0.14), (x + s * r, y, h - 0.14)], 0.03, 8, 1) for x, y, r, h in ((-0.55, -0.6, 0.48, 0.5), (0.55, -0.5, 0.38, 0.38)) for s in (-1, 1)]), voxel=None, cell=0.03, texels=100, real=1000, paint=lambda co, n: dict(one=0.9 + 0.2 * soft(co, 2.0, 5, 3) - 0.5 * foot(co, 0.06), soot=0.2 * foot(co, 0.3) + 0.1))
part("Bucket", steel(paint=None, base="#76736A"), several(lambda bm, cell: lathe(bm, [(0, 0.07), (0.37, 0.06), (0.37, 0.0), (0.41, 0.0), (0.42, 0.05), (0.455, 0.30), (0.475, 0.32), (0.47, 0.35), (0.525, 0.78), (0.545, 0.80), (0.54, 0.83), (0.56, 1.02), (0.60, 1.03), (0.61, 1.06), (0.58, 1.09), (0.54, 1.06), (0.40, 0.12), (0, 0.10)], 40), rod([(0.59, 0, 0.98), (0.62, -0.35, 0.72), (0.0, -0.80, 0.48), (-0.62, -0.35, 0.72), (-0.59, 0, 0.98)], 0.028, 8, 2), lambda bm, cell: tube(bm, [(0.16, -0.785, 0.485), (-0.16, -0.785, 0.485)], 0.06, 12), boxes(((0.52, -0.09, 0.84), (0.62, 0.09, 1.0)), ((-0.62, -0.09, 0.84), (-0.52, 0.09, 1.0)))), voxel=None, cell=0.035, texels=88, real=820, relief=lambda co, n: -0.05 * np.exp(-((co[:, 0] + 0.35) / 0.18) ** 2 - ((co[:, 2] - 0.55) / 0.16) ** 2) * (co[:, 1] < 0), paint=lambda co, n: dict(rust=0.4 * foot(co, 0.25), soot=0.1))
part("Plates", ENAMEL, several(*[lambda bm, cell, x=x, y=y, z=z, r=r: lathe(bm, [(0, z), (r * 0.52, z), (r * 0.62, z + 0.03), (r, z + 0.09), (r * 1.01, z + 0.115), (r * 0.62, z + 0.06), (r * 0.5, z + 0.03), (0, z + 0.03)], 36, (x, y, 0)) for x, y, z, r in ((-0.6, 0, 0, 0.42), (-0.57, 0.02, 0.06, 0.42), (0.62, 0.15, 0, 0.40))], *[several(pot(x, -0.35, 0.17, 0.30), rod([(x + 0.16, -0.35, 0.25), (x + 0.29, -0.35, 0.24), (x + 0.28, -0.35, 0.10), (x + 0.16, -0.35, 0.07)], 0.022, 8, 1)) for x in (0.15, 1.05)]), voxel=None, cell=0.03, texels=110, real=1100, paint=lambda co, n: dict(one=0.94 + 0.14 * soft(co, 3, 5, 3), soot=0.12))


def radio(bm, cell):
    out = [(-1.05, 0.08), (1.05, 0.08), (1.05, 1.15), (0.98, 1.32), (0.80, 1.40), (-0.80, 1.40), (-0.98, 1.32), (-1.05, 1.15)]
    obj = solid("Radio", lambda b: extrude(b, out, -0.85, 0.0, "y"))
    cut(obj, lambda b: extrude(b, [(-0.90, 0.56), (0.90, 0.56), (0.90, 1.12), (0.78, 1.26), (-0.78, 1.26), (-0.90, 1.12)], -1.0, -0.76, "y"))
    cut(obj, lambda b: box(b, (-0.52, -1.0, 0.20), (0.52, -0.80, 0.44)))
    bm.from_mesh(obj.data)
    L.bpy.data.objects.remove(obj)
    box(bm, (-1.12, -0.90, 0), (1.12, 0, 0.10))
    for x in (-0.45, 0, 0.45):
        box(bm, (x - 0.025, -0.83, 0.54), (x + 0.025, -0.76, 1.28))


carve("Radio", VARNISH, radio, 620, voxel=0.018, arris=0.014, texels=96, hidden={3: 0.2}, paint=painted(0.92, 14),
      extras=[(boxes(((-0.92, -0.79, 0.54), (0.92, -0.75, 1.27))), cloth("#8A7D62", dust=0.2)), (several(boxes(((-0.52, -0.825, 0.2), (0.52, -0.80, 0.44)), ((0.14, -0.845, 0.2), (0.16, -0.82, 0.44)))), plain("#A19A78", 0.3, 0.4)), (several(*[lambda bm, cell, x=x: lathe_y(bm, [(0, 0), (0.13, 0), (0.13, 0.05), (0.10, 0.07), (0.09, 0.15), (0, 0.16)], x, -0.85, 0.32, 18) for x in (-0.76, 0.76)]), plain("#4A3B2B", 0.5, 0.3))])
carve("WallClock", VARNISH, several(boxes(((-0.5, -0.30, 0.02), (0.5, 0, 1.25)), ((-0.58, -0.36, -0.04), (0.58, 0, 0.07))), fret([(-0.74, 1.20), (0.74, 1.20), (0.66, 1.40), (0.30, 1.62), (0.18, 1.86), (0, 1.98), (-0.18, 1.86), (-0.30, 1.62), (-0.66, 1.40)], [ring(0, 1.62, 0.09, 8), *[drop(s * 0.36, 1.38, 0.07) for s in (-1, 1)]], -0.40, -0.26), lambda bm, cell: lathe_y(bm, [(0.40, -0.02), (0.47, 0.0), (0.47, 0.05), (0.41, 0.07), (0.40, 0.02)], 0, -0.30, 0.64, 32)), 620, voxel=0.02, arris=0.013, texels=100, paint=painted(0.88, 15),
      extras=[(lambda bm, cell: lathe_y(bm, [(0, 0), (0.40, 0), (0.40, 0.025), (0, 0.03)], 0, -0.30, 0.64, 32), plain("#A8A18B", 0.5, 0.3)), (several(boxes(((-0.02, -0.355, 0.64), (0.02, -0.335, 0.95)), ((-0.02, -0.355, 0.42), (0.02, -0.335, 0.64))), *[rod([(0.33 * math.cos(a), -0.335, 0.64 + 0.33 * math.sin(a)), (0.37 * math.cos(a), -0.335, 0.64 + 0.37 * math.sin(a))], 0.014, 5) for a in np.linspace(0, math.tau, 12, endpoint=False)], rod([(-0.25, -0.18, 0.05), (-0.25, -0.18, -1.5)], 0.014, 5), rod([(0.25, -0.18, 0.05), (0.25, -0.18, -2.3)], 0.014, 5), *[lambda bm, cell, x=x, z=z: lathe(bm, [(0, z - 0.62), (0.05, z - 0.60), (0.09, z - 0.5), (0.10, z - 0.30), (0.075, z - 0.12), (0.03, z - 0.04), (0, z)], 16, (x, -0.18, 0)) for x, z in ((-0.25, -1.5), (0.25, -2.3))]), H.RUST)])


def faces(co, n):
    """Portraits gone brown: a pale oval on a dark coat, nobody's face."""
    tone = np.full(len(co), 0.62)
    for x, z, w, h in FRAMES:
        u, v = (co[:, 0] - x) / w, (co[:, 2] - z) / h
        near = (np.abs(u) < 0.5) & (np.abs(v) < 0.5)
        coat = near & (v < -0.02 - 1.6 * u * u) & (np.abs(u) < 0.34)
        head = near & ((u / 0.13) ** 2 + ((v - 0.12) / 0.15) ** 2 < 1)
        tone = np.where(head, 1.0, np.where(coat, 0.12, tone))
    return dict(one=tone + 0.12 * soft(co, 1.5, 8, 3), soot=0.05)


FRAMES = ((-1.15, 0.0, 1.0, 1.3), (0.05, 0.12, 0.85, 1.1), (1.1, -0.08, 0.95, 1.2))


def picture_frame(x, z, w, h):
    """A mitred moulding round a photograph."""

    def base(bm, cell):
        at = lambda e, y: [(x + s * (w / 2 - e), y, z + t * (h / 2 - e)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # noqa: E731
        rows = [at(0.0, 0.0), at(0.0, -0.09), at(0.025, -0.12), at(0.05, -0.10), at(0.07, -0.13), at(0.10, -0.12), at(0.13, -0.06), at(0.13, 0.0)]
        vs = [[bm.verts.new(p) for p in r] for r in rows]
        for a, b in zip(vs, [*vs[1:], vs[0]]):
            for i in range(4):
                bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))

    return base


part("Photographs", VARNISH, several(*[picture_frame(*f) for f in FRAMES]), voxel=None, cell=0.03, texels=90, hidden={3: 0.1}, paint=painted(0.9, 16))
part("Prints", cloth("#4A3F31", "#8F836B", weave=60, dust=0.2), boxes(*[((x - w / 2 + 0.1, -0.06, z - h / 2 + 0.1), (x + w / 2 - 0.1, -0.03, z + h / 2 - 0.1)) for x, z, w, h in FRAMES]), voxel=None, cell=0.03, texels=90, hidden={3: 0.1}, paint=faces)
BOOKS = [(0.0, 0.0, 0.0, 4, "#5D3B34"), (0.02, 0.03, 0.17, -7, "#44503F"), (-0.03, 0.0, 0.32, 12, "#3F4A57")]
for i, (_, _, _, _, tint) in enumerate(BOOKS):
    carve(f"Book{i + 1}", cloth(tint, weave=50, dust=0.3), lambda bm, cell: (box(bm, (-0.42, -0.30, 0), (0.42, 0.27, 0.025)), box(bm, (-0.42, -0.30, 0.13), (0.42, 0.27, 0.155)), extrude(bm, [(0.24, 0.0), (0.29, 0.015), (0.315, 0.05), (0.315, 0.105), (0.29, 0.14), (0.24, 0.155)], -0.42, 0.42, "x"), *[box(bm, (x - 0.02, 0.27, 0.02), (x + 0.02, 0.33, 0.135)) for x in (-0.26, 0.26)]), 200, voxel=0.012, arris=0.01, texels=100, extras=[(boxes(((-0.39, -0.28, 0.02), (0.39, 0.27, 0.135))), plain("#9C927A", 0.9, 0.3))])


def suitcase(bm, cell):
    wall_ = ((-1.4, -1.9, 0), (1.4, 0, 0.09)), ((-1.4, -1.9, 0), (1.4, -1.80, 0.62)), ((-1.4, -0.10, 0), (1.4, 0, 0.62)), ((-1.4, -1.9, 0), (-1.30, 0, 0.62)), ((1.30, -1.9, 0), (1.4, 0, 0.62))
    boxes(*wall_)(bm, cell)
    extrude(bm, [(0.02, 0.62), (0.12, 0.60), (0.77, 2.42), (0.38, 2.55), (0.34, 2.46), (0.62, 2.34)], -1.4, 1.4, "x")
    for x in (-1.30, 1.4):
        extrude(bm, [(0.06, 0.62), (0.70, 2.36), (0.36, 2.48), (-0.12, 0.74)], x - 0.10, x, "x")
    for x in (-0.85, 0.85):  # straps, bumpers, the handle
        box(bm, (x - 0.09, -1.95, 0.02), (x + 0.09, -1.86, 0.62))
        box(bm, (x - 0.13, -1.99, 0.38), (x + 0.13, -1.90, 0.54))
    for x in (-1.4, 1.4):
        for y in (-1.9, 0.0):
            lathe(bm, [(0, -0.01), (0.12, -0.01), (0.14, 0.04), (0.14, 0.16), (0.09, 0.22), (0, 0.22)], 14, (x * 0.97, y * 0.97 - 0.03, 0))
    tube(bm, [(-0.35, -1.9, 0.34), (-0.30, -2.06, 0.30), (0.30, -2.06, 0.30), (0.35, -1.9, 0.34)], 0.05, 10)


carve("Suitcase", cloth("#644C36", "#3B2D22", weave=40, dust=0.25), suitcase, 1100, voxel=0.03, arris=0.02, texels=74, paint=lambda co, n: dict(one=1.0 * ((np.abs(np.abs(co[:, 0]) - 0.85) < 0.13) & (co[:, 1] < -1.88) | (np.abs(co[:, 0]) > 1.27) & (co[:, 2] < 0.23)), soot=0.12))
carve("Clothes", cloth("#7C7565", "#4F5A60", "#6A4640", dust=0.2), lambda bm, cell: (box(bm, (-1.2, -1.72, 0.08), (0.2, -0.2, 0.44), 0.12), box(bm, (-1.15, -1.66, 0.42), (0.1, -0.3, 0.74), 0.12), box(bm, (0.0, -1.6, 0.08), (1.25, -0.25, 0.60), 0.2), tube(bm, [(0.8, -0.9, 0.62), (0.78, -1.6, 0.74), (0.72, -2.0, 0.62), (0.70, -2.3, 0.30)], [0.26, 0.24, 0.20, 0.17], 14)), 1300, voxel=0.04, arris=0.05, texels=74, hidden={4: 0.1}, relief=lambda co, n: 0.07 * np.abs(np.sin(co[:, 0] * 4 + 2.4 * soft(co, 0.9, 3, 2))) ** 0.7 - 0.04 + 0.05 * soft(co, 1.6, 5, 3), paint=lambda co, n: dict(one=1.0 * (co[:, 0] > 0.1), two=1.0 * (co[:, 1] < -1.75), soot=0.12))


def valenki(bm, cell):
    for x, y, lean in ((-0.38, 0.0, 0.0), (0.36, 0.12, 0.10)):
        tube(bm, [(x, y - 0.62, 0.17), (x, y - 0.45, 0.21), (x, y - 0.15, 0.25), (x, y + 0.05, 0.36), (x + lean * 0.4, y + 0.08, 0.8), (x + lean, y + 0.08, 1.45)], [0.12, 0.19, 0.23, 0.27, 0.25, 0.29], 22)
        sole = [(x + (0.24 + 0.02 * math.sin(2 * t)) * math.cos(t), y - 0.2 + 0.52 * math.sin(t)) for t in np.linspace(0, math.tau, 28, endpoint=False)]
        extrude(bm, sole, 0.0, 0.10, "z")
        tube(bm, [(x + lean + 0.29 * math.cos(t), y + 0.08 + 0.29 * math.sin(t), 1.44) for t in np.linspace(0, math.tau, 21)], 0.035, 8)


carve("FeltBoots", cloth("#66605A", weave=14, dust=0.3), valenki, 900, voxel=0.026, arris=0.0, texels=92, relief=lambda co, n: 0.03 * np.abs(np.sin(co[:, 2] * 7 + 2 * soft(co, 1.2, 4, 2))) * (co[:, 2] > 0.3) * (co[:, 2] < 0.95) + 0.02 * soft(co, 2.2, 5, 3), paint=lambda co, n: dict(damp=0.8 * foot(co, 0.12)))
peg = lambda x: (lambda bm, cell: tube(bm, [(x, -0.05, 0.03), (x, -0.24, 0.05), (x, -0.40, 0.13), (x, -0.44, 0.20)], [0.055, 0.042, 0.05, 0.075], 12))  # noqa: E731
carve("CoatRack", wood(paint="#6B4236", **OAK), several(fret([(-1.9, -0.12), (-1.8, -0.2), *[(x, -0.22 + 0.06 * abs(math.sin(x * 3.14))) for x in np.linspace(-1.7, 1.7, 40)], (1.8, -0.2), (1.9, -0.12), (1.9, 0.14), *[(x, 0.22 + 0.10 * abs(math.cos(x * 1.57))) for x in np.linspace(1.8, -1.8, 40)], (-1.9, 0.14)], [], -0.11, 0.0), *[peg(x) for x in (-1.5, -0.5, 0.5, 1.5)]), 520, voxel=0.022, arris=0.015, texels=78, hidden={3: 0.1}, paint=painted(0.78, 18))


def quilted(bm, cell):
    """A work jacket on its hook, arms hanging, open down the front."""
    m = 40

    def ring_(z, w, d, y, gap):
        a = np.linspace(0, math.tau, m, endpoint=False)
        front = np.exp(-(((a - 1.5 * math.pi) / 0.22) ** 2)) * gap
        return np.stack([w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.8, y + d * np.sin(a) * (1 - front), np.full(m, z)], axis=1)

    loft(bm, [ring_(0.02, 0.14, 0.12, -0.34, 0), ring_(-0.10, 0.36, 0.18, -0.34, 0.2), ring_(-0.26, 0.62, 0.23, -0.34, 0.5), ring_(-0.7, 0.76, 0.29, -0.33, 0.7), ring_(-1.8, 0.80, 0.28, -0.31, 0.8), ring_(-3.05, 0.94, 0.33, -0.30, 0.9), ring_(-3.15, 0.92, 0.31, -0.30, 0.9)])
    tube(bm, [(0.26, -0.52, -0.16), (0.27, -0.30, 0.04), (0.0, -0.16, 0.12), (-0.27, -0.30, 0.04), (-0.26, -0.52, -0.16)], [0.06, 0.09, 0.09, 0.09, 0.06], 10)
    for s in (-1, 1):
        tube(bm, [(s * 0.44, -0.34, -0.24), (s * 0.80, -0.36, -0.75), (s * 0.94, -0.42, -1.5), (s * 0.97, -0.50, -2.2), (s * 0.95, -0.56, -2.65)], [0.24, 0.25, 0.23, 0.21, 0.20], 18)
        tube(bm, [(s * 0.95, -0.555, -2.60), (s * 0.95, -0.57, -2.74)], 0.225, 18)
        box(bm, (s * 0.46 - 0.22, -0.64, -2.55), (s * 0.46 + 0.22, -0.54, -2.05))
        tube(bm, [(s * 0.10, -0.42, -0.35), (s * 0.13, -0.38, -1.7), (s * 0.18, -0.36, -3.1)], 0.05, 8)


carve("WorkJacket", cloth("#50524A", weave=22, dust=0.25), quilted, 1900, voxel=0.036, arris=0.0, texels=76, hidden={3: 0.3}, relief=lambda co, n: 0.05 * np.abs(np.sin(co[:, 0] * 8.5)) ** 0.6 * (np.abs(co[:, 0]) < 0.8) + 0.045 * np.sin(co[:, 2] * 5 + 3 * soft(co, 0.8, 5, 2)) * (np.abs(co[:, 0]) > 0.72) + 0.03 * soft(co, 1.1, 5, 3) - 0.02, paint=lambda co, n: dict(damp=0.4 * step(-2.5, -3.1, co[:, 2]), soot=0.1))


def kindling(bm, cell):
    """Split billets: a wedge of round log each, bark on the back."""
    for x, z, a, dy in ((-0.8, 0.2, 0.3, 0), (-0.3, 0.2, 1.5, 0.1), (0.2, 0.2, 2.2, -0.1), (0.7, 0.2, 0.9, 0.05), (-0.55, 0.52, 2.9, 0.05), (0.0, 0.54, 0.1, -0.1), (0.45, 0.52, 1.2, 0.1), (-0.2, 0.86, 4.0, 0)):
        wedge = [(0, -0.20), *[(0.27 * math.cos(t), -0.10 + 0.32 * math.sin(t)) for t in np.linspace(0.35, math.pi - 0.35, 7)]]
        c, s = math.cos(a), math.sin(a)
        extrude(bm, [(x + u * c - v * s, z + u * s + v * c) for u, v in wedge], -0.9 + dy, 0.9 + dy, "y")


carve("Kindling", wood(**RAW), kindling, 900, voxel=0.028, arris=0.02, texels=76, relief=GRAIN(21, 1, 0.022), paint=lambda co, n: dict(broken=1.0 * (np.abs(n[:, 1]) > 0.7), two=0.5))


def icon(bm, cell):
    boxes(((-0.50, -0.08, 0.04), (0.50, 0, 1.36)))(bm, cell)
    picture_frame(0, 0.70, 1.10, 1.40)(bm, cell)
    lathe_y(bm, [(0.20, -0.03), (0.21, 0.03), (0.27, 0.03), (0.28, -0.03)], 0, -0.08, 0.92, 28)  # a halo and a bowed shape in beaten tin
    lathe_y(bm, [(0, 0.05), (0.09, 0.04), (0.14, -0.02)], 0, -0.08, 0.90, 20)
    extrude(bm, [(-0.34, 0.16), (0.34, 0.16), (0.30, 0.5), (0.16, 0.74), (-0.16, 0.74), (-0.30, 0.5)], -0.12, -0.06, "y")


part("Icon", wood(paint="#6B5433", **OAK), icon, voxel=None, cell=0.04, texels=100, hidden={3: 0.1}, real=700, paint=lambda co, n: dict(one=0.8 + 0.3 * soft(co, 1.6, 5, 3), soot=0.35))


def towel(bm, cell):
    """An embroidered towel over the icon: two falls of folded linen, fringed."""
    nx, nz = (13, 15) if cell is None else (40, 130)
    for s in (-1, 1):
        skins = []
        for flip in (0, 1):
            g = [[bm.verts.new((s * (0.62 + u * 0.55 + 0.18 * t), -0.16 - 0.06 * math.sin(u * 10 + 1) * (0.4 + 0.6 * t) - 0.05 * flip, 1.62 - 0.12 * u * (1 - t) - 2.7 * t)) for u in np.linspace(0, 1, nx)] for t in np.linspace(0, 1, nz)]
            skins.append(g)
        cloth_faces(bm, *(skins if s < 0 else skins[::-1]))
        for i in range(1, nx, 2 if cell is None else 3):
            x, y, z = skins[0][-1][i].co
            tube(bm, [(x, y, z + 0.03), (x, y, z - 0.10), (x, y, z - 0.22)], [0.014, 0.02, 0.03], 5)
    tube(bm, [(-0.66, -0.17, 1.60), (-0.3, -0.18, 1.68), (0.3, -0.18, 1.68), (0.66, -0.17, 1.60)], [0.09, 0.075, 0.075, 0.09], 12)


stitch = lambda co: 1.0 * (co[:, 2] < -0.35) * ((np.abs((co[:, 0] * 5) % 1 - 0.5) + np.abs((co[:, 2] * 4) % 1 - 0.5)) < 0.36)  # noqa: E731
part("IconTowel", cloth("#B1AC9C", "#7A3A34", dust=0.2), towel, voxel=None, cell=0.04, texels=84, hidden={3: 0.1}, relief=lambda co, n: 0.012 * stitch(co), paint=lambda co, n: dict(one=stitch(co), soot=0.1))
part("GlassFall", plain("#59625F", 0.16, 0.6), lambda bm, cell: [extrude(bm, [(x + r * math.cos(a + t), y + r * f * math.sin(a + t)) for t, f in ((0, 1), (1.7, 0.6), (3.4, 0.9), (4.8, 0.5))], 0.02, 0.05, "z", None) for x, y, r, a in ((np.random.default_rng(i).uniform(-1.6, 1.6), -abs(np.random.default_rng(i + 50).normal(0, 0.9)), np.random.default_rng(i + 90).uniform(0.05, 0.24), i) for i in range(26))], voxel=None, cell=0.1, texels=60, flat=True)
carve("FallenBoard", wood(paint="#A19D8E", **RAW), several(lambda bm, cell: extrude(bm, [(-3.1, -0.42), (2.7, -0.42), (2.95, -0.25), (2.75, -0.1), (3.1, 0.05), (2.8, 0.2), (2.9, 0.42), (-3.0, 0.42), (-3.1, 0.2)], -0.075, 0.075, "z"), bolts([(-2.8, y, 0.07) for y in (-0.2, 0.2)], 0.03, 0.06)), 320, voxel=0.026, arris=0.025, texels=64, relief=GRAIN(19, 0, 0.018), paint=painted(0.62, 19))
slats = [r for i, z in enumerate((0.06, 0.62, 1.18)) for r in (((-1.3, -1.7, z), (1.3 - 0.03 * i, -1.6, z + 0.46)), ((-1.3 + 0.03 * i, -0.1, z), (1.3, 0, z + 0.46)), ((-1.3, -1.6, z), (-1.2, -0.1, z + 0.46)), ((1.2, -1.6, z), (1.3, -0.1, z + 0.46)))]
carve("Crate", wood(**RAW), several(boxes(*slats, *[((-1.2, -1.6 + 0.38 * i, 0), (1.2, -1.26 + 0.38 * i, 0.09)) for i in range(4)], *[((x - 0.14, y - 0.06, 0), (x + 0.14, y + 0.06, 1.68)) for x in (-1.05, 1.05) for y in (-1.74, 0.04)]), bolts([(x + u, -1.80, z) for x in (-1.05, 1.05) for u in (-0.06, 0.06) for z in (0.25, 0.85, 1.4)], 0.03, 0.02)), 900, voxel=0.028, arris=0.02, texels=66, relief=GRAIN(20, 0, 0.014), paint=dusty)

# --- Put together ----------------------------------------------------------------------------------------------------------------------


def large(atlas):
    one = lambda name, *rows: [L.Piece(name, atlas).add(*rows[0])] if len(rows) == 1 else [many(L.Piece(name, atlas), rows)]  # noqa: E731

    def many(k, rows):
        for r in rows:
            k.add(*r)
        return k

    yield from one("Room_Stove_01", ("Stove",), ("StoveIron",), ("StoveBoard", (0, -6.75, 2.86)))
    yield from one("Room_Table_01", ("KitchenTable",), ("TableCloth",))
    yield from one("Room_Table_02", ("KitchenTable",))
    yield from one("Room_Bench_01", ("LongBench",))
    yield from one("Room_Chair_01", ("Chair",))
    yield from one("Room_Bed_01", ("Bed",), ("Bedding",))
    yield from one("Room_Wardrobe_01", ("Wardrobe",), ("WardrobeDoor", (2.18, -2.09, 0.5), (0, 0, 62)))
    yield from one("Room_Commode_01", ("Commode",))
    yield from one("Room_Chest_01", ("Chest",))
    yield from one("Room_Runner_01", ("Runner",))
    yield from one("Room_Kilim_01", ("Kilim",))
    yield from one("Room_Carpet_01", ("WallCarpet",))
    yield from one("Room_Crate_01", ("Crate",))


def small(atlas):
    for name, *rows in (
        ("Room_Shelf_01", ("WallShelf",), ("Jars", (-0.75, 0, 0.12)), ("Pots", (0.95, 0.1, 0.12)), ("Jars", (0.6, 0, 1.47))),
        ("Room_Samovar_01", ("Samovar",)), ("Room_Lamp_01", ("OilLamp",)), ("Room_Jars_01", ("Jars",)), ("Room_Pots_01", ("Pots",)), ("Room_Bucket_01", ("Bucket",)), ("Room_Plates_01", ("Plates",)),
        ("Room_Radio_01", ("Radio",)), ("Room_Clock_01", ("WallClock",)), ("Room_Photos_01", ("Photographs",), ("Prints",)),
        ("Room_Books_01", *[(f"Book{i + 1}", b[:3], (0, 0, b[3])) for i, b in enumerate(BOOKS)]), ("Room_Suitcase_01", ("Suitcase",), ("Clothes",)), ("Room_Boots_01", ("FeltBoots",)),
        ("Room_Coats_01", ("CoatRack",), ("WorkJacket", (-0.5, 0, 0)), ("WorkJacket", (1.5, 0, 0), (0, 0, 8))), ("Room_Kindling_01", ("Kindling",)), ("Room_Icon_01", ("Icon",), ("IconTowel",)),
        ("Room_Glass_01", ("GlassFall",)), ("Room_Board_01", ("FallenBoard", (0, 0, 0.1))),
    ):
        k = L.Piece(name, atlas)
        for r in rows:
            k.add(*r)
        yield k


group("Room_Large", ["Stove", "StoveIron", "StoveBoard", "KitchenTable", "TableCloth", "LongBench", "Chair", "Bed", "Bedding", "Wardrobe", "WardrobeDoor", "Commode", "Chest", "Runner", "Kilim", "WallCarpet", "Crate"], large)
group("Room_Small", ["WallShelf", "Samovar", "OilLamp", "Jars", "Pots", "Bucket", "Plates", "Radio", "WallClock", "Photographs", "Prints", "Book1", "Book2", "Book3", "Suitcase", "Clothes", "FeltBoots", "CoatRack", "WorkJacket", "Kindling", "Icon", "IconTowel", "GlassFall", "FallenBoard"], small)

HOME = [("Izba_Logs", f"Izba_A_{e}", (0, 0, 0), 0) for e in ("Front", "Right", "Left", "Cross", "Floor", "Ceil")] + [("Izba_Trim", f"Izba_A_{e}", (0, 0, 0), 0) for e in ("WinFront", "WinRight", "WinLeft")]
HOME += [("Room_Large", f"Room_{n}_01", (x, y, 3.72 + z), t) for n, x, y, z, t in (("Stove", 5.0, 5.0, 0, 0), ("Table", -5.6, -13.6, 0, 180), ("Bench", -5.6, -15.4, 0, 180), ("Chair", -7.2, -7.8, 0, 15), ("Chair", -3.4, -8.4, 0, -24), ("Bed", 8.4, -15.3, 0, 180), ("Wardrobe", -10.4, -5.6, 0, 90), ("Commode", 3.2, -15.4, 0, 180), ("Runner", -6.2, -0.6, 0, 3), ("Kilim", 3.4, -6.0, 0, -6), ("Carpet", 10.35, -5.6, 5.4, -90), ("Chest", -0.6, -1.2, 0, 24))]
HOME += [("Room_Small", f"Room_{n}_01", (x, y, 3.72 + z), t) for n, x, y, z, t in (("Shelf", -1.6, 5.0, 4.6, 0), ("Samovar", -4.4, -12.4, 2.82, 150), ("Plates", -7.0, -12.3, 2.82, 190), ("Lamp", -5.7, -11.6, 2.82, 0), ("Icon", -9.2, -15.4, 4.9, 180), ("Clock", 0.1, 5.0, 3.6, 0), ("Photos", 3.2, -15.4, 5.0, 180), ("Radio", 3.0, -15.0, 3.24, 176), ("Suitcase", 8.4, -11.6, 2.1, 176), ("Boots", 9.6, -2.6, 0, -30), ("Bucket", 0.9, 3.6, 0, 40), ("Books", 4.5, -14.8, 3.24, 200), ("Coats", -10.4, 2.4, 6.6, 90), ("Kindling", 9.4, 4.4, 0, 0))]
DAY = dict(lamps=((-2, -12, 9, 2600, 1.5), (3, -1, 10.5, 1300, 1.5)))
SCENES["home_back"] = (HOME, (-1.5, -14.2, 9.2), (2.2, 5, 6.8), 20, (1500, 900), (52, -38), DAY["lamps"])
SCENES["stove"] = ([("Room_Large", "Room_Stove_01", (0, 0, 0), 0)], (-13, -15, 6.5), (0, -3, 3.4), 32, (1200, 900), (52, -38), DAY["lamps"])
SCENES["home_front"] = (HOME, (-1.0, 3.6, 9.4), (-1.4, -15, 6.2), 20, (1500, 900), (52, -38), DAY["lamps"])

if __name__ == "__main__":
    main()
