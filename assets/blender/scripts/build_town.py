"""Town houses, built to the benchmark street's standard (build_benchmark.py's walls, windows and
rooms, reused): real openings with deep reveals and an inner skin, double-hung sashes with dark
rooms behind them, sills and lintels, a panelled door in a surround, a porch on brackets, a
plinth, a gable roof with thickness, eaves, fascia, bargeboards, half-round gutters and
downpipes, and a chimney with pots. Walls are render or clapboard (no brick); the surfaces are
the generated MaterialVariants (AG_Render, AG_Clapboard, AG_PaintedTrim, AG_OldShingles,
AG_StainedConcrete), mapped by scripts/studio/import_town.luau.

    blender -b --factory-startup --python assets/blender/scripts/build_town.py -- .

Exports assets/export/Town_Kit.fbx (meshes <Asset>_<Mat>, each house at the origin, front to -Y,
which is the model's -Z in Roblox) and src/shared/Config/TownLayout.luau (colliders).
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
    ROOT = globals().get("KIT_ROOT", os.getcwd())
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import build_benchmark as B  # noqa: E402

NAME = "Town_Kit"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "town")
Z = Vector((0, 0, 1))
B.TILE.update({"Render": 10, "Clapboard": 10, "Trim": 10, "Shingles": 10, "Concrete": 10, "Gutter": 4, "Door": 10})
colliders = []  # (asset, centre, size)


def solid(asset, x0, x1, y0, y1, z0, z1):
    colliders.append((asset, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0)))


def tri(group, mat, a, b, c, inside):
    a, b, c = Vector(a), Vector(b), Vector(c)
    n = (b - a).cross(c - b)
    t = B.TILE.get(mat, 10)
    pts = [a, b, c]
    if n.dot((a + b + c) / 3 - Vector(inside)) < 0:
        pts = pts[::-1]
    nn = n.normalized()
    s = Z.cross(nn) if abs(nn.z) < 0.9 else Vector((1, 0, 0))
    s.normalize()
    u = nn.cross(s)
    B.add(group, mat, [tuple(p) for p in pts], [(p.dot(s) / t, p.dot(u) / t) for p in pts])


def quad(group, mat, pts, inside):
    a, b, c, d = (Vector(p) for p in pts)
    tri(group, mat, a, b, c, inside)
    tri(group, mat, a, c, d, inside)


class House:
    """A two-storey house, footprint x in [-w, w], y in [-d, d], front wall at y = -d."""

    def __init__(self, asset, w, d, wall, neglect, storeys=2):
        self.a, self.w, self.d, self.wall, self.neglect = asset, w, d, wall, neglect
        self.g0 = 1.6  # ground floor level (on a plinth)
        self.storey = 10.4
        self.top = self.g0 + self.storey * storeys  # wall plate
        self.t = 0.8
        self.storeys = storeys

    def faces(self):
        a, w, d = self.a, self.w, self.d
        return {
            "S": B.Fr(a, (-w, -d, 0), (0, -1, 0), 2 * w),
            "N": B.Fr(a, (w, d, 0), (0, 1, 0), 2 * w),
            "E": B.Fr(a, (w, -d, 0), (1, 0, 0), 2 * d),
            "W": B.Fr(a, (-w, d, 0), (-1, 0, 0), 2 * d),
        }

    def openings(self, side, width):
        """(u0, u1, v0, v1, kind) per opening on a face."""
        g0, s = self.g0, self.storey
        out = []
        win_w, win_h = 3.6, 6.2
        if side in ("S", "N"):
            cols = [width * f for f in (0.18, 0.4, 0.6, 0.82)] if width > 26 else [width * f for f in (0.25, 0.5, 0.75)]
        else:
            cols = [width * f for f in (0.3, 0.7)]
        for floor in range(self.storeys):
            base = g0 + s * floor
            for k, cx in enumerate(cols):
                if side == "S" and floor == 0 and k == len(cols) // 2:
                    out.append((cx - 2.1, cx + 2.1, base, base + 8.0, "door"))
                    continue
                if side == "N" and floor == 0 and k == 0:
                    out.append((cx - 1.9, cx + 1.9, base, base + 7.8, "door"))
                    continue
                out.append((cx - win_w / 2, cx + win_w / 2, base + 2.6, base + 2.6 + win_h, "window"))
        return out

    def walls(self):
        t = self.t
        for side, fr in self.faces().items():
            holes = self.openings(side, fr.w)
            # cut the face into horizontal bands at every opening's top and bottom
            lines = sorted({0.0, self.top, *(h[2] for h in holes), *(h[3] for h in holes)})
            rows = []
            for v0, v1 in zip(lines, lines[1:]):
                spans = [(h[0], h[1]) for h in holes if h[2] <= v0 + 1e-6 and h[3] >= v1 - 1e-6]
                rows.append((v0, v1, spans))
            fr.wall(self.wall, self.top, rows, foot=0.0)
            # the inner skin, facing into the rooms, with the same holes
            inner = B.Fr(self.a, fr.p(fr.w, 0, -t), -fr.n, fr.w)
            inner_rows = [(v0, v1, [(fr.w - b, fr.w - a) for a, b in spans]) for v0, v1, spans in rows]
            inner.wall("Plaster", self.top, inner_rows, foot=self.g0)
            for u0, u1, v0, v1, kind in holes:
                fr.reveal(self.wall, u0, u1, v0, v1, t)
                if kind == "window":
                    condition = B.pick_condition(self.neglect)
                    B.sash(fr, u0, u1, v0, v1, t * 0.7, "Trim", condition, B.pick_dressing())
                    fr.room(u0, u1, v0, v1, t, deep=6.0, spread=2.4)
                    # a sill that throws the rain off, and a plain lintel
                    fr.box("Trim", u0 - 0.35, u1 + 0.35, v0 - 0.28, v0, 0, 0.5)
                    fr.box("Trim", u0 - 0.3, u1 + 0.3, v1, v1 + 0.45, 0, 0.18)
                    # the casing round it
                    fr.box("Trim", u0 - 0.32, u0, v0, v1, 0, 0.14)
                    fr.box("Trim", u1, u1 + 0.32, v0, v1, 0, 0.14)
                else:
                    self.door(fr, u0, u1, v0, v1, side)
            # corner boards and a plinth band, proud of the wall
            fr.box("Concrete", -0.1, fr.w + 0.1, 0, self.g0, 0, 0.35)
            if self.wall == "Clapboard":
                fr.box("Trim", 0, 0.55, self.g0, self.top, 0, 0.18)
                fr.box("Trim", fr.w - 0.55, fr.w, self.g0, self.top, 0, 0.18)
            fr.box("Trim", 0, fr.w, self.top - 0.7, self.top, 0, 0.2)  # frieze under the eaves
            if self.storeys > 1:
                fr.box("Trim", 0, fr.w, self.g0 + self.storey - 0.25, self.g0 + self.storey + 0.2, 0, 0.16)

    def door(self, fr, u0, u1, v0, v1, side):
        t = self.t
        # surround: pilasters and a head with a little cornice
        fr.box("Trim", u0 - 0.7, u0, v0, v1, 0, 0.3)
        fr.box("Trim", u1, u1 + 0.7, v0, v1, 0, 0.3)
        fr.box("Trim", u0 - 0.9, u1 + 0.9, v1, v1 + 0.7, 0, 0.38)
        fr.box("Trim", u0 - 1.1, u1 + 1.1, v1 + 0.7, v1 + 0.95, 0, 0.6)
        # the door, ajar or shut, panelled
        shut = B.rng.random() < 0.55
        back = -t * 0.6
        if shut:
            fr.box("Door", u0 + 0.08, u1 - 0.08, v0 + self.g0 * 0, v1 - 0.08, back, back + 0.2)
            for row in range(3):
                for col in range(2):
                    pu0 = u0 + 0.35 + col * (u1 - u0 - 0.7) / 2 + 0.12
                    pu1 = pu0 + (u1 - u0 - 0.7) / 2 - 0.24
                    pv0 = v0 + 0.5 + row * (v1 - v0 - 1.0) / 3 + 0.12
                    pv1 = pv0 + (v1 - v0 - 1.0) / 3 - 0.24
                    fr.box("Door", pu0, pu1, pv0, pv1, back + 0.2, back + 0.28)
            fr.box("Gutter", u1 - 0.7, u1 - 0.5, (v0 + v1) / 2 - 0.05, (v0 + v1) / 2 + 0.05, back + 0.2, back + 0.45)
        else:
            fr.room(u0, u1, v0, v1, t, deep=7.0, spread=1.2)
        if side == "S":
            self.porch(fr, u0, u1, v0)

    def porch(self, fr, u0, u1, v0):
        """Steps up to the door and a little pitched canopy on two brackets."""
        cx = (u0 + u1) / 2
        for k in range(3):
            z = self.g0 * (k + 1) / 3
            fr.box("Concrete", cx - 3.2 - (2 - k) * 0.2, cx + 3.2 + (2 - k) * 0.2, 0, z, 0, 1.0 + (2 - k) * 1.0)
        top = v0 + 9.8
        for side in (-1, 1):
            bx = cx + side * 2.9
            fr.box("Trim", bx - 0.15, bx + 0.15, top - 2.2, top - 0.2, 0, 1.6)
            # the bracket's diagonal
            B.tube(self.a, "Trim", fr.p(bx, top - 2.0, 0.2), fr.p(bx, top - 0.4, 1.5), 0.1, 0.1, 4)
        # canopy: two slopes on a ridge running out from the wall
        p = fr.p
        l, r = cx - 3.6, cx + 3.6
        ridge_h, eave_h = top + 1.6, top
        out = 2.6
        inside = p(cx, top - 1, 0.5)
        quad(self.a, "Shingles", [p(l, eave_h, 0), p(cx, ridge_h, 0), p(cx, ridge_h, out), p(l, eave_h, out)], inside)
        quad(self.a, "Shingles", [p(cx, ridge_h, 0), p(r, eave_h, 0), p(r, eave_h, out), p(cx, ridge_h, out)], inside)
        tri(self.a, "Trim", p(l, eave_h, out), p(cx, ridge_h, out), p(r, eave_h, out), inside)

    def roof(self, pitch=0.62, over=1.4, gable_over=1.2):
        """A gable roof with its ridge along X: slabs with thickness, shingled on top, fascia and
        bargeboards, gable walls in the wall material, gutters and downpipes."""
        a, w, d, top = self.a, self.w, self.d, self.top
        rise = (d + over) * math.tan(pitch)
        ridge = top + d * math.tan(pitch)
        th = 0.45
        x0, x1 = -w - gable_over, w + gable_over
        for s in (-1, 1):
            eave_y = s * (d + over)
            eave_z = top - over * math.tan(pitch)
            inside = (0, 0, top)
            # top (shingles) and soffit
            quad(a, "Shingles", [(x0, eave_y, eave_z + th), (x1, eave_y, eave_z + th), (x1, 0, ridge + th), (x0, 0, ridge + th)], inside)
            quad(a, "Trim", [(x0, eave_y, eave_z), (x1, eave_y, eave_z), (x1, 0, ridge), (x0, 0, ridge)], (0, 0, ridge + 10))
            # fascia at the eave, and a half-round gutter on it
            quad(a, "Trim", [(x0, eave_y, eave_z - 0.5), (x1, eave_y, eave_z - 0.5), (x1, eave_y, eave_z + th), (x0, eave_y, eave_z + th)], (0, 0, top))
            gy = eave_y + s * 0.32
            for k in range(8):
                q0, q1 = math.pi * k / 8, math.pi * (k + 1) / 8
                p0 = (0, gy + s * math.cos(q0) * 0.3, eave_z - 0.3 - math.sin(q0) * 0.3)
                p1 = (0, gy + s * math.cos(q1) * 0.3, eave_z - 0.3 - math.sin(q1) * 0.3)
                quad(a, "Gutter", [(x0 + 0.3, p0[1], p0[2]), (x1 - 0.3, p0[1], p0[2]), (x1 - 0.3, p1[1], p1[2]), (x0 + 0.3, p1[1], p1[2])], (0, gy, eave_z + 1))
            # downpipes at both corners of the eave
            for x in (-w + 0.6, w - 0.6):
                B.tube(a, "Gutter", (x, gy, eave_z - 0.5), (x, s * (d + 0.35), eave_z - 1.6), 0.16, 0.16, 6)
                B.tube(a, "Gutter", (x, s * (d + 0.35), eave_z - 1.6), (x, s * (d + 0.35), 0.4), 0.16, 0.16, 6)
                B.tube(a, "Gutter", (x, s * (d + 0.35), 0.4), (x, s * (d + 0.9), 0.1), 0.16, 0.16, 6)
            # the slope's end faces at the gables
            for x in (x0, x1):
                quad(a, "Trim", [(x, eave_y, eave_z), (x, eave_y, eave_z + th), (x, 0, ridge + th), (x, 0, ridge)], (0, 0, top))
        # ridge cap
        B.block(a, "Shingles", (0, 0, ridge + th + 0.1), (2 * w + 2 * gable_over, 0.9, 0.3))
        # gable walls, and bargeboards along the verges
        for x, side in ((-w, -1), (w, 1)):
            tri(a, self.wall, (x, -d, top), (x, d, top), (x, 0, ridge), (0, 0, top))
            for s in (-1, 1):
                B.tube(a, "Trim", (x + side * gable_over, s * (d + over), top - over * math.tan(pitch) + 0.1), (x + side * gable_over, 0, ridge + 0.1), 0.22, 0.22, 4)
        # a gable window to the loft
        solid(a, -w, w, -d, d, top, ridge * 0.7 + top * 0.3)

    def chimney(self, side=1):
        a, w, top = self.a, self.w, self.top
        x = side * (w - 2.2)
        ridge = top + self.d * math.tan(0.62)
        B.block(a, self.wall, (x, 1.4, (top + ridge + 4) / 2), (2.6, 2.0, ridge + 4 - top))
        B.block(a, "Concrete", (x, 1.4, ridge + 4.15), (3.0, 2.4, 0.3))
        for k in (-0.55, 0.55):
            B.tube(a, "Concrete", (x + k, 1.4, ridge + 4.3), (x + k, 1.4, ridge + 5.3), 0.32, 0.26, 8)
            B.cap(a, "Dark", (x + k, 1.4, ridge + 5.3), Z, 0.22, 8)

    def floors(self):
        """Floor slabs and a ground-floor skirting, so a broken window shows a floor, not a void."""
        w, d, t = self.w, self.d, self.t
        for k in range(self.storeys):
            z = self.g0 + self.storey * k
            B.block(self.a, "Floor", (0, 0, z - 0.15), (2 * (w - t), 2 * (d - t), 0.3))
        solid(self.a, -w, w, -d, d, 0, self.g0)
        solid(self.a, -w, w, -d, d, self.g0, self.top)

    def ivy(self, side, coverage):
        """Ivy climbing a face from its foot: vines wander up, branch, steer round the windows,
        and carry clumps of leaves standing a little off the wall at every angle."""
        fr = self.faces()[side]
        holes = self.openings(side, fr.w)
        rng = B.rng

        def blocked(u, v):
            for u0, u1, v0, v1, kind in holes:
                pad = 2.2 if kind == "door" else 0.4
                if u0 - pad < u < u1 + pad and v0 - 0.3 < v < v1 + (1.5 if kind == "door" else 0.5):
                    return True
            return False

        roots = max(2, int(fr.w * coverage / 2.2))
        for _ in range(roots):
            u = rng.uniform(0.5, fr.w - 0.5)
            stack = [(u, 0.2, 0.0, rng.uniform(self.top * 0.4, self.top + 1.0) * coverage + self.top * 0.2 * coverage)]
            while stack:
                u, v, heading, reach = stack.pop()
                prev = fr.p(u, v, 0.12)
                while v < reach and v < self.top - 0.3:
                    heading = max(-0.9, min(0.9, heading + rng.uniform(-0.35, 0.35)))
                    nu, nv = u + math.sin(heading) * 0.8, v + math.cos(heading) * 0.8
                    if blocked(nu, nv):
                        heading = 1.0 if rng.random() < 0.5 else -1.0
                        nu, nv = u + math.sin(heading) * 0.8, v + 0.15
                    if nu < 0.2 or nu > fr.w - 0.2:
                        break
                    here = fr.p(nu, nv, 0.12)
                    B.tube(self.a, "Vine", prev, here, 0.06, 0.05, 3, smooth=False)
                    for _ in range(5):
                        lu, lv = nu + rng.uniform(-0.8, 0.8), nv + rng.uniform(-0.5, 0.5)
                        if blocked(lu, lv):
                            continue
                        size = rng.uniform(1.0, 1.7)
                        tilt = rng.uniform(-0.6, 0.6)
                        spin = rng.uniform(0, math.tau)
                        c = fr.p(lu, lv, rng.uniform(0.18, 0.55))
                        a_ = Vector((math.cos(spin), 0, math.sin(spin)))
                        uvec = fr.u * a_.x + Z * a_.z
                        vvec = (fr.u * -a_.z + Z * a_.x) * math.cos(tilt) + fr.n * math.sin(tilt)
                        half = size / 2
                        corners = [c - uvec * half - vvec * half, c + uvec * half - vvec * half, c + uvec * half + vvec * half, c - uvec * half + vvec * half]
                        B.add(self.a, "Ivy", [tuple(q) for q in corners], [(0, 0), (1, 0), (1, 1), (0, 1)])
                    if rng.random() < 0.12:
                        stack.append((nu, nv, heading + rng.choice((-0.8, 0.8)), reach * rng.uniform(0.6, 0.95)))
                    prev, u, v = here, nu, nv

    def grime(self):
        """The alpha grime layer (Grime.png atlas) a hair off each wall: a dirt band along the foot,
        rain streaks from every sill and from the eaves, damp stains and algae between the openings."""
        rng = B.rng
        cells = {"streak": (0.0, 0.5, 0.5, 1.0), "dirt": (0.5, 0.5, 1.0, 1.0), "stain": (0.0, 0.0, 0.5, 0.5), "algae": (0.5, 0.0, 1.0, 0.5)}

        def decal(fr, cell, u0, u1, v0, v1, h=0.035):
            a, b, c, d = cells[cell]
            B.add(self.a, "Grime", [tuple(fr.p(u0, v0, h)), tuple(fr.p(u1, v0, h)), tuple(fr.p(u1, v1, h)), tuple(fr.p(u0, v1, h))],
                  [(a, b), (c, b), (c, d), (a, d)])

        for side, fr in self.faces().items():
            holes = self.openings(side, fr.w)
            u = -0.05
            while u < fr.w:
                step = min(rng.uniform(5, 8), fr.w + 0.05 - u)
                decal(fr, "dirt", u, u + step, 0, rng.uniform(3.0, 4.5), 0.4)
                u += step
            for u0, u1, v0, v1, kind in holes:
                if kind == "window":
                    decal(fr, "streak", u0 - 0.3, u1 + 0.3, v0 - rng.uniform(3.5, 6.5), v0 - 0.25)
            u = 0.0
            while u < fr.w:
                step = min(rng.uniform(5, 8), fr.w - u)
                decal(fr, "streak", u, u + step, self.top - rng.uniform(3, 5.5), self.top - 0.65)
                u += step

            def clear(cu, cv, r):
                return all(not (h[0] - r < cu < h[1] + r and h[2] - r < cv < h[3] + r) for h in holes)

            for cell, count, size in (("stain", 3, (2.5, 5.5)), ("algae", 3, (3.5, 7.0))):
                for _ in range(count):
                    r = rng.uniform(*size) / 2
                    cu = rng.uniform(r, fr.w - r)
                    cv = rng.uniform(1.5, self.top * (0.45 if cell == "algae" else 0.9))
                    if clear(cu, cv, r * 0.6):
                        decal(fr, cell, cu - r, cu + r, cv - r, cv + r)

    def build(self, chimney_side=1, ivy=()):
        self.walls()
        self.roof()
        self.chimney(chimney_side)
        self.floors()
        self.grime()
        for side, coverage in ivy:
            self.ivy(side, coverage)


def build():
    House("TownRender", 15.0, 11.0, "Render", 1.1).build(1, ivy=(("W", 0.9), ("S", 0.45)))
    House("TownBoard", 14.0, 10.5, "Clapboard", 1.3).build(-1, ivy=(("E", 0.6),))
    House("TownRenderWide", 18.0, 11.5, "Render", 1.6).build(-1, ivy=(("S", 0.55), ("E", 0.8)))
    House("TownBungalow", 15.0, 11.0, "Clapboard", 1.4, storeys=1).build(1, ivy=(("W", 0.7),))


def layout():
    def R(p):
        return f"Vector3.new({-p[0]:.3f}, {p[2]:.3f}, {p[1]:.3f})"

    def Rs(s):
        return f"Vector3.new({s[0]:.3f}, {s[2]:.3f}, {s[1]:.3f})"

    lines = ["--!strict", "-- Generated by assets/blender/scripts/build_town.py. Don't edit by hand.",
             "-- Positions are studs from each town house's origin, in Roblox axes.", "", "local Layout = {}", "",
             "Layout.COLLIDERS = table.freeze({"]
    for asset, c, s in colliders:
        lines.append(f'\t{{ asset = "{asset}", position = {R(c)}, size = {Rs(s)} }},')
    lines += ["} :: { { asset: string, position: Vector3, size: Vector3 } })", "", "return table.freeze(Layout)", ""]
    with open(os.path.join(ROOT, "src", "shared", "Config", "TownLayout.luau"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))


PREVIEW_COLORS = {"Grime": (0.3, 0.28, 0.24), "Ivy": (0.18, 0.32, 0.12), "Vine": (0.25, 0.2, 0.15), "Render": (0.85, 0.83, 0.78), "Clapboard": (0.7, 0.74, 0.72), "Trim": (0.9, 0.88, 0.82), "Shingles": (0.22, 0.22, 0.24),
                  "Concrete": (0.55, 0.54, 0.5), "Gutter": (0.15, 0.15, 0.15), "Door": (0.35, 0.25, 0.18), "Plaster": (0.8, 0.78, 0.72),
                  "Floor": (0.4, 0.3, 0.2), "Glass": (0.4, 0.5, 0.55), "Room": (0.04, 0.04, 0.04), "Cloth": (0.5, 0.4, 0.35),
                  "PaintWhite": (0.9, 0.9, 0.88), "Detail": (0.5, 0.45, 0.35), "Dark": (0.08, 0.08, 0.08)}


def render_previews(by_asset):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 900, 640
    world = bpy.data.worlds.new("Preview")
    world.color = (0.32, 0.33, 0.34)
    scene.world = world
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    cam.data.lens = 35
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for asset, objects in by_asset.items():
        for name, other in by_asset.items():
            for obj in other:
                obj.hide_render = name != asset
        cam.location = Vector((-32, -48, 16))
        cam.rotation_euler = (Vector((0, 0, 10)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{asset}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
    build()
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = B.build_meshes()
    by_asset, report = {}, {}
    for name, obj in objs.items():
        asset, mat = name.rsplit("_", 1)
        asset = asset.rstrip("0123456789") if asset not in ("Origin",) else asset
        obj.color = (*PREVIEW_COLORS.get(mat, (0.8, 0.2, 0.8)), 1.0)
        if asset == "Origin":
            continue
        by_asset.setdefault(asset, []).append(obj)
        report[asset] = report.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    render_previews(by_asset)
    layout()
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{NAME}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", path_mode="AUTO",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("BUILD_RESULT", {"assets": len(report), "tris": report, "colliders": len(colliders)})


if __name__ == "__main__":
    main()
