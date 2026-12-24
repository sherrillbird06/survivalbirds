"""Opening up the sawn fretwork (whole-house review: the surrounds read as stamped relief; the
photo's frieze and apron are about 40% open). Each hole loop of a carving SVG is scaled about its
own centre as far as `grow` allows while every wooden web left between two holes, or between a hole
and the outline, stays at least `web` photo studs wide. Pure Python: Blender's Python has no
geometry library."""

import math


def _area(lp):
    return abs(sum(lp[i][0] * lp[i - 1][1] - lp[i - 1][0] * lp[i][1] for i in range(len(lp)))) / 2


def _centre(lp):
    a = cx = cy = 0.0
    for i in range(len(lp)):
        x0, y0 = lp[i - 1]
        x1, y1 = lp[i]
        c = x0 * y1 - x1 * y0
        a += c
        cx += (x0 + x1) * c
        cy += (y0 + y1) * c
    if abs(a) < 1e-12:
        return sum(p[0] for p in lp) / len(lp), sum(p[1] for p in lp) / len(lp)
    return cx / (3 * a), cy / (3 * a)


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def _cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) > 0) != (o(a, b, d) > 0) and (o(c, d, a) > 0) != (o(c, d, b) > 0)


def _bbox(lp, pad):
    xs = [p[0] for p in lp]
    ys = [p[1] for p in lp]
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def _near(b1, b2):
    return not (b1[2] < b2[0] or b2[2] < b1[0] or b1[3] < b2[1] or b2[3] < b1[1])


def _clear(lp, other, web):
    """True if loop lp keeps at least `web` from loop `other` and crosses none of its edges."""
    for p in lp:
        for i in range(len(other)):
            if _seg_dist(p, other[i - 1], other[i]) < web:
                return False
    for p in other:
        for i in range(len(lp)):
            if _seg_dist(p, lp[i - 1], lp[i]) < web:
                return False
    for i in range(len(lp)):
        for j in range(len(other)):
            if _cross(lp[i - 1], lp[i], other[j - 1], other[j]):
                return False
    return True


def _scaled(lp, f):
    cx, cy = _centre(lp)
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in lp]


def open_up(loops, grow, web, steps=(1.0, 0.85, 0.7, 0.55, 0.4, 0.25, 0.1)):
    """loops: [outline, hole, hole, ...] (the outline is the biggest). Returns the loops with each
    hole grown by up to `grow` (linear factor), largest safe step first. Holes are grown one at a
    time, each checked against the outline, the holes already grown and the ones not grown yet, so
    two neighbours never close the web between them."""
    if grow <= 1.0 or len(loops) < 2:
        return loops
    outer = max(loops, key=_area)
    current = [lp for lp in loops if lp is not outer]
    order = sorted(range(len(current)), key=lambda k: _area(current[k]), reverse=True)
    obox = _bbox(outer, 0)
    for k in order:
        h = current[k]
        for s in steps:
            cand = _scaled(h, 1.0 + (grow - 1.0) * s)
            bb = _bbox(cand, web)
            if _near(bb, obox) and not _clear(cand, outer, web):
                continue
            if any(m != k and _near(bb, _bbox(current[m], 0)) and not _clear(cand, current[m], web) for m in range(len(current))):
                continue
            current[k] = cand
            break
    return [outer] + current


def open_fraction(loops):
    outer = max(loops, key=_area)
    return sum(_area(lp) for lp in loops if lp is not outer) / _area(outer)
