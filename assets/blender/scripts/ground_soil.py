"""Mud, soil and dead plants for build_grounds.py: each function sculpts one ground and returns its look."""

import math

import ground_lib as G
import numpy as np
from ground_lib import broken_ground, pick, strew, table

smooth = G.smoothstep


from ground_mineral import lumps, rubble_lump, stone_paint, streaks


# --- Silt bank -------------------------------------------------------------------------------


def flake(name, seed, material):
    """A skin of dried silt that has let go of its plate and rolled up."""
    rng = np.random.default_rng(seed)
    curl, roll, verts, faces, rows, cols = rng.uniform(0.5, 1.3), rng.uniform(0, math.tau), [], [], 10, 40
    outline = [1 + 0.28 * math.sin(2 * a + seed) + 0.16 * math.sin(5 * a + seed * 2) + 0.07 * math.sin(11 * a + seed * 3) for a in np.linspace(0, math.tau, cols, endpoint=False)]
    for layer in (0.0, -0.05):
        for r in range(rows + 1):
            for c in range(cols):
                a, t = math.tau * c / cols, r / rows
                x, y = t * outline[c] * math.cos(a) * 0.5, t * outline[c] * math.sin(a) * 0.38
                along = x * math.cos(roll) + y * math.sin(roll)
                verts.append((x, y, curl * along**2 + 0.25 * curl * y * y + layer))
    for r in range(rows):
        for c in range(cols):
            a, b = r * cols + c, r * cols + (c + 1) % cols
            faces.append((a, b, b + cols, a + cols))
            n = (rows + 1) * cols
            faces.append((a + n, a + cols + n, b + cols + n, b + n))
    for c in range(cols):
        a, b, n = rows * cols + c, rows * cols + (c + 1) % cols, (rows + 1) * cols
        faces.append((a, b, b + n, a + n))
    return G.mesh_from(name, verts, faces, material)


def silt_shape(wet):
    """Dried from the top down: long wide cracks first, then narrower ones that stop against them, then
    hairlines that die out half way across a plate."""
    bend = ((6, 0.30), (20, 0.10), (70, 0.028), (190, 0.008))
    first, block, _, _ = G.cells(9, 51, bend, 0.95)
    second, part, _, _ = G.cells(17, 52, bend, 0.95)
    third, _, _, _ = G.cells(34, 53, ((8, 0.26), (26, 0.09), (90, 0.022)), 0.95)
    plate = (block * 997 + part) % 7919
    luck = np.random.default_rng(54).random((7919, 4))
    rand = luck[plate]
    open_1 = 0.050 + 0.034 * G.clouds(5, 55, 3)  # half widths, studs
    open_2 = np.clip(0.024 + 0.022 * G.clouds(7, 56, 3), 0.004, 1)
    dying = smooth(-0.05, 0.55, G.clouds(9, 57, 3))
    open_3 = 0.011 * dying
    gap = np.minimum(first - np.clip(open_1, 0.014, 1), second - open_2)  # studs in from a plate's edge
    bites = G.clouds(46, 48, 4)
    gap = gap + (G.clouds(130, 49, 3) * 0.010 - np.clip(bites - 0.45, 0, 1) * 0.075) * np.exp(-np.abs(gap) / 0.09)
    hair = 1 - smooth(open_3 * 0.4, open_3 + 1e-4, third) * 1.0
    hair = np.where(open_3 > 0.002, hair, 0)
    inside = np.maximum(gap, 0)
    lift = np.exp(-inside / 0.13) * (0.022 + 0.045 * rand[..., 0])  # rims curl as the skin shrinks
    slope = G.clouds(5, 58, 2) * 0.035 + (rand[..., 1] - 0.5) * 0.07
    grit = G.clouds(480, 50, 2)
    skin = grit * 0.0050 + G.clouds(150, 59, 3) * 0.0065 + G.clouds(22, 60, 4) * 0.011
    pit_edge, pit, px, py = G.cells(120, 61)
    drop = np.random.default_rng(62).random(120 * 120)[pit]
    skin -= np.clip(1 - np.hypot(px, py) / (0.010 + 0.022 * drop), 0, 1) ** 0.6 * 0.012 * (drop > 0.45)  # old rain
    top = slope + lift + skin - hair * 0.05
    # a crack is as deep as it is wide, with a ledge where the lower bed broke later
    deep = np.clip(0.08 + 2.6 * np.where(first - open_1 < second - open_2, open_1, open_2), 0.07, 0.30)
    fall = smooth(0.0, 0.020, -gap + G.clouds(60, 63, 3) * 0.006)
    ledge = smooth(0.030, 0.045, -gap + G.clouds(40, 64, 3) * 0.010)
    dry = top - fall * deep * 0.62 - ledge * deep * 0.38 + fall * G.clouds(90, 65, 3) * 0.012
    lip = smooth(0.0, 0.022, gap)
    dry = dry - (1 - lip) * (1 - fall) * 0.012
    broad = G.clouds(3, 66, 3) * 0.05
    if not wet:
        return dry + broad, dict(gap=gap, hair=hair, rand=rand, fall=fall, lift=lift, grit=grit)
    # soaked: it swells shut, the rims slump, and only soft seams show where the cracks ran
    seam = np.exp(-((gap / 0.035) ** 2)) * np.clip(open_1 * 14, 0.2, 1)
    soft = G.blur(slope + lift * 0.4, 0.05) + G.clouds(26, 67, 4) * 0.012 + G.clouds(120, 68, 3) * 0.0035 + grit * 0.0016
    return soft - G.blur(np.maximum(fall, seam), 0.02) * 0.050 + broad * 1.3, dict(gap=gap, hair=hair, rand=rand, fall=fall, lift=lift, grit=grit)


def silt(rng, wet=False):
    paint = G.Paint("Dry silt")
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    crumb = paint.finish(paint.scaled(base, paint.ramp(paint.noise(4, 5), 0.3, 0.7, 0.82, 1.16)), 0.94)
    paint = G.Paint("Shell")
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    color = paint.mix(paint.ramp(paint.noise(3.5, 5), 0.42, 0.66), base, G.rgb("#6E6455"))
    shell = paint.finish(paint.mix(paint.ramp(paint.noise(14, 3, 7.0), 0.55, 0.7, 0, 0.8), color, G.rgb("#8C8374")), 0.6)
    paint = G.Paint("Reed")
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    reed = paint.finish(paint.scaled(base, paint.ramp(paint.noise(7, 5), 0.3, 0.7, 0.65, 1.3)), 0.85)

    rows, lumps = [], []
    for i in range(40):
        rows.append(dict(piece=f"Crumb_{i:02d}", seed=5000 + i, size=1.0, breaks=int(rng.integers(7, 13)), crisp=rng.uniform(7, 18), rough=rng.uniform(0.06, 0.14)))
        lumps.append(rubble_lump(rows[-1], crumb))
    skins = [flake(f"Flake_{i:02d}", 5100 + i, crumb) for i in range(14)]
    halves = [G.mussel(f"Mussel_{i:02d}", 5200 + i, shell) for i in range(10)]
    stems = [G.stem(f"Reed_{i:02d}", 5300 + i, reed, rng.uniform(0.05, 0.16), rng.uniform(0.010, 0.024)) for i in range(16)]
    rows += [dict(piece=m.name, seed=5100 + i) for m, i in zip(skins + halves + stems, [*range(14), *range(100, 110), *range(200, 216)])]
    table("SiltBank", rows)

    bed, parts = silt_shape(wet)
    pile = G.Pile(bed)
    beige = ["#8F877A", "#9A9284", "#847C70", "#A19888"]
    dark = ["#5E574D", "#6B6358", "#746B5F"]
    in_crack = np.clip(parts["fall"], 0.004, 1)
    on_plate = np.clip(smooth(0.04, 0.12, parts["gap"]), 0.01, 1)
    drift = np.clip(0.45 + 0.6 * G.clouds(4, 71, 3), 0.03, 1)  # the last water left them in lines

    def lay(n, meshes, size, colors, chance, tries=1, tilt=0.12, sink=(0.05, 0.3), flip=True):
        ready = [(m, G.coat(m)) for m in meshes]
        for _ in range(n):
            m, co = ready[rng.integers(len(ready))]
            s = math.exp(rng.uniform(math.log(size[0]), math.log(size[1])))
            turns = G.lying(rng, tilt, 1) if flip else [(rng.normal(0, tilt), rng.normal(0, tilt), rng.uniform(0, math.tau))]
            pile.drop(m, co, np.full(3, s), turns, G.spots(rng, tries, chance), sink=rng.uniform(*sink), color=pick(rng, colors, 0.08), age=rng.uniform(0, 1))

    lay(500 if wet else 8500, lumps, (0.02, 0.11), dark, in_crack, 1, 0.7)
    lay(1500 if wet else 5200, lumps, (0.012, 0.05), beige, on_plate * drift, 1, 0.7)
    if wet:  # worm casts, peat and washed crumbs, thickest where the water stood
        strewn = np.clip(0.55 + 0.5 * G.clouds(9, 79, 4), 0.28, 1)
        lay(13000, lumps, (0.014, 0.055), dark + ["#4A433A", "#A19888"], strewn, 1, 0.7, (0.1, 0.45))
    if not wet:
        lay(46, skins, (0.18, 0.42), ["#B3AB9B", "#A79F90", "#BDB5A6"], on_plate, 6, 0.06, (0.0, 0.05), False)
    lay(60, halves, (0.13, 0.27), ["#B9B1A2", "#A79E8E", "#C6BFB0"], on_plate * drift, 2, 0.14, (0.05, 0.35), False)
    lay(2200 if wet else 900, halves, (0.022, 0.06), ["#BDB5A6", "#A89F8F", "#CBC4B5"], drift, 1, 0.5, (0.1, 0.4))
    lay(34, stems, (0.5, 1.5), ["#7B6E5B", "#8D806B", "#6A5F50"], drift, 3, 0.02, (0.15, 0.4))
    lay(200, stems, (0.10, 0.35), ["#7B6E5B", "#8D806B", "#6A5F50"], drift, 1, 0.05, (0.1, 0.4))

    def finish(maps):
        plate = parts["rand"]
        tone = 1 + (plate[..., 2] - 0.5) * 0.17 + 0.045 * G.clouds(4, 72, 4) + 0.10 * G.clouds(46, 73, 5) + (0.13 if wet else 0.15) * parts["grit"]
        tone *= 1 - (0.0 if wet else 0.38) * smooth(0.62, 0.95, G.clouds(210, 77, 2))  # specks of peat and rot
        color = G.rgb("#8F877B") * tone[..., None]
        warm = smooth(-0.3, 0.9, G.clouds(5, 74, 4))[..., None] * 0.22
        color = color * (1 - warm) + G.rgb("#93836C") * tone[..., None] * warm
        if not wet:
            rim = np.exp(-np.maximum(parts["gap"], 0) / 0.07) * smooth(0.25, 0.9, plate[..., 0] + 0.35 * G.clouds(16, 75, 4))
            rim = (rim * (1 - parts["fall"]) * 0.75)[..., None]  # lifted rims dry first, and palest
            color = color * (1 - rim) + G.rgb("#BAB2A3") * rim
            crust = smooth(0.35, 0.6, G.clouds(5, 78, 6)) * (plate[..., 3] > 0.55) * (1 - parts["fall"])
            crust = (crust * 0.7)[..., None]  # the finest clay dried last, as a pale skin on some plates
            color = color * (1 - crust) + G.rgb("#B5AD9E") * (1 + 0.10 * parts["grit"])[..., None] * crust
            damp = np.clip(parts["fall"] * 0.85 + parts["hair"] * 0.55, 0, 0.9)[..., None]
            color = color * (1 - damp) + G.rgb("#4E463C") * damp
        rough = np.full(bed.shape, 0.9) + 0.05 * G.clouds(20, 76, 3)
        return color, rough

    return dict(pile=pile, bed=bed, finish=finish, target="#827A6E", sat=0.3, grime=0.42, step=1, pool=0.34 if wet else 0.0, murk=0.45, water="#5B5347")


# --- Plant paints --------------------------------------------------------------------------------


def dead_leaf_paint(name, rough=0.8):
    """Leaves the winter had: paler midrib, dark blotches, edges gone brown."""
    paint = G.Paint(name)
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    rib, vein, edge = paint.split(paint.attribute("Wear").outputs["Color"])
    color = paint.scaled(base, paint.ramp(paint.noise(4, 5), 0.3, 0.7, 0.68, 1.28))
    color = paint.mix(paint.math("MULTIPLY", paint.ramp(vein, 0.86, 1.0), 0.28), color, paint.scaled(base, 0.55))
    color = paint.mix(paint.math("MULTIPLY", rib, 0.45), color, paint.scaled(base, 1.7))
    color = paint.mix(paint.math("MULTIPLY", paint.ramp(paint.noise(5, 4, 9.0), 0.58, 0.68), 0.55), color, G.rgb("#33291F"))
    color = paint.mix(paint.math("MULTIPLY", edge, 0.4), color, paint.scaled(base, 0.5))
    lift = paint.math("SUBTRACT", paint.math("MULTIPLY", rib, 0.8), paint.math("MULTIPLY", paint.ramp(vein, 0.8, 1.0), 0.35))
    return paint.finish(color, rough, pores=lift, deep=0.02)


def straw_paint(name, rough=0.86):
    paint = G.Paint(name)
    base = paint.node("ShaderNodeObjectInfo").outputs["Color"]
    rib, along, tone = paint.split(paint.attribute("Wear").outputs["Color"])
    base = paint.scaled(base, paint.ramp(tone, 0.0, 1.0, 0.55, 1.45))
    color = paint.scaled(base, paint.ramp(along, 0.0, 1.0, 0.78, 1.14))
    color = paint.mix(paint.math("MULTIPLY", rib, 0.3), color, paint.scaled(base, 0.6))
    grey = paint.math("MULTIPLY", paint.ramp(paint.noise(3, 3, 5.0), 0.5, 0.7), 0.5)
    return paint.finish(paint.mix(grey, color, paint.scaled(base, 0.55)), rough)


def crumbly(seed, across=430):
    """Tone of loose soil, crumb by crumb."""
    who = G.cells(across, seed)[1]
    return 0.80 + 0.28 * np.random.default_rng(seed + 1).random(across * across)[who] + 0.13 * G.clouds(560, seed + 2, 2) + 0.12 * G.clouds(30, seed + 3, 5)


# --- Trampled ground -----------------------------------------------------------------------------


def trampled(rng):
    pebble = stone_paint("Pebble", 4, (0.8, 1.2), 0.86, dust="#665642", dusty=0.6)
    clod = stone_paint("Clod", 5, (0.75, 1.2), 0.95)
    straw = straw_paint("Straw")
    twig = stone_paint("Twig", 8, (0.6, 1.3), 0.88)
    rows, stones = lumps("Pebble", 7700, 60, rng, pebble, (6, 24), (0.02, 0.07), (6, 11))
    more, clods = lumps("Clod", 7800, 40, rng, clod, (6, 14), (0.08, 0.16))
    blades = [G.blade(f"Blade_{i:02d}", 7900 + i, straw, rng.uniform(0.03, 0.06)) for i in range(20)]
    stems = [G.stem(f"Twig_{i:02d}", 7930 + i, twig, rng.uniform(0.05, 0.18), rng.uniform(0.012, 0.028)) for i in range(16)]
    table("Trampled", rows + more + [dict(piece=m.name) for m in blades + stems])

    # packed hard and polished where feet fall, crumbling between; dished a little where heels came down
    walked = 0.25 + 0.75 * smooth(-0.6, 0.3, G.clouds(6, 171, 5))
    press = np.zeros((G.SIZE, G.SIZE))
    for across, seed in ((22, 172), (27, 173)):
        _, foot, px, py = G.cells(across, seed, ((20, 0.10),))
        luck = np.random.default_rng(seed + 50).random((across * across, 3))[foot]
        turn = luck[..., 0] * math.tau
        u, v = px * np.cos(turn) + py * np.sin(turn), -px * np.sin(turn) + py * np.cos(turn)
        r = np.hypot(u / 0.40, v / 0.20)
        r += 0.12 * G.clouds(40, seed + 60, 4)
        press -= (1 - smooth(0.35, 1.05, r)) * 0.013 * (luck[..., 1] > 0.6)
    fine = G.clouds(480, 174, 2)
    dried, _, _, _ = G.cells(30, 175, ((12, 0.2), (50, 0.06), (150, 0.015)), 0.95)
    hair = (1 - smooth(0.002, 0.012, dried)) * smooth(0.1, 0.6, G.clouds(6, 176, 4)) * walked
    coarse, crumb, crown = G.granules(330, 182)
    small, _, _ = G.granules(560, 184)
    loose = (broken_ground(177, 0.034, 0.0) + coarse * 0.8 + small * 0.5) * (1 - 0.88 * walked)
    bed = G.clouds(3, 178, 3) * 0.05 + press + loose + fine * (0.0022 + 0.004 * (1 - walked)) + G.clouds(110, 179, 3) * 0.004 - hair * 0.022
    pile = G.Pile(bed)
    greys = ["#857D71", "#9A9184", "#6B645A", "#776A5B", "#A59C8D", "#5A544C"]
    earth = ["#6A5945", "#5C4D3C", "#75634E"]
    off = np.clip(1.05 - walked, 0.06, 1)
    strew(pile, rng, 1700, stones, (0.05, 0.16), greys, None, 1, 0.3, (0.6, 0.88), tone=0.14)  # trodden in flush
    strew(pile, rng, 13000, stones, (0.016, 0.05), greys + earth, None, 1, 0.5, (0.35, 0.8), tone=0.18)
    strew(pile, rng, 9000, clods, (0.016, 0.07), earth, off, 1, 0.7, (0.1, 0.5), tone=0.12)
    strew(pile, rng, 2600, stones, (0.012, 0.03), greys, off, 1, 0.8, (0.05, 0.4), tone=0.16)
    strew(pile, rng, 900, blades, (0.10, 0.34), ["#8F8066", "#7F7159", "#A0917A", "#6A5D49"], np.clip(off + 0.1, 0, 1), 1, 0.05, (0.2, 0.7))
    strew(pile, rng, 380, stems, (0.08, 0.5), ["#5E5042", "#6F6050", "#4C4136"], np.clip(off + 0.1, 0, 1), 1, 0.04, (0.2, 0.6))

    def finish(maps):
        speck = np.random.default_rng(185).random(560 * 560)[G.cells(560, 186)[1]]
        packed = G.rgb("#6E5D48") * (0.71 + 0.58 * speck + 0.12 * fine + 0.12 * G.clouds(26, 180, 6))[..., None]
        dusty = G.rgb("#7D6950") * ((0.62 + 0.62 * crumb) * (0.68 + 0.32 * crown) * (1 + 0.1 * G.clouds(30, 181, 5)))[..., None]
        color = packed * walked[..., None] + dusty * (1 - walked[..., None])
        color *= (1 - 0.45 * hair + 5 * press)[..., None]
        return color, 0.94 - 0.10 * walked

    return dict(pile=pile, bed=bed, finish=finish, target="#62543F", sat=0.35, grime=0.42, step=1, pool=0.13, murk=0.7, water="#4A3E30")


# --- Wet mud -------------------------------------------------------------------------------------


def wet_mud(rng):
    clod = stone_paint("Clod", 5, (0.75, 1.25), 0.58)
    pebble = stone_paint("Pebble", 4, (0.8, 1.2), 0.5, dust="#51463A", dusty=0.7)
    straw = straw_paint("Straw", 0.62)
    rot = dead_leaf_paint("Rotten leaf", 0.55)
    rows, clods = lumps("Clod", 8000, 60, rng, clod, (4.5, 11), (0.08, 0.17))
    more, stones = lumps("Pebble", 8100, 30, rng, pebble, (6, 20), (0.02, 0.06), (6, 11))
    blades = [G.blade(f"Blade_{i:02d}", 8200 + i, straw, rng.uniform(0.03, 0.07)) for i in range(16)]
    leaves = [G.leaf(f"Leaf_{i:02d}", 8230 + i, rot, rng.uniform(0.45, 0.8), 0.15, 0.08) for i in range(12)]
    table("WetMud", rows + more + [dict(piece=m.name) for m in blades + leaves])

    # churned and slumped: slabs of mud shoved over one another, smeared smooth on top, their edges torn
    bed = G.clouds(4, 191, 4) * 0.07
    for across, seed, tall, lean in ((9, 192, 0.085, 0.16), (17, 193, 0.050, 0.20), (34, 194, 0.022, 0.20)):
        _, slab, px, py = G.cells(across, seed, ((across * 0.8, 1.4 / across * 3), (across * 3, 0.9 / across * 3), (across * 9, 0.3 / across * 3)), 0.95)
        luck = np.random.default_rng(seed + 50).random((across * across, 3))[slab] - 0.5
        bed += luck[..., 0] * tall * 2 + (px * luck[..., 1] + py * luck[..., 2]) * lean
    bed = G.blur(bed, 0.020)
    steep = np.hypot(np.roll(bed, -1, 0) - np.roll(bed, 1, 0), np.roll(bed, -1, 1) - np.roll(bed, 1, 1)) / (2 * G.PX)
    ledge = smooth(0.25, 0.9, G.blur(steep, 0.05))
    torn = np.clip(ledge + smooth(0.25, 0.7, G.clouds(7, 195, 5)), 0, 1)
    coarse, crumb, crown = G.granules(190, 196)
    small, _, _ = G.granules(430, 201)
    fine = G.clouds(420, 197, 2)
    smear = np.abs(G.clouds(34, 202, 4)) * 0.010 + G.clouds(110, 198, 4) * 0.004
    bed = bed + (coarse * 0.75 + small * 0.7) * torn + (smear + fine * 0.0016) * (1 - torn)
    pile = G.Pile(bed)
    earth = ["#544839", "#483D30", "#5F5242", "#3E352A", "#675948"]
    strew(pile, rng, 1100, clods, (0.09, 0.26), earth, ledge**1.5 + 0.02, 2, 0.5, (0.3, 0.65), tone=0.12)
    strew(pile, rng, 9000, clods, (0.03, 0.10), earth, np.clip(torn + 0.06, 0, 1), 1, 0.7, (0.2, 0.55), tone=0.12)
    strew(pile, rng, 12000, clods, (0.014, 0.035), earth, np.clip(torn + 0.15, 0, 1), 1, 0.8, (0.2, 0.6), tone=0.14)
    strew(pile, rng, 900, stones, (0.02, 0.09), ["#7D756A", "#8F8779", "#655E54"], None, 1, 0.4, (0.3, 0.7), tone=0.14)
    strew(pile, rng, 420, blades, (0.12, 0.40), ["#7F7159", "#6A5D49", "#8F8066"], None, 1, 0.05, (0.3, 0.8))
    strew(pile, rng, 80, leaves, (0.10, 0.22), ["#54422F", "#473828", "#63503A"], None, 1, 0.08, (0.3, 0.7))

    def finish(maps):
        tone = 1 + 0.12 * G.clouds(11, 199, 6) + 0.17 * fine + 0.10 * G.clouds(120, 200, 3)
        drying = smooth(-0.1, 0.7, G.clouds(9, 203, 6)) * (1 - 0.6 * torn)  # smeared faces lose their water first
        color = G.rgb("#483D31") * (1 - drying[..., None]) + G.rgb("#5D5142") * drying[..., None]
        loose = G.rgb("#51463A") * ((0.6 + 0.6 * crumb) * (0.6 + 0.4 * crown))[..., None]
        grit = np.random.default_rng(204).random((620 * 620, 2))[G.cells(620, 205)[1]]  # sand showing in the smears
        color = color * (0.74 + 0.52 * grit[..., :1] + 0.7 * (grit[..., 1:] > 0.97))
        color = color * (1 - torn[..., None]) + loose * torn[..., None]
        return color * tone[..., None], 0.44 + 0.22 * drying + 0.12 * torn

    return dict(pile=pile, bed=bed, finish=finish, target="#4C4236", sat=0.33, grime=0.6, step=1, pool=0.24, murk=0.65, water="#3D352B")


# --- Forest litter -------------------------------------------------------------------------------


def forest_litter(rng):
    needle = straw_paint("Needle", 0.78)
    leaf = dead_leaf_paint("Fallen leaf")
    twig = stone_paint("Twig", 8, (0.55, 1.35), 0.88)
    scale = stone_paint("Cone scale", 5, (0.6, 1.3), 0.82)
    bark = stone_paint("Bark", 4, (0.6, 1.3), 0.92, pores=0.02)
    pairs = [G.needles(f"Needles_{i:02d}", 8300 + i, needle, 0.034) for i in range(30)]
    mats = [G.bunch(f"Mat_{i:02d}", 8480 + i, pairs, int(rng.integers(7, 15)), 1.3, 1.2) for i in range(36)]
    birch = [G.leaf(f"Birch_{i:02d}", 8340 + i, leaf, rng.uniform(0.62, 0.80), 0.32, 0.16) for i in range(26)]
    aspen = [G.leaf(f"Aspen_{i:02d}", 8370 + i, leaf, rng.uniform(0.85, 1.0), 0.28, 0.06, stalk=0.35) for i in range(16)]
    oak = [G.leaf(f"Oak_{i:02d}", 8390 + i, leaf, rng.uniform(0.62, 0.75), 0.34, 0.0, 4, 0.06) for i in range(12)]
    stems = [G.stem(f"Twig_{i:02d}", 8410 + i, twig, rng.uniform(0.06, 0.2), rng.uniform(0.012, 0.030)) for i in range(20)]
    cones = [G.cone(f"Cone_{i:02d}", 8440 + i, scale) for i in range(8)]
    rows, flakes = lumps("Bark", 8460, 24, rng, bark, (14, 34), (0.05, 0.12), (7, 11))
    table("ForestLitter", rows + [dict(piece=m.name) for m in pairs + mats + birch + aspen + oak + stems + cones])

    bed = broken_ground(211, 0.05, 0.10) + np.clip(G.clouds(7, 212, 4), 0, 1) * 0.07
    pile = G.Pile(bed)
    old = ["#6B5342", "#5C4738", "#7A6150", "#4F3E32"]
    fresh = ["#8A7050", "#967A58", "#7C6447", "#9E8462"]
    brown = ["#6A5546", "#5B483C", "#7A6350", "#4C3D33", "#876C55", "#66503F"]
    ochre = ["#84704C", "#8C7955", "#756343"]
    under = np.clip(0.72 + 0.35 * G.clouds(6, 213, 4), 0.35, 1)  # thick under the pines, leaves in the hollows
    hollow = np.clip(0.5 - 0.6 * G.clouds(7, 214, 4), 0.08, 1)
    strew(pile, rng, 5200, mats, (0.18, 0.28), old, None, 1, 0.05, (0.3, 0.7), tone=0.16)
    strew(pile, rng, 1500, birch + aspen, (0.12, 0.25), brown, hollow, 2, 0.10, (0.15, 0.5), tone=0.18)
    strew(pile, rng, 900, flakes, (0.04, 0.16), ["#5A4A3E", "#6E5C4E", "#4A3D34"], under, 1, 0.3, (0.1, 0.4), tone=0.15)
    strew(pile, rng, 5200, mats, (0.17, 0.28), old + fresh, under, 1, 0.06, (0.3, 0.7), tone=0.16)
    strew(pile, rng, 420, stems, (0.25, 1.3), ["#5B4E43", "#6C5F53", "#4A3F36", "#7B6F62"], None, 3, 0.03, (0.0, 0.2), tone=0.14)
    strew(pile, rng, 1500, stems, (0.07, 0.25), ["#5B4E43", "#6C5F53", "#4A3F36"], None, 1, 0.06, (0.0, 0.3), tone=0.14)
    strew(pile, rng, 620, birch + aspen, (0.12, 0.24), brown * 3 + ochre, hollow, 3, 0.14, (0.0, 0.25), tone=0.18)
    strew(pile, rng, 120, oak, (0.22, 0.38), brown, hollow, 3, 0.10, (0.0, 0.2), tone=0.14)
    strew(pile, rng, 26, cones, (0.15, 0.22), ["#6A5545", "#5A483B", "#776252"], under, 5, 0.06, (0.05, 0.2), tone=0.1)
    strew(pile, rng, 2300, mats, (0.17, 0.27), fresh, under, 1, 0.08, (0.2, 0.6), tone=0.15)
    strew(pile, rng, 3500, pairs, (0.15, 0.27), fresh + old, None, 1, 0.12, (0.0, 0.3), tone=0.18)

    def finish(maps):
        return G.rgb("#3B2F25") * crumbly(215)[..., None], np.full(bed.shape, 0.95)

    return dict(pile=pile, bed=bed, finish=finish, target="#665340", sat=0.35, grime=0.7, step=3, pool=0.05, murk=0.6, water="#332A21")


# --- Meadows -------------------------------------------------------------------------------------


def meadow(rng, name, first, soil_color, blade_colors, green, counts, target, extra):
    """Last year's grass beaten flat by snow, combed the way it fell, with bare soil and moss between.
    Colours are as seen: build_grounds divides the slot's tint out of the finished map."""
    straw = straw_paint("Straw")
    broad = dead_leaf_paint("Weed leaf", 0.84)
    clod = stone_paint("Clod", 5, (0.75, 1.2), 0.95)
    stalk = stone_paint("Stalk", 7, (0.65, 1.25), 0.88)
    blades = [G.blade(f"Blade_{i:02d}", first + i, straw, rng.uniform(0.035, 0.075), 0.35, rng.uniform(0.04, 0.16)) for i in range(48)]
    tufts = [G.bunch(f"Tuft_{i:02d}", first + 170 + i, blades, int(rng.integers(8, 15)), 0.8) for i in range(48)]
    weeds = [G.leaf(f"Weed_{i:02d}", first + 60 + i, broad, rng.uniform(0.28, 0.6), 0.3, 0.05, 5 if i % 3 == 0 else 0, 0.3) for i in range(24)]
    stems = [G.stem(f"Stalk_{i:02d}", first + 90 + i, stalk, rng.uniform(0.03, 0.12), rng.uniform(0.010, 0.022)) for i in range(20)]
    rows, clods = lumps("Clod", first + 120, 40, rng, clod, (6, 16), (0.08, 0.16))
    table(name, rows + [dict(piece=m.name) for m in blades + tufts + weeds + stems])

    tuft = np.clip(G.clouds(14, first + 1, 3), 0, 1)
    bed = broken_ground(first + 2, 0.05, 0.06) + tuft * 0.09
    pile = G.Pile(bed)
    flow = G.clouds(4, first + 3, 3) * 3.4  # it lies in swirls round the tufts
    bare = smooth(0.25, 0.75, G.clouds(4, first + 4, 5)) * extra["bare"]
    grown = np.clip(1.0 - bare, 0.05, 1)
    strew(pile, rng, 6000, clods, (0.02, 0.10), extra["earth"], np.clip(bare + 0.15, 0, 1), 1, 0.7, (0.1, 0.5), tone=0.12)
    dull = [c for c in blade_colors["old"]]
    strew(pile, rng, counts[0], tufts, (0.20, 0.42), dull, grown, 1, 0.05, (0.3, 0.7), tone=0.16, flow=flow)
    strew(pile, rng, extra["weeds"], weeds, (0.12, 0.34), extra["leaf"], np.clip(0.4 + bare, 0, 1), 2, 0.10, (0.05, 0.4), False, 0.16)
    strew(pile, rng, counts[1], tufts, (0.18, 0.40), dull + blade_colors["pale"], grown, 1, 0.07, (0.2, 0.7), tone=0.15, flow=flow)
    alive = np.clip(grown * (0.15 + 1.1 * smooth(-0.2, 0.7, G.clouds(6, first + 5, 4))), 0.02, 1)
    strew(pile, rng, counts[2], tufts, (0.10, 0.26), green, alive, 1, 0.12, (0.2, 0.6), tone=0.15, flow=flow)
    strew(pile, rng, extra["stalks"], stems, (0.3, 1.1), blade_colors["old"], grown, 2, 0.03, (0.0, 0.3), tone=0.14)
    strew(pile, rng, counts[3], blades, (0.14, 0.36), blade_colors["pale"], grown, 1, 0.13, (0.0, 0.4), tone=0.14, flow=flow)

    def finish(maps):
        moss = (smooth(0.15, 0.6, G.clouds(9, first + 6, 5)) * extra["moss"])[..., None]
        earth = G.rgb(soil_color) * crumbly(first + 7)[..., None]
        return earth * (1 - moss) + G.rgb("#50503A") * crumbly(first + 11, 500)[..., None] * moss, np.full(bed.shape, 0.95)

    return dict(pile=pile, bed=bed, finish=finish, target=target, sat=0.35, grime=0.66, step=3, pool=0.12, murk=0.6, water="#3E382B")


def ruderal_meadow(rng):
    colors = dict(old=["#6E6449", "#5E563F", "#7A6E52", "#514A38"], pale=["#8F8465", "#9C9172", "#857A5C"])
    extra = dict(bare=0.75, earth=["#5A4D3C", "#665846", "#4C4133"], weeds=1100, leaf=["#5A4C38", "#4E4231", "#6A5A42", "#5C5A40", "#666346"], stalks=260, moss=0.6)
    return meadow(rng, "RuderalMeadow", 8600, "#4E4333", colors, ["#5F6142", "#6B6C4A", "#54563B", "#74734F"], (3200, 2600, 3600, 5000), "#605A42", extra)


def dry_meadow(rng):
    colors = dict(old=["#867558", "#75664D", "#94835F", "#645740"], pale=["#A28E72", "#AE997C", "#968266", "#B4A085"])
    extra = dict(bare=0.35, earth=["#6A5C49", "#776852", "#5A4E3E"], weeds=450, leaf=["#6E5B44", "#5E4D3A", "#7D6A50"], stalks=520, moss=0.15)
    return meadow(rng, "DryMeadow", 8900, "#5C4F3D", colors, ["#77714F", "#837C59"], (5200, 5600, 260, 12000), "#87765D", extra)
