"""Draws the road markings in three wears into assets/textures/road/.

    python assets/textures/build_road_tex.py

Every marking is a transparent PNG, Mark_<Wear>_<kind>.png, for Wear in Crisp, Faded and Gone
(docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §6.2, Markings):

- centre, dashed, edge: line marks a road piece wears as Textures on its top face. U runs along
  the road and one tile is Roads.MARK_TILE (40) studs; V spans the road's whole width, so a mark
  sits at a fixed share of the width: the double yellow centre at the middle, the dashed lane
  lines at a quarter and three quarters, the edge lines just inside each side. Seamless along U.
- stop: a stop bar, U across half the road, V along it (one tile is the whole bar).
- zebra: the crossing's bars, U across the road, V along it (one tile is the whole crossing).
- arrow: a left-turn and a straight arrow side by side, U across a lane pair, V along the road,
  pointing toward V = 0; the left turn is in the lane at U = 0 (the traveller's left).
- box: a box junction's yellow border and criss-cross hatching; one tile is the whole junction.

Paint is lost to cracks running through it, to wheels where it lies across the lanes, and to age:
Crisp is nearly whole, Faded broken and thin, Gone only ghosts of the lines. Requires Pillow and
numpy.
"""

import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "road")
rng = np.random.default_rng(23)

WHITE = np.array([214, 211, 199], dtype=np.float64)
YELLOW = np.array([204, 166, 70], dtype=np.float64)
# how much of the paint is left, and how much of it the fine flaking takes
WEARS = {
    "Crisp": {"left": 0.95, "chunks": 0.03, "flake": 0.02, "cracks": 0.25},
    "Faded": {"left": 0.72, "chunks": 0.3, "flake": 0.12, "cracks": 0.6},
    "Gone": {"left": 0.4, "chunks": 0.55, "flake": 0.3, "cracks": 0.9},
}


def fractal(h, w, beta=2.0):
    """Seamless noise in 0..1, h x w."""
    white = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    field = np.real(np.fft.ifft2(white * f ** (-beta / 2)))
    field -= field.min()
    return field / field.max()


def above(field, share, width=0.04):
    lo, hi = np.quantile(field, [max(1 - share - width / 2, 0), min(1 - share + width / 2, 1)])
    return np.clip((field - lo) / max(hi - lo, 1e-6), 0, 1)


def cracks(h, w, cells_v, cells_u, width_px, share):
    """Seamless crack lines (cell edges of a jittered grid, wandering), 1 on a crack."""
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    ys += (fractal(h, w, 2.2) - 0.5) * h / cells_v * 0.6
    xs += (fractal(h, w, 2.2) - 0.5) * w / cells_u * 0.6
    sv, su = h / cells_v, w / cells_u
    py = (np.mgrid[0:cells_v, 0:cells_u][0] + 0.5 + (rng.random((cells_v, cells_u)) - 0.5) * 0.85) * sv
    px = (np.mgrid[0:cells_v, 0:cells_u][1] + 0.5 + (rng.random((cells_v, cells_u)) - 0.5) * 0.85) * su
    cy, cx = np.floor(ys / sv).astype(int), np.floor(xs / su).astype(int)
    f1 = np.full((h, w), np.inf)
    f2 = np.full((h, w), np.inf)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny, nx = cy + dy, cx + dx
            wy, wx = ny % cells_v, nx % cells_u
            qy = py[wy, wx] + (ny - wy) // cells_v * h
            qx = px[wy, wx] + (nx - wx) // cells_u * w
            d = np.hypot(ys - qy, xs - qx)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            f1 = np.where(closer, d, f1)
    lines = np.clip(1 - (f2 - f1) / width_px, 0, 1)
    return lines * above(fractal(h, w, 1.9), share, 0.1)


def band(coord, centre, half):
    """Anti-aliased coverage of [centre - half, centre + half] along one axis, in pixels."""
    return np.clip(half + 0.5 - np.abs(coord - centre), 0, 1)


def wear_mask(h, w, wear, across_lanes=None):
    """How much paint is left at each pixel."""
    p = WEARS[wear]
    keep = p["left"] * (0.8 + 0.4 * fractal(h, w, 1.6))
    # paint comes away in flakes a few inches across, and in fine specks between
    keep *= 1 - above(fractal(h, w, 2.1), p["chunks"], 0.05)
    keep *= 1 - above(fractal(h, w, 1.2), p["flake"], 0.1)
    keep *= 1 - 0.85 * cracks(h, w, 4, 6, 3.0, p["cracks"])
    if across_lanes is not None:
        # wheels wear transverse paint where they run: two paths a lane
        tracks = np.zeros((h, w))
        for c in across_lanes:
            tracks = np.maximum(tracks, np.exp(-(((np.arange(w)[None, :] - c) / (w * 0.035)) ** 2)))
        keep *= 1 - tracks * (0.25 + 0.6 * fractal(h, w, 1.8)) * (0.3 if wear == "Crisp" else 0.9)
    return np.clip(keep, 0, 1)


def save(name, cover, color, keep):
    """cover: where paint was laid (0..1); color: (h, w, 3) or (3,); keep: wear mask."""
    os.makedirs(OUT, exist_ok=True)
    h, w = cover.shape
    rgb = np.broadcast_to(np.asarray(color, dtype=np.float64), (h, w, 3)).copy()
    grime = 0.82 + 0.18 * fractal(h, w, 2.0)
    rgb *= grime[:, :, None]
    alpha = np.clip(cover * keep, 0, 1) * 235
    image = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
    Image.fromarray(image, "RGBA").save(os.path.join(OUT, name + ".png"))
    print(name)


# --- line marks: rows are V (across the road), columns are U (along it, 40 studs a tile)
H = W = 1024
TILE = 40  # studs along the road a tile covers
REF = 36  # the road width the line sizes are drawn for
LINE = 0.42 / REF * H / 2  # half a line's width, in pixels across
ys = np.arange(H, dtype=np.float64)[:, None] * np.ones((1, W))
xs = np.ones((H, 1)) * np.arange(W, dtype=np.float64)[None, :]


def centre(wear):
    gap = 0.45 / REF * H
    cover = np.maximum(band(ys, H / 2 - gap, LINE), band(ys, H / 2 + gap, LINE))
    save(f"Mark_{wear}_centre", cover, YELLOW, wear_mask(H, W, wear))


def dashed(wear):
    dash = 12 / TILE * W  # 12 studs of paint in every 40
    on = band(xs, dash / 2, dash / 2)
    cover = np.maximum(band(ys, H * 0.25, LINE), band(ys, H * 0.75, LINE)) * on
    save(f"Mark_{wear}_dashed", cover, WHITE, wear_mask(H, W, wear))


def edge(wear):
    cover = np.maximum(band(ys, H * 0.055, LINE), band(ys, H * 0.945, LINE))
    save(f"Mark_{wear}_edge", cover, WHITE, wear_mask(H, W, wear))


def stop(wear):
    """U across half the road (1024 px), V along it: the bar fills the middle of 256 px."""
    h, w = 256, 1024
    v = np.arange(h, dtype=np.float64)[:, None] * np.ones((1, w))
    u = np.ones((h, 1)) * np.arange(w, dtype=np.float64)[None, :]
    cover = band(v, h / 2, h * 0.32) * band(u, w / 2, w / 2 - 6)
    save(f"Mark_{wear}_stop", cover, WHITE, wear_mask(h, w, wear, across_lanes=[w * 0.3, w * 0.7]))


def zebra(wear):
    """U across the road (10 bars), V along it (the bars' length)."""
    h, w = 512, 1024
    v = np.arange(h, dtype=np.float64)[:, None] * np.ones((1, w))
    u = np.ones((h, 1)) * np.arange(w, dtype=np.float64)[None, :]
    bars = 10
    pitch = w / bars
    cover = band((u % pitch), pitch * 0.5, pitch * 0.28) * band(v, h / 2, h / 2 - 14)
    lanes = [w * f for f in (0.15, 0.35, 0.65, 0.85)]
    save(f"Mark_{wear}_zebra", cover, WHITE, wear_mask(h, w, wear, across_lanes=lanes))


def arrow_shape(u, v, cu, length, width, turn):
    """A road arrow, its point at V = top, centred at U = cu. Coverage 0..1 (supersampled)."""
    shaft = band(u, cu, width * 0.09) * band(v, length * 0.62, length * 0.38)
    # head: a triangle from v = 0 (tip) to v = 0.3 length, half-width 0.5 width at its base
    head_v = length * 0.3
    t = np.clip(v / head_v, 0, 1)
    inside = (v >= 0) & (v <= head_v) & (np.abs(u - cu) <= t * width * 0.5)
    head = inside.astype(np.float64)
    if turn:
        # a left turn: the shaft bends left at its top third and the head points left
        shaft = band(u, cu + width * 0.35, width * 0.09) * band(v, length * 0.7, length * 0.3)
        bend = band(v, length * 0.42, width * 0.09) * band(u, cu + width * 0.05, width * 0.3)
        hu = length * 0.0
        tip_u = cu - width * 0.55
        tt = np.clip((u - tip_u) / (width * 0.45), 0, 1)
        head = ((u >= tip_u) & (u <= tip_u + width * 0.45) & (np.abs(v - length * 0.42) <= tt * width * 0.42)).astype(np.float64)
        shaft = np.maximum(shaft, bend)
        del hu
    return np.clip(np.maximum(shaft, head), 0, 1)


def arrow(wear):
    """A left turn in the lane at U = 0 (the traveller's left) and a straight arrow beside it."""
    h, w = 1024, 512
    s = 2  # supersample the shapes for clean edges
    v = np.arange(h * s, dtype=np.float64)[:, None] * np.ones((1, w * s)) / s
    u = np.ones((h * s, 1)) * np.arange(w * s, dtype=np.float64)[None, :] / s
    cover = np.maximum(
        arrow_shape(u, v - 40, w * 0.27, h - 80, w * 0.4, True),
        arrow_shape(u, v - 40, w * 0.75, h - 80, w * 0.4, False),
    )
    cover = cover.reshape(h, s, w, s).mean(axis=(1, 3))
    save(f"Mark_{wear}_arrow", cover, WHITE, wear_mask(h, w, wear, across_lanes=[w * 0.27, w * 0.75]))


def box(wear):
    """A box junction: a border just inside the square and diagonals about every 4 studs."""
    h = w = 1024
    v = np.arange(h, dtype=np.float64)[:, None] * np.ones((1, w))
    u = np.ones((h, 1)) * np.arange(w, dtype=np.float64)[None, :]
    inset = 0.4 / REF * w
    border = np.maximum(
        np.maximum(band(u, inset, LINE), band(u, w - inset, LINE)),
        np.maximum(band(v, inset, LINE), band(v, h - inset, LINE)),
    ) * band(u, w / 2, w / 2 - inset + LINE) * band(v, h / 2, h / 2 - inset + LINE)
    pitch = 4 / REF * w * np.sqrt(2)
    diag = np.maximum(
        band((u + v) % pitch, pitch / 2, LINE * np.sqrt(2)),
        band((u - v) % pitch, pitch / 2, LINE * np.sqrt(2)),
    ) * band(u, w / 2, w / 2 - inset) * band(v, h / 2, h / 2 - inset)
    cover = np.maximum(border, diag)
    lanes = [w * f for f in (0.15, 0.35, 0.65, 0.85)]
    save(f"Mark_{wear}_box", cover, YELLOW, wear_mask(h, w, wear, across_lanes=lanes))


# --- stains the road kit lays over the bed (RoadOil, RoadTyre): drawn after every marking so the
# marks keep their random draws


def oil():
    """Where cars stood leaking: a few overlapping soft blotches gone into the asphalt, each with a
    darker tide mark where it stopped spreading, and drips round them."""
    n = 512
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float64) / n - 0.5
    warp = fractal(n, n, 3.4) - 0.5
    cover = np.zeros((n, n))
    for cx, cy, size in ((0.02, -0.04, 0.3), (-0.13, 0.12, 0.17), (0.16, 0.13, 0.13), (-0.06, -0.2, 0.11)):
        r = np.hypot(xs - cx, ys - cy) / (size * (1 + 0.55 * warp))
        body = np.clip((1 - r) / 0.35, 0, 1) ** 1.2
        tide = np.exp(-(((r - 0.9) / 0.07) ** 2)) * (r < 1.05)
        cover = np.maximum(cover, 0.42 * body + 0.28 * np.clip((0.6 - r) / 0.6, 0, 1) + 0.3 * tide)
    drips = np.zeros((n, n))
    for _ in range(18):
        a, d = rng.uniform(0, 2 * np.pi), rng.uniform(0.3, 0.46)
        cx, cy, rad = np.cos(a) * d, np.sin(a) * d, rng.uniform(0.005, 0.018)
        drips = np.maximum(drips, np.clip(1 - np.hypot(xs - cx, ys - cy) / rad, 0, 1) ** 0.5)
    cover = np.clip(cover + 0.45 * drips, 0, 1) * (0.8 + 0.2 * fractal(n, n, 1.5))
    edge = np.clip(np.minimum.reduce([xs + 0.5, 0.5 - xs, ys + 0.5, 0.5 - ys]) / 0.04, 0, 1)
    save("Stain_Oil", cover * edge * 0.85, (24, 19, 15), np.ones((n, n)))


def tyre():
    """Two skid marks laid side by side, U across a car's track (6 studs), V along 14 studs:
    heavy where the wheels locked, thinning out, the tread showing in each."""
    h, w = 1024, 256
    v = np.arange(h, dtype=np.float64)[:, None] / h * np.ones((1, w))
    u = np.ones((h, 1)) * np.arange(w, dtype=np.float64)[None, :] / w
    bend = 0.035 * np.sin(v * np.pi * 0.9 + 0.3) + 0.01 * (fractal(h, 1, 2.8)[:, 0][:, None] - 0.5)
    half = 0.75 / 6 / 2
    cover = np.zeros((h, w))
    for centre in (0.5 - 2.3 / 6, 0.5 + 2.3 / 6):
        d = np.abs(u - centre - bend) / half
        streak = np.clip((1 - d) / 0.25, 0, 1)
        tread = 0.7 + 0.3 * np.cos((u - centre - bend) / half * np.pi * 3) ** 2
        cover = np.maximum(cover, streak * tread)
    along = np.clip(v / 0.06, 0, 1) * (1 - 0.75 * v) * np.clip((1 - v) / 0.25, 0, 1)
    breakup = 0.3 + 0.7 * above(fractal(h, w, 2.2), 0.7, 0.6)
    save("Stain_Tyre", cover * along * breakup * 0.7, (20, 20, 20), np.ones((h, w)))


if __name__ == "__main__":
    for wear in WEARS:
        centre(wear)
        dashed(wear)
        edge(wear)
        stop(wear)
        zebra(wear)
        arrow(wear)
    for wear in WEARS:  # drawn last so the marks above keep their random draws
        box(wear)
    oil()
    tyre()
    print("markings written to", OUT)
