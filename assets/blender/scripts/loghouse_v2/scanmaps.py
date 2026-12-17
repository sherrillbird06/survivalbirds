"""Scan-based maps for the v2 log house (owner, 2026-12-17: "Use the CC0 photo textures I approved
(Poly Haven, ambientCG) as the base for logs, roof sheet, plinth and trim, then lay the wear by
cause on top").

Every base colour, normal and roughness here is a CC0 photo scan (docs/CREDITS.md), resampled to
128 px per stud at its real size. Wear is layered only where a cause puts it (rain on tops, splash
at the foot, water off the sill, rust where water sits at seams and joints, dirt where rain doesn't
wash), and the ragged edges of those layers come from the scans' own displacement maps.

    logs   wood_trunk_wall (Poly Haven): one hewn log band per strip, grain along the log
    roof   green_metal_rust (Poly Haven) sheet, rusty_metal_02 (Poly Haven) at seams/laps/drip
    boards PaintedWood007C (ambientCG) paint over rough_wood (Poly Haven) bare grey wood
    trim   PaintedWood007C over rough_wood, flaking where rain and hands reach
    plinth worn_mossy_plasterwall (Poly Haven); soil bank forest_leaves_04 (Poly Haven)
    pipe   green_metal_rust with rusty_metal_02 at the collars and the outlet
"""

import math
import os

import numpy as np

from . import layout as L
from . import logs as LG
from . import texlib as T
from .texlib import lerp, smoothstep
from .texlib import srgb as C

PX = 128.0
STUD_M = 0.28
ACG = {"diff": "Color", "nor_gl": "NormalGL", "rough": "Roughness", "disp": "Displacement"}
SIZE_M = {"hessian_230": 0.27, "wood_trunk_wall": 1.25, "green_metal_rust": 1.0, "rusty_metal_02": 1.0, "worn_mossy_plasterwall": 1.8,
          "rough_wood": 0.5, "forest_leaves_04": 1.5, "PaintedWood007C": 1.0}
# hewn log bands between the dark joints of wood_trunk_wall (2048 px, measured from column minima)
BANDS = [(0, 272), (272, 589), (589, 862), (862, 1147), (1147, 1448), (1448, 1739), (1739, 2048)]


def _path(src, name, kind):
    if name in ("PaintedWood007C",):
        return os.path.join(src, name, f"{name}_2K-JPG_{ACG[kind]}.jpg")
    return os.path.join(src, name, f"{name}_{kind}_2k.jpg")


_CACHE = {}


def scan(src, name, kind, px_per_stud=PX):
    """The scan resampled so one pixel is 1/128 stud at the scan's real size."""
    key = (name, kind, px_per_stud)
    if key not in _CACHE:
        n = max(16, int(round(SIZE_M[name] / STUD_M * px_per_stud)))
        _CACHE[key] = T.load(_path(src, name, kind), size=(n, n))
    return _CACHE[key]


def grade(c, mean_rgb, sat=1.0, mask=None):
    """Colour-grade a scan toward the reference: saturation, then mean. On a baked unwrap pass the
    used pixels as mask: the empty ones all sample one texel and skew the mean (the whole-house
    trim went green that way)."""
    lum = T.luminance(c)[..., None]
    c = lerp(lum, c[..., :3], sat)
    m = c[mask].reshape(-1, 3).mean(0) if mask is not None else c.reshape(-1, 3).mean(0)
    return c * (np.array(mean_rgb, np.float32) / 255.0 / np.maximum(m, 1e-4))


def breakup(disp):
    """A scan's displacement, normalised to mean 0.5 / spread 0.5: used for ragged wear edges."""
    d = disp[..., 0] if disp.ndim == 3 else disp
    return np.clip(0.5 + (d - d.mean()) / (4 * d.std() + 1e-4), 0, 1)


def sample(tex, u_px, v_px):
    return T.sample(tex, u_px, v_px)


def nrm_tilt(n, sx=1.0, sy=1.0):
    """Scale a 0-1 tangent normal's tilt per axis (for a stretched or transposed sample)."""
    v = np.dstack([(n[..., 0] - 0.5) * 2 * sx, (n[..., 1] - 0.5) * 2 * sy, np.maximum(n[..., 2] * 2 - 1, 0.05)])
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    return v * 0.5 + 0.5


# ------------------------------------------------------------------ logs (4096 atlas)
def _log_source(src):
    """wood_trunk_wall at full 2k, transposed so grain runs along columns, prefiltered along the
    grain for the 3.6x downsample to 128 px/stud."""
    from .texlib import load

    out = {}
    for kind in ("diff", "nor_gl", "rough"):
        a = load(_path(src, "wood_trunk_wall", kind))[..., :3]
        a = np.ascontiguousarray(a.transpose(1, 0, 2))
        if kind == "nor_gl":
            a = a[..., [1, 0, 2]]  # transposed: the x and y slopes swap
        k = 2  # light prefilter both ways for the 3.6x downsample
        for ax in (0, 1):
            pad = [(0, 0), (0, 0), (0, 0)]
            pad[ax] = (k, k)
            cs = np.cumsum(np.pad(a, pad, mode="wrap"), axis=ax)
            a = (cs[2 * k:] - cs[:-2 * k]) / (2 * k) if ax == 0 else (cs[:, 2 * k:] - cs[:, :-2 * k]) / (2 * k)
        out[kind] = a.astype(np.float32)
    return out


def _log_strip(s, kind, srcmaps, moss_src):
    h, w = LG.STRIP_PX, LG.SIDE_PX
    ys_, xs_ = np.mgrid[0:h, 0:w].astype(np.float32)
    xs, ys = xs_ + 0.5, ys_ + 0.5
    us = xs / LG.PX_PER_STUD
    ang = -115.0 + 230.0 * ys / h
    rng = np.random.default_rng(300 + s)
    step = 2048 / (SIZE_M["wood_trunk_wall"] / STUD_M * PX)   # scan px per atlas px along the grain
    # Across the log the scan is used at its true scale (about 0.6 stud of one hewn band), so
    # the arc is several band segments, cross-faded where they meet instead of showing the
    # scan's dark joints. Along the log the scan is at true scale too.
    seg_px = 76.0
    m = 14

    def band_sample(salt, off):
        j = np.floor(ys / seg_px)
        t = ys - j * seg_px
        out = {k: np.zeros((h, w, 3), np.float32) for k in srcmaps}
        wsum = np.zeros((h, w, 1), np.float32)
        for dj in (0, -1, 1):
            jj = j + dj
            bi = ((jj.astype(np.int64) * 3 + s * 5 + salt) % 7)
            b0 = np.array([b[0] for b in BANDS], np.float32)[bi]
            b1 = np.array([b[1] for b in BANDS], np.float32)[bi]
            local = t - dj * seg_px          # this row's offset from segment jj's start
            across = b0 + m + local * step
            ok = (across > b0 + 2) & (across < b1 - 2)
            # weight: 1 inside the segment, fading over 10 px into its neighbours
            wgt = np.clip(1.0 - np.maximum(np.maximum(-local, local - seg_px), 0) / 10.0, 0, 1) * ok
            wgt = wgt[..., None]
            along = xs * step + off + jj * 613.0
            for k, v in srcmaps.items():
                out[k] += T.sample(v, along, across)[..., :3] * wgt
            wsum += wgt
        return {k: v / np.maximum(wsum, 1e-4) for k, v in out.items()}

    a1 = band_sample(0, rng.uniform(0, 2048))
    a2 = band_sample(4, rng.uniform(0, 2048))
    # two different samplings cross-faded over a 2.3-tile period, so the 4.5-stud repeat never lines up
    wgt = (0.5 + 0.5 * np.cos(2 * math.pi * us / (2.3 * SIZE_M["wood_trunk_wall"] / STUD_M) + rng.uniform(0, 6.3)))[..., None]
    col = lerp(a1["diff"], a2["diff"], wgt)
    nrm = lerp(a1["nor_gl"], a2["nor_gl"], wgt)
    rough = lerp(a1["rough"], a2["rough"], wgt)[..., 0]
    rough = 0.72 + 0.25 * np.clip(rough, 0, 1)   # weathered log: never satin
    # SurfaceAppearance has no normal strength: the 3.6x downsample flattened the scan's grain,
    # so its tilt is restored in the map itself
    nrm = nrm_tilt(nrm, 2.2, 2.2)

    # grade to the photo's logs: dark, grey-brown (albedo just above the B6 floor of 30)
    # whole-house review: the logs read cold blue-grey under the overcast sky; the photo's are warm
    # brown-black with grey tops. Warmer and a touch more saturated, same darkness
    target = {"clean": (50, 42, 35), "wet": (35, 30, 26), "sheltered": (58, 44, 33), "sill": (48, 41, 35), "rot": (42, 33, 27)}[kind]
    sat = {"clean": 0.6, "wet": 0.6, "sheltered": 0.8, "sill": 0.6, "rot": 0.65}[kind]
    col = grade(col, target, sat)
    # every log weathered on its own: tone and warmth vary log to log (review round 2: one even
    # charcoal)
    tone = rng.uniform(0.82, 1.18)
    warm = rng.uniform(-0.04, 0.05)
    col = col * tone * np.array([1 + warm, 1.0, 1 - warm], np.float32)
    top = smoothstep(15.0, 80.0, ang)
    bottom = smoothstep(-15.0, -85.0, ang)
    crev = smoothstep(80.0, 112.0, np.abs(ang))
    lum = T.luminance(col)
    # sun and rain on the upper face: silver-grey (the scan's own grain, desaturated and lifted)
    silver_amt = {"clean": 0.85, "wet": 0.12, "sheltered": 0.05, "sill": 0.6, "rot": 0.15}[kind]
    fib = np.clip((lum - lum.mean()) / (lum.std() + 1e-4), -1, 3)   # the scan's pale worn fibres
    grey = lum[..., None] * np.array([1.0, 0.97, 0.92], np.float32)
    col = lerp(col, grey * (1.55 + 0.5 * np.clip(fib, 0, None))[..., None], (top * silver_amt)[..., None])
    # shade and dirt underneath
    col = col * (1 - 0.4 * bottom)[..., None]
    if kind == "wet":
        # splash and damp: darker, and moss where water sits in the top crevice (pattern from the
        # moss in the worn_mossy_plasterwall scan)
        mg = T.sample(moss_src, xs * 1.0 + s * 97, ys * 1.0 + s * 31)[..., :3]
        green = np.clip((mg[..., 1] - 0.5 * (mg[..., 0] + mg[..., 2])) * 8, 0, 1)
        moss = green * smoothstep(55.0, 105.0, ang)
        algae = green * bottom
        col = col * 0.88
        col = lerp(col, grade(mg, (60, 70, 40), 0.9), (moss * 0.85)[..., None])
        col = lerp(col, C((52, 60, 42)), (algae * 0.4)[..., None])
        rough = lerp(rough, 0.95, moss)
        rough = lerp(rough, rough * 0.8, bottom)
    elif kind == "sill":
        edge = 0.75 + 0.5 * (T.luminance(col) - lum.mean()) * 4
        streak = np.exp(-((us - LG.SILL_STREAK_AT) / np.clip(edge, 0.4, 1.2)) ** 2)
        col = lerp(col, col * 0.45 + C((2, 4, 0)), np.clip(streak * 1.2, 0, 1)[..., None])
        rough = lerp(rough, rough * 0.8, streak)
    elif kind == "rot":
        soft = smoothstep(0.3, 0.7, 1 - T.luminance(a2["diff"]) * 2.2)
        col = col * (1 - 0.3 * soft)[..., None]
        rough = lerp(rough, 0.97, soft)
    col = lerp(col, C((18, 17, 16)), (crev * 0.95)[..., None])
    rough = lerp(rough, 0.95, crev)
    # crevice and the curve's lower part read deeper in the normal too (tilt toward the joint)
    return col, rough, nrm


def _tow_tile(src, i):
    """Tow (flax or jute caulking) between the courses: hessian_230's fibres, stretched along the
    joint, darkened by 60 years of weather, with moss where the joint holds water."""
    n = LG.STRIP_PX
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32) + 0.5
    off = 97.0 * i
    fib = scan(src, "hessian_230", "diff", PX * 2)
    c = T.sample(fib, xs * 0.6 + off, ys * 2.2 + off * 0.3)[..., :3]
    h = T.sample(scan(src, "hessian_230", "disp", PX * 2), xs * 0.6 + off, ys * 2.2 + off * 0.3)[..., 0]
    # weathered flax tow reads paler and browner than the logs round it (review: none visible)
    col = grade(c, (92, 80, 62), 0.6)
    mg = T.sample(scan(src, "worn_mossy_plasterwall", "diff"), xs + off, ys + off)[..., :3]
    green = np.clip((mg[..., 1] - 0.5 * (mg[..., 0] + mg[..., 2])) * 8, 0, 1)
    col = lerp(col, C((58, 66, 40)), (green * 0.6)[..., None])
    return col, 0.95 - 0.1 * h, 1.4 * h


def make_logs(src, tex):
    from .textures import _end_tile, save_set

    A = LG.ATLAS
    col = np.zeros((A, A, 3), np.float32)
    rough = np.zeros((A, A), np.float32)
    nrm = np.zeros((A, A, 3), np.float32) + np.array([0.5, 0.5, 1.0], np.float32)
    srcmaps = _log_source(src)
    moss_src = scan(src, "worn_mossy_plasterwall", "diff")
    kinds = {i: k for k, idx in LG.STRIPS.items() for i in idx}
    for s in range(16):
        c, r, n = _log_strip(s, kinds[s], srcmaps, moss_src)
        y0 = s * LG.STRIP_PX
        col[y0:y0 + 256, :LG.SIDE_PX] = c
        rough[y0:y0 + 256, :LG.SIDE_PX] = r
        nrm[y0:y0 + 256, :LG.SIDE_PX] = n
        print("LOGSTRIP", s, kinds[s], flush=True)
    for i in range(32):
        tu, tv, _ = LG.end_tile(i)
        x0, y0 = int(round(tu * A)), int(round(tv * A))
        c, r, h = _tow_tile(src, i) if i >= 28 else _end_tile(i)
        col[y0:y0 + 256, x0:x0 + 256] = c * (0.75 if i < 28 else 1.0)
        rough[y0:y0 + 256, x0:x0 + 256] = r
        nrm[y0:y0 + 256, x0:x0 + 256] = T.normal_from_height(h, 1.6)
    return save_set(tex, "LH_Logs", col, rough, normal=nrm)


# ------------------------------------------------------------------ roof sheet + boards (2048 atlas)
def _rust_layer(src, u_px, v_px, cause, off):
    rc = sample(scan(src, "rusty_metal_02", "diff"), u_px + off[0], v_px + off[1])[..., :3]
    rn = sample(scan(src, "rusty_metal_02", "nor_gl"), u_px + off[0], v_px + off[1])[..., :3]
    rr = sample(scan(src, "rusty_metal_02", "rough"), u_px + off[0], v_px + off[1])[..., 0]
    bd = sample(breakup(scan(src, "rusty_metal_02", "disp"))[..., None], u_px + off[0] * 0.7, v_px + off[1] * 1.3)[..., 0]
    mask = smoothstep(0.5, 0.58, np.clip(cause, 0, 1) * 0.85 + 0.45 * (bd - 0.5) + 0.12)
    return grade(rc, (84, 54, 38), 0.85), rn, rr, mask


def _panel_tile(src, t, xs, ys):
    rng = np.random.default_rng(900 + t)
    off = rng.uniform(0, 457, 2)
    ux, sv = xs / PX, ys / PX
    eave = 1 <= t <= 7
    lifted = t == 0
    g = scan(src, "green_metal_rust", "diff")
    # whole-house review: the roof read toy-bright mint under the open sky; 20 years unpainted, the
    # green has chalked to a dull grey olive, darker and patchy (palette: dark olive, forest green)
    paint = grade(sample(g, xs + off[0], ys + off[1])[..., :3], (50, 60, 48), 0.5)
    fade = T.sample(breakup(scan(src, "rusty_metal_02", "disp"))[..., None], xs * 0.15 + t * 61, ys * 0.15)[..., 0]
    paint = lerp(paint, paint * C((112, 112, 104)) / C((62, 70, 56)) * 0.62, np.clip(fade - 0.35, 0, 1)[..., None])
    pn = sample(scan(src, "green_metal_rust", "nor_gl"), xs + off[0], ys + off[1])[..., :3]
    pr = 0.66 + 0.32 * sample(scan(src, "green_metal_rust", "rough"), xs + off[0], ys + off[1])[..., 0]  # chalked old paint
    seam = np.exp(-np.minimum(ux, 2.0 - ux) / 0.13)
    lap = np.exp(-(5.0 - sv) / 0.35) + np.exp(-sv / 0.3) * 0.6
    drip = np.exp(-sv / 0.5) if (eave or lifted) else 0.0
    base = 0.2 if lifted else (0.16 if eave else 0.09)
    seam_bd = T.sample(breakup(scan(src, "rusty_metal_02", "disp"))[..., None], ys * 0.4 + t * 137, xs * 0.4)[..., 0]
    # whole-house review: rust drew an even outline round every sheet. Water runs down the slope
    # (toward sv = 0, the eave end): rust bleeds from the seams and the laps in streaks that grow
    # toward the eave; the seam itself rusts only in patches
    runoff = smoothstep(0.5, 0.78, T.fbm(ux * 7.0 + t * 3.1, sv * 0.35, octaves=4, seed=900 + t))
    runoff = runoff * (0.35 + 0.65 * smoothstep(5.0, 0.3, sv))
    seam_patch = seam * smoothstep(0.45, 0.7, seam_bd)
    cause = base + 0.35 * seam_patch + 0.45 * runoff + 0.25 * lap * (0.4 + seam_bd) + 0.6 * drip
    if lifted:
        cause = cause + 0.8 * np.exp(-((ux * 1.6 + sv * 0.6 - 2.2) / 0.15) ** 2)
    rc, rn, rr, rm = _rust_layer(src, xs, ys, cause, rng.uniform(0, 457, 2))
    col = lerp(paint, rc, rm[..., None])
    nrm = lerp(pn, rn, rm[..., None])
    rough = lerp(pr, rr, rm)
    return col, rough, nrm


def _board_strip(src, kind, xs, ys, seed):
    rng = np.random.default_rng(seed)
    off = rng.uniform(0, 400, 2)
    us = xs / PX
    rwd = scan(src, "rough_wood", "diff")
    # rough_wood's grain runs along the image's y: sample it transposed so grain runs along the board
    bare = grade(sample(rwd, ys + off[1], xs + off[0])[..., :3], (110, 106, 99), 0.35)
    bn = sample(scan(src, "rough_wood", "nor_gl"), ys + off[1], xs + off[0])[..., [1, 0, 2]]
    br = sample(scan(src, "rough_wood", "rough"), ys + off[1], xs + off[0])[..., 0]
    if kind == "grey":
        return bare, br, bn
    if kind == "dark":
        return grade(bare, (58, 50, 44), 0.5), br, bn
    if kind == "iron":
        p = grade(sample(scan(src, "green_metal_rust", "diff"), xs + off[0], ys + off[1])[..., :3], (62, 82, 58), 0.8)
        rc, rn, rr, rm = _rust_layer(src, xs, ys, np.full(xs.shape, 0.45, np.float32), off)
        pn = sample(scan(src, "green_metal_rust", "nor_gl"), xs + off[0], ys + off[1])[..., :3]
        return lerp(p, rc, rm[..., None]), lerp(0.62, rr, rm), lerp(pn, rn, rm[..., None])
    pw = scan(src, "PaintedWood007C", "diff")
    paint = grade(sample(pw, xs + off[0], ys + off[1])[..., :3], (184, 168, 140), 0.7)
    pn = sample(scan(src, "PaintedWood007C", "nor_gl"), xs + off[0], ys + off[1])[..., :3]
    pr = sample(scan(src, "PaintedWood007C", "rough"), xs + off[0], ys + off[1])[..., 0]
    bd = sample(breakup(scan(src, "rusty_metal_02", "disp"))[..., None], xs * 1.3 + off[1], ys * 2.5 + off[0])[..., 0]
    cause = np.full(xs.shape, 0.18 if kind != "fascia" else 0.25, np.float32)
    if kind == "cream_splash":
        splash = smoothstep(2.6, 0.5, us)  # u = height above the board's foot (off 0)
        cause = cause + 0.6 * splash
    flake = smoothstep(0.5, 0.56, cause + 0.6 * (bd - 0.5))
    col = lerp(paint, bare, flake[..., None])
    nrm = lerp(pn, bn, flake[..., None])
    rough = lerp(pr, br, flake)
    if kind == "cream_splash":
        col = lerp(col, col * C((150, 136, 114)) / C((184, 168, 140)) * 0.8, (splash * 0.7)[..., None])
    return col, rough, nrm


def make_roof(src, tex):
    from . import build as BD
    from .textures import save_set

    P = BD.ROOF_PX
    col = np.zeros((P, P, 3), np.float32)
    rough = np.zeros((P, P), np.float32)
    nrm = np.zeros((P, P, 3), np.float32)
    for t in range(16):
        ys_, xs_ = np.mgrid[0:BD.PANEL_H_PX, 0:BD.PANEL_W_PX].astype(np.float32)
        c, r, n = _panel_tile(src, t, xs_ + 0.5, ys_ + 0.5)
        x0, y0 = (t % 8) * BD.PANEL_W_PX, (t // 8) * BD.PANEL_H_PX
        col[y0:y0 + BD.PANEL_H_PX, x0:x0 + BD.PANEL_W_PX] = c
        rough[y0:y0 + BD.PANEL_H_PX, x0:x0 + BD.PANEL_W_PX] = r
        nrm[y0:y0 + BD.PANEL_H_PX, x0:x0 + BD.PANEL_W_PX] = n
    for kind, k in BD.BOARDS.items():
        ys_, xs_ = np.mgrid[0:128, 0:P].astype(np.float32)
        c, r, n = _board_strip(src, kind, xs_ + 0.5, ys_ + 0.5, 1200 + k * 17)
        y0 = BD.BOARD_ROW0 + k * 128
        col[y0:y0 + 128] = c
        rough[y0:y0 + 128] = r
        nrm[y0:y0 + 128] = n
    return save_set(tex, "LH_Roof", col, rough, normal=nrm)


# ------------------------------------------------------------------ unique unwraps (baked masks)
def tri(tex, P, N):
    """Triplanar sample (dominant axis) of a 128 px/stud scan at world positions."""
    ax = np.argmax(np.abs(N), axis=2)
    u = np.where(ax == 0, P[..., 1], P[..., 0]) * PX
    v = np.where(ax == 2, P[..., 1], P[..., 2]) * PX
    return T.sample(tex, u, v)


def make_trim(src, tex, objs, size=2048):
    from .textures import bake_masks, save_set

    P, N, ao, edge, kind, valid = bake_masks(objs, size, "LH_Trim")
    up = np.clip(N[..., 2], 0, 1)
    z = P[..., 2]
    apron = smoothstep(L.WIN_Z0 + 0.5, L.WIN_Z0 - 1.5, z) * (kind != 14)
    # whole-house fix pass: the photo's trim is warm beige to ochre; with more of it flaked the
    # old cream and grey bare wood went neutral and read mint under the overcast sky
    paint = grade(tri(scan(src, "PaintedWood007C", "diff"), P, N)[..., :3], (194, 170, 128), 0.8, mask=valid)
    ph = tri(scan(src, "PaintedWood007C", "disp"), P, N)[..., 0]
    pr = tri(scan(src, "PaintedWood007C", "rough"), P, N)[..., 0]
    bare = grade(tri(scan(src, "rough_wood", "diff"), P, N)[..., :3], (118, 106, 90), 0.45, mask=valid)
    bh = tri(scan(src, "rough_wood", "disp"), P, N)[..., 0]
    br = tri(scan(src, "rough_wood", "rough"), P, N)[..., 0]
    bd = tri(breakup(scan(src, "rusty_metal_02", "disp"))[..., None], P * 1.7, N)[..., 0]
    from .textures import n3

    casing = kind == 14
    # rain off the casing cap and the cornice runs down the boards: vertical streaks (noise
    # stretched 12x along z), strongest under the cap and fading down the wall
    streak = smoothstep(0.55, 0.75, T.fbm(P[..., 0] * 9.0 + P[..., 1] * 9.0, P[..., 2] * 0.75, octaves=3, seed=71))
    under_cap = smoothstep(L.EAVE_SOFFIT_Z - 7.0, L.EAVE_SOFFIT_Z - 0.4, z)
    # the casing foot: splash from the ground, soil and wet rot up to about 2.5 studs, uneven
    foot = smoothstep(2.6, 0.7, z + 0.9 * (n3(P, 1.3, 72) - 0.5)) * casing
    cause = 0.1 + 0.35 * up + 0.3 * edge + 0.25 * apron + 0.55 * foot + 0.12 * streak * under_cap
    # whole-house review: the trim read clean and kept up (8% flaked); 20 years unpainted leaves
    # most tops, edges and aprons bare grey wood and patches on the flat boards too
    flake = smoothstep(0.36, 0.44, cause + 0.6 * (bd - 0.5))
    # thin old paint: the board's grain shows through it everywhere, more where it has chalked
    grain = smoothstep(-0.05, 0.08, T.luminance(bare) - T.luminance(bare).mean())
    paint = lerp(paint, paint * 0.86, (grain * 0.5)[..., None])
    # paint batches and sun: a slow drift in tone and warmth, so no two boards match
    drift = n3(P, 0.35, 73) - 0.5
    paint = paint * (1 + 0.16 * drift)[..., None] * np.array([1.0, 0.99, 0.97], np.float32)
    paint = lerp(paint, paint * C((150, 140, 120)) / C((184, 168, 140)), (streak * under_cap * 0.55)[..., None])
    col = lerp(paint, bare, flake[..., None])
    # soil and damp at the foot
    col = lerp(col, col * C((96, 84, 66)) / C((184, 168, 140)), (foot * 0.75)[..., None])
    cav = np.clip((1.0 - ao) * 1.8, 0, 1)
    col = col * (1 - 0.35 * cav)[..., None]
    dust = up * smoothstep(0.45, 0.6, bd)
    col = lerp(col, col * C((170, 154, 126)) / C((184, 168, 140)), (dust * 0.6)[..., None])
    # moss and lichen on flat tops that hold water and dirt (sill boards, cornice tops, steps of the
    # mouldings), patchy, thickest in the bare wood where the paint has gone
    # (first try tinted every board mint: only truly flat tops now, in patches)
    mossy = smoothstep(0.88, 0.98, up) * smoothstep(0.55, 0.7, n3(P, 2.2, 74)) * (0.3 + 0.7 * flake)
    mcol = grade(tri(scan(src, "worn_mossy_plasterwall", "diff"), P, N)[..., :3], (72, 72, 50), 0.7, mask=valid)
    print("WEARMAP trim moss share %.3f, up>0.9 share %.3f" % (float(mossy[valid].mean()), float((up[valid] > 0.9).mean())))
    col = lerp(col, mcol, (mossy * 0.75)[..., None])
    rough = lerp(pr, br, flake) + 0.08 * cav + 0.08 * foot
    rough = lerp(rough, 0.97, mossy)
    height = (1 - flake) * 0.8 + 0.6 * ph * (1 - flake) + 0.6 * bh * flake + 0.4 * mossy
    col = np.where(valid[..., None], col, C((150, 140, 124)))
    print("WEARMAP trim flake share %.2f" % float(flake[valid].mean()))
    return save_set(tex, "LH_Trim", col, rough, height=height, strength=1.2, valid=valid)


def make_plinth(src, tex, objs, size=1024):
    from .textures import bake_masks, save_set

    P, N, ao, edge, kind, valid = bake_masks(objs, size, "LH_Plinth")
    pc = tri(scan(src, "worn_mossy_plasterwall", "diff"), P, N)[..., :3]
    ph = tri(scan(src, "worn_mossy_plasterwall", "disp"), P, N)[..., 0]
    pr = tri(scan(src, "worn_mossy_plasterwall", "rough"), P, N)[..., 0]
    plaster = grade(pc, (112, 106, 96), 0.8)
    z = P[..., 2]
    hb = breakup(ph[..., None])
    tide = 0.2 + 0.12 * (hb - 0.5)
    damp = smoothstep(tide + 0.04, tide - 0.04, z)
    col = lerp(plaster, plaster * 0.6, damp[..., None])
    lost = smoothstep(0.58, 0.62, (1 - hb) * 0.7 + 0.2 * damp + 0.15 * edge)
    col = lerp(col, grade(pc, (96, 92, 86), 0.4), lost[..., None])
    rough = lerp(pr, pr * 0.85, damp)
    height = ph - 0.5 * lost
    soil = kind == 4
    leaves = scan(src, "forest_leaves_04", "diff")
    lc = T.sample(leaves, P[..., 0] * PX, P[..., 1] * PX)[..., :3]
    lh = T.sample(scan(src, "forest_leaves_04", "disp"), P[..., 0] * PX, P[..., 1] * PX)[..., 0]
    lr = T.sample(scan(src, "forest_leaves_04", "rough"), P[..., 0] * PX, P[..., 1] * PX)[..., 0]
    sc = grade(lc, (70, 58, 44), 0.7)
    wall_dist = getattr(L, "wall_dist", None)
    dw = wall_dist(P) if wall_dist else np.minimum(np.abs(P[..., 0] + 0.15), np.abs(P[..., 1] + 0.15))
    near = smoothstep(1.2, 0.0, dw)
    sc = sc * (1 - 0.25 * near)[..., None]  # wetter against the wall, where the roof drips
    col = np.where(soil[..., None], sc, col)
    rough = np.where(soil, lr, rough)
    height = np.where(soil, lh, height)
    return save_set(tex, "LH_Plinth", col, rough, height=height, strength=1.4, valid=valid)


def make_metal(src, tex, objs, size=512):
    from .textures import bake_masks, save_set

    P, N, ao, edge, kind, valid = bake_masks(objs, size, "LH_Metal")
    z = P[..., 2]
    g = tri(scan(src, "green_metal_rust", "diff"), P, N)[..., :3]
    paint = grade(g, (30, 56, 46), 0.8)
    gh = tri(scan(src, "green_metal_rust", "disp"), P, N)[..., 0]
    gr = 0.55 + 0.4 * tri(scan(src, "green_metal_rust", "rough"), P, N)[..., 0]  # chalked old paint
    joint = np.zeros_like(z)
    z_top = L.EAVE_SOFFIT_Z - 3.0
    for zc in [2.6 + 3.0 * i for i in range(int((z_top - 2.6) / 3.0) + 1)]:
        joint = np.maximum(joint, np.exp(-((z - zc) / 0.25) ** 2))
    joint = np.maximum(joint, smoothstep(1.9, 1.0, z))
    joint = np.maximum(joint, smoothstep(z_top - 0.5, z_top + 0.1, z) * 0.7)
    rc = tri(scan(src, "rusty_metal_02", "diff"), P, N)[..., :3]
    bd = tri(breakup(scan(src, "rusty_metal_02", "disp"))[..., None], P * 1.5, N)[..., 0]
    rm = smoothstep(0.5, 0.58, 0.7 * joint + 0.45 * (bd - 0.5) + 0.08)
    col = lerp(paint, grade(rc, (84, 54, 38), 0.85), rm[..., None])
    col = col * (1 - 0.3 * np.clip((1 - ao) * 1.5, 0, 1))[..., None]
    rough = lerp(gr, 0.88, rm)
    height = gh * (1 - rm) + 0.6 * bd * rm
    return save_set(tex, "LH_Metal", col, rough, height=height, strength=1.0, valid=valid)
