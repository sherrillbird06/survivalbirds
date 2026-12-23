"""Low cover of the zone kit: moss, lichen and dead leaves. They wear the Cover sheet.

Moss and lichen lie on the xy plane with +Z away from the surface, so the same piece goes on a wall, a roof or the
ground. Moss is real relief (its height field is the one its texture was made from), not a flat decal."""

import math
import os

import numpy as np
from mathutils import Vector
from plant_shapes import DOWN, UP, WORK, Plant, around

LIFTS = {}


def lift_of(cell):
    if not LIFTS:
        with np.load(os.path.join(WORK, "Cover_lift.npz")) as data:
            LIFTS.update({k: data[k] for k in data.files})
    return LIFTS[cell]


def growth(atlas, name, seed, cell, wide, step=0.16, proud=1.0, off=0.012):
    """A cell of moss or lichen as a mesh `wide` studs across: a grid cut away where the cell is clear, raised to
    the height it was painted from."""
    plant = Plant(name, atlas, (0, 0, -4), 0.0, backs=False)
    _, _, w, h = atlas.cells[cell]
    scale = wide / w
    cols, rows = max(2, round(w / step)), max(2, round(h / step))
    r0, r1, c0, c1 = atlas.shape(cell)
    solid, lift = atlas.alpha[r0:r1, c0:c1] > 0.5, lift_of(cell)
    ids = {}

    def corner(i, j):
        if (i, j) not in ids:
            u, t = i / cols, j / rows
            y, x = min(lift.shape[0] - 1, int((1 - t) * lift.shape[0])), min(lift.shape[1] - 1, int(u * lift.shape[1]))
            near = lift[max(0, y - 1) : y + 2, max(0, x - 1) : x + 2]
            z = off + float(near.mean()) * proud * scale
            ids[i, j] = plant._add(((u - 0.5) * w * scale, (t - 0.5) * h * scale, z), plant._uv(cell, (u * 2 - 1) * 0.998, min(0.999, max(0.001, t))), (0, 0, 1))
        return ids[i, j]

    for j in range(rows):
        for i in range(cols):
            y0, y1 = int((1 - (j + 1) / rows) * solid.shape[0]), int((1 - j / rows) * solid.shape[0])
            x0, x1 = int(i / cols * solid.shape[1]), int((i + 1) / cols * solid.shape[1])
            if solid[y0:y1, x0:x1].mean() > 0.04:
                a, b, c, d = corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)
                plant.faces += [(a, b, c), (a, c, d)]
    return plant


def litter(atlas, name, seed, wide, deep, count, drift=0.0):
    """Dead leaves, each one curled and lying its own way. `drift` heaps them against y = 0, as wind leaves them
    along a kerb or a wall."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, -3), 0.35)
    common = [0, 1, 2, 3, 4, 7, 9, 10, 11]
    for _ in range(count):
        if drift:
            y = -abs(rng.normal(0, deep * 0.42))
            heap = drift * max(0.0, 1 + y / deep) ** 2
            x = rng.uniform(-0.5, 0.5) * wide * (1 - 0.25 * abs(y) / deep)
        else:
            a, r = rng.uniform(0, math.tau), math.sqrt(rng.random()) * rng.uniform(0.5, 1)
            x, y, heap = math.cos(a) * r * wide / 2, math.sin(a) * r * deep / 2, 0.05
        cell = rng.choice((5, 6, 8)) if rng.random() < 0.2 else rng.choice(common)
        b, size = rng.uniform(0, math.tau), rng.uniform(0.30, 0.52)
        tip = rng.normal(0, 0.28) + 0.12
        plant.leaf(f"Leaf{cell}", (x, y, 0.035 + rng.random() * heap), around(b, tip), UP + around(rng.uniform(0, math.tau), 0) * rng.uniform(0, 0.55), size, 2, rng.uniform(-0.2, 0.9), rng.uniform(0.1, 0.8), soft=0.35)
    low = min(v[2] for v in plant.verts)
    if low < 0.01:  # nothing under the ground
        plant.verts = [(x, y, max(z, 0.008 + 0.0015 * (i % 9))) for i, (x, y, z) in enumerate(plant.verts)]
    for i in range(max(2, count // 22)):
        a, b = rng.uniform(0, math.tau), rng.uniform(0, math.tau)
        at = Vector((math.cos(a) * wide * 0.32, (math.sin(a) * deep * 0.32) if not drift else -deep * rng.uniform(0.1, 0.5), 0.03))
        way = around(b, 0.04)
        plant.tube("Twig", [at, at + way * 0.5 + around(b + 1.5, 0) * 0.05, at + way * rng.uniform(0.7, 1.2)], [0.022, 0.018, 0.008], 3, 1.28)
    return plant
