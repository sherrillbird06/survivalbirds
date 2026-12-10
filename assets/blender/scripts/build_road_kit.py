"""Road kit: what the rebuilt roads are dressed with (roads plan, Task 8).

    blender -b --factory-startup --python assets/blender/scripts/build_road_kit.py -- .

Potholes, broken ground, patches, sealed cracks, stains and drifts for the carriageway; manholes,
gully grates and kerb inlets; kerb stones straight, round a corner, broken and dropped for a
driveway; and sidewalk slabs lifted by roots. Built like the street kit (build_street_kit.py):
real geometry for everything you'd see, PBR sets tiled in world studs, wear modelled in.

Every piece is built at its origin on the road's top (walks on the sidewalk's top), running along
Blender y, which is Roblox Z: a piece faces -Z along the road. Edge pieces (kerbs, drains,
inlets, drifts) have the kerb face at x = 0 with the sidewalk on -x (Roblox +X) and the road on +x.

Surfaces that must match the road round them are named for it: `Bed` takes the road bed's own
Material and MaterialVariant when RoadDressing lays the piece, so a pothole's lip is the road it
broke out of. Holes the bed must leave for a piece are written to RoadKitLayout.luau.

Meshes are named <Asset>_<Mat>; scripts/studio/import_road_kit.luau turns them into
ReplicatedStorage.Assets.RoadKit. Every piece stays under BUDGET triangles (design §6.10).
"""

import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = globals().get("KIT_ROOT", os.getcwd())
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import build_benchmark as B  # noqa: E402
import build_street_kit as S  # noqa: E402

NAME = "Road_Kit"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "road")
BUDGET = 3000  # triangles a piece
Z = Vector((0, 0, 1))
KERB_H = 0.5  # sidewalk top over the road top (WorldLook.STREET.sidewalkTop 1.1, road top 0.6)
KERB_W = 0.9  # a kerb stone's top, front to back
SLAB = 4  # sidewalk slab (AG_Sidewalk: 2 x 2 slabs to an 8 stud tile)

B.TILE.update({
    "Bed": 16, "Patch": 16, "Edge": 16, "Gravel": 10, "Subbase": 14, "Soil": 14, "Litter": 14, "Grit": 10,
    "Tar": 4, "Iron": 3, "Walk": 8, "Void": 4, "Puddle": 8, "Stone": 10, "Concrete": 16, "Bark": 7,
    "Post": 4, "Sign": 1, "Cable": 4,
})

pieces = {}  # asset -> {"footprint": (x0, x1, y0, y1), "hole": (x0, x1, y0, y1) or None}


# --- helpers -----------------------------------------------------------------------------------------


def piece(asset, footprint, hole=None):
    pieces[asset] = {"footprint": footprint, "hole": hole}


def ring_noise(n, amp, r, passes=3):
    """n values round a ring, smooth, within +-amp."""
    vals = [r.uniform(-1, 1) for _ in range(n)]
    for _ in range(passes):
        vals = [(vals[i - 1] + 2 * vals[i] + vals[(i + 1) % n]) / 4 for i in range(n)]
    top = max(abs(v) for v in vals) or 1
    return [v / top * amp for v in vals]


def up(g, mat, pts):
    """A polygon facing up."""
    lo = min(p[2] for p in pts)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    S.face(g, mat, pts, (cx, cy, lo - 5))


def toward(g, mat, pts, target):
    """A polygon facing toward `target`."""
    mid = sum((Vector(p) for p in pts), Vector()) / len(pts)
    S.face(g, mat, pts, tuple(mid - (Vector(target) - mid)))


def offset(outline, d):
    """A convex counter-clockwise outline moved in by d."""
    n = len(outline)
    out = []
    for i in range(n):
        p = Vector((*outline[i], 0))
        a = (p - Vector((*outline[i - 1], 0))).normalized()
        b = (Vector((*outline[(i + 1) % n], 0)) - p).normalized()
        na, nb = Vector((-a.y, a.x, 0)), Vector((-b.y, b.x, 0))
        k = 1 + na.dot(nb)
        q = p + (na + nb) * (d / k if k > 1e-3 else d)
        out.append((q.x, q.y))
    return out


def ccw(outline):
    area = sum(outline[i][0] * outline[(i + 1) % len(outline)][1] - outline[(i + 1) % len(outline)][0] * outline[i][1]
               for i in range(len(outline)))
    return outline if area > 0 else outline[::-1]


def stone(g, mat, outline, top, bottom=-0.12, ch=0.07, tilt=(0.0, 0.0)):
    """A cut stone: a convex outline's prism with its top arris chamfered. `tilt` (per stud in x, y)
    sets it settling out of true."""
    outline = ccw(outline)
    n = len(outline)
    inset = offset(outline, ch)
    cx = sum(p[0] for p in outline) / n
    cy = sum(p[1] for p in outline) / n

    def h(p):
        return top + (p[0] - cx) * tilt[0] + (p[1] - cy) * tilt[1]

    up(g, mat, [(p[0], p[1], h(p)) for p in inset])
    inside = (cx, cy, bottom - 1)
    for i in range(n):
        j = (i + 1) % n
        a, b = outline[i], outline[j]
        S.face(g, mat, [(a[0], a[1], h(a) - ch), (b[0], b[1], h(b) - ch), (inset[j][0], inset[j][1], h(inset[j])),
                        (inset[i][0], inset[i][1], h(inset[i]))], inside)
        S.face(g, mat, [(a[0], a[1], bottom), (b[0], b[1], bottom), (b[0], b[1], h(b) - ch), (a[0], a[1], h(a) - ch)],
               (cx, cy, (top + bottom) / 2))


def ribbon(g, mat, path, width, base=0.008, lift=0.022):
    """A sealant band laid along `path` (x, y points): raised down its middle, feathered at its
    edges, tapering to nothing at both ends. `width` is a number or one per point."""
    n = len(path)
    if n < 2:
        return
    widths = width if isinstance(width, list) else [width] * n
    pts = [Vector((x, y, 0)) for x, y in path]
    left, mid, right = [], [], []
    for i in range(n):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.y, t.x, 0))
        end = min(i, n - 1 - i)
        w = widths[i] * min(1.0, 0.35 + end * 0.3)
        left.append(pts[i] + nrm * w / 2 + Z * base)
        mid.append(pts[i] + Z * lift)
        right.append(pts[i] - nrm * w / 2 + Z * base)
    for i in range(n - 1):
        up(g, mat, [tuple(left[i]), tuple(left[i + 1]), tuple(mid[i + 1]), tuple(mid[i])])
        up(g, mat, [tuple(mid[i]), tuple(mid[i + 1]), tuple(right[i + 1]), tuple(right[i])])


def wander(r, start, heading, length, step=0.3, swing=0.35):
    """A crack's path: it wanders but keeps its heading."""
    pts = [start]
    angle = heading
    for _ in range(max(2, int(length / step))):
        angle += r.uniform(-swing, swing) + (heading - angle) * 0.25
        x, y = pts[-1]
        pts.append((x + math.cos(angle) * step, y + math.sin(angle) * step))
    return pts


def sweep(g, mat, pts, radii, r, sides=8, squash=1.0, lumpy=0.0, cap=False):
    """One continuous tube along `pts` (a root, a trunk): a ring at every point, `squash` flattening
    it toward the ground, `lumpy` roughening it like bark."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Z if abs(t.z) < 0.9 else Vector((1, 0, 0))
        side = t.cross(ref).normalized()
        upv = side.cross(t).normalized()
        ring = []
        for k in range(sides):
            a = math.tau * k / sides
            k_r = radii[i] * (1 + r.uniform(-lumpy, lumpy))
            ring.append(p + (side * math.cos(a) + upv * math.sin(a) * squash) * k_r)
        rings.append(ring)
    tile = B.TILE.get(mat, 4)
    along = 0.0
    for i in range(len(pts) - 1):
        step = (pts[i + 1] - pts[i]).length
        for k in range(sides):
            j = (k + 1) % sides
            girth = math.tau * max(radii[i], 0.05) / tile
            uv = [(k / sides * girth, along / tile), ((k + 1) / sides * girth, along / tile),
                  ((k + 1) / sides * girth, (along + step) / tile), (k / sides * girth, (along + step) / tile)]
            S.face(g, mat, [tuple(rings[i][k]), tuple(rings[i][j]), tuple(rings[i + 1][j]), tuple(rings[i + 1][k])],
                   tuple((pts[i] + pts[i + 1]) / 2), uv)
        along += step
    if cap:
        end = pts[-1]
        for k in range(sides):
            S.face(g, mat, [tuple(end), tuple(rings[-1][k]), tuple(rings[-1][(k + 1) % sides])], tuple(pts[-2]))
    B.meshes[(g, mat)]["smooth"] = True


def clip(poly, n, c):
    """The part of a polygon where n . p <= c."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        da = n[0] * a[0] + n[1] * a[1] - c
        db = n[0] * b[0] + n[1] * b[1] - c
        if da <= 0:
            out.append(a)
        if (da < 0) != (db < 0) and abs(da - db) > 1e-12:
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def voronoi(seeds, box):
    """Each seed's cell inside box (x0, x1, y0, y1)."""
    x0, x1, y0, y1 = box
    cells = []
    for i, a in enumerate(seeds):
        poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for j, b in enumerate(seeds):
            if i != j and poly:
                n = (b[0] - a[0], b[1] - a[1])
                poly = clip(poly, n, n[0] * (a[0] + b[0]) / 2 + n[1] * (a[1] + b[1]) / 2)
        cells.append(poly)
    return cells


def decal(g, mat, x0, x1, y0, y1, z=0.01):
    """A flat quad for an alpha stain, UV 0..1 over it (U along x, V along y)."""
    B.add(g, mat, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def chip(g, mat, r, c, size, z_flat=0.55):
    """A loose fragment of asphalt or stone."""
    S.blob(g, mat, c, (size * r.uniform(0.8, 1.3), size * r.uniform(0.7, 1.1), size * r.uniform(0.35, 0.6)),
           e=(0.6, 0.7), yaw=r.uniform(0, math.tau), segs=(6, 4), flat=z_flat, lumpy=0.2)


# --- the carriageway ---------------------------------------------------------------------------------


def pothole(g, d, seed, puddle=False):
    """A pothole d studs across: a square of lip (the bed's own surface) round a crumbled rim, the
    asphalt layer broken back to a ragged edge, and a bowl of exposed aggregate under it, holding
    water in the largest. The bed leaves a square hole for it."""
    r = random.Random(seed)
    n = 32
    half = d / 2 + 0.45
    rim = [d / 2 * (1 + v) for v in ring_noise(n, 0.18, r)]
    drop = [0.13 + v for v in ring_noise(n, 0.05, r, 1)]
    depth = 0.3 + 0.025 * d
    thetas = [math.tau * k / n for k in range(n)]

    def sq(k):
        t = thetas[k]
        s = half / max(abs(math.cos(t)), abs(math.sin(t)))
        return (s * math.cos(t), s * math.sin(t), 0.0)

    def at(k, radius, z):
        t = thetas[k]
        return (radius * math.cos(t), radius * math.sin(t), z)

    for k in range(n):
        j = (k + 1) % n
        up(g, "Bed", [sq(k), sq(j), at(j, rim[j], 0.0), at(k, rim[k], 0.0)])
        toward(g, "Bed", [at(k, rim[k], 0.0), at(j, rim[j], 0.0), at(j, rim[j] * 0.95, -drop[j]), at(k, rim[k] * 0.95, -drop[k])],
               (0, 0, -0.1))
    rings = 5
    bumps = [[r.uniform(-0.025, 0.025) for _ in range(n)] for _ in range(rings + 1)]

    def bowl(k, i):
        f = 1 - i / rings
        z = -drop[k] - (depth - drop[k]) * (1 - f * f) ** 0.7 + (bumps[i][k] if 0 < i < rings else 0)
        return at(k, rim[k] * 0.95 * f, z)

    for i in range(rings):
        for k in range(n):
            j = (k + 1) % n
            mat = "Gravel" if i < 3 else "Subbase"
            if i == rings - 1:
                up(g, mat, [bowl(k, i), bowl(j, i), bowl(k, rings)])
            else:
                up(g, mat, [bowl(k, i), bowl(j, i), bowl(j, i + 1), bowl(k, i + 1)])
    if puddle:
        level = -depth + 0.11
        q = (depth - 0.11 - 0.14) / (depth - 0.14)
        f = math.sqrt(1 - q ** (1 / 0.7))
        ring = [at(k, rim[k] * 0.95 * f + 0.15, level) for k in range(n)]
        for k in range(n):
            up(g, "Puddle", [(0, 0, level), ring[k], ring[(k + 1) % n]])
    for _ in range(int(3 + d * 1.2)):
        a, f = r.uniform(0, math.tau), r.uniform(0.2, 0.8)
        z = -0.13 - (depth - 0.13) * (1 - f * f) ** 0.7 + 0.02
        chip(g, "Edge", r, (math.cos(a) * f * d / 2, math.sin(a) * f * d / 2, z), r.uniform(0.08, 0.16) * (1 + d / 6))
    for _ in range(int(2 + d)):
        a = r.uniform(0, math.tau)
        rr = d / 2 * r.uniform(1.05, 1.35)
        chip(g, "Edge", r, (math.cos(a) * rr, math.sin(a) * rr, 0.0), r.uniform(0.05, 0.1))
    piece(g, (-half, half, -half, half), (-half, half, -half, half))


def broken(g, seed):
    """Failed ground 8 across by 12 along: the asphalt broken into slabs, some sunk, some kicked up,
    the sub-base and gravel showing between them and water standing in the lowest corner."""
    r = random.Random(seed)
    hx, hy = 4.0, 6.0
    # the lip: the rectangle in to a ragged rounded edge
    n = 48
    thetas = [math.tau * k / n for k in range(n)]
    noise = ring_noise(n, 0.45, r)

    def sq(k):
        t = thetas[k]
        s = min(hx / max(abs(math.cos(t)), 1e-6), hy / max(abs(math.sin(t)), 1e-6))
        return Vector((s * math.cos(t), s * math.sin(t), 0))

    def edge(k):
        p = sq(k)
        return p * (1 - (0.55 + noise[k]) / p.length)

    for k in range(n):
        j = (k + 1) % n
        up(g, "Bed", [tuple(sq(k)), tuple(sq(j)), tuple(edge(j)), tuple(edge(k))])
        lo_k, lo_j = edge(k) * 0.97 - Z * 0.36, edge(j) * 0.97 - Z * 0.36
        toward(g, "Edge", [tuple(edge(k)), tuple(edge(j)), tuple(lo_j), tuple(lo_k)], (0, 0, -0.1))
    # the floor: sub-base, gravel in its hollows
    nx, ny = 8, 12
    floor = [[(-hx + 2 * hx * i / nx, -hy + 2 * hy * j / ny, -0.34 + r.uniform(-0.04, 0.04) - 0.06 * (i / nx) * (j / ny))
              for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            mat = "Gravel" if r.random() < 0.4 else "Subbase"
            up(g, mat, [floor[j][i], floor[j][i + 1], floor[j + 1][i + 1], floor[j + 1][i]])
    # water in the low corner (+x, +y)
    ring = []
    for k in range(20):
        a = math.tau * k / 20
        ring.append((2.4 + math.cos(a) * 1.4 * (1 + r.uniform(-0.15, 0.15)), 4.0 + math.sin(a) * 1.7 * (1 + r.uniform(-0.15, 0.15)), -0.36))
    for k in range(20):
        up(g, "Puddle", [(2.4, 4.0, -0.36), ring[k], ring[(k + 1) % 20]])
    # the asphalt, broken into blocks along its cracks: tight at the edges, sunk, tipped and
    # gone toward the middle, the sub-base showing where they've gone
    seeds = []
    for j in range(8):
        for i in range(5):
            seeds.append((-hx + 0.45 + (2 * hx - 0.9) * (i + 0.5) / 5 + r.uniform(-0.45, 0.45),
                          -hy + 0.45 + (2 * hy - 0.9) * (j + 0.5) / 8 + r.uniform(-0.45, 0.45)))
    for cell, (sx, sy) in zip(voronoi(seeds, (-hx + 0.2, hx - 0.2, -hy + 0.2, hy - 0.2)), seeds):
        if len(cell) < 3:
            continue
        inner = 1 - max(abs(sx) / hx, abs(sy) / hy)  # 0 at the edge, 1 in the middle
        if r.random() < 0.1 + 0.35 * inner:
            continue
        cell = offset(ccw(cell), r.uniform(0.05, 0.12))
        z0 = -0.01 - 0.17 * inner * r.uniform(0.4, 1.0) + r.uniform(-0.02, 0.03)
        tilt = (r.uniform(-0.05, 0.05) * (0.3 + inner), r.uniform(-0.05, 0.05) * (0.3 + inner))
        slab(g, cell, z0, 0.22, tilt)
    for _ in range(18):
        chip(g, "Edge", r, (r.uniform(-hx + 0.8, hx - 0.8), r.uniform(-hy + 0.8, hy - 0.8), -0.3), r.uniform(0.08, 0.2))
    piece(g, (-hx, hx, -hy, hy), (-hx, hx, -hy, hy))


def slab(g, outline, z0, thick, tilt):
    """A broken piece of the asphalt layer: the bed's surface on top, its broken section round it."""
    outline = ccw(outline)
    n = len(outline)
    cx = sum(p[0] for p in outline) / n
    cy = sum(p[1] for p in outline) / n

    def h(p):
        return z0 + (p[0] - cx) * tilt[0] + (p[1] - cy) * tilt[1]

    up(g, "Bed", [(p[0], p[1], h(p)) for p in outline])
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        S.face(g, "Edge", [(a[0], a[1], h(a) - thick), (b[0], b[1], h(b) - thick), (b[0], b[1], h(b)), (a[0], a[1], h(a))],
               (cx, cy, z0 - thick / 2))


def patch(g, seed):
    """A cut-in patch 4 across by 6 along, newer asphalt 0.03 proud, its sawn edge sealed with tar
    that's spilled over in places. RoadDressing scales it to the patch's size."""
    r = random.Random(seed)
    hx, hy = 2.0, 3.0
    top = 0.03
    outline = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    stone(g, "Patch", outline, top, bottom=-0.02, ch=0.04, tilt=(r.uniform(-0.003, 0.003), r.uniform(-0.002, 0.002)))
    path = []
    for k in range(5):
        x0, y0 = outline[k % 4]
        x1, y1 = outline[(k + 1) % 4]
        for s in range(10):
            t = s / 10
            path.append((x0 + (x1 - x0) * t + r.uniform(-0.03, 0.03), y0 + (y1 - y0) * t + r.uniform(-0.03, 0.03)))
    path = path[:41]
    ribbon(g, "Tar", path, [r.uniform(0.28, 0.42) for _ in path], base=0.01, lift=top + 0.012)
    for _ in range(3):
        x, y = outline[r.randrange(4)]
        S.blob(g, "Tar", (x * r.uniform(0.6, 1.0), y * r.uniform(0.6, 1.0), 0.0), (r.uniform(0.2, 0.45), r.uniform(0.15, 0.3), 0.04),
               e=(0.3, 0.8), yaw=r.uniform(0, math.tau), segs=(10, 3), flat=0.1)
    piece(g, (-hx - 0.2, hx + 0.2, -hy - 0.2, hy + 0.2))


def crack(g, seed, kind):
    """A tar-sealed crack 10 studs long (RoadDressing scales it to 6-14): A runs straight across,
    B wanders and branches, C splits in two."""
    r = random.Random(seed)
    main = wander(r, (-5.0, 0.0), 0.0, 10.0, swing=0.25 if kind == "A" else 0.4)
    ribbon(g, "Tar", main, [r.uniform(0.24, 0.4) for _ in main])
    if kind in ("B", "C"):
        for start in (0.3, 0.6) if kind == "B" else (0.55,):
            k = int(len(main) * start)
            heading = (1 if r.random() < 0.5 else -1) * r.uniform(0.5, 0.9)
            branch = wander(r, main[k], heading, r.uniform(2.0, 4.0) if kind == "B" else 5.0, swing=0.4)
            ribbon(g, "Tar", branch, [r.uniform(0.2, 0.32) for _ in branch])
    xs = [p[0] for p in main]
    piece(g, (min(xs) - 0.3, max(xs) + 0.3, -2.5, 2.5))


def stains():
    """Skid marks from a car's two wheels (6 across, 14 along) and the oil a car left (4 square)."""
    decal("RoadTyre", "Skid", -3.0, 3.0, -7.0, 7.0)
    piece("RoadTyre", (-3.0, 3.0, -7.0, 7.0))
    decal("RoadOil", "Oil", -2.0, 2.0, -2.0, 2.0)
    piece("RoadOil", (-2.0, 2.0, -2.0, 2.0))


def drift(g, seed):
    """Leaves and grit banked against the kerb, 6 along, a stud and a bit out into the road, a few
    twigs on it."""
    r = random.Random(seed)
    ny, nx = 16, 5
    reach = [1.0 + v for v in ring_noise(ny + 1, 0.35, r, 2)]
    rows = []
    for j in range(ny + 1):
        y = -3 + 6 * j / ny
        taper = math.sin(math.pi * j / ny) ** 0.6
        row = []
        for i in range(nx + 1):
            f = i / nx
            x = 0.03 + reach[j] * taper * f + 0.04
            z = 0.012 + 0.13 * taper * (1 - f) ** 1.6 * (1 + r.uniform(-0.25, 0.25))
            row.append((x, y, z if i < nx else 0.006))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            up(g, "Litter" if i < nx - 1 else "Grit", [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]])
    for _ in range(4):
        y = r.uniform(-2.2, 2.2)
        x = r.uniform(0.2, 0.9)
        a = r.uniform(-1.2, 1.2)
        L = r.uniform(0.6, 1.4)
        B.tube(g, "Bark", (x, y, 0.1), (x + math.cos(a) * L * 0.3, y + math.sin(a) * L, 0.08), 0.025, 0.015, 4)
    piece(g, (0.0, 1.5, -3.0, 3.0))


# --- covers and drainage ------------------------------------------------------------------------------


def manhole(g, seed):
    """A cast-iron cover in its frame, settled a little below the road, the asphalt round it
    dished and sealed; the bed leaves a 3.2 square for it."""
    r = random.Random(seed)
    n = 40
    R_out, R_in, R_cov = 1.42, 1.12, 1.09
    half = 1.6
    sink = -0.035
    thetas = [math.tau * k / n for k in range(n)]

    def at(rad, z, k):
        return (rad * math.cos(thetas[k % n]), rad * math.sin(thetas[k % n]), z)

    def sq(k):
        t = thetas[k % n]
        s = half / max(abs(math.cos(t)), abs(math.sin(t)))
        return (s * math.cos(t), s * math.sin(t), 0.0)

    for k in range(n):
        up(g, "Bed", [sq(k), sq(k + 1), at(R_out + 0.06, sink + 0.012, k + 1), at(R_out + 0.06, sink + 0.012, k)])
        # the frame: a flat ring with a bevelled outer edge
        up(g, "Iron", [at(R_out + 0.06, sink + 0.012, k), at(R_out + 0.06, sink + 0.012, k + 1), at(R_out, sink + 0.02, k + 1), at(R_out, sink + 0.02, k)])
        up(g, "Iron", [at(R_out, sink + 0.02, k), at(R_out, sink + 0.02, k + 1), at(R_in, sink + 0.02, k + 1), at(R_in, sink + 0.02, k)])
        toward(g, "Iron", [at(R_in, sink + 0.02, k), at(R_in, sink + 0.02, k + 1), at(R_in, sink - 0.03, k + 1), at(R_in, sink - 0.03, k)], (0, 0, sink))
        # the cover, a touch lower than its frame
        up(g, "Iron", [(0, 0, sink - 0.01), at(R_cov, sink - 0.01, k), at(R_cov, sink - 0.01, k + 1)])
    # its pattern: raised rings and ribs between them, and two lifting holes
    for rad in (0.32, 0.62, 0.92):
        for k in range(n):
            a0, a1 = thetas[k], thetas[(k + 1) % n]
            for (r0, r1) in ((rad - 0.035, rad + 0.035),):
                up(g, "Iron", [(r0 * math.cos(a0), r0 * math.sin(a0), sink + 0.012), (r1 * math.cos(a0), r1 * math.sin(a0), sink + 0.012),
                               (r1 * math.cos(a1), r1 * math.sin(a1), sink + 0.012), (r0 * math.cos(a1), r0 * math.sin(a1), sink + 0.012)])
    for k in range(16):
        a = math.tau * k / 16 + math.pi / 16
        for (r0, r1) in ((0.36, 0.58), (0.66, 0.88)):
            B.block(g, "Iron", ((r0 + r1) / 2 * math.cos(a), (r0 + r1) / 2 * math.sin(a), sink + 0.0), (r1 - r0, 0.06, 0.03), yaw=a)
    for a in (0.0, math.pi):
        B.cap(g, "Void", (math.cos(a) * 0.78, math.sin(a) * 0.78, sink + 0.0), Z, 0.07, 8)
    # sealant round the frame and a couple of cracks running off it
    ring = [(math.cos(t) * (R_out + 0.12), math.sin(t) * (R_out + 0.12)) for t in thetas] + [(R_out + 0.12, 0.0)]
    ribbon(g, "Tar", ring, [r.uniform(0.18, 0.26) for _ in ring], base=0.006, lift=0.016)
    for _ in range(2):
        a = r.uniform(0, math.tau)
        start = (math.cos(a) * (R_out + 0.15), math.sin(a) * (R_out + 0.15))
        path = wander(r, start, a, 0.9 + r.uniform(0, 0.5), step=0.2, swing=0.3)
        ribbon(g, "Tar", path, 0.2)
    piece(g, (-half, half, -half, half), (-half, half, -half, half))


def drain(g, seed):
    """A gully grate in the gutter against the kerb: a concrete frame, iron bars across the flow,
    the dark of the gully under them and leaves caught on one side."""
    r = random.Random(seed)
    x0, x1, hy = 0.0, 1.8, 1.45
    ix0, ix1, ihy = 0.22, 1.56, 1.18
    z = -0.01
    # the frame (concrete), flush with the road
    for quad in (((x0, -hy), (x1, -hy), (x1, -ihy), (x0, -ihy)), ((x0, ihy), (x1, ihy), (x1, hy), (x0, hy)),
                 ((x0, -ihy), (ix0, -ihy), (ix0, ihy), (x0, ihy)), ((ix1, -ihy), (x1, -ihy), (x1, ihy), (ix1, ihy))):
        up(g, "Concrete", [(p[0], p[1], 0.0) for p in quad])
    # the gully's walls and floor, dark
    box = [(ix0, -ihy), (ix1, -ihy), (ix1, ihy), (ix0, ihy)]
    for k in range(4):
        a, b = box[k], box[(k + 1) % 4]
        toward(g, "Void", [(a[0], a[1], 0.0), (b[0], b[1], 0.0), (b[0], b[1], -1.4), (a[0], a[1], -1.4)], ((ix0 + ix1) / 2, 0, -0.7))
    up(g, "Void", [(p[0], p[1], -1.4) for p in box])
    # the grate: a seat, bars across the flow, two stiffeners
    for y in (-ihy + 0.06, ihy - 0.06):
        B.block(g, "Iron", ((ix0 + ix1) / 2, y, z - 0.05), (ix1 - ix0, 0.12, 0.1))
    bars = 11
    for k in range(bars):
        y = -ihy + 0.14 + (2 * ihy - 0.28) * k / (bars - 1)
        B.block(g, "Iron", ((ix0 + ix1) / 2, y, z - 0.06), (ix1 - ix0, 0.075, 0.12))
    for x in (ix0 + 0.4, ix1 - 0.4):
        B.block(g, "Iron", (x, 0.0, z - 0.09), (0.07, 2 * ihy - 0.1, 0.1))
    # leaves caught against the bars
    rows = []
    for j in range(7):
        y = -ihy + 0.1 + j * 0.13
        rows.append([(ix0 + 0.05 + i * (ix1 - ix0 - 0.1) / 5, y, -0.02 + 0.05 * math.sin(math.pi * i / 5) * (1 - j / 7) + r.uniform(0, 0.02))
                     for i in range(6)])
    for j in range(6):
        for i in range(5):
            up(g, "Litter", [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]])
    piece(g, (x0, x1, -hy, hy), (x0, x1, -hy, hy))


def inlet(g, seed):
    """A kerb inlet: 4 studs of kerb with a slot under its stone for the gutter to run into, an iron
    hood plate over the slot, and the dark behind it. It takes the place of half a KerbStraight."""
    r = random.Random(seed)
    hy = 2.0
    slot_lo, slot_hi = 0.01, 0.25
    # the stone above the slot
    stone(g, "Stone", [(0.02, -hy + 0.02), (0.02, hy - 0.02), (-KERB_W, hy - 0.02), (-KERB_W, -hy + 0.02)], KERB_H + 0.012,
          bottom=slot_hi, ch=0.07, tilt=(0.0, r.uniform(-0.004, 0.004)))
    # cheeks either side of the slot
    for y0, y1 in ((-hy + 0.02, -1.3), (1.3, hy - 0.02)):
        stone(g, "Stone", [(0.02, y0), (0.02, y1), (-KERB_W, y1), (-KERB_W, y0)], slot_hi, bottom=-0.12, ch=0.03)
    # the iron hood: a plate on the stone's face over the slot
    B.block(g, "Iron", (0.035, 0.0, slot_hi + 0.06), (0.03, 2.62, 0.12))
    # the dark behind the slot
    up(g, "Void", [(0.02, -1.3, slot_lo), (-1.0, -1.3, slot_lo), (-1.0, 1.3, slot_lo), (0.02, 1.3, slot_lo)])
    toward(g, "Void", [(-0.9, -1.3, slot_lo), (-0.9, 1.3, slot_lo), (-0.9, 1.3, slot_hi), (-0.9, -1.3, slot_hi)], (1, 0, 0.1))
    toward(g, "Void", [(0.02, -1.3, slot_hi), (-0.9, -1.3, slot_hi), (-0.9, 1.3, slot_hi), (0.02, 1.3, slot_hi)], (0, 0, -1))
    # a dip worn into the gutter in front of it, and grit washed up there
    ring = []
    for k in range(14):
        t = k / 13
        ring.append((0.05 + 0.6 * math.sin(math.pi * t) * r.uniform(0.85, 1.1), -1.4 + 2.8 * t))
    for k in range(13):
        up(g, "Grit", [(0.03, ring[k][1], 0.008), (ring[k][0], ring[k][1], 0.006), (ring[k + 1][0], ring[k + 1][1], 0.006), (0.03, ring[k + 1][1], 0.008)])
    piece(g, (-KERB_W, 0.7, -hy, hy))


# --- kerbs -----------------------------------------------------------------------------------------------


def kerb_stone(g, y0, y1, r, chipped=None, x_out=0.0):
    tilt = (r.uniform(-0.01, 0.01), r.uniform(-0.004, 0.004))
    outline = [(0.02 + x_out, y0), (0.02 + x_out, y1), (-KERB_W, y1), (-KERB_W, y0)]
    if chipped == "start":
        outline = [(0.02 + x_out, y0 + 0.35), (0.02 + x_out, y1), (-KERB_W, y1), (-KERB_W, y0), (-0.25, y0)]
    elif chipped == "end":
        outline = [(0.02 + x_out, y0), (0.02 + x_out, y1 - 0.3), (-0.3, y1), (-KERB_W, y1), (-KERB_W, y0)]
    stone(g, "Stone", outline, KERB_H + 0.012 + r.uniform(-0.012, 0.008), ch=0.075, tilt=tilt)


def kerb_straight(g, seed):
    """Eight studs of kerb: two stones on a concrete bed, each settled a little its own way."""
    r = random.Random(seed)
    kerb_stone(g, -4.0, -0.02, r)
    kerb_stone(g, 0.02, 4.0, r, chipped="end" if r.random() < 0.5 else None)
    piece(g, (-KERB_W, 0.1, -4.0, 4.0))


def kerb_corner(g, seed):
    """Where two kerbs meet round a block's corner, the sidewalk in the -x, +y quarter: a corner
    stone with its outer arris rounded, a stone running on each way. Squared because the
    sidewalks are rectangles; a rounded kerb would leave the slab's corner standing out."""
    r = random.Random(seed)
    # corner stone: [-KERB_W, 0.02] x [-0.02, KERB_W + 0.4] with the (0.02, -0.02) corner rounded
    rad = 0.35
    outline = [(0.02, -0.02 + rad)]
    for k in range(1, 6):
        a = -k / 6 * math.pi / 2
        outline.append((0.02 - rad + math.cos(a) * rad, -0.02 + rad + math.sin(a) * rad))
    outline += [(0.02 - rad, -0.02), (-KERB_W - 0.4, -0.02), (-KERB_W - 0.4, KERB_W), (-KERB_W, KERB_W + 0.4), (0.02, KERB_W + 0.4)]
    stone(g, "Stone", outline, KERB_H + 0.012, ch=0.075, tilt=(0.004, -0.004))
    # the stone running on along +y (face toward +x) and the one along -x (face toward -y)
    kerb_stone(g, KERB_W + 0.44, 4.0, r)
    tilt = (r.uniform(-0.004, 0.004), r.uniform(-0.01, 0.01))
    stone(g, "Stone", [(-KERB_W - 0.44, -0.02), (-KERB_W - 0.44, KERB_W), (-4.0, KERB_W), (-4.0, -0.02)], KERB_H + 0.012 - 0.006,
          ch=0.075, tilt=tilt)
    piece(g, (-4.0, 0.1, -0.1, 4.0))


def kerb_broken(g, seed):
    """Eight studs of kerb that's been hit: one stone knocked askew, its far end kicked out into
    the road and its back lifted, the next missing a chunk of its arris; the concrete bed they sit
    on showing in the gaps, and the pieces in the gutter."""
    r = random.Random(seed)
    # the concrete haunch the stones are bedded on (seen only where they've gone)
    B.block(g, "Concrete", (-KERB_W / 2 + 0.01, 0.0, -0.21), (KERB_W - 0.02, 8.0, 0.62))
    kerb_stone(g, -4.0, -2.3, r)
    # knocked askew: turned 6 degrees about its near end, tipped toward the road
    turn = Matrix.Rotation(-0.1, 3, "Z")
    pivot = Vector((-KERB_W, -2.26, 0))
    outline = [tuple((turn @ (Vector((x, y, 0)) - pivot) + pivot).to_2d()) for x, y in
               ((0.02, -2.26), (0.02, -0.06), (-KERB_W, -0.06), (-KERB_W, -2.26))]
    stone(g, "Stone", outline, KERB_H + 0.02, ch=0.075, tilt=(-0.09, 0.01))
    S.blob(g, "Soil", (-0.55, -0.6, 0.12), (0.25, 0.9, 0.06), e=(0.5, 0.8), segs=(10, 3), flat=0.1)
    # a chunk out of the next stone's arris, the haunch under it
    kerb_stone(g, 0.02, 4.0, r, chipped="start")
    for _ in range(3):
        chip(g, "Stone", r, (r.uniform(0.4, 1.1), r.uniform(-0.4, 1.4), 0.05), r.uniform(0.12, 0.22), z_flat=0.4)
    for _ in range(6):
        chip(g, "Concrete", r, (r.uniform(0.1, 0.9), r.uniform(-2.5, 1.0), 0.02), r.uniform(0.04, 0.08))
    piece(g, (-KERB_W, 1.2, -4.0, 4.0))


def kerb_dropped(g, seed):
    """Eight studs of kerb at a driveway: the stones run on, and a concrete apron ramps from the
    road up to their top, flared at its ends, cracked and crumbling at its toe."""
    r = random.Random(seed)
    kerb_stone(g, -4.0, -0.02, r)
    kerb_stone(g, 0.02, 4.0, r)
    top = KERB_H + 0.012
    toe = 1.9
    # the ramp itself, then its flared ends
    ny = 8
    for j in range(ny):
        y0, y1 = -2.5 + 5 * j / ny, -2.5 + 5 * (j + 1) / ny
        crumble0, crumble1 = r.uniform(-0.12, 0.0), r.uniform(-0.12, 0.0)
        up(g, "Concrete", [(0.02, y0, top), (toe + crumble0, y0, 0.012), (toe + crumble1, y1, 0.012), (0.02, y1, top)])
        toward(g, "Concrete", [(toe + crumble0, y0, 0.012), (toe + crumble1, y1, 0.012), (toe + crumble1, y1, -0.05), (toe + crumble0, y0, -0.05)], (5, 0, 0))
    for sign in (-1, 1):
        y_in, y_out = sign * 2.5, sign * 3.6
        up(g, "Concrete", [(0.02, y_in, top), (toe, y_in, 0.012), (0.02, y_out, 0.012)])
        toward(g, "Concrete", [(0.02, y_in, top), (0.02, y_out, 0.012), (toe, y_in, 0.012)], (0.6, sign * 5, 0.2))
    crack_path = wander(r, (0.25, -1.6), 0.5, 1.5, step=0.2, swing=0.35)
    ribbon(g, "Tar", [(x, y) for x, y in crack_path], 0.12, base=0.004, lift=0.008)
    # the ribbon follows the ramp's slope
    key = ("KerbDropped", "Tar")
    m = B.meshes[key]
    m["v"] = [(x, y, top - (top - 0.012) * min(max((x - 0.02) / (toe - 0.02), 0), 1) + z_) for (x, y, z_) in m["v"]]
    piece(g, (-KERB_W, toe + 0.1, -4.0, 4.0))


# --- walks -------------------------------------------------------------------------------------------------


def walk_slab(g, outline, hinge_z, lift_fn, r):
    """A sidewalk slab piece lifted by `lift_fn(x, y)`, 0.2 thick: the slab's face on top (UVs in
    one slab's cell of the AG_Sidewalk tile, so its joints fall on its edges), its edge below."""
    outline = ccw(outline)
    n = len(outline)
    tile = 8

    def P(p):
        return (p[0], p[1], hinge_z + lift_fn(p[0], p[1]))

    top = [P(p) for p in outline]
    uv = [((p[0] + SLAB / 2) / tile, (p[1] + SLAB / 2) / tile) for p in outline]
    lo = min(t[2] for t in top)
    cx = sum(p[0] for p in outline) / n
    cy = sum(p[1] for p in outline) / n
    S.face(g, "Walk", top, (cx, cy, lo - 5), uv)
    for i in range(n):
        a, b = top[i], top[(i + 1) % n]
        S.face(g, "Concrete", [(a[0], a[1], a[2] - 0.2), (b[0], b[1], b[2] - 0.2), b, a], (cx, cy, lo - 0.1))


def walk_heave(g, seed):
    """One sidewalk slab (4 square) cracked across and pushed up into a tent by a root running
    under the crack, soil showing in the gap. It sits on the sidewalk's top."""
    r = random.Random(seed)
    h = SLAB / 2
    c0, c1 = -0.5, 0.7  # where the crack meets x = -h and x = +h
    ridge = 0.34

    def crack_y(x):
        return c0 + (c1 - c0) * (x + h) / (2 * h)

    def lift_a(x, y):  # hinged at y = -h, rising to the crack
        return ridge * (y + h) / (crack_y(x) + h) * 0.92

    def lift_b(x, y):  # hinged at y = +h
        return ridge * (h - y) / (h - crack_y(x))

    jag = [(x, crack_y(x) + r.uniform(-0.06, 0.06)) for x in (-h, -1.0, 0.1, 1.1, h)]
    walk_slab(g, [(-h, -h), (h, -h)] + jag[::-1][:1] + jag[::-1][1:], 0.012, lift_a, r)
    walk_slab(g, jag + [(h, h), (-h, h)], 0.012, lift_b, r)
    # soil in the tent under the crack, closed at both sides
    for x in (-h - 0.01, h + 0.01):
        cy = crack_y(x)
        S.face(g, "Soil", [(x, cy - 1.2, 0.0), (x, cy + 1.0, 0.0), (x, cy, ridge - 0.2)], (0, cy, 0.1))
    up(g, "Soil", [(-h, crack_y(-h) - 0.05, ridge - 0.22), (h, crack_y(h) - 0.05, ridge - 0.22), (h, crack_y(h) + 0.05, ridge - 0.22), (-h, crack_y(-h) + 0.05, ridge - 0.22)])
    # the root: out of the ground on one side, along under the crack, back down on the other
    pts = [Vector((-h - 1.4, crack_y(-h) - 0.5, -0.2)), Vector((-h - 0.6, crack_y(-h) - 0.2, 0.1)), Vector((-h + 0.2, crack_y(-h) + 0.05, 0.05)),
           Vector((h - 0.2, crack_y(h), 0.04)), Vector((h + 0.5, crack_y(h) + 0.2, 0.08)), Vector((h + 1.3, crack_y(h) + 0.6, -0.2))]
    sweep(g, "Bark", pts, [0.2, 0.24, 0.23, 0.2, 0.17, 0.12], r, sides=8, squash=0.8, lumpy=0.06)
    for p in (pts[1], pts[4]):
        S.blob(g, "Soil", (p.x, p.y, 0.0), (0.45, 0.35, 0.06), e=(0.5, 0.8), yaw=r.uniform(0, math.tau), segs=(10, 3), flat=0.1)
    for _ in range(5):
        chip(g, "Concrete", r, (r.uniform(-h, h), r.uniform(-h - 0.4, h + 0.4), 0.02), r.uniform(0.04, 0.09))
    piece(g, (-h - 1.5, h + 1.5, -h, h))


def tree_grate(g, seed):
    """A street tree's iron grate (4.4 square, flush with the sidewalk) that the trunk has outgrown:
    the trunk swelled over the inner ring, roots lifting and breaking one quarter of the grate,
    soil under the slots. The trunk runs up 1.6, to meet the tree planted over it."""
    r = random.Random(seed)
    h = 2.2
    zt = 0.07  # the grate's top: it sits on the slab, which is solid under it
    # soil showing through the slots
    up(g, "Soil", [(-h + 0.1, -h + 0.1, 0.006), (h - 0.1, -h + 0.1, 0.006), (h - 0.1, h - 0.1, 0.006), (-h + 0.1, h - 0.1, 0.006)])
    # the frame
    for quad in (((-h, -h), (h, -h), (h, -h + 0.18), (-h, -h + 0.18)), ((-h, h - 0.18), (h, h - 0.18), (h, h), (-h, h)),
                 ((-h, -h + 0.18), (-h + 0.18, -h + 0.18), (-h + 0.18, h - 0.18), (-h, h - 0.18)),
                 ((h - 0.18, -h + 0.18), (h, -h + 0.18), (h, h - 0.18), (h - 0.18, h - 0.18))):
        B.block(g, "Iron", ((quad[0][0] + quad[2][0]) / 2, (quad[0][1] + quad[2][1]) / 2, zt - 0.04),
                (abs(quad[2][0] - quad[0][0]), abs(quad[2][1] - quad[0][1]), 0.08))
    # rings and bars, all but the lifted quarter (x > 0, y > 0) laid flat
    lift_axis = Vector((1, -1, 0)).normalized()
    pivot = Vector((0.0, 1.1, 0.0))

    def lifted(p):
        v = Vector(p)
        if v.x > 0.05 and v.y > 0.05:
            ang = 0.2
            rel = v - pivot
            rel = Matrix.Rotation(ang, 3, lift_axis) @ rel
            return tuple(rel + pivot + Vector((0, 0, 0.05)))
        return tuple(v)

    for rad in (1.25, 1.6, 1.95):
        n = 28
        for k in range(n):
            a0, a1 = math.tau * k / n, math.tau * (k + 1) / n
            mid = Vector((math.cos((a0 + a1) / 2) * rad, math.sin((a0 + a1) / 2) * rad, zt - 0.04))
            if abs(mid.x) > h - 0.15 or abs(mid.y) > h - 0.15:
                continue
            p0 = lifted((math.cos(a0) * rad, math.sin(a0) * rad, zt - 0.04))
            p1 = lifted((math.cos(a1) * rad, math.sin(a1) * rad, zt - 0.04))
            B.tube(g, "Iron", p0, p1, 0.045, 0.045, 4, smooth=False)
    for k in range(16):
        a = math.tau * k / 16 + math.pi / 16
        p0 = lifted((math.cos(a) * 1.12, math.sin(a) * 1.12, zt - 0.04))
        far = min(h - 0.12, (h - 0.12) / max(abs(math.cos(a)), abs(math.sin(a))))
        p1 = lifted((math.cos(a) * far, math.sin(a) * far, zt - 0.04))
        B.tube(g, "Iron", p0, p1, 0.035, 0.035, 4, smooth=False)
    # the trunk, flared where it meets the ground, and its buttress roots, one under the lifted
    # quarter; capped, though the tree planted over it hides the top
    trunk = [(0.05, -0.05, -0.1), (0.04, -0.03, 0.15), (0.02, -0.01, 0.5), (0.0, 0.0, 1.0), (0.02, 0.0, 1.6)]
    sweep(g, "Bark", trunk, [1.3, 1.1, 0.94, 0.85, 0.81], r, sides=16, lumpy=0.04, cap=True)
    for k, a in enumerate((0.55, 1.8, 2.9, 4.1, 5.3)):
        reach = 2.05 if k == 0 else r.uniform(1.5, 1.85)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(ca * 0.5, sa * 0.5, 0.85), (ca * 0.9, sa * 0.9, 0.5), (ca * 1.2, sa * 1.2, 0.26 if k else 0.3),
               (ca * (reach - 0.25), sa * (reach - 0.25), 0.1 if k else 0.18), (ca * reach, sa * reach, 0.05 if k else 0.12)]
        sweep(g, "Bark", pts, [0.58, 0.5, 0.36, 0.22, 0.1], r, sides=8, squash=0.42, lumpy=0.05)
    # surface roots running out over the sidewalk, crusted with soil
    for a in (0.55, 3.6):
        pts = [(math.cos(a + d * 0.12) * rad, math.sin(a + d * 0.12) * rad, z) for d, rad, z in
               ((0, 1.7, 0.1), (1, 2.3, 0.08), (2, 2.8, 0.07), (2.5, 3.3, 0.02))]
        sweep(g, "Bark", pts, [0.18, 0.15, 0.11, 0.05], r, sides=7, squash=0.55, lumpy=0.06)
        mid = Vector(pts[1])
        S.blob(g, "Soil", (mid.x, mid.y, 0.0), (0.7, 0.28, 0.04), e=(0.5, 0.8), yaw=a + 0.1, segs=(10, 3), flat=0.1)
    piece(g, (-3.4, 3.4, -3.4, 3.4))


# --- signs and signals (Task 9) ---------------------------------------------------------------------------
# Signs and masts are edge pieces too: the origin is on the road's top at the kerb face, and they stand
# on the sidewalk (-x here, Roblox +X). Faces look along -y (Roblox -Z), at traffic heading +Z.

ATLAS = 2048  # assets/textures/road/Signs.png: 4 x 4 cells of 512 (build_sign_tex.py)
CELL_PX = 512
POST_X = -1.4  # a sign post's distance behind the kerb face
SIGN_Z = KERB_H + 7.4  # a sign's centre
PLATE = 0.05
frames = {}  # asset -> list of {"kind": "collider" | name, "c", "r", "u", "size"} in Blender coordinates


def px_uv(px, py):
    return (px / ATLAS, 1 - py / ATLAS)


def sign_spec(kind):
    """A sign's outline (s right, t up, counter-clockwise), its atlas mapper, and its bolt heights."""
    c = CELL_PX
    if kind == "Stop":
        R = 1.2
        k = R * math.tan(math.pi / 8)
        pts = [(R, -k), (R, k), (k, R), (-k, R), (-R, k), (-R, -k), (-k, -R), (k, -R)]
        return pts, lambda s, t: (c / 2 + s / R * c / 2, c / 2 - t / R * c / 2), (R * 0.84, -R * 0.84)
    if kind == "Yield":
        W = 2.6
        h = W * math.sqrt(3) / 2
        hp = c * math.sqrt(3) / 2
        pts = [(0, -h / 2), (W / 2, h / 2), (-W / 2, h / 2)]
        return pts, lambda s, t: (c + c / 2 + s / (W / 2) * c / 2, (h / 2 - t) / h * hp), (h / 2 - 40 / hp * h, h / 2 - 0.72 * c / hp * h)
    if kind == "Speed":
        w, H, ch = 1.0, 1.25, 0.07
        pts = [(w, -H + ch), (w, H - ch), (w - ch, H), (-w + ch, H), (-w, H - ch), (-w, -H + ch), (-w + ch, -H), (w - ch, -H)]
        return pts, lambda s, t: (2 * c + c / 2 + s / w * c * 0.4, c / 2 - t / H * c / 2), (H * 0.844, -H * 0.844)
    if kind == "NoEntry":
        R = 1.2
        pts = [(R * math.cos(math.tau * i / 24), R * math.sin(math.tau * i / 24)) for i in range(24)]
        return pts, lambda s, t: (3 * c + c / 2 + s / R * c / 2, c / 2 - t / R * c / 2), (R * 0.84, -R * 0.84)
    if kind == "OneWay":
        W, H = 1.5, 0.5
        hp = c * 2 / 3
        pts = [(W, -H), (W, H), (-W, H), (-W, -H)]
        return pts, lambda s, t: (c + s / W * c, c + hp / 2 - t / H * hp / 2), ()
    raise ValueError(kind)


def plate(g, kind, centre, right, upv):
    """A sign plate cut to its outline: the face from the atlas, the aluminium back, a thin rim."""
    pts, to_px, bolts = sign_spec(kind)
    centre, right, upv = Vector(centre), Vector(right).normalized(), Vector(upv).normalized()
    n = right.cross(upv)  # the face's normal
    extent = max(max(abs(s), abs(t)) for s, t in pts)

    def P(s, t, side):
        return centre + right * s + upv * t + n * (side * PLATE / 2)

    def back_uv(s, t):
        return px_uv(2 * CELL_PX + CELL_PX / 2 + s / extent * 250, CELL_PX + CELL_PX / 2 - t / extent * 250)

    B.add(g, "Sign", [P(s, t, 1) for s, t in pts], [px_uv(*to_px(s, t)) for s, t in pts])
    rev = pts[::-1]
    B.add(g, "Sign", [P(s, t, -1) for s, t in rev], [back_uv(s, t) for s, t in rev])
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        B.add(g, "Sign", [P(*a, -1), P(*b, -1), P(*b, 1), P(*a, 1)], [back_uv(*a)] * 2 + [back_uv(*b)] * 2)
    for t in bolts:
        B.block(g, "Post", tuple(P(0, t, 1) + n * 0.02), (0.08, 0.08, 0.08))
    return n


def collider(asset, c, r, u, size):
    frames.setdefault(asset, []).append({"kind": "collider", "c": Vector(c), "r": Vector(r).normalized(),
                                         "u": Vector(u).normalized(), "size": size})


def blade_frame(asset, name, c, r, u):
    frames.setdefault(asset, []).append({"kind": name, "c": Vector(c), "r": Vector(r).normalized(),
                                         "u": Vector(u).normalized(), "size": (3.6, 0.6, 0.05)})


def snapshot(g):
    return ({key: len(m["v"]) for key, m in B.meshes.items() if key[0] == g}, len(frames.get(g, [])))


def since(g, snap):
    """The vertices (as (mesh, index)) and frames added to g after `snap`."""
    verts, nframes = snap
    out = []
    for key, m in B.meshes.items():
        if key[0] == g:
            out += [(m, i) for i in range(verts.get(key, 0), len(m["v"]))]
    return out, frames.get(g, [])[nframes:]


def move(g, snap, M):
    verts, fr = since(g, snap)
    for m, i in verts:
        m["v"][i] = tuple(M @ Vector(m["v"][i]))
    R = M.to_3x3()
    for f in fr:
        f["c"] = M @ f["c"]
        f["r"] = (R @ f["r"]).normalized()
        f["u"] = (R @ f["u"]).normalized()


def lowest(g, snap):
    verts, fr = since(g, snap)
    z = min((m["v"][i][2] for m, i in verts), default=0.0)
    for f in fr:
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = f["c"] + f["r"] * (sx * f["size"][0] / 2) + f["u"] * (sy * f["size"][1] / 2)
                z = min(z, p.z)
    return z


def about(pivot, axis, angle):
    p = Vector(pivot)
    return Matrix.Translation(p) @ Matrix.Rotation(angle, 4, Vector(axis).normalized()) @ Matrix.Translation(-p)


def post(g, z0, z1, x=POST_X, y=0.0, r=0.1):
    B.tube(g, "Post", (x, y, z0), (x, y, z1), r, r, 8)
    B.cap(g, "Post", (x, y, z1), (0, 0, 1), r, 8)


def sign_top(g, kind, z0):
    """Everything above z0 on the post: the post and the plate, upright."""
    h = max(t for _, t in sign_spec(kind)[0])
    post(g, z0, SIGN_Z + h - 0.15)
    plate(g, kind, (POST_X, -0.135, SIGN_Z), (1, 0, 0), (0, 0, 1))


def blade_top(g, z0):
    """A street-name post above z0: post, cross bracket and the two blade frames (lettered in game)."""
    top = KERB_H + 10.2
    post(g, z0, top)
    # the cap clamps the plates by their edges only, so the names read whole
    B.block(g, "Post", (POST_X, 0, top + 0.06), (0.22, 0.22, 0.14))
    B.block(g, "Post", (POST_X, 0, top + 0.7), (0.2, 0.2, 0.16))
    B.block(g, "Post", (POST_X, 0, top + 1.37), (0.2, 0.2, 0.08))
    blade_frame(g, "Name2", (POST_X, 0, top + 0.35), (1, 0, 0), (0, 0, 1))  # across the road
    blade_frame(g, "Name1", (POST_X, 0, top + 1.05), (0, 1, 0), (0, 0, 1))  # along it


def sign(asset, kind, state, seed):
    r = random.Random(seed)
    g = asset
    base = (POST_X, 0, KERB_H)
    build_top = blade_top if kind == "Blade" else (lambda gg, z0: sign_top(gg, kind, z0))
    if state == "":
        post(g, KERB_H - 0.2, KERB_H + 0.3)
        build_top(g, KERB_H + 0.3)
        collider(asset, (POST_X, 0, KERB_H + 4.5), (1, 0, 0), (0, 0, 1), (0.4, 9.0, 0.4))
    elif state == "Bent":
        knee = KERB_H + r.uniform(1.4, 2.4)
        post(g, KERB_H - 0.2, knee)
        snap = snapshot(g)
        build_top(g, knee)
        # spun on its post, then folded over at the knee toward the road and along it
        move(g, snap, about(base, (0, 0, 1), r.uniform(0.3, 0.6) * r.choice((-1, 1))))
        lean = Vector((r.uniform(0.4, 0.8), r.uniform(-0.9, 0.9), 0)).normalized()
        move(g, snap, about((POST_X, 0, knee), Vector((0, 0, 1)).cross(lean), r.uniform(0.55, 0.85)))
        collider(asset, (POST_X, 0, (KERB_H + knee) / 2), (1, 0, 0), (0, 0, 1), (0.4, knee - KERB_H, 0.4))
    elif state == "Fallen":
        post(g, KERB_H - 0.2, KERB_H + 0.25)
        B.block(g, "Post", (POST_X + 0.04, 0.02, KERB_H + 0.3), (0.16, 0.12, 0.1), yaw=0.4)  # the torn lip
        snap = snapshot(g)
        build_top(g, KERB_H + 0.3)
        move(g, snap, about(base, (0, 0, 1), r.uniform(-0.25, 0.25)))
        # down along the sidewalk, face up
        move(g, snap, about((POST_X, 0, KERB_H + 0.3), (1, 0, 0), -math.pi / 2 + r.uniform(-0.03, 0.03)))
        move(g, snap, Matrix.Translation((r.uniform(-0.3, 0.1), r.uniform(0.3, 0.8), KERB_H + 0.01 - lowest(g, snap))))
    bounds_piece(asset, ground=None)


def mast(asset, hang, seed):
    """The benchmark's mast-arm signal, dead: dark, dirty lenses. `hang`: the far head down on its cable."""
    r = random.Random(seed)
    g = asset
    b = Vector((-1.6, 0, KERB_H))
    rd = Vector((1, 0, 0))
    face = (0, -1)
    B.tube(g, "PaintDark", b, b + Z * 2.0, 0.65, 0.5, 10)
    B.tube(g, "PaintDark", b + Z * 2.0, b + Z * 22, 0.45, 0.32, 10)
    B.cap(g, "PaintDark", b + Z * 22, (0, 0, 1), 0.32, 10)
    start = b + Z * 19.8
    end = start + rd * 25 + Z * 1.6
    B.tube(g, "PaintDark", start, end, 0.28, 0.12, 8)
    B.tube(g, "PaintDark", b + Z * 22, start + rd * 12 + Z * 0.8, 0.07, 0.07, 5)
    for along in (12, 23):
        h = start + (end - start) * (along / 25)
        if hang and along == 23:
            B.tube(g, "PaintDark", h, h - Z * 0.35, 0.07, 0.07, 5)  # the sheared hanger
            drop = r.uniform(6.0, 7.0)
            top = h - Z * drop + rd * r.uniform(-0.3, 0.3)
            mid = (h + top) / 2 + Vector((0.25, -0.2, -0.3))
            B.tube(g, "Cable", h - Z * 0.1, mid, 0.05, 0.05, 5)
            B.tube(g, "Cable", mid, top, 0.05, 0.05, 5)
            snap = snapshot(g)
            B.signal_head(g, h - Z * 2.2, face[0], face[1])
            centre = h - Z * 2.2
            pivot = centre + Z * 1.55
            move(g, snap, about(pivot, (0, 0, 1), r.uniform(0.5, 0.9)))
            move(g, snap, about(pivot, (1, 0.3, 0), r.uniform(0.45, 0.65)))
            move(g, snap, Matrix.Translation(top - pivot))
        else:
            B.signal_head(g, h - Z * 2.2, face[0], face[1])
            B.tube(g, "PaintDark", h, h - Z * 0.7, 0.07, 0.07, 5)
    n = Vector((face[0], face[1], 0)).normalized()
    B.signal_head(g, b + Z * 13 + n * 0.9, face[0], face[1])
    walk = Vector((rd.y, rd.x, 0)).normalized() * -1
    box_c = b + Z * 9.4 + rd * 1.6
    yaw = math.atan2(-walk.x, walk.y) + math.pi
    B.block(g, "Signal", box_c, (2.2, 0.8, 2.2), yaw)
    s = Vector((walk.y, -walk.x, 0))
    fc = box_c + walk * 0.42
    a, b_, c2, d = B.D_WALK
    B.add(g, "Detail", [fc - s * 0.92 - Z * 0.92, fc + s * 0.92 - Z * 0.92, fc + s * 0.92 + Z * 0.92, fc - s * 0.92 + Z * 0.92],
          [(a, b_), (c2, b_), (c2, d), (a, d)])
    B.tube(g, "Signal", b + Z * 9.4, box_c, 0.09, 0.09, 5)
    B.block(g, "PaintDark", b + Z * 4.3 + walk * 0.5, (0.5, 0.35, 0.8), yaw)
    # the controller cabinet stands on its own concrete plinth (the benchmark's hovers a stud up)
    B.block(g, "Concrete", b - rd * 1.6 + Z * 0.06, (2.0, 1.4, 0.32))
    B.block(g, "PaintDark", b - rd * 1.6 + Z * 1.62, (1.6, 1.0, 2.8))
    collider(asset, b + Z * 11, (1, 0, 0), (0, 0, 1), (1.3, 22.0, 1.3))
    collider(asset, b - rd * 1.6 + Z * 1.6, (1, 0, 0), (0, 0, 1), (1.6, 3.2, 1.0))
    bounds_piece(asset, ground=KERB_H + 4)


def bounds_piece(asset, ground):
    """Records a piece's footprint from its vertices (only those below `ground`, if given)."""
    xs, ys = [], []
    for key, m in B.meshes.items():
        if key[0] == asset:
            for v in m["v"]:
                if ground is None or v[2] < ground:
                    xs.append(v[0])
                    ys.append(v[1])
    piece(asset, (min(xs), max(xs), min(ys), max(ys)))


def signs():
    seed = 40
    for kind, name in (("Stop", "SignStop"), ("Yield", "SignYield"), ("Speed", "SignSpeed"),
                       ("NoEntry", "SignNoEntry"), ("OneWay", "SignOneWay"), ("Blade", "StreetBlade")):
        for state in ("", "Bent", "Fallen"):
            seed += 1
            sign(name + state, kind, state, seed)
    mast("SignalDead", False, 60)
    mast("SignalHanging", True, 61)


def build():
    pothole("RoadPotholeS", 2.5, 11)
    pothole("RoadPotholeM", 4.0, 12)
    pothole("RoadPotholeL", 6.0, 13, puddle=True)
    broken("RoadBroken", 14)
    patch("RoadPatch", 15)
    crack("RoadCrackA", 16, "A")
    crack("RoadCrackB", 17, "B")
    crack("RoadCrackC", 18, "C")
    stains()
    drift("RoadDrift", 19)
    manhole("RoadManhole", 20)
    drain("RoadDrain", 21)
    inlet("RoadInlet", 22)
    kerb_straight("KerbStraight", 23)
    kerb_corner("KerbCorner", 24)
    kerb_broken("KerbBroken", 25)
    kerb_dropped("KerbDropped", 26)
    walk_heave("WalkHeave", 27)
    tree_grate("WalkTreeGrate", 28)
    signs()


# --- output ------------------------------------------------------------------------------------------------


def layout():
    def rect(box):
        x0, x1, y0, y1 = box  # Blender x, y -> along a = y, across b = Roblox X = -x
        return f"{{ a0 = {y0 + 0.0:.3f}, b0 = {0.0 - x1:.3f}, a1 = {y1 + 0.0:.3f}, b1 = {0.0 - x0:.3f} }}"

    lines = [
        "--!strict",
        "-- Generated by assets/blender/scripts/build_road_kit.py. Don't edit by hand.",
        "-- Each road-kit piece's footprint and the hole it needs in the road bed, in studs from its",
        "-- origin in its own frame: `a` along the road (the piece's Z), `b` across it (its X). Pieces",
        "-- sit with their origin on the road's top (walks on the sidewalk's) and face -Z along the road.",
        "-- Edge pieces (Kerb*, RoadDrain, RoadInlet, RoadDrift) have the kerb face at X = 0, the",
        "-- sidewalk on +X; KerbCorner's sidewalk is the +X, +Z quarter. A piece's `Bed` mesh takes the",
        "-- road bed's Material and MaterialVariant where it's laid.",
        "",
        "-- Signs, signals and blades stand on the sidewalk from the same origin. `colliders` are boxes",
        "-- for posts and masts (the meshes don't collide); `names` are the street blades' plates, made",
        "-- as Parts by the importer and lettered where they're placed.",
        "",
        "export type Rect2 = { a0: number, b0: number, a1: number, b1: number }",
        "export type Box = { cframe: CFrame, size: Vector3 }",
        "export type Piece = { footprint: Rect2, hole: Rect2?, colliders: { Box }?, names: { [string]: Box }? }",
        "",
        "local Layout = {}",
        "",
        "Layout.PIECES = table.freeze({",
    ]
    def rb(v):
        return f"Vector3.new({0.0 - v.x:.3f}, {v.z + 0.0:.3f}, {v.y + 0.0:.3f})"

    def box(f):
        sx, sy, sz = f["size"]
        return (f"{{ cframe = CFrame.fromMatrix({rb(f['c'])}, {rb(f['r'])}, {rb(f['u'])}), "
                f"size = Vector3.new({sx:.3f}, {sy:.3f}, {sz:.3f}) }}")

    for asset in sorted(pieces):
        entry = pieces[asset]
        hole = f", hole = {rect(entry['hole'])}" if entry["hole"] else ""
        extra = ""
        own = frames.get(asset, [])
        cols = [box(f) for f in own if f["kind"] == "collider"]
        names = [f"{f['kind']} = {box(f)}" for f in own if f["kind"] != "collider"]
        if cols:
            extra += ", colliders = { " + ", ".join(cols) + " }"
        if names:
            extra += ", names = { " + ", ".join(sorted(names)) + " }"
        lines.append(f"\t{asset} = table.freeze({{ footprint = {rect(entry['footprint'])}{hole}{extra} }}),")
    lines += ["} :: { [string]: Piece })", "", "return table.freeze(Layout)", ""]
    with open(os.path.join(ROOT, "src", "shared", "Config", "RoadKitLayout.luau"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


PREVIEW_COLORS = {
    "Bed": (0.2, 0.2, 0.2), "Patch": (0.12, 0.12, 0.12), "Edge": (0.16, 0.15, 0.14), "Gravel": (0.42, 0.4, 0.37),
    "Subbase": (0.38, 0.32, 0.25), "Soil": (0.27, 0.2, 0.14), "Litter": (0.4, 0.3, 0.16), "Grit": (0.45, 0.43, 0.4),
    "Tar": (0.03, 0.03, 0.03), "Iron": (0.25, 0.2, 0.17), "Walk": (0.62, 0.6, 0.56), "Void": (0.0, 0.0, 0.0),
    "Puddle": (0.18, 0.24, 0.27), "Stone": (0.55, 0.54, 0.5), "Concrete": (0.6, 0.59, 0.56), "Bark": (0.33, 0.25, 0.18),
    "Skid": (0.05, 0.05, 0.05), "Oil": (0.08, 0.06, 0.05), "Sign": (0.7, 0.25, 0.22), "Post": (0.55, 0.56, 0.55),
    "PaintDark": (0.1, 0.1, 0.1), "Signal": (0.5, 0.4, 0.1), "Lens": (0.04, 0.04, 0.04), "Detail": (0.3, 0.3, 0.3),
    "Cable": (0.02, 0.02, 0.02),
}


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
    B.colliders.clear()
    build()
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = B.build_meshes()
    by_asset, tris = {}, {}
    for name, obj in objs.items():
        asset, mat = name.rsplit("_", 1)
        obj.color = (*PREVIEW_COLORS.get(mat, (0.8, 0.2, 0.8)), 1.0)
        if asset == "Origin":
            continue
        by_asset.setdefault(asset, []).append(obj)
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    over = {a: t for a, t in tris.items() if t > BUDGET}
    S.PREVIEW_DIR = PREVIEW_DIR
    S.render_previews(by_asset)
    layout()
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{NAME}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", path_mode="AUTO",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("BUILD_RESULT", {"assets": len(tris), "triangles": tris, "over_budget": over})
    if over:
        raise SystemExit(f"over the {BUDGET} triangle budget: {over}")


if __name__ == "__main__":
    main()
