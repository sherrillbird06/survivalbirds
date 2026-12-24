"""The carved window surround (nalichnik) of the Tomsk photo, drawn as SVG (carving method steps 1-2,
SHEET: LOG TERRACE HOUSE).

Traced from the front-on crop tools/rectify_surround.py makes of the ground-floor window in
docs/references/suburbs/4-two-storey-log-row-tomsk.jpg. Units: "photo studs", x from the opening's
centre, y up from the glass bottom; the builder scales the whole surround by SCALE so the photo's
glazing lands on the game's opening (3.6 x 6.2 studs with its frame inside). Mirror-symmetric parts
are drawn as one half and mirrored.

Each piece is one SVG path: the outline, then every through-hole as its own subpath (fill-rule
evenodd), so Blender's curve import fills the board and cuts the holes. Holes under 0.25 studs
are not drawn here; they go in the normal map (FINE_HOLES lists them for the texture pass).

    python carving_svg.py <out_dir>
"""

import json
import math
import os
import sys

SCALE = 0.93
U = 100.0  # svg units per photo stud


def mirror(pts):
    return [(-x, y) for x, y in pts]


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def bez(p0, p1, p2, p3, n=6):
    out = []
    for i in range(n + 1):
        t = i / n
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t ** 2
        d = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def at(shape, x, y, s=1.0, flip=False):
    return [((-px if flip else px) * s + x, py * s + y) for px, py in shape]


# --- hole shapes (centred on 0,0) -------------------------------------------------------------
Y_HOLE = [(-0.18, 0.16), (-0.09, 0.16), (0.0, 0.03), (0.09, 0.16), (0.18, 0.16), (0.045, -0.05), (0.045, -0.17),
          (-0.045, -0.17), (-0.045, -0.05)]
BOWTIE = [(-0.17, 0.10), (0.0, 0.02), (0.17, 0.10), (0.17, -0.10), (0.0, -0.02), (-0.17, -0.10)]
X_HOLE = [(0.0, 0.05), (0.11, 0.17), (0.17, 0.11), (0.05, 0.0), (0.17, -0.11), (0.11, -0.17), (0.0, -0.05),
          (-0.11, -0.17), (-0.17, -0.11), (-0.05, 0.0), (-0.17, 0.11), (-0.11, 0.17)]
# C scroll (crescent), opening to the right, ~0.3 x 0.36
CRESCENT = arc(0.0, 0.0, 0.18, math.radians(60), math.radians(300), 5) + list(reversed(arc(0.05, 0.0, 0.10, math.radians(70), math.radians(290), 3)))
TEAR = [(0.0, 0.17)] + [(0.1 * math.cos(a), -0.03 + 0.1 * math.sin(a)) for a in [math.radians(d) for d in range(30, -211, -48)]]
COMMA = arc(0.0, 0.0, 0.1, math.radians(90), math.radians(-200), 5) + [(-0.2, 0.18), (-0.05, 0.12)]
DIAMOND = [(0.0, 0.17), (0.15, 0.0), (0.0, -0.17), (-0.15, 0.0)]
VHOLE = [(-0.17, 0.12), (-0.08, 0.12), (0.0, 0.0), (0.08, 0.12), (0.17, 0.12), (0.0, -0.13)]
DOT = [(0.065 * math.cos(a), 0.065 * math.sin(a)) for a in [k * math.pi / 3 for k in range(6)]]
LEAF = bez((0.0, -0.2), (0.16, -0.08), (0.12, 0.12), (0.0, 0.22), 4) + bez((0.0, 0.22), (-0.06, 0.08), (-0.08, -0.08), (0.0, -0.2), 4)[1:-1]
OVAL = [(0.08 * math.cos(a), 0.13 * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]]


def frieze():
    """The fretwork panel between the end blocks: 3 rows (Y arrows, bow-ties, X crosses)."""
    outline = [(-2.15, 7.0), (2.15, 7.0), (2.15, 8.5), (-2.15, 8.5)]
    holes, fine = [], []
    for k in range(8):
        x = -1.75 + 0.5 * k
        holes.append(at(Y_HOLE, x, 8.13))
        holes.append(at(X_HOLE, x, 7.33))
        # the photo's drilled dots between the motifs (review round 2: "typed letters" without them)
        if k < 7:
            holes.append(at(DOT, x + 0.25, 8.13))
            holes.append(at(DOT, x + 0.25, 7.33))
    for k in range(7):
        x = -1.5 + 0.5 * k
        holes.append(at(BOWTIE, x, 7.73))
        holes.append(at(DOT, x - 0.25, 7.73))
    holes.append(at(DOT, 1.75, 7.73))
    return outline, holes, fine


def crown():
    """The crest on the cornice (photo crop ref_crown): a pierced board rising in a broad arch to
    about 1.05 photo studs over the cornice, low shoulders, and a scrolled horn at each end; leaf,
    comma and dot holes all over it (review round 2: the first crest read as a dark collapsed
    shape)."""
    b = 8.95
    half = [(0.0, b + 1.05)]
    half += bez((0.0, b + 1.05), (0.55, b + 1.05), (1.15, b + 0.95), (1.55, b + 0.62), 6)[1:]  # the arch
    half += bez((1.55, b + 0.62), (1.7, b + 0.5), (1.85, b + 0.36), (2.05, b + 0.34), 3)[1:]  # shoulder
    half += bez((2.05, b + 0.34), (2.25, b + 0.33), (2.3, b + 0.5), (2.42, b + 0.62), 3)[1:]  # horn rises
    half += bez((2.42, b + 0.62), (2.6, b + 0.6), (2.62, b + 0.28), (2.5, b + 0.18), 4)[1:]  # horn curls
    half += [(2.5, b)]
    right = half
    outline = list(reversed(mirror(half)))[:-1] + right[:]
    # outline runs left base -> peak -> right base; close along the base
    outline = [p for i, p in enumerate(outline) if i == 0 or p != outline[i - 1]]
    holes = [at(LEAF, 0.0, b + 0.62, 1.1)]
    for flip in (False, True):
        s = -1 if flip else 1
        holes.append(at(COMMA, s * 0.42, b + 0.72, 1.0, flip))
        holes.append(at(LEAF, s * 0.38, b + 0.3, 0.8))
        holes.append(at(COMMA, s * 0.85, b + 0.55, 1.0, not flip))
        holes.append(at(LEAF, s * 1.25, b + 0.42, 0.75))
        holes.append(at(COMMA, s * 1.7, b + 0.2, 0.75, flip))
        holes.append(at(DOT, s * 0.68, b + 0.92))
        holes.append(at(DOT, s * 1.05, b + 0.78))
        holes.append(at(DOT, s * 0.82, b + 0.22))
        holes.append(at(DOT, s * 1.45, b + 0.18))
        holes.append(at(DOT, s * 2.36, b + 0.36))
    return outline, holes, []


def apron():
    """The panel under the sill (photo crop ref_apron): dense interlaced scroll lace, paired C
    scrolls with a leaf between each pair and dots in the gaps."""
    outline = [(-2.15, -1.68), (2.15, -1.68), (2.15, -1.02), (-2.15, -1.02)]
    holes, fine = [], []
    for k in range(8):
        x = -1.84 + 0.525 * k
        holes.append(at(CRESCENT, x - 0.11, -1.35, 0.8))
        holes.append(at(CRESCENT, x + 0.11, -1.35, 0.8, flip=True))
        if k < 7:
            holes.append(at(LEAF, x + 0.2625, -1.35, 0.72))
            holes.append(at(DOT, x + 0.2625, -1.12))
            holes.append(at(DOT, x + 0.2625, -1.58))
    return outline, holes, fine


def ear():
    """The pierced side ear outside each frieze end block (ref_crown, both sides): a narrow board
    with a scalloped outer edge and a chain of oval holes."""
    pts = [(2.62, 7.0), (2.62, 8.5)]
    for k in range(5):
        y0 = 8.5 - 0.3 * k
        pts += bez((2.62 + 0.02, y0), (3.08, y0 - 0.02), (3.08, y0 - 0.28), (2.66, y0 - 0.3), 3)[1:]
    holes = [at(OVAL, 2.78, 8.35 - 0.3 * k, 0.75) for k in range(5)]
    return pts, holes, []


def ear_low():
    """The S scroll ear on each post's outer side by the sill (ref_apron, left)."""
    pts = [(2.75, -0.95), (2.75, 1.4)]
    pts += bez((2.75, 1.4), (3.15, 1.3), (3.2, 0.95), (2.95, 0.75), 4)[1:]
    pts += bez((2.95, 0.75), (3.25, 0.45), (3.25, -0.2), (2.95, -0.4), 5)[1:]
    pts += bez((2.95, -0.4), (3.15, -0.6), (3.1, -0.9), (2.8, -0.95), 4)[1:]
    holes = [at(OVAL, 2.93, 1.05, 0.8), at(LEAF, 2.96, 0.2, 0.8), at(DOT, 2.92, -0.65)]
    return pts, holes, []


def pendant():
    """The scrolled bracket hanging from the middle of the apron: two thin arms curling out and a
    centre drop, as in the photo."""
    half = [(0.0, -1.75), (0.98, -1.75)]
    half += bez((0.98, -1.75), (1.02, -1.86), (0.92, -1.95), (0.82, -1.9), 4)[1:]  # arm tip curl
    half += bez((0.82, -1.9), (0.7, -1.86), (0.55, -1.86), (0.42, -1.92), 4)[1:]
    half += bez((0.42, -1.92), (0.3, -1.98), (0.2, -2.0), (0.14, -2.06), 3)[1:]
    half += bez((0.14, -2.06), (0.12, -2.16), (0.06, -2.24), (0.0, -2.28), 3)[1:]
    right = half
    left = mirror(half)
    outline = right + list(reversed(left))[1:-1]
    holes = [at(TEAR, 0.0, -1.93, 0.8)]
    for flip in (False, True):
        s = -1 if flip else 1
        holes.append(at(DIAMOND, s * 0.62, -1.81, 0.42))
    return outline, holes, [(0.3, -1.82, 0.04), (-0.3, -1.82, 0.04)]


def rosette():
    """Applied quatrefoil (end blocks of the frieze and apron, the post blocks): 4 lobes."""
    pts = []
    for k in range(4):
        a = k * math.pi / 2
        cx, cy = 0.1 * math.cos(a), 0.1 * math.sin(a)
        pts += arc(cx, cy, 0.09, a - math.radians(100), a + math.radians(100), 2)
    return pts, [], []


def post_cross():
    """The X carving on the square block of each post."""
    return [(x * 1.2, y * 1.2) for x, y in X_HOLE], [], []


def console():
    """The scroll bracket at the top of each post, seen from the side (extruded across)."""
    pts = [(0.0, 6.2), (0.0, 6.95)]
    pts += bez((0.0, 6.95), (0.3, 6.95), (0.42, 6.85), (0.38, 6.7), 4)[1:]
    pts += bez((0.38, 6.7), (0.34, 6.55), (0.18, 6.58), (0.2, 6.48), 3)[1:]
    pts += bez((0.2, 6.48), (0.22, 6.35), (0.1, 6.25), (0.0, 6.2), 3)[1:-1]
    return pts, [], []


PIECES = {
    "frieze": frieze,
    "crown": crown,
    "apron": apron,
    "pendant": pendant,
    "rosette": rosette,
    "post_cross": post_cross,
    "console": console,
    "ear": ear,
    "ear_low": ear_low,
}


def poly_area(pts):
    return 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])))


def min_size(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(max(xs) - min(xs), max(ys) - min(ys))


def path_d(loops):
    d = []
    for loop in loops:
        d.append("M " + " L ".join(f"{x * U:.2f},{-y * U:.2f}" for x, y in loop) + " Z")
    return " ".join(d)


def write(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    meta = {}
    for name, fn in PIECES.items():
        outline, holes, fine = fn()
        xs = [p[0] for p in outline]
        ys = [p[1] for p in outline]
        pad = 0.2
        vb = (min(xs) - pad, -(max(ys) + pad), max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb[0] * U:.1f} {vb[1] * U:.1f} {vb[2] * U:.1f} {vb[3] * U:.1f}">\n'
               f'  <!-- {name}: traced from the rectified Tomsk crop; units 1/100 photo stud; y up = -svg y -->\n'
               f'  <path fill-rule="evenodd" fill="#d8cdb0" stroke="none" d="{path_d([outline] + holes)}"/>\n</svg>\n')
        with open(os.path.join(out_dir, f"surround_{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(svg)
        meta[name] = {
            "bounds": [min(xs), min(ys), max(xs), max(ys)],
            "holes": len(holes),
            "smallest_hole": round(min((min_size(h) for h in holes), default=0.0), 3),
            "fine_holes": fine,
        }
    with open(os.path.join(out_dir, "surround.json"), "w", encoding="utf-8") as fh:
        json.dump({"scale": SCALE, "pieces": meta}, fh, indent=1)
    return meta


if __name__ == "__main__":
    m = write(sys.argv[1] if len(sys.argv) > 1 else "assets/blender/carving")
    for k, v in m.items():
        print(k, v["bounds"], "holes", v["holes"], "smallest", v["smallest_hole"])
