"""The Suburbs' ground (O1), sculpted from one side of the zone to the other: wheel ruts, crowns, verge banks,
potholes, trodden paths, old vegetable beds, plough furrows, the stream's bed and tussocks as real shape, with each of
the twelve sculpted grounds' own clods and stones standing up out of it.

    python assets/blender/scripts/sculpt_suburbs_ground.py shape           (plain Python: numpy and Pillow, three at once)
    blender -b --factory-startup --python assets/blender/scripts/sculpt_suburbs_ground.py -- stage      (or export)

Every ground is a surface of its own. Where two meet, the one that ends sinks under the other, so the edge between them
follows their clods and nothing fades. The mesh keeps triangles only where the shape needs them (a right-triangle net).
The zone is worked out a square at a time; squares agree on their shared edges before any is cut into triangles, so
tiles meet with no crack. A tile wears its ground's tiling maps, 16 studs a repeat.
In: assets/blender/ground_tables/suburbs_ground.txt.gz, what lies where and how high, from Util/SuburbsPiece
(scripts/studio/export_ground.luau). Out: `shape` keeps the tiles in build/o1/ground_tiles.npz and writes
src/server/Config/SuburbsGround.luau; from those `stage` hands them to Studio in build/o1/SuburbsStage/Ground, and `export`
makes assets/export/Suburbs_Ground/*.fbx and assets/blender/Zone_Suburbs_Ground_*.blend.
"""

import glob
import gzip
import json
import os
import re
import shutil
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

NAMES = ["RuderalMeadow", "DryMeadow", "Trampled", "WetMud", "SiltBank", "Ballast", "Cinder", "CrushedBrick", "ForestLitter", "DirtySand", "OldAsphalt", "ConcreteSlab"]
MAPS = os.path.join(ROOT, "assets", "export", "Zone_Kit", "ground")
OUT = os.path.join(ROOT, "assets", "export", "Suburbs_Ground")
TABLE = os.path.join(ROOT, "assets", "blender", "ground_tables", "suburbs_ground.txt.gz")
CONFIG = os.path.join(ROOT, "src", "server", "Config", "SuburbsGround.luau")
ZONE = open(os.path.join(ROOT, "src", "shared", "Config", "SuburbsZone.luau"), encoding="utf8").read()
TILE = 16.0  # studs a repeat of a ground's maps
LOW, HIGH = (-1200, -1080), (1200, 1000)  # Config/SuburbsZone
BLOCK = 128  # studs a side of one tile, quartered where it would hold too much for a mesh
MOST = 15000  # triangles; a mesh may have 20,000
N, CELL = 1024, 0.5  # one square: 512 studs
SQUARES = [(i, j) for j in range(5) for i in range(5)]
WORK = os.path.join(ROOT, "build", "o1", "ground_work")
BLEND = os.path.join(ROOT, "assets", "blender", "Zone_Suburbs_Ground_%s.blend")
KEPT = os.path.join(ROOT, "build", "o1", "ground_tiles.npz")
EACH = 200  # tiles a file to import
HELD = 800  # tiles a .blend: GitHub takes no file over 100 MB
SINK = 0.9  # how far a ground goes down where another has taken over

smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))  # noqa: E731


# --- What lies where ------------------------------------------------------------------------------------


def samples():
    """(names a spot a stud, 0-11 and 32 more when wet; heights; studs between heights; beds; their pitch; fields)."""
    rows, beds, fields, pitch, head = {}, [], [], 0, None
    for line in gzip.open(TABLE, "rt", encoding="latin1"):
        f = line.rstrip("\n").split("|", 4)
        if f[1] == "HEAD":
            head = [int(v) for v in f[2].split(",")]
        elif f[1] == "BEDS":
            pitch = float(f[2])
        elif f[1] in ("BED", "FIELD"):
            (beds if f[1] == "BED" else fields).append([float(v) for v in f[2].split(",")])
        else:
            rows.setdefault(f[1], {}).setdefault(int(f[2]), []).append((int(f[3]), f[4][: f[4].rindex("|")]))
    x0, z0, x1, z1, step, rise = head
    assert (x0, z0) == LOW and (x1, z1) == HIGH and step == 1, "the table is of another zone"
    whole = lambda kind, z: "".join(t for _, t in sorted(rows[kind][z]))  # noqa: E731
    names = np.empty((z1 - z0 + 1, x1 - x0 + 1), np.uint8)
    for z in range(z0, z1 + 1):
        runs = re.findall(r"([A-Za-z])(\d+)", whole("N", z))
        names[z - z0] = np.repeat([ord(a) - 65 for a, _ in runs], [int(n) for _, n in runs])
    high = np.stack([np.frombuffer(whole("H", z).encode("latin1"), np.uint8).astype(int) for z in range(z0, z1 + 1, rise)])
    high = high.reshape(high.shape[0], -1, 2) - 35
    return names, ((high[..., 0] * 90 + high[..., 1]) / 100 - 20).astype(np.float32), rise, np.array(beds), pitch, np.array(fields)


def paths():
    v = lambda s: np.array([(float(a), float(b)) for a, b in re.findall(r"v\((-?[\d.]+), (-?[\d.]+)\)", s)])  # noqa: E731
    text = ZONE[ZONE.index("SuburbsZone.PATHS") :]
    return [(kind, float(width), v(points)) for kind, width, points in re.findall(r'name = "[^"]+",[^\n]*?\s*kind = "(\w+)",\s*width = ([\d.]+),\s*points = \{(.*?)\}', text, re.S)]


def bilinear(grid, u, v):
    """grid[row v, column u], held at its edges."""
    h, w = grid.shape
    u, v = np.clip(u, 0, w - 1.001), np.clip(v, 0, h - 1.001)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (grid[j, i] * (1 - a) + grid[j, i + 1] * a) * (1 - b) + (grid[j + 1, i] * (1 - a) + grid[j + 1, i + 1] * a) * b


def noise(x, z, size, seed):
    """Smooth, -1 to 1, bumps about `size` studs across."""
    rng = np.random.default_rng(seed)
    table = rng.uniform(-1, 1, (512, 512))
    u, v = x / size + 1000.3, z / size + 1000.7
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    g = lambda p, q: table[(j + q) % 512, (i + p) % 512]  # noqa: E731
    return (g(0, 0) * (1 - a) + g(1, 0) * a) * (1 - b) + (g(0, 1) * (1 - a) + g(1, 1) * a) * b


def lumps(x, z, size, seed, share=1.0):
    """Rounded mounds of uneven size, one to a `size`-stud square, 0 to 1."""
    rng = np.random.default_rng(seed)
    px, pz, tall, wide = (rng.uniform(0, 1, (256, 256)) for _ in range(4))
    tall = np.where(rng.uniform(0, 1, (256, 256)) < share, 0.35 + 0.65 * tall, 0)
    i, j = np.floor(x / size).astype(int), np.floor(z / size).astype(int)
    out = np.zeros_like(x)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            p, q = (i + di) % 256, (j + dj) % 256
            d = np.hypot(x / size - i - di - px[q, p], z / size - j - dj - pz[q, p]) / (0.38 + 0.4 * wide[q, p])
            out = np.maximum(out, tall[q, p] * np.clip(1 - d * d, 0, 1) ** 1.5)
    return out


def along(points, x, z):
    """Signed studs off a path's middle, and how far down it."""
    best, side, far, run = np.full(x.shape, 1e9), np.zeros(x.shape), np.zeros(x.shape), 0.0
    for a, b in zip(points, points[1:]):
        long = np.hypot(*(b - a))
        way = (b - a) / long
        t = np.clip((x - a[0]) * way[0] + (z - a[1]) * way[1], 0, long)
        dx, dz = x - a[0] - way[0] * t, z - a[1] - way[1] * t
        d = np.hypot(dx, dz)
        near = d < best
        best = np.where(near, d, best)
        side = np.where(near, np.sign(dx * way[1] - dz * way[0]), side)
        far = np.where(near, run + t, far)
        run += long
    return best * side, far


def shares(names, X, Z_, spread):
    """How much of each ground there is round a point: {name: 0-1}, blurred over `spread` studs."""
    room = spread + 2
    c0, r0 = max(int(X.min()) - LOW[0] - room, 0), max(int(Z_.min()) - LOW[1] - room, 0)
    crop = names[r0 : int(Z_.max()) - LOW[1] + room + 2, c0 : int(X.max()) - LOW[0] + room + 2]
    out = {}
    for name in np.unique(crop):
        a = (crop == name).astype(np.float32)
        for _ in range(spread):
            for axis in (0, 1):
                p = np.pad(a, [(1, 1) if k == axis else (0, 0) for k in (0, 1)], mode="edge")
                a = (np.take(p, range(0, p.shape[axis] - 2), axis) + 2 * a + np.take(p, range(2, p.shape[axis]), axis)) / 4
        out[int(name)] = bilinear(a, X - LOW[0] - c0, Z_ - LOW[1] - r0).astype(np.float32)
    return out


# --- The sculpt ------------------------------------------------------------------------------------------


def shape(x, z, share, beds=(), pitch=5.2, fields=()):
    """What wheels, feet, water and roots did to the ground: studs above or below its lie."""
    of = lambda *k: sum((share.get(NAMES.index(n) + w, 0) for n in k for w in (0, 32)), np.zeros_like(x))  # noqa: E731
    wet = share.get(NAMES.index("WetMud") + 32, 0) + share.get(NAMES.index("Trampled") + 32, 0) * 0.5
    bare, built = of("Trampled"), of("OldAsphalt", "Ballast", "ConcreteSlab")
    grown = of("RuderalMeadow", "DryMeadow")
    road = np.zeros_like(x)
    bent_x = x + 2.6 * noise(x, z, 6, 41) + 0.9 * noise(x, z, 2.1, 42)  # so that no hollow is a circle
    bent_z = z + 2.6 * noise(x, z, 6, 43) + 0.9 * noise(x, z, 2.1, 44)
    y = 0.22 * noise(x, z, 17, 1) + 0.12 * noise(x, z, 7, 2)
    clump = smooth(-0.35, 0.5, noise(x, z, 23, 3))
    y += grown * (0.34 * clump * lumps(x, z, 3.1, 4, 0.6) + 0.16 * lumps(x, z, 1.5, 5, 0.5) + 0.42 * lumps(x, z, 13, 6, 0.3))
    y -= 0.12 * bare
    lanes = [(p, w) for kind, w, p in paths() if kind == "Lane"] + [(np.array([(168.0, -182.0), (470.0, -182.0)]), 18.0)]
    for points, width in lanes:
        off, far = along(points, x, z)
        near = np.abs(off) < 16
        if not near.any():
            continue
        o, f = off[near], far[near]
        here = 1 - built[near]
        weave = 0.5 * noise(f, 0 * f, 21, 7) + 0.2 * noise(f, 0 * f, 6, 8)
        deep = 0.62 + 0.38 * noise(f, 0 * f + np.sign(o) * 40, 15, 9)
        rut = np.abs(np.abs(o + weave) - 3.2)
        dy = -0.62 * deep * np.exp(-((rut / 0.72) ** 4))  # a flat floor, steep sides
        dy += 0.24 * deep * np.exp(-(((rut - 1.35) / 0.5) ** 2)) * (0.6 + 0.4 * noise(f, o, 2.2, 10))  # squeezed up beside it
        old = np.abs(o + weave * 2 + 1.1)
        dy -= 0.20 * smooth(-0.1, 0.5, noise(f, 0 * f, 34, 11)) * np.exp(-(((np.abs(old) - 3.0) / 0.5) ** 2))  # someone's narrower axle
        dy += 0.16 * np.exp(-((o / 1.7) ** 2))
        edge = width / 2 - 2.6 + 0.8 * noise(f, np.sign(o) * 60, 9, 12)
        bank = 1 - bare[near] * smooth(edge[...] * 0 + 7.5, edge * 0 + 9.5, np.abs(o))  # a gateway cuts through it
        dy += bank * (0.40 * np.exp(-(((np.abs(o) - edge) / 1.0) ** 2)) * (0.65 + 0.35 * noise(f, o, 4, 13)) - 0.34 * np.exp(-(((np.abs(o) - edge - 2.5) / 1.15) ** 2)))
        y[near] += dy * here
    for kind, width, points in paths():
        if kind == "Path":
            off, far = along(points, x, z)
            y -= 0.24 * np.exp(-((off / 1.5) ** 2)) * (1 - built)
            y += 0.10 * np.exp(-(((np.abs(off) - 2.6) / 0.6) ** 2)) * (1 - built)
    for kind, width, points in paths():
        if kind == "Asphalt":  # crowned to shed water, patched, sunk along the wheels, broken at the edges
            off, far = along(points, x, z)
            on = np.exp(-((off / (width / 2 + 1)) ** 8))
            road += on * (0.30 * (1 - (off / (width / 2 + 1)) ** 2) - 0.10 * np.exp(-(((np.abs(off) - 4.4) / 1.3) ** 2)))
            road -= on * 0.40 * smooth(0.40, 0.75, lumps(bent_x, bent_z, 11, 21, 0.35))
            road += on * 0.09 * (noise(far, off, 13, 22) > 0.45)
        elif kind == "Rail" and np.ptp(points[:, 1]) > 1:  # the spur's own bed of stones
            off, far = along(points, x, z)
            road += 0.75 * smooth(6.4, 3.6, np.abs(off)) * of("Ballast")
    for bx, bz, wx, wz, wide, long in beds:
        dx, dz = x - bx, z - bz
        near = np.hypot(dx, dz) < (wide + long) / 2 + 4
        if not near.any():
            continue
        a, c = (dx * wx + dz * wz)[near], (dx * wz - dz * wx)[near]
        inside = smooth(long / 2 + 0.8, long / 2 - 1.2, np.abs(a)) * smooth(wide / 2 + 0.5, wide / 2 - 0.5, np.abs(c))
        strip = np.abs((c / pitch) % 1 - 0.5) * pitch
        slump = 0.7 + 0.3 * noise(a, np.floor(c / pitch) * 30, 6, 23)
        y[near] += inside * slump * (0.78 * smooth(2.1, 1.2, strip) - 0.26 * smooth(1.9, 2.5, strip))
        y[near] += inside * 0.14 * lumps(a, c, 1.1, 24, 0.7) * smooth(2.1, 1.2, strip)  # clods dug and never raked
    for x0, z0, x1, z1, wx, wz in fields:
        inside = smooth(0, 14, x - x0) * smooth(0, 14, x1 - x) * smooth(0, 14, z - z0) * smooth(0, 14, z1 - z)
        if inside.any():
            across = x * wz - z * wx + 0.9 * noise(x, z, 60, 25)
            y += inside * grown * 0.42 * np.cos(across * 2 * np.pi / 4.6) * (0.75 + 0.25 * noise(x, z, 19, 26))
    silt = of("SiltBank")
    y -= 1.5 * share.get(NAMES.index("SiltBank") + 32, 0)  # the stream has cut its own channel
    y += silt * 0.16 * noise(x, z, 5.5, 27) + of("ForestLitter") * 0.20 * lumps(x, z, 2.6, 28, 0.35)
    y += of("CrushedBrick") * 0.55 * lumps(x, z, 6.5, 29, 0.4)
    hole = lumps(bent_x, bent_z, 15, 14, 0.5) * np.clip(of("Trampled", "Cinder", "WetMud"), 0, 1)
    y -= 0.5 * smooth(0.25, 0.6, hole)
    y += of("CrushedBrick") * 0.12 - of("Cinder") * 0.05
    y = y * (1 - np.clip(wet, 0, 1) * 0.8) - 0.30 * np.clip(wet, 0, 1)  # water levels what it lies on
    return y * (1 - np.clip(built, 0, 1)) - 0.06 * np.clip(built, 0, 1) + road


def read(name, kind):
    from PIL import Image

    p = np.asarray(Image.open(os.path.join(MAPS, f"Ground_{name}_{kind}.png")).convert("RGB"), np.float32) / 255
    return p  # top row first


RELIEF = {}


def relief(index):
    """A ground's own sculpt as studs over its mean, at the net's step; its map only keeps 0-1, its normals the scale."""
    if index in RELIEF:
        return RELIEF[index]
    name = NAMES[index % 32] + ("_Wet" if index >= 32 else "")
    high, normal = read(name, "Height")[..., 0], read(NAMES[index % 32], "Normal")[..., :3] * 2 - 1
    px = TILE / high.shape[1]
    k = 8
    small = lambda a: a.reshape(a.shape[0] // k, k, a.shape[1] // k, k).mean(axis=(1, 3))  # noqa: E731
    slope = small(-normal[..., 0] / np.maximum(normal[..., 2], 0.2))
    rise = (np.roll(small(high), -1, 1) - np.roll(small(high), 1, 1)) / (2 * px * k)
    tall = 1.35 * float(np.clip((slope * rise).sum() / (rise * rise).sum(), 0.2, 0.6))  # a matted meadow hides its own slopes
    n = int(TILE / CELL)
    q = high.shape[0] // n
    a = high.reshape(n, q, n, q)
    a = 0.5 * a.mean(axis=(1, 3)) + 0.5 * a.max(axis=(1, 3))  # keep the tops: a mean buries every stone
    RELIEF[index] = (a - a.mean()) * tall
    return RELIEF[index]


# --- The net -----------------------------------------------------------------------------------------------


def faults(y, tol, err=None):
    """How far each halving point is from holding: over 1 where triangles must be halved there. A point's fault is at
    least its children's. Given `err` from before, only carries raised points up."""
    n = y.shape[0] - 1
    fresh = err is None
    err = np.zeros(y.shape, np.float32) if fresh else err
    s = 2
    while s <= n:
        h = s // 2
        for r, c, a, b in ((slice(0, None, s), slice(h, None, s), (0, -h), (0, h)), (slice(h, None, s), slice(0, None, s), (-h, 0), (h, 0))):
            R, C = np.meshgrid(np.arange(n + 1)[r], np.arange(n + 1)[c], indexing="ij")
            e = np.abs(y[R, C] - (y[R + a[0], C + a[1]] + y[R + b[0], C + b[1]]) / 2) / tol[R, C] if fresh else err[R, C]
            q = h // 2
            if q:
                for dr, dc in ((-q, -q), (-q, q), (q, -q), (q, q)):
                    rr, cc = R + dr, C + dc
                    ok = (rr >= 0) & (cc >= 0) & (rr <= n) & (cc <= n)
                    e = np.maximum(e, np.where(ok, err[np.clip(rr, 0, n), np.clip(cc, 0, n)], 0))
            err[R, C] = e
        R, C = np.meshgrid(np.arange(h, n, s), np.arange(h, n, s), indexing="ij")
        if fresh:
            plus = ((R // s + C // s) % 2) == 0
            e = np.abs(y[R, C] - np.where(plus, y[R - h, C - h] + y[R + h, C + h], y[R - h, C + h] + y[R + h, C - h]) / 2) / tol[R, C]
        else:
            e = err[R, C]
        for dr, dc in ((-h, 0), (h, 0), (0, -h), (0, h)):
            e = np.maximum(e, err[R + dr, C + dc])
        err[R, C] = e
        s *= 2
    return err


def net(err):
    """Corner indices (row, column) of the triangles: right triangles halved until nothing is at fault."""
    n = err.shape[0] - 1
    left = np.array([[[0, 0], [n, n], [n, 0]], [[n, n], [0, 0], [0, n]]])
    done = []
    while len(left):
        a, b, c = left[:, 0], left[:, 1], left[:, 2]
        long = np.abs(a - b).max(axis=1)
        m = (a + b) // 2
        cut = (long > 1) & (np.where(long > 1, err[m[:, 0], m[:, 1]], 0) > 1)
        done.append(left[~cut])
        a, b, c, m = a[cut], b[cut], c[cut], m[cut]
        left = np.concatenate([np.stack([c, a, m], 1), np.stack([b, c, m], 1)])
    return np.concatenate(done)


def grow(mask, times):
    for _ in range(times):
        for axis in (0, 1):
            p = np.pad(mask, [(1, 1) if k == axis else (0, 0) for k in (0, 1)])
            mask = mask | np.take(p, range(0, mask.shape[axis]), axis) | np.take(p, range(2, mask.shape[axis] + 2), axis)
    return mask


def kept(square, name=""):
    return os.path.join(WORK, f"{square[0]}_{square[1]}{name}.npy")


def sculpt(square):
    """One square's grounds, each a height a spot with its faults, left in WORK for its neighbours to compare."""
    names, high, rise, beds, pitch, fields = samples()
    rows, cols = np.mgrid[-1 : N + 2, -1 : N + 2]  # one spot over, so slopes match across edges
    at = (LOW[0] + square[0] * N * CELL, LOW[1] + square[1] * N * CELL)
    X, Z_ = (at[0] + cols * CELL).astype(np.float64), (at[1] + rows * CELL).astype(np.float64)
    lie = bilinear(high, (X - LOW[0]) / rise, (Z_ - LOW[1]) / rise)
    share = shares(names, X, Z_, 5)
    where = (X >= LOW[0]) & (X <= HIGH[0]) & (Z_ >= LOW[1]) & (Z_ <= HIGH[1])
    pit = (lie < -5) & (X > 170) & (X < 810) & (Z_ > -310) & (Z_ < 148)  # dug out under a garage's inspection pit
    where &= ~grow(pit, 1)
    walked = np.full(X.shape, 1e9)
    for kind, _, points in paths() + [("Lane", 0, np.array([(168.0, -182.0), (480.0, -182.0)]))]:
        if kind != "Rail":
            walked = np.minimum(walked, np.abs(along(points, X, Z_)[0]))
    for bx, bz, _, _, wide, long in beds:
        walked = np.minimum(walked, np.maximum(np.hypot(X - bx, Z_ - bz) - (wide + long) / 4, 0))
    grown = sum(share.get(k, 0) for k in (0, 1))
    tolerance = 0.075 + 0.06 * np.clip(grown, 0, 1) + 0.07 * smooth(9, 24, walked) + 0.06 * smooth(24, 70, walked) + 0.05 * smooth(70, 130, walked)
    for x0, z0, x1, z1, _, _ in fields:  # furrows are lost to a coarse net
        tolerance = np.where((X > x0) & (X < x1) & (Z_ > z0) & (Z_ < z1), np.minimum(tolerance, 0.13), tolerance)
    ground = lie + shape(X, Z_, share, beds, pitch, fields)
    top, made = np.full(X.shape, -1e9), {}
    for name, mine in share.items():
        if not ((mine > 0.004) & where).any():
            continue
        over = np.max([s for k, s in share.items() if k != name] or [np.zeros_like(mine)], axis=0)
        # the edge breaks up into crumbs, tufts and islands, less so well inside either ground
        torn = 0.62 * noise(X, Z_, 2.7, 31 + name) + 0.55 * noise(X, Z_, 1.15, 71 + name) + 0.3 * noise(X, Z_, 6.5, 111 + name)
        lead = mine - over + torn * np.clip(4 * mine * (1 - mine) + 0.15 * (mine > 0.004), 0, 1)
        r = relief(name)
        y = ground + np.clip(lead * SINK, -SINK, 0)
        y = y + r[np.round(Z_ / CELL).astype(int) % r.shape[0], np.round(X / CELL).astype(int) % r.shape[1]]
        made[name] = y.astype(np.float32)
        top = np.maximum(top, made[name])
    gz, gx = np.gradient(ground, CELL)
    inner = (slice(1, -1), slice(1, -1))
    np.save(kept(square, "_slope"), np.stack([gx[inner], gz[inner]]).astype(np.float32))
    for name, y in made.items():
        seen = (y > top - 0.01) & where
        if not seen[inner].any():
            continue
        near = grow(seen, 1)
        np.save(kept(square, f"_{name}_y"), y[inner])
        np.save(kept(square, f"_{name}_near"), near[inner])
        np.save(kept(square, f"_{name}_err"), faults(y[inner], np.where(near, tolerance, 0.3)[inner]))
    return square


EDGES = {(1, 0): (np.s_[:, -1], np.s_[:, 0]), (0, 1): (np.s_[-1, :], np.s_[0, :])}


def agree(square):
    """Raises this square's faults to its neighbours' along the edges they share. True if anything changed."""
    changed = False
    for name in range(64):
        path = kept(square, f"_{name}_err")
        if not os.path.exists(path):
            continue
        err = np.load(path)
        before = err.copy()
        for (dx, dz), (mine, theirs) in EDGES.items():
            for way in (1, -1):
                other = edges(kept((square[0] + dx * way, square[1] + dz * way), f"_{name}_edge"))
                if other is not None:
                    side = mine if way == 1 else theirs
                    err[side] = np.maximum(err[side], other[(dx, dz, -way)])
        for r in (0, N):  # corners are shared by four
            for c in (0, N):
                err[r, c] = 0
        if (err > before).any():
            err = faults(err, None, err)
            np.save(path, err)
            changed = True
    return changed


def edges(path):
    if not os.path.exists(path):
        return None
    a = np.load(path)
    return {(1, 0, -1): a[0], (1, 0, 1): a[1], (0, 1, -1): a[2], (0, 1, 1): a[3]}


def edge(square):
    """Leaves a copy of each ground's four edges: first column, last column, first row, last row."""
    for name in range(64):
        if os.path.exists(kept(square, f"_{name}_err")):
            err = np.load(kept(square, f"_{name}_err"), mmap_mode="r")
            np.save(kept(square, f"_{name}_edge"), np.stack([err[:, 0], err[:, -1], err[0], err[-1]]))


def tiles(square):
    """A square cut into triangles: [(name, tile's row, column, quarter, corner points, normals, triangles)]."""
    gx, gz = np.load(kept(square, "_slope"))
    at = (LOW[0] + square[0] * N * CELL, LOW[1] + square[1] * N * CELL)
    out = []
    for name in range(64):
        if not os.path.exists(kept(square, f"_{name}_err")):
            continue
        y, near = np.load(kept(square, f"_{name}_y")), np.load(kept(square, f"_{name}_near"))
        tri = net(np.load(kept(square, f"_{name}_err")))
        total = np.pad(near.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        lo, hi = tri.min(axis=1), tri.max(axis=1) + 1
        tri = tri[total[hi[:, 0], hi[:, 1]] - total[lo[:, 0], hi[:, 1]] - total[hi[:, 0], lo[:, 1]] + total[lo[:, 0], lo[:, 1]] > 0]
        mid = tri.mean(axis=1) * CELL
        key = (mid // BLOCK).astype(int)
        for row, col in np.unique(key, axis=0):
            mine = (key == (row, col)).all(axis=1)
            quarter = ((mid[mine] % BLOCK) // (BLOCK / 2)).astype(int) @ (2, 1) if mine.sum() > MOST else np.zeros(mine.sum(), int)
            for q in np.unique(quarter):
                t = tri[mine][quarter == q]
                used, index = np.unique(t.reshape(-1, 2), axis=0, return_inverse=True)
                r, c = used.T
                points = np.stack([at[0] + c * CELL, y[r, c], at[1] + r * CELL], 1)
                normal = np.stack([-gx[r, c], np.ones(len(r)), -gz[r, c]], 1)
                normal /= np.linalg.norm(normal, axis=1, keepdims=True)
                index = index.reshape(-1, 3)
                a, b, d = points[index[:, 0]], points[index[:, 1]], points[index[:, 2]]
                down = np.cross(b - a, d - a)[:, 1] < 0
                index[down] = index[down][:, ::-1]
                each = int(N * CELL // BLOCK)
                out.append((name, square[1] * each + row, square[0] * each + col, int(q), points, normal, index))
    return out


def everything(pool):
    clock = time.time()
    say = lambda what: print(f"[ground] {time.time() - clock:.0f} s: {what}", flush=True)  # noqa: E731
    shutil.rmtree(WORK, ignore_errors=True)  # only what this script made
    os.makedirs(WORK)
    for square in pool.imap_unordered(sculpt, SQUARES):
        say(f"sculpted {square}")
    for turn in range(12):
        pool.map(edge, SQUARES)
        moved = sum(pool.map(agree, SQUARES))
        say(f"{moved} squares still moving at their edges")
        if not moved:
            break
    assert not moved, "the squares never agreed on their edges"
    out = [t for part in pool.imap(tiles, SQUARES) for t in part]
    say("cut into triangles")
    shutil.rmtree(WORK)
    return out


# --- Out -------------------------------------------------------------------------------------------------------


def called(tile):
    index, row, col, quarter = tile[:4]
    return f"Ground_{row:02d}{col:02d}{'abcd'[quarter]}_{NAMES[index % 32]}{'_Wet' if index >= 32 else ''}"


def boxed(tile):
    points = tile[4]
    low, high = points.min(axis=0), points.max(axis=0)
    return (low + high) / 2, high - low


def uvs(points):
    uv = points[:, [0, 2]] / TILE
    return uv - np.floor(uv.min(axis=0))


def objects(tiles):
    """Each tile round its own middle, so it can stand where Config/SuburbsGround says."""
    import bpy

    made = []
    for tile in tiles:
        points, normal, index = tile[4:]
        middle, _ = boxed(tile)
        p, n = points - middle, normal
        mesh = bpy.data.meshes.new(called(tile))
        mesh.from_pydata(np.stack([-p[:, 0], p[:, 2], p[:, 1]], 1).tolist(), [], index.tolist())
        uv = uvs(points)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.stack([uv[:, 0], -uv[:, 1]], 1)[index.ravel()].astype(np.float32).ravel())
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(np.stack([-n[:, 0], n[:, 2], n[:, 1]], 1).tolist())
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        made.append(obj)
    return made


def packed(tile):
    points, normal, index = tile[4:]
    flat = lambda a, d: np.round(np.asarray(a, float).ravel(), d).tolist()  # noqa: E731
    middle, _ = boxed(tile)
    return json.dumps({"v": flat(points - middle, 3), "uv": flat(uvs(points), 4), "n": flat(normal, 3), "t": index.ravel().tolist()}, separators=(",", ":")).encode()


MODULE = """--!strict
-- The Suburbs' sculpted ground (O1): each tile's ground, middle and size in the world, in studs.
-- Written by assets/blender/scripts/sculpt_suburbs_ground.py; change that script, not this file.

export type Tile = { ground: string, wet: boolean, middle: Vector3, size: Vector3, triangles: number }

local GROUNDS = { %s }
-- One tile a line: row, column and quarter; its ground, w when wet; middle; size; triangles. Kept as text because a
-- table of this many is longer than one script may be.
local ROWS = [[
%s
]]

local SuburbsGround = {}

local tiles: { [string]: Tile } = {}
for row in string.gmatch(ROWS, "[^\\n]+") do
	local v = string.split(row, " ")
	local n = {}
	for i = 3, #v do
		n[i] = assert(tonumber(v[i]), row)
	end
	local code, wet = string.match(v[2], "^(%%d+)(w?)$")
	local ground = GROUNDS[assert(tonumber(code), row)]
	tiles[`Ground_{v[1]}_{ground}{if wet == "w" then "_Wet" else ""}`] = table.freeze({
		ground = ground,
		wet = wet == "w",
		middle = Vector3.new(n[3], n[4], n[5]),
		size = Vector3.new(n[6], n[7], n[8]),
		triangles = n[9],
	})
end
SuburbsGround.TILES = table.freeze(tiles)

return table.freeze(SuburbsGround)
"""


def table(tiles):
    """Config/SuburbsGround: where each tile stands."""
    rows = []
    for tile in tiles:
        middle, size = boxed(tile)
        spot = called(tile).split("_")[1]
        numbers = " ".join(f"{v:.4f}".rstrip("0").rstrip(".") for v in (*middle, *size))
        rows.append(f"{spot} {tile[0] % 32 + 1}{'w' if tile[0] >= 32 else ''} {numbers} {len(tile[6])}")
    text = MODULE % (", ".join(f'"{n}"' for n in NAMES), "\n".join(sorted(rows)))
    assert len(text) < 200000, "one script may hold 200,000 characters"
    with open(CONFIG, "w", encoding="utf8", newline="\n") as file:
        file.write(text)


def pack(tile):
    """As stage_zone_kit.pack, without Blender: zstd, then base64, in pieces small enough for a StringValue."""
    import base64

    import zstandard

    folder = os.path.join(ROOT, "build", "o1", "SuburbsStage", "Ground", called(tile))
    text = base64.b64encode(zstandard.ZstdCompressor(level=12).compress(packed(tile))).decode()
    os.makedirs(folder)
    for i in range(0, len(text), 180000):
        with open(os.path.join(folder, f"{i // 180000:03d}.txt"), "w") as file:
            file.write(text[i : i + 180000])


def shape_all():
    with Pool(3) as pool:  # each holds about 1 GB
        made = everything(pool)
        names = [called(t) for t in made]
        assert len(set(names)) == len(names), "two tiles of one name"
        count, most = sum(len(t[6]) for t in made), max(len(t[6]) for t in made)
        print(f"[ground] {len(made)} tiles, {count:,} triangles, the largest {most:,}", flush=True)
        assert most < 19000, "a tile is over what one mesh may hold"
        table(made)
    ends = np.cumsum([[len(t[4]), len(t[6])] for t in made], axis=0)
    np.savez(KEPT, heads=np.array([t[:4] for t in made]), ends=ends, points=np.concatenate([t[4] for t in made]), normals=np.concatenate([t[5] for t in made]).astype(np.float32), index=np.concatenate([t[6] for t in made]).astype(np.int32))


def keep():
    kept_ = np.load(KEPT)
    heads, ends, points, normals, index = (kept_[k] for k in ("heads", "ends", "points", "normals", "index"))
    made, p, t = [], 0, 0
    for head, (a, b) in zip(heads, ends):
        made.append((*(int(v) for v in head), points[p:a], normals[p:a], index[t:b]))
        p, t = a, b
    return made


def stage():
    for sub in ("Ground", "Land"):  # only what this script made; Land was a stand-in for the ground further off
        shutil.rmtree(os.path.join(ROOT, "build", "o1", "SuburbsStage", sub), ignore_errors=True)
    for tile in keep():
        pack(tile)


def export():
    import bpy

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    tiles_ = keep()
    for part in range(0, len(tiles_), EACH):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for obj in objects(tiles_[part : part + EACH]):
            obj.select_set(True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, f"Suburbs_Ground_{part // EACH + 1:02d}.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", path_mode="STRIP")
    for old in glob.glob(BLEND % "*"):
        os.remove(old)
    for part in range(0, len(tiles_), HELD):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        objects(tiles_[part : part + HELD])
        bpy.ops.wm.save_as_mainfile(filepath=BLEND % f"{part // HELD + 1:02d}", compress=True)


if __name__ == "__main__":
    {"shape": shape_all, "table": lambda: table(keep()), "stage": stage, "export": export}[sys.argv[-1]]()
