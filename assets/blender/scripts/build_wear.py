"""Builds AFTERGROWTH's wearable kit the way Deepwoken builds equipment: pieces shaped to the
blocky avatar instead of perched on it. Coats are oversized shells round each body part
(torso, each arm segment, a long skirt round the legs) with lapels, piping and buckled straps;
hats sit on the head with thick brims, bands and buckles; hoods drape onto the shoulders; boots
are chunky shells with cuffs, straps and toe caps; packs carry bedrolls and gear strapped on.
All original.

    blender -b --factory-startup --python assets/blender/scripts/build_wear.py -- .

Sizes are studs, measured off our R15 rig. Blender -Y is forward (Roblox -Z), Z is up. Each
asset's origin is the centre of the body part it mounts on (MOUNTS), so Util/Look welds it
straight on; limb pieces are symmetric and fit either side. Every asset is split into one
mesh per material, "<Asset>_<Material>": Cloth, Trim and Fur take a style's colours
(Config/Appearance `tint`), the rest keep the looks in scripts/studio/import_wear.luau.

Outputs assets/export/Wear_Kit.fbx, previews in assets/blender/previews/wear/ and
assets/blender/Wear_Kit.blend.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else os.getcwd()
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "wear")
NAME = "Wear_Kit"
TAU = math.tau

pieces = {}
SMOOTH = set()
MOUNTS = {}

PREVIEW = {
    "Cloth": (0.16, 0.17, 0.13),
    "Trim": (0.36, 0.08, 0.06),
    "Fur": (0.55, 0.5, 0.4),
    "Leather": (0.16, 0.08, 0.04),
    "Metal": (0.45, 0.45, 0.43),
    "Brass": (0.6, 0.45, 0.16),
    "Lens": (0.04, 0.06, 0.07),
    "Clear": (0.7, 0.8, 0.85),
    "Rubber": (0.025, 0.025, 0.025),
    "Strap": (0.05, 0.05, 0.04),
    "Plastic": (0.6, 0.48, 0.08),
    "Light": (1.0, 0.95, 0.7),
}

# the rig, LowerTorso at the origin: (centre, size) in Blender axes
PARTS = {
    "Head": ((0, 0, 2.39), (1.16, 1.16, 1.18)),
    "UpperTorso": ((0, 0, 1.0), (1.94, 1.0, 1.7)),
    "LowerTorso": ((0, 0, 0), (1.99, 1.0, 0.4)),
    "LeftUpperArm": ((-1.5, 0, 1.17), (1.0, 1.0, 1.24)),
    "RightUpperArm": ((1.5, 0, 1.17), (1.0, 1.0, 1.24)),
    "LeftLowerArm": ((-1.5, 0, 0.58), (1.0, 1.0, 1.12)),
    "RightLowerArm": ((1.5, 0, 0.58), (1.0, 1.0, 1.12)),
    "LeftHand": ((-1.5, 0, -0.05), (0.98, 1.03, 0.32)),
    "RightHand": ((1.5, 0, -0.05), (0.98, 1.03, 0.32)),
    "LeftUpperLeg": ((-0.5, 0, -0.62), (0.99, 0.97, 1.36)),
    "RightUpperLeg": ((0.5, 0, -0.62), (0.99, 0.97, 1.36)),
    "LeftLowerLeg": ((-0.5, 0, -1.4), (0.99, 0.97, 1.3)),
    "RightLowerLeg": ((0.5, 0, -1.4), (0.99, 0.97, 1.3)),
    "LeftFoot": ((-0.5, 0, -2.05), (1.01, 1.0, 0.31)),
    "RightFoot": ((0.5, 0, -2.05), (1.01, 1.0, 0.31)),
}
# what a limb piece is also worn on, for the previews (Look is told the same by Config/Appearance)
PAIRS = {"LeftUpperArm": "RightUpperArm", "LeftLowerArm": "RightLowerArm", "LeftHand": "RightHand",
         "LeftLowerLeg": "RightLowerLeg", "LeftFoot": "RightFoot", "LeftUpperLeg": "RightUpperLeg"}


def matrix(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


def commit(key, bm, transform=None, smooth=True):
    if transform is not None:
        bmesh.ops.transform(bm, matrix=transform, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(key)
    bm.to_mesh(mesh)
    bm.free()
    pieces.setdefault(key, []).append(mesh)
    if smooth:
        SMOOTH.add(key)


# ------------------------------------------------------------------- shape makers


def se(t, n):
    """A point on a superellipse of exponent n: 2 is a circle, 6-8 a soft-cornered box."""
    c, s = math.cos(t), math.sin(t)
    return math.copysign(abs(c) ** (2 / n), c), math.copysign(abs(s) ** (2 / n), s)


def angle(u):
    """u = 0 is the back (+Y), 0.5 the front (-Y), going round through +X."""
    return TAU * u + math.pi / 2


def sheet(key, fn, nu=24, nv=12, thickness=0.04, closed_u=False, smooth=True):
    """A surface from fn(u, v) -> point, given a thickness so it reads as a solid piece."""
    bm = bmesh.new()
    cols = nu if closed_u else nu + 1
    pts = [[Vector(fn(i / nu, j / nv)) for i in range(cols)] for j in range(nv + 1)]

    def normal(i, j):
        a = pts[j][(i + 1) % cols if closed_u else min(i + 1, cols - 1)] - pts[j][(i - 1) % cols if closed_u else max(i - 1, 0)]
        b = pts[min(j + 1, nv)][i] - pts[max(j - 1, 0)][i]
        n = a.cross(b)
        return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))

    outer = [[bm.verts.new(pts[j][i]) for i in range(cols)] for j in range(nv + 1)]
    inner = [[bm.verts.new(pts[j][i] - normal(i, j) * thickness) for i in range(cols)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            k = (i + 1) % cols
            bm.faces.new((outer[j][i], outer[j][k], outer[j + 1][k], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][k], inner[j][k]))

    def rim(a, b):
        for x in range(len(a) - 1):
            bm.faces.new((a[x], a[x + 1], b[x + 1], b[x]))

    wrap = (lambda row: row + [row[0]]) if closed_u else (lambda row: row)
    rim(wrap(outer[0]), wrap(inner[0]))
    rim(wrap(outer[nv]), wrap(inner[nv]))
    if not closed_u:
        rim([outer[j][0] for j in range(nv + 1)], [inner[j][0] for j in range(nv + 1)])
        rim([outer[j][cols - 1] for j in range(nv + 1)], [inner[j][cols - 1] for j in range(nv + 1)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    commit(key, bm, smooth=smooth)


def loft(key, profile, u0=0.0, u1=1.0, nu=48, nv=12, thick=0.04, hem=None, cx=0.0, cy=0.0, smooth=True):
    """A shell round the Z axis: `profile(v)` gives (z, a, b, n) for each row, v = 0 at the top.
    `u0..u1` limits how far round it goes (open fronts); `hem(u)` drops the bottom edge."""
    closed = u0 == 0.0 and u1 == 1.0

    def fn(u, v):
        z, a, b, n = profile(v)
        x, y = se(angle(u0 + (u1 - u0) * u), n)
        drop = hem(u) * v ** 4 if hem else 0.0
        return (cx + x * a, cy + y * b, z - drop)

    sheet(key, fn, nu, nv, thick, closed_u=closed, smooth=smooth)


def ring_pts(z, a, b, n=2, u0=0.0, u1=1.0, count=48, cx=0.0, cy=0.0, wobble=None):
    pts = []
    for i in range(count + 1):
        u = u0 + (u1 - u0) * i / count
        x, y = se(angle(u), n)
        pts.append((cx + x * a, cy + y * b, z + (wobble(u) if wobble else 0)))
    return pts


def tube(key, path, r, segments=10, smooth=True):
    """A round tube along a path: piping, cords, rolled blankets."""
    bm = bmesh.new()
    points = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(points):
        ahead = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = ahead.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        up = side.cross(ahead).normalized()
        rings.append([bm.verts.new(p + (side * math.cos(TAU * k / segments) + up * math.sin(TAU * k / segments)) * r) for k in range(segments)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    commit(key, bm, smooth=smooth)


def rim(key, z, a, b, n=2, r=0.025, u0=0.0, u1=1.0, cx=0.0, cy=0.0, wobble=None):
    tube(key, ring_pts(z, a, b, n, u0, u1, 56, cx, cy, wobble), r, 8)


def strap(key, path, width, thickness=0.035, center=(0, 0)):
    """A flat strap along `path`, its face turned out from a vertical axis through `center`."""
    bm = bmesh.new()
    points = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(points):
        ahead = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        out = Vector((p.x - center[0], p.y - center[1], 0))
        out = out.normalized() if out.length > 1e-4 else Vector((0, -1, 0))
        up = ahead.cross(out)
        up = up.normalized() if up.length > 1e-4 else Vector((0, 0, 1))
        out = up.cross(ahead).normalized()
        h = width / 2
        rings.append([bm.verts.new(p + up * h), bm.verts.new(p - up * h), bm.verts.new(p - up * h + out * thickness), bm.verts.new(p + up * h + out * thickness)])
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    commit(key, bm, smooth=False)


def band(key, z0, z1, a, b, n, thick=0.035, u0=0.0, u1=1.0, cx=0.0, cy=0.0):
    """A strap or cuff wrapped round a body part, between heights z0 (top) and z1."""
    loft(key, lambda v: (z0 + (z1 - z0) * v, a, b, n), u0, u1, 48, 1, thick, cx=cx, cy=cy, smooth=False)


def rounded(key, size, loc=(0, 0, 0), rot=(0, 0, 0), roundness=0.25, segments=4):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=segments, use_grid_fill=True)
    half = Vector(size) / 2
    radius = min(size) * roundness
    for v in bm.verts:
        p = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        inner = Vector(tuple(max(-half[i] + radius, min(half[i] - radius, p[i])) for i in range(3)))
        d = p - inner
        v.co = inner + d.normalized() * radius if d.length > 1e-6 else p
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    commit(key, bm, matrix(loc, rot), smooth=True)


def box(key, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.01):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    commit(key, bm, matrix(loc, rot), smooth=False)


def cyl(key, r1, r2, depth, loc=(0, 0, 0), rot=(0, 0, 0), segments=16):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    commit(key, bm, matrix(loc, rot), smooth=True)


def ball(key, r, loc=(0, 0, 0), scale=(1, 1, 1), segments=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(6, segments // 2), radius=r)
    commit(key, bm, matrix(loc, (0, 0, 0), scale), smooth=True)


def lathe(key, profile, segments=40, loc=(0, 0, 0), scale=(1, 1, 1), smooth=True):
    """Spins a closed (radius, height) outline round Z: crowns, domes, buttons."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((math.cos(TAU * i / segments) * r, math.sin(TAU * i / segments) * r, z)) for i in range(segments)])
    for a, b in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    holes = [e for e in bm.edges if e.is_boundary]
    if holes:
        bmesh.ops.holes_fill(bm, edges=holes, sides=0)
    commit(key, bm, matrix(loc, (0, 0, 0), scale), smooth)


def buckle(key, at, facing, w=0.14, h=0.12, depth=0.025):
    """A frame buckle on a surface: four bars and a prong, facing the direction given (XY)."""
    yaw = math.atan2(facing[0], -facing[1])
    rot = (0, 0, yaw)
    m = matrix(at, rot)
    for size, off in (((w, depth, 0.025), (0, 0, h / 2)), ((w, depth, 0.025), (0, 0, -h / 2)),
                      ((0.025, depth, h), (-w / 2, 0, 0)), ((0.025, depth, h), (w / 2, 0, 0)), ((0.012, depth, h), (0, -0.004, 0))):
        loc = m @ Vector(off)
        box(key, size, tuple(loc), rot, bevel=0.004)


def button(key, at, facing, r=0.035):
    yaw = math.atan2(facing[0], -facing[1])
    cyl(key, r, r * 0.85, 0.025, at, (math.pi / 2, 0, yaw), 12)


def mount(asset, part):
    MOUNTS[asset] = part


def fringe(key, path, count, length, width=0.03, depth=0.012):
    for i in range(count):
        p = Vector(path[int(i / max(1, count - 1) * (len(path) - 1))])
        box(key, (width, depth, length), (p.x, p.y, p.z - length / 2), bevel=0)


# ------------------------------------------------------------------- head (origin: head centre, r 0.58)


def crown_profile(base, height, r, top_r=0.0, dent=0.0):
    out = [(r, base)]
    for k in range(1, 11):
        t = k / 10
        out.append((r - (r - top_r) * t ** 3 - 0.02 * t, base + height * math.sin(t * math.pi / 2)))
    if dent:
        out += [(top_r * 0.6, base + height - dent * 0.6), (0.001, base + height - dent)]
    else:
        out.append((0.001, base + height + 0.005))
    return out


def brim(key, r0, r1, z, droop_front=0.0, curl_sides=0.0, droop_all=0.0, thick=0.045, oval=1.0):
    def fn(u, v):
        x, y = se(angle(u), 2)
        r = r0 + (r1 - r0) * v
        zz = z - droop_front * (y * y) * v * v + curl_sides * (x * x) ** 1.5 * v * v - droop_all * v * v
        return (x * r, y * r * oval, zz)
    sheet(key, fn, 56, 5, thick, closed_u=True)
    return [fn(i / 56, 1.0) for i in range(57)]


HEAD_R = 0.58  # the classic head: a cylinder this wide, rounding off above z 0.42 to its top at 0.59


def hat_crown(key, z_bottom, z_wall, dome, margin=0.045, oval=1.0, pinch=0.0, crease=0.0, flat=0.6, thick=0.045):
    """A hat's crown fitted to the blocky head, as Deepwoken fits them: straight sides close round
    the head up to `z_wall`, then rounding over by `dome` (`flat` < 1 keeps the top square-ish).
    `pinch` nips the front in, `crease` presses a dent down the top."""
    R = HEAD_R + margin

    def fn(u, v):
        x, y = se(angle(u), 2)
        if v <= 0.45:
            t = 0.0
            z = z_bottom + (z_wall - z_bottom) * v / 0.45
            r = R
        else:
            t = (v - 0.45) / 0.55
            z = z_wall + dome * math.sin(t * math.pi / 2)
            r = R * math.cos(t * math.pi / 2) ** flat + 0.002
        r *= 1 - pinch * max(0.0, -y) * t * t
        z -= crease * (1 - abs(x)) ** 2 * t ** 4
        return (x * r, y * r * oval, z)

    sheet(key, fn, 56, 14, thick, closed_u=True)


def beanie():
    a = "Beanie"
    mount(a, "Head")
    hat_crown(f"{a}_Cloth", 0.2, 0.46, 0.2, margin=0.05, flat=0.45, thick=0.05)
    # a folded cuff round the brow, ribbed
    loft(f"{a}_Cloth", lambda v: (0.4 - 0.2 * v, HEAD_R + 0.085, HEAD_R + 0.085, 2), thick=0.05, nv=2)
    for k in range(44):
        t = angle(k / 44)
        r = HEAD_R + 0.1
        box(f"{a}_Cloth", (0.026, 0.024, 0.19), (math.cos(t) * r, math.sin(t) * r, 0.3), (0, 0, t + math.pi / 2), bevel=0.005)
    rim(f"{a}_Cloth", 0.4, HEAD_R + 0.095, HEAD_R + 0.095, r=0.022)


def fedora():
    a = "Fedora"
    mount(a, "Head")
    hat_crown(f"{a}_Cloth", 0.28, 0.5, 0.2, margin=0.05, oval=1.06, pinch=0.16, crease=0.07, flat=0.35)
    band(f"{a}_Trim", 0.4, 0.29, HEAD_R + 0.06, (HEAD_R + 0.06) * 1.06, 2, 0.026)
    edge = brim(f"{a}_Cloth", HEAD_R + 0.04, 1.0, 0.3, droop_front=0.08, curl_sides=0.06, oval=1.05, thick=0.035)
    tube(f"{a}_Trim", edge, 0.018, 8)
    box(f"{a}_Trim", (0.05, 0.025, 0.16), (0.58, -0.22, 0.36), (0.3, 0, -0.4), bevel=0.004)


def western():
    a = "WesternHat"
    mount(a, "Head")
    hat_crown(f"{a}_Cloth", 0.28, 0.54, 0.2, margin=0.05, oval=1.08, pinch=0.1, crease=0.1, flat=0.3)
    band(f"{a}_Leather", 0.4, 0.29, HEAD_R + 0.06, (HEAD_R + 0.06) * 1.08, 2, 0.026)
    cyl(f"{a}_Brass", 0.05, 0.05, 0.02, (0.0, -(HEAD_R + 0.07) * 1.08, 0.345), (math.pi / 2, 0, 0), 14)
    edge = brim(f"{a}_Cloth", HEAD_R + 0.04, 1.12, 0.3, droop_front=0.06, curl_sides=0.3, oval=1.0, thick=0.035)
    tube(f"{a}_Leather", edge, 0.017, 8)


def tophat():
    a = "TopHat"
    mount(a, "Head")
    R = HEAD_R + 0.05
    lathe(f"{a}_Cloth", [(0.001, 1.02), (R + 0.02, 1.02), (R + 0.03, 1.0), (R - 0.02, 0.62), (R, 0.3), (R - 0.04, 0.3)])
    band(f"{a}_Trim", 0.44, 0.3, R + 0.01, R + 0.01, 2, 0.026)
    buckle(f"{a}_Brass", (0, -(R + 0.035), 0.37), (0, -1), 0.17, 0.13)
    edge = brim(f"{a}_Cloth", R - 0.01, 0.92, 0.3, droop_front=0.04, curl_sides=0.2, thick=0.035)
    tube(f"{a}_Trim", edge, 0.016, 8)


def boonie():
    a = "Boonie"
    mount(a, "Head")
    hat_crown(f"{a}_Cloth", 0.27, 0.5, 0.13, margin=0.055, flat=0.25)
    band(f"{a}_Trim", 0.4, 0.29, HEAD_R + 0.065, HEAD_R + 0.065, 2, 0.026)
    for k in range(8):
        t = angle(k / 8 + 0.03)
        r = HEAD_R + 0.08
        box(f"{a}_Trim", (0.045, 0.03, 0.13), (math.cos(t) * r, math.sin(t) * r, 0.345), (0, 0, t + math.pi / 2), bevel=0.004)
    edge = brim(f"{a}_Cloth", HEAD_R + 0.04, 0.95, 0.29, droop_all=0.15, thick=0.035)
    for k in range(3):
        rim(f"{a}_Trim", 0.28 - k * 0.04, 0.7 + k * 0.08, 0.7 + k * 0.08, r=0.007)
    tube(f"{a}_Strap", [(0.62, 0.0, 0.29), (0.6, -0.2, -0.3), (0.0, -0.45, -0.62), (-0.6, -0.2, -0.3), (-0.62, 0.0, 0.29)], 0.013, 6)


def patrol_cap():
    a = "PatrolCap"
    mount(a, "Head")
    loft(f"{a}_Trim", lambda v: (0.44 - 0.2 * v, HEAD_R + 0.05, HEAD_R + 0.05, 2), thick=0.04, nv=2)
    # a stiff crown, flat on top and a little wider than the band, tipped forward
    lathe(f"{a}_Cloth", [(0.001, 0.62), (0.7, 0.6), (0.71, 0.565), (0.66, 0.5), (HEAD_R + 0.05, 0.44)], scale=(1, 1.05, 1))
    sheet(f"{a}_Leather", lambda u, v: (math.cos(math.pi * (0.15 + 0.7 * u)) * (HEAD_R + 0.04 + 0.28 * v), -math.sin(math.pi * (0.15 + 0.7 * u)) * (HEAD_R + 0.04 + 0.28 * v), 0.26 - 0.1 * v), 24, 4, 0.03)
    tube(f"{a}_Brass", [(-0.38, -0.5, 0.29), (0.0, -0.64, 0.29), (0.38, -0.5, 0.29)], 0.012, 6)
    box(f"{a}_Brass", (0.15, 0.025, 0.12), (0, -(HEAD_R + 0.065), 0.36), bevel=0.006)


def ball_cap():
    a = "BallCap"
    mount(a, "Head")
    hat_crown(f"{a}_Cloth", 0.24, 0.42, 0.22, margin=0.045, flat=0.5)
    sheet(f"{a}_Trim", lambda u, v: ((u - 0.5) * 0.98 * (1 - v * 0.2), -(HEAD_R + 0.02) - v * 0.46, 0.26 - v * 0.04 - ((u - 0.5) ** 2) * 0.22), 18, 6, 0.035)
    ball(f"{a}_Cloth", 0.045, (0, 0, 0.66), (1, 1, 0.55))
    for k in range(6):
        t = angle(k / 6 + 1 / 12)
        tube(f"{a}_Trim", [(math.cos(t) * 0.03, math.sin(t) * 0.03, 0.665), (math.cos(t) * 0.42, math.sin(t) * 0.42, 0.6), (math.cos(t) * (HEAD_R + 0.05), math.sin(t) * (HEAD_R + 0.05), 0.42), (math.cos(t) * (HEAD_R + 0.05), math.sin(t) * (HEAD_R + 0.05), 0.25)], 0.007, 5)
    box(f"{a}_Metal", (0.1, 0.025, 0.045), (0, HEAD_R + 0.06, 0.28), bevel=0.004)


def hard_hat():
    a = "HardHat"
    mount(a, "Head")
    hat_crown(f"{a}_Plastic", 0.26, 0.44, 0.3, margin=0.09, flat=0.7, thick=0.05)
    tube(f"{a}_Plastic", [(0, 0.66, 0.36), (0, 0.42, 0.68), (0, 0.0, 0.75), (0, -0.42, 0.68), (0, -0.66, 0.38)], 0.045, 10)
    brim(f"{a}_Plastic", HEAD_R + 0.08, HEAD_R + 0.24, 0.27, droop_front=-0.04, thick=0.035)
    # the miner's lamp
    rounded(f"{a}_Metal", (0.22, 0.14, 0.18), (0, -(HEAD_R + 0.15), 0.46), roundness=0.3)
    cyl(f"{a}_Light", 0.07, 0.07, 0.02, (0, -(HEAD_R + 0.23), 0.46), (math.pi / 2, 0, 0), 16)
    lathe(f"{a}_Brass", [(0.085, -0.01), (0.095, 0.0), (0.095, 0.03), (0.08, 0.03)], 16, loc=(0, -(HEAD_R + 0.22), 0.46), scale=(1, 1, 1))


def helmet():
    a = "Helmet"
    mount(a, "Head")
    R = HEAD_R + 0.08

    def shell(u, v):
        x, y = se(angle(u), 2)
        front = max(0, -y)
        low = 0.2 - 0.24 * (1 - front) + 0.06 * front
        z = low + (0.76 - low) * math.sin(v * math.pi / 2)
        r = R * math.cos(v * math.pi / 2) ** 0.55 + 0.001
        return (x * r, y * r * 1.04, z)

    sheet(f"{a}_Cloth", shell, 48, 14, 0.05, closed_u=True)
    band(f"{a}_Trim", 0.46, 0.36, R + 0.01, (R + 0.01) * 1.04, 2, 0.022)
    for side in (-1, 1):
        strap(f"{a}_Strap", [(side * 0.6, 0.0, 0.08), (side * 0.6, -0.08, -0.3), (side * 0.3, -0.38, -0.56), (0, -0.44, -0.62)], 0.065, 0.02)
        rounded(f"{a}_Metal", (0.07, 0.12, 0.09), (side * (R + 0.01), 0.05, 0.26), roundness=0.3)
    rounded(f"{a}_Trim", (0.2, 0.1, 0.12), (0, -(R - 0.03) * 1.04, 0.56), roundness=0.3)
    # goggles strapped round the shell
    band(f"{a}_Strap", 0.42, 0.36, R + 0.02, (R + 0.02) * 1.04, 2, 0.018)
    for side in (-1, 1):
        cyl(f"{a}_Rubber", 0.1, 0.095, 0.07, (side * 0.15, -(R + 0.03) * 1.04, 0.43), (math.pi / 2 - 0.3, 0, 0), 16)
        cyl(f"{a}_Lens", 0.078, 0.078, 0.02, (side * 0.15, -(R + 0.07) * 1.04, 0.44), (math.pi / 2 - 0.3, 0, 0), 16)


def hood(name, mantle_drop=0.0, peak=0.0):
    """A hood up over the head, a mantle draped from it over the shoulders, piped edges."""
    a = name
    mount(a, "Head")
    gap = 0.115

    def head(v):
        z = 0.86 - 1.14 * v
        if z > 0.22:
            r = 0.715 * math.sqrt(max(0.02, 1 - ((z - 0.22) / 0.66) ** 2))
        else:
            r = 0.715 + 0.03 * (0.22 - z)
        return (z, r, r * 1.04 + (peak * max(0, z - 0.4)), 2)

    loft(f"{a}_Cloth", head, 0.5 + gap, 1.5 - gap, 48, 14, 0.05)
    # the crown closed over the top, so the opening is only the face
    brow = 0.46
    dome = []
    for k in range(9):
        z = brow + (0.86 - brow) * k / 8
        r = 0.715 * math.sqrt(max(0.0, 1 - ((z - 0.22) / 0.66) ** 2)) + 0.02
        dome.append((max(r, 0.001), z))
    lathe(f"{a}_Cloth", dome + [(0.001, 0.88)], 48, scale=(1, 1.04, 1))
    # the mantle: from the throat out over the shoulders, nearly closed at the front
    def mantle(v):
        z = -0.24 - (0.42 + mantle_drop) * v
        t = min(1.0, v * 1.6)
        return (z, 0.76 + 0.38 * t, 0.76 - 0.12 * t, 2 + 4 * t)
    hem = (lambda u: 0.06 * abs(math.sin(u * math.pi * 9))) if mantle_drop else None
    loft(f"{a}_Cloth", mantle, 0.5 + 0.03, 1.5 - 0.03, 56, 8, 0.05, hem=hem)
    # piping round the face and down the front
    face = []
    for k in range(15):
        v = (0.86 - brow) / 1.14 + (1 - (0.86 - brow) / 1.14) * k / 14
        z, ra, rb, n = head(v)
        x, y = se(angle(0.5 + gap), n)
        face.append((x * ra, y * rb, z))
    arc = [(face[0][0] * math.cos(t), face[0][1] - 0.04 * math.sin(t), brow + 0.04 * math.sin(t)) for t in [math.pi * k / 12 for k in range(13)]]
    tube(f"{a}_Trim", list(reversed(face)) + arc[1:-1] + [(-p[0], p[1], p[2]) for p in face], 0.03, 8)
    for side in (1, -1):
        z0, ra, rb, n = mantle(0)
        z1, ra1, rb1, n1 = mantle(1)
        x0, y0 = se(angle(0.53 if side > 0 else 1.47), n)
        x1, y1 = se(angle(0.53 if side > 0 else 1.47), n1)
        tube(f"{a}_Trim", [(x0 * ra, y0 * rb, z0), (x1 * ra1, y1 * rb1, z1)], 0.03, 8)
    zb, ab, bb, nb = mantle(1)
    rim(f"{a}_Trim", zb - (0.04 if mantle_drop else 0), ab, bb, nb, 0.028, 0.53, 1.47)
    ball(f"{a}_Brass", 0.06, (0, -0.79, -0.3), (1, 0.6, 1))


def head_r(z, margin=0.03):
    """The classic head's radius at height z (it rounds off top and bottom), plus a margin."""
    edge = 0.42
    if abs(z) <= edge:
        r = 0.58
    else:
        t = min(1.0, (abs(z) - edge) / 0.18)
        r = 0.58 - 0.17 * (1 - math.sqrt(max(0.0, 1 - t * t)))
    return r + margin


def snug(key, z_top, z_bottom, margin=0.035, u0=0.0, u1=1.0, thick=0.05, nv=10, hem=None):
    """Cloth fitted round the head between two heights, following its rounded shape."""
    def row(v):
        z = z_top - (z_top - z_bottom) * v
        r = head_r(z, margin)
        return (z, r, r, 2)
    loft(key, row, u0, u1, 56, nv, thick, hem=hem)


def ribs_round(key, z_top, z_bottom, margin, count, r=0.014, u0=0.0, u1=1.0):
    for k in range(count):
        z = z_top - (z_top - z_bottom) * (k + 0.5) / count
        rim(key, z, head_r(z, margin), head_r(z, margin), 2, r, u0, u1)


def gaiter():
    """A neck gaiter pulled up over the nose, its top edge rolled."""
    a = "Gaiter"
    mount(a, "Head")
    snug(f"{a}_Cloth", -0.02, -0.66, 0.035)
    tube(f"{a}_Trim", ring_pts(-0.02, head_r(-0.02, 0.06), head_r(-0.02, 0.06), 2, count=56), 0.045, 10)
    for z in (-0.3, -0.46):
        rim(f"{a}_Cloth", z, head_r(z, 0.055), head_r(z, 0.055), 2, 0.012, 0.3, 0.7)


def knit_mask():
    """A ribbed knit mask over the lower face and a matching knit band round the brow."""
    a = "KnitMask"
    mount(a, "Head")
    snug(f"{a}_Cloth", 0.0, -0.66, 0.04)
    ribs_round(f"{a}_Cloth", 0.0, -0.6, 0.07, 7, 0.022)
    tube(f"{a}_Cloth", ring_pts(0.0, head_r(0.0, 0.07), head_r(0.0, 0.07), 2, count=56), 0.04, 10)
    b = "KnitBand"
    mount(b, "Head")
    snug(f"{b}_Cloth", 0.62, 0.24, 0.05, thick=0.06)
    ribs_round(f"{b}_Cloth", 0.6, 0.27, 0.085, 5, 0.022)
    lathe(f"{b}_Cloth", [(0.001, 0.7), (0.45, 0.68), (head_r(0.6, 0.05), 0.6)], 48)


def outlaw_mask():
    """A cowboy's bandana: fitted over the nose, folded into a point under the chin, knotted
    behind."""
    a = "OutlawMask"
    mount(a, "Head")
    snug(f"{a}_Cloth", 0.0, -0.62, 0.035, hem=lambda u: 0.22 * max(0.0, 1 - abs(u - 0.5) * 4.0) ** 1.4)
    tube(f"{a}_Cloth", ring_pts(0.0, head_r(0.0, 0.055), head_r(0.0, 0.055), 2, count=56), 0.028, 8)
    # folds where it's pulled tight round the jaw, a border near the top edge
    for side in (-1, 1):
        for k in range(3):
            z = -0.14 - 0.12 * k
            tube(f"{a}_Trim", [(side * 0.2, -head_r(z, 0.06) + 0.01, z), (side * 0.42, -head_r(z, 0.06) * 0.72, z - 0.06)], 0.012, 6)
    rim(f"{a}_Trim", -0.06, head_r(-0.06, 0.062), head_r(-0.06, 0.062), 2, 0.01, 0.6, 1.4)
    ball(f"{a}_Cloth", 0.08, (0, head_r(-0.08, 0.06), -0.08), (1.5, 0.7, 1.0))
    for side in (-1, 1):
        sheet(f"{a}_Cloth", lambda u, v, s=side: (s * (0.04 + v * 0.13) + (u - 0.5) * 0.11, head_r(-0.1, 0.07) + v * 0.07, -0.12 - v * 0.38), 4, 8, 0.018)


def wrap_goggles():
    """Wraparound goggles over the eyes: one thick frame following the face, two dark lenses,
    brass hinges, a strap round the back."""
    a = "Goggles"
    mount(a, "Head")
    zc, h = 0.08, 0.27
    snug(f"{a}_Leather", zc + h / 2, zc - h / 2, 0.05, 0.31, 0.69, thick=0.07, nv=3)
    for side in (-1, 1):
        u_mid = 0.5 + side * 0.078
        loft(f"{a}_Lens", lambda v: (zc + 0.09 - 0.18 * v, head_r(zc, 0.105), head_r(zc, 0.105), 2), u_mid - 0.064, u_mid + 0.064, 16, 3, 0.02)
        # a brass rim round each lens
        r = head_r(zc, 0.115)
        for z in (zc + 0.095, zc - 0.095):
            rim(f"{a}_Brass", z, r, r, 2, 0.014, u_mid - 0.066, u_mid + 0.066)
        for u in (u_mid - 0.066, u_mid + 0.066):
            x, y = se(angle(u), 2)
            tube(f"{a}_Brass", [(x * r, y * r, zc + 0.095), (x * r, y * r, zc - 0.095)], 0.014, 6)
        x, y = se(angle(0.5 + side * 0.19), 2)
        rounded(f"{a}_Brass", (0.08, 0.14, 0.2), (x * head_r(zc, 0.07), y * head_r(zc, 0.07), zc), roundness=0.3)
    for z in (zc + h / 2, zc - h / 2):
        rim(f"{a}_Leather", z, head_r(z, 0.09), head_r(z, 0.09), 2, 0.03, 0.31, 0.69)
    box(f"{a}_Leather", (0.1, 0.06, 0.12), (0, -head_r(zc, 0.11), zc - 0.06), bevel=0.02)
    band(f"{a}_Strap", zc + 0.07, zc - 0.07, head_r(zc, 0.04), head_r(zc, 0.04), 2, 0.025, 0.69 - 1.0, 0.31)


def round_goggles():
    """Welder's goggles: two deep round cups on the eyes, brass rims, a strap round the head."""
    a = "RoundGoggles"
    mount(a, "Head")
    zc = 0.08
    band(f"{a}_Strap", zc + 0.06, zc - 0.06, head_r(zc, 0.03), head_r(zc, 0.03), 2, 0.025)
    for side in (-1, 1):
        x = side * 0.21
        y = -math.sqrt(max(0.0, head_r(zc, 0.0) ** 2 - x * x))
        cyl(f"{a}_Leather", 0.16, 0.15, 0.16, (x, y - 0.06, zc), (math.pi / 2, 0, 0), 24)
        tube(f"{a}_Brass", [(x + math.cos(TAU * k / 28) * 0.15, y - 0.15, zc + math.sin(TAU * k / 28) * 0.15) for k in range(29)], 0.025, 8)
        cyl(f"{a}_Lens", 0.125, 0.125, 0.02, (x, y - 0.15, zc), (math.pi / 2, 0, 0), 24)
        for k in range(6):
            t = TAU * k / 6
            ball(f"{a}_Brass", 0.012, (x + math.cos(t) * 0.15, y - 0.17, zc + math.sin(t) * 0.15))
    box(f"{a}_Leather", (0.14, 0.06, 0.06), (0, -head_r(zc, 0.08), zc + 0.02), bevel=0.015)


def sunglasses():
    a = "Sunglasses"
    mount(a, "Head")
    for side in (-1, 1):
        tube(f"{a}_Metal", [(side * 0.21 + math.cos(TAU * k / 24) * 0.135, -0.615, 0.07 + math.sin(TAU * k / 24) * 0.135) for k in range(25)], 0.014, 6)
        cyl(f"{a}_Lens", 0.125, 0.125, 0.012, (side * 0.21, -0.615, 0.07), (math.pi / 2, 0, 0), 24)
        tube(f"{a}_Metal", [(side * 0.345, -0.61, 0.09), (side * 0.6, -0.42, 0.1), (side * 0.6, 0.1, 0.08)], 0.014, 6)
    tube(f"{a}_Metal", [(-0.08, -0.62, 0.11), (0, -0.635, 0.13), (0.08, -0.62, 0.11)], 0.012, 6)


def eyepatch():
    a = "Eyepatch"
    mount(a, "Head")
    tube(f"{a}_Strap", ring_pts(0.0, 0.6, 0.6, 2, count=48, wobble=lambda u: 0.28 * math.sin(angle(u)) * -1 * 0 + 0.24 * math.cos(angle(u))), 0.016, 6)
    rounded(f"{a}_Leather", (0.26, 0.05, 0.22), (0.2, -0.6, 0.08), roundness=0.4)


def respirator():
    """A half-face respirator: a rubber cup fitted over nose and mouth, a filter on each cheek,
    the valve under the chin, two straps round the head."""
    a = "Respirator"
    mount(a, "Head")
    snug(f"{a}_Rubber", 0.0, -0.56, 0.04, 0.32, 0.68, thick=0.06, nv=8)

    def cup(u, v):
        ang = math.pi * (u - 0.5) * 0.62
        z = -0.06 - v * 0.44
        r = head_r(z, 0.06) + 0.12 * math.sin(v * math.pi) * math.cos(ang * 1.4)
        return (math.sin(ang) * r, -math.cos(ang) * r, z)

    sheet(f"{a}_Rubber", cup, 16, 8, 0.05)
    cyl(f"{a}_Metal", 0.09, 0.08, 0.08, (0, -0.8, -0.4), (math.pi / 2 - 0.4, 0, 0), 16)
    for k in range(4):
        box(f"{a}_Rubber", (0.12, 0.02, 0.015), (0, -0.85, -0.37 - k * 0.025), (-0.4, 0, 0), bevel=0)
    for side in (-1, 1):
        x, y = se(angle(0.5 + side * 0.12), 2)
        r = head_r(-0.3, 0.12)
        cyl(f"{a}_Trim", 0.15, 0.15, 0.16, (x * r, y * r - 0.02, -0.3), (math.pi / 2, 0, side * 0.75), 20)
        cyl(f"{a}_Metal", 0.155, 0.155, 0.03, (x * (r - 0.06), y * (r - 0.06) - 0.02, -0.3), (math.pi / 2, 0, side * 0.75), 20)
    for z in (0.04, -0.34):
        band(f"{a}_Strap", z + 0.04, z - 0.04, head_r(z, 0.035), head_r(z, 0.035), 2, 0.022, 0.68 - 1.0, 0.32)


# ------------------------------------------------------------------- neck and shoulders (origin: UpperTorso)


def scarf(name, tails=True, up=False):
    """A thick scarf wound round the neck, its ends hanging down the chest."""
    a = name
    mount(a, "UpperTorso")
    for k, (z, ra, rb) in enumerate(((0.9, 0.76, 0.66), (1.06, 0.72, 0.64), (1.2, 0.69, 0.63)) if up else ((0.9, 0.76, 0.66), (1.04, 0.72, 0.64))):
        tube(f"{a}_Cloth", ring_pts(z, ra, rb, 2.4, count=48, wobble=lambda u, k=k: 0.04 * math.sin(TAU * u * 2 + k)), 0.11, 12)
    if tails:
        # the two ends tucked through the loop, hanging close against the chest
        ball(f"{a}_Cloth", 0.13, (0.22, -0.66, 0.84), (1.1, 0.7, 1.0))
        for x, length, lean in ((0.28, 0.95, 0.05), (0.12, 0.72, -0.03)):
            sheet(f"{a}_Cloth", lambda u, v, x=x, L=length, k=lean: (x + (u - 0.5) * 0.19 + k * v, -0.56 - 0.025 * math.sin(v * math.pi) - 0.02 * (1 - v), 0.82 - v * L), 4, 10, 0.06)
            for z in (0.82 - length + 0.1, 0.82 - length + 0.17):
                box(f"{a}_Trim", (0.2, 0.075, 0.035), (x + lean, -0.575, z), bevel=0.006)
            fringe(f"{a}_Trim", [(x + lean - 0.08, -0.57, 0.82 - length), (x + lean + 0.08, -0.57, 0.82 - length)], 5, 0.07, 0.025, 0.02)


def fur_mantle():
    a = "FurMantle"
    mount(a, "UpperTorso")
    loft(f"{a}_Fur", lambda v: (1.0 - 0.24 * v, 0.7 + 0.62 * v, 0.62 + 0.12 * v, 2 + 3 * v), hem=lambda u: 0.12 * (0.5 + 0.5 * math.sin(u * TAU * 14)), nu=84, nv=6, thick=0.1)
    tube(f"{a}_Fur", ring_pts(1.0, 0.7, 0.62, 2.0, count=48, wobble=lambda u: 0.03 * math.sin(u * TAU * 9)), 0.1, 10)


def capelet(key, z0=0.98, z1=0.5, gap=0.04, ragged=0.0):
    loft(key, lambda v: (z0 - (z0 - z1) * v, 0.72 + 0.6 * min(1, v * 1.5), 0.64 + 0.1 * v, 2 + 5 * min(1, v * 1.4)), 0.5 + gap, 1.5 - gap, 64, 7, 0.05,
         hem=(lambda u: ragged * abs(math.sin(u * math.pi * 11))) if ragged else None)


def shoulder_cape():
    a = "ShoulderCape"
    mount(a, "UpperTorso")
    capelet(f"{a}_Cloth", ragged=0.05)
    # the cape down the back to the knees
    loft(f"{a}_Cloth", lambda v: (0.62 - 2.25 * v, 1.08 + 0.18 * v, 0.62 + 0.16 * v, 6), -0.24, 0.24, 32, 12, 0.045, hem=lambda u: 0.12 * abs(math.sin(u * math.pi * 6)))
    rim(f"{a}_Trim", 0.5, 1.32, 0.74, 7, 0.025, 0.54, 1.46)
    for side in (-1, 1):
        ball(f"{a}_Brass", 0.07, (side * 0.32, -0.7, 0.86), (1, 0.6, 1))
    tube(f"{a}_Brass", [(-0.32, -0.72, 0.86), (0, -0.74, 0.8), (0.32, -0.72, 0.86)], 0.015, 6)


# ------------------------------------------------------------------- coats: body, skirt, sleeves


def coat_body(name, collar="lapel", buttons=True, fur=False, zip_=False, pipe=True):
    """The coat round the UpperTorso: over the shoulders, open down the front, its collar."""
    a = f"{name}Body"
    mount(a, "UpperTorso")

    def body(v):
        if v < 0.14:
            t = v / 0.14
            return (0.92 - 0.02 * t, 0.62 + 0.42 * t, 0.42 + 0.14 * t, 2 + 6 * t)
        t = (v - 0.14) / 0.86
        return (0.9 - 1.78 * t, 1.04 + 0.02 * t, 0.56 + 0.01 * t, 8)

    gap = 0.012 if zip_ else 0.03
    loft(f"{a}_Cloth", body, 0.5 + gap, 1.5 - gap, 72, 12, 0.05)
    edge_u = (0.5 + gap, 1.5 - gap)
    if pipe:
        for u in edge_u:
            x, y = se(angle(u), 8)
            tube(f"{a}_Trim", [(x * 1.04, y * 0.56 - 0.01, 0.9), (x * 1.06, y * 0.57 - 0.01, -0.88)], 0.025, 8)
        rim(f"{a}_Trim", -0.88, 1.06, 0.57, 8, 0.025, edge_u[0], edge_u[1])
    if collar == "lapel":
        for side in (-1, 1):
            pts = [(side * 0.06, -0.6, 0.86), (side * 0.5, -0.6, 0.86), (side * 0.38, -0.62, 0.2), (side * 0.1, -0.6, 0.04)]
            sheet(f"{a}_Cloth", lambda u, v, s=side: (s * (0.07 + (0.46 - 0.3 * v) * u), -0.6 - 0.04 * u - 0.02 * math.sin(v * math.pi), 0.88 - 0.8 * v - 0.08 * u * v), 6, 8, 0.04)
            tube(f"{a}_Trim", [(side * 0.53, -0.63, 0.88), (side * 0.23, -0.68, 0.02), (side * 0.07, -0.62, 0.0)], 0.02, 6)
        loft(f"{a}_Cloth", lambda v: (1.22 - 0.3 * v, 0.68 + 0.08 * v, 0.56 + 0.06 * v, 2.4), 0.62, 1.38, 40, 4, 0.05)
        rim(f"{a}_Trim", 1.22, 0.68, 0.56, 2.4, 0.022, 0.62, 1.38)
    elif collar == "stand":
        loft(f"{a}_Cloth", lambda v: (1.12 - 0.22 * v, 0.68, 0.58, 2.4), 0.54, 1.46, 40, 3, 0.05)
        rim(f"{a}_Trim", 1.12, 0.68, 0.58, 2.4, 0.022, 0.54, 1.46)
    if fur:
        tube(f"{a}_Fur", ring_pts(0.98, 0.78, 0.66, 2.4, 0.53, 1.47, 40, wobble=lambda u: 0.03 * math.sin(u * TAU * 11)), 0.12, 10)
        for side in (-1, 1):
            x, y = se(angle(0.5 + gap if side > 0 else 1.5 - gap), 8)
            tube(f"{a}_Fur", [(x * 1.06, y * 0.58, 0.9), (x * 1.08, y * 0.6, -0.86)], 0.07, 8)
    if buttons:
        for z in (0.55, 0.2, -0.15, -0.5):
            for side in (-1, 1):
                button(f"{a}_Brass", (side * 0.2, -0.6, z), (0, -1))
    if zip_:
        box(f"{a}_Metal", (0.05, 0.03, 1.72), (0, -0.585, 0.02), bevel=0.004)
        box(f"{a}_Metal", (0.06, 0.04, 0.12), (0, -0.6, 0.6), bevel=0.006)


def coat_skirt(name, bottom=-1.75, ragged=0.0, slit=True, belt=False, flare=0.24):
    """The coat's skirt from the waist round both legs, open at the front, split up the back."""
    a = f"{name}Skirt"
    mount(a, "LowerTorso")
    def skirt(v):
        return (0.22 - (0.22 - bottom) * v, 1.06 + flare * v, 0.56 + flare * 0.6 * v, 6)
    hem = (lambda u: ragged * abs(math.sin(u * math.pi * 7))) if ragged else None
    halves = ((0.02, 0.47), (0.53, 0.98)) if slit else ((0.0 - 0.47, 0.47),)
    for u0, u1 in halves:
        loft(f"{a}_Cloth", skirt, u0, u1, 40, 14, 0.05, hem=hem)
        z, ra, rb, n = skirt(1)
        rim(f"{a}_Trim", z - (ragged * 0.5 if ragged else 0), ra, rb, n, 0.025, u0, u1)
        for u in (u0, u1):
            x0, y0 = se(angle(u), 6)
            x1, y1 = se(angle(u), 6)
            tube(f"{a}_Trim", [(x0 * 1.06, y0 * 0.56, 0.22), (x1 * (1.06 + flare), y1 * (0.56 + flare * 0.6), bottom)], 0.025, 8)
    if belt:
        band(f"{a}_Leather", 0.2, 0.02, 1.1, 0.6, 8, 0.04)
        buckle(f"{a}_Brass", (0, -0.65, 0.11), (0, -1), 0.2, 0.17)


def sleeves(name, cuff="turn", strap_=True, fur=False, flare=0.06):
    """Sleeves round the upper and lower arm: capped over the shoulder, cuffed at the wrist."""
    up, low = f"{name}SleeveUp", f"{name}SleeveLow"
    mount(up, "LeftUpperArm")
    mount(low, "LeftLowerArm")

    def upper(v):
        if v < 0.12:
            t = v / 0.12
            return (0.67 - 0.02 * t, 0.3 + 0.26 * t, 0.3 + 0.26 * t, 2 + 4 * t)
        t = (v - 0.12) / 0.88
        return (0.65 - 1.3 * t, 0.56, 0.56, 6)

    loft(f"{up}_Cloth", upper, nu=48, nv=10, thick=0.05)
    loft(f"{low}_Cloth", lambda v: (0.6 - 1.12 * v, 0.56 + flare * v, 0.56 + flare * v, 6), nu=48, nv=8, thick=0.05)
    if strap_:
        band(f"{up}_Leather", -0.18, -0.32, 0.585, 0.585, 6, 0.035)
        buckle(f"{up}_Brass", (0, -0.6, -0.25), (0, -1), 0.14, 0.13)
        buckle(f"{up}_Brass", (0, 0.6, -0.25), (0, 1), 0.14, 0.13)
    if fur:
        loft(f"{low}_Fur", lambda v: (-0.28 - 0.3 * v, 0.66, 0.66, 6), nu=48, nv=2, thick=0.09)
    elif cuff == "turn":
        loft(f"{low}_Trim", lambda v: (-0.2 - 0.36 * v, 0.62 + flare, 0.62 + flare, 6), nu=48, nv=2, thick=0.04)
        rim(f"{low}_Trim", -0.2, 0.63 + flare, 0.63 + flare, 6, 0.02)
        for z in (-0.32, -0.44):
            button(f"{low}_Brass", (0.0, -0.66 - flare, z), (0, -1), 0.03)
    elif cuff == "rib":
        loft(f"{low}_Trim", lambda v: (-0.32 - 0.24 * v, 0.6, 0.6, 6), nu=48, nv=2, thick=0.04)


def coat(name, **kw):
    coat_body(name, collar=kw.get("collar", "lapel"), buttons=kw.get("buttons", True), fur=kw.get("fur", False), zip_=kw.get("zip_", False))
    coat_skirt(name, bottom=kw.get("bottom", -1.75), ragged=kw.get("ragged", 0.0), slit=kw.get("slit", True), belt=kw.get("belt", False), flare=kw.get("flare", 0.24))
    sleeves(name, cuff=kw.get("cuff", "turn"), strap_=kw.get("strap", True), fur=kw.get("fur", False))
    if kw.get("cape"):
        capelet(f"{name}Body_Cloth", ragged=0.04)
        rim(f"{name}Body_Trim", 0.5, 1.32, 0.74, 7, 0.025, 0.54, 1.46)


def pauldrons():
    a = "Pauldron"
    mount(a, "LeftUpperArm")
    for k in range(3):
        z = 0.7 - k * 0.22
        loft(f"{a}_Leather", lambda v, z=z, k=k: (z - 0.3 * v, 0.6 + 0.04 * k + 0.08 * v, 0.6 + 0.04 * k + 0.08 * v, 5), nu=48, nv=3, thick=0.05)
        rim(f"{a}_Brass", z - 0.3, 0.68 + 0.04 * k, 0.68 + 0.04 * k, 5, 0.015)
    lathe(f"{a}_Leather", [(0.001, 0.76), (0.55, 0.74), (0.62, 0.7)], 32)
    band(f"{a}_Strap", -0.1, -0.2, 0.57, 0.57, 6, 0.03)
    buckle(f"{a}_Brass", (0, -0.59, -0.15), (0, -1), 0.12, 0.1)


# ------------------------------------------------------------------- rigs, packs, belts


def plate_carrier():
    a = "PlateCarrier"
    mount(a, "UpperTorso")
    rounded(f"{a}_Cloth", (1.36, 0.18, 1.12), (0, -0.6, 0.12), roundness=0.1)
    rounded(f"{a}_Cloth", (1.36, 0.18, 1.12), (0, 0.6, 0.16), roundness=0.1)
    band(f"{a}_Cloth", -0.08, -0.52, 1.07, 0.62, 8, 0.05)
    for side in (-1, 1):
        strap(f"{a}_Cloth", [(side * 0.46, -0.66, 0.66), (side * 0.48, -0.5, 0.9), (side * 0.48, 0.0, 0.97), (side * 0.48, 0.5, 0.9), (side * 0.46, 0.66, 0.68)], 0.3, 0.06)
    for k in range(3):
        rounded(f"{a}_Trim", (0.32, 0.18, 0.46), (-0.38 + k * 0.38, -0.77, -0.08), roundness=0.15)
        rounded(f"{a}_Trim", (0.34, 0.2, 0.12), (-0.38 + k * 0.38, -0.78, 0.15), roundness=0.2)
        box(f"{a}_Strap", (0.06, 0.03, 0.12), (-0.38 + k * 0.38, -0.88, 0.1), bevel=0.005)
    rounded(f"{a}_Trim", (0.7, 0.12, 0.3), (0, -0.74, 0.46), roundness=0.15)
    for k in range(6):
        box(f"{a}_Strap", (1.22, 0.02, 0.028), (0, -0.695, -0.3 + k * 0.12), bevel=0)
    rounded(f"{a}_Plastic", (0.18, 0.12, 0.3), (0.48, -0.72, 0.62), roundness=0.2)
    cyl(f"{a}_Rubber", 0.02, 0.012, 0.36, (0.52, -0.72, 0.93), (0, 0, 0), 8)
    rounded(f"{a}_Trim", (0.3, 0.06, 0.2), (0, 0.7, 0.42), roundness=0.2)


def chest_rig():
    a = "ChestRig"
    mount(a, "UpperTorso")
    rounded(f"{a}_Cloth", (1.5, 0.14, 0.56), (0, -0.6, -0.24), roundness=0.1)
    for k in range(4):
        rounded(f"{a}_Trim", (0.3, 0.18, 0.4), (-0.51 + k * 0.34, -0.74, -0.18), roundness=0.15)
        rounded(f"{a}_Trim", (0.32, 0.2, 0.1), (-0.51 + k * 0.34, -0.75, 0.02), roundness=0.2)
    for side in (-1, 1):
        strap(f"{a}_Strap", [(side * 0.58, -0.6, 0.02), (side * 0.48, -0.58, 0.88), (side * 0.36, 0.0, 0.94), (-side * 0.2, 0.56, 0.6), (-side * 0.66, 0.56, -0.3)], 0.13, 0.03)
    band(f"{a}_Strap", -0.42, -0.54, 1.05, 0.6, 8, 0.03)
    buckle(f"{a}_Metal", (0, 0.62, 0.36), (0, 1), 0.14, 0.12)


def bandolier():
    a = "Bandolier"
    mount(a, "UpperTorso")
    path = [(math.cos(TAU * k / 32) * 1.06, se(TAU * k / 32 + math.pi / 2, 6)[0] * 0 + math.sin(TAU * k / 32) * 0.6, 0.25 + math.cos(TAU * k / 32) * 0.62) for k in range(33)]
    strap(f"{a}_Leather", path, 0.16, 0.05)
    for k in range(10):
        t = TAU * (0.6 + k * 0.026)
        x, y, z = math.cos(t) * 1.06, math.sin(t) * 0.6 - 0.06, 0.25 + math.cos(t) * 0.62
        cyl(f"{a}_Brass", 0.032, 0.032, 0.18, (x, y, z), (0, -0.6, 0), 10)


def backpack():
    a = "Backpack"
    mount(a, "UpperTorso")
    rounded(f"{a}_Cloth", (1.22, 0.66, 1.36), (0, 0.9, 0.06), roundness=0.18)
    rounded(f"{a}_Trim", (1.26, 0.7, 0.36), (0, 0.9, 0.62), roundness=0.25)
    rounded(f"{a}_Trim", (0.88, 0.22, 0.56), (0, 1.27, -0.14), roundness=0.25)
    for side in (-1, 1):
        rounded(f"{a}_Trim", (0.2, 0.52, 0.66), (side * 0.66, 0.9, -0.1), roundness=0.25)
        strap(f"{a}_Strap", [(side * 0.38, 0.56, 0.8), (side * 0.4, 0.2, 0.97), (side * 0.4, -0.3, 0.9), (side * 0.38, -0.6, 0.4), (side * 0.38, -0.58, -0.3), (side * 0.42, 0.3, -0.62)], 0.15, 0.04)
        buckle(f"{a}_Metal", (side * 0.38, -0.64, 0.25), (0, -1), 0.13, 0.1)
        for z in (0.3, -0.3):
            strap(f"{a}_Leather", [(side * 0.2, 1.2, z), (side * 0.2, 1.25, z - 0.2)], 0.06, 0.02)
    strap(f"{a}_Strap", [(-0.38, -0.62, 0.1), (0.38, -0.62, 0.1)], 0.06, 0.02)
    # bedroll across the top, a pot and a lantern hung off the sides
    tube(f"{a}_Fur", [(-0.72, 0.88, 1.0), (0.72, 0.88, 1.0)], 0.22, 18)
    for x in (-0.4, 0.4):
        band(f"{a}_Leather", 1.05, 0.96, 0.0001, 0.0001, 2) if False else None
        strap(f"{a}_Leather", [(x, 0.62, 0.78), (x, 0.64, 1.24), (x, 1.12, 1.26), (x, 1.14, 0.8)], 0.07, 0.025)
    cyl(f"{a}_Metal", 0.2, 0.18, 0.26, (0.86, 0.9, -0.3), (0, 0, 0), 18)
    tube(f"{a}_Metal", [(0.66, 0.9, -0.1), (0.86, 0.9, 0.08), (1.06, 0.9, -0.1)], 0.012, 6)
    rounded(f"{a}_Metal", (0.2, 0.2, 0.06), (-0.86, 0.9, 0.05), roundness=0.2)
    cyl(f"{a}_Light", 0.07, 0.07, 0.22, (-0.86, 0.9, -0.1), (0, 0, 0), 12)
    rounded(f"{a}_Metal", (0.2, 0.2, 0.05), (-0.86, 0.9, -0.24), roundness=0.2)


def utility_belt():
    a = "UtilityBelt"
    mount(a, "LowerTorso")
    band(f"{a}_Leather", 0.17, -0.07, 1.06, 0.58, 8, 0.045)
    buckle(f"{a}_Metal", (0, -0.62, 0.05), (0, -1), 0.22, 0.2)
    for x, y, s in ((-0.82, -0.36, (0.3, 0.2, 0.34)), (0.86, 0.22, (0.26, 0.2, 0.3)), (-0.36, 0.62, (0.36, 0.18, 0.28))):
        rounded(f"{a}_Cloth", s, (x, y, -0.08), roundness=0.2)
        rounded(f"{a}_Cloth", (s[0] + 0.02, s[1] + 0.02, 0.09), (x, y, 0.08), roundness=0.3)
    cyl(f"{a}_Metal", 0.17, 0.17, 0.42, (0.7, 0.46, -0.16), (0, 0, 0), 18)
    cyl(f"{a}_Trim", 0.07, 0.07, 0.08, (0.7, 0.46, 0.09), (0, 0, 0), 12)
    rounded(f"{a}_Leather", (0.08, 0.18, 0.62), (1.1, -0.1, -0.32), (0.2, 0, 0), roundness=0.3)
    cyl(f"{a}_Rubber", 0.045, 0.045, 0.24, (1.1, -0.04, 0.08), (0.2, 0, 0), 10)


def lantern():
    a = "Lantern"
    mount(a, "LowerTorso")
    x, y, z = 1.12, -0.12, -0.52
    tube(f"{a}_Metal", [(x, y, z + 0.44), (x - 0.1, y, z + 0.6), (x, y, z + 0.66), (x + 0.1, y, z + 0.6), (x, y, z + 0.44)], 0.014, 6)
    tube(f"{a}_Strap", [(x, y, z + 0.66), (x - 0.06, y, 0.06)], 0.02, 6)
    lathe(f"{a}_Metal", [(0.001, z + 0.44), (0.1, z + 0.42), (0.16, z + 0.32), (0.15, z + 0.3), (0.001, z + 0.3)], 16, loc=(x, y, 0))
    cyl(f"{a}_Light", 0.11, 0.11, 0.3, (x, y, z + 0.14), (0, 0, 0), 14)
    for k in range(4):
        t = TAU * k / 4 + math.pi / 4
        box(f"{a}_Metal", (0.02, 0.02, 0.32), (x + math.cos(t) * 0.12, y + math.sin(t) * 0.12, z + 0.14), bevel=0)
    lathe(f"{a}_Metal", [(0.001, z - 0.02), (0.16, z - 0.02), (0.16, z + 0.0), (0.001, z + 0.0)], 16, loc=(x, y, 0))


# ------------------------------------------------------------------- boots, gloves, pads


def boot(name, top=0.2, cuff="pad", laces=True, straps=0, toe=False):
    """A boot: a shell round the lower leg and one round the foot, a sole under it."""
    shaft, foot = f"{name}Shaft", f"{name}Foot"
    mount(shaft, "LeftLowerLeg")
    mount(foot, "LeftFoot")
    loft(f"{shaft}_Leather", lambda v: (top - (top + 0.66) * v, 0.56 + 0.02 * v, 0.55 + 0.02 * v, 6), nu=48, nv=8, thick=0.05)
    if cuff == "pad":
        loft(f"{shaft}_Trim", lambda v: (top + 0.02 - 0.16 * v, 0.6, 0.59, 6), nu=48, nv=2, thick=0.05)
    elif cuff == "fur":
        loft(f"{shaft}_Fur", lambda v: (top + 0.1 - 0.3 * v, 0.66, 0.65, 6), nu=72, nv=3, thick=0.1, hem=lambda u: 0.06 * abs(math.sin(u * math.pi * 16)))
    elif cuff == "fold":
        loft(f"{shaft}_Leather", lambda v: (top + 0.02 - 0.24 * v, 0.62, 0.61, 6), nu=48, nv=2, thick=0.04)
        rim(f"{shaft}_Trim", top - 0.22, 0.63, 0.62, 6, 0.018)
    if laces:
        box(f"{shaft}_Leather", (0.28, 0.04, top + 0.6), (0, -0.58, (top - 0.62) / 2), bevel=0.01)
        for k in range(int((top + 0.55) / 0.12)):
            z = top - 0.08 - k * 0.12
            box(f"{shaft}_Strap", (0.3, 0.025, 0.025), (0, -0.605, z), (0, 0.5, 0), bevel=0)
            box(f"{shaft}_Strap", (0.3, 0.025, 0.025), (0, -0.605, z), (0, -0.5, 0), bevel=0)
            for side in (-1, 1):
                cyl(f"{shaft}_Metal", 0.018, 0.018, 0.02, (side * 0.13, -0.6, z), (math.pi / 2, 0, 0), 8)
    for k in range(straps):
        z = top - 0.2 - k * 0.3
        band(f"{shaft}_Strap", z, z - 0.1, 0.585, 0.575, 6, 0.03)
        buckle(f"{shaft}_Metal", (0.6, -0.1, z - 0.05), (1, 0), 0.12, 0.11)
    # the foot: shell, toe cap, heel, sole
    rounded(f"{foot}_Leather", (1.08, 1.12, 0.38), (0, -0.04, 0.01), roundness=0.35)
    rounded(f"{foot}_Rubber", (1.1, 1.16, 0.09), (0, -0.04, -0.17), roundness=0.3)
    if toe:
        rounded(f"{foot}_Metal", (0.9, 0.3, 0.3), (0, -0.48, 0.0), roundness=0.4)
    else:
        rounded(f"{foot}_Trim", (1.0, 0.34, 0.32), (0, -0.46, 0.0), roundness=0.4)
    rounded(f"{foot}_Rubber", (0.9, 0.3, 0.14), (0, 0.38, -0.12), roundness=0.3)


def glove(name, cuff=True, fingerless=False):
    a = f"{name}"
    mount(a, "LeftHand")
    if fingerless:
        rounded(f"{a}_Leather", (1.06, 0.62, 0.42), (0, 0.24, 0.0), roundness=0.3)
    else:
        rounded(f"{a}_Leather", (1.06, 1.1, 0.42), (0, -0.01, 0.0), roundness=0.3)
        for k in range(3):
            box(f"{a}_Trim", (1.08, 0.04, 0.02), (0, -0.25 - k * 0.16, 0.2), bevel=0)
    if cuff:
        loft(f"{a}_Leather", lambda v: (0.42 - 0.24 * v, 0.59, 0.59, 6), nu=40, nv=2, thick=0.05)
        rim(f"{a}_Trim", 0.42, 0.6, 0.6, 6, 0.02)
        buckle(f"{a}_Metal", (0, -0.62, 0.3), (0, -1), 0.12, 0.1)


def knee_pad():
    a = "KneePad"
    mount(a, "LeftLowerLeg")
    sheet(f"{a}_Plastic", lambda u, v: (math.sin(math.pi * (u - 0.5) * 0.92) * 0.52, -0.55 - 0.1 * math.cos(math.pi * (u - 0.5)) * math.sin(v * math.pi), 0.7 - v * 0.52), 14, 8, 0.07)
    for z in (0.58, 0.26):
        band(f"{a}_Strap", z, z - 0.09, 0.53, 0.52, 6, 0.025)


def elbow_pad():
    a = "ElbowPad"
    mount(a, "LeftLowerArm")
    sheet(f"{a}_Plastic", lambda u, v: (math.sin(math.pi * (u - 0.5) * 0.92) * 0.5, 0.55 + 0.1 * math.cos(math.pi * (u - 0.5)) * math.sin(v * math.pi), 0.66 - v * 0.44), 14, 8, 0.065)
    band(f"{a}_Strap", 0.34, 0.25, 0.53, 0.53, 6, 0.025)


def holster_thigh():
    """A drop-leg holster: a platform strapped round the thigh, a pistol in it, hung from the
    belt."""
    a = "HolsterThigh"
    mount(a, "RightUpperLeg")
    rounded(f"{a}_Cloth", (0.1, 0.56, 0.86), (0.56, -0.02, -0.08), roundness=0.15)
    rounded(f"{a}_Leather", (0.2, 0.42, 0.62), (0.66, -0.06, -0.04), roundness=0.25)
    rounded(f"{a}_Leather", (0.22, 0.46, 0.12), (0.67, -0.06, 0.26), roundness=0.35)
    rounded(f"{a}_Rubber", (0.14, 0.2, 0.3), (0.67, 0.08, 0.42), (0.35, 0, 0), roundness=0.3)
    box(f"{a}_Metal", (0.05, 0.04, 0.08), (0.78, -0.06, 0.24), bevel=0.008)
    for z in (0.18, -0.36):
        band(f"{a}_Strap", z + 0.05, z - 0.05, 0.53, 0.52, 6, 0.025)
        buckle(f"{a}_Metal", (0.0, -0.55, z), (0, -1), 0.11, 0.1)
    strap(f"{a}_Strap", [(0.56, -0.02, 0.36), (0.5, -0.02, 0.62), (0.44, -0.02, 0.76)], 0.08, 0.025)


def holster_hip():
    """A belt holster on the right hip with the pistol in it."""
    a = "HolsterHip"
    mount(a, "LowerTorso")
    rounded(f"{a}_Leather", (0.16, 0.4, 0.62), (1.1, -0.04, -0.3), (0, 0, 0), roundness=0.25)
    rounded(f"{a}_Leather", (0.2, 0.44, 0.14), (1.11, -0.04, 0.0), roundness=0.35)
    rounded(f"{a}_Rubber", (0.12, 0.2, 0.32), (1.11, 0.1, 0.14), (0.35, 0, 0), roundness=0.3)
    band(f"{a}_Leather", 0.17, -0.07, 1.06, 0.58, 8, 0.045, 0.1, 0.4)
    box(f"{a}_Metal", (0.04, 0.05, 0.1), (1.19, -0.04, -0.02), bevel=0.008)


def bone_mask():
    """A face plate carved from bone: deep eye sockets, a nose cut, bared teeth, cracks, a
    strap behind."""
    a = "BoneMask"
    mount(a, "Head")

    def front(z, extra=0.0):
        return -(head_r(z, 0.06) + 0.035 * math.sin(max(0.0, min(1.0, (0.5 - z) / 1.1)) * math.pi) + extra)

    def plate(u, v):
        ang = math.pi * (u - 0.5) * 0.66
        z = 0.5 - v * 1.1
        r = -front(z)
        return (math.sin(ang) * r, -math.cos(ang) * r, z)

    sheet(f"{a}_Plastic", plate, 20, 14, 0.06)
    # brow ridge over the sockets, the sockets themselves dark and deep
    for side in (-1, 1):
        rounded(f"{a}_Plastic", (0.3, 0.1, 0.08), (side * 0.2, front(0.27, 0.03), 0.27), (0, 0, -side * 0.12), roundness=0.4)
        cyl(f"{a}_Rubber", 0.115, 0.1, 0.05, (side * 0.2, front(0.1, 0.012), 0.1), (math.pi / 2, 0, 0), 18)
    rounded(f"{a}_Plastic", (0.12, 0.12, 0.26), (0, front(-0.02, 0.04), -0.02), roundness=0.4)
    box(f"{a}_Rubber", (0.1, 0.04, 0.09), (0, front(-0.16, 0.025), -0.16), bevel=0.02)
    # two rows of teeth
    for row, z in ((0, -0.33), (1, -0.43)):
        for k in range(7):
            x = -0.19 + k * 0.063
            box(f"{a}_Plastic", (0.05, 0.06, 0.09), (x, front(z, 0.03), z), bevel=0.012)
        box(f"{a}_Rubber", (0.44, 0.04, 0.012), (0, front(z, 0.015), z - 0.05 + row * 0.1 * 0), bevel=0)
    for pts in ([(0.12, 0.42), (0.18, 0.32), (0.14, 0.22)], [(-0.3, 0.0), (-0.24, -0.1), (-0.28, -0.22)], [(0.26, -0.2), (0.32, -0.3)]):
        tube(f"{a}_Trim", [(x, front(z, 0.012), z) for x, z in pts], 0.012, 5)
    band(f"{a}_Strap", 0.16, 0.06, head_r(0.1, 0.04), head_r(0.1, 0.04), 2, 0.025, 0.68 - 1.0, 0.32)


def gas_mask():
    """A full-face gas mask: a rubber face fitted round the head, two angled lenses, a ribbed
    canister on the jaw, a five-strap harness."""
    a = "GasMask"
    mount(a, "Head")

    def face(u, v):
        ang = math.pi * (u - 0.5) * 0.7
        z = 0.42 - v * 1.0
        r = head_r(z, 0.05) + 0.1 * math.sin(v * math.pi) * math.cos(ang) ** 2
        return (math.sin(ang) * r, -math.cos(ang) * r, z)

    sheet(f"{a}_Rubber", face, 20, 14, 0.06)
    for side in (-1, 1):
        cyl(f"{a}_Metal", 0.14, 0.14, 0.05, (side * 0.21, -0.71, 0.12), (math.pi / 2 - 0.1, 0, side * 0.25), 22)
        cyl(f"{a}_Lens", 0.115, 0.115, 0.02, (side * 0.215, -0.74, 0.12), (math.pi / 2 - 0.1, 0, side * 0.25), 22)
    # the canister: screwed onto a valve on the jaw, angled down and forward, ribbed
    cyl(f"{a}_Metal", 0.09, 0.09, 0.08, (0.0, -0.8, -0.3), (math.pi / 2 - 0.45, 0, 0), 18)
    cyl(f"{a}_Trim", 0.12, 0.12, 0.3, (0.0, -0.93, -0.38), (math.pi / 2 - 0.45, 0, 0), 20)
    for k in range(4):
        t = -0.09 + k * 0.06
        cyl(f"{a}_Metal", 0.125, 0.125, 0.015, (0.0, -0.93 - t * 0.9, -0.38 - t * 0.44), (math.pi / 2 - 0.45, 0, 0), 20)
    cyl(f"{a}_Metal", 0.07, 0.07, 0.06, (0.26, -0.64, -0.28), (math.pi / 2, 0, 0.7), 14)
    for z in (0.3, 0.0, -0.3):
        band(f"{a}_Strap", z + 0.04, z - 0.04, head_r(z, 0.035), head_r(z, 0.035), 2, 0.022, 0.66 - 1.0, 0.34)
    strap(f"{a}_Strap", [(0, 0.62, 0.3), (0, 0.4, 0.62), (0, 0.0, 0.7)], 0.08, 0.02)


def rucksack():
    """A military rucksack: a tall bag with three outer pockets and a top flap, on a frame."""
    a = "Rucksack"
    mount(a, "UpperTorso")
    rounded(f"{a}_Cloth", (1.2, 0.6, 1.4), (0, 0.88, 0.0), roundness=0.16)
    rounded(f"{a}_Cloth", (1.24, 0.66, 0.34), (0, 0.9, 0.66), roundness=0.25)
    for x in (-0.38, 0.0, 0.38):
        rounded(f"{a}_Trim", (0.34, 0.2, 0.46), (x, 1.24, -0.2), roundness=0.22)
        rounded(f"{a}_Trim", (0.36, 0.22, 0.12), (x, 1.25, 0.04), roundness=0.3)
        strap(f"{a}_Strap", [(x, 1.36, 0.1), (x, 1.37, -0.12)], 0.05, 0.015)
    for side in (-1, 1):
        cyl(f"{a}_Metal", 0.03, 0.03, 1.5, (side * 0.48, 0.56, 0.05), (0, 0, 0), 8)
        strap(f"{a}_Strap", [(side * 0.38, 0.56, 0.8), (side * 0.4, 0.2, 0.97), (side * 0.4, -0.3, 0.9), (side * 0.38, -0.6, 0.4), (side * 0.38, -0.58, -0.3), (side * 0.42, 0.3, -0.62)], 0.15, 0.04)
        buckle(f"{a}_Metal", (side * 0.38, -0.64, 0.25), (0, -1), 0.13, 0.1)
    box(f"{a}_Metal", (0.08, 0.03, 0.06), (0, 1.24, 0.66), bevel=0.005)


def satchel():
    """A canvas satchel on the right hip, its strap across the body."""
    a, b = "SatchelBag", "SatchelStrap"
    mount(a, "LowerTorso")
    mount(b, "UpperTorso")
    rounded(f"{a}_Cloth", (0.26, 0.72, 0.6), (1.16, 0.0, -0.32), roundness=0.2)
    sheet(f"{a}_Trim", lambda u, v: (1.3 + 0.02 * math.sin(v * math.pi), (u - 0.5) * 0.74, -0.02 - v * 0.34), 6, 6, 0.03)
    for y in (-0.18, 0.18):
        strap(f"{a}_Leather", [(1.31, y, -0.1), (1.32, y, -0.36)], 0.06, 0.02, center=(0.9, 0))
        box(f"{a}_Metal", (0.03, 0.08, 0.06), (1.33, y, -0.34), bevel=0.006)
    strap(f"{b}_Strap", [(-0.62, -0.53, 0.86), (-0.2, -0.55, 0.6), (0.4, -0.56, 0.0), (0.98, -0.5, -0.82), (1.12, 0.0, -0.9)], 0.13, 0.03)
    strap(f"{b}_Strap", [(-0.62, -0.53, 0.86), (-0.62, 0.0, 0.98), (-0.2, 0.53, 0.6), (0.6, 0.53, -0.3), (1.08, 0.4, -0.88)], 0.13, 0.03)
    buckle(f"{b}_Metal", (0.2, -0.6, 0.2), (0, -1), 0.14, 0.12)


EYE_Z, EYE_X = 0.065, 0.19  # the painted eyes on the head's front
MOUTH_Z, NOSE_Z = -0.29, -0.12


def front_y(z, extra=0.0):
    return -(head_r(z, 0.0) + extra)


def dust_mask():
    """A disposable dust mask: a moulded cup over nose and mouth, a metal nose clip, two thin
    elastic straps."""
    a = "DustMask"
    mount(a, "Head")

    def cup(u, v):
        ang = math.pi * (u - 0.5) * 0.62
        z = -0.04 - v * 0.46
        bulge = 0.13 * math.sin(v * math.pi) ** 0.8 * math.cos(ang * 1.3)
        r = head_r(z, 0.03) + bulge
        return (math.sin(ang) * r, -math.cos(ang) * r, z)

    sheet(f"{a}_Cloth", cup, 18, 10, 0.03)
    tube(f"{a}_Cloth", [cup(t / 12, 0.0) for t in range(13)], 0.018, 6)
    tube(f"{a}_Cloth", [cup(t / 12, 1.0) for t in range(13)], 0.018, 6)
    tube(f"{a}_Metal", [(x, front_y(-0.05, 0.05) + 0.004 * x * x, -0.05) for x in (-0.09, -0.04, 0.0, 0.04, 0.09)], 0.012, 5)
    cyl(f"{a}_Plastic", 0.05, 0.05, 0.03, (0.13, front_y(-0.28, 0.13), -0.26), (math.pi / 2, 0, 0.3), 14)
    for z in (0.02, -0.4):
        tube(f"{a}_Strap", ring_pts(z, head_r(z, 0.035), head_r(z, 0.035), 2, 0.68 - 1.0, 0.32, 40), 0.012, 5)


def hockey_mask():
    """A weathered goalie mask: a moulded plate with eye holes, rows of breathing holes, red
    chevrons, straps."""
    a = "HockeyMask"
    mount(a, "Head")

    def plate(u, v):
        ang = math.pi * (u - 0.5) * 0.72
        z = 0.56 - v * 1.14
        r = head_r(z, 0.05) + 0.05 * math.sin(v * math.pi) * math.cos(ang)
        return (math.sin(ang) * r, -math.cos(ang) * r, z)

    sheet(f"{a}_Plastic", plate, 22, 16, 0.05)
    fy = lambda z, x=0.0: front_y(z, 0.1 - 0.4 * x * x) - 0.012
    for side in (-1, 1):
        rounded(f"{a}_Rubber", (0.2, 0.05, 0.12), (side * EYE_X, fy(EYE_Z, EYE_X), EYE_Z), (0, 0, side * 0.08), roundness=0.45)
        for k in range(3):
            tube(f"{a}_Trim", [(side * (0.1 + 0.06 * k), fy(0.36 - 0.05 * k, 0.1 + 0.06 * k), 0.36 - 0.05 * k), (side * (0.05 + 0.06 * k), fy(0.42 - 0.05 * k, 0.05), 0.42 - 0.05 * k)], 0.014, 5)
        for k in range(3):
            z = -0.1 - k * 0.07
            tube(f"{a}_Trim", [(side * 0.34, fy(z, 0.34), z), (side * 0.26, fy(z - 0.04, 0.26), z - 0.04)], 0.014, 5)
    for row, z in enumerate((-0.18, -0.27, -0.36, -0.45)):
        count = 5 - abs(row - 1)
        for k in range(count):
            x = (k - (count - 1) / 2) * 0.065
            cyl(f"{a}_Rubber", 0.018, 0.018, 0.03, (x, fy(z, x), z), (math.pi / 2, 0, 0), 8)
    for z in (0.3, -0.2):
        band(f"{a}_Strap", z + 0.035, z - 0.035, head_r(z, 0.035), head_r(z, 0.035), 2, 0.02, 0.7 - 1.0, 0.3)


def scrap_mask():
    """A scavenger's mask welded from scrap: bent plates riveted together, an eye slit, a
    grille over the mouth, a leather strap."""
    a = "ScrapMask"
    mount(a, "Head")
    plates = [((0.0, 0.32), 0.62, 0.3, 0.0, 0.05), ((-0.2, -0.12), 0.38, 0.5, -0.35, -0.04), ((0.2, -0.12), 0.38, 0.5, 0.35, 0.04)]
    for (x, z), w, h, yaw, roll in plates:
        y = front_y(z, 0.07 - 0.35 * x * x)
        box(f"{a}_Metal", (w, 0.05, h), (x, y, z), (0.0, roll, yaw), bevel=0.012)
    box(f"{a}_Rubber", (0.56, 0.04, 0.06), (0, front_y(EYE_Z, 0.1), EYE_Z), bevel=0.015)
    for k in range(5):
        x = -0.12 + k * 0.06
        tube(f"{a}_Metal", [(x, front_y(-0.2, 0.12), -0.18), (x, front_y(-0.4, 0.12), -0.42)], 0.012, 6)
    tube(f"{a}_Metal", [(-0.16, front_y(-0.18, 0.12), -0.17), (0.16, front_y(-0.18, 0.12), -0.17)], 0.014, 6)
    for x, z in ((-0.26, 0.42), (0.26, 0.42), (-0.3, 0.2), (0.3, 0.2), (-0.32, -0.3), (0.32, -0.3), (-0.08, 0.44), (0.08, 0.44)):
        ball(f"{a}_Brass", 0.022, (x, front_y(z, 0.11 - 0.35 * x * x), z), segments=8)
    tube(f"{a}_Trim", [(-0.3, front_y(0.25, 0.09), 0.25), (-0.18, front_y(0.18, 0.1), 0.17), (-0.05, front_y(0.22, 0.1), 0.22)], 0.01, 5)
    band(f"{a}_Leather", 0.16, 0.04, head_r(0.1, 0.035), head_r(0.1, 0.035), 2, 0.025, 0.72 - 1.0, 0.28)


def welding_mask():
    """A welding hood flipped down: a curved shell over the face, the dark window in its frame,
    the headgear ratchet behind."""
    a = "WeldingMask"
    mount(a, "Head")

    def shell(u, v):
        ang = math.pi * (u - 0.5) * 0.9
        z = 0.62 - v * 1.3
        r = head_r(z, 0.1) + 0.12 * math.sin(v * math.pi) * math.cos(ang) ** 2
        return (math.sin(ang) * r, -math.cos(ang) * r * 1.05, z)

    sheet(f"{a}_Plastic", shell, 22, 14, 0.05)
    box(f"{a}_Metal", (0.42, 0.05, 0.2), (0, -0.86, 0.1), bevel=0.02)
    box(f"{a}_Lens", (0.34, 0.03, 0.13), (0, -0.885, 0.1), bevel=0.01)
    band(f"{a}_Strap", 0.3, 0.18, head_r(0.24, 0.03), head_r(0.24, 0.03), 2, 0.03)
    for side in (-1, 1):
        cyl(f"{a}_Rubber", 0.07, 0.07, 0.06, (side * 0.66, 0.0, 0.24), (0, math.pi / 2, 0), 14)
    rounded(f"{a}_Rubber", (0.2, 0.08, 0.12), (0, 0.66, 0.24), roundness=0.3)


def balaclava():
    """A knit balaclava over the whole head, open only round the eyes."""
    a = "Balaclava"
    mount(a, "Head")
    lathe(f"{a}_Cloth", [(0.001, 0.63), (0.3, 0.62), (0.5, 0.57), (head_r(0.42, 0.035), 0.42), (head_r(0.24, 0.035), 0.24)], 48)
    snug(f"{a}_Cloth", 0.25, -0.06, 0.035, 0.62 - 1.0, 0.38, thick=0.05, nv=3)
    snug(f"{a}_Cloth", -0.05, -0.66, 0.035, thick=0.05)
    for z in (0.25, -0.05):
        rim(f"{a}_Cloth", z, head_r(z, 0.06), head_r(z, 0.06), 2, 0.02, 0.62 - 1.0, 0.38)
    for k in range(5):
        z = -0.18 - k * 0.09
        rim(f"{a}_Cloth", z, head_r(z, 0.065), head_r(z, 0.065), 2, 0.012)


def cloth_wrap():
    """An improvised mask: strips of torn cloth wound round the face and knotted behind."""
    a = "ClothWrap"
    mount(a, "Head")
    for k, (z, tilt) in enumerate(((-0.02, 0.05), (-0.17, -0.04), (-0.32, 0.06), (-0.46, -0.03))):
        loft(f"{a}_Cloth", lambda v, z=z, tilt=tilt: (z + 0.07 - 0.17 * v, head_r(z, 0.04 + 0.012 * k), head_r(z, 0.04 + 0.012 * k), 2), nu=48, nv=2, thick=0.03)
    tube(f"{a}_Trim", ring_pts(-0.1, head_r(-0.1, 0.075), head_r(-0.1, 0.075), 2, count=48, wobble=lambda u: 0.05 * math.sin(angle(u) * 2)), 0.016, 6)
    ball(f"{a}_Cloth", 0.09, (0, head_r(-0.2, 0.07), -0.2), (1.4, 0.8, 1.0))
    for side in (-1, 1):
        sheet(f"{a}_Cloth", lambda u, v, sd=side: (sd * (0.05 + v * 0.16) + (u - 0.5) * 0.09, head_r(-0.2, 0.08) + v * 0.08, -0.24 - v * 0.42), 4, 8, 0.016)


def glasses_frame(key, shape, w, h, wire, lens_key, z=EYE_Z, temple=True):
    """A pair of glasses: two rims of the given shape round the painted eyes, a bridge, arms."""
    def rim_pts(cx):
        pts = []
        for k in range(33):
            t = TAU * k / 32
            if shape == "round":
                x, zz = math.cos(t) * w, math.sin(t) * h
            elif shape == "rect":
                x, zz = se(t, 6)
                x, zz = x * w, zz * h
            else:  # aviator: a teardrop, deeper at the outer bottom
                x, zz = math.cos(t) * w, math.sin(t) * h * (1.25 if math.sin(t) < 0 else 0.85)
                x += 0.03 * max(0.0, -math.sin(t)) * (1 if cx > 0 else -1)
            pts.append((cx + x, front_y(z + zz, 0.06 - 0.2 * (cx + x) ** 2), z + zz))
        return pts

    for side in (-1, 1):
        cx = side * EYE_X
        tube(key, rim_pts(cx), wire, 6)
        lens = rim_pts(cx)
        bm = bmesh.new()
        verts = [bm.verts.new(Vector(p) + Vector((0, 0.008, 0))) for p in lens[:-1]]
        bm.faces.new(verts)
        commit(lens_key, bm, smooth=False)
        if temple:
            ex = cx + side * w
            tube(key, [(ex, front_y(z, 0.06 - 0.2 * ex * ex), z + 0.02), (side * 0.62, -0.4, z + 0.03), (side * 0.62, 0.1, z), (side * 0.6, 0.2, z - 0.06)], wire * 0.8, 5)
    bx = EYE_X - w
    tube(key, [(-bx, front_y(z + 0.03, 0.08), z + 0.03), (0, front_y(z + 0.05, 0.09), z + 0.05), (bx, front_y(z + 0.03, 0.08), z + 0.03)], wire * 0.8, 5)


def eyeglasses():
    a = "Eyeglasses"
    mount(a, "Head")
    glasses_frame(f"{a}_Metal", "round", 0.12, 0.11, 0.012, f"{a}_Clear")


def rect_glasses():
    a = "RectGlasses"
    mount(a, "Head")
    glasses_frame(f"{a}_Plastic", "rect", 0.135, 0.085, 0.022, f"{a}_Clear")


def aviators():
    a = "Aviators"
    mount(a, "Head")
    glasses_frame(f"{a}_Brass", "aviator", 0.13, 0.1, 0.011, f"{a}_Lens")
    tube(f"{a}_Brass", [(-0.08, front_y(EYE_Z + 0.09, 0.08), EYE_Z + 0.09), (0.08, front_y(EYE_Z + 0.09, 0.08), EYE_Z + 0.09)], 0.009, 5)


def safety_goggles():
    """Clear plastic safety goggles: one wraparound lens in a soft frame, vents, an elastic strap."""
    a = "SafetyGoggles"
    mount(a, "Head")
    snug(f"{a}_Clear", EYE_Z + 0.12, EYE_Z - 0.12, 0.09, 0.33, 0.67, thick=0.015, nv=3)
    for z in (EYE_Z + 0.13, EYE_Z - 0.13):
        rim(f"{a}_Plastic", z, head_r(z, 0.09), head_r(z, 0.09), 2, 0.025, 0.33, 0.67)
    for u in (0.33, 0.67):
        x, y = se(angle(u), 2)
        r = head_r(EYE_Z, 0.09)
        tube(f"{a}_Plastic", [(x * r, y * r, EYE_Z + 0.13), (x * r, y * r, EYE_Z - 0.13)], 0.025, 6)
    for side in (-1, 1):
        for k in range(3):
            x, y = se(angle(0.5 + side * (0.13 + 0.012 * k)), 2)
            r = head_r(EYE_Z + 0.135, 0.1)
            box(f"{a}_Plastic", (0.02, 0.015, 0.03), (x * r, y * r, EYE_Z + 0.14), bevel=0)
    band(f"{a}_Strap", EYE_Z + 0.06, EYE_Z - 0.06, head_r(EYE_Z, 0.04), head_r(EYE_Z, 0.04), 2, 0.02, 0.67 - 1.0, 0.33)


def tactical_glasses():
    """Wraparound shooting glasses: one curved dark lens, a thin frame, straight arms."""
    a = "TacticalGlasses"
    mount(a, "Head")
    snug(f"{a}_Lens", EYE_Z + 0.09, EYE_Z - 0.09, 0.07, 0.36, 0.64, thick=0.012, nv=3)
    rim(f"{a}_Plastic", EYE_Z + 0.095, head_r(EYE_Z, 0.075), head_r(EYE_Z, 0.075), 2, 0.016, 0.36, 0.64)
    for side in (-1, 1):
        x, y = se(angle(0.5 + side * 0.14), 2)
        r = head_r(EYE_Z, 0.075)
        tube(f"{a}_Plastic", [(x * r, y * r, EYE_Z + 0.06), (side * 0.62, -0.3, EYE_Z + 0.06), (side * 0.62, 0.15, EYE_Z + 0.05)], 0.014, 5)


def jar_goggles():
    """Improvised goggles: two jar lids cut into eyecups, dark glass in them, a knotted cloth
    strap round the head."""
    a = "JarGoggles"
    mount(a, "Head")
    for side in (-1, 1):
        x = side * EYE_X
        y = front_y(EYE_Z, 0.0)
        cyl(f"{a}_Metal", 0.14, 0.13, 0.12, (x, y - 0.06, EYE_Z), (math.pi / 2, 0, 0), 20)
        for k in range(10):
            t = TAU * k / 10
            box(f"{a}_Metal", (0.03, 0.12, 0.02), (x + math.cos(t) * 0.142, y - 0.06, EYE_Z + math.sin(t) * 0.142), (0, t, 0), bevel=0)
        cyl(f"{a}_Lens", 0.11, 0.11, 0.02, (x, y - 0.125, EYE_Z), (math.pi / 2, 0, 0), 20)
    tube(f"{a}_Leather", [(-0.06, front_y(EYE_Z, 0.06), EYE_Z), (0.06, front_y(EYE_Z, 0.06), EYE_Z)], 0.03, 6)
    band(f"{a}_Cloth", EYE_Z + 0.06, EYE_Z - 0.06, head_r(EYE_Z, 0.04), head_r(EYE_Z, 0.04), 2, 0.03, 0.62 - 1.0, 0.38)
    ball(f"{a}_Cloth", 0.06, (0, head_r(EYE_Z, 0.08), EYE_Z), (1.4, 0.7, 1.0))


def headband():
    """A cloth headband tied round the forehead, its ends hanging at the back."""
    a = "Headband"
    mount(a, "Head")
    snug(f"{a}_Cloth", 0.4, 0.26, 0.04, thick=0.035, nv=2)
    ball(f"{a}_Cloth", 0.07, (0.0, head_r(0.33, 0.06), 0.33), (1.4, 0.7, 1.0))
    for side in (-1, 1):
        sheet(f"{a}_Cloth", lambda u, v, sd=side: (sd * (0.04 + v * 0.1) + (u - 0.5) * 0.08, head_r(0.3, 0.07) + v * 0.06, 0.3 - v * 0.42), 4, 8, 0.015)


def builds():
    for f in (beanie, fedora, western, boonie, patrol_cap, ball_cap, hard_hat, helmet,
              outlaw_mask, gaiter, knit_mask, wrap_goggles, round_goggles, sunglasses, eyepatch,
              respirator, fur_mantle, shoulder_cape,
              plate_carrier, chest_rig, bandolier, backpack, utility_belt, lantern,
              knee_pad, elbow_pad, holster_thigh, holster_hip, bone_mask, gas_mask, rucksack, satchel):
        f()
    hood("Hood")
    for f in (dust_mask, hockey_mask, scrap_mask, welding_mask, balaclava, cloth_wrap, eyeglasses,
              rect_glasses, aviators, safety_goggles, tactical_glasses, jar_goggles, headband):
        f()
    scarf("Scarf")
    scarf("Wrap", tails=False, up=True)
    coat("Longcoat", strap=True)
    coat("Duster", ragged=0.08, cape=True, strap=False, cuff="turn")
    coat("Parka", fur=True, bottom=-0.95, collar="stand", buttons=False, zip_=True, strap=False, flare=0.12)
    coat("Trench", belt=True, bottom=-1.3, strap=True)
    boot("WorkBoot", top=0.12, cuff="pad", laces=True)
    boot("CombatBoot", top=0.3, cuff="pad", laces=True, straps=1, toe=True)
    boot("FurBoot", top=0.2, cuff="fur", laces=False, straps=2)
    boot("TallBoot", top=0.6, cuff="fold", laces=False, straps=2)
    glove("Gloves")
    glove("Fingerless", fingerless=True)


# The previews: what goes on together, and where.
SETS = {
    "Beanie": ["Beanie"], "Fedora": ["Fedora"], "WesternHat": ["WesternHat"], "Headband": ["Headband", "JarGoggles"],
    "Boonie": ["Boonie"], "PatrolCap": ["PatrolCap"], "BallCap": ["BallCap"], "HardHat": ["HardHat"],
    "Helmet": ["Helmet"], "Hood": ["Hood"], "DustMask": ["DustMask", "Eyeglasses"], "HockeyMask": ["HockeyMask"], "ScrapMask": ["ScrapMask"],
    "WeldingMask": ["WeldingMask"], "Balaclava": ["Balaclava", "TacticalGlasses"], "ClothWrap": ["ClothWrap", "SafetyGoggles"],
    "Glasses": ["RectGlasses", "Gaiter"], "Aviators": ["Aviators", "BallCap"], "OutlawMask": ["OutlawMask", "WesternHat"],
    "Gaiter": ["Gaiter", "Beanie"], "KnitMask": ["KnitMask", "KnitBand"], "Goggles": ["Goggles", "Gaiter"],
    "RoundGoggles": ["RoundGoggles", "OutlawMask"], "Sunglasses": ["Sunglasses"], "Eyepatch": ["Eyepatch", "FurMantle"],
    "Respirator": ["Respirator", "BallCap"], "ShoulderCape": ["ShoulderCape"],
    "Longcoat": ["LongcoatBody", "LongcoatSkirt", "LongcoatSleeveUp", "LongcoatSleeveLow", "Fedora"],
    "Duster": ["DusterBody", "DusterSkirt", "DusterSleeveUp", "DusterSleeveLow", "WesternHat", "TallBoot"],
    "Parka": ["ParkaBody", "ParkaSkirt", "ParkaSleeveUp", "ParkaSleeveLow", "FurBoot"],
    "Trench": ["TrenchBody", "TrenchSkirt", "TrenchSleeveUp", "TrenchSleeveLow", "Gloves"],
    "Bandolier": ["Bandolier"], "PlateCarrier": ["PlateCarrier", "Helmet", "KneePad", "ElbowPad", "CombatBoot"],
    "ChestRig": ["ChestRig", "UtilityBelt", "Fingerless", "WorkBoot"], "Backpack": ["Backpack", "Lantern"],
    "Holsters": ["HolsterThigh", "HolsterHip", "Scarf"], "BoneMask": ["BoneMask"], "GasMask": ["GasMask"],
    "Rucksack": ["Rucksack", "SatchelBag", "SatchelStrap"],
}


# ------------------------------------------------------------------- output


def box_uvs(bm, tile=1.5):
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
    box_uvs(bm)
    mesh = bpy.data.meshes.new(key)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(key, mesh)
    bpy.context.collection.objects.link(obj)
    kind = key.split("_", 1)[1]
    material = bpy.data.materials.get(kind) or bpy.data.materials.new(kind)
    material.diffuse_color = (*PREVIEW.get(kind, (0.5, 0.5, 0.5)), 1)
    mesh.materials.append(material)
    return obj


def mannequin():
    """A grey R15 body for the previews: blocky parts, the classic rounded head."""
    made = []
    skin = bpy.data.materials.new("Body")
    skin.diffuse_color = (0.62, 0.6, 0.57, 1)
    shirt = bpy.data.materials.new("Shirt")
    shirt.diffuse_color = (0.3, 0.3, 0.32, 1)
    for name, (loc, size) in PARTS.items():
        if name == "Head":
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.58, depth=1.18, location=loc)
            obj = bpy.context.active_object
            mod = obj.modifiers.new("Round", "BEVEL")
            mod.width, mod.segments = 0.16, 4
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            obj = bpy.context.active_object
            obj.scale = size
            mod = obj.modifiers.new("Round", "BEVEL")
            mod.width, mod.segments = 0.04, 2
        obj.name = "Body_" + name
        obj.data.materials.append(skin if name in ("Head", "LeftHand", "RightHand") else shirt)
        made.append(obj)
    return made


def place(objs_by_asset, names):
    """Puts each asset of a set where it's worn (limb pieces on both sides); returns the copies."""
    shown = []
    expanded = []
    for asset in names:
        expanded += [asset] if asset in MOUNTS else [asset + "Shaft", asset + "Foot"]
    for asset in expanded:
        part = MOUNTS[asset]
        for p in (part, PAIRS.get(part)):
            if p is None:
                continue
            for obj in objs_by_asset[asset]:
                copy = obj.copy()
                copy.location = PARTS[p][0]
                copy.hide_render = False
                bpy.context.collection.objects.link(copy)
                shown.append(copy)
    return shown


def render_previews(objs_by_asset):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 460, 560
    world = bpy.data.worlds.new("Preview")
    world.color = (0.27, 0.28, 0.29)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 50
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    for objs in objs_by_asset.values():
        for obj in objs:
            obj.hide_render = True
    body = mannequin()
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for name, members in SETS.items():
        shown = place(objs_by_asset, members)
        head_only = all(MOUNTS.get(m) == "Head" for m in members)
        focus = Vector((0, 0, 2.3 if head_only else 0.6))
        dist = 4.6 if head_only else 10.5
        for tag, direction in (("F", Vector((0.5, -1.0, 0.22))), ("B", Vector((-0.6, 1.0, 0.3)))):
            cam.location = focus + direction.normalized() * dist
            cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = os.path.join(PREVIEW_DIR, f"{name}_{tag}.png")
            bpy.ops.render.render(write_still=True)
        for obj in shown:
            bpy.data.objects.remove(obj)
    for obj in body:
        bpy.data.objects.remove(obj)
    bpy.data.objects.remove(cam)
    for objs in objs_by_asset.values():
        for obj in objs:
            obj.hide_render = False


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builds()
    box("Origin_Marker", (0.02, 0.02, 0.02), (0, 0, 0), bevel=0)
    by_asset, report = {}, {}
    for key in sorted(pieces):
        obj = finish(key)
        asset = key.split("_", 1)[0]
        by_asset.setdefault(asset, []).append(obj)
        report[asset] = report.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    by_asset.pop("Origin")
    if "--no-preview" not in sys.argv:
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
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("MOUNTS", MOUNTS)
    print("BUILD_RESULT", len(report), "assets,", sum(report.values()), "tris")


main()
