"""Draws the facade and foliage atlases and the wall and road overlays into assets/textures/.

    python assets/textures/build_facades.py

The atlases are mapped by assets/blender/scripts/build_city_kit.py; the overlays
tile over parts as Roblox Textures (Config/Facades gives their studs per tile).
Everything is drawn at twice its final size and scaled down. Glass is a dark room seen through a reflection of the overcast
sky and skyline, so it reads as glass in the game's grey light. Requires Pillow
and numpy.
"""

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(7)
SEEDS = np.random.default_rng(7)

PLY = (120, 100, 76)


def noise(w, h, cells):
    """Smooth noise in 0..1: a few octaves of scaled-up random fields."""
    total = np.zeros((h, w), dtype=np.float32)
    weight = 0.0
    amp = 1.0
    for _ in range(4):
        cw, ch = max(2, int(cells)), max(2, int(cells * h / w))
        field = Image.fromarray((SEEDS.random((ch, cw)) * 255).astype(np.uint8))
        total += amp * np.asarray(field.resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
        weight += amp
        amp *= 0.5
        cells *= 2
    return total / weight


def over(base, layer):
    base.alpha_composite(layer)


def soft(size, draw_fn, radius):
    """A blurred layer, for shadows and stains. Colour stays dark on transparent."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(radius))


def glass(w, h, tone=0, room=None, reflect=0.6):
    """A pane: the room behind it, under a reflection of grey sky and dark skyline."""
    t = np.linspace(0, 1, h)[:, None, None]
    sky = (1 - t) * np.array([150, 158, 164]) + t * np.array([58, 64, 68]) + tone
    sky = sky * np.ones((h, w, 3))
    sky += (noise(w, h, 3)[:, :, None] - 0.5) * 34
    reflection = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # the far side of the street, reflected and out of focus
    line = int(h * rng.uniform(0.55, 0.72))

    def skyline(d):
        x = -w // 8
        while x < w:
            bw = int(w * rng.uniform(0.15, 0.4))
            d.rectangle([x, line - int(h * rng.uniform(0, 0.28)), x + bw, h], fill=(30, 33, 36, 130))
            x += bw

    over(reflection, soft((w, h), skyline, max(3, w // 26)))
    inside = Image.new("RGBA", (w, h), (17, 18, 20, 255))
    if room:
        room(inside)
    mix = np.asarray(inside, dtype=np.float32)[:, :, :3] * (1 - reflect)
    mix += np.asarray(reflection, dtype=np.float32)[:, :, :3] * reflect
    # a film of dirt
    dirt = noise(w, h, 8)[:, :, None]
    mix = mix * (0.86 + dirt * 0.2)
    out = np.dstack([np.clip(mix, 0, 255), np.full((h, w), 255, dtype=np.float32)])
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def curtains(image):
    w, h = image.size
    x = np.arange(w)
    folds = 0.72 + 0.28 * np.sin(x * 0.11 + rng.uniform(0, 6)) * np.sin(x * 0.037)
    cloth = np.array([118, 104, 86])[None, None, :] * folds[None, :, None] * np.ones((h, w, 3))
    pixels = np.asarray(image).copy()
    edge = int(w * rng.uniform(0.3, 0.46))
    pixels[:, :edge, :3] = cloth[:, :edge]
    pixels[:, w - edge // 2 :, :3] = cloth[:, w - edge // 2 :]
    image.paste(Image.fromarray(pixels, "RGBA"))


def blinds(image):
    w, h = image.size
    d = ImageDraw.Draw(image)
    drop = int(h * rng.uniform(0.3, 0.8))
    for y in range(0, drop, max(4, h // 34)):
        d.rectangle([0, y, w, y + max(2, h // 60)], fill=(150, 146, 134, 255))
    d.rectangle([0, drop, w, drop + max(3, h // 50)], fill=(96, 92, 84, 255))


def crack_lines(layer, box, count):
    """Fine fractures from an impact point; two rings of them."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(layer)
    cx, cy = rng.uniform(x0 + (x1 - x0) * 0.3, x1 - (x1 - x0) * 0.3), rng.uniform(y0 + (y1 - y0) * 0.3, y1 - (y1 - y0) * 0.3)
    rays = []
    for _ in range(count):
        angle = rng.uniform(0, math.tau)
        px, py = cx, cy
        points = [(px, py)]
        for _ in range(rng.randint(3, 5)):
            step = rng.uniform(0.1, 0.3) * (x1 - x0)
            angle += rng.uniform(-0.28, 0.28)
            px = min(x1, max(x0, px + math.cos(angle) * step))
            py = min(y1, max(y0, py + math.sin(angle) * step))
            points.append((px, py))
        rays.append(points)
        d.line(points, fill=(205, 212, 216, 170), width=2)
    for a, b in zip(rays, rays[1:]):
        if len(a) > 1 and len(b) > 1:
            d.line([a[1], b[1]], fill=(205, 212, 216, 110), width=1)


def shattered(layer, box):
    """Most of the pane gone: a jagged hole with shards left in the frame."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy = x0 + w * rng.uniform(0.35, 0.65), y0 + h * rng.uniform(0.35, 0.6)
    hole = []
    for k in range(13):
        a = k * math.tau / 13
        r = rng.uniform(0.2, 0.46)
        hole.append((cx + math.cos(a) * r * w, cy + math.sin(a) * r * h))
    d = ImageDraw.Draw(layer)
    d.polygon(hole, fill=(9, 9, 10, 255))
    d.line(hole + hole[:1], fill=(196, 204, 208, 150), width=2)
    crack_lines(layer, box, 6)


def plywood(w, h):
    """Weathered sheets of plywood with grain and a seam."""
    grain = noise(w, h, 3)
    streaks = np.asarray(Image.fromarray((SEEDS.random((h, 6)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
    shade = (0.62 + 0.3 * grain + 0.14 * streaks)[:, :, None]
    rgb = np.array(PLY)[None, None, :] * shade
    image = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full((h, w), 255.0)]).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(image)
    seam = int(h * rng.uniform(0.4, 0.6))
    d.line([(0, seam), (w, seam + rng.randint(-3, 3))], fill=(44, 34, 26, 255), width=max(2, h // 90))
    for nx, ny in ((0.06, 0.06), (0.94, 0.06), (0.06, 0.94), (0.94, 0.94), (0.5, 0.05), (0.5, 0.95)):
        r = max(1, w // 110)
        d.ellipse([w * nx - r, h * ny - r, w * nx + r, h * ny + r], fill=(38, 36, 34, 255))
    return image


def curtain_wall():
    pane = 512  # 12 x 12 studs (one floor); 4 x 4 panes
    side = pane * 4
    image = glass(side, side, 0, None, 0.7)
    t = noise(side, side, 2)[:, :, None]
    pixels = np.asarray(image).astype(np.float32).copy()
    pixels[:, :, :3] *= 0.74 + t * 0.4
    for row in range(4):
        for col in range(4):
            box = (col * pane, row * pane)
            f = rng.uniform(0.88, 1.12)  # each pane sits at its own slight angle
            pixels[box[1] : box[1] + pane, box[0] : box[0] + pane, :3] *= f
    image = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(image)
    for row in range(4):
        y = row * pane
        d.rectangle([0, y, side, y + 96], fill=(38, 40, 43, 255))  # spandrel at each floor
        d.rectangle([0, y + 96, side, y + 104], fill=(60, 62, 65, 255))
    for col in range(5):
        x = col * pane
        d.rectangle([x - 7, 0, x + 7, side], fill=(60, 62, 65, 255))
    ImageDraw.Draw(image).rectangle([pane + 8, pane * 2 + 106, pane * 2 - 8, pane * 3], fill=(11, 11, 12, 255))
    crack_lines(image, (pane * 3 + 12, pane + 110, pane * 4 - 12, pane * 2 - 4), 12)
    save(image, "Facade_Glass.png")


def font(height):
    for name in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, height)
        except OSError:
            continue
    return ImageFont.load_default()


def cell_box(col, row, cell=512):
    return (col * cell, row * cell, col * cell + cell, row * cell + cell)


def plain(w, h, tone, amount=0.3, cells=6):
    n = noise(w, h, cells)[:, :, None]
    rgb = np.array(tone, dtype=np.float32)[None, None, :] * (1 - amount / 2 + amount * n)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full((h, w), 255.0)]).astype(np.uint8), "RGBA")


def shutter(w, h):
    grime = noise(w, h, 5)
    image = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    d = ImageDraw.Draw(image)
    for y in range(0, h, 26):
        band = 104 + (y // 26 % 2) * 14
        for x in range(0, w, 8):
            v = band * (0.7 + 0.45 * grime[min(y, h - 1), x])
            d.rectangle([x, y, x + 8, y + 22], fill=(int(v), int(v), int(v * 0.96), 255))
    return image


def atlas():
    """Facade kit atlas, 4 x 4 cells. assets/blender/scripts/build_city_kit.py maps UVs onto these.
    Panes are smooth and metallic, so the engine reflects the real sky in them as the camera
    moves: nothing is painted on them but a little dirt."""
    cell = 512
    side = cell * 4
    color = Image.new("RGBA", (side, side), (0, 0, 0, 255))
    rough = Image.new("L", (side, side), 230)
    metal = Image.new("L", (side, side), 0)
    dr, dm = ImageDraw.Draw(rough), ImageDraw.Draw(metal)
    panes = [(0, 0, (58, 64, 68)), (1, 0, (46, 50, 54)), (2, 0, (30, 33, 36))]
    for col, row, tone in panes:
        color.paste(plain(cell, cell, tone, 0.1, 6), (col * cell, row * cell))
        dr.rectangle(cell_box(col, row), fill=22)
        dm.rectangle(cell_box(col, row), fill=190)
    # blinds and curtains behind the pane: duller, the cloth showing through
    color.paste(plain(cell, cell, (84, 80, 72), 0.14, 6), (3 * cell, 0))
    blinded = ImageDraw.Draw(color)
    for y in range(0, cell, 18):
        blinded.line([(3 * cell, y), (4 * cell, y)], fill=(52, 50, 46, 255), width=3)
    dr.rectangle(cell_box(3, 0), fill=70)
    dm.rectangle(cell_box(3, 0), fill=120)
    x = np.arange(cell)
    folds = 0.74 + 0.26 * np.sin(x * 0.11) * np.sin(x * 0.037)
    cloth = np.array([84, 74, 62])[None, None, :] * folds[None, :, None] * np.ones((cell, cell, 3))
    color.paste(Image.fromarray(np.dstack([cloth, np.full((cell, cell), 255.0)]).astype(np.uint8), "RGBA"), (0, cell))
    dr.rectangle(cell_box(0, 1), fill=80)
    dm.rectangle(cell_box(0, 1), fill=110)
    color.paste(plain(cell, cell, (158, 152, 138), 0.3, 10), (0, 2 * cell))  # precast stone
    color.paste(plain(cell, cell, (48, 50, 52), 0.2, 8), (cell, 2 * cell))  # frame paint
    color.paste(plain(cell, cell, (200, 196, 186), 0.2, 8), (2 * cell, 2 * cell))  # white trim
    dr.rectangle(cell_box(1, 2), fill=130)
    dr.rectangle(cell_box(2, 2), fill=150)
    color.paste(shutter(cell, cell), (3 * cell, 2 * cell))
    dr.rectangle(cell_box(3, 2), fill=170)
    save(color, "Atlas_Facade_Color.png")
    save(rough.convert("RGBA"), "Atlas_Facade_Rough.png")
    save(metal.convert("RGBA"), "Atlas_Facade_Metal.png")


def crack_star():
    """Where a round hit a pane: fine fractures out of a small crushed spot, two rings
    joining them, on transparent. A Decal, drawn large and scaled down so the lines stay thin."""
    side = 2048
    image = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    cx, cy = side / 2, side / 2
    rays = []
    for k in range(17):
        angle = k * math.tau / 17 + rng.uniform(-0.12, 0.12)
        px, py = cx, cy
        points = [(px, py)]
        reach = rng.uniform(0.34, 0.49) * side
        for j in range(7):
            step = reach / 7
            angle += rng.uniform(-0.1, 0.1)
            px += math.cos(angle) * step
            py += math.sin(angle) * step
            points.append((px, py))
        rays.append(points)
        d.line(points, fill=(232, 238, 240, 225), width=rng.choice([2, 3, 3, 4]))
    for ring in (2, 4):
        for a, b in zip(rays, rays[1:] + rays[:1]):
            if rng.random() < 0.72:
                d.line([a[ring], b[ring]], fill=(226, 232, 234, 170), width=2)
    for _ in range(30):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(4, 40)
        d.line([(cx, cy), (cx + math.cos(a) * r, cy + math.sin(a) * r)], fill=(240, 244, 246, 240), width=3)
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(246, 248, 248, 250))
    save(image, "Crack_Star.png", 2)


def leaf_cluster(size, greens, count):
    """A spray of leaves on transparent, for tree cards."""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    twig = (54, 44, 34, 255)
    cx, cy = size / 2, size / 2
    for _ in range(9):
        a = rng.uniform(0, math.tau)
        d.line([(cx, cy), (cx + math.cos(a) * size * 0.42, cy + math.sin(a) * size * 0.42)], fill=twig, width=3)
    for _ in range(count):
        a = rng.uniform(0, math.tau)
        r = (rng.random() ** 0.6) * size * 0.47
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        heading = rng.uniform(0, math.tau)
        length, width = rng.uniform(26, 50), rng.uniform(10, 20)
        tip = (x + math.cos(heading) * length, y + math.sin(heading) * length)
        tail = (x - math.cos(heading) * length * 0.5, y - math.sin(heading) * length * 0.5)
        nx, ny = -math.sin(heading) * width, math.cos(heading) * width
        g = greens[rng.randrange(len(greens))]
        f = rng.uniform(0.7, 1.15)
        d.polygon([tail, (x + nx, y + ny), tip, (x - nx, y - ny)], fill=(int(g[0] * f), int(g[1] * f), int(g[2] * f), 255))
    return image


def frond(w, h):
    """A fern frond pointing up the cell: paired leaflets on a stem, tapering to the tip."""
    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    cx = w / 2
    d.line([(cx, h), (cx, 6)], fill=(58, 70, 36, 255), width=5)
    y = h - 14
    while y > 10:
        t = y / h
        reach = w * 0.48 * math.sin(math.pi * min(1, t * 1.02)) ** 0.7
        for side in (-1, 1):
            g = rng.randint(70, 104)
            d.polygon(
                [(cx, y + 8), (cx + side * reach * 0.5, y - 10), (cx + side * reach, y - 28), (cx + side * reach * 0.45, y - 22), (cx, y - 6)],
                fill=(int(g * 0.62), g, int(g * 0.34), 255),
            )
        y -= 15
    return image


def foliage():
    """Foliage atlas, 2 x 2 cells: grass blade, fern frond, two leaf sprays."""
    cell = 1024
    color = Image.new("RGBA", (cell * 2, cell * 2), (0, 0, 0, 0))
    t = np.linspace(1, 0, cell)[:, None, None]
    blade = np.array([26, 36, 16])[None, None, :] * (1 - t) + np.array([92, 112, 50])[None, None, :] * t
    blade = blade * np.ones((cell, cell, 3)) * (0.8 + 0.4 * noise(cell, cell, 40))[:, :, None]
    color.paste(Image.fromarray(np.dstack([np.clip(blade, 0, 255), np.full((cell, cell), 255.0)]).astype(np.uint8), "RGBA"), (0, 0))
    color.paste(frond(cell, cell), (cell, 0))
    oak = [(54, 78, 40), (66, 92, 46), (44, 66, 34), (78, 100, 50)]
    color.paste(leaf_cluster(cell, oak, 1500), (0, cell))
    color.paste(leaf_cluster(cell, [(60, 84, 42), (48, 72, 40), (86, 104, 54)], 1250), (cell, cell))
    save(color, "Atlas_Foliage_Color.png")


def weathering():
    """Water and soot stains down a wall (one tile is the wall's full height), no plants."""
    size = 2048
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    def streaks(d):
        for _ in range(70):
            x, width = rng.uniform(0, size), rng.uniform(14, 90)
            top = rng.uniform(-40, size * 0.35)
            d.polygon(
                [(x, top), (x + width, top), (x + width * 0.5, top + rng.uniform(300, 1100))],
                fill=(14, 13, 11, rng.randint(26, 70)),
            )

    over(image, soft(image.size, streaks, 16))

    def foot(d):  # damp rising from the ground
        for x in range(0, size, 80):
            d.rectangle([x, size - rng.uniform(40, 170), x + 90, size], fill=(16, 16, 12, 70))

    over(image, soft(image.size, foot, 28))
    save(image, "Overlay_Weathering.png")


def road(name, along_u):
    """Worn road markings and cracks; one tile is 40 studs of road across its full width."""
    side = 1024
    paint = Image.new("L", (side, side), 0)
    d = ImageDraw.Draw(paint)
    for edge in (0.07, 0.93):
        d.rectangle([0, side * edge - 5, side, side * edge + 5], fill=150)
    centre = Image.new("L", (side, side), 0)
    cd = ImageDraw.Draw(centre)
    for offset in (-20, 20):  # double solid centre line
        cd.rectangle([0, side * 0.5 + offset - 7, side, side * 0.5 + offset + 7], fill=185)
    wear = noise(side, side, 40)
    keep = np.clip((wear - 0.3) * 4, 0, 1)
    image = np.zeros((side, side, 4), dtype=np.float32)
    white = np.asarray(paint, dtype=np.float32) * keep
    yellow = np.asarray(centre, dtype=np.float32) * keep
    image[:, :, :3] = np.array([198, 194, 180])
    image[yellow > 0, :3] = np.array([192, 164, 84])
    image[:, :, 3] = np.maximum(white, yellow)
    out = Image.fromarray(image.astype(np.uint8), "RGBA")
    tar = ImageDraw.Draw(out)
    for _ in range(9):  # sealed cracks
        x, y = rng.uniform(0, side), rng.uniform(0, side)
        points = [(x, y)]
        for _ in range(rng.randint(5, 9)):
            x += rng.uniform(-80, 80)
            y += rng.uniform(-50, 50)
            points.append((x, y))
        tar.line(points, fill=(14, 14, 15, 170), width=rng.randint(2, 4))

    def patch(d2):
        px, py = rng.uniform(80, 600), rng.uniform(120, 680)
        d2.rectangle([px, py, px + 260, py + 160], fill=(22, 22, 24, 70))

    over(out, soft(out.size, patch, 2))
    if not along_u:
        out = out.rotate(90)
    save(out, name, 2)


def crosswalk():
    """Worn zebra bars, across the road's width; one tile is the whole crossing."""
    side = 1024
    alpha = Image.new("L", (side, side), 0)
    d = ImageDraw.Draw(alpha)
    bars = 10
    for k in range(bars):
        x0 = (k + 0.2) * side / bars
        d.rectangle([x0, 30, x0 + side / bars * 0.56, side - 30], fill=225)
    keep = np.clip((noise(side, side, 34) - 0.26) * 5, 0, 1)
    pixels = np.zeros((side, side, 4), dtype=np.float32)
    pixels[:, :, :3] = np.array([204, 200, 188])
    pixels[:, :, 3] = np.asarray(alpha, dtype=np.float32) * keep
    save(Image.fromarray(pixels.astype(np.uint8), "RGBA"), "Crosswalk.png", 1)


def save(image, name, scale=2):
    w, h = image.size
    image.resize((w // scale, h // scale), Image.LANCZOS).save(os.path.join(OUT, name))


atlas()
foliage()
curtain_wall()
weathering()
road("Road_AlongU.png", True)
road("Road_AlongV.png", False)
crosswalk()
crack_star()
print("textures written to", OUT)
