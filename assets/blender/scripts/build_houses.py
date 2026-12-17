"""The house kit, second pass: build_town.py's houses (outside and in, walkable, searchable) with
the weathering and ivy the references ask for.

- Weathering is painted per house from its own geometry (weather_lib): rain run from every sill
  and eave, rising damp with its tide line, dirt splashed up the foot, dark corners, algae by the
  downpipes, render come away to the base coat (or clapboard paint lifting along the boards),
  soot over a burnt-out window; moss, lichen and water tracks on the roof. It lies over the walls
  and roof as a thin alpha shell, so the built-in Plaster, WoodPlanks and RoofShingles keep their
  close-up detail underneath. No stamped decals.
- Ivy is modelled (ivy_lib): vines grown up from the ground round the openings, thick woody
  stems at the foot, thousands of lobed leaves.

    blender -b --factory-startup --python assets/blender/scripts/build_houses.py -- . [Asset ...]

Exports assets/export/Houses_Kit.fbx (meshes <Asset>_<Mat>, as build_town), the weathering and
leaf textures in assets/textures/houses/, and src/shared/Config/TownLayout.luau.
"""

import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    ONLY = sys.argv[sys.argv.index("--") + 2 :]
else:
    ROOT = globals().get("KIT_ROOT", os.getcwd())
    ONLY = []
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))
sys.argv = [sys.argv[0], "--", ROOT]  # build_town reads ROOT the same way

import build_benchmark as B  # noqa: E402
import build_town as T  # noqa: E402
import ivy_lib as IV  # noqa: E402
import ruin_lib as RL  # noqa: E402
import weather_lib as W  # noqa: E402

NAME = "Houses_Kit"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
TEX_DIR = os.path.join(ROOT, "assets", "textures", "houses")
Z = Vector((0, 0, 1))
SKIN = 0.045  # the weathering shell's stand-off from the wall
TRI_LIMIT = 18000  # triangles per mesh (the importer stops near 20k)

# grime colours (sRGB), chosen for the game's cold dusk grade
C = {
    "dirt": W.rgb(96, 88, 76), "streak": W.rgb(66, 64, 60), "streak_dark": W.rgb(48, 47, 45),
    "damp": W.rgb(92, 90, 74), "tide": W.rgb(74, 70, 58), "splash": W.rgb(82, 72, 60),
    "algae": W.rgb(78, 90, 62), "shade": W.rgb(82, 80, 76), "base": W.rgb(156, 152, 144),
    "spall_rim": W.rgb(100, 96, 90), "soot": W.rgb(36, 34, 32), "bare": W.rgb(150, 146, 136),
    "moss_a": W.rgb(86, 98, 56), "moss_b": W.rgb(112, 112, 66), "lichen": W.rgb(164, 162, 140),
    "roof_dark": W.rgb(40, 40, 40), "roof_fade": W.rgb(120, 118, 112),
    # inside
    "in_dirt": W.rgb(78, 68, 56), "in_damp": W.rgb(96, 88, 68), "in_tide": W.rgb(82, 66, 48),
    "in_leak": W.rgb(128, 104, 74), "in_mould": W.rgb(44, 48, 38), "in_plaster": W.rgb(184, 178, 164),
    "in_shade": W.rgb(60, 56, 50),
}


class House(T.House):
    """A town house with painted weathering and modelled ivy. `burnt` names a window (side,
    index) that a fire went out of."""

    def __init__(self, *args, burnt=None, collapse=False, debris=0, blind=(), veranda=False, pitch=None, over=None,
                 stone_chimney=False, battens=False, collapse_dir=None, **kwargs):
        self.burnt = burnt
        self.collapse = collapse
        self.debris_count = debris
        self.blind = tuple(blind)
        self.veranda = veranda
        self.stone_chimney = stone_chimney
        self.battens = battens
        self.collapse_dir = collapse_dir
        super().__init__(*args, **kwargs)
        if pitch:
            self.pitch = pitch
            self.ridge = self.top + self.d * math.tan(pitch)
        if over:
            self.over = over
        self.wrng = random.Random(sum(ord(ch) for ch in self.a) * 31 + 5)
        self.atlas = W.Atlas(1024)
        self.roof_atlas = W.Atlas(1024)
        self.in_atlas = W.Atlas(1024)
        self.in_regions = []  # (name, fr, u_lo, u_hi, z0, z1, holes, k, outer)
        self.canvases = {}
        self.roof_canvases = {}
        self.overlay = []  # (atlas, region, fr-or-fn, pieces)

    # -------------------------------------------------- outside weathering
    def top_line(self, side, width):
        """The face's top edge: the wall plate, or the gable's slopes."""
        if side in ("S", "N"):
            return lambda u: np.full_like(np.asarray(u, dtype=float), self.top) if isinstance(u, np.ndarray) else self.top
        half = width / 2
        rise = self.ridge - self.top

        def line(u):
            if isinstance(u, np.ndarray):
                return self.top + rise * np.clip(1 - np.abs(u - half) / half, 0, 1)
            return self.top + rise * max(0.0, 1 - abs(u - half) / half)

        return line

    def openings(self, side, width):
        if side in getattr(self, "blind", ()):
            return []
        return super().openings(side, width)

    def pipes(self, side, width):
        return [0.6, width - 0.6] if side in ("S", "N") else []

    def make_break(self):
        side, depth = self.collapse_side()
        low = self.g0 + (3.4 if self.storeys > 1 else 2.6)
        return RL.Break(self, side, depth, low, front=-1, seed=sum(map(ord, self.a)))

    def grime(self):
        rng = self.wrng
        self.brk = self.make_break() if self.collapse else None
        strength = max(0.45, min(1.0, self.neglect / 1.5))
        for side, fr in self.faces().items():
            if side in self.blind:
                continue
            width = fr.w
            gable = side in ("E", "W")
            height = self.ridge + 0.2 if gable else self.top
            holes = self.openings(side, width)
            line = self.top_line(side, width)
            name = f"{self.a}_{side}"
            self.atlas.add(name, width, height)
            self.overlay.append(("wall", name, side, width, height, gable))
            self.canvases[name] = (side, width, height, holes, line, strength)
        # roof slopes
        x0, x1 = -self.w - 1.2, self.w + 1.2
        eave_z = self.top - self.over * math.tan(self.pitch)
        slope = math.hypot(self.d + self.over, self.ridge - eave_z)
        for s in (-1, 1):
            name = f"{self.a}_R{'S' if s < 0 else 'N'}"
            self.roof_atlas.add(name, x1 - x0, slope)
            self.roof_canvases[name] = (s, x1 - x0, slope)

    def paint(self):
        """Packs the atlases and paints every region (after `grime` registered them)."""
        rng = np.random.default_rng(sum(ord(ch) for ch in self.a))
        self.atlas.pack()
        self.roof_atlas.pack()
        painted = {}
        for name, (side, width, height, holes, line, strength) in self.canvases.items():
            cv = W.Canvas(width, height, self.atlas.px, rng)
            self.paint_wall(cv, side, holes, line, strength)
            painted[name] = cv
        self.wall_img = self.atlas.compose(painted, C["streak"])
        painted = {}
        for name, (s, width, slope) in self.roof_canvases.items():
            cv = W.Canvas(width, slope, self.roof_atlas.px, rng)
            self.paint_roof(cv, s, width, slope)
            painted[name] = cv
        self.roof_img = self.roof_atlas.compose(painted, C["roof_dark"])
        if self.in_regions:
            self.in_atlas.pack()
            painted = {}
            for name, fr, u_lo, u_hi, z0, z1, holes, k, outer in self.in_regions:
                cv = W.Canvas(u_hi - u_lo, z1 - z0, self.in_atlas.px, rng)
                if fr == "ceiling":
                    self.paint_ceiling(cv, holes)
                else:
                    self.paint_inside(cv, [(a - u_lo, b - u_lo, c - z0, d - z0) for a, b, c, d in holes], k, outer)
                painted[name] = cv
            self.in_img = self.in_atlas.compose(painted, C["in_dirt"])

    def paint_wall(self, cv, side, holes, line, k):
        render = self.wall == "Render"
        north = side == "N"
        windows = [h for h in holes if h[4] == "window"]
        # the whole face: low mottled dirt, darker toward the corners and under the eave
        W.mottle(cv, 0.38 * k, C["dirt"], cell=6.0)
        W.corner_shade(cv, 0.5 * k, C["shade"], top=line, reach=0.9)
        # rain off the eave and the gutter, heavier at the downpipes' joints
        gable = side in ("E", "W")
        W.streaks(cv, 0.0, cv.w, line(cv.U) - 0.65, (3.5 + 4 * k) * (1.2 if north else 1.0), (0.55 if gable else 0.95) * k, C["streak"])
        for pu in self.pipes(side, cv.w):
            W.streaks(cv, pu - 0.8, pu + 0.8, self.top - 0.6, 9 + 8 * k, 1.0 * k, C["streak_dark"], jag=0.2)
            cv.over(C["algae"], np.exp(-((cv.U - pu) / 0.55) ** 2) * W.smoothstep(4.5, 0.0, cv.V) * 0.45 * k * cv.noise(0.8, octaves=2))
        # every sill sheds a run of dirt, heaviest off its ends
        for u0, u1, v0, v1, kind in windows:
            W.rim(cv, u0, u1, v0, v1, 0.4 * k, C["shade"])
            W.streaks(cv, u0 - 0.3, u1 + 0.3, v0 - 0.35, 2.5 + 5.0 * k, 0.55 * k, C["streak"], end_bias=1.6, middle=0.35)
            W.streaks(cv, u0 - 0.3, u1 + 0.3, v1 + 0.6, 1.0 + 1.0 * k, 0.3 * k, C["streak"])
        for u0, u1, v0, v1, kind in holes:
            if kind == "door":
                W.rim(cv, u0 - 0.7, u1 + 0.7, v0, v1 + 0.9, 0.2 * k, C["shade"], reach=0.5)
        # the foot: splash, rising damp with its tide mark, algae on the cold side
        W.splash(cv, 1.6 + 0.8 * k, 0.95 * k, C["splash"])
        W.rising_damp(cv, 2.6 + 2.4 * k, 0.8 * k, C["damp"], C["tide"])
        if north or self.neglect > 1.3:
            n = cv.noise(1.4, octaves=3)
            cv.over(C["algae"], W.smoothstep(0.55, 0.75, n) * W.smoothstep(5.0, 0.5, cv.V) * 0.4 * k)
        # what's come away
        if render:
            bias = W.smoothstep(4.0, 0.0, cv.V) + np.exp(-np.minimum(cv.U, cv.w - cv.U) / 1.2)
            for u0, u1, v0, v1, kind in windows:
                bias = bias + np.exp(-(((cv.U - (u0 + u1) / 2) / ((u1 - u0) * 0.8)) ** 2) - ((cv.V - (v0 - 1.2)) / 1.2) ** 2)
            W.spalling(cv, 0.35 + 0.65 * k, C["base"], C["spall_rim"], bias=np.clip(bias, 0, 1))
        elif self.wall == "Timber":
            # stained boards gone silver where the weather reaches, rotting dark at the foot
            n = cv.noise(3.0, 0.4, octaves=3)
            cv.over(C["bare"], W.smoothstep(0.45, 0.8, n) * 0.45 * k * W.smoothstep(1.0, 6.0, cv.V))
            cv.over(C["streak_dark"], W.smoothstep(2.2, 0.0, cv.V) * 0.5 * k * (0.6 + 0.4 * cv.noise(0.6, octaves=2)))
        else:
            W.peeling_boards(cv, 0.3 + 0.7 * k, C["bare"])
        if self.burnt and self.burnt[0] == side:
            u0, u1, v0, v1, _ = windows[self.burnt[1] % len(windows)]
            W.plume(cv, (u0 + u1) / 2, v1 - 0.6, u1 - u0, 9.0, 0.95, C["soot"])
            W.rim(cv, u0, u1, v0, v1, 0.75, C["soot"], reach=0.5)
        if self.brk is not None:
            fr = self.faces()[side]
            cols = []
            for u in cv.U[0]:
                q = fr.p(float(u), 0, -self.t / 2)
                cols.append(self.brk.z(q.x, q.y))
            zs = np.array(cols)[None, :]
            finite = np.isfinite(zs)
            zs = np.where(finite, zs, 1e6)
            band = 0.35 + 1.1 * cv.noise(0.8, 0.5, octaves=3)
            core = (cv.V < zs) & (cv.V > zs - band)
            edge = (cv.V <= zs - band) & (cv.V > zs - band - 0.25)
            cv.over(C["spall_rim"], edge * 0.6)
            cv.over(W.rgb(124, 120, 112), core * (0.75 + 0.2 * cv.noise(0.3, octaves=2)))
        for u0, u1, v0, v1, kind in holes:
            cv.hole(u0 + 0.02, u1 - 0.02, v0 + 0.02, v1 - 0.02)
        if side in ("E", "W"):
            cv.keep_below(line)

    def porch(self, fr, u0, u1, v0):
        if not self.veranda:
            return super().porch(fr, u0, u1, v0)
        a, g0 = self.a, self.g0
        rng = self.wrng
        depth = 5.6
        post = 0.7 if self.wall == "Timber" else 0.45
        ua, ub = 0.6, fr.w - 0.6
        cx = (u0 + u1) / 2
        fr.box("Board", ua, ub, g0 - 0.35, g0, 0, depth)
        p_a, p_b = fr.p(ua, 0, 0), fr.p(ub, g0, depth)
        T.solid(a, min(p_a.x, p_b.x), max(p_a.x, p_b.x), min(p_a.y, p_b.y), max(p_a.y, p_b.y), 0, g0)
        for k in range(3):  # steps down at the door
            z = g0 * (k + 1) / 4
            out = depth + (3 - k) * 0.95
            fr.box("Board", cx - 2.4, cx + 2.4, z - 0.25, z, depth, out)
            q0, q1 = fr.p(cx - 2.4, 0, depth), fr.p(cx + 2.4, z, out)
            T.solid(a, min(q0.x, q1.x), max(q0.x, q1.x), min(q0.y, q1.y), max(q0.y, q1.y), 0, z)
        top = g0 + 8.4
        posts = []
        n = max(2, int((ub - ua) / 4.4))
        for i in range(n + 1):
            u = ua + 0.3 + (ub - ua - 0.6) * i / n
            if abs(u - cx) < 2.6:
                continue
            posts.append(u)
            lean = rng.uniform(-0.04, 0.04) * self.neglect
            fr.box("Beam" if self.wall == "Timber" else "Trim", u - post / 2, u + post / 2, g0, top, depth - 0.3 - post, depth - 0.3)
        # railing between the posts, a baluster gone here and there
        rail = "Beam" if self.wall == "Timber" else "Trim"
        for i in range(len(posts) - 1):
            r0, r1 = posts[i] + post / 2, posts[i + 1] - post / 2
            if r1 - r0 < 0.5:
                continue
            for z0_, z1_ in ((g0 + 0.4, g0 + 0.6), (g0 + 3.1, g0 + 3.35)):
                fr.box(rail, r0, r1, z0_, z1_, depth - 0.5, depth - 0.3)
            u = r0 + 0.35
            while u < r1 - 0.2:
                if rng.random() > 0.12 * self.neglect:
                    fr.box(rail, u - 0.07, u + 0.07, g0 + 0.6, g0 + 3.1, depth - 0.46, depth - 0.34)
                u += 0.62
        # the lean-to roof over it
        p = fr.p
        hi, lo = g0 + 9.6, top
        inside = p(fr.w / 2, g0 + 4, 2)
        T.quad(a, "Shingles", [p(ua - 0.4, hi, 0), p(ub + 0.4, hi, 0), p(ub + 0.4, lo, depth + 0.5), p(ua - 0.4, lo, depth + 0.5)], inside)
        T.quad(a, "Beam", [p(ua - 0.4, hi - 0.3, 0), p(ub + 0.4, hi - 0.3, 0), p(ub + 0.4, lo - 0.3, depth + 0.5), p(ua - 0.4, lo - 0.3, depth + 0.5)], p(fr.w / 2, hi + 4, 2))
        fr.box("Trim" if self.wall != "Timber" else "Beam", ua - 0.4, ub + 0.4, lo - 0.6, lo, depth + 0.2, depth + 0.5)

    def chimney(self):
        if not self.stone_chimney:
            return super().chimney()
        a, side = self.a, self.side
        x = side * (self.w + 1.3)
        top = self.ridge + 3.0
        B.block(a, "Stone", (x, 0, 3.0), (3.0, 5.0, 6.0))
        B.block(a, "Stone", (x, 0, (6.0 + top) / 2), (2.4, 3.6, top - 6.0))
        B.block(a, "Stone", (x, 0, top + 0.2), (2.8, 4.0, 0.4))
        T.solid(a, x - 1.5, x + 1.5, -2.5, 2.5, 0, top)

    def batten(self):
        """Board-and-batten: a strip over every joint, broken round the openings."""
        for side, fr in self.faces().items():
            holes = self.openings(side, fr.w)
            line = self.top_line(side, fr.w)
            u = 0.9
            while u < fr.w - 0.5:
                top = min(line(u - 0.1), line(u + 0.1)) - 0.3
                spans = [(self.g0, top)]
                for h0, h1, v0, v1, kind in holes:
                    if h0 - 0.4 < u < h1 + 0.4:
                        spans = [(a_, min(b_, v0 - 0.3)) for a_, b_ in spans if a_ < v0 - 0.3] + [(max(a_, v1 + 0.5), b_) for a_, b_ in spans if b_ > v1 + 0.5]
                for v0, v1 in spans:
                    if v1 - v0 > 0.4:
                        fr.box("Beam", u - 0.09, u + 0.09, v0, v1, 0, 0.12)
                u += 1.5

    # -------------------------------------------------- inside weathering
    def decay(self, fr, u_lo, u_hi, z0, z1, holes, k):
        """build_town stamped decals here; this registers the wall for a painted shell instead."""
        if u_hi - u_lo < 0.4:
            return
        name = f"{self.a}_I{len(self.in_regions)}"
        on_x = abs(abs(fr.o.x) - (self.w - self.t)) < 0.05 and abs(fr.n.x) > 0.5
        on_y = abs(abs(fr.o.y) - (self.d - self.t)) < 0.05 and abs(fr.n.y) > 0.5
        self.in_atlas.add(name, u_hi - u_lo, z1 - z0)
        self.in_regions.append((name, fr, u_lo, u_hi, z0, z1, list(holes), k, on_x or on_y))

    def paint_inside(self, cv, holes, k, outer):
        """A room's wall: grubby above the skirting, darker into the corners and under the ceiling,
        damp climbing the outside walls (with its tide line), brown leak stains running down from
        the ceiling, mould in the top corners, paint gone from patches of plaster."""
        n = max(0.5, min(1.2, self.neglect / 1.3))
        ground = k == 0
        W.mottle(cv, 0.26 * n, C["in_dirt"], cell=4.0)
        band = W.smoothstep(0.5, 0.9, cv.V) * W.smoothstep(3.2, 1.0, cv.V)
        cv.over(C["in_dirt"], band * 0.3 * n * (0.6 + 0.4 * cv.noise(1.5, octaves=2)))
        W.corner_shade(cv, 0.45 * n, C["in_shade"], top=lambda u: cv.h, reach=0.9)
        if outer:
            W.rising_damp(cv, (2.2 if ground else 1.0) + 1.6 * n, (0.55 if ground else 0.3) * n, C["in_damp"], C["in_tide"])
        # leaks from the ceiling: soft brown stains with a darker edge where the water stopped
        for _ in range(int(cv.w / 5 * n + self.wrng.random())):
            cu = self.wrng.uniform(0.5, max(0.6, cv.w - 0.5))
            width = self.wrng.uniform(1.0, 2.6)
            depth = self.wrng.uniform(1.5, 4.5) * n
            shape = np.exp(-((cv.U - cu) / width) ** 2) * W.smoothstep(cv.h - depth * (0.6 + 0.6 * cv.noise(2.0, 0.8)), cv.h, cv.V)
            shape *= 0.7 + 0.3 * cv.noise(0.8, octaves=2)
            cv.over(C["in_leak"], W.smoothstep(0.15, 0.5, shape) * 0.55)
            cv.over(C["in_tide"], np.exp(-((shape - 0.18) / 0.05) ** 2) * 0.35)
        # mould gathering in the top corners and along the cold walls
        m = cv.noise(0.35, octaves=3) * 0.55 + cv.noise(2.5, octaves=2) * 0.45
        where = np.maximum(np.exp(-cv.U / 1.4), np.exp(-(cv.w - cv.U) / 1.4)) * np.exp(-(cv.h - cv.V) / 1.8)
        if outer:
            where = np.maximum(where, W.smoothstep(2.5, 0.3, cv.V) * 0.6)
        cv.over(C["in_mould"], W.smoothstep(0.5, 0.75, m * (0.6 + 0.6 * where)) * where * 0.75 * n)
        # paint gone
        p = cv.noise(1.2, octaves=4, gain=0.6) * 0.7 + cv.noise(5.0) * 0.3
        flake = W.smoothstep(0.74 - 0.05 * n, 0.84 - 0.05 * n, p)
        cv.over(C["in_plaster"], flake * 0.28)
        for u0, u1, v0, v1 in holes:
            W.rim(cv, u0, u1, v0, v1, 0.25 * n, C["in_shade"], reach=0.3)
            cv.hole(u0 + 0.02, u1 - 0.02, v0 + 0.02, v1 - 0.02)

    def inside_mesh(self):
        for name, fr, u_lo, u_hi, z0, z1, holes, k, outer in self.in_regions:
            if fr == "ceiling":
                x0, x1, y0, y1, zc = u_lo, u_hi, z0, z1, k
                pts = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]  # facing down
                B.add(self.a, "Inside", [(x, y, zc) for x, y in pts], [self.in_atlas.uv(name, x - x0, y - y0) for x, y in pts])
                continue
            pts = [(u_lo, z0), (u_hi, z0), (u_hi, z1), (u_lo, z1)]
            B.add(self.a, "Inside", [tuple(fr.p(u, v, 0.03)) for u, v in pts],
                  [self.in_atlas.uv(name, u - u_lo, v - z0) for u, v in pts])

    def paint_ceiling(self, cv, hole):
        n = max(0.5, min(1.2, self.neglect / 1.3))
        W.mottle(cv, 0.22 * n, C["in_dirt"], cell=5.0)
        edge = np.minimum(np.minimum(cv.U, cv.w - cv.U), np.minimum(cv.V, cv.h - cv.V))
        cv.over(C["in_shade"], np.exp(-edge / 1.0) * 0.4 * n)
        for _ in range(1 + int(self.wrng.random() * 2.5 * n)):
            cu, cvv = self.wrng.uniform(0.2, 0.8) * cv.w, self.wrng.uniform(0.2, 0.8) * cv.h
            r = self.wrng.uniform(1.2, 3.0)
            d = np.sqrt((cv.U - cu) ** 2 + (cv.V - cvv) ** 2) / r
            d = d * (0.75 + 0.5 * cv.noise(1.2, octaves=3))
            cv.over(C["in_leak"], W.smoothstep(1.0, 0.4, d) * 0.5)
            for ring in (0.62, 0.9):
                cv.over(C["in_tide"], np.exp(-((d - ring) / 0.05) ** 2) * 0.32)
        m = cv.noise(0.4, octaves=3) * 0.6 + cv.noise(2.0) * 0.4
        cv.over(C["in_mould"], W.smoothstep(0.55, 0.8, m) * np.exp(-edge / 1.4) * 0.6 * n)
        if hole:
            hx0, hx1, hy0, hy1 = hole
            W.rim(cv, hx0, hx1, hy0, hy1, 0.6, C["in_tide"], reach=0.6)
            cv.hole(hx0 + 0.05, hx1 - 0.05, hy0 + 0.05, hy1 - 0.05)

    def floor_litter(self, k, room, name):
        """What lies on the floor, modelled: papers, plaster come down, leaves blown in at the open
        doors and broken windows. The ceiling gets its stains painted (a region of the inside atlas)."""
        a = self.a
        rng = self.wrng
        x0, x1, y0, y1 = room
        z = self.fl[k]
        count = int(rng.uniform(3, 9) * min(1.4, self.neglect))
        for _ in range(count):
            cx, cy = rng.uniform(x0 + 0.6, x1 - 0.6), rng.uniform(y0 + 0.6, y1 - 0.6)
            paper(a, cx, cy, z, rng)
            if rng.random() < 0.4:  # papers lie in drifts
                for _ in range(rng.randint(1, 4)):
                    paper(a, cx + rng.uniform(-0.9, 0.9), cy + rng.uniform(-0.9, 0.9), z + 0.01, rng)
        for _ in range(int(rng.uniform(0, 4) * self.neglect)):
            s_ = rng.uniform(0.15, 0.5)
            B.block(a, "Ceiling", (rng.uniform(x0 + 0.5, x1 - 0.5), rng.uniform(y0 + 0.5, y1 - 0.5), z + s_ * 0.2), (s_, s_ * rng.uniform(0.6, 1.0), s_ * 0.4), yaw=rng.uniform(0, math.pi))
        piles = []
        if name in ("hall", "utility"):
            for hk, axis, pos, lo, hi, hz0, hz1, kind in self.holes:
                if hk == k and kind == "door" and abs(abs(pos) - (self.d - self.t)) < 0.1 and x0 - 1 < (lo + hi) / 2 < x1 + 1:
                    into = 1 if pos < 0 else -1
                    piles.append(((lo + hi) / 2, pos + into * 1.8, 2.2, 90))
        for bk, bx, by in self.broken:
            if bk == k and x0 <= bx <= x1 and y0 <= by <= y1:
                piles.append((bx, by, 1.6, 50))
        for px, py, r, n_ in piles:
            dead_leaves(a, px, py, z, r, int(n_ * min(1.4, self.neglect)), rng, room)
        # the ceiling over this room
        zc = self.ceiling(k) - 0.03
        hole = None
        if k == self.storeys - 1 and getattr(self, "hole", None):
            hx0, hx1, hy0, hy1 = self.hole
            if hx0 < x1 and hx1 > x0 and hy0 < y1 and hy1 > y0:
                hole = (hx0 - x0, hx1 - x0, hy0 - y0, hy1 - y0)
        cname = f"{a}_C{len(self.in_regions)}"
        self.in_atlas.add(cname, x1 - x0, y1 - y0)
        self.in_regions.append((cname, "ceiling", x0, x1, y0, y1, hole, zc, False))

    def breach_rect(self):
        if not self.roof_hole:
            return None
        hx0 = self.xi0 + 3.0 if self.ceiling_hole in ("bedroom", "living") else self.xi1 - 8.0
        return (-1, hx0, hx0 + 5.0, 0.3, 0.72)

    def paint_roof(self, cv, s, width, slope):
        k = max(0.45, min(1.0, self.neglect / 1.5))
        back = s > 0
        near_eave = W.smoothstep(slope * 0.5, 0.0, cv.V)
        W.mottle(cv, 0.28 * k, C["roof_fade"], cell=5.0)
        # water tracks down the slope
        lines = cv.noise(5.0, 0.3, octaves=2)
        cv.over(C["roof_dark"], W.smoothstep(0.55, 0.8, lines) * 0.35 * k)
        W.moss(cv, (0.55 if back else 0.3) + 0.45 * k, (C["moss_a"], C["moss_b"]), near_edge=near_eave)
        W.lichen(cv, k, C["lichen"])
        cv.over(C["roof_dark"], np.exp(-cv.V / 0.5) * 0.4)
        hole = self.breach_rect()
        if hole and hole[0] == s:
            _, hx0, hx1, f0, f1 = hole
            x0 = -self.w - 1.2
            cv.hole(hx0 - x0, hx1 - x0, f0 * slope, f1 * slope)

    def overlay_mesh(self):
        """The alpha shells, UV'd into the atlases."""
        a = self.a
        faces = self.faces()
        for _, name, side, width, height, gable in self.overlay:
            fr = faces[side]
            at = self.atlas

            def P(u, v, h=SKIN):
                return tuple(fr.p(u, v, h))

            def UV(u, v):
                return at.uv(name, max(0.0, min(width, u)), max(0.0, min(height, v)))

            pts = [(0, 0), (width, 0), (width, self.top), (0, self.top)]
            B.add(a, "Weather", [P(*q) for q in pts], [UV(*q) for q in pts])
            if gable:
                tri = [(0, self.top), (width, self.top), (width / 2, self.ridge + 0.05)]
                B.add(a, "Weather", [P(*q) for q in tri], [UV(*q) for q in tri])
            # the plinth's face, which stands proud of the wall
            pl = [(-0.1, 0), (width + 0.1, 0), (width + 0.1, self.g0), (-0.1, self.g0)]
            B.add(a, "Weather", [P(u, v, 0.35 + SKIN) for u, v in pl], [UV(u, v) for u, v in pl])
        # roof slopes
        x0, x1 = -self.w - 1.2, self.w + 1.2
        th = 0.45
        eave_z = self.top - self.over * math.tan(self.pitch)
        slope = math.hypot(self.d + self.over, self.ridge - eave_z)
        for s in (-1, 1):
            name = f"{a}_R{'S' if s < 0 else 'N'}"
            eave_y = s * (self.d + self.over)
            n = Vector((0, s * math.sin(self.pitch), math.cos(self.pitch)))

            def RP(x, f):
                return tuple(Vector((x, eave_y * (1 - f), (eave_z + th) * (1 - f) + (self.ridge + th) * f)) + n * 0.05)

            pts = [(x0, 0.0), (x1, 0.0), (x1, 1.0), (x0, 1.0)]
            verts = [RP(x, f) for x, f in pts]
            uvs = [self.roof_atlas.uv(name, x - x0, f * slope) for x, f in pts]
            if (Vector(verts[1]) - Vector(verts[0])).cross(Vector(verts[2]) - Vector(verts[1])).dot(n) < 0:
                verts, uvs = verts[::-1], uvs[::-1]
            B.add(a, "RoofWeather", verts, uvs)

    def roof(self, gable_over=1.2):
        # build_town's roof, without its stamped moss decals (the painted shell does that now) and
        # with its underside in dark boards, not white trim (it shows wherever the roof is broken)
        add = B.add
        ridge = self.ridge

        def no_decals(group, mat, pts, uvs):
            if mat == "Grime":
                return
            if mat == "Trim" and min(q[2] for q in pts) > self.top - 2 and max(q[2] for q in pts) > self.top + 1:
                zs = [q[2] for q in pts]
                if max(zs) - min(zs) > 1 and max(q[0] for q in pts) - min(q[0] for q in pts) > 1.5:
                    mat = "Beam"
            add(group, mat, pts, uvs)

        B.add = no_decals
        try:
            super().roof(gable_over)
        finally:
            B.add = add

    # -------------------------------------------------- ivy
    def ivy(self, side, coverage):
        rng = self.wrng
        fr = self.faces()[side]
        holes = self.openings(side, fr.w)
        line = self.top_line(side, fr.w)

        def blocked(u, v):
            for u0, u1, v0, v1, kind in holes:
                if kind == "door":
                    if u0 - 1.4 < u < u1 + 1.4 and v < v1 + 1.6:
                        return True
                elif u0 + 0.25 < u < u1 - 0.25 and v0 + 0.1 < v < v1 - 0.1:
                    return True
            return False

        def hard(u, v):
            for u0, u1, v0, v1, kind in holes:
                if kind == "door" and u0 - 0.9 < u < u1 + 0.9 and v < v1 + 1.2:
                    return True
                if kind == "window" and u0 + 0.45 < u < u1 - 0.45 and v0 + 0.4 < v < v1 - 0.3:
                    return True
            return False

        # mats: tight clusters of roots whose stems climb side by side, tallest in the middle
        vines = []
        mats = 1 if coverage < 0.75 else 2
        for _ in range(mats):
            for _try in range(20):
                cu = rng.uniform(1.5, fr.w - 1.5)
                if not blocked(cu, 0.5):
                    break
            half = rng.uniform(2.2, 3.4) * (0.7 + coverage * 0.6)
            count = max(4, int(half * 2 / 0.55))
            root_u = [min(fr.w - 0.3, max(0.3, cu - half + (k + rng.random()) * 2 * half / count)) for k in range(count)]
            peak = (self.top + 2.5) * min(1.05, 0.45 + coverage * 0.65)
            for u in root_u:
                shape = math.exp(-((u - cu) / (half * 0.85)) ** 2)
                reach = peak * (0.35 + 0.65 * shape) * rng.uniform(0.85, 1.1)
                vines += IV.grow(fr.w, line, blocked, 1, reach, rng, root_u=[u], branch=0.03, max_gen=2)
        # a few runners striking out on their own
        runners = [rng.uniform(0.5, fr.w - 0.5) for _ in range(max(1, int(fr.w * coverage / 9)))]
        vines += IV.grow(fr.w, line, blocked, len(runners), (self.top + 2) * coverage * 0.8, rng, root_u=runners, branch=0.05, max_gen=2)
        steps = sum(len(v.pts) - 1 for v in vines)
        density = min(1.1, 1700.0 / max(1, steps))
        n = IV.leaves_on(fr, vines, rng, B.add, self.a, "IvyLeaf", density=density, blocked_hard=hard)
        IV.stems(fr, vines, B.tube, self.a, "IvyStem")
        self.leaf_count = getattr(self, "leaf_count", 0) + n

    def build(self, ivy=()):
        block = B.block
        B.block = soft_block
        try:
            super().build(ivy=ivy)
            if self.battens:
                self.batten()
        finally:
            B.block = block
        self.paint()
        self.overlay_mesh()
        self.inside_mesh()
        if self.collapse:
            self.ruin()
        if self.debris_count:
            self.debris(self.debris_count)

    # -------------------------------------------------- damage
    def collapse_side(self):
        """The end with the bigger rooms falls in (the hall and stair stay whole)."""
        west = self.xa - self.xi0
        east = self.xi1 - self.xb
        side = -1 if west >= east else 1
        if self.collapse_dir:
            side = self.collapse_dir
        depth = min(10.0, max(west, east) - 0.6 + self.t)
        return side, depth

    def ruin(self):
        rng = self.wrng
        a = self.a
        br = self.brk
        side = br.side
        RL.clip_group(B.meshes, a, br.keep, max_edge=0.42)
        # colliders: cut back to the break
        kept = []
        for entry in T.colliders:
            asset, c, size, pitch = entry
            if asset != a or pitch:
                kept.append(entry)
                continue
            x0, x1 = c[0] - size[0] / 2, c[0] + size[0] / 2
            y0, y1 = c[1] - size[1] / 2, c[1] + size[1] / 2
            z0, z1 = c[2] - size[2] / 2, c[2] + size[2] / 2
            if max(br.amount(x, y) for x in (x0, x1) for y in (y0, y1)) <= 0:
                kept.append(entry)
                continue
            # cut into cells of up to 4 studs, then run neighbouring cells of about the same height
            # back together, so a broken wall or floor costs a handful of parts, not hundreds
            nx, ny = max(1, int(math.ceil((x1 - x0) / 4.0))), max(1, int(math.ceil((y1 - y0) / 4.0)))
            grid = {}
            for i in range(nx):
                for j in range(ny):
                    cx0, cx1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                    cy0, cy1 = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
                    top = min(z1, min(br.z(x, y) for x in (cx0, cx1, (cx0 + cx1) / 2) for y in (cy0, cy1, (cy0 + cy1) / 2)) - 0.2)
                    grid[(i, j)] = (cx0, cx1, cy0, cy1, top)
            along_x = nx >= ny
            lines = [[grid[(i, j)] for i in range(nx)] for j in range(ny)] if along_x else [[grid[(i, j)] for j in range(ny)] for i in range(nx)]
            for line in lines:
                run = None
                for cell in line + [None]:
                    if run and cell and abs(cell[4] - run[4]) < 0.6 and cell[4] - z0 > 0.25:
                        run = (min(run[0], cell[0]), max(run[1], cell[1]), min(run[2], cell[2]), max(run[3], cell[3]), min(run[4], cell[4]))
                        continue
                    if run and run[4] - z0 > 0.25:
                        cx0, cx1, cy0, cy1, top = run
                        kept.append((asset, ((cx0 + cx1) / 2, (cy0 + cy1) / 2, (z0 + top) / 2), (cx1 - cx0, cy1 - cy0, top - z0), 0.0))
                    run = cell if cell and cell[4] - z0 > 0.25 else None
        T.colliders[:] = kept
        # broken wall tops: rough blocks along the break, the core of the wall showing
        for side_name, fr in self.faces().items():
            line = self.top_line(side_name, fr.w)
            u = 0.15
            while u < fr.w - 0.15:
                step = rng.uniform(0.35, 0.6)
                mid = fr.p(u, 0, -self.t / 2)
                zs = br.z(mid.x, mid.y)
                if zs < line(u) - 0.15:
                    z = max(0.5, min(zs, line(u)))
                    for _ in range(1 if rng.random() < 0.6 else 0):
                        size = rng.uniform(0.25, 0.5)
                        c = fr.p(u + rng.uniform(-0.15, 0.15), z - rng.uniform(0.05, 0.45), -self.t / 2 + rng.uniform(-0.2, 0.2))
                        RL.rock(B.add, a, "Masonry", tuple(c), (size, self.t * rng.uniform(0.8, 1.15), size * rng.uniform(0.6, 1.0)), rng)
                u += step * 0.7
        # snapped joists and boards hanging off the floors' broken edges
        for k in range(1, self.storeys):
            z = self.fl[k]
            x = self.xi0 + 0.4
            while x < self.xi1 - 0.4:
                y = self.yi0 + 0.4
                while y < self.yi1 - 0.4:
                    if abs(br.z(x, y) - z) < 0.5 and rng.random() < 0.4:
                        length = rng.uniform(1.0, 2.8)
                        drop = math.radians(rng.uniform(20, 65))
                        d = Vector((side * math.cos(drop), rng.uniform(-0.25, 0.25), -math.sin(drop))).normalized()
                        p0 = Vector((x, y, z - 0.2))
                        across = d.cross(Vector((0, 0, 1))).normalized()
                        T.obox(a, "Beam", p0 + d * (length / 2), d * (length / 2), across * rng.uniform(0.12, 0.3), d.cross(across).normalized() * 0.07)
                    y += 0.9
                x += 0.9
        for k in range(1, self.storeys):
            z = self.fl[k]
            for _ in range(40):
                x, y = rng.uniform(self.xi0 + 0.5, self.xi1 - 0.5), rng.uniform(self.yi0 + 0.5, self.yi1 - 0.5)
                zs = br.z(x, y)
                if z + 0.3 < zs < z + 6:
                    size = rng.uniform(0.25, 0.8)
                    RL.rock(B.add, a, rng.choice(("Masonry", "Masonry", self.wall, "Ceiling")), (x, y, z + size * 0.2), (size, size * 0.8, size * 0.45), rng)
        # the rubble: a mound inside where the floors came down, a spill outside the broken walls
        hmax = 4.2 if self.storeys > 1 else 2.6
        nseed = sum(map(ord, a)) + 7

        def inside(x, y):
            return abs(x) < self.w - self.t and abs(y) < self.d - self.t

        def h_in(x, y):
            if not inside(x, y):
                return 0.0
            am = br.amount(x, y)
            edge = min(self.w - self.t - abs(x), self.d - self.t - abs(y))
            return hmax * am ** 1.3 * (0.7 + 0.6 * RL.vnoise2(x, y, 1.6, nseed)) * min(1.0, edge / 1.2)

        def h_out(x, y):
            if abs(x) < self.w + 0.3 and abs(y) < self.d + 0.3:
                return 0.0
            cx, cy = max(-self.w, min(self.w, x)), max(-self.d, min(self.d, y))
            am = br.amount(cx, cy)
            dist = math.hypot(x - cx, y - cy)
            return 3.0 * am * math.exp(-dist / 2.2) * (0.6 + 0.8 * RL.vnoise2(x, y, 1.1, nseed + 5))

        xa_, xb_ = (br.xc, self.w) if side > 0 else (-self.w, br.xc)
        tops_in = RL.heap(B.add, a, "Rubble", xa_, xb_, -self.d, self.d, h_in, lambda x, y: self.g0)
        xo0, xo1 = (br.xc - 1, self.w + 4.5) if side > 0 else (-self.w - 4.5, br.xc + 1)
        tops_out = RL.heap(B.add, a, "Rubble", xo0, xo1, -self.d - 4.5, self.d + 4.5, h_out, lambda x, y: 0.0)
        for tops, base, count in ((tops_in, self.g0, 46), (tops_out, 0.0, 28)):
            tops = [t for t in tops if t[2] > 0.2]
            for _ in range(min(count, len(tops))):
                x, y, h = rng.choice(tops)
                size = rng.uniform(0.3, 1.3)
                mat = rng.choices(("Masonry", self.wall, "Shingles", "Beam"), (6, 2, 2, 1))[0]
                if mat == "Shingles":
                    RL.rock(B.add, a, mat, (x, y, base + h + 0.05), (size * 1.4, size, 0.1), rng)
                elif mat == "Beam":
                    RL.rock(B.add, a, mat, (x, y, base + h + 0.1), (rng.uniform(2, 4), 0.3, 0.2), rng)
                else:
                    RL.rock(B.add, a, mat, (x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3), base + h + size * 0.25), (size, size * rng.uniform(0.6, 1.0), size * rng.uniform(0.4, 0.8)), rng)
        # the mound blocks you; the spill outside is ankle-deep
        cells = {}
        for x, y, h in tops_in:
            key = (int(math.floor(x / 4.0)), int(math.floor(y / 4.0)))
            cells[key] = max(cells.get(key, 0.0), h)
        for (i, j), h in cells.items():
            if h > 0.9:
                T.solid(a, i * 4.0, (i + 1) * 4.0, j * 4.0, (j + 1) * 4.0, self.g0, self.g0 + h * 0.7)
        # nothing to search where it all came down
        self.spots = [sp for sp in self.spots if br.amount(sp[1].x, sp[1].y) <= 0.02]

    def debris(self, count):
        """Bits fallen at the foot of the walls: render and plaster, shingles off the roof, and one
        length of gutter down on the ground."""
        rng = self.wrng
        a = self.a
        faces = self.faces()
        for _ in range(count):
            side = rng.choice(list(faces))
            fr = faces[side]
            u = rng.uniform(0.6, fr.w - 0.6)
            out = rng.uniform(0.4, 2.2)
            c = fr.p(u, 0, out)
            if any(h[4] == "door" and h[0] - 2.5 < u < h[1] + 2.5 for h in self.openings(side, fr.w)):
                continue
            size = rng.uniform(0.25, 0.75)
            if side in ("S", "N") and rng.random() < 0.45:
                RL.rock(B.add, a, "Shingles", (c.x, c.y, 0.08), (size * 1.6, size * 1.1, 0.09), rng)
            else:
                RL.rock(B.add, a, rng.choice(("Masonry", self.wall)), (c.x, c.y, size * 0.2), (size, size * 0.8, size * 0.5), rng)
        fr = faces["N"]
        u = rng.uniform(2, fr.w - 7)
        B.tube(a, "Gutter", fr.p(u, 0.18, 1.6), fr.p(u + 5.5, 0.22, 2.4), 0.16, 0.16, 6)


# ------------------------------------------------------------------ litter


def paper(group, cx, cy, z, rng):
    """A sheet lying on the floor, a little curled: two triangles folded along its middle."""
    w, h = rng.uniform(0.6, 0.75), rng.uniform(0.85, 1.0)
    yaw = rng.uniform(0, math.tau)
    lift = rng.uniform(0.0, 0.12)
    co, si = math.cos(yaw), math.sin(yaw)

    def P(x, y, up):
        return (cx + x * co - y * si, cy + x * si + y * co, z + 0.02 + up)

    a, b, c, d = P(-w / 2, -h / 2, 0), P(w / 2, -h / 2, lift), P(w / 2, h / 2, 0), P(-w / 2, h / 2, lift * 0.5)
    B.add(group, "Paper", [a, b, c], [(0, 0), (1, 0), (1, 1)])
    B.add(group, "Paper", [a, c, d], [(0, 0), (1, 1), (0, 1)])


DEAD = [11, 12, 13, 14, 15]  # leaf atlas cells gone yellow, red and brown


def dead_leaves(group, px, py, z, radius, count, rng, room):
    """Leaves blown in and lying in a drift, thickest at its middle."""
    x0, x1, y0, y1 = room
    for _ in range(count):
        r = radius * math.sqrt(rng.random())
        ang = rng.uniform(0, math.tau)
        x, y = px + math.cos(ang) * r, py + math.sin(ang) * r
        if not (x0 + 0.2 < x < x1 - 0.2 and y0 + 0.2 < y < y1 - 0.2):
            continue
        s = rng.uniform(0.28, 0.48)
        up = Vector((rng.gauss(0, 0.25), rng.gauss(0, 0.25), 1)).normalized()
        tipd = Vector((math.cos(rng.uniform(0, math.tau)), math.sin(rng.uniform(0, math.tau)), 0))
        tipd = (tipd - up * tipd.dot(up)).normalized()
        side = up.cross(tipd)
        base = Vector((x, y, z + 0.03 + (radius - r) * 0.04 + rng.uniform(0, 0.05)))
        cell = rng.choice(DEAD)
        ring = [base + side * (lx * s) + tipd * (ly * s) for lx, ly in IV.LEAF_SMALL]
        centre = base + side * (IV.CENTRE[0] * s) + tipd * (IV.CENTRE[1] * s) + up * 0.04
        cuv = IV.cell_uv(cell, *IV.CENTRE)
        ruv = [IV.cell_uv(cell, lx, ly) for lx, ly in IV.LEAF_SMALL]
        for j in range(len(ring)):
            q, r2 = ring[j], ring[(j + 1) % len(ring)]
            tri, uvs = [centre, q, r2], [cuv, ruv[j], ruv[(j + 1) % len(ring)]]
            if (q - centre).cross(r2 - q).dot(up) < 0:
                tri, uvs = [centre, r2, q], [cuv, ruv[(j + 1) % len(ring)], ruv[j]]
            B.add(group, "IvyLeaf", [tuple(v) for v in tri], uvs)


# ------------------------------------------------------------------ softer upholstery

SOFT = {"Fabric": 0.16, "FabricB": 0.16, "Mattress": 0.14, "Blanket": 0.06, "Appliance": 0.08}


def soft_block(group, mat, c, size, yaw=0.0, uv=None):
    """build_benchmark.block, with the edges of upholstery and appliances rounded off (a chamfered
    box), so sofas, beds and fridges stop reading as crates."""
    r = SOFT.get(mat)
    if not r or uv is not None or min(size) < 2.5 * r:
        return _block(group, mat, c, size, yaw, uv)
    r = min(r, min(size) * 0.3)
    cx, cy, cz = c
    h = (size[0] / 2, size[1] / 2, size[2] / 2)
    co, si = math.cos(yaw), math.sin(yaw)
    t = B.TILE.get(mat, 3)

    def P(q):
        x, y, z = q
        return (cx + x * co - y * si, cy + x * si + y * co, cz + z)

    def put(pts, hint):
        a, b, d = (Vector(q) for q in pts[:3])
        if (b - a).cross(d - b).dot(Vector(hint)) < 0:
            pts = pts[::-1]
        w = (Vector(pts[1]) - Vector(pts[0])).length
        hh = (Vector(pts[-1]) - Vector(pts[0])).length
        uvs = [(0, 0), (w / t, 0), (w / t, hh / t), (0, hh / t)] if len(pts) == 4 else [(0, 0), (w / t, 0), (0, hh / t)]
        B.add(group, mat, [P(q) for q in pts], uvs)

    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        for sgn in (1, -1):
            pts = []
            for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = [0.0, 0.0, 0.0]
                v[ax] = sgn * h[ax]
                v[o[0]] = a_ * (h[o[0]] - r)
                v[o[1]] = b_ * (h[o[1]] - r)
                pts.append(tuple(v))
            hint = [0, 0, 0]
            hint[ax] = sgn
            put(pts, hint)
    for ax1 in range(3):
        for ax2 in range(ax1 + 1, 3):
            ax3 = 3 - ax1 - ax2
            for s1 in (1, -1):
                for s2 in (1, -1):
                    quad = []
                    for s3 in (-1, 1):
                        a_ = [0.0, 0.0, 0.0]
                        a_[ax1], a_[ax2], a_[ax3] = s1 * h[ax1], s2 * (h[ax2] - r), s3 * (h[ax3] - r)
                        b_ = [0.0, 0.0, 0.0]
                        b_[ax1], b_[ax2], b_[ax3] = s1 * (h[ax1] - r), s2 * h[ax2], s3 * (h[ax3] - r)
                        quad += [tuple(a_), tuple(b_)] if s3 < 0 else [tuple(b_), tuple(a_)]
                    hint = [0, 0, 0]
                    hint[ax1], hint[ax2] = s1, s2
                    put(quad, hint)
    for s1 in (1, -1):
        for s2 in (1, -1):
            for s3 in (1, -1):
                put([(s1 * h[0], s2 * (h[1] - r), s3 * (h[2] - r)), (s1 * (h[0] - r), s2 * h[1], s3 * (h[2] - r)),
                     (s1 * (h[0] - r), s2 * (h[1] - r), s3 * h[2])], (s1, s2, s3))


_block = B.block


# ------------------------------------------------------------------ the kit

TYPES = {
    "TownRender": dict(size=(15.0, 11.0), wall="Render", kw=dict(chimney_side=1), ivy=("W", "S", "N"), burnt=("S", 1), hole="bedroom"),
    "TownBoard": dict(size=(14.0, 10.5), wall="Clapboard", kw=dict(chimney_side=-1), ivy=("E", "N", "S"), burnt=("N", 1), hole="boxroom"),
    "TownRenderWide": dict(size=(18.0, 11.5), wall="Render", kw=dict(chimney_side=-1), ivy=("S", "E", "W"), burnt=("S", 3), hole="bedroom"),
    "TownBungalow": dict(size=(15.0, 11.0), wall="Clapboard", kw=dict(storeys=1, chimney_side=1), ivy=("W", "S", "E"), burnt=("S", 0), hole="living"),
    "TownFarm": dict(size=(17.0, 12.5), wall="Clapboard", kw=dict(chimney_side=-1, veranda=True), ivy=("E", "W", "N"), burnt=("N", 1), hole="bedroom"),
    "TownLodge": dict(size=(13.0, 10.0), wall="Timber", kw=dict(storeys=1, chimney_side=1, veranda=True, pitch=0.85, over=2.0, stone_chimney=True, battens=True),
                      ivy=("W", "N", "E"), burnt=("N", 0), hole="living"),
    # two narrow houses sharing a party wall, built as one model (see `terrace`)
    "TownTerrace": dict(size=(8.5, 11.0), wall="Render", kw=dict(), ivy=("S", "N", "S"), burnt=("S", 0), hole="bedroom", pair=True),
}
# (asset suffix, neglect, ivy cover per face, faces with ivy, roof down, burnt window, collapse, debris)
STATES = [
    ("", 0.9, (0.5,), False, False, False, 0),
    ("Damaged", 1.5, (0.85, 0.6), True, True, False, 14),
    ("Ruin", 1.9, (1.0, 0.9, 0.75), False, True, True, 26),
]


# The fences draw from the same stream as the houses, right after the terraces. The terraces' landing
# door (2026-12-16) changed how many numbers they draw, so on a full build the stream is put back
# where the terraces used to leave it: 32-bit words they drew before that door. The fences come out
# as they always have.
TERRACE_DRAWS = 49085
FENCE_PROBE = 12921807807283010948  # the stream's next 64 bits as the fences start, as they were before the door


def build():
    terrace_start = None
    for name, spec in TYPES.items():
        for suffix, neglect, cover, roof_down, burnt, collapse, debris in STATES:
            asset = name + suffix
            if ONLY and asset not in ONLY and name not in ONLY:
                continue
            kw = dict(spec["kw"])
            if roof_down:
                kw.update(roof_hole=True, ceiling_hole=spec["hole"])
            if spec.get("pair"):
                if terrace_start is None:
                    terrace_start = T.rng.getstate()
                terrace(asset, spec, neglect, cover, kw, burnt, collapse, debris)
                continue
            house = House(asset, *spec["size"], spec["wall"], neglect, burnt=spec["burnt"] if burnt else None,
                          collapse=collapse, debris=debris, **kw)
            house.build(ivy=tuple(zip(spec["ivy"], cover)))
    if not ONLY and terrace_start is not None:
        T.rng.setstate(terrace_start)
        for _ in range(TERRACE_DRAWS):
            T.rng.getrandbits(32)
        probe = random.Random()
        probe.setstate(T.rng.getstate())
        drawn = probe.getrandbits(64)
        print(f"fence stream probe {drawn}")
        if FENCE_PROBE is not None:
            assert drawn == FENCE_PROBE, "the terraces' draws changed: re-measure TERRACE_DRAWS"
    if not ONLY or "Fences" in ONLY:
        fences()


# ------------------------------------------------------------------ more fences
# Same rules as build_town's: a piece runs 24 studs along -x from its pivot (the model's +X in
# Roblox), posts every 12, its face toward +y (the model's +Z); a *Post model closes a run.

def garden_wall(asset, damage, rng):
    """A low rendered block wall on a plinth with a coping, piers every 12. Damaged: copings gone,
    a stretch knocked down to a ragged stump with its blocks at the foot."""
    height = 3.2
    gap = None
    if damage:
        g0 = rng.uniform(-20, -6)
        gap = (g0 - rng.uniform(3, 6), g0)
    x = 0.0
    while x > -24:
        seg = 1.5
        top = height
        if gap and gap[0] < x - seg / 2 < gap[1]:
            mid = (gap[0] + gap[1]) / 2
            top = 0.6 + abs((x - seg / 2) - mid) / ((gap[1] - gap[0]) / 2) * (height - 0.6) * rng.uniform(0.6, 1.0)
            for _ in range(2):
                size = rng.uniform(0.4, 0.9)
                RL.rock(B.add, asset, "Block", (x - seg / 2 + rng.uniform(-0.5, 0.5), rng.uniform(1.0, 2.6), size * 0.3), (size * 1.4, size, size * 0.7), rng)
        B.block(asset, "Block", (x - seg / 2, 0.45, top / 2), (seg, 0.8, top))
        if top >= height - 0.01 and not (damage and rng.random() < 0.3):
            B.block(asset, "Concrete", (x - seg / 2, 0.45, height + 0.12), (seg - 0.02, 1.05, 0.24))
        x -= seg
    B.block(asset, "Concrete", (-12, 0.45, 0.2), (24, 1.0, 0.4))
    for px in (0.0, -12.0):
        B.block(asset, "Block", (px, 0.45, (height + 0.6) / 2), (1.3, 1.3, height + 0.6))
        B.block(asset, "Concrete", (px, 0.45, height + 0.75), (1.55, 1.55, 0.3))


def chain(asset, bent, rng):
    """Chain-link on galvanised posts with a top rail. Bent: a post knocked over and the mesh
    sagging off it."""
    t = 1.6
    lean = rng.uniform(0.25, 0.45) if bent else 0.0
    posts = [(0.0, 0.0), (-12.0, lean)]
    for px, ln in posts:
        top = Vector((px, 0.0 + ln * 5.0, 6.2 - ln * 1.2))
        B.tube(asset, "Steel", (px, 0.0, 0.0), tuple(top), 0.16, 0.14, 8)
        B.cap(asset, "Steel", tuple(top), Z, 0.2, 8)
    rail_mid = Vector((-12.0, lean * 5.0, 6.0 - lean * 1.2))
    B.tube(asset, "Steel", (0.0, 0.0, 6.0), tuple(rail_mid), 0.09, 0.09, 6)
    B.tube(asset, "Steel", tuple(rail_mid), (-24.0, 0.0, 6.0), 0.09, 0.09, 6)
    n = 12
    for i in range(n):
        xa, xb = -24.0 * i / n, -24.0 * (i + 1) / n

        def at(x, z):
            f = 1 - abs(x + 12.0) / 12.0  # 1 at the middle post
            sag = f * lean
            return (x, sag * 5.0 * (z / 6.0), z - sag * 1.2 * (z / 6.0) - (f * 1.6 if bent and z > 3 else 0.0))

        q = [at(xa, 0.15), at(xb, 0.15), at(xb, 5.9), at(xa, 5.9)]
        uv = [(xa / t, 0.15 / t), (xb / t, 0.15 / t), (xb / t, 5.9 / t), (xa / t, 5.9 / t)]
        B.add(asset, "Chain", q, uv)
        B.add(asset, "Chain", q[::-1], uv[::-1])


def fences():
    T.fences()
    rng = random.Random(4407)
    garden_wall("FenceWall", False, rng)
    garden_wall("FenceWallB", True, rng)
    B.block("FenceWallPost", "Block", (0.0, 0.45, 1.9), (1.3, 1.3, 3.8))
    B.block("FenceWallPost", "Concrete", (0.0, 0.45, 3.95), (1.55, 1.55, 0.3))
    chain("FenceChain", False, rng)
    chain("FenceChainB", True, rng)
    B.tube("FenceChainPost", "Steel", (0.0, 0.0, 0.0), (0.0, 0.0, 6.2), 0.16, 0.14, 8)
    B.cap("FenceChainPost", "Steel", (0.0, 0.0, 6.2), Z, 0.2, 8)


class Pair:
    """The layout record for a terrace pair: the two houses' footprint as one, the left one's doors."""

    def __init__(self, units, offsets):
        a, b = units
        self.units = units
        self.w = a.w * 2
        self.d = a.d
        self.top = a.top
        self.ridge = a.ridge
        self.door_front = (a.door_front[0] + offsets[0], a.door_front[1])
        self.door_back = (a.door_back[0] + offsets[0], a.door_back[1])
        self.spots = []
        for unit, dx in zip(units, offsets):
            for kind, at, facing, size in unit.spots:
                self.spots.append((kind, at + Vector((dx, 0, 0)), facing, size))


PAIRS = {}
SECOND = {"Weather": "Weather2", "RoofWeather": "RoofWeather2", "Inside": "Inside2"}


def move_group(src, dst, dx, rename=None):
    for g, mat in list(B.meshes):
        if g != src:
            continue
        m = B.meshes.pop((g, mat))
        d = B.meshes[(dst, (rename or {}).get(mat, mat))]
        base = len(d["v"])
        d["v"].extend((x + dx, y, z) for x, y, z in m["v"])
        d["uv"].extend(m["uv"])
        d["f"].extend(tuple(i + base for i in f) for f in m["f"])
        d["smooth"] = d["smooth"] or m["smooth"]
    for i, (asset, c, size, pitch) in enumerate(T.colliders):
        if asset == src:
            T.colliders[i] = (dst, (c[0] + dx, c[1], c[2]), size, pitch)


def terrace(asset, spec, neglect, cover, kw, burnt, collapse, debris):
    """Two houses side by side on a shared party wall, chimneys back to back on it, each cut back
    at the party line so their roofs meet instead of overlapping."""
    w, d = spec["size"]
    units = []
    for k, (dx, side) in enumerate(((-w, 1), (w, -1))):
        name = f"{asset}U{k}"
        unit = House(name, w, d, spec["wall"], neglect * (1.0 if k == 0 else 1.12),
                     burnt=spec["burnt"] if burnt and k == 1 else None,
                     collapse=collapse and k == 0, collapse_dir=-1 if k == 0 else 1, debris=debris // 2,
                     blind=("E",) if side > 0 else ("W",), chimney_side=side, narrow=True, **kw)
        unit.build(ivy=tuple(zip(spec["ivy"], cover)))
        RL.clip_group(B.meshes, name, lambda p, side=side: p[0] * side <= w + 0.02)
        move_group(name, asset, dx, SECOND if k == 1 else None)
        units.append(unit)
    PAIRS[asset] = Pair(units, (-w, w))


def layout():
    """build_town.layout, with each terrace pair written as one house."""
    saved = dict(T.HOUSES)
    T.HOUSES.clear()
    for name, h in saved.items():
        owner = next((pair for pair, rec in PAIRS.items() if h in rec.units), None)
        if owner is None:
            T.HOUSES[name] = h
        elif owner not in T.HOUSES:
            T.HOUSES[owner] = PAIRS[owner]
    try:
        T.layout()
    finally:
        T.HOUSES.clear()
        T.HOUSES.update(saved)


def build_meshes():
    """build_benchmark.build_meshes, but split by triangles so leaf meshes stay whole."""
    objs = {}
    for (group, mat), m in B.meshes.items():
        chunks, cur, tris = [], [], 0
        for f in m["f"]:
            t = len(f) - 2
            if tris + t > TRI_LIMIT and cur:
                chunks.append(cur)
                cur, tris = [], 0
            cur.append(f)
            tris += t
        if cur:
            chunks.append(cur)
        for part, chunk in enumerate(chunks):
            name = f"{group}{'' if part == 0 else part + 1}_{mat}"
            verts, polys, uvs = [], [], []
            for f in chunk:
                poly = []
                for i in f:
                    verts.append(m["v"][i])
                    uvs.append(m["uv"][i])
                    poly.append(len(verts) - 1)
                polys.append(tuple(poly))
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(verts, [], polys)
            layer = mesh.uv_layers.new(name="UVMap")
            for k, uv in enumerate(uvs):
                layer.data[k].uv = uv
            for poly in mesh.polygons:
                poly.use_smooth = m["smooth"]
            mesh.update()
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            objs[name] = obj
    return objs


def dump_json(objs):
    """Each mesh as triangles in Roblox axes (X = -x, Y = z, Z = y), for building it straight into
    a Studio session (scripts/studio/stage_mesh.luau) to judge before anything is uploaded."""
    import json

    out_dir = os.path.join(EXPORT_DIR, "houses_json")
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.endswith(".json"):
            os.remove(os.path.join(out_dir, f))
    index = []
    for name, obj in objs.items():
        mesh = obj.data
        uv = mesh.uv_layers[0].data
        verts = [round(c, 4) for v in mesh.vertices for c in (-v.co.x, v.co.z, v.co.y)]
        tris, uvs = [], []
        for poly in mesh.polygons:
            loops = list(poly.loop_indices)
            for k in range(1, len(loops) - 1):
                for li in (loops[0], loops[k], loops[k + 1]):
                    tris.append(mesh.loops[li].vertex_index)
                    uvs.extend((round(uv[li].uv.x, 5), round(uv[li].uv.y, 5)))
        with open(os.path.join(out_dir, f"{name}.json"), "w") as handle:
            json.dump({"v": verts, "t": tris, "uv": uvs}, handle, separators=(",", ":"))
        index.append(name)
    with open(os.path.join(out_dir, "index.json"), "w") as handle:
        json.dump(index, handle)


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
    T.rng.seed(2611)
    build()
    T.merge_looks()
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = build_meshes()
    os.makedirs(TEX_DIR, exist_ok=True)
    raw = os.path.join(EXPORT_DIR, "houses_json")
    os.makedirs(raw, exist_ok=True)
    leaf = IV.leaf_atlas()
    W.save_png(leaf, os.path.join(TEX_DIR, "IvyLeaf.png"), "IvyLeaf")
    W.save_raw(leaf, os.path.join(raw, "IvyLeaf.b64"))
    report = {}
    for name, h in T.HOUSES.items():
        if name[-2:] in ("U0", "U1"):
            name = name[:-2] + ("" if name.endswith("U0") else "#2")
        tag = "2" if name.endswith("#2") else ""
        name = name[:-2] if tag else name
        for img, kind in ((h.wall_img, "Weather"), (h.roof_img, "Roof"), (getattr(h, "in_img", None), "Inside")):
            if img is None:
                continue
            W.save_png(img, os.path.join(TEX_DIR, f"{name}_{kind}{tag}.png"), f"{name}_{kind}{tag}")
            W.save_raw(img, os.path.join(raw, f"{name}_{kind}{tag}.b64"))
        report[name] = {"px": h.atlas.px, "roof_px": h.roof_atlas.px, "in_px": getattr(h.in_atlas, "px", 0), "leaves": getattr(h, "leaf_count", 0)}
    tris = {}
    for name, obj in objs.items():
        asset, mat = name.rsplit("_", 1)
        asset = asset.rstrip("0123456789")
        key = f"{asset}.{mat}" if mat in ("IvyLeaf", "IvyStem", "Weather", "RoofWeather", "Inside") else asset
        tris[key] = tris.get(key, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if not ONLY:
        layout()
    dump_json(objs)
    os.makedirs(os.path.join(EXPORT_DIR, "houses"), exist_ok=True)
    marker = objs["Origin_Marker"]
    groups = {}
    for name, obj in objs.items():
        if name == "Origin_Marker":
            continue
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        kind = "Fences" if asset.startswith("Fence") else max((t for t in TYPES if asset.startswith(t)), key=len, default=asset)
        groups.setdefault(kind, []).append(obj)
    outs = []
    for kind, members in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for obj in members + [marker]:
            obj.select_set(True)
        out = os.path.join(EXPORT_DIR, "houses", f"Houses_{kind}.fbx")
        bpy.ops.export_scene.fbx(
            filepath=out, use_selection=True, object_types={"MESH"},
            apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
            mesh_smooth_type="FACE", path_mode="AUTO",
        )
        outs.append(os.path.basename(out))
    print("BUILD_RESULT", {"houses": report, "tris": tris, "meshes": len(objs), "fbx": outs})


if __name__ == "__main__":
    main()
