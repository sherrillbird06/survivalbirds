"""Tall weeds of the zone kit, near and far: nettle, burdock and oat-grass on the Weeds sheet; mugwort, goldenrod
gone to seed and the growth in cracks on the Stalks sheet."""

import math

import numpy as np
from mathutils import Vector
from plant_shapes import DOWN, UP, Plant, around, curve, heading, on, reed


def nettle(atlas, name, seed, stems=24, spread=1.9, tall=(3.2, 5.6)):
    """A stand from one creeping root: even height, shorter at the rim, last year's stalks among it."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, 1.0), 0.55)
    for i in range(stems):
        a, r = i * 2.399 + rng.normal(0, 0.4), spread * math.sqrt((i + 0.5) / stems) * rng.uniform(0.8, 1.1)
        dead = i % 7 == 3
        high = rng.uniform(*tall) * (1 - 0.28 * (r / spread) ** 2)
        lean = UP + around(a, 0) * rng.uniform(0.0, 0.16) + around(rng.uniform(0, math.tau), 0) * 0.07
        stem = curve((r * math.cos(a), r * math.sin(a), -0.15), lean, high, 4, rng, 0.0, 0.045)
        skin = "Dead" if dead else ("Purple" if rng.random() < 0.35 else "Stem")
        plant.tube(skin, stem, np.linspace(0.038, 0.014, 5), 3, 3.75, rng.random())
        turn, pairs = rng.uniform(0, math.tau), 4 if dead else 7
        for k in range(pairs):  # opposite pairs, each a quarter turn from the last
            t = (0.35 if dead else 0.2) + 0.76 * k / pairs
            at = on(stem, t * 4)
            size = (0.98 - 0.42 * t) * rng.uniform(0.82, 1.15)
            for side in (0, math.pi):
                if rng.random() < (0.35 if dead else 0.05):
                    continue
                b = turn + k * math.pi / 2 + side + rng.normal(0, 0.2)
                if dead:
                    plant.leaf(f"NettleDry{rng.integers(2)}", at, around(b, -1.0), around(b, 0.4), size * 0.8, 2, 0.5, 0.5)
                    continue
                pick = int(rng.integers(5))
                lift = 0.5 * t - 0.12 + rng.normal(0, 0.12)
                if t < 0.3 and rng.random() < 0.4:
                    plant.leaf("NettleDry1", at, around(b, -0.8), UP, size * 0.8, 2, 0.5, 0.4)
                elif t < 0.4:
                    plant.leaf(f"Nettle{pick}", at + around(b, 0.3) * 0.015, around(b, lift), UP, size, 2, 0.8, 0.3)
                else:  # up here a fold in the leaf doesn't show
                    roll = around(b + math.pi / 2, rng.normal(0, 0.3))
                    plant.ribbon(f"Nettle{pick}", at + around(b, 0.3) * 0.015, around(b, lift + 0.15), roll, size, 2, DOWN, 0.9 - 0.3 * t)
        if not dead:
            for spin in (0, math.pi / 2):
                plant.ribbon("NettleTop", stem[-1] - UP * 0.06, UP, around(turn + spin, 0), rng.uniform(0.42, 0.6), 1, UP, 0, 1.0, 0.95)
    return plant


def burdock(atlas, name, seed, stems=3):
    """Big leaves low, branching stems above with burrs at the ends; one stem is last year's."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, 0.5), 0.45)
    for i in range(14):  # the rosette: outer leaves flat and torn, inner ones up
        a, age = i * 2.399 + rng.normal(0, 0.2), i / 13
        cell = "Burdock3" if i in (0, 4) else "Burdock2" if i in (1, 6) else f"Burdock{i % 2}"
        foot = Vector((0.1 * math.cos(a), 0.1 * math.sin(a), -0.05))
        stalk = curve(foot, around(a, 0.3 + 0.8 * age), rng.uniform(0.6, 1.0) + 0.35 * age, 3, rng, -0.15, 0.05)
        plant.tube("Purple" if i % 3 else "Stem", stalk, [0.05, 0.042, 0.034, 0.026], 4, 3.75, rng.random())
        size = rng.uniform(1.35, 1.95) * (1 - 0.18 * age)
        tip = around(heading(stalk, 3) + rng.normal(0, 0.15), 0.05 + 0.45 * age)
        roll = around(a + math.pi / 2, 0) * rng.normal(0, 0.3)
        plant.leaf(cell, stalk[-1] - tip * 0.05, tip, UP + roll, size, 5, rng.uniform(0.9, 1.4) - 0.4 * age, 0.22)
    for i in range(stems):
        a = i * 2.2 + rng.uniform(-0.3, 0.3)
        dead = i == stems - 1
        skin = "Dead" if dead else "Purple"
        stem = curve(around(a, 0) * 0.12, around(a, 1.14), rng.uniform(4.3, 5.0) * (0.9 if dead else 1), 8, rng, 0.3, 0.06)
        plant.tube(skin, stem, np.linspace(0.062, 0.02, 9), 5, 3.75, rng.random())
        for k in range(10):
            t = 1.2 + k * 0.73
            b = a + k * 2.399 + rng.normal(0, 0.25)
            side = curve(on(stem, t), around(b, rng.uniform(0.55, 0.9)), rng.uniform(0.7, 1.25) * (1.3 - k / 11), 2, rng, 0.35, 0.1)
            plant.tube(skin, side, [0.026, 0.018, 0.01], 3, 3.75, rng.random())
            if not dead:  # stem leaves shrink toward the top
                size = (1.75 - 0.135 * k) * rng.uniform(0.8, 1.1)
                plant.leaf(f"Burdock{k % 3}", side[0], around(b + 0.3, 0.15), UP, size, 3, 0.95, 0.25)
            for end, bunch in ((side[-1], int(rng.integers(3, 6))), (side[1], int(rng.integers(1, 3)))):
                for n in range(bunch):  # fanned, so two burrs that touch never lie in one plane
                    spot = end + Vector(rng.normal(0, 0.07, 3))
                    plant.seed_head(spot, rng.uniform(0.08, 0.105), n * 0.31 + rng.uniform(0, 0.12))
    return plant


def oat_grass(atlas, name, seed, tufts=6):
    """Tufts, not a lawn: blades that arch and fold over, last year's dry ones low, heads standing clear."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, -0.3), 0.6)
    for tuft in range(tufts):
        a, r = tuft * 2.399 + rng.normal(0, 0.3), 0.0 if tuft == 0 else rng.uniform(0.7, 1.5)
        middle, big = Vector((r * math.cos(a), r * math.sin(a), -0.08)), 1.0 if tuft == 0 else rng.uniform(0.65, 0.95)
        dry = tuft == tufts - 1
        for i in range(int(48 * big)):
            b = i * 2.399 + rng.normal(0, 0.3)
            old = dry or rng.random() < 0.24
            tilt = rng.uniform(0.55, 1.1) if old else rng.uniform(0.95, 1.48)
            size = rng.uniform(1.4, 2.7) * big if old else rng.uniform(1.9, 3.9) * big
            at = middle + around(b, 0) * rng.uniform(0.02, 0.26) * big
            twist = around(b + math.pi / 2 + rng.normal(0, 0.5), rng.normal(0, 0.25))
            cell = f"Blade{rng.integers(7, 12) if old else rng.integers(0, 7)}"
            plant.ribbon(cell, at, around(b + rng.normal(0, 0.25), tilt), twist, size, 3 if old else 4, DOWN, rng.uniform(0.7, 2.0), rng.uniform(0.62, 0.9))
        for i in range(int(rng.integers(8, 12) * big)):
            b = rng.uniform(0, math.tau)
            tan = dry or i % 4 == 0
            nod = around(0.4 + rng.normal(0, 0.5), 0) + DOWN * 0.6  # the wind leans them all one way
            stem = curve(middle + around(b, 0) * 0.1, around(b, rng.uniform(1.3, 1.5)), rng.uniform(3.2, 4.6) * (0.55 + 0.45 * big), 3, rng, 0.42, 0.025, nod)
            face = rng.uniform(0, math.pi)
            reed(plant, "Dead" if tan else "Stem", stem, around(face, 0))  # thinner than a pixel at ten studs: no tube
            way = (stem[-1] - stem[-2]).normalized()
            cell, long = (f"Reed{rng.integers(4)}", rng.uniform(0.9, 1.25)) if tan else (f"Oat{rng.integers(3)}", rng.uniform(1.1, 1.5))
            for spin in (0.0, 1.57):
                plant.ribbon(cell, stem[-1] - way * 0.08, way, around(b + spin, 0), long, 2, nod, 0.7)
    return plant


# The same three past about 45 studs, where a leaf is smaller than a pixel: same outline, height and
# colours from a fifth of the triangles, each leaf larger so the mass keeps its cover.


def nettle_far(atlas, name, seed, stems=10, spread=1.9, tall=(3.2, 5.6)):
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, 1.0), 0.55)
    for i in range(stems):
        a, r = i * 2.399 + rng.normal(0, 0.4), spread * math.sqrt((i + 0.5) / stems) * rng.uniform(0.8, 1.1)
        high, turn = rng.uniform(*tall) * (1 - 0.28 * (r / spread) ** 2), rng.uniform(0, math.tau)
        stem = curve((r * math.cos(a), r * math.sin(a), -0.15), UP + around(a, 0) * rng.uniform(0, 0.16), high, 2, rng, 0.0, 0.03)
        reed(plant, "Stem", stem, around(turn, 0), 0.07)
        for k in range(4):
            t = 0.16 + 0.21 * k
            for side in (0, math.pi):
                b = turn + k * math.pi / 2 + side + rng.normal(0, 0.2)
                old = k == 0 and rng.random() < 0.3
                plant.ribbon("NettleDry1" if old else f"Nettle{rng.integers(5)}", on(stem, t * 2), around(b, 0.35 * t - 0.25), around(b + math.pi / 2, rng.normal(0, 0.5)),
                             (1.72 - 0.75 * t) * rng.uniform(0.85, 1.15), 1)
        plant.ribbon("NettleTop", stem[-1] - UP * 0.1, UP, around(turn, 0), 0.62, 1, UP, 0, 1.0, 0.95)
    return plant


def burdock_far(atlas, name, seed, stems=3):
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, 0.5), 0.45)
    for i in range(11):
        a, age = i * 2.399 + rng.normal(0, 0.2), i / 10
        tip = around(a, 0.15 + 0.55 * age)
        cell = "Burdock3" if i == 0 else f"Burdock{i % 3}"
        plant.ribbon(cell, tip * 0.55 + UP * 0.25 * age, tip, around(a + math.pi / 2, rng.normal(0, 0.25)), rng.uniform(1.5, 2.1), 2, DOWN, 1.0)
    for i in range(stems):
        a = i * 2.2 + rng.uniform(-0.3, 0.3)
        stem = curve(around(a, 0) * 0.12, around(a, 1.14), rng.uniform(4.3, 5.0), 3, rng, 0.3, 0.05)
        reed(plant, "Dead" if i == stems - 1 else "Purple", stem, around(a + 1, 0), 0.09)
        for k in range(9):
            b, at = a + k * 2.399, on(stem, 0.5 + k * 0.29)
            end = at + around(b, 0.8) * rng.uniform(0.5, 1.0)
            for turn in (0, math.pi / 2):
                plant.ribbon("Burr", end - UP * 0.15, UP, around(b + turn, 0), 0.32, 1, UP, 0, 1.0, 0.85)
            if i < stems - 1:
                plant.ribbon(f"Burdock{k % 3}", at, around(b + 0.3, 0.1), around(b + 1.87, 0.2), 1.7 - 0.13 * k, 1)
    return plant


def oat_grass_far(atlas, name, seed, tufts=6):
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, -0.3), 0.6)
    for tuft in range(tufts):
        a, r = tuft * 2.399 + rng.normal(0, 0.3), 0.0 if tuft == 0 else rng.uniform(0.7, 1.5)
        middle, big, dry = Vector((r * math.cos(a), r * math.sin(a), -0.08)), 1.0 if tuft == 0 else rng.uniform(0.65, 0.95), tuft == tufts - 1
        for i in range(int(10 * big)):
            b, old = i * 2.399 + rng.normal(0, 0.3), dry or rng.random() < 0.24
            size = (rng.uniform(1.4, 2.7) if old else rng.uniform(1.9, 3.9)) * big
            plant.ribbon(f"Blade{rng.integers(7, 12) if old else rng.integers(0, 7)}", middle + around(b, 0) * 0.15 * big, around(b, rng.uniform(0.7, 1.4)),
                         around(b + math.pi / 2 + rng.normal(0, 0.5), 0), size, 2, DOWN, rng.uniform(0.7, 1.8), 3.0)
        for i in range(int(4 * big)):
            b, tan = rng.uniform(0, math.tau), dry or i % 3 == 0
            nod = around(0.4 + rng.normal(0, 0.5), 0) + DOWN * 0.6
            stem = curve(middle, around(b, rng.uniform(1.3, 1.5)), rng.uniform(3.2, 4.6) * (0.55 + 0.45 * big), 2, rng, 0.42, 0.025, nod)
            face = around(rng.uniform(0, math.tau), 0)
            reed(plant, "Dead" if tan else "Stem", stem, face, 0.06)
            plant.ribbon(f"Reed{rng.integers(4)}" if tan else f"Oat{rng.integers(3)}", stem[-1], stem[-1] - stem[-2], face, 1.4, 1, nod, 0.7, 1.5)
    return plant


# --- On the Stalks sheet -----------------------------------------------------------------------------


def mugwort(atlas, name, seed, stems=13, spread=1.3, tall=(3.6, 5.8), far=0):
    """A clump from one root: reddish stems, cut leaves thick low down, plumes above, and last year's brown
    stalks still standing in it."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, 1.0), 0.55, far=far)
    for i in range(stems):
        a, r = i * 2.399 + rng.normal(0, 0.4), spread * math.sqrt((i + 0.3) / stems) * rng.uniform(0.7, 1.1)
        dead = i % 4 == 2
        high = rng.uniform(*tall) * (1 - 0.2 * (r / spread) ** 2) * (1.06 if dead else 1)
        lean = UP + around(a, 0) * rng.uniform(0.05, 0.26)
        stem = curve((r * 0.6 * math.cos(a), r * 0.6 * math.sin(a), -0.12), lean, high * 0.8, 5, rng, 0.1, 0.04)
        plant.tube("Dead" if dead else "Purple", stem, np.linspace(0.05, 0.016, 6), 4, 3.5, rng.random())
        for k in range(4 if dead else 12):
            t = 0.12 + 0.8 * k / (4 if dead else 12)
            b = a + k * 2.399 + rng.normal(0, 0.3)
            size = (1.42 - 0.75 * t) * rng.uniform(0.82, 1.12)
            if dead or (t < 0.25 and rng.random() < 0.5):
                plant.ribbon(f"Lance{rng.integers(3, 5)}", on(stem, t * 5), around(b, -0.7), around(b + 1.57, 0.5), size * 0.6, 2, DOWN, 0.6)
            else:
                plant.ribbon(f"Mugwort{rng.integers(4)}", on(stem, t * 5), around(b, 0.55 - 0.35 * (1 - t)), around(b + 1.57, rng.normal(0, 0.35)), size, 3, DOWN, rng.uniform(0.7, 1.4))
        for k, t in enumerate((3.4, 3.9, 4.4)):  # side plumes, then the top one
            b = a + k * 2.2 + rng.normal(0, 0.4)
            plant.ribbon(f"Plume{rng.integers(2) + 2 * dead}", on(stem, t), around(b, 0.95), around(b + 1.57, 0), rng.uniform(0.9, 1.3), 2, UP, 0.3)
        for spin in (0, math.pi / 2):
            plant.ribbon(f"Plume{rng.integers(2) + 2 * dead}", stem[-1] - UP * 0.1, stem[-1] - stem[-2], around(a + spin, 0), high * 0.27, 2, UP, 0.1)
    return plant


def goldenrod(atlas, name, seed, stems=17, spread=1.5, tall=(3.8, 6.2), far=0):
    """Straight unbranched stems in a loose stand, each ending in a brown plume that bends over one way."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, 1.2), 0.5, far=far)
    wind = rng.uniform(0, math.tau)
    for i in range(stems):
        a, r = i * 2.399 + rng.normal(0, 0.5), spread * math.sqrt((i + 0.4) / stems) * rng.uniform(0.75, 1.15)
        high = rng.uniform(*tall) * (1 - 0.22 * (r / spread) ** 2)
        old = i % 3 == 1  # last year's: bare and paler
        stem = curve((r * math.cos(a), r * math.sin(a), -0.12), UP + around(a, 0) * rng.uniform(0, 0.12), high * 0.76, 4, rng, 0, 0.035)
        plant.tube("Dead" if old else "Stem" if i % 3 else "Wire", stem, np.linspace(0.036, 0.016, 5), 3, 3.5, rng.random())
        for k in range(5 if old else 15):
            t = 0.14 + 0.82 * k / (5 if old else 15)
            b = i + k * 2.399 + rng.normal(0, 0.3)
            dry = old or t < 0.34 or rng.random() < 0.15
            cell = f"Lance{rng.integers(3, 5) if dry else rng.integers(0, 3)}"
            plant.ribbon(cell, on(stem, t * 4), around(b, -0.5 if dry else 0.45), around(b + 1.57, rng.normal(0, 0.5)), (1.05 - 0.35 * t) * rng.uniform(0.75, 1.1), 2, DOWN, 1.4 if dry else 0.9)
        nod = around(wind + rng.normal(0, 0.5), 0) + DOWN * 0.25
        for spin in (0, math.pi / 2):
            plant.ribbon(f"Golden{rng.integers(3)}", stem[-1] - UP * 0.12, stem[-1] - stem[-2], around(wind + spin, 0), high * 0.3, 3, nod, 0.55)
    return plant


def crack_line(atlas, name, seed, long=8.0, rich=1.0):
    """Growth in a joint `long` studs along x: rosettes, short grass and trodden knotgrass gathered in a few
    places with next to nothing between them. It spreads a hand's width over the slabs."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, -0.6), 0.6)
    knots = np.sort(rng.uniform(-long * 0.46, long * 0.46, max(3, round(long * 1.15 * rich))))
    ends = long / 2 - 0.25

    def spot(x, wide):
        return Vector((min(ends, max(-ends, x + rng.normal(0, wide))), rng.normal(0, 0.03), -0.05))

    for n, x in enumerate(knots):
        kind, big = rng.choice(4, p=(0.24, 0.42, 0.24, 0.10)), rng.uniform(0.45, 1.0) * (1.25 if n % 4 == 1 else 0.8)
        if kind == 0:  # a rosette pressed against the slab
            at = spot(x, 0.05)
            for i in range(9):
                b = i * 2.399 + rng.normal(0, 0.2)
                plant.leaf(f"Dandelion{i % 2}", at, around(b, 0.35 + 0.06 * i), UP, rng.uniform(0.55, 0.85) * big, 3, 0.75, 0.3)
        elif kind == 2:
            for i in range(9):
                b = rng.uniform(0, math.tau)
                plant.ribbon(f"Knot{rng.integers(3)}", spot(x, 0.12), around(b, rng.uniform(0.25, 0.8)), around(b + 1.57, rng.normal(0, 0.4)), rng.uniform(0.6, 1.1) * big, 3, DOWN, 0.7)
        else:
            dry = kind == 3
            for i in range(int(26 * big)):
                b = rng.uniform(0, math.tau)
                cell = f"Short{rng.integers(4, 6) if dry or rng.random() < 0.25 else rng.integers(0, 4)}"
                plant.ribbon(cell, spot(x, 0.16), around(b, rng.uniform(0.75, 1.45)), around(b + 1.57 + rng.normal(0, 0.4), 0), rng.uniform(0.5, 1.45) * big, 3, DOWN, rng.uniform(0.5, 1.5), 0.85)
    for _ in range(int(long * 14 * rich)):  # single blades in between
        b = rng.uniform(0, math.tau)
        plant.ribbon(f"Short{rng.integers(6)}", Vector((rng.uniform(-ends, ends), rng.normal(0, 0.02), -0.05)), around(b, rng.uniform(0.7, 1.4)), around(b + 1.57, 0), rng.uniform(0.25, 0.6), 2, DOWN, 1.0)
    return plant
