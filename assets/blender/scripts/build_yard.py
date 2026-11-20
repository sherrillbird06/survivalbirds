"""Yard and street kit: what makes a suburb lot read as somebody's home gone feral, and its street
as a street people left. Garden shed, washing line with clothes still pegged out, swing set (one
seat hanging by a chain), slide, trampoline with its mat torn, above-ground pool gone green and
full of leaves, kennel, kettle barbecue, patio set (a chair tipped over), kid's bike on its side,
wheelie bin with the lid up, mailbox, a driveway slab and a broken path, a clipped hedge grown out
(modelled leaves), stop and speed signs, crowd barriers, puddles and blown litter.

    blender -b --factory-startup --python assets/blender/scripts/build_yard.py -- .

Exports assets/export/Yard_Kit.fbx (meshes <Prop>_<Mat>, each prop at the origin standing on it,
front toward -Y = the model's -Z in Roblox). scripts/studio/import_yard.luau gives each Mat its
look and makes ReplicatedStorage.Assets.Yard.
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
import ivy_lib as IV  # noqa: E402
import ruin_lib as RL  # noqa: E402

Z = Vector((0, 0, 1))
rng = random.Random(5150)
for _m in ("Plank", "Felt", "Concrete", "Paving", "Wood"):
    B.TILE[_m] = 6


def leaf(group, base, normal, tip_dir, size, cell):
    """One modelled leaf (ivy_lib's outline) at `base`, its blade facing `normal`."""
    n = normal.normalized()
    t = (tip_dir - n * tip_dir.dot(n)).normalized()
    s = n.cross(t)
    outline = IV.LEAF_SMALL
    ring = [base + s * (x * size) + t * (y * size) for x, y in outline]
    centre = base + s * (IV.CENTRE[0] * size) + t * (IV.CENTRE[1] * size) + n * (0.06 * size)
    cuv = IV.cell_uv(cell, *IV.CENTRE)
    ruv = [IV.cell_uv(cell, x, y) for x, y in outline]
    for j in range(len(ring)):
        a, b = ring[j], ring[(j + 1) % len(ring)]
        tri, uvs = [centre, a, b], [cuv, ruv[j], ruv[(j + 1) % len(ring)]]
        if (a - centre).cross(b - a).dot(n) < 0:
            tri, uvs = [centre, b, a], [cuv, ruv[(j + 1) % len(ring)], ruv[j]]
        B.add(group, "IvyLeaf", [tuple(p) for p in tri], uvs)


def cloth(group, mat, pts_grid):
    """A hanging piece of cloth from a grid of points (rows top to bottom), both sides."""
    rows, cols = len(pts_grid), len(pts_grid[0])
    for r in range(rows - 1):
        for c in range(cols - 1):
            q = [pts_grid[r][c], pts_grid[r][c + 1], pts_grid[r + 1][c + 1], pts_grid[r + 1][c]]
            uv = [(c / cols, 1 - r / rows), ((c + 1) / cols, 1 - r / rows), ((c + 1) / cols, 1 - (r + 1) / rows), (c / cols, 1 - (r + 1) / rows)]
            B.add(group, mat, [tuple(p) for p in q], uv)
            B.add(group, mat, [tuple(p) for p in q[::-1]], uv[::-1])


# ------------------------------------------------------------------ the garden

def shed(g):
    w, d, h = 7.0, 9.0, 6.6
    t = 0.3
    # walls: shiplap boards (a strip shadow every 0.7), a door ajar in the front, a small window
    for side, (cx, cy, sx, sy) in {"L": (-w / 2 + t / 2, 0, t, d), "R": (w / 2 - t / 2, 0, t, d), "B": (0, d / 2 - t / 2, w, t)}.items():
        B.block(g, "Plank", (cx, cy, h / 2), (sx, sy, h))
    door_w = 2.8
    for cx, sx in ((-w / 2 + (w - door_w) / 4, (w - door_w) / 2), (w / 2 - (w - door_w) / 4, (w - door_w) / 2)):
        B.block(g, "Plank", (cx, -d / 2 + t / 2, h / 2), (sx, t, h))
    B.block(g, "Plank", (0, -d / 2 + t / 2, h - 0.6), (door_w, t, 1.2))
    for z in range(1, 10):
        for cx, cy, sx, sy in ((-w / 2 - 0.02, 0, 0.06, d), (w / 2 + 0.02, 0, 0.06, d), (0, d / 2 + 0.02, w, 0.06)):
            B.block(g, "Wood", (cx, cy, z * 0.7), (sx, sy, 0.06))
    swing = math.radians(rng.uniform(25, 50))
    hinge = Vector((-door_w / 2, -d / 2, 0.15))
    along = Vector((math.cos(swing), -math.sin(swing), 0))
    T.obox(g, "Plank", hinge + along * (door_w / 2) + Z * ((h - 1.4) / 2), along * (door_w / 2 - 0.05), along.cross(Z) * 0.12, Z * ((h - 1.4) / 2))
    B.block(g, "Glass", (w / 2 - 0.02, 1.2, 4.2), (0.08, 2.2, 1.4))
    B.block(g, "Wood", (w / 2 + 0.05, 1.2, 4.2), (0.12, 2.5, 1.7))
    # felt roof on two slopes with an overhang, a ridge board
    ridge = h + 1.6
    for s in (-1, 1):
        a = Vector((-w / 2 - 0.5, 0, ridge))
        b = Vector((w / 2 + 0.5, 0, ridge))
        e = Vector((0, s * (d / 2 + 0.6), h - 0.3))
        q = [a, b, b + e - Vector((0, 0, ridge)), a + e - Vector((0, 0, ridge))]
        q = [Vector((p.x, p.y, p.z)) for p in q]
        q[2].z = q[3].z = h - 0.3
        T.quad(g, "Felt", [tuple(p) for p in q], (0, 0, h - 2))
        T.quad(g, "Wood", [tuple(p - Vector((0, 0, 0.12))) for p in q], (0, 0, ridge + 5))
    for x in (-w / 2, w / 2):
        T.tri(g, "Plank", (x, -d / 2, h), (x, d / 2, h), (x, 0, ridge), (0, 0, h))
    B.block(g, "Wood", (0, 0, ridge + 0.05), (w + 1.0, 0.4, 0.2))
    B.block(g, "Concrete", (0, 0, 0.07), (w + 0.6, d + 0.6, 0.14))


def washing_line(g):
    span = 16.0
    for x in (-span / 2, span / 2):
        B.tube(g, "Steel", (x, 0, 0), (x, 0, 6.2), 0.12, 0.1, 8)
        B.tube(g, "Steel", (x, -1.2, 6.0), (x, 1.2, 6.0), 0.07, 0.07, 6)
    lines = []
    for y in (-1.0, 1.0):
        pts = []
        for k in range(17):
            f = k / 16
            x = -span / 2 + span * f
            sag = 0.6 * 4 * f * (1 - f)
            pts.append(Vector((x, y, 6.0 - sag)))
        for a, b in zip(pts, pts[1:]):
            B.tube(g, "Rope", tuple(a), tuple(b), 0.025, 0.025, 4)
        lines.append(pts)
    # clothes left pegged out: a sheet, shirts, a towel, each hanging and stirred
    items = [("ClothA", 3.4, 4.2), ("ClothB", 1.8, 2.4), ("ClothC", 1.6, 2.2), ("ClothA", 2.0, 1.6), ("ClothB", 1.7, 2.3)]
    x = -span / 2 + 1.2
    for mat, iw, ih in items:
        line = lines[rng.randrange(2)]
        if x + iw > span / 2 - 0.8:
            break
        top = [line[min(16, int((x + span / 2) / span * 16 + c / 4 * iw / span * 16))] for c in range(5)]
        grid = []
        for r in range(5):
            row = []
            for c in range(5):
                f = c / 4
                tx = x + iw * f
                tz = top[c].z - 0.05
                down = ih * r / 4
                billow = math.sin(f * math.pi) * (r / 4) * rng.uniform(0.2, 0.5)
                row.append(Vector((tx, top[c].y + billow, tz - down)))
            grid.append(row)
        cloth(g, mat, grid)
        x += iw + rng.uniform(0.4, 1.0)


def swing_set(g):
    span, h = 10.0, 8.0
    for x in (-span / 2, span / 2):
        for s in (-1, 1):
            B.tube(g, "Rust", (x, s * 2.6, 0), (x, 0, h), 0.13, 0.13, 8)
    B.tube(g, "Rust", (-span / 2 - 0.3, 0, h), (span / 2 + 0.3, 0, h), 0.15, 0.15, 8)
    for k, x in enumerate((-2.4, 2.4)):
        broken = k == 1
        seat_z = 1.6
        if broken:
            B.tube(g, "Steel", (x - 0.7, 0, h), (x - 0.75, 0.2, seat_z + 0.3), 0.03, 0.03, 4)
            T.obox(g, "Rubber", Vector((x - 0.25, 0.25, seat_z - 0.1)), Vector((0.6, 0.1, -0.45)), Vector((0, 0.35, 0)), Vector((0.03, 0, 0.06)))
            B.tube(g, "Steel", (x + 0.7, 0, h), (x + 0.75, -0.3, h - 2.0), 0.03, 0.03, 4)
        else:
            for dx in (-0.7, 0.7):
                B.tube(g, "Steel", (x + dx, 0, h), (x + dx, 0, seat_z), 0.03, 0.03, 4)
            B.block(g, "Rubber", (x, 0, seat_z - 0.05), (1.6, 0.6, 0.1))


def slide(g):
    top = 5.0
    for x in (-0.9, 0.9):
        B.tube(g, "Rust", (x, 3.0, 0), (x, 2.0, top + 2.4), 0.09, 0.09, 6)
    for k in range(1, 6):
        z = k * top / 5
        y = 3.0 - (z / (top + 2.4)) * 1.0
        B.tube(g, "Rust", (-0.9, y, z), (0.9, y, z), 0.05, 0.05, 6)
    B.block(g, "Steel", (0, 1.7, top), (2.0, 1.4, 0.12))
    pts = []
    for k in range(9):
        f = k / 8
        y = 1.0 - f * 8.0
        z = top * (1 - f) ** 1.4 + 0.5 * f
        pts.append((y, z))
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        B.add(g, "Steel", [(-0.8, y0, z0), (0.8, y0, z0), (0.8, y1, z1), (-0.8, y1, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        B.add(g, "Steel", [(-0.8, y1, z1 - 0.06), (0.8, y1, z1 - 0.06), (0.8, y0, z0 - 0.06), (-0.8, y0, z0 - 0.06)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        for x in (-0.85, 0.85):
            B.add(g, "Steel", [(x, y0, z0), (x, y1, z1), (x, y1, z1 + 0.35), (x, y0, z0 + 0.35)], [(0, 0), (1, 0), (1, 1), (0, 1)])
            B.add(g, "Steel", [(x, y0, z0 + 0.35), (x, y1, z1 + 0.35), (x, y1, z1), (x, y0, z0)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for x in (-0.9, 0.9):
        B.tube(g, "Rust", (x, -6.8, 0), (x, -6.8, 0.6), 0.07, 0.07, 6)


def trampoline(g):
    r = 5.0
    n = 20
    ring = [Vector((math.cos(k * math.tau / n) * r, math.sin(k * math.tau / n) * r, 2.4)) for k in range(n)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        B.tube(g, "Rust", tuple(a), tuple(b), 0.09, 0.09, 6)
    for k in range(0, n, 5):
        p = ring[k]
        B.tube(g, "Rust", tuple(p), (p.x * 1.08, p.y * 1.08, 0), 0.08, 0.08, 6)
    # the mat, torn and sagging, a flap hanging down
    inner = [Vector((p.x * 0.88, p.y * 0.88, 2.35)) for p in ring]
    centre = Vector((0, 0, 1.4))
    for k in range(n):
        if k in (6, 7, 8):
            continue
        a, b = inner[k], inner[(k + 1) % n]
        B.add(g, "Rubber", [tuple(centre), tuple(a), tuple(b)], [(0.5, 0.5), (0, 0), (1, 0)])
        B.add(g, "Rubber", [tuple(centre), tuple(b), tuple(a)], [(0.5, 0.5), (1, 0), (0, 0)])
    flap = [inner[6], inner[9], Vector((inner[8].x * 0.5, inner[8].y * 0.5, 0.6))]
    B.add(g, "Rubber", [tuple(p) for p in flap], [(0, 0), (1, 0), (0.5, 1)])
    B.add(g, "Rubber", [tuple(p) for p in flap[::-1]], [(0.5, 1), (1, 0), (0, 0)])


def pool(g):
    r, h = 7.0, 1.5
    n = 28
    pts = [Vector((math.cos(k * math.tau / n) * r, math.sin(k * math.tau / n) * r, 0)) for k in range(n)]
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        sag = 0.2 * (1 + math.sin(k * 1.7))
        B.add(g, "PoolWall", [tuple(a), tuple(b), tuple(b + Z * (h - sag)), tuple(a + Z * (h - sag))], [(0, 0), (1, 0), (1, 1), (0, 1)])
        B.add(g, "PoolWall", [tuple(a + Z * (h - sag)), tuple(b + Z * (h - sag)), tuple(b), tuple(a)], [(0, 1), (1, 1), (1, 0), (0, 0)])
        if k % 4 == 0:
            B.tube(g, "Rust", tuple(a * 1.02), tuple(a * 1.02 + Z * h), 0.1, 0.1, 6)
    for k in range(n):
        a, b = pts[k] * 1.03 + Z * (h + 0.05), pts[(k + 1) % n] * 1.03 + Z * (h + 0.05)
        B.tube(g, "Rust", tuple(a), tuple(b), 0.08, 0.08, 6)
    # the water low and green, a skin of leaves on it
    wz = h * 0.55
    centre = Vector((0, 0, wz))
    for k in range(n):
        a, b = pts[k] * 0.98 + Z * wz, pts[(k + 1) % n] * 0.98 + Z * wz
        B.add(g, "PoolWater", [tuple(centre), tuple(a), tuple(b)], [(0.5, 0.5), (0, 0), (1, 0)])
    for _ in range(260):
        rr = r * 0.95 * math.sqrt(rng.random())
        ang = rng.uniform(0, math.tau)
        base = Vector((math.cos(ang) * rr, math.sin(ang) * rr, wz + 0.02))
        tip = Vector((math.cos(rng.uniform(0, math.tau)), math.sin(rng.uniform(0, math.tau)), 0))
        leaf(g, base, Vector((rng.gauss(0, 0.15), rng.gauss(0, 0.15), 1)), tip, rng.uniform(0.3, 0.5), rng.choice((11, 12, 13, 14, 15, 13, 14)))
    B.block(g, "Rust", (r + 0.9, 0, 1.0), (0.9, 1.4, 0.12))  # a step ladder by it
    for z in (0.5, 1.0, 1.5):
        B.block(g, "Rust", (r + 1.0, 0, z), (0.6, 1.4, 0.08))


def hedge(g, length=8.0, height=4.2, depth=2.2):
    """A privet hedge gone shaggy: a dark leafy core, every face clothed in modelled leaves, the
    top grown out ragged."""
    B.block(g, "HedgeCore", (0, 0, height / 2), (length - 0.4, depth - 0.4, height - 0.3))
    faces = [(Vector((0, -1, 0)), length, height), (Vector((0, 1, 0)), length, height), (Vector((0, 0, 1)), length, depth),
             (Vector((-1, 0, 0)), depth, height), (Vector((1, 0, 0)), depth, height)]
    for n, a, b in faces:
        count = int(a * b * 7)
        for _ in range(count):
            u, v = rng.uniform(-0.5, 0.5), rng.uniform(0, 1)
            if n.z > 0.5:
                base = Vector((u * length, (v - 0.5) * depth, height + rng.uniform(-0.1, 0.5)))
            elif abs(n.x) > 0.5:
                base = Vector((n.x * length / 2, u * depth, v * height))
            else:
                base = Vector((u * length, n.y * depth / 2, v * height))
            base += n * rng.uniform(-0.15, 0.35)
            tip = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0.3, 1)))
            normal = n + Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), rng.gauss(0.2, 0.5)))
            leaf(g, base, normal, tip, rng.uniform(0.28, 0.45), rng.choice(IV.GREEN))


def kennel(g):
    w, d, h = 3.0, 3.6, 2.6
    for cx, cy, sx, sy in ((-w / 2 + 0.1, 0, 0.2, d), (w / 2 - 0.1, 0, 0.2, d), (0, d / 2 - 0.1, w, 0.2)):
        B.block(g, "Plank", (cx, cy, h / 2), (sx, sy, h))
    for cx, sx in ((-1.0, 1.0), (1.0, 1.0)):
        B.block(g, "Plank", (cx, -d / 2 + 0.1, h / 2), (sx, 0.2, h))
    B.block(g, "Plank", (0, -d / 2 + 0.1, h - 0.4), (1.0, 0.2, 0.8))
    for s in (-1, 1):
        T.quad(g, "Felt", [(-w / 2 - 0.3, 0, h + 1.2), (w / 2 + 0.3, 0, h + 1.2), (w / 2 + 0.3, s * (d / 2 + 0.3), h - 0.1), (-w / 2 - 0.3, s * (d / 2 + 0.3), h - 0.1)], (0, 0, h - 1))
    for x in (-w / 2, w / 2):
        T.tri(g, "Plank", (x, -d / 2, h), (x, d / 2, h), (x, 0, h + 1.2), (0, 0, h))
    B.tube(g, "Steel", (0.8, -d / 2 - 0.2, 0.05), (2.6, -d / 2 - 1.8, 0.05), 0.04, 0.04, 4)  # the chain, lying slack
    B.tube(g, "Steel", (2.8, -d / 2 - 2.0, 0.1), (2.8, -d / 2 - 2.0, 0.15), 0.35, 0.35, 10)  # its bowl


def bbq(g):
    for k in range(3):
        a = k * math.tau / 3
        B.tube(g, "Rust", (math.cos(a) * 0.9, math.sin(a) * 0.9, 0), (math.cos(a) * 0.3, math.sin(a) * 0.3, 2.4), 0.05, 0.05, 6)
    n = 12
    for k in range(n):
        a0, a1 = k * math.tau / n, (k + 1) * math.tau / n
        for j in range(3):
            p0, p1 = j * math.pi / 6, (j + 1) * math.pi / 6
            def P(a, p):
                return (math.cos(a) * math.cos(p) * 1.1, math.sin(a) * math.cos(p) * 1.1, 2.9 - math.sin(p) * 1.1)
            B.add(g, "Rust", [P(a0, p0), P(a1, p0), P(a1, p1), P(a0, p1)][::-1], [(0, 0), (1, 0), (1, 1), (0, 1)])
            B.add(g, "Rust", [P(a0, p0), P(a1, p0), P(a1, p1), P(a0, p1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    B.tube(g, "Steel", (0, 0, 2.95), (0, 0, 3.0), 1.0, 1.0, 12)  # the grill
    T.obox(g, "Rust", Vector((1.6, 0.6, 0.5)), Vector((0.9, 0, 0)), Vector((0, 0.9, 0)), Vector((0, 0.2, 0.45)).normalized() * 0.35)  # the lid, on the ground


def patio(g):
    B.tube(g, "Rust", (0, 0, 0), (0, 0, 2.3), 0.08, 0.08, 6)
    B.tube(g, "Rust", (0, 0, 2.3), (0, 0, 2.42), 1.6, 1.6, 16)
    B.cap(g, "Rust", (0, 0, 2.42), Z, 1.6, 16)
    for k, ang in enumerate((0.3, 2.3, 4.2)):
        cx, cy = math.cos(ang) * 2.6, math.sin(ang) * 2.6
        q = T.Put(g, cx, cy, 0, ang + math.pi / 2 + rng.uniform(-0.3, 0.3))
        if k == 2:  # tipped over on its back
            q = T.Put(g, cx + 0.8, cy, 0, ang)
            q.obox("Rust", (0, 0, 0.75), (0.7, 0, 0), (0, 0.04, 0.7), (0, 0.7, 0.05))
            q.obox("Rust", (0, 0.9, 0.2), (0.7, 0, 0), (0, 0.6, 0), (0, 0, 0.04))
            continue
        for sx in (-0.6, 0.6):
            for sy in (-0.6, 0.6):
                q.tube("Rust", (sx, sy, 0), (sx, sy, 1.5), 0.04, 0.04, 4)
        q.box("Rust", 0, 0, 1.5, 1.5, 1.5, 0.08)
        q.obox("Rust", (0, -0.75, 2.3), (0.72, 0, 0), (0, 0.05, 0), (0, -0.1, 0.75))


def bike(g):
    def wheel(c, r=0.9):
        n = 14
        pts = [Vector((c[0] + math.cos(k * math.tau / n) * r, c[1] + math.sin(k * math.tau / n) * r, 0.12)) for k in range(n)]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            B.tube(g, "Rubber", tuple(a), tuple(b), 0.08, 0.08, 4)
        for k in range(0, n, 2):
            B.tube(g, "Steel", (c[0], c[1], 0.12), tuple(pts[k]), 0.015, 0.015, 3)
    wheel((-1.4, 0))
    wheel((1.4, 0))
    frame = [((-1.4, 0), (0, 0.2)), ((0, 0.2), (1.0, 0.6)), ((1.0, 0.6), (1.4, 0)), ((-1.4, 0), (-0.3, 0.9)), ((-0.3, 0.9), (1.0, 0.6)), ((-0.3, 0.9), (0, 0.2))]
    for (ax, ay), (bx, by) in frame:
        B.tube(g, "BikePaint", (ax, ay, 0.22), (bx, by, 0.22), 0.06, 0.06, 6)
    B.tube(g, "Steel", (1.1, 0.8, 0.22), (1.2, 1.2, 0.9), 0.05, 0.05, 6)
    B.tube(g, "Rubber", (1.2, 1.2, 0.9), (0.9, 1.4, 0.9), 0.06, 0.06, 6)
    B.block(g, "Rubber", (-0.4, 1.15, 0.25), (0.8, 0.4, 0.2), yaw=0.3)


def wheelie_bin(g):
    w, d, h = 2.0, 2.4, 3.4
    B.block(g, "BinBody", (0, 0, h / 2 + 0.2), (w, d, h - 0.4))
    B.block(g, "BinBody", (0, 0, 0.3), (w - 0.3, d - 0.3, 0.4))
    hinge = Vector((0, d / 2, h + 0.05))
    lid_ang = math.radians(rng.uniform(40, 80))
    out = Vector((0, -math.cos(lid_ang), math.sin(lid_ang)))
    T.obox(g, "BinBody", hinge + out * (d / 2 + 0.1), Vector((w / 2 + 0.05, 0, 0)), out * (d / 2 + 0.1), out.cross(Vector((1, 0, 0))).normalized() * 0.07)
    for x in (-w / 2 + 0.3, w / 2 - 0.3):
        B.tube(g, "Rubber", (x, d / 2 + 0.1, 0.35), (x + (0.2 if x > 0 else -0.2), d / 2 + 0.1, 0.35), 0.35, 0.35, 10)
    B.block(g, "Dark", (0, 0, h - 0.6), (w - 0.25, d - 0.25, 0.05))


def mailbox(g):
    B.block(g, "Wood", (0, 0, 1.9), (0.35, 0.35, 3.8))
    n = 8
    for k in range(n):
        a0, a1 = k * math.pi / n, (k + 1) * math.pi / n
        q = [(-0.45 * math.cos(a0), -0.8, 4.2 + 0.45 * math.sin(a0)), (-0.45 * math.cos(a1), -0.8, 4.2 + 0.45 * math.sin(a1)),
             (-0.45 * math.cos(a1), 0.8, 4.2 + 0.45 * math.sin(a1)), (-0.45 * math.cos(a0), 0.8, 4.2 + 0.45 * math.sin(a0))]
        B.add(g, "Rust", q, [(0, 0), (1, 0), (1, 1), (0, 1)])
    B.block(g, "Rust", (0, 0, 3.95), (0.9, 1.6, 0.5))
    B.block(g, "SignRed", (0.5, 0.3, 4.4), (0.05, 0.12, 0.9))
    B.block(g, "Rust", (0, -0.82, 4.15), (0.9, 0.05, 0.9))


def drive(g):
    """A concrete driveway in panels with expansion joints, one panel cracked and lifted, weeds
    coming through (the game's grass dressing adds tufts)."""
    w, length = 10.0, 24.0
    rows = 4
    for k in range(rows):
        y0 = -length / 2 + k * length / rows + 0.08
        y1 = y0 + length / rows - 0.16
        lift = 0.18 if k == 2 else 0.0
        B.add(g, "Concrete", [(-w / 2, y0, 0.12), (w / 2, y0, 0.12 + lift), (w / 2, y1, 0.12), (-w / 2, y1, 0.12)],
              [(-w / 12, y0 / 6), (w / 12, y0 / 6), (w / 12, y1 / 6), (-w / 12, y1 / 6)])
        for x0, x1, ya, yb in ((-w / 2, w / 2, y0, y0), (w / 2, -w / 2, y1, y1)):
            B.add(g, "Concrete", [(x0, ya, 0.0), (x1, yb, 0.0), (x1, yb, 0.12), (x0, ya, 0.12)], [(0, 0), (1, 0), (1, 0.02), (0, 0.02)])
    for _ in range(14):  # crack lines: thin dark slivers
        x, y = rng.uniform(-w / 2 + 0.5, w / 2 - 0.5), rng.uniform(-length / 2 + 0.5, length / 2 - 0.5)
        ang = rng.uniform(0, math.pi)
        ln = rng.uniform(0.8, 2.2)
        dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        nx, ny = -math.sin(ang) * 0.03, math.cos(ang) * 0.03
        B.add(g, "Dark", [(x - dx - nx, y - dy - ny, 0.135), (x + dx - nx, y + dy - ny, 0.135), (x + dx + nx, y + dy + ny, 0.135), (x - dx + nx, y - dy + ny, 0.135)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def path(g):
    """Paving slabs from the gate to the door, a few cracked, one missing."""
    y = -5.0
    while y < 5.0:
        if rng.random() < 0.1:
            y += 1.6
            continue
        for x in (-0.8, 0.8):
            B.block(g, "Paving", (x + rng.uniform(-0.05, 0.05), y + 0.75, 0.08), (1.5, 1.45, 0.16), yaw=rng.uniform(-0.04, 0.04))
        y += 1.6


# ------------------------------------------------------------------ the street

def sign(g, kind):
    lean = 0.0 if kind != "SignLean" else 0.25
    top = Vector((math.sin(lean) * 8.0, 0, math.cos(lean) * 8.0))
    B.tube(g, "Steel", (0, 0, 0), tuple(top), 0.1, 0.1, 6)
    if kind in ("SignStop", "SignLean"):
        n = 8
        c = top + Vector((0, -0.12, -0.6))
        pts = [c + Vector((math.cos(k * math.tau / n + math.pi / 8) * 1.2, 0, math.sin(k * math.tau / n + math.pi / 8) * 1.2)) for k in range(n)]
        for k in range(n):
            B.add(g, "SignRed", [tuple(c), tuple(pts[(k + 1) % n]), tuple(pts[k])], [(0.5, 0.5), (1, 0), (0, 0)])
            B.add(g, "Rust", [tuple(c + Vector((0, 0.04, 0))), tuple(pts[k] + Vector((0, 0.04, 0))), tuple(pts[(k + 1) % n] + Vector((0, 0.04, 0)))], [(0.5, 0.5), (0, 0), (1, 0)])
        # a white band where the lettering was, worn
        B.block(g, "SignWhite", tuple(c + Vector((0, -0.02, 0))), (1.7, 0.02, 0.45))
    else:
        c = top + Vector((0, -0.12, -0.9))
        B.block(g, "SignWhite", tuple(c), (1.6, 0.06, 2.0))
        B.block(g, "Dark", tuple(c + Vector((0, -0.04, 0.4))), (1.0, 0.02, 0.18))
        B.block(g, "Dark", tuple(c + Vector((0, -0.04, -0.3))), (0.9, 0.02, 0.6))


def crowd_barrier(g):
    """A galvanised pedestrian barrier: frame, bars, flat feet."""
    length, h = 8.0, 3.6
    for x in (-length / 2, length / 2):
        B.tube(g, "Steel", (x, 0, 0.4), (x, 0, h), 0.08, 0.08, 6)
        B.block(g, "Steel", (x, 0, 0.05), (0.2, 2.2, 0.1))
        B.tube(g, "Steel", (x, -1.0, 0.1), (x, 0, 0.6), 0.05, 0.05, 4)
        B.tube(g, "Steel", (x, 1.0, 0.1), (x, 0, 0.6), 0.05, 0.05, 4)
    for z in (0.6, h):
        B.tube(g, "Steel", (-length / 2, 0, z), (length / 2, 0, z), 0.07, 0.07, 6)
    x = -length / 2 + 0.4
    while x < length / 2 - 0.2:
        B.tube(g, "Steel", (x, 0, 0.6), (x, 0, h), 0.035, 0.035, 4)
        x += 0.45


def puddle(g, r=3.0):
    n = 18
    radii = [r * (0.7 + 0.5 * rng.random()) for _ in range(n)]
    for _ in range(2):
        radii = [(radii[k - 1] + radii[k] * 2 + radii[(k + 1) % n]) / 4 for k in range(n)]
    pts = [(math.cos(k * math.tau / n) * radii[k] * 1.4, math.sin(k * math.tau / n) * radii[k], 0.04) for k in range(n)]
    for k in range(n):
        B.add(g, "Puddle", [(0, 0, 0.04), pts[k], pts[(k + 1) % n]], [(0.5, 0.5), (0, 0), (1, 0)])


def litter(g):
    """Blown paper and cans in a drift against something."""
    for _ in range(26):
        x, y = rng.gauss(0, 1.6), rng.gauss(0, 0.8)
        yaw = rng.uniform(0, math.tau)
        w, h = rng.uniform(0.6, 0.75), rng.uniform(0.85, 1.0)
        co, si = math.cos(yaw), math.sin(yaw)
        lift = rng.uniform(0, 0.1)
        P = lambda a, b, up: (x + a * co - b * si, y + a * si + b * co, 0.03 + up)  # noqa: E731
        q = [P(-w / 2, -h / 2, 0), P(w / 2, -h / 2, lift), P(w / 2, h / 2, 0), P(-w / 2, h / 2, lift)]
        B.add(g, "Paper", [q[0], q[1], q[2]], [(0, 0), (1, 0), (1, 1)])
        B.add(g, "Paper", [q[0], q[2], q[3]], [(0, 0), (1, 1), (0, 1)])
    for _ in range(6):
        x, y = rng.gauss(0, 1.4), rng.gauss(0, 0.7)
        ang = rng.uniform(0, math.tau)
        B.tube(g, "Rust", (x, y, 0.2), (x + math.cos(ang) * 0.6, y + math.sin(ang) * 0.6, 0.2), 0.2, 0.2, 8)


PROPS = {
    "YardShed": shed, "YardLine": washing_line, "YardSwing": swing_set, "YardSlide": slide,
    "YardTramp": trampoline, "YardPool": pool, "YardHedge": hedge, "YardKennel": kennel,
    "YardBBQ": bbq, "YardPatio": patio, "YardBike": bike, "YardBin": wheelie_bin,
    "YardMailbox": mailbox, "YardDrive": drive, "YardPath": path,
    "SignStop": lambda g: sign(g, "SignStop"), "SignSpeed": lambda g: sign(g, "SignSpeed"), "SignLean": lambda g: sign(g, "SignLean"),
    "CrowdBarrier": crowd_barrier, "Puddle": puddle, "PuddleSmall": lambda g: puddle(g, 1.6), "Litter": litter,
}


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    for name, fn in PROPS.items():
        fn(name)
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as H  # its triangle-aware mesh split

    objs = H.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    # the same meshes as JSON and the leaf atlas as raw bytes, to judge in Studio before uploading
    import json

    import weather_lib as W

    jdir = os.path.join(ROOT, "assets", "export", "yard_json")
    os.makedirs(jdir, exist_ok=True)
    index = []
    for name, obj in objs.items():
        mesh = obj.data
        uv = mesh.uv_layers[0].data
        verts = [round(c, 4) for v in mesh.vertices for c in (-v.co.x, v.co.z, v.co.y)]
        tris_, uvs = [], []
        for poly in mesh.polygons:
            loops = list(poly.loop_indices)
            for k in range(1, len(loops) - 1):
                for li in (loops[0], loops[k], loops[k + 1]):
                    tris_.append(mesh.loops[li].vertex_index)
                    uvs.extend((round(uv[li].uv.x, 5), round(uv[li].uv.y, 5)))
        with open(os.path.join(jdir, f"{name}.json"), "w") as handle:
            json.dump({"v": verts, "t": tris_, "uv": uvs}, handle, separators=(",", ":"))
        index.append(name)
    with open(os.path.join(jdir, "index.json"), "w") as handle:
        json.dump(index, handle)
    W.save_raw(IV.leaf_atlas(), os.path.join(jdir, "IvyLeaf.b64"))
    out = os.path.join(ROOT, "assets", "export", "Yard_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Yard_Kit.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
