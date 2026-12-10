"""Draws the road signs' faces into one weathered atlas, assets/textures/road/Signs.png (and
Signs_Rough.png), for the road kit's signs (assets/blender/scripts/build_road_kit.py).

    python assets/textures/build_sign_tex.py

A 4 x 4 grid of 512 px cells; the kit's plates are cut to each sign's outline and map onto its cell:

    (0,0) STOP octagon         (1,0) YIELD triangle, point down    (2,0) SPEED LIMIT 25, 24 x 30
    (3,0) DO NOT ENTER disc    (0,1)-(1,1) ONE WAY, 3 x 1, across two cells, top third
    (2,1) the aluminium back of every sign

Years outside: the reds bleached toward salmon, grime heavier toward the foot and the edges, rain
streaks from the top, scratches, the sheeting peeled back to the aluminium in places, and rust
bleeding from the bolt holes. Requires Pillow and numpy.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "road")
CELL = 512
N = 4
SS = 2  # supersampling for the vector work
rng = np.random.default_rng(61)

RED = (168, 30, 34)
WHITE = (226, 224, 216)
BLACK = (22, 22, 22)
ALU = (150, 152, 150)


def font(px):
    for name, style in (("bahnschrift.ttf", b"SemiBold"), ("arialbd.ttf", None)):
        try:
            f = ImageFont.truetype(os.path.join("C:/Windows/Fonts", name), px)
            if style:
                try:
                    f.set_variation_by_name(style)
                except (OSError, ValueError):
                    pass
            return f
        except OSError:
            continue
    return ImageFont.load_default()


def fractal(h, w, beta=2.0):
    white = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    field = np.real(np.fft.ifft2(white * f ** (-beta / 2)))
    field -= field.min()
    return field / field.max()


def above(field, share, width=0.04):
    lo, hi = np.quantile(field, [max(1 - share - width / 2, 0), min(1 - share + width / 2, 1)])
    return np.clip((field - lo) / max(hi - lo, 1e-6), 0, 1)


def text(draw, cx, cy, s, px, fill, stretch=1.0):
    """Centred text, squeezed horizontally by drawing wide and scaling (signs use condensed type)."""
    f = font(int(px * SS))
    box = draw.textbbox((0, 0), s, font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    layer = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((4 - box[0], 4 - box[1]), s, font=f, fill=fill)
    if stretch != 1.0:
        layer = layer.resize((max(1, int(layer.width * stretch)), layer.height), Image.LANCZOS)
    draw._image.alpha_composite(layer, (int(cx * SS - layer.width / 2), int(cy * SS - layer.height / 2)))


def octagon(cx, cy, r):
    k = r * math.tan(math.pi / 8)
    return [(cx - k, cy - r), (cx + k, cy - r), (cx + r, cy - k), (cx + r, cy + k), (cx + k, cy + r),
            (cx - k, cy + r), (cx - r, cy + k), (cx - r, cy - k)]


def S(pts):
    return [(x * SS, y * SS) for x, y in pts]


def faces():
    """The clean faces at SS x resolution, plus a mask of where there's sheeting (not the back)."""
    size = CELL * N
    img = Image.new("RGBA", (size * SS, size * SS), ALU + (255,))
    d = ImageDraw.Draw(img)
    # STOP
    cx, cy = CELL * 0.5, CELL * 0.5
    d.polygon(S(octagon(cx, cy, CELL * 0.5)), fill=WHITE)
    d.polygon(S(octagon(cx, cy, CELL * 0.47)), fill=RED)
    text(d, cx, cy, "STOP", 168, WHITE, 0.92)
    # YIELD: the triangle fills the cell's width; its height is sqrt(3)/2 of it, top-aligned
    x0, y0 = CELL, 0
    h = CELL * math.sqrt(3) / 2
    d.polygon(S([(x0, y0), (x0 + CELL, y0), (x0 + CELL / 2, y0 + h)]), fill=RED)
    inner = 0.17
    d.polygon(S([(x0 + CELL * inner * 0.87, y0 + CELL * inner * 0.5), (x0 + CELL * (1 - inner * 0.87), y0 + CELL * inner * 0.5),
                 (x0 + CELL / 2, y0 + h - CELL * inner)]), fill=WHITE)
    text(d, x0 + CELL / 2, y0 + h * 0.36, "YIELD", 78, RED, 0.9)
    # SPEED LIMIT 25: 0.8 of the cell's height wide, centred
    w = CELL * 0.8
    x0 = CELL * 2 + (CELL - w) / 2
    d.rounded_rectangle(S([(x0, 0), (x0 + w, CELL)]), radius=26 * SS, fill=WHITE)
    d.rounded_rectangle(S([(x0 + 12, 12), (x0 + w - 12, CELL - 12)]), radius=18 * SS, outline=BLACK, width=7 * SS)
    text(d, x0 + w / 2, CELL * 0.21, "SPEED", 92, BLACK, 0.82)
    text(d, x0 + w / 2, CELL * 0.39, "LIMIT", 92, BLACK, 0.82)
    text(d, x0 + w / 2, CELL * 0.7, "25", 220, BLACK, 0.85)
    # DO NOT ENTER
    cx, cy = CELL * 3.5, CELL * 0.5
    d.ellipse(S([(cx - CELL / 2, cy - CELL / 2), (cx + CELL / 2, cy + CELL / 2)]), fill=WHITE)
    d.ellipse(S([(cx - CELL * 0.48, cy - CELL * 0.48), (cx + CELL * 0.48, cy + CELL * 0.48)]), fill=RED)
    d.rectangle(S([(cx - CELL * 0.4, cy - CELL * 0.08), (cx + CELL * 0.4, cy + CELL * 0.08)]), fill=WHITE)
    text(d, cx, cy - CELL * 0.24, "DO NOT", 80, WHITE, 0.85)
    text(d, cx, cy + CELL * 0.24, "ENTER", 80, WHITE, 0.85)
    # ONE WAY: across cells (0,1) and (1,1), the top third of them
    x0, y0, w, h = 0, CELL, CELL * 2, CELL * 2 / 3
    d.rectangle(S([(x0, y0), (x0 + w, y0 + h)]), fill=WHITE)
    d.rectangle(S([(x0 + 10, y0 + 10), (x0 + w - 10, y0 + h - 10)]), fill=BLACK)
    m = h / 2 + y0
    shaft = [(x0 + 60, m - 62), (x0 + w - 230, m - 62), (x0 + w - 230, m - 118), (x0 + w - 50, m),
             (x0 + w - 230, m + 118), (x0 + w - 230, m + 62), (x0 + 60, m + 62)]
    d.polygon(S(shaft), fill=WHITE)
    text(d, x0 + (w - 170) / 2, m, "ONE WAY", 104, BLACK, 0.9)
    # the back of every sign is the cell at (2,1): left as aluminium
    sheet = Image.new("L", img.size, 0)
    ds = ImageDraw.Draw(sheet)
    ds.polygon(S(octagon(CELL * 0.5, CELL * 0.5, CELL * 0.5)), fill=255)
    ds.polygon(S([(CELL, 0), (CELL * 2, 0), (CELL * 1.5, CELL * math.sqrt(3) / 2)]), fill=255)
    ds.rectangle(S([(CELL * 2 + CELL * 0.1, 0), (CELL * 3 - CELL * 0.1, CELL)]), fill=255)
    ds.ellipse(S([(CELL * 3, 0), (CELL * 4, CELL)]), fill=255)
    ds.rectangle(S([(0, CELL), (CELL * 2, CELL + CELL * 2 / 3)]), fill=255)
    return img.convert("RGB"), sheet


def weather(rgb, sheet):
    size = rgb.shape[0]
    h = w = size
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    v = (ys % CELL) / CELL  # 0 at a cell's top
    # sun bleach: reds go salmon, whites cream, patchily
    bleach = 0.25 + 0.45 * fractal(h, w, 2.6)
    redness = np.clip((rgb[..., 0] - rgb[..., 1]) / 120, 0, 1)
    salmon = np.array([196, 120, 112], dtype=np.float64)
    rgb = rgb * (1 - (bleach * redness)[..., None]) + salmon * (bleach * redness)[..., None]
    rgb = rgb * (1 - 0.08 * bleach[..., None]) + np.array([210, 200, 170]) * (0.08 * bleach[..., None])
    # grime: heavier toward a cell's foot and in blotches; rain streaks from the top
    blot = above(fractal(h, w, 2.2), 0.45, 0.5)
    streak_seed = rng.random(w)
    streak = np.clip(np.convolve(streak_seed, np.ones(9) / 9, mode="same") - 0.55, 0, 1) * 3
    streaks = streak[None, :] * np.clip(1 - v * 1.4, 0, 1)
    grime = np.clip(0.18 * v ** 1.5 + 0.22 * blot + 0.35 * streaks, 0, 0.75)
    dirt = np.array([58, 50, 40], dtype=np.float64)
    rgb = rgb * (1 - grime[..., None]) + dirt * grime[..., None]
    # peeled sheeting back to aluminium
    peel = above(fractal(h, w, 1.8), 0.035, 0.01) * sheet
    alu = ALU + 12 * (fractal(h, w, 1.2)[..., None] - 0.5)
    rgb = rgb * (1 - peel[..., None]) + alu * peel[..., None]
    # scratches
    for _ in range(260):
        x, y = rng.integers(0, w), rng.integers(0, h)
        ang = rng.uniform(0, np.pi)
        ln = rng.integers(10, 70)
        bright = rng.choice([-50, 45])
        for t in range(ln):
            px, py = int(x + np.cos(ang) * t), int(y + np.sin(ang) * t)
            if 0 <= px < w and 0 <= py < h:
                rgb[py, px] = np.clip(rgb[py, px] + bright * 0.6, 0, 255)
    # bolt holes with rust bleeding down, top and foot of each face cell
    rust = np.array([110, 58, 30], dtype=np.float64)
    for col, row in ((0, 0), (1, 0), (2, 0), (3, 0)):
        cx = col * CELL + CELL // 2
        for cy, run in ((row * CELL + 40, 90), (row * CELL + CELL - 40, 40)):
            if col == 1 and cy > CELL / 2:
                cy = int(CELL * 0.72)
            r2 = (xs - cx) ** 2 + (ys - cy) ** 2
            hole = r2 < 7 ** 2
            bleed = np.exp(-((xs - cx) ** 2) / (2 * 6 ** 2)) * np.clip(1 - (ys - cy) / run, 0, 1) * (ys >= cy) * 0.55
            halo = np.exp(-r2 / (2 * 12 ** 2)) * 0.5
            amt = np.clip(bleed + halo, 0, 0.8) * (0.6 + 0.4 * fractal(h, w, 1.5))
            rgb = rgb * (1 - amt[..., None]) + rust * amt[..., None]
            rgb[hole] = (30, 26, 22)
    # one-way and the back get the same treatment by sharing the field above
    rough = 0.42 + 0.35 * grime + 0.2 * peel + 0.15 * (1 - sheet)
    return np.clip(rgb, 0, 255), np.clip(rough, 0, 1)


def main():
    os.makedirs(OUT, exist_ok=True)
    img, sheet = faces()
    size = CELL * N
    img = img.resize((size, size), Image.LANCZOS)
    sheet = np.asarray(sheet.resize((size, size), Image.LANCZOS), dtype=np.float64) / 255
    rgb, rough = weather(np.asarray(img, dtype=np.float64), sheet)
    Image.fromarray(rgb.astype(np.uint8), "RGB").save(os.path.join(OUT, "Signs.png"))
    Image.fromarray((rough * 255).astype(np.uint8), "L").save(os.path.join(OUT, "Signs_Rough.png"))
    print("signs written to", OUT)


if __name__ == "__main__":
    main()
