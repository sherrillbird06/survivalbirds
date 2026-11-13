"""Ground floors you can walk into, for the city buildings (build_city_buildings.py).

Walk-ups: the stoop's door stands open on an entrance hall raised over the street, with steps
down into a corridor that runs to a back door. Off it, behind panelled partitions, flats (or a
corner shop and its stockroom) furnished with the town houses' furniture and left to rot the
same way. The stairs up are buried where the stairwell above came down. Some have a wall knocked
through to the street.

Office blocks: the lobby behind the glazed arcade, its doors standing open and some panes gone.
Inside are a stone-clad lift core with one lift prised open, a reception desk, seating, planters,
a vending machine, a suspended ceiling with tiles down, and a security office.

Everything is in the building's own frame (footprint centred on the origin, front to -Y). Every
solid piece is recorded as a collider (build_town's list, plus RAMPS for the stairs) so the game
builds them as Parts.
"""

import math

from mathutils import Vector

import build_benchmark as B
import build_town as T

Z = Vector((0, 0, 1))
rng = B.rng
FLOOR = B.SIDEWALK_TOP
WALL_T = 1.25  # outside wall thickness: the depth of the window reveals
PT = T.PT
DW, DH = T.DW, T.DH
for _mat in ("Tile", "LobbyFloor", "CeilingTile", "Rubble", "Plaster"):
    B.TILE.setdefault(_mat, 10)

RAMPS = []  # (asset, position, size, pitch, yaw), already in Roblox axes
ENTRANCES = {}  # asset -> [(point at the foot of the way in, radius)]
GROUNDS = {}  # asset -> Ground


def R(p):
    return Vector((-p[0], p[2], p[1]))


def ramp(asset, a, b, width):
    """A walkable slab whose top runs from a to b (Blender points), `width` across."""
    A, Bp = R(a), R(b)
    hd = Vector((Bp.x - A.x, 0, Bp.z - A.z))
    run = hd.length
    yaw = math.atan2(hd.x, hd.z)
    pitch = math.atan2(A.y - Bp.y, run)
    length = math.hypot(run, A.y - Bp.y)
    up = Vector((math.sin(yaw) * math.sin(pitch), math.cos(pitch), math.cos(yaw) * math.sin(pitch)))
    c = (A + Bp) / 2 - up * 0.3
    RAMPS.append((asset, tuple(c), (width, 0.6, length), pitch, yaw))


def fsolid(asset, fr, u0, u1, v0, v1, h0, h1):
    """A collider box in a face's frame."""
    a, b = fr.p(u0, v0, h0), fr.p(u1, v1, h1)
    T.solid(asset, min(a.x, b.x), max(a.x, b.x), min(a.y, b.y), max(a.y, b.y), v0, v1)


def cut_rows(openings, foot, top):
    """Rows for Fr.wall: the face split at every opening's sill and head."""
    lines = sorted({foot, top, *(max(foot, o[2]) for o in openings), *(min(top, o[3]) for o in openings)})
    rows = []
    for v0, v1 in zip(lines, lines[1:]):
        if v1 - v0 < 1e-4:
            continue
        spans = sorted((o[0], o[1]) for o in openings if o[2] <= v0 + 1e-6 and o[3] >= v1 - 1e-6)
        rows.append((v0, v1, spans))
    return rows


def face_solids(asset, fr, passable, z0, z1, h0, h1, u_lo=0.0, u_hi=None):
    """Colliders for a wall from z0 to z1, open only where `passable` says (u0, u1, v0, v1)."""
    u_hi = fr.w if u_hi is None else u_hi
    rows = cut_rows([o for o in passable if o[3] > z0 + 1e-6 and o[2] < z1 - 1e-6], z0, z1)
    merged = []
    for v0, v1, spans in rows:
        if merged and merged[-1][2] == spans:
            merged[-1] = (merged[-1][0], v1, spans)
        else:
            merged.append((v0, v1, spans))
    for v0, v1, spans in merged:
        u = u_lo
        for a, b in spans + [(u_hi, u_hi)]:
            if a > u + 1e-4:
                fsolid(asset, fr, u, min(a, u_hi), v0, v1, h0, h1)
            u = max(u, b)


def floor_quad(asset, mat, x0, x1, y0, y1, z, down=False):
    t = B.TILE.get(mat, 10)
    pts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    uvs = [(x0 / t, y0 / t), (x1 / t, y0 / t), (x1 / t, y1 / t), (x0 / t, y1 / t)]
    if down:
        pts, uvs = pts[::-1], uvs[::-1]
    B.add(asset, mat, pts, uvs)


def holed_ceiling(asset, mat, x0, x1, y0, y1, z, holes):
    """A ceiling facing down, with rectangular holes (x0, x1, y0, y1)."""
    xs = sorted({x0, x1, *(h[0] for h in holes), *(h[1] for h in holes)})
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-4 or b <= x0 or a >= x1:
            continue
        cuts = sorted((h[2], h[3]) for h in holes if h[0] <= a + 1e-6 and h[1] >= b - 1e-6)
        y = y0
        for c0, c1 in cuts + [(y1, y1)]:
            if c0 > y + 1e-4:
                floor_quad(asset, mat, a, b, y, c0, z, down=True)
            y = max(y, c1)


def chunk(asset, mat, c, sx, sy, sz):
    """A broken lump, turned any which way."""
    a, b = rng.uniform(0, math.tau), rng.uniform(-0.7, 0.7)
    X = Vector((math.cos(a), math.sin(a), rng.uniform(-0.3, 0.3))).normalized()
    Y = Vector((-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))).normalized()
    Zv = X.cross(Y).normalized()
    Y = Zv.cross(X).normalized()
    T.obox(asset, mat, c, X * sx / 2, Y * sy / 2, Zv * sz / 2)


def mound(asset, mat, cx, cy, z, rx, ry, h, rings=4, sides=10):
    """A low heap of dust and broken stuff, highest in the middle."""
    def at(r, q):
        bump = 1 + (rng.uniform(-0.12, 0.12) if 0 < r < 1 else 0)
        return Vector((cx + math.cos(q) * rx * r, cy + math.sin(q) * ry * r, z + h * (1 - r * r) * bump))
    grid = [[at(k / rings, j * math.tau / sides) for j in range(sides)] for k in range(rings + 1)]
    t = B.TILE.get(mat, 10)
    for k in range(rings):
        for j in range(sides):
            j2 = (j + 1) % sides
            a, b, c, d = grid[k][j], grid[k + 1][j], grid[k + 1][j2], grid[k][j2]
            if k == 0:
                B.add(asset, mat, [tuple(a), tuple(b), tuple(c)], [(a.x / t, a.y / t), (b.x / t, b.y / t), (c.x / t, c.y / t)])
            else:
                B.add(asset, mat, [tuple(a), tuple(b), tuple(c), tuple(d)], [(p.x / t, p.y / t) for p in (a, b, c, d)])


def rubble(asset, cx, cy, z, rx, ry, h, mats, count):
    """A heap of fallen masonry: a mound with broken lumps over it."""
    mound(asset, "Rubble", cx, cy, z, rx, ry, h * 0.75)
    for _ in range(count):
        q = rng.uniform(0, math.tau)
        r = math.sqrt(rng.random()) * 0.95
        px, py = cx + math.cos(q) * rx * r, cy + math.sin(q) * ry * r
        top = z + h * 0.75 * (1 - r * r)
        mat = rng.choice(mats)
        if mat == "Beam":
            chunk(asset, mat, (px, py, top + 0.15), rng.uniform(1.8, min(4.0, max(rx, ry) * 1.2)), 0.45, 0.35)
        else:
            s = rng.uniform(0.5, 1.5)
            chunk(asset, mat, (px, py, top + s * 0.2), s, s * rng.uniform(0.5, 1.0), s * rng.uniform(0.3, 0.6))


def leaf(asset, hinge, along, lw, lh, mat, panels=3):
    """A panelled door leaf standing open from `hinge` along `along`."""
    normal = Z.cross(along)
    c = hinge + along * (lw / 2) + Z * (lh / 2 + 0.05)
    T.obox(asset, mat, c, along * (lw / 2), normal * 0.1, Z * (lh / 2))
    for row in range(panels):
        for col in range(2):
            pu = -lw / 2 + 0.35 + (col + 0.5) * (lw - 0.7) / 2
            pv = -lh / 2 + 0.5 + (row + 0.5) * (lh - 1.0) / panels
            for sgn in (-1, 1):
                T.obox(asset, mat, c + along * pu + Z * pv + normal * sgn * 0.12, along * ((lw - 0.7) / 4 - 0.12), normal * 0.03, Z * ((lh - 1.0) / (2 * panels) - 0.12))
    B.block(asset, "Steel", tuple(c + along * (lw / 2 - 0.5) + normal * 0.18), (0.12, 0.12, 0.12))


class Ground(T.House):
    """A building's ground floor, furnished with the town house's own tools (against, middle,
    partition, pictures, decay, floor_litter, spot...): one storey from FLOOR to `z1`."""

    def __init__(self, asset, neglect, z1):
        self.a, self.neglect = asset, neglect
        self.fl = [FLOOR]
        self.z1 = z1
        self.storeys = 1
        self.keep = {0: []}
        self.items = {0: []}
        self.holes = []
        self.broken = []
        self.spots = []
        self.side = 0
        self.ceiling_hole = None
        self.d, self.t = 1e9, 0.0  # floor_litter's door test never matches: the doors get their own
        self.room_map = {}

    def ceiling(self, k):
        return self.z1

    def rooms(self, k):
        return self.room_map

    def hole(self, fr, u0, u1, v0, v1, kind, depth=WALL_T):
        """Records an opening in an outside wall (its inside face `depth` in) so the furnishing
        keeps clear of it; returns a point just inside it."""
        a, b = fr.p(u0, 0, -depth), fr.p(u1, 0, -depth)
        if abs(fr.n.y) > 0.5:
            axis, pos, lo, hi = "y", a.y, min(a.x, b.x), max(a.x, b.x)
        else:
            axis, pos, lo, hi = "x", a.x, min(a.y, b.y), max(a.y, b.y)
        self.holes.append((0, axis, pos, lo, hi, v0, v1, kind))
        if kind == "window":
            self.keep_zone(0, axis, pos, lo, hi, 1.4, tall_only=True)
        else:
            self.keep_zone(0, axis, pos, lo - 0.8, hi + 0.8, 5.5)
        inward = 2.2 if pos < 0 else -2.2
        point = ((lo + hi) / 2, pos + inward) if axis == "y" else (pos + inward, (lo + hi) / 2)
        return point

    def keep_rect(self, x0, y0, x1, y1):
        self.keep[0].append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), False))

    PRIORITY = ("counter", "shop_shelves", "desk", "filing", "vending", "fridge", "wardrobe", "camp")

    def pick_spots(self, most=3):
        """Up to `most` spots, the building's own kind first (a shop's counter, an office's desks),
        then one of each other kind, chosen from the building's own seed so the meshes never move."""
        import random as _random
        local = _random.Random(sum(ord(ch) for ch in self.a) * 7919)
        by_kind = {}
        for spot in self.spots:
            by_kind.setdefault(spot[0], []).append(spot)
        kinds = sorted(by_kind)
        local.shuffle(kinds)
        kinds.sort(key=lambda kind: self.PRIORITY.index(kind) if kind in self.PRIORITY else len(self.PRIORITY))
        chosen = [local.choice(by_kind[kind]) for kind in kinds]
        rest = [spot for spot in self.spots if spot not in chosen]
        local.shuffle(rest)
        self.spots = (chosen + rest)[:most]


# ------------------------------------------------------------------ windows and doors, inside and out

def sash2(fr, u0, u1, v0, v1, depth, frame, condition):
    """A sash window seen from both sides: the benchmark's sash with every frame closed at the back."""
    back = -depth
    bar = 0.16
    mid = v0 + (v1 - v0) * 0.52
    if condition not in ("missing", "boarded"):
        lower = {"holed": "holed", "cracked": "cracked"}.get(condition, condition)
        upper = "grimy" if condition in ("holed", "cracked") else condition
        fr.rect("Glass", u0, u1, v0, mid, back + 0.08, B.GLASS[lower])
        fr.rect("Glass", u0, u1, mid, v1, back + 0.2, B.GLASS[upper])
    fr.box(frame, u0, u1, v1 - bar, v1, back, back + 0.36, back=True)
    fr.box(frame, u0, u1, v0, v0 + bar, back, back + 0.36, back=True)
    fr.box(frame, u0, u0 + bar, v0 + bar, v1 - bar, back, back + 0.36, back=True)
    fr.box(frame, u1 - bar, u1, v0 + bar, v1 - bar, back, back + 0.36, back=True)
    if condition == "missing":
        return  # the sashes gone with the glass: only the box frame is left
    fr.box(frame, u0, u1, mid - 0.09, mid + 0.09, back, back + 0.3, ends=False, back=True)
    cx = (u0 + u1) / 2
    fr.box(frame, cx - 0.045, cx + 0.045, mid, v1 - bar, back + 0.1, back + 0.25, back=True)
    if condition == "boarded":
        for k in range(3):
            y0 = v0 + (v1 - v0) * k / 3
            fr.rect("Detail", u0 - 0.1, u1 + 0.1, y0, y0 + (v1 - v0) / 3 - 0.06, -depth + 0.46, B.D_PLY)


def steel2(fr, u0, u1, v0, v1, depth, frame, cols, rows_, condition):
    """An industrial steel window seen from both sides."""
    back = -depth
    if condition != "missing":
        fr.rect("Glass", u0, u1, v0, v1, back + 0.08, B.GLASS[condition if condition in B.GLASS else "grimy"])
    bar = 0.13
    fr.box(frame, u0, u1, v1 - bar, v1, back, back + 0.3, back=True)
    if condition != "missing":
        fr.box(frame, u0, u1, v0, v0 + bar, back, back + 0.3, back=True)
    fr.box(frame, u0, u0 + bar, v0, v1, back, back + 0.3, back=True)
    fr.box(frame, u1 - bar, u1, v0, v1, back, back + 0.3, back=True)
    if condition == "missing":
        return
    for k in range(1, cols):
        x = u0 + (u1 - u0) * k / cols
        fr.box(frame, x - 0.04, x + 0.04, v0, v1, back + 0.05, back + 0.22, ends=False, back=True)
    for k in range(1, rows_):
        y = v0 + (v1 - v0) * k / rows_
        fr.box(frame, u0, u1, y - 0.04, y + 0.04, back + 0.05, back + 0.22, ends=False, back=True)


def ground_window(g, fr, inner, u0, u1, v0, v1, wall, style, neglect, passable):
    fr.reveal(wall, u0, u1, v0, v1, WALL_T)
    condition = B.pick_condition(neglect * 1.5)
    sash2(fr, u0, u1, v0, v1, WALL_T, "PaintWhite" if style == "hood" else "PaintDark", condition)
    B.surround(fr, u0, u1, v0, v1, style)
    iu0, iu1 = fr.w - u1, fr.w - u0
    # inside: a window board and an architrave; boards nailed over from the inside too
    inner.box("Trim", iu0 - 0.3, iu1 + 0.3, v0 - 0.12, v0, 0, 0.5)
    inner.box("Trim", iu0 - 0.36, iu0, v0, v1 + 0.36, 0, 0.08)
    inner.box("Trim", iu1, iu1 + 0.36, v0, v1 + 0.36, 0, 0.08)
    inner.box("Trim", iu0 - 0.36, iu1 + 0.36, v1, v1 + 0.36, 0, 0.08)
    if condition == "boarded":
        for k in range(3):
            y0 = v0 + (v1 - v0) * k / 3
            inner.rect("Detail", iu0 - 0.2, iu1 + 0.2, y0, y0 + (v1 - v0) / 3 - 0.06, 0.12, B.D_PLY)
    elif condition != "missing" and rng.random() < 0.5:
        B.curtain(fr, u0 + 0.2, u0 + (u1 - u0) * rng.uniform(0.3, 0.5), v0 + 0.1, v1 - 0.25, -WALL_T - 0.3, False)
        if rng.random() < 0.6:
            B.curtain(fr, u1 - (u1 - u0) * rng.uniform(0.3, 0.5), u1 - 0.2, v0 + 0.1, v1 - 0.25, -WALL_T - 0.3, False)
    point = g.hole(fr, u0, u1, v0, v1, "window")
    if condition in ("missing", "holed"):
        g.broken.append((0, *point))
    if condition == "missing":
        passable.append((u0 + 0.16, u1 - 0.16, v0 + 0.16, v1 - 0.16))


def plinth(fr, start, end, height=3.2, out=0.55, skip=()):
    """The benchmark's stone plinth, down to the ground."""
    spans = []
    u = start
    for a, b in sorted(skip):
        if a > u:
            spans.append((u, a))
        u = max(u, b)
    if u < end:
        spans.append((u, end))
    for a, b in spans:
        fr.box("Stone", a, b, 0.0, height, 0, out)
        B.add(fr.group, "Stone", [fr.p(a, height, out), fr.p(b, height, out), fr.p(b, height + 0.5, 0), fr.p(a, height + 0.5, 0)],
              [(a / 10, 0), (b / 10, 0), (b / 10, 0.08), (a / 10, 0.08)])


def stoop(g, fr, cx, passable):
    """The benchmark's stoop up to a door that now stands open on the hall inside."""
    a = g.a
    top, head = 5.6, 13.2
    du0, du1 = cx - 2.8, cx + 2.8
    fr.reveal("Stone", du0, du1, top, head, WALL_T)
    for u0, u1 in ((du0, du0 + 0.35), (du1 - 0.35, du1)):
        fr.box("PaintDark", u0, u1, top, head, -WALL_T, -WALL_T + 0.4, back=True)
    fr.box("PaintDark", du0, du1, head - 0.7, head, -WALL_T, -WALL_T + 0.4, back=True)
    fr.rect("Glass", du0 + 0.35, du1 - 0.35, head - 0.6, head - 0.1, -WALL_T + 0.2, B.GLASS["grimy"])
    swing = math.radians(rng.uniform(78, 92))
    hinge = fr.p(du0 + 0.4, top, -WALL_T)
    leaf(a, hinge, fr.u * math.cos(swing) - fr.n * math.sin(swing), du1 - du0 - 0.85, head - 0.75 - top, "Door")
    # portal
    fr.box("Stone", du0 - 1.0, du0, top, head, 0, 0.5)
    fr.box("Stone", du1, du1 + 1.0, top, head, 0, 0.5)
    fr.box("Stone", du0 - 1.4, du1 + 1.4, head, head + 0.8, 0, 0.8)
    fr.box("Stone", du0 - 1.7, du1 + 1.7, head + 0.8, head + 1.2, 0, 1.15)
    # landing and steps (the stoop group folds into the building)
    land = 8.5
    f2 = B.Fr(fr.group + "Stoop", fr.o, fr.n, fr.w)
    f2.box("Stone", cx - 4.2, cx + 4.2, 0.0, top, 0, land)
    steps = 7
    rise = (top - FLOOR) / steps
    for k in range(steps):
        f2.box("Stone", cx + 4.2 + k * 1.1, cx + 4.2 + (k + 1) * 1.1, 0.0, top - rise * k, 0.8, land - 0.8, ends=True)
    f2.box("Stone", cx + 4.2, cx + 4.2 + steps * 1.1 + 0.5, 0.0, top + 0.6, land - 0.8, land)
    f2.box("Stone", cx - 4.2, cx + 4.2, top, top + 2.6, land - 0.5, land)
    f2.box("Stone", cx - 4.2, cx - 3.7, top, top + 2.6, 0, land)
    f2.box("Stone", cx - 4.4, cx + 4.4, top + 2.6, top + 3.0, land - 0.7, land + 0.2)
    # its colliders: the landing, parapets, cheek, and a ramp up the steps
    fsolid(a, fr, cx - 4.2, cx + 4.2, 0.0, top, 0, land)
    fsolid(a, fr, cx - 4.2, cx + 4.2, top, top + 3.0, land - 0.6, land)
    fsolid(a, fr, cx - 4.2, cx - 3.7, top, top + 3.0, 0, land)
    fsolid(a, fr, cx + 4.2, cx + 4.2 + steps * 1.1 + 0.5, 0.0, top + 0.6, land - 0.8, land)
    fsolid(a, fr, cx + 4.2, cx + 7.0, 0.0, 3.5, 0.8, land - 0.8)
    fsolid(a, fr, cx + 7.0, cx + 9.6, 0.0, 2.0, 0.8, land - 0.8)
    ramp(a, fr.p(cx + 4.2, top, land / 2), fr.p(cx + 4.2 + steps * 1.1, FLOOR, land / 2), land - 1.6)
    passable.append((du0 + 0.4, du1 - 0.4, top, head - 0.7))
    g.hole(fr, du0, du1, top, head, "door")
    ENTRANCES[a].append((fr.p(cx + 4, 0, land / 2), 10.0))


def back_door(g, fr, u0, u1, head, wall, passable):
    """A plain service door at the back, at street level, its steel door swung out against the wall."""
    a = g.a
    fr.reveal(wall, u0, u1, FLOOR, head, WALL_T)
    fr.box("Stone", u0 - 0.6, u1 + 0.6, head, head + 0.9, 0, 0.25)
    for x0, x1 in ((u0, u0 + 0.3), (u1 - 0.3, u1)):
        fr.box("PaintDark", x0, x1, FLOOR, head, -0.35, 0.0, back=True)
    fr.box("PaintDark", u0, u1, head - 0.3, head, -0.35, 0.0, back=True)
    swing = math.radians(rng.uniform(95, 150))
    hinge = fr.p(u1 - 0.3, FLOOR + 0.05, 0.12)
    along = -fr.u * math.cos(swing) + fr.n * math.sin(swing)
    lw, lh = u1 - u0 - 0.65, head - FLOOR - 0.4
    c = hinge + along * (lw / 2) + Z * (lh / 2)
    normal = Z.cross(along)
    T.obox(a, "PaintDark", c, along * (lw / 2), normal * 0.12, Z * (lh / 2))
    T.obox(a, "Steel", c + Z * 0.3 + normal * 0.13, along * (lw / 2 - 0.3), normal * 0.02, Z * 0.15)
    # two concrete steps down to the ground
    fr.box("Concrete", u0 - 0.8, u1 + 0.8, 0.0, FLOOR, 0, 1.0)
    fr.box("Concrete", u0 - 0.8, u1 + 0.8, 0.0, FLOOR / 2, 1.0, 2.0)
    fsolid(a, fr, u0 - 0.8, u1 + 0.8, 0.0, FLOOR, 0, 1.0)
    fsolid(a, fr, u0 - 0.8, u1 + 0.8, 0.0, FLOOR / 2, 1.0, 2.0)
    passable.append((u0 + 0.3, u1 - 0.3, FLOOR, head - 0.3))
    point = g.hole(fr, u0, u1, FLOOR, head, "door")
    ENTRANCES[a].append((fr.p((u0 + u1) / 2, 0, 1.0), 6.0))
    return point


def knocked_through(g, fr, inner, u0, u1, head, wall, passable):
    """A hole broken through the wall where a window was: ragged brick round it, rubble spilled
    both sides, a way in over it."""
    a = g.a
    fr.reveal(wall, u0, u1, FLOOR, head, WALL_T)
    # ragged edges: bricks left sticking into the hole
    v = FLOOR + 0.3
    while v < head - 0.4:
        for side in (-1, 1):
            if rng.random() < 0.75:
                depth = rng.uniform(0.2, 1.1)
                x = u0 if side < 0 else u1
                fr.box(wall, min(x, x - side * depth), max(x, x - side * depth), v, v + rng.uniform(0.35, 0.6), -WALL_T + rng.uniform(0, 0.4), rng.uniform(-0.1, 0), back=True)
        v += rng.uniform(0.45, 0.8)
    u = u0
    while u < u1 - 0.3:
        w = rng.uniform(0.4, 0.9)
        drop = rng.uniform(0.0, 1.8) * math.sin(math.pi * (u - u0) / (u1 - u0)) ** 0.5
        if drop > 0.2:
            fr.box(wall, u, min(u1, u + w), head - drop, head, -WALL_T + rng.uniform(0, 0.3), 0.0, back=True)
        u += w
    mats = (wall, wall, "Stone", "Plaster", "Beam")
    cx = (u0 + u1) / 2
    out = fr.p(cx, 0, 2.6)
    rubble(a, out.x, out.y, 0.0, 4.6, 4.6, 1.6, mats, 26)
    for side in (-1, 1):
        inside = fr.p(cx + side * (u1 - u0) * 0.42, 0, -WALL_T - 2.2)
        rubble(a, inside.x, inside.y, FLOOR, 2.6, 2.6, 1.0, mats, 10)
    ramp(a, fr.p(cx, 0.0, 4.8), fr.p(cx, FLOOR + 0.15, 0.0), u1 - u0 - 1.0)
    passable.append((u0 + 0.6, u1 - 0.6, FLOOR, head - 1.2))
    point = g.hole(fr, u0, u1, FLOOR, head, "door")
    g.broken.append((0, *point))
    ENTRANCES[a].append((fr.p(cx, 0, 2.5), 7.0))
    return point


def shopfront(g, fr, u0, u1, wall, passable):
    """The benchmark's walk-in shopfront with its back opened into the shop: stone piers, a
    fascia with its old sign, stall risers under display windows smashed out, and the recessed
    door left ajar."""
    a = g.a
    top = 11.2
    cx = (u0 + u1) / 2
    fr.reveal(wall, u0, u1, FLOOR, top, WALL_T)
    fr.box("Stone", u0 - 1.1, u0, 0.0, top + 1.8, 0, 0.8)
    fr.box("Stone", u1, u1 + 1.1, 0.0, top + 1.8, 0, 0.8)
    fr.box("PaintDark", u0, u1, top - 1.3, top + 1.6, -0.3, 0.55, back=True)
    fr.box("Stone", u0 - 1.1, u1 + 1.1, top + 1.8, top + 2.3, 0, 1.2)
    fr.rect("Sign", u0 + 0.5, u1 - 0.5, top - 1.05, top + 1.35, 0.57, (0, 0, 1, 1))
    door_w = 5.2
    d0, d1 = cx - door_w / 2, cx + door_w / 2
    recess, riser, head = 3.0, 3.0, top - 1.3
    for s0, s1 in ((u0 + 0.2, d0), (d1, u1 - 0.2)):
        fr.box("Stone", s0, s1, FLOOR, riser, -0.7, 0.05, back=True)
        fr.box("PaintDark", s0, s1, riser, riser + 0.25, -0.7, -0.2, back=True)
        fr.box("PaintDark", s0, s1, head - 0.25, head, -0.7, -0.2, back=True)
        fr.box("PaintDark", s0, s0 + 0.25, riser, head, -0.7, -0.2, back=True)
        fr.box("PaintDark", s1 - 0.25, s1, riser, head, -0.7, -0.2, back=True)
        # what's left of the glass: shards in the frame
        for _ in range(rng.randint(2, 4)):
            corner = rng.choice(((s0 + 0.25, riser + 0.25, 1, 1), (s1 - 0.25, riser + 0.25, -1, 1), (s0 + 0.25, head - 0.25, 1, -1), (s1 - 0.25, head - 0.25, -1, -1)))
            x, y, sx, sy = corner
            p0 = fr.p(x, y, -0.45)
            p1 = fr.p(x + sx * rng.uniform(0.8, 2.4), y, -0.45)
            p2 = fr.p(x, y + sy * rng.uniform(0.8, 2.8), -0.45)
            ga, gb, gc, gd = B.GLASS["cracked"]
            B.add(a, "Glass", [tuple(p0), tuple(p1), tuple(p2)] if sx * sy > 0 else [tuple(p0), tuple(p2), tuple(p1)], [(ga, gb), (gc, gb), (ga, gd)])
        passable.append((s0 + 0.25, s1 - 0.25, riser + 0.25, head - 0.25))
        T.flat(a, "Clutter", T.CLUTTER["plaster"], *fr.p((s0 + s1) / 2, 0, -2.0).xy, FLOOR + 0.03, 2.6, 2.0, rng.uniform(0, math.tau))
    for x in (d0, d1):
        fr.box("PaintDark", x - 0.12, x + 0.12, FLOOR, head, -recess, -0.2, back=True)
        fsolid(a, fr, x - 0.12, x + 0.12, FLOOR, head, -recess, -WALL_T)
    fr.box("PaintDark", d0, d1, head - 0.6, head, -recess, -0.2, back=True)
    hinge = fr.p(d1 - 0.1, FLOOR, -recess)
    along = fr.u * -math.cos(math.radians(70)) + fr.n * -math.sin(math.radians(70))
    corner = [hinge, hinge + along * 4.4, hinge + along * 4.4 + Z * 7.6, hinge + Z * 7.6]
    a0, b0, c0, e0 = B.D_DOOR
    B.add(a, "Detail", [tuple(p) for p in corner], [(a0, b0), (c0, b0), (c0, e0), (a0, e0)])
    B.add(a, "Detail", [tuple(p) for p in (corner[1], corner[0], corner[3], corner[2])], [(a0, b0), (c0, b0), (c0, e0), (a0, e0)])
    passable.append((d0 + 0.12, d1 - 0.12, FLOOR, head - 0.6))
    g.hole(fr, d0, d1, FLOOR, head, "door")
    for s0, s1 in ((u0, d0), (d1, u1)):
        g.hole(fr, s0, s1, riser, head, "window")
    ENTRANCES[a].append((fr.p(cx, 0, 1.0), 7.0))


# ------------------------------------------------------------------ furniture for the city

def counter(p, length):
    """A shop counter with a till on it."""
    p.box("Cabinet", 0, 1.1, 0, length, 2.2, 3.2)
    p.box("Worktop", 0, 1.1, 3.2, length + 0.2, 2.5, 0.16)
    p.box("Appliance", -length / 2 + 1.4, 1.0, 3.36, 1.6, 1.4, 0.7)
    p.box("Screen", -length / 2 + 1.4, 0.75, 4.06, 1.2, 0.08, 0.7, -0.2)
    if rng.random() < 0.6:  # the till drawer pulled out and empty
        p.box("Appliance", -length / 2 + 1.4, 2.0, 3.4, 1.3, 0.9, 0.3)


def gondola(p, length):
    """Back-to-back shop shelving down the middle of a shop."""
    h, d = 5.4, 1.2
    p.box("Steel", 0, 0, 0, length, 0.12, h)
    for side in (-1, 1):
        for z in (0.2, 1.6, 3.0, 4.4):
            p.box("Steel", 0, side * (d / 2 + 0.06), z, length, d, 0.1)
            x = -length / 2 + 0.4
            while x < length / 2 - 0.6:
                w = rng.uniform(0.5, 1.2)
                if rng.random() < 0.25:
                    hh = rng.uniform(0.4, 0.9)
                    p.box(rng.choice(("Box", "BookA", "BookB", "Appliance")), x + w / 2, side * (d / 2 + 0.06), z + 0.1, w, d * 0.7, hh)
                x += w + rng.uniform(0.2, 1.4)
    for sx in (-1, 1):
        p.box("Steel", sx * length / 2, 0, 0, 0.12, 2 * d + 0.2, h)
    for _ in range(rng.randint(1, 4)):  # stock knocked onto the floor
        side = rng.choice((-1, 1))
        p.box(rng.choice(("Box", "BookA", "Appliance")), rng.uniform(-length / 2, length / 2), side * rng.uniform(2.0, 3.4), 0, rng.uniform(0.5, 1.1), rng.uniform(0.5, 1.1), rng.uniform(0.3, 0.8), rng.uniform(0, math.pi))


def fallen_shelf(p):
    """A shelving unit gone over on its face, its stock under it."""
    T.obox(p.a, "Steel", p.at(0, 1.4, 0.65), p.vec(1.9, 0, 0), p.vec(0, 2.8, 0.2), p.vec(0, -0.1, 0.6))
    for _ in range(rng.randint(3, 6)):
        p.box(rng.choice(("Box", "BookA", "BookB")), rng.uniform(-2.4, 2.4), rng.uniform(0, 4.4), 0, rng.uniform(0.5, 1.0), rng.uniform(0.5, 1.0), rng.uniform(0.3, 0.7), rng.uniform(0, math.pi))


def mailboxes(p):
    """A bank of steel letterboxes on the hall wall, some doors hanging open."""
    cols, rows = 4, 3
    w, h = 4.2, 3.0
    p.box("Steel", 0, 0.35, 3.4, w, 0.7, h)
    for r in range(rows):
        for c in range(cols):
            x = -w / 2 + (c + 0.5) * w / cols
            z = 3.4 + (r + 0.5) * h / rows
            if rng.random() < 0.3:
                p.box("Dark", x, 0.71, z - 0.38, w / cols - 0.16, 0.02, h / rows - 0.16)
                p.obox("Steel", (x - w / cols / 2 + 0.1, 0.75 + 0.35, z), (0.03, 0, 0), (0, 0.35, 0), (0, 0, h / rows / 2 - 0.08))
            else:
                p.box("Steel", x, 0.72, z - 0.38, w / cols - 0.16, 0.04, h / rows - 0.16)
                p.box("Dark", x, 0.75, z + 0.05, w / cols - 0.6, 0.02, 0.08)


def desk(p, length, monitor=True):
    p.box("Furn", 0, 1.3, 2.4, length, 2.6, 0.14)
    for sx in (-1, 1):
        p.box("Cabinet", sx * (length / 2 - 0.9), 1.3, 0, 1.6, 2.4, 2.4)
    p.box("Furn", 0, 0.1, 0.6, length - 3.6, 0.1, 1.8)
    if monitor:
        p.box("Appliance", rng.uniform(-1, 1), 0.9, 2.54, 0.8, 0.6, 0.12)
        p.box("Appliance", 0, 0.95, 2.6, 0.18, 0.18, 0.9)
        p.box("Appliance", 0, 0.9, 3.4, 2.6, 0.25, 1.7, rng.uniform(-0.15, 0.15))
        p.box("Screen", 0, 1.03, 3.55, 2.3, 0.02, 1.4)
    for _ in range(rng.randint(1, 3)):
        T.flat(p.a, "Clutter", T.CLUTTER["papers"], *p.xy(rng.uniform(-length / 2 + 1, length / 2 - 1), rng.uniform(1.0, 2.0)), p.z + 2.56, 1.4, 1.4, rng.uniform(0, math.tau))


def filing(p):
    """A steel filing cabinet, one drawer pulled out."""
    w, d, h = 1.9, 2.2, 4.6
    p.box("Steel", 0, d / 2, 0, w, d, h)
    out = rng.randrange(4)
    for r in range(4):
        z = 0.2 + r * (h - 0.3) / 4
        pull = rng.uniform(0.8, 1.6) if r == out else 0
        p.box("Steel", 0, d + 0.03 + pull, z, w - 0.2, 0.06, (h - 0.3) / 4 - 0.12)
        p.box("Dark", 0, d + 0.08 + pull, z + (h - 0.3) / 8, 0.6, 0.05, 0.1)
        if pull:
            p.box("Steel", 0, d / 2 + pull, z, w - 0.3, d - 0.1, 0.06)
            p.box("Paper", 0, d / 2 + pull, z + 0.06, w - 0.5, d - 0.4, 0.6)


def vending(p):
    p.box("Appliance", 0, 1.3, 0, 3.2, 2.6, 6.6)
    p.box("Screen", -0.3, 2.62, 1.8, 2.2, 0.04, 4.2)
    p.box("Dark", 1.15, 2.62, 3.0, 0.5, 0.04, 1.4)
    p.box("Dark", -0.3, 2.62, 0.6, 2.0, 0.04, 0.7)
    for k in range(4):
        p.box("Steel", -0.3, 2.0, 2.0 + k * 1.0, 2.1, 1.0, 0.06)


def planter(p, size=3.2):
    p.box("Concrete", 0, size / 2, 0, size, size, 2.2)
    p.box("Rubble", 0, size / 2, 2.0, size - 0.4, size - 0.4, 0.15)
    for _ in range(rng.randint(3, 6)):
        base = p.at(rng.uniform(-size / 3, size / 3), size / 2 + rng.uniform(-size / 3, size / 3), 2.15)
        lean = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 1)).normalized()
        B.tube(p.a, "Vine", base, base + lean * rng.uniform(1.5, 4.0), 0.06, 0.02, 4)


def camp(g, room):
    """Where someone holed up for a while: mattresses round a burnt-out fire drum, boxes of
    their things, a chair."""
    p = g.middle(0, room, 12.0, 12.0, 0.0, collide=False)
    if p is None:
        return
    a = g.a
    base = p.at(0, 0, 0)
    B.tube(a, "Dark", base, base + Z * 3.0, 1.1, 1.1, 12)
    B.tube(a, "Dark", base + Z * 3.0, base + Z * 2.95, 1.1, 0.9, 12)
    B.cap(a, "Rubble", base + Z * 2.4, Z, 0.95, 12)
    for _ in range(4):
        q = rng.uniform(0, math.tau)
        B.tube(a, "Furn", base + Z * 2.4, base + Z * 3.4 + Vector((math.cos(q), math.sin(q), 0)) * 0.7, 0.1, 0.08, 4)
    T.flat(a, "Clutter", T.CLUTTER["stain"], base.x, base.y, FLOOR + 0.04, 5.0, 5.0, rng.uniform(0, math.tau))
    T.solid(a, base.x - 1.1, base.x + 1.1, base.y - 1.1, base.y + 1.1, FLOOR, FLOOR + 3.0)
    for k in range(rng.randint(2, 3)):
        q = k * math.tau / 3 + rng.uniform(-0.4, 0.4)
        c = base + Vector((math.cos(q), math.sin(q), 0)) * 5.0
        m = Put(a, c.x, c.y, FLOOR, q + math.pi / 2)
        m.box("FabricB", 0, 0, 0, 3.0, 6.2, 0.6, rng.uniform(-0.1, 0.1))
        if rng.random() < 0.7:
            m.box("Fabric", rng.uniform(-0.3, 0.3), rng.uniform(0.5, 1.5), 0.6, 3.2, 3.4, 0.12, rng.uniform(-0.4, 0.4))
    q = rng.uniform(0, math.tau)
    c = base + Vector((math.cos(q), math.sin(q), 0)) * 5.5
    T.boxes(Put(a, c.x, c.y, FLOOR, q), rng.randint(2, 4))
    g.spot(Put(a, c.x, c.y, FLOOR, q + math.pi), "camp", 3.2, 0.5, 1.6)
    T.chair(Put(a, base.x, base.y, FLOOR, 0), rng.uniform(2.5, 3.2), rng.uniform(-1, 1), rng.uniform(0, math.tau))


def tile_ceiling(g, x0, x1, y0, y1, z, plenum, holes=()):
    """A suspended ceiling: square tiles in a steel grid, some gone (the dark void above shows),
    some hanging, some down on the floor."""
    a = g.a
    size = 4.0
    nx, ny = int((x1 - x0) // size), int((y1 - y0) // size)
    ox, oy = x0 + ((x1 - x0) - nx * size) / 2, y0 + ((y1 - y0) - ny * size) / 2
    floor_quad(a, "Room", x0, x1, y0, y1, plenum, down=True)
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        B.add(a, "Room", [(bx, by, z), (ax, ay, z), (ax, ay, plenum), (bx, by, plenum)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    edges = [(x0, ox, y0, y1), (ox + nx * size, x1, y0, y1), (ox, ox + nx * size, y0, oy), (ox, ox + nx * size, oy + ny * size, y1)]
    for ex0, ex1, ey0, ey1 in edges:
        if ex1 - ex0 > 0.01 and ey1 - ey0 > 0.01:
            floor_quad(a, "CeilingTile", ex0, ex1, ey0, ey1, z, down=True)
    for i in range(nx):
        for j in range(ny):
            tx, ty = ox + i * size, oy + j * size
            if any(h[0] < tx + size and h[1] > tx and h[2] < ty + size and h[3] > ty for h in holes):
                continue
            roll = rng.random()
            if roll < 0.1 * g.neglect:
                if rng.random() < 0.4:
                    # down on the floor, broken
                    T.flat(a, "CeilingTile", (0, 0, 1, 1), tx + size / 2 + rng.uniform(-1, 1), ty + size / 2 + rng.uniform(-1, 1), FLOOR + 0.06 + rng.uniform(0, 0.03), size * 0.9, size * rng.uniform(0.5, 0.9), rng.uniform(0, math.tau))
                continue
            if roll < 0.14 * g.neglect:
                # hanging down by one edge
                drop = rng.uniform(1.2, 3.2)
                q = [Vector((tx, ty, z)), Vector((tx + size, ty, z)), Vector((tx + size, ty + size * 0.92, z - drop)), Vector((tx, ty + size * 0.92, z - drop))]
                B.add(a, "CeilingTile", [tuple(v) for v in q[::-1]], [(0, 0), (1, 0), (1, 1), (0, 1)])
                B.add(a, "CeilingTile", [tuple(v) for v in q], [(0, 0), (1, 0), (1, 1), (0, 1)])
                continue
            floor_quad(a, "CeilingTile", tx, tx + size, ty, ty + size, z, down=True)
            if rng.random() < 0.08:
                floor_quad(a, "Appliance", tx + 0.4, tx + size - 0.4, ty + 0.4, ty + size - 0.4, z - 0.03, down=True)  # a light panel
    for i in range(nx + 1):
        B.block(a, "Steel", (ox + i * size, (y0 + y1) / 2, z - 0.05), (0.1, y1 - y0, 0.1))
    for j in range(ny + 1):
        B.block(a, "Steel", ((x0 + x1) / 2, oy + j * size, z - 0.05), (x1 - x0, 0.1, 0.1))


# ------------------------------------------------------------------ rooms

def furnish(g, kind, room):
    x0, x1, y0, y1 = room
    area = (x1 - x0) * (y1 - y0)
    big = area > 240
    k = 0
    if kind == "living":
        p = g.against(k, room, 6.8, 2.8, 2.9)
        if p:
            T.sofa(p, 6.8, "Fabric")
        for _ in range(2 if big else 1):
            p = g.against(k, room, 3.4, 2.8, 2.9)
            if p:
                T.armchair(p, rng.choice(("Fabric", "FabricB")))
        p = g.middle(k, room, 6.0, 4.4, 0.05, collide=False, keep=False)
        if p:
            p.box("Carpet", 0, 0, 0, 6.6, 4.6, 0.05)
            T.coffee_table(p)
            T.solid(g.a, p.x - 2.0, p.x + 2.0, p.y - 2.0, p.y + 2.0, p.z, p.z + 1.4)
        p = g.against(k, room, 4.2, 1.8, 4.0)
        if p:
            T.tv_stand(p)
            g.spot(p, "cabinet", 4.2, 1.7, 1.9)
        for _ in range(2 if big else 1):
            p = g.against(k, room, 3.8, 1.3, 6.6)
            if p:
                T.bookcase(p)
        p = g.against(k, room, 1.2, 1.2, 5.6, collide=False)
        if p:
            T.lamp(p)
        g.pictures(k, room, 3)
    elif kind == "kitchen":
        p = g.against(k, room, 2.3, 2.0, 5.6)
        if p:
            T.fridge(p)
            g.spot(p, "fridge", 2.3, 2.0, 5.6)
        length = min(x1 - x0 - 3.0, 10.0)
        p = None
        for _ in range(4):
            p = g.against(k, room, length, 2.0, 2.3)
            if p:
                break
            length -= 2.0
        if p:
            T.kitchen_run(p, length, upper=not g.window_behind(k))
            g.spot(p, "cupboards", min(length, 4.0), 1.9, 2.3)
        p = g.middle(k, room, 5.0, 6.2, 2.5, collide=False)
        if p:
            T.dining(p, 5.0, 4)
            g.table_solid(p, 5.0, 3.2, 2.45)
        g.pictures(k, room, 1)
    elif kind == "dining":
        p = g.middle(k, room, 6.0, 6.2, 2.5, collide=False)
        if p:
            T.dining(p, 6.0, 6)
            g.table_solid(p, 6.0, 3.2, 2.45)
        p = g.against(k, room, 3.6, 1.6, 3.2)
        if p:
            T.dresser(p)
            g.spot(p, "drawers", 3.6, 1.6, 3.0)
        p = g.against(k, room, 3.8, 1.3, 6.6)
        if p:
            T.bookcase(p)
        g.pictures(k, room, 2)
    elif kind == "utility":
        p = g.against(k, room, 2.2, 2.0, 2.9)
        if p:
            T.washer(p)
        for _ in range(2):
            p = g.against(k, room, 3.8, 1.3, 6.6)
            if p:
                T.bookcase(p, books=False)
                g.spot(p, "shelves", 3.8, 1.3, 4.0)
        for _ in range(2):
            p = g.against(k, room, 4.0, 3.0, 2.0, collide=False)
            if p:
                T.boxes(p, rng.randint(2, 4))
                g.spot(p, "boxes", 3.2, 2.6, 1.6)
    elif kind in ("bedroom", "bedroom2"):
        width = 4.6 if kind == "bedroom" else 3.0
        p = g.against(k, room, width + 0.4, 6.8, 2.0)
        if p:
            T.bed(p, width)
        p = g.against(k, room, 3.8, 1.9, 6.6)
        if p:
            T.wardrobe(p)
            g.spot(p, "wardrobe", 3.8, 1.9, 4.5)
        p = g.against(k, room, 3.6, 1.6, 3.2)
        if p:
            T.dresser(p)
            g.spot(p, "drawers", 3.6, 1.6, 3.0)
        p = g.against(k, room, 4.0, 3.0, 2.0, collide=False)
        if p:
            T.boxes(p, rng.randint(1, 3))
            g.spot(p, "boxes", 3.2, 2.6, 1.6)
        g.pictures(k, room, 2)
    elif kind == "boxroom":
        for _ in range(4):
            p = g.against(k, room, 4.0, 3.0, 2.0, collide=False)
            if p:
                T.boxes(p, rng.randint(2, 5))
                g.spot(p, "boxes", 3.2, 2.6, 1.6)
        p = g.against(k, room, 3.8, 1.3, 6.6)
        if p:
            T.bookcase(p)
        p = g.middle(k, room, 3.2, 6.4, 0.8)
        if p:
            p.box("Mattress", 0, 0, 0, 3.0, 6.2, 0.7, rng.uniform(-0.2, 0.2))
    elif kind == "bath":
        tub = g.against(k, room, 5.4, 2.6, 1.9)
        wc = g.against(k, room, 1.6, 2.4, 2.6, collide=False)
        basin = g.against(k, room, 2.0, 1.6, 2.9, collide=False)
        T.bathroom(tub, wc, basin)
        if basin:
            g.spot(basin, "cabinet_bath", 2.0, 1.5, 3.0)
    elif kind == "shop":
        p = g.middle(k, room, 7.0, 2.6, 3.4)
        if p:
            counter(p, 7.0)
            g.spot(p, "counter", 5.0, 2.2, 3.2)
        # aisles: shelving runs front to back in a row across the shop, clear of the doors
        length = min(12.0, (y1 - y0) - 9.0)
        cy = (y0 + 3.5 + y1 - 2.0) / 2
        x = x0 + 5.5
        first = True
        while x < x1 - 4.5 and length > 5:
            rect = (x - 1.5, cy - length / 2, x + 1.5, cy + length / 2)
            if g.free(k, rect, 5.4):
                p = Put(g.a, x, cy, FLOOR, math.pi / 2 + rng.uniform(-0.02, 0.02))
                gondola(p, length)
                T.solid(g.a, *rect[0::2], *rect[1::2], FLOOR, FLOOR + 5.4)
                g.keep_rect(rect[0] - 0.3, rect[1] - 0.3, rect[2] + 0.3, rect[3] + 0.3)
                if first or rng.random() < 0.3:
                    g.spot(Put(g.a, x, cy, FLOOR, 0.0), "shop_shelves", length * 0.6, 1.3, 4.0)
                    first = False
            x += 7.2
        for _ in range(4):
            p = g.against(k, room, 3.8, 1.3, 6.6, walls="NEW")
            if p:
                T.bookcase(p, books=False)
        for _ in range(2):
            p = g.against(k, room, 2.3, 2.0, 5.6, walls="NEW")
            if p:
                T.fridge(p)
                g.spot(p, "fridge", 2.3, 2.0, 5.6)
        p = g.middle(k, room, 5.4, 5.0, 1.4, collide=False)
        if p:
            fallen_shelf(p)
    elif kind == "stock":
        for _ in range(3):
            p = g.against(k, room, 3.8, 1.3, 6.6)
            if p:
                T.bookcase(p, books=False)
                g.spot(p, "shelves", 3.8, 1.3, 4.0)
        for _ in range(4):
            p = g.against(k, room, 4.0, 3.0, 2.0, collide=False)
            if p:
                T.boxes(p, rng.randint(2, 5))
                g.spot(p, "boxes", 3.2, 2.6, 1.6)
        p = g.against(k, room, 6.0, 2.8, 3.0)
        if p:
            desk(p, 6.0, monitor=False)
            g.spot(p, "desk", 4.0, 2.6, 2.6)
    if kind not in ("hall", "shop", "stock") and big:
        # the leavings of whoever went through last: boxes, a mattress, a chair on its side
        p = g.against(k, room, 4.0, 3.0, 2.0, collide=False)
        if p:
            T.boxes(p, rng.randint(1, 3))
        if rng.random() < 0.5:
            p = g.middle(k, room, 3.2, 6.4, 0.8)
            if p:
                p.box("Mattress", 0, 0, 0, 3.0, 6.2, 0.7, rng.uniform(-0.3, 0.3))
    g.floor_litter(k, room, kind if kind != "shop" else "utility")
    if kind != "hall":
        g.ceiling_light(k, room)


Put = T.Put


# ------------------------------------------------------------------ the walk-up

def walkup(asset, w, d, wall, floors, style, neglect, shop=None, breach=False):
    """A brick walk-up (the benchmark's tenement) with its ground floor built inside."""
    x0, y0, x1, y1 = -w / 2, -d / 2, w / 2, d / 2
    building = B.Building(asset, x0, y0, x1, y1)
    ground, upper = 15.0, 12.6
    height = ground + upper * (floors - 1)
    z1 = ground - 0.6
    g = Ground(asset, neglect, z1)
    GROUNDS[asset] = g
    ENTRANCES[asset] = []
    xi0, xi1, yi0, yi1 = x0 + WALL_T, x1 - WALL_T, y0 + WALL_T, y1 - WALL_T
    bay = 12.0
    bays = int(w // bay)
    m = (w - bays * bay) / 2
    centres = [m + (k + 0.5) * bay for k in range(bays)]
    door_bay = 1
    if shop:
        door_bay = next(k for k in range(1, bays) if centres[k] - 4.2 > shop[1] + 1.6 and centres[k] + 12.4 < w - 0.5)
    cx = x0 + centres[door_bay]
    bays_ew = int(d // bay)
    m_ew = (d - bays_ew * bay) / 2
    breach_bay = bays_ew - 2 if breach else None
    frames = {side: building.frame(side) for side in "SNEW"}
    passable = {side: [] for side in "SNEW"}

    # -- outside, and the inside faces of the outside walls
    for side, fr in frames.items():
        inner = B.Fr(asset, fr.p(fr.w, 0, -WALL_T), -fr.n, fr.w)
        nb, mm = (bays, m) if side in "SN" else (bays_ew, m_ew)
        ground_openings = []
        for k in range(nb):
            c = mm + (k + 0.5) * bay
            if side == "S" and k == door_bay:
                ground_openings.append((c - 2.8, c + 2.8, 5.6, 13.2, "stoop"))
            elif side == "S" and shop and c + 2.6 > shop[0] - 1 and c - 2.6 < shop[1] + 1:
                continue
            elif side == "N" and k == bays - 1 - door_bay:
                ground_openings.append((c - 2.3, c + 2.3, FLOOR, 9.8, "back"))
            elif side == "E" and k == breach_bay:
                ground_openings.append((c - 3.2, c + 3.2, FLOOR, 10.4, "breach"))
            else:
                ground_openings.append((c - 2.6, c + 2.6, 4.6, 12.0, "window"))
        if side == "S" and shop:
            ground_openings.append((shop[0], shop[1], FLOOR, 11.2, "shop"))
        openings = [o[:4] for o in ground_openings]
        for floor in range(1, floors):
            base = ground + upper * (floor - 1)
            v0, v1 = base + 2.2, base + 2.2 + 8.0
            for k in range(nb):
                c = mm + (k + 0.5) * bay
                u0, u1 = c - 2.6, c + 2.6
                openings.append((u0, u1, v0, v1))
                fr.reveal(wall, u0, u1, v0, v1, 1.25)
                fr.room(u0, u1, v0, v1, 1.25)
                B.sash(fr, u0, u1, v0, v1, 1.25, "PaintWhite" if style == "hood" else "PaintDark", B.pick_condition(neglect), B.pick_dressing())
                B.surround(fr, u0, u1, v0, v1, style)
        fr.wall(wall, height, cut_rows(openings, 0.0, height), foot=0.0)
        for u0, u1, v0, v1, kind in ground_openings:
            if kind == "window":
                ground_window(g, fr, inner, u0, u1, v0, v1, wall, style, neglect, passable[side])
            elif kind == "stoop":
                stoop(g, fr, (u0 + u1) / 2, passable[side])
            elif kind == "back":
                back_door(g, fr, u0, u1, v1, wall, passable[side])
            elif kind == "breach":
                knocked_through(g, fr, inner, u0, u1, v1, wall, passable[side])
            elif kind == "shop":
                shopfront(g, fr, u0, u1, wall, passable[side])
        plinth(fr, 0, fr.w, skip=[(o[0] - 1.1, o[1] + 1.1) for o in ground_openings if o[4] in ("shop", "back", "breach")])
        fr.box("Stone", 0, fr.w, ground - 0.1, ground + 0.5, 0, 0.5)
        fr.box("Stone", 0, fr.w, height - 3.6, height - 3.2, 0, 0.3)
        B.cornice(fr, height)
        # inside face: plaster, skirting, decay
        holes_in = [(fr.w - o[1], fr.w - o[0], max(o[2], FLOOR), min(o[3], z1)) for o in ground_openings]
        inner.wall("WallA", z1, cut_rows(holes_in, FLOOR, z1), foot=FLOOR)
        doors = sorted((h[0], h[1]) for h in holes_in if h[2] <= FLOOR + 0.01)
        u = WALL_T
        for d0, d1 in doors + [(fr.w - WALL_T, fr.w)]:
            if d0 > u:
                inner.box("Trim", u, d0, FLOOR, FLOOR + 0.6, 0, 0.09)
            u = d1
        g.decay(inner, WALL_T, fr.w - WALL_T, FLOOR, z1, holes_in, 0)
        face_solids(asset, fr, passable[side], FLOOR, z1, -WALL_T, 0.0)

    # -- the plan: a corridor from the stoop's door to the back door, rooms either side
    xl, xr = cx - 3.5, cx + 3.5
    hall = (xl + PT / 2, xr - PT / 2, yi0, yi1)
    land = 5.4
    stair_end = yi0 + land + 6 * 1.1
    up0 = stair_end + 4.0  # the foot of the stairs up
    up_len = 10 * 1.1
    blocked_w = [(yi0, stair_end + 0.6)]
    blocked_e = blocked_w + [(up0 - 0.6, up0 + up_len + 3.6)]
    g.keep_rect(hall[0], yi0, hall[1], stair_end + 1.0)
    g.keep_rect(xr - PT / 2 - 3.6, up0 - 1.0, xr, up0 + up_len + 3.6)
    g.room_map["hall"] = hall

    piers_x = [x0 + m + k * bay for k in range(1, bays)]
    piers_y = [y0 + m_ew + k * bay for k in range(1, bays_ew)]

    def snap(targets, piers, lo, hi):
        out = []
        for t in targets:
            cands = [p for p in piers if lo + 8 < p < hi - 8 and all(abs(p - q) > 10 for q in out)]
            if cands:
                out.append(min(cands, key=lambda p: abs(p - t)))
        return sorted(out)

    depth = yi1 - yi0
    n_rows = max(2, round(depth / 19))
    rows_plain = snap([yi0 + depth * j / n_rows for j in range(1, n_rows)], piers_y, yi0, yi1)
    shop_x = (x0 + shop[0], x0 + shop[1]) if shop else None
    zones = []
    if xl - PT / 2 - xi0 > 8:
        zones.append(("W", xi0, xl - PT / 2, xl))
    if xi1 - xr - PT / 2 > 8:
        zones.append(("E", xr + PT / 2, xi1, xr))
    pool_all = ["kitchen", "bedroom", "dining", "bedroom2", "bath", "boxroom", "utility", "bedroom2", "boxroom"]
    kinds = {}
    for zside, zx0, zx1, wall_x in zones:
        has_shop = shop_x is not None and zx0 < (shop_x[0] + shop_x[1]) / 2 < zx1
        if has_shop:
            first = min(p for p in piers_y if p > yi0 + 16)
            rows = [first] + [p for p in rows_plain if p > first + 10]
        else:
            rows = rows_plain
        ys = [yi0] + rows + [yi1]
        width = zx1 - zx0
        n_cols = max(1, math.ceil(width / 24))
        cols = snap([zx0 + width * j / n_cols for j in range(1, n_cols)], piers_x, zx0, zx1)
        xs = [zx0] + cols + [zx1]
        inner_col = len(xs) - 2 if zside == "W" else 0
        blocked = blocked_w if zside == "W" else blocked_e

        def rect(c, r):
            return (xs[c] + (PT / 2 if c > 0 else 0), xs[c + 1] - (PT / 2 if c < len(xs) - 2 else 0),
                    ys[r] + (PT / 2 if r > 0 else 0), ys[r + 1] - (PT / 2 if r < len(ys) - 2 else 0))

        pool = pool_all[:]
        rng.shuffle(pool)
        pool = ["kitchen", "bedroom"] + pool
        corridor_doors = []
        for r in range(len(ys) - 1):
            for c in range(len(xs) - 1):
                if has_shop and r == 0:
                    if c != inner_col:
                        continue
                    room = (zx0, zx1, yi0, ys[1] - PT / 2)
                    kind = "shop"
                elif has_shop and r == 1 and c == inner_col:
                    room, kind = rect(c, r), "stock"
                elif r == 0 and c == inner_col:
                    room, kind = rect(c, r), "living"
                else:
                    room, kind = rect(c, r), pool.pop(0) if pool else "boxroom"
                key = f"{zside}{c}{r}"
                g.room_map[key] = room
                kinds[key] = kind
                if c == inner_col and kind != "shop":
                    # a door from the corridor, clear of the stairs
                    lo, hi = room[2] + DW / 2 + 0.4, room[3] - DW / 2 - 0.4
                    mid = (lo + hi) / 2
                    best = None
                    for step in range(0, 80):
                        for sgn in (1, -1):
                            cc = mid + sgn * step * 0.5
                            if lo <= cc <= hi and all(cc + DW / 2 + 0.4 <= b0 or cc - DW / 2 - 0.4 >= b1 for b0, b1 in blocked):
                                best = cc
                                break
                        if best is not None:
                            break
                    if best is not None:
                        corridor_doors.append(best)
        g.partition(0, "y", wall_x, yi0, yi1, corridor_doors, "WallA")
        # across the zone at each row line: a door through every one
        for r in range(1, len(ys) - 1):
            if has_shop and r == 1:
                a0, a1 = xs[inner_col] + 2.8, xs[inner_col + 1] - 2.8
                g.partition(0, "x", ys[1], zx0, zx1, [rng.uniform(a0, a1)], "WallA")
                continue
            for c in range(len(xs) - 1):
                a0, a1 = xs[c], xs[c + 1]
                g.partition(0, "x", ys[r], a0, a1, [rng.uniform(a0 + 2.8, a1 - 2.8)], "WallA")
        # between the columns: doors on some rows, at least one
        for j, xc in enumerate(cols):
            r0 = 1 if has_shop else 0
            doors = []
            for r in range(r0, len(ys) - 1):
                if rng.random() < 0.55:
                    lo, hi = ys[r] + 2.8, ys[r + 1] - 2.8
                    if hi > lo:
                        doors.append(rng.uniform(lo, hi))
            if not doors:
                r = rng.randrange(r0, len(ys) - 1)
                doors.append((ys[r] + ys[r + 1]) / 2)
            g.partition(0, "y", xc, ys[r0], yi1, doors, "WallA")

    # -- the entrance: a landing inside the door, steps down to the corridor
    hx0, hx1 = hall[0], hall[1]
    B.block(asset, "Tile", ((hx0 + hx1) / 2, yi0 + land / 2, (FLOOR + 5.6) / 2), (hx1 - hx0, land, 5.6 - FLOOR))
    T.solid(asset, hx0, hx1, yi0, yi0 + land, FLOOR, 5.6)
    for k in range(6):
        top = 5.6 - (k + 1) * 0.75
        if top > FLOOR + 0.01:
            B.block(asset, "Stair", ((hx0 + hx1) / 2, yi0 + land + (k + 0.5) * 1.1, (FLOOR + top) / 2), (hx1 - hx0, 1.1, top - FLOOR))
            B.block(asset, "Trim", ((hx0 + hx1) / 2, yi0 + land + k * 1.1 + 0.05, top + 0.03), (hx1 - hx0, 0.16, 0.06))
    ramp(asset, ((hx0 + hx1) / 2, yi0 + land, 5.6), ((hx0 + hx1) / 2, stair_end, FLOOR), hx1 - hx0)
    for x in (hx0 + 0.12, hx1 - 0.12):
        B.tube(asset, "Steel", (x, yi0 + land - 0.2, 5.6 + 3.0), (x, stair_end + 0.3, FLOOR + 3.0), 0.07, 0.07, 6)
    T.flat(asset, "Clutter", T.CLUTTER["leaves"], (hx0 + hx1) / 2, yi0 + 2.6, 5.63, 4.6, 4.0, rng.uniform(0, math.tau))
    T.flat(asset, "Clutter", T.CLUTTER["papers"], (hx0 + hx1) / 2 + rng.uniform(-1, 1), stair_end + 1.6, FLOOR + 0.03, 3.0, 3.0, rng.uniform(0, math.tau))
    mailboxes(Put(asset, hx1, (stair_end + up0) / 2, FLOOR, math.pi / 2))

    # -- the stairs up, buried where the stairwell above fell in
    sx0, sx1 = hx1 - 3.3, hx1
    for k in range(10):
        top = FLOOR + (k + 1) * 0.75
        B.block(asset, "Stair", ((sx0 + sx1) / 2, up0 + (k + 0.5) * 1.1, (FLOOR + top) / 2), (sx1 - sx0, 1.1, top - FLOOR))
        B.block(asset, "Trim", ((sx0 + sx1) / 2, up0 + k * 1.1 + 0.05, top + 0.03), (sx1 - sx0, 0.16, 0.06))
        if k < 8:
            B.block(asset, "Trim", (sx0 + 0.15, up0 + (k + 0.5) * 1.1, top + 1.5), (0.12, 0.12, 3.0))
    B.block(asset, "Furn", (sx0 + 0.15, up0 - 0.2, FLOOR + 2.2), (0.5, 0.5, 4.4))
    B.tube(asset, "Furn", (sx0 + 0.15, up0 - 0.2, FLOOR + 4.3), (sx0 + 0.15, up0 + 8.8, FLOOR + 3.0 + 6.6), 0.12, 0.12, 6)
    ramp(asset, ((sx0 + sx1) / 2, up0, FLOOR), ((sx0 + sx1) / 2, up0 + up_len, FLOOR + 7.5), sx1 - sx0)
    for k in range(3):
        T.solid(asset, sx0, sx1, up0 + k * up_len / 3, up0 + (k + 1) * up_len / 3, FLOOR, FLOOR + k * 2.5)
    well = (sx0 - 0.2, sx1, up0 + 5.0, up0 + up_len + 3.4)
    rubble(asset, (sx0 + sx1) / 2, up0 + up_len - 0.6, FLOOR + 6.0, 2.2, 4.4, 5.5, (wall, "Plaster", "Plaster", "Beam", "Stone"), 30)
    rubble(asset, (sx0 + sx1) / 2, up0 + up_len + 1.6, FLOOR, 1.9, 3.0, 2.6, (wall, "Plaster", "Beam"), 16)
    T.solid(asset, sx0, sx1, up0 + up_len - 2.2, well[3], FLOOR, z1)
    T.solid(asset, sx0 - 0.4, sx1, up0 + up_len + 0.4, well[3], FLOOR, FLOOR + 2.2)
    # the hole it came through: dark above, the joists' broken ends
    wx0, wx1, wy0, wy1 = well
    for (ax, ay), (bx, by) in (((wx0, wy0), (wx1, wy0)), ((wx1, wy0), (wx1, wy1)), ((wx1, wy1), (wx0, wy1)), ((wx0, wy1), (wx0, wy0))):
        B.add(asset, "Room", [(bx, by, z1), (ax, ay, z1), (ax, ay, z1 + 1.6), (bx, by, z1 + 1.6)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    floor_quad(asset, "Room", wx0, wx1, wy0, wy1, z1 + 1.6, down=True)
    for _ in range(5):
        x = rng.uniform(wx0 + 0.3, wx1 - 0.3)
        y = rng.choice((wy0, wy1))
        drop = rng.uniform(1.0, 4.0)
        lean = rng.uniform(-0.6, 0.6)
        B.tube(asset, "Beam", (x, y, z1 + 0.6), (x + lean, y + (1.2 if y == wy0 else -1.2), z1 + 0.6 - drop), 0.22, 0.2, 4, smooth=False)

    # -- floors, ceiling, rooms
    for key, room in g.room_map.items():
        kind = kinds.get(key, "hall")
        mat = "Tile" if kind in ("hall", "shop", "stock", "bath", "kitchen", "utility") else "Floor"
        floor_quad(asset, mat, room[0], room[1], room[2], room[3], FLOOR)
    holed_ceiling(asset, "Ceiling", xi0, xi1, yi0, yi1, z1, [well])
    for key, room in list(g.room_map.items()):
        if key == "hall":
            continue
        furnish(g, kinds[key], room)
    g.pictures(0, hall, 2, walls="SN")
    for x in ((hx0 + hx1) / 2,):
        for y in (stair_end + 3, yi1 - 6):
            if not (well[2] - 1.5 < y < well[3] + 1.5):
                B.cap(asset, "Ceiling", (x, y, z1 - 0.05), -Z, 0.5, 10)
                B.tube(asset, "Dark", (x, y, z1), (x, y, z1 - 1.8), 0.04, 0.04, 4)
                B.tube(asset, "Fabric", (x, y, z1 - 1.9), (x, y, z1 - 2.9), 0.45, 1.0, 12)
    g.floor_litter(0, hall, "hall")
    for _, bx, by in g.broken:
        T.flat(asset, "Clutter", T.CLUTTER["leaves"], bx, by, FLOOR + 0.04, 4.0, 4.0, rng.uniform(0, math.tau))
    g.pick_spots(most=3)

    # -- the floor under it all and the storeys over it
    T.solid(asset, x0, x1, y0, y1, 0.0, FLOOR)
    T.solid(asset, x0, x1, y0, y1, z1, height)
    building.roof(height)
    return building, height


# ------------------------------------------------------------------ the office block

def office(asset, w, d, floors):
    """A concrete office block (the benchmark's) whose lobby you can walk into."""
    x0, y0, x1, y1 = -w / 2, -d / 2, w / 2, d / 2
    building = B.Building(asset, x0, y0, x1, y1)
    ground, upper = 16.0, 12.0
    height = ground + upper * floors
    head = ground - 2.2
    arc = 5.0
    g = Ground(asset, 1.0, head)
    GROUNDS[asset] = g
    ENTRANCES[asset] = []
    bay, pier, depth = 11.0, 1.7, 1.6
    xi0, xi1, yi0, yi1 = x0 + arc, x1 - arc, y0 + arc, y1 - arc

    for side in "SNEW":
        fr = building.frame(side)
        bays = int(fr.w // bay)
        margin = (fr.w - bays * bay) / 2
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
                B.steel_window(fr, u0, u1, v0, v1, depth, "PaintDark", 4, 3, cond)
                if rng.random() < 0.3:
                    B.blinds(fr, u0 + 0.1, u1 - 0.1, v0, v1 - 0.1, -depth - 0.35)
                fr.box("Stone", u0 - 0.05, u1 + 0.05, v0 - 0.3, v0, 0, 0.3)
            rows.append((v0, v1, holes))
        u0, u1 = margin + pier, fr.w - margin - pier
        fr.wall("Concrete", height, [(0.0, head, [(u0, u1)])] + rows, foot=0.0)
        fr.reveal("Concrete", u0, u1, FLOOR - 0.03, head, arc)
        B.add(asset, "Paver", [fr.p(u0, FLOOR, 0), fr.p(u1, FLOOR, 0), fr.p(u1, FLOOR, -arc), fr.p(u0, FLOOR, -arc)],
              [(u0 / 10, 0), (u1 / 10, 0), (u1 / 10, 0.5), (u0 / 10, 0.5)])
        fr.box("Concrete", u0, u1, 0.0, FLOOR - 0.05, -arc, 0.02)
        # the glass, bay by bay between the piers' lines; doors in the middle bay front and back
        segs = []
        for b in range(bays):
            s0, s1 = max(u0, margin + b * bay), min(u1, margin + (b + 1) * bay)
            if s1 - s0 > 1.0:
                segs.append((s0, s1))
        door_seg = min(range(len(segs)), key=lambda i: abs((segs[i][0] + segs[i][1]) / 2 - fr.w / 2)) if side in "SN" else None
        passable = []
        glass_h = -arc
        for i, (s0, s1) in enumerate(segs):
            if i == door_seg:
                lobby_doors(g, fr, s0, s1, glass_h, head, passable)
                continue
            cond = rng.choice(["grimy", "grimy", "cracked", "holed", "missing", "grimy"])
            if cond != "missing":
                fr.box("PaintDark", s0, s1, FLOOR, FLOOR + 0.6, glass_h, glass_h + 0.3, back=True)
            steel2(fr, s0, s1, FLOOR + 0.6 if cond != "missing" else FLOOR, head, arc, "PaintDark", 2, 2, cond)
            point = g.hole(fr, s0, s1, FLOOR, head, "window", arc)
            if cond == "missing":
                passable.append((s0 + 0.15, s1 - 0.15, FLOOR, head - 0.15))
                g.broken.append((0, *point))
                fr_out = fr.p((s0 + s1) / 2, 0, -arc + 1.2)
                T.flat(asset, "Clutter", T.CLUTTER["leaves"], fr_out.x, fr_out.y, FLOOR + 0.04, 3.4, 3.4, rng.uniform(0, math.tau))
                ENTRANCES[asset].append((fr.p((s0 + s1) / 2, 0, 1.0), 5.0))
        # piers proud of everything, full height
        for b in range(bays + 1):
            u = margin + b * bay
            fr.box("Concrete", u - pier / 2 - 0.1, u + pier / 2 + 0.1, 0.0, height - 0.4, 0, 0.5)
            fsolid(asset, fr, u - pier / 2 - 0.1, u + pier / 2 + 0.1, 0.0, head, 0, 0.5)
        fr.box("Concrete", 0, fr.w, height - 2.4, height, 0, 0.8)
        fr.box("Concrete", 0, fr.w, ground - 2.2, ground, 0, 0.9)  # canopy line
        if side != "S":
            # a step up into the arcade where the ground is lower than the sidewalk
            fr.box("Concrete", u0, u1, 0.0, FLOOR / 2, 0, 1.0)
            fsolid(asset, fr, u0, u1, 0.0, FLOOR / 2, 0, 1.0)
        # colliders: the corners either side of the arcade, the glass line
        fsolid(asset, fr, 0, u0, FLOOR, head, -arc - 0.3, 0)
        fsolid(asset, fr, u1, fr.w, FLOOR, head, -arc - 0.3, 0)
        face_solids(asset, fr, passable, FLOOR, head, -arc - 0.3, -arc + 0.3, u0, u1)
        # inside: the corner walls either side of the glass
        inner = B.Fr(asset, fr.p(fr.w, 0, -arc), -fr.n, fr.w)
        for a0, a1 in ((fr.w - u0, fr.w - arc), (arc, fr.w - u1)):
            if a1 - a0 > 0.05:
                inner.rect("Concrete", a0, a1, FLOOR, head, 0)
                inner.box("Trim", a0, a1, FLOOR, FLOOR + 0.5, 0, 0.08)
                g.decay(inner, a0, a1, FLOOR, head, [], 0)

    # -- the lobby floor and its suspended ceiling
    floor_quad(asset, "LobbyFloor", xi0, xi1, yi0, yi1, FLOOR)
    iw, idp = xi1 - xi0, yi1 - yi0
    # the lift core: stone clad, the lifts facing the front doors
    cw, cd = min(26.0, iw * 0.42), min(16.0, idp * 0.3)
    ccx, ccy = 0.0, (yi0 + yi1) / 2 + idp * 0.08
    core = (ccx - cw / 2, ccx + cw / 2, ccy - cd / 2, ccy + cd / 2)
    tile_ceiling(g, xi0, xi1, yi0, yi1, head - 0.2, ground - 0.4, holes=[core])
    lift_core(g, core, head)
    g.keep_rect(core[0] - 3.0, core[2] - 9.0, core[1] + 3.0, core[3] + 3.0)
    # reception, in front of the lifts
    p = Put(asset, ccx, core[2] - 9.5, FLOOR, math.pi)
    reception(p, min(14.0, cw * 0.7))
    T.solid(asset, ccx - min(14.0, cw * 0.7) / 2 - 0.2, ccx + min(14.0, cw * 0.7) / 2 + 0.2, core[2] - 9.5 - 3.0, core[2] - 9.5, FLOOR, FLOOR + 3.6)
    g.spot(Put(asset, ccx, core[2] - 9.5 - 3.0, FLOOR, math.pi), "desk", 6.0, 0.0, 3.4)
    g.keep_rect(ccx - cw / 2, core[2] - 15.0, ccx + cw / 2, core[2] - 9.5)
    # the security office in the back corner
    sec_w, sec_d = min(18.0, iw * 0.32), min(14.0, idp * 0.26)
    sx0, sy0 = xi1 - sec_w, yi1 - sec_d
    g.partition(0, "x", sy0, sx0, xi1, [sx0 + sec_w * 0.3], "WallA")
    g.partition(0, "y", sx0, sy0, yi1, [sy0 + sec_d * 0.55], "WallA")
    sec = (sx0 + PT / 2, xi1, sy0 + PT / 2, yi1)
    lobby = (xi0, xi1, yi0, yi1)
    g.room_map = {"security": sec}
    for _ in range(2):
        p = g.against(0, sec, 1.9, 2.2, 4.6, walls="SW")
        if p:
            filing(p)
            g.spot(p, "filing", 1.9, 2.2, 4.6)
    p = g.against(0, sec, 7.0, 2.8, 2.2, walls="SNEW")
    if p:
        desk(p, 7.0)
        T.chair(p, 0, 3.6, math.pi + rng.uniform(-0.6, 0.6))
        g.spot(p, "desk", 5.0, 2.6, 2.6)
    p = g.against(0, sec, 4.0, 3.0, 2.0, collide=False)
    if p:
        T.boxes(p, rng.randint(2, 4))
    g.floor_litter(0, sec, "utility")
    g.keep_rect(sx0 - 4.0, sy0 - 4.0, xi1, yi1)
    # a vending machine against the core's side, by the lifts
    p = Put(asset, core[1], core[2] + 3.0, FLOOR, -math.pi / 2)
    vending(p)
    T.solid(asset, core[1], core[1] + 2.6, core[2] + 1.4, core[2] + 4.6, FLOOR, FLOOR + 6.6)
    g.spot(p, "vending", 3.2, 2.6, 4.0)
    # columns standing free in the lobby
    for fx, fy in ((-0.32, -0.3), (0.32, -0.3), (-0.34, 0.32)):
        px, py = fx * iw, (yi0 + yi1) / 2 + fy * idp
        if g.free(0, (px - 1.2, py - 1.2, px + 1.2, py + 1.2), 10):
            B.block(asset, "Concrete", (px, py, (FLOOR + head) / 2), (2.0, 2.0, head - FLOOR))
            B.block(asset, "Concrete", (px, py, FLOOR + 0.3), (2.4, 2.4, 0.6))
            T.solid(asset, px - 1.0, px + 1.0, py - 1.0, py + 1.0, FLOOR, head)
            g.keep_rect(px - 2.2, py - 2.2, px + 2.2, py + 2.2)
    # seating to one side of the doors, planters, a vending machine
    for _ in range(2):
        p = g.middle(0, lobby, 7.0, 9.0, 2.9, collide=False)
        if p:
            p.box("Carpet", 0, 0, 0, 8.4, 9.6, 0.05)
            for side in (-1, 1):
                q = Put(asset, *p.xy(0, side * 4.0), FLOOR, p.yaw + (0 if side < 0 else math.pi))
                T.sofa(q, 6.8, rng.choice(("Fabric", "FabricB")))
                a_, b_ = Vector(q.xy(-3.4, 0)), Vector(q.xy(3.4, 2.6))
                T.solid(asset, min(a_.x, b_.x), max(a_.x, b_.x), min(a_.y, b_.y), max(a_.y, b_.y), FLOOR, FLOOR + 2.9)
            T.coffee_table(p)
            T.solid(asset, p.x - 1.9, p.x + 1.9, p.y - 1.9, p.y + 1.9, FLOOR, FLOOR + 1.4)
    for _ in range(rng.randint(4, 6)):
        p = g.middle(0, lobby, 3.2, 3.2, 2.2, keep=True)
        if p:
            planter(Put(asset, p.x, p.y - 1.6, FLOOR, 0.0))
    camp(g, lobby)
    for _ in range(3):
        p = g.middle(0, lobby, 2.0, 2.0, 1.0, collide=False, keep=False)
        if p:
            T.chair(p, 0, 0, rng.uniform(0, math.tau))
    g.room_map = {"lobby": lobby, "security": sec}
    g.floor_litter(0, lobby, "hall")
    for _ in range(int(iw * idp / 220)):
        T.flat(asset, "Clutter", T.CLUTTER[rng.choice(("papers", "papers", "leaves", "stain"))], rng.uniform(xi0 + 3, xi1 - 3), rng.uniform(yi0 + 3, yi1 - 3), FLOOR + 0.03 + rng.uniform(0, 0.02), rng.uniform(2.5, 4.5), rng.uniform(2.5, 4.5), rng.uniform(0, math.tau))
    for _, bx, by in g.broken:
        T.flat(asset, "Clutter", T.CLUTTER["leaves"], bx, by, FLOOR + 0.05, 4.4, 4.4, rng.uniform(0, math.tau))
    g.pick_spots(most=3)
    T.solid(asset, x0, x1, y0, y1, 0.0, FLOOR)
    T.solid(asset, x0, x1, y0, y1, head, height)
    building.roof(height)
    return building, height


def lobby_doors(g, fr, s0, s1, glass_h, head, passable):
    """Double glass doors in a steel frame under a transom: one leaf hanging open, the other gone."""
    a = g.a
    c = (s0 + s1) / 2
    d0, d1 = c - 4.0, c + 4.0
    top = 9.4
    back = glass_h
    for u0, u1 in ((s0, d0), (d1, s1)):
        if u1 - u0 > 0.4:
            fr.box("PaintDark", u0, u1, FLOOR, FLOOR + 0.6, back, back + 0.3, back=True)
            steel2(fr, u0, u1, FLOOR + 0.6, top, -back, "PaintDark", 1, 2, rng.choice(("grimy", "cracked")))
    for x in (d0, d1):
        fr.box("PaintDark", x - 0.2, x + 0.2, FLOOR, top, back, back + 0.3, back=True)
    fr.box("PaintDark", s0, s1, top, top + 0.4, back, back + 0.3, back=True)
    steel2(fr, s0, s1, top + 0.4, head, -back, "PaintDark", 3, 1, rng.choice(("grimy", "cracked", "holed")))
    # one leaf open outward on its hinges, the other lying inside, its glass gone
    lw, lh = 3.7, top - FLOOR - 0.2
    swing = math.radians(rng.uniform(60, 110))
    hinge = fr.p(d0 + 0.2, FLOOR + 0.05, back + 0.15)
    along = fr.u * math.cos(swing) + fr.n * math.sin(swing)
    normal = Z.cross(along)
    cc = hinge + along * (lw / 2) + Z * (lh / 2)
    for off, half in ((Z * (lh / 2 - 0.2), Z * 0.2), (-Z * (lh / 2 - 0.3), Z * 0.3)):
        T.obox(a, "PaintDark", cc + off, along * (lw / 2), normal * 0.1, half)
    for sgn in (-1, 1):
        T.obox(a, "PaintDark", cc + along * sgn * (lw / 2 - 0.15), along * 0.15, normal * 0.1, Z * (lh / 2))
    ga, gb, gc, gd = B.GLASS["cracked"]
    q = [cc - along * (lw / 2 - 0.3) - Z * (lh / 2 - 0.6), cc + along * (lw / 2 - 0.3) - Z * (lh / 2 - 0.6), cc + along * (lw / 2 - 0.3) + Z * (lh / 2 - 0.4), cc - along * (lw / 2 - 0.3) + Z * (lh / 2 - 0.4)]
    B.add(a, "Glass", [tuple(v) for v in q], [(ga, gb), (gc, gb), (gc, gd), (ga, gd)])
    inside = fr.p(c + 1.5, 0, back - 4.0)
    q = rng.uniform(-0.5, 0.5)
    ua = fr.u * math.cos(q) + fr.n * math.sin(q)
    va = Z.cross(ua)
    T.obox(a, "PaintDark", (inside.x, inside.y, FLOOR + 0.12), ua * (lw / 2), va * (lh / 2), Z * 0.1)
    passable.append((d0 + 0.2, d1 - 0.2, FLOOR, top))
    g.hole(fr, d0, d1, FLOOR, top, "door", -back)
    ENTRANCES[a].append((fr.p(c, 0, 1.0), 7.0))


def lift_core(g, core, head):
    """The lift and stair core: stone clad. Three lifts face the front, one prised open on a dark
    shaft. A chained stair door is on one side and a directory board with letterboxes on the other."""
    a = g.a
    x0, x1, y0, y1 = core
    faces = {
        "S": B.Fr(a, (x0, y0, 0), (0, -1, 0), x1 - x0),
        "E": B.Fr(a, (x1, y0, 0), (1, 0, 0), y1 - y0),
        "N": B.Fr(a, (x1, y1, 0), (0, 1, 0), x1 - x0),
        "W": B.Fr(a, (x0, y1, 0), (-1, 0, 0), y1 - y0),
    }
    T.solid(a, x0, x1, y0, y1, FLOOR, head)
    front = faces["S"]
    n = 3 if x1 - x0 > 20 else 2
    span = (x1 - x0) / n
    opened = rng.randrange(n)
    top = FLOOR + 8.2
    lifts = [(span * (k + 0.5) - 2.2, span * (k + 0.5) + 2.2) for k in range(n)]
    for side, fr in faces.items():
        holes = [(lifts[opened][0], lifts[opened][1], FLOOR, top)] if side == "S" else []
        fr.wall("Stone", head, cut_rows(holes, FLOOR, head), foot=FLOOR)
        fr.box("Stone", -0.12, fr.w + 0.12, FLOOR, FLOOR + 0.6, 0, 0.12)
        g.decay(fr, 0, fr.w, FLOOR, head, holes, 0)
    for k, (u0, u1) in enumerate(lifts):
        c = (u0 + u1) / 2
        front.box("Steel", u0 - 0.5, u1 + 0.5, top, top + 0.5, 0, 0.18)
        front.box("Steel", u0 - 0.5, u0, FLOOR, top, 0, 0.18)
        front.box("Steel", u1, u1 + 0.5, FLOOR, top, 0, 0.18)
        front.box("Dark", c - 1.2, c + 1.2, top + 0.9, top + 1.6, 0, 0.12)  # the floor indicator
        front.box("Steel", u1 + 0.9, u1 + 1.5, FLOOR + 4.0, FLOOR + 5.2, 0, 0.1)
        if k == opened:
            # prised a hand's width apart on a dark shaft, the bar that did it dropped in front
            front.reveal("Dark", u0, u1, FLOOR, top, 1.6)
            front.rect("Room", u0, u1, FLOOR, top, -1.6)
            gap = rng.uniform(0.9, 1.8)
            front.box("Steel", u0, c - gap / 2, FLOOR, top, -0.2, 0.05, back=True)
            front.box("Steel", c + gap / 2, u1, FLOOR, top, -0.2, 0.05, back=True)
            for du in (-0.5, 0.4):
                B.tube(a, "Dark", front.p(c + du, top + 1.0, -1.0), front.p(c + du * 0.8, FLOOR, -1.0), 0.05, 0.05, 4)
            B.tube(a, "Steel", front.p(c - 1.4, FLOOR + 0.1, 1.2), front.p(c + 0.6, FLOOR + 0.15, 1.9), 0.07, 0.07, 6)
        else:
            front.box("Steel", u0, c - 0.03, FLOOR, top, 0, 0.1)
            front.box("Steel", c + 0.03, u1, FLOOR, top, 0, 0.1)
    # the stair door, chained and padlocked
    side = faces["E"]
    c = side.w / 2
    side.box("Furn", c - 2.6, c + 2.6, FLOOR, FLOOR + 8.2, 0, 0.3)
    side.box("Door", c - 2.2, c + 2.2, FLOOR, FLOOR + 7.8, 0.3, 0.42)
    side.box("Steel", c - 0.4, c + 0.4, FLOOR + 6.2, FLOOR + 6.6, 0.42, 0.5)
    B.tube(a, "Steel", side.p(c - 2.4, FLOOR + 5.2, 0.55), side.p(c + 2.4, FLOOR + 2.6, 0.55), 0.08, 0.08, 4)
    B.tube(a, "Steel", side.p(c - 2.4, FLOOR + 2.6, 0.55), side.p(c + 2.4, FLOOR + 5.2, 0.55), 0.08, 0.08, 4)
    B.block(a, "Dark", tuple(side.p(c, FLOOR + 3.5, 0.68)), (0.45, 0.45, 0.6))
    # the directory board and letterboxes on the other side
    west = faces["W"]
    c = west.w / 2
    west.box("Furn", c - 2.6, c + 2.6, FLOOR + 4.0, FLOOR + 9.0, 0, 0.2)
    west.rect("Detail", c - 2.3, c + 2.3, FLOOR + 4.3, FLOOR + 8.7, 0.21, B.D_NOTICE)
    mailboxes(Put(a, x0, y0 + (y1 - y0) * 0.2, FLOOR, math.pi / 2))


def reception(p, length):
    """A long reception desk with a raised counter on the visitors' side."""
    p.box("Furn", 0, 1.5, 0, length, 3.0, 3.6)
    p.box("Worktop", 0, 2.6, 3.6, length + 0.3, 0.9, 0.18)
    p.box("Worktop", 0, 1.2, 2.5, length - 0.6, 1.8, 0.12)
    for _ in range(2):
        x = rng.uniform(-length / 2 + 1.5, length / 2 - 1.5)
        p.box("Appliance", x, 0.9, 2.62, 2.4, 0.2, 1.6, rng.uniform(-0.2, 0.2))
        p.box("Screen", x, 1.0, 2.8, 2.1, 0.02, 1.3, rng.uniform(-0.2, 0.2))
    T.chair(p, rng.uniform(-length / 4, length / 4), -1.8, rng.uniform(-0.8, 0.8))
    for _ in range(rng.randint(2, 4)):
        T.flat(p.a, "Clutter", T.CLUTTER["papers"], *p.xy(rng.uniform(-length / 2, length / 2), rng.uniform(-3, 5)), p.z + 0.03, 2.0, 2.0, rng.uniform(0, math.tau))
