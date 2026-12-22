"""Bakes the outdoor zones' twelve ground materials, each with a wet twin (O0, the zone kit).

    blender -b --factory-startup --python assets/blender/scripts/build_ground_palette.py -- [name ...]

Each is one 12-stud tile at 1024 px. Everything with a shape is modelled: the bed is a sculpted height
surface (clods, dried plates, cracks, packed aggregate, slab joints) and the stones, brick ends, slag,
leaves, needles, twigs and shells on it are real meshes, all baked down together. A CC0 scan only
tints the bed; its own relief isn't used. Both twins share the colour map; the wet one is
darkened by its slot's tint (Config/TerrainPalette) and has its own roughness and, where water stands,
its own normal map. Out: assets/export/Zone_Kit/ground/.
"""

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
import sheet_lib as S
from mathutils import Euler

TILE = 12.0
SIZE = 1024
PX = TILE / SIZE
OUT = os.path.join(S.ROOT, "assets", "export", "Zone_Kit", "ground")


class Bed:
    """The ground under the scattered things: `shape` is its height in studs, wrapping. The scan gives
    colour only, softened so its own stones and cracks don't argue with the modelled ones."""

    def __init__(self, name, shape, tone=1.0, grain=0.35, rough_shift=0.0, smear=7):
        scan = S.scan(name, "diff")
        soft = S.blur(scan, smear)
        tone = np.asarray(tone, float)
        self.color = np.clip((soft + (scan - S.blur(scan, 7)) * grain) * (tone[..., None] if tone.ndim == 2 else tone), 0, 1)
        self.height = shape - np.median(shape)
        self.rough = np.clip(S.blur(S.scan(name, "rough"), 2) + rough_shift, 0.05, 1)

    def at(self, x, y):
        col = int(x / PX) % SIZE
        row = int((TILE - y) / PX) % SIZE
        return self.height[row, col]


# --- Sculpting the bed ----------------------------------------------------------------------------


def cells(across, seed, bend=0.0, jitter=0.9):
    """Wrapping cells, `across` to the tile: distance to the nearest heart and to the nearest border,
    in studs, and one random number per cell. `bend` studs of drift keeps the borders from being straight."""
    rng = np.random.default_rng(seed)
    at = rng.uniform(0.5 - jitter / 2, 0.5 + jitter / 2, (across, across, 2))
    value = rng.random((across, across))
    axis = (np.arange(SIZE) + 0.5) / SIZE * across
    x, y = np.meshgrid(axis, axis)
    if bend:
        for waves, part in ((max(2, across // 2), 1.0), (across * 3, 0.45)):
            x = x + S.clouds(SIZE, waves, seed + waves, 5) * bend * part * across / TILE
            y = y + S.clouds(SIZE, waves, seed + waves + 1, 5) * bend * part * across / TILE
    cx, cy = np.floor(x).astype(int), np.floor(y).astype(int)
    near, second, who = np.full(x.shape, 9e9), np.full(x.shape, 9e9), np.zeros(x.shape)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if abs(dx) + abs(dy) == 4:
                continue
            row, col = (cy + dy) % across, (cx + dx) % across
            d = np.hypot(cx + dx + at[row, col, 0] - x, cy + dy + at[row, col, 1] - y)
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            who = np.where(closer, value[row, col], who)
            near = np.where(closer, d, near)
    studs = TILE / across
    return near * studs, (second - near) / 2 * studs, who


def lumps(across, seed, tall, share=1.0):
    """Clods or packed stones: a dome in each cell, no two the same height."""
    near, edge, who = cells(across, seed, 0.02)
    size = TILE / across
    dome = np.sqrt(np.clip(1 - (near / (size * (0.42 + 0.35 * who))) ** 2, 0, 1)) * S.smoothstep(0, size * 0.16, edge)
    return dome * tall * (0.35 + 0.65 * who) * (np.modf(who * 7.3)[0] < share), who


def soil(seed, clod=0.07, relief=0.06):
    """Broken earth: broad rise and fall, clods on it, crumbs between them."""
    big, _ = lumps(26, seed, clod, 0.55)
    mid, _ = lumps(64, seed + 5, clod * 0.45, 0.75)
    small, _ = lumps(150, seed + 9, clod * 0.20)
    rough = S.clouds(SIZE, 12, seed + 3, 6) * 0.012
    return S.clouds(SIZE, 2, seed) * relief + S.blur(np.maximum(big, mid), 0.8) + small * 0.7 + rough


def cracks(across, seed, width, bend=0.3):
    """1 inside a wandering crack network, 0 outside; the width comes and goes."""
    _, edge, _ = cells(across, seed, bend)
    wide = width * np.clip(0.75 + 0.6 * S.clouds(SIZE, 5, seed + 4), 0.15, 2)
    return 1 - S.smoothstep(wide * 0.45, wide, edge)


def scatter(bed, meshes, count, size, colors, rng, sink=0.25, lay=None, keep=None, stretch=0.0):
    """Drops `count` copies on the bed, wrapped over the tile's edges. `size` = (low, high) studs,
    `lay` = the largest tilt from lying flat (None = any way up), `keep(x, y)` = 0..1 chance."""
    placed = 0
    for _ in range(count):
        x, y = rng.uniform(0, TILE, 2)
        if keep is not None and rng.random() > keep(x, y):
            continue
        s = float(np.exp(rng.uniform(np.log(size[0]), np.log(size[1]))))
        if lay is None:
            turn = Euler(rng.uniform(0, math.tau, 3))
        else:
            turn = Euler((rng.normal(0, lay), rng.normal(0, lay), rng.uniform(0, math.tau)))
        scale = (s * (1 + rng.uniform(-stretch, stretch)), s, s)
        color = S.rgb(colors[rng.integers(len(colors))]) * rng.uniform(0.75, 1.3)
        mesh = meshes[rng.integers(len(meshes))]
        z = bed.at(x, y) + s * (0.5 - sink) * rng.uniform(0.6, 1.3)
        reach = 1.6 * max(scale) * mesh["reach"]
        for dx in (-TILE, 0, TILE):
            for dy in (-TILE, 0, TILE):
                if -reach < x + dx < TILE + reach and -reach < y + dy < TILE + reach:
                    S.place(mesh, (x + dx, y + dy, z), turn, scale, color)
        placed += 1
    return placed


def reach_of(mesh):
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    mesh["reach"] = float(np.linalg.norm(co.reshape(-1, 3), axis=1).max())
    return mesh


# --- Sculpted litter --------------------------------------------------------------------------


def stones(material, n=9, seed=10, **shape):
    return [reach_of(S.lump(f"Stone{i}", seed + i, material, **shape)) for i in range(n)]


def brick_bits(material, n=8):
    """Broken ends of brick: two or three true faces left, the rest snapped."""
    out = []
    for i in range(n):
        rng = np.random.default_rng(300 + i)
        mesh = S.lump(f"Brick{i}", 300 + i, material, facets=4, clip=0.8, rough=0.12, squash=(1, 1, 1), detail=5, freq=3)
        co = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        half = np.array([rng.uniform(0.5, 0.95), 0.5, 0.3])
        co = np.clip(co * 1.15, -half + 0.02 * co, half + 0.02 * co)
        mesh.vertices.foreach_set("co", co.astype(np.float32).ravel())
        out.append(reach_of(mesh))
    return out


def blade(name, seed, material, width, curl, segments=9):
    """A dry grass blade or stalk one stud long, folded along its rib."""
    rng = np.random.default_rng(seed)
    bend, wave = rng.uniform(-curl, curl), rng.uniform(-0.05, 0.05)
    verts, faces = [], []
    for i in range(segments + 1):
        t = i / segments
        y = t - 0.5
        x = bend * (t - 0.5) ** 2 * 2 + wave * math.sin(t * 9)
        w = width * min(1, 5 * t + 0.3) * (1 - t**3 * 0.85)
        lift = 0.05 * math.sin(math.pi * t) * rng.uniform(0.4, 1)
        verts += [(x - w, y, lift + w * 0.4), (x, y, lift), (x + w, y, lift + w * 0.4)]
        if i:
            a = 3 * i
            faces += [(a - 3, a - 2, a + 1, a), (a - 2, a - 1, a + 2, a + 1)]
    return reach_of(S.mesh_from(name, verts, faces, material))


def blades(material, n=10, width=0.012, curl=0.35, seed=500):
    return [blade(f"Blade{i}", seed + i, material, width * (0.7 + 0.06 * i), curl) for i in range(n)]


def leaf_litter(material, n=9):
    """Fallen birch and poplar leaves: a toothed outline, a rib, curled as they dried."""
    out = []
    for i in range(n):
        rng = np.random.default_rng(700 + i)
        broad, curl, roll = rng.uniform(0.34, 0.5), rng.uniform(0.1, 0.5), rng.uniform(-0.4, 0.4)
        rows, half = 22, 7
        verts, faces = [], []
        for r in range(rows + 1):
            t = r / rows
            w = broad * math.sin(math.pi * t**0.72) ** 0.85 * (1 + 0.07 * math.sin(t * 60)) + 0.004
            for c in range(-half, half + 1):
                u = c / half
                x, y = u * w, t - 0.5
                vein = 0.012 * abs(math.sin((t * 1.0 - abs(u) * 0.35) * 26)) * (1 - abs(u))
                z = curl * x * x * 1.6 + roll * (t - 0.5) ** 2 * 0.6 + vein - 0.012 * (abs(u) < 0.08)
                verts.append((x, y, z + 0.02 * math.sin(7 * x + 5 * y + i)))
        wide = 2 * half + 1
        for r in range(rows):
            for c in range(2 * half):
                a = r * wide + c
                faces.append((a, a + 1, a + wide + 1, a + wide))
        out.append(reach_of(S.mesh_from(f"Leaf{i}", verts, faces, material)))
    return out


def twigs(material, n=5):
    out = []
    for i in range(n):
        rng = np.random.default_rng(900 + i)
        verts, faces, sides, rings = [], [], 6, 10
        at = np.zeros(3)
        way = np.array([0, 1.0, 0])
        at[1] = -0.5
        for r in range(rings + 1):
            radius = 0.022 * (1 - 0.6 * r / rings) * (1 + 0.3 * (rng.random() < 0.25))
            for s in range(sides):
                a = math.tau * s / sides
                verts.append(tuple(at + np.array([math.cos(a), 0, math.sin(a)]) * radius))
            way += rng.normal(0, 0.09, 3) * (1, 1, 0.3)
            at = at + way / np.linalg.norm(way) / rings
            if r:
                for s in range(sides):
                    a, b = (r - 1) * sides + s, (r - 1) * sides + (s + 1) % sides
                    faces.append((a, b, b + sides, a + sides))
        out.append(reach_of(S.mesh_from(f"Twig{i}", verts, faces, material)))
    return out


def shells(material, n=4):
    """River mussel halves, for the drained reservoir's silt."""
    out = []
    for i in range(n):
        verts, faces, rows, cols = [], [], 12, 18
        for r in range(rows + 1):
            t = r / rows
            for c in range(cols):
                a = math.tau * c / cols
                x, y = t * math.cos(a) * 0.5, t * math.sin(a) * 0.29 * (1 + 0.25 * math.cos(a + i))
                verts.append((x, y, 0.16 * (1 - t**2) + 0.008 * math.sin(t * 34)))
        for r in range(rows):
            for c in range(cols):
                a, b = r * cols + c, r * cols + (c + 1) % cols
                faces.append((a, b, b + cols, a + cols))
        out.append(reach_of(S.mesh_from(f"Shell{i}", verts, faces, material)))
    return out


# --- The twelve -----------------------------------------------------------------------------


def patches(seed, waves=3):
    field = S.clouds(SIZE, waves, seed)

    def chance(x, y):
        return float(np.clip(0.5 + field[int((TILE - y) / PX) % SIZE, int(x / PX) % SIZE], 0.05, 1))

    return chance


def ruderal(rng):
    bed = Bed("grass_ground", soil(11, 0.06, 0.05))
    straw = S.object_paint("Straw", 0.9)
    scatter(bed, blades(straw, width=0.016, curl=0.1), 5200, (0.45, 1.2), ["#8A8A5C", "#75794A", "#9A946A", "#6B6F42", "#A79C78"], rng, 0.42, 0.22)
    scatter(bed, leaf_litter(straw, 5), 260, (0.16, 0.34), ["#6F7848", "#7F8354", "#8C7C58"], rng, 0.35, 0.3, patches(12))
    return bed, dict(target="#C6C4BC", sat=0.8, limit=0.2, puddle=0.10)


def dry_meadow(rng):
    bed = Bed("withered_grass", soil(21, 0.05, 0.05))
    straw = S.object_paint("Straw", 0.92)
    scatter(bed, blades(straw, width=0.014, curl=0.14), 6500, (0.5, 1.5), ["#B8A67E", "#A08C64", "#C9BA94", "#8E7B58", "#7C6C50"], rng, 0.42, 0.2)
    scatter(bed, twigs(straw), 70, (0.5, 1.3), ["#6B5A44", "#7E6C52"], rng, 0.42, 0.08)
    return bed, dict(target="#C9C5BA", sat=0.8, limit=0.2, puddle=0.08)


def trampled(rng):
    # feet have pressed the clods flat and left them as a skin over the hollows
    worn = soil(31, 0.075, 0.07)
    level = S.blur(worn, 10) + 0.022
    pressed = np.minimum(worn, level + (worn - level) * 0.12)
    bed = Bed("dirt", pressed - cracks(9, 34, 0.02) * 0.03 * S.smoothstep(0, 0.4, S.clouds(SIZE, 3, 35)))
    stone, straw = S.object_paint("Stone", 0.85), S.object_paint("Straw", 0.92)
    scatter(bed, stones(stone), 520, (0.025, 0.12), ["#7A746A", "#6A6258", "#8A8378", "#5E564C"], rng, 0.55, None, patches(32))
    scatter(bed, blades(straw), 420, (0.3, 0.8), ["#8E7F60", "#A08F6C", "#6E6248"], rng, 0.46, 0.1, patches(33))
    return bed, dict(grit=0.42, target="#6B5C4B", sat=0.75, puddle=0.22, contrast=1.5)


def wet_mud(rng):
    # churned: soft folds pushed up, slumped smooth, with water lying between them
    fold = 1 - np.abs(S.clouds(SIZE, 5, 41, 3)) * 1.5
    churn = np.clip(fold, 0, 1) ** 1.5 * 0.16 + S.blur(lumps(18, 42, 0.12, 0.5)[0], 5) + S.blur(lumps(48, 43, 0.05, 0.6)[0], 2.2)
    bed = Bed("brown_mud_02", churn + S.clouds(SIZE, 2, 44) * 0.10 + S.clouds(SIZE, 30, 45, 3) * 0.004, 1.0, 0.2, -0.25)
    stone, straw = S.object_paint("Stone", 0.5), S.object_paint("Straw", 0.6)
    scatter(bed, stones(stone, 6), 130, (0.03, 0.14), ["#5A5248", "#4A433A", "#6A6156"], rng, 0.7, None)
    scatter(bed, leaf_litter(straw, 6), 90, (0.2, 0.42), ["#4E3F2E", "#5F4C36", "#463A2C"], rng, 0.45, 0.12)
    return bed, dict(grit=0.3, target="#605346", sat=0.8, puddle=0.34, dry_puddle=0.12)


def silt(rng):
    # dried to plates: each tips a little, curls up at its rim and has started to split again
    near, edge, who = cells(11, 51, 0.24)
    tilt = (np.modf(who * 13.7)[0] - 0.5) * 0.05
    curl = np.exp(-edge / 0.10) * 0.050
    open_ = 1 - S.smoothstep(0.018, 0.055 + 0.03 * who, edge)
    fine = cracks(30, 55, 0.020, 0.08) * S.smoothstep(-0.1, 0.5, S.clouds(SIZE, 3, 56))
    flake = lumps(120, 57, 0.010)[0]
    plate = tilt + curl + S.clouds(SIZE, 14, 58, 5) * 0.007 + flake * 0.6
    shape = plate * (1 - open_) - open_ * 0.17 - fine * 0.045 + S.clouds(SIZE, 2, 59) * 0.05
    bed = Bed("mud_cracked_dry_riverbed_002", shape, (0.90 + 0.20 * who) * (1 - 0.55 * open_ - 0.25 * fine), 0.2)
    pearl, straw = S.object_paint("Shell", 0.55), S.object_paint("Straw", 0.9)
    scatter(bed, shells(pearl), 170, (0.12, 0.34), ["#B9B2A4", "#A49C8C", "#8D8474", "#C4BDB0"], rng, 0.5, 0.35, patches(52))
    scatter(bed, twigs(straw), 40, (0.5, 1.6), ["#6E6354", "#857A68"], rng, 0.42, 0.05)
    return bed, dict(grit=0.3, target="#8F877A", sat=0.55, puddle=0.30)


def ballast(rng):
    bed = Bed("gravel_stones", soil(61, 0.05, 0.05), 0.7)
    stone = S.object_paint("Stone", 0.86, 0.3, 3.0)
    rocks = stones(stone, 14, 60, facets=11, clip=0.68, rough=0.14, squash=(1, 0.85, 0.72))
    colors = ["#77716A", "#676059", "#8A827A", "#6E5F54", "#7F6E61", "#5B5550", "#8B7566"]
    scatter(bed, rocks, 5200, (0.09, 0.17), colors, rng, 0.35, None)  # broken stone, 25-60 mm
    scatter(bed, rocks, 6500, (0.05, 0.09), colors, rng, 0.0, None)  # chips and fines between them
    scatter(bed, rocks, 1700, (0.10, 0.19), colors, rng, -0.35, None)
    return bed, dict(target="#6C645C", sat=0.8, puddle=0.0, rust=("#7A5A44", 0.35))


def cinder(rng):
    bed = Bed("gravel_stones", soil(71, 0.07, 0.09), 0.8)
    slag = S.object_paint("Slag", 0.8, 0.4, 5.0)
    lumps = stones(slag, 10, 70, facets=3, clip=0.8, rough=0.75, squash=(1, 0.9, 0.7), freq=3.4)
    scatter(bed, lumps, 3400, (0.03, 0.12), ["#3A332D", "#2C2724", "#4A3D33", "#54463A", "#35302D"], rng, 0.4, None)
    scatter(bed, lumps, 170, (0.12, 0.26), ["#453A32", "#302B28", "#5A483A"], rng, 0.45, None, patches(72))
    return bed, dict(grit=0.4, target="#4E463E", sat=0.9, puddle=0.0, rust=("#5E4030", 0.3))


def crushed_brick(rng):
    bed = Bed("concrete_debris", soil(81, 0.07, 0.09))
    fired, stone = S.object_paint("Brick", 0.9, 0.25, 7.0), S.object_paint("Stone", 0.9)
    clay = ["#86594A", "#7A4C3F", "#8F6655", "#6B453A", "#93705F", "#7F6A5E"]
    bits = brick_bits(fired)
    scatter(bed, bits, 2600, (0.03, 0.10), clay, rng, 0.4, None)
    scatter(bed, bits, 420, (0.12, 0.34), clay, rng, 0.45, 0.6, patches(82))
    scatter(bed, stones(stone, 6), 500, (0.05, 0.16), ["#A19A8E", "#8C857A", "#B1AA9D"], rng, 0.45, None)
    return bed, dict(grit=0.42, target="#74594C", sat=0.85, puddle=0.10)


def forest_litter(rng):
    bed = Bed("forest_leaves_03", soil(91, 0.08, 0.10), 0.75, 0.2)
    dead = S.object_paint("Dead", 0.88)
    browns = ["#6A533A", "#7C6446", "#57442F", "#8A7352", "#4A3B2B", "#75634A"]
    scatter(bed, leaf_litter(dead), 2600, (0.18, 0.38), browns, rng, 0.35, 0.35)
    scatter(bed, blades(dead, 6, 0.006, 0.2, 560), 5200, (0.18, 0.32), ["#6E4E34", "#7D5C3E", "#543C2A"], rng, 0.2, 0.25)
    scatter(bed, twigs(dead), 130, (0.4, 1.6), ["#5A4C3E", "#6E6050", "#4A3F34"], rng, 0.3, 0.1)
    return bed, dict(target="#6E5E4A", sat=0.85, puddle=0.10)


def dirty_sand(rng):
    # wind ripples that fork and die out, pocked by rain
    y = (np.arange(SIZE) + 0.5)[:, None] / SIZE
    drift = S.clouds(SIZE, 3, 101, 3) * 0.9 + S.clouds(SIZE, 9, 102, 3) * 0.16
    wave = np.sin(math.tau * (15 * y + drift))
    ripple = (0.5 + 0.5 * wave) ** 1.4 * 0.036 * S.smoothstep(-0.5, 0.6, S.clouds(SIZE, 3, 103))
    near, _, who = cells(70, 104)
    pock = np.clip(1 - near / (0.03 + 0.05 * who), 0, 1) ** 0.7 * 0.014
    grains = lumps(230, 105, 0.010)[0]
    bed = Bed("sand_02", ripple - pock + grains + S.clouds(SIZE, 2, 106) * 0.06)
    stone, straw = S.object_paint("Stone", 0.85), S.object_paint("Straw", 0.9)
    scatter(bed, stones(stone), 700, (0.015, 0.07), ["#8A8274", "#6C6558", "#A09786", "#565046"], rng, 0.5, None, patches(102))
    scatter(bed, twigs(straw), 36, (0.3, 1.0), ["#6E6252", "#85775F"], rng, 0.42, 0.05)
    return bed, dict(target="#9C8C72", sat=0.7, puddle=0.18)


def old_asphalt(rng):
    """Stone packed in tar, the tar worn back from it; long cracks, and one patch gone to crocodile skin."""
    stone, who = lumps(120, 111, 0.030)
    fine, grey = lumps(230, 112, 0.014)
    worn = S.smoothstep(-0.5, 0.7, S.clouds(SIZE, 3, 113))
    long = cracks(2, 114, 0.050, 0.55) * S.smoothstep(-0.5, 0.0, S.clouds(SIZE, 2, 115))
    tired = S.smoothstep(0.35, 0.75, S.clouds(SIZE, 2, 116))
    croc = cracks(20, 117, 0.028, 0.16) * tired
    _, _, block = cells(20, 117, 0.16)
    crack = np.maximum(long, croc)
    lip = np.clip(S.blur(crack, 5) * 1.6, 0, 1) * (1 - crack)
    shape = np.maximum(stone * (0.35 + 0.65 * worn), fine) + S.clouds(SIZE, 2, 118) * 0.05 + (block - 0.5) * 0.035 * tired - crack * 0.12 - lip * 0.016
    shown = S.smoothstep(0.006, 0.02, stone * (0.35 + 0.65 * worn))
    tone = 1 + shown * (who - 0.42) * 0.75 + (grey - 0.5) * 0.16 - 0.68 * crack - 0.12 * lip
    bed = Bed("asphalt_02", shape, tone, 0.12, 0.0, 90)
    grit = S.object_paint("Grit", 0.9)
    along = np.clip(S.blur(crack, 4) * 3, 0.06, 1)
    near = lambda x, y: along[int((TILE - y) / PX) % SIZE, int(x / PX) % SIZE]  # noqa: E731
    scatter(bed, stones(grit, 9), 5200, (0.012, 0.055), ["#6E6A62", "#7C776D", "#57534C", "#4A4741"], rng, 0.4, None, near)
    return bed, dict(grit=0.36, target="#66635E", sat=0.7, puddle=0.26)


def concrete_slab(rng):
    """Four 6-stud slabs to the tile: tarred joints, chipped arrises, one corner cracked off."""
    axis = (np.arange(SIZE) + 0.5) * PX
    wander = S.clouds(SIZE, 5, 122) * 0.02
    chips = np.clip(S.clouds(SIZE, 16, 123, 4) - 0.55, 0, 1) * 0.35
    dx = np.abs((axis[None, :] + wander) % 6.0 - 3.0)
    dy = np.abs((axis[:, None] + wander) % 6.0 - 3.0)
    edge = 3.0 - np.maximum(dx, dy) - chips  # studs from the nearest joint
    joint = 1 - S.smoothstep(0.03, 0.07, edge)
    arris = (1 - S.smoothstep(0.06, 0.16, edge)) * 0.03
    slab = (np.floor(axis[None, :] / 6) + 2 * np.floor(axis[:, None] / 6)).astype(int) % 4
    corner = np.abs((axis[None, :] % 6.0) + (axis[:, None] % 6.0) - 2.6 + wander * 6 + S.clouds(SIZE, 8, 124) * 0.12)
    crack = (1 - S.smoothstep(0.012, 0.035, corner)) * (slab == 1)
    # the trowel's skin, gone in patches to the gravel under it; pinholes; hairlines
    gone = S.smoothstep(0.42, 0.55, S.clouds(SIZE, 4, 125, 6) + 0.10 * S.clouds(SIZE, 40, 126, 3))
    gravel, who = lumps(90, 127, 0.045)
    near, _, pin = cells(110, 128)
    hole = np.clip(1 - near / (0.02 + 0.45 * np.clip(pin - 0.93, 1e-6, 1)), 0, 1) * (pin > 0.93)
    hair = cracks(3, 129, 0.016, 0.5) * S.smoothstep(0, 0.3, S.clouds(SIZE, 2, 130))
    skin = S.clouds(SIZE, 7, 131, 5) * 0.006 + np.sin(axis[:, None] * 9 + wander * 60) * 0.002
    shape = np.array([0.0, 0.03, -0.02, 0.015])[slab] - joint * 0.10 - arris - crack * 0.06 - hair * 0.035 - hole * 0.03
    shape = shape + skin * (1 - gone) + gone * (gravel - 0.045)
    bed = Bed("dirty_concrete", shape, 1 + gone * (who - 0.62) * 0.5 - 0.35 * hole - 0.45 * hair, 0.55)
    dark = np.clip(joint * 0.62 + crack * 0.6, 0, 0.7)[..., None]
    shade = np.array([1.0, 0.93, 1.05, 0.97])[slab][..., None]
    bed.color = bed.color * shade * (1 - dark)
    grit = S.object_paint("Grit", 0.9)
    near = lambda x, y: 0.9 if min(x % 6, 6 - x % 6, y % 6, 6 - y % 6) < 0.25 else 0.08  # noqa: E731
    scatter(bed, stones(grit, 6), 1500, (0.012, 0.05), ["#8A8378", "#6A645A", "#5A5448"], rng, 0.4, None, near)
    return bed, dict(target="#8B877E", sat=0.7, puddle=0.22)


GROUND = {
    "RuderalMeadow": ruderal,
    "DryMeadow": dry_meadow,
    "Trampled": trampled,
    "WetMud": wet_mud,
    "SiltBank": silt,
    "Ballast": ballast,
    "Cinder": cinder,
    "CrushedBrick": crushed_brick,
    "ForestLitter": forest_litter,
    "DirtySand": dirty_sand,
    "OldAsphalt": old_asphalt,
    "ConcreteSlab": concrete_slab,
}


def puddles(height, share):
    """Standing water fills the low ground: the lowest `share` of the tile, by a level surface."""
    if share <= 0:
        return np.zeros_like(height)
    broad = S.blur(height, 6)
    level = np.quantile(broad, share)
    return 1 - S.smoothstep(level - 0.012, level + 0.012, broad * 0.75 + height * 0.25)


def build(name):
    start = time.perf_counter()
    S.fresh()
    rng = np.random.default_rng(sum(map(ord, name)))
    bed, look = GROUND[name](rng)
    things = len(bpy.context.scene.objects)
    color, rough, height, alpha = S.render_sheet(TILE, TILE, SIZE)
    on = np.clip((height - bed.height) / 0.012 + 0.5, 0, 1) * alpha
    grain = np.where(on > 0, on, 0)
    top = np.where(alpha > 0.5, np.maximum(height, bed.height), bed.height)

    lit = S.to_linear(bed.color)
    low = 0.38 * S.smoothstep(0.01, 0.07, S.blur(top, 7) - top) + 0.22 * S.smoothstep(0.004, 0.03, S.blur(top, 2.5) - top)
    lit *= (1 - low + 0.16 * S.smoothstep(0.004, 0.03, top - S.blur(top, 2.5)))[..., None]  # damp dirt low, dust on the crowns
    # every grain its own shade: coarse grit over fine, as in any soil
    coarse, fine = (cells(n, 900 + n, 0.02)[2] - 0.5 for n in (110, 240))
    lit *= (1 + look.get("grit", 0.22) * (coarse * 0.8 + fine))[..., None]
    mix = lit * (1 - grain[..., None]) + color * grain[..., None]
    if "rust" in look:  # brake dust and iron stain, in broad patches
        tone, amount = look["rust"]
        stain = S.smoothstep(-0.1, 0.9, S.clouds(SIZE, 2, 7))[..., None] * amount
        mix = mix * (1 - stain) + S.rgb(tone) * mix.mean(axis=2, keepdims=True) / S.rgb(tone).mean() * stain
    mix *= (1 + 0.10 * S.clouds(SIZE, 2, 5))[..., None]  # broad tone, so the tile doesn't read as a grid
    srgb = S.grade(S.to_srgb(mix), look["target"], look["sat"], look.get("contrast", 1.0), look.get("limit", 0.34))

    dx, dy = S.slopes(top, PX)
    dry_rough = bed.rough * (1 - grain) + rough * grain
    if "dry_puddle" in look:  # mud is never quite dry
        pool = puddles(top, look["dry_puddle"])
        dry_rough = dry_rough * (1 - pool) + 0.12 * pool
        dx, dy = dx * (1 - 0.9 * pool), dy * (1 - 0.9 * pool)

    pool = puddles(top, look["puddle"])
    film = 0.34 + 0.3 * (dry_rough - dry_rough.mean())  # wet through: a film over everything
    wet_rough = np.clip(film, 0.18, 0.6) * (1 - pool) + 0.06 * pool

    base = os.path.join(OUT, f"Ground_{name}")
    S.save(srgb, f"{base}_Color.png")
    S.save(S.normal_map(dx, dy), f"{base}_Normal.png")
    S.save(dry_rough, f"{base}_Roughness.png")
    S.save(wet_rough, f"{base}_WetRoughness.png")
    if look["puddle"] > 0:
        S.save(S.normal_map(dx * (0.85 - 0.83 * pool), dy * (0.85 - 0.83 * pool)), f"{base}_WetNormal.png")

    # checks: albedo range and saturation (AD-1), the wrap, and that no 64 px block is a flat colour
    lum = srgb.mean(axis=2) * 255
    blocks = lum.reshape(16, 64, 16, 64).std(axis=(1, 3))
    inside = np.abs(np.diff(lum, axis=1)).mean()
    wrap = np.abs(lum[:, 0] - lum[:, -1]).mean(), np.abs(lum[0] - lum[-1]).mean()
    mean = S.to_srgb(S.to_linear(srgb).reshape(-1, 3).mean(axis=0)) * 255
    print(
        f"[ground] {name}: {things} things, mean #{int(mean[0]):02X}{int(mean[1]):02X}{int(mean[2]):02X}, "
        f"range {srgb.min() * 255:.0f}-{srgb.max() * 255:.0f}, saturation max {S.saturation(srgb).max():.2f}, "
        f"flattest block sd {blocks.min():.1f}, step at the wrap {max(wrap):.1f} against {inside:.1f} inside, "
        f"puddles {pool.mean() * 100:.0f}%, {time.perf_counter() - start:.0f} s",
        flush=True,
    )


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    for ground in names or GROUND:
        build(ground)
