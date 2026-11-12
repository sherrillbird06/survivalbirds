"""Town textures: painted clapboard for the frame houses (the forest House, the suburbs).

    python assets/textures/build_town_tex.py

Clapboard_*: one tile is 6 studs. The boards and their laps are geometry; this is what's on
them: grey weathered grain, a coat of paint peeling along the grain (flakes long and thin, the
way paint lets go of a board), streaks where rain ran down, and dirt kept low. The paint is
near white so a house can be tinted with SurfaceAppearance.Color.
"""

import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "town")
SIZE = 1024
rng = np.random.default_rng(2611)


def noise(cx, cy, seed):
    """Tileable value noise with cx x cy cells across and down: few across and many down gives
    features stretched along the board."""
    local = np.random.default_rng(seed)
    n = local.random((cy, cx))
    n = np.vstack([n, n[:1]])
    n = np.hstack([n, n[:, :1]])
    big = Image.fromarray((n * 255).astype(np.uint8)).resize((SIZE * (cx + 1) // cx, SIZE * (cy + 1) // cy), Image.BICUBIC)
    return np.asarray(big, dtype=np.float32)[:SIZE, :SIZE] / 255


def fbm(layers, seed):
    out, total, amp = np.zeros((SIZE, SIZE), np.float32), 0.0, 1.0
    for k, (cx, cy) in enumerate(layers):
        out += noise(cx, cy, seed + k) * amp
        total += amp
        amp *= 0.55
    return out / total


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5) * 255


def save(name, rgb, normal, rough):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, f"{name}_Color.png"))
    Image.fromarray(normal.astype(np.uint8), "RGB").save(os.path.join(OUT, f"{name}_Normal.png"))
    Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(OUT, f"{name}_Rough.png"))


def clapboard():
    # weathered grain: fine lines along the board, open-pored, silver-grey where it's bare
    grain = fbm([(2, 160), (4, 320), (8, 512)], 1)
    rays = np.clip((fbm([(1, 512), (2, 512)], 2) - 0.5) * 3 + 0.5, 0, 1)
    knots = np.clip((fbm([(16, 16), (32, 32)], 9) - 0.66) * 7, 0, 1)
    wood = np.array([162, 154, 140], np.float32) * (0.55 + 0.55 * grain * (0.7 + 0.3 * rays) - 0.3 * knots)[..., None]
    # paint: near white, chalky, the grain still showing through it
    chalk = fbm([(6, 6), (24, 24), (96, 96)], 3)
    paint = np.array([226, 222, 210], np.float32) * (0.88 + 0.08 * chalk + 0.06 * grain)[..., None]
    # flakes let go along the grain, with ragged edges, plus a scatter of small ones
    ragged = fbm([(48, 256), (96, 512)], 8)
    peel_field = fbm([(3, 24), (6, 64), (12, 160)], 4) * 0.7 + fbm([(2, 2), (4, 4)], 5) * 0.3 + (ragged - 0.5) * 0.1
    peeled = np.clip((0.4 - peel_field) * 16, 0, 1)
    worn = np.clip((fbm([(2, 4), (4, 8)], 11) - 0.5) * 5, 0, 1)  # where the weather hits hardest
    specks = np.clip((fbm([(64, 256), (128, 512)], 10) - 0.78) * 12, 0, 1) * worn
    peeled = np.maximum(peeled, specks)
    lip = np.clip(1 - np.abs(0.4 - peel_field) * 50, 0, 1) * (1 - peeled)  # the curled edge of a flake
    rgb = paint * (1 - peeled[..., None]) + wood * peeled[..., None]
    rgb *= (1 - 0.14 * lip)[..., None]
    # a few soft rain runs down from the laps, and grime kept low
    streak = fbm([(40, 2), (80, 4)], 6)
    streaks = np.clip((streak - 0.6) * 2.2, 0, 1) * np.linspace(0.4, 1, SIZE)[:, None]
    rgb *= (1 - 0.12 * streaks)[..., None]
    dirt = fbm([(3, 3), (8, 8)], 7)
    rgb *= (0.88 + 0.12 * dirt)[..., None]
    rgb += rng.normal(0, 2.5, (SIZE, SIZE, 1))
    height = (1 - peeled) * 0.5 + grain * 0.35 * peeled + lip * 0.35 + chalk * 0.04 + grain * 0.06
    rough = 0.7 + 0.22 * peeled + 0.05 * streaks
    save("Clapboard", rgb, normal_from(height, 3.0), rough)


if __name__ == "__main__":
    clapboard()
    print("wrote", OUT)
