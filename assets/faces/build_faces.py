"""Paints the character faces as layered textures, for Util/Look to stack on the head.

The style is hand-inked line art, the way Deepwoken's faces are drawn: an angular eye
under a heavy, rough upper lid, a flat coloured iris with a hard lid shadow, brows built
from hatched strokes, and a short uneven mouth. No soft shading anywhere.

A face is built from parts the player picks separately, each a layer stacked on the head,
so one painting works for every skin tone, eye and hair colour:
  Eye_<style>_Whites  the eyes' whites                                   (shown as painted)
  Eye_<style>_Iris    irises, the lid's hard shadow and pupils, in grey  (tinted the eye colour)
  Eye_<style>_Lines   lids, lashes and glints                             (shown as painted)
  Brow_<style>        hatched brows in grey                               (tinted the hair colour)
  Nose_<style>        the nose's lines                                     (shown as painted)
  Mouth_<style>       the mouth                                            (shown as painted; a mask hides it)

Original work.

    python build_faces.py [out_dir] [--preview preview.png]
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = 1024
SS = 2  # drawn this many times bigger, then scaled down smooth
S = OUT * SS

INK = (18, 14, 14)


def px(v):
    return v * S


def bezier(p0, p1, p2, p3, n=40):
    points = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        points.append(
            (
                u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1],
            )
        )
    return points


def polyline(points, n=40):
    """Evenly spaced points along straight segments, for a hard-cornered stroke."""
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    total = sum(lengths)
    out = []
    for i in range(n + 1):
        d = total * i / n
        for (a, b), length in zip(zip(points, points[1:]), lengths):
            if d <= length or (a, b) == (points[-2], points[-1]):
                t = min(1, d / length) if length else 0
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                break
            d -= length
    return out


def scaled(points):
    return [(px(x), px(y)) for x, y in points]


def part(points, a, b):
    n = len(points) - 1
    return points[int(a * n) : int(b * n) + 1]


def normals(points):
    out = []
    n = len(points)
    for i in range(n):
        a = points[max(0, i - 1)]
        b = points[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1
        out.append((-dy / length, dx / length))
    return out


def ribbon(points, widths):
    left, right = [], []
    n = len(points)
    for i, ((x, y), (nx, ny)) in enumerate(zip(points, normals(points))):
        w = widths(i / max(1, n - 1)) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left + right[::-1]


def layer():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def mask():
    return Image.new("L", (S, S), 0)


def fill(target, color, alpha_mask):
    solid = Image.new("RGBA", (S, S), color + (255,))
    solid.putalpha(alpha_mask)
    target.alpha_composite(solid)


def shape_mask(points):
    m = mask()
    ImageDraw.Draw(m).polygon(scaled(points), fill=255)
    return m


def taper(a, b, start=0.15, end=0.2):
    """Width from a to b along a stroke, drawn to a point at both ends like a pen stroke."""

    def width(t):
        w = a + (b - a) * t
        return w * min(1, 0.15 + 0.85 * t / start) * min(1, 0.1 + 0.9 * (1 - t) / end)

    return width


class Ink:
    """Rough pen strokes: each line is laid down as a few slightly wandering passes."""

    def __init__(self, seed):
        self.rng = random.Random(seed)

    def wobble(self, points, amount):
        rng = self.rng
        phase, freq = rng.uniform(0, math.tau), rng.uniform(2.5, 5)
        n = len(points)
        out = []
        for i, ((x, y), (nx, ny)) in enumerate(zip(points, normals(points))):
            t = i / max(1, n - 1)
            o = amount * (math.sin(phase + t * freq * math.tau) * 0.6 + rng.uniform(-0.4, 0.4))
            out.append((x + nx * o, y + ny * o))
        return out

    def stroke(self, target, points, widths, color=INK, passes=2, rough=0.0012):
        m = mask()
        draw = ImageDraw.Draw(m)
        for _ in range(passes):
            draw.polygon(scaled(ribbon(self.wobble(points, rough), widths)), fill=255)
        fill(target, color, m)


class Eye:
    """One eye, drawn like a marker sketch: a heavy black lid band over a narrow almond, the
    iris a flat disc pushed up under the lid, a short lash wedge at the outer corner."""

    def __init__(self, spec, side):
        d = self.side = side  # -1: the eye on the image's left, its outer corner to the left
        self.spec = spec
        cx = 0.5 + d * spec["spacing"] / 2
        cy = spec["y"]
        w, h = spec["width"], spec["height"]
        self.centre = (cx, cy)
        tilt = spec.get("tilt", 0.0)  # + lifts the outer corner (sharp), - drops it (sad)
        self.inner = (cx - d * w / 2, cy + h * 0.18)
        self.outer = (cx + d * w / 2, cy + h * 0.05 - tilt)
        lid = spec.get("lid", 0.0)  # how far the lid comes down over the eye
        peak = spec.get("peak", 0.42)  # where along the eye the lid is highest
        top = cy - h * (0.62 - lid)
        self.upper = bezier(
            self.inner,
            (self.inner[0] + d * w * 0.12, top + h * 0.05),
            (cx + d * w * (peak - 0.3), top - h * 0.04),
            self.outer,
            40,
        )
        drop = spec.get("lower", 0.5)  # how round the lower lid is
        self.lower = bezier(
            self.inner,
            (self.inner[0] + d * w * 0.3, cy + h * drop),
            (self.outer[0] - d * w * 0.2, cy + h * (drop - 0.05)),
            self.outer,
            40,
        )
        self.iris_r = h * spec.get("iris", 0.66)
        self.iris_c = (cx + d * spec.get("gaze", 0.0) * w, cy + h * 0.05)

    def opening(self):
        return shape_mask(self.upper + self.lower[::-1])


def draw_whites(eyes):
    img = layer()
    for eye in eyes:
        fill(img, (252, 250, 245), eye.opening())
    return img


def draw_iris(eyes):
    """Flat, cel-shaded: the iris in one tone, a hard darker band where the lid's shadow falls,
    a dark pupil. Grey, so Look can tint it any eye colour."""
    img = layer()
    for eye in eyes:
        cx, cy = eye.iris_c
        r = eye.iris_r
        disc = layer()
        d = ImageDraw.Draw(disc)
        d.ellipse([px(cx - r), px(cy - r), px(cx + r), px(cy + r)], fill=(225, 225, 225, 255))
        band = [(x, y + eye.spec["height"] * 0.22) for x, y in eye.upper]
        shadow = shape_mask(eye.upper + band[::-1])
        fill(disc, (150, 150, 150), ImageChops.multiply(shadow, disc.getchannel("A")))
        if eye.spec.get("slit"):
            pw, ph = r * 0.16, r * 0.75
        else:
            pw = ph = r * eye.spec.get("pupil", 0.3)
        ring = max(1, int(px(r * 0.1)))
        d.ellipse([px(cx - r), px(cy - r), px(cx + r), px(cy + r)], outline=(40, 40, 40, 255), width=ring)
        d.ellipse([px(cx - pw), px(cy - ph), px(cx + pw), px(cy + ph)], fill=(30, 30, 30, 255))
        disc.putalpha(ImageChops.multiply(disc.getchannel("A"), eye.opening()))
        img.alpha_composite(disc)
    return img


def draw_lines(eyes, spec, ink):
    img = layer()
    for eye in eyes:
        d = eye.side
        h = eye.spec["height"]
        weight = eye.spec.get("weight", 0.034)
        # the lid band: the upper lid thickened upward, heaviest toward the outer corner,
        # then run on past it in a flick
        xo, yo = eye.outer
        tail = eye.spec.get("tail", 0.03)
        flick = eye.spec.get("flick", 0.012)
        path = eye.upper + bezier(eye.outer, (xo + d * tail * 0.4, yo - flick * 0.2), (xo + d * tail * 0.8, yo - flick * 0.6), (xo + d * tail, yo - flick), 10)[1:]
        n = len(path)
        top = []
        for i, ((x, y), (nx, ny)) in enumerate(zip(path, normals(path))):
            t = i / (n - 1)
            # always away from the eye, so the band grows outward even where the lid is steep
            ccx, ccy = eye.centre
            sign = 1 if nx * (x - ccx) + ny * (y - ccy - h * 3) > 0 else -1
            w = weight * (0.35 + 0.65 * min(1, t * 1.6)) * (1 if t < 0.85 else max(0.15, (1 - t) / 0.15))
            top.append((x + nx * w * sign, y + ny * w * sign))
        band = mask()
        ImageDraw.Draw(band).polygon(scaled(path + top[::-1]), fill=255)
        fill(img, INK, band)
        # a lash wedge under the outer corner, thinning back along the lower lid
        # the whole lower lid outlined, thin at the inner corner, thickening to meet the lid band
        lower = part(eye.lower, 0.06, 1.0)
        ink.stroke(img, lower, taper(0.004, eye.spec.get("lash", 0.016), 0.3, 0.02), passes=1, rough=0.0)
        # a short hook at the inner corner
        xi, yi = eye.inner
        ink.stroke(img, bezier((xi + d * 0.01, yi - 0.012), (xi + d * 0.002, yi - 0.004), (xi - d * 0.002, yi + 0.002), (xi - d * 0.002, yi + 0.01), 10), taper(0.007, 0.003, 0.3, 0.5), rough=0.0)
        if eye.spec.get("crease"):
            # the eyelid's crease: a soft brown line following the lid, a little above it
            fold = [(x, y - h * 0.42 - weight) for x, y in part(eye.upper, 0.2, 0.9)]
            crease = layer()
            ink.stroke(crease, fold, taper(0.004, 0.007, 0.3, 0.3), color=(70, 44, 36), passes=1, rough=0.0)
            crease.putalpha(crease.getchannel("A").point(lambda v: v * 55 // 100))
            img.alpha_composite(crease)
        if spec.get("bags"):
            bag = [(x, y + h * 0.45) for x, y in part(eye.lower, 0.25, 0.8)]
            ink.stroke(img, bag, taper(0.004, 0.004, 0.3, 0.3), passes=1, rough=0.0)
        # one hard glint
        cx, cy = eye.iris_c
        r = eye.iris_r
        glint = mask()
        g = (cx - d * r * 0.3, cy - r * 0.05)
        gr = r * 0.16
        ImageDraw.Draw(glint).ellipse([px(g[0] - gr), px(g[1] - gr), px(g[0] + gr), px(g[1] + gr)], fill=255)
        fill(img, (252, 250, 245), ImageChops.multiply(glint, eye.opening()))
    return img


def draw_mouth(spec, ink):
    img = layer()
    y = spec.get("mouthY", 0.69)
    w = spec.get("mouthWidth", 0.12)
    x0, x1 = 0.5 - w / 2, 0.5 + w / 2
    kind = spec["mouth"]
    if kind == "Grin":
        top = bezier((x0, y - 0.006), (0.47, y - 0.012), (0.53, y - 0.012), (x1, y - 0.006), 30)
        bottom = bezier((x1, y - 0.006), (0.55, y + 0.034), (0.45, y + 0.034), (x0, y - 0.006), 30)
        fill(img, (60, 22, 20), shape_mask(top + bottom))
        teeth = shape_mask(top + [(x1 - 0.012, y + 0.006), (x0 + 0.012, y + 0.006)])
        fill(img, (232, 226, 212), ImageChops.multiply(teeth, shape_mask(top + bottom)))
        ink.stroke(img, top, taper(0.005, 0.006, 0.1, 0.1), passes=2)
        ink.stroke(img, bottom, taper(0.004, 0.004, 0.2, 0.2), passes=1)
        return img
    corners = {"Flat": 0.002, "Frown": 0.012, "Smile": -0.012, "Smirk": 0.0}[kind]
    if kind == "Smirk":
        line = polyline([(x0, y + 0.003), (0.5, y + 0.004), (x1, y - 0.008), (x1 + 0.012, y - 0.016)])
    else:
        # a pen line with a slight dip, like the reference's uneven mouths
        line = polyline([(x0, y + corners), (0.46, y - corners * 0.3), (0.5, y + 0.002), (0.55, y - corners * 0.2), (x1, y + corners)])
    ink.stroke(img, line, taper(0.008, 0.009, 0.14, 0.14), passes=2, rough=0.0018)
    if spec.get("lip", True):
        lip = polyline([(0.49, y + 0.026), (0.51, y + 0.026)], 8)
        ink.stroke(img, lip, taper(0.003, 0.003, 0.4, 0.4), passes=1)
    return img


def draw_brows(spec, ink):
    """Marker brows: one solid stroke each, blunt at the nose, swelling, then thinning to a
    point at the temple with a small hook. Grey, tinted the hair colour."""
    img = layer()
    grey = (100, 100, 100)
    for side in (-1, 1):
        b = dict(spec["brow"])
        d = side
        xi, xo = 0.5 + d * b["inner"], 0.5 + d * b["outer"]
        yi, yo = b["y"] + b["slope"], b["y"] - b["slope"] + b.get("drop", 0.0)
        arch = b.get("arch", 0.012)
        path = bezier((xi, yi), (xi + d * 0.06, yi - arch * 1.2), (xo - d * 0.07, yo - arch * 1.6), (xo, yo), 40)
        thick = b.get("thick", 0.032)
        ink.stroke(img, path, taper(thick * 0.95, thick * 0.3, 0.12, 0.5), color=grey, passes=1, rough=0.0)
        if b.get("hook", True):
            # the tail turns down at the temple
            hx, hy = path[-3]
            ink.stroke(img, bezier((hx - d * 0.012, hy), (hx + d * 0.004, hy - 0.002), (hx + d * 0.012, hy + 0.004), (hx + d * 0.012, hy + 0.014), 12), taper(thick * 0.3, thick * 0.08, 0.3, 0.6), color=grey, passes=1, rough=0.0)
        if b.get("knit"):
            # the inner end pinched down into a frown
            ink.stroke(img, bezier((xi + d * 0.012, yi - thick * 0.3), (xi, yi), (xi - d * 0.004, yi + 0.01), (xi - d * 0.002, yi + 0.022), 12), taper(thick * 0.8, thick * 0.25, 0.2, 0.5), color=grey, passes=1, rough=0.0)
    return img


def draw_nose(kind, ink):
    img = layer()
    y = NOSE_Y
    if kind == "Line":
        ink.stroke(img, bezier((0.525, y - 0.07), (0.54, y - 0.03), (0.548, y), (0.53, y + 0.018), 16), taper(0.006, 0.008, 0.2, 0.3), passes=2)
    elif kind == "Hook":
        ink.stroke(img, polyline([(0.515, y - 0.09), (0.535, y - 0.02), (0.552, y + 0.008), (0.52, y + 0.02)], 20), taper(0.006, 0.009, 0.15, 0.25), passes=2)
        ink.stroke(img, bezier((0.47, y + 0.012), (0.475, y + 0.022), (0.49, y + 0.024), (0.5, y + 0.02), 10), taper(0.005, 0.004, 0.3, 0.3))
    elif kind == "Button":
        for side in (-1, 1):
            ink.stroke(img, bezier((0.5 + side * 0.012, y + 0.012), (0.5 + side * 0.022, y + 0.02), (0.5 + side * 0.034, y + 0.018), (0.5 + side * 0.038, y + 0.008), 10), taper(0.006, 0.005, 0.3, 0.3))
    elif kind == "Broad":
        ink.stroke(img, bezier((0.53, y - 0.08), (0.545, y - 0.04), (0.55, y - 0.01), (0.555, y + 0.004), 16), taper(0.004, 0.006, 0.3, 0.3))
        for side in (-1, 1):
            ink.stroke(img, bezier((0.5 + side * 0.015, y + 0.02), (0.5 + side * 0.03, y + 0.03), (0.5 + side * 0.05, y + 0.024), (0.5 + side * 0.056, y + 0.006), 12), taper(0.007, 0.005, 0.3, 0.3), passes=2)
    return img


def draw_mouth_part(kind, ink):
    """Clean single pen lines, wide and simple; the grins show a flat band of teeth."""
    img = layer()
    y, w = MOUTH_Y, MOUTH_W
    x0, x1 = 0.5 - w / 2, 0.5 + w / 2
    pen = taper(0.009, 0.009, 0.12, 0.12)
    clean = dict(passes=1, rough=0.0)
    if kind in ("Grin", "Open", "Grim"):
        depth = {"Grin": 0.055, "Open": 0.07, "Grim": 0.04}[kind]
        wide = {"Grin": 1.0, "Open": 0.55, "Grim": 0.85}[kind]
        a0, a1 = 0.5 - w / 2 * wide, 0.5 + w / 2 * wide
        rise = -0.022 if kind == "Grin" else 0.0
        top = bezier((a0, y + rise), (0.44, y + 0.004), (0.56, y + 0.004), (a1, y + rise), 40)
        bottom = bezier((a1, y + rise), (0.56, y + depth), (0.44, y + depth), (a0, y + rise), 40)
        inside = shape_mask(top + bottom)
        fill(img, (60, 18, 18), inside)
        if kind != "Open":
            teeth = shape_mask(top + [(a1, y + depth * 0.62), (a0, y + depth * 0.62)])
            fill(img, (246, 244, 238), ImageChops.multiply(teeth, inside))
            if kind == "Grim":
                for k in range(1, 6):
                    x = a0 + (a1 - a0) * k / 6
                    ink.stroke(img, [(x, y + 0.004), (x, y + depth * 0.62)], lambda t: 0.004, **clean)
        ink.stroke(img, top, pen, **clean)
        ink.stroke(img, bottom, taper(0.005, 0.006, 0.2, 0.2), **clean)
        for side in (-1, 1):
            # small ticks at the corners
            cx_ = a0 if side < 0 else a1
            ink.stroke(img, [(cx_ + side * 0.002, y + rise), (cx_ + side * 0.012, y + rise - 0.01)], taper(0.009, 0.004, 0.2, 0.5), **clean)
        return img
    corner = {"Flat": 0.0, "Frown": 0.008, "Smile": -0.012, "Smirk": 0.0, "Scowl": 0.014}[kind]
    if kind == "Smirk":
        line = bezier((x0 + 0.03, y + 0.004), (0.48, y + 0.008), (0.58, y + 0.004), (x1, y - 0.018), 40)
    else:
        line = bezier((x0 + 0.02, y + corner), (0.44, y - corner * 0.4), (0.56, y - corner * 0.4), (x1 - 0.02, y + corner), 40)
    ink.stroke(img, line, pen, **clean)
    # the shadow of the lower lip, a short faint line under the middle
    lip = layer()
    ink.stroke(lip, bezier((0.485, y + 0.026), (0.495, y + 0.03), (0.505, y + 0.03), (0.515, y + 0.026), 12), taper(0.006, 0.006, 0.3, 0.3), **clean)
    lip.putalpha(lip.getchannel("A").point(lambda v: v * 45 // 100))
    img.alpha_composite(lip)
    if kind == "Scowl":
        ink.stroke(img, bezier((0.46, y + 0.038), (0.48, y + 0.034), (0.52, y + 0.034), (0.54, y + 0.038), 12), taper(0.006, 0.006, 0.3, 0.3), **clean)
    return img


# Proportions after the reference: big almond eyes under heavy lids, thick brows close
# above them, a wide mouth. Kept where they were so beards, scars and glasses still line up.
EYE_Y, EYE_SPACING, EYE_W, EYE_H = 0.445, 0.33, 0.17, 0.088
BROW_Y = 0.362
NOSE_Y = 0.6
MOUTH_Y, MOUTH_W = 0.745, 0.13

EYES = {
    # after Deepwoken's faces: small realistic eyes, a fine dark upper lid, a crease above
    "Steady": dict(),
    "Sharp": dict(tilt=0.012, peak=0.62, lid=0.1, height=0.078, weight=0.02, tail=0.016),
    "Narrow": dict(lid=0.26, height=0.08, weight=0.02),
    "Round": dict(height=0.1, lid=0.0, iris=0.56, peak=0.45, lower=0.6, weight=0.015),
    "Tired": dict(tilt=-0.01, lid=0.3, peak=0.32, weight=0.018, bags=True),
    "Hooded": dict(lid=0.22, weight=0.022),
    "Wide": dict(height=0.1, lid=0.0, iris=0.55, lower=0.62, weight=0.015, width=0.18),
    "Slit": dict(tilt=0.014, lid=0.12, peak=0.66, gaze=0.05, slit=True, tail=0.016, height=0.078),
    "Fierce": dict(tilt=0.022, lid=0.14, peak=0.7, weight=0.024, height=0.078, tail=0.02, flick=0.008),
}

BROWS = {
    "Straight": dict(slope=0.002, arch=0.006, hook=False),
    "Stern": dict(slope=0.024, arch=0.004, thick=0.03, knit=True, hook=False),
    "Arched": dict(slope=-0.004, arch=0.026, thick=0.024, hook=False),
    "Worried": dict(slope=-0.022, arch=0.008, thick=0.024, hook=False),
    "Thick": dict(slope=0.01, arch=0.012, thick=0.038, hook=False),
    "Thin": dict(slope=0.004, arch=0.012, thick=0.016, hook=False),
    "Furrowed": dict(slope=0.026, thick=0.03, knit=True, furrow=True, hook=False),
}
NOSES = ("Line", "Hook", "Button", "Broad")
MOUTHS = ("Flat", "Frown", "Smile", "Smirk", "Grin", "Scowl", "Open", "Grim")


def eye_spec(spec):
    out = dict(y=EYE_Y, spacing=EYE_SPACING, width=EYE_W, height=EYE_H, tail=0.01, flick=0.003, lid=0.24, weight=0.019, iris=0.62, pupil=0.4, lash=0.007, crease=True)
    out.update(spec)
    return out


def draw_brow_part(spec, ink):
    b = dict(inner=0.06, outer=0.26, y=BROW_Y, thick=0.032)
    b.update(spec)
    img = draw_brows({"brow": b}, ink)
    if b.get("furrow"):
        grey = (112, 112, 112)
        for side in (-1, 1):
            ink.stroke(img, bezier((0.5 + side * 0.03, BROW_Y - 0.01), (0.5 + side * 0.034, BROW_Y + 0.01), (0.5 + side * 0.03, BROW_Y + 0.03), (0.5 + side * 0.026, BROW_Y + 0.045), 10), taper(0.006, 0.004, 0.3, 0.3), color=grey)
    if b.get("gap"):
        # a scar cut through the right brow
        cut = shape_mask([(0.68, BROW_Y - 0.06), (0.705, BROW_Y - 0.06), (0.69, BROW_Y + 0.06), (0.665, BROW_Y + 0.06)])
        a = img.getchannel("A")
        img.putalpha(ImageChops.subtract(a, cut))
    return img


SCAR_INK = (78, 26, 24)
SCAR_TISSUE = (214, 150, 138)
METAL = (196, 196, 190)


def paint(img, color, m, opacity):
    fill(img, color, m.point(lambda v: int(v * opacity)))


def blotch(img, ink, cx, cy, rx, ry, color, opacity, count=40, spread=1.0):
    m = mask()
    d = ImageDraw.Draw(m)
    for _ in range(count):
        x = cx + ink.rng.uniform(-rx, rx) * spread
        y = cy + ink.rng.uniform(-ry, ry) * spread
        r = ink.rng.uniform(0.01, 0.03)
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1:
            d.ellipse([px(x - r), px(y - r), px(x + r), px(y + r)], fill=255)
    paint(img, color, m.filter(ImageFilter.GaussianBlur(px(0.012))), opacity)


def draw_marks(kind, ink):
    img = layer()
    if kind in ("Bags", "Weathered"):
        for side in (-1, 1):
            cx = 0.5 + side * EYE_SPACING / 2
            arc = bezier((cx - side * 0.07, EYE_Y + 0.07), (cx - side * 0.02, EYE_Y + 0.1), (cx + side * 0.05, EYE_Y + 0.095), (cx + side * 0.09, EYE_Y + 0.07), 16)
            ink.stroke(img, arc, taper(0.004, 0.005, 0.3, 0.3), color=(70, 40, 34), passes=1)
            sh = mask()
            ImageDraw.Draw(sh).polygon(scaled(ribbon(arc, lambda t: 0.04)), fill=255)
            paint(img, (90, 50, 50), sh.filter(ImageFilter.GaussianBlur(px(0.012))), 0.22)
    if kind in ("Wrinkles", "Weathered"):
        for y in (0.2, 0.235):
            ink.stroke(img, bezier((0.36, y + 0.01), (0.44, y - 0.004), (0.56, y - 0.004), (0.64, y + 0.01), 20), taper(0.003, 0.004, 0.3, 0.3), color=(80, 46, 38), passes=1)
        for side in (-1, 1):
            ox = 0.5 + side * (EYE_SPACING / 2 + EYE_W / 2 + 0.02)
            for k in range(3):
                ink.stroke(img, [(ox, EYE_Y - 0.02 + k * 0.02), (ox + side * 0.035, EYE_Y - 0.035 + k * 0.03)], taper(0.003, 0.002, 0.3, 0.4), color=(80, 46, 38), passes=1)
            ink.stroke(img, bezier((0.5 + side * 0.08, 0.6), (0.5 + side * 0.11, 0.66), (0.5 + side * 0.13, 0.72), (0.5 + side * 0.13, 0.76), 16), taper(0.003, 0.004, 0.3, 0.3), color=(80, 46, 38), passes=1)
    if kind == "Freckles":
        m = mask()
        d = ImageDraw.Draw(m)
        for _ in range(90):
            side = ink.rng.choice((-1, 1))
            x = 0.5 + side * ink.rng.uniform(0.02, 0.24)
            y = ink.rng.uniform(0.5, 0.64) - (0.04 if abs(x - 0.5) < 0.06 else 0)
            r = ink.rng.uniform(0.003, 0.006)
            d.ellipse([px(x - r), px(y - r), px(x + r), px(y + r)], fill=255)
        paint(img, (120, 70, 44), m, 0.7)
    if kind in ("Grime", "Weathered"):
        amount = 1.0 if kind == "Grime" else 0.6
        for cx, cy, rx, ry in ((0.3, 0.2, 0.12, 0.06), (0.72, 0.62, 0.1, 0.08), (0.45, 0.88, 0.14, 0.06), (0.2, 0.56, 0.06, 0.1)):
            blotch(img, ink, cx, cy, rx, ry, (70, 54, 40), 0.35 * amount, 30)
        m = mask()
        d = ImageDraw.Draw(m)
        for _ in range(int(160 * amount)):
            x, y, r = ink.rng.uniform(0.1, 0.9), ink.rng.uniform(0.1, 0.95), ink.rng.uniform(0.002, 0.004)
            d.ellipse([px(x - r), px(y - r), px(x + r), px(y + r)], fill=255)
        paint(img, (60, 46, 36), m, 0.5)
    if kind == "Bruise":
        cx = 0.5 + EYE_SPACING / 2
        blotch(img, ink, cx, EYE_Y + 0.02, 0.12, 0.1, (90, 50, 110), 0.4, 50)
        blotch(img, ink, cx + 0.03, EYE_Y + 0.08, 0.1, 0.06, (150, 140, 60), 0.25, 30)
    return img


def stud(img, x, y, r=0.012):
    m = mask()
    ImageDraw.Draw(m).ellipse([px(x - r), px(y - r), px(x + r), px(y + r)], fill=255)
    paint(img, (40, 40, 40), m.filter(ImageFilter.MaxFilter(5)), 1.0)
    paint(img, METAL, m, 1.0)
    g = mask()
    ImageDraw.Draw(g).ellipse([px(x - r * 0.55), px(y - r * 0.55), px(x - r * 0.05), px(y - r * 0.05)], fill=255)
    paint(img, (255, 255, 255), g, 0.9)


def ring(img, ink, cx, cy, r, a0, a1, width=0.007):
    pts = [(cx + math.cos(a) * r, cy + math.sin(a) * r) for a in [a0 + (a1 - a0) * k / 20 for k in range(21)]]
    ink.stroke(img, pts, lambda t: width + 0.004, color=(40, 40, 40), passes=1, rough=0.0)
    ink.stroke(img, pts, lambda t: width, color=METAL, passes=1, rough=0.0)


def draw_piercing(kind, ink):
    img = layer()
    if kind == "NoseStud":
        stud(img, 0.535, NOSE_Y + 0.012, 0.011)
    elif kind == "Septum":
        ring(img, ink, 0.5, NOSE_Y + 0.03, 0.018, 0.1, math.pi - 0.1)
    elif kind == "BrowBar":
        x = 0.5 + 0.255
        stud(img, x, BROW_Y - 0.03, 0.01)
        stud(img, x + 0.008, BROW_Y + 0.04, 0.01)
    elif kind == "BrowRings":
        for k in range(2):
            ring(img, ink, 0.5 + 0.24 + k * 0.03, BROW_Y + 0.005, 0.016, -0.6, math.pi * 1.1)
    elif kind == "LipRing":
        ring(img, ink, 0.5 + 0.07, MOUTH_Y + 0.035, 0.018, -math.pi * 0.2, math.pi * 1.0)
    elif kind == "Snakebites":
        for side in (-1, 1):
            stud(img, 0.5 + side * 0.06, MOUTH_Y + 0.045, 0.009)
    elif kind == "CheekStud":
        stud(img, 0.5 - 0.09, MOUTH_Y - 0.05, 0.009)
    return img


# No scars or wounds: Roblox moderated a painted stitched wound as gore, so injuries stay off faces.
MARKS = ("Bags", "Wrinkles", "Freckles", "Grime", "Weathered", "Bruise")
PIERCINGS = ("NoseStud", "Septum", "BrowBar", "BrowRings", "LipRing", "Snakebites", "CheekStud")


HAIR_GREY = (128, 128, 128)
JAW = [(0.13, 0.5), (0.15, 0.7), (0.22, 0.86), (0.36, 0.96), (0.5, 0.99), (0.64, 0.96), (0.78, 0.86), (0.85, 0.7), (0.87, 0.5)]


def hatch(img, region, ink, density, length, rough=0.004, slant=0.0, color=HAIR_GREY, weight=0.006):
    """Short downward pen strokes scattered through a region: hair, not a flat patch. Every
    stroke goes into one mask, laid down once."""
    rng = ink.rng
    xs = [x for x, _ in region]
    ys = [y for _, y in region]
    count = int(density * (max(xs) - min(xs)) * (max(ys) - min(ys)) * 1000)
    strokes = mask()
    draw = ImageDraw.Draw(strokes)
    for _ in range(count):
        x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
        side = 1 if x > 0.5 else -1
        dx = (slant + side * 0.15) * length
        pts = [(x, y), (x + dx * 0.5, y + length * 0.5), (x + dx, y + length)]
        draw.polygon(scaled(ribbon(ink.wobble(pts, rough), taper(weight, weight * 0.4, 0.1, 0.5))), fill=255)
    fill(img, color, ImageChops.multiply(strokes, shape_mask(region)))


def soft_fill(img, region, ink):
    """Hair's body: a light, broken fill pulled in from the outline, the hatching carries
    the edge."""
    m = shape_mask(region)
    inner = m.filter(ImageFilter.MinFilter(int(px(0.012)) * 2 + 1)).filter(ImageFilter.GaussianBlur(px(0.008)))
    inner = inner.point(lambda v: int(v * 0.6))
    fill(img, (150, 150, 150), inner)


def moustache(img, ink, droop=0.03, width=0.3):
    y = MOUTH_Y - 0.035
    x0, x1 = 0.5 - width / 2, 0.5 + width / 2
    shape = [(x0 - 0.01, y + droop), (0.42, y - 0.03), (0.5, y - 0.022), (0.58, y - 0.03), (x1 + 0.01, y + droop), (0.57, y + 0.004), (0.5, y + 0.006), (0.43, y + 0.004)]
    soft_fill(img, shape, ink)
    hatch(img, shape, ink, 9.0, 0.025, slant=0.0, color=(90, 90, 90), weight=0.007)


def draw_facial(kind, ink):
    img = layer()
    mouth_hole = [(0.37, 0.72), (0.5, 0.705), (0.63, 0.72), (0.62, 0.79), (0.5, 0.8), (0.38, 0.79)]
    if kind == "Stubble":
        dots = mask()
        d = ImageDraw.Draw(dots)
        region = shape_mask(JAW[::1] + [(0.8, 0.55), (0.62, 0.62), (0.38, 0.62), (0.2, 0.55)])
        for _ in range(2600):
            x, y = ink.rng.uniform(0.12, 0.88), ink.rng.uniform(0.5, 0.99)
            r = ink.rng.uniform(0.0016, 0.0028)
            d.ellipse([px(x - r), px(y - r), px(x + r), px(y + r)], fill=255)
        dots = ImageChops.multiply(dots, region)
        dots = ImageChops.subtract(dots, shape_mask(mouth_hole))
        fill(img, (96, 96, 96), dots)
        return img
    if kind in ("Beard", "Scruff"):
        beard = JAW + [(0.8, 0.56), (0.66, 0.66), (0.5, 0.68), (0.34, 0.66), (0.2, 0.56)]
        m = ImageChops.subtract(shape_mask(beard), shape_mask(mouth_hole))
        if kind == "Beard":
            soft_fill(img, beard, ink)
        hatch(img, beard, ink, 11.0 if kind == "Beard" else 3.2, 0.04, color=(96, 96, 96), weight=0.007)
        img.putalpha(ImageChops.subtract(img.getchannel("A"), shape_mask(mouth_hole)))
        moustache(img, ink)
        return img
    if kind == "Goatee":
        chin = [(0.42, 0.79), (0.5, 0.8), (0.58, 0.79), (0.6, 0.86), (0.56, 0.95), (0.5, 0.97), (0.44, 0.95), (0.4, 0.86)]
        soft_fill(img, chin, ink)
        hatch(img, chin, ink, 12.0, 0.035, color=(96, 96, 96), weight=0.007)
        moustache(img, ink, 0.05, 0.24)
        return img
    if kind == "Moustache":
        moustache(img, ink, 0.04, 0.3)
        return img
    if kind == "Chinstrap":
        band_pts = []
        outer = [(0.13, 0.48), (0.15, 0.7), (0.22, 0.86), (0.36, 0.96), (0.5, 0.99), (0.64, 0.96), (0.78, 0.86), (0.85, 0.7), (0.87, 0.48)]
        inner = [(0.83, 0.48), (0.81, 0.68), (0.74, 0.82), (0.62, 0.9), (0.5, 0.92), (0.38, 0.9), (0.26, 0.82), (0.19, 0.68), (0.17, 0.48)]
        band_pts = outer + inner
        soft_fill(img, band_pts, ink)
        hatch(img, band_pts, ink, 12.0, 0.03, color=(96, 96, 96), weight=0.007)
        return img
    if kind == "Mutton":
        for side in (-1, 1):
            chop = [(0.5 + side * 0.37, 0.46), (0.5 + side * 0.36, 0.7), (0.5 + side * 0.28, 0.82), (0.5 + side * 0.14, 0.78), (0.5 + side * 0.18, 0.72), (0.5 + side * 0.28, 0.66), (0.5 + side * 0.31, 0.46)]
            soft_fill(img, chop, ink)
            hatch(img, chop, ink, 12.0, 0.035, color=(96, 96, 96), weight=0.007)
        moustache(img, ink, 0.05, 0.3)
        return img
    return img


FACIAL = ("Stubble", "Scruff", "Beard", "Goatee", "Moustache", "Chinstrap", "Mutton")


def tinted(img, color):
    r, g, b, a = img.split()
    r = r.point(lambda v: v * color[0] // 255)
    g = g.point(lambda v: v * color[1] // 255)
    b = b.point(lambda v: v * color[2] // 255)
    return Image.merge("RGBA", (r, g, b, a))


def small(img):
    return img.resize((OUT, OUT), Image.LANCZOS)


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        i = args.index("--preview")
        preview = args[i + 1]
        del args[i : i + 2]
    out = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts")
    os.makedirs(out, exist_ok=True)
    made = {}
    for name, spec in EYES.items():
        s = eye_spec(spec)
        eyes = [Eye(s, side) for side in (-1, 1)]
        ink = Ink(sum(map(ord, name)))
        for layer_name, img in (("Whites", draw_whites(eyes)), ("Iris", draw_iris(eyes)), ("Lines", draw_lines(eyes, {"bags": s.get("bags")}, ink))):
            made[f"Eye_{name}_{layer_name}"] = small(img)
    for name, spec in BROWS.items():
        made[f"Brow_{name}"] = small(draw_brow_part(spec, Ink(sum(map(ord, name)) + 7)))
    for name in NOSES:
        made[f"Nose_{name}"] = small(draw_nose(name, Ink(sum(map(ord, name)) + 11)))
    for name in MOUTHS:
        made[f"Mouth_{name}"] = small(draw_mouth_part(name, Ink(sum(map(ord, name)) + 13)))
    for name in FACIAL:
        made[f"Facial_{name}"] = small(draw_facial(name, Ink(sum(map(ord, name)) + 17)))
    for name in MARKS:
        made[f"Mark_{name}"] = small(draw_marks(name, Ink(sum(map(ord, name)) + 23)))
    for name in PIERCINGS:
        made[f"Pierce_{name}"] = small(draw_piercing(name, Ink(sum(map(ord, name)) + 29)))
    for key, img in made.items():
        img.save(os.path.join(out, key + ".png"))
    print(len(made), "layers")
    if preview:
        # every eye with a matching brow, nose and mouth, on three skin tones
        skins = [(234, 196, 160), (198, 150, 110), (120, 84, 60)]
        eye_colors = [(70, 110, 160), (92, 62, 40), (150, 40, 40)]
        hair = [(24, 20, 18), (96, 66, 40), (196, 168, 120)]
        brows, noses, mouths = list(BROWS), ("None",), MOUTHS
        tiles = []
        for i, name in enumerate(EYES):
            k = i % 3
            tile = Image.new("RGBA", (OUT, OUT), skins[k] + (255,))
            tile.alpha_composite(made[f"Eye_{name}_Whites"])
            tile.alpha_composite(tinted(made[f"Eye_{name}_Iris"], eye_colors[k]))
            tile.alpha_composite(made[f"Eye_{name}_Lines"])
            tile.alpha_composite(tinted(made[f"Brow_{brows[i % len(brows)]}"], hair[k]))
            nose = noses[i % len(noses)]
            if nose != "None":
                tile.alpha_composite(made[f"Nose_{nose}"])
            tile.alpha_composite(made[f"Mouth_{mouths[i % len(mouths)]}"])
            tiles.append(tile)
        sheet = Image.new("RGBA", (OUT * 3, OUT * 3), (40, 40, 40, 255))
        for i, tile in enumerate(tiles):
            sheet.paste(tile, ((i % 3) * OUT, (i // 3) * OUT))
        sheet.resize((OUT * 3 // 2, OUT * 3 // 2), Image.LANCZOS).convert("RGB").save(preview)


if __name__ == "__main__":
    main()
