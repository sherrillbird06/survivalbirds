"""Textures for the flora kit (assets/blender/scripts/build_flora.py). No alpha anywhere: the
leaves and blades are real geometry, so these only colour them.

    python assets/textures/build_flora_tex.py

Leaf_*: one leaf filling the tile, U across it and V from stalk to tip: a lighter midrib,
paired side veins, a darker rim, a few blemishes. Tinted per plant with SurfaceAppearance.Color.
Blade_Color: a grass blade from root to tip, dark at the base, yellowing and drying at the tip,
with fine lengthwise lines.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "flora")
rng = np.random.default_rng(31)


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5) * 255


def leaf():
    w, h = 256, 512
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))  # stalk (0) to tip (1), image top is the tip
    v = v[::-1]
    u = np.ones((h, 1)) * np.linspace(-1, 1, w)[None, :]
    base = np.array([96, 128, 58], np.float32)
    # lighter toward the tip and the middle, darker at the rim
    tone = 0.82 + 0.16 * (1 - np.abs(u)) + 0.08 * v
    rim = np.clip((np.abs(u) - 0.78) * 5, 0, 1)
    tone *= 1 - 0.3 * rim
    height = np.zeros((h, w), np.float32)
    veins = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(veins)
    d.line([(w / 2, h), (w / 2, 0)], fill=255, width=7)
    for k in range(9):
        y0 = h * (0.92 - k * 0.1)
        for side in (-1, 1):
            pts = [(w / 2, y0)]
            for s in range(1, 6):
                t = s / 5
                pts.append((w / 2 + side * t * w * 0.48, y0 - t * h * 0.09 - (t ** 2) * h * 0.03))
            d.line(pts, fill=170, width=3)
    veins = np.asarray(veins.filter(ImageFilter.GaussianBlur(1.4)), np.float32) / 255
    tone *= 1 + 0.18 * veins
    height += veins * 0.6
    mottle = np.asarray(Image.fromarray((rng.random((16, 8)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    tone *= 0.92 + 0.12 * mottle
    rgb = base * tone[..., None]
    # a few blemishes: brown spots and a nibbled, yellowed edge
    spots = np.zeros((h, w), np.float32)
    for _ in range(7):
        cx, cy, r = rng.uniform(30, w - 30), rng.uniform(40, h - 40), rng.uniform(4, 11)
        yy, xx = np.mgrid[0:h, 0:w]
        spots += np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))
    spots = np.clip(spots, 0, 1)[..., None]
    rgb = rgb * (1 - spots * 0.7) + np.array([110, 84, 44], np.float32) * spots * 0.7
    rgb += rng.normal(0, 3, (h, w, 1))
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, "Leaf_Color.png"))
    Image.fromarray(normal_from(height, 2.5).astype(np.uint8), "RGB").save(os.path.join(OUT, "Leaf_Normal.png"))


def blade():
    w, h = 64, 512
    t = np.linspace(1, 0, h)[:, None]  # image top is the tip
    root = np.array([46, 58, 28], np.float32)
    mid = np.array([92, 114, 52], np.float32)
    tip = np.array([158, 150, 88], np.float32)
    k1 = np.clip(t / 0.55, 0, 1)
    k2 = np.clip((t - 0.55) / 0.45, 0, 1)
    col = root * (1 - k1) + mid * k1
    col = col * (1 - k2) + tip * k2
    col = np.repeat(col[:, None, :], w, axis=1)
    lines = 0.9 + 0.1 * np.sin(np.linspace(0, math.pi * 10, w))[None, :]
    col *= lines[..., None]
    col += rng.normal(0, 3, (h, w, 1))
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, "Blade_Color.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    leaf()
    blade()
    print("wrote", OUT)


def particles():
    """Sprites for LifeController: a falling leaf (alpha-cut, autumn colours) and a soft dot for
    flies, dust and pollen. Particles are the one place alpha belongs."""
    from PIL import ImageDraw as D
    size = 128
    img = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))  # 2 x 2 flipbook: four leaves
    d = D.Draw(img)
    looks = (((150, 118, 46), (120, 92, 34), 0.62), ((112, 120, 52), (88, 96, 40), 0.55),
             ((168, 96, 40), (130, 70, 30), 0.7), ((126, 104, 60), (98, 80, 44), 0.48))
    for k, (col, vein, slim) in enumerate(looks):
        ox, oy = (k % 2) * size, (k // 2) * size
        pts = []
        for i in range(41):
            t = i / 40 * math.pi * 2
            r = 0.42 * size * (0.6 + 0.4 * abs(math.cos(t))) * (1 if math.sin(t) > 0 else 0.92)
            pts.append((ox + size / 2 + math.cos(t) * r * slim, oy + size / 2 + math.sin(t) * r))
        d.polygon(pts, fill=(*col, 255))
        d.line([(ox + size / 2, oy + size * 0.1), (ox + size / 2, oy + size * 0.92)], fill=(*vein, 255), width=3)
        for j in range(5):
            y = oy + size * (0.25 + j * 0.13)
            d.line([(ox + size / 2, y), (ox + size / 2 - size * 0.22 * slim / 0.6, y - size * 0.08)], fill=(*vein, 255), width=2)
            d.line([(ox + size / 2, y), (ox + size / 2 + size * 0.22 * slim / 0.6, y - size * 0.08)], fill=(*vein, 255), width=2)
    img.save(os.path.join(OUT, "Leaf_Sprite.png"))
    dot = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    a = np.zeros((32, 32), np.float32)
    yy, xx = np.mgrid[0:32, 0:32]
    a = np.clip(1 - np.sqrt((xx - 15.5) ** 2 + (yy - 15.5) ** 2) / 15, 0, 1) ** 1.5
    arr = np.dstack([np.full((32, 32), 255), np.full((32, 32), 255), np.full((32, 32), 255), a * 255]).astype(np.uint8)
    Image.fromarray(arr, "RGBA").save(os.path.join(OUT, "Dot.png"))


if __name__ == "__main__":
    particles()
