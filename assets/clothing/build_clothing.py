"""AFTERGROWTH's wardrobe, painted into Roblox's classic 585x559 Shirt and Pants templates.

The style follows Deepwoken's clothes: every garment built from separate panels, each with an
ink outline, a lit top edge, edges that round away into shadow and a soft shadow cast on what
lies under it; real construction (quilting, straps, buckles, belts, cuffs, pockets with flaps)
instead of painted-on folds; and a woven texture in every cloth. It is painted four times
over size and scaled down, so lines stay smooth on the avatar.

The garments are what people would wear twenty years after the end: hoodies, flannels, field
and puffer jackets, hi-vis, uniforms, scrubs, coveralls, camo, jeans, cargos and boots. All
original; nothing traced or copied. Running it writes the PNGs into ./wardrobe and a
wardrobe.json listing them, for scripts/studio/wardrobe_luau.py to turn into Config/Wardrobe.

On our R15 rigs: torso rows 0-96 are UpperTorso, 96-128 LowerTorso (pants show under a shirt
that stops short). Limbs: rows 0-59 upper, 59-113 lower, 113-128 hand or foot.

    python build_clothing.py [only-this-id ...]
"""

import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "wardrobe")
SS = 4
W, H = 585, 559

FACES = {
    "TF": (231, 74, 128, 128),
    "TB": (427, 74, 128, 128),
    "TR": (165, 74, 64, 128),
    "TL": (361, 74, 64, 128),
    "TU": (231, 8, 128, 64),
    "TD": (231, 204, 128, 64),
    "RL": (19, 355, 64, 128),
    "RB": (85, 355, 64, 128),
    "RR": (151, 355, 64, 128),
    "RF": (217, 355, 64, 128),
    "RU": (217, 289, 64, 64),
    "RD": (217, 485, 64, 64),
    "LF": (308, 355, 64, 128),
    "LL": (374, 355, 64, 128),
    "LB": (440, 355, 64, 128),
    "LR": (506, 355, 64, 128),
    "LU": (308, 289, 64, 64),
    "LD": (308, 485, 64, 64),
}
RIGHT = ("RL", "RB", "RR", "RF")
LEFT = ("LF", "LL", "LB", "LR")
LIMBS = RIGHT + LEFT
OUTER = ("RR", "LL")
INNER = ("RL", "LR")
TORSO = ("TF", "TB", "TR", "TL")
SIDES = ("TR", "TL")
FACING = {"F": 1.0, "L": 0.9, "R": 0.9, "B": 0.82, "U": 1.05, "D": 0.55}
ELBOW, WRIST = 59, 113


def C(*rgb):
    return np.array(rgb[:3], dtype=np.float32) / 255


def dk(c, f=0.6):
    return np.clip(c * f * np.array([0.97, 0.98, 1.04], dtype=np.float32), 0, 1)


def lt(c, f=0.2):
    return np.clip(c + (np.array([1.0, 0.98, 0.93], dtype=np.float32) - c) * f, 0, 1)


def ink(c):
    return dk(c, 0.3)


METAL = C(178, 174, 162)
BRASS = C(176, 146, 88)
LEATHER = C(78, 54, 38)
WEB = C(54, 56, 50)
CORD = C(196, 190, 176)
REFLECT = C(206, 210, 204)


# ------------------------------------------------------------------- the canvas


class Face:
    def __init__(self, name, rng):
        self.name = name
        self.x, self.y, self.w, self.h = FACES[name]
        self.W, self.H = self.w * SS, self.h * SS
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)
        self.rng = rng
        yy, xx = np.mgrid[0 : self.H, 0 : self.W].astype(np.float32)
        self.xx, self.yy = xx / SS, yy / SS  # template pixels

    def pts(self, points):
        return [(x * SS, y * SS) for x, y in points]

    def mask_of(self, draw):
        m = Image.new("L", (self.W, self.H), 0)
        draw(ImageDraw.Draw(m))
        return np.asarray(m, np.float32) / 255

    def poly(self, points):
        return self.mask_of(lambda d: d.polygon(self.pts(points), fill=255))

    def stroke(self, points, width):
        w = max(1, round(width * SS))
        return self.mask_of(lambda d: d.line(self.pts(points), fill=255, width=w, joint="curve"))

    def ellipse(self, x0, y0, x1, y1):
        return self.mask_of(lambda d: d.ellipse([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=255))

    def lay(self, m, c, opacity=1.0):
        m = m[:, :, None] * opacity
        self.rgb = self.rgb * (1 - m) + np.asarray(c, np.float32) * m

    def shade(self, m, f):
        self.rgb = self.rgb * (1 - m[:, :, None] * (1 - f))

    def glow(self, m, f):
        self.rgb = self.rgb + (1 - self.rgb) * m[:, :, None] * f

    def cover(self, m):
        self.a = np.maximum(self.a, m)

    def clear(self, y0, y1=None):
        y1 = self.h if y1 is None else y1
        self.a[int(y0 * SS) : int(y1 * SS), :] = 0

    def band(self, y0, y1):
        m = np.zeros((self.H, self.W), np.float32)
        m[max(0, int(y0 * SS)) : max(0, int(y1 * SS)), :] = 1
        return m


def blur(m, px):
    if px <= 0:
        return m
    img = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(px * SS)), np.float32) / 255


def shift(m, dx=0.0, dy=0.0):
    sx, sy = int(round(dx * SS)), int(round(dy * SS))
    out = np.zeros_like(m)
    h, w = m.shape
    ys, yd = (slice(0, h - sy), slice(sy, h)) if sy >= 0 else (slice(-sy, h), slice(0, h + sy))
    xs, xd = (slice(0, w - sx), slice(sx, w)) if sx >= 0 else (slice(-sx, w), slice(0, w + sx))
    out[yd, xd] = m[ys, xs]
    return out


def erode(m, px):
    k = max(3, int(px * SS) * 2 + 1)
    img = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(k))
    return np.asarray(img, np.float32) / 255


# ------------------------------------------------------------------- building blocks


def panel(f, m, c, cast=1.6, bevel=2.2, outline=0.9, hi=0.2, texture=None):
    """A piece of cloth laid over what's there: its soft shadow, its fill, edges rounding away
    into shade, a lit top rim and an ink outline."""
    if isinstance(m, list):
        m = f.poly(m)
    if cast:
        drop = blur(shift(m, 0.3, cast), cast * 0.7)
        f.shade(np.clip(drop - m, 0, 1), 0.38)
    f.lay(m, c)
    if texture is not None:
        f.rgb = f.rgb * (1 - m[:, :, None]) + f.rgb * texture[:, :, None] * m[:, :, None]
    if bevel:
        inner = blur(erode(m, bevel * 0.5), bevel)
        f.shade(np.clip(m - inner, 0, 1) * m, 0.66)
    if hi:
        rim = np.clip(m - shift(m, 0, 1.4), 0, 1)
        f.glow(blur(rim, 0.5) * m, hi)
    if outline:
        edge = np.clip(m - erode(m, outline * 0.5), 0, 1)
        f.lay(edge, ink(c), 0.85)
    return m


def seam(f, points, c, stitch=True, width=0.9):
    f.lay(f.stroke(points, width), ink(c), 0.75)
    f.glow(f.stroke([(x + 0.9, y + 0.9) for x, y in points], 0.6), 0.14)
    if stitch:
        stitches(f, [(x + 2.2, y + 2.2) for x, y in points], lt(c, 0.35))


def stitches(f, points, c, gap=3.0, dash=1.3):
    m = Image.new("L", (f.W, f.H), 0)
    d = ImageDraw.Draw(m)
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        n = int(length // gap)
        for i in range(n):
            t0, t1 = i * gap / length, (i * gap + dash) / length
            d.line([((a[0] + (b[0] - a[0]) * t0) * SS, (a[1] + (b[1] - a[1]) * t0) * SS),
                    ((a[0] + (b[0] - a[0]) * t1) * SS, (a[1] + (b[1] - a[1]) * t1) * SS)], fill=255, width=max(1, int(0.7 * SS)))
    f.lay(np.asarray(m, np.float32) / 255, c, 0.85)


def metal(f, m, c=METAL):
    """Metal: a fill lit from the top with a hard glint."""
    f.lay(m, dk(c, 0.75))
    top = np.clip(m - shift(m, 0, 0.8), 0, 1)
    f.lay(blur(top, 0.3) * m, lt(c, 0.5))
    f.lay(np.clip(m - erode(m, 0.6), 0, 1), dk(c, 0.3), 0.9)


def snap(f, x, y, c=METAL, r=1.4):
    m = f.ellipse(x - r, y - r, x + r, y + r)
    panel(f, m, dk(c, 0.8), cast=0.8, bevel=0.6, outline=0.6, hi=0.5)
    f.glow(f.ellipse(x - r * 0.5, y - r * 0.6, x, y - r * 0.1), 0.6)


def buckle(f, cx, cy, w, h, c=METAL, under=LEATHER):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    frame = f.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    hole = f.poly([(x0 + 2, y0 + 2), (x1 - 2, y0 + 2), (x1 - 2, y1 - 2), (x0 + 2, y1 - 2)])
    f.shade(np.clip(blur(shift(frame, 0, 1.2), 0.8) - frame, 0, 1), 0.4)
    metal(f, np.clip(frame - hole, 0, 1), c)
    f.lay(hole, dk(under, 0.85))
    metal(f, f.poly([(cx - 0.5, y0 + 1), (cx + 0.6, y0 + 1), (cx + 0.6, y1 - 1), (cx - 0.5, y1 - 1)]), c)


def strap(f, a, b, width, c, fittings=(), stitched=True):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    quad = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    panel(f, quad, c, cast=1.8, bevel=1.2, outline=0.8, hi=0.25, texture=weave(f, 1.4, 0.06))
    if stitched:
        k = (width / 2 - 1.4) / (width / 2)
        stitches(f, [(a[0] + nx * k, a[1] + ny * k), (b[0] + nx * k, b[1] + ny * k)], lt(c, 0.4))
        stitches(f, [(a[0] - nx * k, a[1] - ny * k), (b[0] - nx * k, b[1] - ny * k)], lt(c, 0.4))
    for t in fittings:
        cx, cy = a[0] + dx * t, a[1] + dy * t
        ux, uy = dx / length, dy / length
        q = [(cx + nx * 1.3 - ux * 2.2, cy + ny * 1.3 - uy * 2.2), (cx + nx * 1.3 + ux * 2.2, cy + ny * 1.3 + uy * 2.2),
             (cx - nx * 1.3 + ux * 2.2, cy - ny * 1.3 + uy * 2.2), (cx - nx * 1.3 - ux * 2.2, cy - ny * 1.3 - uy * 2.2)]
        ring = f.poly(q)
        inner = f.poly([(x * 0.62 + cx * 0.38, y * 0.62 + cy * 0.38) for x, y in q])
        f.shade(np.clip(blur(shift(ring, 0, 1), 0.6) - ring, 0, 1), 0.45)
        metal(f, np.clip(ring - inner, 0, 1))


def pocket(f, x0, y0, x1, y1, c, flap=True, button=True, zip_=False, tex=None):
    body = panel(f, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], dk(c, 0.95), cast=1.4, texture=tex)
    stitches(f, [(x0 + 1.8, y0 + 2), (x0 + 1.8, y1 - 1.8), (x1 - 1.8, y1 - 1.8), (x1 - 1.8, y0 + 2)], lt(c, 0.3))
    if zip_:
        f.lay(f.stroke([(x0 + 2, y0 + 3), (x1 - 2, y0 + 3)], 1.2), dk(c, 0.3))
        metal(f, f.poly([(x1 - 4, y0 + 1.5), (x1 - 2, y0 + 1.5), (x1 - 2, y0 + 6), (x1 - 4, y0 + 6)]))
    elif flap:
        fh = max(4.5, (y1 - y0) * 0.36)
        mid = (x0 + x1) / 2
        panel(f, [(x0 - 1, y0 - 1), (x1 + 1, y0 - 1), (x1 + 1, y0 + fh), (mid, y0 + fh + 1.5), (x0 - 1, y0 + fh)], lt(c, 0.04), cast=2.2, texture=tex)
        stitches(f, [(x0 + 0.5, y0 + fh - 1.6), (x1 - 0.5, y0 + fh - 1.6)], lt(c, 0.3))
        if button:
            snap(f, mid, y0 + fh - 1.2)
    return body


def ribs(f, y0, y1, c, step=2.6):
    m = f.band(y0, y1)
    rib = 0.86 + 0.14 * np.sin(f.xx * math.tau / step)
    panel(f, m, dk(c, 0.92), cast=1.0, bevel=0.8, outline=0.8, hi=0.15)
    f.rgb = f.rgb * (1 - m[:, :, None]) + f.rgb * rib[:, :, None] * m[:, :, None]


def crease(f, x, y, length, c, slope=0.3, width=2.2):
    """A soft fold: a shadow trough with a lit ridge above it, tapering at both ends."""
    pts = [(x + length * t, y + length * slope * t + math.sin(t * math.pi) * width * 0.4) for t in np.linspace(0, 1, 8)]
    m = blur(f.stroke(pts, width * 0.7), width * 0.35)
    taper = np.clip(1 - np.abs((f.xx - (x + length / 2)) / (length / 2 + 0.01)), 0, 1)
    f.shade(m * taper, 0.72)
    f.glow(shift(m * taper, 0, -width * 0.6) * (1 - m), 0.1)


def folds(f, c, rng, rows, n=2, length=(9, 15)):
    for y in rows:
        for _ in range(n):
            x = rng.uniform(2, f.w - length[1] - 2)
            crease(f, x, y + rng.uniform(-5, 5), rng.uniform(*length), c, rng.choice((-0.35, -0.2, 0.2, 0.35)))


# ------------------------------------------------------------------- cloth textures


def weave(f, step=1.5, depth=0.05):
    n = np.random.default_rng(f.rng.randrange(1 << 30)).normal(0, 1, (f.H // 2 + 1, f.W // 2 + 1)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n * 0.15 + 0.5).clip(0, 1) * 255).astype(np.uint8)).resize((f.W, f.H), Image.BILINEAR), np.float32) / 255 - 0.5
    return 1 + depth * np.sin(f.xx * math.tau / step) * np.sin(f.yy * math.tau / step) + n * depth * 1.4


def mottle(f, scale=14, depth=0.08, seed=0):
    r = np.random.default_rng(seed)
    small = r.random((max(2, f.h // scale + 2), max(2, f.w // scale + 2))).astype(np.float32)
    big = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((f.W, f.H), Image.BICUBIC), np.float32) / 255
    return 1 + (big - 0.5) * 2 * depth


FABRIC = {
    "cotton": lambda f: weave(f, 1.5, 0.045),
    "canvas": lambda f: weave(f, 1.8, 0.07) * mottle(f, 16, 0.05, 3),
    "knit": lambda f: (1 + 0.05 * np.sin(f.xx * math.tau / 1.3)) * weave(f, 2.2, 0.025) * mottle(f, 20, 0.04, 4),
    "denim": lambda f: (1 + 0.08 * np.sin((f.xx + f.yy * 1.0) * math.tau / 1.7)) * mottle(f, 10, 0.05, 5) * weave(f, 1.2, 0.03),
    "leather": lambda f: mottle(f, 7, 0.09, 6) * mottle(f, 30, 0.06, 7) * weave(f, 0.9, 0.02),
    "nylon": lambda f: mottle(f, 26, 0.035, 8) * weave(f, 1.0, 0.012),
    "fleece": lambda f: mottle(f, 3, 0.07, 9) * weave(f, 2.0, 0.02),
    "waffle": lambda f: (1 - 0.12 * (np.abs(np.sin(f.xx * math.pi / 2.2)) < 0.3) - 0.12 * (np.abs(np.sin(f.yy * math.pi / 2.2)) < 0.3)) * weave(f, 1.5, 0.02),
}


def plaid(f, base, stripes, period=22):
    """Flannel: bands of colour across and down, darker where they cross, a fine twill over it."""
    out = np.broadcast_to(base, f.rgb.shape).copy()
    for (offset, width, c, alpha) in stripes:
        cx = ((f.xx - offset) % period) < width
        cy = ((f.yy - offset) % period) < width
        for m in (cx, cy):
            out = out * (1 - m[:, :, None] * alpha) + np.asarray(c) * m[:, :, None] * alpha
        out = out * (1 - (cx & cy)[:, :, None] * 0.18)
    tw = 1 + 0.06 * np.sin((f.xx - f.yy) * math.tau / 1.4)
    return out * tw[:, :, None]


def camo(f, colors, seed, scale=9):
    """Woodland-style blobs from layered noise, one colour per layer."""
    out = np.broadcast_to(colors[0], f.rgb.shape).copy()
    r = np.random.default_rng(seed)
    for i, c in enumerate(colors[1:]):
        small = r.random((f.h // scale + 3, f.w // scale + 3)).astype(np.float32)
        big = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize(((f.w // scale + 3) * scale * SS, (f.h // scale + 3) * scale * SS), Image.BICUBIC), np.float32)[: f.H, : f.W] / 255
        m = blur((big > 0.58 + 0.04 * i).astype(np.float32), 0.25)
        out = out * (1 - m[:, :, None]) + np.asarray(c) * m[:, :, None]
    return out


# ------------------------------------------------------------------- a garment


class Garment:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.f = {n: Face(n, self.rng) for n in FACES}

    def __getitem__(self, n):
        return self.f[n]

    def faces(self, names):
        return [self.f[n] for n in names]

    def cloth(self, names, c, fabric="cotton", y0=0, y1=None, pattern=None):
        for f in self.faces(names):
            m = f.band(y0, f.h if y1 is None else y1)
            if pattern is not None:
                fill = pattern(f)
                f.rgb = f.rgb * (1 - m[:, :, None]) + fill * m[:, :, None]
            else:
                f.lay(m, c)
            tex = FABRIC[fabric](f)
            f.rgb = f.rgb * (1 - m[:, :, None]) + f.rgb * tex[:, :, None] * m[:, :, None]
            f.cover(m)

    def finish(self, title, grime=0.25, low=0.4):
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for f in self.f.values():
            v = f.yy / f.h
            u = f.xx / f.w
            light = FACING.get(f.name[-1], 1.0) * (1.05 - 0.14 * v)
            light = light * (0.84 + 0.16 * np.sin(np.clip(u, 0, 1) * math.pi) ** 0.35)
            dirt = mottle(f, 18, 1.0, hash(f.name) % 1000) - 1
            dirt = np.clip(dirt * 0.9 + (v - 0.6) * low * 1.4, 0, 1) * grime
            rgb = f.rgb * light[:, :, None]
            rgb = rgb * (1 - dirt[:, :, None]) + rgb * np.array([0.72, 0.66, 0.56]) * dirt[:, :, None]
            img = np.dstack([np.clip(rgb, 0, 1) * 255, f.a * 255]).astype(np.uint8)
            small = Image.fromarray(img, "RGBA").resize((f.w, f.h), Image.LANCZOS)
            px = np.asarray(small).copy()
            px[:, :, 3] = np.where(px[:, :, 3] > 127, 255, 0)
            canvas.paste(Image.fromarray(px, "RGBA"), (f.x, f.y))
        os.makedirs(OUT, exist_ok=True)
        canvas.save(os.path.join(OUT, title + ".png"))


# ------------------------------------------------------------------- tops


def neckline(g, kind, c, under, rng):
    f = g["TF"]
    if kind == "crew":
        f.lay(f.poly([(42, 0), (86, 0), (79, 9), (64, 13), (49, 9)]), dk(under if under is not None else c, 0.38))
        panel(f, f.stroke([(38, 0), (48, 10.5), (64, 15), (80, 10.5), (90, 0)], 3.2), dk(c, 0.92), cast=1.2, bevel=0.8)
    elif kind == "vneck":
        f.lay(f.poly([(46, 0), (82, 0), (64, 26)]), dk(c, 0.38))
        panel(f, f.stroke([(42, 0), (64, 28), (86, 0)], 3.0), dk(c, 0.92), cast=1.2, bevel=0.8)
    elif kind == "scoop":
        f.lay(f.poly([(36, 0), (92, 0), (82, 14), (64, 20), (46, 14)]), dk(c, 0.38))
        panel(f, f.stroke([(34, 0), (46, 15), (64, 21), (82, 15), (94, 0)], 2.4), dk(c, 0.92), cast=1.0, bevel=0.6)
    elif kind in ("hood", "hoodzip"):
        f.lay(f.poly([(36, 0), (92, 0), (80, 12), (64, 22), (48, 12)]), dk(c, 0.38))
        for side in (1, -1):
            mx = (lambda x: x) if side == 1 else (lambda x: 128 - x)
            panel(f, [(mx(14), 0), (mx(38), 0), (mx(50), 14), (mx(64), 24), (mx(64), 34), (mx(52), 32), (mx(30), 16)], c, cast=2.4, bevel=3.0)
        for x, sway, end in ((55, -2, 58), (73, 2, 52)):
            f.lay(blur(f.stroke([(x + 1, 27), (x + sway + 1, end + 1)], 1.6), 0.5), dk(c, 0.5), 0.6)
            panel(f, f.stroke([(x, 26), (x + sway, end)], 1.3), CORD, cast=0, bevel=0, outline=0.5, hi=0.2)
            metal(f, f.poly([(x + sway - 1, end), (x + sway + 1, end), (x + sway + 1, end + 3.5), (x + sway - 1, end + 3.5)]))
            snap(f, x, 25, METAL, 1.2)
    elif kind == "collar":
        f.lay(f.poly([(46, 0), (82, 0), (64, 16)]), dk(under if under is not None else c, 0.5))
        for side in (1, -1):
            mx = (lambda x: x) if side == 1 else (lambda x: 128 - x)
            panel(f, [(mx(24), 0), (mx(60), 0), (mx(64), 6), (mx(50), 22), (mx(36), 14)], lt(c, 0.05), cast=2.4, bevel=1.6)
    elif kind == "standing":
        panel(f, [(26, 0), (102, 0), (98, 13), (30, 13)], dk(c, 0.95), cast=2.0, bevel=1.4)
        stitches(f, [(30, 4), (98, 4)], lt(c, 0.3))
        stitches(f, [(30, 9), (98, 9)], lt(c, 0.3))
    elif kind == "sherpa":
        wool = C(214, 200, 176)
        for side in (1, -1):
            mx = (lambda x: x) if side == 1 else (lambda x: 128 - x)
            m = f.poly([(mx(20), 0), (mx(56), 0), (mx(62), 8), (mx(50), 26), (mx(32), 16)])
            panel(f, m, wool, cast=2.6, bevel=1.4, texture=FABRIC["fleece"](f) * mottle(f, 2, 0.12, 11))
    elif kind == "lapel":
        for side in (1, -1):
            mx = (lambda x: x) if side == 1 else (lambda x: 128 - x)
            panel(f, [(mx(20), 0), (mx(52), 0), (mx(60), 30), (mx(54), 40), (mx(44), 24), (mx(30), 10)], lt(c, 0.05), cast=2.6, bevel=1.6)
            snap(f, mx(50), 30, METAL, 1.3)


def top(title, c, *, fabric="cotton", sleeves="long", hem="tucked", neck="crew", front="closed",
        under=None, pockets=(), cuffs="hem", seed=0, pattern=None, quilt=None, extras=(),
        grime=0.25, accent=None):
    """Any shirt, sweater or jacket. `front`: closed, zip, buttons, open (over `under`), placket.
    `pockets`: kangaroo, chest2, chest1, hip2, hipzip, cargo4. `quilt`: diamond or channel.
    `extras`: strap, harness, hivis, reflect, stripes, elbow, patch, print, tags, shoulder,
    badge, nametape, drawcord, holes, epaulettes."""
    g = Garment(seed)
    rng = g.rng
    hem_y = {"tucked": 98, "untucked": 106, "rib": 104, "long": 128, "crop": 92}[hem]
    tex_names = TORSO + ("TU",)
    g.cloth(tex_names, c, fabric, pattern=pattern)
    sleeve_end = {"long": WRIST, "short": 42, "none": 0, "rolled": 70}[sleeves]
    if sleeve_end:
        g.cloth(LIMBS, c, fabric, 0, sleeve_end, pattern=pattern)
        g.cloth(("RU", "LU"), c, fabric, pattern=pattern)
    accent = accent if accent is not None else dk(c, 0.75)

    # the quilting stitched through a padded jacket
    if quilt:
        for f in g.faces(TORSO + LIMBS):
            if quilt == "diamond":
                a = (f.xx + f.yy) / 8.0
                b = (f.xx - f.yy) / 8.0
                fa, fb = a - np.floor(a), b - np.floor(b)
                puff = np.sin(fa * math.pi) * np.sin(fb * math.pi)
                lit = 0.5 + 0.5 * (np.cos(fa * math.pi) * 0.5 - np.cos(fb * math.pi) * 0.5)
            else:
                a = f.yy / 9.0
                fa = a - np.floor(a)
                puff = np.sin(fa * math.pi)
                lit = 0.5 + 0.5 * np.cos(fa * math.pi)
            shade = 0.62 + 0.38 * puff ** 0.45 + 0.08 * (lit - 0.5)
            m = f.a
            f.rgb = f.rgb * (1 - m[:, :, None]) + f.rgb * shade[:, :, None] * m[:, :, None]
            seamline = (puff < 0.08).astype(np.float32) * m
            f.lay(blur(seamline, 0.2), dk(c, 0.45), 0.6)

    # the front: how it closes
    tf = g["TF"]
    if front == "open":
        under_c = under if under is not None else C(176, 170, 156)
        tf.lay(tf.poly([(44, 0), (84, 0), (80, 128), (48, 128)]), under_c)
        tex = FABRIC["cotton"](tf)
        m = tf.poly([(44, 0), (84, 0), (80, 128), (48, 128)])
        tf.rgb = tf.rgb * (1 - m[:, :, None]) + tf.rgb * tex[:, :, None] * m[:, :, None]
        tf.lay(tf.poly([(52, 0), (76, 0), (70, 8), (58, 8)]), dk(under_c, 0.45))
        for pts in ([(0, 0), (48, 0), (52, 128), (0, 128)], [(80, 0), (128, 0), (128, 128), (76, 128)]):
            sub = tf.poly(pts)
            tf.shade(np.clip(blur(shift(sub, 0, 0), 2.0) - sub, 0, 1) * 1.5, 0.5)
            tf.lay(np.clip(sub - erode(sub, 0.45), 0, 1), ink(c), 0.85)
            inner = blur(erode(sub, 1.1), 2.2)
            tf.shade(np.clip(sub - inner, 0, 1) * sub, 0.7)
        for x0, y0, x1 in ((48, 0, 52), (80, 0, 76)):
            stitches(tf, [(x0 + (3 if x0 < 64 else -3), 2), (x1 + (3 if x0 < 64 else -3), 126)], lt(c, 0.3))
    elif front in ("zip", "zipfull"):
        panel(tf, [(61, 0), (67, 0), (67, hem_y), (61, hem_y)], dk(c, 0.92), cast=0.8, bevel=0.6)
        teeth = (np.abs(tf.xx - 64) < 1.2) & ((tf.yy % 1.6) < 0.8)
        tf.lay(teeth.astype(np.float32), METAL, 0.9)
        metal(tf, tf.poly([(62, 18), (66, 18), (66, 24), (62, 24)]))
        metal(tf, tf.poly([(63.2, 24), (64.8, 24), (64.8, 31), (63.2, 31)]))
    elif front == "buttons":
        panel(tf, [(59, 0), (69, 0), (69, hem_y), (59, hem_y)], c, cast=1.0, bevel=0.8, texture=FABRIC[fabric](tf))
        for y in range(16, int(hem_y) - 4, 16):
            snap(tf, 64, y, C(214, 206, 188), 1.5)
    elif front == "placket":
        panel(tf, [(57, 0), (71, 0), (71, 38), (57, 38)], lt(c, 0.03), cast=1.0, bevel=0.8)
        for y in (12, 22, 32):
            snap(tf, 64, y, C(214, 206, 188), 1.4)

    neckline(g, neck, c, under, rng)

    # pockets
    for p in pockets:
        if p == "kangaroo":
            pts = [(30, 68), (98, 68), (110, hem_y - 1), (18, hem_y - 1)]
            panel(tf, pts, c, cast=1.6, bevel=2.0, texture=FABRIC[fabric](tf))
            for side in (1, -1):
                mx = (lambda x: x) if side == 1 else (lambda x: 128 - x)
                tf.lay(tf.poly([(mx(30), 68), (mx(18), hem_y - 1), (mx(23), hem_y - 1), (mx(35), 70)]), dk(c, 0.45))
            stitches(tf, [(33, 71), (95, 71)], lt(c, 0.3))
        elif p == "chest2":
            for x0 in (10, 86):
                pocket(tf, x0, 30, x0 + 32, 54, c)
        elif p == "chest1":
            pocket(tf, 18, 30, 42, 52, c, flap=False)
        elif p == "hip2":
            for x0 in (6, 88):
                pocket(tf, x0, 78, x0 + 34, 106, c)
        elif p == "hipzip":
            for x0, x1 in ((12, 40), (88, 116)):
                tf.lay(tf.stroke([(x0, 86), (x1, 76)], 1.8), dk(c, 0.3))
                tf.glow(tf.stroke([(x0, 87.5), (x1, 77.5)], 0.7), 0.25)
                metal(tf, tf.poly([(x1 - 1, 74), (x1 + 1.5, 74), (x1 + 1.5, 80), (x1 - 1, 80)]))
        elif p == "cargo4":
            for x0 in (10, 86):
                pocket(tf, x0, 28, x0 + 32, 52, c)
                pocket(tf, x0 - 4, 78, x0 + 36, 108, c)

    # sleeves: the end of each
    for f in g.faces(LIMBS):
        if not sleeve_end:
            continue
        folds(f, c, rng, (ELBOW - 4,) if sleeve_end > ELBOW else (sleeve_end - 10,), n=2)
        if cuffs == "rib" and sleeve_end == WRIST:
            ribs(f, WRIST - 11, WRIST, c)
        elif cuffs == "band":
            panel(f, f.band(sleeve_end - 9, sleeve_end), dk(c, 0.92), cast=1.0, bevel=0.8, texture=FABRIC[fabric](f))
            stitches(f, [(1, sleeve_end - 2.5), (f.w - 1, sleeve_end - 2.5)], lt(c, 0.3))
        elif cuffs == "rolled":
            panel(f, f.band(sleeve_end - 12, sleeve_end), lt(c, 0.04), cast=2.0, bevel=2.2, texture=FABRIC[fabric](f))
            f.lay(f.stroke([(0, sleeve_end - 6), (f.w, sleeve_end - 6)], 0.9), ink(c), 0.6)
        else:
            f.lay(f.stroke([(0, sleeve_end - 4), (f.w, sleeve_end - 4)], 0.9), dk(c, 0.55), 0.8)
            stitches(f, [(1, sleeve_end - 2), (f.w - 1, sleeve_end - 2)], lt(c, 0.25))
        f.clear(sleeve_end)
    if not sleeve_end:
        for f in g.faces(LIMBS + ("RU", "LU")):
            f.a[:] = 0
        for side in SIDES:
            f = g[side]
            panel(f, f.poly([(10, 0), (54, 0), (48, 26), (32, 32), (16, 26)]), dk(c, 0.3), cast=0, bevel=0, outline=0.8, hi=0)
            f.cover(f.band(0, 128))

    # torso: folds, the hem
    for f in g.faces(TORSO):
        folds(f, c, rng, (40, 70) if f.w > 64 else (50, 80), n=2 if f.w > 64 else 1)
        if hem == "tucked":
            for x in range(6, f.w - 8, 13):
                crease(f, x + rng.uniform(-2, 2), hem_y - rng.uniform(5, 10), rng.uniform(5, 8), c, rng.choice((-1.4, 1.4)), 1.8)
            f.clear(hem_y)
        elif hem == "rib":
            ribs(f, hem_y - 10, hem_y, c)
            f.clear(hem_y)
        elif hem == "untucked":
            f.lay(f.stroke([(0, hem_y - 3), (f.w, hem_y - 3)], 0.9), dk(c, 0.55), 0.8)
            stitches(f, [(1, hem_y - 1.5), (f.w - 1, hem_y - 1.5)], lt(c, 0.25))
            f.clear(hem_y)
        elif hem == "crop":
            f.clear(hem_y)
    for side in SIDES:
        seam(g[side], [(32, 0), (32, min(hem_y, 127))], c, stitch=False)
    tb = g["TB"]
    if neck in ("hood", "hoodzip"):
        hood = [(18, 0), (110, 0), (104, 22), (84, 42), (64, 48), (44, 42), (24, 22)]
        panel(tb, hood, c, cast=3.2, bevel=4.0, texture=FABRIC[fabric](tb))
        seam(tb, [(64, 2), (64, 46)], c, stitch=False)
    elif neck in ("collar", "lapel", "standing", "sherpa"):
        panel(tb, [(22, 0), (106, 0), (100, 12), (28, 12)], lt(c, 0.04) if neck != "sherpa" else C(214, 200, 176), cast=2.2, bevel=1.4)
    else:
        tb.lay(tb.stroke([(36, 3), (64, 7), (92, 3)], 2.2), dk(c, 0.7))
    if front in ("open", "zip", "buttons") and fabric in ("canvas", "denim", "leather", "nylon"):
        panel(tb, [(0, 0), (128, 0), (128, 24), (64, 30), (0, 24)], lt(c, 0.03), cast=2.0, bevel=1.6, texture=FABRIC[fabric](tb))
        stitches(tb, [(2, 26), (64, 32), (126, 26)], lt(c, 0.3))

    for e in extras:
        if e == "strap":
            strap(tf, (10, -2), (124, hem_y + 4), 9, LEATHER, fittings=(0.3, 0.64))
            strap(tb, (4, hem_y + 4), (118, -2), 9, LEATHER, fittings=(0.5,))
            strap(g["TL"], (-2, hem_y + 2), (66, hem_y + 8), 9, LEATHER)
        elif e == "harness":
            for f in (tf, tb):
                for x in (30, 98):
                    strap(f, (x, -2), (x, 64), 8, WEB)
            strap(tf, (-2, 58), (130, 58), 7, WEB)
            buckle(tf, 64, 58, 14, 9, METAL, WEB)
            strap(tb, (26, 36), (102, 36), 7, WEB)
            for s in SIDES:
                strap(g[s], (-2, 58), (66, 58), 7, WEB)
        elif e in ("hivis", "reflect"):
            for f in g.faces(TORSO):
                for y in (58, 74):
                    panel(f, f.band(y, y + 6), REFLECT, cast=1.0, bevel=0.6, outline=0.8, hi=0.35)
                    f.lay(f.band(y + 1.5, y + 4.5) * ((f.xx % 2.0) < 1.0), lt(REFLECT, 0.4), 0.4)
            if e == "hivis":
                for f in (tf, tb):
                    for x in (30, 98):
                        panel(f, [(x - 3, 0), (x + 3, 0), (x + 3, 58), (x - 3, 58)], REFLECT, cast=1.0, bevel=0.6, hi=0.35)
            for f in g.faces(LIMBS):
                if sleeve_end > 80:
                    panel(f, f.band(84, 90), REFLECT, cast=1.0, bevel=0.6, hi=0.35)
        elif e == "stripes":
            for f in g.faces(OUTER):
                for k, cc in enumerate((C(232, 230, 222), accent, C(232, 230, 222))):
                    panel(f, [(26 + k * 4, 0), (30 + k * 4, 0), (30 + k * 4, sleeve_end), (26 + k * 4, sleeve_end)], cc, cast=0.6, bevel=0.4, outline=0.5, hi=0.1)
            for s in SIDES:
                f = g[s]
                for k, cc in enumerate((C(232, 230, 222), accent, C(232, 230, 222))):
                    panel(f, [(26 + k * 4, 0), (30 + k * 4, 0), (30 + k * 4, hem_y), (26 + k * 4, hem_y)], cc, cast=0.6, bevel=0.4, outline=0.5, hi=0.1)
        elif e == "elbow":
            for f in g.faces(OUTER):
                panel(f, [(10, 46), (54, 46), (56, 72), (8, 72)], dk(c, 0.72), cast=1.4, bevel=1.4, texture=FABRIC["leather"](f) if fabric != "leather" else None)
                stitches(f, [(11, 48), (53, 48)], lt(c, 0.4))
                stitches(f, [(10, 70), (54, 70)], lt(c, 0.4))
        elif e == "patch":
            f = g["LL"]
            panel(f, [(14, 10), (50, 10), (50, 34), (14, 34)], accent, cast=1.4, bevel=1.0)
            stitches(f, [(15.5, 11.5), (48.5, 11.5), (48.5, 32.5), (15.5, 32.5), (15.5, 11.5)], lt(accent, 0.45))
        elif e == "shoulder":
            for f in g.faces(OUTER):
                pocket(f, 16, 12, 48, 38, c)
        elif e == "epaulettes":
            for n in ("RU", "LU"):
                f = g[n]
                panel(f, [(23, 0), (41, 0), (41, 50), (32, 54), (23, 50)], lt(c, 0.04), cast=2.0, bevel=1.2)
                snap(f, 32, 46, BRASS)
        elif e == "badge":
            panel(tf, [(90, 26), (104, 26), (106, 36), (97, 44), (88, 36)], BRASS, cast=1.6, bevel=1.0, outline=0.8, hi=0.4)
            f = g["LL"]
            panel(f, [(16, 8), (48, 8), (48, 30), (32, 36), (16, 30)], accent, cast=1.4, bevel=1.0)
            stitches(f, [(18, 10), (46, 10)], lt(accent, 0.5))
        elif e == "nametape":
            panel(tf, [(84, 22), (118, 22), (118, 28), (84, 28)], dk(c, 0.8), cast=1.0, bevel=0.6)
            tf.lay(tf.band(24, 26) * ((tf.xx > 88) & (tf.xx < 114) & ((tf.xx % 3) < 2)), dk(c, 0.4), 0.8)
        elif e == "print":
            stencil = lt(c, 0.32)
            m = tf.poly([(44, 34), (84, 34), (84, 38), (44, 38)]) + tf.poly([(64, 42), (78, 58), (64, 70), (50, 58)]) - tf.poly([(64, 48), (72, 58), (64, 64), (56, 58)]) + tf.poly([(46, 74), (82, 74), (82, 77), (46, 77)])
            m = np.clip(m, 0, 1) * (0.55 + 0.45 * (mottle(tf, 3, 1.0, 21) > 1.0))
            tf.lay(m, stencil, 0.85)
        elif e == "skull":
            stencil = lt(c, 0.5)
            m = tf.ellipse(50, 30, 78, 56) + tf.poly([(55, 52), (73, 52), (71, 64), (57, 64)])
            m = np.clip(m, 0, 1) - tf.ellipse(54, 40, 62, 48) - tf.ellipse(66, 40, 74, 48) - tf.poly([(63, 50), (65, 50), (66, 54), (62, 54)])
            tf.lay(np.clip(m, 0, 1) * (0.6 + 0.4 * (mottle(tf, 3, 1.0, 22) > 1.0)), stencil, 0.85)
        elif e == "cross":
            red = C(170, 40, 36)
            for f, cx, cy, s in ((tf, 64, 50, 9), (tb, 64, 50, 12)):
                panel(f, [(cx - s * 0.33, cy - s), (cx + s * 0.33, cy - s), (cx + s * 0.33, cy + s), (cx - s * 0.33, cy + s)], red, cast=0.6, bevel=0.4, outline=0.4, hi=0.1)
                panel(f, [(cx - s, cy - s * 0.33), (cx + s, cy - s * 0.33), (cx + s, cy + s * 0.33), (cx - s, cy + s * 0.33)], red, cast=0.6, bevel=0.4, outline=0.4, hi=0.1)
        elif e == "tags":
            for i in range(0, 30, 2):
                tf.lay(tf.ellipse(50 + i * 0.6 - 0.6, 12 + i - 0.6, 50 + i * 0.6 + 0.6, 12 + i + 0.6), METAL)
                tf.lay(tf.ellipse(78 - i * 0.6 - 0.6, 12 + i - 0.6, 78 - i * 0.6 + 0.6, 12 + i + 0.6), METAL)
            metal(tf, tf.poly([(60, 41), (68, 41), (68, 52), (60, 52)]))
        elif e == "holes":
            for x, y in ((24, 88), (98, 62), (40, 20)):
                hole = tf.ellipse(x, y, x + 3.5, y + 2.2)
                tf.lay(hole, dk(c, 0.2))
                tf.lay(np.clip(blur(hole, 0.7) - hole, 0, 1) * 2, lt(c, 0.25), 0.5)
        elif e == "drawcord":
            for f in g.faces(TORSO):
                panel(f, f.band(70, 74), dk(c, 0.9), cast=0.8, bevel=0.6)
            tf.lay(tf.stroke([(44, 74), (42, 86)], 1.2), CORD)
            metal(tf, tf.poly([(41, 86), (43.5, 86), (43.5, 89), (41, 89)]))
        elif e == "vest":
            # a padded vest over the shirt: sleeveless, quilted, zipped
            vc = accent
            for f in g.faces(TORSO):
                m = f.band(0, hem_y)
                if f.name in ("TF", "TB"):
                    m = np.clip(m - f.poly([(0, 0), (20, 0), (8, 36), (0, 40)]) - f.poly([(128, 0), (108, 0), (120, 36), (128, 40)]), 0, 1)
                if f.name == "TF":
                    m = np.clip(m - f.poly([(44, 0), (84, 0), (64, 30)]), 0, 1)
                a = f.yy / 9.0
                fa = a - np.floor(a)
                quiltshade = 0.66 + 0.34 * np.sin(fa * math.pi) ** 0.45
                panel(f, m, vc, cast=2.2, bevel=2.4, texture=quiltshade * FABRIC["nylon"](f))
            panel(tf, [(62, 30), (66, 30), (66, hem_y), (62, hem_y)], dk(vc, 0.8), cast=0.6, bevel=0.4)
        elif e == "sash":
            sc = accent
            for f in g.faces(TORSO):
                panel(f, f.band(84, 95), sc, cast=2.0, bevel=1.4, texture=FABRIC["cotton"](f))
            panel(tf, tf.ellipse(70, 82, 86, 98), dk(sc, 0.9), cast=2.0, bevel=2.0)
            for x0, sway in ((72, -4), (80, 3)):
                panel(tf, [(x0, 96), (x0 + 6, 96), (x0 + 6 + sway, 124), (x0 + sway, 124)], sc, cast=1.6, bevel=1.0)
        elif e == "tape":
            black = C(30, 30, 30)
            for f in g.faces(LIMBS):
                if sleeve_end >= WRIST:
                    panel(f, f.band(WRIST - 14, WRIST - 6), black, cast=1.0, bevel=0.6, hi=0.3)
            for f in g.faces(TORSO):
                panel(f, f.band(70, 77), black, cast=1.0, bevel=0.6, hi=0.3)
            panel(tf, [(14, 26), (40, 26), (40, 44), (14, 44)], C(214, 70, 40), cast=1.2, bevel=0.8)
            panel(tf, tf.poly([(27, 28), (35, 42), (19, 42)]), C(26, 26, 26), cast=0, bevel=0, outline=0.4, hi=0)
        elif e == "tatter":
            # torn edges: ragged notches out of every hem, holes, a few crude patches
            for f in g.faces(TORSO + LIMBS):
                edge = hem_y if f.name in TORSO else sleeve_end
                if not edge:
                    continue
                notch = Image.new("L", (f.W, f.H), 0)
                d = ImageDraw.Draw(notch)
                x = 0.0
                while x < f.w:
                    w = rng.uniform(3, 8)
                    depth = rng.uniform(3, 12)
                    d.polygon([(x * SS, edge * SS), ((x + w) * SS, edge * SS), ((x + w * rng.uniform(0.3, 0.7)) * SS, (edge - depth) * SS)], fill=255)
                    x += w + rng.uniform(0, 4)
                m = np.asarray(notch, np.float32) / 255
                f.a = f.a * (1 - m)
                f.lay(np.clip(blur(m, 0.8) - m, 0, 1) * 2, dk(c, 0.5), 0.6)
            for f, x, y in ((tf, 30, 40), (tf, 90, 66), (tb, 60, 30), (g["RF"], 20, 30)):
                hole = f.ellipse(x, y, x + rng.uniform(4, 7), y + rng.uniform(3, 5))
                f.a = f.a * (1 - hole)
                f.lay(np.clip(blur(hole, 0.8) - hole, 0, 1) * 2, dk(c, 0.45), 0.7)
            for f, x, y in ((tf, 70, 20), (tb, 20, 64)):
                pc = dk(c, 0.8) if rng.random() < 0.5 else lt(c, 0.15)
                panel(f, [(x, y), (x + 18, y + 1), (x + 17, y + 16), (x - 1, y + 14)], pc, cast=1.2, bevel=0.8, texture=FABRIC["canvas"](f))
                stitches(f, [(x + 1, y + 1.5), (x + 16.5, y + 2.5), (x + 15.5, y + 14.5), (x + 0.5, y + 12.5), (x + 1, y + 1.5)], lt(pc, 0.4), gap=2.2)
    g.finish(title, grime=grime)


# ------------------------------------------------------------------- bottoms


def bottom(title, c, *, fabric="canvas", length="full", pockets="slash", knees=None, belt="leather",
           boots="work", seed=0, pattern=None, extras=(), stitch=None, grime=0.35, accent=None):
    """Any trousers into footwear. `pockets`: slash, cargo, carpenter, jeans, none. `knees`: pad,
    fade, rip, patch. `belt`: leather, web, elastic, drawstring, none. `boots`: work, combat,
    sneaker, rain, hiking. `length`: full or shorts (bare shins into socks and boots).
    `extras`: holster, stripes, reflect, hammerloop, zipoff, camo."""
    g = Garment(seed)
    rng = g.rng
    stitch = lt(c, 0.3) if stitch is None else stitch
    accent = accent if accent is not None else C(232, 230, 222)
    boot_top = {"work": 92, "combat": 84, "sneaker": 108, "rain": 80, "hiking": 96}[boots]
    leg_end = 54 if length == "shorts" else boot_top
    g.cloth(TORSO, c, fabric, pattern=pattern)
    g.cloth(LIMBS, c, fabric, 0, leg_end + 2, pattern=pattern)
    g.cloth(("TU", "RU", "LU"), c, fabric, pattern=pattern)

    # the waist
    bt, bb = 99, 108
    for f in g.faces(TORSO):
        if belt in ("leather", "web"):
            bc = LEATHER if belt == "leather" else WEB
            f.lay(f.band(bt - 1.2, bt), dk(c, 0.5))
            panel(f, f.band(bt, bb), bc, cast=1.4, bevel=0.8, hi=0.25, texture=FABRIC["leather" if belt == "leather" else "canvas"](f))
            stitches(f, [(0, bt + 2), (f.w, bt + 2)], lt(bc, 0.35))
            stitches(f, [(0, bb - 2), (f.w, bb - 2)], lt(bc, 0.35))
        elif belt in ("elastic", "drawstring"):
            ribs(f, bt - 2, bb, c, step=1.8)
        seam(f, [(0, bb + 1), (f.w, bb + 1)], c, stitch=False)
    tf, tb = g["TF"], g["TB"]
    if belt in ("leather", "web"):
        for x in (20, 108):
            panel(tf, [(x - 3, bt - 2), (x + 3, bt - 2), (x + 3, bb + 2), (x - 3, bb + 2)], c, cast=0.8, bevel=0.5)
        for x in (26, 64, 102):
            panel(tb, [(x - 3, bt - 2), (x + 3, bt - 2), (x + 3, bb + 2), (x - 3, bb + 2)], c, cast=0.8, bevel=0.5)
        buckle(tf, 64, (bt + bb) / 2, 16, 13, METAL, LEATHER if belt == "leather" else WEB)
    if belt == "drawstring":
        for x, sway in ((60, -3), (68, 3)):
            panel(tf, tf.stroke([(x, bb - 2), (x + sway, bb + 14)], 1.3), CORD, cast=0.8, bevel=0, outline=0.5)
    seam(tf, [(64, bb + 2), (64, 128)], c, stitch=False)
    if belt != "elastic" and belt != "drawstring":
        stitches(tf, [(70, bb + 3), (70, 124), (66, 127)], stitch)
    seam(tb, [(64, bb + 2), (64, 128)], c, stitch=False)
    for s in SIDES:
        seam(g[s], [(32, bb + 2), (32, 128)], c, stitch=False)

    for f in g.faces(LIMBS):
        side = f.name[-1]
        seam(f, [(32 if side in "LR" else 2, 0), (32 if side in "LR" else 2, leg_end)], c, stitch=(pockets == "jeans"))
        folds(f, c, rng, (36, ELBOW + 18) if length == "full" else (40,), n=2)
        if side == "F" and length == "full":
            if knees == "pad":
                pad = [(10, 46), (54, 46), (58, 52), (58, 70), (52, 76), (12, 76), (6, 70), (6, 52)]
                panel(f, pad, dk(c, 0.86), cast=2.2, bevel=2.0, texture=FABRIC["canvas"](f))
                for y in (56, 66):
                    f.lay(f.stroke([(8, y), (56, y)], 0.9), dk(c, 0.45), 0.8)
                stitches(f, [(10, 49), (54, 49)], stitch)
                stitches(f, [(10, 73), (54, 73)], stitch)
            elif knees == "fade":
                m = blur(f.ellipse(8, 42, 56, 80), 4)
                f.glow(m, 0.16)
                for y in (52, 58, 64, 70):
                    crease(f, 12, y, 14, lt(c, 0.2), 0.1, 1.4)
                    crease(f, 38, y + 2, 14, lt(c, 0.2), -0.1, 1.4)
            elif knees == "rip":
                hole = f.poly([(14, 56), (50, 54), (48, 62), (16, 63)])
                f.lay(hole, C(196, 160, 128))  # the knee showing through
                for x in range(14, 50, 3):
                    f.lay(f.stroke([(x, 55), (x + rng.uniform(-1, 1), 63)], 0.6), C(222, 218, 206), 0.8)
                f.lay(np.clip(blur(hole, 0.6) - hole, 0, 1) * 2, C(220, 216, 204), 0.7)
            elif knees == "patch":
                panel(f, [(14, 48), (52, 46), (54, 72), (12, 74)], dk(c, 0.7), cast=1.4, bevel=1.0, texture=FABRIC["canvas"](f))
                stitches(f, [(15, 50), (51, 48), (53, 71), (13, 73), (15, 50)], lt(c, 0.4))
        if side == "B" and length == "full" and pockets != "none":
            pocket(f, 12, 4, 52, 26, c, flap=pockets in ("cargo", "carpenter"), button=pockets == "cargo")
            if pockets == "jeans":
                f.lay(f.stroke([(18, 12), (32, 18), (46, 12)], 0.8), stitch)
                f.lay(f.stroke([(18, 15), (32, 21), (46, 15)], 0.8), stitch)
        if length == "shorts":
            panel(f, f.band(leg_end - 6, leg_end), c, cast=1.4, bevel=1.0, texture=FABRIC[fabric](f))
            stitches(f, [(1, leg_end - 2), (f.w - 1, leg_end - 2)], stitch)
            f.clear(leg_end)
        else:
            f.clear(leg_end + 2)
    # hip pockets
    for n, a, b in (("RF", (4, 0), (24, 18)), ("LF", (60, 0), (40, 18))):
        f = g[n]
        if pockets in ("slash", "cargo", "carpenter", "jeans"):
            f.lay(f.stroke([a, b], 1.0), ink(c), 0.85)
            f.glow(f.stroke([(a[0], a[1] + 1.2), (b[0], b[1] + 1.2)], 0.7), 0.15)
            if pockets == "jeans":
                for p in (a, b):
                    snap(f, p[0], p[1] + 1, BRASS, 1.1)
    for f in g.faces(OUTER):
        if pockets == "cargo":
            pocket(f, 10, 20, 54, 50, c)
        elif pockets == "carpenter":
            pocket(f, 14, 14, 50, 40, c, flap=False)
            panel(f, [(20, 4), (28, 4), (28, 28), (20, 28)], dk(c, 0.85), cast=1.6, bevel=0.8)
    if "holster" in extras:
        for f in g.faces(RIGHT):
            strap(f, (-2, 30), (66, 30), 6, WEB)
        buckle(g["RR"], 32, 30, 10, 8, METAL, WEB)
    if "stripes" in extras:
        for f in g.faces(OUTER):
            for k, cc in enumerate((accent, dk(accent, 0.6), accent)):
                panel(f, [(27 + k * 3.5, 0), (30.5 + k * 3.5, 0), (30.5 + k * 3.5, leg_end), (27 + k * 3.5, leg_end)], cc, cast=0.6, bevel=0.3, outline=0.4, hi=0.1)
    if "reflect" in extras:
        for f in g.faces(LIMBS):
            for y in (60, 70):
                panel(f, f.band(y, y + 5), REFLECT, cast=1.0, bevel=0.6, hi=0.35)
    if "tape" in extras:
        for f in g.faces(LIMBS):
            panel(f, f.band(leg_end - 8, leg_end + 1), C(30, 30, 30), cast=1.0, bevel=0.6, hi=0.3)
    if "tatter" in extras:
        for f in g.faces(LIMBS):
            for _ in range(3):
                x, y = rng.uniform(6, 50), rng.uniform(14, leg_end - 20)
                hole = f.ellipse(x, y, x + rng.uniform(3, 6), y + rng.uniform(3, 5))
                f.lay(hole, C(150, 112, 86))
                f.lay(np.clip(blur(hole, 0.7) - hole, 0, 1) * 2, dk(c, 0.45), 0.7)
            for _ in range(2):
                x, y = rng.uniform(4, 40), rng.uniform(20, 70)
                crease(f, x, y, rng.uniform(10, 18), c, rng.choice((-0.4, 0.4)), 2.6)
    if "zipoff" in extras:
        for f in g.faces(LIMBS):
            f.lay(f.stroke([(0, 50), (f.w, 50)], 1.4), dk(c, 0.35))
            f.lay(f.band(49.6, 50.4) * ((f.xx % 1.4) < 0.7), METAL, 0.8)

    # footwear
    for f in g.faces(LIMBS):
        side = f.name[-1]
        if length == "shorts":
            skin_gap = f.band(leg_end, boot_top - 12)
            f.a = np.where(skin_gap > 0, 0, f.a)
            sock = f.band(boot_top - 12, boot_top + 1)
            panel(f, sock, C(206, 200, 186), cast=0.8, bevel=0.6, texture=FABRIC["knit"](f))
            f.cover(sock)
        bc = {"work": C(92, 62, 40), "combat": C(36, 34, 32), "sneaker": C(196, 192, 182), "rain": C(58, 70, 54), "hiking": C(110, 86, 60)}[boots]
        shaft = f.band(boot_top, 128)
        panel(f, shaft, bc, cast=2.4, bevel=1.4, hi=0.25, texture=FABRIC["leather" if boots != "sneaker" else "canvas"](f))
        f.cover(shaft)
        if boots in ("work", "combat", "hiking"):
            panel(f, f.band(boot_top, boot_top + 5), dk(bc, 0.8), cast=0.8, bevel=0.6)
        if boots == "sneaker":
            panel(f, f.band(118, 124), C(222, 220, 212), cast=0.8, bevel=0.5)
            if side in "LR":
                swoosh = f.stroke([(14, 116), (30, 112), (48, 108)], 1.6)
                f.lay(swoosh, accent if accent is not None else C(60, 60, 60))
        sole = f.band(122 if boots != "sneaker" else 124, 128)
        f.lay(sole, C(30, 28, 26))
        f.glow(f.band(121.6, 122.4), 0.2)
        if side == "F" and boots in ("work", "combat", "hiking", "sneaker"):
            panel(f, [(22, boot_top + 3), (42, boot_top + 3), (42, 118), (22, 118)], dk(bc, 0.78), cast=0.8, bevel=0.8)
            for y in np.arange(boot_top + 6, 117, 4.5):
                f.lay(f.stroke([(20, y), (44, y + 3)], 0.9), CORD)
                f.lay(f.stroke([(20, y + 3), (44, y)], 0.9), dk(CORD, 0.8))
                for x in (20, 44):
                    f.lay(f.ellipse(x - 0.8, y - 0.8, x + 0.8, y + 0.8), METAL)
        elif side in "LR":
            seam(f, [(32, boot_top + 6), (32, 120)], bc, stitch=False)
        if boots != "sneaker":
            stitches(f, [(1, 119.5), (f.w - 1, 119.5)], lt(bc, 0.35))
    for n in ("RD", "LD"):
        g.cloth((n,), C(30, 28, 26), "leather")
    g.cloth(("TD",), dk(c, 0.5), fabric)
    g.finish(title, grime=grime, low=0.9)


# ------------------------------------------------------------------- the wardrobe

CATALOG = []


def add(kind, ident, name, primary, short=False, **build):
    CATALOG.append({"kind": kind, "id": ident, "name": name, "primary": [int(v * 255) for v in primary], "short": short, "build": build})


def shirts():
    hoodies = [("Ash", C(112, 112, 108)), ("Rust", C(120, 76, 58)), ("Black", C(42, 42, 44)), ("Olive", C(84, 90, 62)), ("Navy", C(46, 54, 76)), ("Maroon", C(96, 40, 44))]
    for i, (n, c) in enumerate(hoodies):
        add("shirt", f"Hoodie{n}", f"{n} hoodie", c, top=dict(c=c, fabric="knit", neck="hood", pockets=("kangaroo",), cuffs="rib", hem="rib", extras=("strap",) if i % 2 == 0 else ("elbow",), seed=100 + i))
    for i, (n, c) in enumerate([("Charcoal", C(64, 64, 66)), ("Heather", C(140, 138, 134)), ("Forest", C(50, 70, 54)), ("Mustard", C(158, 128, 52))]):
        add("shirt", f"ZipHoodie{n}", f"{n} zip hoodie", c, top=dict(c=c, fabric="knit", neck="hoodzip", front="zip", pockets=("kangaroo",), cuffs="rib", hem="rib", seed=120 + i))
    for i, (n, c) in enumerate([("Tan", C(138, 118, 86)), ("Olive", C(78, 86, 58)), ("Black", C(38, 38, 40)), ("Navy", C(42, 50, 70))]):
        add("shirt", f"Quilted{n}", f"{n} quilted jacket", c, top=dict(c=c, fabric="nylon", neck="standing", front="zip", quilt="diamond", pockets=("hipzip",), cuffs="rib", hem="long", extras=("harness",) if i % 2 == 0 else ("patch",), seed=140 + i))
    for i, (n, c, pat) in enumerate([("Olive", C(86, 92, 62), None), ("Khaki", C(132, 118, 88), None), ("Black", C(40, 40, 40), None), ("Woodland", C(86, 92, 62), "woodland")]):
        pattern = (lambda f: camo(f, [C(96, 98, 70), C(70, 80, 52), C(92, 72, 50), C(36, 36, 30)], 7)) if pat else None
        add("shirt", f"FieldJacket{n}", f"{n} field jacket", c, top=dict(c=c, fabric="canvas", neck="collar", front="open", under=C(176, 170, 156), pockets=("chest2", "hip2"), cuffs="band", hem="long", extras=("shoulder", "drawcord", "epaulettes"), seed=160 + i, pattern=pattern))
    for i, (n, c) in enumerate([("Blue", C(74, 96, 128)), ("Black", C(44, 46, 50)), ("Faded", C(118, 138, 160))]):
        add("shirt", f"Denim{n}", f"{n} denim jacket", c, top=dict(c=c, fabric="denim", neck="sherpa", front="buttons", pockets=("chest2",), cuffs="band", hem="untucked", extras=("patch",) if i == 1 else (), seed=180 + i))
    for i, (n, c) in enumerate([("Black", C(30, 30, 32)), ("Brown", C(84, 54, 36))]):
        add("shirt", f"Leather{n}", f"{n} leather jacket", c, top=dict(c=c, fabric="leather", neck="lapel", front="zip", pockets=("hipzip", "chest1"), cuffs="band", hem="untucked", extras=("elbow",), seed=190 + i))
    for i, (n, base, stripes) in enumerate([
        ("Red", C(150, 40, 38), [(0, 6, C(30, 26, 26), 0.75), (10, 2, C(30, 26, 26), 0.6), (15, 1, C(220, 210, 190), 0.5)]),
        ("Green", C(52, 82, 56), [(0, 6, C(26, 30, 28), 0.75), (10, 2, C(160, 40, 36), 0.5), (15, 1, C(220, 210, 190), 0.4)]),
        ("Blue", C(52, 66, 110), [(0, 6, C(24, 26, 34), 0.75), (10, 2, C(200, 200, 196), 0.45), (15, 1, C(150, 40, 36), 0.5)]),
        ("Brown", C(118, 86, 58), [(0, 6, C(50, 36, 26), 0.7), (10, 2, C(180, 150, 100), 0.5), (15, 1, C(30, 30, 30), 0.5)]),
    ]):
        pattern = (lambda b, s: (lambda f: plaid(f, b, s)))(base, stripes)
        add("shirt", f"Flannel{n}", f"{n} flannel", base, top=dict(c=base, fabric="cotton", neck="collar", front="open", under=C(60, 60, 58) if i % 2 else C(176, 170, 156), pockets=("chest2",), cuffs="rolled", sleeves="rolled", hem="untucked", seed=200 + i, pattern=pattern))
    tees = [("Bone", C(180, 172, 154), ("print", "tags")), ("Black", C(36, 36, 38), ("skull",)), ("Grey", C(122, 122, 120), ("holes",)), ("Olive", C(80, 86, 60), ("tags",)), ("Red", C(140, 56, 50), ("print", "holes")), ("White", C(206, 202, 192), ("holes",))]
    for i, (n, c, ex) in enumerate(tees):
        add("shirt", f"Tee{n}", f"{n} t-shirt", c, short=True, top=dict(c=c, fabric="cotton", sleeves="short", extras=ex, seed=220 + i))
    for i, (n, c) in enumerate([("White", C(204, 198, 186)), ("Black", C(36, 36, 38)), ("Olive", C(84, 88, 62))]):
        add("shirt", f"Tank{n}", f"{n} tank top", c, short=True, top=dict(c=c, fabric="knit", sleeves="none", neck="scoop", seed=240 + i, extras=("tags",) if i == 2 else ("holes",)))
    for i, (n, c) in enumerate([("Cream", C(196, 186, 162)), ("Grey", C(118, 116, 112)), ("Charcoal", C(58, 58, 60))]):
        add("shirt", f"Thermal{n}", f"{n} thermal", c, top=dict(c=c, fabric="waffle", neck="placket", front="placket", cuffs="rib", hem="tucked", seed=250 + i))
    for i, (n, c) in enumerate([("Oatmeal", C(170, 156, 132)), ("Navy", C(44, 52, 72)), ("Moss", C(82, 92, 62))]):
        add("shirt", f"Sweater{n}", f"{n} sweater", c, top=dict(c=c, fabric="knit", neck="crew", cuffs="rib", hem="rib", extras=("elbow",), seed=260 + i))
    for i, (n, c, a) in enumerate([("Orange", C(176, 92, 40), C(48, 48, 50)), ("Teal", C(44, 110, 112), C(220, 216, 206)), ("Black", C(36, 38, 40), C(150, 40, 36))]):
        add("shirt", f"Windbreaker{n}", f"{n} windbreaker", c, top=dict(c=c, fabric="nylon", neck="standing", front="zip", pockets=("hipzip",), cuffs="band", hem="untucked", extras=("stripes",), accent=a, seed=270 + i))
    for i, (n, c) in enumerate([("Black", C(34, 34, 36)), ("Red", C(140, 40, 38)), ("Olive", C(76, 84, 56))]):
        add("shirt", f"Puffer{n}", f"{n} puffer", c, top=dict(c=c, fabric="nylon", neck="standing", front="zip", quilt="channel", pockets=("hipzip",), cuffs="band", hem="long", seed=280 + i))
    for i, (n, c, under) in enumerate([("Yellow", C(196, 196, 52), C(110, 110, 106)), ("Orange", C(208, 108, 36), C(46, 54, 76))]):
        add("shirt", f"HiVis{n}", f"{n} hi-vis", c, top=dict(c=under, fabric="knit", neck="hood", pockets=("kangaroo",), cuffs="rib", hem="rib", extras=("vest", "hivis"), accent=c, seed=290 + i))
    camos = [("Woodland", [C(96, 98, 70), C(70, 80, 52), C(92, 72, 50), C(36, 36, 30)]), ("Desert", [C(176, 156, 120), C(150, 126, 92), C(196, 180, 146), C(120, 100, 76)]), ("Urban", [C(128, 128, 126), C(90, 90, 92), C(170, 170, 166), C(48, 48, 50)])]
    for i, (n, cols) in enumerate(camos):
        pattern = (lambda cs, s: (lambda f: camo(f, cs, s)))(cols, 300 + i)
        add("shirt", f"BDU{n}", f"{n} BDU", cols[0], top=dict(c=cols[0], fabric="canvas", neck="collar", front="buttons", pockets=("cargo4",), cuffs="band", hem="untucked", extras=("nametape", "shoulder"), seed=300 + i, pattern=pattern))
    for i, (n, c) in enumerate([("Teal", C(62, 128, 128)), ("Navy", C(44, 56, 86)), ("Wine", C(108, 44, 62))]):
        add("shirt", f"Scrubs{n}", f"{n} scrubs", c, short=True, top=dict(c=c, fabric="cotton", sleeves="short", neck="vneck", pockets=("chest1",), hem="untucked", extras=("cross",) if i == 0 else (), seed=310 + i))
    add("shirt", "Police", "Police uniform", C(40, 48, 70), top=dict(c=C(40, 48, 70), fabric="cotton", neck="collar", front="buttons", pockets=("chest2",), cuffs="band", hem="tucked", extras=("badge", "epaulettes"), accent=C(150, 130, 70), seed=320))
    add("shirt", "Security", "Security uniform", C(36, 36, 38), top=dict(c=C(36, 36, 38), fabric="cotton", neck="collar", front="buttons", pockets=("chest2",), cuffs="band", hem="tucked", extras=("badge", "epaulettes"), accent=C(160, 160, 156), seed=321))
    for i, (n, c, a) in enumerate([("Navy", C(40, 50, 84), C(220, 218, 210)), ("Red", C(150, 40, 40), C(230, 228, 220)), ("Green", C(40, 90, 60), C(220, 210, 160))]):
        add("shirt", f"Track{n}", f"{n} track jacket", c, top=dict(c=c, fabric="nylon", neck="standing", front="zip", pockets=("hipzip",), cuffs="rib", hem="rib", extras=("stripes",), accent=a, seed=330 + i))
    for i, (n, c) in enumerate([("Slate", C(74, 86, 98)), ("White", C(200, 196, 186)), ("Green", C(52, 92, 66))]):
        add("shirt", f"Polo{n}", f"{n} polo", c, short=True, top=dict(c=c, fabric="cotton", sleeves="short", neck="collar", front="placket", pockets=("chest1",), cuffs="band", seed=340 + i))
    add("shirt", "LabCoat", "Lab coat", C(214, 212, 204), top=dict(c=C(214, 212, 204), fabric="cotton", neck="lapel", front="open", under=C(92, 104, 120), pockets=("chest1", "hip2"), cuffs="band", hem="long", extras=("badge",), accent=C(70, 110, 140), seed=390, grime=0.3))
    add("shirt", "Hazmat", "Hazmat suit", C(206, 172, 40), top=dict(c=C(206, 172, 40), fabric="nylon", neck="standing", front="zip", cuffs="band", hem="long", extras=("tape",), seed=391, grime=0.3))
    add("shirt", "Robe", "Cult robe", C(96, 30, 32), top=dict(c=C(96, 30, 32), fabric="canvas", neck="vneck", cuffs="rolled", hem="long", extras=("sash", "tatter"), accent=C(40, 32, 30), seed=392, grime=0.4))
    add("shirt", "Rags", "Rags", C(118, 104, 82), top=dict(c=C(118, 104, 82), fabric="canvas", neck="crew", sleeves="rolled", cuffs="hem", hem="untucked", extras=("tatter",), seed=393, grime=0.6))
    add("shirt", "Bunker", "Firefighter coat", C(156, 132, 84), top=dict(c=C(156, 132, 84), fabric="canvas", neck="standing", front="zip", pockets=("hip2",), cuffs="band", hem="long", extras=("reflect",), seed=350))
    for i, (n, c) in enumerate([("Blue", C(56, 74, 108)), ("Grey", C(100, 102, 100)), ("Orange", C(176, 96, 44))]):
        add("shirt", f"Coverall{n}", f"{n} coveralls", c, top=dict(c=c, fabric="canvas", neck="collar", front="zip", pockets=("chest2",), cuffs="band", hem="long", extras=("nametape",) if i < 2 else ("reflect",), seed=360 + i))
    for i, (n, c) in enumerate([("Charcoal", C(60, 60, 62)), ("Camel", C(150, 116, 80))]):
        add("shirt", f"Overcoat{n}", f"{n} overcoat", c, top=dict(c=c, fabric="canvas", neck="lapel", front="buttons", pockets=("hip2",), cuffs="band", hem="long", extras=("drawcord",), seed=370 + i))
    for i, (n, c) in enumerate([("Olive", C(78, 86, 60)), ("Black", C(36, 36, 38))]):
        add("shirt", f"Tactical{n}", f"{n} tactical shirt", c, top=dict(c=c, fabric="canvas", neck="standing", front="zip", pockets=("cargo4",), cuffs="band", hem="tucked", extras=("harness", "shoulder", "patch"), accent=C(120, 110, 80), seed=380 + i))


def pants():
    for i, (n, c) in enumerate([("Drab", C(92, 90, 70)), ("Black", C(38, 38, 40)), ("Khaki", C(140, 124, 94)), ("Grey", C(100, 100, 98))]):
        add("pants", f"Cargo{n}", f"{n} cargo pants", c, bottom=dict(c=c, fabric="canvas", pockets="cargo", knees="pad", belt="web", boots="combat" if i % 2 else "work", extras=("holster",) if i < 2 else (), seed=500 + i))
    for i, (n, c, k) in enumerate([("Faded", C(70, 86, 108), "fade"), ("Dark", C(40, 50, 74), "fade"), ("Black", C(40, 40, 44), "fade"), ("Ripped", C(84, 104, 130), "rip")]):
        add("pants", f"Jeans{n}", f"{n} jeans", c, bottom=dict(c=c, fabric="denim", pockets="jeans", knees=k, belt="leather", boots="work" if i % 2 == 0 else "sneaker", stitch=C(186, 150, 90), seed=520 + i))
    for i, (n, c) in enumerate([("Duck", C(132, 100, 64)), ("Grey", C(96, 96, 94))]):
        add("pants", f"Work{n}", f"{n} work pants", c, bottom=dict(c=c, fabric="canvas", pockets="carpenter", knees="patch", belt="leather", boots="work", seed=540 + i))
    camos = [("Woodland", [C(96, 98, 70), C(70, 80, 52), C(92, 72, 50), C(36, 36, 30)]), ("Desert", [C(176, 156, 120), C(150, 126, 92), C(196, 180, 146), C(120, 100, 76)]), ("Urban", [C(128, 128, 126), C(90, 90, 92), C(170, 170, 166), C(48, 48, 50)])]
    for i, (n, cols) in enumerate(camos):
        pattern = (lambda cs, s: (lambda f: camo(f, cs, s)))(cols, 600 + i)
        add("pants", f"BDUPants{n}", f"{n} BDU pants", cols[0], bottom=dict(c=cols[0], fabric="canvas", pockets="cargo", knees="pad", belt="web", boots="combat", seed=560 + i, pattern=pattern))
    for i, (n, c) in enumerate([("Grey", C(122, 122, 120)), ("Black", C(38, 38, 40)), ("Navy", C(44, 52, 76))]):
        add("pants", f"Joggers{n}", f"{n} joggers", c, bottom=dict(c=c, fabric="fleece", pockets="slash", belt="drawstring", boots="sneaker", seed=580 + i))
    for i, (n, c) in enumerate([("Khaki", C(140, 124, 94)), ("Olive", C(80, 86, 60)), ("Denim", C(78, 96, 122))]):
        add("pants", f"Shorts{n}", f"{n} shorts", c, bottom=dict(c=c, fabric="denim" if n == "Denim" else "canvas", length="shorts", pockets="cargo" if n != "Denim" else "jeans", belt="web", boots="hiking" if i != 2 else "sneaker", seed=600 + i))
    for i, (n, c) in enumerate([("Teal", C(62, 128, 128)), ("Navy", C(44, 56, 86)), ("Wine", C(108, 44, 62))]):
        add("pants", f"ScrubPants{n}", f"{n} scrub pants", c, bottom=dict(c=c, fabric="cotton", pockets="slash", belt="drawstring", boots="sneaker", seed=620 + i))
    for i, (n, c) in enumerate([("Blue", C(56, 74, 108)), ("Grey", C(100, 102, 100)), ("Orange", C(176, 96, 44))]):
        add("pants", f"CoverallPants{n}", f"{n} coverall pants", c, bottom=dict(c=c, fabric="canvas", pockets="carpenter", knees="patch", belt="none", boots="work" if i < 2 else "rain", extras=("reflect",) if i == 2 else (), seed=640 + i))
    for i, (n, c) in enumerate([("Stone", C(150, 140, 120)), ("Charcoal", C(62, 64, 66))]):
        add("pants", f"Hiking{n}", f"{n} hiking pants", c, bottom=dict(c=c, fabric="nylon", pockets="cargo", belt="web", boots="hiking", extras=("zipoff",), seed=660 + i))
    add("pants", "LeatherPants", "Leather pants", C(30, 30, 32), bottom=dict(c=C(30, 30, 32), fabric="leather", pockets="slash", knees="patch", belt="leather", boots="combat", seed=670))
    for i, (n, c, a) in enumerate([("Navy", C(40, 50, 84), C(220, 218, 210)), ("Red", C(150, 40, 40), C(230, 228, 220)), ("Green", C(40, 90, 60), C(220, 210, 160))]):
        add("pants", f"TrackPants{n}", f"{n} track pants", c, bottom=dict(c=c, fabric="nylon", pockets="slash", belt="elastic", boots="sneaker", extras=("stripes",), accent=a, seed=680 + i))
    add("pants", "BunkerPants", "Firefighter pants", C(156, 132, 84), bottom=dict(c=C(156, 132, 84), fabric="canvas", pockets="cargo", knees="pad", belt="none", boots="rain", extras=("reflect",), seed=690))
    add("pants", "PolicePants", "Police trousers", C(40, 48, 70), bottom=dict(c=C(40, 48, 70), fabric="cotton", pockets="slash", belt="leather", boots="combat", extras=("holster",), seed=700))
    for i, (n, c) in enumerate([("Tan", C(150, 132, 100)), ("Navy", C(46, 54, 74))]):
        add("pants", f"Chinos{n}", f"{n} chinos", c, bottom=dict(c=c, fabric="cotton", pockets="slash", knees="fade", belt="leather", boots="work" if i else "sneaker", seed=710 + i))
    for i, (n, c) in enumerate([("Olive", C(78, 86, 60)), ("Black", C(36, 36, 38))]):
        add("pants", f"TacticalPants{n}", f"{n} tactical pants", c, bottom=dict(c=c, fabric="canvas", pockets="cargo", knees="pad", belt="web", boots="combat", extras=("holster",), seed=720 + i))


def special_pants():
    add("pants", "HazmatPants", "Hazmat pants", C(206, 172, 40), bottom=dict(c=C(206, 172, 40), fabric="nylon", pockets="none", belt="none", boots="rain", extras=("tape",), seed=740))
    add("pants", "RobePants", "Cult robe skirt", C(96, 30, 32), bottom=dict(c=C(96, 30, 32), fabric="canvas", pockets="none", belt="drawstring", boots="work", extras=("tatter",), seed=741, grime=0.5))
    add("pants", "RagsPants", "Torn trousers", C(104, 92, 72), bottom=dict(c=C(104, 92, 72), fabric="canvas", pockets="slash", knees="rip", belt="none", boots="work", extras=("tatter",), seed=742, grime=0.7))


def main():
    only = set(sys.argv[1:])
    shirts()
    pants()
    special_pants()
    os.makedirs(OUT, exist_ok=True)
    for entry in CATALOG:
        if only and entry["id"] not in only:
            continue
        title = ("Shirt_" if entry["kind"] == "shirt" else "Pants_") + entry["id"]
        b = entry["build"]
        if "top" in b:
            top(title, **b["top"])
        else:
            bottom(title, **b["bottom"])
        print(title, flush=True)
    listing = [{k: v for k, v in e.items() if k != "build"} | {"file": ("Shirt_" if e["kind"] == "shirt" else "Pants_") + e["id"] + ".png"} for e in CATALOG]
    with open(os.path.join(HERE, "wardrobe.json"), "w") as fh:
        json.dump(listing, fh, indent=1)
    print(len(CATALOG), "garments")


if __name__ == "__main__":
    main()
