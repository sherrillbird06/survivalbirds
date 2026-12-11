"""Draws the world's PBR material sets into assets/textures/materials/.

    python assets/textures/build_materials.py

Every set is a seamless 1024 tile: <Name>_Color.png, _Normal.png (OpenGL, +Y up)
and _Rough.png. default.project.json turns them into MaterialVariants once
uploaded (ids in the project file). Nothing is metallic except where the game
says so, so the surfaces stay dull in the overcast light. Requires Pillow and numpy.
"""

import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "materials")
SIZE = 1024
rng = np.random.default_rng(11)


def fractal(beta=2.0, low=0.0):
    """Seamless noise in 0..1: filtered white noise, so it wraps at the edges."""
    white = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    fy = np.fft.fftfreq(SIZE)[:, None]
    fx = np.fft.fftfreq(SIZE)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    gain = f ** (-beta / 2)
    if low:
        gain[f < low] = 0
    field = np.real(np.fft.ifft2(white * gain))
    field -= field.min()
    return field / field.max()


def speckle(amount=1.0):
    return rng.standard_normal((SIZE, SIZE)) * amount


def normal_from(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5) * 255


# The surfaces that get a wet twin for the rain (<Name>Wet_*.png; Config/Roads WET): every road
# surface and the sidewalk slab.
WET = {"RoadSound", "RoadWorn", "RoadCracked", "RoadFailing", "RoadSlab", "RoadSlabPatched", "RoadGravel", "RoadDirt", "Sidewalk"}


def save(name, color, height, rough, strength=6.0):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, name + "_Color.png"))
    Image.fromarray(normal_from(height, strength).astype(np.uint8), "RGB").save(os.path.join(OUT, name + "_Normal.png"))
    Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(OUT, name + "_Rough.png"))
    print(name)
    if name in WET:
        wet(name, color, height, rough, strength)


def wet(name, color, height, rough, strength):
    """The surface soaked: a fifth darker and a touch richer, smoother, the proud stones drying
    first, and water standing flat in the lowest tenth (cracks, pits and holes). Under the game's
    rain light a smooth dark surface reads black rather than shiny (judged in Studio, 2026-12-11),
    so the soak is held to what still shows the grain: darker by colour, not by gloss. Draws
    nothing random, so the dry sets after it come out the same."""
    h = np.broadcast_to(np.asarray(height, dtype=np.float64), (SIZE, SIZE))
    r = np.broadcast_to(np.asarray(rough, dtype=np.float64), (SIZE, SIZE))
    c = np.asarray(color, dtype=np.float64)
    # water gathers over a few studs, not grain by grain: judge the lows and highs on the smoothed
    # surface, so the pools are whole and the film breaks over the stones as a body
    low, high = blur(h, 6), blur(h, 2)
    level = np.quantile(low, 0.08)
    spread = max(np.quantile(low, 0.92) - level, 1e-6)
    pool = np.clip((level - low) / (spread * 0.1) + 0.5, 0, 1)  # standing below the level
    lo, hi = np.quantile(high, [0.6, 0.97])
    proud = np.clip((high - lo) / max(hi - lo, 1e-6), 0, 1)  # dries first
    grey = c.mean(axis=2, keepdims=True)
    soaked = (grey + (c - grey) * 1.1) * (0.78 + 0.1 * proud[:, :, None])
    soaked = soaked * (1 - pool[:, :, None]) + c * 0.55 * pool[:, :, None]
    film = np.clip(r * 0.6 + 0.15 * proud, 0, 1)
    film = film * (1 - pool) + 0.2 * pool
    water = level + spread * 0.02
    flat = h * (1 - pool) + np.maximum(h, water) * pool  # the water's top hides the hole's floor
    save(name + "Wet", soaked, flat, film, strength)


def running_bond(courses, per_course, mortar):
    """(brick id per pixel, mask 1 on brick and 0 in the joints, soft edge)."""
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    row = (ys * courses // SIZE).astype(int)
    shifted = xs + (row % 2) * (SIZE // per_course // 2)
    col = (shifted * per_course // SIZE) % per_course
    ids = row * per_course + col
    # jitter the joints so the courses aren't ruled lines
    wobble = (fractal(2.2) - 0.5) * 7
    v = ((ys + wobble) * courses / SIZE) % 1
    u = ((shifted + wobble) * per_course / SIZE) % 1
    edge = np.minimum(np.minimum(v, 1 - v) * SIZE / courses, np.minimum(u, 1 - u) * SIZE / per_course)
    mask = np.clip((edge - mortar) / 2.2, 0, 1)
    return ids, mask


def brick(name, palette, mortar_color, soot=0.45, courses=24, per_course=8, mortar=2.4):
    ids, mask = running_bond(courses, per_course, mortar)
    count = courses * per_course
    pick = rng.integers(0, len(palette), count)
    tone = rng.normal(1.0, 0.11, count)
    base = np.array(palette, dtype=np.float32)[pick] * tone[:, None]
    # a few overfired dark headers
    dark = rng.random(count) < 0.09
    base[dark] *= 0.55
    color = base[ids]
    grain = fractal(1.1)[:, :, None]
    color = color * (0.74 + 0.5 * grain) + speckle(5)[:, :, None]
    stains = fractal(2.6)[:, :, None]
    mortar = np.array(mortar_color, dtype=np.float32) * (0.76 + 0.5 * fractal(1.0))[:, :, None]
    color = color * mask[:, :, None] + mortar * (1 - mask[:, :, None])
    color *= 1 - soot * np.clip(stains - 0.45, 0, 1) * 1.8
    per_brick = rng.normal(0, 0.05, count)[ids]
    height = mask * (0.8 + per_brick) + 0.22 * fractal(1.0) * mask + 0.05 * speckle(0.2)
    rough = 0.8 + 0.14 * fractal(1.3)
    save(name, color, height, rough, 7.0)


def concrete(name, tone, stain=0.5, lines=False, pits=0.012):
    n = fractal(1.5)
    color = np.array(tone, dtype=np.float32)[None, None, :] * (0.78 + 0.42 * n)[:, :, None]
    # water running down: stretched noise (wraps because the roll wraps)
    streaks = fractal(1.8)
    for shift in (20, 45, 80, 130):
        streaks = 0.7 * streaks + 0.3 * np.roll(streaks, shift, 0)
    color *= 1 - stain * np.clip(streaks - 0.5, 0, 1)[:, :, None] * 1.5
    height = 0.4 * n + 0.04 * speckle(0.3)
    hit = rng.random((SIZE, SIZE)) < pits
    blur = np.real(np.fft.ifft2(np.fft.fft2(hit.astype(np.float32)) * np.fft.fft2(gaussian(2.2))))
    hole = np.clip(blur * 3.2, 0, 1)
    color *= 1 - 0.5 * hole[:, :, None]
    height = height - 0.6 * hole
    if lines:  # formwork joints
        for y in (0, SIZE // 2):
            color[y : y + 3] *= 0.6
            height[y : y + 3] -= 0.3
    color += speckle(3)[:, :, None]
    save(name, color, height, 0.86 + 0.1 * fractal(1.5), 3.5)


def gaussian(sigma):
    ys = np.fft.fftfreq(SIZE) * SIZE
    g = np.exp(-(ys**2) / (2 * sigma * sigma))
    k = np.outer(g, g)
    return k / k.sum()


def asphalt(name):
    stones = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((SIZE, SIZE))) * np.fft.fft2(gaussian(1.3))))
    stones = (stones - stones.mean()) / stones.std()
    large = fractal(2.4)
    base = 62 + 22 * large
    color = np.dstack([base + stones * 11, base + stones * 11, base * 1.02 + stones * 11])
    worn = np.clip(large - 0.55, 0, 1) * 2.0  # binder worn away, paler aggregate
    color += worn[:, :, None] * 26
    height = stones * 0.32 + large * 0.5
    save(name, color, height, 0.9 + 0.08 * fractal(1.0), 1.6)


def sidewalk(name):
    slabs = 2  # one 8 stud tile holds 2 x 2 slabs
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    wobble = (fractal(2.4) - 0.5) * 5
    u, v = ((xs + wobble) * slabs / SIZE) % 1, ((ys + wobble) * slabs / SIZE) % 1
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * SIZE / slabs
    joint = np.clip((edge - 4) / 3, 0, 1)
    ids = (ys * slabs // SIZE) * slabs + (xs * slabs // SIZE)
    tone = rng.normal(1, 0.06, slabs * slabs)[ids]
    n = fractal(1.4)
    color = np.array([136, 132, 122], dtype=np.float32)[None, None, :] * (tone * (0.74 + 0.46 * n))[:, :, None]
    dirt = np.clip(fractal(2.8) - 0.5, 0, 1)[:, :, None]
    color *= 1 - 0.8 * dirt
    color = color * joint[:, :, None] + np.array([44, 42, 38]) * (1 - joint[:, :, None])
    color += speckle(4)[:, :, None]
    height = joint * (0.75 + (tone - 1)) + 0.12 * n + 0.03 * speckle(0.3)
    save(name, color, height, 0.88 + 0.08 * fractal(1.3), 5.0)


def rust(name):
    """Old paint going to rust. Near-white where painted: Part.Color tints it."""
    n, patches = fractal(1.6), fractal(2.2)
    rusted = np.clip((patches - 0.52) * 9 + (n - 0.5) * 3, 0, 1)[:, :, None]
    paint = np.array([208, 206, 200], dtype=np.float32)[None, None, :] * (0.76 + 0.34 * n)[:, :, None]
    # rust stays rust whatever the tint: drawn dark so the tint barely shows
    metal = np.array([62, 40, 28], dtype=np.float32)[None, None, :] * (0.6 + 0.9 * fractal(1.0))[:, :, None]
    color = paint * (1 - rusted) + metal * rusted
    color *= 1 - 0.5 * np.clip(fractal(2.8) - 0.55, 0, 1)[:, :, None]
    height = 0.5 * n * rusted[:, :, 0] + 0.3 * (1 - rusted[:, :, 0])
    rough = 0.42 * (1 - rusted[:, :, 0]) + 0.92 * rusted[:, :, 0]
    save(name, color, height, rough, 4.0)


def blur(field, sigma):
    return np.real(np.fft.ifft2(np.fft.fft2(field) * np.fft.fft2(gaussian(sigma))))


def grains(sigma):
    """Seamless aggregate: blurred white noise, mean 0 and spread 1."""
    s = blur(rng.standard_normal((SIZE, SIZE)), sigma)
    return (s - s.mean()) / s.std()


def above(field, share, width=0.02):
    """1 over the top `share` of a field, 0 below, with a soft edge `width` (in shares) wide."""
    lo, hi = np.quantile(field, [max(1 - share - width / 2, 0), min(1 - share + width / 2, 1)])
    return np.clip((field - lo) / max(hi - lo, 1e-6), 0, 1)


def worley(cells, jitter=0.9, warp=None):
    """Seamless cellular noise on a jittered cells x cells grid: (F1, F2, cell id) per pixel, in pixels."""
    step = SIZE / cells
    gy, gx = np.mgrid[0:cells, 0:cells]
    py = (gy + 0.5 + (rng.random((cells, cells)) - 0.5) * jitter) * step
    px = (gx + 0.5 + (rng.random((cells, cells)) - 0.5) * jitter) * step
    ys, xs = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64)
    if warp is not None:
        ys, xs = ys + warp[0], xs + warp[1]
    cy, cx = np.floor(ys / step).astype(int), np.floor(xs / step).astype(int)
    f1 = np.full((SIZE, SIZE), np.inf)
    f2 = np.full((SIZE, SIZE), np.inf)
    ids = np.zeros((SIZE, SIZE), dtype=int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny, nx = cy + dy, cx + dx
            wy, wx = ny % cells, nx % cells
            qy = py[wy, wx] + (ny - wy) * step
            qx = px[wy, wx] + (nx - wx) * step
            d = np.hypot(ys - qy, xs - qx)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            ids = np.where(closer, wy * cells + wx, ids)
            f1 = np.where(closer, d, f1)
    return f1, f2, ids


def warp(amount, fine=0.0):
    """A seamless displacement (dy, dx) in pixels, so cell edges wander like real cracks."""
    dy = (fractal(2.2) - 0.5) * amount + (fractal(1.0) - 0.5) * fine
    dx = (fractal(2.2) - 0.5) * amount + (fractal(1.0) - 0.5) * fine
    return dy, dx


def crack_lines(cells, width, share, amount, fine):
    """A crack network: Voronoi edges, wandering, of varying width, with gaps where it hasn't opened."""
    f1, f2, _ = worley(cells, 0.85, warp(amount, fine))
    edge = f2 - f1
    w = width * (0.6 + 0.8 * fractal(1.8))
    lines = np.clip(1 - edge / w, 0, 1)
    rim = np.clip(1 - edge / (w * 3.5), 0, 1) - lines
    opened = above(fractal(1.9), share)
    return lines * opened, rim * opened, edge


def road_asphalt(name, wear):
    """Asphalt as it ages, for a 16 stud tile (64 px a stud). The road runs along the tile's X."""
    ys = np.mgrid[0:SIZE, 0:SIZE][0].astype(np.float64)
    age = {"Sound": 0, "Worn": 1, "Cracked": 2, "Failing": 3}[wear]
    fine, coarse, large, mid = grains(1.3), grains(2.0), fractal(2.4), fractal(1.8)
    # fresh asphalt is darker, but not so dark it reads as a flat sheet beside the benchmark
    base = (62 if age == 0 else 54 + 6 * age) + (16 + 2 * age) * large
    # fresh binder is blue-black; it oxidises to a warm grey
    tint = np.array([0.99, 1.0, 1.015]) if age == 0 else np.array([1.02, 1.0, 0.97])
    color = (base[:, :, None] + fine[:, :, None] * (10 if age == 0 else 8 + 1.5 * age)) * tint
    height = fine * 0.3 + large * 0.5
    rough = 0.9 + 0.06 * fractal(1.0)
    if age >= 1:
        # paler binder where the fines have washed out
        color += (10 + 4 * age) * np.clip(mid - 0.45, 0, 1)[:, :, None] * 2
        # two polished wheel paths a tile, broken up along their length
        d = np.minimum((ys - SIZE * 0.25) % SIZE, (SIZE * 0.25 - ys) % SIZE)
        d = np.minimum(d, np.minimum((ys - SIZE * 0.75) % SIZE, (SIZE * 0.75 - ys) % SIZE))
        band = np.exp(-((d / 60) ** 2)) * (0.45 + 0.55 * fractal(2.0))
        color *= 1 - 0.07 * band[:, :, None]
        height -= fine * 0.15 * band
        rough -= 0.1 * band
    else:
        band = np.zeros((SIZE, SIZE))
    if age >= 2:
        lines, rim, edge = crack_lines(6, 2.6 if age == 2 else 3.4, 0.55 if age == 2 else 0.75, 46, 6)
        # alligator cracking where the wheels load the surface
        gator, grim, _ = crack_lines(20, 1.5, 0.8, 10, 3)
        where = above(band * (0.4 + 0.8 * fractal(2.2)), 0.12 if age == 2 else 0.25)
        lines = np.maximum(lines, gator * where)
        rim = np.maximum(rim, grim * where)
        if age == 2:
            # tar snakes: some cracks sealed over in glossy black
            sealed = np.clip(1 - edge / 7, 0, 1) * above(fractal(2.0), 0.3)
            lines *= 1 - sealed
            color = color * (1 - sealed[:, :, None]) + 30 * sealed[:, :, None]
            height += 0.05 * sealed
            rough = rough * (1 - sealed) + 0.5 * sealed
        color += 7 * rim[:, :, None]
        color *= 1 - 0.68 * lines[:, :, None]
        height -= 0.55 * lines
        rough += 0.04 * lines
    if age >= 2:
        # ravelling: binder gone, the stones standing proud with pits between
        ravel = above(fractal(2.3), 0.12 if age == 2 else 0.35, 0.2)[:, :, None]
        stone = (100 + 28 * coarse)[:, :, None] * np.array([1.0, 0.98, 0.94])
        pit = np.clip((-coarse - 0.9) * 1.5, 0, 1)[:, :, None]
        color = color * (1 - 0.55 * ravel) + stone * 0.55 * ravel
        color *= 1 - 0.3 * pit * ravel
        height += ravel[:, :, 0] * 0.4 * coarse
    if age == 3:
        # the asphalt gone to its sub-base in patches a few studs across
        hole = above(fractal(3.0, low=2 / SIZE) + 0.06 * fractal(1.0), 0.06, 0.01)
        soft = blur(hole, 4)
        sub = np.array([104, 101, 94])[None, None, :] * (0.8 + 0.3 * fractal(1.6))[:, :, None]
        sub += coarse[:, :, None] * 12
        color = color * (1 - hole[:, :, None]) + sub * hole[:, :, None]
        color *= 1 - 0.35 * np.clip((hole - soft) * 3, 0, 1)[:, :, None]
        height = height * (1 - hole) + (-0.7 + 0.2 * coarse) * hole
        rough = rough * (1 - hole) + 0.96 * hole
    color += speckle(2.5)[:, :, None]
    save("Road" + wear, color, height, rough, 1.8)


def slab_grid(count):
    """(slab id, distance to the nearest joint in pixels, u, v within the slab) for count x count slabs."""
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    size = SIZE // count
    u, v = xs % size, ys % size
    dist = np.minimum(np.minimum(u, size - 1 - u), np.minimum(v, size - 1 - v)).astype(np.float64)
    ids = (ys // size) * count + xs // size
    return ids, dist, u, v, size


def spalls(dist, u, v, size, share):
    """Chipped joints, worst at the slabs' corners."""
    near = np.clip(1 - dist / 16, 0, 1)
    cu, cv = np.minimum(u, size - 1 - u), np.minimum(v, size - 1 - v)
    corner = np.clip(1 - np.maximum(cu, cv) / 44, 0, 1)
    # one corner in three is chipped, by a lumpy field rather than a ruled one
    chipped = above(fractal(2.8, low=3 / SIZE), 0.33, 0.1)
    return above(0.5 * near + 0.9 * corner * chipped + 0.6 * fractal(1.5), share)


def road_slab(name, patched):
    """Cast concrete road slabs 16 studs square, sawn joints, broom finish, for a 32 stud tile."""
    ids, dist, u, v, size = slab_grid(2)
    tone = rng.normal(1, 0.045, 4)[ids]
    n = fractal(1.5)
    color = np.array([126, 124, 116], dtype=np.float64)[None, None, :] * (tone * (0.8 + 0.34 * n))[:, :, None]
    # broom finish across the road: noise smeared along Y
    broom = fractal(1.1)
    acc = np.zeros_like(broom)
    for shift in range(0, 48, 3):
        acc += np.roll(broom, shift, 0)
    broom = (acc - acc.mean()) / acc.std()
    color *= 1 + 0.035 * broom[:, :, None]
    pebbles = grains(0.9)
    color += 7 * pebbles[:, :, None]
    dirt = above(fractal(2.6), 0.4, 0.5)[:, :, None]
    color *= 1 - 0.12 * dirt
    height = 0.25 * n + 0.04 * broom + 0.05 * pebbles + rng.normal(0, 0.06, 4)[ids]
    rough = 0.86 + 0.08 * fractal(1.4)
    # a hairline crack across one slab
    crack_slab = 1
    lines, rim, _ = crack_lines(3, 1.8, 0.5, 30, 4)
    lines *= ids == crack_slab
    color *= 1 - 0.5 * lines[:, :, None]
    height -= 0.3 * lines
    if patched:
        # an asphalt patch over a broken corner, and a newer concrete repair along a joint
        ps = ids == 2
        ru = np.clip(1 - u / (size * 0.62), 0, 1) * np.clip(1 - v / (size * 0.48), 0, 1)
        warpd = 0.16 * (fractal(1.6) - 0.5) + 0.1 * (fractal(2.4) - 0.5)
        tar = (ps & (ru + warpd > 0.06)).astype(np.float64)
        black = (62 + 14 * fractal(2.2) + 8 * grains(1.3))[:, :, None] * np.array([1.0, 1.0, 1.02])
        color = color * (1 - tar[:, :, None]) + black * tar[:, :, None]
        height = height * (1 - tar) + (0.05 + 0.2 * grains(1.3)) * tar
        rough = rough * (1 - tar) + 0.9 * tar
        rs = ids == 3
        repair = (rs & (u > size * 0.12) & (u < size * 0.88) & (v > size * 0.7) & (v < size - 6)).astype(np.float64)
        newer = np.array([134, 131, 123])[None, None, :] * (0.86 + 0.24 * fractal(1.3))[:, :, None]
        newer *= 1 + 0.035 * broom[:, :, None]
        newer += 6 * grains(0.9)[:, :, None]
        color = color * (1 - repair[:, :, None]) + newer * repair[:, :, None]
        seam = np.clip(blur(repair + tar, 1.5) * (1 - blur(repair + tar, 1.5)) * 4, 0, 1)
        color *= 1 - 0.45 * seam[:, :, None]
        height -= 0.15 * seam
    spall = spalls(dist, u, v, size, 0.035 if patched else 0.02)
    color *= 1 - 0.25 * spall[:, :, None]
    height -= 0.5 * spall * (0.7 + 0.3 * pebbles.clip(-1, 1))
    rough += 0.05 * spall
    joint = np.clip((dist - 1.0) / 1.2, 0, 1)
    color = color * joint[:, :, None] + np.array([38, 37, 34]) * (1 - joint[:, :, None])
    height -= 0.6 * (1 - joint)
    color += speckle(2.5)[:, :, None]
    save(name, color, height, rough, 4.0)


def gravel(name):
    """Loose road gravel over fines, for a 10 stud tile (about 100 px a stud)."""
    f1, f2, ids = worley(96, 0.9)
    cs = SIZE / 96
    palette = np.array([(132, 126, 116), (112, 108, 100), (146, 138, 124), (96, 92, 86), (124, 112, 96), (138, 130, 118)])
    count = 96 * 96
    pick = palette[rng.integers(0, len(palette), count)] * rng.normal(1, 0.07, count)[:, None]
    dome = np.sqrt(np.clip(1 - (f1 / (0.78 * cs)) ** 2, 0, 1))
    gap = np.clip((f2 - f1) / 2.5, 0, 1)
    stone = dome * gap
    color = pick[ids] * (0.72 + 0.36 * dome)[:, :, None]
    dust = np.array([92, 84, 72])[None, None, :] * (0.8 + 0.3 * fractal(1.6))[:, :, None]
    color = color * stone[:, :, None] + dust * (1 - stone[:, :, None])
    height = stone * (0.7 + 0.4 * rng.random(count)[ids])
    # fines washed into flat patches
    fines = above(fractal(2.4), 0.3, 0.3) * 0.7
    sand = np.array([124, 114, 98])[None, None, :] * (0.86 + 0.2 * fractal(1.2))[:, :, None]
    color = color * (1 - fines[:, :, None]) + sand * fines[:, :, None]
    height = height * (1 - fines) + 0.35 * fines
    color += speckle(3)[:, :, None]
    save(name, color, height, 0.92 + 0.06 * fractal(1.2), 5.0)


def dirt(name):
    """A dirt track with two wheel ruts along the tile's X, for a 14 stud tile (73 px a stud)."""
    ys, xs = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64)
    n = fractal(1.6)
    color = np.array([98, 82, 64], dtype=np.float64)[None, None, :] * (0.8 + 0.36 * n)[:, :, None]
    crust = above(fractal(2.4), 0.35, 0.4)[:, :, None]
    color = color * (1 - 0.3 * crust) + np.array([122, 108, 88]) * 0.3 * crust
    wander = (fractal(2.6)[0] - 0.5) * 80 + 16 * np.sin(2 * np.pi * xs[0] / SIZE + 1.3)
    rut = np.zeros((SIZE, SIZE))
    berm = np.zeros((SIZE, SIZE))
    for centre in (SIZE * 0.28, SIZE * 0.72):
        d = np.abs(ys - (centre + wander[None, :]))
        rut = np.maximum(rut, np.exp(-((d / 52) ** 2)))
        berm = np.maximum(berm, np.exp(-(((d - 78) / 24) ** 2)))
    damp = rut * (0.55 + 0.45 * fractal(2.0))
    color *= 1 - 0.22 * damp[:, :, None]
    # a little green down the crown between the ruts
    crown = np.exp(-(((ys - SIZE * 0.5 - wander[None, :]) / 90) ** 2)) * above(fractal(1.8), 0.5)
    color = color * (1 - 0.3 * crown[:, :, None]) + np.array([78, 84, 54]) * 0.3 * crown[:, :, None]
    f1, f2, ids = worley(40, 0.9)
    cs = SIZE / 40
    keep = (rng.random(40 * 40) < 0.18)[ids]
    radius = (0.12 + 0.3 * rng.random(40 * 40) ** 2)[ids] * cs
    pebble = keep * np.sqrt(np.clip(1 - (f1 / radius) ** 2, 0, 1))
    color = color * (1 - pebble[:, :, None]) + np.array([96, 90, 80]) * (0.7 + 0.45 * pebble[:, :, None]) * pebble[:, :, None]
    height = 0.3 * n - 0.55 * rut + 0.18 * berm + 0.3 * pebble + 0.05 * speckle(0.3)
    rough = 0.94 - 0.2 * damp
    color += speckle(3)[:, :, None]
    save(name, color, height, rough, 3.0)


def paved_slab(name):
    """Large plaza slabs, 6 studs square, dark joints with moss in them, for a 24 stud tile."""
    ids, dist, u, v, size = slab_grid(4)
    count = 16
    tone = rng.normal(1, 0.045, count)
    odd = rng.random(count)
    tone[odd < 0.1] *= 0.86  # replaced slabs from another batch
    tone[odd > 0.92] *= 1.08
    n = fractal(1.4)
    color = np.array([142, 138, 128], dtype=np.float64)[None, None, :] * (tone[ids] * (0.82 + 0.3 * n))[:, :, None]
    grit = grains(0.8)
    color += 5 * grit[:, :, None]
    # water stains, and dirt gathered along the joints
    stain = above(fractal(2.6), 0.35, 0.5)[:, :, None]
    color *= 1 - 0.12 * stain
    color *= 1 - 0.14 * np.clip(1 - dist / 12, 0, 1)[:, :, None]
    # each slab sits a little proud or sunk, and its edges are eased
    height = 0.2 * n + 0.04 * grit + rng.normal(0, 0.07, count)[ids] * 1.0
    height -= 0.25 * np.clip(1 - dist / 4, 0, 1)
    rough = 0.84 + 0.08 * fractal(1.3) - 0.05 * stain[:, :, 0]
    spall = spalls(dist, u, v, size, 0.012)
    color *= 1 - 0.3 * spall[:, :, None]
    height -= 0.4 * spall
    joint = np.clip((dist - 1.5) / 1.2, 0, 1)
    moss = (1 - np.clip((dist - 2 - 5 * fractal(1.6)) / 4, 0, 1)) * above(fractal(2.0), 0.4, 0.1)
    moss_color = np.array([64, 74, 42])[None, None, :] * (0.7 + 0.5 * fractal(1.0))[:, :, None]
    gap = np.array([40, 38, 34])[None, None, :] * np.ones((SIZE, SIZE, 1))
    color = color * joint[:, :, None] + gap * (1 - joint[:, :, None])
    color = color * (1 - moss[:, :, None]) + moss_color * moss[:, :, None]
    height = height * joint - 0.6 * (1 - joint) + 0.15 * moss
    rough = rough * (1 - moss) + 0.95 * moss
    color += speckle(2.5)[:, :, None]
    save(name, color, height, rough, 4.0)


if __name__ == "__main__":
    brick("BrickRed", [(128, 62, 46), (112, 54, 42), (140, 74, 54), (98, 50, 42)], (120, 112, 100))
    brick("BrickBrown", [(104, 76, 58), (92, 66, 52), (118, 88, 66), (82, 62, 52)], (106, 100, 90))
    concrete("WallConcrete", (138, 134, 124), 0.65, lines=True)
    concrete("Plaster", (178, 170, 152), 0.7, pits=0.004)
    asphalt("Asphalt")
    sidewalk("Sidewalk")
    rust("RustPaint")
    # the road network (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §6.2)
    for wear in ("Sound", "Worn", "Cracked", "Failing"):
        road_asphalt("Road" + wear, wear)
    road_slab("RoadSlab", False)
    road_slab("RoadSlabPatched", True)
    gravel("RoadGravel")
    dirt("RoadDirt")
    paved_slab("PavedSlab")
