"""Collapse and debris for the house kit: cut a built house back to a break surface (everything above
it is gone, so walls end in a ragged line, floors and roofs stop short, furniture up there is gone
with them), then cap the broken wall tops, hang snapped joists off the floor edges and heap the
rubble where it fell. Works on build_benchmark's mesh store, so it applies to any built group.
"""

import math

from mathutils import Vector


def hash2(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise2(x, y, cell, seed):
    gx, gy = x / cell, y / cell
    ix, iy = math.floor(gx), math.floor(gy)
    fx, fy = gx - ix, gy - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hash2(ix, iy, seed), hash2(ix + 1, iy, seed)
    c, d = hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Break:
    """The surface a house is cut back to: z_s(x, y), infinite outside the collapsed end. `side`
    is +1 for the +x end, -1 for the -x end; `depth` how far in it reaches; `low` how far down the
    worst (front) corner goes; `front` the y of the worst side (-d: the front)."""

    def __init__(self, house, side, depth, low, front=-1, seed=11):
        self.h, self.side, self.depth, self.low, self.front, self.seed = house, side, depth, low, front, seed
        self.top = house.ridge + 1.5
        self.xc = side * (house.w - depth)

    def amount(self, x, y):
        f = (x - self.xc) * self.side / self.depth
        if f <= 0:
            return 0.0
        d = self.h.d
        fy = (y * self.front + d) / (2 * d)  # 1 at the worst side, 0 at the other
        return smooth(f * 1.15) * (0.5 + 0.5 * smooth(fy))

    def z(self, x, y):
        a = self.amount(x, y)
        if a <= 0:
            return math.inf
        jag = (vnoise2(x, y, 1.3, self.seed) - 0.5) * 2.2 + (vnoise2(x, y, 0.45, self.seed + 3) - 0.5) * 0.8
        return self.top - (self.top - self.low) * a + jag * min(1.0, a * 3)

    def keep(self, p):
        return p[2] <= self.z(p[0], p[1])


def clip_group(meshes, group, keep, max_edge=0.7):
    """Removes every part of `group`'s meshes where keep(point) is False, splitting the faces that
    straddle the break into small triangles so the cut follows it."""
    for (g, mat), m in list(meshes.items()):
        if g != group:
            continue
        V, UV, F = m["v"], m["uv"], m["f"]
        nv, nuv, nf = [], [], []

        def emit(pts, uvs):
            base = len(nv)
            nv.extend(tuple(p) for p in pts)
            nuv.extend(uvs)
            nf.append(tuple(range(base, base + len(pts))))

        for f in F:
            pts = [Vector(V[i]) for i in f]
            uvs = [tuple(UV[i]) for i in f]
            flags = [keep(p) for p in pts]
            if all(flags):
                emit(pts, uvs)
                continue
            stack = [((pts[0], uvs[0]), (pts[k], uvs[k]), (pts[k + 1], uvs[k + 1])) for k in range(1, len(pts) - 1)]
            while stack:
                tri = stack.pop()
                ps = [t[0] for t in tri]
                us = [t[1] for t in tri]
                ins = [keep(p) for p in ps]
                if all(ins):
                    emit(ps, us)
                    continue
                lens = [(ps[(i + 1) % 3] - ps[i]).length for i in range(3)]
                i = max(range(3), key=lambda k: lens[k])
                if not any(ins):
                    probes = [(ps[0] + ps[1] + ps[2]) / 3] + [(ps[k] + ps[(k + 1) % 3]) / 2 for k in range(3)]
                    if lens[i] < max_edge * 4 and not any(keep(q) for q in probes):
                        continue
                if lens[i] < max_edge:
                    if keep((ps[0] + ps[1] + ps[2]) / 3):
                        emit(ps, us)
                    continue
                j = (i + 1) % 3
                k = (i + 2) % 3
                mp = (ps[i] + ps[j]) / 2
                mu = ((us[i][0] + us[j][0]) / 2, (us[i][1] + us[j][1]) / 2)
                stack.append(((ps[i], us[i]), (mp, mu), (ps[k], us[k])))
                stack.append(((mp, mu), (ps[j], us[j]), (ps[k], us[k])))
        m["v"], m["uv"], m["f"] = nv, nuv, nf


def rock(add, group, mat, c, size, rng, tile=3.0):
    """A broken lump: a box with its corners pushed about, as triangles."""
    sx, sy, sz = size
    yaw = rng.uniform(0, math.tau)
    co, si = math.cos(yaw), math.sin(yaw)
    corners = {}
    for ix in (-1, 1):
        for iy in (-1, 1):
            for iz in (-1, 1):
                x = ix * sx / 2 * rng.uniform(0.6, 1.1)
                y = iy * sy / 2 * rng.uniform(0.6, 1.1)
                z = iz * sz / 2 * rng.uniform(0.6, 1.1)
                corners[(ix, iy, iz)] = Vector((c[0] + x * co - y * si, c[1] + x * si + y * co, c[2] + z))
    faces = [
        ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)),
        ((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)),
        ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)),
    ]
    centre = Vector(c)
    for f in faces:
        q = [corners[k] for k in f]
        for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            n = (tri[1] - tri[0]).cross(tri[2] - tri[1])
            mid = (tri[0] + tri[1] + tri[2]) / 3
            t = tri if n.dot(mid - centre) >= 0 else (tri[0], tri[2], tri[1])
            add(group, mat, [tuple(p) for p in t], [(0, 0), (sx / tile, 0), (0, sz / tile)])


def heap(add, group, mat, x0, x1, y0, y1, height, base, cell=0.6):
    """A rubble mound over a rectangle: height(x, y) above base(x, y), skipped where it is ~0.
    Returns the cells' (x, y, top) for colliders and scattering."""
    nx, ny = max(2, int((x1 - x0) / cell)), max(2, int((y1 - y0) / cell))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
    H = [[height(x, y) for y in ys] for x in xs]
    tops = []
    for i in range(nx):
        for j in range(ny):
            hs = (H[i][j], H[i + 1][j], H[i + 1][j + 1], H[i][j + 1])
            if max(hs) < 0.05:
                continue
            pts = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            q = [(x, y, base(x, y) + h - (0.05 if h < 0.05 else 0)) for (x, y), h in zip(pts, hs)]
            add(group, mat, [q[0], q[1], q[2]], [(q[0][0] / 6, q[0][1] / 6), (q[1][0] / 6, q[1][1] / 6), (q[2][0] / 6, q[2][1] / 6)])
            add(group, mat, [q[0], q[2], q[3]], [(q[0][0] / 6, q[0][1] / 6), (q[2][0] / 6, q[2][1] / 6), (q[3][0] / 6, q[3][1] / 6)])
            tops.append(((pts[0][0] + pts[2][0]) / 2, (pts[0][1] + pts[2][1]) / 2, sum(hs) / 4))
    return tops
