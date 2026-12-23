"""The sky (Config/Sky.SKYBOX): six 1024 px faces of broken cloud over a muted blue that pales and warms toward the
horizon. The clouds are a real layer: a slab of 3D noise that every pixel looks up through, lit from above, so they
have thin bright edges and shaded bellies. No sun is painted in (the engine's own moves), and the average colour stays
near the old flat grey sky's, because the sky's light also fills the shade (Config/Sky's `diffuse`).

    python assets/textures/build_haze_sky.py [size]      -> assets/textures/sky/HazeSky_<Face>.png

Everything is worked out from the direction looked in, so the faces meet with no line.
"""

import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

SIZE = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sky")

ZENITH = (104, 128, 160)
MIDDLE = (142, 160, 182)  # 25 degrees up
HORIZON = (212, 204, 192)
BELOW = (150, 146, 140)
LIT = (232, 227, 217)
SHADE = (140, 142, 147)

# direction of a face pixel: centre, right, up axes (a cube of side 2 round the eye)
FACES = {
    "Ft": ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
    "Bk": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
    "Lf": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),  # Roblox shows Lf at +x and Rt at -x
    "Rt": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "Up": ((0, 1, 0), (0, 0, -1), (1, 0, 0)),  # and turns the top a quarter (fitted to views of its corners)
    "Dn": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}

CELLS = 64
NOISE = np.random.default_rng(11).uniform(-1, 1, (CELLS, CELLS, CELLS)).astype(np.float32)
COVER = -0.13  # higher is clearer
THICK, STEPS = 0.30, 16  # the layer's depth, in units of its height over the eye


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, z):
    """Smooth 3D noise, -1 to 1, one bump a unit."""
    i, j, k = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    a, b, c = x - i, y - j, z - k
    a, b, c = (t * t * (3 - 2 * t) for t in (a, b, c))
    g = lambda p, q, r: NOISE[(i + p) % CELLS, (j + q) % CELLS, (k + r) % CELLS]  # noqa: E731
    low = (g(0, 0, 0) * (1 - a) + g(1, 0, 0) * a) * (1 - c) + (g(0, 0, 1) * (1 - a) + g(1, 0, 1) * a) * c
    high = (g(0, 1, 0) * (1 - a) + g(1, 1, 0) * a) * (1 - c) + (g(0, 1, 1) * (1 - a) + g(1, 1, 1) * a) * c
    return low * (1 - b) + high * b


def fbm(x, y, z, octaves):
    total, size = np.zeros_like(x), 1.0
    for n in range(octaves):
        total += noise(x / size + 7.3 * n, y / size + 3.1 * n, z / size + 5.7 * n) * size**0.72 * 0.5
        size /= 2.07
    return total


def density(x, h, z, octaves):
    """How thick the cloud is at a place in the layer; h 0 at its foot, 1 at its top."""
    bent = 0.35 * noise(x * 0.9 + 9, h * 0, z * 0.9 + 4)
    body = fbm(x * 1.15 + bent, h * 0.45, z * 1.5 - bent, octaves) + 0.30 * noise(x * 0.27 + 2, h * 0, z * 0.27)
    return np.clip(body - COVER - 0.75 * np.abs(h - 0.35) ** 1.5, 0, None)


def colour(d):
    d = d.astype(np.float32)
    y = d[..., 1]
    c = lambda v: np.array(v, np.float32)  # noqa: E731
    up = np.clip(y, 0, 1)[..., None]
    sky = c(HORIZON) + (c(MIDDLE) - c(HORIZON)) * smooth(0.0, 0.42, up) + (c(ZENITH) - c(MIDDLE)) * smooth(0.35, 1.0, up)
    seen = y > 0.004
    if seen.any():
        v = d[seen]
        # the layer curves down with the earth, so it closes up toward the horizon without going on for ever
        reach = 1.0 / (v[:, 1] + 0.055)
        through, light = np.ones(len(v), np.float32), np.zeros(len(v), np.float32)
        above = [density(v[:, 0] * reach, np.full(len(v), h, np.float32), v[:, 2] * reach, 3) for h in (0.45, 0.85)]
        for n in range(STEPS):
            h = (n + 0.5) / STEPS
            far = reach * (1 + THICK * h)
            thick = density(v[:, 0] * far, np.full(len(v), h, np.float32), v[:, 2] * far, 6)
            lit = np.exp(-1.9 * (1 - h) * (above[0] * 0.6 + above[1] * 0.4 + thick * 0.8))
            stop = 1 - np.exp(-thick * 26 / STEPS)
            light += through * stop * lit
            through *= 1 - stop
        solid = 1 - through
        lit = np.clip(light / np.maximum(solid, 1e-3), 0, 1)[:, None]
        cloud = c(SHADE) + (c(LIT) - c(SHADE)) * smooth(0.25, 0.95, lit)
        wisp = np.clip(fbm(v[:, 0] * reach * 0.5 + 31, 0 * reach, v[:, 2] * reach * 1.1, 6) + 0.05, 0, 1)[:, None] * 0.35
        under = sky[seen]
        under = under + (c(LIT) - under) * wisp  # thin high streaks
        near = smooth(0.0, 0.30, v[:, 1])[:, None]  # haze takes the far ones
        sky[seen] = under + (cloud - under) * solid[:, None] * (0.15 + 0.85 * near)
        fade = smooth(0.0, 0.10, v[:, 1])[:, None]
        sky[seen] = c(HORIZON) + (sky[seen] - c(HORIZON)) * fade
    down = np.clip(-y / 0.17, 0, 1)[..., None]
    return np.clip(sky * (1 - down) + c(BELOW) * down, 0, 255)


def face(centre, right, up, size=0):
    size = size or SIZE
    s = (np.arange(size) + 0.5) / size * 2 - 1
    u, v = np.meshgrid(s, -s)
    d = np.array(centre) + u[..., None] * np.array(right) + v[..., None] * np.array(up)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    rows = [colour(part) for part in np.array_split(d, max(1, size // 128))]
    picture = np.concatenate(rows)
    grain = np.random.default_rng(3).uniform(-0.5, 0.5, picture.shape)  # so 8 bits don't band
    return Image.fromarray(np.clip(picture + grain + 0.5, 0, 255).astype(np.uint8), "RGB")


def save(name):
    face(*FACES[name]).save(os.path.join(OUT, f"HazeSky_{name}.png"))


def main():
    os.makedirs(OUT, exist_ok=True)
    with Pool(3) as pool:
        pool.map(save, FACES, chunksize=1)
    print("wrote", ", ".join(f"HazeSky_{n}.png" for n in FACES), "to", OUT)


if __name__ == "__main__":
    main()
