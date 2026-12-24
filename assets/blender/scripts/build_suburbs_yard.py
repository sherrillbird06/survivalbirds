"""What stands round the Suburbs' log houses (O1), sculpted the way build_halt.py does it.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_yard.py -- parts | pieces | look <group>

Sizes: SHEET: YARD SET AND YELLOW GAS PIPE, SHEET: VAZ-2101 (1 stud = 0.28 m). Looks: docs/references/zones/suburbs
  gas_yalutorovsk: thin yellow pipe on posts just above the windows, grey plank fence, plank yard gate
  gas_limannoe: the upside-down U over a gateway; gas_parkovoe8: red-brown posts
  vaz2101_side, vaz2101_front: outline and face; lada_wreck: glass gone, a door hanging open, sunk on its rims
Fences run along x and are seen from -y. The car's nose points to +x, its wheels stand on z = 0.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
from build_halt import bolts, concrete, edge_of, part, plain, plank, runs, several, splits, steel, timber, wood_paint, wood_relief
from part_lib import box, extrude, lathe, step, tube, wander
from suburbs_lib import SCENES, H, L, cut, group, main, soft, solid, stretched, upright, widths


def foot(co, reach=0.9):
    return np.exp(-np.clip(co[:, 2], 0, None) / reach)


# --- Boards that stand ---------------------------------------------------------------------------------------


def standing(total, tall, mean, seed, gap=0.10, thick=0.12, lost=(), short=(), lean=0.03, top=None, uneven=0.12):
    """Upright boards side by side, y from 0 back; lost and short name boards by number. top(x) overrides `tall`."""
    wide = widths(total, mean, seed)

    def base(bm, cell=None):
        rng, wear = np.random.default_rng(seed), np.random.default_rng(seed + 9000)
        x = -total / 2
        for i, w in enumerate(wide):
            a, b = x + gap / 2, x + w - gap / 2
            x += w
            j = rng.uniform(-1, 1, 5)
            if i in lost:
                continue
            h0, h1 = (tall, tall) if top is None else (top(a), top(b))
            h0, h1 = h0 + uneven * j[0], h1 + uneven * j[0] + 0.05 * j[1]
            if i in short:
                h0, h1 = h0 * 0.52, h1 * 0.43
            s = lean * j[2]
            y = 0.035 * j[3]
            # the saw left the top straight; weather opened it along the grain, and a board that broke has a torn end
            torn = 0.30 if i in short else 0.035
            ends = [(b + s, h1)]
            for t in (0.30, 0.55, 0.78) if i in short else (0.6,):
                ends.append((b + (a - b) * t + s, h1 + (h0 - h1) * t + torn * wear.uniform(-1, 1)))
            if wear.random() < 0.38:
                t, deep, half = wear.uniform(0.3, 0.7), wear.uniform(0.35, 1.3), 0.022
                x0, h = b + (a - b) * t + s, h1 + (h0 - h1) * t
                ends = [p for p in ends if abs(p[0] - x0) > 0.07]
                k = sum(p[0] > x0 for p in ends)
                ends[k:k] = [(x0 + half, h), (x0 + 0.01, h - deep), (x0 - half, h)]
            extrude(bm, [(a, 0.04 * j[4]), (b, 0.04 * j[4]), *ends, (a + s, h0)], y, y + thick, "y", cell)

    return base


def stand_relief(seed, amount=0.018, sawn=False):
    """Grain standing up along the wood; `sawn` boards have it on their faces only, so their edges stay straight."""
    grain = lambda co: amount * (L.E.fractal(co + seed * 3.1, (9, 9, 0.5), 4) + 0.6 * L.E.fractal(co + seed, (3.5, 3.5, 0.25), 3))  # noqa: E731
    return lambda co, n: grain(co) * (np.abs(n[:, 2]) < 0.6) * (step(0.80, 0.98, np.abs(n[:, 1])) if sawn else 1)


def grey_wood(seed, paint=0.0):
    def marks(co, n):
        streak = step(0.0, 0.5, L.E.fractal(co + seed, (1.8, 1.8, 0.14), 4))
        return dict(one=(paint + 0.42 * soft(co, 0.9, seed, 4) - 0.6 * foot(co, 0.6)) * (paint > 0), damp=np.clip(0.35 * streak + 0.9 * foot(co, 0.7), 0, 1), soot=0.25 * streak, broken=0.5 * (n[:, 2] > 0.7))

    return marks


GREY = dict(tint="#7A7164", dark="#40392F")
mossy = lambda co, n: 0.55 * foot(co, 0.5) + 0.3 * (n[:, 2] > 0.6)  # noqa: E731
for i, (lost, short) in enumerate((((), ()), ((9,), (4,)), ((3, 4), (12,)), ((), (2, 7)), ((13,), ()), ((6, 7, 8), (5, 9)))):
    part(f"FenceBoards{i + 1}", upright(**GREY), standing(9.0, 5.1, 0.56, 301 + i, lost=lost, short=short), voxel=0.025, arris=0.018, crisp=True, real=1900, texels=76, relief=stand_relief(301 + i, sawn=True), paint=grey_wood(301 + i), moss=mossy)
part("FenceRail9", timber(**GREY), plank(9.2, 0.34, 0.24), tris=60, voxel=0.035, arris=0.03, real=160, texels=48, relief=wood_relief(311, 0.018), paint=wood_paint(9.2, 0, 0.3))
part("FenceStake", upright(**GREY), lambda bm: tube(bm, [(0, 0, -0.8), (0.02, 0, 2.6), (0, 0, 5.5)], [0.27, 0.25, 0.22], 9), tris=70, voxel=0.04, arris=0.02, real=160, texels=56, relief=stand_relief(312, 0.03), paint=grey_wood(312), moss=mossy)
GATE = lambda side: standing(4.9, 6.2, 0.62, 320 + side, gap=0.075, uneven=0.03)  # noqa: E731
for side in (0, 1):
    part(f"GateBoards{side + 1}", upright(paint="#5E6E63", **GREY), several(GATE(side), lambda bm, cell: (box(bm, (-2.4, 0.11, 1.1), (2.4, 0.30, 1.5), 0.0, cell), box(bm, (-2.4, 0.11, 4.9), (2.4, 0.30, 5.3), 0.0, cell))), voxel=0.025, arris=0.018, crisp=True, real=1100, texels=72, relief=stand_relief(320 + side, 0.012, sawn=True), paint=grey_wood(320 + side, 0.50), moss=mossy)
part("Wicket", upright(paint="#5E6E63", **GREY), several(standing(3.2, 5.9, 0.62, 325, gap=0.075, uneven=0.02), lambda bm, cell: (box(bm, (-1.5, 0.11, 1.1), (1.5, 0.28, 1.45), 0.0, cell), box(bm, (-1.5, 0.11, 4.6), (1.5, 0.28, 4.95), 0.0, cell))), voxel=0.025, arris=0.018, crisp=True, real=800, texels=80, relief=stand_relief(325, 0.012, sawn=True), paint=grey_wood(325, 0.52), moss=mossy,
     extras=[(lambda bm, cell: (box(bm, (1.0, -0.06, 2.9), (1.25, 0.0, 3.5), 0.0, cell), tube(bm, [(1.12, -0.05, 3.4), (1.12, -0.22, 3.35), (1.12, -0.22, 3.05), (1.12, -0.05, 3.0)], 0.035, 5)), H.RUST)])
part("GatePostWood", upright(**GREY), lambda bm: box(bm, (-0.36, -0.36, -0.8), (0.36, 0.36, 7.1), 0.06, axis="z"), tris=110, voxel=0.045, arris=0.05, real=260, texels=64, relief=stand_relief(330, 0.03), paint=grey_wood(330), moss=mossy, grooves=[(wander((0.1, -0.36, 7.0), (-0.05, -0.36, 3.0), 3, 0.04), 0.03, 0.12)])

# --- The gas pipe: real yellow, dirtied, rust where it is held ------------------------------------------------------

PIPE_R, PIPE_Z = 0.125, 8.2
YELLOW = steel(paint="#B98C16", base="#6B4A33", grain=0.9)


def bent(points, r=0.55):
    """The path with each corner turned on a radius, as a pipe bender leaves it."""
    pts = [np.asarray(p, float) for p in points]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        if np.dot(u, v) < -0.99:
            out.append(b)
            continue
        p, q = b + u * r, b + v * r
        out += [(1 - s) ** 2 * p + 2 * s * (1 - s) * b + s * s * q for s in (0, 0.25, 0.5, 0.75, 1)]
    return [*out, pts[-1]]



def pipe(points):
    return lambda bm, cell: tube(bm, bent(points), PIPE_R, 20 if cell else 8)


def pipe_paint(joints=()):
    def paint(co, n):
        rust = np.zeros(len(co))
        for p in joints:
            rust = np.maximum(rust, np.exp(-((np.linalg.norm(co - np.asarray(p), axis=1) / 0.34) ** 2)))
        return dict(one=0.80 + 0.36 * soft(co, 1.1, 5, 4) - 0.75 * rust, rust=np.clip(0.9 * rust, 0, 1), soot=np.clip(0.08 + 0.6 * np.clip(n[:, 2], 0, 1), 0, 1), damp=0.1 * (n[:, 2] < -0.5))

    return paint


def collars(places, axis):
    """Welds and straps, a little proud of the pipe."""

    def base(bm, cell):
        d = np.eye(3)["xyz".index(axis)] * 0.07
        for p in places:
            tube(bm, [np.asarray(p) - d, np.asarray(p) + d], PIPE_R + 0.045, 18 if cell else 8)

    return base


part("PipeRun", YELLOW, pipe([(-6, 0, 0), (-2, 0, 0.02), (2, 0, -0.03), (6, 0, 0)]), voxel=None, cell=0.05, real=900, texels=110, paint=pipe_paint([(-5.9, 0, 0), (0, 0, 0), (5.9, 0, 0)]), extras=[(collars([(-5.93, 0, 0), (0, 0, 0)], "x"), H.RUST)])
part("PipeRise", YELLOW, pipe([(-9, 0, 0), (-8, 0, 0), (-8, 0, 7.2), (0, 0, 7.15), (8, 0, 7.2), (8, 0, 0), (9, 0, 0)]), voxel=None, cell=0.05, real=2000, texels=96, paint=pipe_paint([(-8, 0, 0.6), (8, 0, 0.6), (-8, 0, 6.6), (8, 0, 6.6), (0, 0, 7.15)]), extras=[(collars([(-8, 0, 1.2), (8, 0, 1.2)], "z"), H.RUST)])
part("PipeDrop", YELLOW, several(pipe([(0, 0, 8.2), (0, 0, 4.9)]), pipe([(0, 0, 3.1), (0, 0, 2.3), (0, 1.3, 2.3), (0, 1.3, 7.4), (0, 2.1, 7.4)])), voxel=None, cell=0.05, real=1300, texels=110, paint=pipe_paint([(0, 0, 4.95), (0, 0, 3.0), (0, 1.3, 6.8)]), extras=[(collars([(0, 0, 7.9), (0, 0, 5.05)], "z"), H.RUST)])
part("PipePost", steel(paint="#6A3B2E", grain=1.2), lambda bm, cell: (tube(bm, [(0, 0, -0.8), (0, 0, 4), (0, 0, 8.0)], 0.19, 18 if cell else 8), box(bm, (-0.3, -0.22, 7.98), (0.3, 0.22, 8.06), 0.0, cell)), voxel=None, cell=0.06, real=420, texels=80, paint=lambda co, n: dict(one=0.66 + 0.4 * soft(co, 1.0, 6, 4) - 0.7 * foot(co, 0.6), rust=np.clip(0.8 * foot(co, 0.6) + 0.6 * step(7.4, 8.0, co[:, 2]), 0, 1), soot=0.2))
part("GasBox", steel(paint="#B98C16", base="#6B4A33", grain=1.0), lambda bm, cell: (box(bm, (-0.8, -0.42, 3.0), (0.8, 0.42, 4.95), 0.0, cell, "z"), box(bm, (-0.72, -0.47, 3.1), (0.72, -0.42, 4.85), 0.0, cell, "z"), box(bm, (-0.88, -0.52, 4.95), (0.88, 0.48, 5.03), 0.0, cell), [tube(bm, [(x, 0.2, -0.5), (x, 0.2, 3.0)], 0.06, 10 if cell else 5) for x in (-0.65, 0.65)]), voxel=None, cell=0.05, real=900, texels=112,
     paint=lambda co, n: dict(one=0.66 + 0.4 * soft(co, 1.4, 8, 4) - 0.5 * step(3.4, 3.0, co[:, 2]), rust=np.clip(0.5 * runs(co, n) + 0.7 * step(3.5, 3.0, co[:, 2]), 0, 1), soot=0.25 + 0.4 * (n[:, 2] > 0.6)))

# --- Shed, firewood, bench ---------------------------------------------------------------------------------------------

part("ShedFront", upright(**GREY), standing(7.6, 8.4, 0.72, 341, gap=0.10, lost=(6,)), voxel=0.025, arris=0.018, crisp=True, real=1500, texels=60, relief=stand_relief(341, sawn=True), paint=grey_wood(341), moss=mossy)
part("ShedBack", upright(**GREY), standing(12.0, 6.9, 0.74, 342, gap=0.10, lost=(8,), short=(3,)), voxel=0.025, arris=0.018, crisp=True, real=1700, texels=48, relief=stand_relief(342, sawn=True), paint=grey_wood(342), moss=mossy)
part("ShedSide", upright(**GREY), standing(9.0, 0, 0.72, 343, gap=0.10, top=lambda x: 7.65 - x * 1.5 / 9.0, uneven=0.04), voxel=0.025, arris=0.018, crisp=True, real=1300, texels=52, relief=stand_relief(343, sawn=True), paint=grey_wood(343), moss=mossy)
part("ShedDoor", upright(**GREY), several(standing(3.9, 7.2, 0.78, 344, gap=0.075, uneven=0.02), lambda bm, cell: [box(bm, (-1.8, -0.12, z), (1.8, 0.0, z + 0.45), 0.0, cell) for z in (1.0, 5.6)]), voxel=0.025, arris=0.018, crisp=True, real=900, texels=64, relief=stand_relief(344, sawn=True), paint=grey_wood(344), moss=mossy)


def felt(bm, cell):
    """Tarred felt over boards, its edges curled and nailed under laths."""
    nx, ny = (9, 5) if cell is None else (170, 130)
    w, d = 6.9, 5.4
    tops = []
    for k in (0, 1):
        tops.append([[bm.verts.new((x, y, 0.05 * math.sin(x * 1.3 + 1) * math.cos(y * 0.9) - 0.16 * max(0, abs(y) - 4.9) - 0.22 * k)) for x in np.linspace(-w, w, nx)] for y in np.linspace(-d, d, ny)])
    top, low = tops
    for a, b in zip(top, top[1:]):
        for i in range(nx - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    for a, b in zip(low, low[1:]):
        for i in range(nx - 1):
            bm.faces.new((b[i], b[i + 1], a[i + 1], a[i]))
    rim = lambda g: [*g[0], *[r[-1] for r in g[1:]], *g[-1][-2::-1], *[r[0] for r in g[-2:0:-1]]]  # noqa: E731
    t, u = rim(top), rim(low)
    for i in range(len(t)):
        j = (i + 1) % len(t)
        bm.faces.new((t[j], t[i], u[i], u[j]))
    for y in (-3.4, 0.1, 3.5):
        box(bm, (-w, y - 0.12, 0.02), (w, y + 0.12, 0.13), 0.0, cell)


part("ShedRoof", concrete(tint="#48453F", dark="#2B2926", one="#6B655A", lumps=1.2), felt, voxel=None, cell=0.09, real=1100, texels=52, hidden={4: 0.4}, relief=lambda co, n: 0.02 * soft(co, 1.2, 4, 4), paint=lambda co, n: dict(one=0.25 + 0.5 * soft(co, 0.6, 5, 4), damp=0.3), moss=lambda co, n: (n[:, 2] > 0.4) * (0.30 + 0.7 * soft(co, 0.45, 8, 4)))


def stack(wide, tall, seed):
    """Split logs, ends out, laid the way they fall together; none the same cut."""
    rng = np.random.default_rng(seed)
    logs = []
    z = 0.24
    row = 0
    while z < tall:
        x = -wide / 2 + 0.25 + 0.2 * (row % 2)
        while x < wide / 2 - 0.2:
            r = rng.uniform(0.21, 0.31)
            if z < tall - 0.9 * (0.5 + 0.5 * math.sin(x * 0.9 + seed)):
                logs.append((x, z + rng.uniform(-0.03, 0.03), r, rng.uniform(-0.13, 0.13), rng.integers(0, 4), rng.uniform(0, math.tau)))
            x += r * 1.75
        z += 0.43
        row += 1

    def base(bm, cell):
        for x, z, r, y, cut, turn in logs:
            n = (3 if cut else 6) if cell is None else (12 if cut else 24)
            if cut:  # a quarter or a half: two sawn faces and the bark's curve
                span = math.pi / 2 if cut < 3 else math.pi
                ring = [(0, 0)] + [(1.5 * r * math.cos(turn + span * t), 1.5 * r * math.sin(turn + span * t)) for t in np.linspace(0, 1, n)]
                cx, cz = np.mean(ring, axis=0)
                ring = [(p - cx, q - cz) for p, q in ring]
            else:
                ring = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]
            extrude(bm, [(x + p, z + q) for p, q in ring], y - 0.8, y + 0.8, "y", None if cell is None else 0.1)

    return base


part("WoodStack", timber(tint="#857660", dark="#3E352B"), stack(7.2, 4.3, 5), voxel=None, cell=0.1, real=5200, texels=60, hidden={3: 0.4, 4: 0.1}, relief=lambda co, n: 0.02 * soft(co, 5, 4, 3), paint=lambda co, n: dict(broken=0.9 * (np.abs(n[:, 1]) > 0.7), damp=np.clip(0.8 * foot(co, 0.7) + 0.3 * soft(co, 0.5, 4, 3), 0, 1), soot=0.35 * (np.abs(n[:, 1]) < 0.5)), moss=lambda co, n: 0.55 * foot(co, 0.6) + 0.35 * (n[:, 2] > 0.6))
part("BenchSeat", timber(paint="#5E6E63", **GREY), plank(6.4, 1.25, 0.2), tris=140, voxel=0.03, arris=0.04, real=420, texels=96, relief=wood_relief(351, 0.02), grooves=splits(6.4, 0.5, 0.1, 351), paint=wood_paint(6.4, 0.42, 0.2, [(-2.4, 0.2), (2.4, -0.2)]))
part("BenchStump", upright(**GREY), lambda bm: lathe(bm, [(0, -0.4), (0.44, -0.4), (0.42, 0.4), (0.40, 1.42), (0, 1.42)], 14), tris=120, voxel=0.04, arris=0.03, real=320, texels=72, relief=stand_relief(352, 0.04), paint=grey_wood(352), moss=mossy)

# --- The car -----------------------------------------------------------------------------------------------------------------

AXLES = (4.55, -4.10)
SIDE = [(7.02, 1.15), (7.10, 1.9), (7.02, 2.92), (6.75, 3.04), (3.15, 3.32), (1.72, 4.72), (1.25, 4.90), (-0.4, 5.0), (-2.2, 4.93), (-2.85, 4.72), (-4.15, 3.34), (-6.75, 3.12), (-6.98, 2.98), (-7.0, 1.9), (-6.9, 1.2), (-5.6, 0.86), (5.9, 0.86)]
FACE = [(-2.52, 0.8), (2.52, 0.8), (2.74, 1.35), (2.86, 2.05), (2.84, 2.75), (2.72, 3.22), (2.18, 4.62), (1.86, 4.90), (0.9, 5.02), (-0.9, 5.02), (-1.86, 4.90), (-2.18, 4.62), (-2.72, 3.22), (-2.84, 2.75), (-2.86, 2.05), (-2.74, 1.35)]
PLAN = [(7.12, -2.1), (7.12, 2.1), (6.85, 2.62), (5.6, 2.86), (0, 2.88), (-5.6, 2.84), (-6.8, 2.58), (-7.02, 2.1), (-7.02, -2.1), (-6.8, -2.58), (-5.6, -2.84), (0, -2.88), (5.6, -2.86), (6.85, -2.62)]
DOOR = [(2.72, 0.98), (2.78, 3.2), (1.52, 4.70), (-0.42, 4.78), (-0.42, 0.98)]


def shrunk(outline, by):
    pts = np.asarray(outline, float)
    c = (pts.max(axis=0) + pts.min(axis=0)) / 2
    half = (pts.max(axis=0) - pts.min(axis=0)) / 2
    return [tuple(c + (p - c) * (half - by) / half) for p in pts]


def hull(by=0.0):
    obj = solid("Hull", lambda bm: extrude(bm, shrunk(SIDE, by), -3.2, 3.2, "y"))
    cut(obj, lambda bm: extrude(bm, shrunk(FACE, by), -8, 8, "x"), "INTERSECT")
    cut(obj, lambda bm: extrude(bm, shrunk(PLAN, by), 0, 6, "z"), "INTERSECT")
    return obj


def shell():
    """Pressed steel all round, hollow where people sat, open where the glass was."""
    obj = hull()
    room = hull(0.15)
    cut(room, lambda bm: box(bm, (-4.35, -4, 1.15), (3.0, 4, 6)), "INTERSECT")
    m = obj.modifiers.new("Room", "BOOLEAN")
    m.object, m.operation, m.solver = room, "DIFFERENCE", "EXACT"
    obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear()
    bpy.data.objects.remove(room)
    cut(obj, lambda bm: extrude(bm, [(2.18, 3.36), (1.30, 4.60), (-0.24, 4.68), (-0.24, 3.36)], -4, 4, "y"))
    cut(obj, lambda bm: extrude(bm, [(-0.60, 3.36), (-0.60, 4.68), (-2.15, 4.62), (-2.60, 4.40), (-3.25, 3.75), (-3.25, 3.36)], -4, 4, "y"))
    cut(obj, lambda bm: extrude(bm, [(-2.26, 3.46), (2.26, 3.46), (1.82, 4.62), (-1.82, 4.62)], 0.9, 4.5, "x"))
    cut(obj, lambda bm: extrude(bm, [(-2.16, 3.52), (2.16, 3.52), (1.80, 4.58), (-1.80, 4.58)], -5.0, -2.3, "x"))
    for x in AXLES:
        for y in (-1, 1):
            a, b = sorted((y * 1.75, y * 3.3))
            cut(obj, lambda bm, x=x, a=a, b=b: extrude(bm, [(x + 1.30 * math.cos(t), 1.12 + 1.24 * math.sin(t)) for t in np.linspace(0, math.tau, 28, endpoint=False)], a, b, "y"))
    for y in (-1, 1):  # lamp bowls, and the grille's recess between them
        cut(obj, lambda bm, y=y: tube(bm, [(6.85, y * 2.08, 2.36), (7.4, y * 2.08, 2.36)], 0.40, 24))
    cut(obj, lambda bm: box(bm, (6.92, -1.6, 1.98), (7.4, 1.6, 2.74)))
    return obj


def into(bm, obj):
    bm.from_mesh(obj.data)
    bpy.data.objects.remove(obj)


def body(bm):
    obj = shell()
    cut(obj, lambda b: extrude(b, DOOR, -4, -2.0, "y"))  # the near front door is off its latch
    into(bm, obj)


def driver_door(bm):
    obj = shell()
    cut(obj, lambda b: extrude(b, shrunk(DOOR, 0.05), -4, -2.0, "y"), "INTERSECT")
    into(bm, obj)


side_y = lambda z: float(np.interp(z, [0.8, 1.35, 2.05, 2.75, 3.22, 4.62], [2.52, 2.74, 2.86, 2.84, 2.72, 2.18]))  # noqa: E731


def seam(points):
    """A shut line on both flanks."""
    fine = L.refine(points, 0.25)[: -1] if len(points) > 2 else points
    return [[(float(x), s * side_y(z), float(z)) for x, z in fine] for s in (-1, 1)]


SEAMS = [([*map(tuple, p)], 0.022, 0.05) for line in ([(2.72, 0.98), (2.78, 2.0), (2.78, 3.2)], [(-0.42, 0.98), (-0.42, 2.0), (-0.42, 3.25)], [(-3.0, 2.3), (-3.35, 2.9), (-3.4, 3.3)], [(2.7, 0.98), (0.5, 0.98), (-2.8, 0.98)]) for p in seam(line)]
SEAMS += [([(6.8, s * 2.35, 3.03), (5, s * 2.4, 3.18), (3.3, s * 2.4, 3.31)], 0.022, 0.05) for s in (-1, 1)] + [([(-4.4, s * 2.3, 3.32), (-6.7, s * 2.3, 3.13)], 0.022, 0.05) for s in (-1, 1)] + [([(-6.72, -2.3, 3.13), (-6.72, 2.3, 3.13)], 0.022, 0.05)]


def dented(co):
    y = 0.10 * np.exp(-(((co[:, 0] - 5.9) / 0.9) ** 2) - ((co[:, 2] - 2.3) / 0.8) ** 2) * (co[:, 1] > 1.8)
    z = 0.13 * np.exp(-(((co[:, 0] + 0.6) / 1.5) ** 2) - ((co[:, 1] - 0.4) / 1.2) ** 2) * (co[:, 2] > 4.5) + 0.06 * np.exp(-(((co[:, 0] - 5.0) / 1.2) ** 2) - ((co[:, 1] + 0.6) / 1.0) ** 2) * (co[:, 2] > 2.8)
    return co - np.stack([0 * y, y, z], axis=1)


def car_paint(co, n):
    x, y, z = co.T
    arch = np.max([np.exp(-(((np.hypot(x - a, z - 1.12) - 1.36) / 0.22) ** 2)) for a in AXLES], axis=0)
    low = step(1.55, 0.95, z)
    inside = (np.abs(y) < 2.35) & (z > 1.0) & (z < 4.75) & (x < 3.0) & (x > -4.4)
    flat = np.clip(n[:, 2], 0, 1)
    hold = 0.80 + 0.36 * soft(co, 0.55, 5, 4) - 0.75 * arch * (0.6 + 0.6 * soft(co, 1.3, 8, 3)) - 0.65 * low - 0.28 * flat * step(0.1, 0.5, soft(co, 0.9, 3, 4))
    return dict(one=hold, rust=np.clip(0.55 * arch + 0.55 * low + 0.25 * runs(co, n), 0, 1), soot=np.clip(0.22 + 0.45 * flat + 0.4 * inside, 0, 1), damp=0.5 * low)


CAR = steel(paint="#A79C85", base="#5E3C2A", grain=1.0)


def fittings(bm, cell):
    """Bumpers with their fangs, the grille's bars, lamp rims, wipers and the wheel to steer by."""
    n = 14 if cell else 6
    for x, s in ((7.28, 1), (-7.2, -1)):
        tube(bm, [(x - 0.75 * s, -2.93, 1.62), (x - 0.35 * s, -2.86, 1.62), (x - 0.12 * s, -2.55, 1.62), (x, -1.6, 1.62), (x, 1.6, 1.62), (x - 0.12 * s, 2.55, 1.62), (x - 0.35 * s, 2.86, 1.62), (x - 0.75 * s, 2.93, 1.62)], 0.15, n)
        for y in (-1.15, 1.15):
            box(bm, (x - 0.1, y - 0.11, 1.32), (x + 0.24 if s > 0 else x + 0.1, y + 0.11, 2.02), 0.0, cell, "z") if s > 0 else box(bm, (x - 0.24, y - 0.11, 1.32), (x + 0.1, y + 0.11, 2.02), 0.0, cell, "z")
    for z in np.linspace(2.04, 2.68, 8):
        box(bm, (6.98, -1.58, z - 0.018), (7.08, 1.58, z + 0.018), 0.0, cell, "y")
    for s in (-1, 1):  # the strip along the flank, the door handles, the gutters
        tube(bm, [(x, s * (side_y(2.72) + 0.02), 2.72) for x in ((6.4, 2.85) if s < 0 else (6.4, -6.5))], 0.035, 6 if cell else 4)
        if s < 0:
            tube(bm, [(x, s * (side_y(2.72) + 0.02), 2.72) for x in (-0.5, -6.5)], 0.035, 6 if cell else 4)
        for x in (-0.1, -2.6) if s > 0 else (-2.6,):
            box(bm, (x - 0.3, min(s * 2.80, s * 2.93), 2.93), (x + 0.3, max(s * 2.80, s * 2.93), 3.02), 0.0, cell)
        tube(bm, [(1.75, s * 2.10, 4.74), (0.9, s * 1.98, 4.90), (-2.3, s * 1.98, 4.88), (-3.0, s * 2.1, 4.6)], 0.035, 6 if cell else 4)
    for y in (-2.08, 2.08):
        ring = [(7.06, y + 0.42 * math.cos(t), 2.36 + 0.42 * math.sin(t)) for t in np.linspace(0, math.tau, 24 if cell else 12)]
        tube(bm, ring, 0.05, 8 if cell else 4)


def lamps(bm, cell):
    for y in (-2.08, 2.08):
        tube(bm, [(6.92, y, 2.36), (7.02, y, 2.36), (7.07, y, 2.36)], [0.38, 0.36, 0.2], 24 if cell else 12)


def seats(bm, cell):
    for y in (-1.2, 1.2):
        box(bm, (-0.7, y - 0.95, 1.2), (1.05, y + 0.95, 1.95), 0.0, cell, "y")
        extrude(bm, [(-0.7, 1.7), (-0.25, 1.7), (-0.75, 3.55), (-1.1, 3.5)], y - 0.92, y + 0.92, "y", cell)
    box(bm, (-3.5, -2.2, 1.2), (-2.0, 2.2, 2.0), 0.0, cell, "y")
    extrude(bm, [(-3.7, 1.7), (-3.2, 1.7), (-3.6, 3.5), (-3.95, 3.5)], -2.2, 2.2, "y", cell)
    box(bm, (2.1, -2.3, 2.55), (2.95, 2.3, 3.2), 0.0, cell, "y")  # the dash
    ring = [(1.72 + 0.28 * math.sin(t), 1.2 + 0.68 * math.cos(t), 3.02 + 0.62 * math.sin(t)) for t in np.linspace(0, math.tau, 24 if cell else 10)]
    tube(bm, ring, 0.045, 8 if cell else 4)
    tube(bm, [(1.74, 1.2, 3.0), (2.5, 1.2, 2.7)], 0.07, 8 if cell else 5)


class Pressed(L.Part):
    """Sheet steel: the voxels' steps are eased out of it, so an edge runs clean."""

    def form(self, coat):
        obj = super().form(coat)
        m = obj.modifiers.new("Ease", "SMOOTH")
        m.factor, m.iterations = 0.5, 5
        L.apply_modifiers(obj)
        return obj


def pressed(name, *a, **k):
    H.PARTS[name] = Pressed(name, *a, **k)


pressed("CarBody", CAR, body, tris=9600, voxel=0.038, arris=0.0, texels=72, hidden={4: 0.15}, warp=dented, grooves=SEAMS, relief=lambda co, n: 0.004 * soft(co, 3, 4, 3), paint=car_paint, moss=lambda co, n: 0.30 * np.clip(n[:, 2], 0, 1) * step(0.1, 0.5, soft(co, 0.8, 12, 4)))
pressed("CarDoor", CAR, driver_door, tris=1100, voxel=0.034, arris=0.0, texels=80, warp=lambda co: co - np.array((2.74, -2.80, 0)), paint=lambda co, n: car_paint(co, n))
part("CarBright", steel(paint="#8F8C84", base="#5B4438", grain=1.25), fittings, voxel=None, cell=0.05, texels=80, paint=lambda co, n: dict(one=0.60 + 0.4 * soft(co, 1.5, 4, 4), rust=0.35, soot=0.25))
part("CarLamps", plain("#6E726D", 0.25, 0.6), lamps, voxel=None, cell=0.05, texels=72)
part("CarTails", plain("#5B2E28", 0.3, 0.5), lambda bm, cell: [box(bm, (-7.07, y - 0.52, 2.42), (-6.95, y + 0.52, 2.78), 0.0, cell) for y in (-1.95, 1.95)], voxel=None, cell=0.05, texels=72)
part("CarSeats", plain("#3A332D", 0.85, 0.85), seats, voxel=None, cell=0.07, texels=48, relief=lambda co, n: 0.02 * soft(co, 2.0, 4, 3))


def hoop(bm, shape, n):
    """A closed ring of rubber: `shape` is [(radius, z)] all the way round its section, so the rim shows through."""
    rings = [[bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for r, z in shape] for t in np.linspace(0, math.tau, n, endpoint=False)]
    for p, q in zip(rings, rings[1:] + rings[:1]):
        for k in range(len(shape)):
            m = (k + 1) % len(shape)
            bm.faces.new((p[k], q[k], q[m], p[m]))


def tyre(bm, cell):
    """Flat: the tread has spread and the rim stands on it."""
    hoop(bm, [(0.60, -0.26), (0.84, -0.33), (1.0, -0.29), (1.05, -0.2), (1.05, 0.2), (1.0, 0.29), (0.84, 0.33), (0.60, 0.26)], 72 if cell else 20)


def rim(bm, cell):
    lathe(bm, [(0, -0.12), (0.22, -0.16), (0.36, -0.10), (0.50, -0.12), (0.58, -0.24), (0.64, -0.27), (0.64, 0.24), (0, 0.24)], 40 if cell else 14)


SAG = lambda co: np.stack([co[:, 0] * (1 + 0.16 * step(-0.55, -1.0, co[:, 1])), np.where(co[:, 1] < -0.74, -0.74 + (co[:, 1] + 0.74) * 0.12, co[:, 1]), co[:, 2] * (1 + 0.35 * step(-0.45, -0.9, co[:, 1]))], axis=1)  # noqa: E731
part("Tyre", plain("#2A2826", 0.88, 0.32), tyre, voxel=None, cell=0.05, texels=72, warp=SAG, relief=lambda co, n: -0.03 * (np.hypot(co[:, 0], co[:, 1]) > 1.0) * (np.abs((np.arctan2(co[:, 1], co[:, 0]) * 9) % 1 - 0.5) > 0.36))
part("TyreRound", plain("#2A2826", 0.88, 0.32), tyre, voxel=None, cell=0.05, real=1100, texels=72, relief=lambda co, n: -0.03 * (np.hypot(co[:, 0], co[:, 1]) > 1.0) * (np.abs((np.arctan2(co[:, 1], co[:, 0]) * 9) % 1 - 0.5) > 0.36))
part("Rim", steel(paint="#7C7A72", grain=1.3), rim, voxel=None, cell=0.05, texels=72, paint=lambda co, n: dict(one=0.42 + 0.4 * soft(co, 1.6, 4, 4), rust=0.5))

# --- Put together -----------------------------------------------------------------------------------------------------------


def yard_wood(atlas):
    for i in range(6):
        k = L.Piece(f"Yard_Fence_0{i + 1}", atlas).add(f"FenceBoards{i + 1}", (0, 0, 0.12))
        k.add("FenceRail9", (0, 0.24, 1.25), (90, 0.6 * (i % 3 - 1), 0)).add("FenceRail9", (0, 0.24, 4.1), (90, -0.5 * (i % 3 - 1), 0)).add("FenceStake", (-4.5, 0.55, 0), (1.5 * (i % 3 - 1), 0, 40 * i))
        yield k
    yield L.Piece("Yard_Gate_01", atlas).add("GateBoards1", (2.5, 0, 0.25))  # hung on x = 0
    yield L.Piece("Yard_Gate_02", atlas).add("GateBoards2", (-2.5, 0, 0.25))
    yield L.Piece("Yard_Wicket_01", atlas).add("Wicket", (1.65, 0, 0.25))
    yield L.Piece("Yard_GatePost_01", atlas).add("GatePostWood")
    k = L.Piece("Yard_Shed_01", atlas)
    k.add("ShedFront", (-2.2, -4.5, 0)).add("ShedDoor", (4.1, -4.62, 0.15), (0, 0, -0.6)).add("ShedBack", (0, 4.5, 0), (0, 0, 180))
    k.add("ShedSide", (-6.0, 0, 0), (0, 0, -90), bend=lambda co: np.stack([co[:, 0], co[:, 1], co[:, 2]], axis=1)).add("ShedSide", (6.0, 0, 0), (0, 0, -90))
    k.add("ShedRoof", (0, 0, 7.85), (-math.degrees(math.atan2(1.5, 9.0)), 0, 0))
    yield k
    yield L.Piece("Yard_Woodpile_01", atlas).add("WoodStack")
    yield L.Piece("Yard_Bench_01", atlas).add("BenchSeat", (0, 0, 1.51)).add("BenchStump", (-2.4, 0, 0)).add("BenchStump", (2.4, 0, 0), (0, 0, 70))


def gas(atlas):
    yield L.Piece("Gas_Run_01", atlas).add("PipeRun", (0, 0, PIPE_Z)).add("PipePost", (0, 0, 0))
    yield L.Piece("Gas_Rise_01", atlas).add("PipeRise", (0, 0, PIPE_Z)).add("PipePost", (-8.45, 0, 0)).add("PipePost", (8.45, 0, 0))
    yield L.Piece("Gas_House_01", atlas).add("PipeDrop").add("GasBox")


def yard_steel(atlas):
    k = L.Piece("Wreck_Lada_01", atlas).add("CarBody", (0, 0, -0.22)).add("CarBright", (0, 0, -0.22)).add("CarLamps", (0, 0, -0.22)).add("CarTails", (0, 0, -0.22)).add("CarSeats", (0, 0, -0.22))
    k.add("CarDoor", (2.74, -2.80, -0.22), (0, 0, 52))
    for i, x in enumerate(AXLES):
        for s in (-1, 1):
            if (i, s) == (0, 1):
                continue  # one wheel was worth taking
            k.add("Tyre", (x, s * 2.34, 0.82), (90, 0, 0 if s < 0 else 180)).add("Rim", (x, s * 2.34, 0.82), (90, 0, 180 if s < 0 else 0))
    yield k
    yield L.Piece("Yard_Tyre_01", atlas).add("TyreRound", (0, 0, 0.33))


group("Yard_Wood", ["FenceBoards1", "FenceBoards2", "FenceBoards3", "FenceBoards4", "FenceBoards5", "FenceBoards6", "FenceRail9", "FenceStake", "GateBoards1", "GateBoards2", "Wicket", "GatePostWood", "ShedFront", "ShedBack", "ShedSide", "ShedDoor", "ShedRoof", "WoodStack", "BenchSeat", "BenchStump"], yard_wood)
group("Yard_Gas", ["PipeRun", "PipeRise", "PipeDrop", "PipePost", "GasBox"], gas, 0.74)  # gas pipes are real yellow: the palette's one exception
group("Yard_Steel", ["CarBody", "CarDoor", "CarBright", "CarLamps", "CarTails", "CarSeats", "Tyre", "TyreRound", "Rim"], yard_steel)

LINE = [("Yard_Wood", f"Yard_Fence_0{i % 3 + 1}", (-22 + 9 * i, 0, 0), 0) for i in range(3)] + [("Yard_Wood", "Yard_GatePost_01", (x, 0.2, 0), 0) for x in (1.2, 11.9)] + [("Yard_Wood", "Yard_Gate_01", (1.55, 0, 0), 28), ("Yard_Wood", "Yard_Gate_02", (11.55, 0, 0), 0), ("Yard_Wood", "Yard_Fence_02", (17, 0, 0), 0)]
LINE += [("Yard_Gas", "Gas_Run_01", (-15 - 6, -1.6, 0), 0), ("Yard_Gas", "Gas_Run_01", (-9, -1.6, 0), 0), ("Yard_Gas", "Gas_Rise_01", (6, -1.6, 0), 0), ("Yard_Gas", "Gas_Run_01", (21, -1.6, 0), 0), ("Yard_Wood", "Yard_Woodpile_01", (-12, 3, 0), 180), ("Yard_Wood", "Yard_Shed_01", (-14, 22, 0), 0), ("Yard_Wood", "Yard_Bench_01", (-15, -1.0, 0), 0), ("Yard_Steel", "Wreck_Lada_01", (17, -9, 0), 158)]
SCENES["yard_line"] = (LINE, (-2, -34, 7), (0, 0, 5), 26)
SCENES["yard_car"] = ([("Yard_Steel", "Wreck_Lada_01", (0, 0, 0), 0)], (15, -15, 6), (0.5, 0, 2), 38)
SCENES["yard_shed"] = ([("Yard_Wood", "Yard_Shed_01", (0, 0, 0), 0), ("Yard_Wood", "Yard_Woodpile_01", (-11, -2.5, 0), 0)], (-12, -24, 7), (-2, 0, 4), 32)

if __name__ == "__main__":
    main()
