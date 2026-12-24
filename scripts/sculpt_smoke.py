"""P1 smoke test: does "sculpt by script" work headless? Two pieces, each a dense mesh baked onto a
clean game mesh, checked (T1-T6) and rendered side by side.

    blender -b --factory-startup --python-exit-code 1 --python scripts/sculpt_smoke.py            both pieces
    blender -b --factory-startup --python-exit-code 1 --python scripts/sculpt_smoke.py -- plank   one of them (or corner)

Spec: sculpted-buildings.md section 1.4. Writes docs/previews/sculpt/ and the baked maps in
assets/blender/textures/sculpt_smoke/. Units are studs (1 stud = 0.28 m).
"""

import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import bpy  # noqa: E402
import env_sculpt_lib as lib  # noqa: E402
import numpy as np  # noqa: E402

SOURCE = os.path.join(ROOT, "assets", "blender", "textures", "source")
MAPS = os.path.join(ROOT, "assets", "blender", "textures", "sculpt_smoke")
PREVIEWS = os.path.join(ROOT, "docs", "previews", "sculpt")
REFERENCES = os.path.join(ROOT, "docs", "references", "sculpt")
HDRI = os.path.join(SOURCE, "hdri", "kloofendal_overcast_puresky_1k.hdr")


def scan(name, kind, ext="jpg"):
    return os.path.join(SOURCE, name, f"{name}_{kind}_2k.{ext}")


# --- Plank: 4 x 0.6 x 0.12, stands upright, its rotted end in the ground ------------------------

LENGTH, WIDTH, THICK = 4.0, 0.6, 0.12
# One weathered board of raw_plank_wall: x 702-1858, y 1667-1770 px. Its 100 px are really 0.33
# studs wide; stretched over our 0.6 so no neighbour's edge crosses the plank.
BOARD = (715, 1672, 1850, 1766)
BOARD_PX = 94 / WIDTH  # px per stud
# Rot eats up the grain from the wet end (x, z), so it is longer than it is wide.
ROT = [(-0.13, -0.08), (-0.12, 0.10), (-0.085, 0.22), (-0.07, 0.34), (-0.035, 0.42), (0.04, 0.41), (0.07, 0.32), (0.085, 0.2), (0.135, 0.1), (0.15, -0.08)]
NAILS = [(-0.17, 0.62), (0.16, 0.66), (-0.16, 3.5), (0.17, 3.46)]
KNOTS = [(0.10, 1.55, 0.055), (-0.14, 2.62, 0.042)]  # x, z, radius


def plank_uv(points, normals):
    """Along the board = the scan's x. Each side takes its own stretch of the one board."""
    x, y, z = points.T
    side = np.abs(normals[:, 0]) > 0.7
    back = normals[:, 1] > 0.7
    u = BOARD[0] + 5 + z * BOARD_PX + np.where(back, 490, np.where(side, 240, 0))
    v = 1719 - np.where(side, y + np.sign(normals[:, 0]) * 0.12, x) * BOARD_PX
    return np.stack([u / 2048, 1 - v / 2048], axis=1)


def plank_seed(seed):
    """What makes one plank unlike the next. Seed 0 is the test piece."""
    if seed == 0:
        return {"bow": 0.045, "crook": 0.03, "twist": 1.5, "taper": 0.02, "width": 1.0, "thick": 1.0, "wane": 0.03, "wave": (0.4, 2.0, 1.7, 4.0), "rot": (0.0, 1.0)}
    r = np.random.default_rng(seed)
    sign = r.choice([-1, 1], 2)
    return {
        "bow": sign[0] * r.uniform(0.04, 0.12),
        "crook": sign[1] * r.uniform(0.03, 0.10),
        "twist": r.uniform(-6, 6),
        "taper": r.uniform(-0.05, 0.05),
        "width": r.uniform(0.82, 1.1),
        "thick": r.uniform(0.85, 1.25),
        "wane": 0.06,
        "wave": r.uniform(0, 2 * np.pi, 4),
        "rot": (r.uniform(-0.08, 0.08), r.uniform(0.4, 1.1)),
    }


def warp_plank(obj, shape):
    """Width, wandering edges, bow, crook, twist and taper, the same for both meshes."""
    co = lib.get_co(obj.data)
    t = co[:, 2] / LENGTH
    left, right = (np.sin(5.7 * t + a) + 0.5 * np.sin(13.2 * t + b) for a, b in np.reshape(shape["wave"], (2, 2)))
    x = co[:, 0] * shape["width"] * (1 + shape["taper"] * (t - 0.5) * 2)
    x *= 1 + shape["wane"] * np.where(x < 0, left, right)
    y = co[:, 1] * shape["thick"]
    angle = math.radians(shape["twist"]) * (t - 0.5) * 2
    bend = np.sin(np.pi * np.clip(t, 0, 1))
    out = np.stack(
        [
            x * np.cos(angle) - y * np.sin(angle) + shape["crook"] * bend,
            x * np.sin(angle) + y * np.cos(angle) + shape["bow"] * bend,
            co[:, 2],
        ],
        axis=1,
    )
    lib.set_co(obj.data, out)


def rot_outline(shape):
    shift, size = shape["rot"]
    return [(x * (0.6 + 0.4 * size) + shift, z * size if z > 0 else z) for x, z in ROT]


def plank_low(shape):
    low = lib.grid_solid("Plank_Low", [-WIDTH / 2, WIDTH / 2], [-THICK / 2, THICK / 2], lib.grid_lines([0, LENGTH], 0.25))
    notch = lib.prism("Notch", rot_outline(shape), -0.2, 0.2)
    lib.carve(low, [notch], bpy.data.materials.new("Low_Cut"), plank_uv, solver="EXACT")
    warp_plank(low, shape)
    edges = lib.sharp_edges(low)
    lib.finish_low(low)
    lib.unwrap_low(low)
    return low, edges


def plank_chips(seed):
    """Two breaks on the top corner (knocked when it was carried), then a chip per 2 studs of edge."""
    chips = [
        lib.chip_cutter("Corner_A", (0.335, -0.085, 4.03), (0.12, 0.085, 0.17), 11 + seed),
        lib.chip_cutter("Corner_B", (0.322, -0.078, 3.69), (0.055, 0.05, 0.13), 12 + seed),
    ]
    r = np.random.default_rng(40 + seed)
    for i, z in enumerate(np.linspace(0.5, 3.35, 8)):
        side = 1 if i % 2 else -1
        size = r.uniform(0.032, 0.050)
        centre = (side * (0.30 + 0.35 * size), r.choice([-1, 1]) * (0.06 + 0.35 * size), z + r.uniform(-0.12, 0.12))
        chips.append(lib.chip_cutter(f"Edge_{i}", centre, (size, size * 0.9, size * r.uniform(2.0, 3.2)), 60 + seed * 10 + i))
    return chips


def plank_relief(obj, cut):
    """Kasyanik's order: grain, knots, checks, scratches, then end grain. Offsets along the normal."""
    mesh = obj.data
    co, normals = lib.get_co(mesh), lib.get_normals(mesh)
    x, y, z = co.T
    face = lib.smoothstep(0.5, 0.8, np.abs(normals[:, 1]))
    ends = lib.smoothstep(0.6, 0.85, np.abs(normals[:, 2])) * ((z < 0.03) | (z > LENGTH - 0.03))

    # grain runs along Z and flows round the knots
    flow = x.copy()
    ring = np.zeros(len(co))
    in_knot = np.zeros(len(co))
    for kx, kz, radius in KNOTS:
        dx, dz = x - kx, z - kz
        flow -= dx * 0.75 * np.exp(-((dx / (radius * 2.2)) ** 2) - (dz / (radius * 4.5)) ** 2)
        r = np.hypot(dx, dz * 0.7)
        inside = 1 - lib.smoothstep(radius * 0.7, radius * 1.15, r)
        ring += inside * (0.5 * np.sin(r / radius * 17 + np.arctan2(dz, dx)) + 0.9 * lib.smoothstep(0.6, 1.0, r / radius))
        in_knot = np.maximum(in_knot, inside)
    along = np.stack([flow * 14, y * 14, z], axis=1)
    fibre = lib.fractal(along, 1.3, 2)  # `along` is already x14, so few octaves
    ridges = lib.ridged(along + 5.3, 0.9, 3)
    ridges = (ridges - np.median(ridges)) / max(np.ptp(np.percentile(ridges, [5, 95])), 1e-6)
    out = (0.0026 * fibre + 0.0023 * np.clip(ridges, -1, 1)) * (1 - in_knot) * (1 - 0.8 * ends)
    out += -0.006 * ring * face

    def groove(where, width, depth):
        """V-section, widest at the surface."""
        return -depth * np.clip(1 - where / width, 0, 1)

    # drying checks: long, thin, tapering out; the last is a split running off the end from a nail
    wander = 0.018 * lib.fractal(np.stack([z * 0, z * 0, z], axis=1), 1.7, 3)
    for cx, z0, z1, width, depth, front in (
        (-0.05, 1.0, 2.35, 0.011, 0.030, -1),
        (0.20, 1.9, 3.1, 0.008, 0.022, -1),
        (0.03, 1.5, 3.0, 0.010, 0.028, 1),
        (0.17, 3.3, 4.05, 0.013, 0.045, -1),
    ):
        taper = lib.smoothstep(z0, z0 + 0.35, z) * (1 - lib.smoothstep(z1 - 0.3, z1, z) if z1 < LENGTH else 1)
        out += groove(np.abs(flow - cx - wander), np.maximum(width * taper, 1e-4), depth) * taper * (normals[:, 1] * front > 0.4)
    for sx, sz, angle, length in ((0.02, 2.05, 0.5, 0.35), (-0.15, 1.2, -0.6, 0.28), (0.12, 2.9, 0.8, 0.22)):  # scrapes
        across = (x - sx) * math.cos(angle) - (z - sz) * math.sin(angle)
        down = (x - sx) * math.sin(angle) + (z - sz) * math.cos(angle)
        out += groove(np.abs(across), 0.009, 0.006) * (np.abs(down) < length / 2) * (normals[:, 1] < -0.4)

    # nails: rusted heads, the wood crushed round them, rust running down below
    rust = np.zeros(len(co))
    for nx, nz in NAILS:
        r = np.hypot(x - nx, z - nz)
        front = normals[:, 1] < -0.4
        rim = np.clip(1 - np.abs(r - 0.036) / 0.009, 0, 1)
        out += front * (-0.012 * rim + 0.004 * (1 - lib.smoothstep(0.026, 0.032, r)) - 0.007 * np.exp(-((r / 0.06) ** 2)))
        run = np.clip((nz - z) / 0.45, 0, 1)
        streak = np.exp(-(((x - nx) / (0.016 + 0.01 * run)) ** 2)) * (z < nz) * (1 - run) ** 1.5
        rust = np.maximum(rust, front * np.maximum(1 - lib.smoothstep(0.032, 0.05, r), 0.7 * streak))

    # end grain: growth rings about a heart below the board, opened by a few radial cracks
    heart = np.hypot(x - 0.05, y + 0.42)
    turn = np.arctan2(x - 0.05, y + 0.42)
    growth = np.sin(heart * 2 * np.pi / 0.032 + 1.5 * lib.fractal(co, 6.0, 3))
    out += ends * 0.004 * growth
    for at in (-0.42, 0.1, 0.33):
        out += ends * groove(np.abs(turn - at + 0.03 * np.sin(heart * 40)) * heart, 0.011, 0.03)

    # wood near the rot has sunk and gone soft
    outline = np.array(rot_outline(plank_seed(0)))
    points = np.stack([x, z], axis=1)
    near = np.full(len(co), np.inf)
    for a, b in zip(outline[:-1], outline[1:]):
        t = np.clip(((points - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        near = np.minimum(near, np.linalg.norm(points - a - t[:, None] * (b - a), axis=1))
    rot = np.exp(-((near / 0.085) ** 2))
    crumble = lib.fractal(co, 13.0, 4, basis="VORONOI_F2F1")
    out += rot * face * (-0.014 + 0.016 * crumble)

    lib.set_co(mesh, co + normals * out[:, None])
    zones = np.stack([np.clip(cut * (1 - rot), 0, 1), ends * (0.55 + 0.45 * growth), rust, np.clip(rot, 0, 1)], axis=1)
    lib.set_color(mesh, "Zones", zones)


def plank_material():
    m = lib.Layers("Plank_Sculpt")
    ridge, cavity, splash, moss, _ = m.attribute("Wear")
    cut, end, rust, rot, _ = m.attribute("Zones")
    grit = m.noise(9, 8, (3, 3, 0.35))
    broad = m.noise(1.6, 3)
    streaks = m.noise(5, 10, (5, 5, 0.3))
    color = m.hsv(m.image(scan("raw_plank_wall", "diff")), 0.72, 1.05)
    color = m.mix(m.ramp(broad, 0.35, 0.7, 0.05, 0.5), color, (0.165, 0.158, 0.142))  # sun-silvered patches
    color = m.mix(1.0, color, m.mix(m.ramp(streaks, 0.32, 0.62), (0.52, 0.50, 0.48), (1.12, 1.12, 1.12)), "MULTIPLY")
    color = m.mix(m.math("MULTIPLY", end, 0.55), color, (0.085, 0.07, 0.055))
    color = m.mix(m.math("MULTIPLY", cut, 0.8), color, m.mix(grit, (0.23, 0.155, 0.09), (0.36, 0.26, 0.165)))
    color = m.mix(m.math("MULTIPLY", m.ramp(splash, 0.35, 1.0), 0.6), color, (0.055, 0.046, 0.034))  # wet foot
    color = m.mix(m.math("MULTIPLY", rot, 0.75), color, (0.045, 0.028, 0.017))
    color = m.mix(m.math("MULTIPLY", cavity, 0.75), color, (0.028, 0.022, 0.016))
    color = m.mix(m.math("MULTIPLY", ridge, m.ramp(grit, 0.35, 0.6, 0.2, 0.6)), color, (0.34, 0.30, 0.25))
    color = m.mix(m.math("MULTIPLY", rust, 0.8), color, (0.12, 0.042, 0.017))
    color = m.mix(m.math("MULTIPLY", moss, 0.85), color, m.mix(grit, (0.045, 0.06, 0.02), (0.10, 0.12, 0.045)))
    rough = m.ramp(m.image(scan("raw_plank_wall", "rough"), raw=True), 0.6, 0.85, 0.72, 0.9)
    rough = m.math("SUBTRACT", rough, m.math("MULTIPLY", m.ramp(splash, 0.4, 1.0), 0.16))  # damp is shinier
    rough = m.math("ADD", rough, m.math("MULTIPLY", ridge, 0.06))
    return m.finish(color, rough, {"MaskA": (ridge, cavity, splash), "MaskB": (moss, cut, rot)})


def plank_dense(seed, levels=5):
    shape = plank_seed(seed)
    cut_material = bpy.data.materials.new("Cut")
    high = lib.grid_solid(
        f"Plank_High{seed}",
        lib.grid_lines([-WIDTH / 2, WIDTH / 2], 0.12),
        [-THICK / 2, THICK / 2],
        lib.grid_lines([0, LENGTH], 0.125),
    )
    edges = lib.sharp_edges(high)
    lib.set_scan_uv(high, plank_uv)
    wood = plank_material() if seed == 0 else bpy.data.materials.new("Plain")
    high.data.materials.append(wood)
    lib.subdivide(high, levels, rounding=round(40 * 4 ** (levels - 5)))

    def torn(points):
        p = points + (3.1, seed, 0.7)
        push = 0.016 * lib.fractal(p, 9.0, 4) + 0.010 * lib.fractal(p * (1, 1, 0.3), 26.0, 3)
        away = points[:, [0, 2]] - (0.0, 0.1)
        away /= np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-6)
        points = points.copy()
        points[:, 0] += away[:, 0] * push
        points[:, 2] += away[:, 1] * push
        return points

    rot = lib.prism("Rot", rot_outline(shape), -0.15, 0.15, step=0.012, wobble=torn)
    lib.carve(high, [rot, *plank_chips(seed)], cut_material, plank_uv)
    cut = lib.cut_mask(high, cut_material)
    high.data.materials.clear()
    high.data.materials.append(wood)
    if seed == 0:
        disp = scan("raw_plank_wall", "disp", "png")
        middle = lib.scan_midlevel(disp, BOARD)
        print(f"[scan] raw_plank_wall board rests at {middle:.3f}, not 0.5")
        contact = lib.contact_mask(high, edges, 0.05)  # half the thickness, or the thin sides are all edge
        lib.wear_arris(high, contact, 0.028, (7, 7, 2.2))
        lib.displace_scan(high, disp, 0.04, middle)
        plank_relief(high, cut)
        lib.soften(high, 0.3, 1)
        lib.displace_clouds(high, 0.05, 0.002)
        lib.write_masks(high, contact)
    warp_plank(high, shape)
    return high


def plank():
    shape = plank_seed(0)
    low, edges = plank_low(shape)
    with lib.Timer("plank dense mesh"):
        high = plank_dense(0)
    others = [plank_dense(seed, levels=3) for seed in (1, 2)]
    shots = [
        ("Front", (1.6, -9.5, 2.2), (0.03, 0, 2.02), 78, (460, 900)),
        ("Rotted foot", (1.15, -2.55, 1.15), (0.0, 0, 0.60), 62, (760, 900)),
        ("Chipped top", (1.5, -2.35, 4.6), (0.1, 0, 3.50), 62, (760, 900)),
    ]
    refs = [("Reference: Kasyanik, grain and knots", "kasyanik_plank_2_grain_knots.jpg"), ("Reference: Kasyanik, end grain", "kasyanik_end_grain.jpg"), ("Reference: Abbott, cage bake of a plank", "abbott_0428_low_with_normal.jpg")]
    return dict(
        name="Plank", title="P1 plank, 4 x 0.6 x 0.12 studs", high=high, low=low, edges=edges, shots=shots, refs=refs,
        exposed=lambda p: p[2] > 0.5, unique=[high, *others],
    )


# --- Corner: 2 x 2 x 2, plaster over brick, damp has taken the plaster off the bottom third -------

SIZE, WALL, PLASTER = 2.0, 0.6, 0.07
TILE = 1.85 / 0.28  # damaged_plaster's real width in studs
BRICK = (0.893, 0.429, 0.232)  # 250 x 120 x 65 mm: stretcher, header, course
JOINT = 0.040  # 11 mm
REACH = 0.20  # how far a face's inset is felt round the corner
CHIP_AT = [  # x, y, z, size: knocks on the arris, at the wall ends and along the top
    (0, 0, 1.62, 0.12), (0, 0, 1.05, 0.085), (2, 0, 1.3, 0.095), (0, 2, 1.45, 0.085), (2, 0.6, 1.1, 0.08),
    (0.9, 0, 2, 0.085), (0, 1.2, 2, 0.08), (1.3, 0.6, 2, 0.075), (0.6, 2, 1.7, 0.075),
]  # fmt: skip
# Each wall face: the axis it faces along, where it stands, which way is out, first brick a header?
FACES = [(1, 0.0, -1, False), (0, 0.0, -1, True), (0, 2.0, 1, True), (1, 2.0, 1, False), (1, 0.6, 1, True), (0, 0.6, 1, False)]


def wall_inside(x, y, z):
    return x < WALL or y < WALL


def corner_uv(points, normals):
    """One strip wrapped round the wall, so the plaster runs on past the corner unbroken. The
    window is the scan's soundest stretch; the brick below is ours, built course by course."""
    x, y, z = points.T
    nx, ny, nz = normals.T
    u = np.where(np.abs(ny) >= np.abs(nx), -np.sign(ny) * x, np.sign(nx) * y)
    v = 0.825 - (SIZE - z) / TILE
    cap = np.abs(nz) > np.maximum(np.abs(nx), np.abs(ny))
    return np.stack([np.where(cap, x, u) / TILE + 0.12, np.where(cap, 0.70 + y * 0.5 / TILE, v)], axis=1)


def damp_line(points):
    """Rising damp: the plaster is gone to a third of the height, further where the wall stays wet.
    One height per spot on the plan, so both meshes break along the same line."""
    plan = points * (1, 1, 0)
    return SIZE / 3 + 0.17 * lib.fractal(plan + 7.7, 1.3, 3) + 0.05 * lib.fractal(plan + 2.4, 3.2, 3)


def corner_low():
    """The box, with the plaster's step built in: 0.07 studs of depth is more than a map can fake."""
    plan = lib.grid_lines([0, WALL, SIZE], 0.2)
    low = lib.grid_solid("Corner_Low", plan, plan, [0, 0.6, 0.7, SIZE], wall_inside)
    edges = lib.sharp_edges(low)
    co = lib.get_co(low.data)
    z = co[:, 2].copy()
    line = damp_line(co)
    co[:, 2] = np.where(np.isclose(z, 0.6), line - 0.035, np.where(np.isclose(z, 0.7), line + 0.035, z))
    for axis, stand, out, _ in FACES:
        along = co[:, 1 - axis]
        part = along >= WALL - 1e-6 if stand == WALL else along <= WALL + 1e-6 if stand == SIZE else along >= -1
        plane = np.isclose(lib.get_co(low.data)[:, axis], stand) & part & (z < 0.65)
        co[plane, axis] -= out * (PLASTER - 0.004)
    lib.set_co(low.data, co)
    lib.finish_low(low)
    lib.unwrap_low(low)
    return low, edges


def brick_palette():
    """Real brick colours, picked out of the scan's own bare patches."""
    image = bpy.data.images.load(scan("damaged_plaster", "diff"), check_existing=True)
    pixels = lib.image_array(image)[::6, ::6, :3].reshape(-1, 3)
    red = pixels[(pixels[:, 0] > 1.55 * pixels[:, 2]) & (pixels[:, 0] > 0.38) & (pixels[:, 0] < 0.75)]
    picks = red[np.random.default_rng(5).choice(len(red), 64)]
    return np.where(picks <= 0.04045, picks / 12.92, ((picks + 0.055) / 1.055) ** 2.4)


def wall_relief(index, palette, step=0.006):
    """One wall face as height maps over (s, z): how far the surface sits in, whether the plaster
    has gone, and the colour underneath. Noise is read in world space, so faces agree at corners."""
    axis, stand, _, header_first = FACES[index]
    s, z = np.meshgrid(np.arange(0, SIZE + step, step), np.arange(0, SIZE + step, step), indexing="ij")
    flat = np.full(s.size, stand)
    points = np.stack([flat, s.ravel(), z.ravel()] if axis == 0 else [s.ravel(), flat, z.ravel()], axis=1)
    shape = s.shape
    rough = lambda freq, octaves=4, shift=0.0: lib.fractal(points + shift, freq, octaves).reshape(shape)  # noqa: E731

    level = np.repeat(damp_line(points.reshape(*shape, 3)[:, 0]), shape[1]).reshape(shape)
    edge = level - z + 0.026 * rough(13.0, 4, 2.0)
    gone = lib.smoothstep(-0.010, 0.010, edge)

    long, short, high = BRICK
    course = np.floor(z / (high + JOINT)).astype(int)
    up = z - course * (high + JOINT)
    first = np.where((course % 2 == 0) == header_first, short, long)
    run = s - first - JOINT
    number = np.where(s < first + JOINT / 2, 0, 1 + np.floor((run + JOINT / 2) / (long + JOINT)).astype(int))
    local = np.where(number == 0, s, run - (number - 1) * (long + JOINT))
    length = np.where(number == 0, first, long)
    to_end = np.where(number == 0, length - local, np.minimum(local, length - local))
    r = np.random.default_rng(100 + index)
    tint, sit, tip = r.integers(0, 64, (12, 6)), r.normal(0, 0.005, (12, 6)), r.normal(0, 0.007, (12, 6))
    lost = r.random((12, 6)) < 1 / 15  # a brick here and there has spalled right back
    pick = (np.clip(course, 0, 11), np.clip(number, 0, 5))
    eaten = 0.020 * np.clip(rough(7.0, 4, 4.0), 0, 1) + 0.008 * rough(24.0, 3)
    inside = np.minimum(to_end, np.minimum(up, high - up)) - eaten
    solid = lib.smoothstep(-0.012, 0.016, inside)
    grit = rough(22.0, 4, 1.0)
    face = sit[pick] + tip[pick] * (local / np.maximum(length, 1e-6) - 0.5) + 0.004 * grit + 0.05 * lost[pick]
    face += 0.02 * np.clip(rough(6.0, 3, 9.0) - 0.25, 0, 1)
    mortar = 0.045 + 0.010 * rough(15.0, 4, 3.0)
    brick = PLASTER + face * solid + mortar * (1 - solid)

    # sound plaster: hollow and lifting at the broken lip, cracks climbing from the damp line
    lift = 0.012 * np.exp(-(((edge + 0.035) / 0.035) ** 2))
    crack = np.zeros(shape)
    for at, top, width in {0: ((0.62, 1.65, 0.011), (1.45, 1.35, 0.009)), 1: ((0.95, 1.75, 0.011),)}.get(index, ()):
        path = at + 0.16 * lib.fractal(np.stack([z[0] * 0 + at, z[0] * 0, z[0]], axis=1), 1.6, 5)
        thin = width * (1 - lib.smoothstep(0.6, top, z))
        crack = np.maximum(crack, np.clip(1 - np.abs(s - path[None, :]) / np.maximum(thin, 1e-4), 0, 1) * (z < top))
    depth = gone * brick + (1 - gone) * (0.024 * crack - lift + 0.004 * rough(3.0, 3, 6.0))

    base = palette[tint[pick]] * (0.85 + 0.3 * r.random((12, 6))[pick])[..., None]
    lime = np.array([0.30, 0.265, 0.215]) * (1 + 0.25 * grit)[..., None]
    color = base * (1 + 0.30 * grit)[..., None] * solid[..., None] + lime * (1 - solid)[..., None]
    salts = np.exp(-(((edge - 0.10) / 0.09) ** 2)) * lib.smoothstep(-0.1, 0.4, rough(4.0, 4, 5.0))
    return dict(depth=depth, gone=gone, color=np.clip(color, 0.012, 0.8), salts=salts, step=step)


def sample(grid, s, z, step):
    """Bilinear lookup"""
    n, m = grid.shape[:2]
    a, b = np.clip(s / step, 0, n - 1.001), np.clip(z / step, 0, m - 1.001)
    i, j = a.astype(int), b.astype(int)
    fa, fb = a - i, b - j
    if grid.ndim == 3:
        fa, fb = fa[:, None], fb[:, None]
    return (grid[i, j] * (1 - fa) + grid[i + 1, j] * fa) * (1 - fb) + (grid[i, j + 1] * (1 - fa) + grid[i + 1, j + 1] * fa) * fb


def corner_relief(obj, cut):
    """Every wall face moves in by its own depth. The pull fades over REACH round a corner, so both
    faces of an arris move as one and nothing folds through (plain normal displacement makes fins)."""
    mesh = obj.data
    co = lib.get_co(mesh)
    palette = brick_palette()
    move = np.zeros_like(co)
    owner, nearest = np.zeros(len(co), int), np.full(len(co), np.inf)
    reliefs = [wall_relief(i, palette) for i in range(len(FACES))]
    for i, (axis, stand, out, _) in enumerate(FACES):
        other = 1 - axis
        distance = np.abs(co[:, axis] - stand)
        along = co[:, other]
        inner = stand == WALL
        # an end or inner face is only part of its plane
        off = np.maximum(WALL - along, 0) if inner else np.maximum(along - WALL, 0) if stand == SIZE else 0 * along
        reach = np.clip(1 - np.hypot(distance, off) / REACH, 0, 1)
        some = reach > 0
        move[some, axis] -= out * reach[some] * sample(reliefs[i]["depth"], along[some], co[some, 2], reliefs[i]["step"])
        gap = np.hypot(distance, off)
        closer = gap < nearest
        owner[closer], nearest[closer] = i, gap[closer]
    gone, salts, color = np.zeros(len(co)), np.zeros(len(co)), np.zeros((len(co), 3))
    for i, (axis, *_rest) in enumerate(FACES):
        mine = owner == i
        at = (co[mine, 1 - axis], co[mine, 2], reliefs[i]["step"])
        gone[mine] = sample(reliefs[i]["gone"], *at)
        salts[mine] = sample(reliefs[i]["salts"], *at)
        color[mine] = sample(reliefs[i]["color"], *at)
    lib.set_co(mesh, co + move)
    lib.set_color(mesh, "Brick", np.concatenate([color, np.ones((len(co), 1))], axis=1))
    lib.set_color(mesh, "Zones", np.stack([cut * (1 - gone), salts, np.zeros(len(co)), gone], axis=1))
    return gone


def corner_material():
    m = lib.Layers("Corner_Sculpt")
    ridge, cavity, splash, moss, _ = m.attribute("Wear")
    cut, salts, _, gone, _ = m.attribute("Zones")
    grit, broad = m.noise(24, 8), m.noise(1.4, 4)
    plaster = m.hsv(m.image(scan("damaged_plaster", "diff"), width=1024), 0.8, 0.95)
    plaster = m.mix(m.math("MULTIPLY", ridge, 0.35), plaster, (0.50, 0.47, 0.42))
    plaster = m.mix(m.math("MULTIPLY", cut, 0.85), plaster, m.mix(grit, (0.30, 0.27, 0.23), (0.46, 0.42, 0.36)))
    brick = m.mix(1.0, m.attribute("Brick")[4], m.mix(grit, (0.62, 0.62, 0.62), (1.25, 1.22, 1.18)), "MULTIPLY")
    brick = m.mix(m.math("MULTIPLY", ridge, 0.35), brick, (0.36, 0.20, 0.13))
    color = m.mix(gone, plaster, brick)
    color = m.mix(m.math("MULTIPLY", salts, 0.55), color, (0.55, 0.53, 0.49))  # salts dry out at the damp line
    foot = m.math("MULTIPLY", m.ramp(splash, 0.62, 1.0), m.ramp(broad, 0.3, 0.6, 0.35, 0.75))
    color = m.mix(foot, color, (0.05, 0.042, 0.033))
    color = m.mix(m.math("MULTIPLY", cavity, 0.7), color, (0.035, 0.029, 0.023))
    color = m.mix(m.math("MULTIPLY", moss, 0.8), color, m.mix(grit, (0.04, 0.055, 0.018), (0.09, 0.11, 0.04)))
    rough = m.ramp(m.image(scan("damaged_plaster", "rough"), raw=True), 0.8, 1.0, 0.82, 0.95)
    rough = m.math("SUBTRACT", rough, m.math("MULTIPLY", m.ramp(splash, 0.65, 1.0), 0.14))
    return m.finish(color, rough, {"MaskA": (ridge, cavity, splash), "MaskB": (moss, cut, gone)})


def corner_dense(levels=6):
    cut_material = bpy.data.materials.new("Cut")
    lines = lib.grid_lines([0, WALL, SIZE], 0.4)
    high = lib.grid_solid("Corner_High", lines, lines, lib.grid_lines([0, SIZE], 0.4), wall_inside)
    edges = lib.sharp_edges(high)
    lib.set_scan_uv(high, corner_uv)
    stone = corner_material()
    high.data.materials.append(stone)
    lib.subdivide(high, levels, rounding=30)
    chips = []
    for i, (x, y, z, size) in enumerate(CHIP_AT):  # stood off the edge, so the break is a shallow scoop
        off = 0.4 * size
        out = (-off if x == 0 else off if x in (WALL, SIZE) else 0, -off if y == 0 else off if y in (WALL, SIZE) else 0, off if z == SIZE else 0)
        radii = (size, size, size * 1.5) if z < SIZE else (size * 1.4, size * 1.4, size)
        chips.append(lib.chip_cutter(f"Chip_{i}", (x + out[0], y + out[1], z + out[2]), radii, 200 + i))
    lib.carve(high, chips, cut_material, corner_uv)
    cut = lib.cut_mask(high, cut_material)
    high.data.materials.clear()
    high.data.materials.append(stone)
    contact = lib.contact_mask(high, edges)
    lib.wear_arris(high, contact, 0.035, 4.0)
    gone = corner_relief(high, cut)
    disp = scan("damaged_plaster", "disp", "png")
    middle = lib.scan_midlevel(disp, (0, 360, 2048, 770))
    print(f"[scan] damaged_plaster rests at {middle:.3f}, not 0.5")
    lib.set_group(high, "plaster", (1 - gone) * (1 - cut))
    lib.displace_scan(high, disp, 0.10, middle, group="plaster")
    lib.soften(high, 0.3, 1)
    lib.displace_clouds(high, 0.05, 0.003)
    lib.write_masks(high, contact, radius=0.03)
    return high


def corner():
    low, edges = corner_low()
    with lib.Timer("corner dense mesh"):
        high = corner_dense()
    shots = [
        ("Front", (-3.2, -6.2, 2.3), (0.80, 0.62, 0.98), 92, (900, 780)),
        ("Close", (-1.35, -2.45, 1.35), (0.18, 0.1, 0.72), 50, (900, 780)),
    ]
    refs = [("Reference: damaged_plaster scan", None), ("Reference: Masterj2001, bevel stops edge bleed", "masterj_1945_bevel_fixes_bleed.jpg")]
    return dict(
        name="Corner", title="P1 plaster over brick, 2 x 2 x 2 studs", high=high, low=low, edges=edges, shots=shots, refs=refs,
        exposed=lambda p: p[2] > 0.1, unique=None,
    )


# --- Run -----------------------------------------------------------------------------------


def prove(piece):
    name, high, low, edges = piece["name"], piece["high"], piece["low"], piece["edges"]
    print(f"[dense] {name}: {lib.triangles(high)} tris")
    cage = lib.measure_cage(high, low)
    images, as_baked = lib.bake_set(high, low, high.data.materials[0], f"Sculpt_{name}", MAPS, cage)

    with lib.Timer(f"checks {name}"):
        texels = lib.Texels(low)
        results = [lib.check_edges(low)]
        if piece["unique"]:
            results.append(lib.check_unique(piece["unique"]))
            for spare in piece["unique"][1:]:
                bpy.data.objects.remove(spare)
            bpy.context.view_layer.update()
        else:
            results.append(lib.report("T2", None, "one piece of masonry, nothing repeats here"))
        results.append(lib.check_wear(texels, images, edges, piece["exposed"]))
        results.append(lib.check_normals(texels, images, as_baked, low, high, edges, cage))
    lib.setup_light(HDRI)
    with tempfile.TemporaryDirectory() as folder:
        pairs = lib.render_pairs(high, low, piece["shots"], folder, name)
    results.append(lib.check_fidelity(pairs))
    results.append(lib.check_density(texels, low, images))

    rows, columns = (np.nonzero(texels.covered.any(axis=k))[0] for k in (1, 0))
    used = (slice(max(0, rows[0] - 16), None), slice(0, columns[-1] + 16))  # leave the empty part out
    extras = [(f"{m} map", lib.image_array(images[m])[used][..., :3]) for m in ("Color", "Normal", "Roughness", "MaskA")]
    for label, file in piece["refs"]:
        path = os.path.join(REFERENCES, file) if file else scan("damaged_plaster", "diff")
        extras.append((label, lib.image_array(lib.load_raw(path))[..., :3]))
    os.makedirs(PREVIEWS, exist_ok=True)
    lib.write_sheet(os.path.join(PREVIEWS, f"{name.lower()}_sheet.png"), piece["title"], pairs, extras)
    return results


def main():
    asked = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    failed = False
    for name in asked or ["plank", "corner"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        results = prove({"plank": plank, "corner": corner}[name]())
        print(f"[done] {name}: " + ", ".join(f"{t} {'PASS' if ok else 'N/A' if ok is None else 'FAIL'}" for t, ok, _ in results))
        failed |= any(ok is not None and not ok for _, ok, _ in results)
    if failed:
        sys.exit(1)


main()
