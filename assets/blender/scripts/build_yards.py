"""The Rail Yard and the Port, built to the benchmark street's standard (the asset audit's last
"blank boxes"). Each piece sits over Regions' greybox, which stays as the collider, or gets colliders
in code:

  RailBoxcar     44-long boxcar: ribbed corrugated sides, a sliding door half open, a curved roof,
                 end ladders, bogies with wheels, couplers, rust
  RailTanker     the same frame with a banded tank, a dome and a walkway
  RailFlatcar    a flat deck with stake pockets, a load of pipes chained down
  EngineShed     200 x 70 steel shed for the depot: portal frames, clad walls with panels gone, a
                 roof with a smoke vent and skylights, both ends open for the tracks, inspection pits
  SignalBox      a two-storey cabin: a concrete base, a glazed timber cab, an outside stair, a roof
  GantryCrane    a ship-to-shore crane: four braced legs, the boom out over the water, a trolley and
                 cab, ladders, wires
  QuayEdge       40 of quay edge: a kerb, bollards, tyre fenders, a ladder down
  PierBay        40 of pier: timber decking on piles, a kerb and bollards

    blender -b --factory-startup --python assets/blender/scripts/build_yards.py -- .
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))
sys.argv = [sys.argv[0], "--", ROOT]

import build_benchmark as B  # noqa: E402
import build_town as T  # noqa: E402

Z = Vector((0, 0, 1))
rng = random.Random(3131)
for _m in ("Clad", "Concrete", "Deck", "Rust", "Paint", "Ballast"):
    B.TILE[_m] = 8


def blk(g, mat, x0, x1, y0, y1, z0, z1, yaw=0.0):
    B.block(g, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), yaw=yaw)


def tube(g, mat, a, b, r, sides=6):
    B.tube(g, mat, tuple(a), tuple(b), r, r, sides)


def quad(g, mat, pts, inside):
    T.quad(g, mat, [tuple(p) for p in pts], tuple(inside))


# ------------------------------------------------------------------ rolling stock

def underframe(g, L=44.0, W=8.6):
    """Origin at rail level under the middle; the deck at 2.2, bogies at +-14 along x."""
    blk(g, "Steel", -L / 2, L / 2, -W / 2 + 0.6, W / 2 - 0.6, 1.6, 2.2)
    for s in (-1, 1):
        blk(g, "Steel", -L / 2, L / 2, s * (W / 2 - 0.9) - 0.25, s * (W / 2 - 0.9) + 0.25, 1.2, 2.2)
    for x in (-14.0, 14.0):
        blk(g, "Dark", x - 4, x + 4, -2.6, 2.6, 0.9, 1.6)
        for dx in (-2.6, 2.6):
            for s in (-1, 1):
                B.tube(g, "Wheel", (x + dx, s * 2.4, 0.95), (x + dx, s * 2.0, 0.95), 0.95, 0.95, 12)
                B.tube(g, "Steel", (x + dx, s * 2.5, 0.95), (x + dx, s * 2.4, 0.95), 1.05, 1.05, 12)
            tube(g, "Steel", Vector((x + dx, -2.4, 0.95)), Vector((x + dx, 2.4, 0.95)), 0.18, 6)
    for s in (-1, 1):
        a, b = sorted((s * L / 2, s * (L / 2 + 1.4)))
        blk(g, "Dark", a, b, -0.4, 0.4, 1.4, 2.0)  # the couplers
        blk(g, "Steel", s * (L / 2 + 1.4) - 0.3, s * (L / 2 + 1.4) + 0.3, -0.7, 0.7, 1.2, 2.2)


def boxcar(g):
    L, W, H = 42.0, 8.6, 11.0
    underframe(g)
    base = 2.2
    # ribbed sides with the door: corrugated panels between posts
    for s in (-1, 1):
        y = s * W / 2
        x = -L / 2
        while x < L / 2 - 0.01:
            x1 = min(L / 2, x + 2.0)
            door = -3.5 < (x + x1) / 2 < 3.5
            if not door:
                quad(g, "Rust" if rng.random() < 0.25 else "Paint", [(x, y, base), (x1, y, base), (x1, y, H - 0.4), (x, y, H - 0.4)], (x, 0, base + 3))
            blk(g, "Paint", x - 0.12, x + 0.12, y - 0.13, y + 0.13, base, H - 0.4)  # a post
            x = x1
        # the door: one leaf slid half across on its track, the gap dark
        off = s * 0.35
        blk(g, "Paint", -3.5 + (2.6 if s > 0 else 0), 3.5 + (2.6 if s > 0 else 0), y + off - 0.1, y + off + 0.1, base + 0.2, H - 0.8)
        blk(g, "Steel", -6, 6, y + off - 0.15, y + off + 0.15, H - 0.8, H - 0.5)
        quad(g, "Dark", [(-3.5, y - s * 0.3, base), (3.5, y - s * 0.3, base), (3.5, y - s * 0.3, H - 0.4), (-3.5, y - s * 0.3, H - 0.4)], (0, -s * 30, base + 3))
    for s in (-1, 1):
        quad(g, "Paint", [(s * L / 2, -W / 2, base), (s * L / 2, W / 2, base), (s * L / 2, W / 2, H - 0.4), (s * L / 2, -W / 2, H - 0.4)], (-s * 30, 0, base + 3))
        for k in range(7):
            z = base + 1 + k * 1.1
            tube(g, "Steel", Vector((s * (L / 2 + 0.3), W / 2 - 1.4, z)), Vector((s * (L / 2 + 0.3), W / 2 - 0.4, z)), 0.05, 4)
    # the curved roof
    n = 6
    for i in range(n):
        a0, a1 = -math.pi / 2 + i * math.pi / n, -math.pi / 2 + (i + 1) * math.pi / n
        y0, z0 = math.sin(a0) * W / 2, H - 0.4 + math.cos(a0) * 0.9
        y1, z1 = math.sin(a1) * W / 2, H - 0.4 + math.cos(a1) * 0.9
        quad(g, "Roof", [(-L / 2, y0, z0), (L / 2, y0, z0), (L / 2, y1, z1), (-L / 2, y1, z1)], (0, 0, H - 4))
    blk(g, "Steel", -L / 2, L / 2, -0.5, 0.5, H + 0.45, H + 0.6)


def tanker(g):
    L = 42.0
    underframe(g)
    blk(g, "Steel", -L / 2, L / 2, -4.2, 4.2, 2.2, 2.5)
    B.tube(g, "Tank", (-L / 2 + 1, 0, 6.4), (L / 2 - 1, 0, 6.4), 3.9, 3.9, 18)
    for s in (-1, 1):
        B.tube(g, "Tank", (s * (L / 2 - 1), 0, 6.4), (s * (L / 2 - 0.2), 0, 6.4), 3.9, 3.0, 18)
    for x in (-12, 0, 12):
        B.tube(g, "Steel", (x - 0.2, 0, 6.4), (x + 0.2, 0, 6.4), 4.0, 4.0, 18)
    B.tube(g, "Steel", (0, 0, 10.2), (0, 0, 11.4), 1.4, 1.2, 12)
    blk(g, "Grate", -6, 6, -1.4, 1.4, 10.2, 10.35)
    for s in (-1, 1):
        tube(g, "Steel", Vector((-6, s * 1.4, 10.35)), Vector((6, s * 1.4, 10.35)), 0.06, 4)
        tube(g, "Steel", Vector((-6, s * 1.4, 11.6)), Vector((6, s * 1.4, 11.6)), 0.06, 4)
    for k in range(8):
        tube(g, "Steel", Vector((7, -0.5, 2.6 + k * 1.0)), Vector((7, 0.5, 2.6 + k * 1.0)), 0.05, 4)


def flatcar(g):
    L = 42.0
    underframe(g)
    blk(g, "Deck", -L / 2, L / 2, -4.3, 4.3, 2.2, 2.6)
    for x in range(-20, 21, 5):
        for s in (-1, 1):
            blk(g, "Steel", x - 0.15, x + 0.15, s * 4.3 - 0.15, s * 4.3 + 0.15, 2.6, 4.6)
    # a load of pipes, chained down
    for row in range(3):
        for k in range(4 - row):
            y = -3.0 + k * 2.0 + row * 1.0
            z = 3.6 + row * 1.7
            B.tube(g, "Rust", (-18, y, z), (18, y, z), 0.9, 0.9, 10)
            B.tube(g, "Dark", (-18.02, y, z), (-17.98, y, z), 0.7, 0.7, 10)
    for x in (-12, 0, 12):
        tube(g, "Steel", Vector((x, -4.3, 2.6)), Vector((x, 0, 8.4)), 0.07, 4)
        tube(g, "Steel", Vector((x, 0, 8.4)), Vector((x, 4.3, 2.6)), 0.07, 4)


def track_bay(g):
    """80 of track along x: a ballast bed with sloped shoulders, sleepers every 3, rails on top
    (their tops at 0.6, where Regions' greybox rails are)."""
    L = 80.0
    quad(g, "Ballast", [(-L / 2, -3.6, 0.32), (L / 2, -3.6, 0.32), (L / 2, 3.6, 0.32), (-L / 2, 3.6, 0.32)], (0, 0, -10))
    for s in (-1, 1):
        quad(g, "Ballast", [(-L / 2, s * 3.6, 0.32), (L / 2, s * 3.6, 0.32), (L / 2, s * 5.2, 0.0), (-L / 2, s * 5.2, 0.0)], (0, 0, -10))
    x = -L / 2 + 1.5
    while x < L / 2 - 1:
        blk(g, "Sleeper", x - 0.45, x + 0.45, -3.3, 3.3, 0.2, 0.42, yaw=rng.uniform(-0.03, 0.03))
        x += 3.0
    for s in (-1, 1):
        blk(g, "Rail", -L / 2, L / 2, s * 2.4 - 0.12, s * 2.4 + 0.12, 0.42, 0.6)
        blk(g, "Rail", -L / 2, L / 2, s * 2.4 - 0.3, s * 2.4 + 0.3, 0.42, 0.48)


# ------------------------------------------------------------------ the depot and the signal box

def engine_shed(g):
    """200 along x, 70 across, eaves at 24, ridge at 32; open at both ends for the tracks."""
    hx, hy, h, ridge = 100.0, 35.0, 24.0, 32.0
    bay = 10.0
    x = -hx
    while x <= hx + 0.01:
        for s in (-1, 1):
            blk(g, "Steel", x - 0.5, x + 0.5, s * hy - 0.4, s * hy + 0.4, 0, h)
            a, b = Vector((x, s * hy, h)), Vector((x, 0, ridge))
            T.obox(g, "Steel", (a + b) / 2, Vector((0.35, 0, 0)), (b - a) / 2, (b - a).cross(Vector((1, 0, 0))).normalized() * 0.6)
        x += bay
    # the long walls: clad, panels missing, a band of glazing high up
    for s in (-1, 1):
        y = s * hy
        x = -hx
        while x < hx - 0.01:
            x1 = min(hx, x + 4.0)
            if rng.random() > 0.08:
                quad(g, "Clad", [(x, y, 0.6), (x1, y, 0.6), (x1, y, h - 5), (x, y, h - 5)], (x, s * 30, 8))
                quad(g, "Clad", [(x, y - s * 0.1, 0.6), (x1, y - s * 0.1, 0.6), (x1, y - s * 0.1, h - 5), (x, y - s * 0.1, h - 5)], (x, -s * 30, 8))
            quad(g, "Glazing" if rng.random() > 0.3 else "Dark", [(x, y, h - 5), (x1, y, h - 5), (x1, y, h), (x, y, h)], (x, s * 30, h - 2))
            x = x1
        blk(g, "Concrete", -hx, hx, s * hy - 0.6, s * hy + 0.6, 0, 0.6)
    # the gable ends: clad above the door openings (two track doors, 16 wide, 18 high, each end)
    for s in (-1, 1):
        x = s * hx
        for y0, y1 in ((-hy, -26), (-10, 10), (26, hy)):
            quad(g, "Clad", [(x, y0, 0.6), (x, y1, 0.6), (x, y1, 18), (x, y0, 18)], (x + s * 30, 0, 8))
            quad(g, "Clad", [(x - s * 0.1, y0, 0.6), (x - s * 0.1, y1, 0.6), (x - s * 0.1, y1, 18), (x - s * 0.1, y0, 18)], (x - s * 30, 0, 8))
        quad(g, "Clad", [(x, -hy, 18), (x, hy, 18), (x, hy, h), (x, -hy, h)], (x + s * 30, 0, 20))
        T.tri(g, "Clad", (x, -hy, h), (x, hy, h), (x, 0, ridge), (x - s * 10, 0, h))
        for yc in (-18, 18):
            blk(g, "Steel", x - 0.4, x + 0.4, yc - 8.6, yc + 8.6, 18, 18.8)
    # the roof: sheets with skylights (some broken), a smoke vent along the ridge
    for s in (-1, 1):
        x0 = -hx - 1
        while x0 < hx:
            x1 = min(hx + 1, x0 + 6)
            mat = "Glazing" if int((x0 + hx) / 6) % 4 == 2 else "Roof"
            if mat == "Glazing" and rng.random() < 0.3:
                x0 = x1
                continue
            pts = [(x0, s * (hy + 1), h - 0.3), (x1, s * (hy + 1), h - 0.3), (x1, 0, ridge), (x0, 0, ridge)]
            quad(g, mat, pts, (x0, 0, h - 10))
            quad(g, "Dark", [(p[0], p[1] * 0.98, p[2] - 0.2) for p in pts], (x0, 0, ridge + 10))
            x0 = x1
    blk(g, "Roof", -hx + 10, hx - 10, -2.5, 2.5, ridge + 1.6, ridge + 2.0)
    for x in range(int(-hx) + 10, int(hx) - 9, 8):
        blk(g, "Steel", x - 0.2, x + 0.2, -2.4, 2.4, ridge, ridge + 1.6)
    # inside: the floor, two tracks through it over inspection pits
    blk(g, "Concrete", -hx, hx, -hy, hy, 0, 0.6)
    for yc in (-18.0, 18.0):
        blk(g, "Dark", -hx + 4, hx - 4, yc - 1.8, yc + 1.8, 0.58, 0.62)
        for s in (-1, 1):
            blk(g, "Rail", -hx, hx, yc + s * 2.4 - 0.15, yc + s * 2.4 + 0.15, 0.6, 1.05)


def signal_box(g):
    w, d = 6.0, 4.5
    blk(g, "Concrete", -w, w, -d, d, 0, 7)
    blk(g, "Dark", -1.2, 1.2, -d - 0.05, -d + 0.05, 0.2, 5.5)  # the door below
    blk(g, "Concrete", -w - 0.4, w + 0.4, -d - 0.4, d + 0.4, 7, 7.6)
    # the cab: timber posts, glazing all round (some broken), a boarded half
    for x in (-w, -w / 3, w / 3, w):
        for y in (-d, d):
            blk(g, "Timber", x - 0.2, x + 0.2, y - 0.2, y + 0.2, 7.6, 13.4)
    for y in (-d, d):
        blk(g, "Timber", -w, w, y - 0.15, y + 0.15, 7.6, 9.2)
        blk(g, "Timber", -w, w, y - 0.2, y + 0.2, 13.0, 13.4)
        for k in range(3):
            x0 = -w + k * 2 * w / 3
            if rng.random() > 0.2:
                quad(g, "Glazing", [(x0 + 0.2, y, 9.2), (x0 + 2 * w / 3 - 0.2, y, 9.2), (x0 + 2 * w / 3 - 0.2, y, 13.0), (x0 + 0.2, y, 13.0)], (0, -math.copysign(30, y), 11))
    for x in (-w, w):
        blk(g, "Timber", x - 0.15, x + 0.15, -d, d, 7.6, 13.4)
    blk(g, "Timber", -w, w, -d, d, 7.6, 7.8)
    # the roof, the stair up the side
    for s in (-1, 1):
        quad(g, "Roof", [(-w - 0.8, s * (d + 0.8), 13.4), (w + 0.8, s * (d + 0.8), 13.4), (w + 0.8, 0, 15.6), (-w - 0.8, 0, 15.6)], (0, 0, 10))
    for k in range(12):
        x = w + 1.2
        y = -d + 1 + k * 0.62
        z = k * 0.65
        blk(g, "Steel", x - 0.9, x + 0.9, y - 0.3, y + 0.3, z + 0.5, z + 0.65)
    tube(g, "Steel", Vector((w + 2.2, -d + 1, 1.5)), Vector((w + 2.2, -d + 8.4, 9.3)), 0.06, 4)
    # levers seen through the glass, a nameboard
    for k in range(10):
        x = -w + 1 + k * 1.1
        blk(g, "Lever", x - 0.08, x + 0.08, -0.2, 0.2, 7.8, 9.4)
    blk(g, "Board", -3, 3, -d - 0.5, -d - 0.3, 13.4, 14.4)


# ------------------------------------------------------------------ the port

def gantry_crane(g):
    """Legs at x +-0 / y +-18 on the quay; the boom out along +x (over the water) at 72."""
    legs = [(-8, -18), (-8, 18), (8, -18), (8, 18)]
    for x, y in legs:
        blk(g, "CranePaint", x - 1.6, x + 1.6, y - 1.6, y + 1.6, 0, 66)
        blk(g, "Dark", x - 2.2, x + 2.2, y - 2.2, y + 2.2, 0, 2.4)
    for z in (20, 44):
        for y in (-18, 18):
            blk(g, "CranePaint", -8, 8, y - 1, y + 1, z, z + 2)
        for x in (-8, 8):
            blk(g, "CranePaint", x - 1, x + 1, -18, 18, z, z + 2)
    for y in (-18, 18):
        tube(g, "CranePaint", Vector((-8, y, 2.4)), Vector((8, y, 20)), 0.6, 6)
        tube(g, "CranePaint", Vector((8, y, 2.4)), Vector((-8, y, 20)), 0.6, 6)
    # the boom: a box girder pair from behind the legs out over the water
    for y in (-4.5, 4.5):
        blk(g, "CranePaint", -40, 120, y - 1.6, y + 1.6, 66, 72)
        for x in range(-38, 120, 8):
            blk(g, "Steel", x - 0.2, x + 0.2, y - 1.65, y + 1.65, 66.5, 71.5)
    blk(g, "CranePaint", -40, -24, -10, 10, 60, 66)  # the machinery house and counterweight
    blk(g, "Dark", -42, -26, -8, 8, 52, 60)
    # the A-frame and the stays
    for y in (-18, 18):
        tube(g, "CranePaint", Vector((-8, y, 66)), Vector((0, y * 0.4, 92)), 0.8, 8)
        tube(g, "CranePaint", Vector((8, y, 66)), Vector((0, y * 0.4, 92)), 0.8, 8)
    for x in (40, 80, 118):
        for y in (-4.5, 4.5):
            tube(g, "Wire", Vector((0, y, 92)), Vector((x, y, 72)), 0.08, 4)
    # the trolley and the cab hanging under it, the spreader on its wires
    blk(g, "CranePaint", 60, 72, -6, 6, 64, 66)
    blk(g, "Steel", 62, 70, -3, 3, 58, 64)
    for k in range(3):
        quad(g, "Glazing", [(62 + k * 2.6, -3.05, 59), (64.4 + k * 2.6, -3.05, 59), (64.4 + k * 2.6, -3.05, 63), (62 + k * 2.6, -3.05, 63)], (66, 30, 61))
    for y in (-2.0, 2.0):
        tube(g, "Wire", Vector((66, y, 64)), Vector((66, y, 30)), 0.05, 4)
    blk(g, "CranePaint", 59, 73, -4, 4, 29, 30.4)
    # a ladder up one leg, platforms
    for k in range(50):
        z = 3 + k * 1.2
        tube(g, "Steel", Vector((-9.7, -18.8, z)), Vector((-9.7, -17.2, z)), 0.05, 4)
    blk(g, "Grate", -10, 10, -20, 20, 44, 44.2)


def quay_edge(g):
    """40 along y; the quay's water face at x = 0 toward +x, its top at 1."""
    blk(g, "Concrete", -1.2, 0.4, -20, 20, 1.0, 1.6)
    for y in (-14, 0, 14):
        B.tube(g, "Iron", (-0.8, y, 1.6), (-0.8, y, 2.8), 0.6, 0.5, 10)
        B.tube(g, "Iron", (-0.8, y, 2.8), (-0.8, y, 3.1), 0.8, 0.8, 10)
    for y in (-7, 7):
        for z in (-1.0, -3.0):
            B.tube(g, "Rubber", (0.9, y, z - 0.5), (0.9, y, z + 0.5), 0.95, 0.95, 12)  # a tyre fender
        tube(g, "Wire", Vector((0.4, y, 1.0)), Vector((0.9, y, -0.4)), 0.05, 4)
    for k in range(8):
        z = 0.6 - k * 0.9
        tube(g, "Iron", Vector((0.5, 18.2, z)), Vector((0.5, 19.2, z)), 0.05, 4)
    for y in (18.2, 19.2):
        tube(g, "Iron", Vector((0.5, y, 1.0)), Vector((0.5, y, -6)), 0.07, 4)
    quad(g, "Stain", [(0.42, -20, -2), (0.42, 20, -2), (0.42, 20, 0.8), (0.42, -20, 0.8)], (-30, 0, 0))


def pier_bay(g):
    """40 along x, 40 across (y), the deck top at 0.6 (the greybox slab's), piles down to -12."""
    hx, hy = 20.0, 20.0
    y = -hy
    while y < hy - 0.01:
        y1 = min(hy, y + 1.0)
        blk(g, "Deck", -hx, hx, y + 0.04, y1 - 0.04, 0.3, 0.62 + rng.uniform(-0.03, 0.03))
        y = y1
    for x in (-hx + 2, -hx + 14, hx - 14, hx - 2):
        for yy in (-hy + 2, -6, 6, hy - 2):
            B.tube(g, "Timber", (x, yy, -12), (x, yy, 0.3), 0.6, 0.55, 8)
    for s in (-1, 1):
        blk(g, "Timber", -hx, hx, s * hy - 0.4, s * hy + 0.4, 0.6, 1.2)
        for x in (-12, 4):
            B.tube(g, "Iron", (x, s * (hy - 1.2), 0.6), (x, s * (hy - 1.2), 1.7), 0.5, 0.42, 10)
    for x in (-hx, hx):
        blk(g, "Timber", x - 0.3, x + 0.3, -hy, hy, -0.4, 0.3)


PIECES = {
    "RailBoxcar": boxcar, "RailTanker": tanker, "RailFlatcar": flatcar, "TrackBay": track_bay, "EngineShed": engine_shed,
    "SignalBox": signal_box, "GantryCrane": gantry_crane, "QuayEdge": quay_edge, "PierBay": pier_bay,
}


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    for name, fn in PIECES.items():
        fn(name)
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as H

    objs = H.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    out = os.path.join(ROOT, "assets", "export", "Yards_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Yards_Kit.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
