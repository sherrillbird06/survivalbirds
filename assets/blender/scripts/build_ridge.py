"""The Ridge's two set pieces, modelled: the radio tower (a guyed lattice mast you can see from
across the map and climb, with its equipment hut and generator) and the cult shrine (the Lantern
Mother's pyre: a burnt-out chapel, bone totems, lanterns on poles, charms on cords).

    blender -b --factory-startup --python assets/blender/scripts/build_ridge.py -- .

Exports assets/export/Ridge_Kit.fbx (meshes <Piece>_<Mat>, each standing on its origin, front to
-Y = the model's -Z in Roblox) and assets/export/ridge_json/ for judging in Studio first.
MapService/Sites places them; scripts/studio/import_ridge.luau gives the looks.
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
import ruin_lib as RL  # noqa: E402

Z = Vector((0, 0, 1))
rng = random.Random(4242)
MAST_H = 176.0


def tube(g, mat, a, b, r, sides=6):
    B.tube(g, mat, tuple(a), tuple(b), r, r, sides)


# ------------------------------------------------------------------ the radio tower

def mast(g):
    """A three-legged lattice mast, tapering, cross-braced in bays, a caged ladder up one face,
    two rest platforms, dishes and whips at the top, red lamps, guy anchors."""
    legs = 3
    base_r, top_r = 7.0, 2.6
    bay = 6.0

    def leg(k, z):
        r = base_r + (top_r - base_r) * (z / MAST_H)
        a = k * math.tau / legs + math.pi / 2
        return Vector((math.cos(a) * r, math.sin(a) * r, z))

    for k in range(legs):
        tube(g, "Steel", leg(k, 0), leg(k, MAST_H), 0.32, 8)
    z = 0.0
    flip = 1
    while z < MAST_H - 0.1:
        z1 = min(MAST_H, z + bay)
        for k in range(legs):
            a0, a1 = leg(k, z), leg((k + 1) % legs, z)
            b0, b1 = leg(k, z1), leg((k + 1) % legs, z1)
            tube(g, "Steel", a0, a1, 0.12, 4)
            tube(g, "Steel", a0 if flip > 0 else a1, b1 if flip > 0 else b0, 0.1, 4)
        flip = -flip
        z = z1
    # the ladder up the south face (Roblox -Z), inside a cage
    p0, p1 = leg(1, 0), leg(2, 0)
    for side in (-0.55, 0.55):
        def rail(zz):
            a, b = leg(1, zz), leg(2, zz)
            mid = (a + b) / 2
            out = Vector((mid.x, mid.y, 0)).normalized()
            return mid + (b - a).normalized() * side + out * 0.6

        tube(g, "Galv", rail(0.5), rail(MAST_H - 4), 0.07, 4)
    zz = 1.0
    while zz < MAST_H - 4:
        a, b = leg(1, zz), leg(2, zz)
        mid = (a + b) / 2
        out = Vector((mid.x, mid.y, 0)).normalized()
        d = (b - a).normalized()
        tube(g, "Galv", mid - d * 0.55 + out * 0.6, mid + d * 0.55 + out * 0.6, 0.04, 4)
        if int(zz) % 3 == 0 and zz > 9:
            # cage hoops
            pts = [mid + out * 0.6 + d * math.cos(t) * 1.1 + out * (math.sin(t) + 1) * 1.0 for t in [math.pi * i / 6 for i in range(7)]]
            for c0, c1 in zip(pts, pts[1:]):
                tube(g, "Galv", c0, c1, 0.035, 3)
        zz += 0.9
    # rest platforms with handrails
    for pz in (MAST_H * 0.45, MAST_H - 6):
        r = base_r + (top_r - base_r) * (pz / MAST_H) + 2.2
        n = 12
        ring = [Vector((math.cos(i * math.tau / n) * r, math.sin(i * math.tau / n) * r, pz)) for i in range(n)]
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            B.add(g, "Grate", [(0, 0, pz), tuple(a), tuple(b)], [(0.5, 0.5), (0, 0), (1, 0)])
            B.add(g, "Grate", [(0, 0, pz - 0.1), tuple(b - Z * 0.1), tuple(a - Z * 0.1)], [(0.5, 0.5), (1, 0), (0, 0)])
            tube(g, "Galv", a + Z * 3.4, b + Z * 3.4, 0.06, 4)
            tube(g, "Galv", a, a + Z * 3.4, 0.05, 4)
    # the top: a mast pole, whips, two dishes, a red lamp
    tube(g, "Steel", Vector((0, 0, MAST_H)), Vector((0, 0, MAST_H + 14)), 0.25, 8)
    for k in range(4):
        a = k * math.tau / 4
        base = Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, MAST_H + 4 + k * 1.5))
        tube(g, "Steel", base, base + Z * rng.uniform(6, 9), 0.05, 4)
    for k, (zd, ang) in enumerate(((MAST_H - 20, 0.6), (MAST_H - 34, 2.6))):
        c = Vector((math.cos(ang) * 4.2, math.sin(ang) * 4.2, zd))
        n = Vector((math.cos(ang), math.sin(ang), 0.05)).normalized()
        u = n.cross(Z).normalized()
        v = u.cross(n)
        rim = [c + (u * math.cos(t) + v * math.sin(t)) * 2.4 for t in [i * math.tau / 16 for i in range(16)]]
        back = c - n * 0.9
        for i in range(16):
            a, b = rim[i], rim[(i + 1) % 16]
            B.add(g, "Dish", [tuple(back), tuple(a), tuple(b)], [(0.5, 0.5), (0, 0), (1, 0)])
            B.add(g, "Dish", [tuple(back), tuple(b), tuple(a)], [(0.5, 0.5), (1, 0), (0, 0)])
        tube(g, "Steel", back, back - n * 1.6, 0.15, 6)
    B.block(g, "Lamp", (0, 0, MAST_H + 14.4), (0.8, 0.8, 0.8))
    B.block(g, "Lamp", (0, 0, MAST_H * 0.5), (0.7, 0.7, 0.7))
    # footings
    for k in range(legs):
        p = leg(k, 0)
        B.block(g, "Concrete", (p.x, p.y, 0.6), (2.4, 2.4, 1.8))


def guy_anchor(g):
    B.block(g, "Concrete", (0, 0, 0.8), (4, 4, 2.0))
    for k in range(3):
        tube(g, "Galv", Vector((k - 1, 0, 1.8)), Vector((k - 1, 0.6, 2.6)), 0.12, 6)


def hut(g):
    """The equipment hut: a steel-clad box on a slab, its door hanging, cable tray to the mast, an
    air-con unit, a generator under a lean-to."""
    w, d, h = 16.0, 12.0, 9.0
    B.block(g, "Concrete", (0, 0, 0.4), (w + 2, d + 2, 0.8))
    for cx, cy, sx, sy in ((-w / 2 + 0.2, 0, 0.4, d), (w / 2 - 0.2, 0, 0.4, d), (0, d / 2 - 0.2, w, 0.4)):
        B.block(g, "Cladding", (cx, cy, 0.8 + h / 2), (sx, sy, h))
    for cx, sx in ((-w / 4 - 0.9, w / 2 - 1.8), (w / 4 + 0.9, w / 2 - 1.8)):
        B.block(g, "Cladding", (cx, -d / 2 + 0.2, 0.8 + h / 2), (sx, 0.4, h))
    B.block(g, "Cladding", (0, -d / 2 + 0.2, 0.8 + h - 1.0), (3.6, 0.4, 2.0))
    swing = math.radians(70)
    hinge = Vector((-1.8, -d / 2, 0.85))
    along = Vector((math.cos(swing), -math.sin(swing), 0))
    T.obox(g, "Door", hinge + along * 1.75 + Z * 3.5, along * 1.75, along.cross(Z) * 0.08, Z * 3.4)
    B.block(g, "Roof", (0, 0, 0.8 + h + 0.25), (w + 1.0, d + 1.0, 0.5))
    for x in range(-6, 7, 2):
        B.block(g, "Cladding", (x, -d / 2 - 0.03, 0.8 + h / 2), (0.12, 0.06, h))
    B.block(g, "Steel", (w / 2 + 1.0, 2, 4.0), (2.0, 3.2, 2.6))  # air-con
    B.block(g, "Dark", (w / 2 + 2.02, 2, 4.0), (0.04, 2.6, 2.0))
    # cable tray up to the mast
    tube(g, "Galv", Vector((-w / 2, 0, 0.8 + h - 1)), Vector((-w / 2 - 14, 0, 0.8 + h + 2)), 0.25, 4)
    # generator under a lean-to
    gx = w / 2 + 8
    B.block(g, "Olive", (gx, -3, 2.0), (6.0, 3.4, 3.2))
    B.block(g, "Dark", (gx, -3, 3.7), (5.4, 2.8, 0.2))
    tube(g, "Steel", Vector((gx + 2.4, -3, 3.6)), Vector((gx + 2.4, -3, 6.0)), 0.25, 8)
    for x in (gx - 4, gx + 4):
        for y in (-6, 0.5):
            tube(g, "Wood", Vector((x, y, 0)), Vector((x, y, 7.5 if y > 0 else 6.5)), 0.22, 6)
    T.quad(g, "Roof", [(gx - 4.6, -6.6, 6.5), (gx + 4.6, -6.6, 6.5), (gx + 4.6, 1.1, 7.5), (gx - 4.6, 1.1, 7.5)], (gx, -3, 0))
    for _ in range(6):  # drums
        x, y = gx + rng.uniform(-3, 3), rng.uniform(2.5, 5)
        B.tube(g, "Drum", (x, y, 0), (x, y, 2.8), 1.0, 1.0, 12)


# ------------------------------------------------------------------ the cult shrine

def chapel(g):
    """A small timber-and-stone chapel burnt out: stone walls to sill height and then charred
    posts, the roof gone to a few black rafters, the door burnt through."""
    w, d = 16.0, 28.0
    wall_h = 5.0
    for side in (-1, 1):
        x = side * w / 2
        B.block(g, "Stone", (x, 0, wall_h / 2), (1.4, d, wall_h))
    B.block(g, "Stone", (0, d / 2, wall_h / 2), (w, 1.4, wall_h))
    for cx in (-w / 4 - 1.0, w / 4 + 1.0):
        B.block(g, "Stone", (cx, -d / 2, wall_h / 2), (w / 2 - 2.0, 1.4, wall_h))
    # the gable end in stone, broken
    for k in range(6):
        z = wall_h + k * 1.2
        half = (w / 2) * (1 - k / 6)
        B.block(g, "Stone", (rng.uniform(-0.6, 0.6), d / 2, z + 0.6), (half * 2 * rng.uniform(0.6, 1.0), 1.4, 1.2))
    # charred posts and a few rafters left
    y = -d / 2 + 2
    while y < d / 2 - 1:
        for side in (-1, 1):
            hgt = rng.uniform(4, 10)
            tube(g, "Char", Vector((side * (w / 2 - 0.2), y, wall_h)), Vector((side * (w / 2 - 0.2), y, wall_h + hgt)), 0.35, 6)
        if rng.random() < 0.4:
            a = Vector((-w / 2, y, wall_h + 7))
            b = Vector((rng.uniform(-1, 3), y + rng.uniform(-1, 1), wall_h + rng.uniform(7, 11)))
            tube(g, "Char", a, b, 0.3, 6)
        y += 4.0
    # ash and charcoal on the floor, a fallen beam, the altar
    for _ in range(40):
        size = rng.uniform(0.3, 1.2)
        RL.rock(B.add, g, rng.choice(("Char", "Char", "Stone")), (rng.uniform(-w / 2 + 1.5, w / 2 - 1.5), rng.uniform(-d / 2 + 1.5, d / 2 - 1.5), size * 0.2), (size * 1.6, size, size * 0.5), rng)
    B.block(g, "Ash", (0, 0, 0.05), (w - 1.2, d - 1.2, 0.1))
    T.obox(g, "Char", Vector((2, 4, 1.4)), Vector((6, 2, -1.2)), Vector((0, 0.35, 0)), Vector((0, 0, 0.35)))
    B.block(g, "Stone", (0, d / 2 - 4, 1.5), (5, 2.4, 3.0))


def totem(g):
    """A pole driven in the ground, hung with bone: antler crowns, long bones lashed crosswise, a
    cord of small bones and charms. Pale and weathered; no flesh."""
    h = rng.uniform(11, 14)
    tube(g, "Char", Vector((0, 0, 0)), Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), h)), 0.35, 7)
    top = Vector((0, 0, h))
    # an antler crown
    for side in (-1, 1):
        base = top + Vector((side * 0.3, 0, -0.4))
        tip = base + Vector((side * 2.2, 0, 1.8))
        tube(g, "Bone", base, tip, 0.15, 5)
        for t in (0.35, 0.65):
            p = base + (tip - base) * t
            tube(g, "Bone", p, p + Vector((side * 0.4, rng.uniform(-0.4, 0.4), 1.0)), 0.09, 4)
    # a skull-like head: a rounded box with dark sockets (an animal's, long-snouted)
    B.block(g, "Bone", (0, -0.45, h - 1.2), (1.2, 1.0, 1.1))
    B.block(g, "Bone", (0, -1.2, h - 1.5), (0.7, 1.2, 0.6))
    for sx in (-0.3, 0.3):
        B.block(g, "Dark", (sx, -0.96, h - 1.05), (0.28, 0.06, 0.24))
    # crossed long bones lashed on lower down
    for k, z in enumerate((h * 0.55, h * 0.4)):
        ang = 0.6 if k == 0 else -0.6
        a = Vector((-1.6 * math.cos(ang), -0.4, z - 1.6 * math.sin(ang)))
        b = Vector((1.6 * math.cos(ang), -0.4, z + 1.6 * math.sin(ang)))
        tube(g, "Bone", a, b, 0.14, 5)
        B.tube(g, "Cord", (0, -0.4, z - 0.15), (0, -0.4, z + 0.15), 0.42, 0.42, 6)
    # a cord of charms hanging
    for k in range(7):
        z = h * 0.7 - k * 0.55
        B.block(g, "Bone" if k % 2 else "Cord", (0.5, -0.6, z), (0.2, 0.12, 0.35), yaw=rng.uniform(0, 3))


def lantern_pole(g):
    """A crooked pole with an arm and a hanging oil lantern (the import adds its light)."""
    h = rng.uniform(8, 10)
    lean = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), h))
    tube(g, "Char", Vector((0, 0, 0)), lean, 0.22, 6)
    arm = lean + Vector((1.6, 0, -0.2))
    tube(g, "Char", lean - Vector((0, 0, 0.4)), arm, 0.12, 5)
    tube(g, "Cord", arm, arm - Z * 1.0, 0.03, 3)
    c = arm - Z * 1.7
    B.block(g, "Rust", tuple(c + Z * 0.55), (0.6, 0.6, 0.14))
    B.block(g, "Rust", tuple(c - Z * 0.55), (0.65, 0.65, 0.14))
    for sx in (-0.27, 0.27):
        for sy in (-0.27, 0.27):
            tube(g, "Rust", c + Vector((sx, sy, -0.5)), c + Vector((sx, sy, 0.5)), 0.04, 3)
    B.block(g, "LanternGlow", tuple(c), (0.42, 0.42, 0.8))


def pyre(g):
    """The pyre: a square stack of split logs in crossed courses on a stone ring, burnt down at the
    middle, a blackened stake standing in it."""
    for k in range(8):
        z = 0.35 + k * 0.55
        size = 7.0 - k * 0.45
        along_x = k % 2 == 0
        for i in range(5):
            o = -size / 2 + (i + 0.5) * size / 5
            if 1 <= i <= 3 and k >= 4:
                continue  # burnt through at the middle
            mat = "Char" if k >= 3 or rng.random() < 0.4 else "Log"
            if along_x:
                tube(g, mat, Vector((-size / 2, o, z)), Vector((size / 2, o, z)), 0.28, 6)
            else:
                tube(g, mat, Vector((o, -size / 2, z)), Vector((o, size / 2, z)), 0.28, 6)
    n = 14
    for i in range(n):
        a = i * math.tau / n
        RL.rock(B.add, g, "Stone", (math.cos(a) * 5.4, math.sin(a) * 5.4, 0.35), (1.3, 1.0, 0.8), rng)
    B.block(g, "Ash", (0, 0, 0.06), (8.5, 8.5, 0.12))
    tube(g, "Char", Vector((0, 0, 0)), Vector((0.3, 0.2, 9.0)), 0.3, 7)
    tube(g, "Char", Vector((-1.2, 0, 6.5)), Vector((1.2, 0.1, 6.6)), 0.2, 5)


PIECES = {
    "RadioMast": mast, "MastAnchor": guy_anchor, "MastHut": hut,
    "ShrineChapel": chapel, "ShrineTotem": totem, "ShrineLantern": lantern_pole, "ShrinePyre": pyre,
}


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    for name, fn in PIECES.items():
        fn(name)
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as H

    objs = H.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    out = os.path.join(ROOT, "assets", "export", "Ridge_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Ridge_Kit.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
