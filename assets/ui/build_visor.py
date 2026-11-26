"""Paints the gas-mask visor overlays (docs/DESIGN_AGENT_PROMPT.md section 4): what you see of the
mask from inside it, drawn over the screen while one is worn (HudController/Radiation). 2048 x
1024 transparent PNGs into assets/ui/visor/. The rim and edges are dark and the centre stays clear:
this is gameplay vision.

    Visor_Round.png         twin round eyepieces (GM-41 Shakhta, GM-41S Bokovoy): the rubber
                            between and around them, a bevelled lens ring
    Visor_Panoramic.png     one wide panoramic lens (PV-9 Panorama)
    Visor_Grime.png         smears, dried drips and specks, heaviest toward the edges
    Visor_Condensation.png  breath fog, thickest low and at the rim, beading along the bottom
    Visor_Rain.png          water drops (for weather, when there is some)

Run with Blender's Python (it has numpy):
    blender -b --factory-startup --python assets/ui/build_visor.py -- .
"""

import os
import sys

import bpy
import numpy as np

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.getcwd())
OUT = os.path.join(ROOT, "assets", "ui", "visor")
W, H = 2048, 1024
rng = np.random.default_rng(7)

# screen space: x in [-1, 1] across, y in [-0.5, 0.5] up (the image is 2:1)
xs = np.linspace(-1, 1, W)
ys = np.linspace(0.5, -0.5, H)
X, Y = np.meshgrid(xs, ys)


def smoothstep(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def noise(cells, seed):
    """Value noise: a random grid of `cells` across, bilinear up to the image."""
    r = np.random.default_rng(seed)
    gw, gh = cells + 2, cells // 2 + 2
    grid = r.random((gh, gw))
    gx = np.linspace(0, gw - 2.0001, W)
    gy = np.linspace(0, gh - 2.0001, H)
    x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = grid[np.ix_(y0, x0)]
    b = grid[np.ix_(y0, x0 + 1)]
    c = grid[np.ix_(y0 + 1, x0)]
    d = grid[np.ix_(y0 + 1, x0 + 1)]
    top = a + (b - a) * fx[None, :]
    bottom = c + (d - c) * fx[None, :]
    return top + (bottom - top) * fy[:, None]


def fbm(base, octaves, seed):
    total, amp, norm = 0, 1.0, 0
    for k in range(octaves):
        total = total + noise(base * 2 ** k, seed + k) * amp
        norm += amp
        amp *= 0.5
    return total / norm


def save(name, rgb, alpha):
    image = bpy.data.images.new(name, W, H, alpha=True)
    rgba = np.zeros((H, W, 4), dtype=np.float32)
    rgba[..., :3] = rgb
    rgba[..., 3] = np.clip(alpha, 0, 1)
    image.pixels.foreach_set(rgba[::-1].ravel())  # Blender stores rows bottom-up
    image.filepath_raw = os.path.join(OUT, f"{name}.png")
    image.file_format = "PNG"
    image.save()


def rubber(alpha_inside_edge, opening):
    """Dark mask rubber outside `opening` (a signed distance: >0 inside the lens), a lighter
    bevelled ring at the lens edge, and a soft shadow just inside it."""
    grain = fbm(24, 3, 11)
    outside = 1 - smoothstep(-0.012, 0.004, opening)
    bevel = np.exp(-((opening + 0.006) / 0.009) ** 2)
    shade = (1 - smoothstep(0.0, alpha_inside_edge, opening)) * 0.55
    alpha = np.maximum(outside * 0.985, shade)
    tone = 0.022 + grain * 0.03
    rgb = np.stack([tone, tone * 1.02, tone * 0.98], axis=-1)
    rgb = rgb + bevel[..., None] * np.array([0.16, 0.16, 0.15])
    alpha = np.maximum(alpha, bevel * 0.9)
    return rgb, alpha


def round_eyepieces():
    # two big lenses overlapping in the middle; the rubber shows top and bottom between them
    r = 0.6
    d1 = r - np.hypot(X + 0.43, Y * 1.02)
    d2 = r - np.hypot(X - 0.43, Y * 1.02)
    opening = np.maximum(d1, d2)
    return rubber(0.09, opening)


def panoramic():
    # one wide lens, a rounded trapezoid a little narrower at the bottom
    widen = 0.94 + 0.05 * (Y + 0.5)
    p = 3.2
    shape = np.abs(X / widen) ** p + np.abs((Y - 0.02) / 0.47) ** p
    opening = (1 - shape) * 0.22
    return rubber(0.07, opening)


def grime():
    edge = np.clip(np.hypot(X * 0.9, Y * 1.7), 0, 1.4)
    weight = 0.18 + 0.82 * smoothstep(0.35, 1.05, edge)
    smear = smoothstep(0.52, 0.8, fbm(5, 4, 21))
    streaks = smoothstep(0.6, 0.85, fbm(3, 3, 31) * (0.6 + 0.4 * noise(40, 33)))
    specks = (rng.random((H, W)) > 0.9985).astype(np.float32)
    # dried drips run down from the top
    drips = smoothstep(0.62, 0.9, noise(90, 41) * smoothstep(0.1, 0.5, Y + 0.5)) * 0.6
    alpha = (smear * 0.5 + streaks * 0.35 + drips * 0.3) * weight + specks * 0.6
    tone = 0.22 + 0.08 * fbm(12, 2, 51)
    rgb = np.stack([tone, tone * 0.93, tone * 0.8], axis=-1)
    return rgb, np.clip(alpha, 0, 0.75)


def condensation():
    low = smoothstep(0.15, -0.5, Y)  # breath fogs from below
    edge = smoothstep(0.45, 1.1, np.hypot(X * 0.85, Y * 1.6))
    cloud = fbm(6, 4, 61)
    fog = np.clip((low * 0.65 + edge * 0.55) * (0.55 + 0.6 * cloud) + 0.08, 0, 0.85)
    # beads where it's thickest
    bead_field = noise(160, 71)
    beads = smoothstep(0.82, 0.9, bead_field) * smoothstep(0.35, 0.7, fog)
    alpha = np.clip(fog * 0.7 + beads * 0.35, 0, 0.9)
    tone = 0.8 + 0.06 * cloud
    rgb = np.stack([tone, tone * 1.01, tone * 1.0], axis=-1)
    rgb = rgb - beads[..., None] * 0.25
    return rgb, alpha


def rain():
    alpha = np.zeros((H, W), dtype=np.float32)
    rgb = np.full((H, W, 3), 0.75, dtype=np.float32)
    for _ in range(220):
        cx, cy = rng.integers(0, W), rng.integers(0, H)
        radius = rng.uniform(4, 16)
        stretch = rng.uniform(1.0, 1.6)
        x0, x1 = max(0, int(cx - radius - 2)), min(W, int(cx + radius + 2))
        y0, y1 = max(0, int(cy - radius * stretch - 2)), min(H, int(cy + radius * stretch + 2))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot((xx - cx) / radius, (yy - cy) / (radius * stretch))
        body = 1 - smoothstep(0.85, 1.0, d)
        ring = np.exp(-((d - 0.92) / 0.07) ** 2)
        glint = np.exp(-(((xx - cx + radius * 0.3) / (radius * 0.25)) ** 2 + ((yy - cy + radius * 0.35) / (radius * 0.25)) ** 2))
        a = body * 0.18 + ring * 0.45 + glint * 0.6
        alpha[y0:y1, x0:x1] = np.maximum(alpha[y0:y1, x0:x1], a)
        rgb[y0:y1, x0:x1] = rgb[y0:y1, x0:x1] * (1 - ring[..., None] * 0.6) + glint[..., None] * 0.25
    # keep the very centre clearer
    alpha *= 0.45 + 0.55 * smoothstep(0.2, 0.7, np.hypot(X, Y * 2))
    return rgb, alpha


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("Visor_Round", round_eyepieces), ("Visor_Panoramic", panoramic), ("Visor_Grime", grime),
                     ("Visor_Condensation", condensation), ("Visor_Rain", rain)):
        rgb, alpha = fn()
        save(name, rgb, alpha)
        print("painted", name)


main()
