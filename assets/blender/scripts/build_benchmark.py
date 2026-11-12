"""The benchmark street: one crossing and the first block north of it, modelled for real.

    blender -b --factory-startup --python assets/blender/scripts/build_benchmark.py -- .

Blender coordinates: the crossing is the origin, the street runs along +Y. In Roblox
X = -x, Y = z, Z = y (the FBX import turns the scene), which `layout()` writes out for
the game's colliders and breakable panes in src/shared/Config/BenchmarkLayout.luau.

Meshes are named <Group>_<Mat>; scripts/studio/import_benchmark.luau gives each Mat its
material. UVs on tiling materials are in world studs over TILE, so brick courses run
through from wall to wall. See assets/blender/Benchmark.md.
"""

import math
import os
import random
import sys
from collections import defaultdict

import bpy
from mathutils import Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = globals().get("KIT_ROOT", os.getcwd())  # set by whoever runs this inside a Blender session

rng = random.Random(1907)
Z = Vector((0, 0, 1))
SPLIT = 8000  # quads per mesh: the importer's limit is about 20k triangles

TILE = {
    "BrickRed": 8, "BrickBrown": 8, "Stone": 10, "Concrete": 16, "PaintWhite": 4, "PaintDark": 4,
    "Cloth": 5, "Paver": 10, "Asphalt": 14, "Bark": 7, "Room": 8, "CarBody": 7, "Dark": 6, "Interior": 6,
}
SIDEWALK_TOP = 1.1
ROAD_TOP = 0.6
ROAD_HALF = 18
KERB_R = 5

meshes = defaultdict(lambda: {"v": [], "f": [], "uv": [], "smooth": False})
colliders = []  # (name, centre, size, tag or None)
panes = []  # (centre, size)
wedges = []


def add(group, mat, pts, uvs):
    m = meshes[(group, mat)]
    base = len(m["v"])
    m["v"].extend(tuple(p) for p in pts)
    m["f"].append(tuple(range(base, base + len(pts))))
    m["uv"].extend(uvs)


def cell_uv(col, row, n, inset=0.004):
    return (col / n + inset, 1 - (row + 1) / n + inset, (col + 1) / n - inset, 1 - row / n - inset)


GLASS = {"clean": cell_uv(0, 0, 2), "grimy": cell_uv(1, 0, 2), "cracked": cell_uv(0, 1, 2), "holed": cell_uv(1, 1, 2)}
WHITE_PAINT, YELLOW_PAINT, CRACKS, TAR = cell_uv(0, 0, 2), cell_uv(1, 0, 2), cell_uv(0, 1, 2), cell_uv(1, 1, 2)
BLADE, FROND, SPRIG, IVY = cell_uv(0, 0, 2), cell_uv(1, 0, 2), cell_uv(0, 1, 2), cell_uv(1, 1, 2)
D_SHUTTER, D_PLY, D_DOOR, D_WALK = cell_uv(0, 0, 4), cell_uv(1, 0, 4), cell_uv(2, 0, 4), cell_uv(3, 0, 4)
D_SIGN, D_LAMPS, D_GRILLE, D_GRATE = cell_uv(0, 1, 4), cell_uv(1, 1, 4), cell_uv(2, 1, 4), cell_uv(3, 1, 4)
D_MANHOLE, D_NOTICE = cell_uv(0, 2, 4), cell_uv(1, 2, 4)


class Fr:
    """A wall's frame: U across it (left to right seen from outside), V up, H out of it."""

    def __init__(self, group, origin, normal, width):
        self.group = group
        self.o = Vector(origin)
        self.n = Vector(normal)
        self.u = Z.cross(self.n)
        self.w = width

    def p(self, u, v, h=0.0):
        return self.o + self.u * u + Z * v + self.n * h

    def rect(self, mat, u0, u1, v0, v1, h, uv=None):
        tile = TILE.get(mat, 1)
        if uv is None:
            uv = (u0 / tile, v0 / tile, u1 / tile, v1 / tile)
        a, b, c, d = uv
        add(self.group, mat, [self.p(u0, v0, h), self.p(u1, v0, h), self.p(u1, v1, h), self.p(u0, v1, h)],
            [(a, b), (c, b), (c, d), (a, d)])

    def box(self, mat, u0, u1, v0, v1, h0, h1, back=False, ends=True):
        """A block from h0 (at the wall) out to h1, its back face left off."""
        t = TILE.get(mat, 1)
        p = self.p
        g = self.group
        add(g, mat, [p(u0, v0, h1), p(u1, v0, h1), p(u1, v1, h1), p(u0, v1, h1)],
            [(u0 / t, v0 / t), (u1 / t, v0 / t), (u1 / t, v1 / t), (u0 / t, v1 / t)])
        add(g, mat, [p(u0, v1, h1), p(u1, v1, h1), p(u1, v1, h0), p(u0, v1, h0)],
            [(u0 / t, h1 / t), (u1 / t, h1 / t), (u1 / t, h0 / t), (u0 / t, h0 / t)])
        add(g, mat, [p(u0, v0, h0), p(u1, v0, h0), p(u1, v0, h1), p(u0, v0, h1)],
            [(u0 / t, h0 / t), (u1 / t, h0 / t), (u1 / t, h1 / t), (u0 / t, h1 / t)])
        if ends:
            add(g, mat, [p(u1, v0, h1), p(u1, v0, h0), p(u1, v1, h0), p(u1, v1, h1)],
                [(h1 / t, v0 / t), (h0 / t, v0 / t), (h0 / t, v1 / t), (h1 / t, v1 / t)])
            add(g, mat, [p(u0, v0, h0), p(u0, v0, h1), p(u0, v1, h1), p(u0, v1, h0)],
                [(h0 / t, v0 / t), (h1 / t, v0 / t), (h1 / t, v1 / t), (h0 / t, v1 / t)])
        if back:
            add(g, mat, [p(u1, v0, h0), p(u0, v0, h0), p(u0, v1, h0), p(u1, v1, h0)],
                [(0, 0), (1, 0), (1, 1), (0, 1)])

    def wall(self, mat, height, rows, foot=0.0):
        """The wall face with real holes: rows are (v0, v1, [(u0, u1), ...]), lowest first."""
        v = foot
        for v0, v1, holes in rows:
            if v0 > v:
                self.rect(mat, 0, self.w, v, v0, 0)
            u = 0.0
            for u0, u1 in sorted(holes):
                if u0 > u:
                    self.rect(mat, u, u0, v0, v1, 0)
                u = u1
            if u < self.w:
                self.rect(mat, u, self.w, v0, v1, 0)
            v = v1
        if v < height:
            self.rect(mat, 0, self.w, v, height, 0)

    def reveal(self, mat, u0, u1, v0, v1, depth):
        """The four faces inside a hole in the wall, facing into it."""
        t = TILE.get(mat, 1)
        p = self.p
        g = self.group
        d = -depth
        add(g, mat, [p(u0, v0, 0), p(u0, v0, d), p(u0, v1, d), p(u0, v1, 0)],
            [(0, v0 / t), (depth / t, v0 / t), (depth / t, v1 / t), (0, v1 / t)])
        add(g, mat, [p(u1, v0, d), p(u1, v0, 0), p(u1, v1, 0), p(u1, v1, d)],
            [(depth / t, v0 / t), (0, v0 / t), (0, v1 / t), (depth / t, v1 / t)])
        add(g, mat, [p(u0, v0, 0), p(u1, v0, 0), p(u1, v0, d), p(u0, v0, d)],
            [(u0 / t, 0), (u1 / t, 0), (u1 / t, depth / t), (u0 / t, depth / t)])
        add(g, mat, [p(u0, v1, d), p(u1, v1, d), p(u1, v1, 0), p(u0, v1, 0)],
            [(u0 / t, depth / t), (u1 / t, depth / t), (u1 / t, 0), (u0 / t, 0)])

    def room(self, u0, u1, v0, v1, depth, deep=7.0, spread=3.0):
        """A dark room behind a window, so the glass has something behind it and shifts as you move."""
        a, b, c, e = u0 - spread, u1 + spread, v0 - 1.5, v1 + 1.2
        back = -(depth + deep)
        p = self.p
        g = self.group
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        add(g, "Room", [p(a, c, back), p(b, c, back), p(b, e, back), p(a, e, back)], uv)
        add(g, "Room", [p(a, c, -depth), p(a, c, back), p(a, e, back), p(a, e, -depth)], uv)
        add(g, "Room", [p(b, c, back), p(b, c, -depth), p(b, e, -depth), p(b, e, back)], uv)
        add(g, "Room", [p(a, c, -depth), p(b, c, -depth), p(b, c, back), p(a, c, back)], uv)
        add(g, "Room", [p(a, e, back), p(b, e, back), p(b, e, -depth), p(a, e, -depth)], uv)


def curtain(fr, u0, u1, v0, v1, h, closed):
    """A drape with real folds: a strip that weaves in and out behind the glass."""
    folds = max(3, int((u1 - u0) * 1.6))
    segs = folds * 2
    phase = rng.uniform(0, 6)
    for k in range(segs):
        a0, a1 = u0 + (u1 - u0) * k / segs, u0 + (u1 - u0) * (k + 1) / segs
        h0 = h - 0.14 * (1 + math.sin(k * math.pi + phase))
        h1 = h - 0.14 * (1 + math.sin((k + 1) * math.pi + phase))
        t = TILE["Cloth"]
        add(fr.group, "Cloth", [fr.p(a0, v0, h0), fr.p(a1, v0, h1), fr.p(a1, v1, h1), fr.p(a0, v1, h0)],
            [(a0 / t, v0 / t), (a1 / t, v0 / t), (a1 / t, v1 / t), (a0 / t, v1 / t)])


def blinds(fr, u0, u1, v0, v1, h):
    """Slats, a few hanging crooked or gone."""
    y = v1
    drop = rng.uniform(0.3, 0.9)
    bottom = v1 - (v1 - v0) * drop
    while y > bottom:
        if rng.random() > 0.06:
            lean = 0.08 if rng.random() > 0.1 else rng.uniform(0.1, 0.4)
            a, b = (u0, u1) if rng.random() > 0.05 else (u0, u0 + (u1 - u0) * rng.uniform(0.5, 0.9))
            t = TILE["PaintWhite"]
            add(fr.group, "PaintWhite", [fr.p(a, y - 0.14, h + 0.05), fr.p(b, y - 0.14, h + 0.05), fr.p(b, y, h - lean), fr.p(a, y, h - lean)],
                [(a / t, y / t), (b / t, y / t), (b / t, (y + 0.2) / t), (a / t, (y + 0.2) / t)])
        y -= 0.3


def sash(fr, u0, u1, v0, v1, depth, frame, condition, dressing):
    """A double-hung sash window in its opening, the upper sash a little proud of the lower.
    `condition`: clean, grimy, cracked, holed, missing, boarded."""
    back = -depth
    bar = 0.16
    mid = v0 + (v1 - v0) * 0.52
    if condition != "missing":
        lower = {"holed": "holed", "cracked": "cracked"}.get(condition, condition)
        upper = "grimy" if condition in ("holed", "cracked") else condition
        if condition != "boarded":
            fr.rect("Glass", u0, u1, v0, mid, back + 0.08, GLASS[lower])
            fr.rect("Glass", u0, u1, mid, v1, back + 0.2, GLASS[upper])
    # outer frame
    fr.box(frame, u0, u1, v1 - bar, v1, back, back + 0.36)
    fr.box(frame, u0, u1, v0, v0 + bar, back, back + 0.36)
    fr.box(frame, u0, u0 + bar, v0 + bar, v1 - bar, back, back + 0.36, ends=True)
    fr.box(frame, u1 - bar, u1, v0 + bar, v1 - bar, back, back + 0.36, ends=True)
    # meeting rail and glazing bars
    fr.box(frame, u0, u1, mid - 0.09, mid + 0.09, back, back + 0.3, ends=False)
    cx = (u0 + u1) / 2
    fr.box(frame, cx - 0.045, cx + 0.045, mid, v1 - bar, back + 0.1, back + 0.25, ends=True)
    if condition == "boarded":
        for k in range(3):
            y0 = v0 + (v1 - v0) * k / 3
            fr.rect("Detail", u0 - 0.1, u1 + 0.1, y0, y0 + (v1 - v0) / 3 - 0.06, -depth + 0.46, D_PLY)
        return
    if dressing == "curtain":
        curtain(fr, u0 + 0.2, u0 + (u1 - u0) * rng.uniform(0.3, 0.5), v0 + 0.1, v1 - 0.25, back - 0.25, False)
        if rng.random() < 0.7:
            curtain(fr, u1 - (u1 - u0) * rng.uniform(0.3, 0.5), u1 - 0.2, v0 + 0.1, v1 - 0.25, back - 0.25, False)
    elif dressing == "blinds":
        blinds(fr, u0 + 0.1, u1 - 0.1, v0, v1 - 0.2, back - 0.3)


def steel_window(fr, u0, u1, v0, v1, depth, frame, cols, rows_, condition):
    """An industrial multi-pane steel window."""
    back = -depth
    if condition != "missing":
        fr.rect("Glass", u0, u1, v0, v1, back + 0.08, GLASS[condition if condition in GLASS else "grimy"])
    bar = 0.13
    fr.box(frame, u0, u1, v1 - bar, v1, back, back + 0.3)
    fr.box(frame, u0, u1, v0, v0 + bar, back, back + 0.3)
    fr.box(frame, u0, u0 + bar, v0, v1, back, back + 0.3)
    fr.box(frame, u1 - bar, u1, v0, v1, back, back + 0.3)
    for k in range(1, cols):
        x = u0 + (u1 - u0) * k / cols
        fr.box(frame, x - 0.04, x + 0.04, v0, v1, back + 0.05, back + 0.22, ends=False)
    for k in range(1, rows_):
        y = v0 + (v1 - v0) * k / rows_
        fr.box(frame, u0, u1, y - 0.04, y + 0.04, back + 0.05, back + 0.22, ends=False)
    if rng.random() < 0.25:  # a hopper pane left open
        col = rng.randrange(cols)
        row = rng.randrange(rows_)
        a, b = u0 + (u1 - u0) * col / cols, u0 + (u1 - u0) * (col + 1) / cols
        c, d = v0 + (v1 - v0) * row / rows_, v0 + (v1 - v0) * (row + 1) / rows_
        add(fr.group, "Glass", [fr.p(a, c, back + 0.3), fr.p(b, c, back + 0.3), fr.p(b, d, back + 0.9), fr.p(a, d, back + 0.9)],
            [(GLASS["grimy"][0], GLASS["grimy"][1]), (GLASS["grimy"][2], GLASS["grimy"][1]), (GLASS["grimy"][2], GLASS["grimy"][3]), (GLASS["grimy"][0], GLASS["grimy"][3])])


def surround(fr, u0, u1, v0, v1, kind):
    """The stone round a window. `hood`: a full architrave with a cornice cap and a bracketed
    sill; `lintel`: a flat stone lintel with a slim sill."""
    if kind == "hood":
        ring = 0.62
        fr.box("Stone", u0 - ring, u1 + ring, v1, v1 + ring, 0, 0.32)
        fr.box("Stone", u0 - ring, u0, v0, v1, 0, 0.32, ends=True)
        fr.box("Stone", u1, u1 + ring, v0, v1, 0, 0.32, ends=True)
        fr.box("Stone", u0 - 0.2, u1 + 0.2, v1 + 0.02, v1 + 0.2, 0.32, 0.44)  # inner moulding
        fr.box("Stone", u0 - ring - 0.32, u1 + ring + 0.32, v1 + ring, v1 + ring + 0.26, 0, 0.72)
        fr.box("Stone", u0 - ring - 0.5, u1 + ring + 0.5, v1 + ring + 0.26, v1 + ring + 0.46, 0, 0.98)
        fr.box("Stone", u0 - ring - 0.34, u1 + ring + 0.34, v0 - 0.46, v0, 0, 0.95)
        for x in (u0 - ring + 0.05, u1 + ring - 0.55):
            fr.box("Stone", x, x + 0.5, v0 - 1.0, v0 - 0.46, 0, 0.5)
    else:
        fr.box("Stone", u0 - 0.5, u1 + 0.5, v1, v1 + 0.82, 0, 0.16)
        fr.box("Stone", u0 - 0.22, u1 + 0.22, v0 - 0.34, v0, 0, 0.62)


def cornice(fr, height, start=0.0, end=None, deep=2.0, mat="Stone", brick_top=None):
    """A real stepped roof cornice with dentils, returning at the corners."""
    end = fr.w if end is None else end
    over = deep
    fr.box(mat, start, end, height - 3.0, height - 2.4, 0, 0.45)
    fr.box(mat, start - over * 0.5, end + over * 0.5, height - 2.4, height - 1.7, 0, deep * 0.55)
    step = 1.9
    u = start + 0.5
    while u < end - 0.8:
        fr.box(mat, u, u + 0.85, height - 3.0, height - 2.4, 0.45, deep * 0.5)
        u += step
    fr.box(mat, start - over, end + over, height - 1.7, height - 1.1, 0, deep)
    fr.box(mat, start - over * 0.9, end + over * 0.9, height - 1.1, height, 0, deep * 0.72)


class Building:
    def __init__(self, group, x0, y0, x1, y1):
        self.group, self.x0, self.y0, self.x1, self.y1 = group, x0, y0, x1, y1

    def frame(self, side):
        x0, y0, x1, y1 = self.x0, self.y0, self.x1, self.y1
        if side == "S":
            return Fr(self.group, (x0, y0, 0), (0, -1, 0), x1 - x0)
        if side == "N":
            return Fr(self.group, (x1, y1, 0), (0, 1, 0), x1 - x0)
        if side == "E":
            return Fr(self.group, (x1, y0, 0), (1, 0, 0), y1 - y0)
        return Fr(self.group, (x0, y1, 0), (-1, 0, 0), y1 - y0)

    def roof(self, height):
        z = height - 0.6
        x0, y0, x1, y1 = self.x0, self.y0, self.x1, self.y1
        add(self.group, "Dark", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
            [(x0 / 6, y0 / 6), (x1 / 6, y0 / 6), (x1 / 6, y1 / 6), (x0 / 6, y1 / 6)])

    def collider(self, z0, z1, x0=None, y0=None, x1=None, y1=None):
        x0 = self.x0 if x0 is None else x0
        y0 = self.y0 if y0 is None else y0
        x1 = self.x1 if x1 is None else x1
        y1 = self.y1 if y1 is None else y1
        colliders.append((self.group, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), None))


def pick_condition(neglect):
    roll = rng.random()
    if roll < 0.04 * neglect:
        return "missing"
    if roll < 0.11 * neglect:
        return "boarded"
    if roll < 0.2 * neglect:
        return "holed"
    if roll < 0.3 * neglect:
        return "cracked"
    return "grimy" if rng.random() < 0.6 else "clean"


def pick_dressing():
    roll = rng.random()
    return "curtain" if roll < 0.38 else ("blinds" if roll < 0.62 else None)


def plinth(fr, start, end, height=3.2, out=0.55, skip=()):
    """Stone base with a sloped weathering at its top."""
    spans = []
    u = start
    for a, b in sorted(skip):
        if a > u:
            spans.append((u, a))
        u = max(u, b)
    if u < end:
        spans.append((u, end))
    for a, b in spans:
        fr.box("Stone", a, b, SIDEWALK_TOP - 0.2, height, 0, out)
        add(fr.group, "Stone", [fr.p(a, height, out), fr.p(b, height, out), fr.p(b, height + 0.5, 0), fr.p(a, height + 0.5, 0)],
            [(a / 10, 0), (b / 10, 0), (b / 10, 0.08), (a / 10, 0.08)])


def tenement_face(fr, wall_mat, floors, ground, upper, style, neglect=1.0, door_bay=None, shop=None, bay=12.0):
    """Brick walk-up: stone plinth, a belt over the ground floor, tall sash windows in deep
    reveals, a heavy roof cornice. `door_bay` adds a stoop; `shop` is (u0, u1) on the ground floor."""
    height = ground + upper * (floors - 1)
    bays = int(fr.w // bay)
    margin = (fr.w - bays * bay) / 2
    win_w, win_h, depth = 5.2, 8.0, 1.25
    rows = []
    for floor in range(floors):
        base = 0 if floor == 0 else ground + upper * (floor - 1)
        sill = 4.6 if floor == 0 else 2.2
        v0, v1 = base + sill, base + sill + (win_h if floor else win_h - 0.6)
        holes = []
        for b in range(bays):
            cx = margin + (b + 0.5) * bay
            u0, u1 = cx - win_w / 2, cx + win_w / 2
            if floor == 0 and shop and u1 > shop[0] - 1 and u0 < shop[1] + 1:
                continue
            if floor == 0 and door_bay == b:
                continue
            holes.append((u0, u1))
            fr.reveal(wall_mat, u0, u1, v0, v1, depth)
            fr.room(u0, u1, v0, v1, depth)
            sash(fr, u0, u1, v0, v1, depth, "PaintWhite" if style == "hood" else "PaintDark", pick_condition(neglect * (1.5 if floor == 0 else 1)), pick_dressing())
            surround(fr, u0, u1, v0, v1, style)
        rows.append((v0, v1, holes))
    # the ground floor's openings (door, shop) are cut as extra rows when they reach the foot
    if shop or door_bay is not None:
        extra = []
        if shop:
            extra.append((shop[0], shop[1], SIDEWALK_TOP, 11.2))
        ground_rows = []
        ws = rows[0]
        holes0 = list(ws[2])
        door = None
        if door_bay is not None:
            cx = margin + (door_bay + 0.5) * bay
            door = (cx - 2.8, cx + 2.8, 5.6, 14.0 if ground > 14.5 else 13.2)
        # split the ground floor by the tallest opening's bands
        lines = sorted({SIDEWALK_TOP, ws[0], ws[1], *(e[2] for e in extra), *(e[3] for e in extra), *( (door[2], door[3]) if door else ())})
        for a, b in zip(lines, lines[1:]):
            hs = []
            if a >= ws[0] - 1e-6 and b <= ws[1] + 1e-6:
                hs.extend(holes0)
            for e in extra:
                if a >= e[2] - 1e-6 and b <= e[3] + 1e-6:
                    hs.append((e[0], e[1]))
            if door and a >= door[2] - 1e-6 and b <= door[3] + 1e-6:
                hs.append((door[0], door[1]))
            ground_rows.append((a, b, hs))
        rows = ground_rows + rows[1:]
    fr.wall(wall_mat, height, rows, foot=SIDEWALK_TOP - 0.2)
    skip = [(shop[0] - 1, shop[1] + 1)] if shop else []
    plinth(fr, 0, fr.w, skip=skip)
    fr.box("Stone", 0, fr.w, ground - 0.1, ground + 0.5, 0, 0.5)  # belt over the ground floor
    fr.box("Stone", 0, fr.w, ground + upper * (floors - 1) - 3.6, ground + upper * (floors - 1) - 3.2, 0, 0.3)
    cornice(fr, height)
    if door_bay is not None:
        cx = margin + (door_bay + 0.5) * bay
        stoop(fr, cx)
    return height


def stoop(fr, cx):
    """A stone stoop up to a recessed door, with a solid cheek wall running along the building."""
    top = 5.6
    door_u0, door_u1 = cx - 2.8, cx + 2.8
    fr.reveal("Stone", door_u0, door_u1, top, 13.2, 2.2)
    fr.rect("Room", door_u0, door_u1, top, 13.2, -2.3)
    fr.rect("Detail", cx - 2.0, cx + 2.0, top, 12.2, -2.2, D_DOOR)
    fr.box("PaintDark", door_u0, cx - 2.0, top, 12.2, -2.3, -1.9)
    fr.box("PaintDark", cx + 2.0, door_u1, top, 12.2, -2.3, -1.9)
    fr.box("PaintDark", door_u0, door_u1, 12.2, 13.2, -2.3, -1.9)
    # portal
    fr.box("Stone", door_u0 - 1.0, door_u0, top, 13.2, 0, 0.5)
    fr.box("Stone", door_u1, door_u1 + 1.0, top, 13.2, 0, 0.5)
    fr.box("Stone", door_u0 - 1.4, door_u1 + 1.4, 13.2, 14.0, 0, 0.8)
    fr.box("Stone", door_u0 - 1.7, door_u1 + 1.7, 14.0, 14.4, 0, 1.15)
    # landing and stairs (solid meshes the player can walk on)
    land = 8.5
    g = fr.group + "Stoop"
    f2 = Fr(g, fr.o, fr.n, fr.w)
    f2.box("Stone", cx - 4.2, cx + 4.2, SIDEWALK_TOP, top, 0, land)
    steps = 7
    rise = (top - SIDEWALK_TOP) / steps
    for k in range(steps):
        z1 = top - rise * (k + 1) + rise
        f2.box("Stone", cx + 4.2 + k * 1.1, cx + 4.2 + (k + 1) * 1.1, SIDEWALK_TOP, z1 - rise + rise, 0.8, land - 0.8, ends=True)
    f2.box("Stone", cx + 4.2, cx + 4.2 + steps * 1.1 + 0.5, SIDEWALK_TOP, top + 0.6, land - 0.8, land)
    f2.box("Stone", cx - 4.2, cx + 4.2, top, top + 2.6, land - 0.5, land)
    f2.box("Stone", cx - 4.2, cx - 3.7, top, top + 2.6, 0, land)
    f2.box("Stone", cx - 4.4, cx + 4.4, top + 2.6, top + 3.0, land - 0.7, land + 0.2)


def shopfront(fr, u0, u1):
    """A walk-in shop: stone piers, a fascia with an old sign, stall risers, real breakable display
    panes each side of a recessed door left ajar, and a room behind you can stand in."""
    deep = 15.0
    top, floor_z = 11.2, SIDEWALK_TOP
    cx = (u0 + u1) / 2
    fr.box("Stone", u0 - 1.1, u0, floor_z - 0.2, top + 1.8, 0, 0.8)
    fr.box("Stone", u1, u1 + 1.1, floor_z - 0.2, top + 1.8, 0, 0.8)
    fr.box("PaintDark", u0, u1, top - 1.3, top + 1.6, -0.3, 0.55)
    fr.box("Stone", u0 - 1.1, u1 + 1.1, top + 1.8, top + 2.3, 0, 1.2)
    fr.rect("Sign", u0 + 0.5, u1 - 0.5, top - 1.05, top + 1.35, 0.57, (0, 0, 1, 1))
    # room
    a, b = u0, u1
    t = TILE["Stone"]
    fr.rect("Room", a, b, floor_z, top, -deep)
    add(fr.group, "Room", [fr.p(a, floor_z, 0), fr.p(a, floor_z, -deep), fr.p(a, top, -deep), fr.p(a, top, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    add(fr.group, "Room", [fr.p(b, floor_z, -deep), fr.p(b, floor_z, 0), fr.p(b, top, 0), fr.p(b, top, -deep)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    add(fr.group, "Room", [fr.p(a, top, -deep), fr.p(b, top, -deep), fr.p(b, top, 0), fr.p(a, top, 0)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    add(fr.group, "Paver", [fr.p(a, floor_z, 0), fr.p(b, floor_z, 0), fr.p(b, floor_z, -deep), fr.p(a, floor_z, -deep)],
        [(a / 10, 0), (b / 10, 0), (b / 10, deep / 10), (a / 10, deep / 10)])
    # empty shelves down the back and one side
    for k in range(3):
        z = floor_z + 1.8 + k * 2.4
        fr.box("PaintDark", a + 1, b - 1, z, z + 0.2, -deep, -deep + 1.8, ends=True)
    for k in range(3):
        fr.box("PaintDark", a + 1 + k * (b - a - 2) / 2 - 0.1, a + 1 + k * (b - a - 2) / 2 + 0.1, floor_z, floor_z + 8.4, -deep, -deep + 1.8)
    # glazing: door recessed in the middle, display windows either side over stall risers
    door_w = 5.2
    d0, d1 = cx - door_w / 2, cx + door_w / 2
    recess = 3.0
    riser = 3.0
    head = top - 1.3
    for s0, s1 in ((u0 + 0.2, d0), (d1, u1 - 0.2)):
        fr.box("Stone", s0, s1, floor_z, riser, -0.7, 0.05)
        fr.box("PaintDark", s0, s1, riser, riser + 0.25, -0.7, -0.2)
        fr.box("PaintDark", s0, s1, head - 0.25, head, -0.7, -0.2)
        fr.box("PaintDark", s0, s0 + 0.25, riser, head, -0.7, -0.2)
        fr.box("PaintDark", s1 - 0.25, s1, riser, head, -0.7, -0.2)
        centre = fr.p((s0 + s1) / 2, (riser + head) / 2, -0.45)
        along = abs(fr.u.x) > 0.5
        size = (s1 - s0 - 0.5, 0.3, head - riser - 0.5) if along else (0.3, s1 - s0 - 0.5, head - riser - 0.5)
        panes.append((tuple(centre), size))
    # entry recess: splayed side lights, ceiling, and an open door
    for side, x in ((-1, d0), (1, d1)):
        fr.box("PaintDark", x - 0.12, x + 0.12, floor_z, head, -recess, -0.2)
    fr.box("PaintDark", d0, d1, head - 0.6, head, -recess, -0.2)
    hinge = fr.p(d1 - 0.1, floor_z, -recess)
    leaf_dir = (fr.u * math.cos(math.radians(70)) * -1 + fr.n * -math.sin(math.radians(70)))
    corner = [hinge, hinge + leaf_dir * 4.4, hinge + leaf_dir * 4.4 + Z * 7.6, hinge + Z * 7.6]
    a0, b0, c0, d0_ = D_DOOR
    add(fr.group, "Detail", corner, [(a0, b0), (c0, b0), (c0, d0_), (a0, d0_)])
    add(fr.group, "Detail", [corner[1], corner[0], corner[3], corner[2]], [(a0, b0), (c0, b0), (c0, d0_), (a0, d0_)])
    return deep


# --- buildings -------------------------------------------------------------------------------------


def tenement(group, x0, y0, x1, y1, wall, floors, style, street, neglect=1.0, door=None, shop_side=None, shop=None):
    b = Building(group, x0, y0, x1, y1)
    ground, upper = 15.0, 12.6
    height = ground + upper * (floors - 1)
    for side in "SNEW":
        fr = b.frame(side)
        if side in street:
            tenement_face(fr, wall, floors, ground, upper, style, neglect,
                          door_bay=door if side == street[0] else None,
                          shop=shop if side == shop_side else None)
            if shop and side == shop_side:
                shopfront(fr, *shop)
        else:
            fr.rect(wall, 0, fr.w, 0, height, 0)
            cornice(fr, height, deep=0.8)
    b.roof(height)
    return b, height


def office_face(fr, floors, ground, upper, bay=11.0, lobby=True):
    """Post-war concrete block: board-formed piers run the full height, spandrels are set back,
    ribbon steel windows sit deep between them, and the ground floor is a dark glazed lobby."""
    height = ground + upper * floors
    bays = int(fr.w // bay)
    margin = (fr.w - bays * bay) / 2
    pier = 1.7
    depth = 1.6
    rows = []
    for floor in range(floors):
        base = ground + upper * floor
        v0, v1 = base + 2.8, base + upper - 1.0
        holes = []
        for b in range(bays):
            u0 = margin + b * bay + pier / 2
            u1 = margin + (b + 1) * bay - pier / 2
            holes.append((u0, u1))
            fr.reveal("Concrete", u0, u1, v0, v1, depth)
            fr.room(u0, u1, v0, v1, depth, deep=8.0, spread=1.0)
            cond = rng.choice(["grimy", "grimy", "clean", "cracked", "holed", "grimy", "missing"])
            steel_window(fr, u0, u1, v0, v1, depth, "PaintDark", 4, 3, cond)
            if rng.random() < 0.3:
                blinds(fr, u0 + 0.1, u1 - 0.1, v0, v1 - 0.1, -depth - 0.35)
            fr.box("Stone", u0 - 0.05, u1 + 0.05, v0 - 0.3, v0, 0, 0.3)
        rows.append((v0, v1, holes))
    # the lobby: a wide opening behind the piers
    lobby_rows = [(SIDEWALK_TOP, ground - 2.2, [(margin + pier, fr.w - margin - pier)])] if lobby else []
    fr.wall("Concrete", height, lobby_rows + rows, foot=SIDEWALK_TOP - 0.2)
    if lobby:
        u0, u1 = margin + pier, fr.w - margin - pier
        fr.reveal("Concrete", u0, u1, SIDEWALK_TOP, ground - 2.2, 5.0)
        fr.rect("Room", u0, u1, SIDEWALK_TOP, ground - 2.2, -11.0)
        add(fr.group, "Paver", [fr.p(u0, SIDEWALK_TOP, 0), fr.p(u1, SIDEWALK_TOP, 0), fr.p(u1, SIDEWALK_TOP, -11), fr.p(u0, SIDEWALK_TOP, -11)],
            [(u0 / 10, 0), (u1 / 10, 0), (u1 / 10, 1.1), (u0 / 10, 1.1)])
        # storey-height glass behind columns
        x = u0
        while x < u1 - 0.1:
            x2 = min(x + bay, u1)
            cond = rng.choice(["grimy", "grimy", "cracked", "holed", "missing"])
            steel_window(fr, x, x2, SIDEWALK_TOP + 0.6, ground - 2.2, 5.0, "PaintDark", 2, 2, cond)
            x = x2
    # piers proud of everything, full height
    for b in range(bays + 1):
        u = margin + b * bay
        fr.box("Concrete", u - pier / 2 - 0.1, u + pier / 2 + 0.1, SIDEWALK_TOP - 0.2, height - 0.4, 0, 0.5)
    fr.box("Concrete", 0, fr.w, height - 2.4, height, 0, 0.8)
    fr.box("Concrete", 0, fr.w, ground - 2.2, ground, 0, 0.9)  # canopy line
    return height


def office(group, x0, y0, x1, y1, floors, street):
    b = Building(group, x0, y0, x1, y1)
    ground, upper = 16.0, 12.0
    height = ground + upper * floors
    for side in "SNEW":
        fr = b.frame(side)
        if side in street:
            office_face(fr, floors, ground, upper)
        else:
            fr.rect("Concrete", 0, fr.w, 0, height, 0)
    b.roof(height)
    return b, height


def water_tank(group, x, y, z):
    fr = Fr(group, (x, y, z), (0, -1, 0), 1)
    for ang in (0.8, 2.4, 3.9, 5.5):
        tube(group, "Dark", Vector((x + 3 * math.cos(ang), y + 3 * math.sin(ang), z)), Vector((x + 2.4 * math.cos(ang), y + 2.4 * math.sin(ang), z + 5)), 0.2, 0.15, 5)
    tube(group, "Dark", Vector((x, y, z + 5)), Vector((x, y, z + 12)), 4.2, 4.2, 14)
    tube(group, "Dark", Vector((x, y, z + 12)), Vector((x, y, z + 14.2)), 4.3, 0.2, 14)


# --- pipes, poles, wires ---------------------------------------------------------------------------


def tube(group, mat, a, c, r0, r1, sides=8, smooth=True):
    a, c = Vector(a), Vector(c)
    ax = c - a
    if ax.length < 1e-4:
        return
    ax.normalize()
    up = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    s = ax.cross(up).normalized()
    t = ax.cross(s).normalized()
    length = (c - a).length
    tile = TILE.get(mat, 4)
    for k in range(sides):
        q0, q1 = k * math.tau / sides, (k + 1) * math.tau / sides
        p0 = a + (s * math.cos(q0) + t * math.sin(q0)) * r0
        p1 = a + (s * math.cos(q1) + t * math.sin(q1)) * r0
        p2 = c + (s * math.cos(q1) + t * math.sin(q1)) * r1
        p3 = c + (s * math.cos(q0) + t * math.sin(q0)) * r1
        u0, u1 = k / sides, (k + 1) / sides
        add(group, mat, [p0, p1, p2, p3], [(u0, 0), (u1, 0), (u1, length / tile), (u0, length / tile)])
    meshes[(group, mat)]["smooth"] = smooth


def cap(group, mat, c, normal, r, sides=8):
    """Closes a tube's end."""
    n = Vector(normal).normalized()
    up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
    s = n.cross(up).normalized()
    t = n.cross(s).normalized()
    c = Vector(c)
    for k in range(sides):
        q0, q1 = k * math.tau / sides, (k + 1) * math.tau / sides
        add(group, mat, [c, c + (s * math.cos(q0) + t * math.sin(q0)) * r, c + (s * math.cos(q1) + t * math.sin(q1)) * r],
            [(0.5, 0.5), (0.5 + 0.5 * math.cos(q0), 0.5 + 0.5 * math.sin(q0)), (0.5 + 0.5 * math.cos(q1), 0.5 + 0.5 * math.sin(q1))])


def block(group, mat, c, size, yaw=0.0, uv=None):
    """A free box with all six faces; `yaw` turns it about Z."""
    cx, cy, cz = c
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    co, si = math.cos(yaw), math.sin(yaw)

    def P(x, y, z):
        return (cx + x * co - y * si, cy + x * si + y * co, cz + z)

    t = TILE.get(mat, 3)
    faces = [
        ((-sx, -sy, -sz), (sx, -sy, -sz), (sx, -sy, sz), (-sx, -sy, sz)),
        ((sx, sy, -sz), (-sx, sy, -sz), (-sx, sy, sz), (sx, sy, sz)),
        ((sx, -sy, -sz), (sx, sy, -sz), (sx, sy, sz), (sx, -sy, sz)),
        ((-sx, sy, -sz), (-sx, -sy, -sz), (-sx, -sy, sz), (-sx, sy, sz)),
        ((-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)),
        ((-sx, sy, -sz), (sx, sy, -sz), (sx, -sy, -sz), (-sx, -sy, -sz)),
    ]
    for f in faces:
        if uv:
            a, b, c2, d = uv
            uvs = [(a, b), (c2, b), (c2, d), (a, d)]
        else:
            w = (Vector(f[1]) - Vector(f[0])).length
            h = (Vector(f[2]) - Vector(f[1])).length
            uvs = [(0, 0), (w / t, 0), (w / t, h / t), (0, h / t)]
        add(group, mat, [P(*v) for v in f], uvs)


def signal_head(group, pos, facing_x=0.0, facing_y=-1.0):
    """A three-lens signal with hooded visors, on a yellow housing."""
    p = Vector(pos)
    n = Vector((facing_x, facing_y, 0)).normalized()
    yaw = math.atan2(-n.x, n.y) + math.pi
    block(group, "Signal", p, (1.05, 0.8, 3.1), yaw)
    block(group, "PaintDark", p - n * 0.5, (1.4, 0.05, 3.5), yaw)
    for k in (-1, 0, 1):
        c = p + Vector((0, 0, k * 1.0)) + n * 0.41
        cap(group, "Lens", c, n, 0.36, 10)
        # the visor: an open half-tube over each lens
        s = Vector((n.y, -n.x, 0)).normalized() if abs(n.z) < 0.9 else Vector((1, 0, 0))
        for j in range(5):
            q0, q1 = math.pi * j / 5, math.pi * (j + 1) / 5
            a0 = c + (s * math.cos(q0) + Z * math.sin(q0)) * 0.42
            a1 = c + (s * math.cos(q1) + Z * math.sin(q1)) * 0.42
            add(group, "Signal", [a0, a1, a1 + n * 0.75, a0 + n * 0.75], [(0, 0), (1, 0), (1, 1), (0, 1)])
            add(group, "Signal", [a1, a0, a0 + n * 0.75, a1 + n * 0.75], [(0, 0), (1, 0), (1, 1), (0, 1)])


def traffic_mast(group, base, reach_dir, face):
    """Mast-arm signal with its pedestrian box, push button and cabinet."""
    b = Vector(base)
    r = Vector(reach_dir).normalized()
    tube(group, "PaintDark", b, b + Z * 2.0, 0.65, 0.5, 10)
    tube(group, "PaintDark", b + Z * 2.0, b + Z * 22, 0.45, 0.32, 10)
    start = b + Z * 19.8
    end = start + r * 25 + Z * 1.6
    tube(group, "PaintDark", start, end, 0.28, 0.12, 8)
    tube(group, "PaintDark", b + Z * 22, start + r * 12 + Z * 0.8, 0.07, 0.07, 5)  # tie rod
    for along in (12, 23):
        h = start + (end - start) * (along / 25)
        signal_head(group, h - Z * 2.2, face[0], face[1])
        tube(group, "PaintDark", h, h - Z * 0.7, 0.07, 0.07, 5)
    n = Vector(face).normalized() if len(face) == 3 else Vector((face[0], face[1], 0)).normalized()
    signal_head(group, b + Z * 13 + n * 0.9, face[0], face[1])
    # walk signal: a box on an arm, facing along the crossing
    walk_dir = Vector((-r.x * 0 + r.y, r.x, 0)).normalized() * -1
    box_c = b + Z * 9.4 + r.normalized() * 1.6
    yaw = math.atan2(-walk_dir.x, walk_dir.y) + math.pi
    block(group, "Signal", box_c, (2.2, 0.8, 2.2), yaw)
    s = Vector((walk_dir.y, -walk_dir.x, 0))
    face_c = box_c + walk_dir * 0.42
    a, b_, c, d = D_WALK
    add(group, "Detail", [face_c - s * 0.92 - Z * 0.92, face_c + s * 0.92 - Z * 0.92, face_c + s * 0.92 + Z * 0.92, face_c - s * 0.92 + Z * 0.92],
        [(a, b_), (c, b_), (c, d), (a, d)])
    tube(group, "Signal", b + Z * 9.4, box_c, 0.09, 0.09, 5)
    block(group, "PaintDark", b + Z * 4.3 + walk_dir * 0.5, (0.5, 0.35, 0.8), yaw)
    block(group, "Signal", b + Z * 4.3 + walk_dir * 0.7, (0.2, 0.08, 0.2), yaw)
    # controller cabinet beside the pole
    block(group, "PaintDark", b + r * -1.6 + Z * 2.4, (1.6, 1.0, 2.8))


def utility_pole(group, base, along):
    """Wood pole with crossarms, insulators, a transformer and a tied-on junction box."""
    b = Vector(base)
    a = Vector(along).normalized()
    tube(group, "Bark", b, b + Z * 34, 0.62, 0.38, 8)
    side = Vector((a.y, -a.x, 0))
    tops = []
    for z, half in ((32.6, 4.4), (30.4, 3.6)):
        c = b + Z * z
        tube(group, "Bark", c - side * half, c + side * half, 0.17, 0.17, 5)
        for k in (-1, -0.45, 0.45, 1):
            ins = c + side * (half * k * 0.92)
            tube(group, "Dark", ins, ins + Z * 0.55, 0.09, 0.06, 5)
            tops.append(ins + Z * 0.55)
    tube(group, "Dark", b + Z * 26.6 + side * 1.1, b + Z * 23 + side * 1.1, 1.0, 1.0, 10)  # transformer
    cap(group, "Dark", b + Z * 26.6 + side * 1.1, Z, 1.0, 10)
    tube(group, "Dark", b + Z * 26.6 + side * 1.1, b + Z * 27.3 + side * 1.1, 0.25, 0.1, 5)
    block(group, "PaintDark", b + Z * 12 - a * 0.9, (1.8, 1.0, 2.6), math.atan2(a.y, a.x))
    tube(group, "Dark", b + Z * 12, b + Z * 30, 0.08, 0.08, 5)  # conduit
    a0, b0, c0, d0 = D_NOTICE
    fac = -side
    p = b + Z * 7 + fac * 0.66
    s = a * 0.9
    add(group, "Detail", [p - s - Z * 1.3, p + s - Z * 1.3, p + s + Z * 1.3, p - s + Z * 1.3], [(a0, b0), (c0, b0), (c0, d0), (a0, d0)])
    return tops


def wire(group, a, c, sag):
    a, c = Vector(a), Vector(c)
    steps = 10
    prev = a
    for k in range(1, steps + 1):
        t = k / steps
        p = a + (c - a) * t
        p.z -= sag * 4 * t * (1 - t)
        tube(group, "Dark", prev, p, 0.05, 0.05, 3, smooth=False)
        prev = p


def street_lamp(group, base, reach):
    b = Vector(base)
    r = Vector(reach).normalized()
    tube(group, "PaintDark", b, b + Z * 1.8, 0.55, 0.42, 10)
    tube(group, "PaintDark", b + Z * 1.8, b + Z * 20, 0.34, 0.2, 10)
    prev = b + Z * 20
    for k in range(1, 7):
        ang = k / 6 * math.pi / 2
        p = b + Z * (20 + math.sin(ang) * 3) + r * (1 - math.cos(ang)) * 5
        tube(group, "PaintDark", prev, p, 0.17, 0.14, 6)
        prev = p
    block(group, "PaintDark", prev + r * 1.1, (2.8, 1.0, 0.45), math.atan2(r.y, r.x))
    block(group, "Lens", prev + r * 1.1 - Z * 0.3, (2.0, 0.7, 0.2), math.atan2(r.y, r.x))


def hydrant(group, pos):
    p = Vector(pos)
    m = "Hydrant"
    tube(group, m, p, p + Z * 0.3, 0.62, 0.62, 12)
    cap(group, m, p + Z * 0.3, Z, 0.62, 12)
    tube(group, m, p + Z * 0.3, p + Z * 2.25, 0.4, 0.37, 12)
    tube(group, m, p + Z * 2.25, p + Z * 2.45, 0.54, 0.54, 12)
    cap(group, m, p + Z * 2.45, Z, 0.54, 12)
    tube(group, m, p + Z * 2.45, p + Z * 2.95, 0.43, 0.14, 12)
    tube(group, m, p + Z * 2.95, p + Z * 3.2, 0.13, 0.11, 6)
    cap(group, m, p + Z * 3.2, Z, 0.11, 6)
    for k in range(6):  # flange bolts
        a = k * math.tau / 6
        block(group, "Dark", p + Vector((math.cos(a) * 0.48, math.sin(a) * 0.48, 2.5)), (0.09, 0.09, 0.1))
    for d in (Vector((1, 0, 0)), Vector((-1, 0, 0))):
        c = p + Z * 1.75
        tube(group, m, c, c + d * 0.72, 0.17, 0.17, 8)
        cap(group, m, c + d * 0.72, d, 0.2, 8)
    c = p + Z * 1.75
    tube(group, m, c, c + Vector((0, -0.72, 0)), 0.3, 0.3, 10)
    cap(group, m, c + Vector((0, -0.72, 0)), Vector((0, -1, 0)), 0.34, 10)


def wire_bin(group, pos):
    p = Vector(pos)
    for k in (0, 1):
        z = 3.6 * k
        r = 1.0 + 0.24 * k
        for j in range(16):
            q0, q1 = j * math.tau / 16, (j + 1) * math.tau / 16
            tube(group, "PaintDark", p + Vector((math.cos(q0) * r, math.sin(q0) * r, z)), p + Vector((math.cos(q1) * r, math.sin(q1) * r, z)), 0.05, 0.05, 3, smooth=False)
    for j in range(16):
        q = j * math.tau / 16
        tube(group, "PaintDark", p + Vector((math.cos(q), math.sin(q), 0)), p + Vector((math.cos(q) * 1.24, math.sin(q) * 1.24, 3.6)), 0.03, 0.03, 3, smooth=False)
    for z in (1.2, 2.4):
        r = 1.0 + 0.24 * z / 3.6
        for j in range(16):
            q0, q1 = j * math.tau / 16, (j + 1) * math.tau / 16
            tube(group, "PaintDark", p + Vector((math.cos(q0) * r, math.sin(q0) * r, z)), p + Vector((math.cos(q1) * r, math.sin(q1) * r, z)), 0.025, 0.025, 3, smooth=False)
    for j in range(8):  # rubbish inside
        a = rng.uniform(0, math.tau)
        block(group, "Dark", p + Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, rng.uniform(0.4, 1.8))), (rng.uniform(0.3, 0.8), rng.uniform(0.3, 0.8), rng.uniform(0.2, 0.7)), rng.uniform(0, 3))


# --- cars ------------------------------------------------------------------------------------------

# Stations along a sedan's length: y, half-width, sill z, shoulder z, top z (hood, roof or deck),
# and how far the roof's edge sits in from the side.
SEDAN = [
    (-7.2, 2.2, 1.45, 2.05, 2.3, 0.5),
    (-6.9, 2.6, 1.2, 2.2, 2.75, 0.2),
    (-5.2, 2.75, 1.05, 2.4, 2.95, 0.12),
    (-3.2, 2.8, 1.0, 2.5, 3.05, 0.14),
    (-2.3, 2.8, 1.0, 2.55, 3.15, 0.2),
    (-1.0, 2.8, 1.0, 2.6, 4.35, 0.62),
    (1.8, 2.8, 1.0, 2.6, 4.45, 0.66),
    (3.0, 2.8, 1.0, 2.55, 3.9, 0.45),
    (4.0, 2.8, 1.0, 2.5, 3.05, 0.2),
    (6.0, 2.72, 1.05, 2.4, 2.85, 0.15),
    (7.0, 2.5, 1.2, 2.15, 2.5, 0.25),
    (7.25, 2.1, 1.45, 1.95, 2.15, 0.5),
]
CABIN_STATIONS = (4, 7)


def car(index, pos, yaw, color, flat=(0.0, 0.0), burnt=False):
    """A sedan: lofted body, glass, wheels in dark arches, bumpers, lamps, seams and a dark cabin."""
    group = f"Car{index}"
    co, si = math.cos(yaw), math.sin(yaw)
    px, py, pz = pos
    pitch, roll = flat

    def W(x, y, z):
        # tilt for flat tyres, then yaw into place
        z2 = z + y * pitch + x * roll
        return Vector((px + x * co - y * si, py + x * si + y * co, pz + z2))

    def Q(mat, pts, uv=None, g=None):
        # every face of the body looks away from the car's middle, whichever way it was listed
        uvs = list(uv or [(0, 0), (1, 0), (1, 1), (0, 1)])
        v = [Vector(p) for p in pts]
        normal = (v[1] - v[0]).cross(v[2] - v[1])
        middle = sum(v, Vector((0, 0, 0))) / len(v)
        if normal.dot(middle - Vector((0, 0, 2.2))) < 0:
            pts, uvs = list(pts)[::-1], uvs[::-1]
        add(g or group, mat, [W(*p) for p in pts], uvs)

    n = len(SEDAN)
    stations = []
    for y, w, sill, shoulder, top, inset in SEDAN:
        roof_w = w - inset
        stations.append((y, [(w * 0.92, sill), (w, sill + 0.25), (w, shoulder - 0.35), (w - 0.05, shoulder), (roof_w, top - 0.08), (roof_w - 0.3, top), (0, top + 0.1)]))
    t = TILE["CarBody"]
    for side in (1, -1):
        for i in range(n - 1):
            y0, p0 = stations[i]
            y1, p1 = stations[i + 1]
            for j in range(len(p0) - 1):
                a = (side * p0[j][0], y0, p0[j][1])
                b = (side * p1[j][0], y1, p1[j][1])
                c = (side * p1[j + 1][0], y1, p1[j + 1][1])
                d = (side * p0[j + 1][0], y0, p0[j + 1][1])
                glass = j == 3 and CABIN_STATIONS[0] <= i < CABIN_STATIONS[1]
                mat = "CarGlass" if glass else "CarBody"
                uv = [(a[1] / t, a[2] / t), (b[1] / t, b[2] / t), (c[1] / t, c[2] / t), (d[1] / t, d[2] / t)]
                pts = [a, b, c, d] if side > 0 else [b, a, d, c]
                uvs = uv if side > 0 else [uv[1], uv[0], uv[3], uv[2]]
                # the lofted faces wind by side so normals point out
                Q(mat, pts[::-1] if side > 0 else pts[::-1], uvs[::-1])
    # end caps
    for i, sign in ((0, -1), (n - 1, 1)):
        y, p = stations[i]
        for j in range(len(p) - 1):
            pts = [(-p[j][0], y, p[j][1]), (p[j][0], y, p[j][1]), (p[j + 1][0], y, p[j + 1][1]), (-p[j + 1][0], y, p[j + 1][1])]
            Q("CarBody", pts if sign < 0 else pts[::-1])
    # underside
    Q("Dark", [(-2.5, -7, 1.0), (2.5, -7, 1.0), (2.5, 7, 1.0), (-2.5, 7, 1.0)][::-1])
    # windscreen and rear screen, over the body
    for (y0, top0, w0), (y1, top1, w1) in (
        (((SEDAN[4][0] + 0.15), SEDAN[4][3] + 0.1, 2.45), ((SEDAN[5][0] - 0.1), SEDAN[5][4] - 0.12, 2.05)),
        (((SEDAN[8][0] - 0.15), SEDAN[8][3] + 0.2, 2.5), ((SEDAN[7][0]), SEDAN[7][4] - 0.05, 2.12)),
    ):
        Q("CarGlass", [(-w0, y0, top0 + 0.1), (w0, y0, top0 + 0.1), (w1, y1, top1 + 0.1), (-w1, y1, top1 + 0.1)], g=group)
        Q("CarGlass", [(-w1, y1, top1 + 0.1), (w1, y1, top1 + 0.1), (w0, y0, top0 + 0.1), (-w0, y0, top0 + 0.1)], g=group)
    # pillars and trim over the side glass
    for side in (1, -1):
        outer = 2.8 - 0.32
        for y, wide in ((0.45, 0.2), (-0.95, 0.18), (1.75, 0.18)):
            a = (side * 2.84, y - wide, 2.56)
            b = (side * 2.84, y + wide, 2.56)
            c = (side * 2.2, y + wide, 4.3)
            d = (side * 2.2, y - wide, 4.3)
            Q("CarBody", [a, b, c, d] if side > 0 else [b, a, d, c])
        # door seams and handles
        for y in (-2.1, 0.5, 2.95):
            a = (side * 2.83, y - 0.03, 1.3)
            b = (side * 2.83, y + 0.03, 1.3)
            c = (side * 2.83, y + 0.03, 2.55)
            d = (side * 2.83, y - 0.03, 2.55)
            Q("Dark", [a, b, c, d] if side > 0 else [b, a, d, c])
        for y in (-0.2, 2.3):
            block(group, "Dark", tuple(W(side * 2.84, y, 2.38)), (0.08, 0.5, 0.12), yaw)
        # rubbing strip
        a, b, c, d = (side * 2.83, -6.5, 1.72), (side * 2.83, 6.5, 1.72), (side * 2.83, 6.5, 1.84), (side * 2.83, -6.5, 1.84)
        Q("Dark", [a, b, c, d] if side > 0 else [b, a, d, c])
        # mirror
        block(group, "CarBody", tuple(W(side * 3.1, 2.6, 2.75)), (0.5, 0.25, 0.3), yaw)
    # bumpers, lamps, grille, plate
    block(group, "Dark", tuple(W(0, 7.2, 1.45)), (5.2, 0.5, 0.65), yaw)
    block(group, "Dark", tuple(W(0, -7.25, 1.5)), (5.2, 0.5, 0.65), yaw)
    a0, b0, c0, d0 = D_LAMPS
    mid = (a0 + c0) / 2
    for side in (1, -1):
        Q("Detail", [(side * 1.5, 7.27, 1.95), (side * 2.35, 7.2, 1.95), (side * 2.35, 7.2, 2.35), (side * 1.5, 7.27, 2.35)][:: side if side > 0 else -1],
          [(a0, b0), (mid, b0), (mid, d0), (a0, d0)])
        Q("Detail", [(side * 1.45, -7.24, 1.85), (side * 2.15, -7.24, 1.85), (side * 2.15, -7.24, 2.2), (side * 1.45, -7.24, 2.2)][:: -side if side < 0 else -1],
          [(mid, b0), (c0, b0), (c0, d0), (mid, d0)])
    g0, g1, g2, g3 = D_GRILLE
    Q("Detail", [(1.4, 7.28, 1.85), (-1.4, 7.28, 1.85), (-1.4, 7.28, 2.3), (1.4, 7.28, 2.3)][::-1], [(g0, g1), (g2, g1), (g2, g3), (g0, g3)])
    # a dark cabin so the glass has something behind it
    block(group, "Interior", tuple(W(0, 0.4, 2.3)), (4.8, 3.2, 1.2), yaw)
    for x in (-1.2, 1.2):
        block(group, "Interior", tuple(W(x, -0.2, 3.3)), (1.4, 0.5, 1.2), yaw)
    # wheels: a dark arch on the body, a tyre and a rim, proud of it
    for ax in (-4.3, 4.5):
        for side in (1, -1):
            c = W(side * 2.74, ax, 1.25)
            out = Vector((co * side, si * side, 0))
            tube(group, "Dark", c - out * 0.2, c + out * 0.02, 1.58, 1.58, 14)
            cap(group, "Dark", c + out * 0.02, out, 1.58, 14)
            wheel = W(side * 2.6, ax, 1.25 - (0.35 if flat != (0, 0) and rng.random() < 0.5 else 0))
            tube(group, "Tyre", wheel - out * 0.5, wheel + out * 0.32, 1.25, 1.25, 16)
            cap(group, "Tyre", wheel + out * 0.32, out, 1.25, 16)
            cap(group, "Rim", wheel + out * 0.34, out, 0.72, 12)
            tube(group, "Rim", wheel + out * 0.34, wheel + out * 0.42, 0.72, 0.5, 12)
            cap(group, "Dark", wheel + out * 0.43, out, 0.2, 8)
    meshes[(group, "CarBody")]["smooth"] = True
    # collider: cover for the game
    colliders.append((group, (px, py, pz + 2.3), (5.8 if abs(si) < 0.5 else 14.6, 14.6 if abs(si) < 0.5 else 5.8, 3.8), "CoverObject"))


# --- planting --------------------------------------------------------------------------------------


def blade(group, base, heading, lean, length, width, uv):
    u0, v0, u1, v1 = uv
    dx, dy = math.cos(heading), math.sin(heading)
    sx, sy = -dy, dx
    px, py, pz = base
    angle = lean
    segments = 3
    for k in range(segments):
        t0, t1 = k / segments, (k + 1) / segments
        step = length / segments
        nx = px + dx * math.sin(angle) * step
        ny = py + dy * math.sin(angle) * step
        nz = pz + math.cos(angle) * step
        w0, w1 = width * (1 - t0) / 2, width * (1 - t1) / 2
        vv0, vv1 = v0 + (v1 - v0) * t0, v0 + (v1 - v0) * t1
        add(group, "Foliage", [(px - sx * w0, py - sy * w0, pz), (px + sx * w0, py + sy * w0, pz), (nx + sx * w1, ny + sy * w1, nz), (nx - sx * w1, ny - sy * w1, nz)],
            [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)])
        px, py, pz = nx, ny, nz
        angle += rng.uniform(0.15, 0.32)


def grass_clump(x, y, z, count, tall):
    group = f"Green{int((x + 400) // 60)}x{int((y + 400) // 60)}"
    for _ in range(count):
        a, r = rng.uniform(0, math.tau), rng.random() ** 0.5 * 2.2
        blade(group, (x + math.cos(a) * r, y + math.sin(a) * r, z), rng.uniform(0, math.tau), rng.uniform(0.05, 0.42),
              rng.uniform(tall * 0.5, tall), rng.uniform(0.22, 0.36), BLADE)


def fern(x, y, z, scale=1.0):
    group = f"Green{int((x + 400) // 60)}x{int((y + 400) // 60)}"
    for k in range(11):
        heading = k * math.tau / 11 + rng.uniform(-0.25, 0.25)
        u0, v0, u1, v1 = FROND
        dx, dy = math.cos(heading), math.sin(heading)
        sx, sy = -dy, dx
        px, py, pz = x, y, z
        angle = rng.uniform(0.35, 0.75)
        length = rng.uniform(3.6, 5.8) * scale
        width = rng.uniform(2.2, 3.0) * scale
        segs = 5
        for j in range(segs):
            t0, t1 = j / segs, (j + 1) / segs
            s = length / segs
            nx = px + dx * math.sin(angle) * s
            ny = py + dy * math.sin(angle) * s
            nz = pz + math.cos(angle) * s
            vv0, vv1 = v0 + (v1 - v0) * t0, v0 + (v1 - v0) * t1
            add(group, "Foliage", [(px - sx * width / 2, py - sy * width / 2, pz), (px + sx * width / 2, py + sy * width / 2, pz), (nx + sx * width / 2, ny + sy * width / 2, nz), (nx - sx * width / 2, ny - sy * width / 2, nz)],
                [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)])
            px, py, pz = nx, ny, nz
            angle += 0.3


def leaf_card(group, c, size, uv):
    c = Vector(c)
    a = rng.uniform(0, math.tau)
    tilt = rng.uniform(-1.0, 1.0)
    u = Vector((math.cos(a), math.sin(a), 0)) * size / 2
    v = Vector((-math.sin(a) * math.sin(tilt), math.cos(a) * math.sin(tilt), math.cos(tilt))) * size / 2
    u0, v0, u1, v1 = uv
    add(group, "Foliage", [c - u - v, c + u - v, c + u + v, c - u + v], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def tree(index, base, height, spread):
    """A grown tree: a kinked trunk, limbs that fork twice, and leafy sprigs only on the twigs,
    so you see sky and branches through it as in the reference."""
    group = f"Tree{index}"
    b = Vector(base)
    trunk_h = height * 0.45
    top = b + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), trunk_h))
    tube(group, "Bark", b, top, height * 0.04, height * 0.026, 12)
    # root flare breaking the paving
    for k in range(5):
        a = k * math.tau / 5 + rng.uniform(-0.3, 0.3)
        tube(group, "Bark", b + Z * 1.4, b + Vector((math.cos(a) * height * 0.09, math.sin(a) * height * 0.09, -0.1)), height * 0.022, height * 0.008, 5)
    tips = []

    def limb(start, direction, length, radius, level):
        d = direction.normalized()
        steps = 3
        p = start
        for k in range(steps):
            q = p + (d * (length / steps))
            q += Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), rng.uniform(-0.06, 0.1))) * length * 0.35
            r0 = radius * (1 - 0.25 * k / steps)
            r1 = radius * (1 - 0.25 * (k + 1) / steps)
            tube(group, "Bark", p, q, r0, r1, 6 if level == 0 else 5)
            p = q
            d = (d + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(-0.05, 0.25)))).normalized()
        if level >= 2:
            tips.append(p)
            return
        for _ in range(3 if level == 0 else 2):
            a = rng.uniform(0, math.tau)
            nd = d + Vector((math.cos(a), math.sin(a), rng.uniform(-0.1, 0.5))) * rng.uniform(0.5, 0.9)
            limb(p, nd, length * rng.uniform(0.55, 0.75), radius * 0.6, level + 1)

    for k in range(5):
        a = k * math.tau / 5 + rng.uniform(-0.3, 0.3)
        direction = Vector((math.cos(a), math.sin(a), rng.uniform(0.5, 1.2)))
        limb(top + Z * rng.uniform(-trunk_h * 0.15, height * 0.12), direction, spread * rng.uniform(0.5, 0.7), height * 0.016, 0)
    for tip in tips:
        for _ in range(7):
            leaf_card(group, tip + Vector((rng.uniform(-2.8, 2.8), rng.uniform(-2.8, 2.8), rng.uniform(-2.0, 2.2))), rng.uniform(4.2, 6.8), SPRIG)


def ivy_patch(fr, u, v0, v1, width, keepouts):
    """Ivy climbing a wall from its foot: stems wander up, leaf cards sit on the brick, and it
    thins out as it climbs. Windows are left mostly clear, as real ivy gets cut back least there."""
    group = fr.group + "Ivy"
    u0, a0, u1, a1 = IVY
    climb = v0
    while climb < v1:
        t = (climb - v0) / max(1, v1 - v0)
        span = width * (1 - t * 0.75)
        for _ in range(int(9 * (1 - t * 0.5))):
            cu = u + rng.uniform(-span, span)
            cv = climb + rng.uniform(-1.5, 1.5)
            if any(a - 0.2 < cu < b + 0.2 and c < cv < d for a, b, c, d in keepouts) and rng.random() < 0.85:
                continue
            size = rng.uniform(3.6, 6.2)
            spin = rng.uniform(-0.5, 0.5)
            co, si = math.cos(spin) * size / 2, math.sin(spin) * size / 2
            h = rng.uniform(0.08, 0.5)
            add(group, "Foliage", [fr.p(cu - co + si, cv - si - co, h), fr.p(cu + co + si, cv + si - co, h), fr.p(cu + co - si, cv + si + co, h), fr.p(cu - co - si, cv - si + co, h)],
                [(u0, a0), (u1, a0), (u1, a1), (u0, a1)])
        climb += 1.6


# --- the street ------------------------------------------------------------------------------------


def poly_up(group, mat, pts, tile):
    """A flat polygon facing up, with world-space UVs."""
    pts = [Vector(p) for p in pts]
    area = sum(pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y for i in range(len(pts)))
    if area < 0:
        pts = pts[::-1]
    add(group, mat, pts, [(p.x / tile, p.y / tile) for p in pts])


def skirt(group, mat, a, b, z0, z1, tile, outward):
    """A vertical strip from a to b; `outward` says which way it faces."""
    a, b = Vector((a[0], a[1], z0)), Vector((b[0], b[1], z0))
    n = (b - a).cross(Z)
    if n.dot(Vector(outward)) < 0:
        a, b = b, a
    L = (b - a).length
    add(group, mat, [a, b, Vector((b.x, b.y, z1)), Vector((a.x, a.y, z1))], [(0, 0), (L / tile, 0), (L / tile, (z1 - z0) / tile), (0, (z1 - z0) / tile)])


def sidewalk_corner(group, sx, sy, build_x, build_y, far_x, far_y):
    """One quadrant's sidewalk: paving, a stone kerb that rounds the corner with a dropped ramp.
    (build_x, build_y) is the building line, (far_x, far_y) how far the strips run."""
    R = ROAD_HALF
    kerb = 0.9
    z = SIDEWALK_TOP
    arc = []
    for k in range(9):
        a = math.pi + k / 8 * math.pi / 2
        arc.append((R + KERB_R + math.cos(a) * KERB_R, R + KERB_R + math.sin(a) * KERB_R))
    inner = []
    for k in range(9):
        a = math.pi + k / 8 * math.pi / 2
        inner.append((R + KERB_R + math.cos(a) * (KERB_R - kerb), R + KERB_R + math.sin(a) * (KERB_R - kerb)))

    def S(p, zz=z):
        return (p[0] * sx, p[1] * sy, zz)

    # kerb top and face round the corner
    t = TILE["Stone"]
    for i in range(8):
        poly_up(group, "Stone", [S(arc[i]), S(arc[i + 1]), S(inner[i + 1]), S(inner[i])], t)
        skirt(group, "Stone", (arc[i][0] * sx, arc[i][1] * sy), (arc[i + 1][0] * sx, arc[i + 1][1] * sy), ROAD_TOP, z, t, (-sx, -sy, 0))
    # straight kerbs
    poly_up(group, "Stone", [S((R, R + KERB_R)), S((R + kerb, R + KERB_R)), S((R + kerb, far_y)), S((R, far_y))], t)
    skirt(group, "Stone", (R * sx, (R + KERB_R) * sy), (R * sx, far_y * sy), ROAD_TOP, z, t, (-sx, 0, 0))
    poly_up(group, "Stone", [S((R + KERB_R, R)), S((far_x, R)), S((far_x, R + kerb)), S((R + KERB_R, R + kerb))], t)
    skirt(group, "Stone", ((R + KERB_R) * sx, R * sy), (far_x * sx, R * sy), ROAD_TOP, z, t, (0, -sy, 0))
    # paving
    tp = TILE["Paver"]
    fan = [(build_x, build_y)] + inner
    poly_up(group, "Paver", [S(p) for p in fan], tp)
    poly_up(group, "Paver", [S((R + kerb, R + KERB_R)), S((build_x, R + KERB_R)), S((build_x, far_y)), S((R + kerb, far_y))], tp)
    poly_up(group, "Paver", [S((R + KERB_R, R + kerb)), S((far_x, R + kerb)), S((far_x, build_y)), S((R + KERB_R, build_y))], tp)
    # colliders
    mx, my = (R + far_x) / 2, (R + build_y) / 2
    colliders.append(("Sidewalk", (mx * sx, my * sy, z / 2), (far_x - R, build_y - R, z), None))
    mx, my = (R + build_x) / 2, (build_y + far_y) / 2
    colliders.append(("Sidewalk", (mx * sx, my * sy, z / 2), (build_x - R, far_y - build_y, z), None))


def road_marks():
    group = "Road"
    z = ROAD_TOP + 0.03
    R = ROAD_HALF

    def strip(x0, y0, x1, y1, uv):
        u0, v0, u1, v1 = uv
        ou, ov = rng.uniform(0, 0.5) * (u1 - u0), rng.uniform(0, 0.5) * (v1 - v0)
        add(group, "RoadPaint", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
            [(u0 + ou, v0 + ov), (u0 + ou + (u1 - u0) * 0.5, v0 + ov), (u0 + ou + (u1 - u0) * 0.5, v0 + ov + (v1 - v0) * 0.5), (u0 + ou, v0 + ov + (v1 - v0) * 0.5)])

    # zebra crossings on all four arms
    for side in (1, -1):
        for x in range(-16, 16, 4):
            strip(x, side * (R + 5.5) - 0.0, x + 2.0, side * (R + 16) - 0.0, WHITE_PAINT) if side > 0 else strip(x, side * (R + 16), x + 2.0, side * (R + 5.5), WHITE_PAINT)
        for y in range(-16, 16, 4):
            if side > 0:
                strip(R + 5.5, y, R + 16, y + 2.0, WHITE_PAINT)
            else:
                strip(-(R + 16), y, -(R + 5.5), y + 2.0, WHITE_PAINT)
    # stop bars
    strip(-R + 1.5, R + 19, -0.8, R + 20.5, WHITE_PAINT)
    strip(0.8, -(R + 20.5), R - 1.5, -(R + 19), WHITE_PAINT)
    strip(R + 19, 0.8, R + 20.5, R - 1.5, WHITE_PAINT)
    strip(-(R + 20.5), -R + 1.5, -(R + 19), -0.8, WHITE_PAINT)
    # double yellow and edge lines, broken into lengths so the wear doesn't repeat
    for y in range(int(R + 21), 266, 24):
        for x in (-0.6, 0.2):
            strip(x, y, x + 0.42, y + 24, YELLOW_PAINT)
        for x in (-R + 1.2, R - 1.6):
            strip(x, y, x + 0.4, y + 24, WHITE_PAINT)
    for x0 in range(int(R + 21), 150, 24):
        for sign in (1, -1):
            a = sign * x0
            b = sign * (x0 + 24)
            lo, hi = min(a, b), max(a, b)
            for y in (-0.6, 0.2):
                strip(lo, y, hi, y + 0.42, YELLOW_PAINT)
            for y in (-R + 1.2, R - 1.6):
                strip(lo, y, hi, y + 0.4, WHITE_PAINT)
    # cracks and tar patches, heavier in the crossing
    u0, v0, u1, v1 = CRACKS
    for _ in range(34):
        x, y = rng.uniform(-R, R), rng.uniform(-30, 260)
        if rng.random() < 0.35:
            x, y = rng.uniform(-110, 110), rng.uniform(-R, R)
        s = rng.uniform(5, 11)
        add(group, "RoadPaint", [(x - s, y - s, z + 0.005), (x + s, y - s, z + 0.005), (x + s, y + s, z + 0.005), (x - s, y + s, z + 0.005)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    u0, v0, u1, v1 = TAR
    for _ in range(9):
        x, y = rng.uniform(-R + 3, R - 9), rng.uniform(36, 250)
        w, h = rng.uniform(5, 11), rng.uniform(6, 16)
        add(group, "RoadPaint", [(x, y, z + 0.002), (x + w, y, z + 0.002), (x + w, y + h, z + 0.002), (x, y + h, z + 0.002)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    # manholes
    a, b, c, d = D_MANHOLE
    for x, y in ((7, 70), (-9, 150), (4, 225), (60, 4)):
        add(group, "Detail", [(x - 2, y - 2, z + 0.01), (x + 2, y - 2, z + 0.01), (x + 2, y + 2, z + 0.01), (x - 2, y + 2, z + 0.01)], [(a, b), (c, b), (c, d), (a, d)])


def road_surface():
    t = TILE["Asphalt"]
    z = ROAD_TOP + 0.015
    R = ROAD_HALF
    poly_up("Road", "Asphalt", [(-R, -40, z), (R, -40, z), (R, 266, z), (-R, 266, z)], t)
    poly_up("Road", "Asphalt", [(-150, -R, z), (-R, -R, z), (-R, R, z), (-150, R, z)], t)
    poly_up("Road", "Asphalt", [(R, -R, z), (150, -R, z), (150, R, z), (R, R, z)], t)


# --- composition -----------------------------------------------------------------------------------


def compose():
    road_surface()
    road_marks()
    build_x, build_y = 30, 30
    sidewalk_corner("Street", 1, 1, build_x, build_y, 150, 266)
    sidewalk_corner("Street", -1, 1, build_x, build_y, 150, 266)
    sidewalk_corner("Street", 1, -1, build_x, build_y, 150, 40)
    sidewalk_corner("Street", -1, -1, build_x, build_y, 150, 40)

    # east side of the street (Blender +X): an old brick walk-up on the corner with a shop
    t1, h1 = tenement("Tenement", 30, 30, 96, 126, "BrickRed", 5, "hood", "WS", neglect=1.0, door=4, shop_side="S", shop=(16, 50))
    t1.collider(15.0, h1)
    # the shop leaves a walk-in void in the ground floor: footprint minus the room
    # south face runs +X from x=30, so the shop spans x 46..80, y 30..45
    t1.collider(0, 15.0, 30, 30, 44.9, 126)
    t1.collider(0, 15.0, 81.1, 30, 96, 126)
    t1.collider(0, 15.0, 44.9, 45.0, 81.1, 126)
    t1.collider(11.2, 15.0, 44.9, 30, 81.1, 45.0)
    # then a browner, plainer, taller one
    t2, h2 = tenement("Tenement2", 30, 126, 88, 256, "BrickBrown", 6, "lintel", "W", neglect=1.4)
    t2.collider(0, h2)

    # west side: a post-war concrete block, then an old brick warehouse with steel windows
    o1, h3 = office("Office", -100, 30, -30, 146, 6, "ES")
    o1.collider(0, h3)
    w1 = warehouse("Warehouse", -96, 146, -30, 256, 7)

    # the south corners, seen when you look back: a low brick row and the concrete block's twin
    t3, h4 = tenement("Tenement3", 30, -96, 96, -30, "BrickBrown", 3, "hood", "NW", neglect=1.6)
    t3.collider(0, h4)
    o2, h5 = tenement("Tenement4", -96, -96, -30, -30, "BrickRed", 4, "lintel", "NE", neglect=1.8)
    o2.collider(0, h5)

    water_tank("Roofs", 62, 90, h1 - 0.6)
    water_tank("Roofs", -66, 200, h3 + 24)

    # ivy: where wall meets ground, in a few places, climbing corners and piers
    west = t1.frame("W")
    keep = []
    for floor in range(5):
        base = 0 if floor == 0 else 15 + 12.6 * (floor - 1)
        for b in range(8):
            cx = (b + 0.5) * 12
            keep.append((cx - 2.6, cx + 2.6, base + 2.2, base + 10.2))
    ivy_patch(west, 88, 1, 46, 8, keep)
    ivy_patch(west, 18, 1, 30, 6, keep)
    wb = t2.frame("W")
    ivy_patch(wb, 40, 1, 60, 10, [])
    ivy_patch(o1.frame("E"), 6, 1, 40, 5, [])

    # signals and poles
    traffic_mast("Signals", (22, 22.5, SIDEWALK_TOP), (-1, 0, 0), (0, -1))
    traffic_mast("Signals", (-22, -22.5, SIDEWALK_TOP), (1, 0, 0), (0, 1))
    tops = []
    for y in (42, 122, 202):
        tops.append(utility_pole("Poles", (21.5, y, SIDEWALK_TOP), (0, 1, 0)))
    for a, b in zip(tops, tops[1:]):
        for p, q in zip(a[:4], b[:4]):
            wire("Wires", p, q, 1.6)
    tops2 = utility_pole("Poles", (-21.5, 60, SIDEWALK_TOP), (0, 1, 0))
    for p, q in zip(tops[0][:2], tops2[:2]):
        wire("Wires", p, q, 2.2)  # a span across the street
    wire("Wires", tops[1][4], (30, 122, 44), 0.6)  # a service drop into the wall
    street_lamp("Lamps", (-21.5, 100, SIDEWALK_TOP), (1, 0, 0))
    street_lamp("Lamps", (21.5, 165, SIDEWALK_TOP), (-1, 0, 0))
    street_lamp("Lamps", (60, 21.5, SIDEWALK_TOP), (0, -1, 0))
    hydrant("Street2", (20.6, 47.5, SIDEWALK_TOP))
    wire_bin("Street2", (25.5, 52, SIDEWALK_TOP))
    wire_bin("Street2", (-26, 118, SIDEWALK_TOP))

    # wrecks, the way they were left: one across the crossing, one up on the kerb, one shunted
    car(1, (5.0, 40, ROAD_TOP), math.radians(62), (0.1, 0.16, 0.26))
    car(2, (-11, 72, ROAD_TOP), math.radians(-6), (0.32, 0.26, 0.2), flat=(0.01, -0.012))
    car(3, (-7, 108, ROAD_TOP), math.radians(10), (0.5, 0.42, 0.12), flat=(0.0, 0.02))
    car(4, (13, 150, ROAD_TOP), math.radians(180), (0.14, 0.18, 0.16))
    car(5, (40, 8, ROAD_TOP), math.radians(95), (0.28, 0.1, 0.09))

    # planting. Street trees in pits along the kerb; a big one heaved through the paving.
    pits = [((-23.5, 42), 40), ((-23.5, 90), 34), ((-23.5, 150), 38), ((-23.5, 210), 36), ((23.5, 90), 30), ((23.5, 180), 34), ((-48, 23.5), 32), ((62, -23.5), 34)]
    a, b, c, d = D_GRATE
    for k, ((x, y), h) in enumerate(pits):
        tree(k, (x, y, SIDEWALK_TOP - 0.2), h, h * 0.42)
        add("Street2", "Detail", [(x - 3, y - 3, SIDEWALK_TOP + 0.02), (x + 3, y - 3, SIDEWALK_TOP + 0.02), (x + 3, y + 3, SIDEWALK_TOP + 0.02), (x - 3, y + 3, SIDEWALK_TOP + 0.02)], [(a, b), (c, b), (c, d), (a, d)])
        for _ in range(3):
            grass_clump(x + rng.uniform(-2.4, 2.4), y + rng.uniform(-2.4, 2.4), SIDEWALK_TOP, 30, 3.5)

    # grass and ferns grow where water and dirt collect: gutters, wall feet, kerb seams, the
    # crossing's cracked corners, and the wrecks. Patchy, thick in places, none in others.
    def patchy(x0, y0, x1, y1, z, step, chance, tall, ferns=0.12):
        x = x0
        while x <= x1:
            y = y0
            while y <= y1:
                n = math.sin(x * 0.11 + 1.3) * math.cos(y * 0.09) + math.sin(y * 0.031 + x * 0.05)
                if n > 0.15 and rng.random() < chance:
                    px, py = x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5)
                    if rng.random() < ferns:
                        fern(px, py, z, rng.uniform(0.8, 1.3))
                    else:
                        grass_clump(px, py, z, rng.randint(18, 42), tall * rng.uniform(0.7, 1.2))
                y += step
            x += step

    patchy(26, 34, 29.2, 256, SIDEWALK_TOP, 3.0, 0.8, 5.5, 0.2)  # foot of the east wall
    patchy(-29.2, 34, -26, 256, SIDEWALK_TOP, 3.0, 0.8, 6.0, 0.25)  # foot of the west wall
    patchy(16.4, 36, 17.8, 262, ROAD_TOP, 3.4, 0.7, 4.5, 0.08)  # east gutter
    patchy(-17.8, 36, -16.4, 262, ROAD_TOP, 3.4, 0.7, 4.5, 0.08)  # west gutter
    patchy(-3, 180, 5, 262, ROAD_TOP, 4.5, 0.5, 5.5, 0.15)  # the road going back to grass, up the street
    patchy(19, 19, 27, 27, SIDEWALK_TOP, 2.2, 0.6, 4.0, 0.2)
    # thick growth round the far wreck and the corner lot
    for k in range(26):
        grass_clump(13 + rng.uniform(-7, 7), 150 + rng.uniform(-9, 9), ROAD_TOP, 36, 6.0)
    for k in range(16):
        grass_clump(-11 + rng.uniform(-6, 6), 72 + rng.uniform(-9, 9), ROAD_TOP, 30, 4.8)
    for k in range(16):
        fern(rng.uniform(-28, -22), rng.uniform(120, 175), SIDEWALK_TOP, rng.uniform(1.0, 1.5))


def warehouse(group, x0, y0, x1, y1, floors):
    """Older brick loft: tall brick piers, stone spandrels between floors, big steel windows, a very
    heavy cornice. This is what stands on the left of the reference street."""
    b = Building(group, x0, y0, x1, y1)
    ground, upper = 17.0, 13.0
    height = ground + upper * (floors - 1) + 3
    for side in "SNEW":
        fr = b.frame(side)
        if side == "E":
            bay = 13.0
            bays = int(fr.w // bay)
            margin = (fr.w - bays * bay) / 2
            pier = 2.6
            depth = 1.5
            rows = []
            for floor in range(floors):
                base = 0 if floor == 0 else ground + upper * (floor - 1)
                v0 = base + (4.5 if floor == 0 else 1.6)
                v1 = base + (ground - 1.5 if floor == 0 else upper - 1.2)
                holes = []
                for k in range(bays):
                    u0 = margin + k * bay + pier / 2
                    u1 = margin + (k + 1) * bay - pier / 2
                    holes.append((u0, u1))
                    fr.reveal("BrickBrown", u0, u1, v0, v1, depth)
                    fr.room(u0, u1, v0, v1, depth, spread=1.0)
                    cond = rng.choice(["grimy", "grimy", "grimy", "clean", "cracked", "holed", "missing"])
                    steel_window(fr, u0, u1, v0, v1, depth, "PaintDark", 4, 4, cond)
                    fr.box("Stone", u0 - 0.1, u1 + 0.1, v0 - 0.5, v0, 0, 0.55)
                    fr.box("Stone", u0 - 0.1, u1 + 0.1, v1, v1 + 0.7, 0, 0.3)
                rows.append((v0, v1, holes))
            fr.wall("BrickBrown", height, rows, foot=SIDEWALK_TOP - 0.2)
            for k in range(bays + 1):
                u = margin + k * bay
                fr.box("BrickBrown", u - pier / 2, u + pier / 2, SIDEWALK_TOP, height - 4.2, 0, 0.55)
            plinth(fr, 0, fr.w, 3.6, 0.8)
            fr.box("Stone", 0, fr.w, ground - 0.2, ground + 0.8, 0, 0.8)
            cornice(fr, height, deep=3.0)
        else:
            fr.rect("BrickBrown", 0, fr.w, 0, height, 0)
            if side in "SN":
                cornice(fr, height, deep=1.2)
    b.roof(height)
    b.collider(0, height)
    return b


# --- output ----------------------------------------------------------------------------------------


def build_meshes():
    objs = {}
    for (group, mat), m in meshes.items():
        faces = m["f"]
        for part in range(0, max(1, len(faces)), SPLIT):
            chunk = faces[part : part + SPLIT]
            suffix = "" if part == 0 else str(part // SPLIT + 1)
            name = f"{group}{suffix}_{mat}"
            remap = {}
            verts, polys, uvs = [], [], []
            for f in chunk:
                poly = []
                for i in f:
                    remap[i] = len(verts)
                    verts.append(m["v"][i])
                    uvs.append(m["uv"][i])
                    poly.append(remap[i])
                polys.append(tuple(poly))
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(verts, [], polys)
            layer = mesh.uv_layers.new(name="UVMap")
            for k, uv in enumerate(uvs):
                layer.data[k].uv = uv
            for poly in mesh.polygons:
                poly.use_smooth = m["smooth"]
            mesh.update()
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            objs[name] = obj
    return objs


def layout():
    """The game's colliders and panes, in Roblox axes relative to the crossing."""
    def R(p):
        return f"Vector3.new({-p[0]:.3f}, {p[2]:.3f}, {p[1]:.3f})"

    def Rs(s):
        return f"Vector3.new({s[0]:.3f}, {s[2]:.3f}, {s[1]:.3f})"

    lines = [
        "--!strict",
        "-- Generated by assets/blender/scripts/build_benchmark.py. Don't edit by hand.",
        "-- Positions are relative to the crossing at Config/Benchmark.CENTER, in studs.",
        "",
        "local Layout = {}",
        "",
        "Layout.COLLIDERS = table.freeze({",
    ]
    for group, c, s, tag in colliders:
        tagged = f'"{tag}"' if tag else "nil"
        lines.append(f'\t{{ name = "{group}", position = {R(c)}, size = {Rs(s)}, tag = {tagged} }},')
    lines += ["} :: { { name: string, position: Vector3, size: Vector3, tag: string? } })", "", "Layout.PANES = table.freeze({"]
    for c, s in panes:
        lines.append(f"\t{{ position = {R(c)}, size = {Rs(s)} }},")
    lines += ["} :: { { position: Vector3, size: Vector3 } })", "", "return table.freeze(Layout)", ""]
    path = os.path.join(ROOT, "src", "shared", "Config", "BenchmarkLayout.luau")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    compose()
    block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = build_meshes()
    report = {name: len(obj.data.polygons) for name, obj in objs.items()}
    bpy.ops.object.select_all(action="SELECT")
    export = os.path.join(ROOT, "assets", "export")
    os.makedirs(export, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(export, "Benchmark.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", path_mode="AUTO",
    )
    layout()
    return report


# build_street_kit.py imports this file for its street pieces, so only build when run directly
if __name__ == "__main__":
    report = main()
    result = {"meshes": len(report), "quads": sum(report.values()), "largest": sorted(report.items(), key=lambda kv: -kv[1])[:12], "colliders": len(colliders), "panes": len(panes)}
    print("BUILD_RESULT", result)
