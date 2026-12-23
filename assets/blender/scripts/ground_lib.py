"""Sculpted, tiling ground for the zone kit: broken pieces dropped one by one onto a displaced bed and
baked straight down (used by build_grounds.py).

A tile is TILE x TILE studs and wraps. Fields are numpy arrays indexed [y, x] with y up, SIZE a side;
only `save` turns them over. Every loose thing is a real mesh: a solid cut by fracture planes, then
roughened. `Pile.drop` rests it on whatever is already there, so pieces lean on each other and never
sink through. `bake` renders colour, roughness, height, normal, occlusion and coverage in one pass.
"""

import csv
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, noise

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TILE = 16.0
SIZE = 1024 if "--half" in sys.argv else 2048  # 128 px a stud; half that for a quick look
PX = TILE / SIZE
MARGIN = 0.75  # studs modelled past the tile's edge, so occlusion and shadows wrap too
TABLES = os.path.join(ROOT, "assets", "blender", "ground_tables")
LIFT = 10.0  # added to heights in the bake: a pass can't be negative


# --- Colour --------------------------------------------------------------------------------


def to_linear(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(np.asarray(c, np.float64), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def rgb(text):
    """'#4A4A2E' -> linear floats"""
    return to_linear([int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)])


def hexed(linear):
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in to_srgb(linear) * 255)


TINT = {  # the slot tint the engine lays over a meadow's map and its blades (Config/TerrainPalette)
    "RuderalMeadow": (146, 140, 104),
    "DryMeadow": (190, 172, 134),
}
WET_BLADES = 0.78  # a wet meadow's tint keeps this much of the dry one


def slot_tint(name):
    """The tint, 0..1 on screen, that this map's terrain slot multiplies it by."""
    dry = name.removesuffix("_Wet")
    tint = np.array(TINT.get(dry, (255, 255, 255))) / 255
    return tint * WET_BLADES if dry in TINT and dry != name else tint


# --- Fields that wrap ------------------------------------------------------------------------


def smoothstep(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, studs):
    """Gaussian blur, wrapping; `studs` is its sigma."""
    if a.ndim == 3:
        return np.stack([blur(a[..., i], studs) for i in range(a.shape[2])], axis=2)
    n = a.shape[0]
    f = np.fft.rfftfreq(n)[None, :] ** 2 + np.fft.fftfreq(n)[:, None] ** 2
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * studs * n / TILE) ** 2 * f), s=a.shape)


def clouds(waves, seed, octaves=5, falloff=0.5, size=SIZE):
    """Wrapping noise, about -1..1, `waves` across the tile in its first octave."""
    rng = np.random.default_rng(seed)
    out = np.zeros((size, size))
    for octave in range(octaves):
        across = waves * 2**octave
        if octave and across * 2.5 > size:
            break
        layer = blur(rng.standard_normal((size, size)), TILE / across / 2.5)
        out += layer / layer.std() * falloff**octave
    return out / (out.std() * 2)


def sample(field, x, y):
    n = field.shape[0]
    return field[np.floor(np.asarray(y) / TILE * n).astype(int) % n, np.floor(np.asarray(x) / TILE * n).astype(int) % n]


def cells(across, seed, bend=(), jitter=0.85, size=SIZE):
    """Wrapping Voronoi. `bend` = [(waves, studs), ...] of drift, so borders wander.
    -> studs to the nearest border, cell number, and the offset (x, y) from the cell's heart."""
    rng = np.random.default_rng(seed)
    hearts = rng.uniform(0.5 - jitter / 2, 0.5 + jitter / 2, (across, across, 2))
    axis = (np.arange(size) + 0.5) / size * across
    x, y = np.meshgrid(axis, axis)
    for i, (waves, studs) in enumerate(bend):
        x = x + clouds(waves, seed * 31 + i * 2 + 1, 3, size=size) * studs * across / TILE
        y = y + clouds(waves, seed * 31 + i * 2 + 2, 3, size=size) * studs * across / TILE
    cx, cy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    best = np.full(x.shape, 9e9)
    who, ox, oy = np.zeros(x.shape, np.int32), np.zeros(x.shape), np.zeros(x.shape)
    around = [(i, j) for j in range(-2, 3) for i in range(-2, 3) if abs(i) + abs(j) < 4]
    for i, j in around:
        row, col = (cy + j) % across, (cx + i) % across
        dx, dy = x - (cx + i + hearts[row, col, 0]), y - (cy + j + hearts[row, col, 1])
        d = dx * dx + dy * dy
        near = d < best
        best = np.where(near, d, best)
        who = np.where(near, row * across + col, who)
        ox, oy = np.where(near, dx, ox), np.where(near, dy, oy)
    edge = np.full(x.shape, 9e9)
    for i, j in around:
        row, col = (cy + j) % across, (cx + i) % across
        dx, dy = x - (cx + i + hearts[row, col, 0]), y - (cy + j + hearts[row, col, 1])
        apart = np.hypot(dx - ox, dy - oy)
        d = (dx * dx + dy * dy - best) / np.maximum(2 * apart, 1e-9)
        edge = np.where(apart > 1e-6, np.minimum(edge, d), edge)
    studs = TILE / across
    return edge * studs, who, ox * studs, oy * studs


# --- Pieces ----------------------------------------------------------------------------------


def _directions(detail):
    key = f"ico{detail}"
    if key not in bpy.data.meshes:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1)
        obj = bpy.context.view_layer.objects.active
        obj.data.name = key
        obj.data.use_fake_user = True
        bpy.data.objects.remove(obj)
    return bpy.data.meshes[key]


def solid(name, seed, material, planes, depths, faces=None, crisp=26.0, rough=0.05, grain=5.0, lumpy=0.0, detail=4):
    """The solid inside `planes` (n, 3 normals at `depths` from a point within), its edges rounded a
    little (`crisp`: higher is sharper) and its skin roughened. `faces[i]` says what plane i is:
    0 a face it was made with, 1 a break, 2 a face with mortar still on it.
    The mesh keeps a "Wear" colour attribute: break, mortar, edge."""
    base = _directions(detail)
    mesh = base.copy()
    mesh.name = name
    mesh.use_fake_user = False
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    way = co.reshape(-1, 3).astype(np.float64)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    planes = np.asarray(planes, float)
    planes = planes / np.linalg.norm(planes, axis=1, keepdims=True)
    pull = np.maximum(way @ planes.T, 0) / np.asarray(depths, float)
    reach = (pull**crisp).sum(axis=1) ** (-1 / crisp)
    ranked = np.sort(pull, axis=1)
    edge = smoothstep(0.86, 0.985, ranked[:, -2] / ranked[:, -1])
    owner = pull.argmax(axis=1)
    kind = np.asarray(faces if faces is not None else np.ones(len(planes)))[owner]
    at = np.random.default_rng(seed).uniform(-90, 90, 3)
    skin = reach[:, None] * way
    unit = np.median(reach)
    broken = np.where(kind == 1, 1.0, 0.35)
    bump = np.fromiter((noise.fractal(p, 0.75, 2.0, 5) for p in (skin / unit * grain * 0.4 + at).tolist()), float, len(skin))
    big = np.fromiter((noise.noise(p) for p in (skin / unit * 1.3 - at).tolist()), float, len(skin))
    chips = -edge * np.clip(bump + 0.1, 0, 1) * 1.4  # edges are where it has been knocked
    co = skin + way * (unit * (rough * broken * bump + rough * chips + lumpy * big))[:, None]
    mesh.vertices.foreach_set("co", co.astype(np.float32).ravel())
    wear = mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT")
    data = np.stack([kind == 1, kind == 2, edge, np.ones(len(edge))], axis=1).astype(np.float32)
    wear.data.foreach_set("color", data.ravel())
    mesh.shade_smooth()
    mesh.materials.clear()
    mesh.materials.append(material)
    mesh.update()
    return mesh


def spread(rng, n, least=0.55):
    """n random directions, none closer than `least` radians while that is possible."""
    out = []
    while len(out) < n:
        for _ in range(40):
            v = rng.normal(size=3)
            v /= np.linalg.norm(v)
            if all(v @ o < math.cos(least) for o in out):
                break
        out.append(v)
    return np.array(out)


def crushed_stone(name, seed, material, row):
    """Quarry stone from the jaws of a crusher: flat breaks meeting at hard edges, longest on X, thinnest on Z."""
    rng = np.random.default_rng(seed)
    planes = spread(rng, row["breaks"])
    half = np.array([1.0, row["width"], row["thick"]])
    # each break touches an ellipsoid of the stone's proportions, some biting deeper than others
    depths = np.linalg.norm(planes * half, axis=1) * rng.uniform(1 - row["bite"], 1.0, len(planes))
    box = np.concatenate([np.eye(3), -np.eye(3)])
    planes, depths = np.concatenate([planes, box]), np.concatenate([depths, np.tile(half * 1.02, 2)])
    return solid(name, seed, material, planes, depths, None, row["crisp"], row["rough"], row["grain"])


def coat(mesh):
    """Vertices of a mesh as an (n, 3) array."""
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(np.float64)


def mesh_from(name, verts, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    mesh.shade_smooth()
    mesh.materials.append(material)
    return mesh


def stem(name, seed, material, bend=0.12, thin=0.018, sides=7, rings=16):
    """A dead reed or twig one stud long, kinked at its joints, tapering."""
    rng = np.random.default_rng(seed)
    at, way = np.array([-0.5, 0.0, 0.0]), np.array([1.0, 0.0, 0.0])
    verts, faces = [], []
    joints = set(rng.choice(rings, 3, replace=False).tolist())
    for r in range(rings + 1):
        wide = thin * (1 - 0.55 * r / rings) * (1.45 if r in joints else 1.0)
        for s in range(sides):
            a = math.tau * s / sides
            verts.append(tuple(at + np.array([0, math.cos(a), math.sin(a)]) * wide))
        way = way + rng.normal(0, bend * (2.2 if r in joints else 0.6), 3) * (0, 1, 0.25)
        at = at + way / np.linalg.norm(way) / rings
        if r:
            for s in range(sides):
                a, b = (r - 1) * sides + s, (r - 1) * sides + (s + 1) % sides
                faces.append((a, b, b + sides, a + sides))
    return mesh_from(name, verts, faces, material)


def mussel(name, seed, material):
    """Half a river mussel, hollow side down, with its growth rings."""
    rng = np.random.default_rng(seed)
    long, high = rng.uniform(0.50, 0.62), rng.uniform(0.14, 0.2)
    verts, faces, rows, cols = [(0.16, 0, high)], [], 18, 30
    for r in range(1, rows + 1):
        t = r / rows
        for c in range(cols):
            a = math.tau * c / cols
            x = 0.16 * (1 - t) + t * math.cos(a) * 0.5
            y = t * math.sin(a) * long * 0.5 * (1 - 0.28 * math.cos(a))
            ring = 0.006 * math.sin(t * 40 + 0.4 * math.sin(3 * a + seed))
            verts.append((x, y, high * (1 - t**2.2) + ring))
    for c in range(cols):
        faces.append((0, 1 + c, 1 + (c + 1) % cols))
    for r in range(rows - 1):
        for c in range(cols):
            a, b = 1 + r * cols + c, 1 + r * cols + (c + 1) % cols
            faces.append((a, a + cols, b + cols, b))
    return mesh_from(name, verts, faces, material)


def leaf(name, seed, material, wide=0.55, curl=0.35, teeth=0.0, lobes=0, stalk=0.18):
    """A fallen leaf one stud long from tip to base: folded on its midrib, cupped, its edge wavy.
    "Wear" holds (midrib, side vein, edge)."""
    rng = np.random.default_rng(seed)
    rows, cols = 26, 6
    fold, cup, twist, wave = rng.uniform(0.05, 0.5), rng.normal(0, curl), rng.normal(0, curl), rng.uniform(0.01, 0.05)
    bend, phase = rng.normal(0, 0.12), rng.uniform(0, 6, 3)
    verts, faces, wear = [], [], []
    for r in range(rows + 1):
        t = r / rows
        half = 0.5 * wide * math.sin(math.pi * t**0.78) ** 0.85 * (1 + 0.05 * math.sin(9 * t + phase[0]))
        if lobes:
            half *= 0.62 + 0.5 * abs(math.sin(math.pi * lobes * t + 0.4))
        for c in range(-cols, cols + 1):
            u = c / cols
            tooth = 1 + teeth * (((r * 1.0) % 2) - 0.5) * (abs(u) > 0.99)
            y = u * half * tooth
            x = t - 0.5 + abs(u) * half * 0.25
            z = abs(y) * fold + cup * (x * x) + twist * x * y * 2.2 + wave * math.sin(14 * t + phase[1] + 2.5 * np.sign(u)) * abs(u) ** 2
            verts.append((x, y + bend * (x * x), z))
            wear.append((max(0, 1 - abs(u) * cols * 0.9), 0.5 + 0.5 * math.cos((t * 9 - abs(u) * 1.6) * math.tau), abs(u) ** 3, 1))
    n = cols * 2 + 1
    for r in range(rows):
        for c in range(n - 1):
            a = r * n + c
            faces.append((a, a + n, a + n + 1, a + 1))
    if stalk:
        a = len(verts)
        for k in range(5):
            t = k / 4
            for s in (-1, 1):
                verts.append((-0.5 - stalk * t, s * 0.012 * (1 - 0.4 * t) + 0.05 * t * t * np.sign(bend), cup * 0.25 + 0.05 * t))
                wear.append((1, 0, 0, 1))
            if k:
                faces.append((a + k * 2 - 2, a + k * 2 - 1, a + k * 2 + 1, a + k * 2))
    mesh = mesh_from(name, verts, faces, material)
    data = mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT")
    data.data.foreach_set("color", np.array(wear, np.float32).ravel())
    return mesh


def blade(name, seed, material, thin=0.03, bend=0.25, arch=0.10, rings=14):
    """A dead grass blade one stud long: a shallow V, tapering, bowed and now and then snapped over."""
    rng = np.random.default_rng(seed)
    x = y = turn = 0.0
    swing, snap = rng.normal(0, bend), (int(rng.integers(4, rings)) if rng.random() < 0.4 else -1)
    verts, faces, wear = [], [], []
    for r in range(rings + 1):
        t = r / rings
        half = thin * 0.5 * (1 - t**2.2) ** 0.8 * (0.75 + 0.5 * min(t * 4, 1)) + 0.0015
        side = np.array([-math.sin(turn), math.cos(turn)])
        z = arch * math.sin(math.pi * t) + 0.006 * math.sin(9 * t + seed)
        for s, up in ((-1, 0.35), (0, 0.0), (1, 0.35)):
            verts.append((x - 0.5 + side[0] * half * s, y + side[1] * half * s, z + half * up))
            wear.append((float(s == 0), t, 0.5, 1))
        if r:
            for s in range(2):
                a = (r - 1) * 3 + s
                faces.append((a, a + 3, a + 4, a + 1))
        turn += swing / rings + (rng.choice([-1, 1]) * rng.uniform(0.4, 1.3) if r == snap else 0)
        x += math.cos(turn) / rings
        y += math.sin(turn) / rings
    mesh = mesh_from(name, verts, faces, material)
    data = mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT")
    data.data.foreach_set("color", np.array(wear, np.float32).ravel())
    return mesh


def needles(name, seed, material, thin=0.036):
    """A pair of pine needles one stud long, still joined at the sheath."""
    rng = np.random.default_rng(seed)
    verts, faces = [], []
    spread_by, bow = rng.uniform(0.03, 0.30), rng.normal(0, 0.10)
    for arm in (-1, 1):
        start, own = len(verts), bow + rng.normal(0, 0.04)
        for r in range(11):
            t = r / 10
            wide = thin * 0.5 * (1 - 0.75 * t**3) * (1.3 if r == 0 else 1)
            for a in range(4):
                q = math.tau * (a + 0.5) / 4
                verts.append((t - 0.5, arm * (spread_by * t * 0.5 + wide * 0.5) + own * t * t + math.cos(q) * wide, math.sin(q) * wide + 0.03 * math.sin(math.pi * t)))
            if r:
                for a in range(4):
                    p, q = start + (r - 1) * 4 + a, start + (r - 1) * 4 + (a + 1) % 4
                    faces.append((p, q, q + 4, p + 4))
    return mesh_from(name, verts, faces, material)


def bunch(name, seed, blades, count, across=0.8, turn=0.45, tilt=0.10, deep=0.10):
    """`count` blades or needles that fell together, each about a stud long, crossing at up to `turn`
    radians. The third channel of "Wear" is each one's own tone."""
    rng = np.random.default_rng(seed)
    co, loops, starts, wear, base = [], [], [], [], 0
    for k in range(count):
        blade = blades[rng.integers(len(blades))]
        v = coat(blade) * rng.uniform(0.6, 1.15)
        way = rng.normal(0, turn) + math.pi * (rng.random() < 0.5)
        v = v @ np.array(Euler((rng.normal(0, tilt), rng.normal(0, tilt), way)).to_matrix()).T
        co.append(v + [rng.normal(0, across * 0.4), rng.normal(0, across * 0.4), rng.uniform(0, deep)])
        index = np.empty(len(blade.loops), np.int32)
        blade.loops.foreach_get("vertex_index", index)
        first = np.empty(len(blade.polygons), np.int32)
        blade.polygons.foreach_get("loop_start", first)
        starts.append(first + sum(map(len, loops)))
        loops.append(index + base)
        shade = np.zeros((len(v), 4), np.float32)
        if "Wear" in blade.color_attributes:
            blade.color_attributes["Wear"].data.foreach_get("color", shade.ravel())
        shade[:, 2] = rng.random()
        wear.append(shade)
        base += len(v)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(base)
    mesh.vertices.foreach_set("co", np.concatenate(co).astype(np.float32).ravel())
    loops, starts = np.concatenate(loops), np.concatenate(starts)
    mesh.loops.add(len(loops))
    mesh.loops.foreach_set("vertex_index", loops)
    mesh.polygons.add(len(starts))
    mesh.polygons.foreach_set("loop_start", starts)
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    mesh.materials.append(blades[0].materials[0])
    mesh.color_attributes.new("Wear", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate(wear).ravel())
    return mesh


def cone(name, seed, material):
    """An open pine cone one stud long on its side: scales in two crossing spirals round a core."""
    rng = np.random.default_rng(seed)
    verts, faces = [], []
    total = 90
    for k in range(total):
        t = (k + 0.5) / total
        around = k * 2.39996
        radius = 0.34 * math.sin(math.pi * (0.10 + 0.86 * t) ** 0.85) + 0.03
        out, side = np.array([0, math.cos(around), math.sin(around)]), np.array([0, -math.sin(around), math.cos(around)])
        along = np.array([1.0, 0, 0])
        lean = 0.10 + 0.16 * (1 - t) + rng.normal(0, 0.02)
        wide = 0.115 * (0.55 + 0.6 * math.sin(math.pi * t))
        root = along * (t - 0.5) * 0.94 + out * radius * 0.30
        tip = along * ((t - 0.5) * 0.94 + lean) + out * radius
        thick = out * 0.020 - along * 0.030
        a = len(verts)
        for at, w in ((root, 0.35), (root * 0.35 + tip * 0.65, 1.0), (tip, 0.62)):
            for s in (-1, 1):
                verts.append(at + side * wide * w * s)
                verts.append(at + side * wide * w * s - thick)
        for g in (0, 4):
            b = a + g
            faces += [(b, b + 4, b + 6, b + 2), (b + 1, b + 3, b + 7, b + 5), (b, b + 1, b + 5, b + 4), (b + 2, b + 6, b + 7, b + 3)]
        faces.append((a + 8, a + 9, a + 11, a + 10))
    mesh = mesh_from(name, verts, faces, material)
    mesh.shade_flat()
    return mesh


# --- Dropping them ---------------------------------------------------------------------------


class Pile:
    """What lies on the tile so far, as a height field, and everything placed on it."""

    CELLS = 24  # a piece is weighed on a grid this fine

    def __init__(self, bed, size=1024):
        step = SIZE // size
        self.height = bed.reshape(size, step, size, step).max(axis=(1, 3)).copy()
        self.size = size
        self.placed = []

    def drop(self, mesh, co, scale, turns, spots, sink=0.0, give=0.0, **look):
        """Tries every turn at every spot and keeps the lowest rest, as a shaken pile does. `sink` presses
        the piece in by that share of its height; `give` lets it settle by that many studs."""
        best = None
        co = co[:: len(co) // 700 or 1]  # enough points to weigh it by
        for turn in turns:
            matrix = np.array(Euler(turn).to_matrix()) * np.asarray(scale)[None, :]
            v = co @ matrix.T
            low, high = v.min(axis=0), v.max(axis=0)
            cell = max((high - low)[:2].max() / self.CELLS, TILE / self.size)
            at = np.floor((v[:, :2] - low[:2]) / cell).astype(int)
            wide = at.max(axis=0) + 1
            under, over = np.full(wide, 9e9), np.full(wide, -9e9)
            np.minimum.at(under, (at[:, 0], at[:, 1]), v[:, 2])
            np.maximum.at(over, (at[:, 0], at[:, 1]), v[:, 2])
            i, j = np.nonzero(under < 9e8)
            px = low[0] + (i + 0.5) * cell
            py = low[1] + (j + 0.5) * cell
            col = np.floor((spots[:, :1] + px) / TILE * self.size).astype(int) % self.size
            row = np.floor((spots[:, 1:] + py) / TILE * self.size).astype(int) % self.size
            rest = (self.height[row, col] - under[i, j]).max(axis=1)
            k = int(rest.argmin())
            if best is None or rest[k] + high[2] * 0.5 < best[0]:
                best = (rest[k] + high[2] * 0.5, rest[k], spots[k], turn, over, low, high, cell)
        _, z, spot, turn, over, low, high, cell = best
        z -= sink * (high[2] - low[2]) + give
        n = self.size
        x0, x1 = (int(math.floor((spot[0] + e) / TILE * n)) for e in (low[0], high[0]))
        y0, y1 = (int(math.floor((spot[1] + e) / TILE * n)) for e in (low[1], high[1]))
        cols, rows = np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)
        i = np.clip((((cols + 0.5) / n * TILE - spot[0] - low[0]) / cell).astype(int), 0, over.shape[0] - 1)
        j = np.clip((((rows + 0.5) / n * TILE - spot[1] - low[1]) / cell).astype(int), 0, over.shape[1] - 1)
        where = np.ix_(rows % n, cols % n)
        self.height[where] = np.maximum(self.height[where], over[np.ix_(i, j)].T + z)
        reach = float(np.abs(np.stack([low, high])[:, :2]).max())
        self.placed.append(dict(mesh=mesh, at=(spot[0], spot[1], z), turn=tuple(turn), scale=tuple(np.asarray(scale, float)), reach=reach, **look))

    def build(self):
        """Makes the objects, with copies over the seam."""
        scene = bpy.context.scene.collection
        for n, p in enumerate(self.placed):
            reach = p["reach"] + MARGIN
            for dx in (-TILE, 0, TILE):
                for dy in (-TILE, 0, TILE):
                    x, y = p["at"][0] + dx, p["at"][1] + dy
                    if not (-reach < x < TILE + reach and -reach < y < TILE + reach):
                        continue
                    obj = bpy.data.objects.new(f"{p['mesh'].name}_{n}", p["mesh"])
                    obj.location = (x, y, p["at"][2])
                    obj.rotation_euler = p["turn"]
                    obj.scale = p["scale"]
                    obj.color = (*p.get("color", (0.2, 0.2, 0.2)), 1)
                    obj["age"] = float(p.get("age", 0.5))
                    obj["seed"] = float(p.get("seed", n % 977))
                    scene.objects.link(obj)


def lying(rng, tilt, tries=2):
    """Turns for something resting on its broad side, now and then upside down."""
    return [(rng.normal(0, tilt) + math.pi * (rng.random() < 0.5), rng.normal(0, tilt), rng.uniform(0, math.tau)) for _ in range(tries)]


def spots(rng, n, chance=None):
    """n places on the tile, more of them where `chance` (a field, 0..1) is high."""
    if chance is None:
        return rng.uniform(0, TILE, (n, 2))
    out = []
    while len(out) < n:
        at = rng.uniform(0, TILE, (64, 2))
        out.extend(at[rng.random(64) < sample(chance, at[:, 0], at[:, 1])].tolist())
    return np.array(out[:n])


def table(name, rows):
    os.makedirs(TABLES, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(TABLES, f"{name}.csv"), "w", newline="", encoding="utf8") as file:
        out = csv.DictWriter(file, keys)
        out.writeheader()
        out.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in rows)


def pick(rng, colors, spread=0.16):
    return rgb(colors[rng.integers(len(colors))]) * math.exp(rng.normal(0, spread))


def broken_ground(seed, clod, relief):
    """Loose earth: broad rise and fall, clods, crumbs."""
    shape = clouds(3, seed, 3) * relief
    for across, tall in ((34, clod), (90, clod * 0.5), (230, clod * 0.22)):
        edge, who, _, _ = cells(across, seed + across, ((across, 0.12 * TILE / across),))
        size = np.random.default_rng(seed + across + 1).random(across * across)[who]
        shape += np.sqrt(np.clip(edge / (TILE / across) * 2, 0, 1)) * tall * size
    return shape + clouds(160, seed + 7, 3) * 0.004


def granules(across, seed, tall=0.6):
    """Packed grains, `across` to the tile: each a rounded crumb tipped its own way.
    -> their relief in studs, a number 0..1 for each grain's tone, and 0..1 from gap to crown."""
    edge, who, ox, oy = cells(across, seed, ((across * 2, 0.10 * TILE / across),))
    luck = np.random.default_rng(seed + 1).random((across * across, 4))[who]
    wide = TILE / across
    crown = np.sqrt(np.clip(edge / wide * 2.3, 0, 1))
    tip = (ox * (luck[..., 0] - 0.5) + oy * (luck[..., 1] - 0.5)) * 0.9
    return (crown * (0.35 + 0.65 * luck[..., 2]) * wide * tall + tip * crown), luck[..., 3], crown


def strew(pile, rng, n, meshes, size, colors, chance=None, tries=1, tilt=0.12, sink=(0.05, 0.3), flip=True, tone=0.1, flow=None, age=(0.0, 1.0)):
    """Drops n pieces picked from `meshes`, log-uniform in `size`. `flow` (a field of angles) combs long
    ones along it."""
    ready = [(m, coat(m)) for m in meshes]
    for _ in range(n):
        mesh, co = ready[rng.integers(len(ready))]
        s = math.exp(rng.uniform(math.log(size[0]), math.log(size[1])))
        at = spots(rng, tries, chance)
        if flow is not None:
            turns = [(rng.normal(0, tilt), rng.normal(0, tilt), float(sample(flow, at[0, 0], at[0, 1])) + rng.normal(0, 0.45) + math.pi * (rng.random() < 0.5))]
        elif flip:
            turns = lying(rng, tilt, 1)
        else:
            turns = [(rng.normal(0, tilt), rng.normal(0, tilt), rng.uniform(0, math.tau))]
        pile.drop(mesh, co, np.full(3, s), turns, at, sink=rng.uniform(*sink), color=pick(rng, colors, tone), age=rng.uniform(*age))


# --- Materials for the bake ---------------------------------------------------------------------


PASSES = {"color": "COLOR", "normal": "COLOR", "rough": "VALUE", "height": "VALUE", "ao": "VALUE", "cover": "VALUE"}


class Paint:
    """A small wrapper for building node trees: every method returns a socket."""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.tree.nodes.clear()
        out = self.node("ShaderNodeOutputMaterial")
        self.tree.links.new(self.node("ShaderNodeEmission").outputs[0], out.inputs["Surface"])
        self.geometry = self.node("ShaderNodeNewGeometry")
        self.up = self.split(self.geometry.outputs["Normal"])[2]
        ao = self.node("ShaderNodeAmbientOcclusion")
        ao.samples = 3
        ao.inputs["Distance"].default_value = 0.4
        self.ao = ao.outputs["AO"]

    def node(self, kind):
        return self.tree.nodes.new(kind)

    def put(self, socket, value):
        if hasattr(value, "is_linked") or hasattr(value, "links"):
            self.tree.links.new(value, socket)
        elif isinstance(value, (tuple, list, np.ndarray)):
            value = tuple(float(v) for v in value)
            socket.default_value = value if len(value) == len(socket.default_value) else (*value, 1.0)
        else:
            socket.default_value = value

    def split(self, vector):
        node = self.node("ShaderNodeSeparateXYZ")
        self.put(node.inputs[0], vector)
        return node.outputs

    def math(self, op, a, b=0.0, clamp=False):
        node = self.node("ShaderNodeMath")
        node.operation = op
        node.use_clamp = clamp
        self.put(node.inputs[0], a)
        self.put(node.inputs[1], b)
        return node.outputs[0]

    def ramp(self, x, low, high, a=0.0, b=1.0):
        node = self.node("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        for i, v in enumerate((x, low, high, a, b)):
            self.put(node.inputs[i], v)
        return node.outputs[0]

    def mix(self, amount, a, b, how="MIX"):
        node = self.node("ShaderNodeMix")
        node.data_type = "RGBA"
        node.blend_type = how
        colors = [s for s in node.inputs if s.type == "RGBA"]
        self.put(node.inputs[0], amount)
        self.put(colors[0], a)
        self.put(colors[1], b)
        return next(s for s in node.outputs if s.type == "RGBA")

    def scaled(self, color, by):
        node = self.node("ShaderNodeVectorMath")
        node.operation = "SCALE"
        self.put(node.inputs[0], color)
        self.put(node.inputs["Scale"], by)
        return node.outputs[0]

    def attribute(self, name, of="GEOMETRY"):
        node = self.node("ShaderNodeAttribute")
        node.attribute_type = of
        node.attribute_name = name
        return node

    def noise(self, scale, detail=4.0, shift=0.0):
        """Noise that rides on the piece and differs from piece to piece."""
        coords = self.node("ShaderNodeTexCoord")
        move = self.node("ShaderNodeVectorMath")
        self.put(move.inputs[0], coords.outputs["Object"])
        self.put(move.inputs[1], self.scaled((1.0, 1.7, 2.3), self.math("ADD", self.attribute("seed", "OBJECT").outputs["Fac"], shift)))
        node = self.node("ShaderNodeTexNoise")
        self.put(node.inputs["Vector"], move.outputs[0])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        return node.outputs[0]

    def finish(self, color, rough, cover=1.0, pores=None, deep=0.004):
        """`pores`: a 0..1 field of grain too fine for the mesh, `deep` studs from bottom to top."""
        facing = self.geometry.outputs["Normal"]
        if pores is not None:
            bump = self.node("ShaderNodeBump")
            bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.0, deep
            self.put(bump.inputs["Height"], pores)
            facing = bump.outputs[0]
        rise = self.math("ADD", self.split(self.geometry.outputs["Position"])[2], LIFT)
        turned = self.node("ShaderNodeVectorMath")
        turned.operation = "MULTIPLY_ADD"
        self.put(turned.inputs[0], facing)
        turned.inputs[1].default_value = (0.5, 0.5, 0.5)
        turned.inputs[2].default_value = (0.5, 0.5, 0.5)
        for name, value in dict(color=color, normal=turned.outputs[0], rough=rough, height=rise, ao=self.ao, cover=cover).items():
            node = self.node("ShaderNodeOutputAOV")
            node.aov_name = name
            self.put(node.inputs["Color" if PASSES[name] == "COLOR" else "Value"], value)
        return self.material


def bed_paint():
    return Paint("Bed").finish((0.0, 0.0, 0.0), 0.0, 0.0)


# --- The bake --------------------------------------------------------------------------------


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.cycles.pixel_filter_type = "BOX"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Raw"
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "MULTI_LAYER_IMAGE"
    settings.file_format = "OPEN_EXR_MULTILAYER"
    settings.color_depth = "32"
    layer = bpy.context.view_layer
    for name, kind in PASSES.items():
        aov = layer.aovs.add()
        aov.name, aov.type = name, kind
    return scene


def bed_mesh(height, x0, x1, y0, y1, material, step=1):
    """A window of the bed (in pixels, may run past the tile) as a real displaced grid."""
    cols, rows = np.arange(x0, x1 + 1, step), np.arange(y0, y1 + 1, step)
    z = height[np.ix_(rows % SIZE, cols % SIZE)]
    x, y = np.meshgrid((cols + 0.5) * PX, (rows + 0.5) * PX)
    co = np.stack([x, y, z], axis=2).reshape(-1, 3).astype(np.float32)
    h, w = z.shape
    a = (np.arange(h - 1)[:, None] * w + np.arange(w - 1)[None, :]).ravel()
    loops = np.stack([a, a + 1, a + w + 1, a + w], axis=1).ravel().astype(np.int32)
    mesh = bpy.data.meshes.new("Bed")
    mesh.vertices.add(len(co))
    mesh.vertices.foreach_set("co", co.ravel())
    mesh.loops.add(len(loops))
    mesh.loops.foreach_set("vertex_index", loops)
    mesh.polygons.add(len(a))
    mesh.polygons.foreach_set("loop_start", np.arange(0, len(loops), 4, dtype=np.int32))
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    mesh.materials.append(material)
    obj = bpy.data.objects.new("Bed", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def read_layers(path):
    """The passes of a multilayer EXR: each is a part of its own."""
    import OpenImageIO as oiio

    source, out, part = oiio.ImageInput.open(path), {}, 0
    while source.seek_subimage(part, 0):
        spec = source.spec()
        name = spec.channelnames[0].split(".")[-2]
        if name in PASSES:
            data = np.asarray(source.read_image(part, 0, 0, spec.nchannels, "float"))
            data = data.reshape(spec.height, spec.width, spec.nchannels)[::-1]
            out[name] = data[..., :3] if PASSES[name] == "COLOR" else data[..., 0]
        part += 1
    source.close()
    return out


def bake(height, samples=24, step=1, parts=SIZE // 1024):
    """Renders the tile from straight above, a quarter at a time to keep the bed's full detail in memory."""
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Down", bpy.data.cameras.new("Down"))
    side = SIZE // parts
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = TILE / parts
    camera.data.clip_end = 60
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x = scene.render.resolution_y = side
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    material, edge = bed_paint(), int(MARGIN / PX)
    out = {name: np.empty((SIZE, SIZE, 3) if kind == "COLOR" else (SIZE, SIZE), np.float32) for name, kind in PASSES.items()}
    for j in range(parts):
        for i in range(parts):
            bed = bed_mesh(height, i * side - edge, (i + 1) * side + edge, j * side - edge, (j + 1) * side + edge, material, step)
            camera.location = ((i + 0.5) * TILE / parts, (j + 0.5) * TILE / parts, 30)
            scene.render.filepath = os.path.join(bpy.app.tempdir, f"tile_{j}{i}.exr")
            bpy.ops.render.render(write_still=True)
            for name, part in read_layers(scene.render.filepath).items():
                out[name][j * side : (j + 1) * side, i * side : (i + 1) * side] = part
            mesh = bed.data
            bpy.data.objects.remove(bed)
            bpy.data.meshes.remove(mesh)
    out["height"] = out["height"] - LIFT
    n = out["normal"] * 2 - 1
    out["normal"] = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    return out


# --- Maps ------------------------------------------------------------------------------------


def lay_back(normal, limit=68.0):
    """Tilts nothing further than `limit` degrees: a side-on normal goes black in the engine."""
    flat = np.linalg.norm(normal[..., :2], axis=2)
    scale = np.minimum(1, math.sin(math.radians(limit)) / np.maximum(flat, 1e-6))[..., None]
    xy = normal[..., :2] * scale
    return np.concatenate([xy, np.sqrt(np.maximum(1 - (xy**2).sum(axis=2, keepdims=True), 1e-4))], axis=2)


def flatten(normal, amount):
    """Lays the normals toward straight up by `amount` (0..1 field)."""
    n = normal * (1 - amount[..., None]) + np.array([0, 0, 1.0]) * amount[..., None]
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def cap_saturation(srgb, limit):
    top = srgb.max(axis=2, keepdims=True)
    amount = np.where(top > 0, (top - srgb.min(axis=2, keepdims=True)) / np.maximum(top, 1e-6), 0)
    return top - (top - srgb) / np.maximum(amount / limit, 1)


def save(pixels, path):
    """A y-up field, 0..1 as stored, to an 8-bit PNG."""
    pixels = np.asarray(pixels, np.float32)
    if pixels.ndim == 2:
        pixels = np.repeat(pixels[..., None], 3, axis=2)
    h, w, _ = pixels.shape
    image = bpy.data.images.new("Out", w, h, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1)
    image.pixels.foreach_set(rgba.ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
