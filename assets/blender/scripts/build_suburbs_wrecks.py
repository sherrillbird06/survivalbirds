"""The other wrecks in the Suburbs (O1): a ZIL-130 truck, a UAZ-452 van, a Moskvich-412 and what holds the Lada up.
Built as build_suburbs_yard.py builds the Lada: the nose points to +x, the wheels stand on z = 0, the driver sat on +y.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_wrecks.py -- parts | pieces | look <group> | scene <name>

Sizes (1 stud = 0.28 m): truck 6.68 x 2.50 x 2.40 m on a 3.80 m wheelbase, van 4.36 x 1.94 x 2.09 on 2.30, Moskvich 4.10 x 1.55
x 1.48 on 2.40. Looks, from docs/references/zones/suburbs:
  zil_kazan, zil_krakow, zil_kolomna: wings rounder than the bonnet between them, lamps set in the wings, a plank bed on a bare frame
  uaz_front, uaz_rear: a loaf with a gutter all round, round lamps low and wide, a mesh grille in a trapezoid, two doors behind
  moskvich_1974, moskvich_rear: the nose leans forward over a full-width grille, small fins, upright tail lamps, the boot open
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_suburbs_yard as Y
import numpy as np
from build_halt import part, plain, plank, runs, splits, steel, timber, wood_relief
from build_suburbs_yard import SAG, foot, hoop, into, pressed, rim, shrunk, tyre
from part_lib import box, extrude, lathe, step, tube
from suburbs_lib import GROUPS, L, SCENES, bpy, cut, group, main, soft, solid

GROUPS.clear()
SCENES.clear()


# --- Bodies ---------------------------------------------------------------------------------------------------------


def mirrored(half):
    """An outline given for +y only, from the foot up, closed over to -y."""
    return [(-half[0][0], half[0][1]), *half, *[(-y, z) for y, z in reversed(half[1:]) if y > 1e-6]]


def across(half):
    """A plan given for +y only, from the nose back."""
    return [*half, *[(x, -y) for x, y in reversed(half)]]


def boole(obj, tool, how):
    m = obj.modifiers.new("Join", "BOOLEAN")
    m.object, m.operation, m.solver = tool, how, "EXACT"
    obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear()
    bpy.data.objects.remove(tool)


def eased(points, times=1):
    """Corners cut off corners: pressed steel turns, it does not fold."""
    p = np.asarray(points, float)
    for _ in range(times):
        q = np.roll(p, -1, axis=0)
        p = np.stack([0.8 * p + 0.2 * q, 0.2 * p + 0.8 * q], axis=1).reshape(-1, 2)
    return [tuple(v) for v in p]


def whole(obj, long):
    """A boolean that fails leaves a crumb behind: say so instead of baking it."""
    x = [v.co.x for v in obj.data.vertices]
    if not x or max(x) - min(x) < long:
        raise RuntimeError(f"the body lost most of itself: {max(x) - min(x) if x else 0:.1f} studs left")
    return obj


def hull(side, face, plan, by=0.0):
    side, face, plan = eased(side), eased(face), eased(plan)
    obj = solid("Hull", lambda bm: extrude(bm, shrunk(side, by), -9, 9, "y"))
    cut(obj, lambda bm: extrude(bm, shrunk(face, by), -20, 20, "x"), "INTERSECT")
    cut(obj, lambda bm: extrude(bm, shrunk(plan, by), -1, 14, "z"), "INTERSECT")
    return obj


def disc(x, z, r, a, b, n=32):
    return lambda bm: extrude(bm, [(x + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, math.tau, n, endpoint=False)], a, b, "y")


def pane(points, by=0.16):
    """An opening with its corners eased, the way pressed windows are."""
    p = np.asarray(points, float)
    out = []
    for i in range(len(p)):
        for other in (p[i - 1], p[(i + 1) % len(p)]):
            way = other - p[i]
            out.append(tuple(p[i] + way * by / np.linalg.norm(way)))
    return eased(out)


def aged(axles, hub, arch, sill, rooms, hold=0.80, seed=5):
    """Paint that let go first at the arches, along the sills and where water stood."""

    def paint(co, n):
        x, y, z = co.T
        near = np.max([np.exp(-(((np.hypot(x - a, z - hub) - arch) / 0.24) ** 2)) for a in axles], axis=0)
        low = step(sill + 0.75, sill + 0.05, z)
        inside = np.zeros(len(co))
        for lo, hi in rooms:
            inside = np.maximum(inside, np.all((co > np.array(lo)) & (co < np.array(hi)), axis=1))
        flat = np.clip(n[:, 2], 0, 1)
        keep = hold + 0.36 * soft(co, 0.5, seed, 4) - 0.75 * near * (0.6 + 0.6 * soft(co, 1.3, seed + 3, 3)) - 0.60 * low - 0.28 * flat * step(0.1, 0.5, soft(co, 0.8, seed + 7, 4))
        return dict(one=keep, rust=np.clip(0.55 * near + 0.5 * low + 0.25 * runs(co, n), 0, 1), soot=np.clip(0.22 + 0.42 * flat + 0.4 * inside, 0, 1), damp=0.5 * low)

    return paint


silt = lambda co, n: 0.30 * np.clip(n[:, 2], 0, 1) * step(0.1, 0.5, soft(co, 0.8, 12, 4))  # noqa: E731
ripple = lambda co, n: 0.004 * soft(co, 3, 4, 3)  # noqa: E731


def sunk(*spots):
    """Knocks: (centre, radii, push)."""

    def warp(co):
        out = co.copy()
        for at, size, push in spots:
            out += np.exp(-(((co - np.array(at)) / np.array(size)) ** 2).sum(axis=1))[:, None] * np.array(push)
        return out

    return warp


def shut(lines, halfwidth, wide=0.024, deep=0.05):
    """Shut lines on both flanks, laid on the skin at each height."""
    return [([(float(x), s * halfwidth(z), float(z)) for x, z in L.refine(line, 0.3)[: None if len(line) < 3 else -1]], wide, deep) for line in lines for s in (-1, 1)]


def ring(bm, x, y, z, r, thick, cell):
    tube(bm, [(x, y + r * math.cos(t), z + r * math.sin(t)) for t in np.linspace(0, math.tau, 24 if cell else 12)], thick, 8 if cell else 4)


def wheel(bm, cell, x, y, z, r, column):
    turn = np.linspace(0, math.tau, 24 if cell else 10)
    tube(bm, [(x + 0.45 * r * math.sin(t), y + r * math.cos(t), z + 0.9 * r * math.sin(t)) for t in turn], 0.05, 8 if cell else 4)
    tube(bm, [(x, y - r, z), (x, y + r, z)], 0.04, 6 if cell else 4)
    tube(bm, [(x, y, z), column], 0.07, 8 if cell else 5)


def seat(bm, cell, x, y, z, half, tall=1.7):
    box(bm, (x - 0.85, y - half, z), (x + 0.85, y + half, z + 0.62), 0.12 if cell is None else 0.0, cell, "y")
    extrude(bm, [(x - 0.85, z + 0.5), (x - 0.4, z + 0.5), (x - 0.78, z + tall + 0.5), (x - 1.12, z + tall + 0.45)], y - half, y + half, "y", cell)


# --- The van ----------------------------------------------------------------------------------------------------------

VAN_AXLES, VAN_HUB = (4.25, -3.96), 1.39
VAN_SIDE = [(7.50, 1.95), (7.70, 2.6), (7.70, 3.6), (7.48, 4.45), (6.62, 6.62), (6.25, 7.05), (5.2, 7.34), (0, 7.46), (-6.2, 7.36), (-7.15, 7.05), (-7.45, 6.6), (-7.70, 4.4), (-7.72, 2.2), (-7.5, 1.9)]
VAN_FACE = mirrored([(3.25, 1.85), (3.43, 2.5), (3.46, 4.4), (3.14, 6.55), (2.9, 6.98), (2.2, 7.30), (0.9, 7.46)])
VAN_PLAN = across([(7.72, 0.0), (7.72, 1.6), (7.52, 2.6), (7.05, 3.15), (6.2, 3.46), (-6.9, 3.46), (-7.5, 3.2), (-7.72, 2.6), (-7.72, 0.0)][1:-1])
VAN_BACK = ((-8.4, -2.92, 2.35), (-7.0, -0.03, 6.72))
van_y = lambda z: float(np.interp(z, [1.85, 2.5, 4.4, 6.55], [3.25, 3.43, 3.46, 3.14]))  # noqa: E731


def van_shell():
    obj = hull(VAN_SIDE, VAN_FACE, VAN_PLAN)
    room = hull(VAN_SIDE, VAN_FACE, VAN_PLAN, 0.15)
    cut(room, lambda bm: box(bm, (-9, -5, 2.5), (6.7, 5, 9)), "INTERSECT")
    for x in VAN_AXLES:  # wheel boxes stand into the room
        for s in (-1, 1):
            a, b = sorted((s * 1.75, s * 5))
            cut(room, lambda bm, x=x, a=a, b=b: box(bm, (x - 2.05, a, 2), (x + 2.05, b, 3.42)))
    boole(obj, room, "DIFFERENCE")
    for x0, x1 in ((0.65, 2.85), (-2.75, -0.45), (-6.05, -3.65)):
        cut(obj, lambda bm, a=x0, b=x1: extrude(bm, pane([(a, 4.75), (b, 4.75), (b, 6.32), (a, 6.32)], 0.26), -5, 5, "y"))
    cut(obj, lambda bm: extrude(bm, pane([(6.22, 4.75), (5.62, 6.36), (3.55, 6.36), (3.55, 4.75)], 0.2), -5, 5, "y"))
    cut(obj, lambda bm: extrude(bm, pane([(-2.80, 4.72), (2.80, 4.72), (2.50, 6.42), (-2.50, 6.42)], 0.4), 6.0, 9, "x"))
    for s in (-1, 1):
        a, b = sorted((s * 0.34, s * 2.55))
        cut(obj, lambda bm, a=a, b=b: extrude(bm, pane([(a, 4.8), (b, 4.8), (b, 6.28), (a, 6.28)], 0.3), -9, -7.0, "x"))
        for x in VAN_AXLES:
            c, d = sorted((s * 1.9, s * 5))
            cut(obj, disc(x, VAN_HUB, 1.86, c, d))
        cut(obj, lambda bm, s=s: tube(bm, [(7.18, s * 2.32, 3.56), (8.4, s * 2.32, 3.56)], 0.46, 28))
    cut(obj, lambda bm: extrude(bm, [(-1.85, 2.32), (1.85, 2.32), (1.36, 3.36), (-1.36, 3.36)], 7.28, 9, "x"))
    return whole(obj, 14)


def van_body(bm):
    obj = van_shell()
    cut(obj, lambda b: box(b, *VAN_BACK))
    into(bm, obj)


def van_door(bm):
    obj = van_shell()
    (x0, y0, z0), (x1, y1, z1) = VAN_BACK
    cut(obj, lambda b: box(b, (x0, y0 + 0.05, z0 + 0.05), (x1, y1 - 0.03, z1 - 0.05)), "INTERSECT")
    into(bm, obj)


VAN = steel(paint="#74735F", base="#553628", grain=1.0)
VAN_LINES = shut([[(3.25, 2.3), (3.25, 4.4), (3.25, 6.55)], [(6.6, 3.3), (6.55, 4.4), (5.9, 6.5)], [(0.42, 2.1), (0.42, 4.4), (0.42, 6.55)], [(3.08, 2.1), (3.08, 4.4), (3.08, 6.55)]], van_y)
VAN_LINES += [([(6.9, s * 3.40, 4.52), (0, s * 3.47, 4.52), (-6.9, s * 3.47, 4.52)], 0.03, 0.035) for s in (-1, 1)] + [([(-7.74, 0.0, 2.35), (-7.72, 0.0, 4.4), (-7.5, 0.0, 6.7)], 0.03, 0.06), ([(-7.7, 2.92, 2.35), (-7.7, 2.92, 4.4), (-7.45, 2.92, 6.7)], 0.03, 0.06)]
van_paint = aged(VAN_AXLES, VAN_HUB, 1.9, 1.9, [((-7.3, -3.2, 2.4), (6.6, 3.2, 7.2))])


def van_bright(bm, cell):
    """Bumpers, the grille's mesh, lamp rims, the gutter, hinges, handles and mirror arms."""
    n = 12 if cell else 6
    for x, s in ((7.98, 1), (-7.98, -1)):
        tube(bm, [(x - 0.95 * s, -3.42, 2.12), (x - 0.42 * s, -3.18, 2.12), (x - 0.1 * s, -2.5, 2.12), (x, -1.4, 2.12), (x, 1.4, 2.12), (x - 0.1 * s, 2.5, 2.12), (x - 0.42 * s, 3.18, 2.12), (x - 0.95 * s, 3.42, 2.12)], 0.19, n)
    for i in range(-8, 9):  # woven wire, laid crosswise
        for lean in (-1, 1):
            a, b = i * 0.24 - lean * 0.5, i * 0.24 + lean * 0.5
            a, b = np.clip((a, b), -1.72, 1.72)
            tube(bm, [(7.40, a, 2.36), (7.40, b, 3.32)], 0.022, 4 if cell else 3)
    tube(bm, [(7.70, -1.84, 2.33), (7.72, -1.36, 3.38), (7.72, 1.36, 3.38), (7.70, 1.84, 2.33), (7.70, -1.84, 2.33)], 0.05, 6 if cell else 4)
    for s in (-1, 1):
        ring(bm, 7.60, s * 2.32, 3.56, 0.47, 0.055, cell)
        ring(bm, 7.70, s * 2.30, 2.72, 0.2, 0.04, cell)
        tube(bm, [(6.75, s * 2.95, 6.72), (5.0, s * 3.10, 6.86), (0, s * 3.10, 6.92), (-6.3, s * 3.10, 6.86), (-7.35, s * 2.7, 6.80)], 0.055, 6 if cell else 4)
        tube(bm, [(6.35, s * 3.36, 4.3), (6.6, s * 3.85, 4.5), (6.55, s * 4.05, 4.95)], 0.04, 6 if cell else 4)
        a, b = sorted((s * 3.92, s * 4.16))
        box(bm, (6.38, min(a, b) - 0.12, 4.9), (6.52, max(a, b) + 0.32, 5.9), 0.06, cell, "x")
        for x in (3.62, 0.75) if s < 0 else (3.62,):
            c, d = sorted((s * 3.42, s * 3.6))
            box(bm, (x - 0.02, c, 4.0), (x + 0.5, d, 4.12), 0.0, cell)
        for z in (2.9, 4.2):
            c, d = sorted((s * 3.38, s * 3.56))
            box(bm, (6.32, c, z - 0.16), (6.56, d, z + 0.16), 0.0, cell)
    for y in (-0.95, 1.25):  # wipers
        tube(bm, [(7.42, y, 4.62), (7.25, y - 0.5, 5.02), (7.02, y - 1.1, 5.5)], 0.03, 5 if cell else 3)
    tube(bm, [(6.7, -2.72, 6.55), (6.7, 0, 6.64), (6.7, 2.72, 6.55)], 0.05, 6 if cell else 4)


def van_under(bm, cell):
    """What shows below: frame, axles, springs, the exhaust."""
    for s in (-1, 1):
        a, b = sorted((s * 1.15, s * 1.45))
        box(bm, (-7.2, a, 1.72), (7.1, b, 2.12), 0.0, cell)
        for x in VAN_AXLES:
            for i in range(3):
                h = 1.9 - 0.42 * i
                box(bm, (x - h, s * 1.72 - 0.14, 1.30 + 0.09 * (2 - i) - 0.05), (x + h, s * 1.72 + 0.14, 1.37 + 0.09 * (2 - i) - 0.03), 0.0, cell)
    for x in VAN_AXLES:
        tube(bm, [(x, -2.5, VAN_HUB - 0.18), (x, 2.5, VAN_HUB - 0.18)], 0.17, 12 if cell else 6)
        lathe(bm, [(0, -0.4), (0.38, -0.3), (0.46, 0), (0.38, 0.3), (0, 0.4)], 16 if cell else 8, (x, 0.3, VAN_HUB - 0.18))
    tube(bm, [(2.6, -0.8, 1.6), (-1.5, -1.0, 1.55), (-2.2, -2.2, 1.5), (-7.4, -2.3, 1.55)], 0.1, 8 if cell else 5)
    for x in (-6.4, -1.4, 1.9, 6.2):
        box(bm, (x - 0.12, -1.3, 1.78), (x + 0.12, 1.3, 2.05), 0.0, cell, "y")


def van_seats(bm, cell):
    seat(bm, cell, 3.6, 1.85, 3.45, 0.82)
    seat(bm, cell, 3.6, -1.85, 3.45, 0.82)
    box(bm, (3.0, -0.86, 2.5), (6.4, 0.86, 3.95), 0.18 if cell is None else 0.0, cell, "x")  # the engine sits between them
    box(bm, (6.15, -2.75, 4.05), (6.75, 2.75, 4.66), 0.0, cell, "y")
    wheel(bm, cell, 5.45, 1.85, 4.55, 0.72, (6.3, 1.85, 3.6))
    for y0, y1 in ((-3.0, -1.95), (1.95, 3.0)):  # benches down the sides
        box(bm, (-1.75, y0, 3.45), (0.2, y1, 3.75), 0.0, cell)


pressed("VanBody", VAN, van_body, tris=9400, voxel=0.044, arris=0.0, texels=74, hidden={4: 0.15}, warp=sunk(((2.0, -3.4, 3.2), (1.6, 0.9, 0.9), (0, 0.14, 0)), ((-2.4, 0.4, 7.4), (2.1, 1.5, 0.6), (0, 0, -0.16)), ((7.6, 1.2, 4.0), (0.6, 0.9, 0.5), (-0.10, 0, 0))), grooves=VAN_LINES, relief=ripple, paint=van_paint, moss=silt)
pressed("VanDoor", VAN, van_door, tris=1000, voxel=0.038, arris=0.0, texels=66, warp=lambda co: co - np.array((-7.62, -2.90, 0)), paint=lambda co, n: van_paint(co, n))
part("VanBright", steel(paint="#57564F", base="#54382A", grain=1.25), van_bright, voxel=None, cell=0.06, texels=60, paint=lambda co, n: dict(one=0.62 + 0.4 * soft(co, 1.5, 4, 4), rust=0.35, soot=0.25))
part("VanUnder", steel(base="#41342C", pale="#573D2E", grain=1.2), van_under, voxel=None, cell=0.08, texels=34, paint=lambda co, n: dict(rust=0.5, soot=0.45))
part("VanSeats", plain("#38342E", 0.85, 0.4), van_seats, voxel=None, cell=0.08, texels=40, relief=lambda co, n: 0.02 * soft(co, 2.0, 4, 3))


def round_lamps(spots, r):
    return lambda bm, cell: [tube(bm, [(x - 0.16, y, z), (x, y, z), (x + 0.06, y, z)], [r, r * 0.95, r * 0.5], 24 if cell else 12) for x, y, z in spots]


part("VanLamps", plain("#6E726D", 0.25, 0.6), round_lamps([(7.52, s * 2.32, 3.56) for s in (-1, 1)], 0.43), voxel=None, cell=0.05, texels=64)
part("VanTails", plain("#5B2E28", 0.3, 0.5), lambda bm, cell: [box(bm, (-7.80, y - 0.17, 3.0), (-7.58, y + 0.17, 3.75), 0.05, cell, "x") for y in (-3.08, 3.08)], voxel=None, cell=0.05, texels=64)

# --- The Moskvich --------------------------------------------------------------------------------------------------------

MOS_AXLES, MOS_HUB = (4.50, -4.07), 1.07
MOS_SIDE = [(6.88, 1.12), (6.92, 1.75), (7.22, 2.98), (7.06, 3.12), (3.12, 3.50), (1.72, 4.86), (1.28, 5.02), (-0.4, 5.10), (-2.25, 5.02), (-2.72, 4.84), (-3.62, 3.70), (-6.95, 3.44), (-7.18, 3.30), (-7.06, 1.95), (-6.88, 1.2), (-5.6, 0.90), (5.9, 0.90)]
MOS_FACE = mirrored([(2.42, 0.84), (2.62, 1.35), (2.76, 2.1), (2.77, 2.9), (2.62, 3.44), (2.08, 4.74), (1.76, 5.00), (0.85, 5.12)])
MOS_PLAN = across([(7.24, 2.15), (6.95, 2.58), (5.7, 2.76), (0, 2.78), (-5.6, 2.76), (-6.9, 2.62), (-7.2, 2.4)])
MOS_BOOT = [(-6.98, 2.95), (-6.98, 4.0), (-3.80, 4.0), (-3.80, 3.38), (-6.72, 3.16), (-6.72, 2.95)]
mos_y = lambda z: float(np.interp(z, [0.84, 1.35, 2.1, 2.9, 3.44, 4.74], [2.42, 2.62, 2.76, 2.77, 2.62, 2.08]))  # noqa: E731


def mos_shell():
    obj = hull(MOS_SIDE, MOS_FACE, MOS_PLAN)
    for s in (-1, 1):  # the small fins, sharp along the top
        a, b = sorted((s * 2.30, s * 2.66))
        fin = solid("Fin", lambda bm, a=a, b=b: extrude(bm, [(-3.4, 3.35), (-3.4, 3.58), (-5.6, 3.68), (-7.26, 3.62), (-7.08, 2.6), (-6.5, 2.6)], a, b, "y"))
        boole(obj, fin, "UNION")
    room = hull(MOS_SIDE, MOS_FACE, MOS_PLAN, 0.15)
    cut(room, lambda bm: (box(bm, (-3.55, -4, 1.15), (2.95, 4, 6)), box(bm, (-6.85, -2.25, 1.7), (-3.75, 2.25, 6))), "INTERSECT")
    for s in (-1, 1):
        a, b = sorted((s * 1.5, s * 4))
        cut(room, lambda bm, a=a, b=b: box(bm, (-5.5, a, 0), (-2.9, b, 2.55)))
    boole(obj, room, "DIFFERENCE")
    cut(obj, lambda bm: extrude(bm, pane([(2.12, 3.56), (1.26, 4.70), (-0.22, 4.78), (-0.22, 3.56)], 0.1), -4, 4, "y"))
    cut(obj, lambda bm: extrude(bm, pane([(-0.56, 3.57), (-0.56, 4.77), (-2.07, 4.70), (-2.87, 3.78), (-2.87, 3.57)], 0.1), -4, 4, "y"))
    cut(obj, lambda bm: extrude(bm, pane([(-2.16, 3.64), (2.16, 3.64), (1.72, 4.74), (-1.72, 4.74)], 0.2), 0.9, 4.5, "x"))
    cut(obj, lambda bm: extrude(bm, pane([(-2.06, 3.84), (2.06, 3.84), (1.70, 4.72), (-1.70, 4.72)], 0.2), -5.0, -2.3, "x"))
    for s in (-1, 1):
        a, b = sorted((s * 1.68, s * 3.3))
        for x, r in zip(MOS_AXLES, (1.30, 1.20)):
            cut(obj, disc(x, MOS_HUB, r, a, b, 28))
        cut(obj, lambda bm, s=s: tube(bm, [(6.72, s * 2.06, 2.42), (7.6, s * 2.06, 2.42)], 0.41, 24))
    cut(obj, lambda bm: extrude(bm, [(6.80, 2.06), (7.6, 2.06), (7.6, 2.84), (6.96, 2.84)], -1.60, 1.60, "y"))
    return whole(obj, 13)


def mos_body(bm):
    obj = mos_shell()
    cut(obj, lambda b: extrude(b, MOS_BOOT, -2.2, 2.2, "y"))
    into(bm, obj)


def mos_lid(bm):
    obj = mos_shell()
    cut(obj, lambda b: extrude(b, shrunk(MOS_BOOT, 0.03), -2.15, 2.15, "y"), "INTERSECT")
    into(bm, obj)


MOS = steel(paint="#6B453E", base="#553628", grain=1.0)
MOS_LINES = shut([[(2.66, 1.0), (2.72, 2.1), (2.70, 3.4)], [(-0.40, 1.0), (-0.40, 2.1), (-0.40, 3.45)], [(-2.7, 2.4), (-3.0, 3.0), (-3.05, 3.44)], [(2.66, 1.0), (0, 1.0), (-2.6, 1.0)]], mos_y)
MOS_LINES += [([(6.9, s * 2.28, 3.13), (5, s * 2.34, 3.33), (3.2, s * 2.36, 3.50)], 0.022, 0.05) for s in (-1, 1)]
MOS_LINES += [([(6.9, s * 2.62, 2.98), (3, s * 2.79, 2.98), (-3, s * 2.79, 2.98), (-6.9, s * 2.68, 2.98)], 0.03, 0.022) for s in (-1, 1)]
mos_paint = aged(MOS_AXLES, MOS_HUB, 1.30, 0.9, [((-3.5, -2.3, 1.0), (2.9, 2.3, 4.8))], 0.84, 9)


def mos_bright(bm, cell):
    n = 12 if cell else 6
    for x, s in ((7.36, 1), (-7.38, -1)):
        tube(bm, [(x - 0.95 * s, -2.90, 1.66), (x - 0.42 * s, -2.78, 1.66), (x - 0.12 * s, -2.4, 1.66), (x, -1.5, 1.66), (x, 1.5, 1.66), (x - 0.12 * s, 2.4, 1.66), (x - 0.42 * s, 2.78, 1.66), (x - 0.95 * s, 2.90, 1.66)], 0.14, n)
    for y in np.linspace(-1.54, 1.54, 34):  # the full-width grille's teeth
        tube(bm, [(6.96, y, 2.08), (7.10, y, 2.82)], 0.022, 4 if cell else 3)
    for z, x in ((2.06, 6.99), (2.45, 7.07), (2.86, 7.17)):
        tube(bm, [(x, -1.62, z), (x, 1.62, z)], 0.045, 6 if cell else 4)
    for s in (-1, 1):
        ring(bm, 7.08, s * 2.06, 2.42, 0.42, 0.05, cell)
        for x in (-0.05, -2.45):
            a, b = sorted((s * 2.74, s * 2.87))
            box(bm, (x - 0.28, a, 3.10), (x + 0.28, b, 3.19), 0.0, cell)
        tube(bm, [(1.75, s * 2.03, 4.84), (0.9, s * 1.90, 5.00), (-2.2, s * 1.90, 4.98), (-2.9, s * 2.04, 4.68)], 0.035, 6 if cell else 4)
    tube(bm, [(-3.85, -1.9, 3.36), (-4.55, -1.9, 4.55)], 0.03, 5 if cell else 4)  # the stay that holds the boot up


def mos_seats(bm, cell):
    for y in (-1.15, 1.15):
        seat(bm, cell, 0.15, y, 1.25, 0.9, 1.75)
    box(bm, (-3.1, -1.45, 1.2), (-1.75, 1.45, 2.0), 0.0, cell, "y")
    extrude(bm, [(-3.35, 1.7), (-2.9, 1.7), (-3.2, 3.55), (-3.5, 3.5)], -1.45, 1.45, "y", cell)
    box(bm, (2.1, -2.2, 2.70), (2.85, 2.2, 3.36), 0.0, cell, "y")
    wheel(bm, cell, 1.62, 1.15, 3.18, 0.66, (2.5, 1.15, 2.85))


pressed("MosBody", MOS, mos_body, tris=9200, voxel=0.038, arris=0.0, texels=66, hidden={4: 0.15}, warp=sunk(((-6.2, 2.7, 2.4), (0.9, 0.9, 0.8), (0, -0.16, 0)), ((5.0, 0.6, 3.4), (1.3, 1.0, 0.5), (0, 0, -0.08))), grooves=MOS_LINES, relief=ripple, paint=mos_paint, moss=silt)
pressed("MosLid", MOS, mos_lid, tris=700, voxel=0.034, arris=0.0, texels=70, warp=lambda co: co - np.array((-3.80, 0, 3.58)), paint=lambda co, n: mos_paint(co, n), moss=silt)
part("MosBright", steel(paint="#8F8C84", base="#5B4438", grain=1.25), mos_bright, voxel=None, cell=0.05, texels=70, paint=lambda co, n: dict(one=0.62 + 0.4 * soft(co, 1.5, 4, 4), rust=0.35, soot=0.25))
part("MosLamps", plain("#6E726D", 0.25, 0.6), round_lamps([(7.00, s * 2.06, 2.42) for s in (-1, 1)], 0.38), voxel=None, cell=0.05, texels=64)
part("MosTails", plain("#5B2E28", 0.3, 0.5), lambda bm, cell: [box(bm, (-7.26, y - 0.44, 2.45), (-7.05, y + 0.44, 2.80), 0.0, cell) for y in (-2.1, 2.1)], voxel=None, cell=0.05, texels=64)
part("MosFlash", plain("#7A5230", 0.3, 0.5), lambda bm, cell: [extrude(bm, [(-7.28, 2.86), (-7.14, 2.86), (-7.14, 3.60), (-7.30, 3.60)], y - 0.15, y + 0.15, "y", cell) for y in (-2.48, 2.48)], voxel=None, cell=0.05, texels=64)
part("MosSeats", plain("#3B322B", 0.85, 0.4), mos_seats, voxel=None, cell=0.08, texels=40, relief=lambda co, n: 0.02 * soft(co, 2.0, 4, 3))

# --- The truck -------------------------------------------------------------------------------------------------------------

ZIL_AXLES, ZIL_HUB = (8.08, -5.49), 1.82
CAB_SIDE = [(6.50, 2.55), (6.58, 5.50), (5.62, 7.98), (5.25, 8.30), (4.0, 8.50), (2.80, 8.40), (2.36, 8.05), (2.26, 2.55)]
CAB_FACE = mirrored([(3.72, 2.5), (3.94, 3.4), (3.95, 5.3), (3.50, 7.75), (3.12, 8.20), (1.5, 8.50)])
CAB_PLAN = across([(6.62, 2.9), (6.25, 3.55), (5.5, 3.95), (2.2, 3.95)])
NOSE_SIDE = [(6.2, 2.9), (6.2, 5.86), (8.4, 5.72), (10.2, 5.36), (10.85, 5.08), (11.08, 4.72), (11.0, 3.0)]
NOSE_FACE = mirrored([(3.3, 2.5), (3.3, 4.55), (3.0, 5.12), (2.2, 5.52), (1.1, 5.78)])
NOSE_PLAN = across([(11.12, 2.2), (10.9, 2.45), (6.2, 3.35)])
WING = [(10.95, 2.62), (11.22, 3.3), (11.20, 4.15), (10.92, 4.72), (10.1, 5.02), (8.5, 5.10), (7.1, 4.88), (6.1, 4.25), (5.62, 3.35), (5.5, 2.62)]
WING_FACE = [(1.9, 2.2), (4.22, 2.2), (4.30, 3.2), (4.24, 4.25), (3.95, 4.85), (3.4, 5.12), (1.9, 5.2)]
CAB_DOOR = [(5.78, 2.95), (5.82, 5.55), (5.02, 7.88), (2.74, 7.88), (2.74, 2.95)]
cab_y = lambda z: float(np.interp(z, [2.5, 3.4, 5.3, 7.75], [3.72, 3.94, 3.95, 3.50]))  # noqa: E731


def cab_shell():
    obj = hull(CAB_SIDE, CAB_FACE, CAB_PLAN)
    boole(obj, hull(NOSE_SIDE, NOSE_FACE, NOSE_PLAN), "UNION")
    for s in (-1, 1):
        wing = solid("Wing", lambda bm: extrude(bm, eased(WING), -9, 9, "y"))
        cut(wing, lambda bm, s=s: extrude(bm, eased([(s * y, z) for y, z in WING_FACE]), 0, 14, "x"), "INTERSECT")
        boole(obj, wing, "UNION")
    room = hull(CAB_SIDE, CAB_FACE, CAB_PLAN, 0.16)
    cut(room, lambda bm: box(bm, (2.4, -5, 3.25), (6.35, 5, 9)), "INTERSECT")
    boole(obj, room, "DIFFERENCE")
    cut(obj, lambda bm: box(bm, (6.75, -1.95, 2.0), (10.6, 1.95, 4.95)))  # under the bonnet
    cut(obj, lambda bm: extrude(bm, pane([(-3.22, 5.74), (3.22, 5.74), (2.96, 7.74), (-2.96, 7.74)], 0.4), 4.9, 8.0, "x"))
    cut(obj, lambda bm: extrude(bm, pane([(5.55, 5.72), (4.94, 7.66), (3.0, 7.66), (3.0, 5.72)], 0.2), -5, 5, "y"))
    cut(obj, lambda bm: extrude(bm, pane([(-1.7, 6.1), (1.7, 6.1), (1.7, 7.5), (-1.7, 7.5)], 0.25), 1.8, 2.8, "x"))
    for s in (-1, 1):
        a, b = sorted((s * 2.35, s * 5))
        cut(obj, disc(8.08, 1.95, 2.32, a, b))
        cut(obj, lambda bm, s=s: tube(bm, [(10.72, s * 3.28, 3.92), (11.9, s * 3.28, 3.92)], 0.45, 28))
    cut(obj, lambda bm: box(bm, (10.72, -2.12, 3.28), (12, 2.12, 4.62)))
    return whole(obj, 8)


def cab_body(bm):
    obj = cab_shell()
    cut(obj, lambda b: extrude(b, CAB_DOOR, 2.9, 5, "y"))
    into(bm, obj)


def cab_door(bm):
    obj = cab_shell()
    cut(obj, lambda b: extrude(b, shrunk(CAB_DOOR, 0.05), 2.9, 5, "y"), "INTERSECT")
    into(bm, obj)


CAB = steel(paint="#666F72", base="#553628", grain=0.9)
CAB_LINES = shut([[(5.80, 2.95), (5.84, 5.55), (5.05, 7.9)], [(2.72, 2.95), (2.72, 5.4), (2.72, 7.9)], [(5.80, 2.95), (4.2, 2.95), (2.72, 2.95)]], cab_y)
CAB_LINES += [([(6.62, s * 3.18, 5.02), (8.6, s * 2.98, 5.02), (10.6, s * 2.52, 4.92)], 0.03, 0.06) for s in (-1, 1)] + [([(6.66, -2.9, 5.4), (6.66, -1.6, 5.74), (6.66, 0, 5.84), (6.66, 1.6, 5.74), (6.66, 2.9, 5.4)], 0.03, 0.06)]
cab_paint = aged(ZIL_AXLES[:1], 1.95, 2.36, 2.55, [((2.4, -3.7, 3.0), (6.3, 3.7, 8.3))], 0.82, 14)


def cab_bright(bm, cell):
    """The pale grille, the flat bumper, lamp rims, mirrors, steps and wipers."""
    box(bm, (11.45, -4.15, 2.42), (11.62, 4.15, 3.02), 0.0, cell, "y")
    for s in (-1, 1):
        a, b = sorted((s * 1.05, s * 1.35))
        box(bm, (10.6, a, 2.5), (11.46, b, 2.9), 0.0, cell)
        ring(bm, 11.20, s * 3.28, 3.92, 0.46, 0.055, cell)
        ring(bm, 11.10, s * 3.28, 4.60, 0.17, 0.035, cell)
        a, b = sorted((s * 3.0, s * 4.12))
        box(bm, (2.9, a, 2.02), (5.5, b, 2.12), 0.0, cell)
        for x in (3.2, 5.2):
            tube(bm, [(x, s * 3.1, 2.07), (x, s * 2.6, 2.6)], 0.05, 6 if cell else 4)
        tube(bm, [(5.75, s * 3.86, 5.7), (6.1, s * 4.45, 5.9), (6.05, s * 4.6, 6.4)], 0.045, 6 if cell else 4)
        a, b = sorted((s * 4.40, s * 4.98))
        box(bm, (5.95, a, 6.3), (6.06, b, 7.35), 0.05, cell, "x")
        tube(bm, [(5.35, s * 3.22, 8.02), (4.0, s * 3.22, 8.16), (2.7, s * 3.22, 8.04)], 0.045, 6 if cell else 4)
    box(bm, (3.0, -4.12, 5.25), (3.5, -3.96, 5.36), 0.0, cell)
    for z in np.linspace(3.42, 4.48, 6):
        box(bm, (10.95, -2.06, z - 0.05), (11.08, 2.06, z + 0.05), 0.0, cell, "y")
    for y in (-2.08, -0.7, 0.7, 2.08):
        box(bm, (10.93, y - 0.05, 3.3), (11.05, y + 0.05, 4.6), 0.0, cell, "z")
    for y in (-1.0, 1.4):
        tube(bm, [(6.5, y, 5.72), (6.4, y - 0.6, 6.1), (6.12, y - 1.3, 6.75)], 0.03, 5 if cell else 3)


def truck_frame(bm, cell):
    for s in (-1, 1):  # channel rails
        a, b = sorted((s * 1.15, s * 1.45))
        box(bm, (-11.6, s * 1.42 - 0.05, 2.78), (10.9, s * 1.42 + 0.05, 3.56), 0.0, cell)
        for z in (2.78, 3.48):
            box(bm, (-11.6, a, z), (10.9, b, z + 0.08), 0.0, cell)
        for x in ZIL_AXLES:
            for i in range(5):
                h = 2.5 - 0.42 * i
                box(bm, (x - h, s * 1.86 - 0.17, 2.32 - 0.10 * i), (x + h, s * 1.86 + 0.17, 2.40 - 0.10 * i), 0.0, cell)
        tube(bm, [(-9.6, s * 3.4, 4.35), (-9.75, s * 3.4, 2.3)], 0.05, 5 if cell else 4)
        a, b = sorted((s * 2.45, s * 4.1))
        box(bm, (-8.72, a, 1.15), (-8.64, b, 3.35), 0.0, cell, "z")  # mud flaps
    for x in (-11.4, -8.7, -2.2, 1.6, 6.4, 10.7):
        box(bm, (x - 0.14, -1.42, 2.86), (x + 0.14, 1.42, 3.46), 0.0, cell, "y")
    for x, r in zip(ZIL_AXLES, (0.2, 0.32)):
        tube(bm, [(x, -3.0, ZIL_HUB - 0.2), (x, 3.0, ZIL_HUB - 0.2)], r, 12 if cell else 6)
    lathe(bm, [(0, -0.72), (0.5, -0.6), (0.78, -0.2), (0.78, 0.2), (0.5, 0.6), (0, 0.72)], 20 if cell else 10, (ZIL_AXLES[1], 0, ZIL_HUB - 0.2))
    tube(bm, [(5.0, 0, 2.7), (-0.4, 0, 2.5), (-4.9, 0, 1.8)], 0.13, 10 if cell else 6)
    box(bm, (6.9, -0.9, 2.55), (10.2, 0.9, 4.3), 0.25 if cell is None else 0.0, cell, "x")  # the engine's block
    tube(bm, [(-3.0, 3.1, 3.25), (0.9, 3.1, 3.25)], 0.78, 24 if cell else 12)  # the tank
    for x in (-2.2, 0.1):
        ring_ = [(x, 3.1 + 0.81 * math.cos(t), 3.25 + 0.81 * math.sin(t)) for t in np.linspace(0, math.tau, 24 if cell else 12)]
        tube(bm, ring_, 0.05, 5 if cell else 3)
    tube(bm, [(5.8, -1.7, 2.5), (1.0, -1.9, 2.3), (-3.2, -2.0, 2.3), (-4.0, -3.6, 2.2)], 0.13, 8 if cell else 5)


def truck_seats(bm, cell):
    box(bm, (2.6, -3.3, 3.3), (4.5, 3.3, 4.45), 0.0, cell, "y")
    extrude(bm, [(2.55, 4.4), (3.05, 4.4), (2.85, 6.1), (2.55, 6.1)], -3.3, 3.3, "y", cell)
    box(bm, (5.75, -3.3, 4.75), (6.35, 3.3, 5.62), 0.0, cell, "y")
    wheel(bm, cell, 4.9, 1.75, 5.35, 0.86, (6.0, 1.75, 4.2))
    tube(bm, [(5.3, 0.1, 3.3), (4.95, 0.2, 4.9)], 0.045, 6 if cell else 4)


def bed_side(long, seed):
    """Three boards on edge with daylight between, held by straps; hung on z = 0."""

    def base(bm, cell):
        rng = np.random.default_rng(seed)
        for i in range(3):
            z = 0.02 + i * 0.68
            box(bm, (-long / 2 + rng.uniform(0, 0.05), -0.09, z), (long / 2 - rng.uniform(0, 0.05), 0.09, z + 0.64), 0.0, cell, "x")

    return base


def bed_straps(long, count):
    def base(bm, cell):
        for x in np.linspace(-long / 2 + 0.35, long / 2 - 0.35, count):
            for s in (-1, 1):
                box(bm, (x - 0.13, s * 0.115 - 0.025, -0.12), (x + 0.13, s * 0.115 + 0.025, 2.02), 0.0, cell, "z")
        for z in (0.0, 2.0):
            box(bm, (-long / 2, -0.14, z), (long / 2, 0.14, z + 0.06), 0.0, cell, "x")

    return base


BED = timber(paint="#5F6766", tint="#7A7061", dark="#3A332B")
bed_paint = lambda co, n: dict(one=0.35 + 0.5 * soft(co, 0.6, 17, 4) - 0.3 * np.clip(n[:, 2], 0, 1), damp=0.4 * foot(co, 0.5), rust=0.2)  # noqa: E731
RAIL = 13.7
for name, long, count, seed in (("BedLong", RAIL, 6, 3), ("BedEnd", 8.3, 4, 8)):
    part(name, BED, bed_side(long, seed), voxel=None, cell=0.09, real=620, texels=50, seed=700 + seed, warp=lambda co, L_=long: co + np.stack([0 * co[:, 0], 0.07 * np.sin(co[:, 0] / L_ * 5 + 1), 0 * co[:, 0]], axis=1), relief=wood_relief(700 + seed, 0.012), paint=bed_paint)
    part(name + "Iron", steel(paint="#4E5759", base="#553628", grain=1.2), bed_straps(long, count), voxel=None, cell=0.1, texels=44, warp=lambda co, L_=long: co + np.stack([0 * co[:, 0], 0.07 * np.sin(co[:, 0] / L_ * 5 + 1), 0 * co[:, 0]], axis=1), paint=lambda co, n: dict(one=0.5 + 0.4 * soft(co, 1.2, 4, 4), rust=0.45))
part("BedPlank", timber(tint="#6F6557", dark="#332C25"), plank(RAIL, 1.0, 0.16), voxel=0.05, arris=0.04, tris=60, real=170, texels=44, relief=wood_relief(720, 0.02), grooves=splits(RAIL, 0.4, 0.08, 720), paint=lambda co, n: dict(damp=0.35 + 0.4 * soft(co, 0.4, 5, 4), soot=0.3), moss=lambda co, n: 0.35 * np.clip(n[:, 2], 0, 1) * step(0.0, 0.5, soft(co, 0.6, 21, 4)))
part("BedBearer", timber(tint="#5C5347", dark="#2B2620"), lambda bm, cell: box(bm, (-0.22, -4.0, 0), (0.22, 4.0, 0.98), 0.0, cell, "y"), voxel=None, cell=0.12, texels=26)
pressed("CabBody", CAB, cab_body, tris=9400, voxel=0.046, arris=0.0, texels=58, hidden={4: 0.15}, warp=sunk(((10.6, -3.9, 4.4), (0.9, 0.7, 0.8), (-0.12, 0.2, -0.05)), ((4.0, 0.8, 8.5), (1.2, 1.4, 0.6), (0, 0, -0.15)), ((8.8, 0.3, 5.7), (1.2, 1.1, 0.5), (0, 0, -0.10))), grooves=CAB_LINES, relief=ripple, paint=cab_paint, moss=silt)
pressed("CabDoor", CAB, cab_door, tris=1100, voxel=0.038, arris=0.0, texels=66, warp=lambda co: co - np.array((5.80, 3.93, 0)), paint=lambda co, n: cab_paint(co, n))
part("CabBright", steel(paint="#A09B8C", base="#5B4438", grain=1.1), cab_bright, voxel=None, cell=0.06, texels=56, paint=lambda co, n: dict(one=0.60 + 0.42 * soft(co, 1.3, 4, 4), rust=0.4, soot=0.25))
part("CabLamps", plain("#6E726D", 0.25, 0.6), round_lamps([(11.12, s * 3.28, 3.92) for s in (-1, 1)], 0.42), voxel=None, cell=0.05, texels=60)
part("CabSeats", plain("#372E28", 0.85, 0.4), truck_seats, voxel=None, cell=0.09, texels=38, relief=lambda co, n: 0.02 * soft(co, 2.0, 4, 3))
part("TruckFrame", steel(base="#3E332C", pale="#573D2E", grain=1.1), truck_frame, voxel=None, cell=0.09, texels=30, paint=lambda co, n: dict(rust=0.5, soot=0.5))


def big_tyre(bm, cell):
    hoop(bm, [(0.96, -0.36), (1.30, -0.46), (1.66, -0.43), (1.80, -0.33), (1.82, -0.15), (1.82, 0.15), (1.80, 0.33), (1.66, 0.43), (1.30, 0.46), (0.96, 0.36)], 96 if cell else 24)


def big_rim(bm, cell):
    """A dished truck wheel: hand holes, a ring of nuts, the hub standing out."""
    lathe(bm, [(0, -0.42), (0.26, -0.42), (0.30, -0.18), (0.62, -0.10), (0.80, 0.05), (0.92, -0.30), (1.00, -0.38), (1.02, 0.36), (0, 0.36)], 48 if cell else 18)
    for t in np.linspace(0, math.tau, 8, endpoint=False):
        lathe(bm, [(0, -0.26), (0.055, -0.26), (0.055, -0.05), (0, -0.05)], 6, (0.46 * math.cos(t), 0.46 * math.sin(t), 0))


def lugs(co, n):
    """A field tyre's blocks: deep bars across the tread."""
    r, t = np.hypot(co[:, 0], co[:, 1]), np.arctan2(co[:, 1], co[:, 0])
    return -0.07 * (r > 1.62) * (np.abs((t * 30 / math.tau + 0.8 * np.abs(co[:, 2])) % 1 - 0.5) > 0.33) - 0.03 * (r > 1.7) * (np.abs(co[:, 2]) < 0.04)


FLAT = lambda co: np.stack([co[:, 0] * (1 + 0.12 * step(-1.0, -1.75, co[:, 1])), np.where(co[:, 1] < -1.36, -1.36 + (co[:, 1] + 1.36) * 0.2, co[:, 1]), co[:, 2] * (1 + 0.3 * step(-0.9, -1.6, co[:, 1]))], axis=1)  # noqa: E731
part("BigTyre", plain("#2A2826", 0.88, 0.32), big_tyre, voxel=None, cell=0.06, texels=56, warp=FLAT, relief=lugs)
part("BigTyreRound", plain("#2A2826", 0.88, 0.32), big_tyre, voxel=None, cell=0.06, texels=50, relief=lugs)
part("BigRim", steel(paint="#5E6869", base="#553628", grain=1.2), big_rim, voxel=None, cell=0.05, texels=56, paint=lambda co, n: dict(one=0.42 + 0.4 * soft(co, 1.4, 4, 4), rust=0.5))

# --- What holds the Lada up -----------------------------------------------------------------------------------------------


def jack(bm, cell):
    """A screw jack of the kind every boot held: four arms in a diamond, a long screw through its two corners."""
    top, wide = 0.98, 0.72
    for s in (-1, 1):
        for z0, z1, x0, x1 in ((0.12, top / 2, 0.08, wide), (top / 2, top - 0.06, wide, 0.08)):
            for y in (-0.10, 0.10):
                tube(bm, [(s * x0, y, z0), (s * x1, y, z1)], 0.055, 6 if cell else 4)
        lathe(bm, [(0, -0.14), (0.09, -0.14), (0.09, 0.14), (0, 0.14)], 10 if cell else 6, (s * wide, 0, top / 2))
    tube(bm, [(-0.95, 0, top / 2), (1.75, 0, top / 2)], 0.04, 8 if cell else 5)
    tube(bm, [(1.75, 0, top / 2), (1.75, 0.34, top / 2 + 0.1), (2.05, 0.34, top / 2 + 0.1)], 0.035, 6 if cell else 4)
    box(bm, (-0.34, -0.26, 0), (0.34, 0.26, 0.12), 0.0, cell)
    box(bm, (-0.22, -0.18, top - 0.08), (0.22, 0.18, top), 0.0, cell)


part("Jack", steel(paint="#6A4A3C", base="#4A2F24", grain=1.8), jack, voxel=None, cell=0.03, texels=110, paint=lambda co, n: dict(one=0.4 + 0.5 * soft(co, 2.2, 4, 4), rust=0.5, soot=0.4))
part("JackBlock", timber(tint="#6F6557", dark="#332C25"), lambda bm, cell: box(bm, (-0.95, -0.42, 0), (0.95, 0.42, 0.30), 0.0, cell, "x"), voxel=None, cell=0.05, real=160, texels=80, relief=wood_relief(760, 0.02), paint=lambda co, n: dict(damp=0.4, soot=0.35))
part("Spanner", steel(base="#4A3A30", pale="#64493A", grain=1.8), lambda bm, cell: (tube(bm, [(-0.85, 0, 0.06), (0.55, 0, 0.06), (0.72, 0, 0.1), (0.75, 0, 0.42)], 0.05, 8 if cell else 5), lathe(bm, [(0, 0.38), (0.10, 0.38), (0.10, 0.58), (0, 0.58)], 6, (0.75, 0, 0))), voxel=None, cell=0.03, texels=110, paint=lambda co, n: dict(rust=0.5))
part("CarTyre", plain("#2A2826", 0.88, 0.32), tyre, voxel=None, cell=0.05, texels=60, warp=SAG, relief=lambda co, n: -0.03 * (np.hypot(co[:, 0], co[:, 1]) > 1.0) * (np.abs((np.arctan2(co[:, 1], co[:, 0]) * 9) % 1 - 0.5) > 0.36))
part("CarRim", steel(paint="#7C7A72", grain=1.3), rim, voxel=None, cell=0.05, texels=60, paint=lambda co, n: dict(one=0.42 + 0.4 * soft(co, 1.6, 4, 4), rust=0.5))

# --- Put together ------------------------------------------------------------------------------------------------------------


def grown(at, by):
    at = np.array(at)
    return lambda co: at + (co - at) * by


def cars(atlas):
    low = -0.27
    k = L.Piece("Wreck_Uaz_01", atlas)
    for name in ("VanBody", "VanBright", "VanUnder", "VanLamps", "VanTails", "VanSeats"):
        k.add(name, (0, 0, low))
    k.add("VanDoor", (-7.62, -2.90, low), (0, 0, -104))
    for x in VAN_AXLES:
        for s in (-1, 1):
            at = (x, s * 2.78, 1.07)
            k.add("CarTyre", at, (90, 0, 0 if s < 0 else 180), bend=grown(at, 1.32)).add("CarRim", at, (90, 0, 180 if s < 0 else 0), bend=grown(at, 1.32))
    yield k
    low = -0.24
    k = L.Piece("Wreck_Moskvich_01", atlas)
    for name in ("MosBody", "MosBright", "MosLamps", "MosTails", "MosFlash", "MosSeats"):
        k.add(name, (0, 0, low))
    k.add("MosLid", (-3.80, 0, 3.58 + low), (0, 56, 0))
    for x in MOS_AXLES:
        for s in (-1, 1):
            k.add("CarTyre", (x, s * 2.24, 0.82), (90, 0, 0 if s < 0 else 180)).add("CarRim", (x, s * 2.24, 0.82), (90, 0, 180 if s < 0 else 0))
    yield k
    # under the sill, where the Lada's wheel was taken off
    k = L.Piece("Wreck_Jack_01", atlas).add("JackBlock", (0, 0, 0), (0, 0, 7)).add("JackBlock", (0.05, 0.02, 0.30), (0, 0, -5))
    yield k.add("Jack", (2.6, 0.9, 0), (0, 0, 24)).add("Spanner", (1.2, 2.3, 0), (0, 0, -38))


def truck(atlas):
    low = -0.32
    k = L.Piece("Wreck_Truck_01", atlas)
    for name in ("CabBody", "CabBright", "CabLamps", "CabSeats", "TruckFrame"):
        k.add(name, (0, 0, low))
    k.add("CabDoor", (5.80, 3.93, low), (0, 0, -58))
    for s in (-1, 1):
        k.add("BigTyre", (ZIL_AXLES[0], s * 3.2, 1.62), (90, 0, 0 if s < 0 else 180)).add("BigRim", (ZIL_AXLES[0], s * 3.2, 1.62), (90, 0, 180 if s < 0 else 0))
        for y in (3.62, 2.62):
            k.add("BigTyre", (ZIL_AXLES[1], s * y, 1.62), (90, 0, 0 if s < 0 else 180))
        k.add("BigRim", (ZIL_AXLES[1], s * 3.55, 1.62), (90, 0, 180 if s < 0 else 0))
    k.add("BigTyreRound", (-9.6, 0, 2.3 + low), (0, 0, 0))
    yield k
    k = L.Piece("Wreck_TruckBed_01", atlas)  # a mesh of its own: one can only hold so much
    deck, mid = 4.62 + low, 1.75 - RAIL / 2
    for x in (0.9, -1.7, -4.3, -6.9, -9.5, -11.4):
        k.add("BedBearer", (x, 0, 3.56 + low))
    for i in range(8):
        if i != 5:  # one board went for a stove
            k.add("BedPlank", (mid, -3.6 + 1.03 * i, deck), (0, 0, 0.25 * (i % 3 - 1)))
    iron = lambda name, at, turn: k.add(name, at, turn).add(name + "Iron", at, turn)  # noqa: E731
    iron("BedLong", (mid, -4.15, deck + 0.05), (0, 0, 0))
    iron("BedLong", (mid, 4.15, deck + 0.05), (0, 0, 180))
    iron("BedEnd", (1.78, 0, deck + 0.05), (0, 0, 90))
    iron("BedEnd", (mid - RAIL / 2 - 0.1, 0, deck - 0.05), (0, -172, 90))  # the tail is down
    yield k


CARS = ["VanBody", "VanDoor", "VanBright", "VanUnder", "VanLamps", "VanTails", "VanSeats", "MosBody", "MosLid", "MosBright", "MosLamps", "MosTails", "MosFlash", "MosSeats", "CarTyre", "CarRim", "Jack", "JackBlock", "Spanner"]
TRUCK = ["CabBody", "CabDoor", "CabBright", "CabLamps", "CabSeats", "TruckFrame", "BedLong", "BedLongIron", "BedEnd", "BedEndIron", "BedPlank", "BedBearer", "BigTyre", "BigTyreRound", "BigRim"]
group("Wreck_Cars", CARS, cars, 0.62)  # tail lamps are red; the Moskvich is a faded burgundy
group("Wreck_Truck", TRUCK, truck)

SCENES["wreck_van"] = ([("Wreck_Cars", "Wreck_Uaz_01", (0, 0, 0), 0)], (17, -15, 7), (0.5, 0, 3.4), 38)
SCENES["wreck_van_back"] = ([("Wreck_Cars", "Wreck_Uaz_01", (0, 0, 0), 0)], (-17, -14, 7), (-1, 0, 3.4), 38)
SCENES["wreck_mos"] = ([("Wreck_Cars", "Wreck_Moskvich_01", (0, 0, 0), 0), ("Wreck_Cars", "Wreck_Jack_01", (2, -6, 0), 0)], (15, -14, 6), (0.5, 0, 2), 38)
SCENES["wreck_mos_back"] = ([("Wreck_Cars", "Wreck_Moskvich_01", (0, 0, 0), 0)], (-15, 13, 6.5), (-1, 0, 2), 38)
SCENES["wreck_truck"] = ([("Wreck_Truck", "Wreck_Truck_01", (0, 0, 0), 0), ("Wreck_Truck", "Wreck_TruckBed_01", (0, 0, 0), 0)], (23, 19, 9), (0.5, 0, 3.6), 36)
SCENES["wreck_truck_back"] = ([("Wreck_Truck", "Wreck_Truck_01", (0, 0, 0), 0), ("Wreck_Truck", "Wreck_TruckBed_01", (0, 0, 0), 0)], (-23, -18, 10), (-1, 0, 3.6), 36)
SCENES["wreck_jack"] = ([("Yard_Steel", "Wreck_Lada_01", (0, 0, 0), 0), ("Wreck_Cars", "Wreck_Jack_01", (4.3, 2.1, 0), 0)], (13, 11, 3.5), (3.6, 1.5, 1.2), 45)

if __name__ == "__main__":
    main()
