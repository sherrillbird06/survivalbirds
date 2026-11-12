"""Interior textures for the town houses (assets/blender/scripts/build_town.py):

    python assets/textures/build_interior_tex.py

Clutter.png   2 x 2 alpha atlas laid on the floors: (0,0) scattered papers and letters, (1,0) dead
              leaves blown in, (0,1) fallen plaster and dust, (1,1) a dark water stain.
Decay.png     2 x 2 alpha atlas laid on the inside walls and ceilings: (0,0) paint and paper
              peeling off to the plaster, (1,0) brown leak streaks from above, (0,1) black mould,
              (1,1) cracks in the plaster.
Pictures.png  2 x 2 opaque atlas, the canvases in the picture frames: a faded landscape, a sea
              piece, a still life of flowers and an old sepia photograph, each on a cream mount.

Everything is drawn at 2x and filtered down; alpha edges bleed their colour outwards so the
mips don't halo.
"""

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "interior")
CELL = 512
SS = 2
rng = random.Random(4417)


def value_noise(size, cells, seed):
    local = np.random.default_rng(seed)
    n = local.random((cells, cells))
    n = np.vstack([n, n[:1]])
    n = np.hstack([n, n[:, :1]])
    big = Image.fromarray((n * 255).astype(np.uint8)).resize((size * (cells + 1) // cells, size * (cells + 1) // cells), Image.BICUBIC)
    return np.asarray(big, np.float32)[:size, :size] / 255


def fbm(size, base, seed, octaves=4):
    out, total, amp = np.zeros((size, size), np.float32), 0.0, 1.0
    for k in range(octaves):
        out += value_noise(size, base * 2 ** k, seed + k) * amp
        total += amp
        amp *= 0.5
    return out / total


def cover(density, seed, strength=0.86, k=7.0, size=None):
    """Speckled coverage at strong alpha: in game only strong alpha shows, so softness comes
    from how dense the speckle is."""
    size = size or CELL * SS
    fine = value_noise(size, 110, seed) * 0.55 + value_noise(size, 260, seed + 1) * 0.45
    c = np.clip((density - (1 - fine)) * k, 0, 1) * strength
    return np.asarray(Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255


def bleed(arr):
    """Fill the colour of transparent pixels from their neighbours."""
    alpha = arr[..., 3:4] / 255
    rgb = arr[..., :3]
    pre = Image.fromarray(np.clip(rgb * alpha, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8))
    w = Image.fromarray((alpha[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8))
    pre = np.asarray(pre, np.float32)
    w = np.asarray(w, np.float32)[..., None] / 255
    mean = rgb.reshape(-1, 3)[alpha.reshape(-1) > 0.5].mean(0) if (alpha > 0.5).any() else np.array([128, 128, 128])
    fill = np.where(w > 0.01, pre / np.maximum(w, 0.01), mean)
    rgb = rgb * alpha + fill * (1 - alpha)
    return np.dstack([rgb, arr[..., 3]])


def to_array(img):
    return np.asarray(img.resize((CELL, CELL), Image.LANCZOS), np.float32)


def rotated_rect(cx, cy, w, h, angle):
    c, s = math.cos(angle), math.sin(angle)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + dx * c - dy * s, cy + dx * s + dy * c))
    return pts


# ---------------------------------------------------------------- clutter

def papers():
    big = CELL * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    shadow = Image.new("L", (big, big), 0)
    sd = ImageDraw.Draw(shadow)
    sheets = []
    for _ in range(16):
        cx, cy = rng.uniform(0.12, 0.88) * big, rng.uniform(0.12, 0.88) * big
        w = rng.uniform(0.13, 0.2) * big
        h = w * rng.choice((1.41, 1.41, 0.7, 1.2))
        a = rng.uniform(0, math.tau)
        sheets.append((cx, cy, w, h, a))
        sd.polygon(rotated_rect(cx + 6, cy + 8, w * 1.02, h * 1.02, a), fill=150)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    img.putalpha(shadow)
    base = np.zeros((big, big, 4), np.float32)
    base[..., 3] = np.asarray(shadow, np.float32) * 0.8
    base[..., :3] = (20, 18, 15)
    img = Image.fromarray(base.astype(np.uint8), "RGBA")
    for cx, cy, w, h, a in sheets:
        sheet = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
        d = ImageDraw.Draw(sheet)
        age = rng.uniform(0, 1)
        paper = (int(232 - 30 * age), int(226 - 34 * age), int(206 - 50 * age), 255)
        d.rectangle((0, 0, w, h), fill=paper)
        # lines of type, or ruled lines and a scrawl
        if rng.random() < 0.7:
            y = h * 0.1
            while y < h * 0.9:
                x0 = w * 0.1
                x1 = w * rng.uniform(0.55, 0.9)
                d.line((x0, y, x1, y), fill=(70, 66, 60, 140), width=max(2, int(h * 0.012)))
                y += h * rng.uniform(0.035, 0.05)
        else:
            for k in range(14):
                y = h * (0.12 + k * 0.058)
                d.line((0, y, w, y), fill=(120, 140, 170, 110), width=2)
        arr = np.asarray(sheet, np.float32)
        crumple = fbm(max(int(w), int(h)), 3, rng.randrange(1000))[: int(h), : int(w)]
        arr[..., :3] *= (0.86 + 0.22 * crumple)[..., None]
        # dirt and a boot print on some
        if rng.random() < 0.35:
            yy, xx = np.mgrid[0: int(h), 0: int(w)]
            blot = np.exp(-(((xx - w * rng.uniform(0.3, 0.7)) / (w * 0.25)) ** 2 + ((yy - h * rng.uniform(0.3, 0.7)) / (h * 0.3)) ** 2))
            arr[..., :3] *= (1 - 0.35 * blot)[..., None]
        sheet = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").rotate(math.degrees(-a), expand=True, resample=Image.BICUBIC)
        img.alpha_composite(sheet, (int(cx - sheet.width / 2), int(cy - sheet.height / 2)))
    return to_array(img)


def leaf_shape(d, cx, cy, length, angle, col):
    pts = []
    for k in range(17):
        t = k / 16
        r = math.sin(math.pi * t) ** 0.8 * length * 0.32
        pts.append((t * length - length / 2, r))
    pts += [(x, -y) for x, y in reversed(pts)]
    c, s = math.cos(angle), math.sin(angle)
    poly = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]
    d.polygon(poly, fill=col)
    ex, ey = cx + (length * 0.5) * c, cy + (length * 0.5) * s
    sx, sy = cx - (length * 0.65) * c, cy - (length * 0.65) * s
    d.line((sx, sy, ex, ey), fill=tuple(int(v * 0.7) for v in col[:3]) + (255,), width=3)


def leaf_litter():
    big = CELL * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    colours = [(122, 84, 46), (146, 100, 52), (98, 70, 44), (132, 112, 60), (86, 62, 40), (160, 120, 66)]
    for _ in range(420):
        r = abs(rng.gauss(0, 0.28))
        if r > 0.47:
            continue
        a = rng.uniform(0, math.tau)
        cx, cy = big / 2 + math.cos(a) * r * big, big / 2 + math.sin(a) * r * big
        col = rng.choice(colours)
        k = rng.uniform(0.75, 1.1)
        leaf_shape(d, cx, cy, rng.uniform(38, 70), rng.uniform(0, math.tau), (int(col[0] * k), int(col[1] * k), int(col[2] * k), 255))
    arr = np.asarray(img, np.float32)
    arr[..., :3] *= (0.8 + 0.3 * fbm(big, 6, 11))[..., None]
    return to_array(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"))


def plaster_fall():
    big = CELL * SS
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    r = np.sqrt((xx - big / 2) ** 2 + (yy - big / 2) ** 2) / (big * 0.45)
    dust = np.clip(1 - r + (fbm(big, 4, 21) - 0.5) * 0.6, 0, 1) ** 1.2
    arr = np.zeros((big, big, 4), np.float32)
    arr[..., :3] = (196, 190, 178)
    arr[..., 3] = cover(dust, 25, 0.85) * 255
    img = Image.fromarray(arr.astype(np.uint8), "RGBA")
    shadow = Image.new("L", (big, big), 0)
    sd = ImageDraw.Draw(shadow)
    chunks = []
    for _ in range(70):
        rr = abs(rng.gauss(0, 0.22))
        if rr > 0.42:
            continue
        a = rng.uniform(0, math.tau)
        cx, cy = big / 2 + math.cos(a) * rr * big, big / 2 + math.sin(a) * rr * big
        size = rng.uniform(10, 46) * (1.3 - rr)
        n = rng.randint(5, 8)
        poly = [(cx + math.cos(k * math.tau / n + rng.uniform(-0.3, 0.3)) * size * rng.uniform(0.6, 1.1),
                 cy + math.sin(k * math.tau / n + rng.uniform(-0.3, 0.3)) * size * rng.uniform(0.6, 1.1)) for k in range(n)]
        chunks.append(poly)
        sd.polygon([(x + 5, y + 6) for x, y in poly], fill=200)
    shadow = shadow.filter(ImageFilter.GaussianBlur(5))
    dark = Image.new("RGBA", (big, big), (40, 36, 30, 0))
    dark.putalpha(shadow.point(lambda v: int(v * 0.7)))
    img.alpha_composite(dark)
    d = ImageDraw.Draw(img)
    for poly in chunks:
        g = rng.randint(186, 226)
        d.polygon(poly, fill=(g, g - 4, g - 14, 255))
        # the broken edge shows the darker browning coat beneath the white skim
        d.line(poly[:3], fill=(150, 132, 108, 255), width=4)
    return to_array(img)


def floor_stain():
    big = CELL * SS
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    # a pool from a few overlapping spills: the distance field of three blobs, roughened
    field = np.zeros((big, big), np.float32)
    for cx, cy, rad in ((0.5, 0.5, 0.3), (0.36, 0.6, 0.18), (0.64, 0.38, 0.2), (0.55, 0.68, 0.14)):
        d = np.sqrt((xx / big - cx) ** 2 + (yy / big - cy) ** 2) / rad
        field = np.maximum(field, np.clip(1.4 - d, 0, None))
    r = 1.0 - (field - 0.4) + (fbm(big, 6, 31) - 0.5) * 0.45
    density = np.clip((1 - r) * 2.0, 0, 1) * 0.75 + np.exp(-((r - 0.98) / 0.06) ** 2) + np.exp(-((r - 0.7) / 0.04) ** 2) * 0.5
    arr = np.zeros((big, big, 4), np.float32)
    arr[..., :3] = np.dstack([np.full((big, big), 64.0, np.float32), np.full((big, big), 48.0, np.float32), np.full((big, big), 32.0, np.float32)])
    arr[..., :3] *= (0.85 + 0.3 * fbm(big, 12, 32))[..., None]
    arr[..., 3] = cover(density, 33, 0.8) * 255
    return to_array(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"))


# ---------------------------------------------------------------- wall decay

def peel():
    """Paint gone in ragged islands: the plaster under it a little darker and warmer than the
    paint, mottled, with a hairline shadow where the paint's edge lifts."""
    big = CELL * SS
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    r = np.sqrt((xx - big / 2) ** 2 + ((yy - big / 2) * 1.15) ** 2) / (big * 0.46)
    n = fbm(big, 5, 41) * 0.65 + fbm(big, 18, 44) * 0.35
    shape = (n - 0.5) * 1.6 + (0.55 - r) * 1.1
    bare = np.clip(shape * 18, 0, 1)
    edge = np.exp(-(shape / 0.02) ** 2) * (shape > -0.02)
    arr = np.zeros((big, big, 4), np.float32)
    under = np.dstack([np.full((big, big), 162.0, np.float32), np.full((big, big), 150.0, np.float32), np.full((big, big), 128.0, np.float32)])
    under *= (0.86 + 0.24 * fbm(big, 24, 42))[..., None]
    rgb = under * (1 - 0.35 * np.clip(edge, 0, 1))[..., None]
    arr[..., :3] = rgb
    arr[..., 3] = np.clip(bare * 0.8 + edge * 0.45, 0, 0.85) * 255
    return to_array(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"))


def leak():
    big = CELL * SS
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    cols = value_noise(big, 20, 51) * 0.6 + value_noise(big, 70, 52) * 0.4
    length = value_noise(big, 14, 53) * 0.7 + 0.3
    down = yy / big
    runs = np.clip((cols - 0.45) * 3, 0, 1) * np.clip((length - down) * 4, 0, 1)
    top = np.clip((0.22 - down) * 5, 0, 1) * (0.6 + 0.4 * fbm(big, 6, 54))
    tide = np.exp(-((down - 0.2 - (fbm(big, 4, 55) - 0.5) * 0.15) / 0.012) ** 2) * 0.6
    a = cover(np.clip(runs * 0.85 + top * 0.8 + tide * 1.4, 0, 1.2), 57, 0.82)
    arr = np.zeros((big, big, 4), np.float32)
    arr[..., :3] = (112, 84, 50)
    arr[..., :3] *= (0.8 + 0.4 * fbm(big, 10, 56))[..., None]
    arr[..., 3] = a * 255
    return to_array(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"))


def mould():
    big = CELL * SS
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    density = np.clip(1.2 - np.sqrt((xx / big - 0.5) ** 2 + (yy / big - 0.25) ** 2) * 2.2, 0, 1)
    density *= 0.5 + fbm(big, 4, 61)
    speck = value_noise(big, 180, 62)
    a = np.clip((speck - (1 - density * 0.6)) * 6, 0, 1)
    a = np.maximum(a, np.clip((fbm(big, 8, 63) - 0.55) * 3, 0, 1) * density * 0.6)
    arr = np.zeros((big, big, 4), np.float32)
    arr[..., :3] = (28, 32, 24)
    arr[..., 3] = np.clip(a, 0, 0.9) * 255
    return to_array(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"))


def cracks():
    big = CELL * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def crack(x, y, heading, length, width):
        while length > 0 and 0 < x < big and 0 < y < big:
            heading += rng.uniform(-0.5, 0.5)
            step = rng.uniform(10, 22)
            nx, ny = x + math.cos(heading) * step, y + math.sin(heading) * step
            d.line((x + 2, y + 2, nx + 2, ny + 2), fill=(230, 226, 214, 120), width=max(1, int(width)))
            d.line((x, y, nx, ny), fill=(34, 30, 26, 235), width=max(1, int(width)))
            if rng.random() < 0.08 and width > 1.5:
                crack(nx, ny, heading + rng.choice((-1, 1)) * rng.uniform(0.6, 1.2), length * 0.5, width * 0.6)
            x, y = nx, ny
            length -= step
            width = max(1.0, width * 0.985)

    for _ in range(3):
        crack(rng.uniform(0.2, 0.8) * big, rng.uniform(0.0, 0.2) * big, math.pi / 2 + rng.uniform(-0.6, 0.6), big * 0.9, 5)
    crack(0, big * 0.5, 0.1, big * 1.1, 4)
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    return to_array(img)


# ---------------------------------------------------------------- pictures

def mount(canvas):
    """A cream mount round the canvas, yellowed, with foxing and the glass's haze."""
    big = CELL * SS
    out = Image.new("RGB", (big, big), (214, 204, 178))
    inner = canvas.resize((int(big * 0.78), int(big * 0.78)), Image.LANCZOS)
    out.paste(inner, (int(big * 0.11), int(big * 0.11)))
    arr = np.asarray(out, np.float32)
    age = fbm(big, 3, rng.randrange(999))
    arr = arr * (0.8 + 0.2 * age)[..., None] + np.array([22, 14, 0]) * (1 - age)[..., None]
    fox = (value_noise(big, 160, rng.randrange(999)) > 0.965) * 0.12
    arr *= (1 - fox)[..., None]
    grey = arr.mean(2, keepdims=True)
    arr = arr * 0.7 + grey * 0.3  # sun-faded
    return np.dstack([np.clip(arr, 0, 255), np.full((big, big), 255.0, np.float32)]).astype(np.float32)


def painterly(arr, seed):
    big = arr.shape[0]
    stroke = fbm(big, 40, seed, 2)
    return arr * (0.88 + 0.24 * stroke)[..., None]


def landscape():
    big = CELL * SS
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32) / big
    sky = np.dstack([170 + 40 * yy, 180 + 30 * yy, 196 - 10 * yy])
    arr = sky.copy()
    for k, (base, col) in enumerate(((0.45, (110, 128, 120)), (0.55, (92, 114, 76)), (0.68, (120, 130, 70)), (0.82, (88, 96, 52)))):
        ridge = base + 0.06 * np.sin(xx * (4 + k * 2) + k) + 0.04 * (value_noise(big, 6, 70 + k) - 0.5)
        arr = np.where((yy > ridge)[..., None], np.array(col, np.float32), arr)
    trees = (value_noise(big, 30, 75) > 0.72) & (yy > 0.6) & (yy < 0.75)
    arr = np.where(trees[..., None], np.array((52, 64, 40), np.float32), arr)
    arr = painterly(arr, 76)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))


def seascape():
    big = CELL * SS
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32) / big
    arr = np.dstack([196 - 30 * yy, 196 - 20 * yy, 200 - 10 * yy])
    sea = yy > 0.55
    arr = np.where(sea[..., None], np.dstack([70 + 40 * (yy - 0.55), 96 + 40 * (yy - 0.55), 112 + 20 * (yy - 0.55)]), arr)
    waves = (np.sin(yy * 260 + value_noise(big, 20, 81) * 6) > 0.85) & sea
    arr = np.where(waves[..., None], np.array((180, 190, 190), np.float32), arr)
    cliff = (xx < 0.3 + 0.1 * np.sin(yy * 8)) & (yy > 0.3)
    arr = np.where(cliff[..., None], np.array((104, 96, 80), np.float32), arr)
    arr = painterly(arr, 82)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))


def still_life():
    big = CELL * SS
    img = Image.new("RGB", (big, big), (46, 40, 34))
    d = ImageDraw.Draw(img)
    d.rectangle((0, int(big * 0.72), big, big), fill=(96, 74, 52))
    d.ellipse((big * 0.36, big * 0.42, big * 0.64, big * 0.78), fill=(120, 130, 136))
    d.rectangle((big * 0.42, big * 0.36, big * 0.58, big * 0.5), fill=(110, 120, 126))
    for _ in range(26):
        cx, cy = big * rng.uniform(0.2, 0.8), big * rng.uniform(0.12, 0.42)
        r = big * rng.uniform(0.03, 0.06)
        col = rng.choice([(176, 60, 52), (210, 180, 90), (220, 214, 200), (150, 70, 110), (84, 110, 60)])
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    arr = painterly(np.asarray(img, np.float32), 91)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))


def photograph():
    """An old sepia snapshot of a house behind a picket fence, a tree at its side."""
    big = CELL * SS
    img = Image.new("L", (big, big), 170)
    d = ImageDraw.Draw(img)
    for k in range(big):
        d.line((0, k, big, k), fill=int(200 - 50 * k / big))
    d.rectangle((0, int(big * 0.7), big, big), fill=120)
    d.rectangle((big * 0.28, big * 0.42, big * 0.72, big * 0.72), fill=150)
    d.polygon([(big * 0.24, big * 0.44), (big * 0.5, big * 0.24), (big * 0.76, big * 0.44)], fill=80)
    for wx in (0.34, 0.6):
        d.rectangle((big * wx, big * 0.5, big * (wx + 0.07), big * 0.6), fill=70)
    d.rectangle((big * 0.47, big * 0.56, big * 0.53, big * 0.72), fill=60)
    d.ellipse((big * 0.74, big * 0.22, big * 0.98, big * 0.6), fill=90)
    d.rectangle((big * 0.85, big * 0.55, big * 0.87, big * 0.74), fill=60)
    for x in range(0, big, int(big * 0.035)):
        d.rectangle((x, big * 0.72, x + big * 0.012, big * 0.8), fill=205)
    d.rectangle((0, big * 0.74, big, big * 0.75), fill=205)
    img = img.filter(ImageFilter.GaussianBlur(4))
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32) / big
    tone = np.asarray(img, np.float32) / 255 + (fbm(big, 30, 101) - 0.5) * 0.08
    tone *= np.clip(1.25 - np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2) * 1.4, 0, 1)
    arr = np.dstack([tone * 220, tone * 190, tone * 150])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def atlas(cells, alpha):
    out = np.zeros((CELL * 2, CELL * 2, 4), np.float32)
    for k, cell in enumerate(cells):
        ox, oy = (k % 2) * CELL, (k // 2) * CELL
        out[oy:oy + CELL, ox:ox + CELL] = bleed(cell) if alpha else cell
    return out


def save(name, arr, alpha):
    os.makedirs(OUT, exist_ok=True)
    mode = "RGBA" if alpha else "RGB"
    data = np.clip(arr if alpha else arr[..., :3], 0, 255).astype(np.uint8)
    Image.fromarray(data, mode).save(os.path.join(OUT, name))


def main():
    save("Clutter.png", atlas([papers(), leaf_litter(), plaster_fall(), floor_stain()], True), True)
    save("Decay.png", atlas([peel(), leak(), mould(), cracks()], True), True)
    pics = [to_array(Image.fromarray(mount(p).astype(np.uint8), "RGBA")) for p in (landscape(), seascape(), still_life(), photograph())]
    save("Pictures.png", atlas(pics, False), False)


if __name__ == "__main__":
    main()
