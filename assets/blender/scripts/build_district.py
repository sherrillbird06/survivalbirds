"""The city's missing building types, built to the benchmark street's standard: the Financial
Ruins' glass towers (one sheared off near the top), the Industrial/Port/Rail warehouse (a steel
portal-frame shed, its cladding holed, one roller door up), and the overgrown mall atrium (two
levels of shopfronts round a glass-roofed atrium, galleries, stalled escalators, planters gone
wild, a dry fountain, light coming down through the broken roof).

    blender -b --factory-startup --python assets/blender/scripts/build_district.py -- .

Exports assets/export/District_Kit.fbx (meshes <Building>_<Mat>, each on its origin, front to -Y =
the model's -Z) and src/shared/Config/DistrictLayout.luau (the same schema as
CityBuildingsLayout: sizes, colliders, search spots, ways in), which MapService/Buildings reads.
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
rng = random.Random(777)
for _m in ("Concrete", "Slab", "Steel", "Clad", "Tile", "Terrazzo", "Shopfront", "Core"):
    B.TILE[_m] = 8

SIZES = {}  # asset -> (x, y, z) footprint and height (Blender axes)
LOOT = []  # (asset, kind, position, facing, (w, h))
ENTRANCES = []  # (asset, position, radius)


def box(g, mat, x0, x1, y0, y1, z0, z1, solid=True):
    B.block(g, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
    if solid:
        T.solid(g, x0, x1, y0, y1, z0, z1)


def spot(g, kind, at, facing, size=(3.0, 3.0)):
    LOOT.append((g, kind, Vector(at), Vector(facing), size))


def leaves(g, centre, radius, count, cells=None):
    """A ball of modelled leaves (the ivy kit's), for planters and overgrowth."""
    c = Vector(centre)
    for _ in range(count):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.8))).normalized()
        base = c + d * radius * (0.6 + 0.4 * rng.random())
        tip = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0.2, 1)))
        n = d + Vector((rng.gauss(0, 0.4), rng.gauss(0, 0.4), rng.gauss(0.3, 0.4)))
        _leaf(g, base, n, tip, rng.uniform(0.35, 0.6), rng.choice(cells or IV.GREEN))


def _leaf(g, base, normal, tip_dir, size, cell):
    n = normal.normalized()
    t = (tip_dir - n * tip_dir.dot(n))
    if t.length < 1e-4:
        t = Vector((1, 0, 0))
    t.normalize()
    s = n.cross(t)
    ring = [base + s * (x * size) + t * (y * size) for x, y in IV.LEAF_SMALL]
    centre = base + s * (IV.CENTRE[0] * size) + t * (IV.CENTRE[1] * size) + n * (0.06 * size)
    cuv = IV.cell_uv(cell, *IV.CENTRE)
    ruv = [IV.cell_uv(cell, x, y) for x, y in IV.LEAF_SMALL]
    for j in range(len(ring)):
        a, b = ring[j], ring[(j + 1) % len(ring)]
        tri, uvs = [centre, a, b], [cuv, ruv[j], ruv[(j + 1) % len(ring)]]
        if (a - centre).cross(b - a).dot(n) < 0:
            tri, uvs = [centre, b, a], [cuv, ruv[(j + 1) % len(ring)], ruv[j]]
        B.add(g, "IvyLeaf", [tuple(p) for p in tri], uvs)


# ------------------------------------------------------------------ glass towers

def curtain_face(g, fr, width, floors, fh, ground, broken):
    """A curtain wall on one face: a spandrel band at every floor, mullions every bay, dark glass
    in the bays (some gone, showing the dark floor behind), and the ground floor recessed."""
    bay = 6.0
    nb = int(width // bay)
    off = (width - nb * bay) / 2
    for f in range(1, floors):
        z = ground + (f - 1) * fh
        fr.box("Slab", 0, width, z, z + 1.2, 0, 0.4)
        for b in range(nb):
            u0 = off + b * bay + 0.25
            u1 = off + (b + 1) * bay - 0.25
            if rng.random() < broken:
                fr.rect("Core", u0, u1, z + 1.2, z + fh, -2.5)
            else:
                fr.rect("Curtain", u0, u1, z + 1.2, z + fh, 0.05, uv=(0, 0, 1, 1))
        for b in range(nb + 1):
            u = off + b * bay
            fr.box("Steel", u - 0.25, u + 0.25, z, z + fh, 0, 0.6)
    fr.box("Slab", 0, width, ground + (floors - 1) * fh, ground + (floors - 1) * fh + 1.6, 0, 0.6)


def tower(g, w, d, floors, sheared=False):
    fh = 12.0
    ground = 16.0  # a tall lobby storey
    top = ground + (floors - 1) * fh
    SIZES[g] = (2 * w, 2 * d, top + 2)
    faces = {
        "S": B.Fr(g, (-w, -d, 0), (0, -1, 0), 2 * w), "N": B.Fr(g, (w, d, 0), (0, 1, 0), 2 * w),
        "E": B.Fr(g, (w, -d, 0), (1, 0, 0), 2 * d), "W": B.Fr(g, (-w, d, 0), (-1, 0, 0), 2 * d),
    }
    for side, fr in faces.items():
        curtain_face(g, fr, fr.w, floors, fh, ground, 0.08 if not sheared else 0.18)
    # the core and floors behind the glass: a dark box with slab edges (reads as office floors)
    box(g, "Core", -w + 2.5, w - 2.5, -d + 2.5, d - 2.5, ground, top, solid=True)
    # the lobby: recessed glass, stone columns, a canopy, doors in the middle of the front
    inset = 4.0
    for x in (-w, w):
        box(g, "Stone", x - 0.8 if x < 0 else x - 0.8, x + 0.8 if x > 0 else x + 0.8, -d, d, 0, ground)
    for k in range(1, 5):
        x = -w + k * (2 * w) / 5
        box(g, "Stone", x - 0.9, x + 0.9, -d - 0.9, -d + 0.9, 0, ground)
    lob = B.Fr(g, (-w + 1, -d + inset, 0), (0, -1, 0), 2 * w - 2)
    door0, door1 = lob.w / 2 - 4, lob.w / 2 + 4
    lob.wall("LobbyGlass", ground, [(0.2, 9.0, [(door0, door1)])], foot=0.2)
    p0, p1 = lob.p(0, 0, 0), lob.p(door0, ground, 0)
    T.solid(g, min(p0.x, p1.x), max(p0.x, p1.x), p0.y - 0.3, p0.y + 0.3, 0, ground)
    p0, p1 = lob.p(door1, 0, 0), lob.p(lob.w, ground, 0)
    T.solid(g, min(p0.x, p1.x), max(p0.x, p1.x), p0.y - 0.3, p0.y + 0.3, 0, ground)
    box(g, "Stone", -w + 1, w - 1, -d + inset, d - 1, ground - 1.2, ground)  # lobby ceiling slab
    for x0, x1 in ((-w + 1, -w + 2), (w - 2, w - 1)):
        box(g, "Stone", x0, x1, -d + inset, d - 1, 0, ground)
    box(g, "Stone", -w + 1, w - 1, d - 2, d - 1, 0, ground)
    box(g, "Terrazzo", -w, w, -d, d, 0, 0.2, solid=False)
    box(g, "Steel", -w - 1, w + 1, -d - 3, -d + inset, ground + 0.2, ground + 1.0, solid=False)  # canopy
    # inside the lobby: a reception desk, a lift core, sofas, a camp
    box(g, "Stone", -6, 6, 2, 4, 0, 3.6)
    spot(g, "desk", (0, 1.2, 1.8), (0, -1, 0), (8.0, 3.0))
    box(g, "Core", -5, 5, 8, d - 2, 0, ground)
    for _ in range(18):
        s = rng.uniform(0.3, 1.0)
        RL.rock(B.add, g, rng.choice(("Stone", "Slab")), (rng.uniform(-w + 3, w - 3), rng.uniform(-d + inset + 1, 6), s * 0.2), (s, s * 0.8, s * 0.4), rng)
    ENTRANCES.append((g, Vector((0, -d, 0)), 6.0))
    if sheared:
        # the top storeys sheared off at an angle: cut back, rebar and slab ends at the break
        cut = top * 0.72

        def zs(x, y):
            return cut + (x / w) * 9 + (y / d) * 3

        RL.clip_group(B.meshes, g, lambda p: p[2] <= zs(p[0], p[1]), max_edge=1.2)
        kept = []
        for entry in T.colliders:
            if entry[0] == g and entry[1][2] + entry[2][2] / 2 > cut - 9:
                c, s_ = entry[1], entry[2]
                newtop = min(c[2] + s_[2] / 2, cut - 9)
                z0 = c[2] - s_[2] / 2
                if newtop - z0 > 0.5:
                    kept.append((g, (c[0], c[1], (z0 + newtop) / 2), (s_[0], s_[1], newtop - z0), 0.0))
                continue
            kept.append(entry)
        T.colliders[:] = kept
        for _ in range(60):
            x, y = rng.uniform(-w, w), rng.uniform(-d, d)
            z = zs(x, y)
            B.tube(g, "Rebar", (x, y, z - 0.5), (x + rng.uniform(-1, 1), y + rng.uniform(-1, 1), z + rng.uniform(1.5, 4)), 0.08, 0.08, 4)
        SIZES[g] = (2 * w, 2 * d, cut + 9)


# ------------------------------------------------------------------ the warehouse

def warehouse(g, w=30.0, d=50.0, h=24.0):
    SIZES[g] = (2 * w, 2 * d, h + 8)
    ridge = h + 7
    bay = 10.0
    # portal frames
    y = -d
    while y <= d + 0.01:
        for x in (-w, w):
            box(g, "Steel", x - 0.5, x + 0.5, y - 0.4, y + 0.4, 0, h, solid=True)
        for s in (-1, 1):
            a = Vector((s * w, y, h))
            b = Vector((0, y, ridge))
            T.obox(g, "Steel", (a + b) / 2, (b - a) / 2, Vector((0, 0.35, 0)), (b - a).cross(Vector((0, 1, 0))).normalized() * 0.6)
        y += bay
    # cladding with panels missing, battens over the joints, a clerestory band of glazing
    faces = {
        "S": B.Fr(g, (-w, -d, 0), (0, -1, 0), 2 * w), "N": B.Fr(g, (w, d, 0), (0, 1, 0), 2 * w),
        "E": B.Fr(g, (w, -d, 0), (1, 0, 0), 2 * d), "W": B.Fr(g, (-w, d, 0), (-1, 0, 0), 2 * d),
    }
    doors = {"S": [(8.0, 24.0), (36.0, 52.0)], "N": [(22.0, 38.0)], "E": [(46.0, 54.0)], "W": []}
    for side, fr in faces.items():
        holes = []
        for u0, u1 in doors[side]:
            holes.append((u0, u1, 0, 16 if u1 - u0 > 10 else 8.5))
        u = 0.0
        while u < fr.w - 0.01:
            u1 = min(fr.w, u + 3.0)
            if not any(h0 < u1 and h1 > u for h0, h1, _, _ in holes):
                if rng.random() < 0.07:
                    pass  # a panel gone
                else:
                    fr.rect("Clad", u, u1, 0.6, h - 4, 0.05)
                fr.box("Clad", u - 0.08, u + 0.08, 0.6, h - 4, 0.05, 0.22, ends=False)
            else:
                top = max(hh for h0, h1, _, hh in holes if h0 < u1 and h1 > u)
                fr.rect("Clad", u, u1, top, h - 4, 0.05)
            u = u1
        fr.rect("Clerestory", 0, fr.w, h - 4, h, 0.05, uv=(0, 0, fr.w / 6, 1))
        fr.box("Concrete", -0.2, fr.w + 0.2, 0, 0.6, 0, 0.5)
        # colliders: the wall full height, open at its doors
        cuts = sorted(doors[side])
        lo = 0.0
        for c0, c1 in cuts + [(fr.w, fr.w)]:
            if c0 > lo:
                a, b = fr.p(lo, 0, 0), fr.p(c0, h, -0.4)
                T.solid(g, min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), 0, h)
            if c1 > c0:
                a, b = fr.p(c0, 16 if c1 - c0 > 10 else 8.5, 0), fr.p(c1, h, -0.4)
                T.solid(g, min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), a.z, h)
                mid = fr.p((c0 + c1) / 2, 0, 0)
                ENTRANCES.append((g, mid, (c1 - c0) / 2))
            lo = c1
        # a roller door half up in the first opening on the front
        if side == "S":
            u0, u1 = doors["S"][0]
            for k in range(12):
                z = 9.0 + k * 0.6
                fr.box("Shutter", u0, u1, z, z + 0.55, -0.6, -0.4)
            fr.box("Shutter", u0 - 0.3, u1 + 0.3, 16, 17.4, -0.8, -0.2)
    # the roof: sheets on purlins, rooflights (some broken), the ridge
    for s in (-1, 1):
        y0 = -d - 1
        while y0 < d:
            y1 = min(d + 1, y0 + 6)
            broken = rng.random() < 0.15
            mat = "Rooflight" if (int((y0 + d) / 6) % 3 == 1) else "Clad"
            if not broken:
                T.quad(g, mat, [(s * (w + 1), y0, h - 0.4), (0, y0, ridge), (0, y1, ridge), (s * (w + 1), y1, h - 0.4)], (0, y0, h - 6))
            y0 = y1
    # gable ends
    for y, sgn in ((-d, -1), (d, 1)):
        T.tri(g, "Clad", (-w, y, h), (w, y, h), (0, y, ridge), (0, y - sgn * 5, h))
    box(g, "Concrete", -w, w, -d, d, 0, 0.3, solid=False)
    T.solid(g, -w, w, -d, d, h, ridge)
    # inside: pallet racking, pallets and crates, a forklift, a site office
    for row, x in enumerate((-w + 6, -w + 16, w - 16, w - 6)):
        for y in (-30.0, -14.0, 2.0, 18.0):
            for sx in (-1.6, 1.6):
                for sy in (-6.8, 6.8):
                    box(g, "Rack", x + sx - 0.15, x + sx + 0.15, y + sy - 0.15, y + sy + 0.15, 0, 14, solid=False)
            for z in (0.4, 5.0, 9.6, 14.0):
                box(g, "RackBeam", x - 1.8, x + 1.8, y - 7.0, y + 7.0, z, z + 0.3, solid=False)
                for k in range(3):
                    if rng.random() < 0.75 and z < 14:
                        py = y - 4.6 + k * 4.6
                        box(g, "Pallet", x - 1.5, x + 1.5, py - 2.0, py + 2.0, z + 0.3, z + 0.8, solid=False)
                        if rng.random() < 0.7:
                            box(g, "Carton", x - 1.3, x + 1.3, py - 1.8, py + 1.8, z + 0.8, z + rng.uniform(2.0, 3.6), solid=False)
            T.solid(g, x - 1.8, x + 1.8, y - 7.0, y + 7.0, 0, 14)
        if row in (1, 2):
            spot(g, "crate", (x + (2.6 if row == 1 else -2.6), -14.0, 1.2), ((1 if row == 1 else -1), 0, 0), (3.0, 2.4))
    # a forklift left by the door
    fx, fy = 14.0, -36.0
    box(g, "Forklift", fx - 1.6, fx + 1.6, fy - 2.4, fy + 2.4, 0.6, 3.2)
    box(g, "Forklift", fx - 1.5, fx + 1.5, fy - 1.0, fy + 2.0, 3.2, 3.4, solid=False)
    for sx in (-1.4, 1.4):
        B.tube(g, "Steel", (fx + sx, fy - 2.4, 0.1), (fx + sx, fy - 2.4, 6.0), 0.12, 0.12, 6)
        B.tube(g, "Steel", (fx + sx, fy + 1.0, 3.4), (fx + sx, fy + 2.0, 6.4), 0.1, 0.1, 6)
        box(g, "Steel", fx + sx - 0.15, fx + sx + 0.15, fy - 5.0, fy - 2.6, 0.1, 0.3, solid=False)
    for sx in (-1.5, 1.5):
        for sy in (-1.6, 1.6):
            B.tube(g, "Dark", (fx + sx * 1.1, fy + sy, 0.6), (fx + sx * 1.25, fy + sy, 0.6), 0.6, 0.6, 10)
    # site office: a portacabin with a desk and a filing cabinet
    ox, oy = w - 8, d - 9
    box(g, "Portacabin", ox - 6, ox + 6, oy - 5, oy - 4.7, 0.3, 8.0)
    box(g, "Portacabin", ox - 6, ox - 5.7, oy - 5, oy + 5, 0.3, 8.0)
    box(g, "Portacabin", ox - 6, ox + 6, oy - 5, oy + 5, 8.0, 8.4)
    box(g, "Furn", ox - 3, ox + 1, oy - 1, oy + 1, 0.3, 2.8)
    box(g, "Steel", ox + 3, ox + 5, oy - 1, oy + 1.4, 0.3, 4.6)
    spot(g, "desk", (ox - 1, oy - 2.2, 1.6), (0, -1, 0), (4.0, 2.4))
    spot(g, "filing", (ox + 4, oy - 2.0, 2.2), (0, -1, 0), (2.0, 4.0))


# ------------------------------------------------------------------ the mall atrium

def mall(g):
    """Two levels of shops round a long atrium under a glass roof grid."""
    w, d = 70.0, 46.0  # half sizes
    fh = 16.0
    roof = 2 * fh + 10
    aw, ad = 48.0, 16.0  # the atrium void's half sizes
    SIZES[g] = (2 * w, 2 * d, roof + 4)
    # outer walls in render with shop windows at street level
    faces = {
        "S": B.Fr(g, (-w, -d, 0), (0, -1, 0), 2 * w), "N": B.Fr(g, (w, d, 0), (0, 1, 0), 2 * w),
        "E": B.Fr(g, (w, -d, 0), (1, 0, 0), 2 * d), "W": B.Fr(g, (-w, d, 0), (-1, 0, 0), 2 * d),
    }
    for side, fr in faces.items():
        holes = []
        mid = fr.w / 2
        if side in ("S", "N"):
            holes.append((mid - 8, mid + 8, 0.3, 11.0))  # the main entrances
        if side in ("E", "W"):
            holes.append((mid - 6, mid + 6, 0.3, 10.0))
        rows = [(0.3, 11.0, [(h[0], h[1]) for h in holes])]
        fr.wall("Render", roof - 8, rows, foot=0.0)
        for h0, h1, v0, v1 in holes:
            fr.reveal("Render", h0, h1, v0, v1, 1.0)
            fr.box("Steel", h0 - 0.6, h1 + 0.6, v1, v1 + 1.4, 0, 3.0)  # canopy
            ENTRANCES.append((g, fr.p((h0 + h1) / 2, 0, 0), (h1 - h0) / 2))
        fr.box("Stone", -0.3, fr.w + 0.3, 0, 1.2, 0, 0.6)
        fr.box("Stone", -0.3, fr.w + 0.3, fh - 0.6, fh + 0.6, 0, 0.8)
        fr.box("Stone", -0.3, fr.w + 0.3, roof - 9, roof - 8, 0, 1.2)
        cuts = sorted((h0, h1, v1) for h0, h1, v0, v1 in holes)
        lo = 0.0
        for c0, c1, top in cuts + [(fr.w, fr.w, 0)]:
            if c0 > lo:
                a, b = fr.p(lo, 0, 0), fr.p(c0, 0, -1.0)
                T.solid(g, min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), 0, roof - 8)
            if c1 > c0:
                a, b = fr.p(c0, 0, 0), fr.p(c1, 0, -1.0)
                T.solid(g, min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), top, roof - 8)
            lo = c1
    # floors: ground (terrazzo), the upper gallery level round the void, the roof deck round the glass
    box(g, "Terrazzo", -w, w, -d, d, 0, 0.3, solid=False)
    for (x0, x1, y0, y1) in ((-w, w, -d, -ad), (-w, w, ad, d), (-w, -aw, -ad, ad), (aw, w, -ad, ad)):
        box(g, "Terrazzo", x0, x1, y0, y1, fh - 0.6, fh)
        box(g, "Ceiling", x0, x1, y0, y1, fh - 1.4, fh - 0.6, solid=False)
        box(g, "Slab", x0, x1, y0, y1, roof - 9, roof - 8)
    # gallery balustrades with steel handrails round the void
    for (x0, x1, y0, y1) in ((-aw, aw, -ad - 0.3, -ad + 0.3), (-aw, aw, ad - 0.3, ad + 0.3), (-aw - 0.3, -aw + 0.3, -ad, ad), (aw - 0.3, aw + 0.3, -ad, ad)):
        box(g, "Glass", x0, x1, y0, y1, fh, fh + 3.4, solid=True)
        box(g, "Steel", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, fh + 3.4, fh + 3.7, solid=False)
    # columns round the void
    for x in range(int(-aw), int(aw) + 1, 16):
        for y in (-ad - 1.2, ad + 1.2):
            box(g, "Stone", x - 0.9, x + 0.9, y - 0.9, y + 0.9, 0, roof - 8)
    # the glass roof over the void: a steel grid, panes in it, a third of them gone
    gz = roof - 8
    for x in range(int(-aw), int(aw) + 1, 4):
        B.block(g, "Steel", (x, 0, gz + 4), (0.3, ad * 2 + 2, 0.5))
    for y in range(int(-ad), int(ad) + 1, 4):
        B.block(g, "Steel", (0, y, gz + 4), (aw * 2 + 2, 0.3, 0.5))
    for k, yy in enumerate((-ad - 0.5, ad + 0.5)):
        box(g, "Steel", -aw - 1, aw + 1, yy - 0.5, yy + 0.5, gz, gz + 4.2, solid=False)
    x = -aw
    while x < aw - 0.1:
        y = -ad
        while y < ad - 0.1:
            if rng.random() > 0.33:
                B.add(g, "RoofGlass", [(x + 0.15, y + 0.15, gz + 4.1), (x + 3.85, y + 0.15, gz + 4.1), (x + 3.85, y + 3.85, gz + 4.1), (x + 0.15, y + 3.85, gz + 4.1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
                B.add(g, "RoofGlass", [(x + 0.15, y + 3.85, gz + 4.1), (x + 3.85, y + 3.85, gz + 4.1), (x + 3.85, y + 0.15, gz + 4.1), (x + 0.15, y + 0.15, gz + 4.1)], [(0, 1), (1, 1), (1, 0), (0, 0)])
            y += 4
        x += 4
    # shopfronts on both levels facing the void: piers, signs, glazing (some smashed), dark shops
    for level, z0 in enumerate((0.3, fh)):
        for side in (-1, 1):
            y = side * (ad + 3.5)
            x = -w + 6
            while x < w - 10:
                sw = rng.choice((10.0, 12.0, 14.0))
                if x + sw > w - 6:
                    break
                fx0, fx1 = x, x + sw
                # piers and a fascia sign
                box(g, "Stone", fx0, fx0 + 1.0, y - 0.6, y + 0.6, z0, z0 + fh - 1.4)
                box(g, "Fascia", fx0 + 1.0, fx1, y - 0.5, y + 0.5, z0 + 10.5, z0 + 12.5, solid=False)
                # glazing or a shutter
                if rng.random() < 0.25:
                    for k in range(14):
                        zz = z0 + 0.4 + k * 0.7
                        box(g, "Shutter", fx0 + 1.0, fx1, y - 0.2, y + 0.2, zz, zz + 0.65, solid=False)
                    T.solid(g, fx0 + 1.0, fx1, y - 0.3, y + 0.3, z0, z0 + 10.5)
                elif rng.random() < 0.5:
                    box(g, "Shopfront", fx0 + 1.0, fx1, y - 0.1, y + 0.1, z0, z0 + 10.5, solid=True)
                # the shop behind: dark, shelving along its walls, a counter
                back = side * (d - 1)
                ya, yb = sorted((y, back))
                box(g, "ShopDark", fx0 + 1, fx1, ya, yb, z0 + fh - 2.2, z0 + fh - 1.4, solid=False)
                for kk in range(2):
                    sx = fx0 + 2 + kk * (sw - 4)
                    sa, sb = sorted((y + side * 2, back - side * 0.5))
                    box(g, "Furn", sx - 0.6, sx + 0.6, sa, sb, z0, z0 + 7.0, solid=True)
                cy = y + side * 6
                box(g, "Furn", fx0 + 3, fx1 - 3, cy - 0.8, cy + 0.8, z0, z0 + 3.6, solid=True)
                if rng.random() < 0.5:
                    spot(g, rng.choice(("counter", "shop_shelves")), ((fx0 + fx1) / 2, cy - side * 1.6, z0 + 1.8), (0, -side, 0), (sw - 6, 3.0))
                x = fx1
        # shop dividing walls
        for side in (-1, 1):
            y0, y1 = sorted((side * (ad + 3.5), side * (d - 1)))
            x = -w + 6
            while x < w - 6:
                box(g, "Render", x - 0.3, x + 0.3, y0, y1, z0, z0 + fh - 1.4)
                x += 12
    # two escalators (stalled) and a stair up to the gallery at the ends of the void
    for k, x in enumerate((-aw + 10, aw - 10)):
        sgn = 1 if k == 0 else -1
        x0 = x - 2.5
        run = 26.0
        y0 = -ad + 2
        steps = 20
        for s_ in range(steps):
            z = (s_ + 1) * fh / steps
            yy = y0 + s_ * run / steps
            box(g, "Steel", x0, x0 + 5, yy, yy + run / steps + 0.05, z - 0.4, z, solid=False)
        a = Vector((x0 + 2.5, y0, 0))
        b = Vector((x0 + 2.5, y0 + run, fh))
        along = (b - a)
        pitch = math.atan2(fh, run)
        T.colliders.append((g, ((a + b) / 2).to_tuple(), (5.0, along.length, 0.6), -pitch))
        for sx in (x0 - 0.3, x0 + 5.3):
            T.obox(g, "Glass", Vector((sx, y0 + run / 2, fh / 2 + 1.6)), Vector((0, 0, 0)) + Vector((0.08, 0, 0)), (b - a) / 2, Vector((0, -math.sin(pitch), math.cos(pitch))) * 1.4)
            B.tube(g, "Rubber", (sx, y0, 3.2), (sx, y0 + run, fh + 3.2), 0.18, 0.18, 6)
    # the atrium floor: planters gone wild, benches, a dry fountain, debris, fallen glass
    for k, (px, py) in enumerate(((-30, -8), (-30, 8), (30, -8), (30, 8), (-10, 0), (10, 0))):
        box(g, "Stone", px - 4, px + 4, py - 3, py + 3, 0, 2.2)
        box(g, "Soil", px - 3.6, px + 3.6, py - 2.6, py + 2.6, 2.2, 2.4, solid=False)
        leaves(g, (px, py, 6.5 + rng.uniform(-1, 2)), rng.uniform(3.0, 4.4), 420)
        B.tube(g, "Bark", (px, py, 2.2), (px + rng.uniform(-1, 1), py + rng.uniform(-1, 1), 6.0), 0.4, 0.25, 7)
        for _ in range(3):
            a = Vector((px, py, 5.0))
            bb = a + Vector((rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(1, 4)))
            B.tube(g, "Bark", tuple(a), tuple(bb), 0.2, 0.08, 5)
        leaves(g, (px + rng.uniform(-2, 2), py + rng.uniform(-2, 2), 2.8), 1.6, 120)
    for k in range(8):
        bx, by = rng.uniform(-40, 40), rng.choice((-12, 12))
        box(g, "Wood", bx - 3, bx + 3, by - 0.8, by + 0.8, 1.4, 1.8, solid=False)
        for sx in (-2.4, 2.4):
            box(g, "Steel", bx + sx - 0.2, bx + sx + 0.2, by - 0.6, by + 0.6, 0, 1.4, solid=False)
    n = 24
    for i in range(n):
        a0, a1 = i * math.tau / n, (i + 1) * math.tau / n
        for r0, r1, z in ((7.0, 7.8, 1.8),):
            p = [(math.cos(a0) * r0, math.sin(a0) * r0), (math.cos(a1) * r0, math.sin(a1) * r0), (math.cos(a1) * r1, math.sin(a1) * r1), (math.cos(a0) * r1, math.sin(a0) * r1)]
            B.add(g, "Stone", [(x, y, z) for x, y in p], [(0, 0), (1, 0), (1, 1), (0, 1)])
            B.add(g, "Stone", [(p[3][0], p[3][1], 0), (p[2][0], p[2][1], 0), (p[2][0], p[2][1], z), (p[3][0], p[3][1], z)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    T.solid(g, -7.8, 7.8, -7.8, 7.8, 0, 1.8)
    B.add(g, "Puddle", [(-7, -7, 0.6), (7, -7, 0.6), (7, 7, 0.6), (-7, 7, 0.6)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    leaves(g, (0, 0, 1.2), 3.0, 160, cells=[11, 12, 13, 14, 15])
    for _ in range(90):
        s = rng.uniform(0.3, 1.2)
        mat = rng.choice(("Glass", "Stone", "Slab", "Steel"))
        RL.rock(B.add, g, mat, (rng.uniform(-aw, aw), rng.uniform(-ad, ad), s * 0.15), (s * 1.4, s, s * (0.1 if mat == "Glass" else 0.4)), rng)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    T.colliders.clear()
    tower("TowerGlassA", 30.0, 26.0, 18)
    tower("TowerGlassB", 24.0, 24.0, 14, sheared=True)
    warehouse("Warehouse")
    mall("MallAtrium")
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as H

    objs = H.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    layout()
    out = os.path.join(ROOT, "assets", "export", "District_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "District_Kit.blend"))
    counts = {}
    for c in T.colliders:
        counts[c[0]] = counts.get(c[0], 0) + 1
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs), "colliders": counts, "loot": len(LOOT)})


def layout():
    def R(p):
        return f"Vector3.new({-p[0]:.3f}, {p[2]:.3f}, {p[1]:.3f})"

    def Rs(s):
        return f"Vector3.new({s[0]:.3f}, {s[2]:.3f}, {s[1]:.3f})"

    L = ["--!strict", "-- Generated by assets/blender/scripts/build_district.py. Don't edit by hand.",
         "-- The same schema as CityBuildingsLayout: footprint (X by Z) and height per building, its colliders",
         "-- (pitch about X), search spots and ways in, from its pivot in Roblox axes. The front is -Z.", "",
         "local Layout = {}", "", "Layout.BUILDINGS = table.freeze({"]
    for name, (sx, sy, sz) in SIZES.items():
        L.append(f"\t{name} = {{ size = Vector3.new({sx:.1f}, {sz:.2f}, {sy:.1f}) }},")
    L += ["} :: { [string]: { size: Vector3 } })", "", "Layout.COLLIDERS = table.freeze({"]
    for asset, c, s, pitch in T.colliders:
        extra = f", pitch = {pitch:.4f}" if pitch else ""
        L.append(f'\t{{ asset = "{asset}", position = {R(c)}, size = {Rs(s)}{extra} }},')
    L += ["} :: { { asset: string, position: Vector3, size: Vector3, pitch: number?, yaw: number? } })", "", "Layout.LOOT = table.freeze({"]
    for asset, kind, at, facing, (w, h) in LOOT:
        L.append(f'\t{{ asset = "{asset}", kind = "{kind}", position = {R(at)}, facing = {R(facing)}, size = Vector2.new({w:.2f}, {h:.2f}) }},')
    L += ["} :: { { asset: string, kind: string, position: Vector3, facing: Vector3, size: Vector2 } })", "", "Layout.ENTRANCES = table.freeze({"]
    for asset, at, radius in ENTRANCES:
        L.append(f'\t{{ asset = "{asset}", position = {R(at)}, radius = {radius:.2f} }},')
    L += ["} :: { { asset: string, position: Vector3, radius: number } })", "", "return table.freeze(Layout)", ""]
    with open(os.path.join(ROOT, "src", "shared", "Config", "DistrictLayout.luau"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L))


if __name__ == "__main__":
    main()
