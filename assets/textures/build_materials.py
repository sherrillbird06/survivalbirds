"""Draws the world's PBR material sets into assets/textures/materials/.

    python assets/textures/build_materials.py

Every set is a seamless 1024 tile: <Name>_Color.png, _Normal.png (OpenGL, +Y up)
and _Rough.png. default.project.json turns them into MaterialVariants once
uploaded (ids in the project file). Nothing is metallic except where the game
says so, so the surfaces stay dull in the overcast light. Requires Pillow and numpy.
"""

import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "materials")
SIZE = 1024
rng = np.random.default_rng(11)


def fractal(beta=2.0, low=0.0):
    """Seamless noise in 0..1: filtered white noise, so it wraps at the edges."""
    white = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    fy = np.fft.fftfreq(SIZE)[:, None]
    fx = np.fft.fftfreq(SIZE)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    gain = f ** (-beta / 2)
    if low:
        gain[f < low] = 0
    field = np.real(np.fft.ifft2(white * gain))
    field -= field.min()
    return field / field.max()


def speckle(amount=1.0):
    return rng.standard_normal((SIZE, SIZE)) * amount


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5) * 255


def save(name, color, height, rough, strength=6.0):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, name + "_Color.png"))
    Image.fromarray(normal_from(height, strength).astype(np.uint8), "RGB").save(os.path.join(OUT, name + "_Normal.png"))
    Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(OUT, name + "_Rough.png"))
    print(name)


def running_bond(courses, per_course, mortar):
    """(brick id per pixel, mask 1 on brick and 0 in the joints, soft edge)."""
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    row = (ys * courses // SIZE).astype(int)
    shifted = xs + (row % 2) * (SIZE // per_course // 2)
    col = (shifted * per_course // SIZE) % per_course
    ids = row * per_course + col
    # jitter the joints so the courses aren't ruled lines
    wobble = (fractal(2.2) - 0.5) * 7
    v = ((ys + wobble) * courses / SIZE) % 1
    u = ((shifted + wobble) * per_course / SIZE) % 1
    edge = np.minimum(np.minimum(v, 1 - v) * SIZE / courses, np.minimum(u, 1 - u) * SIZE / per_course)
    mask = np.clip((edge - mortar) / 2.2, 0, 1)
    return ids, mask


def brick(name, palette, mortar_color, soot=0.45, courses=24, per_course=8, mortar=2.4):
    ids, mask = running_bond(courses, per_course, mortar)
    count = courses * per_course
    pick = rng.integers(0, len(palette), count)
    tone = rng.normal(1.0, 0.11, count)
    base = np.array(palette, dtype=np.float32)[pick] * tone[:, None]
    # a few overfired dark headers
    dark = rng.random(count) < 0.09
    base[dark] *= 0.55
    color = base[ids]
    grain = fractal(1.1)[:, :, None]
    color = color * (0.74 + 0.5 * grain) + speckle(5)[:, :, None]
    stains = fractal(2.6)[:, :, None]
    mortar = np.array(mortar_color, dtype=np.float32) * (0.76 + 0.5 * fractal(1.0))[:, :, None]
    color = color * mask[:, :, None] + mortar * (1 - mask[:, :, None])
    color *= 1 - soot * np.clip(stains - 0.45, 0, 1) * 1.8
    per_brick = rng.normal(0, 0.05, count)[ids]
    height = mask * (0.8 + per_brick) + 0.22 * fractal(1.0) * mask + 0.05 * speckle(0.2)
    rough = 0.8 + 0.14 * fractal(1.3)
    save(name, color, height, rough, 7.0)


def concrete(name, tone, stain=0.5, lines=False, pits=0.012):
    n = fractal(1.5)
    color = np.array(tone, dtype=np.float32)[None, None, :] * (0.78 + 0.42 * n)[:, :, None]
    # water running down: stretched noise (wraps because the roll wraps)
    streaks = fractal(1.8)
    for shift in (20, 45, 80, 130):
        streaks = 0.7 * streaks + 0.3 * np.roll(streaks, shift, 0)
    color *= 1 - stain * np.clip(streaks - 0.5, 0, 1)[:, :, None] * 1.5
    height = 0.4 * n + 0.04 * speckle(0.3)
    hit = rng.random((SIZE, SIZE)) < pits
    blur = np.real(np.fft.ifft2(np.fft.fft2(hit.astype(np.float32)) * np.fft.fft2(gaussian(2.2))))
    hole = np.clip(blur * 3.2, 0, 1)
    color *= 1 - 0.5 * hole[:, :, None]
    height = height - 0.6 * hole
    if lines:  # formwork joints
        for y in (0, SIZE // 2):
            color[y : y + 3] *= 0.6
            height[y : y + 3] -= 0.3
    color += speckle(3)[:, :, None]
    save(name, color, height, 0.86 + 0.1 * fractal(1.5), 3.5)


def gaussian(sigma):
    ys = np.fft.fftfreq(SIZE) * SIZE
    g = np.exp(-(ys**2) / (2 * sigma * sigma))
    k = np.outer(g, g)
    return k / k.sum()


def asphalt(name):
    stones = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((SIZE, SIZE))) * np.fft.fft2(gaussian(1.3))))
    stones = (stones - stones.mean()) / stones.std()
    large = fractal(2.4)
    base = 62 + 22 * large
    color = np.dstack([base + stones * 11, base + stones * 11, base * 1.02 + stones * 11])
    worn = np.clip(large - 0.55, 0, 1) * 2.0  # binder worn away, paler aggregate
    color += worn[:, :, None] * 26
    height = stones * 0.32 + large * 0.5
    save(name, color, height, 0.9 + 0.08 * fractal(1.0), 1.6)


def sidewalk(name):
    slabs = 2  # one 8 stud tile holds 2 x 2 slabs
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    wobble = (fractal(2.4) - 0.5) * 5
    u, v = ((xs + wobble) * slabs / SIZE) % 1, ((ys + wobble) * slabs / SIZE) % 1
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * SIZE / slabs
    joint = np.clip((edge - 4) / 3, 0, 1)
    ids = (ys * slabs // SIZE) * slabs + (xs * slabs // SIZE)
    tone = rng.normal(1, 0.06, slabs * slabs)[ids]
    n = fractal(1.4)
    color = np.array([136, 132, 122], dtype=np.float32)[None, None, :] * (tone * (0.74 + 0.46 * n))[:, :, None]
    dirt = np.clip(fractal(2.8) - 0.5, 0, 1)[:, :, None]
    color *= 1 - 0.8 * dirt
    color = color * joint[:, :, None] + np.array([44, 42, 38]) * (1 - joint[:, :, None])
    color += speckle(4)[:, :, None]
    height = joint * (0.75 + (tone - 1)) + 0.12 * n + 0.03 * speckle(0.3)
    save(name, color, height, 0.88 + 0.08 * fractal(1.3), 5.0)


def rust(name):
    """Old paint going to rust. Near-white where painted: Part.Color tints it."""
    n, patches = fractal(1.6), fractal(2.2)
    rusted = np.clip((patches - 0.52) * 9 + (n - 0.5) * 3, 0, 1)[:, :, None]
    paint = np.array([208, 206, 200], dtype=np.float32)[None, None, :] * (0.76 + 0.34 * n)[:, :, None]
    # rust stays rust whatever the tint: drawn dark so the tint barely shows
    metal = np.array([62, 40, 28], dtype=np.float32)[None, None, :] * (0.6 + 0.9 * fractal(1.0))[:, :, None]
    color = paint * (1 - rusted) + metal * rusted
    color *= 1 - 0.5 * np.clip(fractal(2.8) - 0.55, 0, 1)[:, :, None]
    height = 0.5 * n * rusted[:, :, 0] + 0.3 * (1 - rusted[:, :, 0])
    rough = 0.42 * (1 - rusted[:, :, 0]) + 0.92 * rusted[:, :, 0]
    save(name, color, height, rough, 4.0)


if __name__ == "__main__":
    brick("BrickRed", [(128, 62, 46), (112, 54, 42), (140, 74, 54), (98, 50, 42)], (120, 112, 100))
    brick("BrickBrown", [(104, 76, 58), (92, 66, 52), (118, 88, 66), (82, 62, 52)], (106, 100, 90))
    concrete("WallConcrete", (138, 134, 124), 0.65, lines=True)
    concrete("Plaster", (178, 170, 152), 0.7, pits=0.004)
    asphalt("Asphalt")
    sidewalk("Sidewalk")
    rust("RustPaint")
