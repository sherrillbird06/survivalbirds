"""Original AFTERGROWTH clothing, painted into Roblox's classic 585x559 Shirt and Pants templates.

Every garment is drawn here from scratch: nothing is traced or copied from another creator.
Folds are shapes that follow how cloth bunches at a joint, each with a shadow side and a lit
side, not lines over a flat colour. Run it to rewrite the PNGs beside this file.

On our R15 rigs: torso v 0-0.75 is UpperTorso, 0.75-1 LowerTorso (pants show under a shirt
that stops short). Limbs: v 0-0.46 upper, 0.46-0.88 lower, 0.88-1 hand or foot.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.dirname(os.path.abspath(__file__))
SS = 4  # painted this much larger, then scaled down so edges stay clean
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
RIGHT_LIMB = ("RL", "RB", "RR", "RF")
LEFT_LIMB = ("LF", "LL", "LB", "LR")
LIMB = RIGHT_LIMB + LEFT_LIMB
# how much light each side of a body gets, from the front
FACING = {"F": 1.0, "L": 0.86, "R": 0.86, "B": 0.74, "U": 1.06, "D": 0.5}
ELBOW = 0.46


def rgb(r, g, b):
    return np.array([r, g, b], dtype=float) / 255


def shade_of(color, amount=0.62):
    """Cloth shadow: darker and a touch cooler, never plain black."""
    return np.clip(color * amount * np.array([0.96, 0.98, 1.06]), 0, 1)


def light_of(color, amount=0.2):
    return np.clip(color + (np.array([1.0, 0.97, 0.9]) - color) * amount, 0, 1)


def blotches(height, width, cells, rng):
    """Soft noise, 0..1."""
    small = rng.random((max(2, height // cells), max(2, width // cells)))
    image = Image.fromarray((small * 255).astype(np.uint8)).resize((width, height), Image.BICUBIC)
    return np.asarray(image, dtype=float) / 255


def curve(p0, p1, p2, steps=22):
    t = np.linspace(0, 1, steps)[:, None]
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t**2 * np.array(p2)


class Face:
    def __init__(self, name):
        self.name = name
        self.x, self.y, self.w, self.h = FACES[name]
        self.pw, self.ph = self.w * SS, self.h * SS
        self.color = np.zeros((self.ph, self.pw, 3))
        self.alpha = np.zeros((self.ph, self.pw))

    def px(self, u, v):
        return (u * self.pw, v * self.ph)

    def mask(self):
        return Image.new("L", (self.pw, self.ph), 0)

    def lay(self, mask, color, opacity=1.0):
        """Paints `color` through a PIL mask, only where this face already has cloth (unless it's the base)."""
        m = np.asarray(mask, dtype=float)[:, :, None] / 255 * opacity
        self.color = self.color * (1 - m) + np.asarray(color) * m

    def base(self, color, v0=0.0, v1=1.0):
        mask = self.mask()
        ImageDraw.Draw(mask).rectangle(
            [0, int(v0 * self.ph), self.pw, int(v1 * self.ph)], fill=255
        )
        self.lay(mask, color)
        self.alpha = np.maximum(self.alpha, np.asarray(mask, dtype=float) / 255)

    def poly(self, points, color, opacity=1.0):
        mask = self.mask()
        ImageDraw.Draw(mask).polygon([self.px(u, v) for u, v in points], fill=255)
        self.lay(mask, color, opacity)

    def rect(self, u0, v0, u1, v1, color, opacity=1.0):
        self.poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], color, opacity)

    def line(self, points, color, width=0.7, opacity=1.0):
        """`width` is in final template pixels."""
        mask = self.mask()
        ImageDraw.Draw(mask).line(
            [self.px(u, v) for u, v in points], fill=255, width=max(1, round(width * SS)), joint="curve"
        )
        self.lay(mask, color, opacity)

    def stitches(self, a, b, color, gap=2.6, opacity=0.8):
        """A row of stitches along a straight seam."""
        ax, ay = self.px(*a)
        bx, by = self.px(*b)
        length = math.hypot(bx - ax, by - ay)
        count = int(length / (gap * SS))
        mask = self.mask()
        draw = ImageDraw.Draw(mask)
        for index in range(count):
            t0 = (index + 0.2) / count
            t1 = (index + 0.7) / count
            draw.line(
                [(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)],
                fill=255,
                width=max(1, round(0.55 * SS)),
            )
        self.lay(mask, color, opacity)

    def fold(self, start, end, width, bend=0.0, base=None, strength=0.8, lit=True):
        """A crease tapering from `start` to `end`: a shadow wedge, a lit edge beside it, an ink core.
        `width` is the wedge's width at its base, in template pixels."""
        base = self.tone if base is None else base
        sx, sy = self.px(*start)
        ex, ey = self.px(*end)
        dx, dy = ex - sx, ey - sy
        length = math.hypot(dx, dy) or 1
        nx, ny = -dy / length, dx / length
        mid = ((sx + ex) / 2 + nx * bend * length, (sy + ey) / 2 + ny * bend * length)
        line = curve((sx, sy), mid, (ex, ey))
        half = width * SS / 2
        spread = np.sqrt(1 - np.linspace(0, 1, len(line))) * half
        normal = np.array([nx, ny])
        shadow = list(map(tuple, line + normal[None, :] * spread[:, None])) + list(
            map(tuple, (line - normal[None, :] * spread[:, None] * 0.25)[::-1])
        )
        mask = self.mask()
        ImageDraw.Draw(mask).polygon(shadow, fill=255)
        self.lay(mask, shade_of(base, 0.68), strength)
        if lit:
            glow = list(map(tuple, line - normal[None, :] * spread[:, None] * 0.25)) + list(
                map(tuple, (line - normal[None, :] * spread[:, None] * 1.05)[::-1])
            )
            mask = self.mask()
            ImageDraw.Draw(mask).polygon(glow, fill=255)
            self.lay(mask, light_of(base, 0.12), strength * 0.55)
        mask = self.mask()
        ImageDraw.Draw(mask).line(
            list(map(tuple, line[: int(len(line) * 0.78)])), fill=255, width=max(1, round(0.45 * SS))
        )
        self.lay(mask, shade_of(base, 0.42), 0.5)

    def ribs(self, v0, v1, color, spacing=0.09):
        """Knit ribbing: a band of fine vertical ridges with a shadow where it starts."""
        self.rect(0, v0, 1, v1, shade_of(color, 0.86))
        step = spacing * (64 / self.w)
        u = step / 2
        while u < 1:
            self.line([(u, v0), (u, v1)], shade_of(color, 0.55), width=0.6, opacity=0.85)
            self.line([(u + step * 0.35, v0), (u + step * 0.35, v1)], light_of(color, 0.1), width=0.5, opacity=0.6)
            u += step
        self.line([(0, v0), (1, v0)], shade_of(color, 0.42), width=1.0)

    def form(self, top_light=True):
        """Stepped light across the surface, so the limb reads as a solid body under the cloth."""
        side = self.name[-1]
        light = FACING.get(side, 1.0)
        u = np.linspace(-1, 1, self.pw)[None, :]
        v = np.linspace(0, 1, self.ph)[:, None]
        round_off = np.where(np.abs(u) > 0.74, 0.93, 1.0) * np.where(np.abs(u) > 0.92, 0.94, 1.0)
        fall = np.where(v > 0.6, 0.95, 1.0) if top_light else 1.0
        self.color = self.color * (light * round_off * fall)[:, :, None]

    def wear(self, rng, grime=0.2, low=0.0):
        """Fading and dirt: patchy, heavier low down where a body meets the world."""
        patches = blotches(self.ph, self.pw, 22 * SS, rng)
        fine = blotches(self.ph, self.pw, 4 * SS, rng)
        v = np.linspace(0, 1, self.ph)[:, None]
        dirt = np.clip((patches - 0.45) * 1.7, 0, 1) * (0.55 + low * v * 1.6) + (fine - 0.5) * 0.25
        dirt = np.clip(dirt, 0, 1)[:, :, None]
        tint = np.array([0.74, 0.69, 0.6])
        self.color = self.color * (1 - dirt * grime) + self.color * tint * dirt * grime
        washed = np.clip((blotches(self.ph, self.pw, 30 * SS, rng) - 0.58) * 2.4, 0, 1)[:, :, None] * 0.09
        self.color = self.color * (1 - washed) + np.array([0.62, 0.61, 0.58]) * washed


class Garment:
    def __init__(self, seed):
        self.faces = {name: Face(name) for name in FACES}
        self.rng = np.random.default_rng(seed)

    def __getitem__(self, name):
        return self.faces[name]

    def save(self, name):
        canvas = np.zeros((H * SS, W * SS, 4))
        for face in self.faces.values():
            x, y = face.x * SS, face.y * SS
            canvas[y : y + face.ph, x : x + face.pw, :3] = face.color
            canvas[y : y + face.ph, x : x + face.pw, 3] = face.alpha
        image = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8), "RGBA")
        image = image.resize((W, H), Image.LANCZOS)
        # a little weave at final size, so large areas never read as flat plastic
        pixels = np.asarray(image, dtype=float)
        weave = self.rng.normal(0, 2.2, (H, W, 1)) + np.indices((H, W))[0][:, :, None] % 2 * 1.4
        pixels[:, :, :3] = np.clip(pixels[:, :, :3] + weave, 0, 255)
        pixels[:, :, 3] = np.where(pixels[:, :, 3] > 127, 255, 0)
        Image.fromarray(pixels.astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))
        print(name)


def limb_folds(face, rng, base, top=0.02, bottom=0.8, joint=ELBOW, density=1.0):
    """Cloth bunches where a limb bends: wedges fan in from the edges at the joint, drape from the
    shoulder or hip, and stack above the cuff. Different on every side, so nothing repeats."""
    face.tone = base
    for side in (0, 1):
        edge = float(side)
        inward = 1 - 2 * side
        for offset in rng.uniform(-0.1, 0.09, max(1, int(2 * density))):
            v = joint + offset
            reach = rng.uniform(0.4, 0.74)
            face.fold(
                (edge, v),
                (edge + inward * reach, v + rng.uniform(-0.11, 0.1)),
                rng.uniform(6.5, 11.5),
                bend=rng.uniform(-0.16, 0.16),
                base=base,
            )
        if top + 0.14 < joint - 0.14:
            face.fold(
                (edge, top + rng.uniform(0.05, 0.16)),
                (edge + inward * rng.uniform(0.38, 0.66), top + rng.uniform(0.22, 0.34)),
                rng.uniform(5.5, 8.5),
                bend=rng.uniform(-0.12, 0.12),
                base=base,
                strength=0.65,
            )
        if joint + 0.16 < bottom - 0.06:
            v = bottom - rng.uniform(0.05, 0.13)
            face.fold(
                (edge, v),
                (edge + inward * rng.uniform(0.34, 0.62), v - rng.uniform(0.0, 0.09)),
                rng.uniform(4.5, 7.5),
                bend=rng.uniform(-0.14, 0.14),
                base=base,
                strength=0.7,
            )
    # a long pull down the middle of the limb
    face.fold(
        (rng.uniform(0.4, 0.62), joint + 0.03),
        (rng.uniform(0.34, 0.68), min(bottom - 0.03, joint + rng.uniform(0.2, 0.3))),
        rng.uniform(3.5, 6),
        bend=rng.uniform(-0.1, 0.1),
        base=base,
        strength=0.5,
    )


def torso_folds(face, rng, base, front=True):
    """Cloth hangs from the shoulders and gathers above the waist."""
    face.tone = base
    for side in (0, 1):
        edge = float(side)
        inward = 1 - 2 * side
        face.fold(
            (edge, rng.uniform(0.15, 0.22)),
            (edge + inward * rng.uniform(0.28, 0.38), rng.uniform(0.34, 0.44)),
            rng.uniform(9, 13),
            bend=0.12 * inward,
            base=base,
        )
        face.fold(
            (edge, rng.uniform(0.32, 0.42)),
            (edge + inward * rng.uniform(0.2, 0.3), rng.uniform(0.44, 0.54)),
            rng.uniform(6, 9),
            bend=0.1 * inward,
            base=base,
            strength=0.65,
        )
        face.fold(
            (edge, rng.uniform(0.6, 0.68)),
            (edge + inward * rng.uniform(0.28, 0.42), rng.uniform(0.54, 0.62)),
            rng.uniform(8, 12),
            bend=-0.1 * inward,
            base=base,
        )
        face.fold(
            (edge, rng.uniform(0.72, 0.78)),
            (edge + inward * rng.uniform(0.2, 0.3), rng.uniform(0.68, 0.74)),
            rng.uniform(5, 8),
            base=base,
            strength=0.6,
        )
    if not front:
        face.fold((0.48, 0.05), (0.54, 0.4), 6, bend=0.05, base=base, strength=0.45)


def side_folds(face, rng, base):
    face.tone = base
    for v in (0.24, 0.5, 0.7):
        v += rng.uniform(-0.04, 0.04)
        side = rng.integers(0, 2)
        edge = float(side)
        inward = 1 - 2 * side
        face.fold((edge, v), (edge + inward * rng.uniform(0.5, 0.86), v + rng.uniform(-0.08, 0.1)), rng.uniform(6, 10), base=base)
    face.line([(0.5, 0), (0.5, 1)], shade_of(base, 0.42), width=0.7, opacity=0.7)


def caps(garment, names, color):
    for name in names:
        garment[name].base(color)
        garment[name].form()


def hoodie(title, cloth, seed, lining=None, cords=rgb(186, 180, 166)):
    """Pullover hoodie: a real hood lying around the neck, kangaroo pocket, ribbed cuffs and hem."""
    g = Garment(seed)
    rng = g.rng
    lining = shade_of(cloth, 0.46) if lining is None else lining
    hem = 0.84

    front = g["TF"]
    front.base(cloth)
    torso_folds(front, rng, cloth)
    # the kangaroo pocket: its own panel, sagging a little, with slanted openings
    pocket = [(0.2, 0.58), (0.8, 0.58), (0.9, hem), (0.1, hem)]
    front.poly(pocket, shade_of(cloth, 0.92))
    front.poly([(0.2, 0.58), (0.8, 0.58), (0.77, 0.61), (0.23, 0.61)], light_of(cloth, 0.12), 0.7)
    front.poly([(0.2, 0.58), (0.1, hem - 0.1), (0.13, hem - 0.1), (0.25, 0.6)], shade_of(cloth, 0.42))
    front.poly([(0.8, 0.58), (0.9, hem - 0.1), (0.87, hem - 0.1), (0.75, 0.6)], shade_of(cloth, 0.42))
    front.tone = cloth
    front.fold((0.42, hem), (0.32, 0.66), 9, bend=0.1, base=cloth, strength=0.6)
    front.fold((0.62, hem), (0.7, 0.68), 7, bend=-0.1, base=cloth, strength=0.5)
    front.line([(0.2, 0.58), (0.8, 0.58)], shade_of(cloth, 0.4), width=0.8)
    front.stitches((0.24, 0.6), (0.76, 0.6), light_of(cloth, 0.28))
    # the hood gathered around the neck, folding over itself
    front.poly([(0.13, 0), (0.87, 0), (0.75, 0.15), (0.57, 0.3), (0.43, 0.3), (0.25, 0.15)], cloth)
    front.poly([(0.13, 0), (0.25, 0.15), (0.43, 0.3), (0.37, 0.31), (0.19, 0.18), (0.08, 0)], shade_of(cloth, 0.5))
    front.poly([(0.87, 0), (0.75, 0.15), (0.57, 0.3), (0.63, 0.31), (0.81, 0.18), (0.92, 0)], shade_of(cloth, 0.5))
    front.poly([(0.29, 0), (0.71, 0), (0.62, 0.11), (0.5, 0.2), (0.38, 0.11)], lining)
    front.poly([(0.34, 0), (0.66, 0), (0.59, 0.06), (0.5, 0.11), (0.41, 0.06)], shade_of(lining, 0.55))
    front.line([(0.29, 0), (0.38, 0.11), (0.5, 0.2), (0.62, 0.11), (0.71, 0)], light_of(cloth, 0.2), width=1.0, opacity=0.8)
    front.fold((0.18, 0.03), (0.3, 0.17), 5, base=cloth, strength=0.55)
    front.fold((0.82, 0.03), (0.7, 0.17), 5, base=cloth, strength=0.55)
    # drawstrings
    for u, sway, end in ((0.44, -0.03, 0.42), (0.56, 0.02, 0.37)):
        cord = curve((u, 0.2), (u + sway * 2, (0.2 + end) / 2), (u + sway, end), 12)
        front.line(cord + 0.012, shade_of(cloth, 0.4), width=1.3, opacity=0.7)
        front.line(cord, cords, width=1.1)
        front.rect(u + sway - 0.012, end, u + sway + 0.012, end + 0.03, shade_of(cords, 0.55))
    front.ribs(hem, 1.0, cloth)

    back = g["TB"]
    back.base(cloth)
    torso_folds(back, rng, cloth, front=False)
    # the empty hood hanging down the back, a pouch with weight in it
    pouch = [(0.14, 0), (0.86, 0), (0.8, 0.2), (0.62, 0.36), (0.5, 0.39), (0.38, 0.36), (0.2, 0.2)]
    back.poly([(u, v + 0.03) for u, v in pouch], shade_of(cloth, 0.46))
    back.poly(pouch, shade_of(cloth, 0.96))
    back.poly([(0.22, 0.02), (0.78, 0.02), (0.72, 0.1), (0.28, 0.1)], light_of(cloth, 0.13), 0.8)
    back.fold((0.26, 0.09), (0.45, 0.31), 8, bend=-0.14, base=cloth, strength=0.7)
    back.fold((0.74, 0.09), (0.55, 0.31), 8, bend=0.14, base=cloth, strength=0.7)
    back.line([(0.5, 0.0), (0.5, 0.37)], shade_of(cloth, 0.45), width=0.7, opacity=0.8)
    back.ribs(hem, 1.0, cloth)

    for name in ("TR", "TL"):
        side = g[name]
        side.base(cloth)
        side_folds(side, rng, cloth)
        side.ribs(hem, 1.0, cloth)

    cuff_top, cuff_bottom = 0.74, 0.88
    for name in LIMB:
        sleeve = g[name]
        sleeve.base(cloth, 0, cuff_bottom)
        limb_folds(sleeve, rng, cloth, bottom=cuff_top)
        sleeve.ribs(cuff_top, cuff_bottom, cloth)
        sleeve.alpha[int(cuff_bottom * sleeve.ph) :, :] = 0

    # a repair: a darker patch sewn over a worn-through elbow
    outer = g["LL"]
    outer.poly([(0.16, 0.36), (0.82, 0.34), (0.86, 0.56), (0.2, 0.58)], shade_of(cloth, 0.68))
    outer.line([(0.16, 0.36), (0.82, 0.34), (0.86, 0.56), (0.2, 0.58), (0.16, 0.36)], shade_of(cloth, 0.4), width=0.6)
    outer.stitches((0.2, 0.39), (0.79, 0.37), light_of(cloth, 0.42))
    outer.stitches((0.23, 0.55), (0.82, 0.53), light_of(cloth, 0.42))

    caps(g, ("TU", "RU", "LU"), cloth)
    caps(g, ("TD", "RD", "LD"), shade_of(cloth, 0.5))
    for name in ("TF", "TB", "TR", "TL"):
        g[name].form()
        g[name].wear(rng, grime=0.34, low=0.5)
    for name in LIMB:
        g[name].form()
        g[name].wear(rng, grime=0.38, low=0.6)
    g.save(title)


def field_jacket(title, cloth, tee, seed):
    """Open canvas field jacket over a t-shirt: collar, zip, chest and hip pockets, patched elbows."""
    g = Garment(seed)
    rng = g.rng
    front = g["TF"]
    edge = shade_of(cloth, 0.4)
    # the tee underneath
    front.base(tee)
    front.tone = tee
    for u0, u1, v0, v1 in ((0.34, 0.47, 0.34, 0.5), (0.66, 0.54, 0.4, 0.56), (0.35, 0.5, 0.72, 0.66), (0.65, 0.52, 0.8, 0.72)):
        front.fold((u0, v0), (u1, v1), 7, base=tee, strength=0.6)
    front.poly([(0.38, 0), (0.62, 0), (0.58, 0.07), (0.5, 0.1), (0.42, 0.07)], shade_of(tee, 0.42))
    front.line([(0.38, 0), (0.42, 0.07), (0.5, 0.1), (0.58, 0.07), (0.62, 0)], shade_of(tee, 0.55), width=1.2)
    # the two front panels, hanging open and pulled apart at the chest
    left = [(0, 0), (0.3, 0), (0.33, 0.45), (0.28, 1), (0, 1)]
    right = [(1, 0), (0.7, 0), (0.67, 0.45), (0.72, 1), (1, 1)]
    front.poly([(u + 0.022, v) for u, v in left], shade_of(tee, 0.45))
    front.poly([(u - 0.022, v) for u, v in right], shade_of(tee, 0.45))
    front.poly(left, cloth)
    front.poly(right, cloth)
    front.tone = cloth
    for side in (0, 1):
        e = float(side)
        i = 1 - 2 * side
        front.fold((e, 0.18), (e + i * 0.26, 0.36), 9, bend=0.12 * i, base=cloth)
        front.fold((e, 0.47), (e + i * 0.24, 0.55), 8, base=cloth, strength=0.7)
        front.fold((e + i * 0.26, 0.86), (e + i * 0.05, 0.7), 8, bend=-0.1 * i, base=cloth, strength=0.7)
    # zip tape and teeth down both edges
    for a, b in (((0.3, 0.1), (0.3, 1)), ((0.7, 0.1), (0.7, 1))):
        front.line([a, b], edge, width=1.0)
    front.stitches((0.285, 0.12), (0.272, 1), shade_of(rgb(150, 146, 136), 0.9), gap=2.0, opacity=0.9)
    front.stitches((0.715, 0.12), (0.728, 1), shade_of(rgb(150, 146, 136), 0.9), gap=2.0, opacity=0.9)
    # chest and hip pockets, with flaps that throw a shadow
    for u0, u1 in ((0.05, 0.25), (0.75, 0.95)):
        front.rect(u0, 0.24, u1, 0.44, shade_of(cloth, 0.88))
        front.line([(u0, 0.24), (u0, 0.44), (u1, 0.44), (u1, 0.24)], edge, width=0.7)
        front.rect(u0 - 0.012, 0.21, u1 + 0.012, 0.29, light_of(cloth, 0.06))
        front.rect(u0 - 0.012, 0.29, u1 + 0.012, 0.305, shade_of(cloth, 0.42))
        front.stitches((u0 + 0.004, 0.275), (u1 - 0.004, 0.275), light_of(cloth, 0.34))
        front.rect((u0 + u1) / 2 - 0.016, 0.26, (u0 + u1) / 2 + 0.016, 0.29, rgb(112, 108, 96))
    for u0, u1, slope in ((0.03, 0.25, 0.015), (0.75, 0.97, -0.015)):
        front.rect(u0, 0.62, u1, 0.9, shade_of(cloth, 0.86))
        front.line([(u0, 0.62), (u0, 0.9), (u1, 0.9), (u1, 0.62)], edge, width=0.7)
        front.rect(u0 - 0.012, 0.59, u1 + 0.012, 0.67, light_of(cloth, 0.05))
        front.rect(u0 - 0.012, 0.67, u1 + 0.012, 0.685, shade_of(cloth, 0.42))
        front.stitches((u0 + 0.01, 0.74), (u1 - 0.01, 0.74), shade_of(cloth, 0.6))
    # collar, standing up off the shoulders
    for mirror in (False, True):
        fix = (lambda u: 1 - u) if mirror else (lambda u: u)
        collar = [(fix(0.14), 0), (fix(0.38), 0), (fix(0.33), 0.1), (fix(0.3), 0.18), (fix(0.14), 0.09)]
        front.poly([(u, v + 0.018) for u, v in collar], shade_of(cloth, 0.42))
        front.poly(collar, light_of(cloth, 0.09))
        front.line([(fix(0.14), 0.09), (fix(0.3), 0.18), (fix(0.33), 0.1), (fix(0.38), 0)], edge, width=0.8)
    front.line([(0, 0.96), (0.28, 0.96)], edge, width=0.7)
    front.line([(0.72, 0.96), (1, 0.96)], edge, width=0.7)

    back = g["TB"]
    back.base(cloth)
    torso_folds(back, rng, cloth, front=False)
    # a yoke across the shoulders and a stitched vent
    back.poly([(0, 0), (1, 0), (1, 0.2), (0.5, 0.25), (0, 0.2)], shade_of(cloth, 0.93))
    back.line([(0, 0.2), (0.5, 0.25), (1, 0.2)], edge, width=0.9)
    back.stitches((0.02, 0.225), (0.48, 0.272), light_of(cloth, 0.3))
    back.stitches((0.52, 0.272), (0.98, 0.225), light_of(cloth, 0.3))
    back.poly([(0.15, 0), (0.85, 0), (0.78, 0.09), (0.22, 0.09)], light_of(cloth, 0.08))
    back.line([(0.22, 0.09), (0.78, 0.09)], edge, width=0.8)
    back.line([(0.5, 0.74), (0.5, 1)], edge, width=0.8)
    back.line([(0, 0.96), (1, 0.96)], edge, width=0.7)

    for name in ("TR", "TL"):
        side = g[name]
        side.base(cloth)
        side_folds(side, rng, cloth)
        side.line([(0, 0.96), (1, 0.96)], edge, width=0.7)

    bottom = 0.87
    for name in LIMB:
        sleeve = g[name]
        sleeve.base(cloth, 0, bottom)
        limb_folds(sleeve, rng, cloth, bottom=0.78)
        sleeve.line([(0, 0.13), (1, 0.13)], edge, width=0.7, opacity=0.8)
        sleeve.rect(0, 0.78, 1, bottom, shade_of(cloth, 0.84))
        sleeve.line([(0, 0.78), (1, 0.78)], edge, width=0.9)
        sleeve.stitches((0.03, bottom - 0.015), (0.97, bottom - 0.015), light_of(cloth, 0.3))
        sleeve.alpha[int(bottom * sleeve.ph) :, :] = 0
    # cuff tabs and shoulder-to-elbow patches on the outer arms
    for name in ("RR", "LL"):
        arm = g[name]
        arm.rect(0.14, 0.31, 0.86, 0.6, shade_of(cloth, 0.72))
        arm.line([(0.14, 0.31), (0.86, 0.31), (0.86, 0.6), (0.14, 0.6), (0.14, 0.31)], edge, width=0.6)
        arm.stitches((0.18, 0.34), (0.82, 0.34), light_of(cloth, 0.38))
        arm.stitches((0.18, 0.57), (0.82, 0.57), light_of(cloth, 0.38))
        arm.rect(0.3, 0.77, 0.7, 0.84, light_of(cloth, 0.05))
        arm.rect(0.43, 0.79, 0.57, 0.82, rgb(116, 112, 100))

    caps(g, ("TU", "RU", "LU"), cloth)
    caps(g, ("TD", "RD", "LD"), shade_of(cloth, 0.5))
    for name in ("TF", "TB", "TR", "TL"):
        g[name].form()
        g[name].wear(rng, grime=0.36, low=0.5)
    for name in LIMB:
        g[name].form()
        g[name].wear(rng, grime=0.4, low=0.6)
    g.save(title)


def short_sleeved(title, cloth, seed, polo=False, tucked=True, print_mark=None):
    """A t-shirt or polo, tucked in so the belt shows, sleeves stopping above the elbow."""
    g = Garment(seed)
    rng = g.rng
    bottom = 0.76 if tucked else 0.92
    edge = shade_of(cloth, 0.42)
    front = g["TF"]
    front.base(cloth, 0, bottom)
    torso_folds(front, rng, cloth)
    # the fabric gathers where it's tucked
    if tucked:
        for u in (0.14, 0.32, 0.5, 0.68, 0.86):
            front.fold((u, bottom), (u + rng.uniform(-0.05, 0.05), bottom - rng.uniform(0.13, 0.21)), rng.uniform(6, 9), base=cloth, strength=0.6)
    if print_mark:
        print_mark(front, cloth)
    if polo:
        # placket, buttons and a real collar with two sides
        front.rect(0.44, 0.04, 0.56, 0.32, light_of(cloth, 0.05))
        front.line([(0.44, 0.08), (0.44, 0.32), (0.56, 0.32), (0.56, 0.08)], edge, width=0.8)
        for v in (0.13, 0.25):
            front.poly([(0.47, v), (0.53, v), (0.53, v + 0.03), (0.47, v + 0.03)], rgb(214, 206, 190))
        for mirror in (False, True):
            fix = (lambda u: 1 - u) if mirror else (lambda u: u)
            leaf = [(fix(0.24), 0), (fix(0.5), 0.015), (fix(0.47), 0.15), (fix(0.3), 0.15)]
            front.poly([(u, v + 0.02) for u, v in leaf], shade_of(cloth, 0.4))
            front.poly(leaf, light_of(cloth, 0.1))
            front.line([(fix(0.3), 0.15), (fix(0.47), 0.15), (fix(0.5), 0.015)], edge, width=0.8)
        front.poly([(0.42, 0), (0.58, 0), (0.5, 0.05)], shade_of(cloth, 0.4))
    else:
        front.poly([(0.32, 0), (0.68, 0), (0.62, 0.08), (0.5, 0.12), (0.38, 0.08)], np.array([0, 0, 0]))
        front.alpha[: int(0.0 * front.ph), :] = 1
        front.poly([(0.32, 0), (0.68, 0), (0.62, 0.08), (0.5, 0.12), (0.38, 0.08)], shade_of(cloth, 0.36))
        front.line([(0.3, 0), (0.37, 0.095), (0.5, 0.14), (0.63, 0.095), (0.7, 0)], shade_of(cloth, 0.62), width=1.8)
        front.line([(0.3, 0), (0.37, 0.095), (0.5, 0.14), (0.63, 0.095), (0.7, 0)], light_of(cloth, 0.14), width=0.7, opacity=0.7)

    back = g["TB"]
    back.base(cloth, 0, bottom)
    torso_folds(back, rng, cloth, front=False)
    back.line([(0.2, 0.05), (0.5, 0.09), (0.8, 0.05)], shade_of(cloth, 0.62), width=1.6)

    for name in ("TR", "TL"):
        side = g[name]
        side.base(cloth, 0, bottom)
        side_folds(side, rng, cloth)

    end = 0.33
    for name in LIMB:
        sleeve = g[name]
        sleeve.base(cloth, 0, end)
        sleeve.tone = cloth
        for s in (0, 1):
            e = float(s)
            i = 1 - 2 * s
            sleeve.fold((e, end - rng.uniform(0.05, 0.1)), (e + i * rng.uniform(0.4, 0.7), end - rng.uniform(0.14, 0.2)), rng.uniform(6, 9), base=cloth)
        sleeve.fold((e, 0.08), (e + i * 0.5, 0.17), 6, base=cloth, strength=0.5)
        sleeve.line([(0, end - 0.03), (1, end - 0.03)], shade_of(cloth, 0.55), width=0.7)
        sleeve.alpha[int(end * sleeve.ph) :, :] = 0

    caps(g, ("TU", "RU", "LU"), cloth)
    caps(g, ("TD",), shade_of(cloth, 0.5))
    for name in ("TF", "TB", "TR", "TL"):
        g[name].form()
        g[name].wear(rng, grime=0.3, low=0.4)
        g[name].alpha[int(bottom * g[name].ph) :, :] = 0
    for name in LIMB:
        g[name].form()
        g[name].wear(rng, grime=0.3)
    g.save(title)


def trousers(
    title,
    cloth,
    seed,
    cargo=True,
    boot=rgb(62, 46, 34),
    sole=rgb(30, 28, 26),
    belt=rgb(44, 34, 28),
    buckle=rgb(146, 140, 124),
    stitch=None,
):
    """Work trousers or jeans ending in laced boots: belt and loops, fly, pockets, worn knees."""
    g = Garment(seed)
    rng = g.rng
    edge = shade_of(cloth, 0.4)
    stitch = light_of(cloth, 0.3) if stitch is None else stitch

    for name_ in ("TF", "TB", "TR", "TL"):
        face = g[name_]
        face.base(cloth)
        face.rect(0, 0.0, 1, 0.76, cloth)
        face.tone = cloth
    # the top of the shirt covers most of this region; only the hips below 0.75 are normally seen
    front = g["TF"]
    belt_top, belt_bottom = 0.78, 0.885
    for name_ in ("TF", "TB", "TR", "TL"):
        face = g[name_]
        face.rect(0, belt_top - 0.012, 1, belt_top, shade_of(cloth, 0.5))
        face.rect(0, belt_top, 1, belt_bottom, belt)
        face.rect(0, belt_top, 1, belt_top + 0.016, light_of(belt, 0.2))
        face.rect(0, belt_bottom - 0.012, 1, belt_bottom, shade_of(belt, 0.5))
        face.stitches((0.0, belt_top + 0.03), (1.0, belt_top + 0.03), light_of(belt, 0.26), gap=2.2, opacity=0.5)
    front.rect(0.43, belt_top - 0.008, 0.57, belt_bottom + 0.008, buckle)
    front.rect(0.46, belt_top + 0.018, 0.54, belt_bottom - 0.018, belt)
    front.line([(0.5, belt_top + 0.03), (0.5, belt_bottom - 0.03)], light_of(buckle, 0.2), width=0.8)
    front.line([(0.5, belt_bottom), (0.5, 1)], edge, width=0.9)
    front.stitches((0.55, belt_bottom + 0.01), (0.55, 1), stitch)
    for u in (0.16, 0.84):
        front.rect(u - 0.022, belt_top - 0.01, u + 0.022, belt_bottom + 0.01, shade_of(cloth, 0.9))
    back = g["TB"]
    for u in (0.2, 0.5, 0.8):
        back.rect(u - 0.022, belt_top - 0.01, u + 0.022, belt_bottom + 0.01, shade_of(cloth, 0.9))
    back.line([(0.5, belt_bottom), (0.5, 1)], edge, width=0.9)

    boot_top, cuff = 0.72, 0.7
    for limb_name in LIMB:
        leg = g[limb_name]
        side = limb_name[-1]
        leg.base(cloth)
        limb_folds(leg, rng, cloth, bottom=cuff, joint=0.47, density=1.0)
        # wear at the knee: fabric rubbed pale on the front, a patch on one leg
        if side == "F":
            leg.poly([(0.2, 0.38), (0.8, 0.38), (0.84, 0.56), (0.18, 0.56)], light_of(cloth, 0.07), 0.5)
            leg.fold((0.15, 0.44), (0.72, 0.42), 7, base=cloth, strength=0.6)
            leg.fold((0.86, 0.53), (0.28, 0.5), 7, base=cloth, strength=0.6)
        if side == "B":
            leg.rect(0.12, 0.0, 0.88, 0.17, shade_of(cloth, 0.92))
            leg.line([(0.12, 0.0), (0.12, 0.17), (0.5, 0.2), (0.88, 0.17), (0.88, 0.0)], edge, width=0.7)
            leg.stitches((0.16, 0.14), (0.5, 0.17), stitch)
            leg.stitches((0.5, 0.17), (0.84, 0.14), stitch)
        if side == "F":
            # slash pocket from the hip
            leg.line([(0.06, 0.0), (0.42, 0.09)] if limb_name == "RF" else [(0.94, 0.0), (0.58, 0.09)], edge, width=0.9)
            leg.line([(0.5, 0.0), (0.5, 0.16)] if False else [(0.0, 0.0), (0.0, 0.0)], edge, width=0.1)
        leg.line([(0.5, 0.0), (0.5, cuff)], shade_of(cloth, 0.55), width=0.6, opacity=0.45 if side in "FB" else 0.8)
        # the boot, pulled on over the cuff: a shaft, laces at the front, a sole
        leg.rect(0, boot_top, 1, 1, boot)
        leg.rect(0, boot_top, 1, boot_top + 0.022, shade_of(cloth, 0.38))
        leg.rect(0, boot_top + 0.012, 1, boot_top + 0.034, light_of(boot, 0.22))
        leg.tone = boot
        leg.fold((0.0, 0.82), (0.62, 0.79), 6, base=boot, strength=0.7)
        leg.fold((1.0, 0.86), (0.4, 0.84), 5, base=boot, strength=0.6)
        leg.rect(0, 0.885, 1, 0.965, shade_of(boot, 0.84))
        leg.rect(0, 0.955, 1, 1, sole)
        leg.line([(0, 0.955), (1, 0.955)], light_of(sole, 0.2), width=0.7)
        if side == "F":
            leg.rect(0.34, boot_top + 0.03, 0.66, 0.9, shade_of(boot, 0.55))
            for v in np.arange(boot_top + 0.05, 0.89, 0.033):
                leg.line([(0.3, v), (0.7, v + 0.012)], rgb(170, 160, 138), width=0.9)
        else:
            leg.stitches((0.03, 0.885), (0.97, 0.885), light_of(boot, 0.3))
        if side in "LR":
            leg.stitches((0.5, boot_top + 0.04), (0.5, 0.88), light_of(boot, 0.24))

    for limb_name in ("RR", "LL"):
        leg = g[limb_name]
        if cargo:
            # a bellows cargo pocket on the outer thigh, with a flap and a tab
            leg.rect(0.1, 0.2, 0.9, 0.42, shade_of(cloth, 0.86))
            leg.line([(0.1, 0.2), (0.1, 0.42), (0.9, 0.42), (0.9, 0.2)], edge, width=0.8)
            leg.rect(0.06, 0.165, 0.94, 0.245, light_of(cloth, 0.06))
            leg.rect(0.06, 0.245, 0.94, 0.258, shade_of(cloth, 0.42))
            leg.stitches((0.1, 0.235), (0.9, 0.235), stitch)
            leg.rect(0.44, 0.215, 0.56, 0.252, shade_of(cloth, 0.5))
            leg.fold((0.1, 0.38), (0.55, 0.33), 5, base=cloth, strength=0.55)
        else:
            leg.stitches((0.5, 0.0), (0.5, cuff), stitch, opacity=0.9)
    # a patched knee on the left leg
    knee = g["LF"]
    knee.poly([(0.16, 0.4), (0.86, 0.38), (0.84, 0.55), (0.2, 0.57)], shade_of(cloth, 0.7))
    knee.line([(0.16, 0.4), (0.86, 0.38), (0.84, 0.55), (0.2, 0.57), (0.16, 0.4)], edge, width=0.6)
    knee.stitches((0.2, 0.42), (0.82, 0.4), stitch)
    knee.stitches((0.23, 0.54), (0.81, 0.525), stitch)

    caps(g, ("TU", "RU", "LU"), cloth)
    caps(g, ("TD",), shade_of(cloth, 0.5))
    for limb_name in ("RD", "LD"):
        g[limb_name].base(sole)
    for name_ in ("TF", "TB", "TR", "TL"):
        g[name_].form()
        g[name_].wear(rng, grime=0.3, low=0.3)
    for limb_name in LIMB:
        g[limb_name].form(top_light=False)
        g[limb_name].wear(rng, grime=0.52, low=1.1)
    g.save(title)


def faded_stencil(face, cloth):
    """A sun-bleached union stencil: our own mark, nearly gone."""
    ink = light_of(cloth, 0.3)
    face.poly([(0.33, 0.27), (0.67, 0.27), (0.67, 0.31), (0.33, 0.31)], ink, 0.5)
    face.poly([(0.5, 0.33), (0.62, 0.48), (0.5, 0.56), (0.38, 0.48)], ink, 0.45)
    face.poly([(0.5, 0.38), (0.56, 0.47), (0.5, 0.51), (0.44, 0.47)], cloth, 0.6)
    face.poly([(0.36, 0.58), (0.64, 0.58), (0.64, 0.61), (0.36, 0.61)], ink, 0.42)


def main():
    # muted on purpose: colours a world twenty years gone would actually have left
    hoodie("Shirt_Hoodie_Ash", rgb(112, 112, 108), 11)
    hoodie("Shirt_Hoodie_Rust", rgb(116, 78, 62), 12, cords=rgb(158, 150, 130))
    field_jacket("Shirt_FieldJacket_Olive", rgb(88, 92, 66), rgb(178, 172, 158), 21)
    field_jacket("Shirt_FieldJacket_Tan", rgb(134, 116, 88), rgb(88, 90, 92), 22)
    short_sleeved("Shirt_Tee_Bone", rgb(176, 170, 154), 31, print_mark=faded_stencil)
    short_sleeved("Shirt_Polo_Slate", rgb(78, 88, 98), 32, polo=True)
    trousers("Pants_Cargo_Drab", rgb(92, 90, 72), 41)
    trousers("Pants_Jeans_Faded", rgb(70, 82, 100), 42, cargo=False, stitch=rgb(176, 150, 96))


main()
