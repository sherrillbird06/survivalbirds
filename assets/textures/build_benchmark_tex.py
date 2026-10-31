"""Materials and atlases for the benchmark street (assets/blender/scripts/build_benchmark.py).

    python assets/textures/build_benchmark_tex.py

Tiling PBR sets go to assets/textures/benchmark/, one 1024 tile each: _Color, _Normal,
_Rough. Tile sizes in studs are in the Blender script (TILE). The atlases are 4 x 4 cells
that the mesh script maps by cell. Requires Pillow and numpy.
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_materials as bm  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark")
os.makedirs(OUT, exist_ok=True)
bm.OUT = OUT
SIZE = bm.SIZE
rng = random.Random(41)


def board_concrete():
    """Board-formed concrete: the grain and joints of the planks it was cast against."""
    n = bm.fractal(1.5)
    grain = np.asarray(Image.fromarray((np.random.default_rng(3).random((SIZE, 8)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC), dtype=np.float32) / 255
    color = np.array([136, 134, 126], dtype=np.float32)[None, None, :] * (0.72 + 0.34 * n + 0.14 * grain)[:, :, None]
    height = 0.3 * n + 0.2 * grain
    boards = 8
    for k in range(boards):
        y = k * SIZE // boards
        color[y : y + 3] *= 0.55
        height[y : y + 3] -= 0.5
        tone = rng.uniform(0.9, 1.08)
        color[y + 3 : y + SIZE // boards] *= tone
    streaks = bm.fractal(1.8)
    for shift in (24, 60, 110, 170):
        streaks = 0.7 * streaks + 0.3 * np.roll(streaks, shift, 0)
    color *= 1 - 0.8 * np.clip(streaks - 0.5, 0, 1)[:, :, None] * 1.5
    color += bm.speckle(3)[:, :, None]
    bm.save("BoardConcrete", color, height + 0.03 * bm.speckle(0.3), 0.9 + 0.06 * bm.fractal(1.3), 4.0)


def stone():
    bm.concrete("Stone", (132, 124, 106), 0.75, pits=0.008)


def paver():
    """Big cast slabs, worn dark along the joints, the way the reference's sidewalk reads."""
    slabs = 2
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    wobble = (bm.fractal(2.4) - 0.5) * 6
    u, v = ((xs + wobble) * slabs / SIZE) % 1, ((ys + wobble) * slabs / SIZE) % 1
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * SIZE / slabs
    joint = np.clip((edge - 2.5) / 3, 0, 1)
    worn = np.clip(edge / 42, 0, 1)
    ids = (ys * slabs // SIZE) * slabs + (xs * slabs // SIZE)
    tone = bm.rng.normal(1, 0.08, slabs * slabs)[ids]
    n = bm.fractal(1.4)
    color = np.array([98, 90, 76], dtype=np.float32)[None, None, :] * (tone * (0.68 + 0.5 * n))[:, :, None]
    color *= (0.62 + 0.38 * worn)[:, :, None]
    color *= 1 - 0.9 * np.clip(bm.fractal(2.8) - 0.52, 0, 1)[:, :, None]
    color = color * joint[:, :, None] + np.array([30, 28, 24]) * (1 - joint[:, :, None])
    color += bm.speckle(4)[:, :, None]
    height = joint * (0.75 + (tone - 1)) + 0.14 * n + 0.04 * bm.speckle(0.3)
    bm.save("Paver", color, height, 0.86 + 0.1 * bm.fractal(1.3), 5.0)


def bark():
    n = bm.fractal(1.2)
    ridges = np.asarray(Image.fromarray((np.random.default_rng(9).random((12, 64)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC), dtype=np.float32) / 255
    height = 0.7 * ridges + 0.3 * n
    color = np.array([74, 62, 50], dtype=np.float32)[None, None, :] * (0.4 + 1.0 * height)[:, :, None]
    bm.save("Bark", color, height, 0.95 + 0.02 * n, 9.0)


def paint(name, base, chip, amount, rough_paint):
    n, patches = bm.fractal(1.5), bm.fractal(2.3)
    chipped = np.clip((patches - amount) * 14 + (n - 0.5) * 4, 0, 1)[:, :, None]
    color = np.array(base, dtype=np.float32)[None, None, :] * (0.8 + 0.3 * n)[:, :, None]
    under = np.array(chip, dtype=np.float32)[None, None, :] * (0.6 + 0.7 * bm.fractal(1.0))[:, :, None]
    color = color * (1 - chipped) + under * chipped
    color *= 1 - 0.7 * np.clip(bm.fractal(2.8) - 0.52, 0, 1)[:, :, None]
    bm.save(name, color, 0.4 * (1 - chipped[:, :, 0]) + 0.1 * n, rough_paint + 0.45 * chipped[:, :, 0], 4.0)


def cloth():
    """Old curtain: fine weave, faded in vertical runs. Folds are real geometry."""
    weave = np.asarray(Image.fromarray((np.random.default_rng(5).random((SIZE, 200)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC), dtype=np.float32) / 255
    color = np.array([100, 94, 82], dtype=np.float32)[None, None, :] * (0.72 + 0.3 * weave)[:, :, None]
    color *= (1 - 0.5 * np.clip(bm.fractal(2.6) - 0.5, 0, 1))[:, :, None]
    bm.save("Cloth", color, 0.3 * weave, 0.95 * np.ones_like(weave), 1.0)


# --- atlases --------------------------------------------------------------------------------------


def blur(layer, radius):
    return layer.filter(ImageFilter.GaussianBlur(radius))


def noise(w, h, cells):
    out = np.zeros((h, w), dtype=np.float32)
    amp, total = 1.0, 0.0
    g = np.random.default_rng(rng.randint(0, 99999))
    for _ in range(4):
        cw, ch = max(2, int(cells)), max(2, int(cells * h / w))
        field = Image.fromarray((g.random((ch, cw)) * 255).astype(np.uint8))
        out += amp * np.asarray(field.resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
        total += amp
        amp *= 0.5
        cells *= 2
    return out / total


def pane(cell, tone, film, hole=None, cracks=0):
    """RGBA glass: a little grey with a film of dirt thickest at the corners. `hole` is a
    polygon to cut out; `cracks` draws fine fracture lines from a point."""
    t = np.linspace(-1, 1, cell)
    xx, yy = np.meshgrid(t, t)
    corner = np.clip((xx**2 + yy**2) / 1.8, 0, 1) ** 1.6
    dirt = noise(cell, cell, 6)
    alpha = 0.3 + film * (0.3 * corner + 0.5 * np.clip(dirt - 0.45, 0, 1))
    alpha += 0.25 * film * np.clip(np.linspace(0, 1, cell)[:, None] - 0.72, 0, 1) * 3  # dirt settles at the foot
    rgb = np.array(tone, dtype=np.float32)[None, None, :] * (0.8 + 0.4 * dirt)[:, :, None]
    rgba = np.dstack([rgb, np.clip(alpha, 0, 1) * 255])
    image = Image.fromarray(rgba.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(image)
    if cracks:
        cx, cy = rng.uniform(cell * 0.3, cell * 0.7), rng.uniform(cell * 0.3, cell * 0.7)
        ends = []
        for k in range(cracks):
            a = k * math.tau / cracks + rng.uniform(-0.2, 0.2)
            px, py = cx, cy
            points = [(px, py)]
            for _ in range(6):
                step = rng.uniform(cell * 0.05, cell * 0.11)
                a += rng.uniform(-0.2, 0.2)
                px += math.cos(a) * step
                py += math.sin(a) * step
                points.append((px, py))
            ends.append(points)
            d.line(points, fill=(226, 232, 234, 215), width=2)
        for a_, b_ in zip(ends, ends[1:]):
            d.line([a_[2], b_[2]], fill=(226, 232, 234, 150), width=1)
    if hole:
        mask = Image.new("L", image.size, 255)
        ImageDraw.Draw(mask).polygon(hole, fill=0)
        image.putalpha(Image.fromarray((np.asarray(image.getchannel("A"), dtype=np.float32) * (np.asarray(mask, dtype=np.float32) / 255)).astype(np.uint8)))
        d = ImageDraw.Draw(image)
        d.line(hole + hole[:1], fill=(214, 224, 226, 200), width=2)  # bright broken edge
    return image


def jagged(cell, cx, cy, rx, ry, points=16):
    out = []
    for k in range(points):
        a = k * math.tau / points
        r = rng.uniform(0.55, 1.2)
        out.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
    return out


def glass_atlas():
    """Cells, left to right from the top: clean, grimy, filthy, cracked; holed, teeth, -, -."""
    cell = 512
    side = cell * 2
    atlas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    tone = (150, 160, 166)
    atlas.paste(pane(cell, tone, 0.3), (0, 0))
    atlas.paste(pane(cell, (136, 140, 134), 0.75), (cell, 0))
    atlas.paste(pane(cell, (120, 116, 104), 1.1, cracks=9), (0, cell))
    # a hole through the middle, and just teeth left round the frame
    holed = pane(cell, tone, 0.6, hole=jagged(cell, cell * 0.52, cell * 0.5, cell * 0.3, cell * 0.34), cracks=6)
    atlas.paste(holed, (cell, cell))
    atlas.save(os.path.join(OUT, "Atlas_Glass.png"))
    # panes are smooth; their dirt isn't
    rough = np.full((side, side), 42, dtype=np.uint8)
    Image.fromarray(rough, "L").save(os.path.join(OUT, "Atlas_Glass_Rough.png"))
    print("Atlas_Glass")


def worn_strip(cell, color, keep_low):
    """Road paint worn away along the wheel paths: one cell of solid paint, broken up."""
    keep = np.clip((noise(cell, cell, 26) - keep_low) * 6, 0, 1)
    keep *= 0.75 + 0.25 * noise(cell, cell, 90)
    rgb = np.array(color, dtype=np.float32)[None, None, :] * (0.82 + 0.26 * noise(cell, cell, 30))[:, :, None]
    return Image.fromarray(np.dstack([rgb, keep * 245]).astype(np.uint8), "RGBA")


def crack_cell(cell):
    image = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for _ in range(9):
        x, y = rng.uniform(0, cell), rng.uniform(0, cell)
        a = rng.uniform(0, math.tau)
        pts = [(x, y)]
        for _ in range(rng.randint(5, 11)):
            a += rng.uniform(-0.6, 0.6)
            s = rng.uniform(12, 46)
            x += math.cos(a) * s
            y += math.sin(a) * s
            pts.append((x, y))
        d.line(pts, fill=(14, 14, 14, 190), width=rng.choice([1, 1, 2, 2]))
    return image


def road_atlas():
    """Worn white, worn yellow; cracks, tar patch."""
    cell = 512
    atlas = Image.new("RGBA", (cell * 2, cell * 2), (0, 0, 0, 0))
    atlas.paste(worn_strip(cell, (178, 174, 162), 0.3), (0, 0))
    atlas.paste(worn_strip(cell, (172, 138, 54), 0.28), (cell, 0))
    atlas.paste(crack_cell(cell), (0, cell))
    tar = np.zeros((cell, cell, 4), dtype=np.float32)
    n = noise(cell, cell, 4)
    t = np.linspace(-1, 1, cell)
    xx, yy = np.meshgrid(t, t)
    box = np.clip((1 - np.maximum(np.abs(xx), np.abs(yy)) ** 8) * 3, 0, 1)
    tar[:, :, :3] = np.array([24, 24, 26])
    tar[:, :, 3] = box * (150 + 60 * n)
    atlas.paste(Image.fromarray(tar.astype(np.uint8), "RGBA"), (cell, cell))
    atlas.save(os.path.join(OUT, "Atlas_Road.png"))
    print("Atlas_Road")


def leaf(d, x, y, heading, length, width, color):
    tip = (x + math.cos(heading) * length, y + math.sin(heading) * length)
    nx, ny = -math.sin(heading) * width, math.cos(heading) * width
    mid = (x + math.cos(heading) * length * 0.42, y + math.sin(heading) * length * 0.42)
    d.polygon([(x, y), (mid[0] + nx, mid[1] + ny), tip, (mid[0] - nx, mid[1] - ny)], fill=color)
    d.line([(x, y), tip], fill=tuple(int(c * 0.72) for c in color[:3]) + (255,), width=1)


def sprig(size, greens, leaves):
    """A leafy twig running up the cell, side twigs off it, leaves in pairs: airy, not a ball."""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    twigs = []
    for _ in range(5):
        x, y = size * rng.uniform(0.42, 0.58), size * 0.98
        a = -math.pi / 2 + rng.uniform(-0.55, 0.55)
        pts = [(x, y)]
        for _ in range(9):
            a += rng.uniform(-0.2, 0.2)
            x += math.cos(a) * size * 0.1
            y += math.sin(a) * size * 0.1
            pts.append((x, y))
        d.line(pts, fill=(50, 40, 30, 255), width=4)
        twigs.append(pts)
    for _ in range(leaves):
        pts = twigs[rng.randrange(len(twigs))]
        k = rng.randrange(2, len(pts))
        px, py = pts[k]
        x, y = px + rng.uniform(-size * 0.07, size * 0.07), py + rng.uniform(-size * 0.07, size * 0.07)
        if not (20 < x < size - 20 and 20 < y < size - 20):
            continue
        g = greens[rng.randrange(len(greens))]
        f = rng.uniform(0.66, 1.2)
        leaf(d, x, y, rng.uniform(0, math.tau), rng.uniform(34, 64), rng.uniform(11, 21), (int(g[0] * f), int(g[1] * f), int(g[2] * f), 255))
    return image


def ivy(size):
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for _ in range(8):
        x, y = rng.uniform(0, size), size
        a = -math.pi / 2
        pts = [(x, y)]
        while y > 0:
            a += rng.uniform(-0.35, 0.35)
            a = max(-math.pi * 0.85, min(-math.pi * 0.15, a))
            x += math.cos(a) * 34
            y += math.sin(a) * 34
            pts.append((x, y))
        d.line(pts, fill=(58, 46, 34, 255), width=3)
        for px, py in pts:
            for _ in range(2):
                ox, oy = px + rng.uniform(-30, 30), py + rng.uniform(-24, 24)
                if 26 < ox < size - 26 and 26 < oy < size - 26:
                    r = rng.uniform(14, 28)
                    g = rng.randint(54, 96)
                    c = (int(g * 0.56), g, int(g * 0.4), 255)
                    # a five-lobed ivy leaf
                    poly = []
                    start = rng.uniform(0, math.tau)
                    for k in range(10):
                        rad = r if k % 2 == 0 else r * 0.55
                        poly.append((ox + math.cos(start + k * math.tau / 10) * rad, oy + math.sin(start + k * math.tau / 10) * rad))
                    d.polygon(poly, fill=c)
    return image


def blade_cell(cell):
    t = np.linspace(1, 0, cell)[:, None, None]
    rgb = np.array([20, 30, 12])[None, None, :] * (1 - t) + np.array([98, 112, 52])[None, None, :] * t
    rgb = rgb * np.ones((cell, cell, 3)) * (0.78 + 0.42 * noise(cell, cell, 40))[:, :, None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full((cell, cell), 255.0)]).astype(np.uint8), "RGBA")


def frond(w, h):
    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    cx = w / 2
    d.line([(cx, h), (cx, 8)], fill=(52, 62, 30, 255), width=5)
    y = h - 18
    while y > 14:
        t = y / h
        reach = w * 0.47 * min(1, t * 1.25) * (0.35 + 0.65 * math.sin(math.pi * t) ** 0.5)
        for side in (-1, 1):
            g = rng.randint(58, 92)
            c = (int(g * 0.6), g, int(g * 0.32), 255)
            d.polygon([(cx, y + 5), (cx + side * reach * 0.55, y - 5), (cx + side * reach, y - 18), (cx + side * reach * 0.5, y - 15), (cx, y - 7)], fill=c)
        y -= 19
    return image


def foliage_atlas():
    """2 x 2: grass blade, fern frond; tree sprig, ivy."""
    cell = 1024
    atlas = Image.new("RGBA", (cell * 2, cell * 2), (0, 0, 0, 0))
    atlas.paste(blade_cell(cell), (0, 0))
    atlas.paste(frond(cell, cell), (cell, 0))
    atlas.paste(sprig(cell, [(52, 76, 40), (64, 90, 44), (42, 62, 32), (74, 96, 48)], 520), (0, cell))
    atlas.paste(ivy(cell), (cell, cell))
    atlas.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "Atlas_Foliage.png"))
    print("Atlas_Foliage")


def font(height):
    for name in ("georgiab.ttf", "timesbd.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(name, height)
        except OSError:
            continue
    return ImageFont.load_default()


def detail_atlas():
    """4 x 4 small things, cell (col, row) from the top left: 0,0 roller shutter; 1,0 plywood;
    2,0 door; 3,0 walk signal; 0,1 old shop sign; 1,1 tail and head lamps; 2,1 grille;
    3,1 tree grate; 0,2 manhole; 1,2 pole notices; 2,2 plate."""
    cell = 512
    atlas = Image.new("RGB", (cell * 4, cell * 4), (20, 20, 20))

    def put(col, row, image):
        atlas.paste(image.convert("RGB"), (col * cell, row * cell))

    # shutter
    g = noise(cell, cell, 5)
    img = Image.new("RGB", (cell, cell))
    d = ImageDraw.Draw(img)
    for y in range(0, cell, 24):
        band = 96 + (y // 24 % 2) * 12
        for x in range(0, cell, 8):
            v = band * (0.62 + 0.55 * g[y, x])
            d.rectangle([x, y, x + 8, y + 20], fill=(int(v), int(v * 0.97), int(v * 0.9)))
    put(0, 0, img)
    # plywood
    grain = np.asarray(Image.fromarray((np.random.default_rng(2).random((cell, 10)) * 255).astype(np.uint8)).resize((cell, cell), Image.BICUBIC), dtype=np.float32) / 255
    ply = np.array([126, 106, 80], dtype=np.float32)[None, None, :] * (0.5 + 0.3 * noise(cell, cell, 3) + 0.34 * grain)[:, :, None]
    ply *= (1 - 0.7 * np.clip(np.linspace(0, 1, cell)[:, None] - 0.6, 0, 1))[:, :, None]
    put(1, 0, Image.fromarray(np.clip(ply, 0, 255).astype(np.uint8), "RGB"))
    # door: paint, two panels
    door = np.array([44, 54, 50], dtype=np.float32)[None, None, :] * (0.7 + 0.5 * noise(cell, cell, 12))[:, :, None]
    img = Image.fromarray(np.clip(door, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    for y0, y1 in ((46, 214), (262, 466)):
        d.rectangle([76, y0, cell - 76, y1], outline=(20, 24, 22), width=7)
        d.rectangle([84, y0 + 8, cell - 84, y1 - 8], outline=(70, 82, 76), width=3)
    d.ellipse([cell - 60, 244, cell - 36, 268], fill=(150, 130, 80))
    put(2, 0, img)
    # walk signal: a dim dotted hand on black
    img = Image.new("RGB", (cell, cell), (10, 11, 10))
    d = ImageDraw.Draw(img)
    hand = [(160, 410), (150, 280), (118, 240), (146, 222), (178, 268), (190, 120), (222, 118), (232, 240), (250, 100), (284, 100), (288, 240), (312, 120), (344, 124), (336, 260), (372, 180), (402, 196), (352, 350), (340, 410)]
    mask = Image.new("L", (cell, cell), 0)
    ImageDraw.Draw(mask).polygon(hand, fill=255)
    m = np.asarray(mask)
    for y in range(90, 430, 14):
        for x in range(100, 420, 14):
            if m[y, x]:
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(60, 180, 96))
    put(3, 0, img)
    # sign: an old painted board, the paint gone in patches
    back = np.array([52, 58, 50], dtype=np.float32)[None, None, :] * (0.66 + 0.5 * noise(cell, cell, 9))[:, :, None]
    img = Image.fromarray(np.clip(back, 0, 255).astype(np.uint8), "RGB")
    text = Image.new("RGBA", (1400, 300), (0, 0, 0, 0))
    td = ImageDraw.Draw(text)
    face = font(180)
    td.text((30, 30), "HOLLIS & SON", font=face, fill=(190, 176, 134, 255))
    text = text.crop(text.getbbox()).resize((int(cell * 0.86), int(cell * 0.42)), Image.LANCZOS)
    keep = np.clip((noise(text.width, text.height, 18) - 0.28) * 5, 0, 1)
    text.putalpha(Image.fromarray((np.asarray(text.getchannel("A"), dtype=np.float32) * keep).astype(np.uint8)))
    img = img.convert("RGBA")
    img.alpha_composite(text, ((cell - text.width) // 2, (cell - text.height) // 2))
    put(0, 1, img)
    # lamps: head and tail in one cell
    img = Image.new("RGB", (cell, cell), (14, 14, 14))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, cell // 2, cell], fill=(150, 150, 140))
    d.rectangle([cell // 2, 0, cell, cell], fill=(92, 24, 22))
    put(1, 1, img.filter(ImageFilter.GaussianBlur(3)))
    # grille
    img = Image.new("RGB", (cell, cell), (16, 16, 16))
    d = ImageDraw.Draw(img)
    for y in range(20, cell, 44):
        d.rectangle([0, y, cell, y + 18], fill=(76, 76, 74))
    put(2, 1, img)
    # tree grate
    img = Image.new("RGB", (cell, cell), (18, 15, 12))
    d = ImageDraw.Draw(img)
    for r in range(70, 250, 34):
        d.ellipse([cell / 2 - r, cell / 2 - r, cell / 2 + r, cell / 2 + r], outline=(56, 48, 42), width=11)
    put(3, 1, img)
    # manhole
    img = Image.new("RGB", (cell, cell), (40, 38, 36))
    d = ImageDraw.Draw(img)
    d.ellipse([12, 12, cell - 12, cell - 12], fill=(46, 42, 38), outline=(24, 22, 20), width=10)
    for x in range(50, cell - 50, 34):
        for y in range(50, cell - 50, 34):
            if (x - cell / 2) ** 2 + (y - cell / 2) ** 2 < (cell / 2 - 50) ** 2:
                d.rectangle([x, y, x + 18, y + 18], fill=(66, 60, 54))
    put(0, 2, img)
    # notices stapled to a pole box
    img = Image.new("RGB", (cell, cell), (120, 120, 112))
    d = ImageDraw.Draw(img)
    for _ in range(9):
        x, y = rng.randint(0, cell - 120), rng.randint(0, cell - 160)
        tone = rng.choice([(196, 190, 170), (170, 150, 120), (140, 150, 150)])
        d.rectangle([x, y, x + rng.randint(80, 170), y + rng.randint(90, 180)], fill=tone)
    put(1, 2, img.filter(ImageFilter.GaussianBlur(1.2)))
    atlas.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "Atlas_Detail.png"))
    print("Atlas_Detail")


def shop_sign():
    """The shop's board: its own long texture, since an atlas cell can't hold words this wide.
    Painted letters on a dark board, most of the paint gone."""
    w, h = 1024, 96
    back = np.array([38, 44, 38], dtype=np.float32)[None, None, :] * (0.62 + 0.6 * noise(w, h, 22))[:, :, None]
    image = Image.fromarray(np.clip(back, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    text = Image.new("RGBA", (3000, 300), (0, 0, 0, 0))
    face = font(190)
    ImageDraw.Draw(text).text((20, 30), "HOLLIS & SON  HARDWARE", font=face, fill=(172, 158, 118, 255))
    text = text.crop(text.getbbox()).resize((int(w * 0.92), int(h * 0.62)), Image.LANCZOS)
    keep = np.clip((noise(text.width, text.height, 30) - 0.3) * 5, 0, 1)
    text.putalpha(Image.fromarray((np.asarray(text.getchannel("A"), dtype=np.float32) * keep).astype(np.uint8)))
    image.alpha_composite(text, ((w - text.width) // 2, (h - text.height) // 2))
    image.convert("RGB").save(os.path.join(OUT, "Sign_Shop.png"))
    print("Sign_Shop")


def main():
    bm.brick("BrickFineRed", [(122, 58, 42), (108, 52, 40), (136, 72, 52), (94, 48, 40)], (116, 108, 96), courses=36, per_course=12, mortar=1.5, soot=0.22)
    bm.brick("BrickFineBrown", [(102, 74, 58), (88, 64, 50), (116, 86, 64), (78, 60, 50)], (104, 98, 88), courses=36, per_course=12, mortar=1.5, soot=0.22)
    stone()
    board_concrete()
    paver()
    bark()
    paint("PaintWhite", (186, 182, 170), (70, 60, 50), 0.56, 0.5)
    paint("PaintDark", (46, 50, 50), (82, 58, 40), 0.56, 0.45)
    cloth()
    glass_atlas()
    road_atlas()
    foliage_atlas()
    detail_atlas()
    shop_sign()


main()
