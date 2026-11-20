"""Merges the colliders in the generated building layouts, losslessly.

    python scripts/merge_colliders.py

The Blender builders write one collider per wall strip, step, slab and piece of furniture, so a
house carries 60-110 invisible boxes and a walk-up as many as 160. Two axis-aligned boxes of the same
building whose union is itself a box (they match on two axes and touch or overlap on the third)
become one box covering exactly the same space. Repeated until nothing more joins. Boxes that are
pitched or turned are left alone. Rewrites the COLLIDERS table of each layout in place; run it after
regenerating any layout (and then StyLua).
"""

import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LAYOUTS = [
    "src/shared/Config/TownLayout.luau",
    "src/shared/Config/CityBuildingsLayout.luau",
    "src/shared/Config/DistrictLayout.luau",
    "src/shared/Config/MilitaryLayout.luau",
]
EPS = 0.02

NUM = r"([-\d.e]+)"
VEC = r"Vector3\.new\(\s*" + NUM + r",\s*" + NUM + r",\s*" + NUM + r"\s*\)"
ENTRY = re.compile(
    r"\{\s*asset = \"(\w+)\",\s*position = " + VEC + r",\s*size = " + VEC
    + r"((?:,\s*(?:pitch|yaw) = [-\d.e]+)*),?\s*\}",
    re.S,
)


def merge(boxes):
    """boxes: list of [lo(3), hi(3)]; joins pairs whose union is a box until none join."""
    changed = True
    while changed:
        changed = False
        boxes.sort(key=lambda b: (b[0][0], b[0][1], b[0][2]))
        out = []
        used = [False] * len(boxes)
        for i, a in enumerate(boxes):
            if used[i]:
                continue
            lo, hi = list(a[0]), list(a[1])
            for j in range(i + 1, len(boxes)):
                if used[j]:
                    continue
                b = boxes[j]
                for axis in range(3):
                    others = [k for k in range(3) if k != axis]
                    if all(abs(lo[k] - b[0][k]) < EPS and abs(hi[k] - b[1][k]) < EPS for k in others):
                        if b[0][axis] <= hi[axis] + EPS and b[1][axis] >= lo[axis] - EPS:
                            lo[axis] = min(lo[axis], b[0][axis])
                            hi[axis] = max(hi[axis], b[1][axis])
                            used[j] = True
                            changed = True
                            break
            out.append([lo, hi])
        boxes = out
    return boxes


def fmt(v):
    return "0" if abs(v) < 5e-4 else f"{v:.3f}"


def vec(v):
    return f"Vector3.new({fmt(v[0])}, {fmt(v[1])}, {fmt(v[2])})"


def process(path):
    text = open(path, encoding="utf-8").read()
    start = re.search(r"Layout\.COLLIDERS =\s*table\.freeze\(\{", text).end()
    body_start = text.index("\n", start) + 1
    end = text.index("} :: {", body_start)
    body = text[body_start:end]
    plain, kept = {}, []
    for m in ENTRY.finditer(body):
        asset = m.group(1)
        p = [float(m.group(k)) for k in (2, 3, 4)]
        s = [float(m.group(k)) for k in (5, 6, 7)]
        extra = m.group(8).strip().strip(",").strip()
        if extra:  # pitched or turned: kept as it is
            kept.append(f'\t{{ asset = "{asset}", position = {vec(p)}, size = {vec(s)}, {extra} }},')
            continue
        plain.setdefault(asset, []).append([[p[k] - s[k] / 2 for k in range(3)], [p[k] + s[k] / 2 for k in range(3)]])
    before = sum(len(v) for v in plain.values()) + len(kept)
    lines = []
    for asset in sorted(plain):
        for lo, hi in merge(plain[asset]):
            c = [(lo[k] + hi[k]) / 2 for k in range(3)]
            size = [hi[k] - lo[k] for k in range(3)]
            lines.append(f'\t{{ asset = "{asset}", position = {vec(c)}, size = {vec(size)} }},')
    lines += kept
    text = text[:body_start] + "\n".join(lines) + "\n" + text[end:]
    open(path, "w", encoding="utf-8", newline="\n").write(text)
    print(f"{os.path.basename(path)}: {before} -> {len(lines)} colliders")


if __name__ == "__main__":
    for rel in sys.argv[1:] or LAYOUTS:
        process(os.path.join(ROOT, rel))
