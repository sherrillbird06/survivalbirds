"""Sculpts the outdoor zones' ground materials, each with a wet twin, and bakes them to tiling maps.

    blender -b --factory-startup --python assets/blender/scripts/build_grounds.py -- Ballast [CrushedBrick ...]

One tile is 16 studs at 2048 px (128 px a stud). Out, for each: assets/export/Zone_Kit/ground/
Ground_<Name>{,_Wet}_{Color,Normal,Roughness,Height}.png, assets/blender/Zone_Ground_<Name>.blend and
the table of its sculpted pieces, assets/blender/ground_tables/<Name>.csv. Sizes and colours come from
the photos in docs/references/zones/kit/ground (measured in its sources.md). 1 m = 3.577 studs.
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import ground_lib as G
import numpy as np

import ground_mineral as mineral
import ground_soil as soil

OUT = os.path.join(G.ROOT, "assets", "export", "Zone_Kit", "ground")
smooth = G.smoothstep


# --- Turning a bake into maps ---------------------------------------------------------------------


GROUND = {
    "RuderalMeadow": soil.ruderal_meadow,
    "DryMeadow": soil.dry_meadow,
    "Trampled": soil.trampled,
    "WetMud": soil.wet_mud,
    "SiltBank": soil.silt,
    "Ballast": mineral.ballast,
    "Cinder": mineral.cinder,
    "CrushedBrick": mineral.crushed_brick,
    "ForestLitter": soil.forest_litter,
    "DirtySand": mineral.dirty_sand,
    "OldAsphalt": mineral.old_asphalt,
    "ConcreteSlab": mineral.concrete_slab,
}
RESCULPTED = {"SiltBank"}  # water changes the shape of these, so the wet twin is its own sculpt


def toward(color, target):
    """Moves the average to `target`, keeping the variation."""
    return color * (G.rgb(target) / color.reshape(-1, 3).mean(axis=0))


def dry_maps(look, maps):
    under, rough = look["finish"](maps)
    cover = np.clip(maps["cover"], 0, 1)
    color = maps["color"] + under * (1 - cover)[..., None]  # the pass is black where the bed shows
    rough = maps["rough"] + rough * (1 - cover)
    # damp dirt settles where the sky doesn't reach; the crowns are washed
    shut = 1 - np.clip(maps["ao"], 0, 1)
    color = color * (1 - look["grime"] * smooth(0.12, 0.85, shut))[..., None]
    color = color * (1 + 0.07 * G.clouds(3, 5, 3))[..., None]
    return toward(color, look["target"]), np.clip(rough + 0.05 * shut, 0.4, 0.98), maps["normal"], maps["height"]


def wet_maps(look, color, rough, normal, height, maps):
    """Soaked: pores full of water drink the light, tops shine with a film, water lies in the low ground."""
    shut = 1 - np.clip(maps["ao"], 0, 1)
    soaked = np.clip(0.75 + 0.3 * shut + 0.1 * G.clouds(6, 15, 4), 0, 1)[..., None]
    grey = color.mean(axis=2, keepdims=True)
    deep = np.maximum(grey + (color - grey) * 1.25, 0) ** 1.18 * 0.55
    color = color * (1 - soaked) + deep * soaked
    film = 0.30 + 0.5 * (rough - 0.75) + 0.10 * G.clouds(9, 16, 4) + 0.12 * shut
    rough = np.clip(film, 0.2, 0.55)
    share = look.get("pool", 0)
    pool = np.zeros_like(height)
    if share > 0:
        broad = G.blur(height, 0.12)
        level = np.quantile(broad, share)
        pool = smooth(-0.006, 0.010, level - (broad * 0.55 + height * 0.45))
        silt = 1 + 0.08 * G.clouds(300, 17, 2) + 0.14 * G.clouds(18, 18, 5)  # what the water dropped
        water = G.rgb(look["water"]) * 0.55 * silt[..., None]
        murk = (pool * smooth(-0.01, 0.08, level - height) * look.get("murk", 0.8))[..., None]
        color = color * (1 - murk) + water * murk
        rough = rough * (1 - pool) + 0.07 * pool
        normal = G.flatten(normal, pool * 0.97)
        height = np.maximum(height, np.where(pool > 0.5, level, -9))
    normal = G.flatten(normal, np.full(pool.shape, 0.10))  # the film rounds the finest grain
    return color, rough, normal, height, pool


def write(name, look, color, rough, normal, height):
    srgb = G.cap_saturation(np.clip(G.to_srgb(color), 30 / 255, 235 / 255), look["sat"])
    srgb = np.maximum(srgb, 30 / 255)
    low, high = np.quantile(height, [0.001, 0.999])
    base = os.path.join(OUT, f"Ground_{name}_")
    normal = G.lay_back(normal)
    # the checks below are for the ground as seen; the file has the slot's tint taken back out
    tint = G.slot_tint(name)
    G.save(np.minimum(srgb / tint, 240 / 255), base + "Color.png")
    over = (srgb / tint > 240 / 255).any(axis=2).mean()
    if over > 0.02:
        print(f"[check] {name}: {over * 100:.1f}% of the map is clipped by its tint", flush=True)
    G.save(normal / 2 + 0.5, base + "Normal.png")  # OpenGL, +Y up
    G.save(rough, base + "Roughness.png")
    G.save((height - low) / (high - low), base + "Height.png")
    # checks: SHEET: BLENDER BUILD QUALITY B1 and B6, AD-1's saturation, and the wrap
    lum = srgb @ [0.2126, 0.7152, 0.0722] * 255
    blocks = lum.reshape(G.SIZE // 64, 64, G.SIZE // 64, 64).std(axis=(1, 3))
    inside = max(np.abs(np.diff(lum, axis=0)).mean(), np.abs(np.diff(lum, axis=1)).mean())
    seam = max(np.abs(lum[0] - lum[-1]).mean(), np.abs(lum[:, 0] - lum[:, -1]).mean())
    top = srgb.max(axis=2)
    quarters = G.to_linear(srgb).reshape(4, G.SIZE // 4, 4, G.SIZE // 4, 3).mean(axis=(1, 3, 4))
    print(
        f"[check] {name}: mean {G.hexed(G.to_linear(srgb).reshape(-1, 3).mean(axis=0))}, sRGB {srgb.min() * 255:.0f}-{srgb.max() * 255:.0f}, "
        f"saturation max {((top - srgb.min(axis=2)) / top).max():.2f}, lum p5/50/95 {np.percentile(lum, [5, 50, 95]).round()}, "
        f"flattest 64 px block sd {blocks.min():.1f}, seam step {seam:.1f} against {inside:.1f} inside, "
        f"4-stud patch tone spread {quarters.std() / quarters.mean() * 100:.1f}%, roughness {rough.mean():.2f}, relief {high - low:.2f} studs",
        flush=True,
    )


def build(name, wet_only=False):
    start = time.perf_counter()

    def sculpt(**how):
        G.fresh()
        rng = np.random.default_rng(sum(map(ord, name)))
        look = GROUND[name](rng, **how)
        print(f"[ground] {name}: {len(look['pile'].placed)} pieces resting, {time.perf_counter() - start:.0f} s", flush=True)
        look["pile"].build()
        maps = G.bake(look["bed"], 8 if "--draft" in sys.argv else 20, look["step"])
        print(f"[ground] {name}: baked, {time.perf_counter() - start:.0f} s", flush=True)
        return look, maps

    look, maps = sculpt()
    dry = dry_maps(look, maps)
    write(name, look, *dry)
    keep = bpy.data.objects.get("Down")
    G.bed_mesh(look["bed"], 0, G.SIZE, 0, G.SIZE, bpy.data.materials["Bed"], 4)
    if keep:
        bpy.context.scene.camera = keep
    if "--blend" in sys.argv:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(G.ROOT, "assets", "blender", f"Zone_Ground_{name}.blend"), compress=True)
    if name in RESCULPTED:
        look, maps = sculpt(wet=True)
        dry = dry_maps(look, maps)
    *wet, pool = wet_maps(look, *dry, maps)
    write(f"{name}_Wet", look, *wet)
    print(f"[ground] {name}: done, puddles {pool.mean() * 100:.0f}%, {time.perf_counter() - start:.0f} s", flush=True)


if __name__ == "__main__":
    for ground in [a for a in sys.argv[sys.argv.index("--") + 1 :] if not a.startswith("--")] or GROUND:
        build(ground)
