"""The AFTERGROWTH logo as image lettering: our own condensed stencil capitals (no font file),
chipped and scratched with a fixed seed. Writes assets/export/ui/logo_aftergrowth.png.

Run: python tools/make_logo.py
"""

from pathlib import Path
import random

from PIL import Image, ImageChops, ImageDraw

WORD = "AFTERGROWTH"
COLOR = (206, 203, 194)
SIZE = (1024, 160)  # Roblox keeps images up to 1024 wide
SCALE = 4  # supersampling
H = 16.0  # cap height in grid units
T = 3.0  # stroke
C = 2.2  # corner chamfer
BRIDGE = 0.7  # stencil gap
TRACK = 1.7  # space between letters


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def octagon(x0, y0, x1, y1, c):
    return [
        (x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
        (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c),
    ]  # fmt: skip


def ring(w):
    return [octagon(0, 0, w, H, C)], [octagon(T, T, w - T, H - T, C * 0.45)]


def glyph(ch):
    """width, filled polygons, cut polygons"""
    mid = H * 0.44
    if ch == "A":
        w = 10.0
        fill = [[(0, H), (0, C), (C, 0), (w - C, 0), (w, C), (w, H), (w - T, H),
                 (w - T, T), (T, T), (T, H)], rect(T, H * 0.56, w - T, H * 0.56 + T)]  # fmt: skip
        return w, fill, [rect(w / 2 - BRIDGE / 2, -1, w / 2 + BRIDGE / 2, T)]
    if ch in "EF":
        w = 8.6
        fill = [rect(0, 0, T, H), rect(0, 0, w, T), rect(0, mid, w - 1.2, mid + T)]
        if ch == "E":
            fill.append(rect(0, H - T, w, H))
        return w, fill, [rect(T, -1, T + BRIDGE, H + 1)]
    if ch == "T":
        w = 9.4
        fill = [rect(0, 0, w, T), rect(w / 2 - T / 2, 0, w / 2 + T / 2, H)]
        return w, fill, [rect(0, T, w, T + BRIDGE)]
    if ch == "H":
        w = 9.8
        fill = [rect(0, 0, T, H), rect(w - T, 0, w, H), rect(0, mid, w, mid + T)]
        return w, fill, [rect(T, -1, T + BRIDGE, H + 1)]
    if ch == "R":
        w = 10.0
        low = H * 0.58
        fill = [[(0, 0), (w - C, 0), (w, C), (w, low - C), (w - C, low), (0, low)],
                rect(0, 0, T, H),
                [(w * 0.42, low - 0.5), (w * 0.42 + T * 1.15, low - 0.5), (w, H), (w - T * 1.15, H)]]  # fmt: skip
        return w, fill, [rect(T, T, w - T, low - T), rect(T, -1, T + BRIDGE, T)]
    if ch == "O":
        w = 10.4
        fill, cut = ring(w)
        for y in (-1, H - T - 0.1):
            cut.append(rect(w / 2 - BRIDGE / 2, y, w / 2 + BRIDGE / 2, y + T + 1.1))
        return w, fill, cut
    if ch == "G":
        w = 10.4
        fill, cut = ring(w)
        cut.append(rect(w - T - 0.1, H * 0.27, w + 1, mid + 0.4))
        cut.append(rect(w / 2 - BRIDGE / 2, -1, w / 2 + BRIDGE / 2, T))
        return w, fill, cut, [rect(w * 0.5, mid + 0.4, w, mid + 0.4 + T)]
    if ch == "W":
        w = 14.0
        fill = [[(0, 0), (T, 0), (T, H - T), (w - T, H - T), (w - T, 0), (w, 0),
                 (w, H - C), (w - C, H), (C, H), (0, H - C)],
                rect(w / 2 - T / 2, H * 0.3, w / 2 + T / 2, H)]  # fmt: skip
        return w, fill, [rect(w / 2 - T / 2 - BRIDGE, H - T - 0.1, w / 2 - T / 2, H + 1)]
    raise ValueError(ch)


def main():
    glyphs = [glyph(ch) for ch in WORD]
    total = sum(g[0] for g in glyphs) + TRACK * (len(glyphs) - 1)
    width, height = SIZE[0] * SCALE, SIZE[1] * SCALE
    unit = min((width - 8 * SCALE) / total, (height - 12 * SCALE) / H)
    top = (height - H * unit) / 2
    mask = Image.new("L", (width, height), 0)
    x = 4 * SCALE
    for g in glyphs:
        layer = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(layer)

        def put(polys, value):
            for poly in polys:
                draw.polygon([(x + px * unit, top + py * unit) for px, py in poly], fill=value)

        put(g[1], 255)
        put(g[2], 0)
        if len(g) > 3:
            put(g[3], 255)
        mask = ImageChops.lighter(mask, layer)
        x += (g[0] + TRACK) * unit

    # wear: chips bitten out of the edges, a few thin scratches, speckled paint
    rng = random.Random(7)
    draw = ImageDraw.Draw(mask)
    edge = [
        (px, py)
        for px in range(0, width, 3 * SCALE)
        for py in range(0, height, 3 * SCALE)
        if 0 < mask.crop((px - 6, py - 6, px + 7, py + 7)).resize((1, 1), Image.BOX).getpixel((0, 0)) < 200
    ]
    for px, py in rng.sample(edge, min(70, len(edge))):
        r = rng.uniform(1.0, 3.2) * SCALE
        draw.polygon(
            [(px + rng.uniform(-r, r), py + rng.uniform(-r, r)) for _ in range(5)], fill=0
        )
    scratches = Image.new("L", (width, height), 255)
    scratch = ImageDraw.Draw(scratches)
    for _ in range(14):
        px, py = rng.uniform(0, width), rng.uniform(top, top + H * unit)
        dx = rng.uniform(20, 90) * SCALE
        scratch.line([(px, py), (px + dx, py - dx * rng.uniform(-0.3, 0.5))], fill=60, width=SCALE)
    for _ in range(1500):
        px, py = rng.randrange(width), rng.randrange(height)
        if mask.getpixel((px, py)):
            r = rng.uniform(0.4, 1.3) * SCALE
            draw.ellipse([px - r, py - r, px + r, py + r], fill=rng.randrange(40, 180))

    mask = ImageChops.darker(mask, scratches)  # scratches cut the paint, never add to it

    out = Image.new("RGBA", SIZE, COLOR + (0,))
    out.putalpha(mask.resize(SIZE, Image.LANCZOS))
    path = Path(__file__).resolve().parent.parent / "assets/export/ui/logo_aftergrowth.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)
    print(path)


if __name__ == "__main__":
    main()
