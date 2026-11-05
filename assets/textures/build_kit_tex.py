"""Tiling PBR sets for the wild kit and the gear kit, to the benchmark street's standard.

    python assets/textures/build_kit_tex.py

Each set is one 1024 tile (_Color, _Normal, _Rough) in assets/textures/kit/, plus a flat white
_Metal for sets that are bare metal. Tile sizes in studs are in the Blender scripts (TILE).
Requires Pillow and numpy.
"""

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_materials as bm  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit")
os.makedirs(OUT, exist_ok=True)
bm.OUT = OUT
SIZE = bm.SIZE
rng = np.random.default_rng(77)


def stretched(rows, columns, seed):
    """Noise pulled out along one axis: wood grain, weave, streaks. Wraps at the tile edge."""
    small = np.random.default_rng(seed).random((rows, columns))
    small = np.vstack([small, small[:1]])
    small = np.hstack([small, small[:, :1]])
    image = Image.fromarray((small * 255).astype(np.uint8)).resize((SIZE + SIZE // columns, SIZE + SIZE // rows), Image.BICUBIC)
    return np.asarray(image, dtype=np.float32)[: SIZE, : SIZE] / 255


def tint(rgb, field):
    return np.array(rgb, dtype=np.float32)[None, None, :] * field[:, :, None]


def planks():
    """Old boards, grain running down them: greyed by weather, each its own tone, dark in the gaps."""
    boards = 5
    grain = stretched(8, 400, 1) * 0.6 + stretched(26, 900, 2) * 0.4
    n = bm.fractal(1.5)
    ids = np.mgrid[0:SIZE, 0:SIZE][1] * boards // SIZE
    tone = rng.normal(1, 0.1, boards)[ids]
    color = tint((102, 84, 64), (0.56 + 0.62 * grain) * tone)
    grey = np.clip(bm.fractal(2.2) * 1.5 - 0.42, 0, 1)[:, :, None]
    color = color * (1 - grey * 0.7) + np.array([112, 108, 100], dtype=np.float32) * (0.7 + 0.4 * grain[:, :, None]) * grey * 0.7
    u = (np.mgrid[0:SIZE, 0:SIZE][1] * boards / SIZE) % 1
    gap = np.clip(np.minimum(u, 1 - u) * SIZE / boards / 3.2, 0, 1)
    color = color * gap[:, :, None] + np.array([20, 17, 14], dtype=np.float32) * (1 - gap[:, :, None])
    color += bm.speckle(3)[:, :, None]
    height = gap * (0.55 + 0.3 * grain) + 0.08 * n
    bm.save("Planks", color, height, 0.86 + 0.1 * n, 5.0)


def log_wood():
    """Debarked logs left out for decades: long splits, silver where the sun got at them."""
    grain = stretched(180, 7, 3) * 0.55 + stretched(500, 16, 4) * 0.45
    splits = stretched(90, 5, 5)
    split = np.clip((0.13 - splits) * 14, 0, 1)
    n = bm.fractal(1.6)
    color = tint((98, 80, 60), 0.5 + 0.7 * grain)
    silver = np.clip(bm.fractal(2.2) * 1.6 - 0.5, 0, 1)[:, :, None]
    color = color * (1 - silver * 0.6) + np.array([118, 112, 102], dtype=np.float32) * grain[:, :, None] * silver * 0.8
    color *= 1 - 0.6 * split[:, :, None]
    color *= (1 - 0.45 * np.clip(bm.fractal(2.8) - 0.5, 0, 1))[:, :, None]
    color += bm.speckle(3)[:, :, None]
    bm.save("LogWood", color, 0.6 * grain - 0.6 * split + 0.1 * n, 0.92 + 0.05 * n, 6.0)


def rust_sheet():
    """Corrugated roofing, ridges running down the slope: old paint, rust, streaks at the bottom."""
    xs = np.mgrid[0:SIZE, 0:SIZE][1] / SIZE
    wave = 0.5 + 0.5 * np.cos(xs * np.pi * 2 * 8)
    n, patches = bm.fractal(1.6), bm.fractal(2.4)
    rusted = np.clip((patches - 0.46) * 5 + (n - 0.5) * 2.2, 0, 1)[:, :, None]
    paint = tint((104, 108, 100), 0.72 + 0.34 * n)
    rust = tint((98, 66, 46), 0.58 + 0.7 * bm.fractal(1.1))
    color = paint * (1 - rusted) + rust * rusted
    color *= (0.62 + 0.42 * wave)[:, :, None]
    run = stretched(5, 110, 6)
    color *= (1 - 0.55 * np.clip(run - 0.55, 0, 1) * 2)[:, :, None]
    color += bm.speckle(3)[:, :, None]
    height = wave * 0.9 + 0.1 * n - 0.1 * rusted[:, :, 0]
    bm.save("RustSheet", color, height, 0.6 + 0.35 * rusted[:, :, 0], 7.0)


def moss():
    n = bm.fractal(1.1)
    clumps = bm.fractal(1.9)
    color = tint((58, 64, 40), 0.5 + 0.9 * clumps)
    color[:, :, 0] += (n - 0.5) * 22
    color[:, :, 1] += (n - 0.5) * 18
    color += bm.speckle(4)[:, :, None]
    bm.save("Moss", color, 0.7 * clumps + 0.3 * n, 0.98 * np.ones_like(n), 9.0)


def rock():
    """Weathered granite: cracks, a lean of lichen, darker in the hollows."""
    big, fine = bm.fractal(2.3), bm.fractal(1.2)
    cracks = np.clip(1 - np.abs(bm.fractal(2.1) - 0.5) * 34, 0, 1)
    height = 0.6 * big + 0.35 * fine - 0.4 * cracks
    color = tint((112, 110, 102), 0.48 + 0.86 * height)
    color *= (1 - 0.7 * cracks)[:, :, None]
    lichen = np.clip(bm.fractal(1.9) * 2 - 1.08, 0, 1)[:, :, None]
    color = color * (1 - lichen * 0.8) + np.array([84, 92, 60], dtype=np.float32) * lichen * 0.8
    color += bm.speckle(4)[:, :, None]
    bm.save("Rock", color, height, 0.92 + 0.05 * fine, 9.0)


def canvas():
    """Heavy cotton duck: a real weave, faded, dirty at the seams. Tinted per bag in the import."""
    warp = stretched(SIZE // 6, 3, 7)
    weft = stretched(3, SIZE // 6, 8)
    weave = warp * 0.5 + weft * 0.5
    n = bm.fractal(2.1)
    color = tint((150, 148, 130), (0.82 + 0.2 * weave) * (0.82 + 0.28 * n))
    stain = np.clip(bm.fractal(2.5) - 0.52, 0, 1)[:, :, None]
    color *= 1 - 0.7 * stain
    color += bm.speckle(3)[:, :, None]
    bm.save("Canvas", color, 0.5 * weave, 0.96 * np.ones_like(n), 4.0)


def leather():
    pores = bm.fractal(0.9)
    wrinkle = bm.fractal(1.5)
    scuff = np.clip(bm.fractal(2.3) * 2 - 1.05, 0, 1)
    color = tint((88, 62, 44), 0.62 + 0.42 * wrinkle + 0.2 * pores)
    color += scuff[:, :, None] * np.array([46, 40, 32], dtype=np.float32)
    bm.save("Leather", color, 0.6 * wrinkle + 0.3 * pores, 0.62 + 0.22 * scuff, 5.0)


def scratches(count, seed):
    """Thin bright marks, the wear a thing gets from being handled."""
    from PIL import ImageDraw

    local = np.random.default_rng(seed)
    image = Image.new("L", (SIZE, SIZE), 0)
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = local.random(2) * SIZE
        angle = local.normal(0, 0.5) + (np.pi / 2 if local.random() < 0.3 else 0)
        length = local.uniform(20, 170)
        draw.line(
            [(x, y), (x + np.cos(angle) * length, y + np.sin(angle) * length)],
            fill=int(local.uniform(70, 230)),
            width=1 if local.random() < 0.8 else 2,
        )
    return np.asarray(image, dtype=np.float32) / 255


def gun_steel():
    """Blued steel worn silver where hands and holsters go."""
    n, patches = bm.fractal(1.7), bm.fractal(2.3)
    worn = np.clip((patches - 0.56) * 6, 0, 1)
    marks = scratches(380, 11)
    color = tint((46, 48, 50), 0.84 + 0.3 * n)
    bright = np.clip(worn * 0.35 + marks * 0.6, 0, 1)[:, :, None]
    color = color * (1 - bright) + np.array([132, 132, 128], dtype=np.float32) * bright
    rust = np.clip(bm.fractal(2.6) * 2.2 - 1.3, 0, 1)[:, :, None]
    color = color * (1 - rust * 0.6) + np.array([92, 58, 38], dtype=np.float32) * rust * 0.6
    bm.save("GunSteel", color, 0.2 * n - 0.3 * marks, 0.42 + 0.3 * n + 0.2 * rust[:, :, 0], 2.0)


def gun_polymer():
    """Stippled polymer: fine texture, greasy shine where it's been held, pale scuffs."""
    fine = bm.fractal(0.4)
    n = bm.fractal(2.0)
    marks = scratches(240, 12)
    scuff = np.clip(bm.fractal(2.4) * 2.2 - 1.2, 0, 1)
    color = tint((44, 44, 42), 0.8 + 0.36 * fine + 0.14 * n)
    pale = np.clip(scuff * 0.5 + marks * 0.7, 0, 1)[:, :, None]
    color = color * (1 - pale) + np.array([104, 102, 96], dtype=np.float32) * pale
    bm.save("GunPolymer", color, 0.5 * fine - 0.2 * marks, 0.74 + 0.14 * n, 3.0)


def mask_rubber():
    n = bm.fractal(2.2)
    fine = bm.fractal(0.8)
    dust = np.clip(bm.fractal(2.6) * 2 - 1.05, 0, 1)[:, :, None]
    color = tint((44, 46, 44), 0.8 + 0.34 * n)
    color = color * (1 - dust * 0.7) + np.array([104, 100, 90], dtype=np.float32) * dust * 0.7
    bm.save("MaskRubber", color, 0.2 * fine + 0.2 * n, 0.68 + 0.2 * dust[:, :, 0], 2.0)


def block():
    """Concrete block in courses, painted once, the paint long since flaking off."""
    courses, per = 6, 3
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    row = ys * courses // SIZE
    shift = (row % 2) * (SIZE // (per * 2))
    u = (((xs + shift) * per / SIZE) % 1)
    v = (ys * courses / SIZE) % 1
    edge = np.minimum(np.minimum(u, 1 - u) * SIZE / per, np.minimum(v, 1 - v) * SIZE / courses)
    mortar = np.clip((edge - 2) / 3, 0, 1)
    n = bm.fractal(1.5)
    color = tint((116, 112, 102), 0.68 + 0.5 * n)
    flakes = np.clip((bm.fractal(2.2) - 0.46) * 8 + (n - 0.5) * 3, 0, 1)[:, :, None]
    paint = tint((142, 138, 124), 0.82 + 0.28 * n)
    color = color * (1 - flakes) + paint * flakes
    color = color * mortar[:, :, None] + np.array([70, 68, 62], dtype=np.float32) * (1 - mortar[:, :, None])
    run = stretched(5, 80, 13)
    color *= (1 - 0.6 * np.clip(run - 0.56, 0, 1) * 2)[:, :, None]
    color += bm.speckle(4)[:, :, None]
    bm.save("Block", color, mortar * 0.8 + 0.2 * n + 0.1 * flakes[:, :, 0], 0.92 * np.ones_like(n), 6.0)


def char():
    n = bm.fractal(1.2)
    cracks = np.clip(1 - np.abs(bm.fractal(2.0) - 0.5) * 22, 0, 1)
    color = tint((26, 24, 22), 0.7 + 0.8 * n)
    color += cracks[:, :, None] * np.array([58, 30, 18], dtype=np.float32) * 0.2
    bm.save("Char", color, 0.8 * n - 0.5 * cracks, 0.96 * np.ones_like(n), 9.0)


def main():
    for build in (planks, log_wood, rust_sheet, moss, rock, canvas, leather, gun_steel, gun_polymer, mask_rubber, block, char):
        build()
    Image.new("L", (16, 16), 255).save(os.path.join(OUT, "Metal_On.png"))


main()
