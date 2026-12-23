"""The plant parts no scan covers, sculpted here and rendered flat: burdock burrs, pine shoots, birch bark.

    blender -b --factory-startup --python assets/blender/scripts/bake_plant_parts.py

Out: build/plants/parts.npz, read by make_plant_atlas.py. Each part is colour (sRGB), alpha, slopes, roughness.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import plant_lib as P
import sheet_lib as S
from mathutils import Vector

OUT = os.path.join(S.ROOT, "build", "plants", "parts.npz")
PX = 256  # pixels a stud on this sheet


def burrs(atlas, rng):
    """Hooked bracts round a ball. `Burr` keeps its fringe; `BurrSkin` fills its whole cell."""
    leafy = atlas.paint
    tones = ["#6E5B3F", "#7F6B4B", "#584731", "#8A7856"]
    hooks = [
        P.dense_stalk(f"Hook{i}", leafy, [(0, 0, 0), (0, 0.55, 0.10), (0.03, 0.9, 0.22), (0.16, 1.0, 0.30)], [0.075, 0.05, 0.025, 0.012], tone, i, 5)
        for i, tone in enumerate(tones)
    ]
    atlas.cell("Burr", 0.0, 0.0, 1.0, 1.0)
    for _ in range(620):  # rings from the rim inward, so the middle lies on top
        r = 0.36 * math.sqrt(rng.random())
        a = rng.uniform(0, math.tau)
        at = (r * math.cos(a), 0.5 + r * math.sin(a), 0.22 - 1.4 * r * r)
        atlas.lay("Burr", hooks[rng.integers(4)], at, a - math.pi / 2 + rng.normal(0, 0.25), 0.13, (rng.normal(0, 0.2), 0))
    atlas.cell("BurrSkin", 1.0, 0.0, 1.0, 1.0)
    for _ in range(1500):
        at = (rng.uniform(-0.47, 0.47), rng.uniform(0.0, 0.93), rng.uniform(0, 0.1))
        atlas.lay("BurrSkin", hooks[rng.integers(4)], at, rng.uniform(0, math.tau), 0.10, (rng.normal(0, 0.3), 0))


def pine(atlas, rng):
    """Shoots of paired needles: a leader and one or two side shoots, thinner toward the old wood."""
    leafy = atlas.paint
    needles = [
        P.dense_stalk(f"Needle{k}", leafy, [(0, 0, 0), (0.02, 0.5, 0.03), (0.06, 1, 0)], [0.020, 0.020, 0.007], tone, k, 5, rough=0.55)
        for k, tone in enumerate(["#3F4B34", "#4A5539", "#36422F", "#56603C", "#7A6040"])
    ]
    for i in range(3):
        cell = f"Pine{i}"
        atlas.cell(cell, 2.3 + i * 1.85, 0.0, 1.5, 2.2)
        shoots = [((0.0, 0.0), 0.0, 1.78)]
        shoots += [((0.02 * s, 0.35 + 0.22 * n), s * rng.uniform(0.45, 0.7), rng.uniform(0.75, 1.0)) for n, s in enumerate((1, -1)[: 1 + i % 2 + (i == 2)])]
        for n, (root, lean, long) in enumerate(shoots):
            way = Vector((math.sin(lean), math.cos(lean), 0))
            bend = rng.uniform(-0.12, 0.12)
            path = [Vector((*root, 0.02 * n)) + way * long * t + Vector((bend * t * t, 0, 0)) for t in np.linspace(0, 1, 9)]
            atlas.lay(cell, P.dense_stalk(f"{cell}_{n}", leafy, path, np.linspace(0.04, 0.022, 9) * (1 if n == 0 else 0.75), "#6E5A44", n))
            count = int(330 * long)
            for k in range(count):
                t = 0.10 + 0.9 * (k / count) ** 0.85
                at = path[min(7, int(t * 8))].lerp(path[min(8, int(t * 8) + 1)], t * 8 % 1 if t < 1 else 1)
                side = 1 if k % 2 else -1
                turn = lean + side * rng.uniform(0.12, 1.15) * (1 - 0.5 * t)
                pick = needles[rng.choice(5, p=[0.30, 0.30, 0.22, 0.14, 0.04])]
                atlas.lay(cell, pick, (at.x, at.y, rng.uniform(0, 0.1) + 0.02 * n), -turn, rng.uniform(0.28, 0.42), (rng.normal(0, 0.2), 0))


def grain(rng, h, w, across, up):
    """Wrapping noise stretched along one axis (higher number = longer that way)."""
    spectrum = np.fft.fft2(rng.normal(size=(h, w)))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    out = np.real(np.fft.ifft2(spectrum * np.exp(-((fx * across) ** 2) - (fy * up) ** 2)))
    return out / out.std()


def birch_bark(h, w, seed, studs_up, studs_round, scars):
    """Chalk white with fine dashes round it, papery curls, grey algae, and dark brows where limbs were."""
    rng = np.random.default_rng(seed)
    fine, mid, wide = grain(rng, h, w, 7, 7), grain(rng, h, w, 30, 30), grain(rng, h, w, 120, 200)
    dash = S.smoothstep(1.5, 2.1, grain(rng, h, w, 60, 5)) * S.smoothstep(-0.6, 0.6, mid)
    peel = grain(rng, h, w, 200, 12)
    y, x = np.mgrid[0:h, 0:w]
    scar, brow = np.zeros((h, w)), np.zeros((h, w))
    for _ in range(scars):
        cy, cx, size = rng.integers(0, h), rng.integers(0, w), rng.uniform(0.22, 0.55)
        dy = ((y - cy + h / 2) % h - h / 2) / h * studs_up / size
        dx = ((x - cx + w / 2) % w - w / 2) / w * studs_round / size
        rag = mid * 0.10 + fine * 0.07
        arms = np.abs(dy - 0.55 * np.abs(dx) ** 1.3 + 0.1) * 3.2 + np.maximum(np.abs(dx) - 0.75, 0) * 2.5  # two arms sweeping down
        brow = np.maximum(brow, S.smoothstep(0.62, 0.2, arms + rag * 1.6) * rng.uniform(0.5, 0.95))
        scar = np.maximum(scar, S.smoothstep(0.36, 0.2, np.hypot(dx * 0.9, (dy - 0.05) * 1.5) + rag * 0.6))
    crack = S.smoothstep(1.5, 2.3, grain(rng, h, w, 9, 90)) * 0.3
    dark = np.clip(np.maximum.reduce([dash * 0.75, scar, brow, crack]), 0, 1)[..., None]
    tone = S.rgb("#C6C1B5") * (1 + 0.07 * fine + 0.07 * peel + 0.10 * wide)[..., None]
    algae = S.smoothstep(0.2, 1.8, grain(rng, h, w, 90, 260) + 0.3 * mid)[..., None] * 0.55
    tone = tone * (1 - algae) + S.rgb("#86816F") * (1 + 0.1 * fine)[..., None] * algae
    tone = tone * (1 - dark) + S.rgb("#332E29") * (1 + 0.25 * fine)[..., None] * dark
    height = peel * 0.006 + fine * 0.003 - dash * 0.008 + scar * 0.03 * (1 + 0.4 * mid) - crack * 0.02
    return S.to_srgb(np.clip(tone, 0, 1)), height, np.clip(0.70 + 0.2 * dark[..., 0] + 0.03 * fine, 0, 1)


def old_foot(h, w, seed):
    """The black furrowed foot of an old birch, breaking up into white bark over its top half."""
    rng = np.random.default_rng(seed)
    diff, disp, rough = (S.scan("bark_willow", k) for k in ("diff", "disp", "rough"))
    fade = S.smoothstep(0, 60, np.arange(w))

    def lap(a):  # laps its own edge, so the strip closes round the trunk
        f = fade if a.ndim == 2 else fade[:, None]
        return a[:h, :w] * f + a[:h, w : 2 * w] * (1 - f)

    diff, disp, rough = lap(diff), lap(disp), lap(rough)
    white, relief, gloss = birch_bark(h, w, seed + 1, 7.4, 5.4, 9)
    up = 1 - np.arange(h)[:, None] / h
    edge = 0.16 * grain(rng, h, w, 34, 130) + 0.07 * grain(rng, h, w, 12, 40) + 0.35 * (disp - disp.mean()) / disp.std() * 0.3
    turned = S.smoothstep(-0.04, 0.05, up - 0.52 + edge)
    t = turned[..., None]
    dark = S.grade(diff, "#4C4740", 0.45, 1.15)
    return dark * (1 - t) + white * t, (disp * 0.16) * (1 - turned) + (relief + 0.10) * turned, rough * (1 - turned) + gloss * turned


def main():
    rng = np.random.default_rng(11)
    atlas = P.Atlas("Parts", 2048, 8.0)
    burrs(atlas, rng)
    pine(atlas, rng)
    color, rough, height, alpha = S.render_sheet(8.0, 8.0, 2048)
    solid = alpha > 0.5
    height = np.where(solid, height, 0)
    dx, dy = S.slopes(height, 1 / PX)
    out = {}

    def keep(name, srgb, a, sx, sy, gloss):
        for kind, value in (("color", srgb), ("alpha", a), ("dx", sx), ("dy", sy), ("rough", gloss)):
            out[f"{name}.{kind}"] = np.asarray(value, np.float32)

    color = S.bleed(S.to_srgb(color), alpha)
    for name in atlas.cells:
        r0, r1, c0, c1 = atlas.shape(name)
        cut = np.s_[r0:r1, c0:c1]
        keep(name, color[cut], alpha[cut], np.where(solid, dx, 0)[cut], np.where(solid, dy, 0)[cut], rough[cut])
    for name, (srgb, relief, gloss), px in (
        ("BirchBark", birch_bark(2048, 384, 31, 22.0, 5.0, 46), 2048 / 22),
        ("OldBark", old_foot(960, 384, 32), 960 / 7.4),
    ):
        sx, sy = S.slopes(relief, 1 / px)
        keep(name, srgb, np.ones(relief.shape), sx, sy, gloss)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez(OUT, **out)
    print(f"[parts] {len(out) // 5} parts -> {OUT}")


if __name__ == "__main__":
    main()
