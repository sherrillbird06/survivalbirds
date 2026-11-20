"""The metro (brief section 7), over the greybox Landmarks.metro builds (which stays as colliders):

  TunnelBay      80 of tunnel (26 wide, 20 high): a ribbed lining with a rounded crown, cable runs
                 on brackets, a raised walkway on one side, ballast, sleepers and rails, a drain,
                 streaks of seepage
  ServiceDoor    a service alcove on the tunnel wall: a recessed steel door, a cabinet, a hose reel,
                 a phone box, an emergency lamp cage
  Collapse       the lining come down across two thirds of the tunnel: slabs, rubble, bent rings
  HallWall, HallWallOpen    a station wall seen from inside (120 long, 28 high): tiles, the livery
                 band, plaster; the open one has a tunnel mouth 28 wide and 20 high
  HallFloor      the hall's floor: worn tiles, the platform edge, litter
  HallCeiling    a coffered ceiling with dead light boxes, open over the stair shaft
  Column, Bench, TicketBooth, Turnstiles    station furniture
  Lair           a creature's nest: a mound of debris, bones, torn cloth
  MetroEntrance  the street canopy over a station's shaft: posts, a glazed roof, railings, a board

    blender -b --factory-startup --python assets/blender/scripts/build_metro.py -- .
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
rng = random.Random(6464)
for _m, _t in (("Lining", 8), ("Tile", 4), ("FloorTile", 4), ("Plaster", 8), ("Ballast", 6), ("Ceiling", 6)):
    B.TILE[_m] = _t

TW, TH = 26.0, 20.0  # tunnel
HALL, HH = 120.0, 28.0


def blk(g, mat, x0, x1, y0, y1, z0, z1, yaw=0.0):
    B.block(g, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), yaw=yaw)


def tube(g, mat, a, b, r, sides=6):
    B.tube(g, mat, tuple(a), tuple(b), r, r, sides)


def quad(g, mat, pts, inside):
    T.quad(g, mat, [tuple(p) for p in pts], tuple(inside))


def tunnel_profile():
    """The lining's cross-section (y, z) from one foot over the crown to the other."""
    hw = TW / 2 - 0.02
    spring = 14.0
    pts = [(-hw, 0.0), (-hw, spring)]
    n = 10
    for i in range(1, n):
        a = math.pi - i * math.pi / n
        pts.append((math.cos(a) * hw, spring + math.sin(a) * (TH - 0.05 - spring)))
    pts += [(hw, spring), (hw, 0.0)]
    return pts


def tunnel_bay(g):
    L = 80.0
    prof = tunnel_profile()
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
        quad(g, "Lining", [(-L / 2, y0, z0), (L / 2, y0, z0), (L / 2, y1, z1), (-L / 2, y1, z1)], (0, (y0 + y1) / 2 * 3, (z0 + z1) / 2 * 1.6 + 2))
    # rings every 4 along: a raised band round the lining
    x = -L / 2 + 2
    while x < L / 2:
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            c0, c1 = Vector((x, y0, z0)), Vector((x, y1, z1))
            inward0 = Vector((0, -y0, 10 - z0)).normalized() * 0.25
            inward1 = Vector((0, -y1, 10 - z1)).normalized() * 0.25
            for dx in (-0.3, 0.3):
                quad(g, "Lining", [c0 + Vector((dx, 0, 0)), c1 + Vector((dx, 0, 0)), c1 + inward1 + Vector((dx, 0, 0)), c0 + inward0 + Vector((dx, 0, 0))], (x - dx * 10, 0, 10))
            quad(g, "Lining", [c0 + inward0 + Vector((-0.3, 0, 0)), c1 + inward1 + Vector((-0.3, 0, 0)), c1 + inward1 + Vector((0.3, 0, 0)), c0 + inward0 + Vector((0.3, 0, 0))], (x, (y0 + y1) / 2 * 3, (z0 + z1) / 2 * 1.6 + 2))
        x += 4.0
    # seepage streaks down the walls
    for s in (-1, 1):
        for _ in range(7):
            u = rng.uniform(-L / 2 + 1, L / 2 - 3)
            z1 = rng.uniform(12, 15)
            z0 = z1 - rng.uniform(4, 11)
            y = s * (TW / 2 - 0.06)
            quad(g, "Seep", [(u, y, z0), (u + rng.uniform(0.6, 2.2), y, z0), (u + 1.6, y, z1), (u, y, z1)], (u, s * 30, z0))
    # the walkway on the north side (+y), its edge and a rail
    blk(g, "Concrete", -L / 2, L / 2, TW / 2 - 3.2, TW / 2 - 0.02, 0, 1.6)
    blk(g, "Hazard", -L / 2, L / 2, TW / 2 - 3.25, TW / 2 - 3.15, 1.2, 1.6)
    for k in range(int(L / 8)):
        x = -L / 2 + 4 + k * 8
        tube(g, "Steel", Vector((x, TW / 2 - 2.9, 1.6)), Vector((x, TW / 2 - 2.9, 4.4)), 0.07, 4)
    tube(g, "Steel", Vector((-L / 2, TW / 2 - 2.9, 4.4)), Vector((L / 2, TW / 2 - 2.9, 4.4)), 0.06, 4)
    # cable runs on brackets along both walls
    for s in (-1, 1):
        for k in range(3):
            tube(g, "Cable", Vector((-L / 2, s * (TW / 2 - 0.35 - k * 0.25), 9.0 + k * 0.4)), Vector((L / 2, s * (TW / 2 - 0.35 - k * 0.25), 9.0 + k * 0.4)), 0.11, 5)
        for k in range(int(L / 4)):
            x = -L / 2 + 2 + k * 4
            blk(g, "Steel", x - 0.08, x + 0.08, s * (TW / 2 - 1.2) - 0.0, s * (TW / 2 - 0.02), 8.7, 8.85) if s > 0 else blk(g, "Steel", x - 0.08, x + 0.08, -(TW / 2 - 0.02), -(TW / 2 - 1.2), 8.7, 8.85)
    # the bed: ballast, sleepers, rails, a drain channel on the south side
    quad(g, "Ballast", [(-L / 2, -TW / 2, 0.05), (L / 2, -TW / 2, 0.05), (L / 2, TW / 2 - 3.2, 0.05), (-L / 2, TW / 2 - 3.2, 0.05)], (0, 0, -10))
    x = -L / 2 + 1.5
    while x < L / 2 - 1:
        blk(g, "Sleeper", x - 0.45, x + 0.45, -3.2, 3.2, 0.05, 0.35, yaw=rng.uniform(-0.03, 0.03))
        x += 3.0
    for s in (-1, 1):
        blk(g, "Rail", -L / 2, L / 2, s * 2.4 - 0.15, s * 2.4 + 0.15, 0.35, 0.8)
    blk(g, "Dark", -L / 2, L / 2, -TW / 2 + 0.6, -TW / 2 + 1.6, 0.06, 0.08)
    blk(g, "Concrete", -L / 2, L / 2, -TW / 2 + 0.4, -TW / 2 + 0.6, 0, 0.4)
    blk(g, "Concrete", -L / 2, L / 2, -TW / 2 + 1.6, -TW / 2 + 1.8, 0, 0.4)


def service_door(g):
    """On the tunnel wall (the wall's face at y = 0, the tunnel toward -y)."""
    blk(g, "Concrete", -3.4, 3.4, -0.5, 0, 0, 8.6)
    blk(g, "Dark", -2.0, 2.0, -0.55, -0.5, 0.3, 7.4)
    blk(g, "SteelDoor", -1.8, 1.8, -0.7, -0.5, 0.3, 7.2)
    for z in (1.5, 5.8):
        blk(g, "Steel", 1.2, 1.7, -0.8, -0.7, z, z + 0.4)
    blk(g, "Steel", 1.3, 1.6, -0.85, -0.7, 3.6, 4.0)
    blk(g, "Hazard", -3.4, 3.4, -0.55, -0.5, 7.6, 8.2)
    blk(g, "Stencil", -1.4, 1.4, -0.75, -0.72, 6.0, 6.8)
    # a cabinet, a hose reel, a phone box
    blk(g, "Grey", 4.0, 6.0, -1.2, 0, 2.0, 6.0)
    blk(g, "Dark", 4.1, 5.9, -1.22, -1.2, 2.2, 5.8)
    B.tube(g, "Red", (-5.4, -0.3, 4.4), (-5.4, -1.1, 4.4), 1.0, 1.0, 12)
    blk(g, "Orange", -7.8, -6.6, -0.8, 0, 3.6, 5.6)
    blk(g, "Dark", -7.6, -6.8, -0.82, -0.8, 4.4, 5.2)
    # the emergency lamp in a cage over it
    blk(g, "Steel", -0.8, 0.8, -1.0, 0, 9.0, 9.2)
    blk(g, "Lamp", -0.5, 0.5, -0.9, -0.3, 8.6, 9.0)
    for x in (-0.6, 0, 0.6):
        tube(g, "Steel", Vector((x, -0.95, 8.4)), Vector((x, -0.95, 9.0)), 0.03, 3)


def collapse(g):
    """The lining down across the south two thirds of the tunnel (local x along it, y across)."""
    for k in range(14):
        cx, cy = rng.uniform(-10, 10), rng.uniform(-12, 2)
        sx, sy = rng.uniform(3, 7), rng.uniform(2, 5)
        z = rng.uniform(0, 4)
        T.obox(g, "Lining", Vector((cx, cy, z + 1.0)), Vector((sx / 2, 0, 0)), Vector((0, sy / 2, 0)) , Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0.5)))
    for _ in range(70):
        s = rng.uniform(0.6, 2.4)
        RL.rock(B.add, g, "Rubble", (rng.uniform(-12, 12), rng.uniform(-13, 3), s * 0.3 + rng.uniform(0, 3)), (s * 1.5, s, s * 0.7), rng)
    # a heap under it all, a bent ring hanging from the crown
    def h(x, y):
        d = max(0.0, 1 - ((x / 14) ** 2 + ((y + 5) / 10) ** 2))
        return 9 * d ** 0.8 + (RL.vnoise2(x, y, 3.0, 4) - 0.5) * 1.2 * d

    cell = 1.2
    for i in range(-12, 12):
        for j in range(-11, 5):
            x0, y0 = i * cell, j * cell
            ps = [(x0, y0), (x0 + cell, y0), (x0 + cell, y0 + cell), (x0, y0 + cell)]
            hs = [h(px, py) for px, py in ps]
            if max(hs) < 0.1:
                continue
            B.add(g, "Rubble", [(px, py, hh) for (px, py), hh in zip(ps, hs)], [(px / 6, py / 6) for px, py in ps])
    prev = None
    for k in range(12):
        a = k * math.pi / 11
        p = Vector((2.0, math.cos(a) * 11 - 1, 8 + math.sin(a) * 6 - (k / 11) * 4))
        if prev is not None:
            tube(g, "Steel", prev, p, 0.25, 6)
        prev = p


def hall_wall(g, opening):
    """The wall's inner face at y = 0, facing -y (into the hall), x along it from -60 to 60."""
    half = HALL / 2
    holes = [(-14.0, 14.0, 0.0, 20.0)] if opening else []
    fo = B.Fr(g, Vector((-half, 0, 0)), Vector((0, -1, 0)), HALL)
    bands = ((0.0, 7.0, "Tile"), (7.0, 8.2, "Livery"), (8.2, 10.0, "Tile"), (10.0, 20.0, "Plaster"), (20.0, HH, "Plaster"))
    for v0, v1, mat in bands:
        segs = [(0.0, half - 14), (half + 14, HALL)] if holes and v1 <= 20 else [(0.0, HALL)]
        for u0, u1 in segs:
            fo.rect(mat, u0, u1, v0, v1, 0)
    if holes:
        # the band above the mouth, its reveal and a portal frame
        fo.reveal("Lining", half - 14, half + 14, 0, 20, 2.0)
        fo.box("Concrete", half - 15, half - 14, 0, 21, 0, 0.6)
        fo.box("Concrete", half + 14, half + 15, 0, 21, 0, 0.6)
        fo.box("Concrete", half - 15, half + 15, 20, 21.2, 0, 0.6)
    # grime down from the top, name boards either side
    for _ in range(16):
        u = rng.uniform(1, HALL - 3)
        if holes and half - 16 < u < half + 16:
            continue
        ln = rng.uniform(3, 12)
        fo.rect("Grime", u, u + rng.uniform(0.6, 2.4), HH - ln, HH, 0.02)
    for u in (16.0, HALL - 30.0):
        fo.box("Trim", u - 0.2, u + 14.2, 10.6, 13.4, 0, 0.25)
        fo.box("Enamel", u, u + 14, 10.8, 13.2, 0.25, 0.3)


def hall_floor(g):
    half = HALL / 2
    quad(g, "FloorTile", [(-half, -half, 0.03), (half, -half, 0.03), (half, half, 0.03), (-half, half, 0.03)], (0, 0, -10))
    for _ in range(30):
        cx, cy, r = rng.uniform(-half + 4, half - 4), rng.uniform(-half + 4, half - 4), rng.uniform(1.5, 5)
        quad(g, "Grime", [(cx - r, cy - r * 0.6, 0.05), (cx + r * 0.7, cy - r, 0.05), (cx + r, cy + r * 0.5, 0.05), (cx - r * 0.5, cy + r, 0.05)], (cx, cy, -10))
    for _ in range(40):
        x, y = rng.uniform(-half + 3, half - 3), rng.uniform(-half + 3, half - 3)
        blk(g, rng.choice(["Paper", "Rubble", "Cardboard"]), x - 0.5, x + 0.5, y - 0.4, y + 0.4, 0.03, rng.uniform(0.06, 0.5), yaw=rng.uniform(0, 3))


def hall_ceiling(g):
    """Coffered panels at 28, open over the stair shaft (x 16..60, y -60..-34 in Blender axes)."""
    half = HALL / 2
    step = 10.0
    x = -half
    while x < half - 0.01:
        y = -half
        while y < half - 0.01:
            cx, cy = x + step / 2, y + step / 2
            if 16 - 1 < cx < 60 + 1 and -60 - 1 < cy < -34 + 1:
                y += step
                continue
            quad(g, "Ceiling", [(x, y, HH - 0.02), (x + step, y, HH - 0.02), (x + step, y + step, HH - 0.02), (x, y + step, HH - 0.02)], (cx, cy, HH + 10))
            blk(g, "Concrete", x, x + step, y - 0.3, y + 0.3, HH - 1.2, HH - 0.02)
            blk(g, "Concrete", x - 0.3, x + 0.3, y, y + step, HH - 1.2, HH - 0.02)
            if rng.random() < 0.5:
                blk(g, "LampDead" if rng.random() < 0.85 else "Dark", cx - 1.6, cx + 1.6, cy - 0.5, cy + 0.5, HH - 1.6, HH - 1.2)
            y += step
        x += step


def column(g):
    for (a0, a1, mat) in ((0, 7, "Tile"), (7, 8.2, "Livery"), (8.2, HH - 2, "Concrete")):
        blk(g, mat, -1.4, 1.4, -1.4, 1.4, a0, a1)
    blk(g, "Concrete", -2.0, 2.0, -2.0, 2.0, HH - 2, HH)


def bench(g):
    blk(g, "Wood", -3, 3, -0.8, 0.8, 1.6, 1.8)
    blk(g, "Wood", -3, 3, 0.7, 0.9, 1.8, 3.4)
    for x in (-2.6, 2.6):
        blk(g, "Steel", x - 0.1, x + 0.1, -0.7, 0.8, 0, 1.6)
        blk(g, "Steel", x - 0.1, x + 0.1, 0.7, 0.9, 1.6, 3.4)


def ticket_booth(g):
    blk(g, "Grey", -4, 4, -3, 3, 0, 3.6)
    blk(g, "Dark", -3.8, 3.8, -3.02, -2.98, 3.6, 7.0)
    for x in (-4, 4):
        blk(g, "Grey", x - 0.2, x + 0.2, -3, 3, 3.6, 7.0)
    blk(g, "Grey", -4.2, 4.2, -3.2, 3.2, 7.0, 7.6)
    blk(g, "Enamel", -3, 3, -3.25, -3.2, 7.0, 7.6)
    blk(g, "Grey", -4, 4, 2.8, 3.0, 3.6, 7.0)


def turnstiles(g):
    for k in range(6):
        x = -10 + k * 4
        blk(g, "Grey", x - 0.4, x + 0.4, -1.2, 1.2, 0, 3.2)
        blk(g, "Steel", x - 0.45, x + 0.45, -1.25, 1.25, 3.2, 3.4)
        tube(g, "Steel", Vector((x + 0.4, 0, 2.6)), Vector((x + 1.8, 0, 2.6)), 0.06, 4)


def lair(g):
    """A creature's nest in a corner: a mound of debris and cloth, bones round it, claw marks."""
    def h(x, y):
        d = max(0.0, 1 - (x * x + y * y) / 81)
        return 2.6 * d ** 0.7 + (RL.vnoise2(x, y, 2.0, 9) - 0.5) * 0.8 * d

    cell = 0.9
    for i in range(-10, 10):
        for j in range(-10, 10):
            x0, y0 = i * cell, j * cell
            ps = [(x0, y0), (x0 + cell, y0), (x0 + cell, y0 + cell), (x0, y0 + cell)]
            hs = [h(px, py) for px, py in ps]
            if max(hs) < 0.05:
                continue
            B.add(g, "Nest", [(px, py, hh) for (px, py), hh in zip(ps, hs)], [(px / 4, py / 4) for px, py in ps])
    for _ in range(26):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(5, 13)
        x, y = math.cos(a) * r, math.sin(a) * r
        ln = rng.uniform(0.8, 2.2)
        yaw = rng.uniform(0, math.pi)
        tube(g, "Bone", Vector((x, y, 0.12)), Vector((x + math.cos(yaw) * ln, y + math.sin(yaw) * ln, 0.12)), 0.1, 5)
        B.tube(g, "Bone", (x, y, 0.12), (x, y, 0.13), 0.2, 0.2, 6)
    for _ in range(8):
        a = rng.uniform(0, math.tau)
        x, y = math.cos(a) * 3, math.sin(a) * 3
        T.obox(g, rng.choice(["Cloth", "Cloth2"]), Vector((x, y, 2.0)), Vector((1.2, 0, 0)), Vector((0, 0.03, 0)), Vector((0.3, 0, 0.9)))
    B.block(g, "Bone", (1.5, -1, 2.9), (1.4, 1.0, 1.1), yaw=0.4)


def metro_entrance(g):
    """Over the shaft (44 x 26 on the street): four posts, a glazed roof at 12, railings, a board."""
    hx, hy = 23.0, 14.0
    for x in (-hx, hx):
        for y in (-hy - 1, hy + 1):
            tube(g, "Steel", Vector((x, y, 0)), Vector((x, y, 12)), 0.35, 8)
    for y in (-hy - 1, hy + 1):
        blk(g, "Steel", -hx - 1, hx + 1, y - 0.3, y + 0.3, 12, 12.8)
    for x in (-hx, 0, hx):
        blk(g, "Steel", x - 0.3, x + 0.3, -hy - 1.3, hy + 1.3, 12, 12.8)
    x = -hx
    while x < hx - 0.01:
        if rng.random() > 0.3:
            quad(g, "Glass", [(x + 0.2, -hy - 1, 12.8), (x + 3.6, -hy - 1, 12.8), (x + 3.6, hy + 1, 12.8), (x + 0.2, hy + 1, 12.8)], (0, 0, 0))
        x += 3.8
    for y in (-hy, hy):
        tube(g, "Steel", Vector((-hx, y, 3.6)), Vector((hx, y, 3.6)), 0.08, 6)
        for k in range(12):
            xx = -hx + k * 46 / 11
            tube(g, "Steel", Vector((xx, y, 0)), Vector((xx, y, 3.6)), 0.06, 4)
    # the end over the drop (the stairs come up at the other end)
    tube(g, "Steel", Vector((-hx, -hy, 3.6)), Vector((-hx, hy, 3.6)), 0.08, 6)
    for k in range(7):
        yy = -hy + k * 28 / 6
        tube(g, "Steel", Vector((-hx, yy, 0)), Vector((-hx, yy, 3.6)), 0.06, 4)
    blk(g, "Enamel", -8, 8, -hy - 1.5, -hy - 1.3, 13.0, 15.2)
    blk(g, "Trim", -8.2, 8.2, -hy - 1.6, -hy - 1.2, 12.8, 13.0)
    blk(g, "Trim", -8.2, 8.2, -hy - 1.6, -hy - 1.2, 15.2, 15.4)


PIECES = {
    "TunnelBay": tunnel_bay, "ServiceDoor": service_door, "Collapse": collapse,
    "HallWall": lambda g: hall_wall(g, False), "HallWallOpen": lambda g: hall_wall(g, True),
    "HallFloor": hall_floor, "HallCeiling": hall_ceiling, "Column": column, "Bench": bench,
    "TicketBooth": ticket_booth, "Turnstiles": turnstiles, "Lair": lair, "MetroEntrance": metro_entrance,
}


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    for name, fn in PIECES.items():
        fn(name)
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as Hs

    objs = Hs.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    out = os.path.join(ROOT, "assets", "export", "Metro_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Metro_Kit.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
