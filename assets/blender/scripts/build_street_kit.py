"""Street kit: the world fill, built to the benchmark street's standard.

    blender -b --factory-startup --python assets/blender/scripts/build_street_kit.py -- .

The benchmark's own pieces (sedan, utility pole, lamp, hydrant, wire bin, signal mast,
grass and ferns) come straight from build_benchmark.py, one model each instead of one
street. The new pieces are built the same way: real geometry for every part you would
see (seams, bolts, slats, guy ropes), PBR sets tiled in world studs, and wear modelled
in (slumped bags, missing pickets, a torn fence).

Every asset is built at the origin. Meshes are named <Asset>_<Mat>, and
scripts/studio/import_street_kit.luau turns them into ReplicatedStorage.Assets.StreetKit.
src/shared/Config/StreetKitLayout.luau gets each asset's colliders and the pole's wire
points, in Roblox axes (X = -x, Y = z, Z = y). MapService/Fill places the kit.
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
    ROOT = globals().get("KIT_ROOT", os.getcwd())
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import build_benchmark as B  # noqa: E402

NAME = "Street_Kit"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "street")
Z = Vector((0, 0, 1))
rng = random.Random(2611)

B.TILE.update({"Plank": 6, "Tarp": 5, "Sack": 3, "Rust": 10, "Log": 6, "Char": 4, "Upholstery": 4, "Ticking": 5, "ChainLink": 1.6})

colliders = []  # (asset, centre, size, cover)
wires = {}  # asset -> [points]


# --- helpers -----------------------------------------------------------------------------------------


def tuv(pts, mat):
    """World-stud UVs projected on the face's own plane, so textures tile at the same scale everywhere."""
    t = B.TILE.get(mat, 4)
    v = [Vector(p) for p in pts]
    n = (v[1] - v[0]).cross(v[2] - v[1])
    if n.length < 1e-9 and len(v) > 3:
        n = (v[2] - v[1]).cross(v[3] - v[2])
    if n.length < 1e-9:
        return [(0.0, 0.0)] * len(v)
    n.normalize()
    s = Z.cross(n) if abs(n.z) < 0.9 else Vector((1, 0, 0))
    s.normalize()
    u = n.cross(s)
    return [(p.dot(s) / t, p.dot(u) / t) for p in v]


def face(group, mat, pts, inside, uvs=None):
    """A polygon facing away from `inside`."""
    v = [Vector(p) for p in pts]
    clean = [v[0]]
    for p in v[1:]:
        if (p - clean[-1]).length > 1e-6:
            clean.append(p)
    if len(clean) > 2 and (clean[0] - clean[-1]).length < 1e-6:
        clean.pop()
    if len(clean) < 3:
        return
    uvs = uvs if uvs and len(uvs) == len(clean) else tuv(clean, mat)
    n = (clean[1] - clean[0]).cross(clean[2] - clean[1])
    mid = sum(clean, Vector((0, 0, 0))) / len(clean)
    if n.dot(mid - Vector(inside)) < 0:
        clean, uvs = clean[::-1], uvs[::-1]
    B.add(group, mat, [tuple(p) for p in clean], uvs)


def both(group, mat, pts, uvs=None):
    """A thin sheet seen from both sides (cloth, tarps, fence mesh)."""
    v = [Vector(p) for p in pts]
    uvs = uvs or tuv(v, mat)
    B.add(group, mat, [tuple(p) for p in v], uvs)
    B.add(group, mat, [tuple(p) for p in v[::-1]], uvs[::-1])


def sheet(group, mat, corner, grid, sag, double=True):
    """A cloth sheet over four corners (a, b, c, d), slumping by `sag` in its middle.
    `grid` is (nu, nv); sag can be a function of (u, v) for creases."""
    a, b, c, d = (Vector(p) for p in corner)
    nu, nv = grid
    pts = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = a.lerp(b, u).lerp(d.lerp(c, u), v)
            s = sag(u, v) if callable(sag) else sag * math.sin(math.pi * u) * math.sin(math.pi * v)
            row.append(p - Z * s)
        pts.append(row)
    t = B.TILE.get(mat, 4)
    for j in range(nv):
        for i in range(nu):
            q = [pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]]
            uv = [(p.x / t + p.z / t * 0.0, p.y / t + p.z / t) for p in q]
            if double:
                both(group, mat, q, uv)
            else:
                B.add(group, mat, [tuple(p) for p in q], uv)
    B.meshes[(group, mat)]["smooth"] = True
    return pts


def blob(group, mat, c, r, e=(0.4, 0.4), yaw=0.0, segs=(14, 8), flat=0.55, slump=0.0, lumpy=0.0, tilt=(0.0, 0.0)):
    """A superellipsoid: e near 0 is boxy, 1 is round. Bags, cushions, stones, mattresses.
    `flat` squashes the underside so it sits; `slump` sinks the middle of the top."""
    cx, cy, cz = c
    rx, ry, rz = r
    nu, nv = segs
    co, si = math.cos(yaw), math.sin(yaw)
    pitch, roll = tilt

    def sp(a, p):
        return math.copysign(abs(a) ** p, a)

    noise = [[1 + rng.uniform(-lumpy, lumpy) for _ in range(nu)] for _ in range(nv + 1)]
    rows = []
    for j in range(nv + 1):
        th = -math.pi / 2 + math.pi * j / nv
        ring = []
        for i in range(nu):
            ph = -math.pi + math.tau * i / nu
            k = noise[j][i] if 0 < j < nv else 1.0
            x = rx * sp(math.cos(th), e[0]) * sp(math.cos(ph), e[1]) * k
            y = ry * sp(math.cos(th), e[0]) * sp(math.sin(ph), e[1]) * k
            z = rz * sp(math.sin(th), e[0])
            if z < 0:
                z *= flat
            elif slump:
                z -= slump * rz * (1 - min(1, (x / rx) ** 2 + (y / ry) ** 2))
            z += x * pitch + y * roll
            ring.append(Vector((cx + x * co - y * si, cy + x * si + y * co, cz + z)))
        rows.append(ring)
    centre = Vector((cx, cy, cz))
    t = B.TILE.get(mat, 3)
    girth = 2 * (rx + ry)
    for j in range(nv):
        for i in range(nu):
            q = [rows[j][i], rows[j][(i + 1) % nu], rows[j + 1][(i + 1) % nu], rows[j + 1][i]]
            uv = [(i / nu * girth / t, j / nv * rz * 3 / t), ((i + 1) / nu * girth / t, j / nv * rz * 3 / t),
                  ((i + 1) / nu * girth / t, (j + 1) / nv * rz * 3 / t), (i / nu * girth / t, (j + 1) / nv * rz * 3 / t)]
            face(group, mat, q, centre, uv)
    B.meshes[(group, mat)]["smooth"] = True


def torus(group, mat, c, R, r, axis=(0, 0, 1), squash=1.0, nu=20, nv=8, tread=0.0):
    """A ring (tyres, coils). `squash` flattens the tube's section along the axis; `tread` cuts
    alternate blocks out of the outer band, so a tyre reads as a tyre."""
    c, ax = Vector(c), Vector(axis).normalized()
    s = ax.cross(Vector((1, 0, 0)) if abs(ax.x) < 0.9 else Vector((0, 1, 0))).normalized()
    t = ax.cross(s)
    rows = []
    for i in range(nu):
        a = math.tau * i / nu
        radial = s * math.cos(a) + t * math.sin(a)
        ring = []
        for j in range(nv):
            b = math.tau * j / nv
            cut = tread if (math.cos(b) > 0.55 and (i + (1 if math.sin(b) > 0 else 0)) % 2) else 0.0
            ring.append(c + radial * (R + r * math.cos(b) - cut) + ax * (r * squash * math.sin(b)))
        rows.append((radial, ring))
    tile = B.TILE.get(mat, 3)
    for i in range(nu):
        (ra, a), (rb, b) = rows[i], rows[(i + 1) % nu]
        for j in range(nv):
            q = [a[j], b[j], b[(j + 1) % nv], a[(j + 1) % nv]]
            inside = c + (ra + rb).normalized() * R
            uv = [(i / nu * R * 6 / tile, j / nv * r * 6 / tile), ((i + 1) / nu * R * 6 / tile, j / nv * r * 6 / tile),
                  ((i + 1) / nu * R * 6 / tile, (j + 1) / nv * r * 6 / tile), (i / nu * R * 6 / tile, (j + 1) / nv * r * 6 / tile)]
            face(group, mat, q, inside, uv)
    B.meshes[(group, mat)]["smooth"] = True


def extrude(group, mat, profile, x0, x1, caps=True):
    """A section (y, z) swept along X from x0 to x1, with its ends closed."""
    n = len(profile)
    cy = sum(p[0] for p in profile) / n
    cz = sum(p[1] for p in profile) / n
    inside = ((x0 + x1) / 2, cy, cz)
    for i in range(n):
        (y0, z0), (y1, z1) = profile[i], profile[(i + 1) % n]
        face(group, mat, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], inside)
    if caps:
        for x, out in ((x0, -1), (x1, 1)):
            for i in range(n):
                (y0, z0), (y1, z1) = profile[i], profile[(i + 1) % n]
                face(group, mat, [(x, cy, cz), (x, y0, z0), (x, y1, z1)], (x - out, cy, cz))


def plank(group, mat, c, size, yaw=0.0, pitch=0.0):
    """A board, optionally tipped about its own width."""
    if not pitch:
        B.block(group, mat, c, size, yaw)
        return
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    co, si = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cx, cy, cz = c

    def P(x, y, z):
        x, z = x * cp - z * sp, x * sp + z * cp
        return (cx + x * co - y * si, cy + x * si + y * co, cz + z)

    centre = (cx, cy, cz)
    corners = [(-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)]
    face(group, mat, [P(x, y, -sz) for x, y in corners], centre)
    face(group, mat, [P(x, y, sz) for x, y in corners], centre)
    for k in range(4):
        (xa, ya), (xb, yb) = corners[k], corners[(k + 1) % 4]
        face(group, mat, [P(xa, ya, -sz), P(xb, yb, -sz), P(xb, yb, sz), P(xa, ya, sz)], centre)


def merge_mat(group, src, dst):
    """Moves a group's faces from one material onto another, keeping what's already there."""
    m = B.meshes.pop((group, src), None)
    if m is None:
        return
    d = B.meshes[(group, dst)]
    base = len(d["v"])
    d["v"].extend(m["v"])
    d["uv"].extend(m["uv"])
    d["f"].extend(tuple(i + base for i in f) for f in m["f"])
    d["smooth"] = d["smooth"] or m["smooth"]


def rename(old, new):
    for key in [k for k in B.meshes if k[0] == old]:
        B.meshes[(new, key[1])] = B.meshes.pop(key)
    for k, entry in enumerate(B.colliders):
        if entry[0] == old:
            B.colliders[k] = (new,) + tuple(entry[1:])


def collide(asset, c, size, cover=False):
    colliders.append((asset, tuple(c), tuple(size), cover))


# --- the benchmark's own pieces ------------------------------------------------------------------------


def sedans():
    B.car("Sedan", (0, 0, 0), 0.0, (0.3, 0.3, 0.3))
    rename("CarSedan", "Sedan")
    B.car("SedanFlat", (0, 0, -0.18), 0.0, (0.3, 0.3, 0.3), flat=(0.012, -0.016))
    rename("CarSedanFlat", "SedanFlat")
    # burnt out: no glass, no tyres, the paint gone to rust and the cabin to char, down on its rims
    B.car("SedanBurnt", (0, 0, -0.52), 0.0, (0.3, 0.3, 0.3), flat=(0.006, 0.01))
    for mat, to in (("CarBody", "Rust"), ("Interior", "Char"), ("Detail", "Dark")):
        merge_mat("CarSedanBurnt", mat, to)
    for mat in ("CarGlass", "Tyre"):
        B.meshes.pop(("CarSedanBurnt", mat), None)
    rename("CarSedanBurnt", "SedanBurnt")
    for asset in ("Sedan", "SedanFlat", "SedanBurnt"):
        collide(asset, (0, 0, 2.2), (5.8, 14.6, 3.6), True)
    B.colliders.clear()


def street_furniture():
    wires["Pole"] = B.utility_pole("Pole", (0, 0, 0), (0, 1, 0))
    collide("Pole", (0, 0, 17), (1.3, 1.3, 34))
    B.street_lamp("Lamp", (0, 0, 0), (1, 0, 0))
    collide("Lamp", (0, 0, 10), (1.1, 1.1, 20))
    B.hydrant("Hydrant", (0, 0, 0))
    collide("Hydrant", (0, 0, 1.6), (1.3, 1.3, 3.2))
    B.wire_bin("Bin", (0, 0, 0))
    collide("Bin", (0, 0, 1.8), (2.4, 2.4, 3.6))
    B.traffic_mast("Signal", (0, 0, 0), (1, 0, 0), (0, -1))
    collide("Signal", (0, 0, 11), (1.3, 1.3, 22))


def planting():
    B.grass_clump(0, 0, 0, 30, 3.6)
    for key in [k for k in B.meshes if k[0].startswith("Green")]:
        B.meshes[("GrassClump", key[1])] = B.meshes.pop(key)
    B.fern(0, 0, 0, 1.0)
    for key in [k for k in B.meshes if k[0].startswith("Green")]:
        B.meshes[("Fern", key[1])] = B.meshes.pop(key)


# --- barricades -------------------------------------------------------------------------------------------


JERSEY = [(-1.0, 0.0), (1.0, 0.0), (1.0, 0.25), (0.36, 1.05), (0.26, 2.62), (0.2, 2.72),
          (-0.2, 2.72), (-0.26, 2.62), (-0.36, 1.05), (-1.0, 0.25)]


def barrier():
    """A concrete jersey barrier: the stepped safety-shape section, drain slots, lifting loops and
    the steel pin plates at its ends."""
    g = "Barrier"
    extrude(g, "Concrete", JERSEY, -6, 6)
    for x in (-3.2, 3.2):
        for side in (1, -1):
            B.add(g, "Dark", [(x - 0.7, side * 1.012, 0.02), (x + 0.7, side * 1.012, 0.02), (x + 0.7, side * 1.012, 0.22), (x - 0.7, side * 1.012, 0.22)][:: side],
                  [(0, 0), (1, 0), (1, 1), (0, 1)])
        prev = None
        for k in range(7):
            a = math.pi * k / 6
            p = Vector((x + math.cos(a) * 0.32, 0, 2.72 + math.sin(a) * 0.32))
            if prev:
                B.tube(g, "Rust", prev, p, 0.06, 0.06, 5)
            prev = p
    for x in (-6.02, 6.02):
        B.block(g, "Rust", (x, 0, 1.2), (0.06, 0.5, 1.6))
        B.block(g, "Rust", (x, 0, 2.2), (0.06, 0.3, 0.3))
    collide(g, (0, 0, 1.36), (12, 2, 2.72), True)


def sandbags():
    """A low wall of sacks, three courses, staggered, each sack slumped under the one above."""
    g = "Sandbags"
    length, bag = 10.4, 2.3
    for row in range(3):
        n = 5 if row < 2 else 4
        z = 0.46 + row * 0.74
        off = (row % 2) * bag / 2 - (length - bag) / 2 + (bag / 2 if row == 2 else 0)
        for k in range(n):
            x = off + k * bag + rng.uniform(-0.1, 0.1)
            y = rng.uniform(-0.08, 0.08) + row * 0.1
            yaw = rng.uniform(-0.08, 0.08)
            blob(g, "Sack", (x, y, z), (bag / 2 * rng.uniform(0.95, 1.02), 0.7, 0.44), e=(0.5, 0.45), yaw=yaw,
                 flat=0.5, slump=0.12, lumpy=0.06, segs=(16, 8), tilt=(rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04)))
            co, si = math.cos(yaw), math.sin(yaw)
            # the stitched seam along one side, and the mouth folded flat under the next sack
            a = Vector((x - bag * 0.42 * co + 0.66 * si, y - bag * 0.42 * si - 0.66 * co, z + 0.06))
            b = Vector((x + bag * 0.42 * co + 0.66 * si, y + bag * 0.42 * si - 0.66 * co, z + 0.06))
            B.tube(g, "Sack", a, b, 0.05, 0.05, 4)
            plank(g, "Sack", (x + (bag / 2 + 0.22) * co, y + (bag / 2 + 0.22) * si, z - 0.22), (0.55, 1.05, 0.08), yaw, 0.25)
    collide(g, (0, 0.1, 1.2), (length + 0.6, 1.6, 2.4), True)


def tires():
    """A stack of old tyres and one leaning on it."""
    g = "Tires"
    z = 0.42
    for k in range(4):
        c = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), z)
        torus(g, "Tyre", c, 1.18, 0.46, squash=0.9, nu=44, nv=10, tread=0.07)
        z += 0.8
    torus(g, "Tyre", (2.2, 0.4, 1.5), 1.18, 0.46, axis=(0.92, 0.1, 0.35), nu=44, nv=10, tread=0.07)
    B.cap(g, "Rim", (2.2 + 0.92 * 0.3, 0.4 + 0.03, 1.5 + 0.35 * 0.3), (0.92, 0.1, 0.35), 0.72, 14)
    B.cap(g, "Rim", (2.2 - 0.92 * 0.3, 0.4 - 0.03, 1.5 - 0.35 * 0.3), (-0.92, -0.1, -0.35), 0.72, 14)
    torus(g, "Tyre", (-1.6, -2.1, 0.4), 1.18, 0.46, nu=44, nv=10, tread=0.07)
    collide(g, (0, 0, 1.6), (3.4, 3.4, 3.2))


# --- debris -------------------------------------------------------------------------------------------------


def trash_bags():
    g = "TrashBags"
    spots = [(0, 0, 0.75, 0.0), (1.5, 0.4, 0.7, 0.6), (-1.3, 0.6, 0.65, 2.0), (0.6, 1.5, 0.6, 1.1), (0.3, 0.5, 1.75, 0.4), (-0.6, -1.3, 0.6, 2.6)]
    for x, y, z, yaw in spots:
        r = rng.uniform(0.85, 1.0)
        blob(g, "Bag", (x, y, z), (r, r * 0.9, r * 0.85), e=(0.62, 0.62), yaw=yaw, flat=0.6, slump=0.1, lumpy=0.08, segs=(14, 8))
        top = Vector((x, y, z + r * 0.8))
        B.tube(g, "Bag", top, top + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0.45)), 0.18, 0.06, 6)
        for k in range(2):
            a = rng.uniform(0, math.tau)
            B.tube(g, "Bag", top + Z * 0.4, top + Z * 0.55 + Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 0)), 0.06, 0.03, 4)
    # a split one, with rubbish spilling out
    for k in range(7):
        a = rng.uniform(-0.6, 0.6)
        B.block(g, "Cardboard" if k % 2 else "Dark", (2.4 + math.cos(a) * rng.uniform(0.3, 1.6), -0.9 + math.sin(a) * rng.uniform(0.3, 1.4), 0.06),
                (rng.uniform(0.3, 0.8), rng.uniform(0.3, 0.7), 0.1), rng.uniform(0, 3))


def pallet(g, c, yaw, pitch=0.0):
    """A warehouse pallet: three stringers, seven deck boards on top, three underneath."""
    cx, cy, cz = c
    co, si = math.cos(yaw), math.sin(yaw)

    def W(x, y, z):
        if pitch:
            x, z = x * math.cos(pitch) - z * math.sin(pitch), x * math.sin(pitch) + z * math.cos(pitch)
        return (cx + x * co - y * si, cy + x * si + y * co, cz + z)

    L, D = 3.6, 3.0
    for y in (-D / 2 + 0.18, 0, D / 2 - 0.18):
        plank(g, "Plank", W(0, y, 0.24), (L, 0.32, 0.32), yaw, pitch)
    for k in range(7):
        x = -L / 2 + 0.22 + k * (L - 0.44) / 6
        if rng.random() < 0.08:
            continue  # a board gone
        plank(g, "Plank", W(x, 0, 0.46), (0.42, D, 0.11), yaw, pitch)
    for x in (-L / 2 + 0.25, 0, L / 2 - 0.25):
        plank(g, "Plank", W(x, 0, 0.04), (0.5, D, 0.09), yaw, pitch)


def pallets():
    g = "Pallets"
    z = 0
    for k in range(4):
        pallet(g, (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), z), rng.uniform(-0.12, 0.12))
        z += 0.52
    pallet(g, (2.6, 0, 1.55), math.pi / 2, pitch=1.2)
    collide(g, (0, 0, 1.05), (3.8, 3.4, 2.1))


def boxes():
    g = "Boxes"
    for x, y, z, s, yaw, crushed in ((0, 0, 0, 1.6, 0.1, 1.0), (1.7, 0.2, 0, 1.4, -0.2, 0.6), (0.4, 0.1, 1.6, 1.3, 0.5, 1.0), (-1.5, 0.6, 0, 1.2, 0.9, 1.0), (1.0, -1.6, 0, 1.0, 0.3, 0.45)):
        h = s * 0.9 * crushed
        blob(g, "Cardboard", (x, y, z + h / 2), (s / 2, s * 0.425, h / 2), e=(0.08, 0.08), yaw=yaw, flat=1.0,
             slump=0.25 if crushed < 1 else 0.06, segs=(16, 8))
        B.block(g, "Tape", (x, y, z + h + 0.004), (s * 0.12, s * 0.86, 0.012), yaw)
        B.block(g, "Dark", (x, y, z + h + 0.002), (s * 1.0, 0.02, 0.008), yaw)
        if crushed == 1.0 and rng.random() < 0.6:
            co, si = math.cos(yaw), math.sin(yaw)
            for side in (1, -1):
                hx = side * s / 2
                base = (x + hx * co, y + hx * si, z + h)
                plank(g, "Cardboard", (base[0] + side * 0.3 * co, base[1] + side * 0.3 * si, base[2] + 0.18), (0.62, s * 0.85, 0.03), yaw, -side * 0.9)


def cart():
    """A shopping cart: a wire basket, a child seat flap, the handle with its grip, and casters."""
    g = "Cart"
    top_l, top_w, bot_l, bot_w = 3.0, 1.9, 2.3, 1.4
    z0, z1 = 1.55, 3.3
    def rect(l, w, z, x_off=0.0):
        return [Vector((-l / 2 + x_off, -w / 2, z)), Vector((l / 2 + x_off, -w / 2, z)), Vector((l / 2 + x_off, w / 2, z)), Vector((-l / 2 + x_off, w / 2, z))]
    rings = []
    for k in range(7):
        t = k / 6
        rings.append(rect(bot_l + (top_l - bot_l) * t, bot_w + (top_w - bot_w) * t, z0 + (z1 - z0) * t, 0.35 * (1 - t)))
    for ring in rings:
        for i in range(4):
            B.tube(g, "Chrome", ring[i], ring[(i + 1) % 4], 0.035 if ring is not rings[-1] else 0.06, 0.035 if ring is not rings[-1] else 0.06, 4, smooth=False)
    lo, hi = rings[0], rings[-1]
    for i in range(4):
        a, b, c, d = lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]
        n = max(2, int((a - b).length / 0.22))
        for k in range(n + 1):
            t = k / n
            B.tube(g, "Chrome", a.lerp(b, t), d.lerp(c, t), 0.025, 0.025, 3, smooth=False)
    # floor grid
    for k in range(8):
        t = k / 7
        B.tube(g, "Chrome", lo[0].lerp(lo[3], t), lo[1].lerp(lo[2], t), 0.025, 0.025, 3, smooth=False)
    # handle and grip
    hx = -top_l / 2 - 0.25
    B.tube(g, "Chrome", hi[0], Vector((hx, -top_w / 2, z1 + 0.25)), 0.05, 0.05, 5)
    B.tube(g, "Chrome", hi[3], Vector((hx, top_w / 2, z1 + 0.25)), 0.05, 0.05, 5)
    B.tube(g, "Grip", Vector((hx, -top_w / 2 - 0.05, z1 + 0.25)), Vector((hx, top_w / 2 + 0.05, z1 + 0.25)), 0.11, 0.11, 8)
    # chassis and casters
    chassis = [Vector((-1.25, -0.75, 0.55)), Vector((1.45, -0.6, 0.55)), Vector((1.45, 0.6, 0.55)), Vector((-1.25, 0.75, 0.55))]
    for i in range(4):
        B.tube(g, "Chrome", chassis[i], chassis[(i + 1) % 4], 0.05, 0.05, 5)
        B.tube(g, "Chrome", chassis[i], lo[i] if i in (1, 2) else lo[i] + Vector((0, 0, 0)), 0.045, 0.045, 5)
        w = chassis[i] - Z * 0.3
        B.tube(g, "Chrome", chassis[i], w, 0.04, 0.04, 4)
        B.tube(g, "Grip", w + Vector((0, -0.07, 0)), w + Vector((0, 0.07, 0)), 0.22, 0.22, 10)
    collide(g, (0.2, 0, 1.75), (3.6, 2.0, 3.5))


def couch():
    """A dumped three-seat couch: frame, slumped cushions, rolled arms, a sagging back."""
    g = "Couch"
    B.block(g, "Upholstery", (0, 0, 0.95), (6.6, 2.9, 0.9))
    for x in (-3.0, 3.0):
        for y in (-1.2, 1.2):
            B.block(g, "Dark", (x, y, 0.25), (0.3, 0.3, 0.5))
    for k, x in enumerate((-2.0, 0, 2.0)):
        blob(g, "Upholstery", (x, -0.2, 1.65), (1.0, 1.25, 0.32), e=(0.25, 0.25), slump=0.45 if k == 1 else 0.25, lumpy=0.03, segs=(12, 6), flat=1.0)
        blob(g, "Upholstery", (x, 1.15, 2.55), (1.0, 0.32, 0.95), e=(0.25, 0.3), lumpy=0.03, segs=(12, 6), flat=1.0, tilt=(0, 0.06))
    for x in (-3.15, 3.15):
        blob(g, "Upholstery", (x, 0, 1.75), (0.38, 1.45, 0.6), e=(0.35, 0.3), segs=(10, 6), flat=1.0)
    B.block(g, "Upholstery", (0, 1.38, 2.3), (6.6, 0.3, 1.9))
    collide(g, (0, 0, 1.6), (7.2, 3.0, 3.2))


def mattress():
    """A stained mattress, bent where it was dragged out, with its tufts."""
    g = "Mattress"
    blob(g, "Ticking", (0, 0, 0.35), (3.2, 2.0, 0.36), e=(0.12, 0.18), segs=(18, 6), flat=1.0, slump=0.08)
    for i in range(5):
        for j in range(3):
            x, y = -2.4 + i * 1.2, -1.2 + j * 1.2
            B.cap(g, "Tuft", (x, y, 0.71), Z, 0.07, 6)


# --- fences -------------------------------------------------------------------------------------------------


def chain_fence(g, bent=False, razor=False):
    """Chain-link on galvanised posts with a top rail and a tension wire. `bent`: rammed, the mesh torn
    off its bottom rail and bellied out, one post leaning."""
    span, h = 10.0, 7.0
    lean = Vector((0, 0.6, 0)) if bent else Vector((0, 0, 0))
    posts = [(Vector((-span / 2, 0, 0)), Vector((-span / 2, 0, h + 0.2))), (Vector((span / 2, 0, 0)), Vector((span / 2, 0, h + 0.2)) + lean)]
    for a, b in posts:
        B.tube(g, "Chrome", a - Z * 0.3, b, 0.13, 0.13, 8)
        B.cap(g, "Chrome", b, Z, 0.16, 8)
    B.tube(g, "Chrome", posts[0][1] - Z * 0.3, posts[1][1] - Z * 0.3, 0.07, 0.07, 6)
    if not bent:
        B.tube(g, "Chrome", Vector((-span / 2, 0, 0.25)), Vector((span / 2, 0, 0.25)), 0.03, 0.03, 4, smooth=False)

    def bulge(u, v):
        if not bent:
            return 0.0
        return 0.0

    nu, nv = 10, 7
    pts = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = Vector((-span / 2 + span * u, 0, 0.22 + (h - 0.5) * v)) + lean * u * v
            if bent:
                out = math.sin(math.pi * u) * (1 - v) ** 1.6
                p += Vector((0, 1.6 * out, 0))
                p.z += 0.5 * out * (1 - v)
                if u > 0.55 and v < 0.25:
                    p += Vector((0, 0.5 * (u - 0.55), 0.3 * (0.25 - v)))
            row.append(p)
        pts.append(row)
    t = B.TILE["ChainLink"]
    for j in range(nv):
        for i in range(nu):
            if bent and i >= 8 and j == 0:
                continue  # torn away
            q = [pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]]
            uv = [((p.x + p.y * 0.3) / t, p.z / t) for p in q]
            both(g, "ChainLink", q, uv)
    if razor:
        # barbed arms leaning out, three strands, and a coil of razor wire riding them
        for a, b in posts:
            top = b
            arm = top + Vector((0, -1.3, 1.1))
            B.tube(g, "Chrome", top, arm, 0.06, 0.06, 5)
        for k in range(3):
            off = Vector((0, -0.43 * (k + 1), 0.37 * (k + 1)))
            B.tube(g, "Barb", posts[0][1] + off, posts[1][1] + off, 0.025, 0.025, 3, smooth=False)
        turns = 26
        prev = None
        for k in range(turns * 10 + 1):
            t2 = k / (turns * 10)
            a = t2 * turns * math.tau
            p = Vector((-span / 2 + span * t2, -0.55 + math.cos(a) * 0.55, h + 0.9 + math.sin(a) * 0.55))
            if prev is not None:
                B.tube(g, "Barb", prev, p, 0.03, 0.03, 3, smooth=False)
            prev = p
    collide(g, (0, 0.8 if bent else 0, h / 2), (span, 0.4 if not bent else 2.0, h))


def fences():
    chain_fence("FenceChain")
    chain_fence("FenceChainBent", bent=True)
    chain_fence("FenceRazor", razor=True)
    g = "FenceWood"
    span, h = 8.0, 5.2
    for x in (-span / 2, span / 2):
        B.block(g, "Plank", (x, 0.25, h / 2 - 0.2), (0.38, 0.38, h + 0.4))
    for z in (1.0, h - 1.0):
        B.block(g, "Plank", (0, 0.5, z), (span + 0.3, 0.22, 0.4))
    x = -span / 2 + 0.3
    while x < span / 2 - 0.3:
        roll = rng.random()
        if roll < 0.08:
            x += 0.62
            continue  # a picket gone
        top = h - (rng.uniform(1.2, 2.4) if roll < 0.18 else rng.uniform(0, 0.15))
        lean = rng.uniform(0.12, 0.3) if 0.18 < roll < 0.26 else rng.uniform(-0.015, 0.015)
        plank(g, "Picket", (x + 0.25, 0.7, top / 2 + 0.05), (0.5, 0.1, top), 0.0, lean)
        # a pointed top: a small gable
        if roll >= 0.18:
            face(g, "Picket", [(x, 0.75, top + 0.05), (x + 0.5, 0.75, top + 0.05), (x + 0.25, 0.75, top + 0.35)], (x + 0.25, 0.0, top))
            face(g, "Picket", [(x, 0.65, top + 0.05), (x + 0.5, 0.65, top + 0.05), (x + 0.25, 0.65, top + 0.35)], (x + 0.25, 2.0, top))
        x += 0.62
    collide(g, (0, 0.5, h / 2), (span, 0.6, h))


# --- camps --------------------------------------------------------------------------------------------------


def tent():
    """A ridge tent pitched badly: sagging panels, a door flap tied back, guy ropes to pegs."""
    g = "Tent"
    L, W, H = 7.2, 2.7, 4.3
    for side in (1, -1):
        corner = [(-L / 2, 0, H), (L / 2, 0, H), (L / 2, side * W, 0.25), (-L / 2, side * W, 0.25)]
        sheet(g, "Tarp", corner, (8, 4), lambda u, v: 0.24 * math.sin(math.pi * u) * math.sin(math.pi * v))
    # the back wall, and a front door: one flap shut, one tied back
    both(g, "Tarp", [(L / 2, -W, 0.25), (L / 2, W, 0.25), (L / 2, 0, H)])
    both(g, "Tarp", [(-L / 2, -W, 0.25), (-L / 2, 0, 0.25), (-L / 2, 0, H)])
    both(g, "Tarp", [(-L / 2, 0.1, H - 0.4), (-L / 2 - 0.7, 1.4, 0.6), (-L / 2 - 0.2, 2.2, 0.4)])
    B.block(g, "Interior", (0, 0, 0.12), (L - 0.3, W * 1.7, 0.1))
    for x in (-L / 2, L / 2):
        B.tube(g, "Chrome", (x, 0, 0), (x, 0, H + 0.25), 0.06, 0.06, 5)
        peg = Vector((x + (2.6 if x > 0 else -2.6), 0, 0.15))
        B.tube(g, "Rope", Vector((x, 0, H + 0.2)), peg, 0.035, 0.035, 3, smooth=False)
        B.tube(g, "Chrome", peg + Z * 0.25, peg - Z * 0.3, 0.05, 0.05, 4)
    for x in (-L / 2 + 0.6, 0, L / 2 - 0.6):
        for side in (1, -1):
            a = Vector((x, side * W * 0.62, H * 0.38))
            peg = Vector((x, side * (W + 1.4), 0.12))
            B.tube(g, "Rope", a, peg, 0.03, 0.03, 3, smooth=False)
            B.tube(g, "Chrome", peg + Z * 0.2, peg - Z * 0.3, 0.04, 0.04, 4)
    collide(g, (0, 0, 1.6), (L, W * 1.6, 3.2))


def tarp():
    """A lean-to: a tarp strung from a rope between two cut poles, pegged at the back, a bedroll and a
    crate under it."""
    g = "Tarp"
    w, h, d = 9.0, 6.2, 5.6
    for x in (-w / 2, w / 2):
        B.tube(g, "Log", (x, 0, 0), (x + rng.uniform(-0.15, 0.15), 0, h + 0.4), 0.2, 0.14, 7)
    B.tube(g, "Rope", (-w / 2, 0, h), (w / 2, 0, h), 0.04, 0.04, 4, smooth=False)
    pts = sheet(g, "Canvas", [(-w / 2 + 0.2, 0, h - 0.05), (w / 2 - 0.2, 0, h - 0.05), (w / 2, d, 0.3), (-w / 2, d, 0.3)], (9, 6),
                lambda u, v: 0.45 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.1 * math.sin(math.pi * 3 * u) * v)
    for corner in (pts[-1][0], pts[-1][-1], pts[-1][len(pts[-1]) // 2]):
        peg = corner + Vector((0, 0.9, -0.3))
        B.tube(g, "Rope", corner, peg, 0.03, 0.03, 3, smooth=False)
    B.tube(g, "Bedroll", (-2.6, 2.4, 0.42), (0.6, 2.6, 0.42), 0.42, 0.42, 12)
    B.cap(g, "Bedroll", (-2.6, 2.4, 0.42), (-1, -0.06, 0), 0.42, 12)
    B.cap(g, "Bedroll", (0.6, 2.6, 0.42), (1, 0.06, 0), 0.42, 12)
    for x in (-1.9, -0.2):
        torus(g, "Rope", (x, 2.45, 0.42), 0.44, 0.04, axis=(1, 0.06, 0), nu=12, nv=4)
    B.block(g, "Plank", (2.6, 2.2, 0.75), (1.8, 1.4, 1.5), 0.2)
    B.block(g, "Dark", (2.6, 2.2, 1.55), (0.9, 0.9, 0.1), 0.6)
    collide(g, (0, d / 2, 1.0), (w, d, 2.0))


def fire_ring():
    """Stones round a burnt-out fire: charred logs, ash, a pot on a stick tripod."""
    g = "FireRing"
    n = 11
    for k in range(n):
        a = k * math.tau / n + rng.uniform(-0.1, 0.1)
        r = 1.65
        blob(g, "Stone", (math.cos(a) * r, math.sin(a) * r, 0.22), (rng.uniform(0.38, 0.55), rng.uniform(0.32, 0.45), rng.uniform(0.25, 0.36)),
             e=(0.55, 0.5), yaw=a, flat=0.6, lumpy=0.12, segs=(10, 6))
    B.cap(g, "Ash", (0, 0, 0.06), Z, 1.45, 14)
    for k in range(4):
        a = k * math.tau / 4 + rng.uniform(-0.3, 0.3)
        p = Vector((math.cos(a) * 1.1, math.sin(a) * 1.1, 0.2))
        q = Vector((-math.cos(a) * 0.2, -math.sin(a) * 0.2, 0.5))
        B.tube(g, "Char", p, q, 0.2, 0.14, 7)
    top = Vector((0, 0, 3.3))
    for k in range(3):
        a = k * math.tau / 3 + 0.4
        B.tube(g, "Log", Vector((math.cos(a) * 1.9, math.sin(a) * 1.9, 0)), top + Vector((math.cos(a) * 0.1, math.sin(a) * 0.1, 0.4)), 0.09, 0.07, 6)
    B.tube(g, "Rope", top, top - Z * 1.3, 0.025, 0.025, 3, smooth=False)
    B.tube(g, "Dark", top - Z * 1.3, top - Z * 2.1, 0.45, 0.4, 12)
    B.cap(g, "Dark", top - Z * 2.1, -Z, 0.4, 12)


ASSETS = [sedans, street_furniture, planting, barrier, sandbags, tires, trash_bags, pallets, boxes, cart, couch, mattress, fences, tent, tarp, fire_ring]


# --- output ------------------------------------------------------------------------------------------------


def layout():
    def R(p):
        return f"Vector3.new({-p[0]:.3f}, {p[2]:.3f}, {p[1]:.3f})"

    def Rs(s):
        return f"Vector3.new({s[0]:.3f}, {s[2]:.3f}, {s[1]:.3f})"

    lines = [
        "--!strict",
        "-- Generated by assets/blender/scripts/build_street_kit.py. Don't edit by hand.",
        "-- Positions are studs from each street-kit asset's origin, in Roblox axes.",
        "",
        "local Layout = {}",
        "",
        "-- Invisible colliders under each asset; `cover` ones are CoverObjects for the AI.",
        "Layout.COLLIDERS = table.freeze({",
    ]
    for asset, c, s, cover in colliders:
        lines.append(f'\t{{ asset = "{asset}", position = {R(c)}, size = {Rs(s)}, cover = {"true" if cover else "false"} }},')
    lines += ["} :: { { asset: string, position: Vector3, size: Vector3, cover: boolean } })", "",
              "-- Where wires leave a utility pole (the insulator tops).", "Layout.WIRES = table.freeze({"]
    for asset, points in wires.items():
        lines.append(f"\t{asset} = table.freeze({{")
        for p in points:
            lines.append(f"\t\t{R(p)},")
        lines.append("\t}),")
    lines += ["} :: { [string]: { Vector3 } })", "", "return table.freeze(Layout)", ""]
    with open(os.path.join(ROOT, "src", "shared", "Config", "StreetKitLayout.luau"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


PREVIEW_COLORS = {
    "Concrete": (0.62, 0.61, 0.58), "Stone": (0.5, 0.5, 0.48), "Bark": (0.36, 0.28, 0.2), "Log": (0.4, 0.3, 0.2),
    "Plank": (0.55, 0.45, 0.32), "Picket": (0.6, 0.55, 0.45), "Tarp": (0.35, 0.4, 0.26), "Canvas": (0.2, 0.32, 0.5),
    "Sack": (0.5, 0.46, 0.33), "Rust": (0.45, 0.25, 0.15), "Char": (0.1, 0.09, 0.08), "Dark": (0.08, 0.08, 0.09),
    "PaintDark": (0.12, 0.13, 0.13), "Tyre": (0.06, 0.06, 0.06), "Rim": (0.5, 0.5, 0.48), "Chrome": (0.6, 0.62, 0.62),
    "Bag": (0.04, 0.04, 0.05), "CarBody": (0.2, 0.28, 0.4), "CarGlass": (0.5, 0.58, 0.6), "Interior": (0.05, 0.05, 0.05),
    "Hydrant": (0.6, 0.12, 0.1), "Signal": (0.55, 0.42, 0.12), "Lens": (0.1, 0.1, 0.1), "Detail": (0.4, 0.4, 0.4),
    "Foliage": (0.25, 0.4, 0.18), "ChainLink": (0.55, 0.57, 0.58), "Barb": (0.4, 0.4, 0.4), "Rope": (0.45, 0.4, 0.3),
    "Cardboard": (0.6, 0.47, 0.3), "Tape": (0.7, 0.6, 0.4), "Upholstery": (0.35, 0.25, 0.2), "Ticking": (0.7, 0.67, 0.58),
    "Tuft": (0.5, 0.48, 0.4), "Grip": (0.1, 0.1, 0.1), "Ash": (0.35, 0.34, 0.32), "Bedroll": (0.3, 0.32, 0.22),
}


def render_previews(by_asset):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 900, 640
    world = bpy.data.worlds.new("Preview")
    world.color = (0.32, 0.33, 0.34)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 40
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for asset, objects in by_asset.items():
        lo = Vector((1e9, 1e9, 1e9))
        hi = Vector((-1e9, -1e9, -1e9))
        for name, other in by_asset.items():
            for obj in other:
                obj.hide_render = name != asset
        for obj in objects:
            for v in obj.data.vertices:
                lo = Vector(map(min, lo, v.co))
                hi = Vector(map(max, hi, v.co))
        centre = (lo + hi) / 2
        size = max((hi - lo).length, 2.0)
        cam.location = centre + Vector((-0.75, -1.0, 0.55)).normalized() * size * 1.35
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{asset}.png")
        bpy.ops.render.render(write_still=True)
    for objects in by_asset.values():
        for obj in objects:
            obj.hide_render = False
    bpy.data.objects.remove(cam)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
    B.colliders.clear()
    for build in ASSETS:
        build()
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = B.build_meshes()
    by_asset, report = {}, {}
    for name, obj in objs.items():
        asset, mat = name.rsplit("_", 1)
        obj.color = (*PREVIEW_COLORS.get(mat, (0.8, 0.2, 0.8)), 1.0)
        if asset == "Origin":
            continue
        by_asset.setdefault(asset, []).append(obj)
        report[asset] = report.get(asset, 0) + len(obj.data.polygons)
    render_previews(by_asset)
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
    print("BUILD_RESULT", {"assets": len(report), "faces": sum(report.values()), "per_asset": report, "colliders": len(colliders)})


if __name__ == "__main__":
    main()
