"""The landmarks' modelled skins: each piece is built to the size of the greybox part it dresses
(which stays as the invisible collider), so gameplay keeps every surface it had.

  DamBay        40 x 70 x 60 bay of a concrete gravity dam: buttressed downstream face with
                contraction joints and lift lines, water-stained upstream face, crest parapets,
                railings, lamp posts
  Spillway      160-wide stepped chute, 43 down over 70, side walls
  StandSection  56-wide terraced grandstand segment (14 tiers of seats, a vomitory, rear frame)
  StandRuin     the same, its middle fallen in
  FloodMast     120-stud lattice floodlight tower with a dead lamp bank
  FallenSkin    curtain-wall shell for the 420 x 30 x 56 tower lying across the river
  StumpSkin     the tower's broken stump, 70 x 60 x 70
  FuelTank      r 18 x 26 storage tank: welded courses, a coned roof, a stair wound round it
  Watchtower    a militia watchtower: four legs, braced, a sandbagged platform, a tin roof

    blender -b --factory-startup --python assets/blender/scripts/build_landmarks.py -- .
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
rng = random.Random(9090)
for _m in ("Concrete", "Seat", "Glass", "Steel", "Tank"):
    B.TILE[_m] = 10


def blk(g, mat, x0, x1, y0, y1, z0, z1):
    B.block(g, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))


def tube(g, mat, a, b, r, sides=6):
    B.tube(g, mat, tuple(a), tuple(b), r, r, sides)


# ------------------------------------------------------------------ the dam

def dam_bay(g):
    """Origin at the bay's base centre; -y is downstream (the face people see from below)."""
    w, h, t = 40.0, 70.0, 60.0
    base = -16.0
    top = base + h
    dn = -t / 2
    # downstream face, lift lines every 5, a contraction joint at each edge
    blk(g, "Concrete", -w / 2 + 0.3, w / 2 - 0.3, dn - 0.4, dn, base, top)
    z = base + 5
    while z < top - 1:
        blk(g, "Joint", -w / 2, w / 2, dn - 0.5, dn - 0.38, z, z + 0.15)
        z += 5
    for x in (-w / 2, w / 2):
        blk(g, "Joint", x - 0.3, x + 0.3, dn - 0.5, dn, base, top)
    # a buttress pier, tapering upward, and water staining down it
    for k in range(6):
        z0 = base + k * h / 6
        depth = 6.0 - k * 0.8
        blk(g, "Concrete", -3.0, 3.0, dn - depth, dn, z0, z0 + h / 6)
    blk(g, "Stain", -2.6, -1.6, dn - 6.05, dn - 5.95, base, base + h * 0.4)
    blk(g, "Stain", 1.2, 2.0, dn - 6.05, dn - 5.95, base, base + h * 0.25)
    # a gallery door low on the face
    blk(g, "Dark", 9, 13, dn - 0.45, dn - 0.4, base + 18, base + 25)
    blk(g, "Concrete", 8.4, 13.6, dn - 1.2, dn, base + 25, base + 26)
    # upstream face, water-stained where the level sat
    up = t / 2
    blk(g, "Concrete", -w / 2 + 0.3, w / 2 - 0.3, up, up + 0.4, base, top)
    blk(g, "Stain", -w / 2, w / 2, up + 0.4, up + 0.45, top - 18, top - 13)
    # the crest: parapets both sides, railing posts, a lamp
    for y0, y1 in ((dn - 0.5, dn + 1.0), (up - 1.0, up + 0.5)):
        blk(g, "Concrete", -w / 2, w / 2, y0, y1, top, top + 3.2)
        blk(g, "Concrete", -w / 2, w / 2, y0 - 0.2, y1 + 0.2, top + 3.2, top + 3.6)
    for x in (-w / 2 + 2, 0, w / 2 - 2):
        tube(g, "Steel", Vector((x, dn + 2.0, top + 0.5)), Vector((x, dn + 2.0, top + 9.0)), 0.18)
        tube(g, "Steel", Vector((x, dn + 2.0, top + 9.0)), Vector((x, dn + 4.2, top + 9.4)), 0.12)
        blk(g, "Lamp", x - 0.5, x + 0.5, dn + 4.0, dn + 5.0, top + 8.9, top + 9.4)


def spillway(g):
    """Origin at the top lip's centre; the chute runs down toward -y."""
    w, drop, run = 160.0, 43.0, 70.0
    steps = 18
    for k in range(steps):
        z = -k * drop / steps
        y0 = -k * run / steps
        blk(g, "Concrete", -w / 2, w / 2, y0 - run / steps, y0, z - drop / steps - 1.0, z - drop / steps)
        blk(g, "Concrete", -w / 2, w / 2, y0 - 0.6, y0, z - drop / steps, z)
    for x in (-w / 2 - 2, w / 2 + 2):
        a = Vector((x, 4, 4))
        b = Vector((x, -run - 4, -drop - 2))
        T.obox(g, "Concrete", (a + b) / 2 + Vector((0, 0, 3)), (b - a) / 2, Vector((2, 0, 0)), Vector((0, 0, 6)))
    blk(g, "Concrete", -w / 2 - 4, w / 2 + 4, -run - 12, -run, -drop - 3, -drop - 1)


# ------------------------------------------------------------------ the stadium

def stand(g, ruin=False):
    """Origin at the segment's base centre, its front (the low side) toward -y."""
    w, d, h = 56.0, 40.0, 46.0
    step = 4.0 if ruin else w

    def wide(mat, x0, x1, y0, y1, z0, z1):
        # clip_group keeps a face whose corners all survive, so a ruin's long pieces are cut up
        x = x0
        while x < x1 - 1e-6:
            blk(g, mat, x, min(x1, x + step), y0, y1, z0, z1)
            x += step

    tiers = 14
    rise = (h - 6) / tiers
    tread = (d - 4) / tiers
    for k in range(tiers):
        y0 = -d / 2 + k * tread
        z = 4 + k * rise
        wide("Concrete", -w / 2, w / 2, y0, y0 + tread, z - rise, z)
        if k == 0:
            wide("Concrete", -w / 2, w / 2, y0, y0 + 0.4, 0, z - rise)
        # a row of seats, some gone
        x = -w / 2 + 1.0
        while x < w / 2 - 1.0:
            if rng.random() > 0.15:
                c = Vector((x + 0.6, y0 + tread * 0.55, z))
                blk(g, "Seat", c.x - 0.55, c.x + 0.55, c.y - 0.4, c.y + 0.4, z, z + 0.8)
                blk(g, "Seat", c.x - 0.55, c.x + 0.55, c.y + 0.4, c.y + 0.6, z + 0.8, z + 2.0)
            x += 1.6
    # the vomitory: a dark tunnel mouth through the middle tiers
    blk(g, "Dark", -3, 3, -2, 0, 14, 20)
    for x in (-3.4, 3.4):
        blk(g, "Concrete", x - 0.4, x + 0.4, -2, 4, 14, 21)
    # front wall and railing
    wide("Concrete", -w / 2, w / 2, -d / 2 - 0.6, -d / 2, 0, 4.6)
    x = -w / 2
    while x < w / 2 - 1e-6:
        tube(g, "Steel", Vector((x, -d / 2 + 0.4, 7.0)), Vector((min(w / 2, x + step), -d / 2 + 0.4, 7.0)), 0.12)
        x += step
    # rear structure: raking columns and the back wall
    for x in (-w / 2 + 2, 0, w / 2 - 2):
        tube(g, "Concrete", Vector((x, d / 2 - 1, 0)), Vector((x, d / 2 - 1, h)), 1.2, 8)
    wide("Concrete", -w / 2, w / 2, d / 2 - 0.8, d / 2, h - 6, h)
    if ruin:
        # the middle has come down: cut a slumped notch and heap it at the front
        def keep(p):
            if abs(p[0]) < 14 and p[2] > 6 + (abs(p[0]) / 14) * 30:
                return False
            return True

        RL.clip_group(B.meshes, g, keep, max_edge=1.5)
        for _ in range(60):
            s = rng.uniform(0.8, 2.6)
            RL.rock(B.add, g, "Concrete", (rng.uniform(-14, 14), rng.uniform(-d / 2 - 6, 4), s * 0.3), (s * 1.6, s, s * 0.6), rng)


def flood_mast(g):
    h = 120.0
    r0, r1 = 3.2, 1.6
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]

    def leg(k, z):
        r = r0 + (r1 - r0) * z / h
        cx, cy = corners[k]
        return Vector((cx * r, cy * r, z))

    for k in range(4):
        tube(g, "Steel", leg(k, 0), leg(k, h), 0.28)
    z = 0.0
    while z < h - 0.1:
        z1 = min(h, z + 6)
        for k in range(4):
            tube(g, "Steel", leg(k, z), leg((k + 1) % 4, z1), 0.09, 4)
            tube(g, "Steel", leg(k, z1), leg((k + 1) % 4, z1), 0.1, 4)
        z = z1
    # the lamp bank, facing -y (toward the pitch)
    blk(g, "Steel", -6, 6, -2.5, -1.8, h - 2, h + 8)
    for i in range(4):
        for j in range(3):
            x = -4.5 + i * 3
            zz = h - 0.5 + j * 3
            blk(g, "LampDead", x - 1.2, x + 1.2, -3.0, -2.5, zz - 1.1, zz + 1.1)
    blk(g, "Concrete", -4, 4, -4, 4, 0, 1.5)


# ------------------------------------------------------------------ the fallen tower

def fallen_skin(g):
    """Skin for a 420 (x) x 30 (z, as it lies) x 56 (y) box: the tower on its side. Its floors run
    across as ribs every 12 along its length; the top face is glazing in bays, mostly broken; the
    west end is the shattered break, the east end the plant room."""
    L, H, W = 420.0, 30.0, 56.0
    hz = H / 2
    for side in (1, -1):  # the up-facing face (z = +hz) and the two long sides (y = +-W/2)
        pass
    x = -L / 2
    while x < L / 2 - 0.1:
        x1 = min(L / 2, x + 12)
        # floor rib across the top and down both sides
        blk(g, "Slab", x - 0.5, x + 0.5, -W / 2 - 0.3, W / 2 + 0.3, hz, hz + 0.6)
        for s in (-1, 1):
            blk(g, "Slab", x - 0.5, x + 0.5, s * W / 2 - 0.3, s * W / 2 + 0.3, -hz, hz)
        # glazing bays on the top face (6 across) and both sides
        for b in range(9):
            y0 = -W / 2 + b * W / 9
            if rng.random() > 0.55:
                B.add(g, "Glass", [(x + 0.6, y0 + 0.3, hz + 0.05), (x1 - 0.6, y0 + 0.3, hz + 0.05), (x1 - 0.6, y0 + W / 9 - 0.3, hz + 0.05), (x + 0.6, y0 + W / 9 - 0.3, hz + 0.05)], [(0, 0), (1, 0), (1, 1), (0, 1)])
            else:
                B.add(g, "Dark", [(x + 0.6, y0 + 0.3, hz - 1.5), (x1 - 0.6, y0 + 0.3, hz - 1.5), (x1 - 0.6, y0 + W / 9 - 0.3, hz - 1.5), (x + 0.6, y0 + W / 9 - 0.3, hz - 1.5)], [(0, 0), (1, 0), (1, 1), (0, 1)])
            blk(g, "Steel", x, x1, y0 - 0.2, y0 + 0.2, hz, hz + 0.4)
        for s in (-1, 1):
            for b in range(4):
                z0 = -hz + b * H / 4
                q = [(x + 0.6, s * (W / 2 + 0.05), z0 + 0.3), (x1 - 0.6, s * (W / 2 + 0.05), z0 + 0.3), (x1 - 0.6, s * (W / 2 + 0.05), z0 + H / 4 - 0.3), (x + 0.6, s * (W / 2 + 0.05), z0 + H / 4 - 0.3)]
                mat = "Glass" if rng.random() > 0.4 else "Dark"
                if s > 0:
                    q = q[::-1]
                B.add(g, mat, q, [(0, 0), (1, 0), (1, 1), (0, 1)])
        x = x1
    # the east end: the plant room's louvres
    blk(g, "Slab", L / 2, L / 2 + 0.6, -W / 2, W / 2, -hz, hz)
    for k in range(10):
        blk(g, "Steel", L / 2 + 0.6, L / 2 + 0.9, -W / 2 + 2 + k * 5, -W / 2 + 3 + k * 5, -hz + 2, hz - 2)
    # the west end: the break, slab ends sticking out, rebar
    for k in range(int(W / 4)):
        for j in range(3):
            y = -W / 2 + 2 + k * 4
            z = -hz + 4 + j * 10
            ln = rng.uniform(1, 6)
            blk(g, "Slab", -L / 2 - ln, -L / 2, y - 1.5, y + 1.5, z - 0.4, z + 0.4)
            tube(g, "Rebar", Vector((-L / 2 - ln, y, z)), Vector((-L / 2 - ln - rng.uniform(1, 3), y + rng.uniform(-1, 1), z + rng.uniform(-1, 1))), 0.08, 4)


def stump_skin(g):
    """The stump: 70 x 70 footprint, 60 tall, curtain walls with the top broken off ragged."""
    w, h = 35.0, 60.0
    for s, axis in ((1, "x"), (-1, "x"), (1, "y"), (-1, "y")):
        z = 0.0
        while z < h:
            z1 = z + 12
            blk(g, "Slab", -w, w, -w, w, z1 - 0.6, z1) if False else None
            for b in range(12):
                u0 = -w + b * (2 * w / 12)
                u1 = u0 + 2 * w / 12
                mat = "Glass" if rng.random() > 0.35 else "Dark"
                if axis == "x":
                    q = [(s * (w + 0.05), u0 + 0.3, z + 1.2), (s * (w + 0.05), u1 - 0.3, z + 1.2), (s * (w + 0.05), u1 - 0.3, z1), (s * (w + 0.05), u0 + 0.3, z1)]
                else:
                    q = [(u1 - 0.3, s * (w + 0.05), z + 1.2), (u0 + 0.3, s * (w + 0.05), z + 1.2), (u0 + 0.3, s * (w + 0.05), z1), (u1 - 0.3, s * (w + 0.05), z1)]
                if s < 0:
                    q = q[::-1]
                B.add(g, mat, q, [(0, 0), (1, 0), (1, 1), (0, 1)])
            if axis == "x":
                blk(g, "Slab", s * w - 0.3, s * w + 0.3, -w, w, z, z + 1.2)
            else:
                blk(g, "Slab", -w, w, s * w - 0.3, s * w + 0.3, z, z + 1.2)
            z = z1

    def keep(p):
        jag = (RL.vnoise2(p[0], p[1], 6.0, 3) - 0.5) * 16 + (RL.vnoise2(p[0], p[1], 2.0, 5) - 0.5) * 5
        return p[2] <= h - 10 + jag

    RL.clip_group(B.meshes, g, keep, max_edge=1.5)


# ------------------------------------------------------------------ the depot and the post

def fuel_tank(g):
    r, h = 18.0, 26.0
    n = 32
    for course in range(6):
        z0, z1 = course * h / 6, (course + 1) * h / 6
        for i in range(n):
            a0, a1 = i * math.tau / n, (i + 1) * math.tau / n
            q = [(math.cos(a0) * r, math.sin(a0) * r, z0), (math.cos(a1) * r, math.sin(a1) * r, z0), (math.cos(a1) * r, math.sin(a1) * r, z1), (math.cos(a0) * r, math.sin(a0) * r, z1)]
            B.add(g, "Tank" if (course + i) % 7 else "Rust", q, [(0, 0), (1, 0), (1, 1), (0, 1)])
        B.tube(g, "Rust", (0, 0, z1 - 0.15), (0, 0, z1 + 0.15), r + 0.12, r + 0.12, n)
    apex = Vector((0, 0, h + 4))
    for i in range(n):
        a0, a1 = i * math.tau / n, (i + 1) * math.tau / n
        B.add(g, "Tank", [tuple(apex), (math.cos(a0) * r, math.sin(a0) * r, h), (math.cos(a1) * r, math.sin(a1) * r, h)], [(0.5, 1), (0, 0), (1, 0)])
    # a stair wound once round the shell, with a handrail
    turns = 0.55
    steps = 60
    prev = None
    for k in range(steps + 1):
        f = k / steps
        a = f * turns * math.tau
        z = f * h
        p = Vector((math.cos(a) * (r + 1.3), math.sin(a) * (r + 1.3), z))
        if prev is not None:
            tube(g, "Steel", prev + Z * 3.2, p + Z * 3.2, 0.06, 4)
            mid = (prev + p) / 2
            B.block(g, "Grate", tuple(mid), (1.2, 2.2, 0.15), yaw=a)
        if k % 6 == 0:
            tube(g, "Steel", p, p + Z * 3.2, 0.06, 4)
        prev = p
    # pipes at the foot and a valve
    for s in (-1, 1):
        tube(g, "Rust", Vector((s * 4, -r - 0.5, 1.5)), Vector((s * 4, -r - 14, 1.5)), 0.7, 10)
        tube(g, "Steel", Vector((s * 4, -r - 8, 1.5)), Vector((s * 4, -r - 8, 3.8)), 0.25, 6)
        B.block(g, "Steel", (s * 4, -r - 8, 4.0), (1.6, 0.3, 0.3))
    B.tube(g, "Concrete", (0, 0, -0.4), (0, 0, 0.2), r + 2.5, r + 2.5, n)


def watchtower(g):
    """Four braced legs, a sandbagged platform at 22, a corrugated roof, a ladder."""
    s = 5.0
    deck = 22.0
    for cx, cy in ((s, s), (-s, s), (-s, -s), (s, -s)):
        tube(g, "Timber", Vector((cx * 1.2, cy * 1.2, 0)), Vector((cx, cy, deck + 7)), 0.45, 6)
    for z0, z1 in ((0.5, 11), (11, deck)):
        for (ax, ay), (bx, by) in (((s, s), (-s, s)), ((-s, s), (-s, -s)), ((-s, -s), (s, -s)), ((s, -s), (s, s))):
            tube(g, "Timber", Vector((ax, ay, z0)), Vector((bx, by, z1)), 0.2, 5)
            tube(g, "Timber", Vector((bx, by, z0)), Vector((ax, ay, z1)), 0.2, 5)
    blk(g, "Timber", -s - 1, s + 1, -s - 1, s + 1, deck - 0.6, deck)
    # sandbags round the platform's edge, courses staggered
    for course in range(3):
        z = deck + course * 0.9
        x = -s - 0.6 + (0.5 if course % 2 else 0)
        while x < s + 0.6:
            for y in (-s - 0.6, s + 0.6):
                B.block(g, "Sandbag", (x + 0.75, y, z + 0.45), (1.5, 0.9, 0.85), yaw=rng.uniform(-0.05, 0.05))
            x += 1.6
        y = -s - 0.6 + (0.5 if course % 2 else 0)
        while y < s + 0.6:
            for x2 in (-s - 0.6, s + 0.6):
                if x2 > 0 and abs(y) < 1.6:
                    continue  # the ladder's gap
                B.block(g, "Sandbag", (x2, y + 0.75, z + 0.45), (0.9, 1.5, 0.85), yaw=rng.uniform(-0.05, 0.05))
            y += 1.6
    for i in range(7):
        y0 = -s - 1.5 + i * (2 * s + 3) / 7
        T.quad(g, "Tin", [(-s - 1.5, y0, deck + 8.2), (s + 1.5, y0, deck + 7.0), (s + 1.5, y0 + (2 * s + 3) / 7 - 0.1, deck + 7.0), (-s - 1.5, y0 + (2 * s + 3) / 7 - 0.1, deck + 8.2)], (0, 0, deck))
    for side in (-0.7, 0.7):
        tube(g, "Steel", Vector((s + 1.4, side, 0)), Vector((s + 1.4, side, deck + 1)), 0.08, 4)
    z = 0.8
    while z < deck:
        tube(g, "Steel", Vector((s + 1.4, -0.7, z)), Vector((s + 1.4, 0.7, z)), 0.05, 4)
        z += 0.9
    blk(g, "Lamp", -0.5, 0.5, -s - 1.2, -s - 0.6, deck + 5, deck + 6)


PIECES = {
    "DamBay": dam_bay, "Spillway": spillway, "StandSection": stand, "StandRuin": lambda g: stand(g, True),
    "FloodMast": flood_mast, "FallenSkin": fallen_skin, "StumpSkin": stump_skin,
    "FuelTank": fuel_tank, "Watchtower": watchtower,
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
    out = os.path.join(ROOT, "assets", "export", "Landmark_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Landmark_Kit.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
