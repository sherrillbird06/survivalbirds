"""The train halt kit (O0), fully sculpted: every slab, tread, baluster, sleeper, rail, bolt and board
is its own shaped part (part_lib), and the kit's pieces are put together from them.

    blender -b --factory-startup --python assets/blender/scripts/build_halt.py -- parts [name ...]
    blender -b --factory-startup --python assets/blender/scripts/build_halt.py -- pieces

`parts` sculpts and bakes (build/o0/parts, about half a minute each); `pieces` packs the four atlases,
writes assets/export/Zone_Kit/halt and assets/blender/Zone_Halt_*.blend, and prints every piece's parts.

Measured from the photos in docs/references/zones/kit (1 stud = 0.28 m):
  what                      photo                          read                 built, studs
  deck over rail head       halt_63km, GOST 9238           1.10 m               3.90
  deck edge, seen face      halt_63km, by the steps        0.33 m               1.20
  trestle cap, haunched     halt_63km, under the end       ends 45% as deep     1.00, ends 0.45
  steps                     halt_63km, near flight         8 treads, 0.15 m     8 x 0.533, going 0.92
  two flights abreast       halt_63km                      1.4 m each           4.90 each
  fence post                halt_63km, by the steps        1.2 m, capped        4.30 x 0.44
  fence panel, one casting  halt_63km, by the steps        9 bars, gap = bar,   4.44 x 3.20, 9 bars,
                                                           wider end bars       end bars 0.32
  gauge                     GOST 9238, all of the USSR     1,520 mm             5.43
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

import bmesh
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
    if name in PARTS:
        raise ValueError(f"{name}: two parts share this name, and so one stored bake")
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


def weeps_from(co, places, reach):
    """The same, gathering slowly and breaking into threads: a lug's rust is no stencil."""
    thread = 0.35 + 0.65 * step(-0.25, 0.35, L.E.fractal(co + 5.1, (7.0, 7.0, 0.7), 3))
    out = np.zeros(len(co))
    for x, y, z in places:
        side = np.hypot(co[:, 0] - x, co[:, 1] - y)
        below = z - co[:, 2]
        out = np.maximum(out, np.exp(-((side / (0.13 + 0.05 * np.clip(below, 0, 1))) ** 2)) * step(-0.10, 0.30, below) * np.clip(1 - below / reach, 0, 1))
    return out * thread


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
    def base(bm, cell=None):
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


def topping(co, seed, lost, fine=True):
    """How far inside the asphalt's edge a point lies, in studs; below 0 it has broken away. It goes
    where water stands and frost works: round the lifting eyes, along the joints and at the back.
    Without `fine`, only the large holes: a game mesh frays into splinters on the rest."""
    x, y, _ = co.T
    flat = co * (1, 1, 0)
    inside = np.full(len(co), 9.0)
    for cx, cy, rx, ry in lost:
        inside = np.minimum(inside, (np.hypot((x - cx) / rx, (y - cy) / ry) - 1) * min(rx, ry))
    inside = inside + 0.34 * soft(flat, 1.3, seed, 5 if fine else 2)
    if not fine:
        return inside
    ragged = soft(flat, 1.5, seed + 21, 4)
    inside = np.minimum(inside, 2.46 - np.abs(x) - np.clip(0.06 + 0.42 * ragged, 0.0, 0.45))
    inside = np.minimum(inside, 6.0 - y - np.clip(0.10 + 0.5 * ragged, 0.0, 0.6))
    return np.minimum(inside, y + 4.88 - np.clip(0.02 + 0.10 * ragged, 0, 0.12)) + 0.05 * soft(flat, 6.5, seed + 3, 3)


def slab_deep(seed, lost):
    """The asphalt's own thickness, 2 cm, and the shallow dish feet wore down the middle."""

    def deep(co, fine):
        y, z = co[:, 1], co[:, 2]
        gone = 1 - (step(-0.03, 0.05, topping(co, seed, lost)) if fine else step(-0.10, 0.10, topping(co, seed, lost, False)))
        walked = np.exp(-(((y + 1.2) / 2.4) ** 2)) * (0.6 + 0.8 * soft(co * (1, 1, 0), 0.4, seed + 7, 2))
        return (gone * 0.075 * step(-4.98, -4.86, y) + 0.03 * np.clip(walked, 0, 1)) * step(0.32, 0.56, z)  # rims and all

    return deep


def slab_deck(seed, lost, patch):
    def deck(co, n):
        x, y, _ = co.T
        up, flat = n[:, 2] > 0.4, co * (1, 1, 0)
        inside = topping(co, seed, lost)
        worn = np.exp(-(((y + 1.4) / 2.6) ** 2)) * 0.75 + 0.15
        craze = 0.80 * (1 - step(0.05, 0.60, inside)) * step(-0.25, 0.25, soft(flat, 0.5, seed + 29, 3)) + 0.8 * step(0.18, 0.50, soft(flat, 0.42, seed + 31, 3))
        silt = np.where(inside < 0.03, 0.75 * step(-0.40, 0.0, inside) + 0.15, 0.0)
        silt = np.maximum(silt, 0.55 * edge_of(x, 2.46, 0.28))
        silt = np.maximum(silt, 0.62 * step(4.6, 5.9, y)) * step(-5.0, -4.7, y)
        mend = np.zeros(len(co))
        if patch:
            x0, y0, x1, y1 = patch
            within = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) + 0.16 * soft(flat, 1.1, seed + 53, 4)
            mend = np.clip(0.5 + 5 * within, 0, 1)  # raked out by hand: no straight edges
        return worn * (1 - 0.45 * mend) * up, craze * up * (1 - mend), silt * up, mend * up

    return deck


def slab_relief(seed, lost):
    """Sculpt only: the asphalt rolls a little, and crumbs of it lie where it broke."""

    def relief(co, n):
        up, flat = np.clip(n[:, 2], 0, 1), co * (1, 1, 0)
        gone = 1 - step(-0.06, 0.02, topping(co, seed, lost))
        crumbs = step(0.22, 0.40, soft(flat, 6.0, seed + 41, 2)) * step(0.0, 0.25, soft(flat, 1.2, seed + 43, 3))
        return up * (0.012 * soft(flat, 1.6, seed + 47, 3) + 0.045 * gone * crumbs * step(-4.8, -4.6, co[:, 1]))

    return relief


def slab_paint(seed, lost, hazard=False, bars=()):
    def paint(co, n):
        x, y, z = co.T
        up, face = n[:, 2] > 0.55, n[:, 1] < -0.55
        inside = topping(co, seed, lost)
        worn = 0.16 * soft(co, 0.55, seed, 3)
        band = np.minimum(y + 4.62, -3.96 - y)
        two = np.where(up, np.clip(0.5 + band * 14, 0, 1) * (0.55 + worn * 2.0), 0) * step(-0.02, 0.05, inside)
        nose = np.where(face | (up & (y < -5.35)), np.where(up, np.clip(0.5 + (-5.52 - y) * 14, 0, 1) * 0.45, 0.60 + worn), 0)
        three = np.zeros(len(co))
        if hazard:
            phase = np.abs(((x + z) / 0.9) % 1 - 0.5) - 0.25
            nose = np.where(face, 0, nose)
            two = np.where(face, 0.78 + worn, two)
            three = np.where(face, np.clip(0.5 + phase * 12, 0, 1) * 0.85, 0)
        screed = np.where(n[:, 2] > 0.2, np.clip(0.5 + inside * 2.2, 0, 1), 0)
        stands = step(0.16, 0.34, soft(co * (1, 1, 0), 0.42, seed + 4, 4)) * up * 0.42  # where rain stands longest
        damp = np.clip(runs(co, n) + stands + 0.30 * up * edge_of(x, 2.46, 0.4) + 0.35 * face * step(0.1, -0.5, z), 0, 1)
        # the narrow faces inside a joint hold years of black dirt; bare, they shine as a white line
        joint = step(0.35, 0.65, np.abs(n[:, 0])) * step(2.30, 2.42, np.abs(x)) * (step(0.35, 0.50, z) if hazard else step(-0.5, 0.2, z))  # slab 4 shows an end
        nose, two, three = nose * (1 - joint), two * (1 - joint), three * (1 - joint)
        screed, damp = np.maximum(screed, 0.95 * joint), np.maximum(damp, joint)
        return dict(one=nose, two=two, three=three, four=screed, damp=damp, rust=spots(co, bars, 1.3))

    return paint


def dirt(name, seed):
    """Soil, grit and dead moss trodden into a joint."""
    k = L.Coat(name, seed)
    for attribute in ("Wear", "Paint", "Hurt"):
        k.attribute(attribute)
    away, tint = k.cells(13.0)
    color = k.mix(k.ramp(k.noise(5, 7), 0.35, 0.65), *L.hexes("#3A3228", "#5F5545"))
    pebble = k.mul(k.ramp(away, 0.42, 0.30), k.ramp(k.grey(tint), 0.55, 0.60))
    color = k.mix(pebble, color, L.hexes("#8A8072")[0])
    green = k.ramp(k.noise(1.6, 8), 0.54, 0.64)
    color = k.mix(k.mul(green, 0.8), color, k.mix(k.noise(21, 4), *L.hexes("#3F4629", "#666B42")))
    k.raise_by(k.noise(17, 6), 0.05)
    k.raise_by(k.mul(pebble, k.ramp(away, 0.42, 0.0)), 0.03)
    return k.finish(color, 0.95)


def packed(seed):
    """What fills the joint on a slab's +x side: a strip of trodden dirt just under the deck, heaped
    here and washed out there. Both its long edges are buried in the slabs."""

    def base(bm, cell):
        along, across = (30, 4) if cell is None else (420, 10)
        y, x = (a.ravel() for a in np.meshgrid(np.linspace(-4.8, 5.85, along), np.linspace(2.41, 2.59, across), indexing="ij"))
        at = np.stack([x, y, 0 * x], axis=1)
        z = 0.625 - 0.09 * ((x - 2.5) / 0.09) ** 4 + 0.07 * soft(at, 0.9, seed + 61, 3) + 0.03 * soft(at, 4.0, seed + 67, 2)
        verts = [bm.verts.new(p) for p in np.stack([x, y, z], axis=1).tolist()]
        for i in range(along - 1):
            for j in range(across - 1):
                k = i * across + j
                bm.faces.new([verts[k], verts[k + 1], verts[k + across + 1], verts[k + across]])

    return base


def slab_moss(co, n):
    """Moss in the joints between slabs and along the back, where nobody walks; none on the stripe."""
    x, y, _ = co.T
    up = np.clip(n[:, 2], 0, 1)
    return up * (0.52 * edge_of(x, 2.46, 0.30) * step(-4.0, 1.0, y) + 0.55 * step(4.6, 5.9, y) + 0.12) - 0.05


def loop(x, y):
    """A lifting eye hammered flat into its pocket, its legs cast into the slab."""
    return bar([(x - 0.17, y, 0.46), (x - 0.15, y + 0.04, 0.67), (x, y + 0.13, 0.70), (x + 0.15, y + 0.04, 0.67), (x + 0.17, y, 0.46)], 0.03, 5)


# lost: where the asphalt has gone (x, y, reach, reach); patch: a square of newer asphalt (x0, y0, x1, y1)
SLABS = {
    1: dict(cuts=[((-2.55, -6.0, 0.80), (0.75, 0.42, 0.42)), ((0.9, -6.08, -0.42), (0.8, 0.22, 0.28))],
            lost=[(-2.2, 1.3, 1.0, 1.5), (1.7, 4.4, 0.55, 0.45)], patch=None,
            grooves=[(wander((-2.4, 2.6, 0.7), (1.1, 6.0, 0.7), 3), 0.022, 0.07)], bars=[(0.9, -6.0, -0.3)],
            steel=[bar([(0.1, -5.9, -0.37), (1.7, -5.9, -0.37)])]),
    2: dict(cuts=[((0.6, -6.06, 0.74), (1.15, 0.30, 0.40)), ((2.5, 5.9, 0.7), (0.6, 0.55, 0.5))],
            lost=[(1.5, -3.0, 0.95, 0.7), (-0.9, 3.3, 1.1, 1.0)], patch=None,
            grooves=[(wander((0.4, -5.9, 0.7), (-0.6, -1.0, 0.7), 5, 0.16), 0.02, 0.06)], bars=[(0.3, -6.0, 0.35), (1.1, -6.0, 0.35)],
            steel=[bar([(-0.4, -5.9, 0.42), (1.6, -5.9, 0.42)]), bar([(0.4, -5.95, 0.42), (0.4, -5.3, 0.42)]), bar([(1.05, -6.1, 0.38), (1.05, -5.3, 0.42)])]),
    3: dict(cuts=[((2.55, -5.2, 0.78), (0.30, 0.85, 0.34)), ((-1.6, -6.05, 0.75), (0.32, 0.18, 0.2))],
            lost=[(2.4, 2.9, 0.8, 1.7), (-1.7, 4.4, 0.45, 0.45)], patch=(-2.6, -1.3, -0.2, 1.5),
            grooves=[(wander((-2.4, -2.0, 0.7), (2.4, -3.1, 0.7), 8, 0.14), 0.024, 0.08)], bars=[], steel=[]),
    4: dict(cuts=[((-2.5, -6.02, 0.74), (0.55, 0.35, 0.35)), ((1.5, -6.06, -0.45), (0.6, 0.25, 0.3))],
            lost=[(-0.3, 1.8, 1.4, 0.75), (1.7, -3.2, 0.5, 0.4)], patch=None,
            grooves=[(wander((2.4, 0.3, 0.7), (0.2, 6.0, 0.7), 12, 0.15), 0.02, 0.06)], bars=[(1.5, -6.0, -0.3)], steel=[bar([(0.9, -5.9, -0.38), (2.2, -5.9, -0.38)])]),
    5: dict(cuts=[((-0.9, -6.08, 0.76), (0.45, 0.20, 0.24))],
            lost=[(-1.7, 4.4, 0.5, 0.42)], patch=None,
            grooves=[(wander((-2.4, -3.6, 0.7), (2.4, 1.4, 0.7), 17, 0.16), 0.022, 0.07), (wander((0.3, -1.0, 0.7), (-0.8, 5.9, 0.7), 19, 0.15), 0.018, 0.05)], bars=[], steel=[]),
    6: dict(cuts=[((2.5, -6.0, 0.78), (0.42, 0.30, 0.34)), ((-1.9, -6.07, -0.44), (0.5, 0.22, 0.26))],
            lost=[(2.4, -1.4, 0.7, 2.0), (-1.3, 5.6, 1.3, 0.7)], patch=(0.1, 2.0, 2.6, 4.1),
            grooves=[(wander((-2.4, 0.9, 0.7), (0.1, 2.6, 0.7), 23, 0.14), 0.02, 0.06)], bars=[(-1.9, -6.0, -0.3)], steel=[bar([(-2.3, -5.9, -0.38), (-1.3, -5.9, -0.38)])]),
}
for i, s in SLABS.items():
    pockets = [((x, y, 0.76), (0.27, 0.22, 0.17)) for x, y in ((-1.7, 4.4), (1.7, 4.4), (1.7, -3.2))]
    part(f"Slab{i}", concrete(one="#A39D8E", two="#8E7B4C", coat3="#33322E", topping=True), slab_base, tris=2600, voxel=0.036, arris=0.035,
         cuts=s["cuts"] + pockets, grooves=[([(-2.5, -4.9, 0.7), (2.5, -4.9, 0.7)], 0.035, 0.05)] + s["grooves"],
         warp=lambda co, i=i: co - np.stack([0 * co[:, 0]] * 2 + [0.035 * np.exp(-((co[:, 1] - (i - 2)) / 2.6) ** 2) * (co[:, 2] > 0.5)], axis=1),
         deep=slab_deep(i, s["lost"]), deck=slab_deck(i, s["lost"], s["patch"]), relief=slab_relief(i, s["lost"]),
         paint=slab_paint(i, s["lost"], i == 4, s["bars"]), moss=slab_moss, texels=104,
         hidden={4: 0.62} if i == 4 else {4: 0.62, 0: 0.35, 1: 0.35},  # the inside of a joint; slab 4 shows its ends
         extras=[(several(*[loop(x, y) for x, y in ((-1.7, 4.4), (1.7, 4.4), (1.7, -3.2))], *s["steel"]), RUST)] + ([(packed(i), dirt)] if i != 4 else []))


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

CREAM, DARK_BLUE = "#B0A587", "#3E4448"
CAST = dict(one=CREAM, lumps=0.45, grain=1.0)
PANEL, PANEL_TALL, STILE, BOTTOM_RAIL, TOP_RAIL = 4.44, 3.20, 0.32, 0.40, 0.36


def near(co, cuts, reach):
    """1 in and at a break, 0 further off than about `reach`: paint lets go from the edge of a wound."""
    out = np.zeros(len(co))
    for centre, radii in cuts:
        off = np.linalg.norm((co - centre) / (np.asarray(radii) + reach), axis=1)
        out = np.maximum(out, 1 - step(0.45, 1.0, off))
    return out


def bar_places(count, width, half, wide=None):
    """Bars with a gap as wide as a bar between them -> [(x, half width)]; `wide` = one cast double."""
    gap = (2 * half - count * width) / (count + 1)
    out = [(-half + gap * (i + 1) + width * (i + 0.5), width / 2) for i in range(count)]
    if wide is not None:
        (a, h), (b, _) = out[wide], out[wide + 1]
        out[wide : wide + 2] = [((a + b) / 2, (b - a) / 2 + h)]
    return out


def panel_base(bars, lost=None, right=PANEL / 2, slope=0.0, half=PANEL / 2, tall=PANEL_TALL):
    """A panel cast in one: stiles, rails, bars set back from the face. lost = {bar: (stub's top, the
    hanging stub's foot)}; `right` = where a torn panel ends; `slope` shears it to run down a stair."""
    lost = lost or {}

    def base(bm):
        whole = right >= half
        box(bm, (-half, -0.13, 0), (-half + STILE, 0.13, tall), 0.03, axis="z")
        if whole:
            box(bm, (half - STILE, -0.13, 0), (half, 0.13, tall), 0.03, axis="z")
        box(bm, (-half + 0.1, -0.13, 0), ((half if whole else right) - 0.1, 0.13, BOTTOM_RAIL), 0.035)
        box(bm, (-half + 0.1, -0.13, tall - TOP_RAIL), ((half if whole else right - 0.7) - 0.1, 0.13, tall), 0.045)
        for i, (x, w) in enumerate(bars):
            if x > right - 0.2:
                continue
            low, high = lost.get(i, (None, None))
            if low is None:
                box(bm, (x - w, -0.09, 0.3), (x + w, 0.09, tall - 0.25), 0.032, axis="z")
            else:
                box(bm, (x - w, -0.09, 0.3), (x + w, 0.09, low), 0.032, axis="z")
                box(bm, (x - w, -0.09, high), (x + w, 0.09, tall - 0.25), 0.032, axis="z")
        if slope:
            for v in bm.verts:
                v.co.z += slope * v.co.x

    return base


def ends_of(bars, lost, w=0.105):
    """A broken bar snaps ragged and on the slant, never square."""
    out = []
    for i, (low, high) in lost.items():
        x = bars[i][0]
        out += [((x + (0.05, -0.06)[i % 2], -0.03, low + 0.05), (w * 1.3, 0.13, 0.13)), ((x - (0.05, -0.05)[i % 2], 0.04, high - 0.05), (w * 1.3, 0.13, 0.12))]
    return out


def rods_of(bars, lost, bent):
    """The bar's one steel rod outlives the concrete: bent = {bar: [(x, y, z) offsets]} or None = cut."""
    out = []
    for i, (low, high) in lost.items():
        x, way = bars[i][0], bent.get(i)
        if way is None:
            out.append(bar([(x, 0, low - 0.3), (x + 0.02, -0.01, low + 0.12), (x + 0.10, -0.06, low + 0.30)], 0.026, 5))
        elif way == "through":
            middle = (low + high) / 2
            out.append(bar([(x, 0, low - 0.3), (x, 0, low + 0.1), (x + 0.07, -0.14, middle), (x + 0.02, -0.03, high - 0.1), (x, 0, high + 0.3)], 0.026, 5, 2))
        else:
            out.append(bar([(x, 0, low - 0.3), (x, 0, low + 0.05)] + [(x + a, b, low + c) for a, b, c in way], 0.026, 5, 2))
    return out


def cast_paint(cuts, seed, tall=PANEL_TALL, slope=0.0, weeps=(), front=None):
    """Lost where water stands (the rails' tops), where it splashes (the foot) and round every wound."""

    def paint(co, n):
        z = co[:, 2] - slope * co[:, 0]
        foot = np.exp(-np.clip(z, 0, None) / 0.22)
        top = np.clip(n[:, 2], 0, 1) * step(-0.25, 0.3, soft(co, 0.9, seed + 4, 3))
        weather = step(0.05, 0.45, soft(co, 1.1, seed + 2, 4)) * (0.35 + 0.65 * (np.abs(n[:, 1]) > 0.6))  # sun-struck faces craze first
        hold = 0.90 + 0.12 * soft(co, 0.7, seed, 3) - 0.45 * foot - 0.48 * top - 0.34 * weather - 0.75 * near(co, cuts, 0.17)
        made = dict(damp=np.clip(runs(co, n, 0.9) + 0.6 * foot + 0.35 * step(0.6, 0.0, tall - z) * runs(co, n), 0, 1), rust=weeps_from(co, weeps, 1.5), soot=0.25 * foot)
        if front is None:
            return dict(one=hold, **made)
        dark = (n[:, 1] < -0.6) & (z < front)
        return dict(one=np.where(dark, 0, hold), two=np.where(dark, hold, 0), **made)

    return paint


def cast_moss(slope=0.0):
    return lambda co, n: 0.42 * np.clip(n[:, 2], 0, 1) * step(-0.1, 0.4, soft(co, 1.3, 9, 3)) + 0.30 * np.exp(-np.clip(co[:, 2] - slope * co[:, 0], 0, None) / 0.2)


NINE = bar_places(9, 0.21, PANEL / 2 - STILE)
DOUBLE = bar_places(9, 0.21, PANEL / 2 - STILE, wide=5)  # the photo's second panel has one


def sag(at, depth, reach, height=PANEL_TALL):
    """A cracked top rail hangs in a V from the two ends that still hold."""
    return lambda co: co - np.stack([0 * co[:, 0], 0 * co[:, 0], depth * np.clip(1 - np.abs(co[:, 0] - at) / reach, 0, 1) * step(0.45, 0.95, co[:, 2] / height)], axis=1)


def twist(amount, seed):
    """Set crooked in its mould: a bow out of the plane and a slight racking."""
    return lambda co: co + np.stack([amount * 0.6 * (co[:, 2] / PANEL_TALL - 0.5), amount * (np.sin(co[:, 0] * 0.7 + seed) * co[:, 2] / PANEL_TALL), 0 * co[:, 0]], axis=1)


# name: bars, lost bars, their rods, breaks, rods laid bare in the rails, cracks, warp, torn end
PANELS = {
    "Panel1": (NINE, {}, {}, [((-1.15, -0.13, 3.20), (0.42, 0.10, 0.10)), ((1.95, -0.14, 0.02), (0.42, 0.12, 0.20)), ((NINE[6][0] + 0.1, -0.09, 1.7), (0.05, 0.05, 0.32))],
               [], [((-2.2, -0.13, 1.15), (-1.9, -0.13, 1.0)), ((0.3, -0.13, 0.4), (0.42, -0.13, 0.0))], twist(0.035, 0.4), PANEL / 2),
    "Panel2": (NINE, {3: (1.25, 2.55), 4: (0.72, 2.75)}, {3: "through", 4: [(0.05, -0.10, 0.45), (0.28, -0.30, 0.85), (0.55, -0.42, 0.95)]},
               [((2.2, -0.12, 3.18), (0.22, 0.16, 0.20)), ((-0.3, 0.13, 0.40), (0.5, 0.08, 0.10))],
               [], [((-0.2, -0.13, 2.84), (-0.05, -0.13, 3.2)), ((NINE[4][0], -0.13, 0.4), (0.3, -0.13, 0.0))], twist(-0.045, 1.2), PANEL / 2),
    "Panel3": (DOUBLE, {1: (0.50, 2.70)}, {}, [((0.9, -0.14, 0.05), (0.75, 0.13, 0.17)), ((-2.2, 0.1, 3.2), (0.2, 0.2, 0.14)), ((DOUBLE[5][0], -0.1, 2.3), (0.16, 0.05, 0.22))],
               [[(0.05, -0.075, 0.09), (0.9, -0.085, 0.10), (1.75, -0.075, 0.09)]], [((-1.0, -0.13, 3.2), (-0.9, -0.13, 2.84)), ((2.2, -0.13, 1.9), (1.92, -0.13, 1.7))], twist(0.03, 2.0), PANEL / 2),
    "Panel4": (NINE, {2: (1.9, 2.72), 3: (0.95, 2.80), 4: (0.60, 2.80), 5: (1.35, 2.78)},
               {2: "through", 3: [(0.02, 0.12, 0.35), (-0.12, 0.40, 0.75), (-0.42, 0.52, 0.80)], 4: [(0.0, -0.05, 0.5), (0.10, -0.20, 1.0), (0.38, -0.34, 1.25), (0.62, -0.32, 1.05)]},
               [((-0.12, 0.0, 3.05), (0.17, 0.22, 0.30)), ((1.2, -0.13, 3.2), (0.3, 0.1, 0.12)), ((-1.6, -0.13, 0.02), (0.4, 0.12, 0.16))],
               [[(-0.75, -0.04, 3.08), (-0.12, -0.04, 3.05), (0.5, -0.04, 3.08)], [(-0.7, 0.05, 2.94), (-0.12, 0.06, 2.90), (0.45, 0.05, 2.94)]],
               [((-0.35, -0.13, 3.2), (-0.5, -0.13, 2.84)), ((-2.2, -0.13, 0.5), (-1.9, -0.13, 0.3))], sag(-0.12, 0.42, 2.0), PANEL / 2),
    "Panel5": (NINE, {5: (1.65, 2.62), 6: (0.65, 3.0)}, {5: "through", 6: [(0.04, 0.10, 0.3), (0.20, 0.32, 0.62)]}, [((0.95, 0.0, 3.05), (0.30, 0.24, 0.32)), ((1.72, 0.0, 0.2), (0.34, 0.24, 0.34)), ((-1.2, -0.13, 3.2), (0.35, 0.1, 0.1))],
               [[(0.4, -0.04, 3.08), (0.95, -0.04, 3.08), (1.30, 0.06, 3.02), (1.62, 0.22, 2.80)], [(0.4, 0.05, 2.94), (0.9, 0.05, 2.94), (1.18, 0.0, 2.86)], [(1.2, 0.0, 0.2), (1.75, 0.0, 0.2), (2.05, -0.10, 0.12), (2.25, -0.26, 0.14)]],
               [((-0.6, -0.13, 0.4), (-0.75, -0.13, 0.0))], twist(0.05, 0.2), 1.75),
    "Panel6": (NINE, {}, {}, [((0.55, 0.12, 3.18), (0.55, 0.10, 0.12)), ((-2.2, -0.13, 0.05), (0.24, 0.14, 0.32)), ((NINE[2][0] - 0.1, -0.08, 2.2), (0.05, 0.06, 0.22)), ((NINE[7][0] + 0.1, 0.08, 1.0), (0.05, 0.06, 0.4))],
               [], [((1.0, -0.13, 3.2), (1.12, -0.13, 2.84)), ((2.2, -0.13, 2.5), (1.92, -0.13, 2.62))], twist(-0.03, 2.6), PANEL / 2),
}
for i, (name, (bars, lost, bent, breaks, bare, cracks, bow, right)) in enumerate(PANELS.items()):
    hurt = breaks + ends_of(bars, lost)
    part(name, concrete(**CAST), panel_base(bars, lost, right), tris=1250 + 60 * len(lost), voxel=0.018, arris=0.020, cuts=hurt, texels=104, warp=bow,
         grooves=[(wander(a, b, 40 + i * 5 + j, 0.05), 0.016, 0.05) for j, (a, b) in enumerate(cracks)],
         paint=cast_paint(hurt, i + 1, weeps=[(s * 2.2, -0.1, z) for s in (-1, 1) for z in (0.55, 2.75)] + [(way[1][0], -0.1, way[1][2]) for way in bare]), moss=cast_moss(),
         extras=[(b, RUST) for b in rods_of(bars, lost, bent)] + [(bar(way, 0.028, 5), RUST) for way in bare])

STAIR_SLOPE, STAIR_HALF, STAIR_TALL = RISE / GOING, 3.70, 2.86
STAIR_BARS = bar_places(9, 0.36, STAIR_HALF - STILE)  # wider than the level panels', as in the photo
STAIR_LOST = {2: (0.62, 2.50)}
STAIR_CUTS = [((1.4, -0.13, STAIR_TALL + 1.4 * STAIR_SLOPE), (0.5, 0.1, 0.12)), ((-3.6, -0.1, -3.6 * STAIR_SLOPE + 0.05), (0.28, 0.16, 0.3)), ((STAIR_BARS[6][0] - 0.18, -0.09, 1.5 + STAIR_BARS[6][0] * STAIR_SLOPE), (0.06, 0.06, 0.35))]
STAIR_CUTS += [((x, y, z + x * STAIR_SLOPE), r) for (x, y, z), r in ends_of(STAIR_BARS, STAIR_LOST, 0.18)]
part("StairPanel", concrete(**CAST), panel_base(STAIR_BARS, STAIR_LOST, STAIR_HALF, STAIR_SLOPE, STAIR_HALF, STAIR_TALL), tris=1700, voxel=0.022, arris=0.022, cuts=STAIR_CUTS, texels=94,
     grooves=[(wander((-1.0, -0.13, STAIR_TALL - STAIR_SLOPE), (-0.9, -0.13, STAIR_TALL - 0.36 - STAIR_SLOPE), 71, 0.05), 0.016, 0.05)],
     paint=cast_paint(STAIR_CUTS, 9, STAIR_TALL, STAIR_SLOPE, [(-3.6, -0.1, 0.5 - 3.6 * STAIR_SLOPE), (3.6, -0.1, 2.4 + 3.6 * STAIR_SLOPE)]), moss=cast_moss(STAIR_SLOPE),
     extras=[(bar([(STAIR_BARS[2][0] + a, b, STAIR_BARS[2][0] * STAIR_SLOPE + c) for a, b, c in ((0, 0, 0.3), (0, 0, 0.7), (0.10, -0.16, 1.3), (0.02, -0.04, 2.3), (0, 0, 2.7))], 0.028, 5, 2), RUST)])


def post_base(bm):
    box(bm, (-0.22, -0.22, -0.4), (0.22, 0.22, 4.12), 0.035, axis="z")
    L.loft(bm, [[(x * w, y * w, z) for x, y in ((-1, -0.9), (-0.9, -1), (0.9, -1), (1, -0.9), (1, 0.9), (0.9, 1), (-0.9, 1), (-1, 0.9))] for w, z in ((0.22, 4.05), (0.262, 4.10), (0.262, 4.21), (0.235, 4.245), (0.04, 4.33))])


POSTS = (  # breaks, rods laid bare, cracks, lean of the shaft
    ([((0.23, -0.2, 0.3), (0.12, 0.13, 0.42)), ((-0.27, 0.24, 4.2), (0.14, 0.14, 0.14))], (), [((0.22, -0.22, 2.0), (-0.22, -0.22, 1.7))], (0.004, 0.006)),
    ([((-0.24, -0.24, 1.9), (0.17, 0.17, 0.85)), ((0.27, 0.2, 4.2), (0.16, 0.2, 0.18))], [cage(-0.14, -0.14, 1.15, 2.65, 0.2)], [((-0.22, -0.22, 1.1), (0.22, -0.22, 0.75))], (-0.006, 0.010)),
    ([((0.2, 0.24, 2.9), (0.12, 0.12, 0.35)), ((-0.22, -0.2, 0.1), (0.15, 0.14, 0.32)), ((0.0, -0.27, 4.17), (0.24, 0.12, 0.13))], (), [((-0.22, -0.22, 3.5), (0.22, -0.22, 3.35))], (0.009, -0.004)),
    ([((0.25, -0.25, 3.72), (0.20, 0.20, 0.62)), ((-0.24, 0.1, 0.9), (0.10, 0.13, 0.3))], [cage(0.13, -0.13, 3.25, 4.05, 0.18)], [((0.22, -0.22, 3.0), (-0.1, -0.22, 2.6)), ((-0.22, -0.22, 0.5), (0.22, -0.22, 0.32))], (-0.003, -0.012)),
)
for i, (cuts, bare, cracks, lean) in enumerate(POSTS):
    part(f"FencePost{i + 1}", concrete(two=DARK_BLUE, **CAST), post_base, tris=380, voxel=0.020, arris=0.020, cuts=cuts, texels=104,
         paint=cast_paint(cuts, i + 11, 4.3, weeps=[(s * 0.2, -0.1, z) for s in (-1, 1) for z in (1.1, 3.3)] + ([(-0.2, -0.2, 2.2)] if i == 1 else []), front=4.05), extras=[(b, RUST) for b in bare],
         grooves=[(wander(a, b, 80 + i * 3 + j, 0.05), 0.015, 0.05) for j, (a, b) in enumerate(cracks)],
         warp=lambda co, a=lean[0], b=lean[1]: co + np.stack([a * co[:, 2], b * co[:, 2] + 0.008 * np.sin(co[:, 2]), 0 * co[:, 0]], axis=1), moss=cast_moss())


def lug(bm, cell):
    """The plate that ties a panel to its post, and the welder's bead down each side."""
    box(bm, (-0.13, -0.025, -0.17), (0.13, 0.015, 0.17), 0.012, cell and 0.03)
    for x in (-0.115, 0.115):
        tube(bm, [(x, -0.02, -0.15), (x * 1.04, -0.034, 0.0), (x, -0.02, 0.15)], [0.016, 0.026, 0.018], 6 if cell else 3)


part("Lug", RUST, lug, voxel=None, relief=lambda co, n: 0.006 * soft(co, 16, 3, 3) - 0.008 * step(0.1, 0.6, soft(co, 5.0, 2, 3)))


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
FOOT = RAIL_HEAD - 0.543  # the rail stands on its plates here
SLEEPER, HALF_WIDE, HALF_TALL = 9.6, 0.44, 0.28


def furrows(seed, amount=0.045):
    """Weathered softwood: the pale wood washes out between the hard rings and leaves long ridges."""

    def relief(co, n):
        along = np.abs(n[:, 0]) < 0.6
        at = co + seed * 3.1
        return along * amount * (np.abs(L.E.fractal(at, (0.30, 6.5, 6.5), 4)) * -1.3 + 0.7 * L.E.fractal(at, (0.22, 2.6, 2.6), 3) + 0.4 * L.E.fractal(at, (0.6, 15, 15), 3))

    return relief


def split_open(x0, x1, y, wide, deep):
    """A check you can put a finger in: open at the end, closing with the grain."""
    return ((x0, y, HALF_TALL), (abs(x1 - x0), wide, deep))


def sleeper_paint(seed, x_end=(-4.8, 4.8)):
    def paint(co, n):
        x = co[:, 0]
        ends = (np.abs(n[:, 0]) > 0.7) & ((x - x_end[0] < 0.25) | (x_end[1] - x < 0.25))
        tips = np.maximum(1 - step(0, 0.7, x - x_end[0]), 1 - step(0, 0.7, x_end[1] - x))
        stain = np.maximum(np.exp(-(((x - SEAT) / 0.62) ** 2)), np.exp(-(((x + SEAT) / 0.62) ** 2))) * step(-0.35, 0.25, soft(co, 1.8, seed, 4))
        dust = np.clip(n[:, 2], 0, 1) * step(0.0, 0.5, soft(co, 0.7, seed + 7, 4))
        return dict(broken=ends.astype(float), damp=np.clip(0.25 + 0.5 * tips + 0.5 * step(0.05, -0.2, co[:, 2]), 0, 1), rust=0.75 * stain, soot=0.45 * dust)

    return paint


def bow(a, b, seed, turn=0.0):
    """Wind and bow: a sleeper that has dried on one side only. `turn` = twist from end to end, degrees."""

    def warp(co):
        x = co[:, 0]
        t = np.radians(turn) * x / SLEEPER
        y, z = co[:, 1] * np.cos(t) - co[:, 2] * np.sin(t), co[:, 1] * np.sin(t) + co[:, 2] * np.cos(t)
        return np.stack([x, y + a * np.sin(x * 0.33 + seed), z + b * np.cos(x * 0.40 + seed)], axis=1)

    return warp


def wire_round(x, r=0.02):
    """Three turns of wire twisted round an end to stop it opening."""

    def base(bm, cell):
        for i in range(3):
            at = x + (i - 1) * 0.05
            w, t = HALF_WIDE - 0.005 + 0.004 * i, HALF_TALL - 0.005
            tube(bm, [(at, -w, -0.1), (at + 0.01, -w, t - 0.05), (at, -w + 0.07, t + 0.012), (at + 0.02, 0, t + 0.018), (at, w - 0.07, t + 0.012), (at - 0.01, w, t - 0.05), (at, w, -0.1)], r, 7 if cell else 4)

    return base


def s_iron(side):
    """The S of flat iron the works drove into the end grain."""

    def base(bm, cell):
        x = side * (SLEEPER / 2 + 0.005)
        path = [(x, 0.20 * math.sin(a * 1.5), 0.17 * math.cos(a)) for a in np.linspace(0, math.pi, 9 if cell else 6)]
        tube(bm, path, 0.022, 6 if cell else 4)

    return base


# breaks, cracks pressed in, warp, irons, ends
TIES = [
    # sound, weathered silver, one corner gone
    ([((4.85, -0.42, 0.26), (0.55, 0.20, 0.22)), split_open(-4.9, -3.9, 0.12, 0.030, 0.17)], 4, bow(0.03, 0.015, 0.3), [], None),
    # split down half its length, bound with wire
    ([split_open(4.9, 1.9, -0.05, 0.050, 0.30), split_open(4.9, 3.6, 0.24, 0.032, 0.18), split_open(-4.9, -4.0, -0.2, 0.030, 0.16)], 5, bow(-0.05, 0.02, 1.0), [wire_round(4.25)], None),
    # rotted hollow between the rails, where water sat
    ([((0.35, 0.05, 0.34), (1.15, 0.30, 0.24)), ((-0.8, -0.22, 0.31), (0.7, 0.20, 0.15)), ((-4.8, 0.42, 0.2), (0.5, 0.17, 0.3))], 4, bow(0.02, -0.03, 2.0, 3.0), [], None),
    # one end broken off beyond the rail
    ([((5.05, 0.05, 0.05), (1.10, 0.62, 0.52)), ((4.05, -0.36, 0.22), (0.6, 0.18, 0.2)), split_open(3.9, 2.9, 0.15, 0.035, 0.2)], 5, bow(0.04, 0.03, 0.8, -2.0), [], (-4.8, 4.1)),
    # cracked across under the rail, and sagging there
    ([((2.15, 0.0, 0.30), (0.10, 0.60, 0.26)), ((2.3, -0.42, 0.1), (0.3, 0.14, 0.36)), split_open(-4.9, -3.4, 0.05, 0.040, 0.22)], 4,
     lambda co: co - np.stack([0 * co[:, 0], 0 * co[:, 0], 0.11 * np.clip(1 - np.abs(co[:, 0] - 2.15) / 1.8, 0, 1)], axis=1), [s_iron(-1)], None),
    # wound like a propeller, edges chewed by a ballast fork
    ([((-1.3, -0.46, 0.27), (0.9, 0.13, 0.13)), ((0.9, 0.47, 0.27), (0.6, 0.12, 0.16)), ((-4.9, 0.0, 0.33), (0.45, 0.4, 0.12))], 5, bow(-0.03, 0.02, 2.7, 7.0), [s_iron(1)], None),
    # old spike holes beside the plates: it has been re-laid once already
    ([((s * SEAT + dx, y, 0.29), (0.055, 0.055, 0.12)) for s in (-1, 1) for dx, y in ((-0.72, 0.15), (0.70, -0.17), (0.74, 0.2))] + [split_open(4.9, 3.2, 0.2, 0.034, 0.2)], 5, bow(0.05, -0.02, 1.7, -3.0), [], None),
    # charred by a campfire at one end
    ([((-4.4, 0.05, 0.36), (0.85, 0.40, 0.20)), split_open(4.9, 3.9, -0.15, 0.036, 0.2), split_open(-4.9, -2.8, -0.22, 0.034, 0.2)], 4, bow(0.02, 0.03, 0.1, 2.0), [wire_round(-3.95)], None),
]
for i, (cuts, count, warp, irons, ends) in enumerate(TIES):
    part(f"Sleeper{i + 1}", timber(tint=("#6E665A", "#655E53", "#5F574B", "#6A6155", "#625A4F", "#716A5E", "#686053", "#595248")[i], dark="#332D27", tar=(0.45, 0.6, 0.55, 0.5, 0.65, 0.35, 0.55, 0.8)[i]), plank(SLEEPER, 0.88, 0.56), tris=440, voxel=0.030, arris=0.055,
         texels=96, cuts=cuts, warp=warp, grooves=splits(SLEEPER, 0.4, 0.28, 170 + i * 7, count), relief=furrows(i + 5), paint=sleeper_paint(i, ends or (-4.8, 4.8)), extras=[(b, RUST) for b in irons],
         moss=lambda co, n, s=i: np.clip(n[:, 2], 0, 1) * (0.36 * edge_of(co[:, 0], 4.8, 1.4) + 0.10) * step(-0.2, 0.3, soft(co, 1.1, s, 3)))

RAIL = [(-0.235, 0), (0.235, 0), (0.235, 0.035), (0.14, 0.066), (0.05, 0.10), (0.03, 0.15), (0.028, 0.37), (0.05, 0.405), (0.12, 0.43), (0.125, 0.46), (0.122, 0.515), (0.09, 0.538), (0.0, 0.543),
        (-0.09, 0.538), (-0.122, 0.515), (-0.125, 0.46), (-0.12, 0.43), (-0.05, 0.405), (-0.028, 0.37), (-0.03, 0.15), (-0.05, 0.10), (-0.14, 0.066), (-0.235, 0.035)]
RAIL_RUST = dict(base="#45311F", polish="#A3561F")  # halt_5km: dull brown sides, an orange running line


def scale(seed):
    """Rust comes off a rail in leaves: shallow plates with a sharp lip, thickest on the web and foot."""

    def relief(co, n):
        leaves = step(0.02, 0.10, soft(co, (1.6, 5.0, 5.0), seed, 5))
        pits = step(0.18, 0.5, soft(co, 7.0, seed + 3, 3))
        head = step(0.40, 0.46, co[:, 2])
        return (0.016 * leaves - 0.012 * pits) * (1 - 0.65 * head) + 0.004 * soft(co, 14.0, seed + 2, 2)

    return relief


for i in range(3):
    part(f"Rail{i + 1}", steel(**RAIL_RUST), lambda bm, cell: extrude(bm, RAIL, -5.0, 5.0, cell=cell or 1.7), voxel=None, cell=0.034, texels=96, relief=scale(i * 2 + 1),
         paint=lambda co, n, i=i: dict(three=step(0.500, 0.530, co[:, 2]) * (0.98 - 2.2 * np.abs(co[:, 1] + (0.03, -0.02, 0.01)[i])), soot=0.75 * step(0.14, 0.0, co[:, 2]), damp=0.4 * step(0.35, 0.1, co[:, 2])))


def tie_plate(bm, cell):
    c = cell and 0.03
    box(bm, (-0.31, -0.58, 0.0), (0.31, 0.58, 0.05), 0.012, c)
    for y in (-0.285, 0.285):  # the shoulders that hold the rail's foot
        box(bm, (-0.295, y - 0.04, 0.03), (0.295, y + 0.04, 0.09), 0.012, c)


def spike(bm, cell):
    """A dog spike: square shank, a head with a lip over the rail's foot (toward -y) and two ears."""
    c = cell and 0.025
    box(bm, (-0.037, -0.037, -0.30), (0.037, 0.037, 0.05), 0, c)
    ring = [(-0.055, -0.115), (0.055, -0.115), (0.075, 0.01), (0.055, 0.06), (-0.055, 0.06), (-0.075, 0.01)]
    L.loft(bm, [[(x, y, z0 + (0.012 if y < -0.1 else 0)) for x, y in ring] for z0 in (0.035,)] + [[(x * 0.98, y * 0.98, 0.075) for x, y in ring], [(x * 0.6, y * 0.6, 0.105) for x, y in ring]])


def fishplate(missing=()):
    def base(bm, cell):
        c = cell and 0.03
        extrude(bm, [(0.03, 0.10), (0.13, 0.07), (0.15, 0.10), (0.075, 0.16), (0.075, 0.34), (0.12, 0.40), (0.10, 0.425), (0.03, 0.40)], -1.35, 1.35, cell=c)
        s = 12 if cell else 6
        for i, x in enumerate((-1.02, -0.62, -0.22, 0.22, 0.62, 1.02)):
            if i in missing:  # only the hole's rusted rim is left
                lathe_y(bm, x, [(0.055, 0.070), (0.075, 0.082), (0.050, 0.086), (0.030, 0.060)], s)
                continue
            lathe_y(bm, x, [(0.082, 0.06), (0.082, 0.10), (0.06, 0.104)], s)
            lathe_y(bm, x, [(0.066, 0.10), (0.066, 0.175), (0.055, 0.185)], 6, 0.3 + i)
            lathe_y(bm, x, [(0.034, 0.17), (0.034, 0.235 + 0.02 * (i % 3)), (0.024, 0.25 + 0.02 * (i % 3))], s)

    return base


def lathe_y(bm, x, profile, sides, turn=0.0, z=0.25):
    """[(radius, y)] turned about an axis that points out of the web."""
    L.loft(bm, [[(x + r * math.cos(a), y, z + r * math.sin(a)) for a in (turn + math.tau * k / sides for k in range(sides))] for r, y in profile])


def anchor(bm, cell):
    """A spring clip under the foot, hard against a sleeper, that keeps the rail from creeping."""
    tube(bm, [(0, -0.30, 0.02), (0, -0.27, 0.075), (0, -0.20, 0.05), (0, -0.23, -0.03), (0, 0.23, -0.035), (0, 0.29, 0.03), (0, 0.18, 0.085)], 0.032, 8 if cell else 4)


for name, base in (("TiePlate1", tie_plate), ("TiePlate2", tie_plate), ("Spike", spike), ("Fishplate1", fishplate()), ("Fishplate2", fishplate((4,))), ("Anchor", anchor)):
    part(name, steel(base="#4A3222"), base, voxel=None, cell=0.03, relief=lambda co, n, s=len(name) + ord(name[-1]): -0.012 * step(0.1, 0.6, soft(co, 5.0, s, 4)) + 0.005 * soft(co, 15.0, s, 2),
         paint=lambda co, n: dict(soot=0.45 * (n[:, 2] > 0.5) * step(-0.2, 0.4, soft(co, 3.0, 2, 3)), rust=0.25))


# --- The stone the track is packed in ---------------------------------------------------------------------------

BED_LONG, BED_HALF = 20.6, 6.7  # it runs 0.3 into the next piece's bed, stone among stone


def bed_height(x, y, seed):
    """Tamped under the rails, thrown up against the sleepers' sides and over some ends, washed low in
    the middle, falling away past the shoulders until the ground takes over."""
    at = np.stack([x, y, np.full(len(x), seed * 9.7)], axis=1)
    side = np.abs((x + 10) % 2 - 1)  # from the nearest sleeper's middle
    wide, rail = np.abs(y), np.abs(np.abs(y) - SEAT)
    slow, quick = L.E.fractal(at, 0.32, 3), L.E.fractal(at, 1.1, 3)
    h = 0.150 + 0.10 * slow + 0.055 * quick - 0.060 * np.exp(-((wide / 1.5) ** 2))
    h += (0.085 + 0.10 * np.clip(quick + 0.2, 0, 1)) * np.exp(-(((side - 0.50) / 0.17) ** 2)) * step(0.36, 0.46, side)
    h -= 0.16 * (1 - step(0.30, 0.45, side)) * (1 - step(4.4, 4.9, wide))  # the sleeper's own bed
    h += 0.24 * step(0.05, 0.45, L.E.fractal(at + 31, 0.45, 2)) * step(3.5, 4.4, wide) * (1 - step(5.1, 5.6, wide))  # ends buried
    h = np.where(rail < 0.45, np.minimum(h, 0.26), h)
    fall = step(5.0, 6.35, wide)
    return h * (1 - fall) - 0.16 * step(5.9, 6.7, wide) - 0.10 * step(10.0, 10.3, np.abs(x))


def rock(rng):
    """Crushed stone: a ball knocked flat by ten blows. -> unit vertices, faces"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    co = np.array([v.co[:] for v in bm.verts])
    faces = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    blows = rng.normal(size=(10, 3))
    for blow in blows / np.linalg.norm(blows, axis=1, keepdims=True):
        over = np.clip(co @ blow - rng.uniform(0.45, 0.78), 0, None)
        co = co - over[:, None] * blow
    return co * rng.uniform(0.75, 1.15, 3), faces


class Bed(Part):
    """Twenty-two thousand stones laid one by one, and a game mesh drawn over their tops."""

    def form(self, coat):
        rng = np.random.default_rng(self.seed)
        rocks = [rock(rng) for _ in range(14)]
        pitch = 0.112
        gx, gy = np.meshgrid(np.arange(-BED_LONG / 2, BED_LONG / 2, pitch), np.arange(-BED_HALF, BED_HALF, pitch), indexing="ij")
        x, y = (g.ravel() + rng.uniform(-0.06, 0.06, g.size) for g in (gx, gy))
        size = np.clip(rng.lognormal(math.log(0.078), 0.25, len(x)), 0.045, 0.15)
        z = bed_height(x, y, self.seed) + rng.uniform(-0.028, 0.026, len(x)) - size * 0.35
        turn = rng.normal(size=(len(x), 4))
        turn /= np.linalg.norm(turn, axis=1, keepdims=True)
        w, a, b, c = turn.T
        spin = np.stack([1 - 2 * (b * b + c * c), 2 * (a * b - c * w), 2 * (a * c + b * w), 2 * (a * b + c * w), 1 - 2 * (a * a + c * c), 2 * (b * c - a * w), 2 * (a * c - b * w), 2 * (b * c + a * w), 1 - 2 * (a * a + b * b)], axis=1).reshape(-1, 3, 3)
        kind = rng.integers(0, len(rocks), len(x))
        shade, hue = np.clip(rng.normal(0.42, 0.24, len(x)), 0, 1), rng.random(len(x))
        co, faces, own, count = [], [], [], 0
        for k, (verts, tris) in enumerate(rocks):
            who = np.nonzero(kind == k)[0]
            placed = np.einsum("nij,vj->nvi", spin[who], verts) * size[who, None, None] * (1, 1, 0.85) + np.stack([x, y, z], axis=1)[who, None]
            co.append(placed.reshape(-1, 3))
            faces.append((tris[None] + np.arange(len(who))[:, None, None] * len(verts) + count).reshape(-1, 3))
            own.append(np.repeat(who, len(verts)))
            count += placed.shape[0] * placed.shape[1]
        self.stones = count
        nx, ny = 190, 124  # the dirt under the stones
        fx, fy = np.meshgrid(np.linspace(-BED_LONG / 2, BED_LONG / 2, nx), np.linspace(-BED_HALF, BED_HALF, ny), indexing="ij")
        dirt = np.stack([fx.ravel(), fy.ravel(), bed_height(fx.ravel(), fy.ravel(), self.seed) - 0.075], axis=1)
        i, j = (g.ravel() for g in np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij"))
        q = i * ny + j + count
        co.append(dirt)
        faces.append(np.concatenate([np.stack([q, q + ny, q + ny + 1], axis=1), np.stack([q, q + ny + 1, q + 1], axis=1)]))
        co, faces, own = np.concatenate(co), np.concatenate(faces), np.concatenate(own)
        self.tone = np.stack([np.concatenate([shade[own], np.full(len(dirt), 0.2)]), np.concatenate([hue[own], np.full(len(dirt), 0.2)])], axis=1)
        obj = raw_mesh(self.name, co, faces)
        obj.data.materials.append(coat)
        self.edges, self.hurt = np.zeros((0, 2, 3)), np.zeros(len(co))
        return obj

    def game_mesh(self, form):
        co = L.E.get_co(form.data)
        nx, ny = 207, 135
        sx, sy = BED_LONG / (nx - 1), 2 * BED_HALF / (ny - 1)
        i = np.clip(np.round((co[:, 0] + BED_LONG / 2) / sx).astype(int), 0, nx - 1)
        j = np.clip(np.round((co[:, 1] + BED_HALF) / sy).astype(int), 0, ny - 1)
        top = np.full((nx, ny), -1.0)
        np.maximum.at(top, (i, j), co[:, 2])
        fx, fy = np.meshgrid(np.linspace(-BED_LONG / 2, BED_LONG / 2, nx), np.linspace(-BED_HALF, BED_HALF, ny), indexing="ij")
        top = np.maximum(top, bed_height(fx.ravel(), fy.ravel(), self.seed).reshape(nx, ny) - 0.05)
        top = sum(np.roll(top, (a, b), (0, 1))[1:-1, 1:-1] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9
        fx, fy = fx[1:-1, 1:-1], fy[1:-1, 1:-1]
        nx, ny = top.shape
        a, b = (g.ravel() for g in np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij"))
        q = a * ny + b
        low = raw_mesh(self.name + "_Low", np.stack([fx.ravel(), fy.ravel(), top.ravel() - 0.02], axis=1), np.concatenate([np.stack([q, q + ny, q + ny + 1], axis=1), np.stack([q, q + ny + 1, q + 1], axis=1)]))
        d = low.modifiers.new("Few", "DECIMATE")
        d.ratio, d.use_collapse_triangulate = self.tris / len(low.data.polygons), True
        L.apply_modifiers(low)
        return low

    def sculpt(self, obj):
        mesh = obj.data
        co, n = L.E.get_co(mesh), L.E.get_normals(mesh)
        x, y, z = co.T
        dirt = np.arange(len(co)) >= self.stones
        under = bed_height(x, y, self.seed) - z  # how far down between its neighbours
        rail = np.abs(np.abs(y) - SEAT)
        zero = np.zeros(len(co))
        patch = np.clip(soft(co, 0.5, 3, 3) + 0.55, 0, 1)
        grime = np.clip(0.55 * step(0.03, 0.11, under) + 0.30 * patch * np.exp(-((np.abs(y) / 2.0) ** 2)), 0, 1)
        grown = 0.42 * step(4.6, 5.8, np.abs(y)) * step(0.05, 0.4, soft(co, 0.6, 8, 3)) * np.clip(n[:, 2], 0, 1)
        L.E.set_color(mesh, "Wear", np.stack([zero, np.where(dirt, 0.4, 0.75 * step(0.03, 0.11, under)), zero, grown], axis=1))
        L.E.set_color(mesh, "Paint", np.stack([self.tone[:, 0], self.tone[:, 1], np.clip(1.0 * np.exp(-((rail / 0.8) ** 2)) + 0.35 * (np.abs(y) < SEAT), 0, 1), np.where(dirt, 1.0, grime)], axis=1))
        L.E.set_color(mesh, "Hurt", np.stack([zero] * 4, axis=1))


def raw_mesh(name, co, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    mesh.loops.add(len(faces) * 3)
    mesh.loops.foreach_set("vertex_index", np.asarray(faces, np.int32).ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * 3)
    mesh.update(calc_edges=True)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


for i in range(3):
    PARTS[f"Bed{i + 1}"] = Bed(f"Bed{i + 1}", L.ballast, None, tris=3500, texels=92, seed=21 + i, faceted=True)


def stone_base(seed):
    """A loose stone near enough to see all round."""

    def base(bm):
        rng = np.random.default_rng(seed)
        verts = [bm.verts.new(p) for p in rock(rng)[0] * 0.14 * (1.1, 0.95, 0.8)]
        bmesh.ops.convex_hull(bm, input=verts)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")

    return base


for i in range(6):
    part(f"Stone{i + 1}", L.ballast, stone_base(300 + i), tris=20, voxel=0.013, arris=0.014, texels=110,
         paint=lambda co, n, i=i: dict(one=(0.55, 0.3, 0.75, 0.45, 0.2, 0.6)[i], two=(0.5, 0.8, 0.2, 0.05, 0.6, 0.9)[i], three=0.35, four=0.25 * (n[:, 2] < -0.2)))


# --- The boards --------------------------------------------------------------------------------------------------------

WIDE, TALL, NAME = 7.6, 3.8, 1.55
GREY, ENAMEL, INK = "#5B605C", "#BDB6A2", "#2A2E30"
FONT = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "fonts", "Inter.woff2")


def picture(name, lines, wide, tall, px=256):
    """Small print as a map in the cache. lines = [(text, x, foot from the top, size)] in studs."""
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
    S.save(out, path)
    return path


def glyphs(text, size, deep, weight=0.016, track=0.13, moved=None):
    """Letters cut from plate, standing `deep` proud of y = 0 toward -y, the line centred on x = 0 and
    its foot on z = 0. moved = {index: (dx, dz, degrees) about the letter's top pin}."""
    moved = moved or {}

    def base(bm, cell):
        font = bpy.data.fonts.load(FONT, check_existing=True)
        shapes, x = [], 0.0
        for i, char in enumerate(text):
            if char == " ":
                x += 0.34 * size
                continue
            curve = bpy.data.curves.new("Glyph", "FONT")
            curve.body, curve.font, curve.size = char, font, size * 1.375  # so a capital stands `size` high
            curve.offset, curve.extrude = weight * size, deep / 2
            curve.resolution_u = 8 if cell else 2
            if cell:
                curve.bevel_depth, curve.bevel_resolution = 0.007, 1
            obj = bpy.data.objects.new("Glyph", curve)
            bpy.context.scene.collection.objects.link(obj)
            bpy.context.view_layer.update()
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            co = L.E.get_co(mesh)
            tris = np.array([p.vertices[:] for p in mesh.polygons if len(p.vertices) == 3]).reshape(-1, 3)
            quads = [tuple(p.vertices) for p in mesh.polygons if len(p.vertices) > 3]
            co[:, 0] += x - co[:, 0].min()
            shapes.append((i, co, [tuple(t) for t in tris] + quads))
            x = co[:, 0].max() + track * size
            bpy.data.objects.remove(obj)
        middle = (x - track * size) / 2
        for i, co, faces in shapes:
            flat = np.stack([co[:, 0] - middle, co[:, 1]], axis=1)
            if i in moved:
                dx, dz, turn = moved[i]
                pin = np.array([flat[:, 0].mean(), size * 0.93])
                c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
                flat = (flat - pin) @ np.array([[c, s], [-s, c]]) + pin + (dx, dz)
            verts = [bm.verts.new((u, -d - deep / 2, v)) for (u, v), d in zip(flat, co[:, 2])]
            for f in faces:
                if cell is None and all(co[k, 2] < 0 for k in f):
                    continue  # its back lies on the sheet
                try:
                    bm.faces.new([verts[k] for k in f])
                except ValueError:
                    pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)

    return base


def letter_paint(seed):
    """Paint goes from the cut edges and from under the pins."""
    return lambda co, n: dict(one=0.90 + 0.16 * soft(co, 1.3, seed, 3) - 0.38 * step(0.0, 0.5, soft(co, 2.6, seed + 3, 3)), rust=0.22 * step(-0.1, 0.4, soft(co, 1.0, seed + 5, 3)), soot=0.15)


def enamel_sheet(wide, tall, rim=0.10):
    """A pressed sign: a flat plate whose border stands up in a rounded rim."""

    def base(bm, cell):
        c = cell or max(0.6, wide / 8)
        box(bm, (-wide / 2 + 0.012, -0.02, -tall / 2 + 0.012), (wide / 2 - 0.012, 0.015, tall / 2 - 0.012), 0.0, c)
        w, t = wide / 2, tall / 2
        for lo, hi, axis in (((-w, -0.055, t - rim), (w, 0.0, t), "x"), ((-w, -0.055, -t), (w, 0.0, -t + rim), "x"), ((-w + 0.006, -0.047, -t + rim * 0.6), (-w + rim, -0.006, t - rim * 0.6), "z"), ((w - rim, -0.047, -t + rim * 0.6), (w - 0.006, -0.006, t - rim * 0.6), "z")):
            box(bm, lo, hi, 0.022, c, axis)

    return base


def dented(dents, curl=None, puff=()):
    """Sheet steel remembers: each dent = (x, z, radius, depth); `curl` = (x side, z side, amount,
    from); `puff` = (x, z, half width, out): an edge that has sprung forward between its screws."""

    def warp(co):
        y = np.zeros(len(co))
        for x, z, r, d in dents:
            y += d * np.exp(-(((co[:, 0] - x) ** 2 + (co[:, 2] - z) ** 2) / r**2))
        for x, z, w, d in puff:
            y -= d * np.exp(-(((co[:, 0] - x) / w) ** 2)) * np.exp(-(((co[:, 2] - z) / 0.35) ** 2))
        if curl:
            far = np.clip((co[:, 0] * curl[0] + co[:, 2] * curl[1]) - curl[3], 0, None)
            y -= curl[2] * far**1.6
        return co + np.stack([0 * y, y, 0 * y], axis=1)

    return warp


def struck(co, places, seed):
    """Where enamel came off round a bolt or a stone's blow, `places` = [(x, z, reach)]: a ragged star, no
    two of a size, eaten further downward, where the rust has run."""
    rng = np.random.default_rng(seed)
    ragged = 0.55 * L.E.fractal(co + seed, (3.2, 3.2, 3.2), 3) + 0.5 * L.E.fractal(co + seed + 9, (9, 9, 9), 3)
    out = np.zeros(len(co))
    for x, z, reach in places:
        reach = reach * rng.uniform(0.7, 1.2)
        side, up = co[:, 0] - x - rng.normal(0, 0.25) * reach, co[:, 2] - z
        away = np.hypot(side, np.where(up < 0, up / rng.uniform(1.3, 2.3), up * 1.2)) / reach
        out = np.maximum(out, rng.uniform(0.75, 1.1) * (1 - step(0.55, 1.35, away - 1.1 * ragged)))
    return out


def sheet_paint(wide, tall, bolts_=(), shots=(), hold=0.95):
    """Enamel chips where it was struck and round the bolts, and rusts along the foot where rain hangs."""

    def paint(co, n):
        x, z = co[:, 0], co[:, 2]
        chip = struck(co, [(bx, bz, 0.085) for bx, bz in bolts_] + [(bx, bz, r * 1.1) for bx, bz, r in shots], len(bolts_) * 7 + int(wide * 10))
        foot = edge_of(z - 0, tall / 2, 0.20) * (z < 0)
        side = np.maximum(edge_of(x, wide / 2, 0.09), edge_of(z, tall / 2, 0.09))
        holds = hold + 0.08 * soft(co, 0.8, wide, 4) - chip - (0.50 * foot + 0.30 * side) * step(-0.25, 0.35, soft(co, 1.2, wide + 2, 3))
        streak = weeps_from(co, [(bx, -0.02, bz) for bx, bz in bolts_] + [(bx, -0.02, bz) for bx, bz, _ in shots], 0.9)
        return dict(four=(n[:, 1] < -0.1).astype(float), one=np.where(n[:, 1] < 0.3, holds, holds - 0.25), rust=np.clip(0.9 * streak + 0.35 * foot, 0, 1), soot=0.22 + 0.25 * step(0.0, 0.5, soft(co, 0.6, 3, 4)))

    return paint


def mitred(length, profile):
    """A frame member along x with its ends cut at 45 degrees; profile = [(out from the opening, y)]."""

    def base(bm, cell):
        pts = L.refine(profile, cell and 0.04)
        steps = max(4, math.ceil(length / cell)) if cell else 4
        L.loft(bm, [[(t * (length / 2 + u), y, u) for u, y in pts] for t in np.linspace(-1, 1, steps + 1)])

    return base


def screws(xs, y, z, r=0.030):
    def base(bm, cell):
        for x in xs:
            tube(bm, [(x, y + 0.02, z), (x, y - 0.010, z), (x, y - 0.022, z)], [r, r, r * 0.6], 12 if cell else 5)

    return base


def rust_foot(hold, seed):
    """A frame member: paint gone along the inner lip and at the mitres."""

    def paint(co, n):
        half = np.abs(co[:, 0]).max()
        return dict(one=hold + 0.10 * soft(co, 0.9, seed, 4) - 0.5 * edge_of(co[:, 0], half, 0.30) - 0.40 * step(0.10, 0.4, soft(co, 1.7, seed + 2, 3)), rust=0.3 * step(0.0, 0.5, soft(co, 1.0, seed + 4, 3)), soot=0.25)

    return paint


FRAME = [(0.0, -0.10), (0.045, -0.10), (0.05, -0.105), (0.05, -0.175), (0.065, -0.19), (0.205, -0.19), (0.22, -0.175), (0.22, 0.095), (0.205, 0.11), (0.0, 0.11)]
BEAD = [(-0.115, -0.045), (-0.105, -0.075), (0.02, -0.080), (0.02, -0.04)]
for name, length, seed, bent in (("FrameTop", WIDE, 1, (0.02, -0.01)), ("FrameFoot", WIDE, 2, (0.03, 0.055)), ("FrameTop2", WIDE, 3, (-0.02, -0.02)), ("FrameFoot2", WIDE, 4, (0.05, 0.035)), ("FrameTall", TALL, 5, (0.02, 0.01)), ("FrameTall2", TALL, 6, (-0.03, 0.01)), ("FrameShort", NAME, 7, (0.01, 0.0)), ("FrameShort2", NAME, 8, (-0.01, 0.0))):
    part(name, steel(paint="#8E8B7E", grain=0.8), mitred(length, FRAME), voxel=None, cell=0.034, texels=112, seed=70 + seed, relief=lambda co, n, s=seed: 0.004 * soft(co, 6, s, 3), paint=rust_foot(0.92, seed),
         warp=lambda co, k=bent, h=length / 2: co + np.stack([0 * co[:, 0], k[0] * np.cos(co[:, 0] / h * 1.5), k[1] * np.clip(1 - (co[:, 0] / h) ** 2, 0, 1)], axis=1))
for name, length, places in (("BeadLong", WIDE, (-3.5, -2.6, -1.6, -0.7, 0.3, 1.3, 2.2, 3.4)), ("BeadLong2", WIDE, (-3.4, -2.4, -1.5, 0.4, 1.4, 3.5)), ("BeadShort", NAME, (-0.6, 0.0, 0.6))):
    part(name, steel(paint="#AFA68C", grain=0.8), mitred(length, BEAD), voxel=None, cell=0.03, texels=112, seed=90 + len(name) + len(places), paint=rust_foot(0.90, len(places)), extras=[(screws(places, -0.078, -0.055), RUST)],
         warp=(lambda co: co - np.stack([0 * co[:, 0], 0.13 * np.exp(-(((co[:, 0] + 0.5) / 0.75) ** 2)), 0.05 * np.exp(-(((co[:, 0] + 0.5) / 0.75) ** 2))], axis=1)) if name == "BeadLong2" else None)

# the name: a letter hangs by one pin and shows clean enamel where it stood
NAME_TEXT = "ПЛАТФОРМА 63 КМ"
NAME_BOLTS = [(x, z) for x in (-3.3, -1.1, 1.1, 3.3) for z in (-0.55, 0.55)]
NAME_SHOTS = [(2.55, -0.38, 0.13), (-2.9, 0.40, 0.09)]
part("NameSheet", steel(paint=ENAMEL, grain=0.7), lambda bm, cell: box(bm, (-WIDE / 2, -0.02, -NAME / 2), (WIDE / 2, 0.02, NAME / 2), 0.0, cell or 0.85), voxel=None, cell=0.045,
     warp=dented([(-1.0, -0.2, 0.5, 0.06), (2.4, 0.3, 0.6, 0.07)] + [(x, z, 0.09, 0.07) for x, z, _ in NAME_SHOTS], None, [(-0.5, -0.78, 0.75, 0.12)]), paint=sheet_paint(WIDE, NAME, NAME_BOLTS, NAME_SHOTS))
part("NameText", steel(paint=INK, grain=0.7), glyphs(NAME_TEXT, 0.66, 0.095, moved={6: (0.05, -0.06, -15)}), voxel=None, cell=0.05, seed=31, paint=letter_paint(3))

# the timetable: a steel back with channels, and enamelled plates slid into them
TITLE_TEXT = "РАСПИСАНИЕ ПОЕЗДОВ"
COLUMNS = [-3.62, -2.62, 0.20, 1.35, 2.50, 3.62]
HEADS = ("№", "НАПРАВЛЕНИЕ", "ПРИБ.", "ОТПР.", "ПУТЬ")
ROWS, PITCH, FIRST = 8, 0.325, 0.62  # the first row's middle, from the board's


def table_back(bm, cell):
    c = cell or 1.5
    box(bm, (-WIDE / 2, -0.01, -TALL / 2), (WIDE / 2, 0.03, TALL / 2), 0.0, c)
    for i in range(ROWS + 2):  # the channels' lips
        z = FIRST + PITCH * (1.5 - i)
        box(bm, (COLUMNS[0] - 0.05, -0.062, z - 0.016), (COLUMNS[-1] + 0.05, 0.0, z + 0.016), 0.008, cell or 2.5)
    for x in COLUMNS:
        box(bm, (x - 0.022, -0.066, FIRST - PITCH * (ROWS - 0.5)), (x + 0.022, 0.0, FIRST + PITCH * 1.5), 0.008, c, "z")


part("TableBack", steel(paint="#6A6F68", grain=0.9), table_back, voxel=None, texels=86, cell=0.045, warp=dented([(1.6, -0.8, 0.9, 0.05)]),
     paint=lambda co, n: dict(one=0.86 + 0.12 * soft(co, 0.9, 4, 4) - 0.45 * edge_of(co[:, 2], TALL / 2, 0.35) * (co[:, 2] < 0) - 0.35 * step(0.1, 0.5, soft(co, 1.6, 6, 3)) - 0.35 * (co[:, 1] < -0.05), rust=0.35 * step(0.0, 0.5, soft(co, 0.8, 5, 3)), soot=0.35))
part("TitleSheet", steel(paint=INK, grain=0.7), enamel_sheet(7.24, 0.62, 0.05), voxel=None, cell=0.045, warp=dented([(2.0, 0.0, 0.4, 0.03)], None, [(2.9, -0.3, 0.5, 0.05)]), paint=sheet_paint(7.24, 0.62, [(x, 0) for x in (-3.5, 3.5)], [(-2.95, -0.12, 0.10)]),
     extras=[(screws((-3.5, 3.5), -0.03, 0.0, 0.04), RUST)])
part("TitleText", steel(paint=ENAMEL, grain=0.7), glyphs(TITLE_TEXT, 0.30, 0.065, track=0.20), voxel=None, cell=0.03, seed=37, paint=letter_paint(8))


def slot_plate(wide, seed, text=None, tall=PITCH - 0.045):
    """One slid-in plate: thin, a little bowed, a thumb-worn corner. Two of each width, none alike."""
    lines = [(text, 0.10, tall * 0.74, tall * 0.62)] if text else []
    name = f"Slot{seed}"
    coat = (lambda n, s: L.steel(n, s, paint="#C2BBA7", grain=0.7, ink=INK, picture=(picture(name, lines, wide, tall), (-wide / 2, -tall / 2), (wide / 2, tall / 2)))) if text else steel(paint=("#C2BBA7", "#B4AC96")[seed % 2], grain=0.75)
    rng = np.random.default_rng(seed)
    corner, nick = rng.choice((-1, 1)), rng.uniform(-0.4, 0.4)
    part(name, coat, lambda bm, cell: box(bm, (-wide / 2, -0.016, -tall / 2), (wide / 2, 0.006, tall / 2), 0.0, cell or max(0.9, wide / 3)), voxel=None, cell=0.03, seed=200 + seed,
         warp=dented([(rng.uniform(-0.3, 0.3) * wide, 0, 0.35, rng.uniform(-0.012, 0.012))], (corner, -0.4, 0.06, wide / 2 - 0.12)),
         paint=lambda co, n: dict(four=(n[:, 1] < -0.1).astype(float), one=0.94 + 0.10 * soft(co, 1.3, seed, 4) - struck(co, [(corner * wide / 2, -tall / 2, 0.07), (nick * wide, tall / 2 * (-1) ** seed, 0.05)], seed) - 0.3 * edge_of(co[:, 2], tall / 2, 0.03) * step(-0.1, 0.4, soft(co, 1.6, seed + 8, 3)), rust=0.18 * step(0.1, 0.5, soft(co, 1.5, seed + 2, 3)), soot=0.2 + 0.3 * step(0.1, 0.5, soft(co, 1.0, seed + 5, 4))))


for c in range(5):
    wide = COLUMNS[c + 1] - COLUMNS[c] - 0.06
    slot_plate(wide, c, HEADS[c])
    slot_plate(wide, 10 + c)
    slot_plate(wide, 21 + c)

for i in range(2):
    part(f"BoardPost{i + 1}", steel(paint=GREY, grain=0.9), lambda bm, cell: (box(bm, (-0.16, -0.16, 0.03), (0.16, 0.16, 9.28), 0.028, cell or 3.2, "z"), box(bm, (-0.185, -0.185, 9.26), (0.185, 0.185, 9.31), 0.012, cell)), voxel=None, texels=104, cell=0.05,
         relief=lambda co, n: 0.004 * soft(co, 5, 3, 3), warp=lambda co, i=i: co + np.stack([(0.06, -0.04)[i] * np.sin(co[:, 2] * 0.34), (0.02, 0.05)[i] * np.sin(co[:, 2] * 0.34), 0 * co[:, 0]], axis=1),
         paint=lambda co, n, i=i: dict(one=0.95 + 0.10 * soft(co, 0.7, 5 + i, 4) - 0.75 * np.exp(-co[:, 2] / 0.45) - 0.5 * near(co, [((0.16, 0, z), (0.1, 0.2, 0.08)) for z in (3.2, 4.75, 6.3, 7.5, 8.6)] + [((-0.16, 0, z), (0.1, 0.2, 0.08)) for z in (3.2, 4.75, 6.3, 7.5, 8.6)], 0.10) - 0.35 * step(0.15, 0.5, soft(co, 1.4, 8 + i, 3)), rust=np.clip(0.6 * np.exp(-co[:, 2] / 0.8) + spots(co, [(s * 0.16, 0, z) for z in (3.2, 6.3, 7.5, 8.6) for s in (-1, 1)], 0.8), 0, 1)))


def base_plate(bm, cell):
    box(bm, (-0.42, -0.42, 0.0), (0.42, 0.42, 0.07), 0.015, cell and 0.03)
    for a in range(4):  # gussets
        c, s = round(math.cos(a * math.pi / 2)), round(math.sin(a * math.pi / 2))
        lo, hi = (0.15 * c, 0.15 * s), (0.36 * c, 0.36 * s)
        w = 0.02
        ring = [(lo[0] - w * s, lo[1] - w * c), (hi[0] - w * s, hi[1] - w * c), (hi[0] + w * s, hi[1] + w * c), (lo[0] + w * s, lo[1] + w * c)]
        L.loft(bm, [[(*p, 0.05) for p in ring], [((p[0] * 0.55 if abs(p[0]) > 0.3 else p[0]), (p[1] * 0.55 if abs(p[1]) > 0.3 else p[1]), 0.36) for p in ring]])
    for i, (x, y) in enumerate((x, y) for x in (-0.31, 0.31) for y in (-0.31, 0.31)):  # studs, washers, nuts
        lathe(bm, [(0, 0.06), (0.085, 0.06), (0.085, 0.085), (0, 0.088)], 12 if cell else 6, (x, y, 0))
        lathe(bm, [(0, 0.08), (0.062, 0.08), (0.062, 0.145), (0.05, 0.155), (0, 0.156)], 6, (x, y, 0))
        lathe(bm, [(0, 0.15), (0.030, 0.15), (0.030, 0.20 + 0.03 * (i % 3)), (0, 0.21 + 0.03 * (i % 3))], 10 if cell else 5, (x, y, 0))


part("BasePlate", steel(paint=GREY, grain=0.9), base_plate, voxel=None, relief=lambda co, n: -0.008 * step(0.1, 0.6, soft(co, 5.0, 2, 3)), paint=lambda co, n: dict(one=0.62 + 0.25 * soft(co, 2, 3, 3) - 0.35 * (co[:, 2] > 0.09) * (np.hypot(np.abs(co[:, 0]) - 0.31, np.abs(co[:, 1]) - 0.31) < 0.10), rust=0.5, soot=0.4))


def tie_bar(bm, cell):
    """The short tube that holds a frame off its post, with a weld collar at each end."""
    box(bm, (-0.115, -0.05, -0.05), (0.115, 0.05, 0.05), 0.012, cell and 0.03)
    for x in (-0.10, 0.10):
        ring = [(x, 0.056 * math.cos(a) * 1.25, 0.056 * math.sin(a) * 1.25) for a in np.linspace(0, math.tau, 13 if cell else 5)]
        tube(bm, ring[:-1] + [ring[0]], 0.014, 5 if cell else 3)


part("StandOff", steel(paint=GREY, grain=0.9), tie_bar, voxel=None, cell=0.03, paint=lambda co, n: dict(one=0.85 - 0.6 * step(0.04, 0.09, np.abs(co[:, 0])), rust=0.4))
part("Stiffener", steel(paint=GREY, grain=0.9), lambda bm, cell: extrude(bm, [(0, 0), (0.18, 0), (0.18, 0.03), (0.03, 0.03), (0.03, 0.18), (0, 0.18)], -WIDE / 2 - 0.1, WIDE / 2 + 0.1, cell=cell or 4.0), voxel=None, texels=104, cell=0.036, paint=rust_foot(0.88, 9))

# --- The kilometre post ---

part("KmPost", concrete(one="#B4AE9D", two="#2F2E2B", lumps=0.35, grain=0.8), lambda bm: (box(bm, (-0.25, -0.25, -0.8), (0.25, 0.25, 7.80), 0.04, axis="z"), L.loft(bm, [[(x * w, y * w, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((0.245, 7.7), (0.245, 7.80), (0.03, 7.98))])), tris=620, arris=0.024, voxel=0.024, texels=104,
     cuts=[((0.26, -0.24, 0.9), (0.18, 0.17, 0.6)), ((-0.24, 0.22, 7.85), (0.2, 0.2, 0.22)), ((0.26, 0.24, 4.2), (0.12, 0.12, 0.45)), ((-0.25, -0.25, 5.1), (0.09, 0.09, 0.28))],
     grooves=[(wander((-0.25, -0.25, 3.0), (0.25, -0.25, 2.5), 2, 0.05), 0.016, 0.05), (wander((0.25, -0.25, 1.9), (0.25, 0.25, 2.2), 3, 0.05), 0.016, 0.05)],
     warp=lambda co: co + np.stack([0.016 * np.clip(co[:, 2], 0, None), 0.02 * np.sin(co[:, 2] * 0.5), 0 * co[:, 0]], axis=1),
     paint=lambda co, n: dict(one=0.95 + 0.10 * soft(co, 0.8, 3, 4) - 0.5 * np.exp(-np.clip(co[:, 2], 0, None) / 0.4) - 0.7 * near(co, [((0.26, 0.24, 4.2), (0.12, 0.12, 0.45)), ((-0.24, 0.22, 7.85), (0.2, 0.2, 0.22)), ((-0.25, -0.25, 5.1), (0.09, 0.09, 0.28))], 0.15), two=np.clip(0.5 + (1.15 - co[:, 2]) * 14, 0, 1) * (0.92 - 0.6 * np.exp(-np.clip(co[:, 2], 0, None) / 0.25) - 0.7 * near(co, [((0.26, -0.24, 0.9), (0.18, 0.17, 0.6))], 0.15)),
                              damp=np.clip(runs(co, n, 0.6) + 0.7 * np.exp(-np.clip(co[:, 2], 0, None) / 0.4), 0, 1), rust=spots(co, [(0.25, -0.2, 1.2), (0.32, 0.25, 6.4), (0.32, -0.25, 6.4), (-0.2, 0.25, 6.4), (-0.2, -0.25, 6.4)], 1.4)),
     moss=lambda co, n: 0.55 * np.exp(-np.clip(co[:, 2], 0, None) / 0.4) + 0.4 * np.clip(n[:, 2], 0, 1), extras=[(cage(0.16, -0.16, 0.45, 1.5, 0.2), RUST)])
KM_BOLTS = [(s * 0.34, z) for s in (-1, 1) for z in (-0.55, 0.55)]


def bolt_heads(places, y=-0.02):
    """Through-bolts on square washers, each stopped at its own turn."""

    def base(bm, cell):
        for i, (x, z) in enumerate(places):
            box(bm, (x - 0.062, y - 0.018, z - 0.062), (x + 0.062, y + 0.01, z + 0.062), 0, cell and 0.03)
            L.loft(bm, [[(x + r * math.cos(a), yy, z + r * math.sin(a)) for a in (0.4 * i + math.tau * k / 6 for k in range(6))] for r, yy in ((0.045, y), (0.045, y - 0.055), (0.036, y - 0.066))])

    return base


for number, shots, curl in (("63", [(0.52, 0.30, 0.16), (-0.35, -0.62, 0.10)], (1, 1, 0.42, 1.12)), ("64", [(-0.55, 0.12, 0.13)], (-1, -1, 0.55, 1.05))):
    part(f"Km{number}", steel(paint="#C4BEAC", grain=0.65), enamel_sheet(1.7, 1.7, 0.085), voxel=None, cell=0.035, warp=dented([(0.3, -0.3, 0.35, 0.03)] + [(x, z, r * 0.6, 0.07) for x, z, r in shots], curl),
         paint=sheet_paint(1.7, 1.7, KM_BOLTS, shots), extras=[(bolt_heads(KM_BOLTS), RUST)])
    part(f"KmText{number}", steel(paint="#24262A", grain=0.65), glyphs(number, 0.80, 0.040, 0.022, 0.12), voxel=None, cell=0.04, seed=int(number), warp=dented([(0.3, 0.10, 0.35, 0.03)], (curl[0], curl[1], curl[2], curl[3] + 0.40 * curl[1])), paint=letter_paint(int(number)))


def strap(bm, cell):
    """What clamps the two plates to the post: a flat iron behind each, and the bolts running through."""
    for x in (-0.268, 0.268):
        box(bm, (x - 0.016, -0.47, -0.075), (x + 0.016, 0.47, 0.075), 0.008, cell and 0.03, "y")
    for y in (-0.34, 0.34):
        tube(bm, [(-0.30, y, 0.0), (0.0, y, 0.0), (0.30, y, 0.0)], 0.028, 8 if cell else 4)


part("KmStrap", RUST, strap, voxel=None, relief=lambda co, n: -0.008 * step(0.1, 0.6, soft(co, 5.0, 4, 3)), paint=lambda co, n: dict(rust=0.3))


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
GROUPS["Halt_Track"] = [p for p in PARTS if p.startswith(("Sleeper", "Rail", "TiePlate", "Spike", "Fishplate", "Anchor", "Bed", "Stone"))]
GROUPS["Halt_Trim"] = [p for p in PARTS if not any(p in group for group in GROUPS.values())]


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


FENCES = {  # panels left to right: name, turned back to front, lean and settling in degrees
    "Halt_Fence_01": (("Panel1", 0, 0.6, 0.2), ("Panel3", 0, -0.8, -0.5), ("Panel6", 1, 0.3, 0.3), ("Panel2", 0, 1.1, -0.2)),
    "Halt_Fence_02": (("Panel6", 0, -0.5, 0.4), ("Panel4", 0, 3.2, 0.3), ("Panel1", 1, 0.9, -0.6), ("Panel3", 1, 0.2, 0.2)),
    "Halt_Fence_03": (("Panel2", 1, 0.7, -0.3), ("Panel5", 0, 0, 0), ("Panel1", 0, -1.0, 0.5), ("Panel6", 1, 0.8, -0.4)),
    "Halt_Fence_04": (("Panel3", 0, 0.4, 0.4), ("Panel6", 0, -0.7, -0.3), ("Panel2", 1, 1.4, 0.5), ("Panel1", 1, 0.5, -0.2)),
}
SILL = 0.50  # the gap under a panel


def fence(atlas, name, seed):
    """Twenty studs: posts five apart, a cast panel between each two, held by welded lugs. In Halt_Fence_03
    one panel has torn off its left-hand post and swung out over the drop."""
    rng = np.random.default_rng(seed)
    k = L.Piece(name, atlas)
    order = rng.permutation(4) + 1  # each of the four posts once
    for i, (panel, back, lean, settle) in enumerate(FENCES[name]):  # the next piece brings the far post
        x = -10 + i * 5
        k.add(f"FencePost{order[i]}", (x, rng.normal(0, 0.02), 0), (rng.normal(0, 0.9), rng.normal(0, 0.8), rng.normal(0, 1.5)))
        if panel == "Panel5":  # open like a gate, on the lug that held
            turn = math.radians(-94)
            middle = np.array([x + 4.72, 0.16]) - PANEL / 2 * np.array([math.cos(turn), math.sin(turn)])
            k.add(panel, (*middle, SILL - 0.05), (3.0, -4.0, -94)).add("Lug", (x + 4.76, 0.14, SILL + 2.95), (4, -6, -40)).add("Lug", (x + 0.27, -0.14, SILL + 0.5), (0, 24, 0))
            continue
        k.add(panel, (x + 2.5, 0, SILL), (lean, settle, 180 * back))
        for side in (-1, 1):
            for z in (0.55, 2.75):
                tip = -lean if back else lean  # a panel turned about leans the other way
                y = -math.sin(math.radians(tip)) * z
                if rng.random() < 0.14 and abs(lean) > 0.5:
                    continue  # rusted through: this is why it leans
                k.add("Lug", (x + 2.5 + side * 2.25, y - 0.140, SILL + z + rng.normal(0, 0.03)), (tip, rng.normal(0, 3), 0))
    return k


def stair_rail(atlas):
    """The panel that runs down beside the steps, cast to their slope."""
    k = L.Piece("Halt_StairRail_01", atlas)
    low, high = -0.35, TREADS * GOING + 0.3  # the top post stands on the deck
    middle = (low + high) / 2
    k.add("FencePost2", (0, low, 0.0), (0.6, 0.5, 90)).add("FencePost3", (0, high, HIGH), (-0.4, 0, 90))
    k.add("StairPanel", (0, middle, (middle - low) * STAIR_SLOPE + 0.62), (0, 0, 90), lambda co: co + np.stack([0.012 * (co[:, 2] - 2), 0 * co[:, 0], 0 * co[:, 0]], axis=1))
    for y, z in ((low + 0.27, 1.15), (low + 0.27, 3.0), (high - 0.27, HIGH + 0.95), (high - 0.27, HIGH + 2.7)):
        k.add("Lug", (0.135, y, z), (0, 0, 90))
    return k


def km_post(atlas):
    k = L.Piece("Halt_KmPost_01", atlas).add("KmPost")
    lean = 0.016 * 6.75 + 0.02 * 0  # the shaft has tipped this far at the plates
    for z in (6.2, 7.3):
        k.add("KmStrap", (lean, 0, z))
    for number, side, tilt in (("63", -1, 1.6), ("64", 1, -2.4)):
        k.add(f"Km{number}", (lean + side * 0.315, 0, 6.75), (0, tilt, 90 * side))
        k.add(f"KmText{number}", (lean + side * 0.332, 0, 6.75 - 0.40), (0, tilt, 90 * side))
    return k


SIDE = WIDE / 2 + 0.22 + 0.21 + 0.16  # a post's middle: past the frame and its tie bars


def framed(k, middle, tall, sides, longs, beads=False):
    """A mitred frame round an opening, stiffened behind."""
    top, foot = middle + tall / 2, middle - tall / 2
    k.add(longs[0], (0, 0, top)).add(longs[1], (0, 0, foot), (0, 180, 0))
    k.add(sides[0], (-WIDE / 2, 0, middle), (0, -90, 0)).add(sides[1], (WIDE / 2, 0, middle), (0, 90, 0))
    if beads:
        k.add("BeadLong", (0, 0, top)).add("BeadLong2", (0, 0, foot), (0, 180, 0)).add("BeadShort", (-WIDE / 2, 0, middle), (0, -90, 0)).add("BeadShort", (WIDE / 2, 0, middle), (0, 90, 0))
    for z in (middle - tall * 0.24, middle + tall * 0.24):
        k.add("Stiffener", (0, 0.035, z), (0, 0, 0))


GONE = {(1, 3), (2, 0), (2, 4), (4, 1), (4, 6), (3, 6)}  # (column, row): plates that fell out
SLIPPED = {(1, 5): (0.10, -0.03, 2.6), (2, 2): (0.05, -0.02, -6.0), (3, 3): (0.0, -0.045, 4.5), (4, 4): (-0.12, 0.0, 0.0)}


def board(atlas):
    """The name over the timetable, as on halt_117km: two posts, two frames held off them on tie bars."""
    rng = np.random.default_rng(12)
    k = L.Piece("Halt_Board_01", atlas)
    for i, x in enumerate((-SIDE, SIDE)):
        k.add(f"BoardPost{i + 1}", (x, 0, 0), (0, (0.0, 0.35)[i], 0)).add("BasePlate", (x, 0, 0), (0, 0, 90 * i))
    table, name = 4.75, 8.05
    framed(k, table, TALL, ("FrameTall", "FrameTall2"), ("FrameTop", "FrameFoot"))
    framed(k, name, NAME, ("FrameShort", "FrameShort2"), ("FrameTop2", "FrameFoot2"), True)
    for z, both in ((3.2, True), (4.75, True), (6.3, True), (7.55, True), (8.55, False)):
        for side in (-1, 1) if both else (-1,):
            k.add("StandOff", (side * (WIDE / 2 + 0.22 + 0.10), 0.0, z), (0, rng.normal(0, 1.0), 0))
    k.add("NameSheet", (0, 0, name)).add("NameText", (0.0, 0.015, name - 0.31))
    k.add("TableBack", (0, 0, table)).add("TitleSheet", (0, -0.03, table + 1.52), (0, -0.4, 0)).add("TitleText", (0, -0.015, table + 1.38), (0, -0.4, 0))
    for c in range(5):
        x = (COLUMNS[c] + COLUMNS[c + 1]) / 2
        k.add(f"Slot{c}", (x, -0.034, table + FIRST + PITCH), (0, rng.normal(0, 0.3), 0))
        for r in range(ROWS):
            if (c, r) in GONE:
                continue
            dx, dz, turn = SLIPPED.get((c, r), (rng.normal(0, 0.006), rng.normal(-0.004, 0.004), rng.normal(0, 0.25)))
            k.add(f"Slot{(10, 21)[(c + r + r // 3) % 2] + c}", (x + dx, -0.034 - 0.028 * (abs(turn) > 1), table + FIRST - PITCH * r + dz), (0, turn + 180 * int((c * 5 + r * 3) % 4 > 1), 0))  # half of them slid in upside down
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


def rest(on, seed):
    """Loose stone kicked up: on the sleepers near their edges, in the angle of the rail's foot."""
    rng = np.random.default_rng(seed)
    out = []
    for x, drop in on:
        for _ in range(rng.integers(2, 6)):
            y = rng.choice((-1, 1)) * rng.uniform(0.2, 3.4)
            if abs(abs(y) - SEAT) > 0.62:
                out.append((x + rng.choice((-1, 1)) * rng.uniform(0.12, 0.40), y, FOOT - 0.05 - drop - 0.025))
    for _ in range(26):
        x, side = rng.uniform(-9.8, 9.8), rng.choice((-1, 1))
        if abs((x + 10) % 2 - 1) > 0.5:
            out.append((x, side * (SEAT + rng.choice((-1, 1)) * rng.uniform(0.27, 0.42)), 0.15))
    return out


# ties left to right, which have sunk; plates' missing spikes; joint; how the rails have settled (little: a train runs on them)
TRACKS = {
    "Halt_Track_01": ((1, 2, 7, 3, 6, 1, 5, 2, 8, 6), {6: 0.07, 3: 0.03}, True, (0.5, -0.030, 0.015), 1),
    "Halt_Track_02": ((6, 4, 1, 7, 2, 3, 6, 1, 7, 5), {1: 0.09, 9: 0.05}, False, (-3.0, -0.040, -0.020), 2),
    "Halt_Track_03": ((3, 7, 6, 2, 1, 5, 7, 4, 1, 2), {5: 0.06, 0: 0.03}, True, (0.0, -0.040, 0.010), 3),
    "Halt_Track_04": ((7, 1, 5, 6, 4, 2, 1, 3, 6, 7), {2: 0.08, 4: 0.04}, False, (4.0, -0.035, 0.020), 1),
}


def track(atlas, name, seed):
    """Twenty studs of track sunk in its own stone. Its ends stay true, so any piece follows any other."""
    ties, sunk, joint, (low_at, low, kink), bed = TRACKS[name]
    rng = np.random.default_rng(seed)
    k = L.Piece(name, atlas)

    def settle(co):
        x = co[:, 0]
        calm = np.clip((10 - np.abs(x)) / 4, 0, 1) ** 2
        return co + np.stack([0 * x, calm * kink * np.sin(x * 0.7 + seed), calm * low * np.exp(-(((x - low_at) / 2.6) ** 2))], axis=1)

    level = lambda x: settle(np.array([[x, 0.0, 0.0]]))[0, 2]  # noqa: E731
    k.add(f"Bed{bed}", (0, 0, 0), (0, 0, 180 * (seed % 2)))
    on = []
    for i, v in enumerate(ties):
        x = -9 + i * 2 + rng.normal(0, 0.05)
        drop = sunk.get(i, 0) - level(x) + abs(rng.normal(0, 0.008))
        on.append((x, drop))
        k.add(f"Sleeper{v}", (x, rng.normal(0, 0.12), FOOT - 0.05 - HALF_TALL - drop), (rng.normal(0, 0.35), rng.normal(0, 1.3), 90 + rng.normal(0, 1.3) + 180 * int(rng.integers(2))))
        for side in (-1, 1):
            k.add(f"TiePlate{rng.integers(1, 3)}", (x, side * SEAT, FOOT - 0.045), (0, 0, rng.normal(0, 1.2) + 180 * int(rng.integers(2))), settle)
            for sx, way in ((0.17, -1), (-0.17, 1), (-0.15, -1), (0.16, 1)):
                if rng.random() < (0.45 if i in sunk else 0.12):
                    continue  # worked loose and gone
                up = rng.choice((0.0, 0.015, 0.05, 0.14), p=(0.6, 0.2, 0.13, 0.07))
                k.add("Spike", (x + sx, side * SEAT + way * 0.275, FOOT - 0.01 + up), (rng.normal(0, 2) + way * 60 * up, rng.normal(0, 3), 0 if way > 0 else 180), settle)
    turns = rng.permutation(3) + 1
    gap = 0.03 if joint else 0.0

    def laid(co):  # the gap in the middle comes out of the rails, whose far ends stay on the joint
        x = co[:, 0]
        return settle(np.stack([x + np.sign(x) * gap * (1 - np.abs(x) / 10), co[:, 1], co[:, 2]], axis=1))

    for n, side in enumerate((-1, 1)):
        k.add(f"Rail{turns[0 if side > 0 else 1]}", (-5, side * SEAT, FOOT), (0, 0, 0 if side > 0 else 180), laid)
        k.add(f"Rail{turns[2]}", (5, side * SEAT, FOOT), (0, 0, 180 if side > 0 else 0), laid)
        if joint:
            k.add("Fishplate1", (0, side * SEAT, FOOT), (0, 0, 0), settle).add(f"Fishplate{1 + n}", (0, side * SEAT, FOOT), (0, 0, 180), settle)
        for x in rng.choice((-8, -6, -4, 4, 6, 8), 2, replace=False):
            k.add("Anchor", (x + 0.49, side * SEAT, FOOT), (0, 0, 180 * int(rng.integers(2))), settle)
    for x, y, z in rest(on, seed):
        k.add(f"Stone{rng.integers(1, 7)}", (x, y, z), tuple(rng.uniform(0, 360, 3)))
    return k


def way(atlas):
    for i, name in enumerate(TRACKS):
        yield track(atlas, name, i + 5)


def trim(atlas):
    for i, name in enumerate(FENCES):
        yield fence(atlas, name, i + 1)
    yield stair_rail(atlas)
    yield km_post(atlas)
    yield board(atlas)
    yield lamp(atlas)
    yield L.Piece("Halt_Lamp_Bulb", atlas).add("Bulb")
    yield bench(atlas)


BUILD = {"Halt_Platform": platform, "Halt_Shelter": shelter, "Halt_Track": way, "Halt_Trim": trim}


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
        atlas.save(OUT, 0.60 if group == "Halt_Track" else 0.34)  # a rail's running line is true orange rust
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
