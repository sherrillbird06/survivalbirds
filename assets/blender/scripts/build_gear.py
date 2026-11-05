"""Builds the original weapons and equipment: R-4 Carbine, P9 Sidearm, gas mask, satchel, rucksack.

    blender -b --factory-startup --python assets/blender/scripts/build_gear.py -- .

Sizes are studs. Blender -Y is forward (Roblox -Z), Z is up (Roblox +Y), and each asset's origin
is its mount: weapons on the pistol grip (their Handle), gear on the body part it attaches to.
Every asset is split into one mesh per Roblox material, "<Asset>_<Material>"; the colours and
materials live in scripts/studio/import_gear.luau. Guns are drawn as side profiles: `(u, v)` is
studs forward of the grip and studs up, so the silhouettes can be read straight off the numbers.

Outputs assets/export/Gear_Kit.fbx, previews in assets/blender/previews/ and
assets/blender/Gear_Kit.blend.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else os.getcwd()
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews")
NAME = "Gear_Kit"
UV_STUDS = 2.0
# studs per texture tile, by material
TILE = {'Steel': 1.2, 'Worn': 1.2, 'Polymer': 1.2, 'Furniture': 1.5, 'Rubber': 1.5, 'Mask': 1.5, 'Filter': 1.5, 'Buckle': 1.0, 'Leather': 1.5, 'Canvas': 2.2, 'Flap': 2.2, 'Roll': 2.2}

pieces = {}
SMOOTH = set()

PREVIEW = {
    "Steel": (0.05, 0.055, 0.06),
    "Worn": (0.2, 0.2, 0.2),
    "Polymer": (0.03, 0.03, 0.03),
    "Furniture": (0.22, 0.2, 0.14),
    "Rubber": (0.02, 0.02, 0.02),
    "Glass": (0.3, 0.4, 0.42),
    "Dot": (1, 0.1, 0.05),
    "Mask": (0.04, 0.045, 0.04),
    "Filter": (0.14, 0.16, 0.1),
    "Canvas": (0.2, 0.2, 0.12),
    "Flap": (0.15, 0.15, 0.09),
    "Leather": (0.14, 0.08, 0.04),
    "Buckle": (0.4, 0.38, 0.32),
    "Roll": (0.22, 0.17, 0.1),
    "Marker": (1, 0, 1),
}


def matrix(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


def commit(key, bm, transform=None, smooth=False):
    if transform is not None:
        bmesh.ops.transform(bm, matrix=transform, verts=bm.verts)
    mesh = bpy.data.meshes.new(key)
    bm.to_mesh(mesh)
    bm.free()
    pieces.setdefault(key, []).append(mesh)
    if smooth:
        SMOOTH.add(key)


def box(key, size, loc, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    commit(key, bm, matrix(loc, rot))


def cyl(key, r1, r2, depth, loc, rot=(0, 0, 0), segments=12, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    commit(key, bm, matrix(loc, rot), smooth)


def tube(key, u0, u1, r, v, x=0.0, r2=None, segments=10):
    """A cylinder running along the gun's axis from u0 to u1."""
    cyl(key, r, r if r2 is None else r2, u1 - u0, (x, -(u0 + u1) / 2, v), (math.pi / 2, 0, 0), segments)


def profile(key, points, width, x=0.0, bevel=0.012):
    """A side-on silhouette (u forward, v up) given thickness `width`. Beveled so edges catch light."""
    bm = bmesh.new()
    ring = [bm.verts.new((-width / 2, -u, v)) for u, v in points]
    face = bm.faces.new(ring)
    grown = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in grown["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(width, 0, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    commit(key, bm, matrix((x, 0, 0)))


def part(key, u0, u1, v0, v1, width, x=0.0, bevel=0.008):
    """A plain block in gun coordinates."""
    box(key, (width, u1 - u0, v1 - v0), (x, -(u0 + u1) / 2, (v0 + v1) / 2), bevel=bevel)


def rounded(key, size, loc, rot=(0, 0, 0), roundness=0.3, segments=6):
    """A soft-cornered box: stuffed canvas, a bag body. Corners are true arcs."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=segments, use_grid_fill=True)
    half = Vector(size) / 2
    radius = min(size) * roundness
    for v in bm.verts:
        point = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        inner = Vector(tuple(max(-half[i] + radius, min(half[i] - radius, point[i])) for i in range(3)))
        delta = point - inner
        v.co = inner + delta.normalized() * radius if delta.length > 1e-6 else point
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    commit(key, bm, matrix(loc, rot), smooth=True)


def band(key, path, width, thickness=0.03):
    """A flat strap following `path` (a list of points), `width` tall across its local up."""
    bm = bmesh.new()
    rings = []
    points = [Vector(p) for p in path]
    for i, point in enumerate(points):
        ahead = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        ahead.normalize()
        out = Vector((point.x, point.y, 0))
        if out.length < 1e-4:
            out = Vector((1, 0, 0))
        out.normalize()
        up = ahead.cross(out).normalized()
        out = up.cross(ahead).normalized()
        half = width / 2
        rings.append(
            [
                bm.verts.new(point + up * half),
                bm.verts.new(point - up * half),
                bm.verts.new(point - up * half + out * thickness),
                bm.verts.new(point + up * half + out * thickness),
            ]
        )
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    commit(key, bm)


# --- R-4 Carbine ----------------------------------------------------------------------------


def carbine():
    a = "R4Carbine"
    steel, worn, poly, wood, rubber = f"{a}_Steel", f"{a}_Worn", f"{a}_Polymer", f"{a}_Furniture", f"{a}_Rubber"
    # upper receiver: flat top, a step down at the charging handle, a shoulder at the front
    profile(
        steel,
        [(-0.42, 0.26), (-0.42, 0.52), (-0.28, 0.56), (0.98, 0.56), (1.02, 0.5), (1.02, 0.26)],
        0.25,
    )
    # lower receiver and magazine well, with the takedown shelf behind the grip
    profile(
        worn,
        [(-0.36, 0.26), (-0.36, 0.12), (-0.08, 0.08), (0.08, 0.08), (0.38, 0.04), (0.42, -0.1), (0.8, -0.1), (0.84, 0.12), (0.98, 0.26)],
        0.235,
    )
    # dust cover and ejection port, set into the right side
    part(poly, 0.12, 0.62, 0.3, 0.46, 0.02, x=-0.127, bevel=0.003)
    part(worn, 0.14, 0.34, 0.32, 0.44, 0.012, x=-0.138, bevel=0)
    # forward assist and charging handle
    tube(steel, -0.1, 0.06, 0.05, 0.42, x=-0.15, segments=8)
    part(poly, -0.42, -0.24, 0.5, 0.58, 0.28, bevel=0.012)
    # selector and takedown pins
    tube(worn, -0.012, 0.012, 0.03, 0.18, x=0.12, segments=6)
    # pistol grip, raked back, with a beavertail and finger swell
    profile(
        poly,
        [(0.1, 0.08), (-0.08, 0.08), (-0.14, 0.02), (-0.26, -0.42), (-0.02, -0.46), (0.02, -0.26), (0.08, -0.14), (0.14, -0.06)],
        0.17,
        bevel=0.02,
    )
    # trigger guard and trigger
    part(worn, 0.08, 0.38, -0.1, -0.08, 0.05)
    part(worn, 0.36, 0.39, -0.1, 0.06, 0.05)
    part(steel, 0.2, 0.235, -0.07, 0.08, 0.035)
    # curved magazine, ribbed
    profile(
        poly,
        [(0.44, -0.08), (0.78, -0.08), (0.7, -0.42), (0.6, -0.68), (0.3, -0.62), (0.4, -0.38)],
        0.17,
        bevel=0.012,
    )
    for k in range(4):
        v = -0.2 - k * 0.1
        shift = 0.0 + k * k * 0.009
        part(worn, 0.42 - shift, 0.68 - shift, v, v + 0.018, 0.176, bevel=0)
    # handguard: faceted tube with vented slots down the side
    profile(
        wood,
        [(0.98, 0.28), (0.98, 0.52), (1.04, 0.56), (1.82, 0.56), (1.86, 0.52), (1.86, 0.28), (1.82, 0.24), (1.04, 0.24)],
        0.25,
        bevel=0.018,
    )
    for k in range(5):
        u = 1.1 + k * 0.145
        for side in (-1, 1):
            part(rubber, u, u + 0.1, 0.33, 0.43, 0.012, x=side * 0.126, bevel=0)
    # picatinny rail along the top: the teeth are what make it read as a rail
    part(steel, -0.1, 1.84, 0.56, 0.585, 0.15, bevel=0.004)
    for k in range(38):
        u = -0.08 + k * 0.05
        part(steel, u, u + 0.028, 0.585, 0.61, 0.15, bevel=0)
    # barrel, gas block, front post, muzzle brake with cut ports
    tube(steel, 1.8, 2.24, 0.045, 0.4)
    part(worn, 1.88, 2.0, 0.34, 0.5, 0.12)
    profile(steel, [(1.9, 0.5), (1.98, 0.5), (1.96, 0.72), (1.92, 0.72)], 0.04, bevel=0.004)
    profile(steel, [(1.88, 0.5), (2.0, 0.5), (1.98, 0.56), (1.9, 0.56)], 0.1, bevel=0.004)
    tube(worn, 2.2, 2.38, 0.07, 0.4, segments=8)
    for u in (2.25, 2.31):
        part(rubber, u, u + 0.025, 0.36, 0.44, 0.145, bevel=0)
    # vertical foregrip, tapered and ribbed
    cyl(poly, 0.075, 0.06, 0.36, (0, -1.12, 0.07), segments=10)
    for v in (-0.04, 0.03, 0.1):
        cyl(rubber, 0.076, 0.074, 0.018, (0, -1.12, v), segments=10)
    cyl(worn, 0.08, 0.08, 0.03, (0, -1.12, -0.115), segments=10)
    # buffer tube and an adjustable stock with a cheek rest and rubber butt pad
    tube(worn, -0.98, -0.4, 0.075, 0.38)
    profile(
        wood,
        [(-0.62, 0.3), (-0.62, 0.48), (-0.72, 0.54), (-1.14, 0.54), (-1.18, 0.5), (-1.2, 0.0), (-1.1, -0.04), (-0.94, 0.14), (-0.74, 0.24)],
        0.2,
        bevel=0.02,
    )
    profile(rubber, [(-1.18, 0.54), (-1.24, 0.52), (-1.26, -0.04), (-1.2, -0.05)], 0.21, bevel=0.012)
    part(steel, -0.92, -0.82, 0.22, 0.31, 0.215, bevel=0.004)
    # open reflex sight on the rail: a hood you actually look through
    part(worn, 0.38, 0.7, 0.6, 0.66, 0.2)
    profile(steel, [(0.42, 0.66), (0.66, 0.66), (0.62, 0.72), (0.46, 0.72)], 0.24, bevel=0.006)
    for side in (-1, 1):
        part(steel, 0.5, 0.62, 0.66, 0.93, 0.035, x=side * 0.2, bevel=0.004)
    part(steel, 0.5, 0.62, 0.92, 0.96, 0.44, bevel=0.004)
    box(f"{a}_Glass", (0.37, 0.008, 0.24), (0, -0.58, 0.8))
    box(f"{a}_Dot", (0.014, 0.008, 0.014), (0, -0.57, 0.76))


# --- P9 Sidearm -----------------------------------------------------------------------------


def sidearm():
    a = "P9Sidearm"
    steel, worn, poly = f"{a}_Steel", f"{a}_Worn", f"{a}_Polymer"
    # slide: a chamfered top, cut down at the muzzle
    profile(
        steel,
        [(-0.16, 0.2), (-0.16, 0.38), (-0.1, 0.42), (0.6, 0.42), (0.64, 0.38), (0.64, 0.2)],
        0.155,
        bevel=0.012,
    )
    # rear and front slide serrations
    for k in range(7):
        u = -0.13 + k * 0.026
        part(worn, u, u + 0.012, 0.23, 0.38, 0.162, bevel=0)
    for k in range(4):
        u = 0.46 + k * 0.026
        part(worn, u, u + 0.012, 0.23, 0.38, 0.162, bevel=0)
    # ejection port and barrel hood
    part(worn, 0.08, 0.28, 0.35, 0.425, 0.1, x=-0.03, bevel=0)
    tube(worn, 0.6, 0.65, 0.05, 0.31, segments=10)
    tube(poly, 0.645, 0.651, 0.032, 0.31, segments=8)
    # frame: dust cover with a short rail, then down into the grip
    profile(
        poly,
        [(-0.14, 0.2), (0.62, 0.2), (0.62, 0.12), (0.34, 0.1), (0.34, 0.06), (0.14, 0.04), (0.1, 0.0), (0.06, -0.14), (0.05, -0.46), (-0.2, -0.48), (-0.17, -0.16), (-0.2, 0.06)],
        0.15,
        bevel=0.018,
    )
    for k in range(3):
        u = 0.42 + k * 0.05
        part(worn, u, u + 0.024, 0.1, 0.122, 0.11, bevel=0)
    # grip panel with a stippled-looking inset, magazine base
    profile(worn, [(0.03, -0.1), (0.02, -0.42), (-0.17, -0.43), (-0.15, -0.14), (-0.17, 0.0)], 0.158, bevel=0.004)
    part(steel, -0.21, 0.07, -0.53, -0.47, 0.13, bevel=0.012)
    # trigger guard and trigger
    profile(
        poly,
        [(0.1, 0.08), (0.36, 0.08), (0.37, -0.1), (0.1, -0.11), (0.1, -0.08), (0.33, -0.07), (0.33, 0.05), (0.1, 0.05)],
        0.06,
        bevel=0.004,
    )
    part(steel, 0.16, 0.19, -0.04, 0.08, 0.035)
    # slide release, hammer, sights
    part(worn, 0.02, 0.2, 0.18, 0.21, 0.165, bevel=0.003)
    profile(steel, [(-0.17, 0.3), (-0.22, 0.36), (-0.24, 0.44), (-0.2, 0.44), (-0.15, 0.36)], 0.05, bevel=0.003)
    part(steel, 0.55, 0.59, 0.42, 0.465, 0.03, bevel=0.002)
    for side in (-1, 1):
        part(steel, -0.14, -0.1, 0.42, 0.47, 0.035, x=side * 0.04, bevel=0.002)
    part(steel, -0.14, -0.1, 0.42, 0.438, 0.115, bevel=0.002)


# --- gas mask: origin at the head's centre ---------------------------------------------------


MASK_X, MASK_Z, MASK_DEPTH = 0.66, 0.66, 0.56


def mask_front(x, z):
    """How far forward the mask's face sits at (x, z): a dome, fuller over the nose and jaw."""
    inside = 1 - abs(x / MASK_X) ** 3 - abs((z + 0.08) / MASK_Z) ** 3
    dome = max(0.0, inside) ** (1 / 3)
    snout = math.exp(-((x / 0.3) ** 2) - (((z + 0.26) / 0.3) ** 2)) * 0.2
    return 0.1 + dome * (MASK_DEPTH + snout)


def on_mask(x, z, lift=0.0):
    """A point on the mask's surface and a rotation that sits flush to it."""
    step = 0.04
    slope_x = (mask_front(x + step, z) - mask_front(x - step, z)) / (2 * step)
    slope_z = (mask_front(x, z + step) - mask_front(x, z - step)) / (2 * step)
    normal = Vector((slope_x, -1, slope_z)).normalized()
    centre = Vector((x, -mask_front(x, z), z)) + normal * lift
    rotation = normal.to_track_quat("Z", "Y").to_euler()
    return centre, tuple(rotation), normal


def gas_mask():
    a = "GasMask"
    rubber, filt, glass, metal, strap = f"{a}_Mask", f"{a}_Filter", f"{a}_Glass", f"{a}_Buckle", f"{a}_Leather"
    # the face piece: a shell over the front of the head only, the head itself fills the back
    bm = bmesh.new()
    columns, rows = 26, 26
    grid = []
    for i in range(columns + 1):
        line = []
        for j in range(rows + 1):
            ax = (i / columns) * 2 - 1
            az = (j / rows) * 2 - 1
            # squircle the grid onto the mask's outline, so it ends in a clean sealing edge
            x = ax * math.sqrt(1 - az * az / 2) * MASK_X * 0.995
            z = az * math.sqrt(1 - ax * ax / 2) * MASK_Z * 0.995 - 0.08
            line.append(bm.verts.new((x, -mask_front(x, z), z)))
        grid.append(line)
    for i in range(columns):
        for j in range(rows):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=-0.03)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    commit(rubber, bm, smooth=True)
    # two round eyepieces standing proud in metal rings
    for side in (-1, 1):
        centre, rotation, _ = on_mask(side * 0.27, 0.16)
        cyl(rubber, 0.215, 0.18, 0.1, centre, rotation, segments=24)
        ring, rotation, normal = on_mask(side * 0.27, 0.16, 0.05)
        cyl(metal, 0.178, 0.178, 0.03, ring, rotation, segments=24)
        cyl(glass, 0.15, 0.15, 0.02, ring + normal * 0.012, rotation, segments=24)
    # a voicemitter and exhale valve at the chin
    centre, rotation, normal = on_mask(0.0, -0.36, 0.0)
    cyl(rubber, 0.13, 0.1, 0.13, centre + normal * 0.05, rotation, segments=16)
    cyl(metal, 0.105, 0.105, 0.02, centre + normal * 0.115, rotation, segments=16)
    # the filter canister screwed in at the cheek
    centre, rotation, normal = on_mask(0.33, -0.3, 0.0)
    cyl(rubber, 0.14, 0.12, 0.12, centre + normal * 0.04, rotation, segments=18)
    cyl(metal, 0.125, 0.125, 0.04, centre + normal * 0.11, rotation, segments=18)
    cyl(filt, 0.2, 0.2, 0.24, centre + normal * 0.24, rotation, segments=22)
    for offset in (0.16, 0.24, 0.32):
        cyl(metal, 0.204, 0.204, 0.012, centre + normal * offset, rotation, segments=22)
    cyl(metal, 0.205, 0.205, 0.018, centre + normal * 0.36, rotation, segments=22)
    cyl(rubber, 0.16, 0.16, 0.006, centre + normal * 0.37, rotation, segments=22)
    # head harness: straps round the skull from the mask's edge, buckled at the temples
    for z0, z1 in ((0.32, 0.56), (-0.02, 0.1), (-0.34, -0.34)):
        path = []
        for k in range(17):
            t = k / 16
            angle = -0.42 + t * (math.pi + 0.84)
            r = 0.63
            path.append((math.cos(angle) * r, math.sin(angle) * r, z0 + (z1 - z0) * math.sin(t * math.pi)))
        band(strap, path, 0.085, 0.018)
    for side in (-1, 1):
        box(metal, (0.022, 0.08, 0.09), (side * 0.65, -0.28, 0.33), bevel=0.005)
        box(metal, (0.022, 0.08, 0.09), (side * 0.65, -0.28, -0.34), bevel=0.005)


# --- satchel: the bag mounts on LowerTorso, its strap on UpperTorso ---------------------------


def satchel():
    a = "SatchelBag"
    canvas, flap, leather, buckle = f"{a}_Canvas", f"{a}_Flap", f"{a}_Leather", f"{a}_Buckle"
    # sits on the right hip, in front of the back seam
    x, y, z = 1.18, 0.02, -0.62
    rounded(canvas, (0.34, 1.02, 0.84), (x, y, z), roundness=0.4)
    # front pocket with its own panel
    rounded(canvas, (0.09, 0.66, 0.36), (x + 0.17, y, z - 0.2), roundness=0.32)
    # a flap folding over the top and down the outside, its corners sagging
    rounded(flap, (0.38, 1.05, 0.07), (x + 0.01, y, z + 0.42), roundness=0.4, segments=4)
    rounded(flap, (0.065, 1.05, 0.44), (x + 0.19, y, z + 0.22), rot=(0, 0.05, 0), roundness=0.4, segments=4)
    for offset in (-0.27, 0.27):
        box(leather, (0.02, 0.1, 0.42), (x + 0.232, y + offset, z + 0.14), bevel=0.004)
        box(buckle, (0.028, 0.15, 0.1), (x + 0.245, y + offset, z + 0.02), bevel=0.006)
        box(leather, (0.03, 0.05, 0.028), (x + 0.26, y + offset, z + 0.02))
    # strap rings at both ends, where the strap comes down to meet the bag
    for offset in (-0.49, 0.49):
        cyl(buckle, 0.05, 0.05, 0.02, (x, y + offset, z + 0.34), (0, math.pi / 2, 0), segments=10)

    a = "SatchelStrap"
    # worn across the body: from the left shoulder, over the chest and back, to the right hip
    strap, ring = f"{a}_Leather", f"{a}_Buckle"
    band(strap, [(-0.74, -0.51, 0.8), (0.1, -0.525, 0.04), (1.05, -0.5, -0.8)], 0.13, 0.018)
    band(strap, [(-0.74, 0.51, 0.8), (0.1, 0.525, 0.04), (1.05, 0.5, -0.8)], 0.13, 0.018)
    band(strap, [(-0.74, -0.51, 0.8), (-0.7, -0.3, 0.82), (-0.7, 0.0, 0.83), (-0.7, 0.3, 0.82), (-0.74, 0.51, 0.8)], 0.13, 0.018)
    box(ring, (0.1, 0.022, 0.14), (-0.14, -0.54, 0.26), (0, 0.72, 0), bevel=0.005)


# --- rucksack: mounts on UpperTorso, sitting on the back ---------------------------------------


def rucksack():
    a = "Rucksack"
    canvas, flap, leather, buckle, roll = f"{a}_Canvas", f"{a}_Flap", f"{a}_Leather", f"{a}_Buckle", f"{a}_Roll"
    y = 0.98
    rounded(canvas, (1.38, 0.72, 1.56), (0, y, -0.1), roundness=0.24)
    # outer pocket with its strap and stitched flap
    rounded(canvas, (0.92, 0.26, 0.62), (0, y + 0.42, -0.4), roundness=0.26)
    rounded(flap, (0.96, 0.08, 0.24), (0, y + 0.55, -0.16), roundness=0.3)
    box(buckle, (0.1, 0.03, 0.09), (0, y + 0.6, -0.22), bevel=0.006)
    box(leather, (0.07, 0.02, 0.24), (0, y + 0.595, -0.33), bevel=0.003)
    # side pouches
    for side in (-1, 1):
        rounded(canvas, (0.24, 0.5, 0.74), (side * 0.78, y + 0.04, -0.36), roundness=0.3)
        box(leather, (0.26, 0.05, 0.05), (side * 0.78, y + 0.3, -0.2))
    # a floppy top flap cinched by two straps
    rounded(flap, (1.42, 0.8, 0.26), (0, y + 0.03, 0.72), roundness=0.42)
    for side in (-1, 1):
        box(leather, (0.1, 0.02, 0.86), (side * 0.36, y + 0.385, 0.26), bevel=0.003)
        box(buckle, (0.14, 0.03, 0.09), (side * 0.36, y + 0.4, 0.34), bevel=0.006)
    # bedroll strapped on top, the first thing you see from behind
    cyl(roll, 0.25, 0.25, 1.5, (0, y + 0.02, 1.0), (0, math.pi / 2, 0), segments=14)
    for side in (-1, 1):
        cyl(roll, 0.14, 0.14, 0.02, (side * 0.755, y + 0.02, 1.0), (0, math.pi / 2, 0), segments=12)
        cyl(leather, 0.265, 0.265, 0.08, (side * 0.46, y + 0.02, 1.0), (0, math.pi / 2, 0), segments=14)
    # shoulder straps over the top of the torso and down the front
    for side in (-1, 1):
        x = side * 0.5
        band(
            leather,
            [(x, 0.6, 0.62), (x, 0.42, 0.8), (x, 0.0, 0.84), (x, -0.42, 0.8), (x, -0.53, 0.5), (x * 1.08, -0.545, 0.0), (x * 1.3, -0.5, -0.5)],
            0.17,
            0.022,
        )
        box(buckle, (0.13, 0.025, 0.07), (x, -0.56, 0.3), bevel=0.005)


ASSETS = (carbine, sidearm, gas_mask, satchel, rucksack)


def box_uvs(bm, tile):
    uv = bm.loops.layers.uv.new("UVMap")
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
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    for face in bm.faces:
        face.smooth = key in SMOOTH
    box_uvs(bm, TILE.get(key.split("_", 1)[1], UV_STUDS))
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


def render_previews(by_asset):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = False
    scene.render.resolution_x, scene.render.resolution_y = 1400, 800
    world = bpy.data.worlds.new("Preview")
    world.color = (0.32, 0.33, 0.34)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 60
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    views = {
        "R4Carbine": ((9, -1.4, 1.8), (0, -0.6, 0.25)),
        "P9Sidearm": ((3.2, -0.8, 0.8), (0, -0.2, 0)),
        "GasMask": ((2.2, -3.4, 0.6), (0, -0.4, -0.05)),
        "SatchelBag": ((4.4, -3.2, 0.5), (0.8, 0, -0.3)),
        "Rucksack": ((3.6, 5, 2.2), (0, 0.8, 0.2)),
    }
    for asset, (position, target) in views.items():
        for name, objects in by_asset.items():
            for obj in objects:
                visible = name == asset or (asset == "SatchelBag" and name == "SatchelStrap")
                obj.hide_render = not visible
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
    box("Origin_Marker", (0.02, 0.02, 0.02), (0, 0, 0))

    by_asset, report = {}, {}
    for key in sorted(pieces):
        obj = finish(key)
        asset = key.split("_", 1)[0]
        by_asset.setdefault(asset, []).append(obj)
        report[asset] = report.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    by_asset.pop("Origin")

    render_previews(by_asset)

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
    print("BUILD_RESULT", report)


main()
