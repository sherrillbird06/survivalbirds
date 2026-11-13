"""Graffiti for the city's walls (MapService/CityDressing puts them on ground floors as decals):
four spray-painted tags, worn by weather, each its own image with alpha.

    python assets/textures/build_graffiti_tex.py

Each tag: letters filled flat, a darker outline, a soft overspray halo, paint running in drips
from the bottoms of the strokes, then eaten back by weather so the wall shows through.
"""

import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "graffiti")
W, H = 1024, 512
FONT = "C:/Windows/Fonts/impact.ttf"

TAGS = [
    ("TURN BACK", (168, 40, 34), (40, 14, 12)),
    ("ASHFALL", (230, 228, 220), (34, 34, 36)),
    ("NO SAFE ZONE", (36, 116, 112), (12, 34, 34)),
    ("WE WERE HERE", (214, 188, 64), (26, 24, 20)),
]


def noise(cells, seed):
    rng = np.random.default_rng(seed)
    n = rng.random((cells, cells * 2))
    return np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255


def tag(text, fill, outline, seed):
    rng = random.Random(seed)
    size = 190 if len(text) < 9 else 140
    font = ImageFont.truetype(FONT, size)
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    box = d.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text(((W - tw) / 2 - box[0], (H - th) / 2 - box[1]), text, font=font, fill=255)
    mask = mask.rotate(rng.uniform(-5, 5), resample=Image.BICUBIC)
    # the outline: the letters grown a little
    grown = mask.filter(ImageFilter.MaxFilter(13))
    m = np.asarray(mask, np.float32) / 255
    g = np.asarray(grown, np.float32) / 255
    # drips: paint running down from the bottoms of the strokes
    drips = np.zeros_like(m)
    cols = np.where(m.max(axis=0) > 0.5)[0]
    for _ in range(int(len(cols) / 34)):
        x = int(rng.choice(cols))
        ys = np.where(m[:, x] > 0.5)[0]
        if len(ys) == 0:
            continue
        y0 = int(ys.max())
        length = int(rng.uniform(15, 110))
        width = rng.choice((2, 3, 4))
        drips[y0:min(H, y0 + length), max(0, x - width // 2):x + width // 2 + 1] = 1
        y1 = min(H - 1, y0 + length)
        drips[max(0, y1 - 3):y1 + 3, max(0, x - width):x + width + 1] = 1  # the bead at the end
    m = np.clip(m + drips, 0, 1)
    g = np.maximum(g, drips)
    halo = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    rgb = np.zeros((H, W, 3), np.float32)
    rgb[:] = outline
    rgb = np.where(m[..., None] > 0.5, np.array(fill, np.float32), rgb)
    alpha = np.clip(np.maximum(g * 0.95, halo * 0.35), 0, 1)
    # weather: the paint flakes off in patches and fades overall
    wear = noise(10, seed) * 0.75 + noise(48, seed + 1) * 0.25
    alpha *= np.clip((wear - 0.16) * 3.2, 0, 1) * 0.9
    rgb *= (0.85 + 0.25 * noise(90, seed + 2))[..., None]
    out = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def main():
    os.makedirs(OUT, exist_ok=True)
    for k, (text, fill, outline) in enumerate(TAGS):
        tag(text, fill, outline, 100 + k).save(os.path.join(OUT, f"Tag{k + 1}.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
