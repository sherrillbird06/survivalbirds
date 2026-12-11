"""Seam check for the tiling textures (environment overhaul, milestone check: "every tiling texture
wraps without a seam"). A texture tiles cleanly when the step across its wrap edge (last column to
first, last row to first) looks like a step inside it. Each row-to-row (column-to-column) step is
averaged along the row; this fails any map whose wrap step is over 1.5x its largest interior one,
on either axis. Joints drawn on the tile edge by design (slab joints, formwork lines) match the same
joints inside, or the groove walls beside them; a seam in noise stands out above every row.

Tiling: every map in assets/textures/materials/, and the road marks in assets/textures/road/ (they
repeat along the bed). The sign atlas and the stains are placed once, so they aren't checked.

    python tools/check_tiles.py        prints one line per failure, then "ok" or "N seams"
"""

import pathlib
import sys

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "textures"
LIMIT = 1.5
FLAT = 1.0  # in 0-255 steps: a map this smooth inside only needs a wrap step under FLAT


def tiling():
    yield from sorted((ROOT / "materials").glob("*.png"))
    yield from sorted((ROOT / "road").glob("Mark_*.png"))


def steps(a):
    """(largest interior, wrap) mean absolute steps between neighbouring columns, then rows."""
    inner_x = np.abs(np.diff(a, axis=1)).mean(axis=(0, 2)).max()
    wrap_x = np.abs(a[:, 0] - a[:, -1]).mean()
    inner_y = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2)).max()
    wrap_y = np.abs(a[0, :] - a[-1, :]).mean()
    return (inner_x, wrap_x), (inner_y, wrap_y)


def seams(path):
    a = np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64)
    found = []
    for axis, (inner, wrap) in zip("xy", steps(a)):
        allowed = max(inner * LIMIT, FLAT)
        if wrap > allowed:
            found.append(f"{axis}: wrap {wrap:.2f} > {allowed:.2f} (interior {inner:.2f})")
    return found


def main():
    failures = 0
    checked = 0
    for path in tiling():
        checked += 1
        for problem in seams(path):
            failures += 1
            print(f"{path.relative_to(ROOT).as_posix()} {problem}")
    print(f"{checked} textures: " + ("ok" if failures == 0 else f"{failures} seams"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
