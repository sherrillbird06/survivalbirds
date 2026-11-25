"""Pickups: what every item looks like lying on the ground or in a container, readable at 10 studs
(docs/DESIGN_AGENT_PROMPT.md section 8), and the pack icon rendered from each one.

Each item is modelled about its own origin, resting on z = 0, its front toward -y, and is split by
look into `<Item>_<Look>` meshes (scripts/studio/import_pickups.luau dresses each look). Markings are
real geometry: raised crosses, bands and stencilled text, never decals. Sizes are a little over
life so they read on the ground.

    blender -b --factory-startup --python assets/blender/scripts/build_pickups.py -- .
          [--icons]   also render assets/ui/icons/<Item>.png (256 x 256, transparent)
"""

import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = os.getcwd()
ICONS = "--icons" in sys.argv
rng = random.Random(808)

# Blender preview colours for each look; import_pickups.luau holds the Roblox material and colour.
LOOK = {
    "Olive": (88, 92, 64, 0.55, 0.3), "OliveDark": (58, 62, 44, 0.6, 0.3), "Steel": (118, 120, 122, 0.4, 0.9),
    "Dark": (30, 30, 32, 0.7, 0.0), "Brass": (172, 132, 66, 0.35, 1.0), "Copper": (164, 96, 58, 0.4, 1.0),
    "Gold": (200, 162, 78, 0.25, 1.0), "Silver": (176, 178, 182, 0.25, 1.0), "Tin": (196, 194, 184, 0.45, 0.2),
    "Red": (150, 40, 36, 0.6, 0.0), "Yellow": (204, 166, 44, 0.6, 0.0), "Blue": (52, 84, 136, 0.6, 0.0),
    "Cardboard": (152, 122, 86, 0.9, 0.0), "Paper": (212, 202, 178, 0.85, 0.0), "Canvas": (112, 102, 78, 0.95, 0.0),
    "Cloth": (74, 86, 100, 0.95, 0.0), "Rag": (138, 126, 104, 1.0, 0.0), "Webbing": (70, 72, 56, 0.95, 0.0),
    "Leather": (92, 62, 40, 0.7, 0.0), "Rubber": (32, 32, 34, 0.9, 0.0), "Wood": (124, 96, 64, 0.85, 0.0),
    "Rust": (124, 72, 44, 0.9, 0.2), "GlassBrown": (96, 58, 30, 0.1, 0.0), "GlassClear": (186, 204, 204, 0.05, 0.0),
    "Cork": (152, 112, 72, 0.9, 0.0), "Board": (40, 92, 54, 0.6, 0.0), "Flesh": (146, 120, 126, 0.3, 0.0),
    "Vein": (92, 70, 92, 0.4, 0.0), "Membrane": (112, 150, 150, 0.2, 0.0), "Glow": (70, 190, 176, 0.3, 0.0),
    "Chitin": (60, 48, 40, 0.25, 0.0), "Ridge": (112, 88, 62, 0.35, 0.0), "Bone": (216, 206, 182, 0.7, 0.0),
    "Horn": (52, 44, 38, 0.35, 0.0), "Tip": (156, 146, 124, 0.4, 0.0), "Card": (84, 92, 86, 0.5, 0.0),
    "Stamp": (232, 222, 192, 0.6, 0.0),
}
FONT = None
for path in ("C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf"):
    if os.path.exists(path):
        FONT = bpy.data.fonts.load(path)
        break

parts = []  # (item, look, object)


def link(item, look, obj, smooth=False, bevel=0.0, segments=2):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    if bevel > 0:
        m = obj.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = segments
        m.limit_method = "ANGLE"
    if smooth and obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    parts.append((item, look, obj))
    return obj


def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def place(obj, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    return obj


def box(item, look, size, loc, rot=(0, 0, 0), bevel=0.01, segments=2, subdiv=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if subdiv:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=True)
    obj = place(mesh_obj(f"{item}_{look}", bm), loc, rot)
    return link(item, look, obj, bevel=bevel, segments=segments)


def cyl(item, look, r, h, loc, rot=(0, 0, 0), segs=24, bevel=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    obj = place(mesh_obj(f"{item}_{look}", bm), loc, rot)
    return link(item, look, obj, smooth=True, bevel=bevel)


def torus(item, look, major, minor, loc, rot=(0, 0, 0), segs=(24, 10)):
    bm = bmesh.new()
    for i in range(segs[0]):
        a = i / segs[0] * math.tau
        for j in range(segs[1]):
            b = j / segs[1] * math.tau
            r = major + minor * math.cos(b)
            bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(b)))
    bm.verts.ensure_lookup_table()
    for i in range(segs[0]):
        for j in range(segs[1]):
            a, b = i, (i + 1) % segs[0]
            c, d = j, (j + 1) % segs[1]
            bm.faces.new((bm.verts[a * segs[1] + c], bm.verts[b * segs[1] + c], bm.verts[b * segs[1] + d], bm.verts[a * segs[1] + d]))
    obj = place(mesh_obj(f"{item}_{look}", bm), loc, rot)
    return link(item, look, obj, smooth=True)


def lathe(item, look, profile, loc=(0, 0, 0), segs=28, rot=(0, 0, 0), cap=True):
    """A surface of revolution about z through (radius, height) points, bottom first."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        ring = [bm.verts.new((r * math.cos(k / segs * math.tau), r * math.sin(k / segs * math.tau), z)) for k in range(segs)]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    obj = place(mesh_obj(f"{item}_{look}", bm), loc, rot)
    return link(item, look, obj, smooth=True)


def blob(item, look, radii, loc, rough=0.06, seed=1, rot=(0, 0, 0), subdiv=3):
    """An organic lump: an icosphere pushed about by noise, smoothed."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    r = random.Random(seed)
    lobes = [(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))).normalized(), r.uniform(0.6, 1.0)) for _ in range(5)]
    for v in bm.verts:
        n = v.co.normalized()
        bump = sum(w * max(0.0, n.dot(d)) ** 4 for d, w in lobes) * rough * 2.5
        bump += math.sin(n.x * 9 + seed) * math.sin(n.y * 7) * math.sin(n.z * 8) * rough
        v.co = Vector((n.x * radii[0], n.y * radii[1], n.z * radii[2])) * (1 + bump)
    obj = place(mesh_obj(f"{item}_{look}", bm), loc, rot)
    sub = obj.modifiers.new("sub", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    return link(item, look, obj, smooth=True)


def path(item, look, pts, r, closed=False):
    """A tube along points: straps, cords, chains, wires, veins."""
    cu = bpy.data.curves.new(f"{item}_{look}", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    sp.use_cyclic_u = closed
    sp.use_endpoint_u = not closed
    sp.order_u = 3
    sp.resolution_u = 6
    obj = bpy.data.objects.new(f"{item}_{look}", cu)
    return link(item, look, obj, smooth=True)


def text(item, look, body, size, loc, rot=(math.pi / 2, 0, 0), depth=0.004):
    """Stencilled lettering as geometry. Default facing -y (a front face)."""
    cu = bpy.data.curves.new(f"{item}_{look}", "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = depth
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    if FONT:
        cu.font = FONT
    obj = place(bpy.data.objects.new(f"{item}_{look}", cu), loc, rot)
    return link(item, look, obj)


def sheet(item, look, size, loc, rot=(0, 0, 0), wave=0.04, seed=1, cuts=10, thick=0.008):
    """A cloth or metal sheet, crumpled or bent."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=cuts, y_segments=cuts, size=0.5)
    r = random.Random(seed)
    ph = [r.uniform(0, 6) for _ in range(4)]
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        v.co = Vector((x * size[0], y * size[1], wave * (math.sin(x * 7 + ph[0]) * math.cos(y * 6 + ph[1]) + 0.6 * math.sin(x * 13 + y * 11 + ph[2]))))
    obj = place(mesh_obj(f"{item}_{look}", bm), loc, rot)
    sol = obj.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = thick
    return link(item, look, obj, smooth=True)


def cartridge(item, case, x, y, z, rot, length=0.09, r=0.014, tip="Copper"):
    """A round: a brass case and its bullet, along its local z."""
    c = cyl(item, case, r, length * 0.68, (0, 0, 0), segs=12)
    b = lathe(item, tip, [(r * 0.98, 0), (r * 0.9, length * 0.18), (r * 0.5, length * 0.28), (0.002, length * 0.33)], segs=12)
    for o, dz in ((c, length * 0.34), (b, length * 0.68)):
        o.matrix_world = Matrix.Translation((x, y, z)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Translation((0, 0, dz))


# ------------------------------------------------------------------ consumables


def filter_can(I):
    cyl(I, "Olive", 0.24, 0.3, (0, 0, 0.18), segs=32, bevel=0.012)
    cyl(I, "Steel", 0.245, 0.03, (0, 0, 0.015), segs=32, bevel=0.006)
    cyl(I, "Olive", 0.24, 0.06, (0, 0, 0.36), segs=32, r2=0.12)
    cyl(I, "Steel", 0.11, 0.08, (0, 0, 0.43), segs=24)
    for z in (0.41, 0.435, 0.46):
        torus(I, "Steel", 0.112, 0.006, (0, 0, z), segs=(24, 6))
    cyl(I, "OliveDark", 0.2425, 0.075, (0, 0, 0.2), segs=32)
    text(I, "Stamp", "FLT-4", 0.085, (0, -0.247, 0.2))
    for k in range(10):  # the intake holes on the face
        a = k / 10 * math.tau
        cyl(I, "Dark", 0.012, 0.004, (0.06 * math.cos(a), 0.06 * math.sin(a), 0.47), segs=8)


def medkit(I):
    box(I, "Tin", (0.8, 0.5, 0.2), (0, 0, 0.1), bevel=0.02)
    lid = box(I, "Tin", (0.82, 0.52, 0.07), (0, 0, 0.235), bevel=0.02, subdiv=6)
    for v in lid.data.vertices:  # dents
        if v.co.z > 0.03:
            v.co.z -= max(0.0, 0.012 - (Vector((v.co.x - 0.18, v.co.y + 0.06, 0)).length) * 0.08)
    cyl(I, "Steel", 0.018, 0.78, (0, 0.262, 0.2), rot=(0, math.pi / 2, 0), segs=10)
    box(I, "Steel", (0.09, 0.025, 0.07), (0, -0.265, 0.2), bevel=0.006)
    box(I, "Red", (0.26, 0.08, 0.006), (0, 0, 0.273), bevel=0.002)
    box(I, "Red", (0.08, 0.26, 0.006), (0, 0, 0.273), bevel=0.002)
    box(I, "Red", (0.14, 0.004, 0.045), (-0.25, -0.252, 0.1), bevel=0.001)
    box(I, "Red", (0.045, 0.004, 0.14), (-0.25, -0.252, 0.1), bevel=0.001)
    text(I, "Dark", "MED", 0.06, (0.18, -0.252, 0.1))


def gun_oil(I):
    # a tall tin of gun oil with a screw cap, standing on a rag
    lathe(I, "OliveDark", [(0.0, 0.0), (0.11, 0.0), (0.118, 0.02), (0.118, 0.36), (0.1, 0.39), (0.045, 0.42), (0.045, 0.43)])
    cyl(I, "Paper", 0.1195, 0.17, (0, 0, 0.2), segs=28)
    text(I, "Dark", "OIL", 0.1, (0, -0.122, 0.205))
    cyl(I, "Dark", 0.05, 0.06, (0, 0, 0.455), segs=16, bevel=0.006)
    for z in (0.02, 0.35):
        torus(I, "OliveDark", 0.116, 0.008, (0, 0, z), segs=(28, 6))
    sheet(I, "Rag", (0.46, 0.36), (0.04, 0.03, 0.006), rot=(0, 0, 0.4), wave=0.025, seed=3, thick=0.012)


def plate(I, look, w, h, t, loc, rot=(0, 0, 0), cut=0.1, curve=0.5):
    """An armour plate: a shooter's-cut outline, gently curved, with rounded edges."""
    bm = bmesh.new()
    outline = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - cut), (w / 2 - cut, h / 2), (-w / 2 + cut, h / 2), (-w / 2, h / 2 - cut)]
    face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in outline])
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z = t
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], cuts=4)
    for v in bm.verts:
        v.co.z += curve * v.co.x * v.co.x  # the curve across the chest
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = place(mesh_obj(f"{I}_{look}", bm), loc, rot)
    return link(I, look, obj, bevel=0.012, segments=2)


def armor_kit(I):
    # two plates, one bare and one in its canvas cover, strapped together flat
    plate(I, "Dark", 0.5, 0.68, 0.06, (0, 0, 0.0), curve=0.0)
    plate(I, "Canvas", 0.5, 0.68, 0.06, (0, 0, 0.062), curve=0.0)
    for y in (-0.16, 0.18):
        box(I, "Webbing", (0.52, 0.06, 0.012), (0, y, 0.128), bevel=0.004)
        for x in (-0.256, 0.256):
            box(I, "Webbing", (0.012, 0.06, 0.13), (x, y, 0.064), bevel=0.004)
        box(I, "Steel", (0.08, 0.075, 0.02), (0.1, y, 0.136), bevel=0.005)
    text(I, "Stamp", "III", 0.15, (-0.02, 0.01, 0.13), rot=(0, 0, 0))


def chemicals(I):
    lathe(I, "GlassBrown", [(0.0, 0.0), (0.17, 0.0), (0.2, 0.03), (0.2, 0.3), (0.17, 0.37), (0.08, 0.42), (0.065, 0.44), (0.065, 0.5)])
    cyl(I, "Cork", 0.058, 0.07, (0, 0, 0.52), segs=16, r2=0.066)
    path(I, "GlassBrown", [(0.06, 0, 0.44), (0.17, 0, 0.46), (0.24, 0, 0.4), (0.19, 0, 0.34)], 0.022)
    box(I, "Yellow", (0.13, 0.006, 0.13), (0, -0.202, 0.17), rot=(0, math.pi / 4, 0), bevel=0.002)
    text(I, "Dark", "!", 0.09, (0, -0.207, 0.17))
    box(I, "Paper", (0.26, 0.006, 0.07), (0, -0.2, 0.06), bevel=0.002)
    text(I, "Red", "TOXIC", 0.045, (0, -0.205, 0.06))


def electronics(I):
    box(I, "Board", (0.55, 0.38, 0.025), (0, 0, 0.03), bevel=0.004)
    for k in range(7):  # traces
        box(I, "Copper", (0.4, 0.008, 0.002), (0.02, -0.15 + k * 0.045, 0.044), bevel=0.0)
    for x, y, w, d in ((-0.15, 0.08, 0.12, 0.08), (0.05, 0.1, 0.09, 0.09), (0.18, -0.05, 0.1, 0.06), (-0.12, -0.1, 0.08, 0.05)):
        box(I, "Dark", (w, d, 0.025), (x, y, 0.055), bevel=0.003)
    for x, y in ((0.0, -0.08), (0.06, -0.08), (0.2, 0.12), (-0.22, -0.02)):
        cyl(I, "Blue", 0.022, 0.06, (x, y, 0.072), segs=12)
        cyl(I, "Steel", 0.0225, 0.006, (x, y, 0.104), segs=12)
    for x in (-0.08, 0.04):  # two valves standing in their sockets
        cyl(I, "Dark", 0.045, 0.04, (x, 0.2, 0.06), segs=16)
        lathe(I, "GlassClear", [(0.04, 0.08), (0.048, 0.12), (0.048, 0.2), (0.03, 0.235), (0.005, 0.25)], loc=(x, 0.2, 0), segs=16)
        box(I, "Steel", (0.03, 0.012, 0.08), (x, 0.2, 0.15), bevel=0.002)
    torus(I, "Copper", 0.1, 0.01, (0.36, 0.12, 0.012), segs=(24, 6))
    torus(I, "Copper", 0.085, 0.01, (0.37, 0.13, 0.03), segs=(24, 6))
    path(I, "Red", [(0.2, -0.17, 0.05), (0.3, -0.22, 0.02), (0.4, -0.15, 0.01), (0.45, -0.25, 0.01)], 0.008)


def valuables(I):
    s = 1.5
    for x, y, look, tilt in ((-0.08, -0.06, "Gold", 0.0), (0.02, -0.12, "Silver", 0.4), (0.12, 0.02, "Gold", -0.3)):
        torus(I, look, 0.045 * s, 0.012 * s, (x * s, y * s, 0.018 * s), rot=(tilt, 0.2, 0), segs=(24, 8))
    cyl(I, "Silver", 0.07 * s, 0.025 * s, (-0.02 * s, 0.1 * s, 0.014 * s), segs=24, bevel=0.005)
    cyl(I, "Paper", 0.06 * s, 0.004 * s, (-0.02 * s, 0.1 * s, 0.028 * s), segs=24)
    box(I, "Dark", (0.004 * s, 0.045 * s, 0.003 * s), (-0.02 * s, 0.112 * s, 0.031 * s), bevel=0)
    box(I, "Dark", (0.035 * s, 0.004 * s, 0.003 * s), (-0.007 * s, 0.1 * s, 0.031 * s), rot=(0, 0, 0.6), bevel=0)
    path(I, "Gold", [(-0.02 * s, 0.17 * s, 0.01), (0.06 * s, 0.22 * s, 0.01), (0.16 * s, 0.17 * s, 0.01), (0.2 * s, 0.07 * s, 0.01), (0.22 * s, -0.05 * s, 0.01)], 0.006)
    blob(I, "Gold", (0.05 * s, 0.065 * s, 0.016 * s), (0.22 * s, -0.09 * s, 0.018 * s), rough=0.0, seed=2, subdiv=2)
    for x, y in ((0.08, 0.14), (-0.16, 0.02), (0.18, 0.12)):
        cyl(I, "Gold", 0.03 * s, 0.007 * s, (x * s, y * s, 0.004 * s), rot=(rng.uniform(-0.2, 0.2), 0, 0), segs=16)


def scrap(I):
    for k, (x, y, look) in enumerate(((-0.1, 0.0, "Rust"), (0.12, 0.08, "Steel"), (0.0, -0.12, "Rust"))):
        sheet(I, look, (0.42, 0.28), (x, y, 0.05 + k * 0.03), rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)), wave=0.05, seed=k + 5, cuts=8, thick=0.012)
    cyl(I, "Rust", 0.05, 0.45, (0.05, 0.02, 0.12), rot=(0.1, math.pi / 2, 0.7), segs=16)
    cyl(I, "Dark", 0.035, 0.452, (0.05, 0.02, 0.12), rot=(0.1, math.pi / 2, 0.7), segs=16)
    for x, y in ((-0.22, 0.15), (0.24, -0.1), (-0.05, 0.2), (0.2, 0.2)):
        cyl(I, "Steel", 0.032, 0.022, (x, y, 0.012), segs=6)
        cyl(I, "Steel", 0.012, 0.1, (x + 0.05, y, 0.012), rot=(0, math.pi / 2, 0), segs=8)
    box(I, "Steel", (0.18, 0.05, 0.012), (-0.2, -0.2, 0.01), bevel=0.003)
    box(I, "Steel", (0.012, 0.05, 0.12), (-0.29, -0.2, 0.065), bevel=0.003)


def cloth(I):
    for k in range(4):
        box(I, "Cloth", (0.62, 0.42, 0.05), (rng.uniform(-0.01, 0.01), rng.uniform(-0.01, 0.01), 0.03 + k * 0.05), rot=(0, 0, rng.uniform(-0.03, 0.03)), bevel=0.024, segments=4)
    for x in (-0.16, 0.16):
        box(I, "Rag", (0.02, 0.44, 0.012), (x, 0, 0.231), bevel=0.004)
        box(I, "Rag", (0.02, 0.012, 0.22), (x, -0.216, 0.12), bevel=0.004)
        box(I, "Rag", (0.02, 0.012, 0.22), (x, 0.216, 0.12), bevel=0.004)


# ------------------------------------------------------------------ creature parts


def gland(I, outer, inner, vein, seed):
    blob(I, outer, (0.28, 0.21, 0.18), (0, 0, 0.17), rough=0.05, seed=seed)
    if inner:
        blob(I, inner, (0.18, 0.13, 0.11), (0, 0, 0.17), rough=0.04, seed=seed + 7)
    cyl(I, vein, 0.05, 0.12, (0.3, 0, 0.15), rot=(0, math.pi / 2 + 0.3, 0), segs=12, r2=0.025)
    r = random.Random(seed)
    for _ in range(6):
        a0 = r.uniform(0, math.tau)
        pts = []
        for t in range(6):
            a = a0 + t * 0.35
            b = r.uniform(-0.5, 0.7)
            pts.append((0.29 * math.cos(a) * math.cos(b), 0.22 * math.sin(a) * math.cos(b), 0.17 + 0.19 * math.sin(b)))
        path(I, vein, pts, 0.008)


def mutant_gland(I):
    gland(I, "Flesh", None, "Vein", 11)


def gloam_gland(I):
    gland(I, "Membrane", "Glow", "Glow", 23)


def chitin_plate(I):
    bm = bmesh.new()
    r = random.Random(4)
    rows, cols = 10, 14
    grid = []
    for i in range(rows + 1):
        row = []
        for j in range(cols + 1):
            u, v = i / rows - 0.5, j / cols - 0.5
            edge = 1 + (r.uniform(-0.12, 0.06) if i in (0, rows) or j in (0, cols) else 0)
            x, y = u * 0.62 * edge, v * 0.8 * edge
            z = 0.24 - (x * x) * 1.6 - (y * y) * 0.5 + 0.012 * math.sin(v * 40)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(rows):
        for j in range(cols):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    obj = mesh_obj(f"{I}_Chitin", bm)
    sol = obj.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.04
    link(I, "Chitin", obj, smooth=True)
    for y in (-0.22, 0.0, 0.22):
        pts = [(x, y, 0.24 - x * x * 1.6 - y * y * 0.5 + 0.03) for x in (-0.28, -0.14, 0.0, 0.14, 0.28)]
        path(I, "Ridge", pts, 0.014)


def bone_shard(I):
    bm = bmesh.new()
    r = random.Random(9)
    sides, rings = 6, 8
    ring_list = []
    for i in range(rings + 1):
        t = i / rings
        rad = 0.05 * (1 - t) ** 0.8 + 0.004
        ring = []
        for k in range(sides):
            a = k / sides * math.tau
            jit = r.uniform(0.75, 1.2)
            ring.append(bm.verts.new((t * 0.6 - 0.3, rad * math.cos(a) * jit, 0.05 + rad * math.sin(a) * jit * 0.8 + 0.03 * math.sin(t * 3))))
        ring_list.append(ring)
    for a, b in zip(ring_list, ring_list[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(list(reversed(ring_list[0])))
    link(I, "Bone", place(mesh_obj(f"{I}_Bone", bm), rot=(0, 0, 0.4)), smooth=True)
    blob(I, "Bone", (0.05, 0.04, 0.035), (-0.27 * math.cos(0.4), -0.27 * math.sin(0.4), 0.045), rough=0.12, seed=31, subdiv=2)


def harrow_talon(I):
    bm = bmesh.new()
    sides, rings = 12, 18
    R = 0.75
    ring_list = []
    for i in range(rings + 1):
        t = i / rings
        a = t * math.pi * 0.62
        centre = Vector((R * math.sin(a) - 0.3, R * (1 - math.cos(a)) - 0.2, 0.0))
        tangent = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-tangent.y, tangent.x, 0))
        rad = 0.13 * (1 - t) ** 0.9 + 0.006
        ring = []
        for k in range(sides):
            q = k / sides * math.tau
            off = side * math.cos(q) * rad + Vector((0, 0, 1)) * math.sin(q) * rad * 0.62
            if math.cos(q) > 0.6:
                off += side * rad * 0.15  # a keel along the inside of the curve
            ring.append(bm.verts.new(centre + off + Vector((0, 0, 0.12 - 0.08 * t))))
        ring_list.append(ring)
    for a_, b_ in zip(ring_list, ring_list[1:]):
        for k in range(sides):
            bm.faces.new((a_[k], a_[(k + 1) % sides], b_[(k + 1) % sides], b_[k]))
    bm.faces.new(list(reversed(ring_list[0])))
    obj = mesh_obj(f"{I}_Horn", bm)
    # the last quarter is the paler point
    link(I, "Horn", obj, smooth=True)
    tip = obj.copy()
    tip.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(tip)
    keep_tip = set()
    for v in tip.data.vertices:
        if v.index >= int(rings * 0.72) * sides:
            keep_tip.add(v.index)
    bm2 = bmesh.new()
    bm2.from_mesh(tip.data)
    bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if v.index not in keep_tip], context="VERTS")
    bm2.to_mesh(tip.data)
    bm2.free()
    for v in tip.data.vertices:
        v.co *= 1.004
    link(I, "Tip", tip, smooth=True)
    torus(I, "Leather", 0.13, 0.03, (-0.3, -0.2, 0.12), rot=(0, math.pi / 2, 0), segs=(20, 8))
    path(I, "Leather", [(-0.3, -0.33, 0.06), (-0.36, -0.45, 0.02), (-0.28, -0.55, 0.012)], 0.012)


# ------------------------------------------------------------------ keys, ammo, quest


def keycard(I):
    s = 1.6
    box(I, "Card", (0.34 * s, 0.52 * s, 0.02 * s), (0, 0, 0.016 * s), bevel=0.01)
    box(I, "Red", (0.342 * s, 0.13 * s, 0.022 * s), (0, 0.18 * s, 0.016 * s), bevel=0.008)
    box(I, "Dark", (0.342 * s, 0.06 * s, 0.022 * s), (0, -0.16 * s, 0.016 * s), bevel=0.004)
    box(I, "Brass", (0.06 * s, 0.05 * s, 0.024 * s), (-0.09 * s, 0.02 * s, 0.017 * s), bevel=0.004)
    text(I, "Stamp", "7", 0.36 * s, (0.06 * s, -0.02 * s, 0.035 * s), rot=(0, 0, 0), depth=0.008)
    text(I, "Stamp", "VAULT", 0.05 * s, (0, 0.18 * s, 0.035 * s), rot=(0, 0, 0))
    torus(I, "Steel", 0.03 * s, 0.006 * s, (0, 0.29 * s, 0.02 * s), segs=(16, 6))
    pts = [(0, 0.32 * s, 0.02), (0.12 * s, 0.42 * s, 0.015), (0.18 * s, 0.6 * s, 0.012), (0.05 * s, 0.75 * s, 0.012),
           (-0.12 * s, 0.68 * s, 0.012), (-0.14 * s, 0.48 * s, 0.015), (-0.04 * s, 0.34 * s, 0.02)]
    path(I, "Red", pts, 0.012 * s)


def ammo_box(I, band, label, can=False, rounds=3, length=0.09):
    if can:
        box(I, "OliveDark", (0.38, 0.2, 0.26), (0, 0, 0.13), bevel=0.012)
        box(I, "OliveDark", (0.4, 0.22, 0.04), (0, 0, 0.27), bevel=0.01)
        path(I, "Steel", [(-0.1, 0, 0.29), (-0.08, 0, 0.33), (0.08, 0, 0.33), (0.1, 0, 0.29)], 0.012)
        box(I, "Steel", (0.05, 0.03, 0.08), (0.17, 0, 0.25), bevel=0.004)
        box(I, band, (0.382, 0.204, 0.035), (0, 0, 0.17), bevel=0.004)
        text(I, band, label, 0.1, (0, -0.104, 0.085))
    else:
        box(I, "Cardboard", (0.34, 0.24, 0.16), (0, 0, 0.08), bevel=0.008)
        box(I, band, (0.344, 0.244, 0.05), (0, 0, 0.09), bevel=0.004)
        text(I, "Stamp", label, 0.075, (0, -0.124, 0.09))
        text(I, "Dark", label, 0.11, (0, 0, 0.163), rot=(0, 0, 0))
    for k in range(rounds):
        cartridge(I, "Brass", 0.28 + k * 0.035, -0.06 + k * 0.05, 0.016, (math.pi / 2, 0, 0.3 + k * 0.4), length=length)


def ammo_nine(I):
    ammo_box(I, "Blue", "9MM", rounds=3, length=0.06)


def ammo_five(I):
    ammo_box(I, "Yellow", "5.56", can=True, rounds=0)
    box(I, "Steel", (0.012, 0.3, 0.02), (0.3, 0, 0.02), bevel=0.002)
    for k in range(8):
        cartridge(I, "Brass", 0.3, -0.13 + k * 0.037, 0.03, (0, math.pi / 2, 0), length=0.1, r=0.013)


def ammo_seven(I):
    ammo_box(I, "Red", "7.62", rounds=0)
    box(I, "Steel", (0.012, 0.3, 0.02), (0.3, 0.02, 0.02), bevel=0.002)
    for k in range(8):
        cartridge(I, "Brass", 0.3, -0.11 + k * 0.037, 0.03, (0, math.pi / 2, 0), length=0.11, r=0.015)


def medical_supplies(I):
    W, D, H = 1.1, 0.75, 0.7
    for k in range(4):  # side planks
        z = 0.09 + k * 0.165
        box(I, "Wood", (W, D, 0.15), (0, 0, z), bevel=0.012)
    box(I, "Wood", (W + 0.02, D + 0.02, 0.06), (0, 0, H - 0.01), bevel=0.012)
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2):
            box(I, "Steel", (0.06, 0.06, H), (x, y, H / 2), bevel=0.006)
    for y in (-D / 2 - 0.006, D / 2 + 0.006):
        box(I, "Paper", (0.5, 0.008, 0.42), (0, y, 0.34), bevel=0.002)
        box(I, "Red", (0.3, 0.012, 0.09), (-0.05, y, 0.36), bevel=0.002)
        box(I, "Red", (0.09, 0.012, 0.3), (-0.05, y, 0.36), bevel=0.002)
    box(I, "Paper", (0.6, 0.45, 0.008), (0, 0, H + 0.022), bevel=0.002)
    box(I, "Red", (0.3, 0.09, 0.012), (0, 0, H + 0.026), bevel=0.002)
    box(I, "Red", (0.09, 0.3, 0.012), (0, 0, H + 0.026), bevel=0.002)
    text(I, "Red", "MEDICAL", 0.07, (0.15, -D / 2 - 0.012, 0.2))
    for x in (-W / 2 - 0.02, W / 2 + 0.02):
        torus(I, "Canvas", 0.08, 0.016, (x, 0, 0.5), rot=(math.pi / 2, 0, math.pi / 2), segs=(16, 6))


# ------------------------------------------------------------------ gear


def gloves(I):
    for k, (x, y, yaw) in enumerate(((-0.12, 0, 0.3), (0.14, 0.06, -0.5))):
        look = "Leather"
        c, s = math.cos(yaw), math.sin(yaw)

        def P(lx, ly, z):
            return (x + lx * c - ly * s, y + lx * s + ly * c, z)

        blob(I, look, (0.12, 0.16, 0.035), P(0, 0, 0.04), rough=0.02, seed=40 + k, rot=(0, 0, yaw), subdiv=2)
        for f in range(4):
            fx = -0.075 + f * 0.05
            path(I, look, [P(fx, 0.12, 0.04), P(fx * 1.1, 0.22, 0.035), P(fx * 1.15, 0.3 - abs(fx) * 0.5, 0.03)], 0.022)
        path(I, look, [P(0.11, 0.02, 0.04), P(0.17, 0.1, 0.035), P(0.2, 0.17, 0.03)], 0.024)
        cyl(I, "Canvas", 0.1, 0.07, P(0, -0.19, 0.04), rot=(math.pi / 2, 0, yaw), segs=16)
        parts[-1][2].scale = (1.15, 0.45, 1.0)


def boots(I):
    for k, x in enumerate((-0.16, 0.16)):
        box(I, "Rubber", (0.24, 0.6, 0.05), (x, -0.02, 0.025), bevel=0.02)
        blob(I, "Leather", (0.11, 0.25, 0.08), (x, -0.08, 0.09), rough=0.0, seed=50 + k, subdiv=2)
        cyl(I, "Leather", 0.115, 0.38, (x, 0.12, 0.24), segs=20, r2=0.105)
        for o in parts[-1:]:
            o[2].scale = (1.0, 1.15, 1.0)
        cyl(I, "Leather", 0.112, 0.05, (x, 0.12, 0.44), segs=20)
        parts[-1][2].scale = (1.05, 1.2, 1.0)
        for k, z in enumerate((0.12, 0.17, 0.22, 0.27, 0.32, 0.37)):
            yaw = 0.5 if k % 2 else -0.5
            box(I, "Dark", (0.15, 0.012, 0.012), (x, -0.012, z), rot=(0, yaw, 0), bevel=0.003)


def belt_rig(I):
    pts = [(0.34 * math.cos(a), 0.22 * math.sin(a), 0.03) for a in [k / 12 * math.tau for k in range(12)]]
    path(I, "Webbing", pts, 0.035, closed=True)
    box(I, "Steel", (0.09, 0.03, 0.07), (0, -0.22, 0.04), bevel=0.006)
    for k, a in enumerate((2.2, 1.6, 0.9)):
        box(I, "Canvas", (0.14, 0.09, 0.17), (0.34 * math.cos(a), 0.22 * math.sin(a), 0.1), rot=(0, 0, a), bevel=0.02, segments=3)
        box(I, "Canvas", (0.15, 0.1, 0.04), (0.34 * math.cos(a), 0.22 * math.sin(a), 0.19), rot=(0.3, 0, a), bevel=0.012)


def plate_carrier(I):
    box(I, "Canvas", (0.62, 0.78, 0.1), (0, 0, 0.05), bevel=0.04, segments=3)
    box(I, "Canvas", (0.6, 0.76, 0.08), (0.02, 0.02, 0.13), rot=(0, 0, 0.05), bevel=0.035, segments=3)
    for x in (-0.18, 0.0, 0.18):
        box(I, "Webbing", (0.14, 0.1, 0.14), (x, -0.22, 0.24), bevel=0.02, segments=2)
        box(I, "Webbing", (0.15, 0.11, 0.03), (x, -0.22, 0.32), rot=(0.25, 0, 0), bevel=0.01)
    for x in (-0.22, 0.22):
        path(I, "Webbing", [(x, 0.3, 0.18), (x * 1.1, 0.45, 0.12), (x * 0.9, 0.5, 0.04)], 0.03)
    for y in (-0.05, 0.12, 0.29):
        box(I, "Webbing", (0.5, 0.025, 0.006), (0.02, y, 0.172), bevel=0.002)


ITEMS = {
    "Filter": filter_can, "Medkit": medkit, "GunOil": gun_oil, "ArmorKit": armor_kit, "Chemicals": chemicals,
    "Electronics": electronics, "Valuables": valuables, "Scrap": scrap, "Cloth": cloth, "MutantGland": mutant_gland,
    "GloamGland": gloam_gland, "ChitinPlate": chitin_plate, "BoneShard": bone_shard, "HarrowTalon": harrow_talon,
    "Keycard": keycard, "AmmoNine": ammo_nine, "AmmoFive": ammo_five, "AmmoSeven": ammo_seven,
    "MedicalSupplies": medical_supplies, "Gloves": gloves, "Boots": boots, "BeltRig": belt_rig, "PlateCarrier": plate_carrier,
}


def bake_and_join():
    """Applies every modifier, turns curves and text into meshes, and joins each item's look."""
    for o in bpy.context.scene.objects:
        o.select_set(False)
    groups = {}
    for item, look, obj in parts:
        groups.setdefault((item, look), []).append(obj)
    merged = {}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for (item, look), objs in groups.items():
        bm = bmesh.new()
        for obj in objs:
            ev = obj.evaluated_get(depsgraph)
            me = bpy.data.meshes.new_from_object(ev)
            me.transform(obj.matrix_world)
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        merged[(item, look)] = bm
    # the sources go first, so the joined meshes get their names without Blender's ".001"
    for item, look, obj in parts:
        data = obj.data
        bpy.data.objects.remove(obj)
        if data and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            else:
                bpy.data.curves.remove(data)
    out = {}
    for (item, look), bm in merged.items():
        name = f"{item}_{look}"
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        if not me.uv_layers:
            me.uv_layers.new(name="UVMap")
        final = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(final)
        out[(item, look)] = final
    return out


def material(look):
    mat = bpy.data.materials.get(look)
    if mat:
        return mat
    r, g, b, rough, metal = LOOK[look]
    mat = bpy.data.materials.new(look)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    base = (r / 255) ** 2.2, (g / 255) ** 2.2, (b / 255) ** 2.2
    # wear: the colour breaks up a little, darker in the creases
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (base[0] * 0.72, base[1] * 0.72, base[2] * 0.72, 1)
    ramp.color_ramp.elements[1].color = (min(1, base[0] * 1.12), min(1, base[1] * 1.12), min(1, base[2] * 1.12), 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if look in ("GlassBrown", "GlassClear", "Membrane"):
        bsdf.inputs["Alpha"].default_value = 0.75
    if look == "Glow":
        bsdf.inputs["Emission Color"].default_value = (base[0], base[1], base[2], 1)
        bsdf.inputs["Emission Strength"].default_value = 1.5
    return mat


def render_icons(objs):
    scene = bpy.context.scene
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.render.resolution_x = scene.render.resolution_y = 256
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 1.1
    fs = scene.view_layers[0].freestyle_settings
    lineset = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
    if lineset.linestyle is None:
        lineset.linestyle = bpy.data.linestyles.new("Line")
    lineset.linestyle.color = (0.05, 0.045, 0.04)
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("Icon")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.32, 0.3, 0.28, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = world
    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "SUN"))
    key.data.energy = 3.2
    key.data.color = (1.0, 0.94, 0.84)
    key.rotation_euler = (math.radians(50), math.radians(-20), math.radians(-35))
    scene.collection.objects.link(key)
    rim = bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", "SUN"))
    rim.data.energy = 1.4
    rim.data.color = (0.75, 0.85, 1.0)
    rim.rotation_euler = (math.radians(-60), math.radians(10), math.radians(150))
    scene.collection.objects.link(rim)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    scene.collection.objects.link(cam)
    scene.camera = cam
    out_dir = os.path.join(ROOT, "assets", "ui", "icons")
    os.makedirs(out_dir, exist_ok=True)
    items = sorted({item for item, _ in objs})
    view = Vector((0.62, -1.0, 0.78)).normalized()
    for item in items:
        lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for (it, look), o in objs.items():
            show = it == item
            o.hide_render = not show
            if show:
                for v in o.data.vertices:
                    lo = Vector(map(min, lo, v.co))
                    hi = Vector(map(max, hi, v.co))
        centre = (lo + hi) / 2
        radius = (hi - lo).length / 2
        cam.location = centre + view * (radius * 4 + 1)
        cam.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = radius * 2.15
        cam.data.clip_end = radius * 10 + 10
        scene.render.filepath = os.path.join(out_dir, f"{item}.png")
        bpy.ops.render.render(write_still=True)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for name, fn in ITEMS.items():
        fn(name)
    objs = bake_and_join()
    for (item, look), o in objs.items():
        o.data.materials.append(material(look))
    tris = {}
    for (item, look), o in objs.items():
        tris[item] = tris.get(item, 0) + len(o.data.polygons)
    marker = bpy.data.objects.new("Origin_Marker", bpy.data.meshes.new("Origin_Marker"))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=0.2)
    bm.to_mesh(marker.data)
    bm.free()
    bpy.context.scene.collection.objects.link(marker)
    out = os.path.join(ROOT, "assets", "export", "Pickups_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Pickups_Kit.blend"))
    if ICONS:
        marker.hide_render = True
        render_icons(objs)
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
