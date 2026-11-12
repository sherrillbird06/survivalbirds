"""Textures for the street kit (assets/blender/scripts/build_street_kit.py).

    python assets/textures/build_street_tex.py

ChainLink.png: tileable galvanised chain-link, 6 diamonds a tile, alpha-cut, with a little
rust at the knuckles where the wires twist round each other. Mapped at 1.6 studs a tile.
"""

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "street")
SIZE, SS, CELLS = 512, 4, 6


def chain_link():
    big = SIZE * SS
    pitch = big / CELLS
    width = int(5.5 * SS)
    mask = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(mask)
    # each wire zig-zags down the fence, hooking into its neighbours at the knuckles
    for k in range(-1, CELLS + 2):
        x0 = k * pitch
        pts = []
        for j in range(-1, CELLS + 2):
            # neighbours run in opposite phase, so their bends meet and close the diamonds
            out = (j + k) % 2
            x = x0 + (pitch if out else 0)
            y = j * pitch
            pts.append((x, y))
        d.line(pts, fill=255, width=width, joint="curve")
    mask = mask.filter(ImageFilter.GaussianBlur(SS * 0.6)).resize((SIZE, SIZE), Image.LANCZOS)
    a = np.asarray(mask).astype(np.float32) / 255
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    # shading across the wire, so it reads round
    shade = 0.78 + 0.22 * np.sin(xx * np.pi * 2 * CELLS / SIZE) ** 2
    grey = np.array([150, 156, 158], np.float32)
    rust = np.array([118, 74, 46], np.float32)
    knuckle = np.zeros((SIZE, SIZE), np.float32)
    for k in range(CELLS + 1):
        for j in range(CELLS + 1):
            cx = k * SIZE / CELLS
            cy = j * SIZE / CELLS
            knuckle += np.exp(-(((xx - cx) % SIZE) ** 2 + ((yy - cy) % SIZE) ** 2) / (2 * 9.0 ** 2))
    patches = rng.random((SIZE // 32, SIZE // 32))
    patches = np.kron(patches, np.ones((32, 32)))
    r = np.clip(knuckle * 0.8 + (patches > 0.82) * 0.35, 0, 1)[..., None]
    rgb = (grey * (1 - r) + rust * r) * shade[..., None]
    rgb += rng.normal(0, 6, (SIZE, SIZE, 1))
    alpha = np.clip(a * 1.6, 0, 1)
    img = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(img, "RGBA").save(os.path.join(OUT, "ChainLink.png"))


if __name__ == "__main__":
    chain_link()
    print("wrote", os.path.join(OUT, "ChainLink.png"))
