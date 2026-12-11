"""Draws the particle and surface-mark textures for shot effects into assets/textures/fx/.

    python assets/textures/fx/build_fx.py

Requires Pillow and numpy.
"""

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(77)
SEEDS = np.random.default_rng(77)


def noise(size, cells):
    out = np.zeros((size, size), dtype=np.float32)
    amp, total = 1.0, 0.0
    for _ in range(4):
        n = max(2, int(cells))
        field = Image.fromarray((SEEDS.random((n, n)) * 255).astype(np.uint8))
        out += amp * np.asarray(field.resize((size, size), Image.BICUBIC), dtype=np.float32) / 255
        total += amp
        amp *= 0.5
        cells *= 2
    return out / total


def rgba(rgb, alpha):
    out = np.zeros((*alpha.shape, 4), dtype=np.uint8)
    out[:, :, :3] = rgb
    out[:, :, 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def smoke():
    size = 256
    y, x = np.mgrid[0:size, 0:size]
    r = np.hypot(x - size / 2, y - size / 2) / (size / 2)
    alpha = np.clip(1 - r, 0, 1) ** 1.5 * (0.25 + 0.95 * noise(size, 4))
    return rgba((255, 255, 255), np.clip(alpha * 1.15, 0, 1))


def flash():
    size = 256
    image = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(image)
    c = size / 2
    for k in range(7):
        a = k * math.tau / 7 + rng.uniform(-0.2, 0.2)
        reach = rng.uniform(0.55, 0.98) * c
        wide = rng.uniform(0.16, 0.3)
        d.polygon([
            (c + math.cos(a - wide) * c * 0.18, c + math.sin(a - wide) * c * 0.18),
            (c + math.cos(a) * reach, c + math.sin(a) * reach),
            (c + math.cos(a + wide) * c * 0.18, c + math.sin(a + wide) * c * 0.18),
        ], fill=255)
    d.ellipse([c - 30, c - 30, c + 30, c + 30], fill=255)
    alpha = np.asarray(image.filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255
    y, x = np.mgrid[0:size, 0:size]
    r = np.hypot(x - c, y - c) / c
    t = np.clip(r * 1.6, 0, 1)[:, :, None]
    rgb = (1 - t) * np.array([255, 246, 214]) + t * np.array([255, 150, 60])
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")


def spark():
    w, h = 32, 128
    y = np.linspace(-1, 1, h)[:, None]
    x = np.linspace(-1, 1, w)[None, :]
    alpha = np.exp(-(x / 0.4) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** 0.7
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[:, :, :3] = (255, 216, 150)
    out[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def chip():
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    points = []
    for k in range(6):
        a = k * math.tau / 6
        r = rng.uniform(14, 28)
        points.append((32 + math.cos(a) * r, 32 + math.sin(a) * r))
    d.polygon(points, fill=(255, 255, 255, 255))
    return image


def blood(index):
    """A spatter on a surface: a torn main stain and flung droplets, dark and matte."""
    size = 512
    c = size / 2
    mask = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(mask)
    points = []
    n = 26
    for k in range(n):
        a = k * math.tau / n
        r = rng.uniform(50, 118)
        points.append((c + math.cos(a) * r, c + math.sin(a) * r))
    d.polygon(points, fill=255)
    fling = rng.uniform(0, math.tau)
    for _ in range(90):
        a = fling + rng.gauss(0, 0.9)
        r = rng.uniform(70, 240)
        s = rng.uniform(1.5, 11) * (1 - r / 320)
        x, y = c + math.cos(a) * r, c + math.sin(a) * r
        d.ellipse([x - s, y - s * 0.7, x + s, y + s * 0.7], fill=255)
    for _ in range(9):
        a = fling + rng.gauss(0, 0.5)
        x0, y0 = c + math.cos(a) * 90, c + math.sin(a) * 90
        x1, y1 = c + math.cos(a) * rng.uniform(150, 235), c + math.sin(a) * rng.uniform(150, 235)
        d.line([(x0, y0), (x1, y1)], fill=255, width=rng.randint(2, 7))
    soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(2.2)), dtype=np.float32) / 255
    alpha = np.clip((soft - 0.42) * 8, 0, 1) * (0.72 + 0.28 * noise(size, 12))
    tone = 0.62 + 0.55 * noise(size, 8)
    rgb = np.array([62, 6, 6], dtype=np.float32)[None, None, :] * tone[:, :, None]
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8), "RGBA").save(os.path.join(OUT, f"Decal_Blood{index}.png"))


def hole(name, rim, dark, cracks):
    size = 256
    c = size / 2
    y, x = np.mgrid[0:size, 0:size]
    angle = np.arctan2(y - c, x - c)
    r = np.hypot(x - c, y - c) / c
    wobble = 0.16 + 0.04 * np.sin(angle * 5 + 1.3) + 0.03 * np.sin(angle * 11)
    inner = np.clip((wobble - r) * 40, 0, 1)
    scorch = np.clip((0.62 - r) * 2.2, 0, 1) ** 1.6 * (0.45 + 0.55 * noise(size, 10))
    ring = np.exp(-((r - (wobble + 0.05)) / 0.05) ** 2) * (0.4 + 0.6 * noise(size, 26))
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    rgb[:] = dark
    rgb = rgb * (1 - ring[:, :, None]) + np.array(rim, dtype=np.float32) * ring[:, :, None]
    alpha = np.clip(np.maximum.reduce([inner, scorch * 0.85, ring * 0.9]), 0, 1)
    image = Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")
    if cracks:
        d = ImageDraw.Draw(image)
        for _ in range(9):
            a = rng.uniform(0, math.tau)
            px, py = c + math.cos(a) * 18, c + math.sin(a) * 18
            points = [(px, py)]
            for _ in range(rng.randint(3, 5)):
                a += rng.uniform(-0.4, 0.4)
                s = rng.uniform(10, 24)
                px += math.cos(a) * s
                py += math.sin(a) * s
                points.append((px, py))
            d.line(points, fill=(*dark, 220), width=rng.choice([1, 2, 2]))
    image.save(os.path.join(OUT, name + ".png"))


def rain_ring():
    """A raindrop's ring on standing water, seen from above: a thin bright rim, a fainter second
    ring inside it, nothing in the middle. The emitter grows and fades it (WeatherController)."""
    size = 128
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.hypot(xs - (size - 1) / 2, ys - (size - 1) / 2) / (size / 2)
    rim = np.exp(-(((r - 0.86) / 0.045) ** 2))
    inner = 0.4 * np.exp(-(((r - 0.62) / 0.05) ** 2))
    alpha = np.clip(rim + inner, 0, 1) * (r < 1)
    rgb = np.full((size, size, 3), 235, dtype=np.float32)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")


smoke().save(os.path.join(OUT, "Fx_Smoke.png"))
flash().save(os.path.join(OUT, "Fx_Flash.png"))
spark().save(os.path.join(OUT, "Fx_Spark.png"))
chip().save(os.path.join(OUT, "Fx_Chip.png"))
blood(1)
blood(2)
hole("Decal_Hole", (150, 145, 135), (22, 20, 18), True)
hole("Decal_HoleMetal", (190, 186, 176), (28, 28, 30), False)
rain_ring().save(os.path.join(OUT, "Fx_RainRing.png"))
print("fx written")
