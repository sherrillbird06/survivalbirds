"""Checks the ground maps in assets/export/Zone_Kit/ground against Config/TerrainPalette.

    python tools/check_grounds.py [Name ...]

For every ground and its wet twin: the four files are there at 2048 px, colour stays inside 30-240,
no 64 px block is flat (standing water aside), the tile wraps, normals point up and out, and the wet
twin is darker and shinier. The meadows are judged with their slot's tint on, and ground_lib.py's tints must match the
config's. Prints one line a map set and exits 1 if anything fails.
"""

import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "assets", "export", "Zone_Kit", "ground")
SIZE = 2048
FLAT = 6.0  # least brightness spread in any 64 px block of a dry ground
STILL = 0.15  # a block this smooth is standing water, which is meant to be flat
JOIN = 1.25  # whole tiles score 0.6-1.1 (a row of clods can lie on the join), cut ones 3.8 and up
ALLOWED_FLAT = {"SiltBank_Wet": 3.5}  # smooth wet mud, approved by the owner 2026-12-22


def text(*path):
    with open(os.path.join(ROOT, *path), encoding="utf8") as file:
        return file.read()


def tints():
    """-> every ground's name and its (dry, wet) tint, plus what differs between the two scripts."""
    config = text("src", "shared", "Config", "TerrainPalette.luau")
    keep = float(re.search(r"WET_MEADOW = ([\d.]+)", config)[1])
    found = {}
    for name, base, tint in re.findall(r'name = "(\w+)",\s*base = M\.(\w+),\s*tint = (WHITE|Color3\.fromRGB\([^)]*\))', config):
        dry = np.array([255.0] * 3 if tint == "WHITE" else [float(v) for v in re.findall(r"\d+", tint.split("(")[1])]) / 255
        found[name] = (dry, dry * keep if base == "LeafyGrass" else dry)
    lib = text("assets", "blender", "scripts", "ground_lib.py")
    theirs = {n: tuple(map(int, rgb.split(","))) for n, rgb in re.findall(r'^    "(\w+)": \((\d+, \d+, \d+)\)', lib, re.M)}
    ours = {n: tuple(int(round(v * 255)) for v in dry) for n, (dry, _) in found.items() if dry.min() < 1}
    wrong = [] if theirs == ours and f"WET_MEADOW = {keep}" in lib else [f"tints differ: ground_lib {theirs}, config {ours}"]
    return found, wrong


def load(name, kind):
    path = os.path.join(MAPS, f"Ground_{name}_{kind}.png")
    if not os.path.exists(path):
        return None
    image = np.asarray(Image.open(path)).astype(float)
    return image / (65535 if image.max() > 255 else 255)


def seam(a):
    """The step across the tile's join over the largest between any two neighbouring lines inside it."""
    down, across = np.abs(np.diff(a, axis=0)).mean(axis=1), np.abs(np.diff(a, axis=1)).mean(axis=0)
    return max(np.abs(a[0] - a[-1]).mean() / down.max(), np.abs(a[:, 0] - a[:, -1]).mean() / across.max())


def check(name, tint):
    maps = {kind: load(name, kind) for kind in ("Color", "Normal", "Roughness", "Height")}
    wrong = [f"no {kind} map" for kind, a in maps.items() if a is None]
    if wrong:
        return name, wrong, None
    wrong = [f"{kind} is {a.shape[1]}x{a.shape[0]}" for kind, a in maps.items() if a.shape[:2] != (SIZE, SIZE)]
    if wrong:
        return name, wrong, None
    color = maps["Color"][..., :3]
    if color.min() < 29.5 / 255 or color.max() > 240.5 / 255:
        wrong.append(f"colour {color.min() * 255:.0f}-{color.max() * 255:.0f}, outside 30-240")
    lum = (color * tint) @ [0.2126, 0.7152, 0.0722] * 255
    n = SIZE // 64
    shine = maps["Roughness"] if maps["Roughness"].ndim == 2 else maps["Roughness"][..., 0]
    dry = shine.reshape(n, 64, n, 64).mean(axis=(1, 3)) > STILL
    flat = lum.reshape(n, 64, n, 64).std(axis=(1, 3))[dry].min()
    joins = max(seam(lum), seam(maps["Height"] if maps["Height"].ndim == 2 else maps["Height"][..., 0]))
    if joins > JOIN:
        wrong.append(f"the join shows: {joins:.2f} times the largest step inside")
    normal = maps["Normal"][..., :3] * 2 - 1
    if abs(np.linalg.norm(normal, axis=2).mean() - 1) > 0.03 or normal[..., 2].min() < -0.02 or np.abs(normal[..., :2].mean(axis=(0, 1))).max() > 0.03:
        wrong.append("normals are off: not unit length, facing down, or leaning one way")
    # how much a tile stands out when repeated: brightness left after blurring to about 2 studs
    broad = lum.reshape(8, SIZE // 8, 8, SIZE // 8).mean(axis=(1, 3))
    rough = shine.mean()
    return name, wrong, dict(lum=lum.mean(), flat=flat, join=joins, patch=broad.std() / broad.mean() * 100, rough=rough)


def main():
    found, wrong = tints()
    asked = sys.argv[1:] or list(found)
    jobs = [(name + twin, found[name][i]) for name in asked for i, twin in enumerate(("", "_Wet"))]
    bad = len(wrong)
    print("\n".join(wrong), end="\n" if wrong else "")
    with ProcessPoolExecutor(2) as pool:  # two at a time: other work shares this computer
        results = {name: (problems, look) for name, problems, look in pool.map(check, *zip(*jobs))}
    for name in asked:
        dry, wet = results[name][1], results[name + "_Wet"][1]
        # the same grain on darker ground spreads less, so the wet twin's limit falls with its brightness
        for twin, look in ((name, dry), (name + "_Wet", wet)):
            least = ALLOWED_FLAT.get(twin, FLAT * (look["lum"] / dry["lum"] if look and dry else 1))
            if look and look["flat"] < least:
                results[twin][0].append(f"a 64 px block has a spread of only {look['flat']:.1f}, under {least:.1f}")
        if dry and wet and not (wet["lum"] < dry["lum"] and wet["rough"] < dry["rough"]):
            results[name + "_Wet"][0].append("not darker and shinier than the dry one")
    for name, (problems, look) in results.items():
        bad += len(problems)
        shown = look and "brightness {lum:5.1f}  flattest {flat:4.1f}  join {join:.2f}  2-stud patches {patch:4.1f}%  roughness {rough:.2f}".format(**look)
        print(f"{'FAIL' if problems else 'ok  '} {name:18} {shown or ''} {'; '.join(problems)}")
    print(f"{len(found)} grounds in the palette, {len(jobs)} map sets checked, {bad} problems")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
