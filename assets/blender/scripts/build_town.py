"""Town houses, built to the benchmark street's standard (build_benchmark.py's walls, windows and
rooms, reused), outside and in.

Outside: real openings with deep reveals, double-hung sashes, sills and lintels, a panelled door
standing open in its surround, a porch on brackets, a plinth, a gable roof with thickness, eaves,
fascia, bargeboards, half-round gutters (one sagging off its brackets on the worst houses, weeds
growing in them) and downpipes, a gable chimney with pots. Render or clapboard walls (no brick),
an alpha grime layer (rain streaks, dirt, damp, algae, paint peeling to the plaster) and ivy. On
the worst houses the roof has fallen in over one room: rafters and battens show through.

Inside, every house is walkable: a hall with a staircase (treads, risers, stringers, balusters,
newels) up to a landing with a balustrade, four rooms a floor behind panelled partitions with
lined doorways, skirting, window boards and radiators, a fireplace on the chimney breast, and
the rooms lived in and left: sofas, beds, wardrobes, a kitchen run, a bathroom, bookcases,
pictures hanging crooked, boxes, papers and leaves on the floors, plaster down from a broken
ceiling, damp, mould, leaks and cracks on the walls.

    blender -b --factory-startup --python assets/blender/scripts/build_town.py -- .

Exports assets/export/Town_Kit.fbx (meshes <Asset>_<Mat>, each house at the origin, front to -Y,
which is the model's -Z in Roblox; the fence kit too) and src/shared/Config/TownLayout.luau
(colliders). scripts/studio/import_town.luau maps each Mat to its look.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = globals().get("KIT_ROOT", os.getcwd())
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import build_benchmark as B  # noqa: E402

NAME = "Town_Kit"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "town")
Z = Vector((0, 0, 1))
for _mat in ("Render", "Clapboard", "Trim", "Shingles", "Concrete", "Door", "WallA", "WallB", "Ceiling", "Floor", "Stair",
             "Furn", "FurnLight", "Fabric", "FabricB", "Mattress", "Carpet", "Box", "Cabinet", "Worktop", "Beam", "Hearth",
             "Picket", "Post", "Board"):
    B.TILE[_mat] = 10
B.TILE.update({"Gutter": 4})
colliders = []  # (asset, centre, size, pitch about X)
rng = B.rng

PT = 0.4  # inside wall thickness
DW, DH = 4.0, 7.6  # inside doorway
SLAB = 0.35  # upper floor thickness

GRIME = {"streak": (0.0, 0.5, 0.5, 1.0), "dirt": (0.5, 0.5, 1.0, 1.0), "stain": (0.0, 0.0, 0.5, 0.5), "algae": (0.5, 0.0, 1.0, 0.5)}
DECAY = {"peel": (0.0, 0.5, 0.5, 1.0), "leak": (0.5, 0.5, 1.0, 1.0), "mould": (0.0, 0.0, 0.5, 0.5), "cracks": (0.5, 0.0, 1.0, 0.5)}
CLUTTER = {"papers": (0.0, 0.5, 0.5, 1.0), "leaves": (0.5, 0.5, 1.0, 1.0), "plaster": (0.0, 0.0, 0.5, 0.5), "stain": (0.5, 0.0, 1.0, 0.5)}
PICTURES = [(0.0, 0.5, 0.5, 1.0), (0.5, 0.5, 1.0, 1.0), (0.0, 0.0, 0.5, 0.5), (0.5, 0.0, 1.0, 0.5)]


def solid(asset, x0, x1, y0, y1, z0, z1):
    colliders.append((asset, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), 0.0))


def tri(group, mat, a, b, c, inside):
    a, b, c = Vector(a), Vector(b), Vector(c)
    n = (b - a).cross(c - b)
    t = B.TILE.get(mat, 10)
    pts = [a, b, c]
    if n.dot((a + b + c) / 3 - Vector(inside)) < 0:
        pts = pts[::-1]
    nn = n.normalized()
    s = Z.cross(nn) if abs(nn.z) < 0.9 else Vector((1, 0, 0))
    s.normalize()
    u = nn.cross(s)
    B.add(group, mat, [tuple(p) for p in pts], [(p.dot(s) / t, p.dot(u) / t) for p in pts])


def quad(group, mat, pts, inside):
    a, b, c, d = (Vector(p) for p in pts)
    tri(group, mat, a, b, c, inside)
    tri(group, mat, a, c, d, inside)


def obox(group, mat, c, X, Y, Zv, uv=None):
    """A box from its centre and three half-axis vectors (any orientation)."""
    c, X, Y, Zv = Vector(c), Vector(X), Vector(Y), Vector(Zv)
    if X.dot(Y.cross(Zv)) < 0:
        Zv = -Zv
    t = B.TILE.get(mat, 10)
    faces = [
        (X, [-Y - Zv, Y - Zv, Y + Zv, -Y + Zv], Y, Zv),
        (-X, [Y - Zv, -Y - Zv, -Y + Zv, Y + Zv], Y, Zv),
        (Y, [X - Zv, -X - Zv, -X + Zv, X + Zv], X, Zv),
        (-Y, [-X - Zv, X - Zv, X + Zv, -X + Zv], X, Zv),
        (Zv, [-X - Y, X - Y, X + Y, -X + Y], X, Y),
        (-Zv, [-X + Y, X + Y, X - Y, -X - Y], X, Y),
    ]
    for off, corners, ea, eb in faces:
        if uv:
            a, b, c2, d = uv
            uvs = [(a, b), (c2, b), (c2, d), (a, d)]
        else:
            la, lb = ea.length * 2 / t, eb.length * 2 / t
            uvs = [(0, 0), (la, 0), (la, lb), (0, lb)]
        B.add(group, mat, [tuple(c + off + k) for k in corners], uvs)


def flat(group, mat, cell, cx, cy, z, sx, sy, angle, down=False):
    """An alpha decal lying on a floor (or under a ceiling, facing down)."""
    co, si = math.cos(angle), math.sin(angle)
    pts = []
    for dx, dy in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)):
        pts.append((cx + dx * co - dy * si, cy + dx * si + dy * co, z))
    a, b, c, d = cell
    uvs = [(a, b), (c, b), (c, d), (a, d)]
    if down:
        pts, uvs = pts[::-1], uvs[::-1]
    B.add(group, mat, pts, uvs)


class Put:
    """A local frame for a piece of furniture: x along the wall it stands against, y out into the
    room, z up from the floor."""

    def __init__(self, asset, x, y, z, yaw):
        self.a, self.x, self.y, self.z, self.yaw = asset, x, y, z, yaw
        self.c, self.s = math.cos(yaw), math.sin(yaw)

    def xy(self, lx, ly):
        return (self.x + lx * self.c - ly * self.s, self.y + lx * self.s + ly * self.c)

    def at(self, lx, ly, lz):
        return Vector((*self.xy(lx, ly), self.z + lz))

    def vec(self, lx, ly, lz):
        return Vector((lx * self.c - ly * self.s, lx * self.s + ly * self.c, lz))

    def box(self, mat, lx, ly, z0, sx, sy, sz, spin=0.0):
        B.block(self.a, mat, (*self.xy(lx, ly), self.z + z0 + sz / 2), (sx, sy, sz), yaw=self.yaw + spin)

    def obox(self, mat, c, X, Y, Zv, uv=None):
        obox(self.a, mat, self.at(*c), self.vec(*X), self.vec(*Y), self.vec(*Zv), uv)

    def tube(self, mat, p0, p1, r0, r1, sides=6):
        B.tube(self.a, mat, self.at(*p0), self.at(*p1), r0, r1, sides)


# ------------------------------------------------------------------ furniture, in a Put's frame

def legs(p, mat, w, d, h, y0=0.0, r=0.12):
    for sx in (-1, 1):
        for sy in (0, 1):
            p.box(mat, sx * (w / 2 - r * 1.5), y0 + 0.2 + sy * (d - 0.4), 0, r * 2, r * 2, h)


def sofa(p, length, fabric):
    legs(p, "Furn", length - 0.4, 2.4, 0.3, 0.1)
    p.box(fabric, 0, 1.3, 0.3, length, 2.4, 0.75)
    p.box(fabric, 0, 0.45, 0.3, length, 0.7, 2.6)
    for sx in (-1, 1):
        p.box(fabric, sx * (length / 2 - 0.3), 1.3, 0.3, 0.6, 2.4, 1.65)
    n = max(1, int((length - 1.2) / 2.0))
    cw = (length - 1.2) / n
    for k in range(n):
        cx = -length / 2 + 0.6 + cw * (k + 0.5)
        p.box(fabric, cx, 1.55 + rng.uniform(0, 0.25), 1.05, cw - 0.08, 1.9, 0.45, rng.uniform(-0.06, 0.06))
        p.obox(fabric, (cx, 1.05, 2.05), (cw / 2 - 0.06, 0, 0), (0, 0.24, -0.06), (0, 0.06 * 2, 0.62))


def coffee_table(p):
    legs(p, "Furn", 3.4, 1.8, 1.2, -0.9)
    p.box("Furn", 0, 0, 1.2, 3.8, 2.1, 0.16)
    p.box("Furn", 0, 0, 0.35, 3.2, 1.6, 0.1)


def tv_stand(p):
    p.box("Furn", 0, 0.85, 0, 4.2, 1.6, 1.9)
    p.box("FurnLight", 0, 1.66, 0.25, 1.9, 0.04, 1.3)
    p.box("TVBody", 0, 0.95, 1.9, 2.6, 1.9, 2.1)
    p.box("TVBody", 0, 0.45, 2.05, 1.9, 1.0, 1.7)
    p.box("Screen", 0, 1.91, 2.2, 2.0, 0.04, 1.55)
    p.box("Dark", 0.95, 1.91, 2.25, 0.2, 0.05, 0.2)


def bookcase(p, books=True):
    h, w, d = 6.6, 3.8, 1.25
    for sx in (-1, 1):
        p.box("Furn", sx * (w / 2 - 0.1), d / 2, 0, 0.2, d, h)
    p.box("Furn", 0, 0.06, 0, w, 0.12, h)
    shelves = [0.25, 1.75, 3.25, 4.75, h - 0.2]
    for z in shelves:
        p.box("Furn", 0, d / 2, z, w - 0.2, d, 0.16)
    for z0, z1 in zip(shelves, shelves[1:]):
        x = -w / 2 + 0.3
        while x < w / 2 - 0.5:
            if not books:
                bw = rng.uniform(0.9, 1.5)
                if x + bw < w / 2 - 0.25 and rng.random() < 0.7:
                    p.box("Box", x + bw / 2, d / 2, z0 + 0.16, bw, d * 0.8, rng.uniform(0.6, z1 - z0 - 0.4))
                x += bw + 0.1
                continue
            bw = rng.uniform(0.18, 0.36)
            if rng.random() < 0.12:
                x += rng.uniform(0.4, 1.0)  # a gap where books were taken
                continue
            bh = rng.uniform(0.9, min(1.35, z1 - z0 - 0.2))
            p.box(rng.choice(("BookA", "BookB", "BookC")), x + bw / 2, d / 2 + 0.05, z0 + 0.16, bw, d * 0.75, bh, rng.uniform(-0.04, 0.04))
            x += bw + 0.02
    if books:
        for _ in range(rng.randint(2, 5)):  # fallen onto the floor
            p.box(rng.choice(("BookA", "BookB", "BookC")), rng.uniform(-2, 2), d + rng.uniform(0.4, 2.2), 0, 0.9, 1.2, 0.22, rng.uniform(0, math.pi))


def chair(p, lx, ly, spin):
    q = Put(p.a, *p.xy(lx, ly), p.z, p.yaw + spin)
    legs(q, "Furn", 1.5, 1.5, 1.3, -0.75, 0.08)
    q.box("Furn", 0, 0, 1.3, 1.6, 1.6, 0.14)
    for sx in (-1, 1):
        q.box("Furn", sx * 0.68, -0.72, 1.44, 0.14, 0.14, 2.1)
    for z in (2.3, 2.9, 3.4):
        q.box("Furn", 0, -0.72, z, 1.36, 0.1, 0.22)


def dining(p, length, seats):
    legs(p, "Furn", length - 0.3, 3.0, 2.25, -1.5, 0.16)
    p.box("Furn", 0, 0, 2.25, length, 3.2, 0.18)
    for k in range(seats):
        side = 1 if k % 2 else -1
        cx = -length / 2 + length * ((k // 2) + 0.5) / max(1, (seats + 1) // 2)
        if rng.random() < 0.25:  # shoved away
            chair(p, cx + rng.uniform(-1, 1), side * rng.uniform(2.8, 3.4), rng.uniform(0, math.tau))
        else:
            chair(p, cx + rng.uniform(-0.2, 0.2), side * 2.1, (0 if side > 0 else math.pi) + rng.uniform(-0.25, 0.25))


def bed(p, width):
    length = 6.6
    p.box("Furn", 0, 0.15, 0, width + 0.3, 0.3, 3.6)
    p.box("Furn", 0, length - 0.1, 0, width + 0.3, 0.25, 2.0)
    for sx in (-1, 1):
        p.box("Furn", sx * width / 2, length / 2, 0.3, 0.2, length - 0.4, 0.7)
    p.box("Furn", 0, length / 2, 0.55, width, length - 0.4, 0.25)
    p.box("Mattress", 0, length / 2 + 0.05, 0.8, width - 0.25, length - 0.6, 0.75, rng.uniform(-0.03, 0.03))
    p.box("Mattress", -width / 4 if width > 3 else 0, 0.95, 1.55, min(1.9, width - 0.6), 1.0, 0.4, rng.uniform(-0.15, 0.15))
    if width > 3:
        p.box("Mattress", width / 4, 1.0, 1.55, 1.9, 1.0, 0.4, rng.uniform(-0.15, 0.15))
    if rng.random() < 0.8:
        # a blanket thrown back, hanging over one side
        side = rng.choice((-1, 1))
        p.box("Blanket", side * 0.2, length * 0.62, 1.55, width + 0.1, length * 0.6, 0.1, rng.uniform(-0.05, 0.05))
        p.box("Blanket", side * (width / 2 + 0.2), length * 0.62, 0.3, 0.1, length * 0.55, 1.3)


def wardrobe(p):
    w, d, h = 3.8, 1.9, 6.6
    p.box("Furn", 0, d / 2, 0.25, w, d, h - 0.25)
    p.box("Furn", 0, d / 2, h, w + 0.25, d + 0.2, 0.25)
    p.box("Dark", 0, d / 2, 0, w - 0.3, d - 0.3, 0.25)
    if rng.random() < 0.5:
        p.box("FurnLight", -w / 4, d + 0.04, 0.45, w / 2 - 0.1, 0.08, h - 0.7)
        # the other door hangs open
        p.obox("FurnLight", (w / 2 + 0.12, d + 0.92, 0.45 + (h - 0.7) / 2), (0.04, 0, 0), (0.12, 0.92, 0), (0, 0, (h - 0.7) / 2))
        p.box("Dark", w / 4, d - 0.02, 0.45, w / 2 - 0.2, 0.04, h - 0.8)
        for k in range(rng.randint(1, 3)):
            p.box("Fabric" if k % 2 else "FabricB", w / 4 + rng.uniform(-0.6, 0.6), d / 2, rng.uniform(1.6, 2.6), 0.2, 1.3, 3.0, rng.uniform(-0.3, 0.3))
    else:
        for sx in (-1, 1):
            p.box("FurnLight", sx * w / 4, d + 0.04, 0.45, w / 2 - 0.1, 0.08, h - 0.7)
    for sx in (-1, 1):
        p.box("Steel", sx * 0.2, d + 0.12, 3.2, 0.1, 0.1, 0.6)


def dresser(p):
    w, d, h = 3.6, 1.6, 3.2
    p.box("Furn", 0, d / 2, 0.2, w, d, h - 0.2)
    p.box("Furn", 0, d / 2 + 0.05, h, w + 0.2, d + 0.15, 0.14)
    rows = 3
    out_row = rng.randrange(rows) if rng.random() < 0.6 else -1
    for r in range(rows):
        z = 0.35 + r * (h - 0.5) / rows
        hh = (h - 0.5) / rows - 0.12
        pull = 1.1 if r == out_row else 0.0
        p.box("FurnLight", 0, d + 0.04 + pull, z, w - 0.3, 0.08, hh)
        if pull:
            p.box("FurnLight", 0, d / 2 + pull, z, w - 0.5, d - 0.1, 0.06)
            for sx in (-1, 1):
                p.box("FurnLight", sx * (w / 2 - 0.3), d / 2 + pull, z, 0.06, d - 0.1, hh * 0.8)
        p.box("Steel", 0, d + 0.12 + pull, z + hh / 2 - 0.05, 0.6, 0.08, 0.1)
    if rng.random() < 0.5:  # a mirror on the wall above it
        p.box("Furn", 0, 0.08, h + 0.6, 2.6, 0.15, 3.0)
        p.box("Screen", 0, 0.17, h + 0.8, 2.2, 0.04, 2.6)


def boxes(p, count):
    for _ in range(count):
        sx, sy, sz = rng.uniform(1.4, 2.6), rng.uniform(1.3, 2.2), rng.uniform(1.0, 2.0)
        lx, ly = rng.uniform(-1.6, 1.6), rng.uniform(1.0, 2.4)
        spin = rng.uniform(-0.4, 0.4)
        z = 0.0
        if rng.random() < 0.35:
            z = rng.uniform(1.0, 2.0)  # stacked on another
            p.box("Box", lx, ly, 0, sx + 0.2, sy + 0.2, z, spin * 0.5)
        if rng.random() < 0.4:
            # opened: four walls, the flaps folded out
            for side in (-1, 1):
                p.box("Box", lx + side * (sx / 2 - 0.04), ly, z, 0.08, sy, sz, spin)
                p.box("Box", lx, ly + side * (sy / 2 - 0.04), z, sx, 0.08, sz, spin)
            p.box("Box", lx, ly, z, sx, sy, 0.06, spin)
            q = Put(p.a, *p.xy(lx, ly), p.z + z + sz, p.yaw + spin)
            q.obox("Box", (0, sy / 2 + 0.5, -0.1), (sx / 2 - 0.05, 0, 0), (0, 0.5, 0.15), (0, 0, 0.03))
            q.obox("Box", (0, -sy / 2 - 0.5, -0.1), (sx / 2 - 0.05, 0, 0), (0, 0.5, -0.15), (0, 0, 0.03))
            q.box("Paper" if rng.random() < 0.5 else "Fabric", 0, 0, -sz * 0.4, sx - 0.3, sy - 0.3, sz * 0.3, rng.uniform(0, 1))
        else:
            p.box("Box", lx, ly, z, sx, sy, sz, spin)
            p.box("Tape", lx, ly, z + sz, 0.35, sy + 0.02, 0.02, spin)


def kitchen_run(p, length, upper=True):
    """Base units with a worktop, a sink in it, a cooker at one end, wall cupboards over."""
    base_h, d = 2.3, 1.9
    p.box("Dark", 0, d / 2 - 0.2, 0, length, d - 0.4, 0.35)
    p.box("Cabinet", 0, d / 2, 0.35, length, d, base_h - 0.35)
    p.box("Worktop", 0, d / 2 + 0.05, base_h, length + 0.1, d + 0.15, 0.16)
    units = max(1, int(length / 1.9))
    uw = length / units
    cooker = rng.randrange(units)
    sink = (cooker + units // 2) % units if units > 1 else -1
    for k in range(units):
        cx = -length / 2 + uw * (k + 0.5)
        if k == cooker:
            p.box("Appliance", cx, d / 2 + 0.02, 0.0, uw - 0.05, d + 0.02, base_h + 0.18)
            p.box("Screen", cx, d + 0.04, 0.5, uw - 0.6, 0.04, 1.2)
            for bx in (-0.4, 0.4):
                for by in (0.5, 1.3):
                    B.cap(p.a, "Dark", p.at(cx + bx, by, base_h + 0.19), Z, 0.3, 8)
            continue
        if rng.random() < 0.2:  # a door off its hinges, lying in front
            p.box("Dark", cx, d - 0.02, 0.5, uw - 0.2, 0.04, base_h - 0.75)
            p.box("Cabinet", cx + rng.uniform(-0.5, 0.5), d + rng.uniform(0.6, 1.5), 0, uw - 0.15, base_h - 0.65, 0.07, rng.uniform(-0.5, 0.5))
        else:
            p.box("Cabinet", cx, d + 0.03, 0.5, uw - 0.12, 0.06, base_h - 0.65)
            p.box("Steel", cx + uw / 2 - 0.4, d + 0.1, base_h - 0.5, 0.1, 0.08, 0.5)
        if k == sink:
            p.box("Steel", cx, d / 2 + 0.1, base_h + 0.16, min(2.2, uw - 0.2), 1.3, 0.04)
            p.box("Dark", cx, d / 2 + 0.1, base_h + 0.17, min(1.9, uw - 0.4), 1.0, 0.03)
            p.tube("Steel", (cx, 0.3, base_h + 0.16), (cx, 0.3, base_h + 1.0), 0.07, 0.07, 6)
            p.tube("Steel", (cx, 0.3, base_h + 1.0), (cx, 0.75, base_h + 0.9), 0.06, 0.05, 6)
    # wall cupboards over most of it, one door hanging
    if upper and rng.random() < 0.8:
        wall_len = length * rng.uniform(0.4, 0.6)
        wx = rng.uniform(-length / 2 + wall_len / 2, length / 2 - wall_len / 2)
        p.box("Cabinet", wx, 0.65, 5.6, wall_len, 1.3, 2.4)
        n = max(1, int(wall_len / 1.8))
        for k in range(n):
            cx = wx - wall_len / 2 + wall_len * (k + 0.5) / n
            if rng.random() < 0.25:
                p.obox("Cabinet", (cx + wall_len / n / 2 + 0.2, 1.7, 6.8), (0.03, 0, 0), (0.25, 0.85, 0), (0, 0, 1.1))
            else:
                p.box("Cabinet", cx, 1.32, 5.7, wall_len / n - 0.12, 0.06, 2.2)


def fridge(p):
    p.box("Appliance", 0, 1.0, 0, 2.3, 2.0, 5.6)
    p.box("Dark", 0, 2.01, 3.7, 2.2, 0.03, 0.06)
    p.box("Steel", 0.85, 2.08, 2.2, 0.12, 0.12, 1.2)
    p.box("Steel", 0.85, 2.08, 4.0, 0.12, 0.12, 0.9)


def washer(p):
    p.box("Appliance", 0, 1.0, 0, 2.2, 2.0, 2.9)
    B.cap(p.a, "Screen", p.at(0, 2.02, 1.4), p.vec(0, 1, 0), 0.7, 12)
    B.tube(p.a, "Steel", p.at(0, 2.0, 1.4), p.at(0, 2.06, 1.4), 0.78, 0.78, 12)


def bathroom(p_tub, p_wc, p_basin):
    p = p_tub
    L, W = 5.4, 2.6
    if p:
        p.box("Ceramic", 0, W / 2, 0, L, W, 0.3)
        for sx in (-1, 1):
            p.box("Ceramic", sx * (L / 2 - 0.15), W / 2, 0.3, 0.3, W, 1.6)
        for sy in (0, 1):
            p.box("Ceramic", 0, 0.15 + sy * (W - 0.3), 0.3, L - 0.6, 0.3, 1.6)
        p.box("Dark", 0, W / 2, 0.3, L - 0.6, W - 0.6, 0.05)
        p.tube("Steel", (-L / 2 + 0.6, 0.15, 1.9), (-L / 2 + 0.6, 0.15, 2.8), 0.06, 0.06, 6)
    q = p_wc
    if q:
        q.box("Ceramic", 0, 0.35, 1.2, 1.5, 0.6, 1.4)
        q.tube("Ceramic", (0, 1.3, 0), (0, 1.3, 1.3), 0.45, 0.62, 10)
        q.box("Ceramic", 0, 1.25, 1.3, 1.3, 1.5, 0.12, rng.uniform(-0.2, 0.2))
    b = p_basin
    if b:
        b.tube("Ceramic", (0, 0.5, 0), (0, 0.5, 2.5), 0.25, 0.3, 8)
        b.box("Ceramic", 0, 0.75, 2.5, 1.9, 1.5, 0.45)
        b.box("Dark", 0, 0.8, 2.96, 1.4, 1.0, 0.02)
        b.box("Furn", 0, 0.1, 4.0, 1.8, 0.2, 2.2)
        b.box("Screen", 0, 0.21, 4.15, 1.5, 0.02, 1.9)


def armchair(p, fabric):
    sofa(p, 3.2, fabric)


def lamp(p):
    p.tube("Steel", (0, 0.6, 0), (0, 0.6, 5.2), 0.07, 0.07, 6)
    B.cap(p.a, "Steel", p.at(0, 0.6, 0.05), Z, 0.5, 8)
    p.tube("Shade", (0, 0.6, 4.6), (0, 0.6, 5.6), 0.8, 0.45, 10)


def washer_or_shelves(p):
    if rng.random() < 0.5:
        washer(p)
    else:
        bookcase(p, books=False)


# ------------------------------------------------------------------ the house

class House:
    """A house, footprint x in [-w, w], y in [-d, d], front wall at y = -d."""

    def __init__(self, asset, w, d, wall, neglect, storeys=2, chimney_side=1, roof_hole=False, ceiling_hole=None,
                 narrow=False):
        self.a, self.w, self.d, self.wall, self.neglect = asset, w, d, wall, neglect
        # a terrace's unit, too narrow to leave a way through by chance: upstairs the front room opens
        # off the stair head (the hall is too narrow to pass the stairwell), and furniture keeps a
        # body's width clear round the chimney breast
        self.narrow = narrow
        self.g0 = 1.6
        self.storey = 10.4
        self.top = self.g0 + self.storey * storeys
        self.t = 0.8
        self.storeys = storeys
        self.side = chimney_side
        self.roof_hole = roof_hole
        self.ceiling_hole = ceiling_hole  # room name on the top floor, or None
        self.pitch = 0.62
        self.over = 1.4
        self.ridge = self.top + d * math.tan(self.pitch)
        self.fl = [self.g0 + self.storey * k for k in range(storeys)]
        self.xi0, self.xi1 = -w + self.t, w - self.t
        self.yi0, self.yi1 = -d + self.t, d - self.t
        self.holes = []  # (floor, axis, pos, lo, hi, zlo, zhi, kind): axis "y" means a line of constant y
        self.keep = {k: [] for k in range(storeys)}  # (x0, y0, x1, y1, tall_only)
        self.broken = []  # (floor, x, y): inside a window with its glass gone
        self.items = {k: [] for k in range(storeys)}  # (x0, y0, x1, y1, height) placed furniture
        self.plan()

    # -------------------------------------------------- plan
    def faces(self):
        a, w, d = self.a, self.w, self.d
        return {
            "S": B.Fr(a, (-w, -d, 0), (0, -1, 0), 2 * w),
            "N": B.Fr(a, (w, d, 0), (0, 1, 0), 2 * w),
            "E": B.Fr(a, (w, -d, 0), (1, 0, 0), 2 * d),
            "W": B.Fr(a, (-w, d, 0), (-1, 0, 0), 2 * d),
        }

    def openings(self, side, width):
        """(u0, u1, v0, v1, kind) per opening on a face."""
        g0, s = self.g0, self.storey
        out = []
        win_w, win_h = 3.6, 6.2
        if side in ("S", "N"):
            cols = [width * f for f in (0.18, 0.4, 0.6, 0.82)] if width > 26 else [width * f for f in (0.25, 0.5, 0.75)]
        else:
            cols = [width * f for f in (0.3, 0.7)]
        for floor in range(self.storeys):
            base = g0 + s * floor
            for k, cx in enumerate(cols):
                if side == "S" and floor == 0 and k == len(cols) // 2:
                    out.append((cx - 2.1, cx + 2.1, base, base + 8.0, "door"))
                    continue
                if side == "N" and floor == 0 and k == 0:
                    out.append((cx - 1.9, cx + 1.9, base, base + 7.8, "door"))
                    continue
                out.append((cx - win_w / 2, cx + win_w / 2, base + 2.6, base + 2.6 + win_h, "window"))
        return out

    def world_span(self, side, u0, u1):
        """A face's u range as (axis, inner face position, lo, hi) in world coordinates."""
        w, d = self.w, self.d
        if side == "S":
            return "y", self.yi0, -w + u0, -w + u1
        if side == "N":
            return "y", self.yi1, w - u1, w - u0
        if side == "E":
            return "x", self.xi1, -d + u0, -d + u1
        return "x", self.xi0, d - u1, d - u0

    def floor_of(self, z):
        return max(k for k in range(self.storeys) if self.fl[k] <= z + 0.01)

    def ceiling(self, k):
        return self.fl[k + 1] - SLAB if k + 1 < self.storeys else self.top - 0.2

    def plan(self):
        w = self.w
        s_holes = self.openings("S", 2 * w)
        door = next(h for h in s_holes if h[4] == "door")
        xd0, xd1 = -w + door[0], -w + door[1]
        wins = [(-w + h[0], -w + h[1]) for h in s_holes if h[4] == "window" and h[2] < self.g0 + self.storey]
        left = max(x1 for x0, x1 in wins if x1 <= xd0)
        right = min(x0 for x0, x1 in wins if x0 >= xd1)
        self.door_front = ((xd0 + xd1) / 2, -self.d)
        n_door = next(h for h in self.openings("N", 2 * w) if h[4] == "door")
        self.door_back = (w - (n_door[0] + n_door[1]) / 2, self.d)
        self.xa = (left + xd0) / 2
        self.xb = right - 0.5
        self.yc = 2.2
        for side, fr in self.faces().items():
            for u0, u1, v0, v1, kind in self.openings(side, fr.w):
                axis, pos, lo, hi = self.world_span(side, u0, u1)
                k = self.floor_of(v0)
                self.holes.append((k, axis, pos, lo, hi, v0, v1, kind))
                if kind == "door":
                    self.keep_zone(k, axis, pos, lo - 0.6, hi + 0.6, 4.5)
                else:
                    self.keep_zone(k, axis, pos, lo, hi, 1.4, tall_only=True)
        if self.storeys > 1:
            self.sx1 = self.xb - PT / 2
            self.sx0 = self.sx1 - 3.0
            self.steps = 13
            self.rise = self.storey / self.steps
            self.going = 1.05
            self.y_top = self.yi0 + 0.6
            self.y_foot = self.y_top + self.going * self.steps
            self.y_open = self.y_foot + self.going - (self.fl[1] - 6.6 - self.g0) / self.rise * self.going
            self.keep[0].append((self.sx0 - 0.4, self.yi0, self.sx1, self.y_foot + 3.5, False))
            self.keep[1].append((self.sx0 - 0.2, self.yi0, self.sx1, self.y_open + 0.3, False))
            self.keep[1].append((self.sx0 - 3.6, self.yi0, self.sx0, self.y_top + 4.6, False))
        # the chimney breast on the gable wall, in the front room
        bx0, bx1 = (self.xi1 - 1.8, self.xi1) if self.side > 0 else (self.xi0, self.xi0 + 1.8)
        self.breast = (bx0, bx1, -1.8, 1.8)
        for k in range(self.storeys):
            self.keep[k].append((min(bx0, bx1) - (2.6 if self.side < 0 else 2.6), -2.6, max(bx0, bx1) + 2.6, 2.0, False)
                                if k == 0 else (bx0 - 0.2, -2.0, bx1 + 0.2, 2.0, False))
            if k > 0 and self.narrow:  # 2.2 clear in front of the breast and along its face
                self.keep[k].append((min(bx0, bx1) - 2.4, -4.0, max(bx0, bx1) + 2.4, 2.0, False))
            # the hall stays a hall
            self.keep[k].append((self.xa + PT / 2, self.yi0, (self.sx0 if self.storeys > 1 else self.xb - PT / 2), self.yi1, False))

    def keep_zone(self, k, axis, pos, lo, hi, depth, tall_only=False):
        if axis == "y":
            self.keep[k].append((lo, pos - depth, hi, pos + depth, tall_only))
        else:
            self.keep[k].append((pos - depth, lo, pos + depth, hi, tall_only))

    def rooms(self, k):
        h = PT / 2
        if self.storeys == 1:
            names = ("living", "kitchen", "bedroom", "bath")
        else:
            names = (("living", "kitchen", "dining", "utility"), ("bedroom", "boxroom", "bath", "bedroom2"))[k]
        return {
            names[0]: (self.xi0, self.xa - h, self.yi0, self.yc - h),
            names[1]: (self.xi0, self.xa - h, self.yc + h, self.yi1),
            names[2]: (self.xb + h, self.xi1, self.yi0, self.yc - h),
            names[3]: (self.xb + h, self.xi1, self.yc + h, self.yi1),
            "hall" if k == 0 else "landing": (self.xa + h, self.xb - h, self.yi0, self.yi1),
        }

    # -------------------------------------------------- outside
    def walls(self):
        t = self.t
        lines_extra = list(self.fl[1:])
        for side, fr in self.faces().items():
            holes = self.openings(side, fr.w)
            lines = sorted({0.0, self.top, *lines_extra, *(h[2] for h in holes), *(h[3] for h in holes)})
            rows = []
            for v0, v1 in zip(lines, lines[1:]):
                spans = [(h[0], h[1]) for h in holes if h[2] <= v0 + 1e-6 and h[3] >= v1 - 1e-6]
                rows.append((v0, v1, spans))
            fr.wall(self.wall, self.top, rows, foot=0.0)
            inner = B.Fr(self.a, fr.p(fr.w, 0, -t), -fr.n, fr.w)
            inner_rows = [(v0, v1, [(fr.w - b, fr.w - a) for a, b in spans]) for v0, v1, spans in rows]
            for k in range(self.storeys):
                z0, z1 = self.fl[k], self.ceiling(k)
                clipped = [(max(v0, z0), min(v1, z1), spans) for v0, v1, spans in inner_rows if v1 > z0 + 1e-6 and v0 < z1 - 1e-6]
                mat = "WallA" if k == 0 else "WallB"
                inner.wall(mat, z1, clipped, foot=z0)
                # skirting, except across the door openings
                doors = sorted((fr.w - h[1], fr.w - h[0]) for h in holes if h[4] == "door" and abs(h[2] - z0) < 0.1)
                u = t
                for d0, d1 in doors + [(fr.w - t, fr.w)]:
                    if d0 > u:
                        inner.box("Trim", u, d0, z0, z0 + 0.6, 0, 0.09)
                    u = d1
                self.decay(inner, t, fr.w - t, z0, z1, [(fr.w - h[1], fr.w - h[0], h[2], h[3]) for h in holes], k)
            for u0, u1, v0, v1, kind in holes:
                fr.reveal(self.wall, u0, u1, v0, v1, t)
                iu0, iu1 = fr.w - u1, fr.w - u0
                if kind == "window":
                    condition = B.pick_condition(self.neglect)
                    B.sash(fr, u0, u1, v0, v1, t * 0.7, "Trim", condition, B.pick_dressing())
                    fr.box("Trim", u0 - 0.35, u1 + 0.35, v0 - 0.28, v0, 0, 0.5)
                    fr.box("Trim", u0 - 0.3, u1 + 0.3, v1, v1 + 0.45, 0, 0.18)
                    fr.box("Trim", u0 - 0.32, u0, v0, v1, 0, 0.14)
                    fr.box("Trim", u1, u1 + 0.32, v0, v1, 0, 0.14)
                    # inside: a window board, an architrave and, under some, a radiator
                    inner.box("Trim", iu0 - 0.3, iu1 + 0.3, v0 - 0.12, v0, 0, 0.5)
                    inner.box("Trim", iu0 - 0.36, iu0, v0, v1 + 0.36, 0, 0.08)
                    inner.box("Trim", iu1, iu1 + 0.36, v0, v1 + 0.36, 0, 0.08)
                    inner.box("Trim", iu0 - 0.36, iu1 + 0.36, v1, v1 + 0.36, 0, 0.08)
                    if rng.random() < 0.45:
                        z = v0 - 2.6
                        n = int((iu1 - iu0) / 0.36)
                        for f in range(n):
                            fu = iu0 + 0.1 + f * (iu1 - iu0 - 0.2) / n
                            inner.box("Radiator", fu, fu + 0.22, z + 0.5, z + 2.1, 0.25, 0.65)
                        inner.box("Steel", iu0, iu0 + 0.15, z + 0.2, z + 0.5, 0.35, 0.5)
                    if condition in ("missing", "holed"):
                        axis, pos, lo, hi = self.world_span(side, u0, u1)
                        k = self.floor_of(v0)
                        cx = (lo + hi) / 2
                        inward = 2.0
                        if axis == "y":
                            self.broken.append((k, cx, pos + (inward if pos < 0 else -inward)))
                        else:
                            self.broken.append((k, pos + (inward if pos < 0 else -inward), cx))
                else:
                    self.door(fr, u0, u1, v0, v1, side)
            fr.box("Concrete", -0.1, fr.w + 0.1, 0, self.g0, 0, 0.35)
            if self.wall == "Clapboard":
                fr.box("Trim", 0, 0.55, self.g0, self.top, 0, 0.18)
                fr.box("Trim", fr.w - 0.55, fr.w, self.g0, self.top, 0, 0.18)
            fr.box("Trim", 0, fr.w, self.top - 0.7, self.top, 0, 0.2)
            if self.storeys > 1:
                fr.box("Trim", 0, fr.w, self.g0 + self.storey - 0.25, self.g0 + self.storey + 0.2, 0, 0.16)
            # colliders: the wall full height, open only at its doors
            doors = sorted((h[0], h[1], h[3]) for h in holes if h[4] == "door")
            u = 0.0
            for d0, d1, dtop in doors + [(fr.w, fr.w, 0)]:
                if d0 > u:
                    self.wall_solid(fr, u, d0, 0, self.top)
                if d1 > d0:
                    self.wall_solid(fr, d0, d1, dtop, self.top)
                u = d1

    def wall_solid(self, fr, u0, u1, v0, v1):
        a, b = fr.p(u0, v0, 0), fr.p(u1, v1, -self.t)
        solid(self.a, min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), v0, v1)

    def door(self, fr, u0, u1, v0, v1, side):
        t = self.t
        fr.box("Trim", u0 - 0.7, u0, v0, v1, 0, 0.3)
        fr.box("Trim", u1, u1 + 0.7, v0, v1, 0, 0.3)
        fr.box("Trim", u0 - 0.9, u1 + 0.9, v1, v1 + 0.7, 0, 0.38)
        fr.box("Trim", u0 - 1.1, u1 + 1.1, v1 + 0.7, v1 + 0.95, 0, 0.6)
        fr.box("Concrete", u0, u1, v0 - 0.05, v0 + 0.05, -t, 0.3)  # the threshold
        # the door stands open into the house, panelled, hung on the left
        lw, lh = u1 - u0 - 0.16, v1 - v0 - 0.1
        swing = math.radians(rng.uniform(75, 95))
        hinge = fr.p(u0 + 0.1, v0, -t)
        along = fr.u * math.cos(swing) - fr.n * math.sin(swing)
        normal = Z.cross(along)
        c = hinge + along * (lw / 2) + Z * (lh / 2 + 0.05)
        obox(self.a, "Door", c, along * (lw / 2), normal * 0.1, Z * (lh / 2))
        for row in range(3):
            for col in range(2):
                pu = -lw / 2 + 0.35 + (col + 0.5) * (lw - 0.7) / 2
                pv = -lh / 2 + 0.5 + (row + 0.5) * (lh - 1.0) / 3
                for sgn in (-1, 1):
                    obox(self.a, "Door", c + along * pu + Z * pv + normal * sgn * 0.12, along * ((lw - 0.7) / 4 - 0.12), normal * 0.03, Z * ((lh - 1.0) / 6 - 0.12))
        B.block(self.a, "Steel", tuple(c + along * (lw / 2 - 0.5) + normal * 0.18), (0.12, 0.12, 0.12))
        if side == "S":
            self.porch(fr, u0, u1, v0)

    def porch(self, fr, u0, u1, v0):
        cx = (u0 + u1) / 2
        for k in range(3):
            z = self.g0 * (k + 1) / 3
            fr.box("Concrete", cx - 3.2 - (2 - k) * 0.2, cx + 3.2 + (2 - k) * 0.2, 0, z, 0, 1.0 + (2 - k) * 1.0)
            a, b = fr.p(cx - 3.2, 0, 0), fr.p(cx + 3.2, z, 1.0 + (2 - k) * 1.0)
            solid(self.a, min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), 0, z)
        top = v0 + 9.8
        for side in (-1, 1):
            bx = cx + side * 2.9
            fr.box("Trim", bx - 0.15, bx + 0.15, top - 2.2, top - 0.2, 0, 1.6)
            B.tube(self.a, "Trim", fr.p(bx, top - 2.0, 0.2), fr.p(bx, top - 0.4, 1.5), 0.1, 0.1, 4)
        p = fr.p
        l, r = cx - 3.6, cx + 3.6
        ridge_h, eave_h = top + 1.6, top
        out = 2.6
        inside = p(cx, top - 1, 0.5)
        quad(self.a, "Shingles", [p(l, eave_h, 0), p(cx, ridge_h, 0), p(cx, ridge_h, out), p(l, eave_h, out)], inside)
        quad(self.a, "Shingles", [p(cx, ridge_h, 0), p(r, eave_h, 0), p(r, eave_h, out), p(cx, ridge_h, out)], inside)
        tri(self.a, "Trim", p(l, eave_h, out), p(cx, ridge_h, out), p(r, eave_h, out), inside)

    def slope_z(self, y, top=True):
        z = self.ridge - abs(y) * math.tan(self.pitch)
        return z + 0.45 if top else z

    def roof(self, gable_over=1.2):
        a, w, d, top, pitch, over = self.a, self.w, self.d, self.top, self.pitch, self.over
        ridge = self.ridge
        th = 0.45
        x0, x1 = -w - gable_over, w + gable_over
        hole = None
        if self.roof_hole:
            hx0 = self.xi0 + 3.0 if self.ceiling_hole in ("bedroom", "living") else self.xi1 - 8.0
            hole = (-1, hx0, hx0 + 5.0, 0.3, 0.72)  # slope, x range, fraction of the slope from the eave
        for s in (-1, 1):
            eave_y = s * (d + over)
            eave_z = top - over * math.tan(pitch)

            def P(x, f, up):
                y = eave_y * (1 - f)
                return (x, y, (eave_z + (th if up else 0)) * (1 - f) + (ridge + (th if up else 0)) * f)

            pieces = [(x0, x1, 0.0, 1.0)]
            if hole and hole[0] == s:
                _, hx0, hx1, f0, f1 = hole
                pieces = [(x0, hx0, 0.0, 1.0), (hx1, x1, 0.0, 1.0), (hx0, hx1, 0.0, f0), (hx0, hx1, f1, 1.0)]
            for px0, px1, f0, f1 in pieces:
                quad(a, "Shingles", [P(px0, f0, True), P(px1, f0, True), P(px1, f1, True), P(px0, f1, True)], (0, 0, top))
                quad(a, "Trim", [P(px0, f0, False), P(px1, f0, False), P(px1, f1, False), P(px0, f1, False)], (0, 0, ridge + 10))
            if hole and hole[0] == s:
                self.roof_breach(P, hole)
            # moss and dark weathering on the shingles, heavier on the north slope and near the eave
            n = Vector((0, s * math.sin(pitch), math.cos(pitch)))
            for _ in range(int((4 if s > 0 else 2) * self.neglect)):
                f = rng.uniform(0.02, 0.6)
                fx = rng.uniform(x0 + 2, x1 - 2)
                size = rng.uniform(3, 7)
                if hole and hole[0] == s and hole[1] - size < fx < hole[2] + size:
                    continue
                c = Vector(P(fx, f, True)) + n * 0.05
                along = (Vector(P(fx, min(1.0, f + 0.1), True)) - Vector(P(fx, f, True))).normalized()
                cell = GRIME["algae"] if rng.random() < 0.65 else GRIME["stain"]
                X = Vector((size / 2, 0, 0))
                pts = [c - X - along * size / 2, c + X - along * size / 2, c + X + along * size / 2, c - X + along * size / 2]
                ua, ub, uc, ud = cell
                uvs = [(ua, ub), (uc, ub), (uc, ud), (ua, ud)]
                if (pts[1] - pts[0]).cross(pts[2] - pts[1]).dot(n) < 0:
                    pts, uvs = [pts[1], pts[0], pts[3], pts[2]], [uvs[1], uvs[0], uvs[3], uvs[2]]
                B.add(a, "Grime", [tuple(q) for q in pts], uvs)
            quad(a, "Trim", [(x0, eave_y, eave_z - 0.5), (x1, eave_y, eave_z - 0.5), (x1, eave_y, eave_z + th), (x0, eave_y, eave_z + th)], (0, 0, top))
            gy = eave_y + s * 0.32
            sag = self.neglect >= 1.4 and s == -1
            xm = x1 - 7.3 if sag else (x0 + x1) / 2
            self.gutter(s, gy, eave_z, x0 + 0.3, xm, 0.0, 0.0)
            self.gutter(s, gy, eave_z, xm + (0.15 if sag else 0), x1 - 0.3, 0.0, 4.8 if sag else 0.0)
            for _ in range(rng.randint(1, 3)):  # weeds in the gutter
                gx = rng.uniform(x0 + 1, x1 - 1)
                if sag and gx > xm:
                    continue
                self.tuft((gx, gy, eave_z - 0.45), rng.uniform(0.9, 1.6))
            for x in (-w + 0.6, w - 0.6):
                B.tube(a, "Gutter", (x, gy, eave_z - 0.5), (x, s * (d + 0.35), eave_z - 1.6), 0.16, 0.16, 6)
                B.tube(a, "Gutter", (x, s * (d + 0.35), eave_z - 1.6), (x, s * (d + 0.35), 0.4), 0.16, 0.16, 6)
                B.tube(a, "Gutter", (x, s * (d + 0.35), 0.4), (x, s * (d + 0.9), 0.1), 0.16, 0.16, 6)
            for x in (x0, x1):
                quad(a, "Trim", [(x, eave_y, eave_z), (x, eave_y, eave_z + th), (x, 0, ridge + th), (x, 0, ridge)], (0, 0, top))
            # rafters under the slope, seen from the attic and through the holes
            x = -w + 1.2
            while x < w - 1.0:
                y0, y1 = s * (d - 0.5), 0.0
                p0 = Vector((x, y0, self.slope_z(y0, False) - 0.3))
                p1 = Vector((x, y1, ridge - 0.3))
                along = p1 - p0
                up = along.cross(Vector((1, 0, 0))).normalized()
                if up.z < 0:
                    up = -up
                obox(a, "Beam", (p0 + p1) / 2, along / 2, Vector((0.15, 0, 0)), up * 0.28)
                x += 2.4
        B.block(a, "Beam", (0, 0, ridge - 0.45), (2 * w, 0.35, 0.6))
        B.block(a, "Shingles", (0, 0, ridge + th + 0.1), (2 * w + 2 * gable_over, 0.9, 0.3))
        for x, side in ((-w, -1), (w, 1)):
            tri(a, self.wall, (x, -d, top), (x, d, top), (x, 0, ridge), (0, 0, top))
            # the gable's inside face, dark, for the attic
            tri(a, "Room", (x - side * self.t, -d, top), (x - side * self.t, d, top), (x - side * self.t, 0, ridge), (x + side * 5, 0, top))
            for s in (-1, 1):
                B.tube(a, "Trim", (x + side * gable_over, s * (d + over), top - over * math.tan(pitch) + 0.1), (x + side * gable_over, 0, ridge + 0.1), 0.22, 0.22, 4)
        solid(a, -w, w, -d, d, top - 0.2, ridge * 0.7 + top * 0.3)

    def roof_breach(self, P, hole):
        """Where the roof has fallen in: the deck's broken edges, battens across, loose shingles."""
        a = self.a
        s, hx0, hx1, f0, f1 = hole
        for (xa, fa), (xb, fb) in (((hx0, f0), (hx1, f0)), ((hx1, f1), (hx0, f1)), ((hx0, f1), (hx0, f0)), ((hx1, f0), (hx1, f1))):
            pts = [P(xa, fa, True), P(xb, fb, True), P(xb, fb, False), P(xa, fa, False)]
            B.add(a, "Beam", pts, [(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
            B.add(a, "Beam", pts[::-1], [(0, 0.1), (1, 0.1), (1, 0), (0, 0)])
        f = f0 + 0.04
        while f < f1:
            if rng.random() < 0.7:
                p0, p1 = Vector(P(hx0 - 0.3, f, True)), Vector(P(hx1 + 0.3, f, True))
                broken = rng.random() < 0.3
                if broken:
                    p1 = p0 + (p1 - p0) * rng.uniform(0.3, 0.7) + Vector((0, 0, -rng.uniform(0.3, 1.2)))
                along = (p1 - p0)
                n = Vector((0, s * math.sin(self.pitch), math.cos(self.pitch)))
                obox(a, "Beam", (p0 + p1) / 2 - n * 0.2, along / 2, n.cross(along.normalized()) * 0.12, n * 0.06)
            f += 0.07
        for _ in range(rng.randint(5, 9)):
            fx = rng.choice((rng.uniform(hx0 - 1.2, hx0 + 0.4), rng.uniform(hx1 - 0.4, hx1 + 1.2)))
            ff = rng.uniform(f0 - 0.08, f1 + 0.08)
            c = Vector(P(fx, ff, True))
            spin = rng.uniform(0, math.tau)
            X = Vector((math.cos(spin), math.sin(spin) * 0.8, rng.uniform(-0.2, 0.3))) * 0.7
            Y = Vector((-math.sin(spin), math.cos(spin) * 0.8, rng.uniform(-0.1, 0.4))) * 0.5
            obox(a, "Shingles", c + Vector((0, 0, 0.1)), X, Y, X.cross(Y).normalized() * 0.05)

    def gutter(self, s, gy, eave_z, xa, xb, drop_a, drop_b):
        for k in range(8):
            q0, q1 = math.pi * k / 8, math.pi * (k + 1) / 8

            def at(x, q, drop):
                return (x, gy + s * math.cos(q) * 0.3 + s * drop * 0.2, eave_z - 0.3 - math.sin(q) * 0.3 - drop)

            quad(self.a, "Gutter", [at(xa, q0, drop_a), at(xb, q0, drop_b), at(xb, q1, drop_b), at(xa, q1, drop_a)], (0, gy, eave_z + 1))

    def tuft(self, base, height):
        """A clump of grass: three crossed alpha cards."""
        bx, by, bz = base
        for k in range(3):
            ang = k * math.pi / 3 + rng.uniform(-0.2, 0.2)
            dx, dy = math.cos(ang) * height * 0.45, math.sin(ang) * height * 0.45
            lean = Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0))
            pts = [(bx - dx, by - dy, bz), (bx + dx, by + dy, bz), tuple(Vector((bx + dx, by + dy, bz + height)) + lean), tuple(Vector((bx - dx, by - dy, bz + height)) + lean)]
            B.add(self.a, "Blades", pts, [(0, 0), (1, 0), (1, 1), (0, 1)])

    def chimney(self):
        a, w, top, side = self.a, self.w, self.top, self.side
        x = side * (w - 1.7)
        ridge = self.ridge
        B.block(a, self.wall, (x, 0, (top + ridge + 4) / 2), (2.6, 2.4, ridge + 4 - top))
        B.block(a, "Concrete", (x, 0, ridge + 4.15), (3.0, 2.8, 0.3))
        for k in (-0.55, 0.55):
            B.tube(a, "Concrete", (x + k, 0, ridge + 4.3), (x + k, 0, ridge + 5.3), 0.32, 0.26, 8)
            B.cap(a, "Dark", (x + k, 0, ridge + 5.3), Z, 0.22, 8)

    # -------------------------------------------------- inside
    def floors(self):
        a = self.a
        xi0, xi1, yi0, yi1 = self.xi0, self.xi1, self.yi0, self.yi1
        z = self.g0
        B.add(a, "Floor", [(xi0, yi0, z), (xi1, yi0, z), (xi1, yi1, z), (xi0, yi1, z)],
              [(xi0 / 10, yi0 / 10), (xi1 / 10, yi0 / 10), (xi1 / 10, yi1 / 10), (xi0 / 10, yi1 / 10)])
        solid(a, -self.w, self.w, -self.d, self.d, 0, self.g0)
        for k in range(1, self.storeys):
            z = self.fl[k]
            rects = [(xi0, self.sx0, yi0, yi1), (self.sx1, xi1, yi0, yi1), (self.sx0, self.sx1, yi0, self.y_top), (self.sx0, self.sx1, self.y_open, yi1)]
            for x0, x1, y0, y1 in rects:
                B.add(a, "Floor", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
                      [(x0 / 10, y0 / 10), (x1 / 10, y0 / 10), (x1 / 10, y1 / 10), (x0 / 10, y1 / 10)])
                zb = z - SLAB
                B.add(a, "Ceiling", [(x0, y1, zb), (x1, y1, zb), (x1, y0, zb), (x0, y0, zb)], [(0, 1), (1, 1), (1, 0), (0, 0)])
                solid(a, x0, x1, y0, y1, zb, z)
            # the opening's edges
            for (x0, y0), (x1, y1) in (((self.sx0, self.y_top), (self.sx1, self.y_top)), ((self.sx1, self.y_open), (self.sx0, self.y_open)),
                                       ((self.sx0, self.y_open), (self.sx0, self.y_top)), ((self.sx1, self.y_top), (self.sx1, self.y_open))):
                B.add(a, "Floor", [(x0, y0, z), (x1, y1, z), (x1, y1, z - SLAB), (x0, y0, z - SLAB)], [(0, 0), (1, 0), (1, 0.05), (0, 0.05)])
        self.top_ceiling()

    def top_ceiling(self):
        a = self.a
        z = self.top - 0.2
        xi0, xi1, yi0, yi1 = self.xi0, self.xi1, self.yi0, self.yi1
        pieces = [(xi0, xi1, yi0, yi1)]
        hole = None
        if self.ceiling_hole:
            rx0, rx1, ry0, ry1 = self.rooms(self.storeys - 1)[self.ceiling_hole]
            if self.roof_hole:
                hx0 = (xi0 + 3.0 if self.ceiling_hole in ("bedroom", "living") else xi1 - 8.0)
                hole = (max(rx0 + 0.6, hx0 + 0.4), min(rx1 - 0.6, hx0 + 4.6), max(ry0 + 0.6, -7.6), min(ry1 - 0.6, -3.2))
            else:
                cx, cy = (rx0 + rx1) / 2 + rng.uniform(-1, 1), (ry0 + ry1) / 2 + rng.uniform(-1, 1)
                hole = (cx - 2.2, cx + 2.2, cy - 1.8, cy + 1.8)
            hx0, hx1, hy0, hy1 = hole
            pieces = [(xi0, hx0, yi0, yi1), (hx1, xi1, yi0, yi1), (hx0, hx1, yi0, hy0), (hx0, hx1, hy1, yi1)]
            self.hole = hole
        for x0, x1, y0, y1 in pieces:
            B.add(a, "Ceiling", [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], [(0, 1), (1, 1), (1, 0), (0, 0)])
            B.add(a, "Room", [(x0, y0, z + 0.05), (x1, y0, z + 0.05), (x1, y1, z + 0.05), (x0, y1, z + 0.05)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        if hole:
            hx0, hx1, hy0, hy1 = hole
            k = self.storeys - 1
            fz = self.fl[k]
            # broken laths hanging from the hole's edges, plaster and dust under it
            for _ in range(rng.randint(5, 8)):
                along_x = rng.random() < 0.5
                if along_x:
                    x = rng.uniform(hx0 + 0.3, hx1 - 0.3)
                    y = rng.choice((hy0, hy1))
                    p0 = Vector((x, y, z))
                    p1 = p0 + Vector((rng.uniform(-0.4, 0.4), (1 if y == hy0 else -1) * rng.uniform(0.3, 1.2), -rng.uniform(1.0, 2.6)))
                else:
                    y = rng.uniform(hy0 + 0.3, hy1 - 0.3)
                    x = rng.choice((hx0, hx1))
                    p0 = Vector((x, y, z))
                    p1 = p0 + Vector(((1 if x == hx0 else -1) * rng.uniform(0.3, 1.2), rng.uniform(-0.4, 0.4), -rng.uniform(1.0, 2.6)))
                along = p1 - p0
                side = along.cross(Z).normalized() * 0.18 if abs(along.normalized().z) < 0.99 else Vector((0.18, 0, 0))
                obox(a, "Beam", (p0 + p1) / 2, along / 2, side, along.cross(side).normalized() * 0.03)
            for (x0, y0), (x1, y1) in (((hx0, hy0), (hx1, hy0)), ((hx1, hy1), (hx0, hy1)), ((hx0, hy1), (hx0, hy0)), ((hx1, hy0), (hx1, hy1))):
                B.add(a, "Beam", [(x0, y0, z), (x1, y1, z), (x1, y1, z + 0.3), (x0, y0, z + 0.3)], [(0, 0), (1, 0), (1, 0.05), (0, 0.05)])
            cx, cy = (hx0 + hx1) / 2, (hy0 + hy1) / 2
            flat(a, "Clutter", CLUTTER["plaster"], cx, cy, fz + 0.03, 7.0, 7.0, rng.uniform(0, math.tau))
            for _ in range(rng.randint(10, 16)):
                r = rng.uniform(0, 2.4)
                ang = rng.uniform(0, math.tau)
                s = rng.uniform(0.4, 1.4)
                B.block(a, "Ceiling", (cx + math.cos(ang) * r, cy + math.sin(ang) * r, fz + 0.08), (s, s * rng.uniform(0.5, 1), 0.14), yaw=rng.uniform(0, math.pi))
            for _ in range(rng.randint(2, 4)):  # lath and joist ends fallen on the heap
                ang = rng.uniform(0, math.pi)
                B.block(a, "Beam", (cx + rng.uniform(-1.5, 1.5), cy + rng.uniform(-1.5, 1.5), fz + 0.2), (rng.uniform(2, 4), 0.25, 0.12), yaw=ang)

    def stair(self):
        if self.storeys < 2:
            return
        a = self.a
        sx0, sx1 = self.sx0, self.sx1
        g0, rise, going = self.g0, self.rise, self.going
        cx = (sx0 + sx1) / 2
        width = sx1 - sx0
        for i in range(self.steps):
            zt = g0 + rise * (i + 1)
            yb = self.y_foot - going * i  # the tread's front, toward the climber
            B.block(a, "Stair", (cx, yb - going / 2 - 0.05, zt - 0.07), (width, going + 0.18, 0.14))
            B.block(a, "Trim", (cx, yb + 0.02, zt - rise / 2 - 0.07), (width - 0.1, 0.06, rise - 0.12))
        # stringers on both sides, a soffit underneath
        lo = Vector((0, self.y_foot + going, g0))
        hi = Vector((0, self.y_top + going, self.fl[1]))
        along = hi - lo
        up = along.cross(Vector((1, 0, 0))).normalized()
        if up.z < 0:
            up = -up
        for x, mat in ((sx0 + 0.1, "Trim"), (sx1 - 0.1, "Trim")):
            c = (lo + hi) / 2 + Vector((x, 0, 0)) - up * 0.1
            obox(a, mat, c, along / 2, Vector((0.12, 0, 0)), up * 0.55)
        obox(a, "Ceiling", (lo + hi) / 2 + Vector((cx, 0, 0)) - up * 0.75, along / 2, Vector((width / 2, 0, 0)), up * 0.06)
        # handrail, balusters and newels on the open side, stopping short of the top for the way off
        stop_y = self.y_top + 4.4
        rail = 3.2

        def surface(y):
            return g0 + rise * (self.y_foot + going - y) / going

        foot = Vector((sx0 + 0.15, self.y_foot + 0.2, g0))
        B.block(a, "Furn", (foot.x, foot.y, g0 + 2.0), (0.5, 0.5, 4.0))
        B.block(a, "Furn", (foot.x, foot.y, g0 + 4.1), (0.62, 0.62, 0.2))
        top_post = Vector((sx0 + 0.15, stop_y, surface(stop_y)))
        B.block(a, "Furn", (top_post.x, top_post.y, (top_post.z + self.fl[1] + rail + 0.6) / 2), (0.5, 0.5, self.fl[1] + rail + 0.6 - top_post.z))
        r0 = Vector((sx0 + 0.15, self.y_foot + 0.2, surface(self.y_foot + 0.2) + rail))
        r1 = Vector((sx0 + 0.15, stop_y, surface(stop_y) + rail))
        B.tube(a, "Furn", r0, r1, 0.16, 0.16, 6)
        y = self.y_foot - 0.3
        while y > stop_y + 0.3:
            if rng.random() > 0.08 * self.neglect:  # a few kicked out
                B.block(a, "Trim", (sx0 + 0.15, y, (surface(y) + surface(y) + rail) / 2), (0.14, 0.14, rail))
            y -= 0.55
        # the landing's balustrade round the stairwell
        z = self.fl[1]
        runs = [((sx0 - 0.1, stop_y), (sx0 - 0.1, self.y_open + 0.1)), ((sx0 - 0.1, self.y_open + 0.1), (sx1, self.y_open + 0.1))]
        for (xa, ya), (xb, yb) in runs:
            B.tube(a, "Furn", (xa, ya, z + rail), (xb, yb, z + rail), 0.16, 0.16, 6)
            length = math.hypot(xb - xa, yb - ya)
            n = int(length / 0.55)
            for k in range(1, n):
                f = k / n
                if rng.random() > 0.08 * self.neglect:
                    B.block(a, "Trim", (xa + (xb - xa) * f, ya + (yb - ya) * f, z + rail / 2), (0.14, 0.14, rail))
            solid(a, min(xa, xb) - 0.15, max(xa, xb) + 0.15, min(ya, yb) - 0.15, max(ya, yb) + 0.15, z, z + rail + 0.2)
        B.block(a, "Furn", (sx0 - 0.1, self.y_open + 0.1, z + 2.0), (0.5, 0.5, 4.0))
        # one ramp collider up the nosings, and the top tread
        c = (lo + hi) / 2 + Vector((cx, 0, 0)) - up * 0.3
        colliders.append((a, tuple(c), (width, along.length, 0.6), math.atan2(rise, going)))
        solid(a, sx0, sx1, self.y_top - 0.1, self.y_top + going, self.fl[1] - 0.6, self.fl[1])

    def partition(self, k, axis, pos, a0, a1, doors, mat):
        """An inside wall: axis "x" runs along X at y = pos, "y" along Y at x = pos, from a0 to a1,
        floor to ceiling, with doorways at the given centres."""
        a = self.a
        h = PT / 2
        z0, z1 = self.fl[k], self.ceiling(k)
        if axis == "y":
            frames = [(B.Fr(a, (pos + h, a0, 0), (1, 0, 0), a1 - a0), lambda c: c - a0), (B.Fr(a, (pos - h, a1, 0), (-1, 0, 0), a1 - a0), lambda c: a1 - c)]
        else:
            frames = [(B.Fr(a, (a1, pos + h, 0), (0, 1, 0), a1 - a0), lambda c: a1 - c), (B.Fr(a, (a0, pos - h, 0), (0, -1, 0), a1 - a0), lambda c: c - a0)]
        line = "x" if axis == "y" else "y"
        for c in doors:
            self.holes.append((k, line, pos, c - DW / 2, c + DW / 2, z0, z0 + DH, "door"))
            self.keep_zone(k, line, pos, c - DW / 2 - 0.4, c + DW / 2 + 0.4, 3.6)
        for n, (fr, conv) in enumerate(frames):
            holes = sorted(tuple(sorted((conv(c - DW / 2), conv(c + DW / 2)))) for c in doors)
            fr.wall(mat, z1, [(z0, z0 + DH, holes)], foot=z0)
            if n == 0:
                for u0, u1 in holes:
                    fr.reveal("Trim", u0, u1, z0 - 0.05, z0 + DH, PT)
            for u0, u1 in holes:
                fr.box("Trim", u0 - 0.36, u0, z0, z0 + DH + 0.36, 0, 0.08)
                fr.box("Trim", u1, u1 + 0.36, z0, z0 + DH + 0.36, 0, 0.08)
                fr.box("Trim", u0 - 0.36, u1 + 0.36, z0 + DH, z0 + DH + 0.36, 0, 0.08)
            u = 0.0
            for u0, u1 in holes + [(fr.w, fr.w)]:
                if u0 - 0.36 > u:
                    fr.box("Trim", u, u0 - 0.36 if u0 < fr.w else u0, z0, z0 + 0.6, 0, 0.09)
                u = u1 + 0.36
            self.decay(fr, 0.0, fr.w, z0, z1, [(u0, u1, z0, z0 + DH) for u0, u1 in holes], k)
        # one door of the house's inside doors still hangs, open
        if doors and rng.random() < 0.35:
            c = doors[0]
            fr, conv = frames[rng.randrange(2)]
            u0, u1 = sorted((conv(c - DW / 2), conv(c + DW / 2)))
            swing = math.radians(rng.uniform(60, 100))
            hinge = fr.p(u0 + 0.05, z0, 0)
            along = fr.u * math.cos(swing) + fr.n * math.sin(swing)
            normal = Z.cross(along)
            lw, lh = DW - 0.1, DH - 0.1
            cc = hinge + along * (lw / 2) + Z * (lh / 2 + 0.05)
            obox(a, "Trim", cc, along * (lw / 2), normal * 0.08, Z * (lh / 2))
            for row in range(2):
                pv = -lh / 2 + 0.7 + (row + 0.5) * (lh - 1.4) / 2
                for sgn in (-1, 1):
                    obox(a, "Trim", cc + Z * pv + normal * sgn * 0.09, along * (lw / 2 - 0.45), normal * 0.02, Z * ((lh - 1.4) / 4 - 0.2))
        # colliders
        cuts = sorted((c - DW / 2, c + DW / 2) for c in doors)
        lo = a0
        for c0, c1 in cuts + [(a1, a1)]:
            if c0 > lo:
                if axis == "y":
                    solid(a, pos - h, pos + h, lo, c0, z0, z1)
                else:
                    solid(a, lo, c0, pos - h, pos + h, z0, z1)
            lo = c1  # nothing over the doorways: the gap to the ceiling is too low to pass

    def partitions(self):
        h = PT / 2
        for k in range(self.storeys):
            mat = "WallA" if k == 0 else "WallB"
            west_doors = [(self.yi0 + self.yc - h) / 2, (self.yc + h + self.yi1) / 2]
            if k == 1 and self.narrow:
                west_doors[0] = self.yi0 + DW / 2 + 0.4
            self.partition(k, "y", self.xa, self.yi0, self.yi1, west_doors, mat)
            self.partition(k, "y", self.xb, self.yi0, self.yi1, [self.yi1 - 2.6], mat)
            self.partition(k, "x", self.yc, self.xi0, self.xa - h, [(self.xi0 + self.xa - h) / 2 + rng.uniform(-1, 1)], mat)
            self.partition(k, "x", self.yc, self.xb + h, self.xi1, [(self.xb + h + self.xi1) / 2], mat)

    def fireplace(self):
        a = self.a
        bx0, bx1, by0, by1 = self.breast
        inward = -1 if self.side > 0 else 1  # the breast's face looks into the room
        face_x = bx0 if self.side > 0 else bx1
        for k in range(self.storeys):
            z0, z1 = self.fl[k], self.ceiling(k)
            mat = "WallA" if k == 0 else "WallB"
            B.block(a, mat, ((bx0 + bx1) / 2, 0, (z0 + z1) / 2), (bx1 - bx0, by1 - by0, z1 - z0))
            solid(a, bx0, bx1, by0, by1, z0, z1)
            big = k == 0
            ow, oh = (2.4, 2.6) if big else (1.8, 2.0)
            fx = face_x + inward * 0.02
            # the opening, its sooty firebox, a surround and mantel, a hearth
            B.block(a, "Dark", (fx - inward * 0.5, 0, z0 + oh / 2 + 0.2), (1.0, ow, oh))
            B.block(a, "Hearth", (face_x + inward * 0.9, 0, z0 + 0.1), (1.8, ow + 2.4, 0.2))
            for sy in (-1, 1):
                B.block(a, "Mantel", (fx + inward * 0.12, sy * (ow / 2 + 0.4), z0 + (oh + 0.2) / 2 + 0.1), (0.25, 0.8, oh + 0.2))
            B.block(a, "Mantel", (fx + inward * 0.12, 0, z0 + oh + 0.55), (0.25, ow + 1.6, 0.7))
            B.block(a, "Mantel", (fx + inward * 0.35, 0, z0 + oh + 0.95), (0.7, ow + 2.2, 0.14))
            fr = B.Fr(a, (fx, by0 if inward > 0 else by1, 0), (inward, 0, 0), by1 - by0)
            fr.rect("Grime", (by1 - by0) / 2 - ow / 2, (by1 - by0) / 2 + ow / 2, z0 + oh + 1.0, z0 + oh + 3.6, 0.03, GRIME["streak"])
            if big:
                # ash and a few things on the mantel
                flat(a, "Clutter", CLUTTER["stain"], face_x + inward * 1.0, 0, z0 + 0.22, 2.2, 2.6, rng.uniform(0, math.tau))
                for _ in range(rng.randint(1, 3)):
                    B.block(a, rng.choice(("BookA", "Steel", "Ceramic")), (fx + inward * 0.35, rng.uniform(-ow / 2, ow / 2), z0 + oh + 1.25), (0.3, 0.3, rng.uniform(0.3, 0.7)))

    # -------------------------------------------------- decay, inside and out
    def decay(self, fr, u_lo, u_hi, z0, z1, holes, k):
        """Interior wall grime on one face from u_lo to u_hi: dirt above the skirting, leaks from
        the ceiling, paint peeling, mould in the corners, cracks."""
        bias = self.neglect

        def clear(u0, u1, v0, v1):
            return all(u1 < h0 - 0.2 or u0 > h1 + 0.2 or v1 < hv0 - 0.2 or v0 > hv1 + 0.2 for h0, h1, hv0, hv1 in holes)

        hoff = [0.02]

        def put(atlas, cell, u0, u1, v0, v1):
            if u1 - u0 < 0.5:
                return
            hoff[0] = 0.02 + (hoff[0] + 0.004 - 0.02) % 0.03
            fr.rect(atlas, u0, u1, v0, v1, hoff[0], cell)

        u = u_lo
        while u < u_hi - 0.5:
            step = min(rng.uniform(4, 7), u_hi - u)
            if clear(u, u + step, z0, z0 + 1.6):
                put("Grime", GRIME["dirt"], u, u + step, z0 + 0.45, z0 + rng.uniform(2.4, 3.8))
            u += step
        span = u_hi - u_lo
        for _ in range(int(span / 4 * bias + rng.random())):
            wv = rng.uniform(3, 6)
            uu = rng.uniform(u_lo, max(u_lo, u_hi - wv))
            hv = rng.uniform(3, 6.5)
            if clear(uu, uu + wv, z1 - hv, z1):
                put("Decay", DECAY["leak"], uu, uu + wv, z1 - hv, z1 - 0.02)
        for _ in range(int(span / 5 * bias + rng.random())):
            s = rng.uniform(1.8, 4.5)
            uu = rng.uniform(u_lo, max(u_lo, u_hi - s))
            vv = rng.uniform(z0 + 1.0, z1 - s - 0.2)
            if clear(uu, uu + s, vv, vv + s * 0.85):
                put("Decay", DECAY["peel"], uu, uu + s, vv, vv + s * 0.85)
        if rng.random() < 0.75 * bias:
            s = rng.uniform(2.5, 4.5)
            uu = u_lo if rng.random() < 0.5 else u_hi - s
            if clear(uu, uu + s, z1 - s, z1):
                put("Decay", DECAY["mould"], uu, uu + s, z1 - s, z1 - 0.02)
        if rng.random() < 0.5 * bias:
            s = rng.uniform(3, 5)
            uu = rng.uniform(u_lo, max(u_lo, u_hi - s))
            vv = rng.uniform(z0 + 2, z1 - s)
            if clear(uu, uu + s, vv, vv + s):
                put("Decay", DECAY["cracks"], uu, uu + s, vv, vv + s)
        for _ in range(3):
            if rng.random() < 0.65 * bias:
                s = rng.uniform(2.5, 5.5)
                uu = rng.uniform(u_lo, max(u_lo, u_hi - s))
                vv = rng.uniform(z0 + 1, z1 - s)
                if clear(uu, uu + s, vv, vv + s):
                    put("Grime", GRIME["stain"], uu, uu + s, vv, vv + s)
        if rng.random() < 0.7 * bias:
            wv = rng.uniform(2, 4)
            uu = rng.uniform(u_lo, max(u_lo, u_hi - wv))
            hv = rng.uniform(2.5, 5)
            if clear(uu, uu + wv, z1 - hv, z1):
                put("Grime", GRIME["streak"], uu, uu + wv, z1 - hv, z1 - 0.05)

    def grime(self):
        """The outside's alpha grime: dirt along the foot, rain streaks from sills and eaves, damp,
        algae and, on render, paint peeling back to the plaster."""
        for side, fr in self.faces().items():
            holes = self.openings(side, fr.w)
            u = -0.05
            while u < fr.w:
                step = min(rng.uniform(5, 8), fr.w + 0.05 - u)
                fr.rect("Grime", u, u + step, 0, rng.uniform(3.5, 5.5), 0.4, GRIME["dirt"])
                u += step
            for u0, u1, v0, v1, kind in holes:
                if kind == "window":
                    fr.rect("Grime", u0 - 0.3, u1 + 0.3, v0 - rng.uniform(3.5, 6.5), v0 - 0.25, 0.035, GRIME["streak"])
            u = 0.0
            while u < fr.w:
                step = min(rng.uniform(5, 8), fr.w - u)
                fr.rect("Grime", u, u + step, self.top - rng.uniform(4, 8), self.top - 0.65, 0.035, GRIME["streak"])
                u += step

            def clear(cu, cv, r):
                return all(not (h[0] - r < cu < h[1] + r and h[2] - r < cv < h[3] + r) for h in holes)

            looks = [("stain", int(4 * self.neglect), (3.0, 6.5), GRIME, "Grime"), ("algae", int(4 * self.neglect), (4.0, 8.0), GRIME, "Grime")]
            for cell, count, size, atlas, mat in looks:
                for _ in range(count):
                    r = rng.uniform(*size) / 2
                    cu = rng.uniform(r, fr.w - r)
                    cv = rng.uniform(1.5, self.top * (0.45 if cell == "algae" else 0.9))
                    if clear(cu, cv, r * 0.6):
                        fr.rect(mat, cu - r, cu + r, cv - r, cv + r, 0.045 if mat == "Decay" else 0.035, atlas[cell])

    def ivy(self, side, coverage):
        fr = self.faces()[side]
        holes = self.openings(side, fr.w)

        def blocked(u, v):
            for u0, u1, v0, v1, kind in holes:
                pad = 2.2 if kind == "door" else 0.4
                if u0 - pad < u < u1 + pad and v0 - 0.3 < v < v1 + (1.5 if kind == "door" else 0.5):
                    return True
            return False

        roots = max(2, int(fr.w * coverage / 2.2))
        for _ in range(roots):
            u = rng.uniform(0.5, fr.w - 0.5)
            stack = [(u, 0.2, 0.0, rng.uniform(self.top * 0.4, self.top + 1.0) * coverage + self.top * 0.2 * coverage)]
            while stack:
                u, v, heading, reach = stack.pop()
                prev = fr.p(u, v, 0.12)
                while v < reach and v < self.top - 0.3:
                    heading = max(-0.9, min(0.9, heading + rng.uniform(-0.35, 0.35)))
                    nu, nv = u + math.sin(heading) * 0.8, v + math.cos(heading) * 0.8
                    if blocked(nu, nv):
                        heading = 1.0 if rng.random() < 0.5 else -1.0
                        nu, nv = u + math.sin(heading) * 0.8, v + 0.15
                    if nu < 0.2 or nu > fr.w - 0.2:
                        break
                    here = fr.p(nu, nv, 0.12)
                    B.tube(self.a, "Vine", prev, here, 0.06, 0.05, 3, smooth=False)
                    for _ in range(5):
                        lu, lv = nu + rng.uniform(-0.8, 0.8), nv + rng.uniform(-0.5, 0.5)
                        if blocked(lu, lv):
                            continue
                        size = rng.uniform(1.0, 1.7)
                        tilt = rng.uniform(-0.6, 0.6)
                        spin = rng.uniform(0, math.tau)
                        c = fr.p(lu, lv, rng.uniform(0.18, 0.55))
                        a_ = Vector((math.cos(spin), 0, math.sin(spin)))
                        uvec = fr.u * a_.x + Z * a_.z
                        vvec = (fr.u * -a_.z + Z * a_.x) * math.cos(tilt) + fr.n * math.sin(tilt)
                        half = size / 2
                        corners = [c - uvec * half - vvec * half, c + uvec * half - vvec * half, c + uvec * half + vvec * half, c - uvec * half + vvec * half]
                        B.add(self.a, "Ivy", [tuple(q) for q in corners], [(0, 0), (1, 0), (1, 1), (0, 1)])
                    if rng.random() < 0.12:
                        stack.append((nu, nv, heading + rng.choice((-0.8, 0.8)), reach * rng.uniform(0.6, 0.95)))
                    prev, u, v = here, nu, nv

    # -------------------------------------------------- furnishing
    def free(self, k, rect, height):
        x0, y0, x1, y1 = rect
        for kx0, ky0, kx1, ky1, tall_only in self.keep[k]:
            if tall_only and height <= 2.3:
                continue
            if x0 < kx1 and x1 > kx0 and y0 < ky1 and y1 > ky0:
                return False
        return True

    def against(self, k, room, w, depth, height, walls="SNEW", collide=True, tries=60):
        """A spot against one of the room's walls for a w x depth footprint: a Put, or None."""
        x0, x1, y0, y1 = room
        z = self.fl[k]
        for _ in range(tries):
            wall = rng.choice(walls)
            if wall in "SN":
                lo, hi = x0 + w / 2 + 0.05, x1 - w / 2 - 0.05
            else:
                lo, hi = y0 + w / 2 + 0.05, y1 - w / 2 - 0.05
            if hi < lo:
                continue
            pos = rng.uniform(lo, hi)
            if wall == "S":
                rect, put = (pos - w / 2, y0, pos + w / 2, y0 + depth), Put(self.a, pos, y0, z, 0.0)
            elif wall == "N":
                rect, put = (pos - w / 2, y1 - depth, pos + w / 2, y1), Put(self.a, pos, y1, z, math.pi)
            elif wall == "W":
                rect, put = (x0, pos - w / 2, x0 + depth, pos + w / 2), Put(self.a, x0, pos, z, -math.pi / 2)
            else:
                rect, put = (x1 - depth, pos - w / 2, x1, pos + w / 2), Put(self.a, x1, pos, z, math.pi / 2)
            if not self.free(k, rect, height):
                continue
            self.keep[k].append((rect[0] - 0.3, rect[1] - 0.3, rect[2] + 0.3, rect[3] + 0.3, False))
            self.items[k].append((*rect, height, wall))
            if collide:
                solid(self.a, rect[0], rect[2], rect[1], rect[3], z, z + height)
            return put
        return None

    def middle(self, k, room, w, depth, height, collide=True, tries=40, keep=True):
        x0, x1, y0, y1 = room
        z = self.fl[k]
        for _ in range(tries):
            yaw = rng.choice((0.0, math.pi / 2))
            ex, ey = (w, depth) if yaw == 0 else (depth, w)
            if x1 - x0 < ex + 1 or y1 - y0 < ey + 1:
                continue
            cx = rng.uniform(x0 + ex / 2 + 0.5, x1 - ex / 2 - 0.5)
            cy = rng.uniform(y0 + ey / 2 + 0.5, y1 - ey / 2 - 0.5)
            rect = (cx - ex / 2, cy - ey / 2, cx + ex / 2, cy + ey / 2)
            if not self.free(k, rect, height):
                continue
            if keep:
                self.keep[k].append((rect[0] - 0.6, rect[1] - 0.6, rect[2] + 0.6, rect[3] + 0.6, False))
            if collide:
                solid(self.a, *rect[0::2], *rect[1::2], z, z + height)
            return Put(self.a, cx, cy, z, yaw + rng.uniform(-0.12, 0.12))
        return None

    def window_behind(self, k):
        """Whether the last piece placed stands against a wall with a window over it."""
        x0, y0, x1, y1, height, wall = self.items[k][-1]
        line_axis = "y" if wall in "SN" else "x"
        line_pos = {"S": y0, "N": y1, "W": x0, "E": x1}[wall]
        lo, hi = (x0, x1) if wall in "SN" else (y0, y1)
        for hk, axis, hpos, hlo, hhi, hz0, hz1, kind in self.holes:
            if hk == k and axis == line_axis and abs(hpos - line_pos) < 0.7 and hlo < hi and hhi > lo:
                return True
        return False

    def table_solid(self, p, length, depth, height):
        ex, ey = (length, depth) if abs(math.cos(p.yaw)) > 0.7 else (depth, length)
        solid(self.a, p.x - ex / 2, p.x + ex / 2, p.y - ey / 2, p.y + ey / 2, p.z, p.z + height)

    def pictures(self, k, room, count, walls="SNEW"):
        x0, x1, y0, y1 = room
        z = self.fl[k]
        for _ in range(count * 6):
            if count <= 0:
                return
            wall = rng.choice(walls)
            pw, ph = rng.uniform(2.2, 3.4), rng.uniform(2.2, 3.2)
            if wall in "SN":
                lo, hi = x0 + pw / 2 + 0.6, x1 - pw / 2 - 0.6
            else:
                lo, hi = y0 + pw / 2 + 0.6, y1 - pw / 2 - 0.6
            if hi < lo:
                continue
            pos = rng.uniform(lo, hi)
            vz = z + rng.uniform(4.6, 5.8)
            line_axis = "y" if wall in "SN" else "x"
            line_pos = {"S": y0, "N": y1, "W": x0, "E": x1}[wall]
            bad = False
            for hk, axis, hpos, hlo, hhi, hz0, hz1, kind in self.holes:
                if hk == k and axis == line_axis and abs(hpos - line_pos) < 0.7 and hlo - 0.5 < pos + pw / 2 and hhi + 0.5 > pos - pw / 2:
                    bad = True
            for ix0, iy0, ix1, iy1, ih, iwall in self.items[k]:
                if iwall == wall and ih > 3.8:
                    if (wall in "SN" and ix0 - 0.3 < pos + pw / 2 and ix1 + 0.3 > pos - pw / 2) or (wall in "EW" and iy0 - 0.3 < pos + pw / 2 and iy1 + 0.3 > pos - pw / 2):
                        bad = True
            if wall == "EW"[0 if self.side < 0 else 1] and -2.4 < pos < 2.4:
                bad = True
            if bad:
                continue
            count -= 1
            normal = {"S": Vector((0, 1, 0)), "N": Vector((0, -1, 0)), "W": Vector((1, 0, 0)), "E": Vector((-1, 0, 0))}[wall]
            u = Z.cross(normal)
            base = Vector((pos, line_pos, 0)) if wall in "SN" else Vector((line_pos, pos, 0))
            cell = rng.choice(PICTURES)
            if rng.random() < 0.18:
                # fallen, leaning against the wall at its foot
                lean = 0.3
                c = base + Z * (z + (ph / 2 + 0.2) * math.cos(lean)) + normal * (0.15 + (ph / 2 + 0.2) * math.sin(lean))
                vv = Z * math.cos(lean) - normal * math.sin(lean)
                nrm = u.cross(vv).normalized()
                obox(self.a, "Furn", c, u * (pw / 2 + 0.2), vv * (ph / 2 + 0.2), nrm * 0.08)
                face = c + nrm * 0.09
                pts = [face - u * pw / 2 - vv * ph / 2, face + u * pw / 2 - vv * ph / 2, face + u * pw / 2 + vv * ph / 2, face - u * pw / 2 + vv * ph / 2]
            else:
                tilt = rng.uniform(-0.12, 0.12) if rng.random() < 0.5 else 0.0
                uu = u * math.cos(tilt) + Z * math.sin(tilt)
                vv = Z * math.cos(tilt) - u * math.sin(tilt)
                c = base + Z * vz + normal * 0.12
                obox(self.a, "Furn", c, uu * (pw / 2 + 0.2), vv * (ph / 2 + 0.2), normal * 0.1)
                face = c + normal * 0.11
                pts = [face - uu * pw / 2 - vv * ph / 2, face + uu * pw / 2 - vv * ph / 2, face + uu * pw / 2 + vv * ph / 2, face - uu * pw / 2 + vv * ph / 2]
            a, b, cc, d = cell
            B.add(self.a, "Picture", [tuple(q) for q in pts], [(a, b), (cc, b), (cc, d), (a, d)])

    def ceiling_light(self, k, room):
        x0, x1, y0, y1 = room
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if self.ceiling_hole and k == self.storeys - 1 and self.rooms(k).get(self.ceiling_hole) == room:
            return
        zc = self.ceiling(k)
        B.cap(self.a, "Ceiling", (cx, cy, zc - 0.05), -Z, 0.5, 10)
        drop = rng.uniform(1.6, 2.4)
        if rng.random() < 0.2:
            # down on the floor, the cord snapped
            B.tube(self.a, "Shade", (cx + 1.2, cy - 0.6, self.fl[k] + 0.6), (cx + 1.9, cy + 0.1, self.fl[k] + 0.1), 0.5, 0.9, 10)
            return
        B.tube(self.a, "Dark", (cx, cy, zc), (cx, cy, zc - drop), 0.04, 0.04, 4)
        B.tube(self.a, "Shade", (cx, cy, zc - drop - 0.1), (cx, cy, zc - drop - 1.1), 0.45, 1.0, 12)

    def floor_litter(self, k, room, name):
        a = self.a
        x0, x1, y0, y1 = room
        z = self.fl[k] + 0.025
        n = 0
        for cell, chance, size in (("papers", 0.75, (2.5, 4.5)), ("stain", 0.5, (3, 6)), ("papers", 0.3, (2, 3.5)), ("plaster", 0.25 * self.neglect, (2, 4))):
            if rng.random() < chance:
                s = rng.uniform(*size)
                cx, cy = rng.uniform(x0 + s / 2, x1 - s / 2), rng.uniform(y0 + s / 2, y1 - s / 2)
                n += 1
                flat(a, "Clutter", CLUTTER[cell], cx, cy, z + n * 0.004, s, s, rng.uniform(0, math.tau))
        if name in ("hall", "utility"):
            # post and leaves blown in through the open doors
            for hk, axis, pos, lo, hi, hz0, hz1, kind in self.holes:
                if hk == k and kind == "door" and abs(abs(pos) - (self.d - self.t)) < 0.1 and x0 - 1 < (lo + hi) / 2 < x1 + 1:
                    into = 1 if pos < 0 else -1
                    flat(a, "Clutter", CLUTTER["leaves"], (lo + hi) / 2, pos + into * 2.2, z + 0.02, 5.0, 4.2, rng.uniform(0, math.tau))
                    flat(a, "Clutter", CLUTTER["papers"], (lo + hi) / 2 + rng.uniform(-1, 1), pos + into * 1.4, z + 0.03, 2.6, 2.6, rng.uniform(0, math.tau))
        for bk, bx, by in self.broken:
            if bk == k and x0 <= bx <= x1 and y0 <= by <= y1:
                flat(a, "Clutter", CLUTTER["leaves"], bx, by, z + 0.015, 4.0, 4.0, rng.uniform(0, math.tau))
        # water stains and mould spreading across the ceiling
        zc = self.ceiling(k) - 0.03
        for n_ in range(rng.randint(1, 3)):
            s = rng.uniform(3.5, 7.5)
            if x1 - x0 > s and y1 - y0 > s:
                atlas, cell = ("Grime", GRIME["stain"]) if rng.random() < 0.6 else ("Decay", DECAY["mould"])
                flat(a, atlas, cell, rng.uniform(x0 + s / 2, x1 - s / 2), rng.uniform(y0 + s / 2, y1 - s / 2), zc - n_ * 0.005, s, s * rng.uniform(0.7, 1.0), rng.uniform(0, math.tau), down=True)

    def furnish(self):
        for k in range(self.storeys):
            rooms = self.rooms(k)
            for name, room in rooms.items():
                if name == "living":
                    p = self.against(k, room, 6.8, 2.8, 2.9, walls="SNEW")
                    if p:
                        sofa(p, 6.8, "Fabric")
                    p = self.against(k, room, 3.4, 2.8, 2.9)
                    if p:
                        armchair(p, rng.choice(("Fabric", "FabricB")))
                    p = self.middle(k, room, 6.0, 4.4, 0.05, collide=False, keep=False)
                    if p:
                        p.box("Carpet", 0, 0, 0, 6.6, 4.6, 0.05)
                        coffee_table(p)
                        solid(self.a, p.x - 2.0, p.x + 2.0, p.y - 2.0, p.y + 2.0, p.z, p.z + 1.4)
                    p = self.against(k, room, 4.2, 1.8, 4.0)
                    if p:
                        tv_stand(p)
                        self.spot(p, "cabinet", 4.2, 1.7, 1.9)
                    p = self.against(k, room, 3.8, 1.3, 6.6)
                    if p:
                        bookcase(p)
                    p = self.against(k, room, 1.2, 1.2, 5.6, collide=False)
                    if p:
                        lamp(p)
                    self.pictures(k, room, 3)
                elif name == "kitchen":
                    p = self.against(k, room, 2.3, 2.0, 5.6, walls="NW")
                    if p:
                        fridge(p)
                        self.spot(p, "fridge", 2.3, 2.0, 5.6)
                    x0, x1, y0, y1 = room
                    length = min(x1 - x0 - 3.0, 10.0)
                    p = None
                    for _ in range(4):
                        p = self.against(k, room, length, 2.0, 2.3, walls="NS")
                        if p:
                            break
                        length -= 2.0
                    if p:
                        kitchen_run(p, length, upper=not self.window_behind(k))
                        self.spot(p, "cupboards", min(length, 4.0), 1.9, 2.3)
                    p = self.middle(k, room, 5.0, 6.2, 2.5, collide=False)
                    if p:
                        dining(p, 5.0, 4)
                        self.table_solid(p, 5.0, 3.2, 2.45)
                    self.pictures(k, room, 1)
                elif name == "dining":
                    p = self.middle(k, room, 6.0, 6.2, 2.5, collide=False)
                    if p:
                        dining(p, 6.0, 6)
                        self.table_solid(p, 6.0, 3.2, 2.45)
                    p = self.against(k, room, 3.6, 1.6, 3.2)
                    if p:
                        dresser(p)
                        self.spot(p, "drawers", 3.6, 1.6, 3.0)
                    p = self.against(k, room, 3.8, 1.3, 6.6)
                    if p:
                        bookcase(p)
                    self.pictures(k, room, 2)
                elif name == "utility":
                    p = self.against(k, room, 2.2, 2.0, 2.9)
                    if p:
                        washer(p)
                    for _ in range(2):
                        p = self.against(k, room, 3.8, 1.3, 6.6)
                        if p:
                            bookcase(p, books=False)
                            self.spot(p, "shelves", 3.8, 1.3, 4.0)
                    for _ in range(2):
                        p = self.against(k, room, 4.0, 3.0, 2.0, collide=False)
                        if p:
                            boxes(p, rng.randint(2, 4))
                            self.spot(p, "boxes", 3.2, 2.6, 1.6)
                elif name in ("bedroom", "bedroom2"):
                    width = 4.6 if name == "bedroom" else 3.0
                    p = self.against(k, room, width + 0.4, 6.8, 2.0)
                    if p:
                        bed(p, width)
                    p = self.against(k, room, 3.8, 1.9, 6.6)
                    if p:
                        wardrobe(p)
                        self.spot(p, "wardrobe", 3.8, 1.9, 4.5)
                    p = self.against(k, room, 3.6, 1.6, 3.2)
                    if p:
                        dresser(p)
                        self.spot(p, "drawers", 3.6, 1.6, 3.0)
                    p = self.against(k, room, 4.0, 3.0, 2.0, collide=False)
                    if p:
                        boxes(p, rng.randint(1, 3))
                        self.spot(p, "boxes", 3.2, 2.6, 1.6)
                    self.pictures(k, room, 2)
                elif name == "boxroom":
                    for _ in range(4):
                        p = self.against(k, room, 4.0, 3.0, 2.0, collide=False)
                        if p:
                            boxes(p, rng.randint(2, 5))
                            self.spot(p, "boxes", 3.2, 2.6, 1.6)
                    p = self.against(k, room, 3.8, 1.3, 6.6)
                    if p:
                        bookcase(p)
                    p = self.middle(k, room, 3.2, 6.4, 0.8)
                    if p:
                        p.box("Mattress", 0, 0, 0, 3.0, 6.2, 0.7, rng.uniform(-0.2, 0.2))
                    self.pictures(k, room, 1)
                elif name == "bath":
                    tub = self.against(k, room, 5.4, 2.6, 1.9)
                    wc = self.against(k, room, 1.6, 2.4, 2.6, collide=False)
                    basin = self.against(k, room, 2.0, 1.6, 2.9, collide=False)
                    bathroom(tub, wc, basin)
                    if basin:
                        self.spot(basin, "cabinet_bath", 2.0, 1.5, 3.0)
                elif name in ("hall", "landing"):
                    self.pictures(k, room, 2, walls="SNW" if self.storeys > 1 else "SNEW")
                self.floor_litter(k, room, name)
                if name not in ("hall", "landing"):
                    self.ceiling_light(k, room)
        for k in range(self.storeys):
            # a few boxes left by the hall walls
            x0, x1, y0, y1 = self.rooms(k)["hall" if k == 0 else "landing"]
            if rng.random() < 0.7:
                p = Put(self.a, x0 + 0.1, rng.uniform(y0 + 3, y1 - 3), self.fl[k], -math.pi / 2)
                for _ in range(rng.randint(1, 2)):
                    sx, sy, sz = rng.uniform(1.2, 1.8), rng.uniform(1.2, 1.6), rng.uniform(0.9, 1.4)
                    p.box("Box", rng.uniform(-1, 1), sy / 2 + 0.1, 0, sx, sy, sz, rng.uniform(-0.3, 0.3))

    def spot(self, p, kind, width, depth, height):
        """A search spot on a piece of furniture: just in front of it, facing into the room."""
        facing = p.vec(0, 1, 0)
        self.spots.append((kind, p.at(0, depth + 0.35, min(height, 4.0) * 0.5), facing, (width, min(height, 4.0))))

    def pick_spots(self, most=6):
        """Up to `most` spots, one of each kind first, chosen from the house's own seed so the
        furniture's random sequence (and so the meshes) never moves."""
        import random as _random
        local = _random.Random(sum(ord(ch) for ch in self.a) * 7919)
        by_kind = {}
        for spot in self.spots:
            by_kind.setdefault(spot[0], []).append(spot)
        chosen = [local.choice(group) for _, group in sorted(by_kind.items())]
        rest = [spot for spot in self.spots if spot not in chosen]
        local.shuffle(rest)
        self.spots = (chosen + rest)[:most]

    def build(self, ivy=()):
        HOUSES[self.a] = self
        self.spots = []
        self.walls()
        self.roof()
        self.chimney()
        self.floors()
        self.stair()
        self.partitions()
        self.fireplace()
        self.furnish()
        self.pick_spots()
        self.grime()
        for side, coverage in ivy:
            self.ivy(side, coverage)


HOUSES = {}


# ------------------------------------------------------------------ fences

def picket(asset, x0, x1, height, damage):
    """A painted picket fence from x0 to x1 (x1 < x0, running along -x): posts every 12 studs, rails
    behind, pointed pickets in front, some gone, some snapped, some leaning."""
    x = x0
    while x > x1 + 1:
        B.block(asset, "Picket", (x, 0.25, height / 2 + 0.25), (0.5, 0.5, height + 0.5))
        B.block(asset, "Picket", (x, 0.25, height + 0.55), (0.62, 0.62, 0.12))
        x -= 12.0
    for z in (0.9, height - 0.8):
        B.block(asset, "Picket", ((x0 + x1) / 2, 0.38, z), (abs(x1 - x0) - 0.2, 0.18, 0.34))
    x = x0 - 0.55
    while x > x1 + 0.3:
        if abs((x0 - x) % 12.0) < 0.5 or abs((x0 - x) % 12.0) > 11.5:
            x -= 0.75
            continue
        if rng.random() < damage * 0.5:
            x -= 0.75
            continue
        h = height - rng.uniform(0, 0.15)
        if rng.random() < damage * 0.25:
            h *= rng.uniform(0.45, 0.8)
        lean = rng.uniform(-0.12, 0.12) if rng.random() < damage else 0.0
        c = Vector((x, 0.22, h / 2 + 0.2))
        X = Vector((0.22, 0, 0))
        Zv = Vector((math.sin(lean) * h / 2, 0, math.cos(lean) * h / 2))
        obox(asset, "Picket", c, X, Vector((0, 0.06, 0)), Zv)
        tipb = c + Zv
        tip = tipb + Zv.normalized() * 0.3
        for sgn in (-1, 1):
            B.add(asset, "Picket", [tuple(tipb - X + Vector((0, sgn * 0.06, 0))), tuple(tipb + X + Vector((0, sgn * 0.06, 0))), tuple(tip + Vector((0, sgn * 0.06, 0)))][:: sgn], [(0, 0), (1, 0), (0.5, 1)][:: sgn])
        x -= 0.75


def boards(asset, x0, x1, height, damage):
    """A close-boarded fence from x0 to x1 (along -x): posts every 12 studs, three rails behind,
    grey split boards in front, a few missing or slipped."""
    x = x0
    while x > x1 + 1:
        B.block(asset, "Board", (x, 0.4, height / 2), (0.7, 0.7, height + 0.2))
        B.block(asset, "Board", (x, 0.4, height + 0.15), (0.8, 0.8, 0.1))
        x -= 12.0
    for z in (0.8, height / 2, height - 0.7):
        B.block(asset, "Board", ((x0 + x1) / 2, 0.55, z), (abs(x1 - x0) - 0.2, 0.3, 0.5))
    x = x0 - 0.4
    while x > x1 + 0.35:
        bw = rng.uniform(0.82, 0.92)
        if rng.random() < damage * 0.18:
            x -= bw + 0.04
            continue
        h = height - rng.uniform(0, 0.3)
        drop = rng.uniform(0.3, 1.4) if rng.random() < damage * 0.15 else 0.0
        lean = rng.uniform(-0.15, 0.15) if drop else 0.0
        c = Vector((x - bw / 2, 0.2, h / 2 + 0.05 - drop))
        obox(asset, "Board", c, Vector((bw / 2, 0, 0)), Vector((0, 0.07, 0)), Vector((math.sin(lean) * h / 2, 0, math.cos(lean) * h / 2)))
        x -= bw + 0.05


def fences():
    """The suburb fence kit. Each run piece is 24 studs from its first post (posts every 12), so runs
    join post to post; FencePost closes a run's far end. In Roblox each runs along the model's +X
    from its pivot, its face (pickets, boards) toward the model's +Z."""
    picket("FencePicket", 0.0, -24.0, 3.6, 0.35)
    picket("FencePicketB", 0.0, -24.0, 3.6, 1.0)
    boards("FenceBoard", 0.0, -24.0, 6.4, 0.4)
    boards("FenceBoardB", 0.0, -24.0, 6.4, 1.2)
    B.block("FencePost", "Picket", (0.0, 0.25, 2.05), (0.5, 0.5, 4.1))
    B.block("FencePost", "Picket", (0.0, 0.25, 4.15), (0.62, 0.62, 0.12))
    B.block("FenceBoardPost", "Board", (0.0, 0.4, 3.3), (0.7, 0.7, 6.6))
    # a picket gate hanging open on its post
    B.block("FenceGate", "Picket", (0.0, 0.25, 2.05), (0.5, 0.5, 4.1))
    swing = math.radians(55)
    along = Vector((-math.cos(swing), -math.sin(swing), 0))
    for k in range(6):
        c = along * (0.5 + k * 0.62) + Vector((0, 0.2, 1.9))
        obox("FenceGate", "Picket", c, along * 0.22, along.cross(Z) * 0.06, Z * 1.6)
    for z in (0.9, 2.8):
        c = along * 2.1 + Vector((0, 0.32, z))
        obox("FenceGate", "Picket", c, along * 1.8, along.cross(Z) * 0.08, Z * 0.15)


def build():
    House("TownRender", 15.0, 11.0, "Render", 1.1, chimney_side=1).build(ivy=(("W", 0.9), ("S", 0.45)))
    House("TownBoard", 14.0, 10.5, "Clapboard", 1.3, chimney_side=-1, ceiling_hole="boxroom").build(ivy=(("E", 0.6),))
    House("TownRenderWide", 18.0, 11.5, "Render", 1.6, chimney_side=-1, roof_hole=True, ceiling_hole="bedroom").build(ivy=(("S", 0.55), ("E", 0.8)))
    House("TownBungalow", 15.0, 11.0, "Clapboard", 1.4, storeys=1, chimney_side=1, roof_hole=True, ceiling_hole="living").build(ivy=(("W", 0.7),))
    fences()


def layout():
    def R(p):
        return f"Vector3.new({-p[0]:.3f}, {p[2]:.3f}, {p[1]:.3f})"

    def Rs(s):
        return f"Vector3.new({s[0]:.3f}, {s[2]:.3f}, {s[1]:.3f})"

    lines = ["--!strict", "-- Generated by assets/blender/scripts/build_town.py. Don't edit by hand.",
             "-- Positions are studs from each town house's origin, in Roblox axes; pitch turns a box about", "-- its X (the stair's ramp).", "",
             "local Layout = {}", "", "Layout.COLLIDERS = table.freeze({"]
    for asset, c, s, pitch in colliders:
        extra = f", pitch = {pitch:.4f}" if pitch else ""
        lines.append(f'\t{{ asset = "{asset}", position = {R(c)}, size = {Rs(s)}{extra} }},')
    lines += ["} :: { { asset: string, position: Vector3, size: Vector3, pitch: number? } })", "",
              "-- Per house: half its footprint (X, Z) and its wall-plate height (Y), its ridge, and where its",
              "-- front and back doors open (at the foot of the wall).", "Layout.HOUSES = table.freeze({"]
    for name, h in HOUSES.items():
        fx, fy = h.door_front
        bx, by = h.door_back
        lines.append(f"\t{name} = {{ half = Vector3.new({h.w:.3f}, {h.top:.3f}, {h.d:.3f}), ridge = {h.ridge + 0.6:.3f}, "
                     f"front = Vector3.new({-fx:.3f}, 0, {fy:.3f}), back = Vector3.new({-bx:.3f}, 0, {by:.3f}) }},")
    lines += ["} :: { [string]: { half: Vector3, ridge: number, front: Vector3, back: Vector3 } })", "",
              "-- Search spots on the furniture: where the prompt sits, which way the piece faces (into the",
              "-- room), its front's width and height, and what it is (TownSection maps kinds to loot).",
              "Layout.LOOT = table.freeze({"]
    for name, h in HOUSES.items():
        for kind, at, facing, (sw, sh) in h.spots:
            lines.append(f'\t{{ asset = "{name}", kind = "{kind}", position = {R(at)}, facing = {R(facing)}, size = Vector2.new({sw:.2f}, {sh:.2f}) }},')
    lines += ["} :: { { asset: string, kind: string, position: Vector3, facing: Vector3, size: Vector2 } })", "",
              "return table.freeze(Layout)", ""]
    path = os.path.join(ROOT, "src", "shared", "Config", "TownLayout.luau")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    # formatted the way the repo's checks want, when StyLua is on the PATH
    import shutil
    import subprocess
    stylua = shutil.which("stylua")
    if stylua:
        subprocess.run([stylua, path], check=False)


PREVIEW_COLORS = {"Grime": (0.3, 0.28, 0.24), "Ivy": (0.18, 0.32, 0.12), "Vine": (0.25, 0.2, 0.15), "Render": (0.85, 0.83, 0.78), "Clapboard": (0.7, 0.74, 0.72), "Trim": (0.9, 0.88, 0.82), "Shingles": (0.22, 0.22, 0.24),
                  "Concrete": (0.55, 0.54, 0.5), "Gutter": (0.15, 0.15, 0.15), "Door": (0.35, 0.25, 0.18), "WallA": (0.58, 0.6, 0.52), "WallB": (0.68, 0.62, 0.56),
                  "Floor": (0.4, 0.3, 0.2), "Glass": (0.4, 0.5, 0.55), "Room": (0.04, 0.04, 0.04), "Cloth": (0.5, 0.4, 0.35),
                  "PaintWhite": (0.9, 0.9, 0.88), "Detail": (0.5, 0.45, 0.35), "Dark": (0.08, 0.08, 0.08)}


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
    cam.data.lens = 35
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for asset, objects in by_asset.items():
        if asset.startswith("Fence"):
            continue
        for name, other in by_asset.items():
            for obj in other:
                obj.hide_render = name != asset
        cam.location = Vector((-32, -48, 16))
        cam.rotation_euler = (Vector((0, 0, 10)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{asset}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


# Minor looks folded into others, to keep each house to fewer meshes (parts) in the suburbs.
MERGE = {"BookC": "BookA", "Tape": None, "Paper": "Mattress", "Hearth": "Concrete", "Mantel": "Ceramic", "Shade": "Fabric",
         "Radiator": "Appliance", "TVBody": "Appliance", "Blanket": "FabricB", "Stair": "Floor"}


def merge_looks():
    for (group, mat) in list(B.meshes):
        if mat not in MERGE:
            continue
        src = B.meshes.pop((group, mat))
        target = MERGE[mat]
        if target is None:
            continue
        dst = B.meshes[(group, target)]
        base = len(dst["v"])
        dst["v"].extend(src["v"])
        dst["uv"].extend(src["uv"])
        dst["f"].extend(tuple(i + base for i in f) for f in src["f"])


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
    rng.seed(2611)
    build()
    merge_looks()
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = B.build_meshes()
    by_asset, report, parts = {}, {}, {}
    for name, obj in objs.items():
        asset, mat = name.rsplit("_", 1)
        asset = asset.rstrip("0123456789") if asset not in ("Origin",) else asset
        obj.color = (*PREVIEW_COLORS.get(mat, (0.6, 0.55, 0.5)), 1.0)
        if asset == "Origin":
            continue
        by_asset.setdefault(asset, []).append(obj)
        report[asset] = report.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
        parts[asset] = parts.get(asset, 0) + 1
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
    counts = {}
    for c in colliders:
        counts[c[0]] = counts.get(c[0], 0) + 1
    print("BUILD_RESULT", {"tris": report, "meshes": parts, "colliders": counts})


if __name__ == "__main__":
    main()
