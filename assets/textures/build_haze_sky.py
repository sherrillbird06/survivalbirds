"""The hazy sky (Config/Sky.SKYBOX): six 512x512 faces of a pale, neutral, smoggy sky that brightens
toward the horizon, with faint large-scale mottling. It's left neutral on purpose: the time of day's
grade (Config/Sky KEYS gradeTint) colours it, amber at golden hour and grey at noon, so the sky
never shows the stock skybox's clean blue (which the warm grade turned teal).

    python assets/textures/build_haze_sky.py      -> assets/textures/sky/HazeSky_<Face>.png
"""

import math
import os

import numpy as np
from PIL import Image

SIZE = 512
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sky")

ZENITH = np.array([158, 160, 164], dtype=np.float64)
HIGH = np.array([182, 181, 178], dtype=np.float64)  # 20 degrees up
HORIZON = np.array([206, 200, 190], dtype=np.float64)
BELOW = np.array([150, 146, 140], dtype=np.float64)

# direction of a face pixel: centre, right, up axes (a cube of side 2 round the eye)
FACES = {
    "Ft": ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
    "Bk": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
    "Lf": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "Rt": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "Up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "Dn": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}

# smooth, seamless mottling: a few sine waves over the direction itself
WAVES = [((2.1, 0.7, 1.3), 0.4, 0.030), ((0.6, 2.9, -1.7), 1.9, 0.022), ((-3.3, 1.1, 2.4), 4.2, 0.016),
         ((5.1, -2.2, 3.7), 2.6, 0.010)]


def colour(direction):
    x, y, z = direction[..., 0], direction[..., 1], direction[..., 2]
    elevation = np.degrees(np.arcsin(np.clip(y, -1, 1)))
    up = np.clip(elevation / 20.0, 0, 1)[..., None]
    top = np.clip((elevation - 20.0) / 70.0, 0, 1)[..., None]
    sky = HORIZON * (1 - up) + HIGH * up
    sky = sky * (1 - top) + ZENITH * top
    down = np.clip(-elevation / 10.0, 0, 1)[..., None]
    sky = sky * (1 - down) + BELOW * down
    mottle = np.zeros_like(x)
    for (a, b, c), phase, amount in WAVES:
        mottle += amount * np.sin(a * x + b * y + c * z + phase)
    mottle *= np.clip(elevation / 8.0, 0, 1)  # none below the horizon
    return np.clip(sky * (1 + mottle[..., None]), 0, 255)


def face(centre, right, up):
    s = (np.arange(SIZE) + 0.5) / SIZE * 2 - 1
    u, v = np.meshgrid(s, -s)
    d = (np.array(centre)[None, None, :] + u[..., None] * np.array(right)[None, None, :]
         + v[..., None] * np.array(up)[None, None, :])
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return Image.fromarray(colour(d).astype(np.uint8), "RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, axes in FACES.items():
        face(*axes).save(os.path.join(OUT, f"HazeSky_{name}.png"))
    print("wrote", ", ".join(f"HazeSky_{n}.png" for n in FACES), "to", OUT)


if __name__ == "__main__":
    main()
