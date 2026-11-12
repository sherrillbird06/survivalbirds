"""Flora kit: grass, weeds, bushes, reeds and saplings as real geometry.

    blender -b --factory-startup --python assets/blender/scripts/build_flora.py -- .

No alpha cards. Every blade is a tapered strip that bends as it rises, every leaf a cupped,
drooping blade with a midrib, every stalk a tube. Seen from any side a plant has volume, so
nothing reads as a sticker. Built with build_benchmark.py's helpers, exported as
assets/export/Flora_Kit.fbx (meshes <Asset>_<Mat>, each asset at the origin), previews in
assets/blender/previews/flora/. scripts/studio/import_flora.luau turns it into
ReplicatedStorage.Assets.Flora; MapService places it and SoundController/LifeController fly
the crows.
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

NAME = "Flora_Kit"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "flora")
Z = Vector((0, 0, 1))
rng = random.Random(4242)


def both(group, mat, pts, uvs):
    """A thin face; rendered from both sides by MeshPart.DoubleSided (import_flora.luau)."""
    B.add(group, mat, [tuple(p) for p in pts], uvs)


def blade(group, mat, base, heading, lean, length, width, curl=0.35, segs=5, twist=0.0):
    """A grass blade: tapers to a point, leans out and bends further as it rises."""
    base = Vector(base)
    out = Vector((math.cos(heading), math.sin(heading), 0))
    side = Vector((-out.y, out.x, 0))
    angle = lean
    p = base
    prev_l = prev_r = None
    prev_v = 0.0
    for k in range(segs + 1):
        t = k / segs
        half = width * (1 - t) ** 0.85 / 2 + 0.004
        s = side * math.cos(twist * t) + Z.cross(side) * math.sin(twist * t) * 0.3
        left, right = p - s * half, p + s * half
        if prev_l is not None:
            both(group, mat, [prev_l, prev_r, right, left], [(0, prev_v), (1, prev_v), (1, t), (0, t)])
        prev_l, prev_r, prev_v = left, right, t
        step = length / segs
        p = p + (out * math.sin(angle) + Z * math.cos(angle)) * step
        angle += curl / segs * (1 + t)


def leaf(group, mat, base, direction, length, width, cup=0.25, droop=0.4, segs=5, roll=0.0):
    """A leaf: an outline swelling from the stalk and narrowing to the tip, cupped along its midrib
    and drooping toward the tip. UV U runs across it, V from stalk to tip, matching Leaf_Color."""
    base = Vector(base)
    d = Vector(direction).normalized()
    side = d.cross(Z)
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    side = Matrix.Rotation(roll, 3, d) @ side
    up = side.cross(d).normalized()
    mid = []
    for k in range(segs + 1):
        t = k / segs
        # droop: the midrib bends down along its length
        p = base + d * (length * t) - Z * (droop * length * t * t)
        w = width * math.sin(math.pi * min(1.0, t ** 0.75 * 1.02)) / 2
        mid.append((p, w, t))
    for k in range(segs):
        (p0, w0, t0), (p1, w1, t1) = mid[k], mid[k + 1]
        l0 = p0 - side * w0 + up * cup * w0
        r0 = p0 + side * w0 + up * cup * w0
        l1 = p1 - side * w1 + up * cup * w1
        r1 = p1 + side * w1 + up * cup * w1
        u0l, u0r = 0.5 - (w0 / width), 0.5 + (w0 / width)
        u1l, u1r = 0.5 - (w1 / width), 0.5 + (w1 / width)
        both(group, mat, [l0, p0, p1, l1], [(u0l, t0), (0.5, t0), (0.5, t1), (u1l, t1)])
        both(group, mat, [p0, r0, r1, p1], [(0.5, t0), (u0r, t0), (u1r, t1), (0.5, t1)])


def stalk(group, mat, base, heading, lean, length, radius, curl=0.3, segs=4, sides=4):
    """A bending stem; returns its points, so leaves and heads can hang off it."""
    out = Vector((math.cos(heading), math.sin(heading), 0))
    angle = lean
    p = Vector(base)
    pts = [p]
    for k in range(segs):
        step = length / segs
        q = p + (out * math.sin(angle) + Z * math.cos(angle)) * step
        t = k / segs
        B.tube(group, mat, p, q, radius * (1 - 0.5 * t), radius * (1 - 0.5 * (t + 1 / segs)), sides, smooth=True)
        pts.append(q)
        p = q
        angle += curl / segs
    return pts


# --- grass --------------------------------------------------------------------------------------------


def tussock(asset, blades, height, spread, width, dry=False):
    for _ in range(blades):
        a = rng.uniform(0, math.tau)
        r = rng.random() ** 0.6 * spread
        base = (math.cos(a) * r, math.sin(a) * r, -0.05)
        blade(asset, "BladeDry" if dry and rng.random() < 0.45 else "Blade", base, a + rng.uniform(-0.4, 0.4),
              rng.uniform(0.05, 0.38) + r / spread * 0.25, rng.uniform(height * 0.55, height), rng.uniform(width * 0.7, width),
              curl=rng.uniform(0.2, 0.9), twist=rng.uniform(-0.6, 0.6))


def grasses():
    tussock("Tuft", 26, 1.6, 0.55, 0.16)
    tussock("Tussock", 48, 3.0, 0.9, 0.2)
    tussock("TussockDry", 52, 3.4, 1.0, 0.2, dry=True)
    # a ragged meadow patch, wider and thinner
    tussock("Meadow", 70, 2.6, 2.6, 0.15, dry=True)


# --- weeds --------------------------------------------------------------------------------------------


def foxtail():
    g = "Foxtail"
    tussock(g, 18, 1.8, 0.5, 0.16)
    for _ in range(11):
        a = rng.uniform(0, math.tau)
        pts = stalk(g, "Stem", (math.cos(a) * 0.3, math.sin(a) * 0.3, 0), a, rng.uniform(0.05, 0.3), rng.uniform(3.4, 4.6), 0.035,
                    curl=rng.uniform(0.3, 0.8), segs=4, sides=3)
        top = pts[-1]
        d = (pts[-1] - pts[-2]).normalized()
        # the seed head: a bristly spike nodding over
        head = top + d * 0.05
        for k in range(7):
            t = k / 6
            c = head + d * (t * 0.9) - Z * (t * t * 0.35)
            B.block(g, "Seed", tuple(c), (0.13 * (1 - t * 0.5), 0.13 * (1 - t * 0.5), 0.2), rng.uniform(0, 3))


def thistle():
    g = "Thistle"
    pts = stalk(g, "Stem", (0, 0, 0), 0, 0.04, 3.6, 0.08, curl=0.1, segs=5, sides=5)
    # spiny leaves in a rosette and up the stem: lobed by alternating width
    for k in range(7):
        a = k * math.tau / 7 + rng.uniform(-0.2, 0.2)
        spiny_leaf(g, (0, 0, 0.05), Vector((math.cos(a), math.sin(a), 0.25)), rng.uniform(1.5, 2.0), 0.55)
    for k in range(1, 5):
        p = pts[k]
        a = k * 2.4
        spiny_leaf(g, tuple(p), Vector((math.cos(a), math.sin(a), 0.4)), rng.uniform(0.8, 1.1), 0.35)
    # flower heads: a green bulb with a purple brush on top
    for k in range(4):
        a = k * math.tau / 4 + 0.6
        h0 = pts[-1] if k == 0 else pts[3]
        top = Vector(h0) + Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.6)) * (0 if k == 0 else 1)
        if k:
            B.tube(g, "Stem", h0, top, 0.04, 0.03, 4)
        for z0, z1, r0, r1 in ((0.0, 0.1, 0.08, 0.19), (0.1, 0.24, 0.19, 0.23), (0.24, 0.36, 0.23, 0.18), (0.36, 0.44, 0.18, 0.1)):
            B.tube(g, "Bulb", top + Z * z0, top + Z * z1, r0, r1, 10)
        for j in range(12):
            b = j * math.tau / 12
            tip = top + Z * 0.75 + Vector((math.cos(b) * 0.16, math.sin(b) * 0.16, 0))
            B.tube(g, "Bloom", top + Z * 0.38, tip, 0.04, 0.015, 3)


def spiny_leaf(g, base, direction, length, width):
    """A thistle leaf: deeply lobed, each lobe ending in a spine."""
    base = Vector(base)
    d = Vector(direction).normalized()
    side = d.cross(Z).normalized()
    lobes = 5
    for k in range(lobes):
        t0, t1 = k / lobes, (k + 1) / lobes
        p0 = base + d * length * t0 - Z * 0.2 * t0 * t0
        p1 = base + d * length * t1 - Z * 0.2 * t1 * t1
        w = width * math.sin(math.pi * (t0 + t1) / 2) * 0.5
        for s in (1, -1):
            tip = (p0 + p1) / 2 + side * s * w * 1.6 + Z * 0.05
            both(g, "Leaf", [p0, p1, tip], [(0.5, t0), (0.5, t1), (0.5 + s * 0.45, (t0 + t1) / 2)])
            B.tube(g, "Spine", tip, tip + side * s * 0.12, 0.012, 0.004, 3, smooth=False)
        B.tube(g, "Stem", p0, p1, 0.03, 0.025, 3)


def dock():
    """Broad dock leaves in a rosette, and a rusty seed spike."""
    g = "Dock"
    for k in range(9):
        a = k * math.tau / 9 + rng.uniform(-0.2, 0.2)
        leaf(g, "Leaf", (0, 0, 0.05), (math.cos(a), math.sin(a), rng.uniform(0.25, 0.6)), rng.uniform(1.8, 2.6), rng.uniform(0.7, 1.0),
             cup=0.3, droop=0.35, segs=6, roll=rng.uniform(-0.3, 0.3))
    pts = stalk(g, "StemRed", (0, 0, 0), 0.4, 0.05, 3.2, 0.06, curl=0.1, segs=5, sides=4)
    for k in range(2, 6):
        p = pts[k]
        for j in range(5):
            a = rng.uniform(0, math.tau)
            B.block(g, "SeedRust", tuple(p + Vector((math.cos(a) * 0.1, math.sin(a) * 0.1, rng.uniform(-0.2, 0.2)))), (0.09, 0.09, 0.1), a)


def parsley():
    """Cow parsley: tall hollow stems topped with flat white umbels."""
    g = "Parsley"
    for _ in range(6):
        a = rng.uniform(0, math.tau)
        pts = stalk(g, "Stem", (math.cos(a) * 0.4, math.sin(a) * 0.4, 0), a, rng.uniform(0.05, 0.25), rng.uniform(3.6, 5.0), 0.05,
                    curl=0.2, segs=4, sides=4)
        top = pts[-1]
        for j in range(9):
            b = j * math.tau / 9
            r = 0.55
            p = top + Vector((math.cos(b) * r, math.sin(b) * r, 0.2))
            B.tube(g, "Stem", top, p, 0.02, 0.015, 3)
            for i in range(4):
                c = p + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0.04))
                B.block(g, "BloomWhite", tuple(c), (0.1, 0.1, 0.05), rng.uniform(0, 3))
        for k in range(1, 3):
            leaf(g, "Leaf", tuple(pts[k]), (math.cos(a + k), math.sin(a + k), 0.3), 1.0, 0.6, cup=0.2, droop=0.3, segs=4)


def nettle():
    g = "Nettle"
    for _ in range(8):
        a = rng.uniform(0, math.tau)
        pts = stalk(g, "Stem", (math.cos(a) * 0.5, math.sin(a) * 0.5, 0), a, rng.uniform(0.02, 0.2), rng.uniform(2.4, 3.6), 0.04,
                    curl=0.15, segs=5, sides=4)
        for k in range(1, 6):
            p = pts[k]
            for s in (1, -1):
                b = a + s * math.pi / 2 + k * math.pi / 2
                size = 0.9 - k * 0.11
                leaf(g, "Leaf", tuple(p), (math.cos(b), math.sin(b), -0.1), size, size * 0.62, cup=0.15, droop=0.25, segs=4)


def reeds():
    g = "Reeds"
    for _ in range(26):
        a = rng.uniform(0, math.tau)
        r = rng.random() ** 0.5 * 1.2
        blade(g, "Blade", (math.cos(a) * r, math.sin(a) * r, -0.1), a, rng.uniform(0.02, 0.18), rng.uniform(4.5, 7.0), 0.22, curl=0.25, segs=6)
    for _ in range(7):
        a = rng.uniform(0, math.tau)
        pts = stalk(g, "StemRed", (math.cos(a) * 0.6, math.sin(a) * 0.6, 0), a, rng.uniform(0.02, 0.1), rng.uniform(5.5, 7.5), 0.04, curl=0.06, segs=4, sides=4)
        top = pts[-1]
        d = (pts[-1] - pts[-2]).normalized()
        B.tube(g, "Cattail", top - d * 1.2, top - d * 0.1, 0.17, 0.17, 8)
        B.cap(g, "Cattail", top - d * 0.1, d, 0.17, 8)
        B.cap(g, "Cattail", top - d * 1.2, -d, 0.17, 8)
        B.tube(g, "StemRed", top - d * 0.1, top + d * 0.5, 0.02, 0.01, 3)


# --- bushes and saplings --------------------------------------------------------------------------------


def branch_tree(g, base, direction, length, radius, depth, leaves, leaf_size, wood="Twig"):
    """A woody branch that forks; leaves on the twigs and, fewer, on the branches inside."""
    base, d = Vector(base), Vector(direction).normalized()
    end = base + d * length
    B.tube(g, wood, base, end, radius, radius * 0.7, 5)
    if depth < 2:
        for _ in range(leaves if depth == 0 else leaves // 2):
            t = rng.uniform(0.2, 1.0)
            p = base.lerp(end, t)
            out = (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.9)))).normalized()
            leaf(g, "Leaf" if rng.random() < 0.7 else "LeafDark", tuple(p), tuple(out), leaf_size * rng.uniform(0.75, 1.2),
                 leaf_size * rng.uniform(0.42, 0.55), cup=0.3, droop=0.35, segs=3, roll=rng.uniform(-0.8, 0.8))
    if depth == 0:
        return
    for _ in range(2 if depth > 1 else 3):
        nd = (d + Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(-0.1, 0.6)))).normalized()
        branch_tree(g, end, nd, length * rng.uniform(0.55, 0.75), radius * 0.6, depth - 1, leaves, leaf_size, wood)


def bush(g, stems, height, leaves, leaf_size):
    """Stems splay from the root and fork twice; leaves cover them down to the ground."""
    for _ in range(stems):
        a = rng.uniform(0, math.tau)
        splay = rng.uniform(0.6, 1.3)
        d = Vector((math.cos(a) * splay, math.sin(a) * splay, 1))
        branch_tree(g, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0), d, height * rng.uniform(0.32, 0.45), 0.09, 2, leaves, leaf_size)
    # a skirt of low leaves round the foot, so it doesn't stand on bare sticks
    for _ in range(stems * 6):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.3, height * 0.32)
        out = (math.cos(a), math.sin(a), rng.uniform(0.1, 0.6))
        leaf(g, "LeafDark", (math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, rng.uniform(0.1, height * 0.25)), out,
             leaf_size * rng.uniform(0.8, 1.2), leaf_size * 0.5, cup=0.3, droop=0.4, segs=3, roll=rng.uniform(-0.8, 0.8))


def bushes():
    bush("BushA", 10, 4.6, 9, 1.0)
    bush("BushB", 12, 7.2, 8, 1.1)
    bush("BushLow", 9, 2.8, 8, 0.8)
    # a sapling: one thin trunk, a few branches, leaves at the ends
    g = "Sapling"
    trunk_top = Vector((0.2, 0.1, 6.5))
    B.tube(g, "Bark", (0, 0, -0.2), trunk_top, 0.22, 0.1, 7)
    for k in range(5):
        a = k * 1.3
        start = Vector((0, 0, 0)).lerp(trunk_top, 0.45 + k * 0.11)
        d = Vector((math.cos(a), math.sin(a), 0.9))
        branch_tree(g, start, d, rng.uniform(2.2, 3.2), 0.07, 2, 6, 1.0)


# --- the crow ---------------------------------------------------------------------------------------------


def crow():
    """A crow at rest, wings as separate meshes so LifeController can flap them. About 1.6 studs
    long: its forward is -Y in Blender (+Z... -Z in Roblox), wings hinge at the shoulders."""
    g = "Crow"

    def ellipsoid(mat, c, r, segs=(10, 7)):
        c = Vector(c)
        nu, nv = segs
        rows = []
        for j in range(nv + 1):
            th = -math.pi / 2 + math.pi * j / nv
            rows.append([c + Vector((r[0] * math.cos(th) * math.cos(math.tau * i / nu), r[1] * math.cos(th) * math.sin(math.tau * i / nu), r[2] * math.sin(th))) for i in range(nu)])
        for j in range(nv):
            for i in range(nu):
                q = [rows[j][i], rows[j][(i + 1) % nu], rows[j + 1][(i + 1) % nu], rows[j + 1][i]]
                B.add(g, mat, [tuple(p) for p in q], [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)])
        B.meshes[(g, mat)]["smooth"] = True

    ellipsoid("Feather", (0, 0, 0.55), (0.32, 0.62, 0.3))
    ellipsoid("Feather", (0, -0.62, 0.78), (0.2, 0.22, 0.2))
    B.tube(g, "Beak", (0, -0.78, 0.76), (0, -1.12, 0.72), 0.08, 0.01, 6)
    # tail fan
    both(g, "Feather", [Vector((-0.08, 0.5, 0.55)), Vector((0.08, 0.5, 0.55)), Vector((0.2, 1.15, 0.45)), Vector((-0.2, 1.15, 0.45))],
         [(0, 0), (1, 0), (1, 1), (0, 1)])
    for side, name in ((1, "WingR"), (-1, "WingL")):
        # a folded wing lying along the body; LifeController swings it about the shoulder
        root = Vector((side * 0.28, -0.25, 0.72))
        pts = [root, root + Vector((side * 0.05, 0.9, -0.1)), root + Vector((side * 0.2, 1.1, -0.15)), root + Vector((side * 0.32, 0.3, -0.05))]
        both(g, name, pts, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for side in (1, -1):
        B.tube(g, "Beak", (side * 0.1, 0, 0.3), (side * 0.12, -0.05, 0.0), 0.025, 0.02, 4)


ASSETS = [grasses, foxtail, thistle, dock, parsley, nettle, reeds, bushes]  # crow() cut: not good enough to ship


PREVIEW_COLORS = {
    "Blade": (0.32, 0.42, 0.18), "BladeDry": (0.55, 0.52, 0.3), "Leaf": (0.3, 0.45, 0.18), "LeafDark": (0.2, 0.32, 0.12),
    "Stem": (0.35, 0.42, 0.2), "StemRed": (0.42, 0.24, 0.16), "Seed": (0.6, 0.55, 0.32), "SeedRust": (0.5, 0.25, 0.12),
    "Bulb": (0.32, 0.4, 0.2), "Bloom": (0.6, 0.3, 0.6), "BloomWhite": (0.9, 0.9, 0.85), "Spine": (0.7, 0.7, 0.6), "Cattail": (0.32, 0.2, 0.12),
    "Twig": (0.3, 0.24, 0.18), "Bark": (0.35, 0.28, 0.2), "Feather": (0.08, 0.08, 0.1), "WingL": (0.1, 0.1, 0.12),
    "WingR": (0.1, 0.1, 0.12), "Beak": (0.15, 0.15, 0.15),
}


def render_previews(by_asset):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 600, 600
    world = bpy.data.worlds.new("Preview")
    world.color = (0.32, 0.33, 0.34)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 45
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for asset, objects in by_asset.items():
        lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
        for name, other in by_asset.items():
            for obj in other:
                obj.hide_render = name != asset
        for obj in objects:
            for v in obj.data.vertices:
                lo = Vector(map(min, lo, v.co))
                hi = Vector(map(max, hi, v.co))
        centre = (lo + hi) / 2
        size = max((hi - lo).length, 1.0)
        cam.location = centre + Vector((-0.8, -1.0, 0.45)).normalized() * size * 1.3
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{asset}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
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
        report[asset] = report.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    render_previews(by_asset)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{NAME}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", path_mode="AUTO",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("BUILD_RESULT", {"assets": len(report), "tris": report})


if __name__ == "__main__":
    main()
