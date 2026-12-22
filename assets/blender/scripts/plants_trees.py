"""Trees of the zone kit: saplings that seeded themselves, thickets on wet silt, and trees from before the disaster.
Birch and pine wear the Trees sheet; aspen, box elder, willow, poplar and lime the Broadleaf sheet."""

import math

import numpy as np
from mathutils import Vector
from plant_shapes import DOWN, UP, Plant, around, curve, heading, on


def birch_sapling(atlas, name, seed, tall=7.5, far=0):
    """Five years from seed: one whip of a stem, thin arms rising, leaves in loose sprays you can see through."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, tall * 0.45), 0.5, far=far)
    k0 = min(1.35, max(0.5, (tall / 7.5) ** 0.7))  # leaves and wood grow slower than height
    trunk = curve((0, 0, -0.2), (rng.normal(0, 0.05), rng.normal(0, 0.05), 1), tall * 0.9, 10, rng, 0.05, 0.045)
    plant.tube("TwigSkin", trunk, np.linspace(0.1 * tall / 7.5, 0.016, 11), 6, 4.1)
    arms = min(56, int(12.5 + tall * 3.4))
    for k in range(arms):
        share = k / (arms - 1)
        at = on(trunk, 1.3 + 8.3 * share)
        a = k * 2.399 + rng.normal(0, 0.35)
        long = tall * 0.36 * (1 - share) ** 0.7 * (0.72 if share < 0.12 else 1) * rng.uniform(0.7, 1.15) + 0.45 * k0
        arm = curve(at, around(a, rng.uniform(0.6, 0.95)), long, 4, rng, 0.12, 0.09)
        plant.tube("TwigSkin", arm, np.linspace(0.03 - 0.014 * share, 0.007, 5), 3, 4.1, rng.random())
        for f in np.arange(1.0, 4.01, max(0.3, 1.2 * k0 / long)):  # leaves all along the arm, not in shelves
            b = heading(arm, min(4, int(f) + 1)) + rng.choice((-1, 1)) * rng.uniform(0.2, 1.3)
            roll = around(b + math.pi / 2, rng.uniform(-1.4, 1.4))
            plant.ribbon(f"Spray{rng.integers(3)}", on(arm, f), around(b, rng.uniform(-0.5, 0.95)), roll, rng.uniform(0.85, 1.35) * k0, 2, DOWN, rng.uniform(0.2, 0.9))
    for k in range(3):
        plant.ribbon(f"Spray{k}", trunk[-1 - k // 2], around(k * 2.1, 1.2), around(k * 2.1 + 1.2, 0), rng.uniform(0.9, 1.2) * k0, 3, DOWN, 0.3)
    return plant


def pine_sapling(atlas, name, seed, tall=5.4, far=0):
    """Scots pine: one whorl of branches a year, each year's shorter, and a long leading shoot."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, tall * 0.3), 0.5, far=far)
    k0, years = min(1.3, max(0.55, (tall / 5.4) ** 0.75)), min(9, max(3, round(tall / 1.08)))
    trunk = curve((0, 0, -0.2), (0.03, 0.02, 1), tall * 0.82, 10, rng, 0.02, 0.018)
    plant.tube("PineSkin", trunk, np.linspace(0.14 * tall / 5.4, 0.035, 11), 6, 4.1)
    for year, spot in enumerate(np.linspace(1.3, 8.9, years)):
        year = year * 4 / (years - 1)  # 0 at the foot, 4 at the top
        at, turn = on(trunk, spot), rng.uniform(0, math.tau)
        count = int(rng.integers(4, 7))
        for k in range(count):
            a = turn + math.tau * k / count + rng.normal(0, 0.2)
            long = (1.95 - 0.33 * year) * (tall / 5.4) ** 0.85 * rng.uniform(0.7, 1.15)
            arm = curve(at, around(a, 0.22 + 0.13 * year), long, 4, rng, 0.55, 0.04)
            plant.tube("PineSkin", arm, np.linspace(0.045, 0.018, 5), 4, 4.1, rng.random())
            for q in range(1, 5):
                b = heading(arm, q)
                lift = math.asin(max(-1.0, min(1.0, (arm[q] - arm[q - 1]).normalized().z)))
                for side in ((0.0,) if q == 4 else (-0.8, 0.8)):
                    way = around(b + side + rng.normal(0, 0.12), lift + rng.uniform(0.1, 0.4))
                    size = rng.uniform(0.85, 1.2) * (1.1 if q == 4 else 0.9) * k0
                    cell = f"Pine{rng.integers(3)}"
                    for spin in rng.normal((0.0, math.pi / 2), 0.12):  # crossed, so a shoot is round from every side
                        flat = around(b + side + math.pi / 2, 0)
                        plant.ribbon(cell, arm[q] - way * 0.15, way, flat * math.cos(spin) + UP * math.sin(spin), size, 2, UP, 0.35)
    for spin in (0, math.pi / 2):
        plant.ribbon("Pine1", trunk[-2], UP, around(spin, 0), 1.45 * k0, 2, UP, 0)
    return plant


def birch_tree(atlas, name, seed, tall=62.0, far=False):
    """Silver birch from before the disaster: a white stem over a dark furrowed foot, limbs that rise and
    arch over, and curtains of thin weeping twigs with sky between them. `far` is the same tree past 250
    studs: the same limbs, a quarter of the twigs, each larger."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, tall * 0.5), 0.55, backs=False)  # two-faced it would pass 20,000
    trunk = curve((0, 0, -1.2), (0.05, -0.03, 1), tall * 1.0, 18, rng, 0.02, 0.03)
    radius = lambda i: 0.82 * (1 - i / 19) ** 0.9 + 0.03  # noqa: E731
    foot = [trunk[0], trunk[0].lerp(trunk[1], 0.35), trunk[0].lerp(trunk[1], 0.65), trunk[1], trunk[2]]
    flare = [lambda a, z, k=k: radius(0) * k * (1 + 0.2 * (k - 0.95) * math.cos(a * 5 + 1)) for k in (1.6, 1.28, 1.1)]
    plant.tube("OldBark", foot, [*flare, radius(1), radius(2)], 6 if far else 12, 7.6)
    plant.tube("BirchBark", trunk[2:], [radius(i) for i in range(2, 19)], 5 if far else 10, 22.0)
    grow = 1.6 if far else 1.0

    def curtain(at, b, dice, count):
        """Weeping twigs from one spot: they leave the branch sideways and then hang."""
        for _ in range(count):
            if dice.random() < (at.z / tall - 0.62) * 1.7:
                continue  # the top thins out to single twigs
            c = b + dice.normal(0, 0.9)
            inner = dice.random() < 0.18
            cell, long = (f"Spray{dice.integers(3)}", dice.uniform(2.0, 2.8)) if inner else (f"Strand{dice.integers(4)}", dice.uniform(2.6, 5.4))
            plant.ribbon(cell, at, around(c, dice.uniform(-0.7, 0.35)), around(dice.uniform(0, math.tau), 0),
                         long * grow, 2 if far else 3, DOWN, dice.uniform(1.6, 3.2), 1.2)

    # No birch is a cone. This one lost limbs on two sides, leans its weight to a third, and a few old limbs
    # reach well past the rest.
    bare = [(rng.uniform(0, math.tau), at, wide) for at, wide in ((0.22, 0.10), (0.5, 0.12))]
    heavy, phase = rng.uniform(0, math.tau), rng.uniform(0, math.tau)
    limbs = 46
    for k in range(limbs):
        share = min(1.0, max(0.0, (k + rng.normal(0, 0.9)) / (limbs - 1)))
        t = 3.4 + 14.4 * share**0.95
        a = k * 2.399 + rng.normal(0, 0.6)
        crown = min(1.0, 0.62 + share * 1.6) * (1 - max(0.0, share - 0.2) / 0.8) ** 0.75  # widest low down, then a point
        lump = 1 + 0.26 * math.cos(a - heavy) + 0.15 * math.sin(share * 17 + phase + 1.5 * math.cos(a)) + (0.24 if k % 11 == 4 else 0)
        long = 12.0 * crown * lump * rng.uniform(0.6, 1.12) + 1.4
        rise = rng.uniform(0.7, 1.2)
        if any(math.cos(a - side) > 0.45 and abs(share - at) < wide for side, at, wide in bare):
            long *= 0.3
        arm = curve(on(trunk, t), around(a, rise), long, 6, rng, -0.6 * (1 - share * 0.8), 0.09)
        thick = 0.24 * radius(t) + 0.045
        dice = np.random.default_rng(seed * 100 + k)
        leafy = dice.uniform(0.55, 1.35)
        skin, reach = ("BirchBark", 22.0) if thick > 0.17 else ("TwigSkin", 8.0)
        plant.tube(skin, arm if not far else arm[::2], np.linspace(thick, 0.03, 7 if not far else 4), 3 if far else 5, reach, dice.random() * 0.4)
        for q in range(2, 7):
            side = 1 if (q + k) % 2 else -1
            b = heading(arm, q) + side * dice.uniform(0.5, 1.1)
            if far:
                if q % 2 == 0:
                    curtain(arm[q], b, dice, round(3.4 * leafy))
                continue
            fork = curve(arm[q], around(b, dice.uniform(0.1, 0.55)), long * dice.uniform(0.16, 0.3) + 0.6, 3, dice, -0.75, 0.08)
            plant.tube("TwigSkin", fork, [thick * 0.42, thick * 0.3, thick * 0.2, 0.012], 3, 8.0, dice.random())
            for at, count in ((arm[q], 1), (fork[1], 1), (fork[2], 2), (fork[3], 3)):
                curtain(at, b, dice, int(count * leafy + dice.random()))
        curtain(arm[-1], a, dice, 1 if far else 3)
    curtain(trunk[-1], 0, np.random.default_rng(seed), 3 if far else 8)
    return plant


def domed(k, count, middle, size, rng, top=0.96, low=-0.75):
    """The k-th of `count` spots spread evenly over a crown's outside, and its compass angle."""
    z = top + (low - top) * (k + 0.5) / count
    a = k * 2.399 + rng.normal(0, 0.25)
    flat = math.sqrt(1 - z * z)
    return middle + Vector((size.x * flat * math.cos(a), size.y * flat * math.sin(a), size.z * z)), a


def reaching(start, end, steps, rng, bow=0.1, wander=0.06):
    """A limb from `start` to `end` that rises first and then levels out."""
    way, long = end - start, (end - start).length
    points = [start + way * q + UP * long * bow * math.sin(math.pi * q) + Vector(rng.normal(0, wander * long / steps, 3)) * (0 < q < 1) for q in np.linspace(0, 1, steps + 1)]
    return points


def pine_tree(atlas, name, seed, tall=70.0, far=False):
    """Scots pine grown in a stand: a long bare trunk, plated and dark below, orange and flaking above, a few dead
    stubs, and a crown of separate flat clumps."""
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, tall * 0.72), 0.5, backs=False)
    trunk = curve((0, 0, -1.2), (rng.normal(0, 0.03), rng.normal(0, 0.03), 1), tall * 0.97, 18, rng, 0.0, 0.022)
    radius = lambda i: 0.95 * (1 - i / 19.5) ** 0.75 + 0.02  # noqa: E731
    foot = [trunk[0], trunk[0].lerp(trunk[1], 0.45), *trunk[1:8]]
    plant.tube("PineFoot", foot[:7], [radius(0) * 1.4, radius(0) * 1.12, *(radius(i) for i in range(1, 6))], 6 if far else 12, 6.0)
    turn = sum((q - p).length for p, q in zip(trunk[5:8], trunk[6:9]))
    plant.tube("PineTurn", trunk[5:9], [radius(i) for i in range(5, 9)], 5 if far else 10, turn * 1.002)
    plant.tube("PineUpper", trunk[8:], [radius(i) for i in range(8, 19)], 5 if far else 9, 7.0)
    for k in range(0 if far else 9):  # dead stubs where the shade killed the lower limbs
        a, t = rng.uniform(0, math.tau), rng.uniform(5, 10)
        plant.tube("TwigSkin", curve(on(trunk, t), around(a, rng.uniform(-0.2, 0.3)), rng.uniform(0.8, 3.2), 3, rng, -0.2, 0.12), [0.10, 0.07, 0.05, 0.02], 4, 4.1)
    middle, size = trunk[14] + UP * tall * 0.01, Vector((tall * 0.15, tall * 0.15, tall * 0.2))
    limbs = 22
    for k in range(limbs):
        end, a = domed(k, limbs, middle, size * rng.uniform(0.72, 1.18), rng)
        start = on(trunk, min(17.6, max(9.8, 18 * (end.z - 0.35 * math.hypot(end.x, end.y) + 1.2) / (tall * 0.97))))
        arm = reaching(start, end, 5, rng, 0.12, 0.09)
        long, thick = (end - start).length, 0.11 + 0.012 * (end - start).length
        plant.tube("PineUpper", arm if not far else arm[::2] + arm[-1:], np.linspace(thick, 0.04, 6 if not far else 4), 3 if far else 5, 7.0, rng.random())
        for q in range(2, 6):
            for side in (1, -1):
                if q < 5 and rng.random() < 0.3:
                    continue
                b = heading(arm, q) + side * rng.uniform(0.4, 1.2)
                fork = curve(arm[q], around(b, rng.uniform(0.15, 0.6)), long * rng.uniform(0.1, 0.2) + 0.7, 2, rng, 0.3, 0.1)
                if not far:
                    plant.tube("PineSkin", fork, [thick * 0.4, thick * 0.3, 0.025], 3, 4.1, rng.random())
                for n in range(2 if far else 11):  # the clump is flat: shoots fan out level and turn up at the ends
                    c = b + ((n - 0.5) * 1.6 if far else (n - 5) * 0.58 + rng.normal(0, 0.25))
                    at = arm[q] if far else on(fork, rng.uniform(0.6, 2.0))
                    plant.ribbon(f"Pine{rng.integers(3)}", at, around(c, rng.uniform(0.05, 0.8)), around(c + 1.57, rng.normal(0, 0.6)), rng.uniform(1.7, 2.6) * (1.9 if far else 1), 1 if far else 2, UP, 0.5, 1.15)
    return plant


# --- On the Broadleaf sheet --------------------------------------------------------------------------

# kind: cells, bark, stems from one foot, width / height, how steeply arms rise, how much sprays hang, spray length
YOUNG = {
    "aspen": (("Aspen0", "Aspen1"), "AspenSkin", (1, 2), 0.42, (0.55, 0.95), (0.2, 1.0), 1.25),
    "boxelder": (("BoxElder0", "BoxElder1"), "BoxSkin", (2, 4), 0.78, (0.4, 0.95), (0.8, 1.7), 1.45),
    "willow": (("Willow0", "Willow1", "Willow2"), "WillowSkin", (4, 7), 0.72, (0.75, 1.2), (0.1, 0.8), 1.7),
    "poplar": (("Poplar0", "Poplar1"), "AspenSkin", (1, 2), 0.38, (0.8, 1.15), (0.2, 0.8), 1.3),
}


def young_tree(atlas, name, seed, kind, tall, far=0):
    """A self-seeded tree a few years old. Box elder and willow come up as several stems from one foot."""
    cells, skin, (low, high), wide, rise, hang, spray = YOUNG[kind]
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, tall * 0.42), 0.5, far=far)
    grow = min(1.35, max(0.5, (tall / 7) ** 0.65))
    stems = int(rng.integers(low, high + 1))
    for s in range(stems):
        a, lead = s * 2.399 + rng.uniform(0, 0.8), 1.0 if s == 0 else rng.uniform(0.6, 0.92)
        lean = UP + around(a, 0) * (rng.uniform(0, 0.06) if s == 0 else rng.uniform(0.18, 0.5) * wide)
        stem = curve((0.12 * s * math.cos(a) * grow, 0.12 * s * math.sin(a) * grow, -0.2), lean, tall * lead * 0.9, 8, rng, 0.15, 0.05)
        plant.tube(skin, stem, np.linspace(0.013 * tall * lead + 0.012, 0.014, 9), 6 if s == 0 else 5, 3.15, rng.random())
        arms = max(6, int((9 + tall * 2.5) * lead / stems**0.55))
        for k in range(arms):
            share = k / (arms - 1)
            b = k * 2.399 + a + rng.normal(0, 0.4)
            long = tall * wide * 0.62 * lead * (1 - share) ** 0.65 * (0.7 if share < 0.12 else 1) * rng.uniform(0.6, 1.2) / stems**0.25 + 0.4 * grow
            arm = curve(on(stem, 0.9 + 6.9 * share), around(b, rng.uniform(*rise)), long, 3, rng, 0.1, 0.1)
            plant.tube(skin, arm, np.linspace(0.022 * grow + 0.004, 0.007, 4), 3, 3.15, rng.random())
            for f in np.arange(0.9, 3.01, max(0.42, 1.5 * grow / long)):
                c = heading(arm, min(3, int(f) + 1)) + rng.choice((-1, 1)) * rng.uniform(0.2, 1.2)
                plant.ribbon(cells[rng.integers(len(cells))], on(arm, f), around(c, rng.uniform(-0.2, 0.95)), around(c + 1.57, rng.uniform(-1.2, 1.2)),
                             spray * grow * rng.uniform(0.75, 1.15), 2, DOWN, rng.uniform(*hang))
        for k in range(3):
            c = k * 2.1 + a
            plant.ribbon(cells[k % len(cells)], stem[-1 - k // 2], around(c, 1.15), around(c + 1.57, 0), spray * grow * 0.85, 2, DOWN, 0.2)
    return plant


def thicket(atlas, name, seed, kind, stems=24, spread=4.2, tall=(10, 16), far=0):
    """Willow or poplar on wet silt, all seeded the same year: poles close together racing for light, bare inside
    and leafy above and at the rim."""
    cells, skin, _, _, _, hang, spray = YOUNG[kind]
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, tall[1] * 0.35), 0.5, far=far)
    for i in range(stems):
        a, r = i * 2.399 + rng.normal(0, 0.4), spread * math.sqrt((i + 0.4) / stems) * rng.uniform(0.8, 1.1)
        rim = (r / spread) ** 2
        high = rng.uniform(*tall) * (1 - 0.32 * rim)
        lean = UP + around(a, 0) * (0.05 + 0.30 * rim * rng.uniform(0.5, 1.2))
        stem = curve((r * math.cos(a), r * math.sin(a), -0.2), lean, high * 0.94, 6, rng, 0.12, 0.05)
        plant.tube(skin, stem, np.linspace(0.010 * high + 0.02, 0.016, 7), 4, 3.15, rng.random())
        bare = 0.42 * (1 - rim) + 0.1  # the shaded inside has lost its low leaves
        count = int(high * 2.9 * (1 - bare)) + 6
        for k in range(count):
            t = 6 * (bare + (0.985 - bare) * k / (count - 1))
            b = a + rng.normal(0, 0.9) if rng.random() < rim else k * 2.399 + rng.normal(0, 0.5)
            size = spray * 1.3 * rng.uniform(0.75, 1.15) * (1.1 - 0.4 * t / 6)
            for turn in (0, 1.3, 3.0):
                plant.ribbon(cells[rng.integers(len(cells))], on(stem, t), around(b + turn, rng.uniform(0.2, 0.95)), around(b + turn + 1.57, rng.uniform(-1.2, 1.2)), size, 2, DOWN, rng.uniform(*hang))
    return plant


# kind: bough cells, bark, height, trunk radius, limbs, crown middle and half-size (shares of height), raggedness
OLD = {
    "lime": (("LimeBough0", "LimeBough1"), "LimeBark", 62.0, 1.25, 58, 0.55, (0.37, 0.45), 0.14),
    "poplar": (("PoplarBough0", "PoplarBough1"), "PoplarBark", 80.0, 1.45, 56, 0.60, (0.235, 0.38), 0.30),
}


def broad_tree(atlas, name, seed, kind, far=False):
    """A full-grown street or yard tree. Lime is a dense lumpy dome, leafy almost to the ground; poplar is taller,
    ragged, with its big limbs showing between masses of leaves."""
    cells, skin, tall, thick0, limbs, centre, (wide, deep), ragged = OLD[kind]
    rng = np.random.default_rng(seed)
    plant = Plant(name, atlas, (0, 0, tall * 0.5), 0.6, backs=False)
    trunk = curve((0, 0, -1.2), (rng.normal(0, 0.03), rng.normal(0, 0.03), 1), tall * 0.86, 16, rng, 0.0, 0.05)
    radius = lambda i: thick0 * (1 - i / 17) ** 0.85 + 0.03  # noqa: E731
    flare = [lambda a, z, k=k: radius(0) * k * (1 + 0.22 * (k - 0.95) * math.cos(a * 6 + seed)) for k in (1.7, 1.3, 1.1)]
    foot = [trunk[0], trunk[0].lerp(trunk[1], 0.35), trunk[0].lerp(trunk[1], 0.65), *trunk[1:]]
    plant.tube(skin, foot, [*flare, *(radius(i) for i in range(1, 17))], 6 if far else 12, 9.0)
    middle = Vector((trunk[9].x, trunk[9].y, tall * centre))
    phase = rng.uniform(0, math.tau, 3)
    for k in range(limbs):
        end, a = domed(k, limbs, Vector(), Vector((wide, wide, deep)) * tall, rng)
        up = end.z / (deep * tall)
        lump = 1 + ragged * (0.6 * math.sin(a * 2 + phase[0] + up * 3) + 0.6 * math.sin(a * 3 + phase[1] - up * 5)) + rng.normal(0, ragged * 0.35)
        end.x, end.y = (v * (1 - 0.3 * max(0.0, up)) for v in (end.x, end.y))  # drawn in toward the top
        end = middle + end * max(0.45, min(1.12, lump)) * 0.93
        out = math.hypot(end.x - middle.x, end.y - middle.y)
        slope = rng.uniform(0.35, 0.75) if kind == "lime" else rng.uniform(0.8, 1.4)  # how steeply this limb left the trunk
        t = min(15.2, max(16 * 0.13, 16 * (end.z - out * slope + 1.2) / (tall * 0.86)))
        start = on(trunk, t)
        arm = reaching(start, end, 6, rng, 0.10, 0.10)
        long, thick = (end - start).length, min(0.75 * radius(t), 0.10 + 0.017 * (end - start).length)
        plant.tube(skin, arm if not far else arm[::2], np.linspace(thick, 0.05, 7 if not far else 4), 3 if far else 5, 9.0, rng.random() * 0.4)
        dice = np.random.default_rng(seed * 100 + k)
        full = dice.uniform(0.75, 1.25) if kind == "lime" else dice.uniform(0.75, 1.5)
        for q in range(3 if long > 12 else 2, 7):
            side = 1 if (q + k) % 2 else -1
            b = heading(arm, q) + side * dice.uniform(0.5, 1.15)
            if far:
                for n in range(0 if q % 2 else round((3.6 if long > 12 else 4.8) * full)):  # the far limb only has these joints
                    c = b + (n - 1.5) * 1.2 + dice.normal(0, 0.4)
                    plant.ribbon(cells[dice.integers(2)], arm[q], around(c, dice.uniform(-0.3, 0.9)), around(c + 1.57, dice.normal(0, 0.8)), dice.uniform(6.2, 8.4), 1, DOWN, 0.5, 1.2)
                continue
            fork = curve(arm[q], around(b, dice.uniform(0.0, 0.8)), long * dice.uniform(0.10, 0.18) + 1.6, 2, dice, -0.1, 0.1)
            plant.tube(skin, fork, [thick * 0.4, thick * 0.28, 0.02], 3, 9.0, dice.random() * 0.4)
            for at, count in ((arm[q], 1.4), (fork[1], 2.0), (fork[2], 3.4)):
                for n in range(int(count * full + dice.random())):
                    c = b + dice.normal(0, 1.2)
                    plant.ribbon(cells[dice.integers(2)], at, around(c, dice.uniform(-0.5, 1.1)), around(c + 1.57, dice.normal(0, 0.8)), dice.uniform(3.6, 5.4), 2, DOWN, dice.uniform(0.4, 1.3), 1.1)
    for n in range(4 if far else 10):
        c = n * 2.399
        plant.ribbon(cells[n % 2], trunk[-1] - UP * 0.2, around(c, rng.uniform(0.3, 1.3)), around(c + 1.57, 0), rng.uniform(3.4, 4.8), 2, DOWN, 0.5, 1.1)
    return plant
