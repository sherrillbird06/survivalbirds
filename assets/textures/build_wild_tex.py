"""Paints the wild kit's textures, to the benchmark street's standard.

    python assets/textures/build_wild_tex.py

Atlas_Wild.png is 3 x 3 cells of alpha-cut foliage (build_wild.py maps them by CELLS): fern frond,
oak sprig, spruce bough; birch sprig, ivy, grass clump; leaf litter, moss and twigs, bramble.
Each sprig is lit from above and dark where leaves crowd, so stacked cards read as a mass with
depth. Colours outside the leaves take their average so edges don't fringe when filtered.

ForestFloor_* is a tiling PBR set for the terrain: soil under a real layer of painted leaves,
twigs and moss, so the ground stops smearing when you stand on it.
"""

import math
import os
import sys
import random

import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wild")
CELL = 1024
rng = random.Random(1919)


def leaf(d, x, y, heading, length, width, color):
    tip = (x + math.cos(heading) * length, y + math.sin(heading) * length)
    nx, ny = -math.sin(heading) * width, math.cos(heading) * width
    mid = (x + math.cos(heading) * length * 0.42, y + math.sin(heading) * length * 0.42)
    d.polygon([(x, y), (mid[0] + nx, mid[1] + ny), tip, (mid[0] - nx, mid[1] - ny)], fill=color)
    d.line([(x, y), tip], fill=tuple(int(c * 0.72) for c in color[:3]) + (255,), width=1)


def shaded(base, y, size, dark):
    """Lit from above: leaves low on the card, and those drawn first, are darker."""
    light = 1.16 - 0.5 * (y / size) - dark
    jitter = rng.uniform(0.82, 1.14)
    return tuple(max(6, min(255, int(c * light * jitter))) for c in base) + (255,)


def fern():
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    cx = CELL / 2
    y = CELL * 0.985
    index = 0
    while y > CELL * 0.03:
        t = 1 - y / CELL
        reach = CELL * 0.46 * (math.sin(min(1, t * 0.9 + 0.1) * math.pi) ** 0.75) * (1 - t * 0.2)
        for side in (-1, 1):
            shade = 0.3 if index % 2 else 0.12
            angle = -math.pi / 2 + side * (math.pi / 2 - 0.28 - t * 0.25)
            steps = max(3, int(reach / 15))
            for k in range(steps):
                s = (k + 0.5) / steps
                px = cx + math.cos(angle) * reach * s
                py = y + math.sin(angle) * reach * s
                size = (1 - s * 0.74) * max(13, reach * 0.17)
                g = rng.randint(54, 88)
                c = shaded((int(g * 0.62), g, int(g * 0.34)), 0, CELL, shade + s * 0.14)
                leaf(d, px, py, angle + side * 0.95, size, size * 0.2, c)
                leaf(d, px, py, angle - side * 0.95, size, size * 0.2, c)
            d.line([(cx, y), (cx + math.cos(angle) * reach, y + math.sin(angle) * reach)], fill=(44, 50, 26, 255), width=3)
        y -= 25
        index += 1
    d.line([(cx, CELL), (cx, CELL * 0.03)], fill=(52, 54, 30, 255), width=6)
    return image


def sprig(greens, leaves, width, length):
    """Twigs running up the card with leaves in crowds along them: airy, not a ball."""
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    twigs = []
    for _ in range(7):
        x, y = CELL * rng.uniform(0.38, 0.62), CELL * 0.98
        a = -math.pi / 2 + rng.uniform(-0.7, 0.7)
        pts = [(x, y)]
        for _ in range(9):
            a += rng.uniform(-0.22, 0.22)
            x += math.cos(a) * CELL * 0.1
            y += math.sin(a) * CELL * 0.1
            pts.append((x, y))
        d.line(pts, fill=(46, 37, 28, 255), width=4)
        twigs.append(pts)
    for n in range(leaves):
        pts = twigs[rng.randrange(len(twigs))]
        k = rng.randrange(2, len(pts))
        px, py = pts[k]
        x, y = px + rng.uniform(-CELL * 0.08, CELL * 0.08), py + rng.uniform(-CELL * 0.08, CELL * 0.08)
        if not (24 < x < CELL - 24 and 24 < y < CELL - 24):
            continue
        g = greens[rng.randrange(len(greens))]
        # the first leaves drawn end up underneath, so they're the shadow side of the clump
        c = shaded(g, y, CELL, 0.34 * (1 - n / leaves))
        leaf(d, x, y, rng.uniform(0, math.tau), rng.uniform(*length), rng.uniform(*width), c)
    return image


def bough():
    """A spruce bough seen side on: a limb with hanging curtains of needle sprays."""
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    y0 = CELL * 0.12
    x = CELL * 0.03
    points = []
    while x < CELL * 0.97:
        t = x / CELL
        points.append((x, y0 + t * t * CELL * 0.26))
        x += CELL * 0.03
    d.line(points, fill=(44, 36, 28, 255), width=8)
    for px, py in points:
        t = px / CELL
        for side_drop in range(3):
            length = (CELL * 0.62) * (1 - t * 0.55) * rng.uniform(0.55, 1.0)
            a = math.pi / 2 + rng.uniform(-0.22, 0.32)
            sx, sy = px, py
            steps = int(length / 14)
            for k in range(steps):
                s = k / steps
                sx += math.cos(a) * 14
                sy += math.sin(a) * 14
                if not (8 < sx < CELL - 8 and 8 < sy < CELL - 8):
                    break
                g = rng.randint(44, 78)
                base = (int(g * 0.55), g, int(g * 0.5))
                c = shaded(base, sy, CELL, 0.12 + side_drop * 0.08)
                for side in (-1, 1):
                    needle = (1 - s * 0.55) * rng.uniform(20, 34)
                    h = a + side * rng.uniform(0.5, 0.95)
                    d.line([(sx, sy), (sx + math.cos(h) * needle, sy + math.sin(h) * needle)], fill=c, width=3)
            d.line([(px, py), (sx, sy)], fill=(40, 42, 28, 255), width=2)
    return image


def ivy():
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for _ in range(9):
        x, y = rng.uniform(0, CELL), CELL
        a = -math.pi / 2
        pts = [(x, y)]
        while y > 0:
            a = max(-math.pi * 0.85, min(-math.pi * 0.15, a + rng.uniform(-0.35, 0.35)))
            x += math.cos(a) * 34
            y += math.sin(a) * 34
            pts.append((x, y))
        d.line(pts, fill=(54, 42, 30, 255), width=3)
        for px, py in pts:
            for _ in range(2):
                ox, oy = px + rng.uniform(-30, 30), py + rng.uniform(-24, 24)
                if 26 < ox < CELL - 26 and 26 < oy < CELL - 26:
                    r = rng.uniform(14, 28)
                    g = rng.randint(50, 90)
                    c = (int(g * 0.56), g, int(g * 0.4), 255)
                    start = rng.uniform(0, math.tau)
                    d.polygon(
                        [
                            (
                                ox + math.cos(start + k * math.tau / 10) * (r if k % 2 == 0 else r * 0.55),
                                oy + math.sin(start + k * math.tau / 10) * (r if k % 2 == 0 else r * 0.55),
                            )
                            for k in range(10)
                        ],
                        fill=c,
                    )
    return image


def grass():
    """A clump of blades from a tight base, some gone to seed, some dead and straw coloured."""
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for _ in range(190):
        x = CELL * (0.5 + rng.gauss(0, 0.13))
        y = CELL * 0.995
        a = -math.pi / 2 + rng.gauss(0, 0.2)
        bend = rng.uniform(-0.05, 0.05) + (x / CELL - 0.5) * 0.08
        height = CELL * rng.uniform(0.45, 0.96)
        step = height / 12
        dead = rng.random() < 0.2
        g = rng.randint(60, 104)
        low = (int(g * 0.78), int(g * 0.72), int(g * 0.4)) if dead else (int(g * 0.62), g, int(g * 0.36))
        width = rng.uniform(5, 11)
        for k in range(12):
            s = k / 12
            nx, ny = x + math.cos(a) * step, y + math.sin(a) * step
            light = 0.46 + 0.7 * s
            c = tuple(int(v * light) for v in low) + (255,)
            d.line([(x, y), (nx, ny)], fill=c, width=max(1, int(width * (1 - s * 0.9))))
            x, y = nx, ny
            a += bend
    return image


def litter_on(d, size, count, wrap=False, scale=1.0, dim=1.0):
    """Dead leaves lying flat in layers: browned oak, grey old ones, a few still yellow."""
    for n in range(count):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        heading = rng.uniform(0, math.tau)
        length = rng.uniform(20, 46) * scale
        width = length * rng.uniform(0.28, 0.42)
        kind = rng.random()
        if kind < 0.5:
            base = (rng.randint(82, 112), rng.randint(58, 76), rng.randint(36, 46))
        elif kind < 0.84:
            base = (rng.randint(58, 76), rng.randint(50, 62), rng.randint(40, 50))
        else:
            base = (rng.randint(116, 136), rng.randint(96, 112), rng.randint(52, 62))
        fade = (0.62 + 0.38 * n / count) * dim
        c = tuple(int(v * fade) for v in base) + (255,)
        for ox, oy in ((0, 0), (size, 0), (-size, 0), (0, size), (0, -size)) if wrap else ((0, 0),):
            leaf(d, x + ox, y + oy, heading, length, width, c)


def litter():
    """A loose drift of leaves that fades out at its edges, for a card lying on the ground."""
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    litter_on(d, CELL, 900)
    for _ in range(14):
        x, y = rng.uniform(100, CELL - 100), rng.uniform(100, CELL - 100)
        a = rng.uniform(0, math.tau)
        length = rng.uniform(90, 300)
        d.line([(x, y), (x + math.cos(a) * length, y + math.sin(a) * length)], fill=(42, 34, 26, 255), width=rng.randint(4, 9))
    mask = np.asarray(image.getchannel("A"), dtype=np.float32)
    ys, xs = np.mgrid[0:CELL, 0:CELL]
    r = np.hypot(xs - CELL / 2, ys - CELL / 2) / (CELL / 2)
    noise = np.random.default_rng(3).random((CELL // 16, CELL // 16))
    noise = np.asarray(Image.fromarray((noise * 255).astype(np.uint8)).resize((CELL, CELL), Image.BICUBIC), dtype=np.float32) / 255
    keep = r + (noise - 0.5) * 0.7 < 0.8
    image.putalpha(Image.fromarray((mask * keep).astype(np.uint8)))
    return image


def moss_twigs():
    """A cushion of moss, lumpy and bright where the light catches it, broken by dead twigs."""
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for n in range(5200):
        a, r = rng.uniform(0, math.tau), rng.random() ** 0.6 * CELL * 0.46
        x, y = CELL / 2 + math.cos(a) * r * rng.uniform(0.86, 1.1), CELL / 2 + math.sin(a) * r * rng.uniform(0.86, 1.1)
        g = rng.randint(58, 100)
        fade = 0.55 + 0.45 * n / 5200
        c = (int(g * 0.66 * fade), int(g * fade), int(g * 0.34 * fade), 255)
        s = rng.uniform(4, 13)
        d.ellipse([x - s, y - s, x + s, y + s], fill=c)
    for _ in range(9):
        x, y = rng.uniform(150, CELL - 150), rng.uniform(150, CELL - 150)
        a = rng.uniform(0, math.tau)
        length = rng.uniform(100, 330)
        d.line([(x, y), (x + math.cos(a) * length, y + math.sin(a) * length)], fill=(44, 34, 26, 255), width=rng.randint(4, 10))
    return image


def bramble():
    """Arching dark stems with sparse leaves: what grows over everything left alone."""
    image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    for _ in range(11):
        x = CELL * rng.uniform(0.25, 0.75)
        y = CELL * 0.99
        a = -math.pi / 2 + rng.uniform(-0.75, 0.75)
        pts = [(x, y)]
        for _ in range(16):
            a += (0.09 if math.cos(a) > 0 else -0.09) + rng.uniform(-0.05, 0.05)
            x += math.cos(a) * 58
            y += math.sin(a) * 58
            pts.append((x, y))
        d.line(pts, fill=(52, 34, 34, 255), width=6)
        for px, py in pts[2:]:
            if rng.random() < 0.8 and 40 < px < CELL - 40 and 40 < py < CELL - 40:
                g = rng.randint(46, 84)
                c = shaded((int(g * 0.62), g, int(g * 0.42)), py, CELL, rng.uniform(0, 0.2))
                leaf(d, px, py, rng.uniform(0, math.tau), rng.uniform(44, 74), rng.uniform(15, 25), c)
    return image


def atlas():
    oak = [(50, 68, 34), (62, 80, 38), (42, 58, 30), (72, 84, 42)]
    birch = [(82, 92, 44), (96, 102, 48), (70, 82, 40), (110, 108, 52)]
    cells = [
        [fern(), sprig(oak, 760, (12, 22), (34, 62)), bough()],
        [sprig(birch, 620, (10, 17), (26, 46)), ivy(), grass()],
        [litter(), moss_twigs(), bramble()],
    ]
    image = Image.new("RGBA", (CELL * 3, CELL * 3), (0, 0, 0, 0))
    for row, line in enumerate(cells):
        for column, cell in enumerate(line):
            # each cell is cleared to its own square, so nothing bleeds into its neighbour
            image.paste(cell, (column * CELL, row * CELL))
    image = image.resize((1024, 1024), Image.LANCZOS)
    pixels = np.asarray(image, dtype=np.float32).copy()
    solid = pixels[:, :, 3] > 40
    pixels[~solid, :3] = pixels[solid][:, :3].mean(axis=0)
    pixels[:, :, 3] = np.where(pixels[:, :, 3] > 90, 255, 0)
    Image.fromarray(pixels.astype(np.uint8), "RGBA").save(os.path.join(OUT, "Atlas_Wild.png"))
    print("Atlas_Wild")


def fractal(size, seed, cells):
    local = np.random.default_rng(seed)
    out = np.zeros((size, size), dtype=np.float32)
    amp, total = 1.0, 0.0
    for c in cells:
        n = local.random((c, c))
        n = np.vstack([n, n[:1]])
        n = np.hstack([n, n[:, :1]])
        step = size // c
        big = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((step * (c + 1), step * (c + 1)), Image.BICUBIC), dtype=np.float32) / 255
        out += big[:size, :size] * amp
        total += amp
        amp *= 0.6
    return out / total


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5) * 255


FLOOR_LIFT = 2.05


def forest_floor():
    size = 1024
    soil = fractal(size, 11, (8, 32, 128, 256))
    color = np.array([46, 38, 30], dtype=np.float32)[None, None, :] * (0.55 + 0.9 * soil)[:, :, None]
    base = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(base)
    litter_on(d, size, 5200, wrap=True, scale=0.55, dim=0.58)
    # twigs, wrapped so the tile has no seam
    for _ in range(46):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        a = rng.uniform(0, math.tau)
        length = rng.uniform(30, 170)
        tone = rng.randint(28, 52)
        width = rng.randint(2, 6)
        for ox, oy in ((0, 0), (size, 0), (-size, 0), (0, size), (0, -size)):
            d.line([(x + ox, y + oy), (x + ox + math.cos(a) * length, y + oy + math.sin(a) * length)], fill=(tone, int(tone * 0.8), int(tone * 0.62), 255), width=width)
    pixels = np.asarray(base.convert("RGB"), dtype=np.float32).copy()
    # moss creeping across it in patches, and damp dark soil showing through in others
    patches = fractal(size, 12, (4, 8, 32, 128))
    moss = np.clip((patches - 0.56) * 7, 0, 1)[:, :, None] * (0.5 + 0.8 * fractal(size, 15, (128, 256))[:, :, None])
    fine = fractal(size, 13, (128, 256))[:, :, None]
    pixels = pixels * (1 - moss * 0.85) + np.array([58, 72, 36], dtype=np.float32) * (0.6 + 0.8 * fine) * moss * 0.85
    bare = np.clip((0.42 - fractal(size, 14, (4, 16, 64))) * 9, 0, 1)[:, :, None]
    pixels = pixels * (1 - bare * 0.75) + color * bare * 0.75
    # lifted to real leaf-litter brown: the terrain tints it near white (WorldLook), and a floor
    # this dark went black underfoot and blew out to white against the fog
    Image.fromarray(np.clip(pixels * FLOOR_LIFT, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, "ForestFloor_Color.png"))
    luma = pixels.mean(axis=2) / 255
    height = luma * 0.8 + fine[:, :, 0] * 0.3 + moss[:, :, 0] * 0.25
    Image.fromarray(normal_from(height, 5.0).astype(np.uint8), "RGB").save(os.path.join(OUT, "ForestFloor_Normal.png"))
    rough = 0.9 - 0.12 * bare[:, :, 0]
    Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(OUT, "ForestFloor_Rough.png"))
    print("ForestFloor")


def main():
    os.makedirs(OUT, exist_ok=True)
    if "--floor" not in sys.argv:
        atlas()
    forest_floor()


if __name__ == "__main__":
    main()
