"""The Contested Zone's military kit and Vault 7, built to the benchmark street's standard.

Walk-in buildings (written to src/shared/Config/MilitaryLayout.luau, the CityBuildingsLayout schema,
merged by MapService/Buildings for Contested lots):
  Barracks      prefab hut: clad walls on a plinth, a tin roof, two doors, windows, bunks,
                footlockers, a stove, a table, arms lockers
  CommandPost   squat concrete post: slit windows, a sandbagged roof with a radio mast, a map table,
                a radio desk, filing cabinets, an arms locker

Pieces placed by code (each over a greybox collider or with colliders added in code):
  WallBay       40 of the zone's wall: four precast blast-wall panels a side, footings, joints,
                lifting eyes, streaks, razor wire on top
  Gatehouse     a gate in the wall: two concrete sentry towers with cabs and searchlights, a gantry
                with a sign board, a guard booth, a barrier arm, a mesh gate leaf slid half open
  Helipad       34 x 34 landing pad: jointed slab, painted circle and H, edge lights, tie-downs
  Hesco         four-cell gabion barrier: wire mesh, liner, earth fill
  LightTower    a floodlight trailer: mast, four lamps, outriggers
  VentStack     Vault 7's 72-stud ventilation stack: banded, a cowl, a ladder, an aviation lamp
  VaultShell    Vault 7's bunker over the door BunkerService builds: thick sloped walls, an
                overhanging roof slab, a spalled corner, ash, earth banked up the sides and back
  ExitHatch     the vault's way out on the surface: a concrete collar and an open steel lid
  VaultRoom     the vault inside: ribbed concrete, a painted band, conduit and cable trays, lamps
  VaultCorridor the corridor and the stair landing down from the door: pipes, lamp cages, steps
  WeaponsLocker, SupplyLocker, AmmoCrate, MedCabinet    the eight containers' looks
  Bunks, CrateStack, VaultDesk    the living quarters and the cover between the lockers

    blender -b --factory-startup --python assets/blender/scripts/build_military.py -- .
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
import ruin_lib as RL  # noqa: E402

Z = Vector((0, 0, 1))
rng = random.Random(4242)
for _m in ("Concrete", "Clad", "Board", "Tin", "Floorboard", "Earth", "Liner"):
    B.TILE[_m] = 8

SIZES = {}
LOOT = []
ENTRANCES = []


def blk(g, mat, x0, x1, y0, y1, z0, z1, yaw=0.0):
    B.block(g, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), yaw=yaw)


def box(g, mat, x0, x1, y0, y1, z0, z1, solid=True):
    blk(g, mat, x0, x1, y0, y1, z0, z1)
    if solid:
        T.solid(g, x0, x1, y0, y1, z0, z1)


def tube(g, mat, a, b, r, sides=6):
    B.tube(g, mat, tuple(a), tuple(b), r, r, sides)


def spot(g, kind, at, facing, size=(3.0, 3.0)):
    LOOT.append((g, kind, Vector(at), Vector(facing), size))


def quad(g, mat, pts):
    B.add(g, mat, [tuple(p) for p in pts], [(0, 0), (1, 0), (1, 1), (0, 1)])


def wall(g, a, n, w, h, holes, t=0.5, out="Clad", inn="Board", z0=0.0, solid=True, cap=True):
    """A wall with real holes. `a` is its left end seen from outside, `n` its outward normal; holes
    are (u0, u1, v0, v1) along it. The outer face, the inner face, the reveals and the colliders."""
    a, n = Vector(a), Vector(n)
    fo = B.Fr(g, a + Z * z0, n, w)
    fi = B.Fr(g, a + fo.u * w - n * t + Z * z0, -n, w)
    edges = sorted({0.0, w} | {u for h_ in holes for u in (h_[0], h_[1])})
    for ua, ub in zip(edges, edges[1:]):
        if ub - ua < 1e-4:
            continue
        cut = sorted((h_[2], h_[3]) for h_ in holes if h_[0] <= ua + 1e-4 and h_[1] >= ub - 1e-4)
        v = 0.0
        filled = []
        for v0, v1 in cut:
            if v0 > v:
                filled.append((v, v0))
            v = max(v, v1)
        if v < h:
            filled.append((v, h))
        for va, vb in filled:
            fo.rect(out, ua, ub, va, vb, 0)
            fi.rect(inn, w - ub, w - ua, va, vb, 0)
            if solid:
                p, q = fo.p(ua, va, 0), fo.p(ub, vb, -t)
                T.solid(g, min(p.x, q.x), max(p.x, q.x), min(p.y, q.y), max(p.y, q.y), p.z, q.z)
    for u0, u1, v0, v1 in holes:
        fo.reveal(out, u0, u1, v0, v1, t)
    if cap:
        fo.box(out, -0.05, w + 0.05, h, h + 0.15, -t - 0.05, 0.05)
    return fo


# ------------------------------------------------------------------ walk-in buildings

def barracks(g):
    w, d, h, base = 22.0, 10.0, 9.0, 0.6
    ridge = h + 2.6
    SIZES[g] = (2 * w + 2, 2 * d + 2, base + ridge + 0.6)
    box(g, "Concrete", -w - 0.6, w + 0.6, -d - 0.6, d + 0.6, 0, base)
    blk(g, "Floorboard", -w + 0.5, w - 0.5, -d + 0.5, d - 0.5, base, base + 0.05)
    win = lambda u: (u, u + 3.6, 3.0, 6.2)  # noqa: E731
    front = [win(4), win(10), (20.0, 24.0, 0.0, 7.4), win(30), win(36)]
    back = [(2.0, 6.0, 0.0, 7.4), win(12), win(20), win(28), win(36)]
    walls = [
        ((-w, -d, 0), (0, -1, 0), 2 * w, front),
        ((w, d, 0), (0, 1, 0), 2 * w, back),
        ((w, -d, 0), (1, 0, 0), 2 * d, [win(8.2)]),
        ((-w, d, 0), (-1, 0, 0), 2 * d, [win(8.2)]),
    ]
    for a, n, length, holes in walls:
        fo = wall(g, a, n, length, h, holes, z0=base)
        for u0, u1, v0, v1 in holes:
            if v0 > 0:  # a window: frame, sill, glass (some gone), blind
                fo.box("Trim", u0 - 0.2, u1 + 0.2, v0 - 0.35, v0, 0, 0.25)
                fo.box("Trim", u0 - 0.2, u1 + 0.2, v1, v1 + 0.2, 0, 0.12)
                if rng.random() > 0.35:
                    fo.rect("Glass", u0, u1, v0, v1, -0.25)
            else:
                fo.box("Trim", u0 - 0.25, u0, v0, v1 + 0.25, 0, 0.15)
                fo.box("Trim", u1, u1 + 0.25, v0, v1 + 0.25, 0, 0.15)
                fo.box("Trim", u0, u1, v1, v1 + 0.25, 0, 0.15)
        # battens over the panel joints
        u = 2.4
        while u < length - 0.5:
            if not any(h0 - 0.3 < u < h1 + 0.3 for h0, h1, _, _ in holes):
                fo.box("Clad", u - 0.08, u + 0.08, 0.2, h, 0, 0.12, ends=False)
            u += 2.4
    # ceiling, roof, gables
    blk(g, "Board", -w, w, -d, d, base + h, base + h + 0.15)
    T.solid(g, -w, w, -d, d, base + h, base + ridge)
    for s in (-1, 1):
        x0 = -w - 1.2
        while x0 < w + 1.2:
            x1 = min(w + 1.2, x0 + 2.4)
            pts = [(x0, s * (d + 1.2), base + h - 0.3), (x1, s * (d + 1.2), base + h - 0.3), (x1, 0, base + ridge), (x0, 0, base + ridge)]
            if s > 0:
                pts = [pts[1], pts[0], pts[3], pts[2]]
            T.quad(g, "Tin" if rng.random() > 0.08 else "Rust", pts, (0, 0, base))
            x0 = x1
    for x, sgn in ((-w, -1), (w, 1)):
        T.tri(g, "Clad", (x, -d, base + h), (x, d, base + h), (x, 0, base + ridge), (x - sgn * 4, 0, base + h))
    # the stove's flue up through the roof
    tube(g, "Steel", Vector((w - 4, 4, base)), Vector((w - 4, 4, base + ridge + 2)), 0.3, 8)
    tube(g, "Dark", Vector((w - 4, 4, base)), Vector((w - 4, 4, base + 3)), 0.9, 10)
    # bunks along the back wall, footlockers at their ends
    for k, x in enumerate((-w + 3, -w + 11, -w + 19, w - 19, w - 11)):
        y = d - 1.6
        for z in (1.4, 4.6):
            blk(g, "Mattress", x - 3.2, x + 3.2, y - 1.4, y + 1.4, base + z, base + z + 0.5)
            blk(g, "Steel", x - 3.3, x + 3.3, y - 1.5, y + 1.5, base + z - 0.15, base + z)
        for sx in (-3.2, 3.2):
            for sy in (-1.4, 1.4):
                tube(g, "Steel", Vector((x + sx, y + sy, base)), Vector((x + sx, y + sy, base + 6.4)), 0.08, 4)
        T.solid(g, x - 3.3, x + 3.3, y - 1.5, y + 1.5, base, base + 6.4)
        fx = x + (1.6 if k % 2 else -1.6)
        box(g, "Locker", fx - 1.2, fx + 1.2, y - 3.9, y - 2.5, base, base + 1.4)
        if k in (0, 2, 4):
            spot(g, "footlocker", (fx, y - 3.2, base + 0.8), (0, -1, 0), (2.4, 1.4))
    # a table and benches by the door, arms lockers on the west end
    box(g, "Wood", -4, 4, -3.6, -1.6, base + 2.6, base + 2.8)
    for sx in (-3.6, 3.6):
        box(g, "Wood", sx - 0.15, sx + 0.15, -3.4, -1.8, base, base + 2.6, solid=False)
    for sy in (-5.0, -0.2):
        box(g, "Wood", -3.8, 3.8, sy - 0.5, sy + 0.5, base + 1.4, base + 1.6, solid=False)
    for k in range(3):
        yy = -d + 3 + k * 2.2
        box(g, "Locker", -w + 0.6, -w + 2.4, yy - 1.0, yy + 1.0, base, base + 6.2)
    spot(g, "armslocker", (-w + 3.2, -d + 5.2, base + 3.0), (1, 0, 0), (3.0, 4.0))
    ENTRANCES.append((g, Vector((-w + 22, -d, 0)), 2.5))
    ENTRANCES.append((g, Vector((w - 4, d, 0)), 2.5))


def command_post(g):
    w, d, h = 13.0, 10.0, 11.0
    t = 1.2
    SIZES[g] = (2 * w + 2, 2 * d + 2, h + 3.6)
    box(g, "Concrete", -w - 0.4, w + 0.4, -d - 0.4, d + 0.4, 0, 0.4)
    slit = lambda u: (u, u + 2.4, 5.2, 6.6)  # noqa: E731
    walls = [
        ((-w, -d, 0), (0, -1, 0), 2 * w, [slit(3), (11.0, 15.0, 0.0, 7.6), slit(20.6)]),
        ((w, d, 0), (0, 1, 0), 2 * w, [slit(3), (20.0, 23.6, 0.0, 7.6), slit(11)]),
        ((w, -d, 0), (1, 0, 0), 2 * d, [slit(4), slit(13.6)]),
        ((-w, d, 0), (-1, 0, 0), 2 * d, [slit(4), slit(13.6)]),
    ]
    for a, n, length, holes in walls:
        fo = wall(g, a, n, length, h, holes, t=t, out="Concrete", inn="Plaster", z0=0.4, cap=False)
        fo.box("Concrete", -0.2, length + 0.2, h - 0.6, h + 0.2, 0, 0.35)  # a cast band at the top
        for u0, u1, v0, v1 in holes:
            if v0 > 0:
                fo.box("Steel", u0, u1, v0 - 0.1, v0, -t, 0.05)
        # streaks under the band
        for _ in range(5):
            u = rng.uniform(1, length - 1)
            fo.rect("Stain", u, u + rng.uniform(0.3, 1.0), rng.uniform(2, 6), h - 0.6, 0.03)
    blk(g, "Board", -w + t, w - t, -d + t, d - t, 0.4, 0.45)
    box(g, "Concrete", -w - 0.3, w + 0.3, -d - 0.3, d + 0.3, h + 0.4, h + 1.4)
    blk(g, "Plaster", -w + t, w - t, -d + t, d - t, h + 0.3, h + 0.4)
    # sandbag parapet on the roof, a radio mast and its antennas
    for k in range(2):
        z = h + 1.4 + k * 0.85
        x = -w + (0.75 if k else 0.0)
        while x < w:
            for y in (-d + 0.2, d - 0.2):
                B.block(g, "Sandbag", (x + 0.75, y, z + 0.42), (1.5, 0.9, 0.82), yaw=rng.uniform(-0.06, 0.06))
            x += 1.6
        y = -d + 1 + (0.75 if k else 0.0)
        while y < d - 1:
            for x2 in (-w + 0.2, w - 0.2):
                B.block(g, "Sandbag", (x2, y + 0.75, z + 0.42), (0.9, 1.5, 0.82), yaw=rng.uniform(-0.06, 0.06))
            y += 1.6
    tube(g, "Steel", Vector((w - 3, d - 3, h + 1.4)), Vector((w - 3, d - 3, h + 26)), 0.18, 6)
    for k in range(3):
        z = h + 6 + k * 6
        tube(g, "Steel", Vector((w - 3, d - 3, z)), Vector((w - 3 + 2.4, d - 3, z + 1.2)), 0.05, 4)
        tube(g, "Steel", Vector((w - 3, d - 3, z)), Vector((w - 3 - 2.4, d - 3, z + 1.2)), 0.05, 4)
    blk(g, "Radio", w - 4.2, w - 1.8, d - 4.2, d - 1.8, h + 1.4, h + 3.0)
    # inside: a map table, the radio desk, filing cabinets, an arms locker, chairs
    box(g, "Wood", -4, 4, -2, 3, 3.0, 3.25)
    blk(g, "Map", -3.6, 3.6, -1.6, 2.6, 3.25, 3.28)
    for sx in (-3.7, 3.7):
        for sy in (-1.7, 2.7):
            box(g, "Steel", sx - 0.12, sx + 0.12, sy - 0.12, sy + 0.12, 0.45, 3.0, solid=False)
    spot(g, "desk", (0, -2.6, 2.0), (0, -1, 0), (8.0, 2.5))
    box(g, "Steel", w - t - 2.4, w - t, -6, 2, 0.45, 3.3)
    for k in range(3):
        blk(g, "Radio", w - t - 2.2, w - t - 0.4, -5 + k * 2.4, -3.4 + k * 2.4, 3.3, 4.8)
    spot(g, "desk", (w - t - 3.0, -2, 2.0), (-1, 0, 0), (8.0, 2.5))
    for k in range(3):
        y = 2 + k * 2.2
        box(g, "Filing", -w + t, -w + t + 2.0, y - 1.0, y + 1.0, 0.45, 5.0)
    spot(g, "filing", (-w + t + 2.6, 4.2, 2.6), (1, 0, 0), (6.6, 4.6))
    box(g, "Locker", -w + t, -w + t + 1.8, -8.6, -6.4, 0.45, 7.0)
    spot(g, "armslocker", (-w + t + 2.4, -7.5, 3.4), (1, 0, 0), (2.4, 6.4))
    blk(g, "Board", -6, 6, d - t - 0.1, d - t, 4, 8)  # a briefing board
    ENTRANCES.append((g, Vector((-w + 13, -d, 0)), 2.5))
    ENTRANCES.append((g, Vector((w - 21.8, d, 0)), 2.2))


# ------------------------------------------------------------------ the zone's wall and gates

def wall_bay(g):
    """40 along x, the greybox wall 6 thick (y -3..3) and 40 tall stays as the collider."""
    L, H = 40.0, 38.0
    for k in range(4):
        x0, x1 = -L / 2 + k * 10 + 0.15, -L / 2 + (k + 1) * 10 - 0.15
        for s in (-1, 1):
            y0, y1 = (-3.7, -3.0) if s < 0 else (3.0, 3.7)
            blk(g, "Concrete", x0, x1, y0, y1, 0, H)
            yf0, yf1 = (-6.0, -3.0) if s < 0 else (3.0, 6.0)
            blk(g, "Concrete", x0, x1, yf0, yf1, 0, 1.6)
            T.obox(g, "Concrete", Vector(((x0 + x1) / 2, s * 3.9, 2.3)), Vector(((x1 - x0) / 2, 0, 0)), Vector((0, s * 0.9, -0.7)), Vector((0, -0.25, 0.8)) if s > 0 else Vector((0, 0.25, 0.8)))
            # streaks from the lifting eyes and the top
            face = y0 if s < 0 else y1
            for _ in range(2):
                u = rng.uniform(x0 + 0.5, x1 - 1.5)
                top = H - rng.uniform(0, 1)
                ln = rng.uniform(8, 26)
                yy = face - 0.02 if s < 0 else face + 0.02
                pts = [(u, yy, top - ln), (u + rng.uniform(0.4, 1.2), yy, top - ln), (u + 0.9, yy, top), (u, yy, top)]
                if s > 0:
                    pts = [pts[1], pts[0], pts[3], pts[2]]
                quad(g, "Stain", pts)
            # a band of road grime at the foot
            yy = face - 0.03 if s < 0 else face + 0.03
            pts = [(x0, yy, 1.6), (x1, yy, 1.6), (x1, yy, 1.6 + rng.uniform(2, 5)), (x0, yy, 1.6 + rng.uniform(2, 5))]
            if s > 0:
                pts = [pts[1], pts[0], pts[3], pts[2]]
            quad(g, "Stain", pts)
        blk(g, "Stain", x1, x1 + 0.3, -3.3, 3.3, 0, H) if k < 3 else None
        blk(g, "Concrete", x0, x1, -3.7, 3.7, H, H + 1.6)
        for ex in (x0 + 2.5, x1 - 2.5):
            tube(g, "Steel", Vector((ex, -0.4, H + 1.6)), Vector((ex, 0.4, H + 1.6)), 0.25, 6)
    # razor wire on pickets along the top
    for x in (-L / 2 + 2, -L / 2 + 15, -L / 2 + 28, L / 2 - 2):
        tube(g, "Steel", Vector((x, 0, H + 1.6)), Vector((x, 0, H + 4.4)), 0.07, 4)
    n = 80
    prev = None
    for i in range(n + 1):
        f = i / n
        x = -L / 2 + f * L
        a = f * 20 * math.tau
        p = Vector((x, math.cos(a) * 1.1, H + 3.0 + math.sin(a) * 1.1))
        if prev is not None:
            tube(g, "Wire", prev, p, 0.04, 3)
        prev = p


def gatehouse(g):
    """A 60-wide gate along x (the wall's line y = 0), the outside toward -y."""
    for s in (-1, 1):
        cx = s * 36
        box(g, "Concrete", cx - 6, cx + 6, -6, 6, 0, 36, solid=False)
        for _ in range(4):
            u = rng.uniform(-5, 4)
            quad(g, "Stain", [(cx + u, -6.02, rng.uniform(10, 26)), (cx + u + 0.8, -6.02, rng.uniform(10, 26)), (cx + u + 0.8, -6.02, 36), (cx + u, -6.02, 36)])
        # the cab: a slab, posts, slit windows on the dark, a roof and a searchlight
        blk(g, "Concrete", cx - 7, cx + 7, -7, 7, 36, 37)
        for px in (-6.6, 6.6):
            for py in (-6.6, 6.6):
                blk(g, "Concrete", cx + px - 0.4, cx + px + 0.4, py - 0.4, py + 0.4, 37, 45)
        for y0, y1 in ((-6.9, -6.6), (6.6, 6.9)):
            blk(g, "Concrete", cx - 6.6, cx + 6.6, y0, y1, 37, 40.2)
            blk(g, "Dark", cx - 6.2, cx + 6.2, y0 + 0.1, y1 - 0.1, 40.2, 42.6)
            blk(g, "Concrete", cx - 6.6, cx + 6.6, y0, y1, 42.6, 45)
        for x0, x1 in ((-6.9, -6.6), (6.6, 6.9)):
            blk(g, "Concrete", cx + x0, cx + x1, -6.6, 6.6, 37, 40.2)
            blk(g, "Dark", cx + x0 + 0.1, cx + x1 - 0.1, -6.2, 6.2, 40.2, 42.6)
            blk(g, "Concrete", cx + x0, cx + x1, -6.6, 6.6, 42.6, 45)
        blk(g, "Concrete", cx - 7.5, cx + 7.5, -7.5, 7.5, 45, 46)
        blk(g, "Steel", cx - 1, cx + 1, -1, 1, 46, 47.6)
        tube(g, "Steel", Vector((cx, -0.2, 47.6)), Vector((cx, -1.6, 48.4)), 0.9, 10)
        blk(g, "Lamp", cx - 0.7, cx + 0.7, -2.0, -1.8, 47.7, 49.1)
        # rungs up the inside face
        for k in range(30):
            z = 1 + k * 1.2
            tube(g, "Steel", Vector((cx - s * 6.15, -0.8, z)), Vector((cx - s * 6.15, 0.8, z)), 0.06, 4)
    # the gantry and its sign board
    for y in (-1.2, 1.2):
        tube(g, "Steel", Vector((-30, y, 30)), Vector((30, y, 30)), 0.35, 6)
        tube(g, "Steel", Vector((-30, y, 33)), Vector((30, y, 33)), 0.35, 6)
        x = -30
        while x < 30:
            tube(g, "Steel", Vector((x, y, 30)), Vector((x + 3, y, 33)), 0.12, 4)
            tube(g, "Steel", Vector((x + 3, y, 33)), Vector((x + 6, y, 30)), 0.12, 4)
            x += 6
    blk(g, "Sign", -14, 14, -1.9, -1.6, 24.5, 29.5)
    blk(g, "Steel", -14.4, 14.4, -1.6, -1.4, 24.1, 29.9)
    for x in (-10, 10):
        tube(g, "Steel", Vector((x, -1.5, 29.9)), Vector((x, -1.2, 30)), 0.1, 4)
    # a guard booth outside, a barrier arm across the way in
    bx, by = -22.0, -14.0
    blk(g, "Concrete", bx - 3, bx + 3, by - 3, by + 3, 0, 0.4)
    for sx, sy in ((-2.6, -2.6), (2.6, -2.6), (-2.6, 2.6), (2.6, 2.6)):
        blk(g, "Clad", bx + sx - 0.2, bx + sx + 0.2, by + sy - 0.2, by + sy + 0.2, 0.4, 8)
    blk(g, "Clad", bx - 2.6, bx + 2.6, by - 2.6, by - 2.4, 0.4, 3.6)
    blk(g, "Glass", bx - 2.4, bx + 2.4, by - 2.55, by - 2.45, 3.6, 6.8)
    blk(g, "Clad", bx - 2.6, bx + 2.6, by + 2.4, by + 2.6, 0.4, 8)
    blk(g, "Clad", bx - 2.6, bx - 2.4, by - 2.4, by + 2.4, 0.4, 8)
    blk(g, "Clad", bx + 2.4, bx + 2.6, by - 2.4, by + 2.4, 0.4, 3.6)
    blk(g, "Tin", bx - 3.2, bx + 3.2, by - 3.2, by + 3.2, 8, 8.4)
    blk(g, "Steel", -27.5, -26.5, -18.5, -17.5, 0, 4.2)
    for k in range(12):
        x0 = -26.5 + k * 2.2
        blk(g, "Hazard" if k % 2 == 0 else "PaintWhite", x0, x0 + 2.2, -18.25, -17.75, 3.5, 4.0)
    blk(g, "Steel", -2.0, -1.2, -18.4, -17.6, 0, 3.4)
    # the mesh gate leaf, slid half across
    x0, x1 = 22.0, 52.0
    for x in (x0, x1):
        tube(g, "Rust", Vector((x, -4.6, 0.3)), Vector((x, -4.6, 12)), 0.18, 6)
    for z in (0.4, 6.0, 11.9):
        tube(g, "Rust", Vector((x0, -4.6, z)), Vector((x1, -4.6, z)), 0.14, 6)
    x = x0
    while x < x1:
        tube(g, "Wire", Vector((x, -4.6, 0.4)), Vector((min(x1, x + 3), -4.6, 11.9)), 0.04, 3)
        tube(g, "Wire", Vector((min(x1, x + 3), -4.6, 0.4)), Vector((x, -4.6, 11.9)), 0.04, 3)
        x += 3
    for x in (x0 + 2, x1 - 2):
        tube(g, "Steel", Vector((x - 0.6, -4.6, 0)), Vector((x + 0.6, -4.6, 0)), 0.5, 8)


# ------------------------------------------------------------------ landings and cover

def helipad(g):
    s = 17.0
    blk(g, "Concrete", -s, s, -s, s, 0, 0.45)
    top = 0.47
    for k in range(1, 4):
        c = -s + k * (2 * s / 4)
        quad(g, "Joint", [(c - 0.08, -s, top), (c + 0.08, -s, top), (c + 0.08, s, top), (c - 0.08, s, top)])
        quad(g, "Joint", [(-s, c - 0.08, top), (s, c - 0.08, top), (s, c + 0.08, top), (-s, c + 0.08, top)])
    n = 40
    r0, r1 = 12.0, 13.0
    for i in range(n):
        a0, a1 = i * math.tau / n, (i + 1) * math.tau / n
        if i % 5 == 4:
            continue  # worn through
        quad(g, "PaintWhite", [(math.cos(a0) * r0, math.sin(a0) * r0, top + 0.01), (math.cos(a0) * r1, math.sin(a0) * r1, top + 0.01), (math.cos(a1) * r1, math.sin(a1) * r1, top + 0.01), (math.cos(a1) * r0, math.sin(a0 + (a1 - a0)) * r0, top + 0.01)])
    for dx in (-4.5, 4.5):
        quad(g, "Hazard", [(dx - 1, -7, top + 0.02), (dx + 1, -7, top + 0.02), (dx + 1, 7, top + 0.02), (dx - 1, 7, top + 0.02)])
    quad(g, "Hazard", [(-3.5, -1, top + 0.02), (3.5, -1, top + 0.02), (3.5, 1, top + 0.02), (-3.5, 1, top + 0.02)])
    for _ in range(5):
        cx, cy, r = rng.uniform(-10, 10), rng.uniform(-10, 10), rng.uniform(1, 3)
        quad(g, "Stain", [(cx - r, cy - r * 0.7, top + 0.015), (cx + r, cy - r * 0.6, top + 0.015), (cx + r * 0.8, cy + r, top + 0.015), (cx - r * 0.9, cy + r * 0.8, top + 0.015)])
    for i in range(12):
        a = i * math.tau / 12
        x, y = math.cos(a) * (s - 0.8), math.sin(a) * (s - 0.8)
        x = max(-s + 0.6, min(s - 0.6, x * 1.25))
        y = max(-s + 0.6, min(s - 0.6, y * 1.25))
        blk(g, "Steel", x - 0.3, x + 0.3, y - 0.3, y + 0.3, 0.45, 0.75)
        blk(g, "LampDead" if i % 3 else "Lamp", x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0.75, 0.95)
    for x, y in ((-6, -6), (6, -6), (-6, 6), (6, 6)):
        tube(g, "Steel", Vector((x - 0.3, y, top)), Vector((x + 0.3, y, top)), 0.18, 6)


def hesco(g):
    """Four cells along x, 14.4 x 3.6 x 4.4 (one collider in code)."""
    L, D, H = 14.4, 3.6, 4.4
    blk(g, "Liner", -L / 2 + 0.05, L / 2 - 0.05, -D / 2 + 0.05, D / 2 - 0.05, 0, H - 0.05)
    for k in range(4):
        x0 = -L / 2 + k * 3.6
        T.obox(g, "Earth", Vector((x0 + 1.8, 0, H - 0.05)), Vector((1.7, 0, 0)), Vector((0, 1.7, 0)), Vector((0, 0, 0.25 + rng.uniform(0, 0.15))))
    x = -L / 2
    while x <= L / 2 + 0.01:
        for y in (-D / 2, D / 2):
            tube(g, "Mesh", Vector((x, y, 0)), Vector((x, y, H)), 0.05, 3)
        x += 1.2
    for z in (0.1, 1.5, 2.9, H - 0.05):
        for y in (-D / 2, D / 2):
            tube(g, "Mesh", Vector((-L / 2, y, z)), Vector((L / 2, y, z)), 0.05, 3)
        for x in (-L / 2, L / 2):
            tube(g, "Mesh", Vector((x, -D / 2, z)), Vector((x, D / 2, z)), 0.05, 3)


def light_tower(g):
    """A floodlight trailer, its lamps toward -y."""
    blk(g, "Steel", -1.4, 1.4, -2.8, 2.8, 1.2, 2.6)
    blk(g, "Hazard", -1.45, 1.45, -2.85, 2.85, 2.6, 2.75)
    for sx in (-1.6, 1.6):
        tube(g, "Rubber", Vector((sx - 0.25, 0.4, 0.9)), Vector((sx + 0.25, 0.4, 0.9)), 0.9, 10)
    tube(g, "Steel", Vector((0, -2.8, 1.4)), Vector((0, -5.2, 0.6)), 0.12, 6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(g, "Steel", Vector((sx * 1.2, sy * 2.2, 1.6)), Vector((sx * 3.4, sy * 3.0, 0.2)), 0.1, 4)
            blk(g, "Steel", sx * 3.4 - 0.4, sx * 3.4 + 0.4, sy * 3.0 - 0.4, sy * 3.0 + 0.4, 0, 0.2)
    tube(g, "Steel", Vector((0, 0, 2.6)), Vector((0, 0, 26)), 0.22, 8)
    blk(g, "Steel", -2.6, 2.6, -0.3, 0.3, 25.8, 26.2)
    for sx in (-1.6, 1.6):
        for z in (26.6, 28.6):
            blk(g, "Steel", sx - 0.8, sx + 0.8, -0.6, 0.4, z - 0.8, z + 0.8)
            blk(g, "Lamp", sx - 0.7, sx + 0.7, -0.7, -0.6, z - 0.7, z + 0.7)


def vent_stack(g):
    blk(g, "Concrete", -4, 4, -4, 4, 0, 3)
    H = 72.0
    B.tube(g, "Rust", (0, 0, 3), (0, 0, H), 2.2, 2.0, 16)
    z = 8.0
    while z < H:
        B.tube(g, "Steel", (0, 0, z), (0, 0, z + 0.5), 2.35, 2.35, 16)
        z += 8
    B.tube(g, "Steel", (0, 0, H), (0, 0, H + 2.5), 2.8, 2.8, 16)
    B.tube(g, "Dark", (0, 0, H + 2.5), (0, 0, H + 2.6), 2.6, 0.2, 16)
    for a in (0.0, math.tau / 3, 2 * math.tau / 3):
        tube(g, "Steel", Vector((math.cos(a) * 2.8, math.sin(a) * 2.8, H + 2.5)), Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, H + 4.5)), 0.1, 4)
    B.tube(g, "Steel", (0, 0, H + 4.5), (0, 0, H + 5.0), 1.8, 1.8, 16)
    for k in range(int((H - 4) / 1.2)):
        zz = 4 + k * 1.2
        tube(g, "Steel", Vector((-0.6, -2.5, zz)), Vector((0.6, -2.5, zz)), 0.05, 4)
    for sx in (-0.6, 0.6):
        tube(g, "Steel", Vector((sx, -2.5, 3)), Vector((sx, -2.5, H)), 0.07, 4)
    blk(g, "Lamp", -0.4, 0.4, -0.4, 0.4, H + 5.0, H + 5.8)


def vault_shell(g):
    """Over BunkerService's door and body (local: body x +-15, y 2.5..24.5, the door's frame in front
    of it at y 0..2.5). The front is -y."""
    w, y0, y1, top = 15.4, 2.5, 24.9, 10.6
    fo = wall(g, (-w, y0, 0), (0, -1, 0), 2 * w, top + 1, [(w - 6.1, w + 6.1, 0.0, 11.0)], t=2.0, out="Concrete", inn="Concrete", z0=-1.0, solid=False, cap=False)
    for a, n, length in (((w, y1, 0), (0, 1, 0), 2 * w), ((w, y0, 0), (1, 0, 0), y1 - y0), ((-w, y1, 0), (-1, 0, 0), y1 - y0)):
        wall(g, a, n, length, top + 1, [], t=0.6, out="Concrete", inn="Concrete", z0=-1.0, solid=False, cap=False)
    # the roof slab, overhanging the door, its edge chamfered
    blk(g, "Concrete", -w - 1.2, w + 1.2, y0 - 1.6, y1 + 1.0, top, top + 1.6)
    T.obox(g, "Concrete", Vector((0, y0 - 1.6, top + 1.6)), Vector((w + 1.2, 0, 0)), Vector((0, 0.6, 0)), Vector((0, 0, 0.5)))
    # streaks under the slab and down the front
    for _ in range(9):
        u = rng.uniform(-w + 0.5, w - 1.5)
        if abs(u) < 6.5:
            continue
        ln = rng.uniform(3, 9)
        quad(g, "Stain", [(u, y0 - 0.03, top - ln), (u + rng.uniform(0.4, 1.4), y0 - 0.03, top - ln), (u + 1.2, y0 - 0.03, top), (u, y0 - 0.03, top)])
    quad(g, "Stain", [(-w - 1.2, y0 - 1.63, top - 0.2), (w + 1.2, y0 - 1.63, top - 0.2), (w + 1.2, y0 - 1.63, top + 1.0), (-w - 1.2, y0 - 1.63, top + 1.0)])
    # a spalled corner with rebar showing, ash on the roof
    blk(g, "Dark", -w - 0.05, -w + 2.5, y0 - 0.06, y0, 5.5, 9.0)
    for k in range(4):
        tube(g, "Rebar", Vector((-w + 0.4 + k * 0.6, y0 - 0.2, 5.6)), Vector((-w + 0.4 + k * 0.6, y0 - 0.2, 8.8)), 0.06, 4)
    for _ in range(14):
        cx, cy, r = rng.uniform(-w, w), rng.uniform(y0, y1), rng.uniform(1.0, 3.5)
        z = top + 1.62
        quad(g, "Ash", [(cx - r, cy - r * 0.6, z), (cx + r * 0.7, cy - r, z), (cx + r, cy + r * 0.5, z), (cx - r * 0.5, cy + r, z)])
    # sandbags either side of the door and a stencil plate beside it
    for s in (-1, 1):
        for k in range(3):
            for j in range(4 - k):
                x = s * (8.0 + j * 1.6 + k * 0.8)
                B.block(g, "Sandbag", (x, y0 - 1.2, k * 0.85 + 0.42), (1.5, 0.9, 0.82), yaw=rng.uniform(-0.08, 0.08))
    # earth banked up the sides and back
    cell = 1.6

    def height(x, y):
        dx = max(0.0, abs(x) - w)
        dy = max(0.0, y - y1, y0 - y)
        dist = math.hypot(dx, dy)
        hgt = 9.4 * max(0.0, 1 - dist / 13.0) ** 1.3
        if y < y0 + 4:
            hgt *= max(0.0, min(1.0, (y - (y0 - 4)) / 8.0))
        hgt += (RL.vnoise2(x, y, 4.0, 11) - 0.5) * 1.4 * min(1.0, hgt)
        return max(-0.6, hgt - 0.6)

    xs = [-w - 14 + i * cell for i in range(int((2 * w + 28) / cell) + 1)]
    ys = [y0 - 6 + j * cell for j in range(int((y1 - y0 + 20) / cell) + 1)]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if abs(cx) < w - 0.8 and y0 + 0.8 < cy < y1 - 0.8:
                continue
            ps = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            hs = [height(px, py) for px, py in ps]
            if max(hs) <= -0.5:
                continue
            B.add(g, "Earth", [(px, py, hh) for (px, py), hh in zip(ps, hs)], [(px / 8, py / 8) for px, py in ps])


def exit_hatch(g):
    B.tube(g, "Concrete", (0, 0, -0.4), (0, 0, 1.4), 3.2, 3.2, 16)
    B.tube(g, "Concrete", (0, 0, 1.4), (0, 0, 1.6), 3.2, 2.4, 16)
    B.tube(g, "Dark", (0, 0, 1.55), (0, 0, 1.6), 2.4, 2.4, 16)
    # the lid, thrown back on its hinge
    hinge = Vector((0, 2.4, 1.6))
    B.tube(g, "Steel", tuple(hinge + Vector((0, 0.3, 0))), tuple(hinge + Vector((0, 0.3, 4.6))), 2.3, 2.3, 16)
    for k in range(3):
        tube(g, "Rust", Vector((-1.6 + k * 1.6, 2.4, 1.8)), Vector((-1.6 + k * 1.6, 2.4, 6.0)), 0.08, 4)
    tube(g, "Steel", Vector((-0.6, -2.0, 1.6)), Vector((-0.6, -2.0, 4.6)), 0.06, 4)
    tube(g, "Steel", Vector((0.6, -2.0, 1.6)), Vector((0.6, -2.0, 4.6)), 0.06, 4)
    tube(g, "Steel", Vector((-0.6, -2.0, 4.6)), Vector((0.6, -2.0, 4.6)), 0.06, 4)


# ------------------------------------------------------------------ Vault 7 inside

def vault_room(g):
    """BunkerService's vault: 34 x 30 x 10, the floor at 0, the doorway (8 wide) in the -y wall."""
    W, D, H = 17.0, 15.0, 10.0
    blk(g, "FloorPaint", -W, W, -D, D, 0, 0.04)
    for x in (-W + 6, 0, W - 6):
        quad(g, "Hazard", [(x - 0.2, -D, 0.05), (x + 0.2, -D, 0.05), (x + 0.2, -D + 6, 0.05), (x - 0.2, -D + 6, 0.05)]) if x == 0 else None
    for s, (a, n, length, holes) in enumerate((
        ((W, D, 0), (0, 1, 0), 2 * W, []),
        ((-W, -D, 0), (0, -1, 0), 2 * W, [(W - 4, W + 4, 0, 8)]),
        ((W, -D, 0), (1, 0, 0), 2 * D, []),
        ((-W, D, 0), (-1, 0, 0), 2 * D, []),
    )):
        # the walls seen from inside: an inner face only, the greybox collides
        fi = B.Fr(g, Vector(a) + B.Fr(g, a, n, length).u * length - Vector(n) * 0.02, -Vector(n), length)
        edges = sorted({0.0, length} | {u for h_ in holes for u in (length - h_[1], length - h_[0])})
        for ua, ub in zip(edges, edges[1:]):
            if any(length - h_[1] <= ua + 1e-4 and length - h_[0] >= ub - 1e-4 for h_ in holes):
                fi.rect("Concrete", ua, ub, 8, H, 0)
                continue
            fi.rect("Concrete", ua, ub, 2.6, H, 0)
            fi.rect("Band", ua, ub, 0, 2.6, 0)
        # conduit and a cable tray along each wall
        fi.box("Steel", 0.2, length - 0.2, H - 1.6, H - 1.5, 0, 0.9)
        fi.box("Cable", 0.2, length - 0.2, H - 1.5, H - 1.3, 0.1, 0.8)
        tube(g, "Steel", fi.p(0.3, H - 2.4, 0.2), fi.p(length - 0.3, H - 2.4, 0.2), 0.12, 6)
        for k in range(int(length / 6)):
            u = 3 + k * 6
            fi.box("Steel", u - 0.6, u + 0.6, H - 3.6, H - 2.6, 0, 0.35)  # junction boxes
    blk(g, "Concrete", -W, W, -D, D, H - 0.02, H)
    for i in range(-2, 3):
        blk(g, "Steel", -W, W, i * 6 - 0.5, i * 6 + 0.5, H - 0.8, H - 0.02)
    for x, y in ((-10, -8), (10, -8), (-10, 8), (10, 8)):
        blk(g, "Steel", x - 0.6, x + 0.6, y - 0.6, y + 0.6, H - 0.9, H - 0.8)
        blk(g, "LampRed", x - 0.4, x + 0.4, y - 0.4, y + 0.4, H - 1.25, H - 0.9)
        for dx in (-0.45, 0.45):
            tube(g, "Steel", Vector((x + dx, y, H - 0.9)), Vector((x + dx, y, H - 1.3)), 0.04, 3)
    # a stencilled number on the back wall
    blk(g, "PaintWhite", -3, 3, D - 0.06, D - 0.03, 5.2, 7.6)


def vault_corridor(g):
    """The corridor (8 wide, 8 high, from y -37 to -15 off the vault's centre) and, past its end, the
    stair landing down from the door: the arrival landing at y -55..-51 is 8 up; the flight comes
    down to the corridor floor at y -39. Origin is the vault's centre."""
    y0, y1, Hc = -37.0, -15.0, 8.0
    blk(g, "FloorPaint", -4, 4, y0, y1, 0, 0.04)
    for s in (-1, 1):
        x = s * 3.98
        pts = [(x, y0, 0), (x, y1, 0), (x, y1, Hc), (x, y0, Hc)]
        if s > 0:
            pts = [pts[1], pts[0], pts[3], pts[2]]
        quad(g, "Concrete", pts)
        tube(g, "Steel", Vector((s * 3.4, y0, 7.0)), Vector((s * 3.4, y1, 7.0)), 0.25, 8)
        tube(g, "Rust", Vector((s * 3.0, y0, 6.4)), Vector((s * 3.0, y1, 6.4)), 0.15, 6)
        for y in range(int(y0) + 2, int(y1), 4):
            blk(g, "Steel", s * 3.98 - 0.25 * s - 0.15, s * 3.98 - 0.25 * s + 0.15, y - 0.15, y + 0.15, 6.2, 7.4)
        blk(g, "Band", min(x, x - s * 0.02), max(x, x - s * 0.02), y0, y1, 0, 2.6)
    blk(g, "Concrete", -4, 4, y0, y1, Hc - 0.02, Hc)
    for y in (-34.0, -26.0, -18.0):
        blk(g, "Steel", -0.6, 0.6, y - 0.6, y + 0.6, Hc - 0.2, Hc - 0.02)
        blk(g, "LampRed", -0.4, 0.4, y - 0.4, y + 0.4, Hc - 0.6, Hc - 0.2)
        for dx in (-0.45, 0.45):
            tube(g, "Steel", Vector((dx, y, Hc - 0.2)), Vector((dx, y, Hc - 0.65)), 0.04, 3)
    # the stairwell: walls, the flight, the landing, a handrail
    sy0, sy1 = -55.0, -37.0
    box(g, "Concrete", 4, 5, sy0, sy1, -1, 17)
    box(g, "Concrete", -5, -4, sy0, sy1, -1, 17)
    box(g, "Concrete", -4, 4, sy1 - 2, sy1, -1, 0)  # floor between the flight and the corridor
    box(g, "Concrete", -5, 5, sy0 - 1, sy0, -1, 17)
    box(g, "Concrete", -5, 5, sy0, sy1, 16, 17)
    box(g, "Concrete", -4, 4, sy1 - 1, sy1, 8, 16)  # the wall above the corridor's mouth
    box(g, "Concrete", -4, 4, sy0, sy0 + 4, 0, 8)  # the landing
    steps = 12
    for k in range(steps):
        ya = sy0 + 4 + k * 1.0
        zt = 8 - (k + 1) * 8 / (steps + 1)
        box(g, "Concrete", -4, 4, ya, ya + 1.0, 0, zt)
        blk(g, "Hazard", -4, 4, ya + 0.85, ya + 1.0, zt, zt + 0.02)
    tube(g, "Steel", Vector((3.4, sy0 + 4, 11)), Vector((3.4, sy1 - 1, 3.4)), 0.08, 6)
    for k in range(4):
        yy = sy0 + 4 + k * 4
        zz = 11 - k * 4 * (7.6 / 14)
        tube(g, "Steel", Vector((3.4, yy, zz - 3)), Vector((3.4, yy, zz)), 0.06, 4)
    blk(g, "LampRed", -0.4, 0.4, sy0 + 1.6, sy0 + 2.4, 15.4, 15.8)
    blk(g, "Steel", -0.6, 0.6, sy0 + 1.4, sy0 + 2.6, 15.8, 16.0)
    # the way out: a recess on the corridor's west wall, a ladder up into a shaft
    blk(g, "Dark", -4.2, -3.99, -31.5, -28.5, 0, 8)
    for k in range(6):
        z = 0.8 + k * 1.2
        tube(g, "Steel", Vector((-3.7, -30.8, z)), Vector((-3.7, -29.2, z)), 0.06, 4)
    for yy in (-30.8, -29.2):
        tube(g, "Steel", Vector((-3.7, yy, 0)), Vector((-3.7, yy, 8)), 0.08, 4)


def locker(g, mat):
    """3.4 x 6.4 x 1.8, doors to -y (the containers' front)."""
    blk(g, mat, -1.7, 1.7, -0.75, 0.9, 0, 6.4)
    for dx in (-0.85, 0.85):
        blk(g, mat, dx - 0.8, dx + 0.8, -0.9, -0.75, 0.15, 6.25)
        for k in range(3):
            z = 5.2 + k * 0.3
            blk(g, "Dark", dx - 0.5, dx + 0.5, -0.92, -0.9, z, z + 0.12)
        blk(g, "Steel", dx - (0.6 if dx > 0 else -0.6) - 0.06, dx - (0.6 if dx > 0 else -0.6) + 0.06, -1.0, -0.9, 2.8, 3.8)
    blk(g, "Stencil", -1.3, 1.3, -0.93, -0.91, 3.9, 4.5)


def crate_box(g, mat, w, d, h, lid="Steel"):
    blk(g, mat, -w / 2, w / 2, -d / 2, d / 2, 0, h)
    blk(g, lid, -w / 2 - 0.05, w / 2 + 0.05, -d / 2 - 0.05, d / 2 + 0.05, h - 0.2, h)
    for sx in (-w / 2 + 0.3, w / 2 - 0.3):
        blk(g, lid, sx - 0.12, sx + 0.12, -d / 2 - 0.06, d / 2 + 0.06, 0, h)
    blk(g, "Stencil", -w / 4, w / 4, -d / 2 - 0.07, -d / 2 - 0.05, h * 0.35, h * 0.65)


def bunks(g):
    for x in (-3.4, 3.4):
        for z in (1.4, 4.6):
            blk(g, "Mattress", x - 1.4, x + 1.4, -3.2, 3.2, z, z + 0.5)
            blk(g, "Steel", x - 1.5, x + 1.5, -3.3, 3.3, z - 0.15, z)
        for sx in (-1.4, 1.4):
            for sy in (-3.2, 3.2):
                tube(g, "Steel", Vector((x + sx, sy, 0)), Vector((x + sx, sy, 6.4)), 0.08, 4)
    for _ in range(3):
        x, y = rng.uniform(-4, 4), rng.uniform(-4.5, -3.6)
        blk(g, "Paper", x - 0.4, x + 0.4, y - 0.3, y + 0.3, 0.02, 0.05, yaw=rng.uniform(0, 3))
    blk(g, "Blanket", 2.2, 4.6, -2.0, 1.6, 2.0, 2.15, yaw=0.2)


def crate_stack(g):
    for (x, y, z, w, d, h) in ((0, 0, 0, 4.0, 3.0, 2.6), (0.3, 0.1, 2.6, 3.4, 2.6, 2.2), (-3.6, 0.4, 0, 2.6, 2.6, 2.4)):
        blk(g, "Wood", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h)
        for sx in (x - w / 2 + 0.2, x + w / 2 - 0.2):
            blk(g, "WoodDark", sx - 0.1, sx + 0.1, y - d / 2 - 0.05, y + d / 2 + 0.05, z, z + h)
        blk(g, "Stencil", x - w / 4, x + w / 4, y - d / 2 - 0.07, y - d / 2 - 0.05, z + h * 0.3, z + h * 0.7)


def vault_desk(g):
    blk(g, "Steel", -2.5, 2.5, -1.2, 1.2, 2.45, 2.75)
    for dx in (-2.2, 2.2):
        blk(g, "Steel", dx - 0.15, dx + 0.15, -1.1, 1.1, 0, 2.45)
    blk(g, "Radio", -2.0, -0.4, -0.3, 0.7, 2.75, 3.75)
    blk(g, "Paper", 0.4, 1.6, -0.6, 0.3, 2.75, 2.78, yaw=0.3)
    blk(g, "Lamp", 1.7, 2.1, 0.4, 0.8, 2.75, 3.6)
    blk(g, "Steel", -0.6, 0.6, 1.6, 2.6, 0, 1.6)  # a chair, pushed back
    blk(g, "Steel", -0.6, 0.6, 2.5, 2.6, 1.6, 3.4)


PIECES = {
    "Barracks": barracks, "CommandPost": command_post,
    "WallBay": wall_bay, "Gatehouse": gatehouse, "Helipad": helipad, "Hesco": hesco,
    "LightTower": light_tower, "VentStack": vent_stack, "VaultShell": vault_shell, "ExitHatch": exit_hatch,
    "VaultRoom": vault_room, "VaultCorridor": vault_corridor,
    "WeaponsLocker": lambda g: locker(g, "Olive"), "SupplyLocker": lambda g: locker(g, "Grey"),
    "AmmoCrate": lambda g: crate_box(g, "Olive", 4.0, 2.4, 2.2), "MedCabinet": lambda g: crate_box(g, "White", 4.0, 2.4, 2.2, lid="Red"),
    "Bunks": bunks, "CrateStack": crate_stack, "VaultDesk": vault_desk,
}


def layout():
    def R(p):
        return f"Vector3.new({-p[0]:.3f}, {p[2]:.3f}, {p[1]:.3f})"

    def Rs(s):
        return f"Vector3.new({s[0]:.3f}, {s[2]:.3f}, {s[1]:.3f})"

    L = ["--!strict", "-- Generated by assets/blender/scripts/build_military.py. Don't edit by hand.",
         "-- The same schema as CityBuildingsLayout: footprint (X by Z) and height per building, its colliders",
         "-- (pitch about X), search spots and ways in, from its pivot in Roblox axes. The front is -Z.", "",
         "local Layout = {}", "", "Layout.BUILDINGS = table.freeze({"]
    for name, (sx, sy, sz) in SIZES.items():
        L.append(f"\t{name} = {{ size = Vector3.new({sx:.1f}, {sz:.2f}, {sy:.1f}) }},")
    L += ["} :: { [string]: { size: Vector3 } })", "", "Layout.COLLIDERS = table.freeze({"]
    for asset, c, s, pitch in T.colliders:
        if asset not in SIZES:
            continue
        extra = f", pitch = {pitch:.4f}" if pitch else ""
        L.append(f'\t{{ asset = "{asset}", position = {R(c)}, size = {Rs(s)}{extra} }},')
    L += ["} :: { { asset: string, position: Vector3, size: Vector3, pitch: number?, yaw: number? } })", "", "Layout.LOOT = table.freeze({"]
    for asset, kind, at, facing, (w, h) in LOOT:
        L.append(f'\t{{ asset = "{asset}", kind = "{kind}", position = {R(at)}, facing = {R(facing)}, size = Vector2.new({w:.2f}, {h:.2f}) }},')
    L += ["} :: { { asset: string, kind: string, position: Vector3, facing: Vector3, size: Vector2 } })", "", "Layout.ENTRANCES = table.freeze({"]
    for asset, at, radius in ENTRANCES:
        L.append(f'\t{{ asset = "{asset}", position = {R(at)}, radius = {radius:.2f} }},')
    L += ["} :: { { asset: string, position: Vector3, radius: number } })", "", "return table.freeze(Layout)", ""]
    with open(os.path.join(ROOT, "src", "shared", "Config", "MilitaryLayout.luau"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L))


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    T.colliders.clear()
    for name, fn in PIECES.items():
        fn(name)
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as H

    objs = H.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    layout()
    out = os.path.join(ROOT, "assets", "export", "Military_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Military_Kit.blend"))
    counts = {}
    for c in T.colliders:
        counts[c[0]] = counts.get(c[0], 0) + 1
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs), "colliders": counts, "loot": len(LOOT)})


if __name__ == "__main__":
    main()
