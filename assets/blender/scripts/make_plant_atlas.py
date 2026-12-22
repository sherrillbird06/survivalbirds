"""Stamps the plant atlases: real leaves cut from CC0 scans, and the parts bake_plant_parts.py sculpted.

    python assets/blender/scripts/make_plant_atlas.py            (needs numpy and Pillow, not Blender)

Out: assets/export/Zone_Kit/plants/{Weeds,Stalks,Trees,Broadleaf,Cover}_{Color,Normal,Roughness}.png, and build/plants/<name>.json
with the cells build_plants.py reads. A cell is (x, y, w, h) in studs from the bottom left; whatever is in it
grows up from the middle of its bottom edge.
"""

import json
import math
import os
from multiprocessing import Process

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SOURCE = os.path.join(ROOT, "assets", "blender", "textures", "source")
OUT = os.path.join(ROOT, "assets", "export", "Zone_Kit", "plants")
WORK = os.path.join(ROOT, "build", "plants")
SIZE, SPAN = 2048, 8.0
PX = SIZE / SPAN
SATURATION = 0.44  # SHEET: ART DIRECTION says about 35%; the owner asked for greener plants on 2026-12-22


# --- Colour ------------------------------------------------------------------------------------


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def rgb(text):
    return to_linear(np.array([int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)]))


def fresh(target):
    """A leaf green nearer the photos (owner, 2026-12-22): lighter and less grey, the browns left alone."""
    r, g, b = (int(target[i : i + 2], 16) for i in (1, 3, 5))
    if g <= r + 2:
        return target
    lift = 1.42
    g2 = g * lift
    pull = 1.25  # how much further red and blue sit below green
    return "#" + "".join(f"{round(max(0, min(255, g2 - (g - c) * lift * pull))):02X}" for c in (r, g, b))


def cap_saturation(srgb, limit):
    top = srgb.max(axis=-1, keepdims=True)
    over = np.maximum((top - srgb.min(axis=-1, keepdims=True)) / np.maximum(top, 1e-6) / limit, 1)
    return top - (top - srgb) / over


# --- Sprites: one leaf, upright, stalk at the middle of the bottom edge ----------------------------


def sample(a, x, y):
    """Bilinear, in pixels."""
    h, w = a.shape[:2]
    x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    u, v = x - i, y - j
    if a.ndim == 3:
        u, v = u[..., None], v[..., None]
    return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v


class Scan:
    cache = {}

    def __new__(cls, name):
        if name not in cls.cache:
            self = super().__new__(cls)
            read = lambda kind, mode: np.asarray(Image.open(os.path.join(SOURCE, name, f"{name}_{kind}.jpg")).convert(mode), np.float32) / 255  # noqa: E731
            self.color, self.alpha, self.rough = read("color", "RGB"), read("alpha", "L"), read("rough", "L")
            n = read("normal", "RGB") * 2 - 1
            z = np.maximum(n[..., 2], 0.3)
            self.dx, self.dy = -n[..., 0] / z, -n[..., 1] / z
            cls.cache[name] = self
        return cls.cache[name]


def only_this(alpha, spot):
    """Keeps the piece of the cut-out that `spot` (x, y) is on, so a neighbour's leaf doesn't come along."""
    mask = Image.fromarray(((alpha > 0.5) * 255).astype(np.uint8)).copy()
    x, y = int(spot[0]), int(spot[1])
    if mask.getpixel((x, y)) == 0:
        rows, cols = np.nonzero(alpha > 0.5)
        near = np.argmin((cols - x) ** 2 + (rows - y) ** 2)
        x, y = int(cols[near]), int(rows[near])
    ImageDraw.floodfill(mask, (x, y), 128)
    return np.where(np.asarray(mask) == 128, alpha, 0)


def cut(name, base, tip, half, tall=420):
    """The scan's leaf from its stalk `base` to its `tip` (both 0..1024 on the sheet), `half` wide a side."""
    scan = Scan(name)
    k = scan.color.shape[1] / 1024
    down = np.array([k, scan.color.shape[0] / 1024])  # some sheets are half as tall as wide
    base, tip = np.array(base, float) * down, np.array(tip, float) * down
    way = tip - base
    long = np.linalg.norm(way)
    way /= long
    side = np.array([-way[1], way[0]])  # right of the leaf, when its tip points up
    wide = max(6, round(tall * half * k * 2 / long))
    u, t = np.meshgrid((np.arange(wide) + 0.5) / wide * 2 - 1, 1 - (np.arange(tall) + 0.5) / tall)
    at = base + u[..., None] * side * half * k + t[..., None] * way * long
    x, y = at[..., 0], at[..., 1]
    alpha = only_this(scan.alpha, base + way * long * 0.45) if half * k * 2 / long > 0.2 else scan.alpha
    dx, dy = sample(scan.dx, x, y), sample(scan.dy, x, y)  # slopes toward image right and image up
    up = np.array([way[0], -way[1]])
    right = np.array([side[0], -side[1]])
    return {
        "color": sample(scan.color, x, y),
        "alpha": sample(alpha, x, y),
        "dx": dx * right[0] + dy * right[1],
        "dy": dx * up[0] + dy * up[1],
        "rough": sample(scan.rough, x, y),
        "aspect": half * k * 2 / long,
    }


def tone(sprite, target, sat=0.75, contrast=1.0, tip=None):
    """Moves a leaf's average to `target` and keeps its own veins and spots. `tip` browns it from the edge in."""
    out = dict(sprite)
    lin = to_linear(sprite["color"])
    solid = sprite["alpha"] > 0.5
    grey = lin.mean(axis=-1, keepdims=True)
    lin = grey + (lin - grey) * sat
    mean = lin[solid].mean(axis=0)
    lin = np.maximum(mean + (lin - mean) * contrast, 0) * rgb(fresh(target)) / np.maximum(mean, 1e-5)
    if tip:
        h, w = solid.shape
        u, t = np.meshgrid(np.linspace(-1, 1, w), np.linspace(1, 0, h))
        age = np.clip((np.abs(u) ** 2 * 0.6 + t**3 * 0.7 + (grey / grey[solid].mean())[..., 0] * 0.25 - 0.6) * 2.5, 0, 0.9)[..., None]
        lin = lin * (1 - age) + rgb(tip) * (grey / grey[solid].mean()) * age
    out["color"] = np.clip(cap_saturation(to_srgb(lin), SATURATION), 31 / 255, 234 / 255)
    return out


# --- The sheet -----------------------------------------------------------------------------------


class Sheet:
    def __init__(self, name):
        self.name, self.cells = name, {}
        self.color = np.zeros((SIZE, SIZE, 3), np.float32)
        self.alpha, self.dx, self.dy = (np.zeros((SIZE, SIZE), np.float32) for _ in range(3))
        self.rough = np.full((SIZE, SIZE), 0.8, np.float32)

    def cell(self, name, x, y, w, h):
        assert 0 <= x and 0 <= y and x + w <= SPAN + 1e-6 and y + h <= SPAN + 1e-6, name
        for other, (ox, oy, ow, oh) in self.cells.items():
            assert x + w <= ox + 1e-6 or ox + ow <= x + 1e-6 or y + h <= oy + 1e-6 or oy + oh <= y + 1e-6, (name, other)
        self.cells[name] = (x, y, w, h)

    def stamp(self, cell, sprite, at, turn, long, shade=1.0, squeeze=1.0, shadow=0.0):
        """`at` from the middle of the cell's bottom edge, `turn` radians anticlockwise, `long` in studs."""
        x, y, w, h = self.cells[cell]
        cx, cy = (x + w / 2 + at[0]) * PX, SIZE - (y + at[1]) * PX
        tall = long * PX
        wide = tall * sprite.get("aspect", sprite["alpha"].shape[1] / sprite["alpha"].shape[0]) * squeeze
        way, side = np.array([-math.sin(turn), -math.cos(turn)]), np.array([math.cos(turn), -math.sin(turn)])
        corners = np.array([[cx, cy] + side * s * wide / 2 + way * t * tall for s in (-1, 1) for t in (0, 1)])
        c0, r0 = np.maximum(np.floor(corners.min(axis=0)).astype(int) - 3, [round(x * PX) + 1, round(SIZE - (y + h) * PX) + 1])
        c1, r1 = np.minimum(np.ceil(corners.max(axis=0)).astype(int) + 4, [round((x + w) * PX) - 1, round(SIZE - y * PX)])
        if c1 <= c0 or r1 <= r0:
            return
        sh, sw = sprite["alpha"].shape
        step = max(1, int(sh / tall))  # shrinking: average the leaf first
        source = sprite if step == 1 else shrink(sprite, step)
        sh, sw = source["alpha"].shape
        px, py = np.meshgrid(np.arange(c0, c1) + 0.5 - cx, np.arange(r0, r1) + 0.5 - cy)
        u, t = (px * side[0] + py * side[1]) / wide + 0.5, (px * way[0] + py * way[1]) / tall
        inside = (u > 0) & (u < 1) & (t >= 0) & (t < 1)
        sx, sy = u * sw - 0.5, (1 - t) * sh - 0.5
        a = np.where(inside, sample(source["alpha"], sx, sy), 0)
        a = np.clip((a - 0.5) * 2.2 + 0.5, 0, 1)
        here = np.s_[r0:r1, c0:c1]
        if shadow:  # the leaf darkens what lies just under it
            soft = np.where((u > -0.12) & (u < 1.12) & (t > -0.1) & (t < 1.1), 1.0, 0.0) * sample(blurred(source), sx, sy)
            self.color[here] *= (1 - shadow * soft * (1 - a))[..., None]
        k = a[..., None]
        self.color[here] = self.color[here] * (1 - k) + np.clip(sample(source["color"], sx, sy) * shade, 0, 1) * k
        lx, ly = sample(source["dx"], sx, sy), sample(source["dy"], sx, sy)
        for sheet, value in (
            (self.dx, lx * math.cos(turn) - ly * math.sin(turn)),
            (self.dy, lx * math.sin(turn) + ly * math.cos(turn)),
            (self.rough, sample(source["rough"], sx, sy)),
        ):
            sheet[here] = sheet[here] * (1 - a) + value * a
        self.alpha[here] = np.maximum(self.alpha[here], a)

    def fill(self, cell, sprite, along=False):
        """An opaque strip (bark, stem) stretched over the whole cell."""
        x, y, w, h = self.cells[cell]
        r0, r1, c0, c1 = round(SIZE - (y + h) * PX), round(SIZE - y * PX), round(x * PX), round((x + w) * PX)
        sh, sw = sprite["alpha"].shape
        sx, sy = np.meshgrid((np.arange(c1 - c0) + 0.5) / (c1 - c0) * sw - 0.5, (np.arange(r1 - r0) + 0.5) / (r1 - r0) * sh - 0.5)
        here = np.s_[r0:r1, c0:c1]
        for kind in ("color", "dx", "dy", "rough"):
            getattr(self, kind)[here] = sample(sprite[kind], sx, sy)
        self.alpha[here] = 1

    def line(self, cell, points, radii, color, seed):
        """A round twig drawn through `points` (studs from the cell's bottom middle)."""
        rng = np.random.default_rng(seed)
        x, y, w, h = self.cells[cell]
        at = np.array([[(x + w / 2 + p[0]) * PX, SIZE - (y + p[1]) * PX] for p in points])
        base = to_srgb(rgb(color))
        for a, b, ra, rb in zip(at, at[1:], radii, radii[1:]):
            n = int(max(2, np.hypot(*(b - a)) * 1.5))
            for q in np.linspace(0, 1, n):
                p, r = a + (b - a) * q, max(0.75, (ra + (rb - ra) * q) * PX)
                c0, r0, c1, r1 = int(p[0] - r - 1), int(p[1] - r - 1), int(p[0] + r + 2), int(p[1] + r + 2)
                yy, xx = np.mgrid[r0:r1, c0:c1]
                d = np.hypot(xx + 0.5 - p[0], yy + 0.5 - p[1]) / r
                k = np.clip((1 - d) * r + 0.5, 0, 1)
                here = np.s_[r0:r1, c0:c1]
                self.color[here] = self.color[here] * (1 - k[..., None]) + base * rng.uniform(0.85, 1.12) * (1 - 0.25 * d.clip(0, 1))[..., None] * k[..., None]
                self.alpha[here] = np.maximum(self.alpha[here], k)

    def wipe(self, cell, u0, u1, t0, t1):
        """Clears a stray scrap of the scan: u across the cell 0..1, t up it."""
        x, y, w, h = self.cells[cell]
        self.alpha[round(SIZE - (y + t1 * h) * PX) : round(SIZE - (y + t0 * h) * PX), round((x + u0 * w) * PX) : round((x + u1 * w) * PX)] = 0

    def save(self):
        solid = self.alpha > 0.5
        color = np.clip(cap_saturation(spread(self.color, self.alpha), SATURATION), 31 / 255, 234 / 255)
        limit = 1.6
        steep = np.maximum(np.hypot(self.dx, self.dy) / limit, 1) / solid.clip(1e-9, 1)
        n = np.stack([-self.dx / steep, -self.dy / steep, np.ones_like(self.dx)], axis=2)
        n = n / np.linalg.norm(n, axis=2, keepdims=True) / 2 + 0.5
        os.makedirs(OUT, exist_ok=True)
        eight = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)  # noqa: E731
        base = os.path.join(OUT, self.name)
        Image.fromarray(np.dstack([eight(color), eight(self.alpha)]), "RGBA").save(base + "_Color.png")
        Image.fromarray(eight(n)).save(base + "_Normal.png")
        Image.fromarray(eight(np.where(solid, np.clip(self.rough, 0.45, 1), 0.8))).save(base + "_Roughness.png")
        with open(os.path.join(WORK, self.name + ".json"), "w") as file:
            json.dump({"span": SPAN, "size": SIZE, "cells": self.cells}, file, indent=1)
        top, low = color[solid].max(axis=1), color[solid].min(axis=1)
        used = sum(w * h for _, _, w, h in self.cells.values()) / SPAN**2
        mean = color[solid].mean(axis=0) * 255
        print(f"[atlas] {self.name}: {len(self.cells)} cells on {used * 100:.0f}% of the sheet; albedo {low.min() * 255:.0f}-{top.max() * 255:.0f}, "
              f"saturation at most {((top - low) / top).max():.2f}, mean #{''.join(f'{round(c):02X}' for c in mean)}")


def shrink(sprite, step):
    out = dict(sprite)
    h, w = (s // step * step for s in sprite["alpha"].shape)
    for kind in ("color", "alpha", "dx", "dy", "rough"):
        a = sprite[kind][:h, :w]
        out[kind] = a.reshape(h // step, step, w // step, step, *a.shape[2:]).mean(axis=(1, 3))
    return out


def blurred(sprite):
    if "soft" not in sprite:
        image = Image.fromarray((sprite["alpha"] * 255).astype(np.uint8)).copy()
        small = image.resize((max(3, image.width // 8), max(3, image.height // 8)), Image.BILINEAR)
        sprite["soft"] = np.asarray(small.resize(image.size, Image.BICUBIC), np.float32) / 255
    return sprite["soft"]


def spread(color, alpha):
    """Fills the clear texels with their nearest leaf's colour, or mipmaps give it a pale rim."""
    known = (alpha > 0.5).astype(np.float32)
    out = color * known[..., None]
    levels = [(out, known)]
    while levels[-1][1].shape[0] > 4:
        c, k = levels[-1]
        h = c.shape[0] // 2
        levels.append((c.reshape(h, 2, h, 2, 3).sum(axis=(1, 3)), k.reshape(h, 2, h, 2).sum(axis=(1, 3))))
    fill = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)[..., None]
    for c, k in reversed(levels[:-1]):
        fill = np.repeat(np.repeat(fill, 2, axis=0), 2, axis=1)
        fill = np.where((k > 0)[..., None], c / np.maximum(k, 1e-6)[..., None], fill)
    return np.where((alpha > 0.5)[..., None], color, fill)


# --- What goes on them -----------------------------------------------------------------------------


def parts():
    data = np.load(os.path.join(WORK, "parts.npz"))
    names = {key.split(".")[0] for key in data.files}
    return {n: {kind: data[f"{n}.{kind}"] for kind in ("color", "alpha", "dx", "dy", "rough")} for n in names}


NETTLE = [((497, 856), (500, 640), 112), ((556, 396), (632, 590), 84), ((540, 222), (350, 296), 96), ((180, 152), (20, 146), 98), ((188, 650), (20, 628), 88)]
BURDOCK = [((185, 622), (168, 320), 146), ((632, 910), (602, 620), 142), ((432, 352), (388, 125), 102), ((165, 266), (142, 43), 112)]


def stem_strip(target, sat, seed=0):
    """A herb's stem laid flat: ribs down it, fibres, darker blotches, and the odd scarred node."""
    rng = np.random.default_rng(50 + seed)
    tall, wide = 960, 62

    def grain(rows, cols):
        small = Image.fromarray(rng.random((rows, cols)).astype(np.float32))
        return np.asarray(small.resize((wide, tall), Image.BICUBIC)) - 0.5

    u, t = np.meshgrid(np.arange(wide) / wide, np.arange(tall) / tall)
    ribs = np.cos(u * math.tau * 5 + grain(6, 3) * 1.2)
    fibre, blotch, fine = grain(24, 31), grain(18, 4), grain(240, 31)
    node_at = sum(np.exp(-(((t - c) * 130) ** 2)) for c in (0.13, 0.31, 0.47, 0.66, 0.83))
    shade = 1 + 0.13 * ribs + 0.35 * fibre + 0.4 * blotch + 0.22 * fine - 0.3 * node_at
    warm = np.clip(blotch * 1.6 + node_at * 0.3, 0, 0.5)[..., None]
    lin = rgb(target) * (1 - warm * sat) + rgb("#5E463A") * warm * sat
    height = ribs * 0.35 + fibre * 0.5 + node_at * 0.6
    dy, dx = np.gradient(height)
    color = np.clip(cap_saturation(to_srgb(lin * np.clip(shade, 0.35, 1.7)[..., None]), SATURATION), 31 / 255, 234 / 255)
    return {"color": color, "alpha": np.ones((tall, wide)), "dx": dx * 1.5, "dy": -dy * 1.5, "rough": 0.78 + 0.2 * fibre}


def weeds(part):
    sheet = Sheet("Weeds")
    greens = ["#435031", "#4B5836", "#3F4B30", "#525B39", "#4A5233"]
    for i, (where, green) in enumerate(zip(NETTLE, greens)):
        sheet.cell(f"Nettle{i}", 0.02 + i * 1.0, 4.72, 0.98, 1.02)
        sheet.stamp(f"Nettle{i}", tone(cut("nettle_plant", *where), green, 0.8, 1.1, "#6B5A38" if i in (1, 3) else None), (0, 0), 0, 1.0, squeeze=0.74)
    for i in range(2):
        sheet.cell(f"NettleDry{i}", 5.02 + i * 1.0, 4.72, 0.98, 1.02)
        sheet.stamp(f"NettleDry{i}", tone(cut("nettle_plant", *NETTLE[1 + i]), ["#65503A", "#75624A"][i], 0.35, 1.3), (0, 0), 0, 1.0, squeeze=0.55)
    sheet.cell("NettleTop", 7.02, 4.72, 0.96, 1.02)
    sheet.stamp("NettleTop", tone(cut("nettle_plant", (440, 550), (292, 540), 98), "#58623F", 0.8), (0, 0), 0, 0.92, squeeze=0.84)
    for i, (where, color) in enumerate(zip(BURDOCK, ["#4C573A", "#566040", "#5F6343", "#6D5A3E"])):
        sheet.cell(f"Burdock{i}", 0.02 + i * 1.99, 5.8, 1.96, 2.15)
        sheet.stamp(f"Burdock{i}", tone(cut("shrub_03", *where), color, 0.6 if i < 3 else 0.35, 1.25, "#6B5638" if i == 2 else None), (0, 0), 0, 2.1)
    # single grass blades: nine from one scan, green and then dry
    blades = [(26, 62), (70, 50), (106, 116), (151, 108), (191, 104), (235, 118), (280, 146), (319, 108)]
    for i in range(12):
        column = [0, 1, 2, 3, 6, 7, 5, 4, 1, 3, 6, 2][i]
        foot, top = 922, [105, 65, 95, 105, 105, 120, 150, 110][column]
        centre = blades[column][0] / 422 * 1024
        dry = i >= 7
        color = ["#57613D", "#4E5A38", "#616541", "#6A6A45", "#5A6340", "#70704A", "#50593A", "#94835C", "#A08E66", "#84724F", "#8F7F5B", "#786849"][i]
        sheet.cell(f"Blade{i}", 0.02 + i * 0.28, 0.02, 0.26, 3.75)
        leaf = cut("Foliage001", (centre, foot), (centre, top), 42 if column in (2, 4, 6) else 34, 960)
        sheet.stamp(f"Blade{i}", tone(leaf, color, 0.35 if dry else 0.7, 1.0), (0, 0), 0, 3.72)
    # seed heads: feathery reed-grass gone tan, and nodding oat
    for i, (x, top) in enumerate([(128, 150), (428, 95), (655, 135), (878, 85)]):
        sheet.cell(f"Reed{i}", 4.55 + i * 0.52, 0.02, 0.5, 2.1)
        head = cut("Foliage002", (x + (20, 5, 12, 0)[i], 660), (x + (45, 10, 12, 12)[i], top), 62, 700)
        sheet.stamp(f"Reed{i}", tone(head, ["#9A875F", "#8C7853", "#A7946C", "#7F6E4E"][i], 0.6, 1.15), (0, 0), 0, 2.08)
    for i, (foot, top, half) in enumerate([((95, 560), (80, 145), 82), ((382, 560), (430, 170), 92), ((914, 560), (925, 170), 108)]):
        sheet.cell(f"Oat{i}", 4.55 + i * 0.86, 2.2, 0.84, 2.0)
        sheet.stamp(f"Oat{i}", tone(cut("Foliage003", foot, top, half, 600), ["#8D8259", "#7D7A52", "#9A8A60"][i], 0.6, 1.0), (0, 0), 0, 1.96)
    for i, (name, color, sat) in enumerate([("Stem", "#59613F", 0.7), ("Purple", "#5E4A3E", 0.4), ("Dead", "#7A664A", 0.3), ("Grey", "#7F776A", 0.2)]):
        sheet.cell(name, 3.42 + i * 0.27, 0.02, 0.24, 3.75)
        sheet.fill(name, stem_strip(color, sat, i))
    sheet.wipe("Oat1", 0.7, 1, 0, 0.2)
    sheet.wipe("Nettle0", 0, 0.12, 0, 0.05)
    sheet.cell("Burr", 6.75, 0.02, 0.6, 0.6)
    core = dict(part["BurrSkin"], color=spread_small(part["BurrSkin"]))  # a solid middle under the hooks
    across = np.linspace(-1, 1, core["alpha"].shape[0])
    core["alpha"] = (np.hypot(across[:, None], across[None, :]) < 0.96).astype(float)
    sheet.stamp("Burr", tone(core, "#41392A", 0.7), (0, 0.09), 0, 0.41)
    sheet.stamp("Burr", tone(part["Burr"], "#5A4F39", 0.7), (0, 0), 0, 0.59)
    sheet.cell("BurrSkin", 6.75, 0.7, 0.6, 0.6)
    skin = dict(part["BurrSkin"])
    skin["color"] = spread_small(skin)
    sheet.fill("BurrSkin", skin)
    sheet.save()


def spread_small(sprite):
    c, a = sprite["color"], sprite["alpha"]
    return np.where((a > 0.5)[..., None], c, c[a > 0.5].mean(axis=0) * 0.5)


def strand(sheet, cell, long, wide, size, gaps, strings, seed, leaves, odd, string="#54433A", spread=(0.35, 1.5), squeeze=(0.6, 1.0), thick=0.017, stalk=0.02, odds=0.05):
    """A twig hung with leaves: thin strings, leaves on short stalks at uneven gaps, thinnest at the end. `odd`
    are the few yellow or dead ones."""
    dice = np.random.default_rng(seed)
    drops = []
    for s in range(strings):
        reach = long * (0.97 if s == 0 else dice.uniform(0.55, 0.85))
        start = 0.0 if s == 0 else dice.uniform(0.05, 0.3) * long
        out = 0.0 if s == 0 else (1 if s % 2 else -1) * dice.uniform(0.5, 0.95) * (wide / 2 - size * 0.75)
        sway = dice.uniform(-1, 1) * wide * 0.07
        path = [(out * (1 - (1 - q) ** 2) + sway * math.sin(q * 5), start + q * (reach - start)) for q in np.linspace(0, 1, 16)]
        sheet.line(cell, path, np.linspace(thick, 0.007, 16), string, seed + s)
        q = 0.04 if s else 0.08
        side = 1
        while q < 1:
            i = min(14, int(q * 15))
            f = q * 15 - i
            x, y = (path[i][k] * (1 - f) + path[i + 1][k] * f for k in (0, 1))
            drops.append((dice.random(), x, y, side, q))
            side = -side if dice.random() < 0.8 else side
            q += gaps / (reach - start) * dice.uniform(0.5, 1.6)
    for _, x, y, side, q in sorted(drops):
        turn = -side * dice.uniform(*spread)
        leaf = odd[dice.integers(len(odd))] if dice.random() < odds else leaves[dice.integers(len(leaves))]
        if stalk > 0.02:
            sheet.line(cell, [(x, y), (x - math.sin(turn) * stalk, y + math.cos(turn) * stalk)], [0.008, 0.007], "#6F6B47", seed)
        sheet.stamp(cell, leaf, (x - math.sin(turn) * stalk, y + math.cos(turn) * stalk), turn, size * dice.uniform(0.7, 1.12) * (1 - 0.25 * q),
                    dice.uniform(0.78, 1.18), dice.uniform(*squeeze), 0.35)


BIRCH = [((168, 460), (172, 55), 100), ((505, 455), (500, 30), 118), ((865, 460), (830, 50), 108), ((185, 985), (185, 550), 122), ((535, 990), (535, 545), 118), ((865, 985), (858, 550), 108)]


def trees(part):
    sheet = Sheet("Trees")
    raw = [cut("LeafSet014", *where, tall=200) for where in BIRCH]
    shades = ["#465232", "#4F5B38", "#3E4A2E", "#5A623E", "#4A5535"]
    leaves = [tone(raw[i % 6], shades[i % 5], 0.65, 1.2) for i in range(10)]
    yellow = [tone(raw[i], c, 0.6, 1.2) for i, c in enumerate(["#8A7A46", "#75673F"])]

    for i in range(4):  # the big tree's weeping twigs
        sheet.cell(f"Strand{i}", 0.02 + i * 0.99, 4.45, 0.96, 3.5)
        strand(sheet, f"Strand{i}", 3.45, 0.94, 0.34, 0.105, 3, 20 + i, leaves, yellow)
    for i in range(3):  # shorter, fuller sprays for saplings and the crown's inside
        sheet.cell(f"Spray{i}", 0.02 + i * 1.35, 2.3, 1.32, 2.1)
        strand(sheet, f"Spray{i}", 2.05, 1.30, 0.40, 0.115, 5, 40 + i, leaves, yellow)
    for i in range(3):
        sheet.cell(f"Pine{i}", 0.02 + i * 1.35, 0.02, 1.32, 2.2)
        sheet.stamp(f"Pine{i}", tone(part[f"Pine{i}"], "#46533A", 1.0), (0, 0), 0, 1.94)
    sheet.cell("BirchBark", 4.1, 0.0, 1.5, 8.0)
    sheet.fill("BirchBark", part["BirchBark"])
    sheet.cell("OldBark", 5.7, 4.2, 1.5, 3.75)
    sheet.fill("OldBark", part["OldBark"])
    for i, (name, color, sat) in enumerate([("TwigSkin", "#54443A", 0.4), ("PineSkin", "#6F5845", 0.5)]):
        sheet.cell(name, 5.7 + i * 0.35, 0.02, 0.3, 4.1)
        sheet.fill(name, stem_strip(color, sat, i))
    sheet.cell("PineFoot", 6.42, 0.02, 1.5, 2.0)
    sheet.fill("PineFoot", bark("pine_bark", "#5E4C40", 0.6))
    sheet.cell("PineUpper", 6.42, 2.08, 1.5, 2.0)
    sheet.fill("PineUpper", bark("pine_bark", "#8A6245", 0.75, 0.5))
    low, high = bark("pine_bark", "#5E4C40", 0.6), bark("pine_bark", "#8A6245", 0.75, 0.5)  # dark plates giving way to orange
    rows, cols = low["alpha"].shape
    ragged = noise(np.random.default_rng(77), rows, cols, 60) * 0.12 + noise(np.random.default_rng(78), rows, cols, 16) * 0.06
    ragged = ragged * np.sin(np.linspace(0, math.pi, cols)) ** 0.5  # the two side edges have to meet
    turned = np.clip((1 - np.linspace(0, 1, rows)[:, None] - 0.5 + ragged) * 3.2 + 0.5, 0, 1)
    sheet.cell("PineTurn", 7.26, 4.2, 0.72, 3.75)
    sheet.fill("PineTurn", {k: low[k] * (1 - (t := turned[..., None] if low[k].ndim == 3 else turned)) + high[k] * t for k in ("color", "alpha", "dx", "dy", "rough")})
    sheet.save()


def bark(name, target, sat, relief=1.0):
    """A scanned bark, lapped over its own side edge so the strip closes round a trunk."""
    scan = lambda kind, mode: np.asarray(Image.open(os.path.join(SOURCE, name, f"{name}_{kind}_1k.jpg")).convert(mode), np.float32) / 255  # noqa: E731
    color, height, rough = scan("diff", "RGB"), scan("disp", "L"), scan("rough", "L")
    wide, lap = 640, 80  # of 1024, so there is bark past the cut to lap with
    fade = np.clip(np.arange(wide) / lap, 0, 1)

    def closed(a):
        f = fade if a.ndim == 2 else fade[:, None]
        past = np.concatenate([a[:, wide : wide + lap], a[:, lap:wide]], axis=1)
        return a[:, :wide] * f + past * (1 - f)

    color, height, rough = closed(color), closed(height), closed(rough)
    dy, dx = np.gradient((height - height.mean()) / max(height.std(), 1e-3) * relief)
    sprite = {"color": color, "alpha": np.ones(height.shape), "dx": dx * 3.0, "dy": -dy * 3.0, "rough": rough}
    return tone(sprite, target, sat, 1.1)


# --- Stalks: mugwort, goldenrod gone to seed, and what grows in cracks -------------------------------

LANCE = [((228, 814), (226, 171), 38), ((551, 879), (552, 122), 44), ((754, 853), (756, 119), 44), ((380, 878), (380, 107), 44)]
DANDELION = [((107, 904), (93, 106), 55), ((479, 931), (473, 135), 52)]


def stalks(part):
    sheet = Sheet("Stalks")
    dice = np.random.default_rng(90)
    lance = [cut("LeafSet013", *where) for where in LANCE]
    lobes = [tone(lance[i % 4], c, 0.6, 0.8) for i, c in enumerate(["#46523A", "#4E5A3F", "#3F4A34", "#556045"])]
    for i in range(4):  # mugwort: a leaf cut to the midrib into lobes, and those into teeth
        cell, long = f"Mugwort{i}", 1.86
        sheet.cell(cell, 0.02 + i * 1.62, 6.05, 1.6, 1.92)
        sheet.line(cell, [(0, 0), (0.02, long * 0.5), (0, long * 0.92)], [0.022, 0.016, 0.008], "#5F6644", i)
        for k in range(5):
            t = 0.2 + 0.15 * k
            size = (0.50, 0.68, 0.74, 0.62, 0.44)[k] * dice.uniform(0.88, 1.08)
            for side in (-1, 1):
                turn = -side * (0.95 - 0.1 * k + dice.normal(0, 0.06))
                foot = np.array([0, long * t + dice.uniform(-0.03, 0.03)])
                sheet.stamp(cell, lobes[dice.integers(4)], foot, turn, size, dice.uniform(0.85, 1.12), 1.35, 0.25)
                way = np.array([-math.sin(turn), math.cos(turn)])
                for q, lean in ((0.35, 0.6), (0.5, -0.55), (0.62, 0.5)):
                    sheet.stamp(cell, lobes[dice.integers(4)], foot + way * size * q, turn + lean, size * 0.45, dice.uniform(0.85, 1.12), 1.7)
        sheet.stamp(cell, lobes[i], (0, long * 0.66), 0, long * 0.33, 1.05, 1.5, 0.25)
    buds = [tone(lance[i], c, 0.4, 0.8) for i, c in enumerate(["#7A7A5C", "#69694C", "#87805F"])]
    spent = [tone(lance[i], c, 0.35, 0.9) for i, c in enumerate(["#6E5841", "#5C4936", "#7F684C"])]
    for i in range(4):  # mugwort's plumes of tiny heads: two in leaf, two last year's
        cell, dry = f"Plume{i}", i >= 2
        sheet.cell(cell, 0.02 + i * 1.02, 3.6, 1.0, 2.4)
        kit = spent if dry else buds
        for arm in range(9):
            y0 = 0.1 + arm * 0.22
            side = 1 if arm % 2 else -1
            reach = (0.62 - 0.05 * arm) * dice.uniform(0.8, 1.1)
            path = [(side * 0.42 * (1 - (1 - q) ** 1.6) * reach / 0.62, y0 + reach * q) for q in np.linspace(0, 1, 7)] if arm < 8 else [(0, q * 2.2) for q in np.linspace(0, 1, 7)]
            sheet.line(cell, path, np.linspace(0.014, 0.006, 7), "#5E4C39" if dry else "#6A6348", i * 20 + arm)
            for q in np.arange(0.18, 1.0, 0.045 if arm < 8 else 0.02):
                j = min(5, int(q * 6))
                x, y = (path[j][n] + (path[j + 1][n] - path[j][n]) * (q * 6 - j) for n in (0, 1))
                sheet.stamp(cell, kit[dice.integers(3)], (x, y), dice.uniform(-1.1, 1.1), dice.uniform(0.07, 0.11), dice.uniform(0.75, 1.2), 2.6)
    fluff = [tone(cut("Foliage002", (148, 660), (173, 150), 62, 700), c, 0.4, 1.1) for c in ("#8D7A5B", "#9C8967", "#7A684C")]
    for i in range(3):  # goldenrod's one-sided plumes, brown and gone to fluff
        cell = f"Golden{i}"
        sheet.cell(cell, 4.12 + i * 1.3, 3.6, 1.28, 2.4)
        sheet.line(cell, [(0, 0), (0.02, 1.2), (0.0, 2.25)], [0.02, 0.014, 0.008], "#6B563F", i)
        for arm in range(20):
            y0 = 0.12 + arm * 0.1
            side = 1 if arm % 2 else -1
            size = (0.68 - 0.022 * arm) * dice.uniform(0.8, 1.15)
            sheet.stamp(cell, fluff[dice.integers(3)], (0, y0), -side * dice.uniform(0.75, 1.15), size, dice.uniform(0.8, 1.15), 3.4, 0.2)
        sheet.stamp(cell, fluff[i], (0, 1.7), 0, 0.66, 1.0, 2.6, 0.2)
    for i, (color, sat, dry) in enumerate([("#55603D", 0.7, 0), ("#606A43", 0.7, 0), ("#6A6B45", 0.6, 1), ("#6E5940", 0.35, 0), ("#84704F", 0.35, 0)]):
        sheet.cell(f"Lance{i}", 6.5 + i * 0.295, 6.05, 0.285, 1.92)
        sheet.stamp(f"Lance{i}", tone(lance[i % 4], color, sat, 1.0, "#6B5638" if dry else None), (0, 0), 0, 1.9, squeeze=1.0)
    for i, where in enumerate(DANDELION):
        sheet.cell(f"Dandelion{i}", 0.02 + i * 0.5, 1.7, 0.48, 1.85)
        sheet.stamp(f"Dandelion{i}", tone(cut("LeafSet020", *where), ["#4C5838", "#55603D"][i], 0.7, 1.0), (0, 0), 0, 1.82, squeeze=1.3)
    small = [tone(cut("LeafSet001", *where), c, 0.6, 1.0) for where, c in zip(BOXELDER, ["#515E3D", "#5B6743", "#48543A", "#646A46"])]
    red = [tone(cut("LeafSet001", *BOXELDER[0]), "#76523F", 0.4), tone(cut("LeafSet001", *BOXELDER[1]), "#8A7649", 0.5)]
    for i in range(3):  # knotgrass: wiry sprigs of small leaves, trodden low
        sheet.cell(f"Knot{i}", 1.55 + i * 0.86, 1.7, 0.84, 1.85)
        strand(sheet, f"Knot{i}", 1.8, 0.82, 0.21, 0.07, 4, 60 + i, small, red, "#6B5340", (0.3, 1.2), (0.55, 0.8), 0.012, odds=0.1)
    blades = [(70, 50), (106, 116), (235, 118), (319, 108), (26, 62), (191, 104)]
    for i, (centre, _) in enumerate(blades):
        sheet.cell(f"Short{i}", 4.15 + i * 0.24, 1.7, 0.23, 1.85)
        leaf = cut("Foliage001", (centre / 422 * 1024, 922), (centre / 422 * 1024, 110), 40, 700)
        sheet.stamp(f"Short{i}", tone(leaf, ["#58643C", "#505C38", "#656B44", "#5D673F", "#91805A", "#7D6C4C"][i], 0.7 if i < 4 else 0.35, 1.0), (0, 0), 0, 1.83)
    for i, (name, color, sat) in enumerate([("Stem", "#5B6140", 0.7), ("Purple", "#604A40", 0.4), ("Dead", "#745F46", 0.3), ("Wire", "#6B5644", 0.3)]):
        sheet.cell(name, 7.0 + i * 0.25, 0.02, 0.24, 3.5)
        sheet.fill(name, stem_strip(color, sat, 10 + i))
    sheet.save()


# --- Broadleaf: aspen, box elder, willow, poplar, lime -------------------------------------------------

BOXELDER = [((164, 463), (150, 36), 90), ((483, 970), (504, 569), 90), ((847, 956), (832, 582), 78), ((190, 943), (172, 574), 84)]
ASPEN = [((x, foot), (x - 4, top), 124) for x in (180, 514, 850) for top, foot in ((8, 333), (353, 667))]
POPLAR = [((536, 172), (1011, 180), 155), ((528, 515), (1004, 499), 136), ((569, 852), (991, 858), 134), ((28, 187), (480, 184), 130)]
LIME = [((240, 492), (219, 46), 120), ((515, 504), (507, 46), 127), ((792, 475), (808, 65), 133), ((252, 975), (223, 545), 117), ((780, 970), (808, 564), 117)]


def broadleaf(part):
    sheet = Sheet("Broadleaf")

    def kit(scan, spots, greens, sat=0.65):
        raw = [cut(scan, *where, tall=240) for where in spots]
        return [tone(raw[i % len(raw)], greens[i % len(greens)], sat, 1.15) for i in range(10)], raw

    aspen, raw = kit("LeafSet024", ASPEN, ["#4C5A3A", "#566344", "#455238", "#5F6A49"])
    gold = [tone(raw[0], "#8E7C45", 0.6), tone(raw[1], "#7A6A42", 0.6)]
    lime, raw_lime = kit("LeafSet004", LIME, ["#45532F", "#4E5C37", "#3E4B2D", "#58643E", "#4A5733"])
    lime_odd = [tone(raw_lime[0], "#857545", 0.6), tone(raw_lime[2], "#6B5A3B", 0.5)]
    poplar, raw_poplar = kit("LeafSet023", POPLAR, ["#4A5833", "#55623B", "#424F30", "#606B45"])
    poplar_odd = [tone(raw_poplar[1], "#8C7C47", 0.6), tone(raw_poplar[2], "#73623F", 0.5)]
    willow, raw_willow = kit("LeafSet013", LANCE, ["#55624A", "#4B583F", "#606C54", "#46533A"], 0.55)
    willow_odd = [tone(raw_willow[0], "#89794B", 0.6)]
    box = [tone(cut("LeafSet001", *where, tall=300), c, 0.65, 1.1) for where, c in zip(BOXELDER, ["#4F5E36", "#59673F", "#465431", "#626D45"])]
    for i in range(2):  # boughs of the big trees: many small leaves in overlapping tiers
        sheet.cell(f"LimeBough{i}", 0.02 + i * 1.98, 5.36, 1.95, 2.6)
        strand(sheet, f"LimeBough{i}", 2.5, 1.9, 0.40, 0.085, 8, 100 + i, lime, lime_odd, squeeze=(0.65, 1.0), stalk=0.05)
        sheet.cell(f"PoplarBough{i}", 3.99 + i * 1.98, 5.36, 1.95, 2.6)
        strand(sheet, f"PoplarBough{i}", 2.5, 1.9, 0.38, 0.095, 7, 110 + i, poplar, poplar_odd, squeeze=(0.6, 0.95), stalk=0.07)
    for i in range(2):
        sheet.cell(f"Aspen{i}", 0.02 + i * 1.32, 3.22, 1.3, 2.1)
        strand(sheet, f"Aspen{i}", 2.0, 1.28, 0.42, 0.14, 4, 120 + i, aspen, gold, "#5E5A48", stalk=0.10, squeeze=(0.55, 1.0))
        sheet.cell(f"Poplar{i}", 2.66 + i * 1.32, 3.22, 1.3, 2.1)
        strand(sheet, f"Poplar{i}", 2.0, 1.28, 0.50, 0.15, 4, 130 + i, poplar, poplar_odd, "#5E5A44", stalk=0.09, squeeze=(0.6, 1.0))
        cell, dice = f"BoxElder{i}", np.random.default_rng(140 + i)
        sheet.cell(cell, 5.30 + i * 1.34, 3.22, 1.32, 2.1)
        sheet.line(cell, [(0, 0), (0.03, 0.9), (0, 1.55)], [0.018, 0.013, 0.008], "#5B6040", i)
        for k in range(7):  # each leaf is three or five toothed leaflets on one stalk
            y, side = 0.14 + k * 0.215, (0 if k == 6 else 1 if k % 2 else -1)
            turn = -side * dice.uniform(0.75, 1.15)
            way = np.array([-math.sin(turn), math.cos(turn)])
            root, stalk, size = np.array([0.0, y]), 0.15, 0.50 * dice.uniform(0.85, 1.1)
            sheet.line(cell, [root, root + way * (stalk + 0.05)], [0.010, 0.008], "#6E6A45", k)
            for lean, at, big in ((0.95, 0.7, 0.8), (-0.95, 0.7, 0.8), (0, 1.0, 1.08)):
                sheet.stamp(cell, box[dice.integers(4)], root + way * stalk * at, turn + lean, size * big, dice.uniform(0.82, 1.15), dice.uniform(0.85, 1.1), 0.3)
    for i in range(3):
        sheet.cell(f"Willow{i}", 0.02 + i * 1.02, 0.02, 1.0, 3.15)
        strand(sheet, f"Willow{i}", 3.0, 0.98, 0.50, 0.085, 3, 150 + i, willow, willow_odd, "#6B6040", (0.25, 0.85), (1.0, 1.5), 0.016)
    for i, (name, scan, color) in enumerate((("LimeBark", "bark_willow_02", "#544D43"), ("PoplarBark", "bark_willow_02", "#6A6458"))):
        sheet.cell(name, 3.1 + i * 1.95, 0.02, 1.9, 3.15)
        sheet.fill(name, bark(scan, color, 0.45))
    for i, (name, color, sat) in enumerate((("AspenSkin", "#747561", 0.3), ("WillowSkin", "#6C6344", 0.4), ("BoxSkin", "#5F6048", 0.4))):
        sheet.cell(name, 7.02 + i * 0.32, 0.02, 0.3, 3.15)
        sheet.fill(name, stem_strip(color, sat, 20 + i))
    sheet.save()


# --- Cover: moss, lichen and dead leaves ---------------------------------------------------------------

LITTER = [
    ("LeafSet011", (187, 517), (192, 32), 105, "#5E4A3A"), ("LeafSet011", (528, 528), (540, 29), 110, "#6B5442"), ("LeafSet011", (847, 523), (821, 24), 110, "#7A614B"),
    ("LeafSet011", (166, 972), (130, 610), 112, "#54443A"), ("LeafSet011", (520, 980), (496, 601), 98, "#43372F"), ("LeafSet008", (54, 530), (484, 512), 88, "#7D6244"),
    ("LeafSet008", (541, 522), (975, 509), 90, "#94804C"), ("LeafSet008", (36, 879), (492, 879), 92, "#6E563D"), ("LeafSet021", (94, 276), (93, 13), 85, "#8E7B4A"),
    ("LeafSet021", (605, 292), (609, 40), 80, "#6D5239"), ("LeafSet012", (452, 629), (65, 640), 88, "#705A42"), ("LeafSet004", (240, 492), (219, 46), 120, "#665340"),
]


def noise(rng, h, w, size):
    """Smooth noise of about unit spread whose lumps are `size` pixels across."""
    small = rng.normal(size=(max(2, round(h / size)) + 1, max(2, round(w / size)) + 1)).astype(np.float32)
    out = np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC))
    return (out - out.mean()) / out.std()


def cushions(w, h, chance, seed, big=0.26):
    """Moss: many small domes, crowded where `chance`(u, t) is high, so the edge is scalloped and specks stand
    off it. u runs -1..1 across, t 0..1 up."""
    rng = np.random.default_rng(seed)
    rows, cols = round(h * PX), round(w * PX)
    lift, shade = np.zeros((rows, cols), np.float32), np.zeros((rows, cols), np.float32)
    patchy = noise(rng, rows, cols, 0.55 * PX)
    for _ in range(int(w * h * 330)):
        x, y = rng.uniform(0.04, w - 0.04), rng.uniform(0.04, h - 0.04)
        want = chance(x / w * 2 - 1, 1 - y / h) + 0.28 * patchy[int(y * PX), int(x * PX)]
        if rng.random() > want:
            continue
        r = min(rng.uniform(0.04, big) * min(1, max(0.25, want)), x - 0.01, w - x - 0.01, y - 0.01, h - y - 0.01)
        if r < 0.02:
            continue
        c0, c1, r0, r1 = (int(v * PX) for v in (x - r, x + r, y - r, y + r))
        yy, xx = np.mgrid[r0:r1, c0:c1]
        d = np.hypot(xx / PX - x, yy / PX - y) / r
        dome = np.where(d < 1, np.sqrt(np.maximum(0, 1 - d * d)) * r * 0.42, 0)
        here = np.s_[r0:r1, c0:c1]
        over = dome > lift[here]
        lift[here] = np.where(over, dome, lift[here])
        shade[here] = np.where(over, rng.normal(0, 1), shade[here])
    fuzz = noise(rng, rows, cols, 3) * 0.6 + noise(rng, rows, cols, 7) * 0.4
    alpha = (lift + 0.006 * fuzz > 0.008).astype(np.float32)
    age = np.clip(0.5 + 0.35 * noise(rng, rows, cols, 0.4 * PX) + 0.18 * shade, 0, 1)[..., None]
    lin = rgb(fresh("#46502C")) * (1 - age) + rgb("#6C6A38") * age
    brown = np.clip(0.9 * noise(rng, rows, cols, 0.3 * PX) - 0.9, 0, 0.7)[..., None]
    lin = lin * (1 - brown) + rgb("#5E4B34") * brown
    lin = lin * np.clip(0.72 + 2.6 * lift + 0.24 * fuzz, 0.35, 1.7)[..., None]
    dy, dx = np.gradient(lift * PX * 0.8 + fuzz * 0.55)
    return {"color": to_srgb(lin), "alpha": alpha, "dx": dx, "dy": -dy, "rough": np.full(lift.shape, 0.93, np.float32)}, lift


def crusts(w, h, seed, count):
    """Lichen on concrete: round crusts of mixed sizes with a scalloped, paler rim. Ochre and grey."""
    rng = np.random.default_rng(seed)
    rows, cols = round(h * PX), round(w * PX)
    color, alpha, lift = np.zeros((rows, cols, 3)), np.zeros((rows, cols), np.float32), np.zeros((rows, cols), np.float32)
    grain, yy, xx = noise(rng, rows, cols, 4), *np.mgrid[0:rows, 0:cols]
    for _ in range(count):
        r = 0.05 + 0.3 * rng.random() ** 2.2
        x, y = rng.uniform(r + 0.03, w - r - 0.03), rng.uniform(r + 0.03, h - r - 0.03)
        dx, dy = xx / PX - x, yy / PX - y
        a, lobes, phase = np.arctan2(dy, dx), rng.integers(9, 19), rng.uniform(0, 6)
        d = np.hypot(dx, dy) / (r * (1 + 0.07 * np.cos(a * lobes + phase) + 0.10 * np.cos(a * 3 + phase) + 0.02 * grain))
        on = (d < 1) & ~((d < rng.uniform(0, 0.5)) & (grain > 0.3))
        base = rgb("#8F7440" if rng.random() < 0.38 else ("#8F9083", "#A3A395", "#7C7D6C")[rng.integers(3)])
        lit = np.clip(0.75 + 0.45 * d**3 + 0.17 * grain, 0.4, 1.5)[..., None]
        color = np.where(on[..., None], base * lit, color)
        lift = np.where(on, 0.012 + 0.012 * d + 0.004 * grain, lift)
        alpha = np.where(on, 1, alpha)
    dy, dx = np.gradient(lift * PX)
    return {"color": to_srgb(color), "alpha": alpha, "dx": dx, "dy": -dy, "rough": np.full((rows, cols), 0.9, np.float32)}, lift * 0


def cover(part):
    sheet = Sheet("Cover")
    lifts = {}

    def lay(name, x, y, w, h, made):
        sprite, lift = made
        sheet.cell(name, x, y, w, h)
        r0, c0 = round(SIZE - (y + h) * PX), round(x * PX)
        here = np.s_[r0 : r0 + lift.shape[0], c0 : c0 + lift.shape[1]]
        sheet.color[here] = np.clip(sprite["color"], 0, 1)
        for kind in ("alpha", "dx", "dy", "rough"):
            getattr(sheet, kind)[here] = sprite[kind]
        lifts[name] = np.asarray(Image.fromarray(lift.astype(np.float32)).resize((max(2, round(w * 16)), max(2, round(h * 16))), Image.BOX))

    for i in range(3):
        lay(f"Moss{i}", 0.03 + i * 2.65, 5.32, 2.625, 2.625, cushions(2.625, 2.625, lambda u, t: 1.15 - 1.25 * math.hypot(u, t * 2 - 1), 200 + i))
    for i in range(2):  # sits in a roof edge, a ledge or a joint: thick at the bottom, frayed above
        lay(f"MossEdge{i}", 0.03, 3.84 + i * 0.735, 7.9, 0.71, cushions(7.9, 0.71, lambda u, t: 1.15 - 1.3 * t, 210 + i, 0.17))
    for i in range(2):  # below a leak: thick at the top, running down in fingers
        lay(f"MossDrip{i}", 0.03 + i * 1.34, 0.1, 1.31, 3.6, cushions(1.31, 3.6, lambda u, t, i=i: 1.0 * t**0.8 - 0.75 * abs(u) + 0.3 * math.cos(u * 9 + i * 2) - 0.12, 220 + i, 0.16))
    for i in range(3):
        lay(f"Lichen{i}", 2.75 + i * 1.3, 2.45, 1.28, 1.28, crusts(1.28, 1.28, 230 + i, 11))
    for i, (scan, foot, tip, half, color) in enumerate(LITTER):
        name = f"Leaf{i}"
        sheet.cell(name, 2.75 + i % 6 * 0.86, 0.05 + i // 6 * 1.2, 0.85, 1.17)
        sprite = tone(cut(scan, foot, tip, half), color, 0.5, 1.15)
        sheet.stamp(name, sprite, (0, 0), 0, min(1.15, 0.83 / sprite["aspect"]))
    sheet.cell("Twig", 6.7, 2.45, 0.24, 1.28)
    sheet.fill("Twig", stem_strip("#5C4B3E", 0.3, 30))
    sheet.save()
    np.savez(os.path.join(WORK, "Cover_lift.npz"), **lifts)


if __name__ == "__main__":
    jobs = [Process(target=sheet, args=(parts(),)) for sheet in (weeds, stalks, trees, broadleaf, cover)]
    for job in jobs:
        job.start()
    for job in jobs:
        job.join()
    assert not any(job.exitcode for job in jobs)
