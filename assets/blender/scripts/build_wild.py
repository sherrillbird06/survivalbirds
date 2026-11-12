"""Builds the wild kit: forest pieces, and three small locations with insides that tell a story.

    blender -b --factory-startup --python assets/blender/scripts/build_wild.py -- .

Studs, origin at the bottom centre. Meshes are "<Asset>_<Material>"; materials live in
scripts/studio/import_wild.luau. In Roblox X = -x, Y = z, Z = y (the FBX import turns the scene),
which `layout()` writes out as colliders, breakable panes and loot spots in
src/shared/Config/WildLayout.luau. The forest's foliage uses assets/textures/wild/Atlas_Wild.png:
fern frond on u 0-0.5, leaf sprays on u 0.5-1.

Outputs assets/export/Wild_Kit.fbx, previews and assets/blender/Wild_Kit.blend.
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else os.getcwd()
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews")
NAME = "Wild_Kit"
UV_STUDS = 8.0
# studs per texture tile, by material
TILE = {'Siding': 5, 'Sheath': 6, 'Shingle': 12, 'Brick': 8, 'Plaster': 8, 'Birch': 6, 'Bark': 7, 'Log': 6, 'Plank': 6, 'Rust': 10, 'Stone': 10, 'Moss': 8, 'Rock': 14, 'Concrete': 16, 'Block': 8, 'Cloth': 5, 'Tarp': 5, 'Metal': 4, 'Paint': 4, 'Trim': 4, 'Char': 4}
rng = random.Random(1919)

pieces = {}
SMOOTH = set()
OWN_UV = set()  # meshes that already have their UVs
colliders = []  # (asset, centre, size)
panes = []  # (asset, centre, size)
loot = []  # (asset, centre, yaw)

PREVIEW = {
    "Bark": (0.13, 0.1, 0.08),
    "Leaves": (0.14, 0.2, 0.08),
    "Fern": (0.14, 0.22, 0.09),
    "Moss": (0.2, 0.26, 0.1),
    "Rock": (0.25, 0.25, 0.23),
    "Log": (0.2, 0.15, 0.1),
    "Plank": (0.26, 0.2, 0.14),
    "Rust": (0.28, 0.15, 0.09),
    "Stone": (0.3, 0.29, 0.27),
    "Trim": (0.2, 0.19, 0.17),
    "Cloth": (0.2, 0.2, 0.14),
    "Tarp": (0.16, 0.18, 0.12),
    "Metal": (0.16, 0.16, 0.16),
    "Char": (0.03, 0.03, 0.03),
    "Ash": (0.3, 0.3, 0.29),
    "Concrete": (0.34, 0.33, 0.3),
    "Block": (0.3, 0.29, 0.26),
    "Paint": (0.34, 0.28, 0.2),
    "Rope": (0.3, 0.26, 0.18),
    "Siding": (0.36, 0.36, 0.3),
    "Sheath": (0.1, 0.09, 0.07),
    "Shingle": (0.09, 0.09, 0.09),
    "Brick": (0.3, 0.15, 0.1),
    "Plaster": (0.4, 0.38, 0.34),
    "Birch": (0.5, 0.5, 0.46),
    "Needles": (0.08, 0.14, 0.09),
    "Ivy": (0.1, 0.2, 0.08),
    "Grass": (0.2, 0.26, 0.1),
    "Bramble": (0.1, 0.16, 0.08),
    "Litter": (0.2, 0.14, 0.08),
    "MossCard": (0.14, 0.22, 0.08),
    "Marker": (1, 0, 1),
}


def matrix(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


def commit(key, bm, transform=None, smooth=False, keep_uv=False):
    if transform is not None:
        bmesh.ops.transform(bm, matrix=transform, verts=bm.verts)
    mesh = bpy.data.meshes.new(key)
    bm.to_mesh(mesh)
    bm.free()
    pieces.setdefault(key, []).append(mesh)
    if smooth:
        SMOOTH.add(key)
    if keep_uv:
        OWN_UV.add(mesh.name)


def tile_of(key):
    return TILE.get(key.split("_", 1)[1], UV_STUDS)


def grain_box(bm, size, tile):
    """Wood UVs that run along a beam's length, whichever way the beam ends up facing."""
    uv = bm.loops.layers.uv.new("UVMap")
    long_axis = max(range(3), key=lambda i: size[i])
    for face in bm.faces:
        normal_axis = max(range(3), key=lambda i: abs(face.normal[i]))
        if normal_axis == long_axis:
            a, b = [i for i in range(3) if i != long_axis]
        else:
            a = long_axis
            b = next(i for i in range(3) if i != long_axis and i != normal_axis)
        for loop in face.loops:
            loop[uv].uv = (loop.vert.co[a] / tile, loop.vert.co[b] / tile)


def grain_cylinder(bm, radius, tile, along_u):
    """Grain down the length of a log (along_u) or a bark's ridges (not), wrapped round it."""
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        if abs(face.normal.z) > 0.7:
            for loop in face.loops:
                loop[uv].uv = (loop.vert.co.x / tile, loop.vert.co.y / tile)
            continue
        angles = [math.atan2(loop.vert.co.y, loop.vert.co.x) for loop in face.loops]
        if max(angles) - min(angles) > math.pi:
            angles = [a + math.tau if a < 0 else a for a in angles]
        for loop, angle in zip(face.loops, angles):
            around = angle * radius / tile
            length = loop.vert.co.z / tile
            loop[uv].uv = (length, around) if along_u else (around, length)


def box(key, size, loc, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    beam = key.endswith("_Log")
    if beam:
        bm.normal_update()
        grain_box(bm, size, tile_of(key))
    commit(key, bm, matrix(loc, rot), keep_uv=beam)


def cyl(key, r1, r2, depth, loc, rot=(0, 0, 0), segments=10, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    grained = key.endswith("_Log") or key.endswith("_Bark")
    if grained:
        bm.normal_update()
        grain_cylinder(bm, (r1 + r2) / 2, tile_of(key), key.endswith("_Log"))
    commit(key, bm, matrix(loc, rot), smooth, keep_uv=grained)


def between(key, a, b, r1, r2=None, segments=8):
    a, b = Vector(a), Vector(b)
    d = b - a
    rotation = d.to_track_quat("Z", "Y").to_euler()
    cyl(key, r1, r2 if r2 is not None else r1, d.length, (a + b) / 2, tuple(rotation), segments)


def lump(key, radius, loc, scale=(1, 1, 1), subdivisions=2, jitter=0.2, rot=(0, 0, 0), flat_below=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    seed = Vector((rng.random(), rng.random(), rng.random())) * 60
    for v in bm.verts:
        v.co *= 1 + jitter * noise.noise(v.co * 1.6 / radius + seed) + jitter * 0.4 * noise.noise(v.co * 4 / radius + seed)
        if flat_below is not None and v.co.z < flat_below:
            v.co.z = flat_below
    commit(key, bm, matrix(loc, rot, scale), smooth=True)


def card(key, corners, uvs):
    """A flat quad with its own UVs, both sides."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for order in (corners, list(reversed(corners))):
        verts = [bm.verts.new(c) for c in order]
        face = bm.faces.new(verts)
        coords = uvs if order is corners else list(reversed(uvs))
        for loop, value in zip(face.loops, coords):
            loop[uv].uv = value
    commit(key, bm, keep_uv=True)


# --- the forest -------------------------------------------------------------------------------
# Trees are grown, not stamped: each variant has its own seed, a trunk that swells into real
# roots, limbs that fork and wander, and foliage only on the twigs, so there's sky through it.


def cell(col, row, inset=0.006):
    """UVs of one atlas cell (3 x 3, row 0 is the top of the image): u0, v0, u1, v1 with v0 at the
    bottom of the painted cell."""
    return (col / 3 + inset, 1 - (row + 1) / 3 + inset, (col + 1) / 3 - inset, 1 - row / 3 - inset)


FERN, OAK, BOUGH = cell(0, 0), cell(1, 0), cell(2, 0)
BIRCH, IVY, GRASS = cell(0, 1), cell(1, 1), cell(2, 1)
LITTER, MOSS, BRAMBLE = cell(0, 2), cell(1, 2), cell(2, 2)
Z = Vector((0, 0, 1))


def leaf_card(key, centre, size, uv, tilt=1.0, aspect=1.0):
    """A square of leaves in a random direction, base low and top high, so it reads upright."""
    centre = Vector(centre)
    a = rng.uniform(0, math.tau)
    lean = rng.uniform(-tilt, tilt)
    u = Vector((math.cos(a), math.sin(a), 0)) * size / 2
    v = Vector((-math.sin(a) * math.sin(lean), math.cos(a) * math.sin(lean), math.cos(lean))) * size * aspect / 2
    u0, v0, u1, v1 = uv
    card(key, [centre - u - v, centre + u - v, centre + u + v, centre - u + v], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def grown_trunk(key, height, radius, top_radius, sway, roots=6, flare=2.3, rings=14, sides=14):
    """A swept trunk: root buttresses at the ground, spiralling slightly, narrowing to the top.
    Returns its centre line."""
    bm = bmesh.new()
    seed = rng.uniform(0, 100)
    grid, line = [], []
    twist = rng.uniform(-0.5, 0.5)
    for r in range(rings + 1):
        t = r / rings
        z = (t**1.25) * height - (1.5 if r == 0 else 0)
        centre = Vector((math.sin(t * 2.3 + seed) * sway * t, math.cos(t * 1.7 + seed) * sway * t, z))
        line.append(centre)
        rad = radius + (top_radius - radius) * t
        reach = max(0.0, 1 - max(z, 0) / (radius * 2.6)) ** 2.2
        ring = []
        for s in range(sides):
            a = s / sides * math.tau
            lobes = max(0.0, math.cos((a + twist * t) * roots + seed)) ** 2
            bark = 1 + 0.05 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 0.2 + seed)))
            this = rad * bark * (1 + 0.07 * lobes) + reach * radius * flare * lobes
            ring.append(bm.verts.new((centre.x + math.cos(a) * this, centre.y + math.sin(a) * this, z)))
        grid.append(ring)
    for r in range(rings):
        for s in range(sides):
            bm.faces.new((grid[r][s], grid[r][(s + 1) % sides], grid[r + 1][(s + 1) % sides], grid[r + 1][s]))
    bm.faces.new(list(reversed(grid[0])))
    bm.faces.new(grid[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    grain_cylinder(bm, (radius + top_radius) / 2, tile_of(key), False)
    commit(key, bm, smooth=True, keep_uv=True)
    # real roots running out over the ground from the buttresses
    for k in range(roots):
        a = (k * math.tau - seed) / roots + rng.uniform(-0.1, 0.1)
        start = Vector((math.cos(a) * radius * 1.2, math.sin(a) * radius * 1.2, 0.5))
        p = start
        out = radius * rng.uniform(1.6, 2.8)
        for step in range(3):
            q = p + Vector((math.cos(a), math.sin(a), 0)) * out / 3 + Vector((0, 0, -0.5 if step == 2 else -0.15))
            a += rng.uniform(-0.4, 0.4)
            between(key, p, q, radius * 0.42 * (1 - step * 0.26), radius * 0.42 * (1 - (step + 1) * 0.26), 7)
            p = q
    return line


def limb(key, start, direction, length, radius, level, tips, droop=0.0, up=0.18, forks=(3, 2, 2)):
    """A limb in three bends, forking at its end; the last forks are the twigs that carry leaves."""
    d = direction.normalized()
    p = Vector(start)
    for k in range(3):
        q = p + d * (length / 3)
        q += Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.5))) * length * 0.05
        r0 = radius * (1 - 0.22 * k / 3)
        r1 = radius * (1 - 0.22 * (k + 1) / 3)
        between(key, p, q, r0, r1, 7 if level == 0 else (5 if level == 1 else 4))
        p = q
        d = (d + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), up - droop))).normalized()
    if level >= len(forks):
        tips.append((p.copy(), d.copy()))
        return
    for _ in range(forks[level]):
        a = rng.uniform(0, math.tau)
        nd = d + Vector((math.cos(a), math.sin(a), rng.uniform(-0.15, 0.4))) * rng.uniform(0.55, 0.95)
        limb(key, p, nd, length * rng.uniform(0.58, 0.8), radius * 0.62, level + 1, tips, droop, up, forks)


def oak(asset, seed, height, radius, spread, main=6, ivy_up=0.0):
    rng.seed(seed)
    bark, leaves = f"{asset}_Bark", f"{asset}_Leaves"
    line = grown_trunk(bark, height * 0.48, radius, radius * 0.56, height * 0.03)
    tips = []
    fork = line[-1]
    # heavy limbs from a fork, and two lower ones that lift out sideways
    for k in range(main):
        a = k * math.tau / main + rng.uniform(-0.35, 0.35)
        direction = Vector((math.cos(a), math.sin(a), rng.uniform(0.55, 1.15)))
        limb(bark, fork - Z * rng.uniform(0, height * 0.05), direction, spread * rng.uniform(0.62, 0.82), radius * 0.36, 0, tips)
    for _ in range(2):
        a = rng.uniform(0, math.tau)
        limb(bark, line[len(line) // 2 + 3], Vector((math.cos(a), math.sin(a), 0.32)), spread * 0.68, radius * 0.24, 1, tips, droop=0.08)
    for tip, d in tips:
        for _ in range(5):
            offset = Vector((rng.uniform(-3.4, 3.4), rng.uniform(-3.4, 3.4), rng.uniform(-2.4, 2.8)))
            leaf_card(leaves, tip + offset, rng.uniform(6.5, 10.5), OAK)
    climb_ivy(asset, line, radius, ivy_up)


def birch(asset, seed, height, radius, lean):
    """Thin and pale, often in a clump, with fine hanging twigs: nothing like the oaks."""
    rng.seed(seed)
    key, leaves = f"{asset}_Birch", f"{asset}_Leaves"
    line = grown_trunk(key, height * 0.74, radius, radius * 0.34, lean, roots=4, flare=1.1, rings=12, sides=10)
    tips = []
    for k in range(10):
        t = 0.42 + 0.58 * k / 9
        at = line[min(len(line) - 1, int(t * (len(line) - 1)))]
        a = k * 2.4 + rng.uniform(-0.3, 0.3)
        direction = Vector((math.cos(a), math.sin(a), 0.75 + t * 0.6))
        limb(key, at, direction, height * rng.uniform(0.15, 0.28) * (1.25 - t * 0.5), radius * 0.2, 1, tips, droop=0.16, up=0.05, forks=(2, 3, 2))
    for tip, d in tips:
        for _ in range(3):
            offset = Vector((rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(-3, 1.2)))
            leaf_card(leaves, tip + offset, rng.uniform(4.5, 7), BIRCH, tilt=0.45)


def spruce(asset, seed, height, radius):
    """Whorls of boughs that shorten up the trunk and hang their sprays: a real conifer outline."""
    rng.seed(seed)
    bark, leaves = f"{asset}_Bark", f"{asset}_Needles"
    line = grown_trunk(bark, height, radius, radius * 0.06, height * 0.012, roots=5, flare=1.5, rings=16)
    whorls = int(height / 5.2)
    u0, v0, u1, v1 = BOUGH
    for w in range(whorls):
        t = 0.14 + 0.85 * w / whorls
        at = line[min(len(line) - 1, int((t ** (1 / 1.25)) * (len(line) - 1)))]
        reach = height * 0.27 * (1 - t) ** 0.8 + 1.7
        count = max(4, int(8 * (1 - t * 0.5)))
        offset = rng.uniform(0, math.tau)
        for k in range(count):
            a = offset + k * math.tau / count + rng.uniform(-0.28, 0.28)
            length = reach * rng.uniform(0.76, 1.16)
            out = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-math.sin(a), math.cos(a), 0))
            lift = rng.uniform(-0.12, 0.02) * length
            hang = length * rng.uniform(0.62, 0.86)
            for skew in (-0.2, 0.2):
                tilt = side * skew * length
                root, tip = at, at + out * length + Vector((0, 0, lift))
                card(
                    leaves,
                    [root - tilt * 0.2 - Z * hang * 0.28 + Z * 1.5, tip + tilt - Z * hang * 0.62 + Z, tip + tilt + Z, root + Z * 1.5],
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
                )
            if w < whorls - 3 and k % 2 == 0:
                between(bark, at, at + out * length * 0.6 + Vector((0, 0, lift * 0.5)), radius * 0.1, 0.06, 4)


def snag(asset, seed, height, radius, ivy_up):
    """Dead and snapped: a jagged top, bare branches with no twigs, ivy already climbing it."""
    rng.seed(seed)
    key = f"{asset}_Bark"
    line = grown_trunk(key, height, radius, radius * 0.5, height * 0.05, rings=9)
    top = line[-1]
    for k in range(7):
        a = k * math.tau / 7
        between(key, top + Vector((math.cos(a), math.sin(a), 0)) * radius * 0.34, top + Vector((math.cos(a) * radius * 0.3, math.sin(a) * radius * 0.3, rng.uniform(0.6, height * 0.09))), radius * 0.2, 0.05, 4)
    for _ in range(6):
        at = line[rng.randint(4, len(line) - 1)]
        a = rng.uniform(0, math.tau)
        tips = []
        limb(key, at, Vector((math.cos(a), math.sin(a), rng.uniform(-0.05, 0.75))), height * rng.uniform(0.14, 0.3), radius * 0.17, 1, tips, up=0.05, forks=(2, 2, 1))
    climb_ivy(asset, line, radius, ivy_up)


def climb_ivy(asset, line, radius, up):
    if up <= 0:
        return
    key = f"{asset}_Ivy"
    u0, v0, u1, v1 = IVY
    for i in range(int(up * 30)):
        t = rng.random() * up * rng.random()
        at = line[min(len(line) - 1, int(t * (len(line) - 1)))]
        a = rng.uniform(0, math.tau)
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0)) * rng.uniform(1.6, 2.8)
        rad = radius * (1.02 - t * 0.5) + 0.14
        c = at + out * rad
        h = rng.uniform(2.4, 4.6)
        card(key, [c - side - Z * h, c + side - Z * h, c + side + Z * h, c - side + Z * h], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def frond(key, angle, length, width, droop):
    """An arching frond in five bends, the texture cutting out the leaf shape."""
    u0, v0, u1, v1 = FERN
    dx, dy = math.cos(angle), math.sin(angle)
    nx, ny = -dy, dx
    roll = rng.uniform(-0.35, 0.35)
    steps = 5
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for flip in (False, True):
        rows = []
        for i in range(steps + 1):
            t = i / steps
            out = length * t * (1 - 0.14 * t)
            high = length * droop * (t * 1.25 - t * t * 1.2)
            centre = Vector((dx * out, dy * out, high + 0.06))
            shrink = 1 - 0.45 * t
            s = Vector((nx * width * shrink, ny * width * shrink, roll * width * shrink * 0.6))
            rows.append((bm.verts.new(centre - s), bm.verts.new(centre + s), v0 + (v1 - v0) * t))
        for a, b in zip(rows, rows[1:]):
            quad = [a[0], a[1], b[1], b[0]]
            coords = [(u0, a[2]), (u1, a[2]), (u1, b[2]), (u0, b[2])]
            if flip:
                quad, coords = quad[::-1], coords[::-1]
            face = bm.faces.new(quad)
            for loop, value in zip(face.loops, coords):
                loop[uv].uv = value
    commit(key, bm, smooth=True, keep_uv=True)


def fern_clump(asset, seed, count, length):
    rng.seed(seed)
    for i in range(count):
        frond(
            f"{asset}_Fern",
            i / count * math.tau + rng.uniform(-0.3, 0.3),
            length * rng.uniform(0.7, 1.2),
            length * 0.2,
            rng.uniform(0.75, 1.6),
        )


def grass_clump(asset, seed, tall):
    rng.seed(seed)
    for k in range(4):
        a = k * math.pi / 4 + rng.uniform(-0.2, 0.2)
        half = tall * rng.uniform(0.42, 0.62)
        dx, dy = math.cos(a) * half, math.sin(a) * half
        h = tall * rng.uniform(0.76, 1.12)
        u0, v0, u1, v1 = GRASS
        lean = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * tall * 0.16
        card(
            f"{asset}_Grass",
            [Vector((-dx, -dy, 0)), Vector((dx, dy, 0)), Vector((dx, dy, h)) + lean, Vector((-dx, -dy, h)) + lean],
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
        )


def ground_patch(asset, material, uv, size, seed, cards=3):
    """Lies on the forest floor: a leaf drift or a cushion of moss, lifted so it sits over bumps."""
    rng.seed(seed)
    key = f"{asset}_{material}"
    u0, v0, u1, v1 = uv
    for k in range(cards):
        x, y = rng.uniform(-size * 0.5, size * 0.5), rng.uniform(-size * 0.5, size * 0.5)
        a = rng.uniform(0, math.tau)
        half = size * rng.uniform(0.44, 0.74)
        ux, uy = math.cos(a) * half, math.sin(a) * half
        z = 0.24 + k * 0.05
        card(
            key,
            [
                (x - ux + uy, y - uy - ux, z),
                (x + ux + uy, y + uy - ux, z),
                (x + ux - uy, y + uy + ux, z),
                (x - ux - uy, y - uy + ux, z),
            ],
            [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
        )


def shrub(asset, seed, size):
    """A woody shrub: stems you can see, leaves on the ends of them, darker and thin low down."""
    rng.seed(seed)
    bark, leaves = f"{asset}_Bark", f"{asset}_Leaves"
    tips = []
    for k in range(7):
        a = k * math.tau / 7 + rng.uniform(-0.3, 0.3)
        limb(bark, Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, -0.2)), Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 1)), size * rng.uniform(0.4, 0.62), size * 0.022, 1, tips, up=0.1, forks=(2, 2, 2))
    for tip, d in tips:
        for _ in range(2):
            leaf_card(leaves, tip + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.8))), rng.uniform(3.2, 5), OAK)


def bramble(asset, seed):
    """Arching stems low to the ground, the thing that grows over everything left alone."""
    rng.seed(seed)
    key = f"{asset}_Bramble"
    u0, v0, u1, v1 = BRAMBLE
    for k in range(9):
        a = k * math.tau / 9 + rng.uniform(-0.3, 0.3)
        half = rng.uniform(3.6, 6.2)
        dx, dy = math.cos(a) * half, math.sin(a) * half
        h = rng.uniform(4.4, 7.4)
        tip = Vector((math.cos(a + 1.5), math.sin(a + 1.5), 0)) * rng.uniform(0.8, 2.6)
        card(key, [Vector((-dx, -dy, -0.1)), Vector((dx, dy, -0.1)), Vector((dx, dy, h)) + tip, Vector((-dx, -dy, h)) + tip], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def fallen(asset, seed, length, radius):
    """A trunk come down years ago, torn at one end, root plate up at the other, moss along its back."""
    rng.seed(seed)
    bark, moss, fern = f"{asset}_Bark", f"{asset}_Moss", f"{asset}_Fern"
    rot = (0, math.pi / 2, 0)
    cyl(bark, radius, radius * 0.72, length, (0, 0, radius * 0.72), rot, segments=12)
    for k in range(8):
        a = k * math.tau / 8
        c = Vector((0, math.cos(a), math.sin(a)))
        base = Vector((-length / 2, 0, radius * 0.72)) + c * radius * 0.7
        between(bark, base, base + Vector((rng.uniform(-3.5, -1.6), 0, 0)) + c * radius * rng.uniform(0.5, 1.4), radius * 0.34, 0.12, 5)
    # the root plate, torn out of the ground with its earth still on it
    root = Vector((-length / 2 - 1, 0, radius))
    for k in range(9):
        a = k * math.tau / 9
        out = Vector((0, math.cos(a), math.sin(a)))
        between(bark, root, root + out * radius * rng.uniform(2.2, 3.4) + Vector((rng.uniform(-1.6, 0.6), 0, 0)), radius * 0.28, 0.1, 5)
    for k in range(5):
        x = length * (0.42 - k * 0.2) + rng.uniform(-1, 1)
        lump(moss, radius * 1.1, (x, rng.uniform(-0.2, 0.2), radius * 1.42 - k * 0.04), (2.6, 0.8, 0.26), subdivisions=2, jitter=0.3)
    # torn branch stubs, and a fern growing from the top of it
    for _ in range(4):
        x = rng.uniform(-length * 0.35, length * 0.4)
        a = rng.uniform(0.3, math.pi - 0.3)
        between(bark, (x, 0, radius * 1.1), (x + rng.uniform(-1, 1), math.cos(a) * radius * 2.4, radius * 1.1 + math.sin(a) * radius * 2.2), radius * 0.2, 0.06, 4)
    for k in range(5):
        frond(fern, k * math.tau / 5, 3.2, 0.7, 1.2)


def boulder(asset, seed, radius, stretch):
    rng.seed(seed)
    rock, moss = f"{asset}_Rock", f"{asset}_Moss"
    # sunk well into the ground with a smaller stone beside it, never a ball sat on the surface
    lump(rock, radius, (0, 0, radius * 0.25), (stretch, 0.86, 0.72), subdivisions=3, jitter=0.36)
    lump(rock, radius * 0.5, (radius * 1.15, radius * 0.5, 0), (1, 0.8, 0.64), subdivisions=2, jitter=0.34)
    lump(moss, radius * 0.8, (-radius * 0.15, 0, radius * 0.86), (1.3, 1.0, 0.24), subdivisions=2, jitter=0.3)


def stump(asset, seed):
    rng.seed(seed)
    bark, moss = f"{asset}_Bark", f"{asset}_Moss"
    line = grown_trunk(bark, 3.6, 1.9, 1.5, 0.1, rings=4, flare=1.9)
    top = line[-1]
    for k in range(6):
        a = k * math.tau / 6
        between(bark, top + Vector((math.cos(a), math.sin(a), 0)) * 1.1, top + Vector((math.cos(a) * 1.15, math.sin(a) * 1.15, rng.uniform(0.3, 1.5))), 0.42, 0.07, 4)
    lump(moss, 1.5, (0.2, 0, 3.5), (1.0, 1.0, 0.2), subdivisions=2)


def forest():
    oak("OakA", 11, 62, 3.5, 28, main=6)
    oak("OakB", 12, 54, 3.0, 24, main=5, ivy_up=0.75)
    oak("OakC", 13, 70, 4.2, 31, main=7)
    birch("BirchA", 21, 48, 0.95, 2.2)
    birch("BirchB", 22, 40, 0.8, 3.6)
    spruce("SpruceA", 31, 86, 1.9)
    spruce("SpruceB", 32, 68, 1.5)
    spruce("SpruceC", 33, 96, 2.2)
    snag("SnagA", 41, 36, 1.7, 0.9)
    snag("SnagB", 42, 52, 2.0, 0.0)
    shrub("ShrubA", 51, 9)
    shrub("ShrubB", 52, 6.5)
    bramble("BrambleA", 53)
    fern_clump("FernA", 61, 11, 5.0)
    fern_clump("FernB", 62, 15, 7.5)
    grass_clump("GrassA", 63, 5.5)
    grass_clump("GrassB", 64, 8.5)
    ground_patch("Litter", "Litter", LITTER, 9, 71)
    ground_patch("MossPatch", "MossCard", MOSS, 7, 72, cards=2)
    fallen("LogA", 81, 34, 1.7)
    fallen("LogB", 82, 22, 1.2)
    boulder("RockA", 83, 4.4, 1.25)
    boulder("RockB", 84, 7.2, 1.45)
    stump("StumpA", 85)


# --- locations ------------------------------------------------------------------------------


def solid(asset, x0, x1, y0, y1, z0, z1):
    colliders.append((asset, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0)))


def log_wall(asset, axis, fixed, a0, a1, openings, height, r=0.58, spacing=1.04, shift=0.0):
    """Stacked logs along an axis, broken around door and window openings. Each log is a little
    different. Colliders fill the same runs, plus the lintels and sills."""
    key = f"{asset}_Log"
    layers = int(height / spacing)
    for layer in range(layers):
        z = 1.2 + layer * spacing + r + shift
        runs = [(a0 - 1.0, a1 + 1.0)]
        for o0, o1, z0, z1 in openings:
            if z + r > z0 and z - r < z1:
                split = []
                for s0, s1 in runs:
                    if o0 > s0:
                        split.append((s0, min(o0, s1)))
                    if o1 < s1:
                        split.append((max(o1, s0), s1))
                runs = split
        for s0, s1 in runs:
            if s1 - s0 < 0.3:
                continue
            wob = rng.uniform(-0.05, 0.05)
            radius = r * rng.uniform(0.94, 1.06)
            if axis == "x":
                between(key, (s0, fixed + wob, z), (s1, fixed + wob, z), radius, radius * rng.uniform(0.94, 1.0), 8)
            else:
                between(key, (fixed + wob, s0, z), (fixed + wob, s1, z), radius, radius * rng.uniform(0.94, 1.0), 8)
    # colliders: the solid runs between openings at full height, then above and below each opening
    edges = sorted({a0, a1, *[v for o in openings for v in o[:2]]})
    for s0, s1 in zip(edges, edges[1:]):
        over = [o for o in openings if o[0] <= s0 and o[1] >= s1]
        spans = [(1.2, 1.2 + height)]
        for _, _, z0, z1 in over:
            next_spans = []
            for b0, b1 in spans:
                if z0 > b0:
                    next_spans.append((b0, min(z0, b1)))
                if z1 < b1:
                    next_spans.append((max(z1, b0), b1))
            spans = next_spans
        for b0, b1 in spans:
            if axis == "x":
                solid(asset, s0, s1, fixed - r, fixed + r, b0, b1)
            else:
                solid(asset, fixed - r, fixed + r, s0, s1, b0, b1)


def window_frame(asset, axis, fixed, a0, a1, z0, z1, glass=True):
    trim = f"{asset}_Trim"
    t = 0.26
    mid = (a0 + a1) / 2
    w = a1 - a0
    h = z1 - z0
    if axis == "x":
        for a in (a0, a1, mid):
            box(trim, (t if a != mid else 0.13, t * 2.3, h), (a, fixed, (z0 + z1) / 2))
        for z in (z0, z1, (z0 + z1) / 2):
            box(trim, (w, t * 2.3, t if z != (z0 + z1) / 2 else 0.13), (mid, fixed, z))
        box(trim, (w + 0.8, 1.5, 0.22), (mid, fixed, z0 - 0.15))
        if glass:
            panes.append((asset, (mid, fixed, (z0 + z1) / 2), (w - 0.1, 0.1, h - 0.1)))
    else:
        for a in (a0, a1, mid):
            box(trim, (t * 2.3, t if a != mid else 0.13, h), (fixed, a, (z0 + z1) / 2))
        for z in (z0, z1, (z0 + z1) / 2):
            box(trim, (t * 2.3, w, t if z != (z0 + z1) / 2 else 0.13), (fixed, mid, z))
        box(trim, (1.5, w + 0.8, 0.22), (fixed, mid, z0 - 0.15))
        if glass:
            panes.append((asset, (fixed, mid, (z0 + z1) / 2), (0.1, w - 0.1, h - 0.1)))


def chair(key, x, y, z, yaw=0.0, tipped=False):
    rot = Euler((1.45 if tipped else 0, 0, yaw)).to_matrix().to_4x4()
    origin = Matrix.Translation((x, y, z + (0.9 if tipped else 0)))
    parts = [((1.4, 1.4, 0.14), (0, 0, 1.6))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(((0.14, 0.14, 1.6), (sx * 0.6, sy * 0.6, 0.8)))
    parts.append(((1.4, 0.12, 1.4), (0, 0.65, 2.3)))
    for size, loc in parts:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
        commit(key, bm, origin @ rot @ Matrix.Translation(loc))


def cabin():
    """A hunter's cabin somebody left in a hurry: bed stripped, table laid, one chair knocked over."""
    a = "Cabin"
    w, d, h = 14.0, 10.0, 9.0  # half width, half depth, wall height
    log_wall(a, "x", -d, -w, w, [(-2.2, 2.2, 0, 8.4), (-10.4, -6.4, 4.2, 8), (6.4, 10.4, 4.2, 8)], h)
    log_wall(a, "x", d, -w, w, [(-2, 2, 4.2, 8)], h)
    log_wall(a, "y", -w, -d, d, [(-2, 2, 4.2, 8)], h, shift=0.52)
    log_wall(a, "y", w, -d, d, [], h, shift=0.52)
    window_frame(a, "x", -d, -10.4, -6.4, 4.2, 8)
    window_frame(a, "x", -d, 6.4, 10.4, 4.2, 8, glass=False)  # already smashed
    window_frame(a, "x", d, -2, 2, 4.2, 8)
    window_frame(a, "y", -w, -2, 2, 4.2, 8)
    # door frame, and the door hanging open
    trim = f"{a}_Trim"
    plank = f"{a}_Plank"
    for x in (-2.3, 2.3):
        box(trim, (0.4, 1.5, 8.2), (x, -d, 5.2))
    box(trim, (5, 1.5, 0.4), (0, -d, 9.3))
    door = Matrix.Translation((-2.1, -d - 0.2, 1.2)) @ Euler((0, 0, -1.25)).to_matrix().to_4x4()
    for k in range(6):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.66, 0.16, 7.6), verts=bm.verts)
        commit(plank, bm, door @ Matrix.Translation((0.35 + k * 0.68, 0, 3.8)))
    # stone footing, plank floor, porch and steps
    stone = f"{a}_Stone"
    for x in range(-14, 15, 4):
        for y in (-d, d):
            box(stone, (3.6, 1.6, 3.5), (x + rng.uniform(-0.2, 0.2), y, -0.5), bevel=0.2)
    for y in range(-8, 9, 4):
        for x in (-w, w):
            box(stone, (1.6, 3.6, 3.5), (x, y + rng.uniform(-0.2, 0.2), -0.5), bevel=0.2)
    box(plank, (w * 2, d * 2, 0.3), (0, 0, 1.15))
    solid(a, -w, w, -d, d, 0, 1.3)
    for k in range(18):
        x = -13.3 + k * 1.56
        box(plank, (1.5, 7.2, 0.2), (x, -d - 3.8, 1.1 + rng.uniform(-0.03, 0.03)), (rng.uniform(-0.01, 0.01), 0, 0))
    solid(a, -w, w, -d - 7.4, -d, 0, 1.2)
    for x in (-w + 0.4, -6, 6, w - 0.4):
        box(f"{a}_Log", (0.7, 0.7, 7.4), (x, -d - 7, 4.6))
        box(stone, (1.4, 1.4, 3.2), (x, -d - 7, -0.6), bevel=0.15)
    for k, (z, y) in enumerate(((0.28, 8.2), (0.72, 7.6))):
        box(plank, (5.4, 0.9, 0.2), (0, -d - y - 0.2, z))
    solid(a, -2.7, 2.7, -d - 8.8, -d - 7.4, 0, 0.8)
    # porch roof, one panel down
    rust = f"{a}_Rust"
    for k in range(10):
        x = -13 + k * 2.9
        if k == 7:
            box(rust, (2.8, 8.2, 0.08), (x, -d - 4.9, 5.4), (0.75, 0.3, 0))
            continue
        box(rust, (2.84, 8.6, 0.08), (x, -d - 4.0, 8.9), (0.22, rng.uniform(-0.01, 0.01), 0))
    box(f"{a}_Log", (w * 2, 0.5, 0.5), (0, -d - 7.1, 8.2))
    # gable roof of rusted sheets on rafters, with a hole you can see sky through
    ridge = 16.2
    eave = 1.2 + h + 0.3
    run = d + 2.2
    slope = math.atan2(ridge - eave, run)
    span = run / math.cos(slope) + 0.3
    for side in (-1, 1):
        for k in range(10):
            x = -14.5 + k * 3.2
            if side == 1 and k in (3, 4):
                for j in range(2):
                    box(rust, (3.1, span * 0.3, 0.1), (x, side * (run * (0.12 + j * 0.74)), ridge - (ridge - eave) * (0.12 + j * 0.74)), (-side * slope, 0, rng.uniform(-0.05, 0.05)))
                continue
            box(rust, (3.14, span, 0.1), (x, side * run / 2, (ridge + eave) / 2 + rng.uniform(-0.03, 0.03)), (-side * slope + rng.uniform(-0.012, 0.012), 0, 0))
        for x in (-13.5, -9, -4.5, 0, 4.5, 9, 13.5):
            box(f"{a}_Log", (0.42, span - 0.3, 0.42), (x, side * run / 2, (ridge + eave) / 2 - 0.35), (-side * slope, 0, 0))
    box(f"{a}_Log", (31, 0.6, 0.6), (0, 0, ridge - 0.2))
    for side in (-1, 1):
        box(f"{a}_Log", (w * 2 + 1, 1.1, 1.6), (0, side * d, 10.9))
    # gable ends in vertical boards
    for x_end in (-w, w):
        for k in range(16):
            y = -9.5 + k * 1.27
            top = eave + (ridge - eave) * (1 - abs(y) / run)
            box(plank, (0.2, 1.22, top - eave + 0.3), (x_end, y, (top + eave) / 2 - 0.15))
    # stone chimney on the outside wall
    for k in range(14):
        z = 0.6 + k * 1.3
        taper = 1.0 if k < 7 else 0.68
        box(stone, (2.0 * taper + 0.7, 4.0 * taper, 1.2), (w + 1.7, 3 + rng.uniform(-0.1, 0.1), z), bevel=0.15)
    solid(a, w + 0.6, w + 3, 1, 5, 0, 18)
    # inside: a table still laid, a stripped bed, a stove, shelves, a knocked-over chair
    wood = plank
    box(wood, (5.2, 3.0, 0.2), (-7, 4, 4.0), bevel=0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(wood, (0.24, 0.24, 2.7), (-7 + sx * 2.3, 4 + sy * 1.2, 2.6))
    solid(a, -9.6, -4.4, 2.5, 5.5, 1.3, 4.1)
    metal = f"{a}_Metal"
    for x, y in ((-8.3, 3.5), (-5.8, 4.6)):
        cyl(metal, 0.32, 0.26, 0.09, (x, y, 4.14), segments=10)
    cyl(metal, 0.17, 0.17, 0.42, (-6.9, 3.4, 4.3), segments=10)
    chair(wood, -7.2, 1.7, 1.3, yaw=0.15)
    chair(wood, -3.4, 2.2, 1.3, yaw=2.1, tipped=True)
    # bed: frame and a bare mattress with a dent in it
    box(wood, (7, 3.8, 0.3), (9.5, 7.2, 2.5))
    for x, y in ((6.2, 5.5), (12.8, 5.5), (6.2, 8.9), (12.8, 8.9)):
        box(wood, (0.34, 0.34, 2.4), (x, y, 2.5))
    box(wood, (0.2, 3.8, 2.1), (13, 7.2, 3.3))
    lump(f"{a}_Cloth", 1.0, (9.4, 7.2, 3.0), (3.3, 1.75, 0.34), subdivisions=2, jitter=0.1)
    solid(a, 6, 13, 5.3, 9.1, 1.3, 3.2)
    # cast iron stove with a pipe up through the roof
    box(metal, (2.8, 2.2, 3.2), (11.8, 0.2, 2.9), bevel=0.08)
    box(f"{a}_Char", (1.6, 0.06, 1.2), (11.8, -0.93, 2.7))
    cyl(metal, 0.42, 0.42, 12.2, (11.8, 0.2, 10.5), segments=10)
    solid(a, 10.4, 13.2, -0.9, 1.3, 1.3, 4.5)
    # shelves with what got left behind
    for z in (4.0, 5.8, 7.6):
        box(wood, (6, 1.1, 0.14), (-8.6, 9.0, z))
    for x in (-11.4, -5.8):
        box(wood, (0.2, 1.1, 6), (x, 9.0, 5.2))
    for x, z, r in ((-10.4, 4.3, 0.2), (-9.7, 4.3, 0.2), (-7.2, 6.1, 0.18), (-9.9, 7.9, 0.22), (-6.8, 7.9, 0.2)):
        cyl(metal, r, r, 0.46, (x, 9.0, z), segments=8)
    box(f"{a}_Cloth", (1.8, 0.8, 0.5), (-8.4, 9.0, 6.08))
    # a rug that slid when someone ran
    box(f"{a}_Cloth", (6.5, 4.5, 0.06), (0.5, -1, 1.33), (0, 0, 0.16))
    loot.append((a, (3.6, 8.4, 1.3), 0.0))
    loot.append((a, (-11.5, -7.5, 1.3), 1.2))


def camp():
    """Somebody's last stop: a tarp on poles, a cold fire, a bedroll nobody came back for."""
    a = "Camp"
    tarp, pole, rope = f"{a}_Tarp", f"{a}_Log", f"{a}_Rope"
    # a sagging tarp strung between poles, weighted at the low edge
    bm = bmesh.new()
    columns, rows = 12, 8
    grid = []
    for i in range(columns + 1):
        line = []
        for j in range(rows + 1):
            u, v = i / columns, j / rows
            x = -8 + u * 16
            y = -5 + v * 11
            sag = math.sin(u * math.pi) * 0.9 * math.sin(v * math.pi)
            z = 8.4 - v * 6.4 - sag + 0.14 * noise.noise(Vector((x * 0.4, y * 0.4, 3)))
            line.append(bm.verts.new((x, y, z)))
        grid.append(line)
    for i in range(columns):
        for j in range(rows):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.05)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    commit(tarp, bm, smooth=True)
    for x in (-8, 8):
        between(pole, (x, -5, 0), (x, -5, 8.7), 0.22, 0.16, 7)
        between(rope, (x, -5, 8.4), (x * 1.6, -11, 0), 0.04, 0.04, 4)
        between(rope, (x, 6, 2.0), (x * 1.3, 8.5, 0), 0.04, 0.04, 4)
    between(pole, (-8.4, -5, 8.6), (8.4, -5, 8.6), 0.18, 0.15, 7)
    # bedroll and pack under it
    lump(f"{a}_Cloth", 1.0, (-3.4, 1.6, 0.26), (1.45, 3.3, 0.26), subdivisions=2, jitter=0.16, rot=(0, 0, 0.1))
    box(f"{a}_Plank", (2.2, 1.6, 0.1), (-3.2, -2.6, 0.08), (0, 0, 0.3))
    lump(tarp, 1.1, (4.2, 1.5, 0.9), (1.05, 0.72, 1.0), subdivisions=2, jitter=0.12)
    # a fire ring, burnt logs fallen into cold ash, a tripod and a pot
    fx, fy = 1.0, -10.5
    box(f"{a}_Ash", (4.3, 4.3, 0.1), (fx, fy, 0.05), (0, 0, 0.5))
    for k in range(9):
        t = k / 9 * math.tau
        lump(f"{a}_Rock", 0.62, (fx + math.cos(t) * 2.7, fy + math.sin(t) * 2.7, 0.3), (1.15, 0.9, 0.72), subdivisions=1, jitter=0.22)
    for k in range(4):
        t = k / 4 * math.tau + 0.3
        between(f"{a}_Char", (fx + math.cos(t) * 1.7, fy + math.sin(t) * 1.7, 0.2), (fx - math.cos(t) * 0.3, fy - math.sin(t) * 0.3, 0.6 + k * 0.05), 0.3, 0.2, 6)
    for k in range(3):
        t = k / 3 * math.tau
        between(pole, (fx + math.cos(t) * 2.2, fy + math.sin(t) * 2.2, 0), (fx, fy, 5.0), 0.1, 0.07, 5)
    between(rope, (fx, fy, 4.9), (fx, fy, 2.5), 0.03, 0.03, 4)
    cyl(f"{a}_Metal", 0.7, 0.55, 0.75, (fx, fy, 2.2), segments=12)
    # log benches, and a crate turned into a table
    for x, y, yaw in ((-5.2, -11.5, 1.2), (6.5, -8.8, -0.7)):
        cyl(pole, 0.82, 0.76, 5.6, (x, y, 0.75), (math.pi / 2, 0, yaw), segments=9)
    solid(a, -8, 8, 5.5, 6.5, 0, 1)
    solid(a, -7.5, -3, -13.5, -9.5, 0, 1.4)
    solid(a, 4.5, 8.5, -11, -6.5, 0, 1.4)
    loot.append((a, (5.5, -1.5, 0.0), 0.3))


def at(axis, along, depth, z):
    return (along, depth, z) if axis == "x" else (depth, along, z)


def dims(axis, along, depth, high):
    return (along, depth, high) if axis == "x" else (depth, along, high)


def wall(asset, material, axis, fixed, a0, a1, z0, z1, t, openings=()):
    """A wall with real holes in it, as solid pieces around each (a0, a1, z0, z1) opening."""
    key = f"{asset}_{material}"
    cuts = sorted({a0, a1, *[v for o in openings for v in o[:2] if a0 < v < a1]})
    for s0, s1 in zip(cuts, cuts[1:]):
        spans = [(z0, z1)]
        for o in openings:
            if o[0] <= s0 and o[1] >= s1:
                kept = []
                for b0, b1 in spans:
                    if o[2] > b0:
                        kept.append((b0, min(o[2], b1)))
                    if o[3] < b1:
                        kept.append((max(o[3], b0), b1))
                spans = kept
        for b0, b1 in spans:
            box(key, dims(axis, s1 - s0, t, b1 - b0), at(axis, (s0 + s1) / 2, fixed, (b0 + b1) / 2))
            if axis == "x":
                solid(asset, s0, s1, fixed - t / 2, fixed + t / 2, b0, b1)
            else:
                solid(asset, fixed - t / 2, fixed + t / 2, s0, s1, b0, b1)


def siding(asset, axis, fixed, side, a0, a1, z0, z1, t, openings=(), lost=0.05):
    """Lapped boards, one by one, each tilted out at its foot. Some have fallen off or slipped,
    showing the dark sheathing behind."""
    key = f"{asset}_Siding"
    board = 0.72
    z = z0
    tilt = 0.1
    while z < z1:
        runs = [(a0, a1)]
        for o in openings:
            if z + board > o[2] and z < o[3]:
                kept = []
                for s0, s1 in runs:
                    if o[0] > s0:
                        kept.append((s0, min(o[0], s1)))
                    if o[1] < s1:
                        kept.append((max(o[1], s0), s1))
                runs = kept
        for s0, s1 in runs:
            # broken into lengths, as boards are, so a gap can fall anywhere
            x = s0
            while x < s1:
                end = min(s1, x + rng.uniform(7, 15))
                if rng.random() >= lost:
                    slip = rng.uniform(-0.05, 0.05) if rng.random() < 0.12 else 0
                    rot = (side * tilt, 0, 0) if axis == "x" else (0, -side * tilt, 0)
                    box(key, dims(axis, end - x, 0.14, board * 1.12), at(axis, (x + end) / 2, fixed + side * (t / 2 + 0.11), z + board / 2 + slip), rot)
                x = end
        z += board


def casing(asset, axis, fixed, side, a0, a1, z0, z1, t):
    """The trim round an opening: casing on the wall face and a proper reveal in the wall's depth."""
    key = f"{asset}_Trim"
    d = fixed + side * (t / 2 + 0.2)
    w = 0.5
    for a in (a0 - w / 2, a1 + w / 2):
        box(key, dims(axis, w, 0.3, z1 - z0 + 0.1), at(axis, a, d, (z0 + z1) / 2))
    box(key, dims(axis, a1 - a0 + w * 2.6, 0.5, 0.56), at(axis, (a0 + a1) / 2, d + side * 0.08, z1 + 0.28))
    box(key, dims(axis, a1 - a0 + w * 2.6, 0.2, 0.12), at(axis, (a0 + a1) / 2, d + side * 0.26, z1 + 0.6))


def window(asset, axis, fixed, side, a0, a1, z0, z1, t, state="clean"):
    """Set back in the wall, a two-part sash with glazing bars, and a sill that sticks out."""
    trim = f"{asset}_Trim"
    casing(asset, axis, fixed, side, a0, a1, z0, z1, t)
    sill = 0.3
    box(trim, dims(axis, a1 - a0 + 1.2, t + 0.9, sill), at(axis, (a0 + a1) / 2, fixed + side * 0.28, z0 - sill / 2))
    box(trim, dims(axis, a1 - a0 + 0.5, 0.26, 0.42), at(axis, (a0 + a1) / 2, fixed + side * 0.62, z0 - sill - 0.2))
    if state == "gone":
        for a in (a0 + 0.1, a1 - 0.1):
            box(trim, dims(axis, 0.14, 0.2, z1 - z0), at(axis, a, fixed - side * 0.2, (z0 + z1) / 2))
        return
    depth = fixed - side * (t / 2 - 0.18)
    w = a1 - a0
    mid = (z0 + z1) / 2
    for a in (a0 + 0.08, a1 - 0.08):
        box(trim, dims(axis, 0.16, 0.26, z1 - z0), at(axis, a, depth, mid))
    for z in (z0 + 0.1, z1 - 0.1):
        box(trim, dims(axis, w, 0.26, 0.2), at(axis, (a0 + a1) / 2, depth, z))
    # the meeting rail, the upper sash sitting just outside the lower one
    box(trim, dims(axis, w, 0.34, 0.2), at(axis, (a0 + a1) / 2, depth + side * 0.04, mid))
    for a in ((a0 + a1) / 2,):
        box(trim, dims(axis, 0.1, 0.18, z1 - z0), at(axis, a, depth, mid))
    if state == "board":
        for k in range(4):
            z = z0 + (k + 0.6) * (z1 - z0) / 4 + rng.uniform(-0.1, 0.1)
            rot = (0, rng.uniform(-0.13, 0.13), 0) if axis == "x" else (rng.uniform(-0.13, 0.13), 0, 0)
            box(f"{asset}_Plank", dims(axis, w + 1.5, 0.14, 0.8), at(axis, (a0 + a1) / 2, fixed + side * (t / 2 + 0.3), z), rot)
    if state in ("clean", "board"):
        panes.append((asset, at(axis, (a0 + a1) / 2, depth, mid), dims(axis, w - 0.3, 0.1, z1 - z0 - 0.3)))


def house():
    """A two-storey frame house, the suburbs' own, with its back bedroom open to the weather:
    lapped boards, a roof of real courses, a dormer, a porch, a stair and rooms with things in them."""
    a = "House"
    trim, plank, block, brick, plaster = f"{a}_Trim", f"{a}_Plank", f"{a}_Block", f"{a}_Brick", f"{a}_Plaster"
    w, d = 17.0, 12.0
    t = 0.8
    g0, g1, u0, u1 = 1.6, 12.6, 13.2, 23.2

    # foundation: block courses standing proud of the walls, running down into the ground
    for x, y, sx, sy in ((0, -d, w * 2 + 1, 1.4), (0, d, w * 2 + 1, 1.4), (-w, 0, 1.4, d * 2 + 1), (w, 0, 1.4, d * 2 + 1)):
        box(block, (sx, sy, 4.4), (x, y, -0.7), bevel=0.05)
    solid(a, -w, w, -d, d, 0, g0)
    # half-height step outside the back door, so walking in from the yard doesn't stall on the sill
    solid(a, -3.4, 0.8, d, d + 1.4, 0, 0.8)
    box(plank, (w * 2 - 0.4, d * 2 - 0.4, 0.3), (0, 0, g0 - 0.15))

    # ground floor walls: sheathing with the boards over it, holes for every door and window
    front = [(-6, -1.6, g0, 9.8), (-14, -9.4, 4.4, 9.8), (3.6, 8.2, 4.4, 9.8), (10.4, 15, 4.4, 9.8)]
    back = [(-13.6, -9.4, 4.4, 9.8), (-3.4, 0.8, g0, 9.6), (5.2, 11, 5.2, 9.8)]
    left = [(-7.4, -3, 4.4, 9.8), (3.6, 8, 4.4, 9.8)]
    right = [(-7.4, -3, 4.4, 9.8), (3.6, 8, 4.4, 9.8)]
    for axis, fixed, side, a0, a1, holes in (
        ("x", -d, -1, -w, w, front),
        ("x", d, 1, -w, w, back),
        ("y", -w, -1, -d, d, left),
        ("y", w, 1, -d, d, right),
    ):
        wall(a, "Sheath", axis, fixed, a0, a1, g0, g1 + 0.6, t, holes)
        siding(a, axis, fixed, side, a0, a1, g0, g1 + 0.6, t, holes, lost=0.06)
    window(a, "x", -d, -1, -14, -9.4, 4.4, 9.8, t, "clean")
    window(a, "x", -d, -1, 3.6, 8.2, 4.4, 9.8, t, "board")
    window(a, "x", -d, -1, 10.4, 15, 4.4, 9.8, t, "gone")
    window(a, "x", d, 1, -13.6, -9.4, 4.4, 9.8, t, "clean")
    window(a, "x", d, 1, 5.2, 11, 5.2, 9.8, t, "board")
    window(a, "y", -w, -1, -7.4, -3, 4.4, 9.8, t, "clean")
    window(a, "y", -w, -1, 3.6, 8, 4.4, 9.8, t, "gone")
    window(a, "y", w, 1, -7.4, -3, 4.4, 9.8, t, "clean")
    window(a, "y", w, 1, 3.6, 8, 4.4, 9.8, t, "clean")

    # the front door, deep in a surround with a little entablature, hanging open
    casing(a, "x", -d, -1, -6, -1.6, g0, 9.8, t)
    door = Matrix.Translation((-5.9, -d + 0.2, g0)) @ Euler((0, 0, 1.1)).to_matrix().to_4x4()
    for k, (y0, h) in enumerate(((0.5, 3.2), (4.2, 3.4))):
        for x0 in (0.5, 2.4):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(1.5, 0.08, h), verts=bm.verts)
            commit(trim, bm, door @ Matrix.Translation((x0 + 0.75, -0.1, y0 + h / 2)))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(4.3, 0.16, 8.1), verts=bm.verts)
    commit(plank, bm, door @ Matrix.Translation((2.15, 0, 4.05)))

    # floor band between the storeys, corner boards, and the upper floor around its stairwell
    for x, y, sx, sy in ((0, -d - 0.5, w * 2 + 1.2, 0.3), (0, d + 0.5, w * 2 + 1.2, 0.3), (-w - 0.5, 0, 0.3, d * 2 + 1.2), (w + 0.5, 0, 0.3, d * 2 + 1.2)):
        box(trim, (sx, sy, 0.7), (x, y, g1 + 0.3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(trim, (0.7, 0.7, u1 - g0), (sx * (w + 0.26), sy * (d + 0.26), (u1 + g0) / 2))
    stair0, stair1 = -14.0, 3.0
    for x0, x1, y0, y1 in ((-w, w, -d, 7.8), (stair1, w, 7.8, d)):
        box(plank, (x1 - x0 - 0.4, y1 - y0, 0.5), ((x0 + x1) / 2, (y0 + y1) / 2, g1 + 0.35))
        solid(a, x0, x1, y0, y1, g1, u0)
    for x in range(-15, 17, 3):
        box(f"{a}_Log", (0.5, d * 2 - 0.5, 0.9), (x, 0, g1 - 0.3))

    # upstairs: three windows and a dormer at the front; at the back the wall has gone
    ufront = [(-14, -9.8, 15.6, 21), (-4.2, 0, 15.6, 21), (10, 14.2, 15.6, 21)]
    gap0, gap1 = 3.0, 13.5
    uback = [(-13.6, -9.4, 15.6, 21)]
    uside = [(-2, 2, 15.6, 21)]
    wall(a, "Sheath", "x", -d, -w, w, u0, u1, t, ufront)
    siding(a, "x", -d, -1, -w, w, u0, u1, t, ufront)
    wall(a, "Sheath", "x", d, -w, gap0, u0, u1, t, uback)
    siding(a, "x", d, 1, -w, gap0, u0, u1, t, uback, lost=0.14)
    wall(a, "Sheath", "x", d, gap1, w, u0, u1, t)
    siding(a, "x", d, 1, gap1, w, u0, u1, t, lost=0.2)
    # the ragged edge: a low run of wall, jagged studs, boards hanging by a nail
    wall(a, "Sheath", "x", d, gap0, gap1, u0, u0 + 2.6, t)
    for k in range(int(gap1 - gap0) + 1):
        x = gap0 + k * 1.05
        high = rng.uniform(1.4, 8.6) * (0.5 + 0.5 * abs(x - (gap0 + gap1) / 2) / ((gap1 - gap0) / 2))
        if k % 2 == 0:
            box(f"{a}_Log", (0.4, 0.5, high), (x, d, u0 + high / 2), (0, rng.uniform(-0.06, 0.06), 0))
        else:
            box(f"{a}_Siding", (0.9, 0.12, rng.uniform(0.5, 1.6)), (x, d + t / 2 + 0.16, u0 + 2.6 + rng.uniform(0, 3)), (rng.uniform(-0.2, 0.2), rng.uniform(-0.7, 0.7), 0))
    for side_x, axis_fixed in ((-1, -w), (1, w)):
        wall(a, "Sheath", "y", axis_fixed, -d, d, u0, u1, t, uside)
        siding(a, "y", axis_fixed, side_x, -d, d, u0, u1, t, uside)
        window(a, "y", axis_fixed, side_x, -2, 2, 15.6, 21, t, "clean" if side_x < 0 else "gone")
    window(a, "x", -d, -1, -14, -9.8, 15.6, 21, t, "clean")
    window(a, "x", -d, -1, -4.2, 0, 15.6, 21, t, "board")
    window(a, "x", -d, -1, 10, 14.2, 15.6, 21, t, "clean")
    window(a, "x", d, 1, -13.6, -9.4, 15.6, 21, t, "clean")
    # what came down: a heap below the hole, against the back wall
    for _ in range(26):
        x, y = rng.uniform(gap0 - 1, gap1 + 1), rng.uniform(d + 0.6, d + 9)
        box(f"{a}_Siding" if rng.random() < 0.5 else plank, (rng.uniform(2, 7), rng.uniform(0.5, 1), 0.16), (x, y, rng.uniform(0.2, 1.6)), (rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4), rng.uniform(0, 3)))
    for _ in range(9):
        lump(f"{a}_Shingle", rng.uniform(0.9, 1.6), (rng.uniform(gap0, gap1), rng.uniform(d + 1, d + 6), 0.2), (1.8, 1.4, 0.3), subdivisions=1, jitter=0.25)

    # the roof: gable ends in boards, rafters, and individual courses of shingle
    ridge, eave, run = 32.0, 22.4, 14.0
    slope = math.atan2(ridge - eave, run)
    span = run / math.cos(slope)
    z_at = lambda y: ridge - abs(y) / run * (ridge - eave)
    for x_end, side_x in ((-w, -1), (w, 1)):
        z = u1
        while z < ridge - 0.4:
            half = (ridge - z) / (ridge - eave) * run - 0.4
            box(f"{a}_Siding", (0.14, half * 2, 0.8), (x_end + side_x * 0.45, 0, z + 0.36), (0, -side_x * 0.1, 0))
            z += 0.72
        box(f"{a}_Sheath", (t, d * 2, ridge - u1 - 3), (x_end, 0, u1 + (ridge - u1 - 3) / 2))
        box(trim, (0.5, 1.4, 2.6), (x_end + side_x * 0.6, 0, 27.6))
        for k in range(5):
            box(f"{a}_Log", (0.6, 1.2, 0.12), (x_end + side_x * 0.86, 0, 26.6 + k * 0.5), (0, side_x * 0.5, 0))
    for side in (-1, 1):
        for x in range(-18, 19, 3):
            if not (side == 1 and 5 < x < 10):
                box(f"{a}_Log", (0.42, span - 0.3, 0.8), (x, side * run / 2, (ridge + eave) / 2 - 0.45), (-side * slope, 0, 0))
        rows = 18
        for row in range(rows):
            tt = (row + 0.5) / rows
            y = side * run * tt
            z = z_at(y) + 0.04 + rng.uniform(-0.02, 0.02)
            spans = [(-19.2, 19.2)]
            # the hole over the back bedroom, its edge torn in courses
            if side == 1 and 0.12 < tt < 0.84:
                edge = rng.uniform(-1.2, 1.2)
                spans = [(-19.2, 3.8 + edge), (12.6 + rng.uniform(-1.2, 1.2), 19.2)]
            for s0, s1 in spans:
                x = s0
                while x < s1:
                    end = min(s1, x + rng.uniform(9, 20))
                    box(f"{a}_Shingle", (end - x, span / rows * 1.16, 0.15), ((x + end) / 2, y, z + rng.uniform(-0.015, 0.015)), (-side * (slope - 0.05) + rng.uniform(-0.004, 0.004), 0, 0))
                    x = end
        # eaves: rafter tails, a fascia, a gutter that's come away at one end
        box(trim, (38.8, 0.3, 0.8), (0, side * (run + 0.1), eave - 0.1))
        box(f"{a}_Metal", (37, 0.5, 0.4), (0.8, side * (run + 0.42), eave - 0.45 - (0.4 if side == 1 else 0)), (0, 0.04 if side == 1 else 0, 0))
    # barge boards following the slope
    for x_end in (-19.3, 19.3):
        for side in (-1, 1):
            box(trim, (0.3, span + 0.4, 0.8), (x_end, side * run / 2, (ridge + eave) / 2 - 0.1), (-side * slope, 0, 0))
    box(trim, (39, 0.5, 0.3), (0, 0, ridge + 0.1))
    for x in range(-15, 17, 5):
        box(f"{a}_Log", (0.4, d * 2 - 1, 0.6), (x, 0, u1 + 0.1))

    # a dormer breaking the front slope, with its own little gable
    dx0, dx1, dy = 2.4, 9.6, -9.2
    dz = z_at(dy)
    dtop = dz + 5.2
    droof = dtop + 2.1
    holes = [(4.2, 7.8, dz + 0.9, dz + 4.2)]
    wall(a, "Sheath", "x", dy, dx0, dx1, dz - 0.4, dtop, 0.5, holes)
    siding(a, "x", dy, -1, dx0, dx1, dz - 0.4, dtop, 0.5, holes, lost=0.0)
    window(a, "x", dy, -1, 4.2, 7.8, dz + 0.9, dz + 4.2, 0.5, "clean")
    z = dtop
    while z < droof - 0.2:
        half = (droof - z) / (droof - dtop) * (dx1 - dx0) / 2
        box(f"{a}_Siding", (half * 2, 0.14, 0.8), ((dx0 + dx1) / 2, dy - 0.3, z + 0.36))
        z += 0.72
    for x in (dx0, dx1):
        high = dtop - z_at(dy + 4)
        box(f"{a}_Sheath", (0.5, 7.5, 3.2), (x, dy + 3.6, z_at(dy + 3.6) + 1.5))
        box(f"{a}_Siding", (0.14, 7.6, 3.2), (x + (0.34 if x > 5 else -0.34), dy + 3.6, z_at(dy + 3.6) + 1.5))
    droofslope = math.atan2(droof - dtop, (dx1 - dx0) / 2 + 0.9)
    for side in (-1, 1):
        for k in range(7):
            tt = (k + 0.5) / 7
            x = (dx0 + dx1) / 2 + side * ((dx1 - dx0) / 2 + 1) * tt
            box(f"{a}_Shingle", (((dx1 - dx0) / 2 + 1) / 7 * 1.14 / math.cos(droofslope), 9.6, 0.14), (x, dy + 4, droof - (droof - dtop) * tt * 1.05 + 0.1), (0, side * droofslope, 0))

    # a brick chimney up the outside of the gable wall: wide at the fire, stepped in at the eaves,
    # and clear of the ridge, with a stone cap and two clay pots
    cx, cy = w + 1.9, 4.5
    for z0, z1, sx, sy in ((-1, 12, 3.6, 7), (12, 15, 3.2, 5.6), (15, 37, 2.6, 4.4)):
        box(brick, (sx, sy, z1 - z0), (cx - (3.6 - sx) / 2, cy, (z0 + z1) / 2))
    solid(a, cx - 1.8, cx + 1.8, cy - 3.5, cy + 3.5, 0, 37)
    box(f"{a}_Stone", (3.4, 5.2, 0.4), (cx - 0.5, cy, 37.2), bevel=0.04)
    box(brick, (2.2, 3.6, 0.9), (cx - 0.5, cy, 37.8))
    for dy in (-0.9, 0.9):
        cyl(f"{a}_Metal", 0.46, 0.38, 1.5, (cx - 0.5, cy + dy, 38.9), segments=10)

    # porch across the left of the front: posts, rail, boards, shallow roof, sagging at one end
    py0, py1, px0, px1 = -d - 8, -d, -16.5, 3.0
    for k in range(int((px1 - px0) / 1.1)):
        x = px0 + 0.55 + k * 1.1
        box(plank, (1.04, py1 - py0, 0.22), (x, (py0 + py1) / 2, g0 - 0.11 + rng.uniform(-0.03, 0.03)), (rng.uniform(-0.006, 0.006), 0, 0))
    solid(a, px0, px1, py0, py1, 0, g0)
    for x in (px0 + 0.4, px0 + 7, px1 - 7, px1 - 0.4):
        box(trim, (0.9, 0.9, 8.8), (x, py0 + 0.5, g0 + 4.4), bevel=0.05)
        box(trim, (1.25, 1.25, 0.5), (x, py0 + 0.5, g0 + 8.5), bevel=0.06)
        box(trim, (1.25, 1.25, 0.8), (x, py0 + 0.5, g0 + 0.4))
        box(block, (1.5, 1.5, 3.2), (x, py0 + 0.5, -0.6))
    box(trim, (px1 - px0, 0.7, 0.8), ((px0 + px1) / 2, py0 + 0.5, g0 + 9.1))
    # the rail, broken across one bay
    for x0, x1 in ((px0 + 0.8, px0 + 6.6), (px1 - 6.6, px1 - 0.8)):
        broken = x0 > -5
        box(trim, (x1 - x0 if not broken else (x1 - x0) * 0.55, 0.3, 0.26), ((x0 + x1) / 2 - (1.3 if broken else 0), py0 + 0.5, g0 + 3.2), (0, 0.08 if broken else 0, 0))
        x = x0 + 0.4
        while x < x1:
            if not (broken and x > x0 + 3):
                box(trim, (0.2, 0.2, 2.8), (x, py0 + 0.5, g0 + 1.5))
            x += 0.65
        if broken:
            box(trim, (4, 0.2, 0.26), (x1 - 1.2, py0 - 1.0, 0.2), (0, 0.1, 0.5))
    for k in range(3):
        box(plank, (5.2, 0.9, 0.2), (-3.8, py0 - 0.4 - k * 0.9, g0 - 0.5 - k * 0.5))
        solid(a, -6.4, -1.2, py0 - 0.9 - k * 0.9, py0 + 0.1 - k * 0.9, 0, g0 - 0.4 - k * 0.5)
    pslope = 0.17
    for k in range(int((px1 - px0 + 3) / 2.6)):
        x = px0 - 1 + 1.3 + k * 2.6
        for row in range(4):
            yy = py0 - 0.6 + (row + 0.5) * 2.5
            box(f"{a}_Shingle", (2.7, 2.8, 0.14), (x, yy, g0 + 9.7 + (yy - py0) * math.tan(pslope) + (0.25 if x > -2 else 0) * 0), (pslope, 0, 0))
    for k in range(6):
        x = px0 + 0.5 + k * 3.7
        box(f"{a}_Log", (0.4, 8.4, 0.6), (x, py0 + 4.2, g0 + 9.25 + 4.2 * math.tan(pslope)), (pslope, 0, 0))

    # lean-to on the right side, for a less regular outline: rusted roof, an open bay of old junk
    lx0, lx1, ly0, ly1 = w + 0.5, w + 11, -10, 0
    for k in range(int((ly1 - ly0) / 1.3)):
        yy = ly0 + 0.65 + k * 1.3
        box(plank, (0.3, 1.24, 8.4), (lx1, yy, 4.2 - 0.1 + rng.uniform(-0.06, 0.06)))
    solid(a, lx1 - 0.2, lx1 + 0.2, ly0, ly1, 0, 8.4)
    for x in (lx0, (lx0 + lx1) / 2, lx1):
        box(f"{a}_Log", (0.6, 0.6, 9), (x, ly0 + 0.2, 4.5))
    box(plank, (lx1 - lx0, 0.3, 8.4), ((lx0 + lx1) / 2, ly1, 4.2))
    solid(a, lx0, lx1, ly1 - 0.2, ly1 + 0.2, 0, 8.4)
    rsl = math.atan2(3.4, 11.5)
    for k in range(5):
        yy = ly0 + 1 + k * 2.2
        box(f"{a}_Rust", (12.6, 2.34, 0.08), ((lx0 + lx1) / 2, yy, 10.6), (0, rsl, 0))

    # inside, ground floor: the wall dividing the kitchen, plaster coming off the boards
    wall(a, "Plaster", "x", 0.8, -w + t / 2, -6.4, g0, g1, 0.5)
    wall(a, "Plaster", "y", 2.4, -d + t / 2, d - t / 2, g0, g1, 0.5, [(-3.2, 1.6, g0, 9.6), (4, 7.6, g0, 9.6)])
    for x, y, sx, sy, z0, h in ((-w + 0.46, 0, 0.1, d * 2 - 1, g0, g1 - g0), (w - 0.46, 0, 0.1, d * 2 - 1, g0, g1 - g0)):
        box(plaster, (sx, sy, h), (x, y, z0 + h / 2))
    box(plaster, (w * 2 - 1, 0.1, 6), (0, -d + 0.46, 2.8 + g0))
    # the stair up the back wall, tread by tread, with its wall string and a broken balustrade
    treads = 20
    rise = (u0 - g0) / treads
    tread = (stair1 - stair0) / treads
    for k in range(treads):
        x = stair0 + (k + 0.5) * tread
        z = g0 + (k + 1) * rise
        box(plank, (tread + 0.1, 3.0, 0.2), (x, 9.3, z - 0.1))
        box(trim, (0.12, 2.9, rise), (x - tread / 2, 9.3, z - rise / 2))
        # a 1-stud tread, not a block down to the floor: the back door opens under the stair
        solid(a, x - tread / 2, x + tread / 2, 7.8, 10.8, max(g0, z - 1.0), z)
        if k % 2 == 0 and not 8 <= k <= 12:
            box(trim, (0.16, 0.16, 3), (x, 7.9, z + 1.5))
    # sitting room: a settee with its cushions pulled, a low table on its side, a shelf emptied out
    cloth, metal = f"{a}_Cloth", f"{a}_Metal"
    box(cloth, (8.4, 3, 1.6), (-10.4, -9, g0 + 1.2), bevel=0.2)
    box(cloth, (8.4, 0.9, 3.2), (-10.4, -10.4, g0 + 1.9), bevel=0.22)
    for sx in (-1, 1):
        box(cloth, (0.9, 3.2, 2.4), (-10.4 + sx * 4.1, -9, g0 + 1.4), bevel=0.2)
    solid(a, -14.8, -6, -11, -7.4, g0, g0 + 3.4)
    box(cloth, (2.6, 2.4, 0.5), (-8.8, -5.4, g0 + 0.3), (0.1, 0.2, 0.5), bevel=0.14)
    box(plank, (4.4, 2.2, 0.16), (-3.4, -6.4, g0 + 1.3), (1.2, 0, 0.3))
    for k in range(4):
        box(plank, (0.24, 0.24, 1.4), (-5.2 + k * 1.2, -5.6 + k * 0.1, g0 + 0.2), (1.5, 0, 0.3))
    for z in (2.2, 4.4, 6.6, 8.8):
        box(plank, (7, 1.3, 0.14), (-11.4, -0.1, g0 + z))
    for x in (-14.9, -7.9):
        box(plank, (0.16, 1.3, 9.2), (x, -0.1, g0 + 4.6))
    box(plank, (7, 0.12, 9.2), (-11.4, 0.46, g0 + 4.6))
    solid(a, -15, -7.8, -0.8, 0.5, g0, g0 + 9.2)
    # kitchen: run of units with a sink and worktop, an open door, a stove pulled from the wall
    box(trim, (11, 2.3, 3.6), (9.6, 9.6, g0 + 1.8), bevel=0.04)
    box(metal, (11.4, 2.6, 0.2), (9.6, 9.5, g0 + 3.7))
    box(f"{a}_Char", (2.6, 1.6, 0.5), (6.8, 9.4, g0 + 3.6))
    for x in range(5, 15, 3):
        box(f"{a}_Plank", (2.5, 0.1, 2.9), (x, 8.42, g0 + 1.8))
    box(trim, (11, 1.3, 3.2), (9.6, 10.8, g0 + 8.2), bevel=0.04)
    solid(a, 4, 15.2, 8.4, 11, g0, g0 + 3.8)
    box(metal, (3.2, 2.8, 4.2), (13.8, 3.4, g0 + 2.1), (0, 0, 0.4), bevel=0.06)
    # upstairs: an iron bed with a bare mattress, a tipped wardrobe, and the room that lost its roof
    box(metal, (0.2, 5.8, 2.6), (-14.8, -7, u0 + 1.3))
    box(metal, (0.2, 5.8, 1.8), (-7.7, -7, u0 + 0.9))
    for y in (-9.8, -4.2):
        box(metal, (7.1, 0.2, 0.26), (-11.2, y, u0 + 1))
    lump(cloth, 1, (-11.2, -7, u0 + 1.3), (3.4, 2.6, 0.4), subdivisions=2, jitter=0.1)
    solid(a, -14.9, -7.6, -9.9, -4.1, u0, u0 + 1.8)
    box(plank, (5.2, 2.6, 8), (10, -6.6, u0 + 1.6), (1.15, 0, 0.3))
    solid(a, 6.8, 13.2, -9.6, -3.6, u0, u0 + 3)
    box(plaster, (0.5, d * 1.3, 9), (-0.2, -3, u0 + 4.5))
    solid(a, -0.45, 0.05, -10.8, 4.8, u0, u0 + 9)
    # fallen boards and wet plaster where the roof came in
    for _ in range(11):
        box(plank if rng.random() < 0.7 else f"{a}_Log", (rng.uniform(2, 6), rng.uniform(0.4, 0.8), 0.14), (rng.uniform(3, 13), rng.uniform(4, 10.4), u0 + rng.uniform(0.06, 0.8)), (rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), rng.uniform(0, 3)))

    # the plants have started on it: ivy up the corner, weeds along the footing and in the gutter
    u0v, v0v, u1v, v1v = IVY
    for k in range(16):
        x = -w - 0.6
        y = -d + 1 + rng.uniform(-1, 8)
        z = rng.uniform(1, 15 + k)
        hw, hh = rng.uniform(1.8, 3.2), rng.uniform(2.2, 3.8)
        off = rng.uniform(0, 0.12)
        card(f"{a}_Ivy", [(x - off, y - hw, z - hh), (x - off, y + hw, z - hh), (x - off, y + hw, z + hh), (x - off, y - hw, z + hh)], [(u0v, v0v), (u1v, v0v), (u1v, v1v), (u0v, v1v)])
    u0g, v0g, u1g, v1g = GRASS
    for _ in range(26):
        side = rng.choice(((rng.uniform(-w, w), -d - 1.3), (rng.uniform(-w, w), d + 1.3), (-w - 1.2, rng.uniform(-d, d)), (w + 1.2, rng.uniform(-d, d))))
        s = rng.uniform(1.4, 2.6)
        h = rng.uniform(2.4, 5)
        q = rng.uniform(0, math.pi)
        ux, uy = math.cos(q) * s, math.sin(q) * s
        card(f"{a}_Grass", [(side[0] - ux, side[1] - uy, -0.1), (side[0] + ux, side[1] + uy, -0.1), (side[0] + ux, side[1] + uy, h), (side[0] - ux, side[1] - uy, h)], [(u0g, v0g), (u1g, v0g), (u1g, v1g), (u0g, v1g)])
    loot.append((a, (-12, 5, g0), 0.2))
    loot.append((a, (12, -2.5, u0), 1.4))


def road_stop():
    """A filling station on the valley road: a steel-framed canopy going to pieces, pump islands,
    a block kiosk with a shutter half down, and a forecourt whose slabs have heaved and split."""
    a = "RoadStop"
    conc, block, metal, rust, trim, paint = f"{a}_Concrete", f"{a}_Block", f"{a}_Metal", f"{a}_Rust", f"{a}_Trim", f"{a}_Paint"
    # the forecourt, slab by slab, under a level walking surface
    solid(a, -41, 41, -27, 27, -1, 0.8)
    for ix in range(10):
        for iy in range(7):
            x, y = -41 + (ix + 0.5) * 8.2, -27 + (iy + 0.5) * 54 / 7
            heave = rng.random() < 0.16
            rot = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0) if heave else (0, 0, 0)
            lift = rng.uniform(0, 0.25) if heave else rng.uniform(-0.03, 0.03)
            box(conc, (8.02, 54 / 7 - 0.18, 3), (x, y, -0.7 + lift), rot, bevel=0.04)
            # grass finding its way up the joints
            if rng.random() < 0.7:
                u0, v0, u1, v1 = GRASS
                px, py = x + 4.1 * rng.choice((-1, 1)), y + rng.uniform(-3, 3)
                s, h = rng.uniform(1.2, 2.4), rng.uniform(2, 4.2)
                q = rng.uniform(0, math.pi)
                ux, uy = math.cos(q) * s, math.sin(q) * s
                card(f"{a}_Grass", [(px - ux, py - uy, 0.6), (px + ux, py + uy, 0.6), (px + ux, py + uy, 0.6 + h), (px - ux, py - uy, 0.6 + h)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    # canopy on four steel H columns in concrete collars, with a real roof frame
    top = 15.5
    for x in (-15, 15):
        for y in (-14, -1):
            for dx in (-0.55, 0.55):
                box(paint, (0.2, 1.4, top - 0.8), (x + dx, y, (top + 0.8) / 2))
            box(paint, (1.0, 0.2, top - 0.8), (x, y, (top + 0.8) / 2))
            box(conc, (2.8, 2.8, 2.2), (x, y, 1.8), bevel=0.2)
            solid(a, x - 1.3, x + 1.3, y - 1.3, y + 1.3, 0.8, top)
    for y in (-14, -1):
        box(metal, (44, 0.5, 1.2), (0, y, top + 0.2))
    for x in range(-22, 23, 4):
        box(metal, (0.3, 24, 0.7), (x, -7.5, top + 1))
    box(paint, (47, 25.4, 0.22), (0, -7.5, top + 2.4))
    # a deep fascia all round, its panels dented, one down, the frame showing behind
    fh = 2.8
    fy = (-20.4, 5.4)
    for y in fy:
        for k in range(12):
            x = -23.5 + (k + 0.5) * 47 / 12
            if y == fy[0] and k == 8:
                box(paint, (47 / 12, 0.14, fh), (x + 0.4, y - 2, top + 0.8 - 1.9), (1.0, 0.3, 0))
                continue
            box(paint, (47 / 12 - 0.04, 0.18, fh), (x, y + rng.uniform(-0.03, 0.03), top + 1.2), (rng.uniform(-0.02, 0.02), 0, 0))
        box(trim, (47.3, 0.34, 0.26), (0, y, top + 2.7))
        box(trim, (47.3, 0.34, 0.2), (0, y, top - 0.15))
    for x in (-23.6, 23.6):
        for k in range(6):
            y = -20.4 + (k + 0.5) * 25.8 / 6
            box(paint, (0.18, 25.8 / 6 - 0.04, fh), (x, y, top + 1.2))
    # the soffit: ceiling panels with lamps set in, some gone so the frame's visible
    for ix in range(11):
        for iy in range(6):
            x, y = -22 + (ix + 0.5) * 4, -20 + (iy + 0.5) * 25 / 6
            if rng.random() < 0.2:
                continue
            if rng.random() < 0.08:
                box(metal, (3.9, 25 / 6 - 0.1, 0.08), (x, y, top - 1.6), (rng.uniform(0.4, 0.8), rng.uniform(-0.3, 0.3), 0))
                continue
            box(metal, (3.94, 25 / 6 - 0.06, 0.1), (x, y, top))
            if ix % 3 == 1 and iy % 2 == 1:
                box(trim, (2.4, 0.8, 0.18), (x, y, top - 0.12))
    solid(a, -23.6, 23.6, -20.4, 5.4, top, top + 2.6)
    # pump islands: kerbed, with a bollard at each end, pumps shaped rather than boxed
    for y in (-14, -1):
        box(conc, (24, 4, 0.9), (0, y, 1.2), bevel=0.2)
        solid(a, -12, 12, y - 2, y + 2, 0.8, 1.65)
        for x in (-11.2, 11.2):
            cyl(rust, 0.3, 0.3, 3.2, (x, y, 3), segments=10)
            cyl(paint, 0.34, 0.34, 0.4, (x, y, 4.3), segments=10)
        for x in (-5.5, 5.5):
            box(metal, (2.8, 2, 0.7), (x, y, 2))
            box(metal, (2.4, 1.6, 2.4), (x, y, 3.5), bevel=0.08)
            box(paint, (2.6, 1.8, 2.4), (x, y, 5.8), bevel=0.12)
            box(trim, (1.8, 0.1, 1), (x, y - 0.92, 5.9))
            box(f"{a}_Char", (1.1, 0.06, 0.6), (x - 0.2, y - 0.97, 5.9))
            box(metal, (2.7, 1.9, 0.5), (x, y, 7.2), bevel=0.1)
            box(rust, (0.7, 0.4, 1.3), (x + 0.8, y - 0.9, 3.7))
            hose = [(x + 1.3, y - 0.8, 6.6), (x + 2.4, y - 1.5, 4.6), (x + 2.3, y - 1.7, 2.3), (x + 1.6, y - 1.1, 1.8), (x + 0.9, y - 1.0, 3.3)]
            for p, q in zip(hose, hose[1:]):
                between(f"{a}_Rope", p, q, 0.09, 0.09, 5)
            solid(a, x - 1.3, x + 1.3, y - 0.9, y + 0.9, 1.6, 7.4)
    # the kiosk: block walls with a parapet and coping, shopfront under an awning
    x0, x1, y0, y1, h = -18.0, 18.0, 11.0, 26.0, 11.0
    t = 0.9
    door0, door1 = -2.4, 2.4
    sill, head = 3.4, 9.2
    wall(a, "Block", "x", y0, x0, x1, 0.8, h, t, [(door0, door1, 0.8, head), (x0 + 2, door0 - 1, sill, head), (door1 + 1, x1 - 2, sill, head)])
    wall(a, "Block", "x", y1, x0, x1, 0.8, h, t, [(10, 13.6, 0.8, 8.8)])
    wall(a, "Block", "y", x0, y0, y1, 0.8, h, t, [(16, 20, 5, 8.6)])
    wall(a, "Block", "y", x1, y0, y1, 0.8, h, t)
    for y in (y0, y1):
        box(block, (x1 - x0 + t, t, 2.4), (0, y, h + 1.2))
        box(conc, (x1 - x0 + t + 0.7, t + 0.5, 0.3), (0, y, h + 2.5), bevel=0.05)
    for x in (x0, x1):
        box(block, (t, y1 - y0, 2.4), (x, (y0 + y1) / 2, h + 1.2))
        box(conc, (t + 0.5, y1 - y0, 0.3), (x, (y0 + y1) / 2, h + 2.5), bevel=0.05)
    box(paint, (x1 - x0 - 0.2, y1 - y0 - 0.2, 0.5), (0, (y0 + y1) / 2, h + 0.3))
    solid(a, x0, x1, y0, y1, h, h + 0.8)
    box(conc, (x1 - x0, y1 - y0, 0.14), (0, (y0 + y1) / 2, 0.87))
    # on the roof: an air handler on rails, its pipe, a vent cowl
    for dy in (-1.4, 1.4):
        box(metal, (6, 0.3, 0.5), (-8, 18.5 + dy, h + 0.8))
    box(metal, (5, 4, 3), (-8, 18.5, h + 2.5), bevel=0.1)
    for k in range(7):
        box(f"{a}_Char", (0.3, 0.06, 2), (-10 + k * 0.7, 16.47, h + 2.5))
    cyl(paint, 1.2, 1.2, 0.3, (-8, 18.5, h + 4.1), segments=14)
    between(metal, (-5.4, 18.5, h + 1.6), (2, 18.5, h + 1.3), 0.3, 0.3, 8)
    cyl(metal, 0.7, 0.5, 1.6, (6, 22, h + 1.4), segments=10)
    # shopfront: frames set deep in the wall, and the left side behind a half-down roller shutter
    for u0_, u1_ in ((x0 + 2, door0 - 1), (door1 + 1, x1 - 2)):
        width = u1_ - u0_
        mid = (u0_ + u1_) / 2
        box(trim, (width, 0.8, 0.26), (mid, y0 + 0.25, sill))
        box(trim, (width, 0.8, 0.26), (mid, y0 + 0.25, head))
        for n in range(4):
            box(trim, (0.2, 0.7, head - sill), (u0_ + n * width / 3, y0 + 0.25, (head + sill) / 2))
        for n in range(3):
            pane_mid = u0_ + (n + 0.5) * width / 3
            if not (u0_ > 0 and n == 1):
                panes.append((a, (pane_mid, y0 + 0.25, (head + sill) / 2), (width / 3 - 0.22, 0.1, head - sill - 0.3)))
    sx0, sx1 = x0 + 2, door0 - 1
    for k in range(10):
        z = head - 0.2 - k * 0.42
        box(metal, (sx1 - sx0, 0.14, 0.4), ((sx0 + sx1) / 2, y0 - t / 2 - 0.1, z), (0.04 if k % 2 else -0.04, 0, 0))
    box(paint, (sx1 - sx0 + 0.6, 1.1, 0.9), ((sx0 + sx1) / 2, y0 - t / 2 - 0.3, head + 0.3), bevel=0.06)
    for x in (sx0 - 0.2, sx1 + 0.2):
        box(metal, (0.3, 0.3, head - 0.8), (x, y0 - t / 2 - 0.1, (head + 0.8) / 2))
    for x in (door0 - 0.3, door1 + 0.3):
        box(trim, (0.5, 0.9, head - 0.8), (x, y0 + 0.2, (head + 0.8) / 2))
    box(trim, (door1 - door0 + 1, 0.9, 0.5), (0, y0 + 0.2, head - 0.1))
    for x, tilt in ((door0 + 1.1, 1.1),):
        box(trim, (2.2, 0.14, head - 1.2), (x - 0.6, y0 - 1, (head + 0.8) / 2), (0, 0, tilt))
    # awning brackets out from the wall, and sheet that's half fallen
    for x in (-16, -8, 0, 8, 16):
        between(metal, (x, y0 - t / 2, h - 0.6), (x, y0 - 5.5, h - 1.8), 0.13, 0.13, 6)
        between(metal, (x, y0 - t / 2, h - 2.6), (x, y0 - 3.2, h - 1.3), 0.08, 0.08, 6)
    for k in range(10):
        x = -18 + (k + 0.5) * 3.6
        drop = 1.2 if k in (6, 7) else 0
        box(rust, (3.66, 5.4, 0.07), (x, y0 - 3, h - 1.15 - drop), (0.25 + drop * 0.24, 0, 0))
    # a tall sign mast at the road, its panels blank or gone: a landmark from far off
    mx, my = 32.0, -22.0
    for dx in (-0.6, 0.6):
        box(paint, (0.5, 0.5, 34), (mx + dx, my, 16.4))
    box(conc, (4, 4, 2), (mx, my, 1.2), bevel=0.2)
    solid(a, mx - 2, mx + 2, my - 2, my + 2, 0.8, 34)
    box(metal, (6.4, 0.8, 1), (mx, my, 33))
    box(paint, (6.4, 0.5, 6), (mx, my, 29.5), bevel=0.05)
    box(f"{a}_Char", (5.4, 0.04, 4.8), (mx, my - 0.27, 29.5))
    box(metal, (6.4, 0.4, 3.2), (mx + 0.2, my, 24.2), (0, 0.24, 0), bevel=0.04)
    box(rust, (6.4, 0.4, 2.2), (mx, my, 21))
    # inside: a counter with a hatch, the shelving emptied and pulled over, stock left on the floor
    box(paint, (9, 2.2, 3.4), (-8, 18, 2.5), bevel=0.05)
    box(trim, (9.2, 2.4, 0.16), (-8, 18, 4.26))
    solid(a, -12.5, -3.5, 16.9, 19.1, 0.8, 4.3)
    box(metal, (1.4, 1, 1), (-9.5, 18, 4.85), bevel=0.05)
    for yaw, x, y, tip in ((0, 8, 23, 0), (0, 2, 23, 0), (0.3, 7, 16, 1.35)):
        frame = Matrix.Translation((x, y, 0.9)) @ Euler((tip, 0, yaw)).to_matrix().to_4x4()
        for z in (0.5, 2.0, 3.5, 5.0):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(5, 1.5, 0.12), verts=bm.verts)
            commit(metal, bm, frame @ Matrix.Translation((0, 0, z)))
        for sx in (-1, 1):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.14, 1.5, 5.4), verts=bm.verts)
            commit(metal, bm, frame @ Matrix.Translation((sx * 2.5, 0, 2.7)))
        if tip == 0:
            solid(a, x - 2.6, x + 2.6, y - 0.8, y + 0.8, 0.8, 6.2)
    for x, y, z in ((6.4, 23, 1.6), (9, 23, 3.1), (1.2, 23, 3.1), (3.4, 23, 4.6), (5, 19, 1.0), (3.4, 17.4, 1.0), (-1, 16, 1.0)):
        box(f"{a}_Cloth", (rng.uniform(0.7, 1.3), rng.uniform(0.6, 1), rng.uniform(0.6, 1)), (x, y, z), (0, rng.uniform(-0.3, 0.3), rng.uniform(0, 3)))
    # out front: a drum, stacked tyres, a pallet of rotten stock
    cyl(rust, 1.25, 1.25, 3.8, (-27, 12, 2.7), segments=14)
    cyl(rust, 1.25, 1.25, 3.8, (-30, 16, 1.95), (1.57, 0, 0.8), segments=14)
    for k in range(4):
        cyl(f"{a}_Rope", 1.5, 1.5, 0.95, (-30 + (k % 2) * 0.2, 22, 1.3 + k * 0.92), segments=14)
    solid(a, -28.5, -25.5, 10.5, 13.5, 0.8, 4.6)
    solid(a, -31.5, -28.5, 20.5, 23.5, 0.8, 4.6)
    loot.append((a, (-13, 23.5, 0.95), 0.0))
    loot.append((a, (24, -18, 0.8), 0.5))


ASSETS = (forest, cabin, camp, house, road_stop)


def box_uvs(bm, tile):
    uv = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for loop in face.loops:
            co = loop.vert.co
            loop[uv].uv = (co[a] / tile, co[b] / tile)


def finish(key):
    bm = bmesh.new()
    for mesh in pieces[key]:
        if mesh.name not in OWN_UV:
            part_bm = bmesh.new()
            part_bm.from_mesh(mesh)
            part_bm.normal_update()
            box_uvs(part_bm, tile_of(key))
            part_bm.to_mesh(mesh)
            part_bm.free()
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    for face in bm.faces:
        face.smooth = key in SMOOTH
    mesh = bpy.data.meshes.new(key)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(key, mesh)
    bpy.context.collection.objects.link(obj)
    part_name = key.split("_", 1)[1]
    material = bpy.data.materials.get(part_name) or bpy.data.materials.new(part_name)
    material.diffuse_color = (*PREVIEW.get(part_name, (0.5, 0.5, 0.5)), 1)
    mesh.materials.append(material)
    return obj


def layout():
    def rb(v):
        return f"Vector3.new({-v[0]:.3f}, {v[2]:.3f}, {v[1]:.3f})"

    def size(s):
        return f"Vector3.new({s[0]:.3f}, {s[2]:.3f}, {s[1]:.3f})"

    lines = [
        "--!strict",
        "-- Generated by assets/blender/scripts/build_wild.py. Don't edit by hand.",
        "-- Positions are studs from each location's origin, in Roblox axes.",
        "",
        "local Layout = {}",
        "",
        "Layout.COLLIDERS = table.freeze({",
    ]
    for asset, c, s in colliders:
        lines.append(f'\t{{ asset = "{asset}", position = {rb(c)}, size = {size(s)} }},')
    lines += ["} :: { { asset: string, position: Vector3, size: Vector3 } })", "", "Layout.PANES = table.freeze({"]
    for asset, c, s in panes:
        lines.append(f'\t{{ asset = "{asset}", position = {rb(c)}, size = {size(s)} }},')
    lines += ["} :: { { asset: string, position: Vector3, size: Vector3 } })", "", "Layout.LOOT = table.freeze({"]
    for asset, c, yaw in loot:
        lines.append(f'\t{{ asset = "{asset}", position = {rb(c)}, yaw = {yaw:.3f} }},')
    lines += ["} :: { { asset: string, position: Vector3, yaw: number } })", "", "return table.freeze(Layout)", ""]
    with open(os.path.join(ROOT, "src", "shared", "Config", "WildLayout.luau"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


def render_previews(by_asset):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 1400, 800
    world = bpy.data.worlds.new("Preview")
    world.color = (0.32, 0.33, 0.34)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 35
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    views = {
        "Cabin": ((-30, -46, 22), (0, 0, 6)),
        "Camp": ((-16, -26, 11), (0, -3, 2)),
        "RoadStop": ((-62, -60, 26), (0, 0, 8)),
        "House": ((-44, -56, 22), (0, 0, 14)),
        "HouseBack": ((36, 58, 26), (0, 0, 14)),
        "OakA": ((-74, -96, 30), (0, 0, 32)),
        "OakB": ((-60, -80, 26), (0, 0, 28)),
        "SpruceA": ((-80, -110, 30), (0, 0, 42)),
        "BirchA": ((-44, -60, 20), (0, 0, 24)),
        "SnagA": ((-30, -44, 14), (0, 0, 16)),
        "LogA": ((-30, -30, 13), (0, 0, 1)),
        "RockB": ((-18, -24, 10), (0, 0, 2)),
        "FernB": ((-9, -13, 7), (0, 0, 1)),
    }
    for asset, (position, target) in views.items():
        for name, objects in by_asset.items():
            for obj in objects:
                obj.hide_render = name != asset.replace("Back", "")
        cam.location = position
        cam.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{NAME}_{asset}.png")
        bpy.ops.render.render(write_still=True)
    for objects in by_asset.values():
        for obj in objects:
            obj.hide_render = False
    bpy.data.objects.remove(cam)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for build in ASSETS:
        build()
    box("Origin_Marker", (0.2, 0.2, 0.2), (0, 0, 0))
    by_asset, report = {}, {}
    for key in sorted(pieces):
        obj = finish(key)
        asset = key.split("_", 1)[0]
        by_asset.setdefault(asset, []).append(obj)
        report[asset] = report.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    by_asset.pop("Origin")
    render_previews(by_asset)
    layout()
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{NAME}.fbx"),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        global_scale=1.0,
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        path_mode="AUTO",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("BUILD_RESULT", report, {"colliders": len(colliders), "panes": len(panes), "loot": len(loot)})


main()
