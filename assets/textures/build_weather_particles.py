"""The weather's particle textures (Config/Sky.PARTICLES): white with alpha, so each emitter's Color
tints them. A particle is a square billboard, so every texture is square and the shape is drawn
inside it.

    python assets/textures/build_weather_particles.py   -> assets/textures/particles/Weather_<Name>.png

  Rain   a thin, soft vertical streak, brightest in the middle and fading at both ends
  Ash    a ragged grey-white flake
  Dust   a soft, lumpy puff for drifting sheets of dust
  Mote   a small soft glow, for the motes in a fallout
"""

import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "particles")
RNG = np.random.default_rng(20261204)


def grid(size):
    s = (np.arange(size) + 0.5) / size * 2 - 1
    return np.meshgrid(s, s)


def save(name, alpha, white=1.0):
    alpha = np.clip(alpha, 0, 1)
    size = alpha.shape[0]
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = int(255 * white)
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, f"Weather_{name}.png"))


def rain():
    x, y = grid(256)
    across = np.exp(-((x / 0.022) ** 2))  # about 6 px wide
    along = np.clip(1 - np.abs(y) ** 2.2, 0, 1)  # fades at both ends
    return across * along * 0.85


def noise(size, scale, octaves=4):
    total = np.zeros((size, size))
    amp, freq = 1.0, scale
    for _ in range(octaves):
        cells = max(2, int(freq))
        coarse = RNG.random((cells + 1, cells + 1))
        img = Image.fromarray((coarse * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        total += amp * (np.asarray(img, dtype=np.float64) / 255)
        amp *= 0.5
        freq *= 2
    return total / total.max()


def ash():
    x, y = grid(64)
    r = np.sqrt(x**2 + y**2)
    edge = 0.55 + 0.35 * noise(64, 3)
    return np.clip((edge - r) / 0.12, 0, 1) * 0.9


def dust():
    x, y = grid(256)
    r = np.sqrt(x**2 + y**2)
    falloff = np.clip(1 - r, 0, 1) ** 1.6
    return falloff * (0.35 + 0.65 * noise(256, 4)) * 0.8


def mote():
    x, y = grid(64)
    r = np.sqrt(x**2 + y**2)
    return np.exp(-((r / 0.32) ** 2))


def main():
    os.makedirs(OUT, exist_ok=True)
    save("Rain", rain())
    save("Ash", ash(), white=0.92)
    save("Dust", dust())
    save("Mote", mote())
    print("wrote Weather_Rain, Weather_Ash, Weather_Dust, Weather_Mote to", OUT)


if __name__ == "__main__":
    main()
