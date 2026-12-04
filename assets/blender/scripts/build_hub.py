"""The Undercroft and Haven, built to the benchmark street's standard (brief section 6) and the owner's
station references (docs/references/2026-12-04-undercroft/, spec 2026-12-04-undercroft-station-design).

The Undercroft (HubService, Config/Hub: a 180 x 56 x 26 station hall, platforms at 0, a 16-wide track
bed 4 down the middle, a 48-long tunnel off each end). Every piece sits over HubService's greybox,
which stays as the colliders; HubService hangs the fluorescent strips (housing, diffuser, light).
Blender x is Roblox -X and Blender y is Roblox Z: the hall-frame pieces are symmetric in x.
  Hall          the station: a flat concrete ceiling on deep cross-beams with ribs between, ochre-clad
                columns on dark plinths, cream tile over a dark dado, enamel name boards, a wide yellow
                tactile edge, ballast, rails and sleepers, cable runs, end walls round the tunnel portals
  Tunnel        one tunnel from its mouth (x 0) to its end (x 48): a rounded tiled lining with a dark
                lower band and ribs, vents, cables on brackets, dead bulkhead lamps, the track
  Collapse      the east tunnel's end fallen in: earth, lining slabs and rubble (the tunnel's frame)
  BrickFront    the old surface station's brick front along the north wall: arched bays over the
                stalls, round-headed windows (lit, dark or boarded), pilasters, a corbelled cornice
  CanopyBay     a fluted cast-iron column with ornate brackets and 36 of glazed roof over the market
  Pendant       a warm enamel shade on a rod (HubService's bulb hangs in it)
  Bench, Bin, ClockPost (ClockFace, HourHand, MinuteHand apart on each side), DangerSign, FencePanel
  Barricade     the west tunnel shut with scrap sheets, timber and sandbags, cut to the tunnel's arch
  Stairwell     the east stairs up: tiled risers, nosings, handrails, the dark way out at the top
  TrainCar      the dead train in the bed, its doors open, lived in: curtains, mattresses, a stove
  StallSupplies, StallGuns, StallFence, StallRepairs    counters, shelves and stock under the arches
  StashLocker, Wardrobe, Workbench    the south platform's stations
  FireDrum      an oil drum for a fire (HubService keeps the flame and the light)
  MedicCorner, WardenDesk, Kitchen, DrawingBoard, Laundry, Bedroll, TarpTent    lived-in dressing
Haven, on the surface (Sites.haven):
  ScrapWall     26 of the compound's wall: posts, corrugated sheets, a sandbag foot, barbed wire
  HavenGate     a timber gate frame with a lamp and a board over it
  HatchHouse    the shed over the hatch down to the Undercroft
  LampPost      a timber post with a bulb on a bracket

    blender -b --factory-startup --python assets/blender/scripts/build_hub.py -- .
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))
sys.argv = [sys.argv[0], "--", ROOT]

import build_benchmark as B  # noqa: E402
import build_town as T  # noqa: E402

Z = Vector((0, 0, 1))
rng = random.Random(5150)
for _m, _t in (("Tile", 4), ("PlatformTile", 4), ("Vault", 8), ("Plaster", 8), ("Ballast", 6), ("Plank", 6), ("Tin", 6),
               ("Lining", 4), ("Dado", 4), ("Ochre", 3), ("Tactile", 2), ("Earth", 8), ("Rubble", 4)):
    B.TILE[_m] = _t

L, W, H = 180.0, 56.0, 26.0
BED, DEPTH = 16.0, 4.0


def blk(g, mat, x0, x1, y0, y1, z0, z1, yaw=0.0):
    B.block(g, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), yaw=yaw)


def tube(g, mat, a, b, r, sides=6):
    B.tube(g, mat, tuple(a), tuple(b), r, r, sides)


def quad(g, mat, pts, inside):
    T.quad(g, mat, [tuple(p) for p in pts], tuple(inside))


def flat(g, mat, x0, x1, y0, y1, z, up=True):
    quad(g, mat, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (x0, y0, z - 10 if up else z + 10))


def vwall(g, mat, x0, x1, y, z0, z1, toward):
    """A wall face along x at y, facing toward the sign of `toward` in y."""
    quad(g, mat, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (x0, y - toward * 10, z0))


def xwall(g, mat, x, y0, y1, z0, z1, toward):
    quad(g, mat, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], (x - toward * 10, y0, z0))


def plank_wall(g, mat, a, b, z0, z1, width=0.7, gap=0.06, thick=0.12, out=None):
    """Planks standing between a and b (on the ground plane), out along `out`."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    n = int(d.length / width)
    out = Vector(out) if out is not None else d.cross(Z).normalized()
    for k in range(n):
        c = a + d * ((k + 0.5) / n)
        top = z1 - rng.uniform(0, 0.4)
        T.obox(g, mat, Vector((c.x, c.y, (z0 + top) / 2)), d.normalized() * (d.length / n / 2 - gap / 2), out * thick / 2, Vector((0, 0, (top - z0) / 2)))


def corrugated(g, mat, origin, u, v, lu, lv, pitch=0.5, depth=0.12, rust=0.0):
    """A corrugated sheet: lu along u, lv along v (its ribs run along v), out along u x v."""
    o, u, v = Vector(origin), Vector(u).normalized(), Vector(v).normalized()
    n = u.cross(v).normalized()
    k = 0
    x = 0.0
    while x < lu - 1e-4:
        x1 = min(lu, x + pitch / 2)
        h0 = depth if k % 2 == 0 else 0.0
        h1 = depth - h0
        m = "Rust" if rng.random() < rust else mat
        pts = [o + u * x + n * h0, o + u * x1 + n * h1, o + u * x1 + v * lv + n * h1, o + u * x + v * lv + n * h0]
        B.add(g, m, [tuple(p) for p in pts], [(x / 2, 0), (x1 / 2, 0), (x1 / 2, lv / 2), (x / 2, lv / 2)])
        B.add(g, m, [tuple(p) for p in pts[::-1]], [(0, 0), (1, 0), (1, 1), (0, 1)])
        x = x1
        k += 1


def tube_in(g, mat, a, c, r0, r1, sides=8):
    """B.tube facing inward (the inside of a shade)."""
    a, c = Vector(a), Vector(c)
    ax = (c - a).normalized()
    up = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    s_ = ax.cross(up).normalized()
    t_ = ax.cross(s_).normalized()
    for k in range(sides):
        q0, q1 = k * math.tau / sides, (k + 1) * math.tau / sides
        p0 = a + (s_ * math.cos(q0) + t_ * math.sin(q0)) * r0
        p1 = a + (s_ * math.cos(q1) + t_ * math.sin(q1)) * r0
        p2 = c + (s_ * math.cos(q1) + t_ * math.sin(q1)) * r1
        p3 = c + (s_ * math.cos(q0) + t_ * math.sin(q0)) * r1
        B.add(g, mat, [tuple(p) for p in (p3, p2, p1, p0)], [(0, 1), (1, 1), (1, 0), (0, 0)])


def ribbon(g, mat, a, b, w, normal):
    """A flat strip from a to b, w wide, seen from both sides (wires and bars seen face on)."""
    a, b, n = Vector(a), Vector(b), Vector(normal).normalized()
    side = (b - a).cross(n).normalized() * (w / 2)
    pts = [a - side, b - side, b + side, a + side]
    quad(g, mat, pts, tuple(a + n * 5))
    quad(g, mat, pts, tuple(a - n * 5))


def glass(g, P, outline, cell=None):
    """A pane through the (u, v) points of `outline` (a convex fan from its first point), the
    benchmark's glass atlas cell stretched over it; P(u, v) gives the 3D point."""
    cell = cell or B.GLASS["grimy"]
    us = [u for u, _ in outline]
    vs = [v for _, v in outline]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    a, b, c2, d = cell

    def uv(u, v):
        return (a + (u - u0) / (u1 - u0) * (c2 - a), b + (v - v0) / (v1 - v0) * (d - b))

    for i in range(1, len(outline) - 1):
        tri_ = [outline[0], outline[i], outline[i + 1]]
        B.add(g, "Glass", [tuple(P(u, v)) for u, v in tri_], [uv(u, v) for u, v in tri_])


def opening_outline(cu, hw, bottom, spring, round_, n=12):
    """A window or door's (u, v) outline, counter-clockwise from its bottom left."""
    pts = [(cu - hw, bottom), (cu + hw, bottom)]
    if round_:
        pts += [(cu + hw * math.cos(k * math.pi / n), spring + hw * math.sin(k * math.pi / n)) for k in range(n + 1)]
    else:
        pts += [(cu + hw, spring), (cu - hw, spring)]
    return pts


def wall_with_openings(g, mat, P, u0, u1, v0, v1, openings, depth=0.35, n=12):
    """A wall face on a plane, built round its openings: P(u, v, d) is the point at u along the wall,
    v up it and d into it (the face at d = 0). openings: (cu, hw, bottom, spring, round), a
    semicircular head on `spring` when round. Reveals run `depth` deep (none when 0)."""
    ops = sorted(openings)
    edges = [u0]
    for cu, hw, *_ in ops:
        edges += [cu - hw, cu + hw]
    edges.append(u1)

    def face(pts):
        quad(g, mat, [P(u, v, 0) for u, v in pts], P(pts[0][0], pts[0][1], 10))

    for i in range(0, len(edges), 2):
        a, b = edges[i], edges[i + 1]
        if b - a > 1e-3:
            face([(a, v0), (b, v0), (b, v1), (a, v1)])
    for cu, hw, bottom, spring, round_ in ops:
        lft, rgt = cu - hw, cu + hw
        lo, hi = max(bottom, v0), min(spring, v1)
        if bottom > v0:
            face([(lft, v0), (rgt, v0), (rgt, min(bottom, v1)), (lft, min(bottom, v1))])
        arc = [(cu + hw * math.cos(math.pi - k * math.pi / n), spring + hw * math.sin(math.pi - k * math.pi / n)) for k in range(n + 1)]
        if spring < v1:
            if round_:
                for (ua, va), (ub, vb) in zip(arc, arc[1:]):
                    face([(ua, va), (ub, vb), (ub, v1), (ua, v1)])
            else:
                face([(lft, spring), (rgt, spring), (rgt, v1), (lft, v1)])
        if depth <= 0:
            continue
        if hi > lo:
            quad(g, mat, [P(lft, lo, 0), P(lft, hi, 0), P(lft, hi, depth), P(lft, lo, depth)], P(lft - 10, lo, 0))
            quad(g, mat, [P(rgt, lo, 0), P(rgt, hi, 0), P(rgt, hi, depth), P(rgt, lo, depth)], P(rgt + 10, lo, 0))
        if bottom > v0:
            quad(g, mat, [P(lft, bottom, 0), P(rgt, bottom, 0), P(rgt, bottom, depth), P(lft, bottom, depth)], P(cu, bottom - 10, 0))
        if spring < v1:
            if round_:
                for k, ((ua, va), (ub, vb)) in enumerate(zip(arc, arc[1:])):
                    m = math.pi - (k + 0.5) * math.pi / n
                    quad(g, mat, [P(ua, va, 0), P(ub, vb, 0), P(ub, vb, depth), P(ua, va, depth)],
                         P(cu + (hw + 10) * math.cos(m), spring + (hw + 10) * math.sin(m), 0))
            else:
                quad(g, mat, [P(lft, spring, 0), P(rgt, spring, 0), P(rgt, spring, depth), P(lft, spring, depth)], P(cu, spring + 10, 0))


def ring(g, mat, P, cu, spring, r0, r1, proud, n=12, legs=0.0):
    """A band round an arch from r0 to r1 standing `proud` off the face (P(u, v, d) as above), its feet
    carried `legs` below the spring."""
    def arc(r):
        pts = [(cu + r * math.cos(math.pi - k * math.pi / n), spring + r * math.sin(math.pi - k * math.pi / n)) for k in range(n + 1)]
        if legs > 0:
            pts = [(cu - r, spring - legs)] + pts + [(cu + r, spring - legs)]
        return pts

    inner, outer, far = arc(r0), arc(r1), arc(r1 + 10)
    for k in range(len(inner) - 1):
        a0, a1, b0, b1 = inner[k], inner[k + 1], outer[k], outer[k + 1]
        quad(g, mat, [P(*a0, -proud), P(*a1, -proud), P(*b1, -proud), P(*b0, -proud)], P(*a0, 10))
        quad(g, mat, [P(*b0, -proud), P(*b1, -proud), P(*b1, 0), P(*b0, 0)], P(*inner[k], -proud / 2))
        quad(g, mat, [P(*a0, -proud), P(*a1, -proud), P(*a1, 0), P(*a0, 0)], P(*far[k], -proud / 2))


# ------------------------------------------------------------------ the station

BEAMS = [-80.0 + 16 * k for k in range(11)]
COLUMN_Y = 10.6
TUN_W, TUN_SPRING, TUN_LEN = 10.0, 2.0, 48.0  # the tunnel's half width, where its arch springs, its length
TUN_CROWN = TUN_SPRING + TUN_W


def hall(g):
    hw = W / 2
    # the ceiling: flat concrete on deep cross-beams over the columns, girders along the column rows,
    # ribs every 4 between
    flat(g, "Concrete", -L / 2, L / 2, -hw, hw, H, up=False)
    for x in BEAMS:
        blk(g, "Concrete", x - 1.2, x + 1.2, -hw, hw, H - 3, H)
    for s in (-1, 1):
        blk(g, "Concrete", -L / 2, L / 2, s * COLUMN_Y - 0.8, s * COLUMN_Y + 0.8, H - 3, H)
    for k in range(45):
        x = -88 + 4 * k
        if (x + 80) % 16 != 0:
            blk(g, "Concrete", x - 0.4, x + 0.4, -hw, hw, H - 1.2, H)
    # the columns: dark plinths, ochre cladding in three panels a face, steel bands
    for x in BEAMS:
        for s in (-1, 1):
            y = s * COLUMN_Y
            blk(g, "Plinth", x - 1.6, x + 1.6, y - 1.6, y + 1.6, 0, 1.2)
            blk(g, "Steel", x - 1.38, x + 1.38, y - 1.38, y + 1.38, 1.2, 1.5)
            blk(g, "Dark", x - 1.3, x + 1.3, y - 1.3, y + 1.3, 1.5, H - 3)
            for f in range(4):
                ang = f * math.pi / 2
                nx, ny = math.cos(ang), math.sin(ang)
                for k in range(3):
                    off = (k - 1) * (2.6 / 3)
                    c = Vector((x + nx * 1.33 - ny * off, y + ny * 1.33 + nx * off, (1.5 + H - 3.6) / 2))
                    T.obox(g, "Ochre", c, Vector((nx, ny, 0)) * 0.04, Vector((-ny, nx, 0)) * (2.6 / 6 - 0.05), Vector((0, 0, (H - 3.6 - 1.5) / 2)))
            blk(g, "Steel", x - 1.42, x + 1.42, y - 1.42, y + 1.42, H - 3.6, H - 3)
    # the walls: cream tile over a dark dado on the south; on the north only above the brick front;
    # the enamel name boards (HubService writes HAVEN CROSS on them)
    for s, z0 in ((-1, 0.0), (1, 14.0)):
        y = s * (hw - 0.02)
        if z0 == 0.0:
            vwall(g, "Dado", -L / 2, L / 2, y, 0, 4, -s)
            blk(g, "Trim", -L / 2, L / 2, y - 0.06, y + 0.06, 4, 4.3)
        vwall(g, "Tile", -L / 2, L / 2, y, max(z0, 4.3), H, -s)
        zb = 11.0 if s < 0 else 17.0
        for x in (-60.0, -20.0, 20.0, 60.0):
            blk(g, "Enamel", x - 7, x + 7, *sorted((s * (hw - 0.25), s * (hw - 0.05))), zb, zb + 2.4)
            blk(g, "Trim", x - 7.2, x + 7.2, *sorted((s * (hw - 0.3), s * (hw - 0.04))), zb - 0.2, zb)
            blk(g, "Trim", x - 7.2, x + 7.2, *sorted((s * (hw - 0.3), s * (hw - 0.04))), zb + 2.4, zb + 2.6)
    for _ in range(22):
        x = rng.uniform(-L / 2 + 2, L / 2 - 4)
        ln = rng.uniform(2, 8)
        vwall(g, "Grime", x, x + rng.uniform(0.6, 2.2), -(hw - 0.06), H - 3 - ln, H - 3, 1)
    for k, zc in enumerate((14.6, 15.1)):
        tube(g, "Cable", Vector((-L / 2, -(hw - 0.4 - k * 0.3), zc)), Vector((L / 2, -(hw - 0.4 - k * 0.3), zc)), 0.12, 5)
    for x in range(int(-L / 2) + 6, int(L / 2), 8):
        blk(g, "Steel", x - 0.15, x + 0.15, -hw, -(hw - 0.9), 14.2, 15.5)
    # the platforms: tiled tops, the wide yellow tactile strip, a coping over the edge, the edge face,
    # cables along the trench
    for s in (-1, 1):
        inner, outer = s * BED / 2, s * hw
        a, b = sorted((inner + s * 1.7, outer))
        flat(g, "PlatformTile", -L / 2, L / 2, a, b, 0.03)
        a, b = sorted((inner + s * 0.4, inner + s * 1.7))
        flat(g, "Tactile", -L / 2, L / 2, a, b, 0.05)
        a, b = sorted((inner - s * 0.15, inner + s * 0.4))
        blk(g, "EdgeTile", -L / 2, L / 2, a, b, -0.35, 0.05)
        vwall(g, "EdgeFace", -L / 2, L / 2, inner - s * 0.02, -DEPTH, -0.35, -s)
        for zc in (-1.3, -1.7):
            tube(g, "Cable", Vector((-L / 2, inner - s * 0.12, zc)), Vector((L / 2, inner - s * 0.12, zc)), 0.07, 5)
        for x in range(int(-L / 2) + 3, int(L / 2), 6):
            blk(g, "Steel", x - 0.08, x + 0.08, *sorted((inner - s * 0.25, inner)), -1.9, -1.1)
    # the bed: ballast, sleepers and rails
    flat(g, "Ballast", -L / 2, L / 2, -BED / 2, BED / 2, -DEPTH + 0.02)
    x = -L / 2 + 1.5
    while x < L / 2 - 1:
        blk(g, "Sleeper", x - 0.45, x + 0.45, -3.2, 3.2, -DEPTH, -DEPTH + 0.3, yaw=rng.uniform(-0.03, 0.03))
        x += 3.0
    for s in (-1, 1):
        blk(g, "Rail", -L / 2, L / 2, s * 2.4 - 0.15, s * 2.4 + 0.15, -DEPTH + 0.3, -DEPTH + 0.75)
        blk(g, "Rail", -L / 2, L / 2, s * 2.4 - 0.35, s * 2.4 + 0.35, -DEPTH + 0.3, -DEPTH + 0.4)
    # the end walls round the tunnel portals, a concrete surround, the platforms' ends in the portal
    for s in (-1, 1):
        def P(u, v, d, s=s):
            return (s * (L / 2 + d), u, v)
        wall_with_openings(g, "Tile", P, -hw, hw, 0.0, H, [(0.0, TUN_W, -DEPTH, TUN_SPRING, True)], depth=0)
        ring(g, "Concrete", P, 0.0, TUN_SPRING, TUN_W, TUN_W + 0.9, 0.15, n=16, legs=TUN_SPRING)
        for ys in (-1, 1):
            a, b = sorted((ys * BED / 2, ys * TUN_W))
            xwall(g, "EdgeFace", s * L / 2, a, b, -DEPTH, 0, s)


def tunnel_profile(n=16):
    """The lining's section (y, z) from the south foot over the crown to the north foot."""
    pts = [(-TUN_W, -DEPTH), (-TUN_W, 0.0), (-TUN_W, TUN_SPRING)]
    for k in range(1, n):
        a = math.pi - k * math.pi / n
        pts.append((TUN_W * math.cos(a), TUN_SPRING + TUN_W * math.sin(a)))
    pts += [(TUN_W, TUN_SPRING), (TUN_W, 0.0), (TUN_W, -DEPTH)]
    return pts


def outward(y, z):
    """The way out of the lining at (y, z): sideways on the walls, radial on the arch."""
    if z <= TUN_SPRING + 1e-6:
        return Vector((0, 1 if y > 0 else -1, 0))
    return Vector((0, y, z - TUN_SPRING)).normalized()


def tunnel(g):
    prof = tunnel_profile()
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
        mat = "Dado" if max(z0, z1) <= 0.01 else "Lining"
        o = outward((y0 + y1) / 2, (z0 + z1) / 2)
        mid = Vector((TUN_LEN / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        quad(g, mat, [(0, y0, z0), (TUN_LEN, y0, z0), (TUN_LEN, y1, z1), (0, y1, z1)], tuple(mid + o * 10))
    # ribs round the lining every 3
    for x in [3.0 * k for k in range(1, 16)]:
        X = Vector((x, 0, 0))
        dx = Vector((0.3, 0, 0))
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            o0, o1 = outward(y0, z0), outward(y1, z1)
            a0, b0 = Vector((0, y0, z0)), Vector((0, y1, z1))
            a, b = a0 - o0 * 0.22, b0 - o1 * 0.22
            mat = "Dado" if max(z0, z1) <= 0.01 else "Lining"
            quad(g, mat, [X + a - dx, X + a + dx, X + b + dx, X + b - dx], tuple(X + (a0 + b0) / 2 + o0 * 10))
            for sx in (-1, 1):
                quad(g, mat, [X + a0 + dx * sx, X + a + dx * sx, X + b + dx * sx, X + b0 + dx * sx], tuple(X + (a + b) / 2 - dx * sx * 10))
    # vents in rows high on the walls, seepage, cables on brackets, dead bulkhead lamps, a trough cover
    for s in (-1, 1):
        for zc in (3.6, 6.2):
            yc = s * (math.sqrt(TUN_W ** 2 - (zc - TUN_SPRING) ** 2) - 0.25)
            for k in range(16):
                x = 3.0 * k + 1.5
                quad(g, "Dark", [(x - 0.18, yc, zc - 0.12), (x + 0.18, yc, zc - 0.12), (x + 0.18, yc, zc + 0.12), (x - 0.18, yc, zc + 0.12)], (x, s * 20, zc))
        for _ in range(10):
            x = rng.uniform(1, TUN_LEN - 3)
            vwall(g, "Grime", x, x + rng.uniform(0.5, 1.8), s * (TUN_W - 0.03), -DEPTH, TUN_SPRING - rng.uniform(0, 1.5), -s)
        for zc in (0.55, 0.85, 1.15):
            tube(g, "Cable", Vector((0, s * (TUN_W - 0.35), zc)), Vector((TUN_LEN, s * (TUN_W - 0.35), zc)), 0.07, 5)
        for x in range(2, int(TUN_LEN), 4):
            blk(g, "Steel", x - 0.06, x + 0.06, *sorted((s * (TUN_W - 0.5), s * TUN_W)), 0.35, 1.35)
        for x in (6.0, 18.0, 30.0, 42.0):
            blk(g, "Steel", x - 0.35, x + 0.35, *sorted((s * (TUN_W - 0.3), s * TUN_W)), 2.4, 2.9)
            blk(g, "Dark", x - 0.25, x + 0.25, *sorted((s * (TUN_W - 0.32), s * (TUN_W - 0.28))), 2.47, 2.83)
        blk(g, "Concrete", 0, TUN_LEN, *sorted((s * (TUN_W - 1.2), s * TUN_W)), -DEPTH, -DEPTH + 0.35)
    # the track on into the dark, and the dark at the end
    flat(g, "Ballast", 0, TUN_LEN, -TUN_W, TUN_W, -DEPTH + 0.02)
    x = 1.5
    while x < TUN_LEN:
        blk(g, "Sleeper", x - 0.45, x + 0.45, -3.2, 3.2, -DEPTH, -DEPTH + 0.3, yaw=rng.uniform(-0.04, 0.04))
        x += 3.0
    for s in (-1, 1):
        blk(g, "Rail", 0, TUN_LEN, s * 2.4 - 0.15, s * 2.4 + 0.15, -DEPTH + 0.3, -DEPTH + 0.75)
        blk(g, "Rail", 0, TUN_LEN, s * 2.4 - 0.35, s * 2.4 + 0.35, -DEPTH + 0.3, -DEPTH + 0.4)
    quad(g, "Dark", [(TUN_LEN, -TUN_W, -DEPTH), (TUN_LEN, TUN_W, -DEPTH), (TUN_LEN, TUN_W, TUN_CROWN), (TUN_LEN, -TUN_W, TUN_CROWN)], (TUN_LEN + 10, 0, 4))


def collapse(g):
    """The lining fallen in at the end of a tunnel (the tunnel's frame): a slope of earth from the floor
    at x 39 to the crown at 48, lining slabs and rubble across it, broken props."""
    xs = [39.0 + k for k in range(10)]
    ys = [-TUN_W + 2.0 * j for j in range(11)]

    def roof(y):
        return TUN_SPRING + math.sqrt(max(0.0, TUN_W ** 2 - y * y))

    hgt = [[min(roof(y) - 0.1, -DEPTH + ((x - 39.0) / 9.0) ** 1.4 * (TUN_CROWN + DEPTH) + (rng.uniform(-0.5, 0.5) if 39 < x < 48 else 0))
            for y in ys] for x in xs]

    def ground(x, y):
        if x < 39:
            return -DEPTH
        return hgt[min(9, int(x - 39))][min(10, max(0, int((y + TUN_W) / 2)))]

    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            pts = [(xs[i], ys[j], hgt[i][j]), (xs[i + 1], ys[j], hgt[i + 1][j]), (xs[i + 1], ys[j + 1], hgt[i + 1][j + 1]), (xs[i], ys[j + 1], hgt[i][j + 1])]
            quad(g, "Earth", pts, (xs[i] + 10, (ys[j] + ys[j + 1]) / 2, hgt[i][j] - 10))
    for _ in range(46):
        x, y = rng.uniform(37.5, 47.5), rng.uniform(-9.0, 9.0)
        sz = rng.uniform(0.4, 2.0)
        B.block(g, rng.choice(["Rubble", "Rubble", "Concrete", "Lining"]), (x, y, ground(x, y) + sz * 0.15), (sz * rng.uniform(0.8, 1.5), sz, sz * rng.uniform(0.5, 0.9)), yaw=rng.uniform(0, 3.1))
    for _ in range(6):
        x, y = rng.uniform(40, 46), rng.uniform(-7, 7)
        c = Vector((x, y, ground(x, y) + 0.4))
        tilt, yaw = rng.uniform(0.3, 1.1), rng.uniform(0, math.pi)
        X = Vector((math.cos(yaw), math.sin(yaw), 0)) * 1.8
        Y = Vector((-math.sin(yaw) * math.cos(tilt), math.cos(yaw) * math.cos(tilt), math.sin(tilt))) * 1.3
        T.obox(g, "Lining", c, X, Y, X.cross(Y).normalized() * 0.2)
    for k in range(3):
        y = rng.uniform(-6, 6)
        tube(g, "Timber", Vector((36.5 + k, y, -DEPTH)), Vector((41 + k * 1.5, y + rng.uniform(-2, 2), 4 + k * 2)), 0.25, 6)


FY = 27.6  # the brick front's face (Config/Hub FRONT_Z)
BAYS = (-54.0, -18.0, 18.0, 54.0)
ARCH_HW, ARCH_SPRING = 5.5, 7.4
WIN_HW, WIN_SILL, WIN_SPRING = 1.7, 3.6, 8.6
WINDOWS = (-84.0, -76.5, -69.0, -40.5, -31.5, -4.5, 4.5, 31.5, 40.5, 69.0, 76.5, 84.0)
LIT_WINDOWS = (-76.5, -31.5, 4.5, 40.5, 84.0)
BOARDED = (-69.0, 76.5)
FRONT_TOP = 13.6


def brick_front(g):
    def P(u, v, d):
        return (u, FY + d, v)

    def at_depth(d):
        return lambda u, v: Vector((u, FY + d, v))

    openings = [(x, ARCH_HW, 0.0, ARCH_SPRING, True) for x in BAYS] + [(x, WIN_HW, WIN_SILL, WIN_SPRING, True) for x in WINDOWS]
    wall_with_openings(g, "BrickRed", P, -L / 2, L / 2, 1.6, FRONT_TOP, openings, depth=0.35)
    # a plinth of darker brick, broken by the arches
    edges = [-L / 2]
    for x in BAYS:
        edges += [x - ARCH_HW, x + ARCH_HW]
    edges.append(L / 2)
    for i in range(0, len(edges), 2):
        blk(g, "BrickBrown", edges[i], edges[i + 1], FY - 0.12, FY + 0.36, 0, 1.6)
    # pilasters either side of each bay, stone-capped
    for bx in BAYS:
        for x in (bx - 7.6, bx + 7.6):
            blk(g, "BrickRed", x - 0.7, x + 0.7, FY - 0.3, FY, 1.6, FRONT_TOP)
            blk(g, "BrickBrown", x - 0.82, x + 0.82, FY - 0.42, FY, 0, 1.6)
            blk(g, "Stone", x - 0.85, x + 0.85, FY - 0.45, FY, FRONT_TOP - 0.35, FRONT_TOP)
    # the arches: a stone ring with a keystone and imposts, a dark doorway, a lit fanlight
    for bx in BAYS:
        ring(g, "Stone", P, bx, ARCH_SPRING, ARCH_HW, ARCH_HW + 0.6, 0.1)
        blk(g, "Stone", bx - 0.38, bx + 0.38, FY - 0.2, FY, ARCH_SPRING + ARCH_HW - 0.1, ARCH_SPRING + ARCH_HW + 0.9)
        for sx in (-1, 1):
            blk(g, "Stone", *sorted((bx + sx * (ARCH_HW - 0.05), bx + sx * (ARCH_HW + 0.75))), FY - 0.15, FY, ARCH_SPRING - 0.4, ARCH_SPRING)
        door = opening_outline(bx, ARCH_HW, 0.0, ARCH_SPRING, False)
        quad(g, "Dark", [P(u, v, 0.35) for u, v in door], P(bx, 1, 10))
        head = [(bx, ARCH_SPRING)] + [(bx + ARCH_HW * math.cos(k * math.pi / 12), ARCH_SPRING + ARCH_HW * math.sin(k * math.pi / 12)) for k in range(13)]
        for i in range(1, len(head) - 1):
            T.tri(g, "WindowLit", P(*head[0], 0.34), P(*head[i], 0.34), P(*head[i + 1], 0.34), P(bx, ARCH_SPRING + 1, 10))
        glass(g, at_depth(0.25), head)
        blk(g, "Sash", bx - ARCH_HW, bx + ARCH_HW, FY + 0.15, FY + 0.3, ARCH_SPRING - 0.15, ARCH_SPRING + 0.12)
        for k in range(1, 6):
            a = k * math.pi / 6
            ribbon(g, "Sash", (bx, FY + 0.22, ARCH_SPRING), (bx + ARCH_HW * math.cos(a), FY + 0.22, ARCH_SPRING + ARCH_HW * math.sin(a)), 0.14, (0, -1, 0))
        for k in range(12):
            a0, a1 = k * math.pi / 12, (k + 1) * math.pi / 12
            ribbon(g, "Sash", (bx + 2.2 * math.cos(a0), FY + 0.22, ARCH_SPRING + 2.2 * math.sin(a0)), (bx + 2.2 * math.cos(a1), FY + 0.22, ARCH_SPRING + 2.2 * math.sin(a1)), 0.12, (0, -1, 0))
    # the windows: stone sills and hoods, glazing bars, lit, dark or boarded behind
    for wx in WINDOWS:
        blk(g, "Stone", wx - WIN_HW - 0.35, wx + WIN_HW + 0.35, FY - 0.28, FY + 0.05, WIN_SILL - 0.28, WIN_SILL)
        ring(g, "Stone", P, wx, WIN_SPRING, WIN_HW, WIN_HW + 0.4, 0.08)
        outline = opening_outline(wx, WIN_HW, WIN_SILL, WIN_SPRING, True)
        back = "WindowLit" if wx in LIT_WINDOWS else "Dark"
        for i in range(1, len(outline) - 1):
            T.tri(g, back, P(*outline[0], 0.34), P(*outline[i], 0.34), P(*outline[i + 1], 0.34), P(wx, WIN_SILL + 1, 10))
        glass(g, at_depth(0.22), outline, B.GLASS["cracked"] if wx in BOARDED else B.GLASS["grimy"])
        crown = WIN_SPRING + WIN_HW
        ribbon(g, "Sash", (wx, FY + 0.2, WIN_SILL), (wx, FY + 0.2, crown), 0.12, (0, -1, 0))
        for z in ((WIN_SILL + WIN_SPRING) / 2, WIN_SPRING):
            ribbon(g, "Sash", (wx - WIN_HW, FY + 0.2, z), (wx + WIN_HW, FY + 0.2, z), 0.12, (0, -1, 0))
        for a in (math.pi / 4, 3 * math.pi / 4):
            ribbon(g, "Sash", (wx, FY + 0.2, WIN_SPRING), (wx + WIN_HW * math.cos(a), FY + 0.2, WIN_SPRING + WIN_HW * math.sin(a)), 0.1, (0, -1, 0))
        if wx in BOARDED:
            for k in range(4):
                z = WIN_SILL + 0.6 + k * 1.4
                B.block(g, "Plank", (wx, FY - 0.09, z), (2 * WIN_HW + 0.6, 0.1, 0.6), yaw=0)
    # the corbelled cornice: two stepped brick courses, stone coping back to the wall, white brackets
    blk(g, "BrickRed", -L / 2, L / 2, FY - 0.15, FY, FRONT_TOP, FRONT_TOP + 0.4)
    blk(g, "BrickRed", -L / 2, L / 2, FY - 0.3, FY, FRONT_TOP + 0.4, FRONT_TOP + 0.8)
    blk(g, "Stone", -L / 2, L / 2, FY - 0.5, W / 2, FRONT_TOP + 0.8, FRONT_TOP + 1.4)
    x = -L / 2 + 1.25
    while x < L / 2:
        blk(g, "PaintWhite", x - 0.14, x + 0.14, FY - 0.46, FY - 0.15, FRONT_TOP - 0.5, FRONT_TOP + 0.8)
        x += 2.5


CAN_FRONT, CAN_WALL = -4.0, FY - 16.0  # the canopy's front edge and the brick, from its columns' line
CAN_LOW, CAN_HIGH = 12.5, 15.0


def roof_z(y):
    return CAN_LOW + (y - CAN_FRONT) / (CAN_WALL - CAN_FRONT) * (CAN_HIGH - CAN_LOW)


def canopy_bay(g):
    """One cast-iron column (at the origin, on the platform) with its brackets, beams and 36 of roof
    (x -18..18) from the front edge (y -4) up to the brick (y 11.6)."""
    hx = 18.0
    slope = Vector((0, CAN_WALL - CAN_FRONT, CAN_HIGH - CAN_LOW)).normalized()
    down = slope.cross(Vector((1, 0, 0))).normalized()
    # the column: a flared base, a fluted shaft with collars, a bell capital, a post to the beams
    B.tube(g, "Iron", (0, 0, 0), (0, 0, 0.35), 0.7, 0.7, 10)
    B.tube(g, "Iron", (0, 0, 0.35), (0, 0, 1.2), 0.62, 0.34, 10)
    B.tube(g, "Iron", (0, 0, 1.2), (0, 0, 10.4), 0.3, 0.27, 12)
    for k in range(10):
        a = k * math.tau / 10
        c = Vector((math.cos(a) * 0.29, math.sin(a) * 0.29, 5.9))
        T.obox(g, "Iron", c, Vector((math.cos(a), math.sin(a), 0)) * 0.045, Vector((-math.sin(a), math.cos(a), 0)) * 0.045, Vector((0, 0, 4.3)))
    for z in (1.2, 1.9, 10.2):
        B.tube(g, "Iron", (0, 0, z), (0, 0, z + 0.18), 0.38, 0.38, 12)
    B.tube(g, "Iron", (0, 0, 10.4), (0, 0, 11.2), 0.28, 0.6, 12)
    blk(g, "Iron", -0.66, 0.66, -0.66, 0.66, 11.2, 11.5)
    top = roof_z(0) - 0.7
    blk(g, "Iron", -0.22, 0.22, -0.22, 0.22, 11.5, top)
    # beams: across over the column (with the roof's slope), along the front edge and over the column
    a, b = Vector((0, CAN_FRONT, CAN_LOW)), Vector((0, CAN_WALL, CAN_HIGH))
    T.obox(g, "Iron", (a + b) / 2 + down * 0.35, Vector((0.18, 0, 0)), slope * ((b - a).length / 2), down * 0.35)
    blk(g, "Iron", -hx, hx, CAN_FRONT - 0.15, CAN_FRONT + 0.15, CAN_LOW - 0.7, CAN_LOW)
    blk(g, "Iron", -hx, hx, -0.15, 0.15, top, roof_z(0))
    blk(g, "Iron", -hx, hx, CAN_FRONT + 0.1, CAN_FRONT + 0.45, CAN_LOW - 0.05, CAN_LOW + 0.3)  # the gutter
    # brackets: a top bar, a strut and a ring each way
    for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0))):
        reach = 2.6

        def under(t, d=d):
            return (roof_z(d.y * t) - 0.7) if d.y != 0 else top

        tube(g, "Iron", d * 0.25 + Vector((0, 0, under(0.25))), d * reach + Vector((0, 0, under(reach) - 0.02)), 0.07, 6)
        tube(g, "Iron", d * 0.28 + Vector((0, 0, 9.4)), d * (reach - 0.2) + Vector((0, 0, under(reach - 0.2) - 0.05)), 0.07, 6)
        cen = d * 1.15 + Vector((0, 0, under(1.15) - 0.62))
        n = 12
        for k in range(n):
            a0, a1 = k * math.tau / n, (k + 1) * math.tau / n
            q0 = cen + (d * math.cos(a0) + Vector((0, 0, 1)) * math.sin(a0)) * 0.42
            q1 = cen + (d * math.cos(a1) + Vector((0, 0, 1)) * math.sin(a1)) * 0.42
            tube(g, "Iron", q0, q1, 0.045, 5)
    # the roof: corrugated sheet at the front and back, dirty glazing on bars between, a fretted valance
    for y0, y1 in ((CAN_FRONT, -1.5), (9.6, CAN_WALL)):
        o = Vector((-hx, y0, roof_z(y0) + 0.03))
        v = Vector((0, y1 - y0, roof_z(y1) - roof_z(y0)))
        corrugated(g, "Tin", o, (1, 0, 0), v, 2 * hx, v.length, pitch=0.6, depth=0.1, rust=0.25)
    gy0, gy1 = -1.5, 9.6
    k = 0
    x = -hx
    while x < hx - 1e-3:
        x1 = x + 1.5
        pts = [Vector((x, gy0, roof_z(gy0) + 0.05)), Vector((x1, gy0, roof_z(gy0) + 0.05)), Vector((x1, gy1, roof_z(gy1) + 0.05)), Vector((x, gy1, roof_z(gy1) + 0.05))]
        a_, b_, c_, d_ = B.GLASS["grimy"] if k % 5 else B.GLASS["cracked"]
        B.add(g, "Glass", [tuple(p) for p in pts[::-1]], [(a_, d_), (c_, d_), (c_, b_), (a_, b_)])
        mid = (Vector((x, gy0, roof_z(gy0))) + Vector((x, gy1, roof_z(gy1)))) / 2
        T.obox(g, "Iron", mid, Vector((0.06, 0, 0)), slope * ((gy1 - gy0) / slope.y / 2), down * 0.1)
        x = x1
        k += 1
    for yb in (gy0, gy1):
        blk(g, "Iron", -hx, hx, yb - 0.12, yb + 0.12, roof_z(yb) - 0.2, roof_z(yb) + 0.06)
    vy = CAN_FRONT + 0.05
    for k in range(int(2 * hx / 0.6)):
        x0 = -hx + k * 0.6
        for side in (-1, 1):
            quad(g, "Valance", [(x0, vy, CAN_LOW - 0.35), (x0 + 0.6, vy, CAN_LOW - 0.35), (x0 + 0.6, vy, CAN_LOW + 0.25), (x0, vy, CAN_LOW + 0.25)], (x0, vy + side * 5, CAN_LOW))
            T.tri(g, "Valance", (x0, vy, CAN_LOW - 0.35), (x0 + 0.6, vy, CAN_LOW - 0.35), (x0 + 0.3, vy, CAN_LOW - 0.95), (x0, vy + side * 5, CAN_LOW))


def pendant(g):
    """A warm enamel shade on a rod up to the canopy's roof; the bulb (HubService) at the origin."""
    tube(g, "Steel", Vector((0, 0, 0.45)), Vector((0, 0, 2.5)), 0.04, 5)
    B.tube(g, "Iron", (0, 0, 2.4), (0, 0, 2.55), 0.16, 0.16, 8)
    B.tube(g, "ShadeGreen", (0, 0, 0.47), (0, 0, -0.18), 0.14, 0.88, 16)
    tube_in(g, "PaintWhite", (0, 0, 0.45), (0, 0, -0.16), 0.12, 0.85, 16)
    B.cap(g, "ShadeGreen", (0, 0, 0.47), (0, 0, 1), 0.14, 8)


def bench(g):
    """A station bench, 6 long, its front -y: cast-iron ends, timber slats."""
    for x in (-2.7, 0.0, 2.7):
        tube(g, "Iron", Vector((x, -0.6, 0)), Vector((x, -0.55, 1.35)), 0.07, 6)
        tube(g, "Iron", Vector((x, 0.55, 0)), Vector((x, 0.8, 2.9)), 0.07, 6)
        tube(g, "Iron", Vector((x, -0.75, 1.3)), Vector((x, 0.62, 1.3)), 0.06, 6)
        if x != 0.0:
            tube(g, "Iron", Vector((x, -0.62, 1.35)), Vector((x, -0.72, 2.05)), 0.06, 6)
            tube(g, "Iron", Vector((x, -0.75, 2.05)), Vector((x, 0.68, 2.2)), 0.06, 6)
            tube(g, "Iron", Vector((x, -0.6, 0.04)), Vector((x, -0.85, 0.04)), 0.07, 6)
    for k in range(5):
        y = -0.62 + k * 0.28
        blk(g, "Timber", -3.0, 3.0, y - 0.11, y + 0.11, 1.36, 1.46)
    for k in range(3):
        z = 1.75 + k * 0.38
        y = 0.6 + (z - 1.3) / 1.6 * 0.2
        blk(g, "Timber", -3.0, 3.0, y - 0.05, y + 0.05, z - 0.14, z + 0.14)


def litter_bin(g):
    B.tube(g, "Steel", (0, 0, 0), (0, 0, 2.3), 0.55, 0.55, 14)
    for k in range(7):
        a = k * math.tau / 7
        T.obox(g, "Iron", Vector((math.cos(a) * 0.56, math.sin(a) * 0.56, 1.15)), Vector((math.cos(a), math.sin(a), 0)) * 0.03, Vector((-math.sin(a), math.cos(a), 0)) * 0.05, Vector((0, 0, 1.15)))
    B.tube(g, "Iron", (0, 0, 2.2), (0, 0, 2.38), 0.6, 0.6, 14)
    B.cap(g, "Dark", (0, 0, 2.1), (0, 0, 1), 0.52, 14)
    B.tube(g, "Iron", (0, 0, 0), (0, 0, 0.15), 0.6, 0.6, 14)


def clock_post(g):
    """The station clock on its post: a face each way along the platform (±x), the hands at twelve as
    meshes of their own for StationController to turn (ClockFace, HourHand, MinuteHand; the far side's
    numbered 2)."""
    B.tube(g, "PostBlue", (0, 0, 0), (0, 0, 0.35), 0.45, 0.32, 10)
    B.tube(g, "PostBlue", (0, 0, 0.35), (0, 0, 8.6), 0.18, 0.18, 10)
    blk(g, "Enamel", -0.05, 0.05, -0.55, 0.55, 6.0, 7.1)
    blk(g, "PostBlue", -0.34, 0.34, -1.15, 1.15, 8.55, 10.85)
    blk(g, "PostBlue", -0.4, 0.4, -1.22, 1.22, 10.85, 11.0)
    cz = 9.7
    for s, n in ((1, ""), (-1, "2")):
        B.cap(g, "ClockFace" + n, (s * 0.355, 0, cz), (s, 0, 0), 0.9, 24)
        for k in range(24):
            a0, a1 = k * math.tau / 24, (k + 1) * math.tau / 24
            pts = [(s * 0.37, 0.9 * math.cos(a0), cz + 0.9 * math.sin(a0)), (s * 0.37, 0.9 * math.cos(a1), cz + 0.9 * math.sin(a1)),
                   (s * 0.37, 1.02 * math.cos(a1), cz + 1.02 * math.sin(a1)), (s * 0.37, 1.02 * math.cos(a0), cz + 1.02 * math.sin(a0))]
            quad(g, "Steel", pts, (0, 0, cz))
        for k in range(12):
            a = k * math.tau / 12
            mark = 0.1 if k % 3 == 0 else 0.06
            T.obox(g, "Dark", Vector((s * 0.36, 0.76 * math.sin(a), cz + 0.76 * math.cos(a))), Vector((0.004, 0, 0)),
                   Vector((0, math.cos(a), -math.sin(a))) * 0.025, Vector((0, math.sin(a), math.cos(a))) * mark)
        T.obox(g, "HourHand" + n, Vector((s * 0.375, 0, cz + 0.22)), Vector((0.006, 0, 0)), Vector((0, 0.045, 0)), Vector((0, 0, 0.3)))
        T.obox(g, "MinuteHand" + n, Vector((s * 0.39, 0, cz + 0.34)), Vector((0.006, 0, 0)), Vector((0, 0.03, 0)), Vector((0, 0, 0.44)))
        B.cap(g, "Dark", (s * 0.4, 0, cz), (s, 0, 0), 0.06, 8)


def danger_sign(g):
    """An enamel sign on the wall (front -y, its foot at the origin): white, a red oval for DANGER, a
    black border (HubService writes the words)."""
    blk(g, "PaintWhite", -1.6, 1.6, -0.08, 0, 0, 2.4)
    for x0, x1, z0, z1 in ((-1.6, 1.6, 0, 0.1), (-1.6, 1.6, 2.3, 2.4), (-1.6, -1.5, 0, 2.4), (1.5, 1.6, 0, 2.4)):
        blk(g, "Dark", x0, x1, -0.1, -0.07, z0, z1)
    n = 24
    for k in range(n):
        a0, a1 = k * math.tau / n, (k + 1) * math.tau / n
        T.tri(g, "Red", (0, -0.09, 1.72), (1.25 * math.cos(a0), -0.09, 1.72 + 0.42 * math.sin(a0)), (1.25 * math.cos(a1), -0.09, 1.72 + 0.42 * math.sin(a1)), (0, 5, 1.72))
    for x in (-1.4, 1.4):
        for z in (0.2, 2.2):
            blk(g, "Steel", x - 0.05, x + 0.05, -0.12, -0.08, z - 0.05, z + 0.05)


def fence_panel(g):
    """Chain-link on a tube frame, 4 wide and 7.6 tall, its foot at the origin (front -y)."""
    for x in (-2, 2):
        tube(g, "Steel", Vector((x, 0, 0)), Vector((x, 0, 7.8)), 0.07, 6)
    for z in (0.15, 7.6):
        tube(g, "Steel", Vector((-2, 0, z)), Vector((2, 0, z)), 0.045, 5)
    z0, z1, step = 0.15, 7.6, 0.45
    c = -2 - (z1 - z0)
    while c < 2:
        za, zb = max(z0, z0 - 2 - c), min(z1, z0 + 2 - c)
        if zb - za > 0.05:
            for sgn in (1, -1):
                ribbon(g, "ChainLink", (sgn * (c + za - z0), 0, za), (sgn * (c + zb - z0), 0, zb), 0.04, (0, -1, 0))
        c += step


def barricade(g):
    """Across the west tunnel (20 wide, the bed floor at 0, built facing -y = toward the hall), the
    sheets and posts cut to the tunnel's arch."""
    w = 2 * TUN_W - 0.6

    def roof(x):
        return TUN_SPRING + DEPTH + math.sqrt(max(0.0, TUN_W ** 2 - x * x)) - 0.5

    n = 11
    for k in range(n):
        x0 = -w / 2 + k * w / n
        z0 = rng.uniform(0, 1)
        edge = max(abs(x0), abs(x0 + w / n + 0.3))
        top = min(rng.uniform(9, 12.5), roof(edge))
        corrugated(g, "Tin", (x0, 0.4 + rng.uniform(-0.2, 0.2), z0), (1, 0, 0), (0, 0, 1), w / n + 0.3, top - z0, rust=0.4)
    for x in (-w / 2 + 0.3, -w / 4, 0, w / 4, w / 2 - 0.3):
        tube(g, "Timber", Vector((x, -0.2, 0)), Vector((x + rng.uniform(-0.3, 0.3), -0.2, min(12.5, roof(abs(x) + 0.3)))), 0.22, 6)
    tube(g, "Timber", Vector((-w / 2 + 0.6, -0.4, 2)), Vector((w / 2 - 0.6, -0.4, 9)), 0.18, 6)
    tube(g, "Timber", Vector((-w / 2 + 0.6, -0.4, 9)), Vector((w / 2 - 0.6, -0.4, 2)), 0.18, 6)
    for row in range(3):
        x = -w / 2 + (0.75 if row % 2 else 0)
        while x < w / 2 - 0.8:
            B.block(g, "Sandbag", (x + 0.8, -1.8, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.08, 0.08))
            x += 1.7
    blk(g, "Board", -3, 3, -0.6, -0.4, 6.5, 8.5)
    n = 30
    prev = None
    for i in range(n + 1):
        f = i / n
        ang = f * 9 * math.tau
        p = Vector((-6 + f * 12, -0.4 + math.cos(ang) * 0.5, 12.6 + math.sin(ang) * 0.5))
        if prev is not None:
            tube(g, "Wire", prev, p, 0.03, 3)
        prev = p


def stairwell(g):
    """The east stairs: 12 steps climbing toward -x (Roblox +X), 14 wide."""
    for k in range(12):
        x0, x1 = -(k - 0.5), -(k + 0.5)
        top = 1.0 + 0.9 * k
        flat(g, "StepTread", x1, x0, -7, 7, top + 0.02)
        xwall(g, "Tile", x0 + 0.02, -7, 7, top - 0.9, top, 1)
        blk(g, "Nosing", x0 - 0.3, x0 + 0.02, -7, 7, top - 0.06, top + 0.04)
    for s in (-1, 1):
        y = s * 7.0
        tube(g, "Steel", Vector((1, y - s * 0.4, 3.6)), Vector((-12, y - s * 0.4, 3.6 + 11.7)), 0.08, 6)
        for k in (0, 4, 8, 12):
            tube(g, "Steel", Vector((-k + 0.5, y - s * 0.4, 1 + 0.9 * max(0, k - 0.5))), Vector((-k + 0.5, y - s * 0.4, 3.6 + 0.9 * k)), 0.06, 4)
        if s < 0:  # against the hall's south wall: a tiled side wall
            vwall(g, "Tile", -14, 2, y, 0, 6, -s)
            vwall(g, "Livery", -14, 2, y - s * 0.02, 6, 7.2, -s)
            vwall(g, "Plaster", -14, 2, y, 7.2, 22, -s)
        else:  # open to the platform: a low parapet along the flight
            for k in range(12):
                blk(g, "Concrete", -(k + 0.5), -(k - 0.5), y - 0.3, y + 0.3, 0, 1.0 + 0.9 * k + 1.2)
    for z0, z1 in ((19, 20), (10.5, 11)):
        blk(g, "Steel", -12.6, -12.3, -7.2, 7.2, z0, z1)
    # a painted arrow and the word up the wall
    blk(g, "PaintWhite", -6, -2, 6.9, 6.96, 12, 12.6)
    T.tri(g, "PaintWhite", (-6.5, 6.93, 12.3), (-5.6, 6.93, 13.2), (-5.6, 6.93, 11.4), (-6, 10, 12.3))


def train_car(g):
    """44 long (x), 10 wide, its floor at 2 and its roof at 11.6 above the bed; the doors are the
    2.6 gaps between HubService's panels (centres every 8.6)."""
    hl, hw = 22.0, 5.0
    floor, eave, roof = 2.0, 11.4, 12.2
    # bogies and the frame
    for x in (-15, 15):
        blk(g, "Dark", x - 4, x + 4, -2.4, 2.4, 0.6, 1.6)
        for dx in (-2.4, 2.4):
            for s in (-1, 1):
                tube(g, "Steel", Vector((x + dx, s * 2.4, 0.9)), Vector((x + dx, s * 2.0, 0.9)), 0.9, 10)
    blk(g, "Steel", -hl, hl, -hw + 0.4, hw - 0.4, 1.4, floor)
    blk(g, "FloorPlate", -hl + 0.3, hl - 0.3, -hw + 0.3, hw - 0.3, floor, floor + 0.04)
    doors = [k * 8.6 for k in range(-2, 3)]
    gaps = []
    for k in range(-2, 2):
        a, b = doors[k + 2] + 3, doors[k + 3] - 3
        gaps.append((a, b))
    for s in (-1, 1):
        y = s * hw
        edges = [-hl] + [v for gp in gaps for v in gp] + [hl]
        spans = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
        for x0, x1 in spans:
            vwall(g, "CarBody", x0, x1, y, floor, 7.0, s)
            vwall(g, "CarBody", x0, x1, y, 9.6, eave, s)
            vwall(g, "CarStripe", x0, x1, y + s * 0.03, 4.4, 5.0, s)
            # windows: glass (some gone) with a frame
            vwall(g, "CarGlass" if rng.random() > 0.3 else "Dark", x0 + 0.4, x1 - 0.4, y - s * 0.1, 7.0, 9.6, s)
            for xx in (x0 + 0.2, x1 - 0.2):
                blk(g, "CarBody", xx - 0.2, xx + 0.2, y - 0.1, y + 0.1, 7.0, 9.6)
            vwall(g, "Board" if s > 0 else "CarBody", x0, x1, y - s * 0.3, floor, eave, -s)  # the inside
        # the door leaves, slid open over the panels
        for a, b in gaps:
            for xx, d in ((a, -1), (b, 1)):
                blk(g, "CarDoor", (xx - 1.3) if d < 0 else xx, xx if d < 0 else (xx + 1.3), y + s * 0.12 - 0.06, y + s * 0.12 + 0.06, floor + 0.1, eave - 0.4)
    # the ends, the roof
    for s in (-1, 1):
        xwall(g, "CarBody", s * hl, -hw, hw, floor, eave, s)
        blk(g, "Dark", s * (hl + 0.02) - 0.02, s * (hl + 0.02) + 0.02, -1.4, 1.4, 6.4, 9.8)
    n = 8
    for i in range(n):
        a0 = -math.pi / 2 + i * math.pi / n
        a1 = a0 + math.pi / n
        y0, z0 = math.sin(a0) * hw, eave + math.cos(a0) * (roof - eave)
        y1, z1 = math.sin(a1) * hw, eave + math.cos(a1) * (roof - eave)
        quad(g, "CarRoof", [(-hl, y0, z0), (hl, y0, z0), (hl, y1, z1), (-hl, y1, z1)], (0, 0, eave - 2))
        quad(g, "Board", [(-hl, y0 * 0.95, z0 - 0.3), (hl, y0 * 0.95, z0 - 0.3), (hl, y1 * 0.95, z1 - 0.3), (-hl, y1 * 0.95, z1 - 0.3)], (0, 0, roof + 3))
    # lived in: curtains on lines, mattresses, a stove with its pipe out of a window, crates
    for x in (-12.0, 0.0, 12.0):
        tube(g, "Wire", Vector((x, -hw + 0.5, 9.5)), Vector((x, hw - 0.5, 9.5)), 0.03, 3)
        for k in range(6):
            y = -hw + 0.8 + k * 1.4
            T.obox(g, "Curtain" if (k + int(x)) % 3 else "Curtain2", Vector((x, y, 6.0)), Vector((0.05, 0, 0)), Vector((0, 0.7, 0)), Vector((0, 0, 3.4)))
    for x in (-18.0, -6.0, 6.0, 18.0):
        blk(g, "Mattress", x - 3, x + 3, -hw + 0.6, -hw + 3.0, floor + 0.04, floor + 0.6, yaw=rng.uniform(-0.05, 0.05))
        blk(g, "Blanket", x - 2.6, x + 1.0, -hw + 0.8, -hw + 2.8, floor + 0.6, floor + 0.75, yaw=rng.uniform(-0.2, 0.2))
    B.tube(g, "Steel", (16, 3.4, floor), (16, 3.4, floor + 2.6), 0.8, 0.8, 10)
    tube(g, "Steel", Vector((16, 3.4, floor + 2.6)), Vector((16, 4.9, 8.3)), 0.15, 6)
    for x, y in ((-20.0, 3.4), (8.0, 3.6), (9.6, 3.2)):
        blk(g, "Crate", x - 0.9, x + 0.9, y - 0.8, y + 0.8, floor, floor + 1.4, yaw=rng.uniform(0, 1))


# ------------------------------------------------------------------ the stalls

def stall_base(g):
    """HubService's stall under its arch: the counter at -2.6 (front -y), shelves behind it, two posts
    and a lintel carrying the painted sign; origin at the stall's floor centre."""
    for s_ in (-1, 1):
        tube(g, "Timber", Vector((s_ * 7.6, -3.4, 0)), Vector((s_ * 7.6, -3.4, 9.6)), 0.3, 6)
    blk(g, "Timber", -7.9, 7.9, -3.65, -3.15, 9.3, 9.8)
    # the counter: planks on a frame, a tin top
    plank_wall(g, "Plank", (-7, -3.4), (7, -3.4), 0, 3.4, width=0.5, out=(0, -1, 0))
    blk(g, "TinTop", -7.2, 7.2, -3.7, -1.5, 3.4, 3.7)
    blk(g, "Plank", -7, 7, -2.2, -1.6, 0, 3.4)
    # shelves behind the counter
    for row in range(2):
        z = 4.5 + row * 2.6
        blk(g, "Plank", -6, 6, 1.4, 3.0, z - 0.15, z + 0.15)
        for x in (-6, 6):
            blk(g, "Timber", x - 0.1, x + 0.1, 2.9, 3.1, 0, 9.6)


def goods(g, kind):
    for row in range(2):
        z = 4.65 + row * 2.6
        x = -5.6
        while x < 5.4:
            if kind == "supplies":
                pick = rng.random()
                if pick < 0.35:  # filters: short canisters
                    B.tube(g, "Olive", (x + 0.35, 2.2, z), (x + 0.35, 2.2, z + 0.9), 0.32, 0.32, 8)
                    x += 0.8
                elif pick < 0.6:  # medkits
                    blk(g, "White", x, x + 1.2, 1.7, 2.7, z, z + 0.8)
                    blk(g, "Red", x + 0.45, x + 0.75, 1.68, 1.7, z + 0.2, z + 0.6)
                    x += 1.4
                else:  # ammo boxes
                    blk(g, "Olive", x, x + 1.0, 1.8, 2.6, z, z + 0.6)
                    blk(g, "Olive", x + 0.1, x + 0.9, 1.9, 2.5, z + 0.6, z + 1.1)
                    x += 1.2
            elif kind == "fence":
                pick = rng.random()
                if pick < 0.3:
                    B.tube(g, "Rust", (x + 0.3, 2.2, z), (x + 0.3, 2.2, z + 1.0), 0.3, 0.3, 8)
                    x += 0.8
                elif pick < 0.6:
                    blk(g, "Cardboard", x, x + 1.4, 1.6, 2.8, z, z + rng.uniform(0.6, 1.4), yaw=rng.uniform(-0.2, 0.2))
                    x += 1.6
                else:
                    blk(g, "Radio", x, x + 1.2, 1.8, 2.6, z, z + 0.8)
                    x += 1.4
            elif kind == "repairs":
                pick = rng.random()
                if pick < 0.4:
                    blk(g, "Radio", x, x + 1.3, 1.7, 2.7, z, z + 0.9)
                    blk(g, "Dark", x + 0.2, x + 0.7, 1.68, 1.7, z + 0.25, z + 0.65)
                    x += 1.5
                else:
                    B.tube(g, "Wire", (x + 0.4, 2.2, z + 0.4), (x + 0.4, 2.2, z + 0.7), 0.4, 0.4, 10)
                    x += 1.0
            else:  # guns: magazines and boxes on the shelves
                blk(g, "Dark", x, x + 0.4, 1.9, 2.5, z, z + 0.9, yaw=0.1)
                blk(g, "Olive", x + 0.5, x + 1.5, 1.8, 2.6, z, z + 0.5)
                x += 1.8
    if kind == "guns":
        # a rack of long guns on the back wall: stocks, receivers, barrels
        for k in range(6):
            x = -5 + k * 2
            tube(g, "Wood", Vector((x, 2.95, 1.0)), Vector((x + 0.1, 2.95, 2.6)), 0.18, 6)
            blk(g, "Dark", x - 0.15, x + 0.25, 2.8, 3.05, 2.6, 4.2)
            tube(g, "Dark", Vector((x + 0.05, 2.9, 4.2)), Vector((x + 0.05, 2.9, 5.6)), 0.06, 5)
        blk(g, "Steel", -3, 3, -3.5, -2.2, 3.7, 3.9)
        blk(g, "Dark", -1.2, 0.6, -3.2, -2.5, 3.9, 4.3)  # a receiver on the counter
    if kind == "fence":
        # scales and a ledger on the counter, junk piled by it
        tube(g, "Steel", Vector((-3, -2.6, 3.7)), Vector((-3, -2.6, 5.2)), 0.06, 4)
        tube(g, "Steel", Vector((-4.2, -2.6, 5.2)), Vector((-1.8, -2.6, 5.2)), 0.05, 4)
        for x in (-4.2, -1.8):
            B.tube(g, "Brass", (x, -2.6, 4.3), (x, -2.6, 4.4), 0.5, 0.4, 10)
        blk(g, "Ledger", 1, 2.6, -3.2, -2.2, 3.7, 3.9, yaw=0.15)
        for _ in range(8):
            x, y = rng.uniform(-7.5, -5.5), rng.uniform(-6, -4)
            blk(g, rng.choice(["Rust", "Cardboard", "Steel"]), x - 0.6, x + 0.6, y - 0.5, y + 0.5, 0, rng.uniform(0.6, 1.4), yaw=rng.uniform(0, 3))
    if kind == "repairs":
        # a generator by the counter and coils of wire
        blk(g, "Hazard", 6.0, 8.0, -6.5, -4.5, 0, 1.8)
        B.tube(g, "Dark", (7.0, -5.5, 1.8), (7.0, -5.5, 2.2), 0.5, 0.5, 8)
        for x in (-2, 1):
            B.tube(g, "Wire", (x, -2.8, 3.7), (x, -2.8, 4.0), 0.5, 0.5, 10)
    if kind == "supplies":
        for k in range(3):
            B.tube(g, "Olive", (-4 + k * 1.0, -2.8, 3.7), (-4 + k * 1.0, -2.8, 4.6), 0.32, 0.32, 8)


def stall(g, kind):
    stall_base(g)
    goods(g, kind)


# ------------------------------------------------------------------ the south platform

def stash_locker(g):
    """2.4 x 7 x 2.4, its door to -y."""
    blk(g, "Locker", -1.2, 1.2, -1.0, 1.2, 0, 7)
    blk(g, "Locker", -1.1, 1.1, -1.2, -1.0, 0.2, 6.8)
    for z in (5.6, 5.9, 6.2):
        blk(g, "Dark", -0.6, 0.6, -1.22, -1.2, z, z + 0.12)
    blk(g, "Steel", 0.7, 0.85, -1.3, -1.2, 3.0, 4.0)
    blk(g, "Stencil", -0.7, 0.7, -1.22, -1.21, 4.4, 5.0)


def wardrobe(g):
    blk(g, "Wood", -2.5, 2.5, -1.0, 1.2, 0, 8)
    blk(g, "WoodDark", -2.6, 2.6, -1.1, 1.3, 7.8, 8.2)
    for s in (-1, 1):
        blk(g, "Wood", s * 0.05 if s > 0 else -2.35, 2.35 if s > 0 else -0.05, -1.25, -1.0, 0.4, 7.6)
    blk(g, "Mirror", 0.4, 2.0, -1.27, -1.25, 2.6, 7.0)
    for x in (-0.3, 0.3):
        blk(g, "Brass", x - 0.08, x + 0.08, -1.35, -1.25, 3.8, 4.2)
    # a coat hung on the outside
    T.obox(g, "Cloth", Vector((-1.4, -1.5, 5.2)), Vector((0.7, 0, 0)), Vector((0, 0.25, 0)), Vector((0, 0, 1.6)))


def workbench(g):
    """6 x 3.2 x 2.6: a scarred top, a press and a vice, tools (front -y)."""
    blk(g, "WoodDark", -3, 3, -1.3, 1.3, 2.9, 3.2)
    for x in (-2.7, 2.7):
        for y in (-1.0, 1.0):
            blk(g, "Wood", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0, 2.9)
    blk(g, "Wood", -2.7, 2.7, -1.0, 1.0, 0.6, 0.8)
    blk(g, "Steel", 1.6, 2.4, -0.9, -0.1, 3.2, 3.9)  # the vice
    blk(g, "Steel", 1.8, 2.2, -1.3, -0.9, 3.4, 3.7)
    blk(g, "Steel", -2.6, -1.4, -0.4, 0.6, 3.2, 3.5)  # the press
    tube(g, "Steel", Vector((-2.0, 0.1, 3.5)), Vector((-2.0, 0.1, 5.4)), 0.12, 6)
    tube(g, "Steel", Vector((-2.8, 0.1, 5.4)), Vector((-1.2, 0.1, 5.4)), 0.08, 6)
    for k in range(4):
        x = -0.8 + k * 0.5
        blk(g, "Steel", x - 0.05, x + 0.05, -0.8, 0.4, 3.2, 3.26, yaw=rng.uniform(-0.3, 0.3))
    blk(g, "Board", -2.8, 2.8, 1.3, 1.4, 3.6, 6.4)  # a tool board behind it
    for k in range(6):
        x = -2.3 + k * 0.9
        blk(g, "Steel", x - 0.08, x + 0.08, 1.2, 1.3, 4.2, 5.6)


def fire_drum(g):
    B.tube(g, "Rust", (0, 0, 0), (0, 0, 3.0), 1.1, 1.1, 14)
    for z in (0.9, 2.1):
        B.tube(g, "Steel", (0, 0, z), (0, 0, z + 0.1), 1.14, 1.14, 14)
    for k in range(6):
        a = k * math.tau / 6
        blk(g, "Ember", math.cos(a) * 1.1 - 0.15, math.cos(a) * 1.1 + 0.15, math.sin(a) * 1.1 - 0.15, math.sin(a) * 1.1 + 0.15, 0.6, 0.9)
    for k in range(4):
        blk(g, "Steel", -1.2, 1.2, -0.04 + (k - 1.5) * 0.4, 0.04 + (k - 1.5) * 0.4, 3.0, 3.06)
    B.tube(g, "Ember", (0, 0, 2.6), (0, 0, 2.7), 0.95, 0.95, 12)


# ------------------------------------------------------------------ lived-in corners

def medic_corner(g):
    """Behind the medic (front -y): two cots, a shelf of bottles, a still."""
    for x in (-5.0, 5.0):
        blk(g, "Canvas", x - 1.4, x + 1.4, -1.5, 3.5, 1.6, 1.75)
        for xx in (x - 1.3, x + 1.3):
            for yy in (-1.4, 3.4):
                tube(g, "Steel", Vector((xx, yy, 0)), Vector((xx, yy, 1.6)), 0.05, 4)
        blk(g, "Blanket", x - 1.2, x + 1.2, 1.0, 3.2, 1.75, 1.9)
    blk(g, "Plank", -2, 2, 2.4, 3.4, 0, 0.2)
    for z in (1.4, 3.0, 4.6):
        blk(g, "Plank", -2, 2, 2.4, 3.4, z, z + 0.15)
        for k in range(7):
            x = -1.7 + k * 0.55
            B.tube(g, rng.choice(["Bottle", "Bottle2", "White"]), (x, 2.9, z + 0.15), (x, 2.9, z + rng.uniform(0.5, 0.9)), 0.16, 0.16, 6)
    for x in (-2, 2):
        blk(g, "Timber", x - 0.1, x + 0.1, 2.3, 3.5, 0, 5.2)
    # the still: a copper pot on a fire box, a coil, a jug
    blk(g, "Brick", 7.5, 9.5, 0.5, 2.5, 0, 1.2)
    B.tube(g, "Copper", (8.5, 1.5, 1.2), (8.5, 1.5, 3.2), 0.9, 0.7, 12)
    tube(g, "Copper", Vector((8.5, 1.5, 3.2)), Vector((8.5, 1.5, 4.0)), 0.12, 6)
    tube(g, "Copper", Vector((8.5, 1.5, 4.0)), Vector((10.2, 1.5, 3.4)), 0.1, 6)
    for k in range(5):
        a0 = k * 1.2
        tube(g, "Copper", Vector((10.4 + math.cos(a0) * 0.4, 1.5 + math.sin(a0) * 0.4, 3.2 - k * 0.4)), Vector((10.4 + math.cos(a0 + 1.2) * 0.4, 1.5 + math.sin(a0 + 1.2) * 0.4, 3.0 - k * 0.4)), 0.07, 4)
    B.tube(g, "Bottle", (10.4, 1.5, 0), (10.4, 1.5, 1.0), 0.4, 0.3, 8)


def warden_desk(g):
    """The warden's desk by the west end (front -y): maps, a lamp, a chair, a map board behind."""
    blk(g, "WoodDark", -3, 3, -1.4, 1.4, 2.6, 2.9)
    for x in (-2.7, 2.7):
        blk(g, "Wood", x - 0.25, x + 0.25, -1.2, 1.2, 0, 2.6)
    blk(g, "Map", -2.4, 0.6, -1.1, 0.9, 2.9, 2.92, yaw=0.08)
    blk(g, "Paper", 0.8, 2.2, -0.8, 0.4, 2.9, 2.93, yaw=-0.2)
    tube(g, "Steel", Vector((2.3, 0.9, 2.9)), Vector((2.3, 0.9, 4.0)), 0.05, 4)
    tube(g, "Steel", Vector((2.3, 0.9, 4.0)), Vector((1.8, 0.4, 4.2)), 0.05, 4)
    B.tube(g, "Steel", (1.8, 0.4, 4.25), (1.8, 0.4, 3.8), 0.15, 0.4, 8)
    blk(g, "Wood", -0.7, 0.7, 2.0, 3.2, 0, 1.6)
    blk(g, "Wood", -0.7, 0.7, 3.0, 3.2, 1.6, 3.6)
    blk(g, "Board", -4, 4, 4.0, 4.2, 3, 8)
    blk(g, "Map", -3.6, 3.6, 3.95, 4.0, 3.4, 7.6)
    for _ in range(6):
        x, z = rng.uniform(-3.4, 3.4), rng.uniform(3.6, 7.4)
        blk(g, "Red", x - 0.08, x + 0.08, 3.9, 3.95, z - 0.08, z + 0.08)


def kitchen(g):
    """A cooking stand (front -y): a grill on a drum, pots, a table, shelves of tins."""
    B.tube(g, "Rust", (-2, 0, 0), (-2, 0, 2.4), 1.1, 1.1, 12)
    blk(g, "Steel", -3.4, -0.6, -1.4, 1.4, 2.4, 2.5)
    for x, r in ((-2.6, 0.6), (-1.3, 0.5)):
        B.tube(g, "Steel", (x, 0, 2.5), (x, 0, 3.4), r, r, 10)
    blk(g, "Ember", -2.8, -1.2, -0.6, 0.6, 1.9, 2.3)
    blk(g, "Wood", 0.5, 4.5, -1.2, 1.2, 2.6, 2.8)
    for x in (0.7, 4.3):
        blk(g, "Wood", x - 0.15, x + 0.15, -1.0, 1.0, 0, 2.6)
    for k in range(5):
        B.tube(g, "Steel", (1 + k * 0.7, 0.2, 2.8), (1 + k * 0.7, 0.2, 3.2), 0.25, 0.25, 8)
    blk(g, "Plank", -3.5, 4.5, 2.2, 3.0, 4.6, 4.75)
    for k in range(10):
        x = -3.2 + k * 0.8
        B.tube(g, "Steel", (x, 2.6, 4.75), (x, 2.6, 5.3), 0.25, 0.25, 8)
    for x in (-3.4, 4.4):
        blk(g, "Timber", x - 0.1, x + 0.1, 2.5, 2.7, 0, 5.0)


def drawing_board(g):
    """A board on the wall with children's drawings pinned up (front -y)."""
    blk(g, "Board", -3, 3, 0, 0.15, 3, 7)
    colours = ["DrawA", "DrawB", "DrawC", "Paper"]
    for k in range(9):
        x = -2.4 + (k % 3) * 2.0
        z = 3.5 + (k // 3) * 1.25
        yaw = rng.uniform(-0.12, 0.12)
        blk(g, "Paper", x - 0.7, x + 0.7, -0.03, 0, z, z + 1.0, yaw=yaw)
        # crayon marks: a sun, a house, figures
        blk(g, colours[k % 3], x - 0.4, x - 0.1, -0.05, -0.03, z + 0.55, z + 0.85)
        blk(g, colours[(k + 1) % 3], x - 0.1, x + 0.5, -0.05, -0.03, z + 0.15, z + 0.5)


def laundry(g):
    """A line 16 long between two columns at 9, washing pegged on it."""
    tube(g, "Wire", Vector((-8, 0, 9)), Vector((8, 0, 8.6)), 0.03, 3)
    x = -7.0
    while x < 7:
        w = rng.uniform(0.8, 1.6)
        h = rng.uniform(1.0, 2.4)
        z = 9 - (x + 8) / 16 * 0.4
        T.obox(g, rng.choice(["Cloth", "Cloth2", "Cloth3", "Blanket"]), Vector((x + w / 2, 0, z - h / 2)), Vector((w / 2, 0, 0)), Vector((0, 0.03, 0)), Vector((0, 0, h / 2)))
        x += w + rng.uniform(0.3, 1.0)


def bedroll(g):
    blk(g, "Blanket", -3, 3, -1.3, 1.3, 0, 0.35)
    tube(g, "Blanket2", Vector((-2.9, -1.2, 0.5)), Vector((-2.9, 1.2, 0.5)), 0.5, 10)
    blk(g, "Cloth", 2.0, 2.9, -0.9, 0.9, 0.35, 0.7)
    blk(g, "Cardboard", 3.2, 4.2, 0.2, 1.2, 0, 0.9)
    B.tube(g, "Steel", (3.6, -0.6, 0), (3.6, -0.6, 0.5), 0.25, 0.25, 8)


def tarp_tent(g):
    """A tarp over a ridge line between two poles, pegged out (front -y)."""
    for x in (-5, 5):
        tube(g, "Timber", Vector((x, 0, 0)), Vector((x, 0, 6)), 0.15, 6)
    tube(g, "Wire", Vector((-6, 0, 6)), Vector((6, 0, 6)), 0.04, 3)
    for s in (-1, 1):
        quad(g, "Tarp", [(-5.5, 0, 6), (5.5, 0, 6), (5.5, s * 5.0, 0.4), (-5.5, s * 5.0, 0.4)], (0, 0, 0))
        quad(g, "Tarp", [(-5.5, 0, 6), (5.5, 0, 6), (5.5, s * 5.0, 0.4), (-5.5, s * 5.0, 0.4)], (0, s * 20, 20))
    blk(g, "Blanket", -2, 3, 1, 3.6, 0, 0.3)
    blk(g, "Cardboard", -4, -2.5, 1.2, 2.6, 0, 1.0)


# ------------------------------------------------------------------ Haven, on the surface

def scrap_wall(g):
    """26 along x, 10 tall, centred on the greybox wall (2 thick at y 0); the outside is -y."""
    for x in (-13, -6.5, 0, 6.5, 13):
        tube(g, "Timber", Vector((x, -1.4, 0)), Vector((x + rng.uniform(-0.2, 0.2), -1.4, 11)), 0.3, 6)
        tube(g, "Timber", Vector((x, 1.4, 0)), Vector((x, 1.4, 10.4)), 0.25, 6)
    for side, y in ((-1, -1.2), (1, 1.2)):
        x = -13.0
        while x < 13:
            w = rng.uniform(2.4, 3.4)
            h0 = rng.uniform(0.2, 1.4)
            h1 = rng.uniform(8.6, 10.2)
            mat = rng.choice(["Tin", "Tin", "TinBlue", "TinRed"]) if side < 0 else "Tin"
            o = Vector((x, y, h0))
            if side < 0:
                corrugated(g, mat, o + Vector((min(w, 13 - x), 0, 0)), (-1, 0, 0), (0, 0, 1), min(w, 13 - x), h1 - h0, rust=0.4)
            else:
                corrugated(g, mat, o, (1, 0, 0), (0, 0, 1), min(w, 13 - x), h1 - h0, rust=0.3)
            x += w - 0.3
    for z in (2.5, 7.5):
        tube(g, "Timber", Vector((-13, -1.6, z)), Vector((13, -1.6, z)), 0.18, 6)
    for row in range(3):
        x = -13 + (0.75 if row % 2 else 0)
        while x < 12.4:
            B.block(g, "Sandbag", (x + 0.8, -2.4, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.08, 0.08))
            x += 1.7
    n = 60
    prev = None
    for i in range(n + 1):
        f = i / n
        a = f * 16 * math.tau
        p = Vector((-13 + f * 26, -1.4 + math.cos(a) * 0.45, 11.0 + math.sin(a) * 0.45))
        if prev is not None:
            tube(g, "Wire", prev, p, 0.03, 3)
        prev = p


def haven_gate(g):
    """A frame over a 24-wide gap in the compound wall (the outside -y): two heavy posts, a beam
    with a board and a lamp, a leaf of scrap swung open inside."""
    for x in (-12.6, 12.6):
        blk(g, "Timber", x - 0.7, x + 0.7, -0.7, 0.7, 0, 14)
        for row in range(4):
            B.block(g, "Sandbag", (x + (1.6 if x > 0 else -1.6), -1.8, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.1, 0.1))
    blk(g, "Timber", -13.4, 13.4, -0.6, 0.6, 13, 14.4)
    blk(g, "Board", -6, 6, -0.75, -0.6, 10.6, 12.8)
    tube(g, "Steel", Vector((0, -0.6, 13)), Vector((0, -2.2, 12.6)), 0.08, 4)
    blk(g, "Lamp", -0.4, 0.4, -2.6, -1.8, 11.9, 12.5)
    # a gate leaf of scrap swung back inside
    o = Vector((11.8, 1.0, 0.4))
    corrugated(g, "Tin", o, Vector((-0.3, 1, 0)), (0, 0, 1), 10, 8.5, rust=0.4)
    for z in (1.0, 4.6, 8.2):
        tube(g, "Timber", o + Vector((0, 0, z)), o + Vector((-0.3, 1, 0)).normalized() * 10 + Vector((0, 0, z)), 0.15, 6)


def hatch_house(g):
    """A tin shed over the hatch, open to -y: three walls, a roof, a lamp, a board."""
    w, d, h = 5.0, 4.5, 8.0
    for x0, x1, y0, y1 in ((-w, w, d - 0.2, d), (-w, -w + 0.2, -d, d), (w - 0.2, w, -d, d)):
        blk(g, "Timber", x0, x1, y0, y1, 0, 0.3)
    for x in (-w, w):
        for y in (-d, d):
            tube(g, "Timber", Vector((x, y, 0)), Vector((x, y, h + 0.4)), 0.2, 6)
    corrugated(g, "Tin", (-w, d, 0.3), (1, 0, 0), (0, 0, 1), 2 * w, h - 0.3, rust=0.35)
    corrugated(g, "TinBlue", (-w, -d, 0.3), (0, 1, 0), (0, 0, 1), 2 * d, h - 0.3, rust=0.3)
    corrugated(g, "Tin", (w, d, 0.3), (0, -1, 0), (0, 0, 1), 2 * d, h - 0.3, rust=0.35)
    corrugated(g, "Tin", (-w - 0.6, d + 0.6, h + 0.6), (1, 0, 0), Vector((0, -2 * d - 1.6, -1.2)), 2 * w + 1.2, 2 * d + 1.8, rust=0.3)
    blk(g, "Board", -3, 3, -d - 0.15, -d + 0.05, h - 1.6, h - 0.2)
    tube(g, "Steel", Vector((0, -d, h - 0.2)), Vector((0, -d - 1.2, h - 0.4)), 0.06, 4)
    blk(g, "Lamp", -0.3, 0.3, -d - 1.5, -d - 0.9, h - 1.0, h - 0.4)
    for row in range(2):
        for s in (-1, 1):
            B.block(g, "Sandbag", (s * (w - 1.2), -d - 1.0, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.1, 0.1))


def lamp_post(g):
    tube(g, "Timber", Vector((0, 0, 0)), Vector((0, 0, 11)), 0.25, 6)
    tube(g, "Timber", Vector((0, 0, 10.2)), Vector((0, -2.2, 10.6)), 0.12, 6)
    tube(g, "Wire", Vector((0, -2.2, 10.6)), Vector((0, -2.2, 9.6)), 0.03, 3)
    B.tube(g, "Steel", (0, -2.2, 9.7), (0, -2.2, 9.3), 0.15, 0.55, 8)
    blk(g, "Lamp", -0.2, 0.2, -2.4, -2.0, 9.0, 9.35)


PIECES = {
    "Hall": hall, "Tunnel": tunnel, "Collapse": collapse, "BrickFront": brick_front, "CanopyBay": canopy_bay,
    "Pendant": pendant, "Bench": bench, "Bin": litter_bin, "ClockPost": clock_post, "DangerSign": danger_sign,
    "FencePanel": fence_panel, "Barricade": barricade, "Stairwell": stairwell, "TrainCar": train_car,
    "StallSupplies": lambda g: stall(g, "supplies"), "StallGuns": lambda g: stall(g, "guns"),
    "StallFence": lambda g: stall(g, "fence"), "StallRepairs": lambda g: stall(g, "repairs"),
    "StashLocker": stash_locker, "Wardrobe": wardrobe, "Workbench": workbench, "FireDrum": fire_drum,
    "MedicCorner": medic_corner, "WardenDesk": warden_desk, "Kitchen": kitchen, "DrawingBoard": drawing_board,
    "Laundry": laundry, "Bedroll": bedroll, "TarpTent": tarp_tent,
    "ScrapWall": scrap_wall, "HavenGate": haven_gate, "HatchHouse": hatch_house, "LampPost": lamp_post,
}


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    for name, fn in PIECES.items():
        fn(name)
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as Hs

    objs = Hs.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    out = os.path.join(ROOT, "assets", "export", "Hub_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Hub_Kit.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
