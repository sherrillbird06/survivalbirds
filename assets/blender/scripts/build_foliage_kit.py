"""The five-year foliage kit (O0): weeds, saplings and pre-disaster trees on two shared atlases.

    blender -b --factory-startup --python assets/blender/scripts/build_foliage_kit.py -- weeds | trees

The test piece is in: three weed clusters, a birch and a pine sapling, one mature birch with its far
version. The other species and variants come after the owner's yes and add cells to these atlases.
Out: assets/export/Zone_Kit/foliage/ (one FBX per group, maps beside it) and assets/blender/*.blend.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
import plant_lib as P
import sheet_lib as S
from mathutils import Vector

UP = Vector((0, 0, 1))


def around(a, tilt):
    """A unit vector at compass angle `a`, `tilt` radians up from level."""
    return Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt)))


def curve(start, way, length, steps, rng, bend=0.0, wander=0.05, toward=UP):
    """Points along a stem that leans toward `toward` (or away, if `bend` < 0) as it goes."""
    points, way = [Vector(start)], Vector(way).normalized()
    for _ in range(steps):
        way = (way + toward * bend / steps + Vector(rng.normal(0, wander, 3))).normalized()
        points.append(points[-1] + way * length / steps)
    return points


def fibres(size, seed, color, lines=26, rough=0.8, knots=0.0):
    """A stem strip: ridges running up it, with nodes. -> colour, height, roughness arrays"""
    h, w = size
    rng = np.random.default_rng(seed)
    field = S.blur(rng.normal(size=(h, w)), 1.0)
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    field = np.real(np.fft.ifft2(np.fft.fft2(field) * np.exp(-((fy * 160) ** 2) - (fx * 2.2) ** 2)))
    field /= field.std()
    x = np.arange(w)[None, :] / w
    ridge = np.cos(math.tau * lines * x / 4) * 0.5 + field * 0.5
    ring = np.exp(-(((np.arange(h)[:, None] / h * 9) % 1 - 0.5) ** 2) * 400) * knots
    tone = (1 + 0.16 * ridge + 0.10 * field - 0.35 * ring)[..., None]
    srgb = S.to_srgb(np.clip(S.rgb(color) * tone, 0, 1))
    return srgb, ridge * 0.006 + ring * 0.02, np.full((h, w), rough)


# --- Weeds ---------------------------------------------------------------------------------------


def weeds_atlas():
    atlas = P.Atlas("Weeds")
    leafy = atlas.paint
    rng = np.random.default_rng(4)
    # nettle: a heart-shaped, deeply toothed leaf, darker than the grass
    nettle = lambda t: 0.27 * math.sin(math.pi * min(1, t * 1.02) ** 0.62) ** 0.9 * (1 - 0.25 * t)  # noqa: E731
    for i, (tone, blight) in enumerate([("#46532F", 0.25), ("#4F5A35", 0.45), ("#5A5F3A", 0.62), ("#6A5636", 1.0)]):
        name = f"Nettle{i}"
        atlas.cell(name, 0.05 + i * 0.95, 6.35, 0.9, 1.6)
        mesh = P.dense_leaf(name, leafy, nettle, tone, "#7C8258", "#6B5334", 20 + i, teeth=13, bite=0.22, veins=7, blight=blight)
        atlas.lay(name, mesh, (0, 0.03, 0), rng.normal(0, 0.03), 1.52)
    # burdock: broad, wavy, pale-ribbed; the old ones are torn and brown
    broad = lambda t: 0.40 * math.sin(math.pi * min(1, t) ** 0.55) ** 0.75 * (1 + 0.05 * math.sin(t * 31))  # noqa: E731
    for i, (tone, blight) in enumerate([("#525C3B", 0.4), ("#5C6241", 0.62), ("#6E5B3E", 1.05)]):
        name = f"Burdock{i}"
        atlas.cell(name, 0.05 + i * 2.05, 3.75, 2.0, 2.5)
        mesh = P.dense_leaf(name, leafy, broad, tone, "#8D8A68", "#6E5638", 40 + i, veins=6, rows=150, half=48,
                            rise=0.07, cup=0.1, blight=blight, rough=0.7)
        atlas.lay(name, mesh, (0, 0.03, 0), 0, 2.42)
    # oat-grass: bunches of three or four blades, and the nodding heads
    for i, tone in enumerate(["#667044", "#7A7850", "#9C8A60", "#8A7A54"]):
        name = f"Blades{i}"
        atlas.cell(name, 0.05 + i * 0.62, 0.05, 0.58, 3.6)
        for k in range(4):
            lean = rng.uniform(-0.05, 0.05)
            slim = lambda t: 0.0105 * (1 - t**2.2) * min(1, 0.55 + t * 4)  # noqa: E731
            mesh = P.dense_leaf(f"{name}_{k}", leafy, slim, tone, "#A29C70", "#9A8258", 60 + i * 5 + k, veins=0,
                                rows=80, half=3, rise=0, cup=20, blight=0.35 + 0.15 * (i > 1))
            atlas.lay(name, mesh, ((k - 1.5) * 0.10, 0.02, 0.01 * k), lean * 0.6, rng.uniform(3.0, 3.52))
    seed = P.dense_leaf("Seed", leafy, lambda t: 0.17 * math.sin(math.pi * t**0.7), "#A08C62", "#BCA97C", "#8A734C", 90,
                        veins=3, rows=20, half=6, blight=0.4)
    for i in range(3):
        name = f"Oat{i}"
        atlas.cell(name, 2.6 + i * 0.5, 0.05, 0.45, 1.75)
        stem = [Vector((0.03 * math.sin(t * 3 + i), 0.02 + t * 1.6, 0)) for t in np.linspace(0, 1, 12)]
        atlas.lay(name, P.dense_stalk(f"{name}_stem", leafy, stem, np.linspace(0.013, 0.005, 12), "#9A8960", i))
        for k in range(64):  # packed close to the stem, so the strip draws little clear space
            t = 0.12 + 0.86 * (k / 64)
            side = 1 if k % 2 else -1
            reach = 0.13 * (1 - t) ** 0.5 * rng.uniform(0.3, 1.1) + 0.02
            root = Vector((0.03 * math.sin(t * 3 + i), 0.02 + t * 1.6, 0.0))
            end = root + Vector((side * reach, reach * rng.uniform(0.2, 0.9), 0.01))
            atlas.lay(name, P.dense_stalk(f"{name}_t{k}", leafy, [root, (root + end) / 2 + Vector((0, 0.02, 0)), end], [0.004] * 3, "#9A8960", k, 5))
            atlas.lay(name, seed, tuple(end + Vector((0, -0.02, 0.01))), -side * rng.uniform(0.2, 2.4), rng.uniform(0.13, 0.2))
    # stems, dead stems, and the burr's hooked skin
    px = atlas.size / atlas.span
    strips = {"Stem": (5.3, "#5E6640", 0.8), "Purple": (5.62, "#665644", 0.8), "Dead": (5.94, "#7B6648", 0.92), "Grey": (6.26, "#7F7668", 0.95)}
    for name, (x, tone, rough) in strips.items():
        atlas.cell(name, x, 0.05, 0.25, 3.6)
        atlas.panel(name, *fibres((round(3.65 * px) - round(0.05 * px), round((x + 0.25) * px) - round(x * px)), len(name), tone, rough=rough, knots=0.7))
    atlas.cell("Burr", 6.6, 0.05, 0.6, 0.6)
    hook = P.dense_stalk("Hook", leafy, [(0, 0, 0), (0, 0.6, 0.1), (0.1, 1, 0.3)], [0.05, 0.035, 0.012], "#7D6A4A", 5, 5)
    for _ in range(420):
        a, r = rng.uniform(0, math.tau), 0.29 * math.sqrt(rng.random())
        atlas.lay("Burr", hook, (r * math.cos(a), 0.3 + r * math.sin(a), 0.1 - r * r), a - math.pi / 2 + rng.normal(0, 0.5), 0.11)
    atlas.bake()
    return atlas


def nettle(atlas, name, seed, plants=17, spread=1.3):
    rng = np.random.default_rng(seed)
    plant = P.Plant(name, atlas, (0, 0, 1.2))
    for i in range(plants):
        a, r = rng.uniform(0, math.tau), spread * math.sqrt(rng.random())
        root = Vector((r * math.cos(a), r * math.sin(a), -0.15))
        tall = rng.uniform(2.6, 4.7) * (1 - 0.22 * r / spread)
        dead = i >= plants - 3
        lean = (around(a, 0) * rng.uniform(0.02, 0.22) + UP).normalized()
        stem = curve(root, lean, tall, 6, rng, 0.0, 0.04)
        plant.tube("Dead" if dead else "Purple", stem, np.linspace(0.05, 0.016, 7), 4, 3.6, rng.random())
        if dead:  # last year's stalk: a few brown rags left on it
            for k in range(5):
                at = stem[2 + k % 4]
                plant.leaf("Nettle3", at, around(rng.uniform(0, math.tau), -0.7), UP, rng.uniform(0.5, 0.8), 2, 0.6)
            continue
        pairs = 7
        turn = rng.uniform(0, math.tau)
        for k in range(pairs):  # opposite pairs, each a quarter turn from the last
            t = 0.22 + 0.76 * k / (pairs - 1)
            f = t * 6
            at = stem[int(min(5, f))].lerp(stem[int(min(5, f)) + 1], f - int(min(5, f)))
            size = (1.5 - 0.85 * t) * rng.uniform(0.85, 1.15)
            for side in (0, math.pi):
                b = turn + k * math.pi / 2 + side + rng.normal(0, 0.18)
                pick = 2 if t < 0.35 else int(rng.integers(0, 2))
                plant.leaf(f"Nettle{pick}", at, around(b, 0.25 + 0.6 * t), UP, size, 2, 1.0 - 0.4 * t)
    return plant


def burdock(atlas, name, seed):
    rng = np.random.default_rng(seed)
    plant = P.Plant(name, atlas, (0, 0, 0.6), 0.5)
    for i in range(13):  # the rosette: outer leaves flat and torn, inner ones up
        a = i * 2.399 + rng.normal(0, 0.15)
        age = i / 12
        cell = "Burdock2" if i in (0, 3) else f"Burdock{int(age < 0.45)}"
        stalk = curve((0.06 * math.cos(a), 0.06 * math.sin(a), 0), around(a, 0.35 + 0.75 * age), 0.55 + 0.5 * age, 2, rng)
        plant.tube("Purple", stalk, [0.055, 0.045, 0.035], 4, 3.6)
        plant.leaf(cell, stalk[-1], around(a, 0.25 + 0.75 * age), UP, rng.uniform(1.9, 2.5) * (1 - 0.25 * age), 5, 1.0 - 0.3 * age, 0.18)
    for i in range(3):  # flowering stems, one of them last year's
        a = rng.uniform(0, math.tau)
        dead = i == 2
        tall = rng.uniform(4.6, 5.8)
        stem = curve((0.15 * math.cos(a), 0.15 * math.sin(a), 0), around(a, 1.38), tall, 8, rng, 0.1, 0.05)
        bark = "Dead" if dead else "Stem"
        plant.tube(bark, stem, np.linspace(0.11, 0.035, 9), 5, 3.6)
        for k in range(9):
            t = 2 + k * 0.72
            at = stem[int(t)].lerp(stem[min(8, int(t) + 1)], t % 1)
            b = a + k * 2.4
            side = curve(at, around(b, 0.75), rng.uniform(0.5, 1.2) * (1.25 - k / 12), 3, rng, 0.3)
            plant.tube(bark, side, [0.035, 0.028, 0.022, 0.016], 3, 3.6)
            for _ in range(3):
                spot = side[-1] + Vector(rng.normal(0, 0.09, 3))
                plant.burr("Burr", spot, rng.uniform(0.09, 0.14), rng.uniform(0, 3))
            if not dead:
                plant.leaf(f"Burdock{k % 2}", side[0], around(b, 0.1), UP, rng.uniform(0.6, 1.1) * (1.3 - k / 10), 3, 0.8, 0.2)
    return plant


def oat_grass(atlas, name, seed, tufts=4):
    rng = np.random.default_rng(seed)
    plant = P.Plant(name, atlas, (0, 0, 0.4), 0.55)
    for tuft in range(tufts):
        a, r = rng.uniform(0, math.tau), 0.0 if tuft == 0 else rng.uniform(0.6, 1.2)
        middle = Vector((r * math.cos(a), r * math.sin(a), -0.1))
        dry = tuft == tufts - 1
        for i in range(24):
            b, out = rng.uniform(0, math.tau), rng.uniform(0.02, 0.2)
            cell = f"Blades{(2 + i % 2) if dry or i % 5 == 0 else i % 2}"
            at = middle + around(b, 0) * out
            plant.leaf(cell, at, around(b, rng.uniform(1.05, 1.5)), around(b, 0) * -1, rng.uniform(1.6, 3.4), 4, rng.uniform(0.5, 1.5), 0.0, 0.8)
        for i in range(5):
            b = rng.uniform(0, math.tau)
            stem = curve(middle + around(b, 0) * 0.08, around(b, 1.42), rng.uniform(3.0, 4.6), 5, rng, 0, 0.03)
            plant.tube("Dead", stem, np.linspace(0.022, 0.009, 6), 3, 3.6)
            way = stem[-1] - stem[-2]
            for spin in (0.0, 1.57):
                face = around(b + spin, 0)
                plant.leaf(f"Oat{i % 3}", stem[-1] - way.normalized() * 0.1, way, face, rng.uniform(1.0, 1.5), 3, 0.7, 0.0)
    return plant


# --- Trees ---------------------------------------------------------------------------------------


def birch_bark(h, w, seed):
    """Peeling white with dark dashes across it, and black diamonds where branches broke off."""
    rng = np.random.default_rng(seed)
    noise = rng.normal(size=(h, w))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    spectrum = np.fft.fft2(noise)

    def grain(across, up):
        out = np.real(np.fft.ifft2(spectrum * np.exp(-((fx * across) ** 2) - (fy * up) ** 2)))
        return out / out.std()

    dash = S.smoothstep(1.35, 1.9, grain(95, 9))
    peel = grain(170, 26)
    mottle = grain(120, 120)
    rough = grain(28, 28)
    y, x = np.mgrid[0:h, 0:w]
    scar = np.zeros((h, w))
    for _ in range(15):
        cy, cx = rng.integers(0, h), rng.integers(0, w)
        size = rng.uniform(16, 58)
        dy = np.abs((y - cy + h / 2) % h - h / 2) / (size * 0.62)
        dx = np.abs((x - cx + w / 2) % w - w / 2) / (size * 1.25)
        scar = np.maximum(scar, S.smoothstep(1.0, 0.55, dx + dy + mottle * 0.16 + rough * 0.13))
    tone = S.rgb("#BDB8AB") * (1 + 0.10 * mottle + 0.07 * peel)[..., None]
    stain = S.smoothstep(0.4, 1.8, grain(60, 210))[..., None] * 0.45
    tone = tone * (1 - stain) + S.rgb("#8B8474") * stain
    dark = np.clip(dash * 0.8 + scar, 0, 1)[..., None]
    tone = tone * (1 - dark) + S.rgb("#2E2A26") * dark
    return S.to_srgb(np.clip(tone, 0, 1)), peel * 0.004 - dash * 0.008 + scar * 0.03 + mottle * 0.006 * scar, 0.72 + 0.2 * dark[..., 0]


def trees_atlas():
    atlas = P.Atlas("Trees")
    leafy = atlas.paint
    rng = np.random.default_rng(8)
    birch = lambda t: 0.40 * math.sin(math.pi * min(1, t * 1.0) ** 0.5) ** 0.95 * (1 - 0.35 * t)  # noqa: E731
    leaves = [
        P.dense_leaf(f"Birch{i}", leafy, birch, tone, "#7F8358", "#8C7440", 10 + i, teeth=11, bite=0.16, veins=6, rows=44, half=11, blight=blight)
        for i, (tone, blight) in enumerate([("#4B5533", 0.2), ("#555D38", 0.3), ("#626440", 0.45), ("#85753F", 0.8), ("#475031", 0.15)])
    ]

    def spray(cell, scale, count, length, width, strands):
        """A leafy branchlet: thin strands of different lengths fan out from the stalk and curve down
        the cell, with leaves on both sides at uneven gaps. No two strands match, so it can't read as
        a fern."""
        paths = []
        for k in range(strands):
            lean = (k / max(1, strands - 1) * 2 - 1) if strands > 1 else 0
            reach = length * (0.96 - 0.42 * abs(lean) ** 1.4) * rng.uniform(0.82, 1.0)
            out, sway, start = lean * width * 0.38, rng.uniform(-0.09, 0.09) * width, rng.uniform(0, 0.24) * abs(lean)
            paths.append((reach, lambda q, r=reach, o=out, w=sway, b=start: Vector(
                (o * (1 - max(0.0, 1 - q) ** 1.7) + w * math.sin(q * 5), 0.02 + b * r * min(1, q * 3) * 0.3 + q * r * 0.95, 0.02 * scale * q))))
        whole = sum(reach for reach, _ in paths)
        for k, (reach, path) in enumerate(paths):
            atlas.lay(cell, P.dense_stalk(f"{cell}_s{k}", leafy, [path(q) for q in np.linspace(0, 0.97, 14)],
                                          np.linspace(0.022 if k else 0.03, 0.006, 14) * scale, "#5B4636", k, 6))
            here = round(count * reach / whole)
            for n in range(here):
                q = 0.12 + 0.88 * (n + rng.uniform(0, 0.9)) / here
                at, ahead = path(min(q, 1)), path(min(q, 1) + 0.03) - path(min(q, 1) - 0.03)
                side = 1 if rng.random() < 0.5 else -1
                turn = math.atan2(ahead.y, ahead.x) - math.pi / 2 - side * rng.uniform(0.25, 1.35)
                size = scale * rng.uniform(0.17, 0.27) * (1 - 0.3 * q)
                tip = at + Vector((-math.sin(turn), math.cos(turn), 0)) * size
                if abs(tip.x) > width * 0.5 or not 0 < tip.y < length + 0.02:
                    continue
                mesh = leaves[rng.choice(5, p=[0.3, 0.27, 0.17, 0.05, 0.21])]
                atlas.lay(cell, mesh, (at.x, at.y, rng.uniform(0.01, 0.16) * scale), turn, size, rng.normal(0, 0.35, 2))

    # sprays near life size for saplings, and half size for the big tree's hanging branchlets
    for i in range(2):
        atlas.cell(f"Twig{i}", 0.05 + i * 1.35, 5.75, 1.3, 2.2)
        spray(f"Twig{i}", 1.0, 84, 2.16, 1.28, 4)
        atlas.cell(f"Bough{i}", 0.05 + i * 1.95, 3.0, 1.9, 2.65)
        spray(f"Bough{i}", 0.62, 520, 2.62, 1.88, 8)
    # pine: shoots packed with paired needles
    for i in range(2):
        cell = f"Pine{i}"
        atlas.cell(cell, 2.8 + i * 1.05, 5.75, 1.0, 2.2)
        atlas.lay(cell, P.dense_stalk(f"{cell}_s", leafy, [(0.02 * math.sin(t * 4), 0.02 + t * 1.75, 0) for t in np.linspace(0, 1, 10)], np.linspace(0.045, 0.03, 10), "#6E5A44", 3))
        needles = [
            P.dense_stalk(f"{cell}_n{k}", leafy, [(0, 0, 0), (0.02, 0.5, 0.03), (0.05, 1, 0)], [0.017, 0.016, 0.006], tone, k, 5, rough=0.55)
            for k, tone in enumerate(["#3F4B34", "#4A5539", "#37432F", "#5A5E3F", "#7A6040"])
        ]
        for k in range(620):
            t = 0.06 + 0.94 * k / 620
            side = 1 if k % 2 else -1
            turn = side * rng.uniform(0.15, 1.05) * (1 - 0.45 * t)
            pick = needles[rng.choice(5, p=[0.32, 0.3, 0.25, 0.1, 0.03])]
            atlas.lay(cell, pick, (0.02 * math.sin(t * 4) + side * 0.02, 0.02 + t * 1.75, rng.uniform(0, 0.09)), -turn, rng.uniform(0.34, 0.46), (rng.normal(0, 0.2), 0))
    # bark: birch up the whole sheet, the old furrowed foot, and twig skin
    px = atlas.size / atlas.span
    atlas.cell("BirchBark", 4.95, 0.0, 1.5, 8.0)
    atlas.panel("BirchBark", *birch_bark(atlas.size, round(6.45 * px) - round(4.95 * px), 31))
    atlas.cell("OldBark", 6.5, 4.0, 1.45, 4.0)
    rows, cols = 1024, round(7.95 * px) - round(6.5 * px)
    tone, disp, rough = S.scan("bark_willow", "diff"), S.scan("bark_willow", "disp"), S.scan("bark_willow", "rough")
    fade = S.smoothstep(0, 48, np.arange(cols))[None, :]  # laps its own edge, so the strip closes
    lap = lambda a: a[:rows, :cols] * (fade if a.ndim == 2 else fade[..., None]) + a[:rows, cols : cols + cols] * (1 - (fade if a.ndim == 2 else fade[..., None]))  # noqa: E731
    wide = lambda a: np.concatenate([a, a], axis=1)  # noqa: E731
    # the furrowed foot breaks up into white bark over the top of its strip, in tongues
    white, relief, gloss = birch_bark(rows, cols, 32)
    edge = lap(wide(S.clouds(1024, 7, 5)))
    up = 1 - np.arange(rows)[:, None] / rows
    turned = S.smoothstep(-0.05, 0.05, up - 0.62 + 0.12 * np.cos(math.tau * 3 * np.arange(cols) / cols)[None, :] + 0.09 * edge)
    mix = lambda a, b: a * (1 - (turned if a.ndim == 2 else turned[..., None])) + b * (turned if a.ndim == 2 else turned[..., None])  # noqa: E731
    atlas.panel("OldBark", mix(S.grade(lap(wide(tone)), "#5E574C", 0.6), white), mix(lap(wide(disp)) * 0.10, relief + 0.05), mix(lap(wide(rough)), gloss))
    atlas.cell("TwigSkin", 6.5, 0.0, 0.3, 3.9)
    atlas.panel("TwigSkin", *fibres((round(3.9 * px), round(6.8 * px) - round(6.5 * px)), 3, "#5D4A3A", 14, 0.85, 0.35))
    atlas.cell("PineSkin", 6.85, 0.0, 0.5, 3.9)
    atlas.panel("PineSkin", *fibres((round(3.9 * px), round(7.35 * px) - round(6.85 * px)), 4, "#7A6048", 9, 0.92, 0.6))
    atlas.bake()
    return atlas


def birch_sapling(atlas, name, seed, tall=7.6):
    rng = np.random.default_rng(seed)
    plant = P.Plant(name, atlas, (0, 0, tall * 0.5), 0.5)
    trunk = curve((0, 0, -0.2), Vector((rng.normal(0, 0.05), rng.normal(0, 0.05), 1)), tall * 0.88, 9, rng, 0.05, 0.04)
    plant.tube("TwigSkin", trunk, np.linspace(0.11, 0.025, 10) * tall / 7.6, 6, 3.9)
    for k in range(22):
        t = 1.5 + 7.3 * (k / 21) ** 0.9
        at = trunk[int(t)].lerp(trunk[min(9, int(t) + 1)], t % 1)
        a = k * 2.399 + rng.normal(0, 0.3)
        long = tall * (0.30 - 0.023 * t) * rng.uniform(0.65, 1.2)
        arm = curve(at, around(a, rng.uniform(0.75, 1.1)), long, 3, rng, -0.35, 0.08)
        plant.tube("TwigSkin", arm, np.linspace(0.04, 0.014, 4), 3, 3.9)
        for q in range(1, 4):
            for side in (-1, 1) if q < 3 else (-0.3, 0.4):
                way = (arm[q] - arm[q - 1]).normalized()
                b = math.atan2(way.y, way.x) + side * rng.uniform(0.5, 1.2)
                # each spray rolls its own way, so some always face the eye
                face = (UP + around(b + math.pi / 2, 0) * rng.uniform(-1.3, 1.3)).normalized()
                plant.leaf(f"Twig{int(rng.integers(2))}", arm[q], around(b, rng.uniform(-0.3, 0.6)), face, rng.uniform(1.2, 1.9), 3, rng.uniform(0.3, 0.9), 0.2, outward=True)
    for k in range(4):
        plant.leaf(f"Twig{k % 2}", trunk[-1 - k // 2], around(k * 1.7, 1.1), around(k * 1.7, 0), rng.uniform(1.1, 1.5), 3, 0.5, 0.2, outward=True)
    return plant


def pine_sapling(atlas, name, seed, tall=5.4):
    """One whorl of branches a year, and one long leading shoot."""
    rng = np.random.default_rng(seed)
    plant = P.Plant(name, atlas, (0, 0, tall * 0.35), 0.55)
    trunk = curve((0, 0, -0.2), (0.02, 0.03, 1), tall * 0.86, 10, rng, 0.02, 0.015)
    plant.tube("PineSkin", trunk, np.linspace(0.16, 0.05, 11), 6, 3.9)
    for year, spot in enumerate((1.6, 3.6, 5.6, 7.6, 9.4)):
        at = trunk[int(spot)].lerp(trunk[int(spot) + 1], spot % 1)
        count, turn = int(rng.integers(5, 7)), rng.uniform(0, math.tau)
        for k in range(count):
            a = turn + math.tau * k / count + rng.normal(0, 0.12)
            long = (1.95 - 0.36 * year) * rng.uniform(0.8, 1.15)
            arm = curve(at, around(a, 0.35 + 0.12 * year), long, 4, rng, 0.45, 0.03)
            plant.tube("PineSkin", arm, np.linspace(0.055, 0.03, 5), 4, 3.9)
            for q in range(1, 5):
                way = (arm[q] - arm[q - 1]).normalized()
                b, lift = math.atan2(way.y, way.x), math.asin(max(-1, min(1, way.z)))
                sides = (0.0,) if q == 4 else (-0.85, 0.85)
                for side in sides:
                    way2 = around(b + side, lift + 0.25)
                    for face in (UP, around(b + math.pi / 2, 0.2)):
                        plant.leaf(f"Pine{int(rng.integers(2))}", arm[q] - way2 * 0.12, way2, face, rng.uniform(0.95, 1.3), 2, -0.3, 0.3)
    for k in range(4):
        plant.leaf(f"Pine{k % 2}", trunk[-2], UP, around(k * math.pi / 4, 0), 1.35, 2, 0, 0.3)
    return plant


def birch_tree(atlas, name, seed, tall=62.0, far=False):
    """Pre-disaster silver birch, full size: a white stem over a furrowed foot, rising limbs that
    arch over, side limbs, and the hanging branchlets that make it a birch. `far` is the same tree
    for past 250 studs: the same limbs with fewer, larger sprays."""
    rng = np.random.default_rng(seed)
    plant = P.Plant(name, atlas, (0, 0, tall * 0.55), 0.6)
    trunk = curve((0, 0, -1.2), (0.03, -0.02, 1), tall * 0.95, 16, rng, 0.03, 0.028)
    radius = lambda i: 0.84 * (1 - i / 17) ** 0.85 + 0.05  # noqa: E731
    foot = [trunk[0], trunk[0].lerp(trunk[1], 0.3), trunk[0].lerp(trunk[1], 0.6), trunk[1], trunk[2]]
    flare = [lambda a, z, k=k: radius(0) * k * (1 + 0.16 * (k - 0.9) * math.cos(a * 5 + 1)) for k in (1.75, 1.35, 1.12)]
    plant.tube("OldBark", foot, [*flare, radius(1), radius(2)], 6 if far else 12, 7.4)
    plant.tube("BirchBark", trunk[2:], [radius(i) for i in range(2, 17)], 5 if far else 10, 22.0)

    def hang(at, b, dice, scale=1.0):
        """Two or three sprays from one spot: one arching out, the rest weeping."""
        plan = [(dice.uniform(-0.2, 0.5), dice.uniform(0.9, 1.6)), (dice.uniform(-0.75, -0.2), 0.7), (dice.uniform(-1.2, -0.6), 0.3)]
        for n, (lift, bend) in enumerate(plan[: 1 + n_sprays]):
            c = b + dice.uniform(-0.9, 0.9) + (n == 2) * 2.4
            size, pick = dice.uniform(4.6, 7.4) * scale, int(dice.integers(2))
            face = UP if n == 0 else around(c + dice.uniform(-0.7, 0.7), 0.15)
            plant.leaf(f"Bough{pick}", at, around(c, lift), face, size, 2 if far or n else 3, bend, 0.18, outward=True)

    n_sprays = 1 if far else 2
    limbs = 44
    for k in range(limbs):
        share = k / (limbs - 1)
        t = 3.6 + 12.0 * share**0.95
        at = trunk[int(t)].lerp(trunk[min(16, int(t) + 1)], t % 1)
        a = k * 2.399 + rng.normal(0, 0.25)
        crown = math.sin(math.pi * min(1, 0.24 + share * 0.76)) ** 0.75  # widest a third of the way up
        long = 13.0 * crown * rng.uniform(0.7, 1.15) + 2.0
        arm = curve(at, around(a, rng.uniform(0.75, 1.0) + 0.25 * share), long, 5, rng, -0.8 * (1 - share * 0.6), 0.07)
        thick = 0.26 * radius(t) + 0.04
        dice = np.random.default_rng(seed * 100 + k)
        if not far or share < 0.5:
            plant.tube("BirchBark" if thick > 0.17 else "TwigSkin", arm, np.linspace(thick, 0.04, 6), 3 if far else 4, 22.0 if thick > 0.17 else 8.0)
        for q in (2, 3, 4):
            way = (arm[q] - arm[q - 1]).normalized()
            side = 1 if (q + k) % 2 else -1
            b = math.atan2(way.y, way.x) + side * dice.uniform(0.6, 1.1)
            fork = curve(arm[q], around(b, 0.35), long * dice.uniform(0.22, 0.4), 2, dice, -0.6, 0.05)
            if not far:
                plant.tube("TwigSkin", fork, [thick * 0.4, thick * 0.28, 0.02], 3, 8.0)
            hang(fork[-1], b, dice, 1.35 if far else 1.0)
            if not far:
                hang(fork[1] if q % 2 else arm[q], b - side * 1.2, dice)
        hang(arm[-1], a, dice, 1.4 if far else 1.0)
    for k in range(4):
        plant.leaf(f"Bough{k % 2}", trunk[-1] - Vector((0, 0, 1.2)), around(k * 1.57, 1.05), around(k * 1.57, 0), 4.4, 3, 0.9, 0.15, outward=True)
    return plant


# --- Out -----------------------------------------------------------------------------------------


def export(name, objects):
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        obj.select_set(obj in objects)
    os.makedirs(P.OUT, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(P.OUT, f"{name}.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
        global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", path_mode="STRIP",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S.ROOT, "assets", "blender", f"Zone_{name}.blend"), compress=True)


def main(group):
    if group == "weeds":
        atlas, name = weeds_atlas(), "Weeds"
    else:
        atlas, name = trees_atlas(), "Trees"
    for obj in list(bpy.data.objects):  # the dense sheet: rebuilt by this script, not worth saving
        bpy.data.objects.remove(obj)
    bpy.data.orphans_purge(do_recursive=True)
    material = P.worn(name)
    if group == "weeds":
        plants = [nettle(atlas, "Weed_Nettle_01", 1), burdock(atlas, "Weed_Burdock_01", 2), oat_grass(atlas, "Weed_OatGrass_01", 3)]
    else:
        plants = [birch_sapling(atlas, "Sapling_Birch_01", 5), pine_sapling(atlas, "Sapling_Pine_01", 6),
                  birch_tree(atlas, "Tree_Birch_01", 7), birch_tree(atlas, "Tree_Birch_01_Far", 7, far=True)]
    objects = [plant.finish(material) for plant in plants]
    for (cell, segments) in sorted(atlas.strips):
        print(f"[tight] {cell}/{segments}: {atlas.coverage(cell, segments) * 100:.0f}% of the drawn strip is leaf")
    export(name, objects)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
