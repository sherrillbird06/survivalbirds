"""CL1: the telogreika (quilted work jacket) as sculpted 3D meshes, one per R15 body part.

    blender -b --factory-startup -P assets/clothing/telogreika.py -- <repo> <work dir> <Piece> [size]

Pieces: UpperTorso, LowerTorso, RightUpperArm, RightLowerArm. One piece per run, because the dense
meshes and the cloth solve are heavy. Each run writes <work dir>/<Piece>.blend (the game mesh, its
UVs) and <Piece>_{color,normal,rough,metal}.png.

How a piece is made
  1. A lattice on a rounded box round the body part, its columns laid out as quilting channels.
  2. The big folds, pushed into that shape.
  3. Blender's cloth solver: stitch lines pinned, the cloth between them given spare length and
     puffed by pressure, so it bulges and puckers the way wadding under cotton does.
  4. The sewn-on parts (collar, placket, pocket, cuff, patch, buttons, stitches) laid on that surface.
  5. The game mesh is the same lattice with most lines left out, so ridges are real geometry and the
     bake has nothing to miss. Cycles bakes dense onto game mesh.

Space: studs, the body part's centre at the origin, +Z up, -Y the front, -X the character's right
(as assets/clothing/bake_clothing.py). Cloth is painted pale; the colour map's alpha says how much of
the garment's colour a texel takes (SurfaceAppearance.AlphaMode TintMask), so buttons, wadding and
patches keep their own.
"""

import hashlib
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT, WORK, PIECE = ARGS[0], ARGS[1], ARGS[2]
SIZE = int(ARGS[3]) if len(ARGS) > 3 else 1024

CELL = 0.0127  # dense lattice, studs
CHANNEL = 0.14  # SHEET: TELOGREIKA, stitch line to stitch line
PER = 11  # dense columns across a channel
SOLVE = 10.0  # the solver works on the piece this many times bigger

CLOTH = np.array([0.76, 0.745, 0.71])  # pale: SurfaceAppearance.Color gives the garment its colour
WAD = np.array([0.44, 0.42, 0.37])
PATCH = np.array([0.030, 0.029, 0.027])
STEEL = np.array([0.21, 0.205, 0.20])
THREAD = np.array([0.56, 0.54, 0.49])


def log(*a):
    print("[cl1]", PIECE, *a, flush=True)


# --- numbers ------------------------------------------------------------------------------------


def smooth(lo, hi, x):
    t = np.clip((np.asarray(x, float) - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def bell(x, centre, width):
    return np.exp(-(((np.asarray(x, float) - centre) / width) ** 2))


def fbm(points, freq, octaves=3, seed=0.0):
    p = np.asarray(points, float) * freq + np.array([seed * 7.31, seed * 3.17, seed * 1.93])
    return np.fromiter((noise.fractal(q, 0.8, 2.0, octaves) for q in p.tolist()), float, len(p))


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


# --- the lattice --------------------------------------------------------------------------------


def channels(half, count, seed):
    """Dense coordinates across a face and which of them are stitch lines. Hand-guided quilting:
    the channels differ by up to about a sixth."""
    rng = np.random.default_rng(seed)
    w = 1 + rng.uniform(-0.16, 0.16, count)
    edges = np.concatenate([[0], np.cumsum(w)])
    edges = -half + 2 * half * edges / edges[-1]
    out = [edges[0]]
    for a, b in zip(edges, edges[1:]):
        out += [a + (b - a) * i / PER for i in range(1, PER + 1)]
    return np.array(out), np.arange(count + 1) * PER


class Lattice:
    """The skin of a box, as a grid: faces F B L R (sides), T (top), D (bottom, optional)."""

    def __init__(self, half, nx, ny, top, bottom, closed, seed):
        self.half = half
        self.xs, self.sx = channels(half[0], nx, seed)
        self.ys, self.sy = channels(half[1], ny, seed + 1)
        rows = max(8, round((top - bottom) / CELL))
        self.zs = np.linspace(bottom, top, rows + 1)
        self.closed = closed
        n = (len(self.xs), len(self.ys), len(self.zs))
        self.n = n
        skin = np.zeros(n, bool)
        skin[0], skin[-1], skin[:, 0], skin[:, -1], skin[:, :, -1] = True, True, True, True, True
        if closed:
            skin[:, :, 0] = True
        self.id = np.full(n, -1, np.int64)
        self.id[skin] = np.arange(skin.sum())
        self.ijk = np.argwhere(skin)
        self.box = np.stack([self.xs[self.ijk[:, 0]], self.ys[self.ijk[:, 1]], self.zs[self.ijk[:, 2]]], 1)
        # the ring at the bottom, in order, for a rolled hem
        i = np.arange(n[0])
        j = np.arange(n[1])
        self.ring = np.concatenate([
            np.stack([i, np.zeros_like(i)], 1)[:-1], np.stack([np.full_like(j, n[0] - 1), j], 1)[:-1],
            np.stack([i[::-1], np.full_like(i, n[1] - 1)], 1)[:-1], np.stack([np.zeros_like(j), j[::-1]], 1)[:-1]])

    def face_grid(self, face, I, J, K):
        """The vertex ids of one side as a 2-D array [column][row], seen from outside with rows going up."""
        n = self.n
        if face == "F":
            return self.id[np.ix_(I, [0], K)][:, 0, :]
        if face == "B":
            return self.id[np.ix_(I[::-1], [n[1] - 1], K)][:, 0, :]
        if face == "R":  # +X, the character's left
            return self.id[np.ix_([n[0] - 1], J, K)][0]
        if face == "L":
            return self.id[np.ix_([0], J[::-1], K)][0]
        if face == "T":
            return self.id[np.ix_(I, J, [n[2] - 1])][:, :, 0]
        return self.id[np.ix_(I, J[::-1], [0])][:, :, 0]

    def faces(self):
        return "FBLRT" + ("D" if self.closed else "")

    def seams(self):
        """Stitch lines: every channel edge, down the sides and on over the top."""
        i, j, k = self.ijk.T
        n = self.n
        side_x = (j == 0) | (j == n[1] - 1)
        side_y = (i == 0) | (i == n[0] - 1)
        roof = k == n[2] - 1
        # the top's own lines stop short of its rim: a stitched rim reads as the lid of a box
        along, last = (i, n[0] - 1) if self.top_x else (j, n[1] - 1)
        over = (along % PER == 0) & (along > 0) & (along < last)
        return (side_x & (i % PER == 0)) | (side_y & (j % PER == 0) & ~roof) | (roof & over)

    top_x = True  # the top's channels carry on from the front (a chest) or from the sides (a sleeve)


def quads(grid):
    a, b, c, d = grid[:-1, :-1], grid[1:, :-1], grid[1:, 1:], grid[:-1, 1:]
    return np.stack([a, b, c, d], -1).reshape(-1, 4)


def round_box(p, half, z_lo, z_hi, r_side, r_top, r_bottom):
    """Box points to a box with rounded corners; returns points and outward normals. half: (n, 2)."""
    q = p.copy()
    q[:, 0] = np.clip(p[:, 0], -(half[:, 0] - r_side), half[:, 0] - r_side)
    q[:, 1] = np.clip(p[:, 1], -(half[:, 1] - r_side), half[:, 1] - r_side)
    side = p[:, :2] - q[:, :2]
    length = np.linalg.norm(side, axis=1)
    flat = side / np.maximum(length, 1e-9)[:, None]
    # where the point sits between the side (1) and the cap (0)
    up = np.clip((p[:, 2] - (z_hi - r_top)) / r_top, 0, 1)
    down = np.clip(((z_lo + r_bottom) - p[:, 2]) / r_bottom, 0, 1) if r_bottom else np.zeros(len(p))
    reach = np.maximum(length, 1e-9) / r_side
    out = np.zeros_like(p)
    normal = np.zeros_like(p)
    for vert, r, sign, z_edge in ((up, r_top, 1, z_hi - r_top), (down, max(r_bottom, 1e-6), -1, z_lo + r_bottom)):
        use = vert > 0 if sign > 0 else (vert > 0) & (up <= 0)
        if not use.any():
            continue
        cap = np.clip(reach[use], 0, 1)
        v = vert[use]
        big = np.maximum(np.maximum(cap, v), 1e-9)
        l = np.sqrt(cap * cap + v * v)
        c, s = cap / l, v / l
        k = big  # 1 on the skin
        out[use, :2] = q[use, :2] + flat[use] * (r_side * c * k)[:, None]
        out[use, 2] = z_edge + sign * r * s * k
        normal[use, :2] = flat[use] * c[:, None]
        normal[use, 2] = sign * s
    mid = (up <= 0) & (down <= 0)
    out[mid, :2] = q[mid, :2] + flat[mid] * r_side
    out[mid, 2] = p[mid, 2]
    normal[mid, :2] = flat[mid]
    return out, unit(normal)


# --- Blender meshes -----------------------------------------------------------------------------


def mesh_object(name, co, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(co, float).tolist(), [], [list(map(int, f)) for f in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    return obj


def get_co(obj):
    out = np.empty(len(obj.data.vertices) * 3, np.float32)
    obj.data.vertices.foreach_get("co", out)
    return out.reshape(-1, 3).astype(float)


def vertex_normals(co, faces):
    f = np.asarray(faces)
    n = np.cross(co[f[:, 2]] - co[f[:, 0]], co[f[:, 3]] - co[f[:, 1]])
    out = np.zeros_like(co)
    for c in range(4):
        np.add.at(out, f[:, c], n)
    return unit(out)


def neighbours_mean(co, faces, iterations, keep=None):
    f = np.asarray(faces)
    a = np.concatenate([f[:, 0], f[:, 1], f[:, 2], f[:, 3]])
    b = np.concatenate([f[:, 1], f[:, 2], f[:, 3], f[:, 0]])
    count = np.bincount(a, minlength=len(co)) + np.bincount(b, minlength=len(co))
    out = co.copy()
    for _ in range(iterations):
        s = np.stack([np.bincount(a, out[b, c], len(co)) + np.bincount(b, out[a, c], len(co)) for c in range(3)], 1)
        new = 0.5 * out + 0.5 * s / count[:, None]
        if keep is not None:
            new[keep] = out[keep]
        out = new
    return out


def solve_quilt(base, faces, pinned, spare, puff):
    """The cloth solve: `spare` 0..1 per vertex is how much extra length the cloth has there.
    Solves are kept in the work dir, named by what went in, so changing paint or trim is quick."""
    key = hashlib.sha1(b"3" + base.tobytes() + pinned.tobytes() + spare.tobytes() + str(puff).encode()).hexdigest()[:16]
    kept = os.path.join(WORK, f"solve_{PIECE}_{key}.npy")
    if os.path.exists(kept):
        return np.load(kept)
    obj = mesh_object("Solve", base * SOLVE, faces)
    pin = obj.vertex_groups.new(name="pin")
    pin.add(np.nonzero(pinned)[0].tolist(), 1.0, "REPLACE")
    grow = obj.vertex_groups.new(name="grow")
    # Blender won't take a shrink_max under shrink_min, so the group holds how little spare there is
    steps = np.round((1 - np.clip(spare, 0, 1)) * 16).astype(int)
    for step in range(1, 17):
        ids = np.nonzero(steps == step)[0]
        if len(ids):
            grow.add(ids.tolist(), step / 16, "REPLACE")
    m = obj.modifiers.new("Cloth", "CLOTH")
    s = m.settings
    s.quality = 6
    s.mass = 0.3
    s.air_damping = 5
    s.vertex_group_mass = "pin"
    s.pin_stiffness = 1
    s.tension_stiffness = s.compression_stiffness = 15
    s.shear_stiffness = 5
    s.bending_stiffness = 1.2
    s.vertex_group_shrink = "grow"
    s.shrink_min = -0.17
    s.shrink_max = -0.02
    s.use_pressure = True
    s.uniform_pressure_force = puff
    s.effector_weights.gravity = 0
    m.collision_settings.use_collision = False
    m.point_cache.frame_end = 36
    start = time.time()
    scene = bpy.context.scene
    for frame in range(1, 37):
        scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    out = get_co(obj.evaluated_get(graph)) / SOLVE
    bpy.data.objects.remove(obj)
    np.save(kept, out)
    log(f"cloth solve {len(base)} verts {time.time() - start:.0f} s")
    return out


# --- a piece: its dense surface, its game mesh and what is sewn on ------------------------------


class Part:
    """Dense and game meshes gathered side by side, with a UV chart for each game grid."""

    def __init__(self):
        self.dense = []  # (co, faces, attributes)
        self.low_co, self.low_faces, self.low_uv, self.count = [], [], [], 0
        self.charts = []  # (width, height, [(face index, corner uv in studs)])

    def add_dense(self, co, faces, col, rough=0.85, metal=0.0, tint=1.0, weave=1.0):
        n = len(co)
        full = lambda v: np.broadcast_to(np.asarray(v, float), (n,)).copy()  # noqa: E731
        col = np.broadcast_to(np.asarray(col, float), (n, 3)).copy()
        self.dense.append((co, np.asarray(faces), col, full(rough), full(metal), full(tint), full(weave)))

    def add_grid(self, co, density=1.0):
        """A game-mesh grid [column][row][xyz] with its own chart, laid out by its real lengths. A strip
        too long to pack is cut into several."""
        length = np.linalg.norm(np.diff(co, axis=0), axis=2).mean(1).sum() * density
        if length > 1.5 and len(co) > 8:
            cuts = np.linspace(0, len(co) - 1, math.ceil(length / 1.5) + 1).round().astype(int)
            for a, b in zip(cuts, cuts[1:]):
                self.add_grid(co[a:b + 1], density if density < 1 else 0.999)
            return
        nu, nv = co.shape[:2]
        du = np.linalg.norm(np.diff(co, axis=0), axis=2).mean(1)
        dv = np.linalg.norm(np.diff(co, axis=1), axis=2).mean(0)
        u = np.concatenate([[0], np.cumsum(du)]) * density
        v = np.concatenate([[0], np.cumsum(dv)]) * density
        ids = self.count + np.arange(nu * nv).reshape(nu, nv)
        self.low_co.append(co.reshape(-1, 3))
        self.count += nu * nv
        uv = np.stack(np.meshgrid(u, v, indexing="ij"), -1).reshape(-1, 2)
        self.charts.append((u[-1], v[-1], quads(ids), uv, ids[0, 0]))


def pack(charts, size, gap=8):
    """Shelf-pack at the largest scale that fits; charts may lie on their side."""
    items = [(c, c[1] > c[0]) for c in charts]
    order = sorted(range(len(items)), key=lambda i: -min(charts[i][0], charts[i][1]))

    def place(scale):
        x = y = float(gap)
        shelf, spots = 0.0, {}
        for i in order:
            (w, h, *_), turned = items[i]
            w, h = (h, w) if turned else (w, h)
            w, h = w * scale, h * scale
            if x + w + gap > size:
                x, y, shelf = float(gap), y + shelf + gap, 0.0
            if x + w + gap > size or y + h + gap > size:
                return None
            spots[i] = (x, y)
            x += w + gap
            shelf = max(shelf, h)
        return spots

    lo, hi = 10.0, 2000.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if place(mid) else (lo, mid)
    return lo, place(lo), [t for _, t in items]


def build_low(part, name):
    """The game mesh with its UVs; coincident grid edges are welded so shading runs across charts."""
    scale, spots, turned = pack(part.charts, SIZE)
    co = np.concatenate(part.low_co)
    faces, corner_uv = [], []
    for i, (w, h, quad, uv, first) in enumerate(part.charts):
        x, y = spots[i]
        t = uv * scale
        t = np.stack([h * scale - t[:, 1], t[:, 0]], 1) if turned[i] else t
        t = (t + (x, y)) / SIZE
        faces.append(quad)
        corner_uv.append(t[quad - first])
    faces, corner_uv = np.concatenate(faces), np.concatenate(corner_uv)
    # weld by position
    key = np.round(co * 20000).astype(np.int64)
    _, index, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inverse = inverse.reshape(-1)
    faces = inverse[faces]
    good = np.array([len(set(f)) == 4 for f in faces.tolist()])
    obj = mesh_object(name, co[index], faces[good])
    layer = obj.data.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", corner_uv[good].astype(np.float32).ravel())
    m = obj.modifiers.new("Tri", "TRIANGULATE")
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=m.name)
    log(f"game mesh {len(obj.data.polygons)} triangles, {scale:.0f} px a stud")
    return obj


class Surface:
    """Where a sewn-on part finds the cloth under it."""

    def __init__(self, co, faces):
        self.tree = BVHTree.FromPolygons(co.tolist(), np.asarray(faces).tolist())

    def drop(self, points, direction):
        """Each point slid along `direction` onto the surface: positions and normals."""
        d = Vector(direction)
        out, normals = [], []
        for p in np.asarray(points, float).tolist():
            hit, n, _, _ = self.tree.ray_cast(Vector(p) - d * 3, d)
            if hit is None:
                hit, n, _, _ = self.tree.find_nearest(Vector(p))
            if n.dot(d) > 0:
                n = -n
            out.append(hit[:])
            normals.append(n[:])
        return np.array(out), np.array(normals)


def pick(count, step, keep=()):
    """Every `step`th index, always with both ends and `keep`."""
    out = set(range(0, count, step)) | {count - 1} | set(keep)
    out.discard(count - 2) if step > 2 else None
    return np.array(sorted(out))


def channel_pick(seams):
    """The game mesh's lines across a channel: the stitch line and three up over the ridge."""
    out = []
    for s in seams[:-1]:
        out += [s, s + 2, s + 5, s + 9]
    return np.array(out + [seams[-1]])


def sew_sheet(part, surface, frame, w, h, thick, col, seed, direction, edge=0.03, rough=0.88, tint=1.0, weave=1.0,
              sag=None, dirt=None, low_step=5, cell=0.0105):
    """A piece of cloth sewn flat onto the garment. frame(u, v) gives a point in front of the surface
    for u, v in studs from its middle; `sag(u, v)` lifts it (a pocket's belly)."""
    nu, nv = max(8, round(w / cell)), max(8, round(h / cell))
    rng = np.random.default_rng(seed)
    u = np.linspace(-w / 2, w / 2, nu + 1)
    v = np.linspace(-h / 2, h / 2, nv + 1)
    U, V = np.meshgrid(u, v, indexing="ij")
    # hand-cut: edges wander a little
    wob = 0.012
    flat = np.stack([U.ravel(), V.ravel(), np.zeros(U.size)], 1)
    near = np.minimum(w / 2 - np.abs(U), h / 2 - np.abs(V)).ravel()
    du = fbm(flat, 5, 2, seed + 0.3) * wob
    dv = fbm(flat, 5, 2, seed + 0.7) * wob
    points = frame(U.ravel() + du, V.ravel() + dv)
    on, normal = surface.drop(points, direction)
    d = np.array(direction, float)
    under = -(on @ d).reshape(U.shape)
    over = under.copy()
    shift = lambda a, axis, by: np.take(a, np.clip(np.arange(a.shape[axis]) + by, 0, a.shape[axis] - 1), axis)  # noqa: E731
    for _ in range(4):
        over = np.maximum.reduce([over] + [shift(over, axis, by) for axis in (0, 1) for by in (-1, 1)])
    for _ in range(30):
        over = 0.2 * (over + sum(shift(over, axis, by) for axis in (0, 1) for by in (-1, 1)))
    hang = smooth(0.0, edge, near)
    on = on - d * ((over.ravel() - under.ravel()) * hang)[:, None]
    normal = unit(neighbours_mean(normal, quads(np.arange(U.size).reshape(U.shape)), 25))
    lift = -0.012 + (thick + 0.012) * smooth(0, edge * 0.55, near)
    # the stitched line just inside the edge pulls it down again; between stitches it puffs
    row = np.abs(near - edge)
    lift -= 0.45 * thick * bell(row, 0, 0.008) * (near > 0.004)
    lift += 0.010 * fbm(flat, 7, 3, seed) * smooth(edge, edge * 2.5, near)
    if sag is not None:
        lift += sag(U.ravel(), V.ravel())
    co = on + normal * lift[:, None]
    ids = np.arange(U.size).reshape(nu + 1, nv + 1)
    shade = 1 - 0.30 * bell(row, 0, 0.012) - 0.18 * bell(near, 0, 0.012) + 0.10 * fbm(flat, 3, 3, seed + 2)
    colour = np.asarray(col)[None] * shade[:, None]
    if dirt is not None:
        colour = colour * (1 - dirt(U.ravel(), V.ravel()))[:, None]
    part.add_dense(co, quads(ids), colour, rough, 0.0, tint, weave)
    low_u, low_v = pick(nu + 1, low_step, (2, nu - 2)), pick(nv + 1, low_step, (2, nv - 2))
    part.add_grid(co.reshape(nu + 1, nv + 1, 3)[np.ix_(low_u, low_v)])
    # its own stitches
    line = []
    e = edge
    for a, b in (((-w / 2 + e, -h / 2 + e), (w / 2 - e, -h / 2 + e)), ((w / 2 - e, -h / 2 + e), (w / 2 - e, h / 2 - e)),
                 ((w / 2 - e, h / 2 - e), (-w / 2 + e, h / 2 - e)), ((-w / 2 + e, h / 2 - e), (-w / 2 + e, -h / 2 + e))):
        a, b = np.array(a), np.array(b)
        steps = max(2, int(np.linalg.norm(b - a) / 0.006))
        line.append(a + (b - a) * np.linspace(0, 1, steps)[:, None])
    grid = co.reshape(nu + 1, nv + 1, 3)
    nor = normal.reshape(nu + 1, nv + 1, 3)
    for seg in line:
        fi = np.clip(((seg[:, 0] + w / 2) / w * nu).round().astype(int), 0, nu)
        fj = np.clip(((seg[:, 1] + h / 2) / h * nv).round().astype(int), 0, nv)
        stitches(part, grid[fi, fj], nor[fi, fj], rng)
    return grid


def stitches(part, path, normal, rng, pitch=0.034, length=0.022, radius=0.0042, col=THREAD, miss=0.14):
    """Thread along a path: short capsules lying in the groove, a few of them gone."""
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    if s[-1] < pitch * 2:
        return
    at = np.arange(pitch, s[-1] - pitch, pitch)
    at = at[rng.random(len(at)) > miss]
    if not len(at):
        return
    p = np.stack([np.interp(at, s, path[:, c]) for c in range(3)], 1)
    q = np.stack([np.interp(at + 0.01, s, path[:, c]) for c in range(3)], 1)
    n = unit(np.stack([np.interp(at, s, normal[:, c]) for c in range(3)], 1))
    t = unit(q - p + 1e-9)
    b = unit(np.cross(n, t))
    n = np.cross(t, b)
    rings = np.array([(-1, 0.15), (-0.7, 0.85), (0, 1.1), (0.7, 0.85), (1, 0.15)])
    ang = np.arange(6) / 6 * 2 * math.pi
    verts = []
    for along, size in rings:
        bow = 0.0030 * (1 - along * along)
        for a in ang:
            verts.append(p + t * (along * length / 2) + n * (bow + 0.002 + math.sin(a) * radius * size)
                         + b * (math.cos(a) * radius * size * 1.3))
    verts = np.stack(verts, 1)  # (stitch, 30, 3)
    base = np.array([[r * 6 + i, r * 6 + (i + 1) % 6, (r + 1) * 6 + (i + 1) % 6, (r + 1) * 6 + i]
                     for r in range(4) for i in range(6)])
    faces = (base[None] + (np.arange(len(p)) * 30)[:, None, None]).reshape(-1, 4)
    part.add_dense(verts.reshape(-1, 3), faces, np.asarray(col) * (0.8 + 0.2 * np.repeat(rng.random(len(p)), 30))[:, None], 0.85, 0, 1, 0)


def button(part, centre, normal, up, radius=0.05):
    """A dull steel button: a rolled rim, a dished face, a small boss. Dense and game mesh."""
    n = np.array(normal, float) / np.linalg.norm(normal)
    side = np.cross(up, n)
    side /= np.linalg.norm(side)
    top = np.cross(n, side)
    prof = [(1.02, -0.012), (1.04, 0.004), (1.0, 0.017), (0.92, 0.023), (0.82, 0.019), (0.72, 0.013), (0.45, 0.014),
            (0.3, 0.019), (0.16, 0.022), (0.02, 0.023)]

    def lathe(rows, seg):
        a = np.arange(seg + 1) / seg * 2 * math.pi
        g = np.zeros((seg + 1, len(rows), 3))
        for j, (r, h) in enumerate(rows):
            g[:, j] = centre + n * h + (side * np.cos(a)[:, None] + top * np.sin(a)[:, None]) * r * radius
        return g

    g = lathe(prof, 48)
    ids = np.arange(g.shape[0] * g.shape[1]).reshape(g.shape[:2])
    flat = g.reshape(-1, 3)
    wear = fbm(flat, 30, 3, float(centre[2]) + 5)
    rim = np.tile(np.array([0.8, 0.9, 1.25, 1.3, 0.85, 0.7, 0.85, 1.1, 1.15, 1.15]), 49)
    col = STEEL[None] * (rim * (1 + 0.35 * wear))[:, None]
    rust = smooth(0.15, 0.5, wear)[:, None]
    col = col * (1 - rust) + np.array([0.20, 0.115, 0.07]) * rust
    part.add_dense(flat, quads(ids), col, 0.60 + 0.2 * rust[:, 0], 1 - rust[:, 0], 0, 0)
    part.add_grid(lathe([prof[i] for i in (0, 1, 3, 5, 9)], 16), 1.0)


def cloth_loop(part, a, b, normal, rng):
    """A button loop: a rolled strip of cloth from the placket's edge round the button."""
    n = np.asarray(normal, float)
    across = np.cross(n, b - a)
    across /= np.linalg.norm(across)
    path = []
    for s in np.linspace(0, 1, 28):
        ang = math.pi * s
        path.append(a + (b - a) * math.sin(ang) + across * 0.055 * math.cos(ang) * (0.35 + 0.65 * math.sin(ang) ** 0.6)
                    + n * 0.012)
    path = np.array(path)
    t = unit(np.gradient(path, axis=0))
    side = unit(np.cross(t, n))
    ang = np.arange(9) / 8 * 2 * math.pi
    g = path[:, None] + 0.013 * (side[:, None] * np.cos(ang)[None, :, None] + n * np.sin(ang)[None, :, None])
    ids = np.arange(g.shape[0] * 9).reshape(g.shape[0], 9)
    part.add_dense(g.reshape(-1, 3), quads(ids), CLOTH * 0.66, 0.88, 0, 1, 0.4)
    part.add_grid(g[pick(28, 2)][:, [0, 2, 4, 6, 8]])


# --- the quilted shell --------------------------------------------------------------------------


def shell(part, lat, shape, folds, spare, puff, seed, wear, tail=None, row_step=6, density=None, burst=None, rows_at=()):
    """The quilted body of a piece. shape(box points) -> positions, normals. Returns (dense, faces)."""
    base, normal = shape(lat.box)
    # stitch lines wander, as they do off a hand-fed machine
    wander = 0.010 * fbm(lat.box * (1, 1, 0.5), 2.2, 2, seed)
    i, j, k = lat.ijk.T
    side_x = (j == 0) | (j == lat.n[1] - 1)
    base[:, 0] += wander * side_x * (np.abs(normal[:, 0]) < 0.5)
    base[:, 1] += wander * ~side_x * (np.abs(normal[:, 1]) < 0.5)
    base += normal * folds(base, normal)[:, None]
    faces = np.concatenate([quads(lat.face_grid(f, *map(np.arange, lat.n))) for f in lat.faces()])
    seam = lat.seams()
    edge = k == 0  # the open rim, or the whole of a closed underside, which has no quilting to hold it
    amount = np.clip(spare(base, normal) + 0.35 * fbm(base, 3.0, 2, seed + 4), 0.05, 1)
    rng = np.random.default_rng(seed)
    start = base + normal * (0.004 + rng.uniform(-0.002, 0.002, len(base)))[:, None] * ~(seam | edge)[:, None]
    co = solve_quilt(start, faces, seam | edge, amount, puff)
    lift = np.einsum("ij,ij->i", co - base, normal)
    if np.median(lift[~seam]) < 0:
        raise RuntimeError("the cloth puffed inwards: flip the pressure")
    # wadding packs into a flat pad with a tight stitch line, not a tube; the puckers ride on top
    fine = lift - neighbours_mean(np.repeat(lift[:, None], 3, 1), faces, 7)[:, 0]
    level = PAD * np.tanh(lift / (0.42 * PAD)) + 0.95 * fine * smooth(0, 0.012, lift)
    co = neighbours_mean(co + normal * (level - lift)[:, None], faces, 1)
    lift = level
    log(f"ridge height: median {np.median(lift[~seam]):.3f}, 95% {np.percentile(lift, 95):.3f}")
    # the solver's crispest creases, softened by thick wadding, and crumples it has no reason to make
    co += normal * (0.006 * fbm(co, 5.0, 4, seed + 9) * smooth(0, 0.02, lift))[:, None]

    col, rough, tint, weave = wear(co, normal, lift, seam)
    if burst:
        co, col, rough, tint, weave = burst(co, normal, lat, col, rough, tint, weave)
    dense_co, dense_faces = co, faces
    if tail:
        # the hem: rolled under and up inside, so no edge is paper thin
        ring = lat.id[lat.ring[:, 0], lat.ring[:, 1], 0]
        inward = -normal[ring]
        rows = []
        for a in np.linspace(0, math.pi, 7)[1:]:
            rows.append(co[ring] + inward * tail * (1 - math.cos(a)) - np.array([0, 0, tail * math.sin(a)]))
        rows.append(rows[-1] + [0, 0, 0.12] + inward * 0.02)
        rows = np.stack([co[ring]] + rows)  # (row, ring, 3)
        first = len(co)
        ids = np.concatenate([ring[None], first + np.arange((len(rows) - 1) * len(ring)).reshape(len(rows) - 1, -1)])
        loop = np.concatenate([ids, ids[:, :1]], 1)  # rows go down and in, so flip to face outwards
        dense_faces = np.concatenate([faces, quads(loop.T[:, ::-1])])
        dense_co = np.concatenate([co, rows[1:].reshape(-1, 3)])
        more = (len(rows) - 1) * len(ring)
        col = np.concatenate([col, np.tile(col[ring] * 0.7, (len(rows) - 1, 1))])
        rough, tint, weave = (np.concatenate([a, np.tile(a[ring], len(rows) - 1)]) for a in (rough, tint, weave))
        assert len(col) == first + more
    part.add_dense(dense_co, dense_faces, col, rough, 0, tint, weave)

    # the game mesh: the same lattice, thinned; positions from a softened copy so it carries the
    # ridges and folds and leaves the puckers to the maps
    soft = neighbours_mean(co, faces, 3)
    I, J = channel_pick(lat.sx), channel_pick(lat.sy)
    K = pick(lat.n[2], row_step, tuple(range(lat.n[2] - 18, lat.n[2], 4)) + tuple(int(np.argmin(np.abs(lat.zs - z))) for z in rows_at))
    density = density or {}
    for f in lat.faces():
        part.add_grid(soft[lat.face_grid(f, I, J, K)], density.get(f, 1.0))
    if tail:
        in_i, in_j = set(I.tolist()), set(J.tolist())
        n = lat.n
        take = [r for r, (a, b) in enumerate(lat.ring.tolist())
                if (b in (0, n[1] - 1) and a in in_i) or (a in (0, n[0] - 1) and b in in_j)]
        take.append(take[0])
        low = rows[:, take]
        low[0] = soft[lat.id[lat.ring[take, 0], lat.ring[take, 1], 0]]
        part.add_grid(low[[7, 5, 3, 0]].transpose(1, 0, 2), 0.45)

    # thread down every stitch line
    for f in lat.faces():
        if f == "D" or (f == "T" and not lat.top_x):
            grid = lat.face_grid(f, *map(np.arange, lat.n))
            columns = grid.T[lat.sy] if f == "T" else []
        else:
            grid = lat.face_grid(f, *map(np.arange, lat.n))
            columns = grid[lat.sx if f in "FBT" else lat.sy]
        for c in columns:
            stitches(part, dense_co[c], normal[c], rng)
    return co, faces, normal


def worn_cotton(seed, grease=None, damp=None, fade=None):
    """Cotton that has been worked in: ridges rubbed pale, dirt lying in the stitch lines, big soft
    stains. `grease`, `damp` and `fade` are masks of (co, normal) for the places use puts them."""

    def paint(co, normal, lift, seam):
        ridge = smooth(0.004, 0.034, lift)
        big = fbm(co, 0.9, 3, seed + 20)
        mid = fbm(co, 3.5, 3, seed + 21)
        value = 0.80 + 0.12 * ridge + 0.34 * big + 0.10 * mid
        # where rain or sweat dried: a stain a shade darker inside a thin dark edge
        tide = fbm(co, 1.35, 4, seed + 25)
        value -= 0.15 * smooth(0.08, 0.12, tide) + 0.16 * bell(tide, 0.095, 0.016)
        rough = 0.86 + 0.03 * mid
        col = CLOTH[None] * value[:, None]
        soil = np.clip((1 - ridge) * 0.55 + 0.25 * smooth(0.1, 0.6, big + mid), 0, 1)
        col = col * (1 - soil[:, None] * np.array([0.42, 0.47, 0.56]))
        if fade is not None:
            f = np.clip(fade(co, normal) * (0.35 + 0.65 * ridge), 0, 1)[:, None]
            col = col * (1 - f) + np.array([0.86, 0.85, 0.82]) * f
        if damp is not None:
            d = np.clip(damp(co, normal), 0, 1)
            col = col * (1 - d[:, None] * np.array([0.46, 0.48, 0.50]))
            rough -= 0.14 * d
        if grease is not None:
            g = np.clip(grease(co, normal), 0, 1)
            col = col * (1 - g[:, None] * np.array([0.66, 0.69, 0.73]))
            rough -= 0.24 * g * (0.4 + 0.6 * ridge)
        n = len(co)
        return col, rough, np.ones(n), np.ones(n)

    return paint


# --- the four pieces ----------------------------------------------------------------------------


def upper_torso(part):
    """Body part 2.0 x 1.0 x 1.6; the shell 2.30 x 1.30, 0.09 over the shoulders. Its foot
    laps 0.12 down over the hem piece, and a lining closes it underneath, so a lean or a turn at the waist
    never shows the body."""
    HX, HY, TOP, FOOT = 1.13, 0.63, 0.885, -0.915
    lat = Lattice((HX, HY), 15, 8, TOP, FOOT, False, 11)

    def shape(p):
        z = p[:, 2]
        # boxy, a little fuller at the chest and over the waist, where it blouses on to the hem piece
        grow = 0.012 * bell(z, 0.25, 0.4) + 0.022 * bell(z, -0.70, 0.14)
        half = np.stack([HX + grow * 0.6, HY + grow], 1)
        q = p.copy()
        q[:, :2] *= half / (HX, HY)
        out, normal = round_box(q, half, FOOT, TOP, 0.20, 0.17, 0)
        out[:, 2] -= 0.045 * smooth(0.55, 1.1, np.abs(out[:, 0])) * smooth(0.5, 0.88, z)  # shoulders fall away
        return out, normal

    def folds(co, normal):
        x, y, z = co.T
        front = smooth(0.2, 0.8, -normal[:, 1])
        back = smooth(0.2, 0.8, normal[:, 1])
        out = np.zeros(len(co))
        n = fbm(co, 1.6, 2, 3)
        # drag from the armpits across the chest and shoulder blades
        for side in (-1, 1):
            line = z - 0.18 - 0.55 * (side * x - 1.0) + 0.10 * n
            along = smooth(0.25, 1.0, side * x)
            out += 0.030 * along * front * np.cos(line * 24) * bell(line, 0, 0.17)
            line = z - 0.05 - 0.40 * (side * x - 1.0) + 0.10 * n
            out += 0.026 * along * back * np.cos(line * 22) * bell(line, 0, 0.20)
        # slack settling at the waist: broken rolls, deepest at the sides
        roll = z + 0.60 + 0.20 * fbm(co * (1, 1, 0.2), 1.2, 2, 5)
        out += 0.034 * np.cos(roll * 20) * bell(roll, 0, 0.17) * (0.45 + 0.55 * smooth(0.3, 1.0, np.abs(x)))
        return out + 0.014 * fbm(co, 1.1, 2, 8)

    def spare(co, normal):
        z = co[:, 2]
        return 0.42 + 0.30 * bell(z, -0.62, 0.22) + 0.22 * smooth(0.5, 1.0, np.abs(co[:, 0]))

    burst_box = {}

    def burst(co, normal, lat_, col, rough, tint, weave):
        """One channel on the wearer's left chest has split along its ridge and lost some wadding."""
        i, j, k = lat_.ijk.T
        c0 = lat_.sx[10]
        x0, x1 = lat_.xs[c0], lat_.xs[c0 + PER]
        cx, cz = (x0 + x1) / 2, 0.16
        on = (j == 0) & (k < lat_.n[2] - 1)
        u = (co[:, 0] - cx) / ((x1 - x0) * 0.40)
        v = (co[:, 2] - cz) / 0.17
        ragged = 0.42 * fbm(co, 8, 4, 31)
        d = np.sqrt(u * u + v * v) + ragged
        hole = (1 - smooth(0.80, 0.94, d)) * on
        lip = bell(d, 1.10, 0.16) * on
        lumps = 0.040 + 0.045 * fbm(co, 11, 3, 33) + 0.014 * fbm(co, 34, 2, 34)
        out = co + normal * (hole * lumps * (1 - 0.3 * d) - 0.030 * bell(d, 0.92, 0.07) * on + 0.012 * lip)[:, None]
        out[:, 2] -= hole * 0.03 * smooth(-0.2, -0.9, v)  # it hangs out at the bottom
        h = hole[:, None]
        wad = WAD * (1 + 0.35 * fbm(co, 13, 3, 33) + 0.20 * fbm(co, 40, 2, 36))[:, None]
        col = col * (1 - h) + wad * h
        col = col * (1 - 0.65 * (bell(d, 0.93, 0.06) * on))[:, None]
        col = col * (1 + 0.25 * lip)[:, None]  # frayed cloth is paler
        burst_box["at"] = (cx, cz)
        return out, np.clip(col, 0.02, 0.95), rough * (1 - hole) + 0.97 * hole, tint * (1 - hole), weave * (1 - hole)

    def grease(co, normal):
        x, y, z = co.T
        front = smooth(0.3, 0.8, -normal[:, 1])
        pocket = np.hypot((x + 0.62) / 0.34, (z + 0.36) / 0.13)
        edge = bell(x, 0.12, 0.10) * smooth(0.75, 0.1, z)
        return front * (0.55 * (1 - smooth(0.5, 1.4, pocket + 0.4 * fbm(co, 4, 3, 41))) + 0.30 * edge) + 0.35 * smooth(
            0.74, 0.9, z) * (np.abs(x) < 0.85)

    def fade(co, normal):
        x, y, z = co.T
        return 0.55 * smooth(0.55, 0.86, z) * smooth(0.5, 0.9, np.abs(x)) + 0.22 * smooth(0.35, 0.8, normal[:, 1]) * bell(z, 0.45, 0.3)

    paint = worn_cotton(1, grease=grease, fade=fade, damp=lambda c, n: 0.30 * smooth(-0.55, -0.85, c[:, 2]))
    co, faces, normal = shell(part, lat, shape, folds, spare, PUFF, 11, paint, tail=0.040, row_step=8,
                              density={"L": 0.55, "R": 0.55, "T": 0.8}, burst=burst, rows_at=(0.02, 0.09, 0.17, 0.25, 0.31))
    surface = Surface(co, faces)
    rng = np.random.default_rng(5)

    # the front: the wearer's left panel laps over the right, its edge a little off centre
    front = (0, 1, 0)
    lap, half_h = 0.03, 0.80
    dirty = lambda u, v: 0.30 * bell(u, -0.07, 0.05) + 0.12  # noqa: E731
    sew_sheet(part, surface, lambda u, v: np.stack([lap + u, np.zeros_like(u), -0.03 + v], 1), 0.21, 2 * half_h, 0.030,
              CLOTH * 0.90, 51, front, edge=0.028, dirt=dirty, low_step=7)
    # five steel buttons on the lap's edge, each through a cloth loop
    for z in (0.655, 0.32, -0.015, -0.35, -0.685):
        at = np.array([[lap - 0.215, 0, z + rng.uniform(-0.012, 0.012)]])
        p, n = surface.drop(at, front)
        cloth_loop(part, p[0] + np.array([0.150, 0, 0.0]) + n[0] * 0.030, p[0] + np.array([-0.050, 0, 0.0]) + n[0] * 0.016,
                   n[0], rng)
        button(part, p[0] + n[0] * 0.040, n[0] + np.array([0, 0, rng.uniform(-0.12, 0.04)]), np.array([0, 0, 1.0]))

    # the patch pocket on the right hip, bellied by years of hands
    belly = lambda u, v: 0.040 * smooth(0.2, 0.05, np.abs(u)) * smooth(-0.2, -0.02, v) + 0.016 * smooth(0.13, 0.2, v)  # noqa: E731
    sew_sheet(part, surface, lambda u, v: np.stack([-0.62 + u * (1 - 0.06 * v), np.zeros_like(u), -0.55 + v + 0.02 * u], 1),
              0.40, 0.40, 0.030, CLOTH * 0.86, 52, front, edge=0.026, sag=belly,
              dirt=lambda u, v: 0.45 * smooth(0.05, 0.2, v) + 0.15, low_step=4)

    collar(part, surface)
    lining(part, HX - 0.03, HY - 0.03, 0.17, -0.815)


def lining(part, hx, hy, r, z):
    """A dark cloth floor across the jacket's open foot, facing down."""

    def grid(nu, nv):
        x = -hx * np.cos(np.linspace(0, math.pi, nu + 1))
        half = hy - r + np.sqrt(np.maximum(0, r * r - np.maximum(0, np.abs(x) - (hx - r)) ** 2))
        v = np.linspace(1, -1, nv + 1)
        g = np.zeros((nu + 1, nv + 1, 3))
        g[:, :, 0], g[:, :, 1], g[:, :, 2] = x[:, None], half[:, None] * v[None], z
        return g

    g = grid(60, 30)
    flat = g.reshape(-1, 3)
    part.add_dense(flat, quads(np.arange(len(flat)).reshape(61, 31)), CLOTH * (0.30 + 0.10 * fbm(flat, 3, 3, 81))[:, None], 0.92)
    part.add_grid(grid(12, 2), 0.3)


def collar(part, surface):
    """A small padded turn-down collar, 0.15 tall, open at the throat. It clears the head (0.6 to each
    side) and stays under the mouth (0.28 over the chest's top)."""
    a, b, r = 0.70, 0.632, 0.18  # clears the head's corners, at 0.599
    # the neck line, from the front opening round the back to the other side
    corners = [(-(a - r), -(b - r), 180), (-(a - r), b - r, 90), (a - r, b - r, 0), (a - r, -(b - r), -90)]
    path = [(-0.06, -b)]
    for cx, cy, end in corners:
        for t in np.linspace(end + 90, end, 14):
            path.append((cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))))
    # that walk runs right side, back, left side; close on the left of the opening
    path = np.array(path + [(0.13, -b)])
    back = 0.650  # room for the head to tip back
    path[:15] = [(-0.06, -b)] + [(-(a - r) - r * math.sin(t), -(b - r) - r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 14)]
    path[15:29] = [(-(a - r) - r * math.cos(t), (back - r) + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 14)]
    path[29:43] = [((a - r) + r * math.sin(t), (back - r) + r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 14)]
    path[43:57] = [((a - r) + r * math.cos(t), -(b - r) - r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 14)]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    total = s[-1]
    nu = 400
    at = np.linspace(0, total, nu + 1)
    xy = np.stack([np.interp(at, s, path[:, c]) for c in (0, 1)], 1)
    tangent = np.gradient(xy, axis=0)
    out = np.stack([tangent[:, 1], -tangent[:, 0]], 1)
    out = -out / np.linalg.norm(out, axis=1, keepdims=True)
    out *= np.sign(np.einsum("ij,ij->i", out, xy))[:, None]
    for _ in range(12):
        out[1:-1] = (out[:-2] + out[1:-1] * 2 + out[2:]) / 4
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    # seated on the flat of the shoulders, inside the edge where they roll away
    seat = np.stack([np.clip(xy[:, 0], -0.66, 0.66), np.clip(xy[:, 1], -0.575, 0.44)], 1)
    foot, _ = surface.drop(np.concatenate([seat, np.ones((nu + 1, 1))], 1), (0, 0, -1))
    foot = foot[:, 2]
    for _ in range(40):
        foot[1:-1] = (foot[:-2] + foot[1:-1] * 2 + foot[2:]) / 4
    # the section: up inside, over the fold, down the leaf, and tucked back under it
    prof = np.array([(0.000, -0.06), (0.000, 0.03), (0.002, 0.10), (0.012, 0.145), (0.036, 0.165), (0.066, 0.155),
                     (0.094, 0.115), (0.122, 0.055), (0.142, 0.005), (0.139, -0.018), (0.118, -0.018), (0.085, 0.015)])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    nv = 60
    fine = np.linspace(0, t[-1], nv + 1)
    prof = np.stack([np.interp(fine, t, prof[:, c]) for c in (0, 1)], 1)
    for _ in range(6):
        prof[1:-1] = (prof[:-2] + prof[1:-1] * 2 + prof[2:]) / 4
    end = np.minimum(at, total - at)
    leaf = smooth(0.35, 0.62, fine / t[-1])
    grid = np.zeros((nu + 1, nv + 1, 3))
    spread = 1 + 0.35 * bell(end, 0.10, 0.16)  # the points stand a little proud
    for j, (o, h) in enumerate(prof):
        reach = o * (1 + (spread - 1) * leaf[j])
        grid[:, j, :2] = xy + out * reach[:, None]
        grid[:, j, 2] = foot + h - 0.10 * max(0, 1 - j / 8)  # the stand's foot sinks below the stitch valleys
        grid[:, j, 2] -= 0.035 * bell(end, 0, 0.10) * leaf[j]  # and drop
        if leaf[j] > 0:  # cut back to a slant at the opening
            along = np.stack([np.gradient(xy[:, 0]), np.gradient(xy[:, 1])], 1)
            along /= np.linalg.norm(along, axis=1, keepdims=True)
            sign = np.where(at < total / 2, -1, 1)
            grid[:, j, :2] += along * (sign * 0.05 * leaf[j] * bell(end, 0, 0.09))[:, None]
    flat = grid.reshape(-1, 3)
    ids = np.arange(len(flat)).reshape(nu + 1, nv + 1)
    face = quads(ids)
    normal = vertex_normals(flat, face)
    centre = np.concatenate([xy + out * 0.06, (foot + 0.06)[:, None]], 1)
    if np.mean(np.einsum("ij,ij->i", normal, flat - np.repeat(centre, nv + 1, 0))) < 0:
        face, normal = face[:, ::-1], -normal
        flip = True
    else:
        flip = False
    row = np.tile(fine / t[-1], nu + 1)
    ends = np.repeat(end, nv + 1)
    bump = 0.010 * fbm(flat, 4.0, 3, 61) + 0.006 * fbm(flat * (1, 1, 0.4), 14, 2, 62)
    bump *= smooth(0, 0.05, ends)
    stitched = bell(row, 0.79, 0.012) + bell(ends, 0.035, 0.008) * smooth(0.45, 0.55, row)
    flat = flat + normal * (bump - 0.007 * np.clip(stitched, 0, 1))[:, None]
    fold = bell(row, 0.42, 0.10)
    grime = np.clip(0.55 * smooth(0.45, 0.1, row) + 0.35 * fold * (0.6 + fbm(flat, 5, 3, 63)), 0, 1)
    value = 0.90 + 0.10 * fbm(flat, 2.0, 3, 64) - 0.25 * np.clip(stitched, 0, 1)
    col = CLOTH[None] * value[:, None] * (1 - grime[:, None] * np.array([0.52, 0.57, 0.63]))
    part.add_dense(flat, face, col, 0.86 - 0.20 * grime)
    g = flat.reshape(nu + 1, nv + 1, 3)
    low = g[np.ix_(pick(nu + 1, 7), np.array([0, 14, 20, 24, 28, 33, 40, 46, 50, 54, 60]))]
    part.add_grid(low[:, ::-1] if flip else low)
    rng = np.random.default_rng(66)
    nn = normal.reshape(nu + 1, nv + 1, 3)
    stitches(part, g[6:-6, 47], nn[6:-6, 47], rng)
    # the raw ends of the roll, closed
    for u in (0, nu):
        rim = g[u]
        mid = rim.mean(0)
        fan = np.stack([rim, (rim + mid) / 2, np.repeat(mid[None], nv + 1, 0)], 1)
        want = -1 if u == 0 else 1
        n = np.cross(fan[10, 1] - fan[10, 0], fan[20, 0] - fan[10, 0])
        tangent3 = np.array([*(xy[1] - xy[0]), 0]) if u == 0 else np.array([*(xy[-1] - xy[-2]), 0])
        if np.sign(n @ tangent3) != want:
            fan = fan[::-1]
        i2 = np.arange(fan.shape[0] * 3).reshape(-1, 3)
        f2 = quads(i2)
        c2 = fan.reshape(-1, 3)
        part.add_dense(c2, f2, CLOTH * 0.6)
        part.add_grid(fan[::6][:, [0, 2]])


def lower_torso(part):
    """The hem piece, on the hips, so aiming (the waist turns 55 degrees) never pushes them through
    the jacket. Its foot is 0.25 below the top of LowerTorso."""
    HX, HY, TOP, FOOT = 1.10, 0.605, 0.215, -0.035
    lat = Lattice((HX, HY), 15, 8, TOP, FOOT, False, 11)

    def shape(p):
        z = p[:, 2]
        flare = 0.055 * smooth(0.16, -0.05, z)
        half = np.stack([HX + flare, HY + flare], 1)
        q = p.copy()
        q[:, :2] *= half / (HX, HY)
        return round_box(q, half, FOOT, TOP, 0.20, 0.05, 0)

    def folds(co, normal):
        x, y, z = co.T
        ang = np.arctan2(y / HY, x / HX)
        kick = np.sin(ang * 7 + 1.3) * 0.5 + np.sin(ang * 13 + 0.4) * 0.3
        return 0.022 * kick * smooth(0.12, -0.04, z) + 0.010 * fbm(co, 2, 2, 4)

    damp = lambda c, n: smooth(0.11, -0.02, c[:, 2] + 0.05 * fbm(c * (1, 1, 0.1), 2.5, 3, 7)) * 0.95  # noqa: E731
    paint = worn_cotton(1, damp=damp)
    co, faces, normal = shell(part, lat, shape, folds, lambda c, n: np.full(len(c), 0.5), PUFF, 11, paint, tail=0.036,
                              row_step=4, density={"T": 0.3})
    surface = Surface(co, faces)
    sew_sheet(part, surface, lambda u, v: np.stack([0.03 + u, np.zeros_like(u), 0.075 + v], 1), 0.21, 0.23, 0.028,
              CLOTH * 0.86, 53, (0, 1, 0), edge=0.026, dirt=lambda u, v: 0.35 * smooth(0.0, -0.11, v) + 0.1, low_step=5)


def right_upper_arm(part):
    """Body part 1.0 x 1.0 x 1.17, elbow joint at -0.334. The sleeve is closed underneath at -0.62, past
    the arm's own end (-0.584), and 0.05 a side wider there than the forearm's sleeve."""
    H, TOP, FOOT = 0.625, 0.695, -0.625
    lat = Lattice((H, H), 8, 8, TOP, FOOT, True, 21)
    lat.top_x = False

    def shape(p):
        z = p[:, 2]
        grow = 0.055 * smooth(-0.15, -0.48, z) + 0.012 * bell(z, 0.35, 0.25)
        half = np.stack([H + grow, H + grow], 1)
        q = p.copy()
        q[:, :2] *= half / H
        out, normal = round_box(q, half, FOOT, TOP, 0.24, 0.24, 0.20)
        out[:, 2] -= 0.05 * smooth(0.1, -0.65, out[:, 0]) * smooth(0.45, 0.69, z)  # falls to the outside (-X)
        return out, normal

    def folds(co, normal):
        x, y, z = co.T
        n = fbm(co, 1.5, 2, 13)
        ang = np.arctan2(y, x)
        # pulled up and in toward the armpit, crushed on the inside of the elbow
        spiral = z - 0.16 * np.cos(ang - 0.6) + 0.12 * n
        out = 0.024 * np.cos((spiral - 0.30) * 17) * bell(spiral, 0.26, 0.18) * (0.35 + 0.65 * smooth(-0.6, 0.5, x))
        inner = smooth(0.3, -0.6, y)
        broken = smooth(-0.30, 0.30, fbm(co * (1, 1, 0.5), 1.5, 2, 19))
        cross = z + 0.15 * np.sin(ang + 0.5) + 0.12 * n
        crush = 0.046 * np.cos((cross + 0.28) * 21) * bell(cross, -0.28, 0.16) * (0.25 + 0.75 * inner) * broken
        out += np.where(crush < 0, 0.5 * crush, crush)  # no crease reaches the forearm's sleeve underneath
        return out + 0.014 * fbm(co, 1.2, 2, 15)

    def spare(co, normal):
        return 0.40 + 0.40 * bell(co[:, 2], -0.32, 0.2) + 0.20 * bell(co[:, 2], 0.5, 0.15)

    def fade(co, normal):
        return 0.60 * smooth(0.45, 0.68, co[:, 2]) + 0.25 * smooth(0.2, 0.8, -normal[:, 0]) * bell(co[:, 2], 0.2, 0.3)

    def grease(co, normal):
        return 0.55 * smooth(0.2, 0.7, normal[:, 1]) * bell(co[:, 2], -0.40, 0.22) * (0.8 + fbm(co, 4, 3, 17))

    co, faces, normal = shell(part, lat, shape, folds, spare, PUFF, 21, worn_cotton(2, grease=grease, fade=fade),
                              row_step=5, density={"R": 0.5, "D": 0.35, "T": 0.9})
    # a patch in darker cloth over the point of the elbow, sewn on by hand
    surface = Surface(co, faces)
    sew_sheet(part, surface, lambda u, v: np.stack([-0.05 - u + 0.05 * v, np.zeros_like(u), -0.235 + v - 0.04 * u], 1), 0.62,
              0.46, 0.024, PATCH, 54, (0, -1, 0), edge=0.034, rough=0.70, tint=0.0, weave=1.6,
              dirt=lambda u, v: -0.30 * (1 - smooth(0.05, 0.20, np.hypot(u, v * 1.2))), low_step=5)


def right_lower_arm(part):
    """Body part 1.0 x 1.0 x 1.05, elbow at +0.259, hand from -0.476. Closed on top inside the upper
    sleeve; the cuff ends at -0.53 on a band with one button."""
    H, TOP, FOOT = 0.60, 0.560, -0.445
    lat = Lattice((H, H), 8, 8, TOP, FOOT, False, 31)

    def shape(p):
        z = p[:, 2]
        grow = 0.028 * bell(z, 0.02, 0.30) - 0.030 * smooth(-0.22, -0.44, z)
        half = np.stack([H + grow, H + grow], 1)
        q = p.copy()
        q[:, :2] *= half / H
        return round_box(q, half, FOOT, TOP, 0.22, 0.22, 0)

    def folds(co, normal):
        x, y, z = co.T
        ang = np.arctan2(y, x)
        n = fbm(co, 1.6, 2, 23)
        # too long for the arm: it stacks above the cuff in folds that never close a full ring
        turn = z + 0.13 * np.sin(ang + 0.9) + 0.13 * n
        cross = z - 0.16 * np.sin(ang - 0.4) + 0.12 * fbm(co, 1.4, 2, 28)
        broken = smooth(-0.30, 0.30, fbm(co * (1, 1, 0.5), 1.5, 2, 29))
        out = 0.052 * np.cos((turn + 0.25) * 25) * bell(turn, -0.25, 0.14) * broken
        out += 0.040 * np.cos((cross + 0.22) * 23) * bell(cross, -0.20, 0.17) * (1 - broken)
        out += 0.034 * np.cos((cross - 0.14) * 17) * bell(cross, 0.14, 0.17) * smooth(0.45, -0.45, y)
        # flatter up inside the upper sleeve, in front only, so it can't push through that sleeve's
        # creases; the back must stay full, as a bend brings it out into view
        inside = smooth(0.06, 0.26, z) * smooth(-0.35, -0.58, y)
        return out * (1 - 0.8 * inside) - 0.060 * inside + 0.012 * fbm(co, 1.3, 2, 25)

    def spare(co, normal):
        return 0.42 + 0.45 * bell(co[:, 2], -0.30, 0.15)

    def grease(co, normal):
        return smooth(-0.12, -0.42, co[:, 2] + 0.10 * fbm(co, 3, 3, 27)) * 0.85

    co, faces, normal = shell(part, lat, shape, folds, spare, PUFF, 31, worn_cotton(3, grease=grease), tail=0.030,
                              row_step=5, density={"T": 0.35})
    cuff(part)


def cuff(part):
    """The cuff band: plain doubled cloth, stitched top and bottom, black with grease at the edge."""
    h, r = 0.578, 0.21
    ring = []
    for cx, cy, start in ((-(h - r), -(h - r), 180), ((h - r), -(h - r), 270), ((h - r), (h - r), 0), (-(h - r), (h - r), 90)):
        for t in np.linspace(start, start + 90, 16):
            ring.append((cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))))
    ring = np.array(ring + ring[:1])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    nu, total = 380, s[-1]
    at = np.linspace(0, total, nu + 1)
    xy = np.stack([np.interp(at, s, ring[:, c]) for c in (0, 1)], 1)
    out = unit(np.concatenate([xy - np.clip(xy, -(h - r), h - r), np.zeros((nu + 1, 1))], 1))[:, :2]
    prof = np.array([(-0.04, -0.375), (0.004, -0.385), (0.026, -0.402), (0.030, -0.450), (0.030, -0.500), (0.022, -0.532),
                     (0.000, -0.546), (-0.040, -0.544), (-0.070, -0.525), (-0.074, -0.42)])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    nv = 34
    fine = np.linspace(0, t[-1], nv + 1)
    prof = np.stack([np.interp(fine, t, prof[:, c]) for c in (0, 1)], 1)
    for _ in range(3):
        prof[1:-1] = (prof[:-2] + prof[1:-1] * 2 + prof[2:]) / 4
    grid = np.zeros((nu + 1, nv + 1, 3))
    grid[:, :, :2] = xy[:, None] + out[:, None] * prof[None, :, :1]
    grid[:, :, 2] = prof[None, :, 1]
    flat = grid.reshape(-1, 3)
    n = np.repeat(np.concatenate([out, np.zeros((nu + 1, 1))], 1), nv + 1, 0)
    z = flat[:, 2]
    outer = np.tile(np.interp(fine, [0, t[2], t[5], t[6], t[-1]], [1, 1, 1, 0, 0]), nu + 1)
    gather = np.sin(np.repeat(at, nv + 1) * 55 + 4 * fbm(flat, 2, 2, 71)) * smooth(-0.44, -0.39, z)
    line = bell(z, -0.418, 0.007) + bell(z, -0.510, 0.007)
    bump = 0.008 * fbm(flat, 5, 3, 72) + 0.004 * gather - 0.007 * line
    # seam where the band overlaps itself, under the button
    lap = np.repeat(at, nv + 1) - at[0]
    lapped = smooth(0.075, 0.068, np.abs(flat[:, 0] + 0.10)) * (flat[:, 1] > 0) * outer
    del lap
    flat = flat + n * ((bump + 0.016 * lapped) * outer)[:, None]
    flat[:, 2] += 0.010 * fbm(flat * (1, 1, 0), 2.2, 2, 73)
    flat[-(nv + 1):] = flat[: nv + 1]
    ids = np.arange(len(flat)).reshape(nu + 1, nv + 1)
    grease = np.clip(0.55 + 0.45 * smooth(-0.43, -0.53, z) + 0.35 * fbm(flat, 3, 3, 74), 0, 1)
    col = CLOTH[None] * (0.92 - 0.25 * np.clip(line, 0, 1))[:, None] * (1 - grease[:, None] * np.array([0.68, 0.71, 0.75]))
    face = quads(ids)[:, ::-1]
    part.add_dense(flat, face, col, 0.80 - 0.28 * grease)
    g = flat.reshape(nu + 1, nv + 1, 3)
    part.add_grid(g[np.ix_(pick(nu + 1, 6), np.array([0, 5, 8, 14, 20, 23, 26, 30, 34]))][:, ::-1])
    rng = np.random.default_rng(75)
    normal = np.repeat(np.concatenate([out, np.zeros((nu + 1, 1))], 1)[:, None], nv + 1, 1)
    for want in (-0.418, -0.510):
        j = int(np.argmin(np.abs(prof[: nv // 2 + 4, 1] - want)))
        stitches(part, g[:, j], normal[:, j], rng)
    button(part, np.array([-0.10, 0.578 + 0.052, -0.462]), np.array([0, 1.0, 0.03]), np.array([0, 0, 1.0]), 0.042)


PUFF = 4.0
PAD = 0.030  # how far the pads stand over the stitch lines
BUILD = {"UpperTorso": upper_torso, "LowerTorso": lower_torso, "RightUpperArm": right_upper_arm,
         "RightLowerArm": right_lower_arm}


# --- the bake -----------------------------------------------------------------------------------


def dense_object(part):
    co = np.concatenate([d[0] for d in part.dense])
    at, faces = 0, []
    for d in part.dense:
        faces.append(d[1] + at)
        at += len(d[0])
    obj = mesh_object("Dense", co, np.concatenate(faces))
    for name, index in (("Col", None), ("Data", None)):
        layer = obj.data.color_attributes.new(name, "FLOAT_COLOR", "POINT")
        if name == "Col":
            weave = np.concatenate([d[6] for d in part.dense])
            rgba = np.concatenate([np.concatenate([d[2] for d in part.dense]), weave[:, None]], 1)
        else:
            rgba = np.stack([np.concatenate([d[i] for d in part.dense]) for i in (3, 4, 5)] + [np.ones(len(co))], 1)
        layer.data.foreach_set("color", rgba.astype(np.float32).ravel())
    log(f"dense {len(co)} verts")
    return obj


def dense_material(obj):
    """Vertex colours carry the big picture; the shader adds the weave and its flecks."""
    mat = bpy.data.materials.new("Dense")
    nt = mat.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    col, data, geo = new("ShaderNodeVertexColor"), new("ShaderNodeVertexColor"), new("ShaderNodeNewGeometry")
    col.layer_name, data.layer_name = "Col", "Data"
    fleck = new("ShaderNodeTexNoise")
    fleck.inputs["Scale"].default_value = 42
    fleck.inputs["Detail"].default_value = 3
    link(geo.outputs["Position"], fleck.inputs["Vector"])

    def wave(axis, scale):
        w = new("ShaderNodeTexWave")
        w.bands_direction = axis
        w.inputs["Scale"].default_value = scale
        w.inputs["Distortion"].default_value = 1.6
        w.inputs["Detail"].default_value = 2
        w.inputs["Detail Scale"].default_value = 3
        link(geo.outputs["Position"], w.inputs["Vector"])
        return w

    def math_node(op, a, b):
        m = new("ShaderNodeMath")
        m.operation = op
        for socket, value in zip(m.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                link(value, socket)
        return m.outputs[0]

    # a cotton twill: threads crossing at about 60 a stud, the finest the map can hold
    weave = math_node("MULTIPLY", wave("Z", 19).outputs["Fac"], wave("DIAGONAL", 19).outputs["Fac"])
    height = math_node("ADD", math_node("MULTIPLY", weave, 0.45), fleck.outputs["Fac"])
    height = math_node("MULTIPLY", height, col.outputs["Alpha"])
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.006
    link(height, bump.inputs["Height"])
    gain = math_node("ADD", math_node("MULTIPLY", math_node("SUBTRACT", height, math_node("MULTIPLY", col.outputs["Alpha"], 1.0)), 0.16), 1.0)
    shade = new("ShaderNodeVectorMath")
    shade.operation = "SCALE"
    link(col.outputs["Color"], shade.inputs[0])
    link(gain, shade.inputs["Scale"])
    diffuse, emit, out = new("ShaderNodeBsdfDiffuse"), new("ShaderNodeEmission"), new("ShaderNodeOutputMaterial")
    link(bump.outputs["Normal"], diffuse.inputs["Normal"])
    obj.data.materials.append(mat)

    def use(which):
        if which == "surface":
            link(diffuse.outputs[0], out.inputs["Surface"])
        else:
            link(shade.outputs[0] if which == "color" else data.outputs["Color"], emit.inputs["Color"])
            link(emit.outputs[0], out.inputs["Surface"])

    return use


def bake(low, dense):
    use = dense_material(dense)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    mat = bpy.data.materials.new("Low")
    low.data.materials.append(mat)
    target = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.nodes.active = target
    for o in scene.objects:
        o.select_set(False)
    dense.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    out = {}
    for name, kind, view, samples in (("color", "EMIT", "color", 4), ("data", "EMIT", "data", 2),
                                      ("normal", "NORMAL", "surface", 8), ("ao", "AO", "surface", 48)):
        use(view)
        image = bpy.data.images.new(name, SIZE, SIZE, float_buffer=True, alpha=False)
        image.colorspace_settings.name = "Non-Color"
        target.image = image
        scene.cycles.samples = samples
        start = time.time()
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=0.035, max_ray_distance=0.09,
                            margin=4, use_clear=True, normal_space="TANGENT")
        a = np.empty(SIZE * SIZE * 4, np.float32)
        image.pixels.foreach_get(a)
        out[name] = a.reshape(SIZE, SIZE, 4)[:, :, :3].astype(float)
        log(f"bake {name} {time.time() - start:.0f} s")
    return out


def fill(maps):
    """Pixels no ray landed on (under a button's rim, between the islands), or that caught the back of
    something (the quilting under the collar), take the maps round them, so none shows as a black speck."""
    seen = ((maps["data"][:, :, 0] > 0) & (maps["normal"][:, :, 2] > 0.55)).astype(float)
    for name, image in maps.items():
        levels = [(image * seen[..., None], seen)]
        while len(levels[-1][1]) > 1:
            c, w = levels[-1]
            n = len(w) // 2
            c = c.reshape(n, 2, n, 2, 3).sum((1, 3))
            w = w.reshape(n, 2, n, 2).sum((1, 3))
            some = np.maximum(w, 1e-9)
            levels.append((c / some[..., None] * (w > 0)[..., None], (w > 0).astype(float)))
        whole = levels[-1][0]
        for c, w in reversed(levels[:-1]):
            whole = np.where(w[..., None] > 0, c, whole.repeat(2, 0).repeat(2, 1))
        maps[name] = whole


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def save(name, rgba):
    path = os.path.join(WORK, f"{PIECE}_{name}.png")
    image = bpy.data.images.new(name + "_out", SIZE, SIZE, alpha=rgba.shape[2] == 4)
    image.colorspace_settings.name = "Non-Color"
    if rgba.shape[2] == 4:
        image.alpha_mode = "CHANNEL_PACKED"
    full = np.ones((SIZE, SIZE, 4), np.float32)
    full[:, :, : rgba.shape[2]] = np.clip(rgba, 0, 1)
    image.pixels.foreach_set(full.ravel())
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()


def main():
    os.makedirs(WORK, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    start = time.time()
    part = Part()
    BUILD[PIECE](part)
    low = build_low(part, PIECE)
    dense = dense_object(part)
    maps = bake(low, dense)
    fill(maps)
    ao = maps["ao"][:, :, :1]
    # contact shade only: sunk stitch lines and undersides, never a baked light
    color = srgb(maps["color"] * (0.55 + 0.45 * np.clip(ao, 0, 1) ** 1.2))
    rough, metal, tint = (maps["data"][:, :, i:i + 1] for i in range(3))
    save("color", np.concatenate([color, tint], 2))
    save("normal", maps["normal"])
    save("rough", np.repeat(np.clip(rough + 0.05 * (1 - ao), 0.3, 1), 3, 2))
    save("metal", np.repeat(metal, 3, 2))
    bpy.data.objects.remove(dense)
    low.data.materials.clear()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, f"{PIECE}.blend"), compress=True)
    log(f"done in {time.time() - start:.0f} s")


main()
