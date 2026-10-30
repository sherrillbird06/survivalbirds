"""Builds the district dressing kit (brief section 8, M9c): street props and overgrowth.

    blender -b --factory-startup --python assets/blender/scripts/build_props.py -- .

Every prop is modelled around the origin (bottom centre, front towards -Y, which the FBX
export turns into Roblox -Z) at the size of the greybox piece it dresses. Each prop is split
into one mesh per Roblox material ("<Prop>_<Part>", e.g. CarSedan_Glass), because a MeshPart
carries one material; Config/Props maps each part to its material and colour. Meshes are
box-projected at UV_STUDS studs per tile so Roblox materials tile evenly. A tiny Origin_Marker
cube at the origin lets the Studio post-process recover every prop's pivot after import.

Outputs assets/export/Props_Kit.fbx, previews in assets/blender/previews/, and
assets/blender/Props_Kit.blend.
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
NAME = "Props_Kit"
UV_STUDS = 6.0

rng = random.Random(9)
pieces = {}  # "<Prop>_<Part>" -> list of meshes, joined at the end
SMOOTH = set()

# viewport colours for the previews only (Roblox colours live in Config/Props)
PREVIEW = {
    "Body": (0.42, 0.16, 0.12), "Glass": (0.12, 0.18, 0.2), "Dark": (0.06, 0.06, 0.07),
    "Doors": (0.85, 0.85, 0.82), "LightBar": (0.7, 0.08, 0.08), "Concrete": (0.48, 0.48, 0.45),
    "Bags": (0.34, 0.35, 0.22), "Trim": (0.2, 0.21, 0.22), "Trunk": (0.3, 0.22, 0.16),
    "Leaves": (0.2, 0.32, 0.14), "Brick": (0.45, 0.22, 0.16), "Rods": (0.4, 0.2, 0.12),
    "Grass": (0.36, 0.42, 0.18), "Vines": (0.16, 0.28, 0.12), "Caps": (0.66, 0.6, 0.48),
    "Pods": (0.3, 0.75, 0.62), "Pole": (0.25, 0.27, 0.28), "Lamp": (0.75, 0.72, 0.6),
    "Marker": (1, 0, 1),
}


def matrix(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


def commit(key, bm, transform, smooth=False):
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


def cyl(key, r1, r2, depth, loc, rot=(0, 0, 0), segments=12, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    commit(key, bm, matrix(loc, rot), smooth)


def segment(key, a, b, r1, r2=None, segments=8):
    a, b = Vector(a), Vector(b)
    direction = b - a
    rotation = direction.to_track_quat("Z", "Y").to_euler()
    cyl(key, r1, r2 if r2 is not None else r1, direction.length, (a + b) / 2, tuple(rotation), segments, smooth=True)


def blob(key, radius, loc, scale=(1, 1, 1), subdivisions=2, jitter=0.15, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    seed = Vector((rng.random(), rng.random(), rng.random())) * 50
    for v in bm.verts:
        v.co *= 1 + jitter * noise.noise(v.co * 1.7 + seed)
    commit(key, bm, matrix(loc, rot, scale), smooth=True)


def prism(key, profile, length, loc=(0, 0, 0)):
    """Extrudes a (y, z) profile along X, centred on the origin."""
    bm = bmesh.new()
    ring = [bm.verts.new((-length / 2, y, z)) for y, z in profile]
    face = bm.faces.new(ring)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(length, 0, 0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    commit(key, bm, matrix(loc))


def card(key, corners, both=True):
    """A flat quad or triangle (leaf, grass blade); back faces too, since Roblox culls them."""
    bm = bmesh.new()
    verts = [bm.verts.new(c) for c in corners]
    bm.faces.new(verts)
    if both:
        back = [bm.verts.new(c) for c in reversed(corners)]
        bm.faces.new(back)
    commit(key, bm, Matrix.Identity(4), smooth=True)


# --- props ----------------------------------------------------------------------------------


def car(prop, wagon=False, police=False):
    body, glass, dark = f"{prop}_Body", f"{prop}_Glass", f"{prop}_Dark"
    box(body, (6.3, 12.4, 1.6), (0, 0, 1.55), bevel=0.28)
    box(body, (6.0, 3.6, 0.5), (0, -4.3, 2.4), rot=(-0.07, 0, 0.02), bevel=0.12)  # crumpled hood
    roof_len = 7.6 if wagon else 5.2
    roof_y = 1.5 if wagon else 0.4
    if not wagon:
        box(body, (6.0, 2.3, 0.45), (0, 5.0, 2.45), bevel=0.1)
    box(body, (5.5, roof_len, 0.32), (0, roof_y, 4.28), bevel=0.1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(body, (0.3, 0.35, 1.85), (2.6 * sx, roof_y + sy * (roof_len / 2 - 0.25), 3.3))
    box(glass, (5.3, roof_len - 0.2, 1.8), (0, roof_y, 3.3))
    for sy in (-1, 1):
        box(dark, (6.5, 0.5, 0.65), (0, 6.3 * sy, 1.15), bevel=0.12)  # bumpers
    for sx in (-1, 1):
        box(dark, (1.1, 0.12, 0.4), (2.2 * sx, -6.58, 1.85))  # dead headlights
    for sx, sy, sink in ((-1, -1, 0), (1, -1, 0), (-1, 1, 0), (1, 1, 0.35)):  # one flat tyre
        cyl(dark, 0.95, 0.95, 0.8, (2.85 * sx, 3.9 * sy, 0.95 - sink), rot=(0, math.pi / 2, 0), segments=14)
    if police:
        for sx in (-1, 1):
            box(f"{prop}_Doors", (0.1, 4.8, 1.25), (3.18 * sx, 0.2, 1.75))
        box(f"{prop}_LightBar", (4.0, 0.8, 0.35), (0, roof_y - 0.4, 4.6), bevel=0.08)


def barrier():
    profile = [(-0.9, 0), (0.9, 0), (0.9, 0.3), (0.45, 0.9), (0.3, 4.0), (-0.3, 4.0), (-0.45, 0.9), (-0.9, 0.3)]
    prism("Barrier_Concrete", profile, 10.0)


def sandbags():
    for layer in range(5):
        count = 6 if layer < 4 else 5
        offset = 0.0 if layer % 2 == 0 else 0.35
        for i in range(count):
            for row in (-0.55, 0.55):
                x = (i - (count - 1) / 2) * 1.45 + offset * (1 if row > 0 else -1)
                blob(
                    "Sandbags_Bags", 1.0, (x, row, 0.38 + 0.74 * layer), scale=(0.76, 0.56, 0.42),
                    jitter=0.08, rot=(0, rng.uniform(-0.06, 0.06), rng.uniform(-0.1, 0.1)),
                )


def container():
    body = trim = "Container_Body"  # one tinted mesh: real containers are painted frame and all
    for sx in (-1, 1):
        box(body, (0.15, 19.4, 8.0), (3.85 * sx, 0, 4.25))
        for i in range(32):
            box(body, (0.2, 0.3, 7.7), (3.95 * sx, -9.3 + i * 0.6, 4.25))
    box(body, (7.7, 19.4, 0.15), (0, 0, 8.35))
    box(body, (7.7, 0.15, 8.0), (0, -9.85, 4.25))
    for i in range(12):
        box(body, (0.3, 0.2, 7.7), (-3.3 + i * 0.6, -9.95, 4.25))
    for sx in (-1, 1):
        box(body, (3.8, 0.15, 7.9), (1.93 * sx, 9.88, 4.25))
        for i in range(6):
            box(body, (0.3, 0.2, 7.6), (1.93 * sx - 1.5 + i * 0.6, 9.98, 4.25))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(trim, (0.5, 0.5, 8.5), (3.75 * sx, 9.75 * sy, 4.25))
        box(trim, (0.4, 20.0, 0.4), (3.8 * sx, 0, 8.3))
        box(trim, (0.4, 20.0, 0.4), (3.8 * sx, 0, 0.2))
    for sy in (-1, 1):
        box(trim, (8.0, 0.5, 0.4), (0, 9.75 * sy, 8.3))
        box(trim, (8.0, 0.5, 0.4), (0, 9.75 * sy, 0.2))
    for x in (-3.0, -0.8, 0.8, 3.0):
        cyl(trim, 0.08, 0.08, 7.6, (x, 10.12, 4.25), segments=6)


def tree_oak():
    cyl("TreeOak_Trunk", 1.3, 0.85, 1.2, (0, 0, 0.6), segments=10)
    cyl("TreeOak_Trunk", 0.85, 0.45, 13.0, (0, 0, 7.1), segments=10, smooth=True)
    for i in range(5):
        angle = i * 2 * math.pi / 5 + rng.uniform(-0.3, 0.3)
        start = Vector((0, 0, rng.uniform(8.5, 11.5)))
        end = start + Vector((math.cos(angle) * 4.2, math.sin(angle) * 4.2, rng.uniform(2.5, 4)))
        segment("TreeOak_Trunk", start, end, 0.32, 0.14)
    for _ in range(9):
        angle = rng.uniform(0, 2 * math.pi)
        spread = rng.uniform(1.2, 4.2)
        loc = (math.cos(angle) * spread, math.sin(angle) * spread, rng.uniform(13.5, 17.5))
        blob("TreeOak_Leaves", rng.uniform(2.6, 3.8), loc, scale=(1, 1, 0.8), jitter=0.25)


def tree_pine():
    cyl("TreePine_Trunk", 0.75, 0.2, 21.0, (0, 0, 10.5), segments=8, smooth=True)
    for i in range(6):
        z = 5.5 + i * 3.0
        radius = 4.6 - i * 0.62
        cyl("TreePine_Leaves", radius, 0.15, 4.6, (0, 0, z + 1.6), rot=(rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0, 1)), segments=9, smooth=True)


def tree_dead():
    cyl("TreeDead_Trunk", 0.8, 0.25, 15.0, (0, 0, 7.5), segments=8, smooth=True)
    for i in range(6):
        angle = i * 2 * math.pi / 6 + rng.uniform(-0.4, 0.4)
        start = Vector((0, 0, rng.uniform(6, 12.5)))
        mid = start + Vector((math.cos(angle) * 2.6, math.sin(angle) * 2.6, rng.uniform(1.0, 2.2)))
        end = mid + Vector((math.cos(angle + 0.5) * 1.8, math.sin(angle + 0.5) * 1.8, rng.uniform(0.8, 1.8)))
        segment("TreeDead_Trunk", start, mid, 0.26, 0.14)
        segment("TreeDead_Trunk", mid, end, 0.14, 0.05)


def crate():
    box("Crate_Body", (3.8, 2.8, 2.8), (0, 0, 1.4), bevel=0.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("Crate_Body", (0.3, 0.3, 3.0), (1.85 * sx, 1.35 * sy, 1.5))
    for x in (-1.2, 1.2):
        box("Crate_Trim", (0.25, 3.0, 3.0), (x, 0, 1.5))


def barrel():
    cyl("Barrel_Body", 1.1, 1.1, 3.0, (0, 0, 1.5), segments=16, smooth=True)
    for z in (0.95, 2.05):
        cyl("Barrel_Body", 1.16, 1.16, 0.14, (0, 0, z), segments=16)
    cyl("Barrel_Body", 1.15, 1.15, 0.12, (0, 0, 2.95), segments=16)


def dumpster():
    box("Dumpster_Body", (5.8, 3.2, 3.4), (0, 0, 1.95), bevel=0.1)
    box("Dumpster_Body", (2.9, 3.5, 0.15), (-1.45, -0.1, 3.72), rot=(0.05, 0, 0))
    box("Dumpster_Body", (2.9, 0.15, 3.3), (1.45, 1.75, 5.25), rot=(-0.12, 0, 0))  # lid thrown open
    for sx in (-1, 1):
        box("Dumpster_Trim", (0.25, 2.6, 0.5), (3.0 * sx, 0, 3.0))
        for sy in (-1, 1):
            cyl("Dumpster_Trim", 0.3, 0.3, 0.25, (2.4 * sx, 1.2 * sy, 0.3), rot=(0, math.pi / 2, 0), segments=10)


def street_lamp():
    box("StreetLamp_Pole", (0.9, 0.9, 1.0), (0, 0, 0.5), bevel=0.08)
    cyl("StreetLamp_Pole", 0.32, 0.2, 16.0, (0, 0, 8.5), segments=10, smooth=True)
    segment("StreetLamp_Pole", (0, 0, 15.6), (0, -2.0, 16.6), 0.15)
    segment("StreetLamp_Pole", (0, -2.0, 16.6), (0, -3.6, 16.7), 0.15)
    box("StreetLamp_Pole", (0.9, 1.7, 0.35), (0, -4.0, 16.55), bevel=0.08)  # dead lamp head


def rubble():
    for _ in range(26):
        r = 3.8 * math.sqrt(rng.random())
        angle = rng.uniform(0, 2 * math.pi)
        height = 1.7 * (1 - r / 3.8) ** 1.4
        size = (rng.uniform(0.6, 2.2), rng.uniform(0.6, 1.8), rng.uniform(0.3, 1.0))
        key = "Rubble_Brick" if rng.random() < 0.3 else "Rubble_Concrete"
        loc = (math.cos(angle) * r, math.sin(angle) * r, height + size[2] * 0.25)
        box(key, size, loc, rot=(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, math.pi)), bevel=0.05)


def rebar():
    box("Rebar_Concrete", (3.4, 2.2, 1.2), (0, 0, 0.5), rot=(0.12, -0.08, 0.2), bevel=0.06)
    box("Rebar_Concrete", (2.0, 1.6, 0.9), (1.4, 0.6, 0.35), rot=(-0.2, 0.15, -0.4), bevel=0.06)
    for _ in range(7):
        base = Vector((rng.uniform(-1.3, 1.3), rng.uniform(-0.8, 0.8), 0.9))
        lean = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 1)).normalized()
        mid = base + lean * rng.uniform(1.5, 2.6)
        bend = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 0.6))).normalized()
        end = mid + bend * rng.uniform(0.8, 1.6)
        segment("Rebar_Rods", base, mid, 0.07)
        segment("Rebar_Rods", mid, end, 0.07)


def bush():
    for _ in range(6):
        angle = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.2, 1.0)
        blob("Bush_Leaves", rng.uniform(0.8, 1.25), (math.cos(angle) * r, math.sin(angle) * r, rng.uniform(0.6, 1.3)), scale=(1, 1, 0.85), jitter=0.3)


def grass():
    for _ in range(34):
        angle = rng.uniform(0, 2 * math.pi)
        r = 0.9 * math.sqrt(rng.random())
        base = Vector((math.cos(angle) * r, math.sin(angle) * r, 0))
        out = Vector((math.cos(angle), math.sin(angle), 0))
        side = Vector((-out.y, out.x, 0)) * 0.07
        height = rng.uniform(0.6, 1.4)
        tip = base + out * rng.uniform(0.2, 0.55) + Vector((0, 0, height))
        card("Grass_Grass", [base - side, base + side, tip])


def vines():
    """Hangs from its origin (top centre of a wall face) down and out along -Y."""
    for i in range(6):
        x = -2.6 + i * 1.04 + rng.uniform(-0.25, 0.25)
        length = rng.uniform(6, 12)
        steps = int(length / 0.5)
        points = []
        for s in range(steps + 1):
            z = -s * 0.5
            points.append(Vector((x + 0.35 * math.sin(s * 0.7 + i), -0.1, z)))
        for a, b in zip(points, points[1:]):
            segment("Vines_Vines", a, b, 0.05, 0.05, segments=5)
        for s, p in enumerate(points):
            if s % 1 == 0:
                side = 1 if s % 2 else -1
                size = rng.uniform(0.3, 0.55)
                c = p + Vector((side * size * 0.6, -0.12, rng.uniform(-0.1, 0.1)))
                card(
                    "Vines_Vines",
                    [c + Vector((-size * 0.5, 0, 0)), c + Vector((0, -0.12, -size * 0.6)),
                     c + Vector((size * 0.5, 0, 0)), c + Vector((0, -0.05, size * 0.6))],
                )


def fungus():
    for _ in range(5):
        angle = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.3, 1.1)
        h = rng.uniform(0.5, 1.6)
        base = Vector((math.cos(angle) * r, math.sin(angle) * r, 0))
        segment("Fungus_Caps", base, base + Vector((0, 0, h)), 0.12, 0.09)
        blob("Fungus_Caps", rng.uniform(0.45, 0.8), base + Vector((0, 0, h)), scale=(1, 1, 0.35), jitter=0.12)
    for _ in range(9):
        angle = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.0, 1.3)
        blob("Fungus_Pods", rng.uniform(0.18, 0.42), (math.cos(angle) * r, math.sin(angle) * r, rng.uniform(0.1, 0.35)), jitter=0.1)


PROPS = [
    ("CarSedan", lambda: car("CarSedan")),
    ("CarWagon", lambda: car("CarWagon", wagon=True)),
    ("CarPolice", lambda: car("CarPolice", police=True)),
    ("Barrier", barrier),
    ("Sandbags", sandbags),
    ("Container", container),
    ("TreeOak", tree_oak),
    ("TreePine", tree_pine),
    ("TreeDead", tree_dead),
    ("Crate", crate),
    ("Barrel", barrel),
    ("Dumpster", dumpster),
    ("StreetLamp", street_lamp),
    ("Rubble", rubble),
    ("Rebar", rebar),
    ("Bush", bush),
    ("Grass", grass),
    ("Vines", vines),
    ("Fungus", fungus),
]


# --- assembly -------------------------------------------------------------------------------


def box_uvs(bm):
    layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        axis = max(range(3), key=lambda k: abs(n[k]))
        for loop in face.loops:
            co = loop.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][axis]
            loop[layer].uv = (u / UV_STUDS, v / UV_STUDS)


def finish(key):
    bm = bmesh.new()
    for mesh in pieces[key]:
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    # no normal recalculation here: primitives already face outwards, and it would
    # turn both sides of a two-sided card (leaves, grass blades) the same way
    for face in bm.faces:
        face.smooth = key in SMOOTH
    box_uvs(bm)
    mesh = bpy.data.meshes.new(key)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(key, mesh)
    bpy.context.collection.objects.link(obj)
    part = key.split("_", 1)[1]
    material = bpy.data.materials.get(part) or bpy.data.materials.new(part)
    material.diffuse_color = (*PREVIEW.get(part, (0.5, 0.5, 0.5)), 1)
    mesh.materials.append(material)
    return obj


def render_previews(objects_by_prop):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    world = bpy.data.worlds.new("Preview")
    world.color = (0.12, 0.13, 0.14)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 35
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    # the whole kit laid out on a grid, then put back on the origin for export
    columns, spacing = 7, 24
    for index, (prop, objects) in enumerate(objects_by_prop.items()):
        for obj in objects:
            obj.location = ((index % columns) * spacing, (index // columns) * spacing, 0)
    centre = Vector(((columns - 1) * spacing / 2, spacing, 0))
    for name, offset in (("Overview", Vector((-40, -150, 95))), ("Low", Vector((-25, -120, 30)))):
        cam.location = centre + offset
        cam.rotation_euler = (centre + Vector((0, 0, 4)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{NAME}_{name}.png")
        bpy.ops.render.render(write_still=True)
    for objects in objects_by_prop.values():
        for obj in objects:
            obj.location = (0, 0, 0)
    bpy.data.objects.remove(cam)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for _, build in PROPS:
        build()
    box("Origin_Marker", (0.2, 0.2, 0.2), (0, 0, 0))

    objects_by_prop, report = {}, {}
    for key in sorted(pieces):
        obj = finish(key)
        prop = key.split("_", 1)[0]
        objects_by_prop.setdefault(prop, []).append(obj)
        report[prop] = report.get(prop, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    marker = objects_by_prop.pop("Origin")

    render_previews(objects_by_prop)

    os.makedirs(EXPORT_DIR, exist_ok=True)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{NAME}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", path_mode="AUTO",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("BUILD_RESULT", {"meshes": len(pieces), "triangles": report, "marker": marker[0].name})


main()
