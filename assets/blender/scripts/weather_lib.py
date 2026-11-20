"""Soft, continuous weathering painted per building, the way real grime forms: rain streaks from
every sill and eave, rising damp with a tide line, dirt splashed up the foot, dark corners, algae
by the downpipes, render spalling back to the base coat, moss and lichen on roofs. Painted in
studs with numpy on each face's own plane, packed into one atlas per building and laid over the
walls as a thin alpha shell (the built-in material underneath keeps its close-up detail).

Nothing here is a stamped decal: every mark comes from the face's own geometry (where its sills,
eaves, pipes and openings are), so there are no outlines and no repeats.
"""

import math

import numpy as np

# ------------------------------------------------------------------ noise


def _smooth(t):
    return t * t * (3 - 2 * t)


def vnoise(shape, cell_v, cell_u, rng):
    """Value noise over an image of `shape` (rows = v, cols = u), one random value every
    cell_v x cell_u pixels, smoothly interpolated. 0..1."""
    h, w = shape
    cell_v, cell_u = max(cell_v, 1.0), max(cell_u, 1.0)
    gh, gw = int(h / cell_v) + 3, int(w / cell_u) + 3
    g = rng.random((gh, gw))
    y = np.arange(h) / cell_v
    x = np.arange(w) / cell_u
    y0 = np.floor(y).astype(int)
    x0 = np.floor(x).astype(int)
    fy = _smooth(y - y0)[:, None]
    fx = _smooth(x - x0)[None, :]
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]
    d = g[np.ix_(y0 + 1, x0 + 1)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(shape, cell_v, cell_u, rng, octaves=4, gain=0.5):
    total = np.zeros(shape)
    amp, norm = 1.0, 0.0
    for _ in range(octaves):
        total += vnoise(shape, cell_v, cell_u, rng) * amp
        norm += amp
        amp *= gain
        cell_v, cell_u = cell_v / 2, cell_u / 2
    return total / norm


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def blur(a, r):
    """Three box passes (close to a gaussian) of radius r pixels, along both axes."""
    r = int(r)
    if r < 1:
        return a
    out = a.astype(float)
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0)] * out.ndim
            pad[axis] = (r + 1, r)
            p = np.pad(out, pad, mode="edge")
            c = np.cumsum(p, axis=axis)
            n = out.shape[axis]
            hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
            lo = np.take(c, np.arange(0, n), axis=axis)
            out = (hi - lo) / (2 * r + 1)
    return out


def rgb(r, g, b):
    return np.array([r, g, b], dtype=float) / 255.0


# ------------------------------------------------------------------ a painted region


class Canvas:
    """One face's paint, in studs: `u` across, `v` up, `px` pixels per stud. Layers go on with
    `over`: colour and coverage, the newest on top."""

    def __init__(self, width, height, px, rng):
        self.w, self.h, self.px, self.rng = width, height, px, rng
        self.cols = max(4, int(math.ceil(width * px)))
        self.rows = max(4, int(math.ceil(height * px)))
        self.shape = (self.rows, self.cols)
        u = (np.arange(self.cols) + 0.5) / px
        v = (np.arange(self.rows) + 0.5) / px
        self.U, self.V = np.meshgrid(u, v)
        self.C = np.zeros(self.shape + (3,))
        self.A = np.zeros(self.shape)
        self.cut = np.ones(self.shape)  # multiplies the alpha at the end: openings and outlines

    # noise sized in studs
    def noise(self, cell_v, cell_u=None, octaves=1, gain=0.5):
        cell_u = cell_v if cell_u is None else cell_u
        if octaves == 1:
            return vnoise(self.shape, cell_v * self.px, cell_u * self.px, self.rng)
        return fbm(self.shape, cell_v * self.px, cell_u * self.px, self.rng, octaves, gain)

    def over(self, colour, a):
        a = np.clip(a, 0.0, 1.0)
        out = a + self.A * (1 - a)
        safe = np.where(out > 1e-5, out, 1.0)
        col = np.asarray(colour, dtype=float)
        if col.ndim == 1:
            col = col[None, None, :]
        self.C = (col * a[..., None] + self.C * (self.A * (1 - a))[..., None]) / safe[..., None]
        self.A = out

    def hole(self, u0, u1, v0, v1, soft=0.0):
        inside = (self.U > u0) & (self.U < u1) & (self.V > v0) & (self.V < v1)
        self.cut[inside] = 0.0

    def keep_below(self, line):
        """Alpha off above v = line(u) (a gable's slopes)."""
        self.cut[self.V > line(self.U)] = 0.0

    def rgba(self):
        a = np.clip(self.A * self.cut, 0, 1)
        return np.concatenate([np.clip(self.C, 0, 1), a[..., None]], axis=-1)


# ------------------------------------------------------------------ the marks


def streaks(cv, u_lo, u_hi, v_top, length, strength, colour, end_bias=0.0, jag=0.25, middle=1.0):
    """Rain run down from a ledge at v_top over u_lo..u_hi: fine vertical streaks that fade with
    distance, each its own length, heavier at the ends of the ledge when end_bias > 0."""
    U, V = cv.U, cv.V
    across = smoothstep(u_lo - 0.25, u_lo + 0.15, U) * (1 - smoothstep(u_hi - 0.15, u_hi + 0.25, U))
    lines = cv.noise(4.0, 0.32, octaves=2) * 0.45 + cv.noise(2.0, 0.8) * 0.35 + cv.noise(6.0, 2.0) * 0.2
    reach = length * (0.45 + 0.9 * cv.noise(30.0, 0.5))  # each streak's own length
    depth = v_top - V
    fade = np.clip(1 - depth / np.maximum(reach, 0.1), 0, 1) ** 1.4
    fade *= smoothstep(-0.05, 0.6, depth)
    ends = 1.0
    if end_bias:
        ends = middle * 0.55 + end_bias * (np.exp(-((U - u_lo - 0.15) / 0.4) ** 2) + np.exp(-((U - u_hi + 0.15) / 0.4) ** 2))
    a = np.clip((lines - jag) * 2.8, 0, 1) * fade * across * strength * ends
    cv.over(colour, a)


def rising_damp(cv, height, strength, colour, tide_colour):
    edge = height * (0.65 + 0.7 * cv.noise(4.0, 3.0, octaves=3))
    a = (1 - smoothstep(edge * 0.35, edge, cv.V)) * strength
    a *= 0.6 + 0.4 * cv.noise(1.2, octaves=2)
    cv.over(colour, a)
    tide = np.exp(-((cv.V - edge) / 0.3) ** 2) * strength * 0.28
    cv.over(tide_colour, tide)


def splash(cv, height, strength, colour):
    a = np.clip(1 - cv.V / height, 0, 1) ** 1.6 * strength
    a *= 0.5 + 0.5 * cv.noise(0.5, 0.35, octaves=2)
    cv.over(colour, a)


def mottle(cv, strength, colour, cell=7.0):
    n = cv.noise(cell, octaves=4)
    cv.over(colour, np.clip((n - 0.4) * 1.6, 0, 1) * strength)


def corner_shade(cv, strength, colour, sides=(True, True), top=None, reach=0.9):
    a = np.zeros(cv.shape)
    if sides[0]:
        a = np.maximum(a, np.exp(-cv.U / reach))
    if sides[1]:
        a = np.maximum(a, np.exp(-(cv.w - cv.U) / reach))
    if top is not None:
        d = top(cv.U) - cv.V
        a = np.maximum(a, np.where(d > 0, np.exp(-d / (reach * 1.6)), 0))
    cv.over(colour, a * strength * (0.75 + 0.25 * cv.noise(2.0)))


def rim(cv, u0, u1, v0, v1, strength, colour, reach=0.35):
    """A soft dark frame round an opening (dirt caught in the reveal's edge)."""
    du = np.maximum(np.maximum(u0 - cv.U, cv.U - u1), 0)
    dv = np.maximum(np.maximum(v0 - cv.V, cv.V - v1), 0)
    d = np.sqrt(du * du + dv * dv)
    cv.over(colour, np.exp(-d / reach) * strength * (cv.U > u0 - 3) * (cv.U < u1 + 3))


def spalling(cv, amount, base_colour, rim_colour, bias=None):
    """Render come away in irregular flakes, showing the grey base coat, with a darker broken edge.
    Flakes gather where `bias` (0..1 per pixel) is high: damp feet, corners, under sills."""
    n = cv.noise(0.9, octaves=4, gain=0.6) * 0.6 + cv.noise(4.0, octaves=2) * 0.4
    if bias is not None:
        n = n * (0.75 + 0.25 * bias) + bias * 0.12
    t = 0.8 - amount * 0.07
    flake = smoothstep(t, t + 0.03, n)
    edge = smoothstep(t - 0.04, t, n) * (1 - flake)
    cv.over(rim_colour, edge * 0.35)
    cv.over(base_colour, flake * 0.8)


def peeling_boards(cv, amount, bare_colour, board=0.9):
    """Clapboard paint lifting along the boards: long thin bare runs that follow the courses."""
    n = cv.noise(0.22, 2.4, octaves=3) * 0.7 + cv.noise(5.0, octaves=2) * 0.3
    t = 0.8 - amount * 0.14
    a = smoothstep(t, t + 0.03, n)
    lap = (cv.V % board) / board  # the lower edge of each board weathers first
    a *= 0.55 + 0.45 * (lap < 0.35)
    cv.over(bare_colour, a * 0.85)


def plume(cv, uc, v_base, width, height, strength, colour):
    """Soot climbing out of a burnt window: widens and fades upward, ragged at its edges."""
    up = cv.V - v_base
    spread = width * 0.5 + up * 0.35
    a = np.exp(-((cv.U - uc) / np.maximum(spread, 0.1)) ** 2 * 1.6) * smoothstep(-0.3, 0.6, up)
    a *= np.clip(1 - up / height, 0, 1) ** 0.8
    a *= 0.55 + 0.45 * cv.noise(1.0, 0.6, octaves=3)
    cv.over(colour, a * strength)


def moss(cv, amount, colours, near_edge=None):
    """Roof moss: cushions that clump along courses and thicken toward the eave."""
    n = cv.noise(1.1, octaves=4, gain=0.6) * 0.6 + cv.noise(5.0, octaves=2) * 0.4
    if near_edge is not None:
        n = n + near_edge * 0.18
    t = 0.74 - amount * 0.16
    a = smoothstep(t, t + 0.06, n)
    shade = cv.noise(0.6, octaves=2)
    col = colours[0][None, None, :] * (1 - shade[..., None]) + colours[1][None, None, :] * shade[..., None]
    cv.over(col, a * 0.88)


def lichen(cv, amount, colour):
    n = cv.noise(0.35, octaves=2)
    a = smoothstep(0.83 - amount * 0.05, 0.86 - amount * 0.05, n) * (cv.noise(6.0) > 0.4)
    cv.over(colour, a * 0.7)


# ------------------------------------------------------------------ the atlas


class Atlas:
    """Regions (studs) packed on shelves into one square image at the highest density that fits."""

    def __init__(self, size=1024, gap=6):
        self.size, self.gap = size, gap
        self.regions = []  # [name, w, h]

    def add(self, name, w, h):
        self.regions.append([name, w, h])

    def _pack(self, px):
        x = y = shelf = 0
        out = {}
        for name, w, h in sorted(self.regions, key=lambda r: -r[2]):
            cw, ch = int(math.ceil(w * px)), int(math.ceil(h * px))
            if cw > self.size:
                return None
            if x + cw > self.size:
                x, y = 0, y + shelf + self.gap
                shelf = 0
            if y + ch > self.size:
                return None
            out[name] = (x, y, cw, ch)
            x += cw + self.gap
            shelf = max(shelf, ch)
        return out

    def pack(self):
        lo, hi = 1.0, 200.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if self._pack(mid):
                lo = mid
            else:
                hi = mid
        self.px = math.floor(lo * 10) / 10
        self.place = self._pack(self.px)
        return self.px

    def uv(self, name, u, v):
        """Stud coordinates on a region to atlas UVs (Blender's: origin bottom-left)."""
        x, y, cw, ch = self.place[name]
        return ((x + u * self.px) / self.size, (y + v * self.px) / self.size)

    def compose(self, canvases, fill):
        img = np.zeros((self.size, self.size, 4))
        img[..., :3] = fill
        for name, cv in canvases.items():
            x, y, cw, ch = self.place[name]
            px = cv.rgba()[:ch, :cw]
            img[y : y + px.shape[0], x : x + px.shape[1]] = px
            # bleed colour (not alpha) a few pixels out so filtering at the edges stays clean
            for d in range(1, self.gap):
                if y - d >= 0:
                    img[y - d, x : x + px.shape[1], :3] = px[0, :, :3]
                if y + px.shape[0] - 1 + d < self.size:
                    img[y + px.shape[0] - 1 + d, x : x + px.shape[1], :3] = px[-1, :, :3]
        return img


def save_png(img, path, name):
    """Writes an (h, w, 4) float array, row 0 at the bottom (Blender's order), as an RGBA PNG."""
    import bpy

    h, w = img.shape[:2]
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    image = bpy.data.images.new(name, w, h, alpha=True)
    image.colorspace_settings.name = "sRGB"
    image.pixels.foreach_set(np.ascontiguousarray(img, dtype=np.float32).ravel())
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    return image


def save_raw(img, path):
    """The same image as base64 RGBA bytes, top row first, for building it into an EditableImage in
    a Studio session to judge before anything is uploaded (scripts/studio/stage_mesh.luau)."""
    import base64

    data = (np.clip(img[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
    with open(path, "wb") as handle:
        handle.write(base64.b64encode(data.tobytes()))
