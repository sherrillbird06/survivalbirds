"""Real brickwork for the sculpt pipeline (part_lib): every brick is its own worn block, laid in bond.

A wall is a list of Faces, each a straight run seen from outside. At an outer corner the courses take turns:
one face shows a brick's side, the other its end, and the next course swaps, so there is no seam. Openings cut the
bricks they meet, and their reveals show the cut ends.

  sculpt     every brick a rounded, chipped, slightly crooked block; mortar raked back behind them
  game mesh  the wall's skin with each bed joint a real groove, so corners and openings have a broken edge

Sizes: 250 x 120 x 65 mm bricks with 10 mm joints, at 1 stud = 0.28 m.
"""

import math

import numpy as np
import part_lib as L
from part_lib import E, Part, bmesh, bpy, hexes, soft, step

LONG, TALL, THICK, JOINT = 0.893, 0.232, 0.429, 0.036
PITCH, COURSE = LONG + JOINT, TALL + JOINT
RAKED = 0.036  # how far the mortar stands back
ROUND = 0.030  # what a corner has lost


def span(bricks):
    """The length of a wall `bricks` long."""
    return bricks * PITCH - JOINT


class Face:
    """A run from p to q (x, y), its outside on the right hand. `ends`: "x" an outer corner, "v" an inner one.
    openings = [(u0, u1, first course, last course + 1)]; `clip(z)` -> (u0, u1) trims it (a gable)."""

    def __init__(self, p, q, courses, ends="xx", openings=(), first=0, clip=None, turn=0, reveal=0.42):
        self.p, self.q = np.asarray(p, float), np.asarray(q, float)
        self.long = float(np.linalg.norm(self.q - self.p))
        self.way = (self.q - self.p) / self.long
        self.into = np.array([-self.way[1], self.way[0]])
        self.first, self.last, self.ends, self.openings, self.clip, self.turn, self.reveal = first, first + courses, ends, openings, clip, turn, reveal

    def at(self, u, d, z):
        """u along, d in from the face, z up -> x, y, z"""
        u, d, z = np.broadcast_arrays(np.asarray(u, float), d, z)
        flat = self.p + u[..., None] * self.way + d[..., None] * self.into
        return np.concatenate([flat, z[..., None]], axis=-1)

    def row(self, k):
        """The bricks of course k: [(u0, u1)]"""
        odd = (k + self.turn) % 2
        a, b = ((THICK + JOINT) if e == "x" and not odd else 0.0 for e in self.ends)
        free = self.long - a - b
        if free < 0.07:  # the bricks round both corners fill this course
            return []
        count = (free + JOINT) / PITCH
        whole = int(count + 0.02)
        rest = (count - whole) * PITCH - JOINT
        sizes = [LONG] * whole
        if "x" not in self.ends and odd:
            sizes = [LONG / 2 - JOINT / 2] + sizes[:-1] + [LONG / 2 - JOINT / 2] + ([rest] if rest > 0.12 else [])
        elif rest > 0.12:
            sizes = [rest] + sizes if odd else sizes + [rest]
        stretch = (free - JOINT * (len(sizes) - 1)) / sum(sizes)
        out, u = [], a
        for s in sizes:
            out.append((u, u + s * stretch))
            u = out[-1][1] + JOINT
        for u0, u1, k0, k1 in self.openings:
            if k0 <= k < k1:
                out = [piece for s, e in out for piece in ((s, min(e, u0)), (max(s, u1), e)) if piece[1] - piece[0] > 0.07]
        if self.clip:
            low, high = self.clip((k + 0.5) * COURSE)
            out = [(max(s, low), min(e, high)) for s, e in out if min(e, high) - max(s, low) > 0.07]
        return out


def grid(size):
    """Where a brick's block is cut along one side: close at the edges, where it wears."""
    inner = max(1, round((size - 0.12) / 0.10))
    return np.concatenate([[0, 0.022], np.linspace(0.06, size - 0.06, inner + 1), [size - 0.022, size]]) if size > 0.16 else np.linspace(0, size, 5)


def block(size):
    """The skin of a box without its back: vertices in 0..size, quads facing out. Front at d = 0."""
    us, ds, zs = grid(size[0]), np.array([0, 0.022, 0.06, 0.20, size[1]] if size[1] > 0.2 else [0, 0.012, 0.03, size[1]]), grid(size[2])
    verts, quads = [], []

    def sheet(a, b, make, flip):
        base = sum(len(v) for v in verts)
        g = np.array([[make(p, q) for q in b] for p in a], float)
        verts.append(g.reshape(-1, 3))
        for i in range(len(a) - 1):
            for j in range(len(b) - 1):
                q = [base + i * len(b) + j, base + (i + 1) * len(b) + j, base + (i + 1) * len(b) + j + 1, base + i * len(b) + j + 1]
                quads.append(q[::-1] if flip else q)

    sheet(us, zs, lambda u, z: (u, 0, z), False)
    for z, flip in ((0, True), (size[2], False)):
        sheet(us, ds, lambda u, d, z=z: (u, d, z), flip)
    for u, flip in ((0, False), (size[0], True)):
        sheet(ds, zs, lambda d, z, u=u: (u, d, z), not flip)
    return np.concatenate(verts), np.array(quads)


class Brickwork(Part):
    """faces = [Face]; marks(co, n) -> damp, rust, soot, broken and `four`, what paint is left (0..1)."""

    def __init__(self, name, coat, faces, marks=None, spalls=0.05, lost=(), **k):
        super().__init__(name, coat, None, voxel=None, paint=self.look, **k)
        self.faces, self.marks, self.spalls, self.lost = faces, marks, spalls, lost

    def look(self, co, n):
        out = dict(one=self.tone, two=self.hue, three=self.mortar)
        out.update(self.marks(co, n) if self.marks else {})
        out["broken"] = np.maximum(self.hurt, out.get("broken", 0))
        return out

    def bricks(self):
        rng = np.random.default_rng(self.seed)
        for face in self.faces:
            for k in range(face.first, face.last):
                for u0, u1 in face.row(k):
                    yield face, k, u0, u1, rng

    def form(self, coat):
        verts, quads, tone, hue, mortar, hurt, total = [], [], [], [], [], [], 0
        self.laid = []  # (face, course, u0, u1, the front's four corners and the block's, as the sculpt left them)

        def put(co, q, *values):
            nonlocal total
            verts.append(co)
            quads.append(q + total)
            for store, v in zip((tone, hue, mortar, hurt), values):
                store.append(np.broadcast_to(np.asarray(v, float), len(co)))
            total += len(co)

        for face, k, u0, u1, rng in self.bricks():
            size = np.array([u1 - u0, THICK, TALL])
            co, q = block(size)
            half = size / 2
            p = co - half
            r = 0.020 + 0.016 * rng.random() + 0.020 * np.clip(soft(co + rng.uniform(0, 50, 3), 5.0, 1, 3) + 0.1, 0, 1)
            inner = np.clip(p, -(half - r[:, None]), half - r[:, None])
            inner[:, 1] = np.where(p[:, 1] > 0, np.maximum(inner[:, 1], p[:, 1]), inner[:, 1])  # its back stays put
            away = p - inner
            far = np.linalg.norm(away, axis=1, keepdims=True)
            p = np.where(far > 1e-9, inner + away / np.maximum(far, 1e-9) * np.minimum(far, r[:, None]), p)
            bad = np.zeros(len(p))
            for _ in range(rng.poisson(0.55)):  # knocks on its edges
                spot = half * (rng.uniform(-1, 1), -1, rng.choice((-1, 1)))
                reach = rng.uniform(0.05, 0.16)
                near = np.clip(1 - np.linalg.norm((p - spot) * (0.7, 1, 1.2), axis=1) / reach, 0, 1)
                p[:, 1] += near * reach * 0.45
                p[:, 2] -= np.sign(spot[2]) * near * reach * 0.35
                bad = np.maximum(bad, step(0.05, 0.3, near))
            middle = face.at((u0 + u1) / 2, 0, (k + 0.5) * COURSE)
            weak = self.spalls * (1 + 5 * math.exp(-middle[2] / 0.9)) + sum(0.8 * math.exp(-(((middle - c) / w) ** 2).sum()) for c, w in self.lost)
            if rng.random() < weak:  # frost has taken its face
                depth = rng.uniform(0.04, 0.09) * step(-0.35, 0.15, soft(p + rng.uniform(0, 50, 3), 2.2, 2, 3))
                p[:, 1] += depth * (p[:, 1] < -half[1] + 0.07)
                bad = np.maximum(bad, step(0.015, 0.04, depth))
            a, b = rng.normal(0, 0.006, 2)
            p = p + np.stack([p[:, 2] * a, p[:, 0] * b, -p[:, 0] * a], axis=1)
            p = p + half + (u0, rng.normal(0, 0.007), k * COURSE + JOINT / 2 + rng.normal(0, 0.003))
            put(face.at(p[:, 0], p[:, 1], p[:, 2]), q, rng.beta(2.2, 2.2), rng.random(), 0, bad)
            front = p[: len(grid(size[0])) * len(grid(size[2]))].reshape(-1, len(grid(size[2])), 3)
            at = lambda i, front=front: np.array([front[i, i], front[-1 - i, i], front[-1 - i, -1 - i], front[i, -1 - i]])  # noqa: E731
            self.laid.append((face, k, u0, u1, at(1), at(0)))

        def bed(face, make, a, b, flip=False):
            """A sheet of mortar, raked and rubbed."""
            na, nb = max(2, round((a[1] - a[0]) / 0.055)), max(2, round((b[1] - b[0]) / 0.045))
            s, t = (g.ravel() for g in np.meshgrid(np.linspace(*a, na), np.linspace(*b, nb), indexing="ij"))
            co = make(s, t, 0 * s)
            co = make(s, t, RAKED + 0.012 * soft(co, 3.0, 9, 3) + 0.010 * soft(co, 14.0, 11, 2))
            i, j = (g.ravel() for g in np.meshgrid(np.arange(na - 1), np.arange(nb - 1), indexing="ij"))
            at = i * nb + j
            q = np.stack([at, at + nb, at + nb + 1, at + 1], axis=1)
            if face.clip:
                low, high = np.array([face.clip(z) for z in t]).T
                q = q[((s >= low) & (s <= high))[q].all(axis=1)]
            used, q = np.unique(q, return_inverse=True)  # a loose point past the gable would stretch the bake's cage
            q = q.reshape(-1, 4)
            put(co[used], q[:, ::-1] if flip else q, 0.5, 0.5, 1, 0)

        for face in self.faces:
            holes = sorted({v for o in face.openings for v in o[:2]})
            tails = (RAKED if face.ends[0] == "x" else -RAKED, face.long - (RAKED if face.ends[1] == "x" else -RAKED))
            cuts = [tails[0], *holes, tails[1]]
            for a, b in zip(cuts, cuts[1:]):
                spans = [(face.first, face.last)]
                for u0, u1, k0, k1 in face.openings:
                    if u0 <= (a + b) / 2 <= u1:
                        spans = [s for lo, hi in spans for s in ((lo, min(hi, k0)), (max(lo, k1), hi)) if s[1] > s[0]]
                for lo, hi in spans:
                    bed(face, lambda u, z, d, f=face: f.at(u, d, z), (a, b), (lo * COURSE, hi * COURSE))
            for u0, u1, k0, k1 in face.openings:
                bed(face, lambda d, z, r, f=face, u=u0: f.at(u - r, d, z), (0.05, THICK), (k0 * COURSE, k1 * COURSE))
                bed(face, lambda d, z, r, f=face, u=u1: f.at(u + r, d, z), (0.05, THICK), (k0 * COURSE, k1 * COURSE), True)
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(np.concatenate(verts).tolist(), [], np.concatenate(quads).tolist())
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(coat)
        bpy.context.view_layer.update()
        self.tone, self.hue, self.mortar, self.hurt = (np.concatenate(s) for s in (tone, hue, mortar, hurt))
        corners = [(f.at(u, 0, f.first * COURSE), f.at(u, 0, f.last * COURSE)) for f in self.faces if not f.clip for u, e in ((0, f.ends[0]), (f.long, f.ends[1])) if e == "x"]
        corners += [(f.at(u, 0, o[2] * COURSE), f.at(u, 0, o[3] * COURSE)) for f in self.faces for o in f.openings for u in o[:2]]
        self.edges = np.array(corners) if corners else np.zeros((0, 2, 3))
        return obj

    def real_mesh(self, high):
        """`real`: every brick stands in the game mesh, chipped and set as it was sculpted, ten triangles each, on a
        sheet of mortar. Its sides go down to the mortar, or all the way in where a corner or an opening shows them."""
        bm = bmesh.new()

        def quad(points, away):
            a, b, c = points[1] - points[0], points[2] - points[0], points[3] - points[0]
            n = np.cross(a, b) + np.cross(b, c)
            bm.faces.new([bm.verts.new(p) for p in (points if n @ away > 0 else points[::-1])])

        out = lambda face: -np.array([*face.into, 0])  # noqa: E731
        for face, k, u0, u1, top, foot in self.laid:
            near = lambda a, b: abs(a - b) < 0.01  # noqa: E731
            beside = [o for o in face.openings if o[2] <= k < o[3]]
            over = [o for o in face.openings if o[0] < u1 and o[1] > u0]
            shown = (
                any(k == o[3] for o in over),
                any(near(u1, o[0]) for o in beside) or (near(u1, face.long) and face.ends[1] == "x"),
                any(k + 1 == o[2] for o in over),
                any(near(u0, o[1]) for o in beside) or (near(u0, 0) and face.ends[0] == "x"),
            )
            world = lambda p: face.at(p[..., 0], p[..., 1], p[..., 2])  # noqa: E731, B023
            quad(world(top), out(face))
            for i, deep in enumerate(shown):
                j = (i + 1) % 4
                low = foot[[j, i]].copy()
                low[:, 1] = THICK if deep else RAKED + 0.014
                points = world(np.concatenate([top[[i, j]], low]))
                quad(points, points.mean(axis=0) - world(np.append(foot[:, [0, 1, 2]].mean(axis=0)[[0]], [0.2, foot[:, 2].mean()])))
        for face in self.faces:
            holes = sorted({v for o in face.openings for v in (o[0] - RAKED, o[1] + RAKED)})
            stops = [(RAKED if face.ends[0] == "x" else 0.0), *holes, face.long - (RAKED if face.ends[1] == "x" else 0.0)]
            for a, b in zip(stops, stops[1:]):
                spans = [(face.first, face.last)]
                for u0, u1, k0, k1 in face.openings:
                    if u0 <= (a + b) / 2 <= u1:
                        spans = [s for lo, hi in spans for s in ((lo, min(hi, k0)), (max(lo, k1), hi)) if s[1] > s[0]]
                steps = np.linspace(a, b, max(1, math.ceil((b - a) / 1.0)) + 1)
                if face.clip:  # up a gable: course by course from where the slope starts
                    for lo, hi in spans:
                        full = [k for k in range(lo, hi) if face.clip((k + 1) * COURSE) == (0.0, face.long)]
                        cut = full[-1] + 1 if full else lo
                        for k in range(cut, hi):
                            (l0, r0), (l1, r1) = face.clip(k * COURSE), face.clip((k + 1) * COURSE)
                            low = [(max(a, l0), k), (min(b, r0), k), (min(b, r1), k + 1), (max(a, l1), k + 1)]
                            if low[1][0] - low[0][0] > 0.05 and low[2][0] - low[3][0] > 0.05:
                                quad([face.at(u, RAKED, z * COURSE) for u, z in low], out(face))
                    spans = [(lo, min([hi, *(k for k in range(lo, hi) if face.clip((k + 1) * COURSE) != (0.0, face.long))])) for lo, hi in spans]
                    spans = [s for s in spans if s[1] > s[0]]
                for lo, hi in spans:
                    for p, q in zip(steps, steps[1:]):
                        quad([face.at(u, RAKED, z * COURSE) for u, z in ((p, lo), (q, lo), (q, hi), (p, hi))], out(face))
            for u0, u1, k0, k1 in face.openings:
                for u, way in ((u0 - RAKED, 1), (u1 + RAKED, -1)):
                    for z0, z1 in zip(range(k0, k1, 4), [*range(k0, k1, 4)][1:] + [k1]):  # in steps: `clean` takes a lone square for a crumb
                        quad([face.at(u, d, z * COURSE) for d, z in ((RAKED, z0), (THICK, z0), (THICK, z1), (RAKED, z1))], way * np.array([*face.way, 0]))
        mesh = bpy.data.meshes.new(self.name + "_Low")
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
        bm.to_mesh(mesh)
        bm.free()
        low = bpy.data.objects.new(self.name + "_Low", mesh)
        bpy.context.scene.collection.objects.link(low)
        bpy.context.view_layer.update()
        return low

    def game_mesh(self, form):
        bm = bmesh.new()

        def quad(*points):
            points = [p for i, p in enumerate(points) if np.linalg.norm(p - points[i - 1]) > 1e-6]
            if len(points) > 2:
                bm.faces.new([bm.verts.new(p) for p in points])

        for face in self.faces:
            rows = []  # (z, how far in): a groove at every bed joint
            for k in range(face.first, face.last):
                rows += [(k * COURSE, ROUND), (k * COURSE + 0.034, 0.0), ((k + 1) * COURSE - 0.034, 0.0)]
            rows.append((face.last * COURSE, ROUND))
            sign = [1 if e == "x" else -1 for e in face.ends]
            jambs = sorted({v for o in face.openings for v in o[:2]})

            def cut(u, side, d):
                """A jamb's edge: rounded like a corner, notched at the joints."""
                return u - side * (ROUND if d == 0 else d)

            for (z0, d0), (z1, d1) in zip(rows, rows[1:]):
                course = int((z0 + z1) / 2 / COURSE)
                open_ = [o for o in face.openings if o[2] <= course < o[3]]
                stops = sorted({v for o in open_ for v in o[:2]})
                ends = []
                for d, z in ((d0, z0), (d1, z1)):
                    low, high = face.clip(z) if face.clip else (None, None)
                    first = low if face.clip else sign[0] * (ROUND if d == 0 and face.ends[0] == "x" else d)
                    last = high if face.clip else face.long - sign[1] * (ROUND if d == 0 and face.ends[1] == "x" else d)
                    ends.append((first, last))
                marks = [None] + [u for u in jambs if not face.clip] + [None]
                for i, (a, b) in enumerate(zip(marks, marks[1:])):
                    if a is not None and b is not None and any(o[0] <= (a + b) / 2 <= o[1] for o in open_):
                        continue
                    at = []
                    for (first, last), d in zip(ends, (d0, d1)):
                        left = first if a is None else cut(a, -1, d) if a in stops else a
                        right = last if b is None else cut(b, 1, d) if b in stops else b
                        at.append((left, right))
                    quad(face.at(at[0][0], d0, z0), face.at(at[0][1], d0, z0), face.at(at[1][1], d1, z1), face.at(at[1][0], d1, z1))
                for o in open_:
                    for u, side in ((o[0], 1), (o[1], -1)):
                        edge = [[face.at(cut(u, side, d), d, z), face.at(u - side * d, max(d, ROUND), z), face.at(u - side * d, face.reveal, z)] for d, z in ((d0, z0), (d1, z1))]
                        for i in range(2):
                            points = [edge[0][i], edge[0][i + 1], edge[1][i + 1], edge[1][i]]
                            quad(*(points if side > 0 else points[::-1]))
                if not face.clip and face.ends[1] == "x":  # the corner's own small face, on to the next run
                    after = next((f for f in self.faces if not f.clip and np.allclose(f.p, face.q) and f.first <= course < f.last), None)
                    if after:
                        quad(face.at(ends[0][1], d0, z0), after.at(ROUND if d0 == 0 else d0, d0, z0), after.at(ROUND if d1 == 0 else d1, d1, z1), face.at(ends[1][1], d1, z1))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        mesh = bpy.data.meshes.new(self.name + "_Low")
        bm.to_mesh(mesh)
        bm.free()
        low = bpy.data.objects.new(self.name + "_Low", mesh)
        bpy.context.scene.collection.objects.link(low)
        bpy.context.view_layer.update()
        return low


GROUT, RENDER = 6, 7  # what `kind` says besides the four glazes 0-3


class Tiling(Part):
    """Glazed tiles stuck on a wall one by one. `base(bm, cell)` is the wall itself, the game mesh. panels =
    [(Face, foot, rows, pattern(i, j) -> glaze 0-3 or None where it has fallen)]; sheets = [(corner, along, up, kind)]
    are the wall's other skins, seen from along x up."""

    def __init__(self, name, coat, base, panels, sheets, marks, pitch=0.36, stand=0.035, **k):
        super().__init__(name, coat, base, voxel=None, paint=self.look, **k)
        self.panels, self.sheets, self.marks, self.pitch, self.stand = panels, sheets, marks, pitch, stand

    def look(self, co, n):
        out = dict(one=self.tone, two=self.kind)
        out.update(self.marks(co, n))
        out["broken"] = np.maximum(self.hurt, out.get("broken", 0))
        return out

    def form(self, coat):
        verts, quads, tone, kind, hurt, total = [], [], [], [], [], 0
        rng = np.random.default_rng(self.seed)

        def put(co, q, *values):
            nonlocal total
            verts.append(co)
            quads.append(q + total)
            for store, v in zip((tone, kind, hurt), values):
                store.append(np.broadcast_to(np.asarray(v, float), len(co)))
            total += len(co)

        def sheet(corner, along, up, what, comb):
            corner, along, up = (np.asarray(v, float) for v in (corner, along, up))
            up, end = up if up.ndim == 2 else (up, up)  # its height may change on the way
            a, b = np.linalg.norm(along), np.linalg.norm(up)
            na, nb = max(2, round(a / 0.05)), max(2, round(b / 0.05))
            s, t = (g.ravel() for g in np.meshgrid(np.linspace(0, 1, na), np.linspace(0, 1, nb), indexing="ij"))
            out = np.cross(along, up) / (a * b)
            co = corner + s[:, None] * along + t[:, None] * (up + s[:, None] * (end - up))
            rise = 0.012 * soft(co, 1.4, 3, 4) + (0.012 * np.sin(t * b * 42 + 2 * soft(co, 0.8, 5, 2)) if comb else 0)
            co = co + out * rise[:, None]
            i, j = (g.ravel() for g in np.meshgrid(np.arange(na - 1), np.arange(nb - 1), indexing="ij"))
            at = i * nb + j
            put(co, np.stack([at, at + nb, at + nb + 1, at + 1], axis=1), 0.5, what / 8, 0)

        for face, z0, rows, pattern in self.panels:
            count = round(face.long / self.pitch)
            wide = face.long / count
            sheet(face.at(0, self.stand, z0), np.append(face.way * face.long, 0), (0, 0, rows * self.pitch), GROUT, True)
            for i in range(count):
                for j in range(rows):
                    glaze = pattern(i, j)
                    if glaze is None:
                        continue
                    size = np.array([wide - 0.022, 0.06, self.pitch - 0.022])
                    co, q = block(size)
                    p = co - size / 2
                    bad = np.zeros(len(p))
                    if rng.random() < 0.16:  # a corner knocked off
                        spot = size / 2 * (rng.choice((-1, 1)), -1, rng.choice((-1, 1)))
                        near = np.clip(1.25 - np.linalg.norm((p - spot) * (1, 0.4, 1), axis=1) / rng.uniform(0.07, 0.17), 0, 1)
                        p[:, 1] += 0.03 * step(0.2, 0.4, near)
                        bad = step(0.15, 0.35, near)
                    p[:, 1] += 0.010 * np.clip(np.abs(p[:, 0] / size[0] * 2) - 0.75, 0, 1) + 0.010 * np.clip(np.abs(p[:, 2] / size[2] * 2) - 0.75, 0, 1)
                    a, b, c = rng.normal(0, (0.011, 0.012, 0.012))
                    p = p + np.stack([p[:, 2] * a, p[:, 0] * b + p[:, 2] * c, -p[:, 0] * a], axis=1)
                    p = p + size / 2 + ((i * wide) + 0.011, rng.normal(0, 0.004), z0 + j * self.pitch + 0.011)
                    put(face.at(p[:, 0], p[:, 1], p[:, 2]), q, rng.beta(2, 2), glaze / 8, bad)
        for corner, along, up, what in self.sheets:
            sheet(corner, along, up, what, False)
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(np.concatenate(verts).tolist(), [], np.concatenate(quads).tolist())
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(coat)
        bpy.context.view_layer.update()
        self.tone, self.kind, self.hurt = (np.concatenate(v) for v in (tone, kind, hurt))
        self.edges = np.array([(f.at(u, 0, z0), f.at(u, 0, z0 + rows * self.pitch)) for f, z0, rows, _ in self.panels for u in (0, f.long)])
        return obj


def tiles(glazes=("#ABA696", "#707E69", "#38383A", "#6A3F3A"), wash="#8D9A90"):
    """Glazed ceramic, its grout, and the painted render beside it."""

    def make(name, seed):
        k = L.Coat(name, seed)
        ridge, cavity, damp, moss, _ = k.attribute("Wear")
        shade, kind, _, held, _ = k.attribute("Paint")
        broken, _, rust, soot, _ = k.attribute("Hurt")
        white, sage, coal, wine, body, grout, night = hexes(*glazes, "#A08A6E", "#77705F", "#35322B")
        at = lambda i, a, b: k.ramp(kind, (i - 0.5) / 8 - 0.004, (i - 0.5) / 8 + 0.004, a, b)  # noqa: E731
        glaze = k.mix(at(1, 0, 1), white, sage)
        glaze = k.mix(at(2, 0, 1), glaze, coal)
        glaze = k.mix(at(3, 0, 1), glaze, wine)
        bare = at(6, 0, 1)
        wall = at(7, 0, 1)
        glazed = k.math("SUBTRACT", 1.0, bare)
        glaze = k.mix(1.0, glaze, k.ramp(shade, 0, 1, 0.80, 1.14), "MULTIPLY")
        glaze = k.mix(1.0, glaze, k.ramp(k.noise(2.2, 8), 0.3, 0.7, 0.86, 1.10), "MULTIPLY")
        craze = k.ramp(k.math("ABSOLUTE", k.math("SUBTRACT", k.noise(9, 3), 0.5)), 0.010, 0.0)  # crackle in the glaze
        glaze = k.mix(k.mul(craze, k.ramp(k.noise(1.1, 4), 0.45, 0.6), 0.55), glaze, night)
        film = k.mul(k.ramp(k.noise(3, 8, (1, 1, 0.4)), 0.35, 0.75), 0.45)
        glaze = k.mix(film, glaze, hexes("#807863")[0])
        torn = k.mul(k.ramp(k.add(broken, k.mul(k.math("SUBTRACT", k.noise(12, 5), 0.5), 0.5)), 0.42, 0.52), glazed)
        color = k.mix(torn, glaze, k.mix(1.0, body, k.ramp(k.noise(14, 6), 0.3, 0.7, 0.75, 1.12), "MULTIPLY"))
        scan = k.grey(k.scan("dirty_concrete", "diff", 5.0))
        mortar = k.mix(1.0, grout, k.ramp(k.noise(5, 9), 0.28, 0.72, 0.58, 1.22), "MULTIPLY")
        mortar = k.mix(1.0, mortar, k.ramp(scan, 0.05, 0.45, 0.72, 1.2), "MULTIPLY")
        k.raise_by(k.mul(bare, k.noise(16, 7)), 0.03)
        k.raise_by(k.mul(torn, k.noise(17, 5)), 0.02)
        k.raise_by(k.mul(glazed, k.noise(1.8, 2)), 0.010)
        painted, wear = L.coat_of_paint(k, mortar, hexes(wash)[0], k.mul(held, wall), 2.2, grain=1.1)
        color = k.mix(bare, color, painted)
        weep = k.ramp(k.add(rust, k.mul(k.math("SUBTRACT", k.noise(4, 7, (1, 1, 0.18)), 0.5), 0.5)), 0.30, 0.95)
        color = k.mix(k.mul(weep, 0.7), color, hexes("#6B4A33")[0])
        wet = k.ramp(k.add(damp, k.mul(k.math("SUBTRACT", k.noise(1.6, 8, (1, 1, 0.45)), 0.5), 0.8)), 0.30, 0.85)
        color = k.mix(k.mul(wet, 0.75), color, k.mix(1.0, color, hexes("#776F5E")[0], "MULTIPLY"))
        color = k.mix(k.mul(soot, k.ramp(k.noise(2.4, 7), 0.3, 0.7, 0.3, 1.0), 0.7), color, night)
        color = k.mix(k.mul(cavity, 0.55), color, night)
        grown = k.ramp(k.add(moss, k.mul(k.math("SUBTRACT", k.noise(6, 8), 0.5), 0.9)), 0.46, 0.62)
        color = k.mix(k.mul(grown, 0.9), color, k.mix(k.ramp(k.noise(19, 4), 0.35, 0.65), *hexes("#474F31", "#6A7046")))
        k.raise_by(k.mul(grown, k.noise(24, 5)), 0.05)
        gloss = k.add(0.30, k.mul(film, 0.7), k.mul(torn, 0.5), k.mul(soot, 0.3))
        rough = k.mix(bare, gloss, k.math("SUBTRACT", 0.92, k.mul(wear, 0.16)))
        return k.finish(color, k.math("MINIMUM", k.add(k.grey(rough), k.mul(grown, 0.4)), 0.95))

    return make


def brick(tones=("#857A66", "#B3A78D"), odd="#94705A", heart="#A3927A", mortar="#8A8375", paint=None, under=None, picture=None, ink="#2B2A28", grain=1.4):
    """A coat for Brickwork. Paint = each brick's shade, its hue, mortar, how much paint is left. `picture` =
    (path, low, high): black lettering brushed on the wall that looks along -y (Part.deck's first channel says where)."""

    def make(name, seed):
        k = L.Coat(name, seed)
        ridge, cavity, damp, moss, _ = k.attribute("Wear")
        shade, hue, bed, held, _ = k.attribute("Paint")
        broken, _, rust, soot, _ = k.attribute("Hurt")
        dark, pale, burnt, raw, lime, night = hexes(*tones, odd, heart, mortar, "#3A362D")
        skin = k.mix(shade, dark, pale)
        skin = k.mix(k.ramp(hue, 0.84, 0.93, 0.0, 0.75), skin, burnt)
        skin = k.mix(k.ramp(hue, 0.16, 0.06, 0.0, 0.45), skin, tuple(c * 0.55 for c in dark))
        scan = k.grey(k.scan("dirty_concrete", "diff", 5.0))
        skin = k.mix(1.0, skin, k.ramp(scan, 0.05, 0.45, 0.70, 1.22), "MULTIPLY")
        skin = k.mix(1.0, skin, k.ramp(k.noise(3.4, 8), 0.3, 0.7, 0.78, 1.16), "MULTIPLY")
        grit, gritc = k.cells(34.0)  # sand in it
        skin = k.mix(k.mul(k.ramp(k.grey(gritc), 0.62, 0.70), k.ramp(grit, 0.45, 0.25), 0.5), skin, night)
        pits = k.mul(k.ramp(k.cells(15.0)[0], 0.20, 0.10), k.ramp(k.noise(2.6, 4), 0.50, 0.60))
        skin = k.mix(k.mul(pits, 0.75), skin, night)
        joint = k.mix(1.0, lime, k.ramp(k.noise(2.2, 9), 0.3, 0.7, 0.62, 1.18), "MULTIPLY")
        joint = k.mix(k.mul(k.ramp(k.grey(gritc), 0.45, 0.75), 0.4), joint, night)
        color = k.mix(bed, skin, joint)
        torn = k.ramp(k.add(broken, k.mul(k.math("SUBTRACT", k.noise(11, 5), 0.5), 0.6)), 0.42, 0.55)
        fresh = k.mix(1.0, raw, k.ramp(k.noise(13, 7), 0.3, 0.7, 0.68, 1.15), "MULTIPLY")
        color = k.mix(torn, color, fresh)
        whole = k.math("SUBTRACT", 1.0, torn)
        k.raise_by(k.noise(26, 5), 0.014)
        k.raise_by(k.mul(scan, whole), 0.012)
        k.raise_by(pits, -0.022)
        k.raise_by(k.mul(bed, k.noise(19, 5)), 0.022)
        k.raise_by(k.mul(torn, k.noise(12, 7)), 0.045)
        wear = None
        if under:  # an older coat, seen where the last one went
            color, wear = L.coat_of_paint(k, color, hexes(under)[0], k.mul(k.add(held, k.mul(k.ramp(held, 0.0, 0.15), 0.22)), k.math("SUBTRACT", 1.0, k.mul(broken, 0.9))), 3.1 + seed % 3, grain=grain)
        if paint:
            color, wear = L.coat_of_paint(k, color, hexes(paint)[0], k.mul(held, k.math("SUBTRACT", 1.0, broken)), 1.3 + seed % 4, grain=grain)
            color = k.mix(k.mul(bed, 0.55), color, night)  # dirt in the joints, upright ones too: without it painted brick reads as boards
        if picture:
            words = k.mul(k.picture(*picture), k.attribute("Deck")[0])
            words = k.mul(words, k.ramp(k.noise(7, 7), 0.30, 0.46, 0.35, 1.0), k.math("SUBTRACT", 1.0, k.mul(bed, 0.45)), whole)
            color = k.mix(k.mul(words, 0.92), color, hexes(ink)[0])
        weep = k.ramp(k.add(rust, k.mul(k.math("SUBTRACT", k.noise(4, 7, (1, 1, 0.18)), 0.5), 0.5)), 0.30, 0.95)
        color = k.mix(k.mul(weep, 0.7), color, hexes("#6B4A33")[0])
        wet = k.ramp(k.add(damp, k.mul(k.math("SUBTRACT", k.noise(1.6, 8, (1, 1, 0.45)), 0.5), 0.8)), 0.30, 0.85)
        color = k.mix(k.mul(wet, 0.80), color, k.mix(1.0, color, hexes("#726A5A")[0], "MULTIPLY"))
        salt = k.mul(k.ramp(k.noise(1.3, 9), 0.55, 0.68), k.ramp(wet, 0.15, 0.45), k.ramp(wet, 0.9, 0.6))  # white where the damp dries out
        color = k.mix(k.mul(salt, 0.38), color, hexes("#BDB5A4")[0])
        color = k.mix(k.mul(soot, k.ramp(k.noise(2.4, 7), 0.3, 0.7, 0.3, 1.0), 0.7), color, night)
        color = k.mix(k.mul(cavity, 0.45), color, night)
        grown = k.ramp(k.add(moss, k.mul(k.math("SUBTRACT", k.noise(6, 8), 0.5), 0.9)), 0.46, 0.62)
        color = k.mix(k.mul(grown, 0.9), color, k.mix(k.ramp(k.noise(19, 4), 0.35, 0.65), *hexes("#474F31", "#6A7046")))
        k.raise_by(k.mul(grown, k.noise(24, 5)), 0.05)
        rough = k.math("SUBTRACT", k.ramp(scan, 0.05, 0.5, 0.96, 0.84), k.mul(wet, 0.16))
        if wear is not None:
            rough = k.math("SUBTRACT", rough, k.mul(wear, 0.16))
        return k.finish(color, k.add(rough, k.mul(grown, 0.12)))

    return make
