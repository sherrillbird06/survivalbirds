"""Ivy as real geometry: vines grown up a wall face from roots at its foot (wandering, branching,
steering round doors and window openings, fanning out under the eaves), clothed in modelled leaves
(each a lobed blade with a raised middle, not an alpha card), thick woody stems where they leave
the ground. Leaves are coloured from a small painted atlas (`leaf_atlas`), opaque.

Works in a wall's own frame (build_benchmark.Fr): u across, v up, h out of the wall.
"""

import math

import numpy as np
from mathutils import Vector

# leaf outline, unit size: x across, y from the stalk to the tip; the middle is raised
LEAF = [(0.0, 0.0), (-0.3, 0.06), (-0.5, 0.3), (-0.36, 0.46), (-0.22, 0.6), (0.0, 1.0), (0.22, 0.6), (0.36, 0.46), (0.5, 0.3), (0.3, 0.06)]
LEAF_SMALL = [(0.0, 0.0), (-0.45, 0.28), (-0.26, 0.58), (0.0, 1.0), (0.26, 0.58), (0.45, 0.28)]
CENTRE = (0.0, 0.42)
GRID = 4  # leaf atlas cells per side

# (r, g, b) leaf colours and how often each comes up: evergreen ivy, dark and waxy, a few young
# light leaves, the odd one yellowing or turned red
# the atlas's 16 leaf colours: 11 greens (dark and waxy, a few young and light), then yellowing,
# red and brown ones for the odd turned leaf and for dead leaves on floors
CELLS = [
    (80, 108, 56), (70, 96, 50), (92, 120, 62), (76, 104, 54), (66, 92, 48), (86, 114, 60),
    (104, 130, 66), (98, 124, 62), (60, 86, 44), (110, 132, 70), (88, 110, 58),
    (142, 140, 78), (150, 102, 64), (126, 100, 66), (110, 84, 56), (138, 116, 74),
]
GREEN = list(range(11))


def leaf_atlas(size=512, seed=7):
    """GRID x GRID leaf cells, one colour family each: a soft gradient from the stalk, a pale
    midrib and side veins, a little mottling. Returns an (h, w, 4) float array, row 0 at the bottom."""
    rng = np.random.default_rng(seed)
    img = np.ones((size, size, 4))
    cell = size // GRID
    yy, xx = np.mgrid[0:cell, 0:cell]
    fx = (xx + 0.5) / cell - 0.5  # -0.5..0.5 across
    fy = (yy + 0.5) / cell  # 0 (stalk) .. 1 (tip)
    for k in range(GRID * GRID):
        base = np.array(CELLS[k], dtype=float) / 255.0
        base = base * rng.uniform(0.92, 1.08)
        shade = 0.82 + 0.25 * fy - 0.12 * np.abs(fx) * 2
        mid = np.exp(-(fx / 0.02) ** 2) * (fy < 0.92)
        veins = np.zeros_like(fx)
        for vy, ang in ((0.18, 0.9), (0.32, 0.75), (0.48, 0.55)):
            for side in (-1, 1):
                # a vein from the midrib out toward a lobe
                t = (fy - vy) - np.abs(fx) * math.tan(ang)
                veins = np.maximum(veins, np.exp(-(t / 0.018) ** 2) * (np.sign(fx) == side) * (np.abs(fx) < 0.42))
        mottle = rng.normal(0, 0.035, fx.shape)
        col = base[None, None, :] * shade[..., None] * (1 + mottle[..., None])
        col = col * (1 - 0.35 * mid[..., None] - 0.22 * veins[..., None]) + (base * 1.55)[None, None, :] * (0.35 * mid[..., None] + 0.22 * veins[..., None])
        r, c = divmod(k, GRID)
        img[r * cell : (r + 1) * cell, c * cell : (c + 1) * cell, :3] = np.clip(col, 0, 1)
    return img


def cell_uv(k, x, y, inset=0.06):
    r, c = divmod(k, GRID)
    s = 1.0 / GRID
    return (c * s + (inset + (x + 0.5) * (1 - 2 * inset)) * s, r * s + (inset + y * (1 - 2 * inset)) * s)


class Vine:
    def __init__(self, pts, gen):
        self.pts = pts  # [(u, v, age)]
        self.gen = gen


def grow(width, top_at, blocked, roots, reach, rng, step=0.32, branch=0.07, max_gen=4, root_u=None):
    """Vines on a face `width` wide whose top edge is at v = top_at(u). `blocked(u, v)` is True
    inside openings the ivy goes round. `reach` (studs up from the foot) is how high the main
    stems get; branches go less far. Returns [Vine]."""
    vines = []
    stack = []
    for k in range(roots):
        u = root_u[k] if root_u else rng.uniform(0.4, width - 0.4)
        stack.append((u, 0.05, rng.gauss(0, 0.15), reach * rng.uniform(0.7, 1.15), 0, 0.0))
    while stack:
        u, v, heading, limit, gen, age = stack.pop()
        pts = [(u, v, age)]
        stuck = 0
        spreading = 0
        while v < limit and len(pts) < 400:
            heading += rng.gauss(0, 0.3)
            if not spreading:
                heading *= 0.93  # pulled back toward up
            nu, nv = u + math.sin(heading) * step, v + math.cos(heading) * step
            if blocked(nu, nv):
                # round the opening: sideways, toward whichever side is nearer clear wall
                heading = math.copysign(1.35, heading if abs(heading) > 0.05 else rng.choice((-1, 1)))
                nu, nv = u + math.sin(heading) * step, v + math.cos(heading) * step * 0.3
                stuck += 1
                if blocked(nu, nv) or stuck > 14:
                    break
            else:
                stuck = 0
            if nu < 0.15 or nu > width - 0.15:
                heading = -heading
                continue
            if nv > top_at(nu) - 0.4:
                # under the eaves: fan out along them for a while, then stop
                if spreading == 0:
                    heading = rng.choice((-1, 1)) * rng.uniform(1.3, 1.55)
                spreading += 1
                nv = min(nv, top_at(nu) - 0.4)
                if spreading > rng.randint(6, 26):
                    break
            u, v = nu, nv
            age += step
            pts.append((u, v, age))
            if gen < max_gen and rng.random() < branch * (1.4 if gen == 0 else 1.0):
                side = rng.choice((-1, 1))
                stack.append((u, v, heading + side * rng.uniform(0.5, 1.2), v + (limit - v) * rng.uniform(0.5, 1.0), gen + 1, age))
        if len(pts) > 2:
            vines.append(Vine(pts, gen))
    return vines


def leaves_on(fr, vines, rng, add, group, mat, density=3.2, blocked_hard=None, max_h=0.55, size=(0.34, 0.78)):
    """Leaves along the vines: `density` per step of vine, alternate sides, most close to the wall
    and a few standing well out, tips hanging. `add(group, mat, pts, uvs)` takes each blade."""
    n = fr.n
    count = 0
    for vine in vines:
        pts = vine.pts
        total = pts[-1][2]
        for i in range(1, len(pts)):
            u0, v0, a0 = pts[i - 1]
            u1, v1, a1 = pts[i]
            k = int(density) + (1 if rng.random() < density - int(density) else 0)
            for _ in range(k):
                t = rng.random()
                u, v, age = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, a0 + (a1 - a0) * t
                du, dv = u1 - u0, v1 - v0
                ln = math.hypot(du, dv) or 1.0
                side = rng.choice((-1, 1))
                lat = (rng.random() ** 1.5) * 0.5 * side
                lu, lv = u + (-dv / ln) * lat, v + (du / ln) * lat + rng.uniform(-0.1, 0.1)
                if blocked_hard and blocked_hard(lu, lv):
                    continue
                young = max(0.0, 1.0 - (total - age) / 2.5)  # near the growing tip
                s = rng.uniform(*size) * (1.0 - 0.45 * young)
                h = 0.05 + (rng.random() ** 2.2) * max_h
                base = fr.p(lu, lv, h)
                # tip direction in the wall's plane: hanging, with spread
                roll = math.pi + rng.gauss(0, 0.95)
                if young > 0.5:
                    roll = math.atan2(-du, dv) + rng.gauss(0, 0.6)  # new leaves point along the shoot
                tdir = fr.u * math.sin(roll) + Vector((0, 0, 1)) * math.cos(roll)
                pitch = rng.uniform(0.15, 0.85)  # the blade lifts off the wall
                tip = (tdir * math.cos(pitch) + n * math.sin(pitch)).normalized()
                sdir = n.cross(tdir).normalized()
                normal = sdir.cross(tip).normalized()
                if normal.dot(n) < 0:
                    normal = -normal
                outline = LEAF if s > 0.7 else LEAF_SMALL
                cellk = rng.choice(GREEN) if rng.random() < 0.95 else rng.randrange(11, GRID * GRID)
                cx, cy = CENTRE
                centre = base + sdir * (cx * s) + tip * (cy * s) + normal * (0.07 * s)
                ring = [base + sdir * (x * s) + tip * (y * s) for x, y in outline]
                cuv = cell_uv(cellk, cx, cy)
                ruv = [cell_uv(cellk, x, y) for x, y in outline]
                m = len(ring)
                for j in range(m):
                    a_, b_ = ring[j], ring[(j + 1) % m]
                    tri = [centre, a_, b_]
                    uvs = [cuv, ruv[j], ruv[(j + 1) % m]]
                    if (a_ - centre).cross(b_ - a_).dot(normal) < 0:
                        tri, uvs = [centre, b_, a_], [cuv, ruv[(j + 1) % m], ruv[j]]
                    add(group, mat, [tuple(p) for p in tri], uvs)
                count += 1
    return count


def stems(fr, vines, tube, group, mat, woody=3.0):
    """Woody stems where they show: the first few studs of every root vine, thick at the ground."""
    for vine in vines:
        if vine.gen > 1:
            continue
        pts = vine.pts
        for i in range(1, len(pts)):
            u0, v0, a0 = pts[i - 1]
            u1, v1, a1 = pts[i]
            if a0 > woody * (1.0 if vine.gen == 0 else 0.4):
                break
            r0 = 0.03 + 0.09 * max(0.0, 1 - a0 / woody) * (1.0 if vine.gen == 0 else 0.5)
            r1 = 0.03 + 0.09 * max(0.0, 1 - a1 / woody) * (1.0 if vine.gen == 0 else 0.5)
            tube(group, mat, fr.p(u0, v0, 0.06 + r0), fr.p(u1, v1, 0.06 + r1), r0, r1, 4, smooth=True)
