"""Stone, slag, sand and paving for build_grounds.py: each function sculpts one ground and returns its look."""

import math

import ground_lib as G
import numpy as np
from ground_lib import broken_ground, pick, strew, table

smooth = G.smoothstep


# --- Ballast ---------------------------------------------------------------------------------


def ballast(rng):
    paint = G.Paint("Granite")
    wear = paint.split(paint.attribute("Wear").outputs["Color"])
    age = paint.attribute("age", "OBJECT").outputs["Fac"]
    base = paint.attribute("color", "OBJECT").outputs["Color"]
    info = paint.node("ShaderNodeObjectInfo")
    base = info.outputs["Color"]
    # feldspar and mica in the break, then five years of brake iron over it, thinnest on knocked edges
    fresh = paint.mix(paint.ramp(paint.noise(9, 3), 0.42, 0.62), G.rgb("#8D8880"), G.rgb("#B3ADA3"))
    fresh = paint.mix(paint.ramp(paint.noise(16, 2, 5.0), 0.60, 0.68), fresh, G.rgb("#5A5650"))
    skin = paint.scaled(base, paint.ramp(paint.noise(3.2, 6, 9.0), 0.3, 0.72, 0.68, 1.36))
    bare = paint.math("MULTIPLY", wear[2], paint.ramp(paint.noise(4, 4, 2.0), 0.48, 0.66), True)
    iron = paint.math("SUBTRACT", age, paint.math("MULTIPLY", bare, 0.65), True)
    color = paint.mix(iron, fresh, skin)
    # crusted lichen: only on tops the rain and light reach
    open_top = paint.math("MULTIPLY", paint.ramp(paint.up, 0.35, 0.8), paint.ramp(paint.ao, 0.45, 0.85))
    dots = paint.math("MULTIPLY", paint.ramp(paint.noise(5.0, 4, 31.0), 0.545, 0.60), paint.ramp(age, 0.55, 0.9))
    color = paint.mix(paint.math("MULTIPLY", paint.math("MULTIPLY", dots, open_top), 0.85), color, G.rgb("#B4B1A5"))
    stone = paint.finish(color, paint.ramp(paint.noise(5, 3, 3.0), 0.3, 0.7, 0.74, 0.92))

    rows = []
    for i in range(120):
        rows.append(dict(piece=f"Stone_{i:03d}", seed=1000 + i, breaks=int(rng.integers(5, 10)), width=rng.uniform(0.52, 0.95), thick=rng.uniform(0.42, 0.78), bite=rng.uniform(0.25, 0.52), crisp=rng.uniform(45, 110), rough=rng.uniform(0.03, 0.075), grain=rng.uniform(4, 8)))
    meshes = [G.crushed_stone(r["piece"], r["seed"], stone, r) for r in rows]
    coats = [G.coat(m) for m in meshes]
    table("Ballast", rows)

    bed = broken_ground(61, 0.05, 0.05) - 0.40
    pile = G.Pile(bed)
    browns = ["#6B5742", "#5A463A", "#5F4E3E", "#7E6A53", "#4C3D33", "#775F48", "#574738", "#70564A", "#7A6F63", "#4F4238"]
    # crusher fines first, then the graded stone, then what little rattled down between it
    sizes = np.concatenate([rng.uniform(0.09, 0.15, 10000), np.clip(np.exp(rng.normal(math.log(0.186), 0.24, 21000)), 0.10, 0.27), rng.uniform(0.05, 0.10, 3500)])
    for long in sizes:
        i = int(rng.integers(len(meshes)))
        pale = rng.random() < 0.085  # turned over since: no iron on it
        pile.drop(
            meshes[i], coats[i], long / 2 * np.array([1, rng.uniform(0.92, 1.1), rng.uniform(0.92, 1.1)]),
            G.lying(rng, 0.38), G.spots(rng, 9),
            color=pick(rng, browns, 0.24), age=rng.uniform(0.05, 0.4) if pale else rng.uniform(0.72, 1.0),
        )

    def finish(maps):
        dirt = G.rgb("#4A3E33") * (1 + 0.35 * G.clouds(220, 5, 2))[..., None]
        return dirt, np.full(bed.shape, 0.95)

    return dict(pile=pile, bed=bed, finish=finish, target="#665A4F", sat=0.35, grime=0.74, step=4, drain=True)


# --- Crushed brick ---------------------------------------------------------------------------


BRICK = np.array([0.447, 0.215, 0.116])  # half of 250 x 120 x 65 mm


def brick_bit(row, material):
    """A piece of a real brick: up to three of the brick's own faces, meeting square, and breaks for the rest."""
    rng = np.random.default_rng(row["seed"])
    size = row["size"] / 2
    corner = rng.choice([-1, 1], 3)
    inside = np.minimum(size * rng.uniform(0.6, 1.0, 3), BRICK * 0.95)
    planes, depths, faces = [], [], []
    for axis in rng.permutation(3)[: row["own"]]:
        v = np.zeros(3)
        v[axis] = corner[axis]
        planes.append(v)
        depths.append(inside[axis])
        faces.append(2 if row["mortar"] and len(faces) == 0 else 0)
    if BRICK[2] * 2 - inside[2] < size:  # as thick as the brick was
        planes.append(np.array([0, 0, -corner[2]], float))
        depths.append(BRICK[2] * 2 - inside[2])
        faces.append(0)
    for v in G.spread(rng, row["breaks"], 0.75):
        if any(v @ p > 0.9 for p in planes):
            continue
        planes.append(v)
        depths.append(size * rng.uniform(0.6, 1.0))
        faces.append(1)
    for v in np.concatenate([np.eye(3), -np.eye(3)]):  # nothing runs out into a spike
        planes.append(v)
        depths.append(size * 1.15)
        faces.append(1)
    return G.solid(row["piece"], row["seed"], material, planes, depths, faces, row["crisp"], row["rough"], 7.0, 0.05)


def rubble_lump(row, material):
    rng = np.random.default_rng(row["seed"])
    half = np.array([1.0, rng.uniform(0.7, 1.0), rng.uniform(0.5, 0.85)]) * row["size"] / 2
    planes = np.concatenate([G.spread(rng, row["breaks"], 0.5), np.eye(3), -np.eye(3)])
    depths = np.linalg.norm(planes * half, axis=1) * rng.uniform(0.75, 1, len(planes))
    return G.solid(row["piece"], row["seed"], material, planes, depths, None, row["crisp"], row["rough"], 6.0, 0.10)


def crushed_brick(rng):
    paint = G.Paint("Fired clay")
    wear = paint.split(paint.attribute("Wear").outputs["Color"])
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    clay = paint.scaled(base, paint.ramp(paint.noise(26, 5), 0.3, 0.7, 0.78, 1.22))
    clay = paint.mix(paint.ramp(paint.noise(60, 2, 4.0), 0.66, 0.72), clay, paint.scaled(base, 0.45))  # pores and burnt grit
    clay = paint.mix(paint.ramp(paint.noise(45, 2, 14.0), 0.70, 0.76, 0, 0.7), clay, G.rgb("#B9A893"))  # lime specks
    skin = paint.mix(0.45, clay, G.rgb("#7F6A59"))  # the outer face: weathered, sooty, dusted
    color = paint.mix(wear[0], skin, clay)
    color = paint.mix(paint.math("MULTIPLY", wear[2], 0.35), color, paint.scaled(base, 1.5))
    crust = paint.ramp(paint.noise(18, 4, 8.0), 0.36, 0.5)
    color = paint.mix(paint.math("MULTIPLY", wear[1], crust), color, G.rgb("#A09582"))
    dust = paint.math("MULTIPLY", paint.ramp(paint.up, 0.55, 0.95), paint.ramp(paint.noise(9, 4, 21.0), 0.42, 0.74, 0.0, 0.5))
    dust = paint.math("MULTIPLY", dust, paint.attribute("age", "OBJECT").outputs["Fac"])
    fired = paint.finish(paint.mix(dust, color, G.rgb("#836553")), 0.9, pores=paint.noise(34, 5, 40.0), deep=0.022)

    paint = G.Paint("Mortar")
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    color = paint.scaled(base, paint.ramp(paint.noise(20, 5), 0.3, 0.7, 0.78, 1.2))
    color = paint.mix(paint.ramp(paint.noise(38, 2, 6.0), 0.64, 0.70), color, paint.scaled(base, 0.55))
    dust = paint.math("MULTIPLY", paint.ramp(paint.up, 0.5, 0.95), paint.ramp(paint.noise(8, 4, 11.0), 0.4, 0.7, 0, 0.5))
    lime = paint.finish(paint.mix(dust, color, G.rgb("#836553")), 0.93, pores=paint.noise(24, 5, 40.0), deep=0.03)

    rows, meshes = [], []
    for i in range(110):
        size = float(np.exp(rng.uniform(math.log(0.10), math.log(0.56))))
        rows.append(dict(piece=f"Brick_{i:03d}", seed=3000 + i, size=size, own=int(rng.integers(0, 2) if size < 0.17 else rng.integers(1, 4)), breaks=int(rng.integers(5, 10)), crisp=rng.uniform(18, 50), rough=rng.uniform(0.06, 0.13), mortar=bool(rng.random() < 0.3)))
        meshes.append(brick_bit(rows[-1], fired))
    for i in range(70):
        size = float(np.exp(rng.uniform(math.log(0.09), math.log(0.42))))
        rows.append(dict(piece=f"Mortar_{i:03d}", seed=4000 + i, size=size, breaks=int(rng.integers(7, 12)), crisp=rng.uniform(18, 40), rough=rng.uniform(0.07, 0.15), mortar=False))
        meshes.append(rubble_lump(rows[-1], lime))
    coats = [G.coat(m) for m in meshes]
    table("CrushedBrick", rows)

    clays = ["#7F5039", "#6F4431", "#8A5A41", "#613D2E", "#8E6549", "#784A35", "#6C4F3E", "#7A5B47"]
    greys = ["#938A7C", "#857C6F", "#A09684", "#786F63", "#8E816E"]
    slag = ["#4A4541", "#5A524B"]
    ground = broken_ground(81, 0.035, 0.07)
    pile = G.Pile(ground)
    dense = np.clip(0.6 + 0.45 * G.clouds(3, 82, 4), 0.3, 1)  # tipped in loads, raked, driven over
    big = [i for i, r in enumerate(rows) if r["size"] >= 0.17]
    small = [i for i, r in enumerate(rows) if r["size"] < 0.17]

    def lay(n, choice, sink, scale, chance, tries, tilt):
        for _ in range(n):
            i = int(choice[rng.integers(len(choice))])
            made = rows[i]["piece"].startswith("Brick")
            tone = pick(rng, clays, 0.2) if made else pick(rng, slag if rng.random() < 0.16 else greys, 0.12)
            pile.drop(meshes[i], coats[i], np.full(3, rng.uniform(*scale)), G.lying(rng, tilt), G.spots(rng, tries, chance), sink=rng.uniform(*sink), color=tone, age=rng.uniform(0.3, 1.0))

    lay(2300, big, (0.25, 0.6), (0.7, 1.05), dense, 4, 0.45)  # driven in
    lay(6500, small, (0.2, 0.55), (0.5, 1.1), dense, 3, 0.8)
    # dust drifts up against whatever stands proud
    full = pile.height.repeat(G.SIZE // pile.size, 0).repeat(G.SIZE // pile.size, 1)
    proud = np.maximum(full - ground, 0)
    bed = ground + np.minimum(G.blur(proud, 0.045) * 0.65, 0.09)
    pile.height = np.maximum(pile.height, bed.reshape(1024, 2, 1024, 2).max(axis=(1, 3)))
    lay(1300, big, (0.0, 0.15), (0.5, 1.0), dense, 4, 0.5)  # kicked loose since
    lay(2500, small, (0.0, 0.2), (0.45, 0.9), dense, 3, 0.9)
    full = pile.height.repeat(G.SIZE // pile.size, 0).repeat(G.SIZE // pile.size, 1)
    lay(34000, small, (0.05, 0.4), (0.12, 0.42), np.where(full - bed < 0.03, 1.0, 0.04), 1, 1.2)  # grit, washed off the tops

    def finish(maps):
        crumbs = np.random.default_rng(83).random(420 * 420)[G.cells(420, 84)[1]]
        red = smooth(-0.9, 0.9, G.clouds(3, 85, 5))[..., None]
        color = G.rgb("#7D6350") * red + G.rgb("#786453") * (1 - red)
        color = color * (0.88 + 0.22 * crumbs + 0.16 * G.clouds(150, 86, 3) + 0.17 * G.clouds(560, 87, 2))[..., None]
        return color, np.full(ground.shape, 0.95)

    return dict(pile=pile, bed=bed, finish=finish, target="#6E594B", sat=0.36, grime=0.62, step=2, pool=0.12, water="#4B3D34")


# --- Shared by the grounds below ----------------------------------------------------------------


def stone_paint(name, grain=6.0, light=(0.74, 1.24), rough=0.9, pores=0.0, dust=None, dusty=0.5):
    """Broken mineral: the piece's own colour, mottled, pitted, and dusted on top where `dust` is a colour."""
    paint = G.Paint(name)
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    color = paint.scaled(base, paint.ramp(paint.noise(grain, 5), 0.3, 0.7, *light))
    if dust:
        film = paint.math("MULTIPLY", paint.ramp(paint.up, 0.45, 0.95), paint.ramp(paint.noise(2.5, 4, 21.0), 0.35, 0.7))
        color = paint.mix(paint.math("MULTIPLY", film, dusty), color, G.rgb(dust))
    return paint.finish(color, rough, pores=paint.noise(grain * 2.2, 5, 40.0) if pores else None, deep=pores)


def lumps(kind, first, n, rng, material, crisp, rough, breaks=(7, 13)):
    """-> table rows and meshes of n broken lumps, one stud long; scaled when they are laid."""
    rows = [dict(piece=f"{kind}_{i:02d}", seed=first + i, size=1.0, breaks=int(rng.integers(*breaks)), crisp=rng.uniform(*crisp), rough=rng.uniform(*rough)) for i in range(n)]
    return rows, [rubble_lump(r, material) for r in rows]


def streaks(seed, long, thin):
    """Wrapping noise drawn out along x: `long` by `thin` studs."""
    n = G.SIZE
    fx, fy = np.fft.rfftfreq(n)[None, :], np.fft.fftfreq(n)[:, None]
    k = -2 * (math.pi * n / G.TILE) ** 2
    a = np.fft.irfft2(np.fft.rfft2(np.random.default_rng(seed).standard_normal((n, n))) * np.exp(k * ((fx * long) ** 2 + (fy * thin) ** 2)), s=(n, n))
    return a / (a.std() * 2)


# --- Cinder and slag -----------------------------------------------------------------------------


def clinker(row, material):
    """A lump of boiler slag: fused, knobbly, blown full of holes."""
    rng = np.random.default_rng(row["seed"])
    planes = np.concatenate([G.spread(rng, row["breaks"], 0.5), np.eye(3), -np.eye(3)])
    half = np.array([0.5, rng.uniform(0.36, 0.5), rng.uniform(0.26, 0.42)])
    depths = np.linalg.norm(planes * half, axis=1) * rng.uniform(0.7, 1, len(planes))
    mesh = G.solid(row["piece"], row["seed"], material, planes, depths, None, row["crisp"], row["rough"], 7.0, 0.22, 5)
    co = G.coat(mesh)
    at = rng.uniform(-50, 50, 3)
    out = co / np.linalg.norm(co, axis=1, keepdims=True)
    for across, deep in ((row["holes"], 0.085), (row["holes"] * 2.3, 0.035)):
        near = np.fromiter((G.noise.voronoi(p)[0][0] for p in (co * across + at).tolist()), float, len(co))
        co = co - out * (np.clip(1 - near / 0.42, 0, 1) ** 0.6 * deep)[:, None]
    mesh.vertices.foreach_set("co", co.astype(np.float32).ravel())
    mesh.update()
    return mesh


def cinder(rng):
    paint = G.Paint("Slag")
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    color = paint.scaled(base, paint.ramp(paint.noise(7, 5), 0.3, 0.7, 0.6, 1.4))
    rust = paint.math("MULTIPLY", paint.ramp(paint.noise(2.6, 4, 9.0), 0.56, 0.68), 0.6)
    color = paint.mix(rust, color, G.rgb("#4F3A2F"))
    ash = paint.math("MULTIPLY", paint.ramp(paint.up, 0.5, 0.95), paint.ramp(paint.noise(3.5, 4, 21.0), 0.42, 0.7, 0, 0.3))
    lump = paint.finish(paint.mix(ash, color, G.rgb("#6E675E")), paint.ramp(paint.noise(3, 3, 5.0), 0.42, 0.62, 0.62, 0.95), pores=paint.noise(17, 5, 40.0), deep=0.012)
    grit = stone_paint("Cinder grit", 5, (0.65, 1.35), 0.93)

    rows = [dict(piece=f"Clinker_{i:02d}", seed=6000 + i, breaks=int(rng.integers(7, 14)), crisp=rng.uniform(8, 22), rough=rng.uniform(0.05, 0.12), holes=rng.uniform(4.5, 8.0)) for i in range(80)]
    big = [clinker(r, lump) for r in rows]
    more, small = lumps("Grit", 6200, 40, rng, grit, (9, 30), (0.06, 0.14))
    table("Cinder", rows + more)

    coarse, tone_1, crown_1 = G.granules(260, 98)
    fine, tone_2, crown_2 = G.granules(520, 99)
    bed = broken_ground(91, 0.03, 0.06) + coarse + fine * 0.8
    pile = G.Pile(bed)
    black = ["#36312D", "#2F2B28", "#443C36", "#4B433C", "#3B332E", "#524840", "#2B2826"]
    ash = ["#6E665C", "#5E564D"]
    rusty = ["#4D392E", "#573F32", "#44342B"]
    mixed = black * 3 + ash + rusty
    worn = np.clip(0.62 + 0.45 * G.clouds(3, 92, 4), 0.25, 1)  # kicked off the walked line, thick beside it
    slag = black * 5 + rusty[:1] + ash[-1:]
    strew(pile, rng, 13000, small, (0.04, 0.11), mixed, None, 1, 0.7, (0.2, 0.6), tone=0.18)
    strew(pile, rng, 9500, big, (0.07, 0.18), slag, worn, 2, 0.5, (0.1, 0.4), tone=0.2)
    strew(pile, rng, 1500, big, (0.17, 0.36), slag, worn**2, 4, 0.4, (0.05, 0.35), tone=0.2)
    full = pile.height.repeat(G.SIZE // pile.size, 0).repeat(G.SIZE // pile.size, 1)
    strew(pile, rng, 24000, small, (0.018, 0.055), mixed + ash, np.where(full - bed < 0.05, 1.0, 0.12), 1, 1.0, (0.05, 0.4), tone=0.2)

    def finish(maps):
        grain = (0.55 + 0.75 * tone_1**1.5) * (0.75 + 0.5 * tone_2) * (0.55 + 0.45 * crown_1) * (0.7 + 0.3 * crown_2)
        color = G.rgb("#4A423B") * (grain * (1 + 0.12 * G.clouds(60, 96, 4)))[..., None]
        red = smooth(0.35, 0.9, G.clouds(9, 97, 5))[..., None] * 0.22
        return color * (1 - red) + G.rgb("#5A4336") * red, np.full(bed.shape, 0.94)

    return dict(pile=pile, bed=bed, finish=finish, target="#4B443D", sat=0.33, grime=0.62, step=2, pool=0.07, water="#38332D")


# --- Dirty sand ----------------------------------------------------------------------------------


def dirty_sand(rng):
    pebble = stone_paint("Pebble", 4, (0.8, 1.2), 0.82, dust="#75695A", dusty=0.35)
    paint = G.Paint("Shell")
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    shell = paint.finish(paint.scaled(base, paint.ramp(paint.noise(6, 4), 0.3, 0.7, 0.7, 1.15)), 0.62)
    twig = stone_paint("Twig", 8, (0.6, 1.3), 0.88)

    rows, stones = lumps("Pebble", 6500, 60, rng, pebble, (4.5, 11), (0.015, 0.05), (6, 11))
    more, chips = lumps("Chip", 6600, 40, rng, pebble, (16, 40), (0.05, 0.10))
    halves = [G.mussel(f"Mussel_{i:02d}", 6700 + i, shell) for i in range(10)]
    stems = [G.stem(f"Twig_{i:02d}", 6720 + i, twig, rng.uniform(0.05, 0.2), rng.uniform(0.012, 0.03)) for i in range(16)]
    table("DirtySand", rows + more + [dict(piece=m.name) for m in halves + stems])

    grain = G.clouds(560, 101, 2)
    drift = streaks(102, 0.8, 0.16) * smooth(-0.3, 0.7, G.clouds(4, 103, 3))  # low wind ripples, dying out
    scuff = np.minimum(G.clouds(9, 104, 4), 0.25)
    bed = grain * 0.0045 + G.clouds(180, 105, 3) * 0.005 + drift * 0.018 + scuff * 0.055 + G.clouds(3, 106, 3) * 0.05
    # rain and feet have beaten it into shallow dimples
    _, dent, px, py = G.cells(30, 107, ((30, 0.10),))
    deep = np.random.default_rng(108).random(900)[dent]
    bed -= np.clip(1 - np.hypot(px, py * 1.4) / (0.10 + 0.16 * deep), 0, 1) ** 1.5 * 0.05 * (deep > 0.45)
    pile = G.Pile(bed)
    greys = ["#7C756B", "#8F877B", "#5D564E", "#A29A8C", "#6C6459", "#4B463F"]
    browns = ["#7A6653", "#8A745E", "#66543F"]
    line = np.clip(0.12 + 1.1 * smooth(0.1, 0.9, G.clouds(4, 109, 4)), 0.08, 1)  # the river sorted them into bars
    strew(pile, rng, 1100, stones, (0.07, 0.19), greys + browns, line**1.5, 2, 0.25, (0.25, 0.65), tone=0.16)
    strew(pile, rng, 11000, stones + chips, (0.028, 0.075), greys + browns, line**1.3, 1, 0.4, (0.2, 0.6), tone=0.18)
    strew(pile, rng, 16000, stones + chips, (0.012, 0.03), greys + browns * 2 + ["#4A433B"], np.clip(line + 0.2, 0, 1), 1, 0.8, (0.1, 0.5), tone=0.2)
    strew(pile, rng, 45, halves, (0.10, 0.2), ["#A79E8E", "#B9B1A2", "#8E8576"], line, 2, 0.2, (0.1, 0.4), False)
    strew(pile, rng, 1100, halves, (0.02, 0.05), ["#B5AD9E", "#A89F8F"], line, 1, 0.5, (0.1, 0.4))
    strew(pile, rng, 60, stems, (0.3, 0.9), ["#5E5042", "#6F6050", "#4C4136"], line, 3, 0.03, (0.1, 0.35))
    strew(pile, rng, 500, stems, (0.06, 0.22), ["#5E5042", "#6F6050", "#4C4136"], None, 1, 0.08, (0.1, 0.4))

    def finish(maps):
        silt = smooth(0.0, 0.9, G.clouds(5, 110, 5))[..., None] * 0.55
        color = G.rgb("#77695A") * (1 - silt) + G.rgb("#5F5548") * silt
        specks = np.random.default_rng(111).random(620 * 620)[G.cells(620, 112)[1]]
        tone = 1 + 0.17 * grain + 0.10 * G.clouds(40, 113, 5) + 0.50 * (specks - 0.5)
        return color * tone[..., None], np.full(bed.shape, 0.94)

    return dict(pile=pile, bed=bed, finish=finish, target="#6B6052", sat=0.32, grime=0.5, step=1, pool=0.12, murk=0.6, water="#4B4338")


# --- Old asphalt ---------------------------------------------------------------------------------


def set_in(layers):
    """Stones of mixed sizes cast into a matrix, most of them partly buried and few of them touching.
    layers = [(how many fit across the tile, seed, share of them present), ...]
    -> how proud each pixel's stone stands (0 = matrix), and that stone's own number, both 0..1."""
    proud, own = np.zeros((G.SIZE, G.SIZE)), np.zeros((G.SIZE, G.SIZE))
    for across, seed, share in layers:
        pitch = G.TILE / across
        edge, who, _, _ = G.cells(across, seed, ((int(across * 0.7), 0.22 * pitch),))
        luck = np.random.default_rng(seed + 500).random((across * across, 4))[who]
        inside = edge / pitch - 0.04 - 0.24 * luck[..., 1]
        stone = np.sqrt(np.clip(inside * 4.5, 0, 1)) * (luck[..., 0] < share) * (0.4 + 0.6 * luck[..., 3])
        own = np.where(stone > proud, luck[..., 2], own)
        proud = np.maximum(proud, stone)
    return proud, own


def old_asphalt(rng):
    chip = stone_paint("Chipping", 5, (0.75, 1.25), 0.86)
    crumb = stone_paint("Bitumen crumb", 6, (0.7, 1.3), 0.9)
    dry = stone_paint("Litter", 7, (0.6, 1.3), 0.88)
    rows, chips = lumps("Chipping", 7000, 50, rng, chip, (16, 45), (0.03, 0.08))
    more, crumbs = lumps("Crumb", 7100, 30, rng, crumb, (8, 18), (0.08, 0.16))
    stems = [G.stem(f"Straw_{i:02d}", 7200 + i, dry, rng.uniform(0.04, 0.16), rng.uniform(0.010, 0.022)) for i in range(12)]
    table("OldAsphalt", rows + more + [dict(piece=m.name) for m in stems])

    # the mix: chippings from 5 to 15 mm scattered in the tar, worn proud where wheels ran
    proud, own = set_in(((290, 421, 0.20), (450, 422, 0.34), (640, 423, 0.42)))
    grit = np.random.default_rng(424).random(700 * 700)[G.cells(700, 425)[1]]
    worn = smooth(-0.8, 0.8, G.clouds(3, 123, 5))
    mix = proud * (0.004 + 0.010 * worn) + grit * 0.003
    gone = smooth(0.42, 0.62, G.clouds(7, 124, 6)) * (1 - smooth(0.78, 0.95, own))  # ravelled: the tar let go and stones with it
    mix -= gone * (0.014 + 0.012 * (1 - proud))
    # alligator cracks where the base went soft, and long ones that wander off from them
    weak = smooth(0.05, 0.75, G.clouds(5, 125, 4))
    bend = ((9, 0.30), (30, 0.12), (80, 0.05), (200, 0.018))
    near, block, _, _ = G.cells(28, 126, bend, 1.0)
    far, plate, _, _ = G.cells(5, 127, ((4, 0.8), (14, 0.30), (60, 0.08), (200, 0.02)), 1.0)
    rand = np.random.default_rng(128).random((28 * 28, 3))[block]
    fray = G.clouds(120, 129, 3) * 0.008
    open_1 = np.clip(0.017 * weak - 0.004 + 0.010 * G.clouds(16, 130, 4), 0, 1)
    open_2 = np.clip(0.006 + 0.030 * G.clouds(4, 131, 5), 0, 1)
    gap = np.minimum(np.where(open_1 > 0.002, near + fray - open_1, 9), np.where(open_2 > 0.002, far + fray - open_2, 9))
    crack = 1 - smooth(-0.006, 0.008, gap)
    lip = np.exp(-np.maximum(gap, 0) / 0.05) * 0.012  # edges crumble back
    sunk = (rand[..., 0] - 0.3) * 0.035 * weak
    broad = G.clouds(3, 132, 3) * 0.05
    bed = broad + G.blur(sunk, 0.012) + mix - lip - crack * (0.075 + 0.02 * G.clouds(60, 133, 3))
    pile = G.Pile(bed)
    greys = ["#8E8A83", "#76726C", "#A09B92", "#66625D", "#847B70", "#5A5753"]
    tar = ["#3D3B38", "#4A4744", "#35332F"]
    loose = np.clip(crack * 0.9 + gone * 0.55 + 0.05, 0, 1)
    strew(pile, rng, 9000, chips, (0.016, 0.042), greys[3:] + tar, loose, 1, 0.7, (0.1, 0.45), tone=0.16)
    strew(pile, rng, 3500, crumbs, (0.02, 0.07), tar, np.clip(crack + gone * 0.4 + 0.015, 0, 1), 1, 0.7, (0.1, 0.45), tone=0.14)
    strew(pile, rng, 2600, chips, (0.012, 0.03), greys, None, 1, 0.8, (0.1, 0.4), tone=0.16)
    strew(pile, rng, 420, stems, (0.06, 0.28), ["#7B6E5B", "#8D806B", "#5E5344"], np.clip(crack + 0.1, 0, 1), 1, 0.04, (0.1, 0.4))

    def finish(maps):
        stone = np.stack([np.interp(own, np.linspace(0, 1, 7), [G.rgb(c)[k] for c in ("#55524E", "#7A766F", "#625E58", "#6E6961", "#756B60", "#8E8A84", "#B0ABA1")]) for k in range(3)], axis=2)
        tarred = G.rgb("#45433F") * (0.72 + 0.56 * grit + 0.10 * G.clouds(12, 135, 5))[..., None]
        bare = np.clip((0.45 + 0.50 * worn) * smooth(0.20, 0.55, proud) + gone * 0.4 * (proud > 0), 0, 1)[..., None]
        color = tarred * (1 - bare) + stone * bare
        dirt = np.clip(crack + 0.75 * np.exp(-np.maximum(gap, 0) / 0.045) * smooth(-0.4, 0.8, G.clouds(14, 136, 4)) + gone * 0.35, 0, 1)[..., None] * 0.8
        soil = G.rgb("#4A4136") * (1 + 0.25 * G.clouds(260, 137, 2))[..., None]
        moss = (crack * smooth(0.2, 0.6, G.clouds(8, 138, 4)))[..., None] * 0.6  # where the cracks stay damp
        color = color * (1 - dirt) + soil * dirt
        color = color * (1 - moss) + G.rgb("#4A4C37") * moss
        return color * (1 + 0.05 * rand[..., 1:2] * weak[..., None]), 0.90 - 0.05 * worn

    return dict(pile=pile, bed=bed, finish=finish, target="#625F59", sat=0.25, grime=0.35, step=1, pool=0.10, murk=0.6, water="#3B3934")


# --- Concrete slab -------------------------------------------------------------------------------


def concrete_slab(rng):
    chip = stone_paint("Aggregate", 5, (0.75, 1.25), 0.86)
    spall = stone_paint("Spall", 6, (0.78, 1.2), 0.92, pores=0.02)
    dry = stone_paint("Litter", 7, (0.6, 1.3), 0.88)
    rows, chips = lumps("Aggregate", 7400, 40, rng, chip, (8, 30), (0.03, 0.08))
    more, bits = lumps("Spall", 7500, 40, rng, spall, (14, 34), (0.06, 0.13))
    stems = [G.stem(f"Straw_{i:02d}", 7600 + i, dry, rng.uniform(0.04, 0.16), rng.uniform(0.010, 0.022)) for i in range(12)]
    table("ConcreteSlab", rows + more + [dict(piece=m.name) for m in stems])

    # slabs 8 studs (2.24 m) square; the joints sit a quarter in, clear of the tile's edge
    axis = (np.arange(G.SIZE) + 0.5) * G.PX
    x, y = np.meshgrid(axis, axis)
    x, y = x + G.clouds(40, 141, 4) * 0.010, y + G.clouds(40, 142, 4) * 0.010
    from_x, from_y = np.abs((x - 4 + 4) % 8 - 4), np.abs((y - 4 + 4) % 8 - 4)
    slab = (np.floor((x - 4) / 8).astype(int) % 2) * 2 + np.floor((y - 4) / 8).astype(int) % 2
    side = np.minimum(from_x, from_y)
    chewed = np.clip(G.clouds(16, 143, 5) - 0.25, 0, 1)  # edges knocked off, worst at the corners
    corner = np.exp(-np.hypot(from_x, from_y) / 0.7)
    reach = 0.055 + chewed * (0.13 + 0.45 * corner)
    joint = 1 - smooth(0.0, 0.02, side - 0.055)
    broken = (1 - smooth(-0.03, 0.02, side - reach)) * (1 - joint)
    lean = np.random.default_rng(144).normal(0, 1, (4, 3))[slab]
    ride = lean[..., 0] * 0.018 + lean[..., 1] * 0.004 * ((x - 4) % 8 - 4) + lean[..., 2] * 0.004 * ((y - 4) % 8 - 4)
    # the skin is gone where frost and boots took it, down to the gravel
    lost = np.clip(smooth(0.26, 0.55, G.clouds(5, 145, 6)) + broken, 0, 1)
    pebbles, own = set_in(((120, 446, 0.16), (230, 447, 0.26), (420, 448, 0.32)))
    sand = G.clouds(520, 148, 2)
    broom = streaks(149, 1.4, 0.014) * 0.0045 * (1 - lost)
    _, hole, px, py = G.cells(150, 150)
    wide = np.random.default_rng(151).random(150 * 150)[hole]
    wide = np.where(wide > 0.86, ((wide - 0.86) / 0.14) ** 3, -1)
    blow = np.clip(1 - np.hypot(px, py) / (0.006 + 0.018 * np.maximum(wide, 0)), 0, 1) ** 0.5 * (wide >= 0) * (1 - lost)  # air holes
    # frost cracks: a few, long, stopping at the joints
    far, _, _, _ = G.cells(4, 152, ((3, 0.9), (11, 0.35), (50, 0.09), (160, 0.022)), 1.0)
    alive = smooth(0.0, 0.7, G.clouds(4, 153, 3))
    split = (1 - smooth(0.0, 0.014, far + G.clouds(140, 154, 2) * 0.004 - 0.013 * alive)) * (alive > 0.04) * (1 - joint)
    coarse, crumb, crown = G.granules(300, 165)
    small, tone_2, _ = G.granules(560, 167)
    bed = ride + G.clouds(3, 155, 3) * 0.012 + sand * 0.0022 + broom - blow * 0.022 - split * 0.07
    bed = bed - lost * (0.016 + 0.006 * sand - pebbles * 0.015 - small * 0.35) - broken * 0.035 * (1 + G.clouds(50, 156, 3)) - joint * (0.13 + 0.03 * G.clouds(50, 157, 3))
    # dirt and rubbish blown together: loose crumbs, thickest by the joints, fraying out to single ones
    drift = np.clip(G.clouds(17, 164, 6) + 0.62 * np.exp(-side / 0.35) + 0.45 * split - 0.70, 0, 1)
    heap = smooth(0.02, 0.10, drift - 0.30 * crumb - 0.12 * tone_2)
    bed = bed + heap * (0.004 + coarse * 0.8 + small * 0.5)
    pile = G.Pile(bed)
    greys = ["#8E8A82", "#7B766E", "#A19B90", "#6A655E", "#8A7E70"]
    pale = ["#959086", "#A19B90", "#87827A"]
    drift = smooth(-0.45, 0.35, drift + G.clouds(17, 164, 6) * 0.5 - 0.3)
    earth = ["#5A4D3D", "#4C4134", "#6A5B49", "#3F362B"]
    low = np.clip(joint * 0.12 + broken * 0.5 + split * 0.2 + lost * 0.12 + 0.012, 0, 1)
    strew(pile, rng, 9000, chips, (0.016, 0.06), earth, np.clip(joint + drift * 0.7, 0, 1), 1, 0.7, (0.1, 0.5), tone=0.15)
    strew(pile, rng, 9000, chips, (0.012, 0.03), earth, np.clip(drift + 0.05, 0, 1), 1, 0.8, (0.1, 0.5), tone=0.15)
    strew(pile, rng, 2600, stems, (0.05, 0.34), ["#7B6E5B", "#6A5B47", "#5E5344", "#52463A"], drift, 1, 0.05, (0.0, 0.3))
    strew(pile, rng, 4000, chips, (0.018, 0.065), greys, low, 1, 0.7, (0.1, 0.45), tone=0.16)
    strew(pile, rng, 2600, bits, (0.02, 0.10), pale, np.clip(broken + joint * 0.06 + 0.01, 0, 1), 1, 0.6, (0.1, 0.4), tone=0.08)
    strew(pile, rng, 5000, chips, (0.012, 0.028), greys, None, 1, 0.8, (0.1, 0.4), tone=0.16)
    strew(pile, rng, 520, stems, (0.06, 0.30), ["#7B6E5B", "#8D806B", "#5E5344"], np.clip(joint + 0.05, 0, 1), 1, 0.04, (0.1, 0.4))

    def finish(maps):
        tone = np.array([0.0, 0.055, -0.06, 0.02])[slab] + 0.15 * sand + (0.31 + 0.12 * lost) * (tone_2 - 0.5) + 0.10 * G.clouds(30, 158, 6) + 0.05 * streaks(159, 1.8, 0.05)
        color = G.rgb("#8F8A80") * (1 + tone)[..., None]
        gravel = np.stack([np.interp(own, np.linspace(0, 1, 5), [G.rgb(c)[k] for c in ("#6B665F", "#8E887D", "#7C7062", "#9D978B", "#5E5A55")]) for k in range(3)], axis=2)
        shown = (lost * smooth(0.2, 0.6, pebbles))[..., None]
        color = color * (1 - 0.18 * lost[..., None]) * (1 - shown) + gravel * shown
        # water stands along the joints and cracks and leaves them black; dust blows into the rest
        wetline = np.exp(-side / 0.35) * smooth(-0.5, 0.9, G.clouds(9, 160, 5)) * 0.55 + np.exp(-far / 0.08) * alive * 0.35
        blotch = smooth(0.25, 0.95, G.clouds(6, 161, 6)) * 0.38
        dark = np.clip(wetline + blotch + blow * 0.6 + split * 0.7, 0, 0.8)[..., None]
        color = color * (1 - dark) + G.rgb("#564F45") * dark
        soil = np.clip(joint + broken * 0.35 + heap * 0.95 + drift * 0.12, 0, 1)[..., None]
        color = color * (1 - soil) + G.rgb("#54493B") * ((0.6 + 0.6 * crumb) * (0.65 + 0.35 * crown))[..., None] * soil
        moss = (joint * smooth(0.1, 0.6, G.clouds(9, 163, 4)))[..., None] * 0.65
        return color * (1 - moss) + G.rgb("#4B4D38") * moss, 0.9 + 0.04 * lost

    return dict(pile=pile, bed=bed, finish=finish, target="#827C72", sat=0.25, grime=0.35, step=1, pool=0.10, murk=0.6, water="#4A463F")
