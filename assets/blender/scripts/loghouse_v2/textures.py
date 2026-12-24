"""Texture sets for the v2 log house test piece (SHEET: LOG TERRACE HOUSE, TEXTURES; SHEET: BLENDER
BUILD QUALITY B2-B6). Six SurfaceAppearance sets:

    LH_Logs   4096  shared log atlas: 16 strips (clean, wet, sheltered, sill, rot) + end grain + tow
    LH_Roof   2048  16 roof-iron panel tiles + 6 board strips (casing, eave woodwork, gable, deck)
    LH_Trim   2048  surround + window frames (unique unwrap; wear from baked geometry masks)
    LH_Plinth 1024  plastered footing + soil bank
    LH_Glass  1024  panes (per-pane state), shards, inside boards, the room, the curtain
    LH_Metal   512  the downpipe

Every map is made here from CC0 scans (docs/CREDITS.md) and procedural layers placed by cause
(rain on tops, splash at the foot, a streak under the sill, rust at seams and joints). No light is
baked into any albedo: AO is only used as a mask for where dirt gathers. Normal maps are OpenGL.

Wear table (item, where, cause) is printed as WEAR lines for the report."""

import math
import os

import bpy
import numpy as np

from . import layout as L
from . import logs as LG
from . import texlib as T
from .texlib import fbm, lerp, smoothstep, srgb

C = srgb
ALB_MIN, ALB_MAX = 32 / 255, 236 / 255

WEAR = [
    ("logs, upper faces", "top 1/3 of every log", "sun and rain: silver-grey, fine checks"),
    ("logs, undersides", "lower 1/3", "shade and dirt: darker brown"),
    ("logs, bottom 2-3 courses", "wet strips 6-8, beams", "splash and rising damp: dark, algae, moss in the top crevice"),
    ("logs, top 2 courses", "sheltered strips 9-11", "under the eave: browner, less grey, dust"),
    ("logs below the sill", "sill strips 12-13 at the window", "water off the sill: dark streak with mildew"),
    ("side wall course 2 at the corner", "rot strips 14-15", "water from the downpipe outlet: punky rot, fungus"),
    ("log ends", "end-grain tiles", "water wicks into end grain: darker, radial checks"),
    ("surround and frames", "top faces, edges, apron", "rain sits on ledges: paint flakes to bare grey wood"),
    ("surround", "below ledges", "runoff: dirt streaks"),
    ("surround", "recesses", "dirt gathers where rain doesn't wash"),
    ("corner casing", "first 2 studs above the plinth", "rain splash: damp, soil specks, paint lost"),
    ("roof iron", "seams, cross laps, the eave drip", "water held at joints: rust, streaks down the slope"),
    ("roof iron", "lifted corner sheet", "wind: crease, cracked paint, more rust"),
    ("fascia", "under the eave drip", "rust run-off from the iron"),
    ("downpipe", "collars, outlet, funnel", "joints hold water: rust, runs below"),
    ("plinth", "bottom band, washed top", "splash and damp: tide line, algae, lost plaster"),
    ("glass", "edges of every pane", "20 years of dust and grime: opaque edges, rain streaks"),
    ("glass", "two panes", "impact (star) and frost (cracked); one pane gone"),
]


# ------------------------------------------------------------------ shared
def _src(src, name, kind, size):
    return T.load(os.path.join(src, name, f"{name}_{kind}_2k.jpg"), size=(size, size))


def finish_color(c):
    return np.clip(c, ALB_MIN, ALB_MAX)


def save_set(tex, name, col, rough, height=None, normal=None, metal=None, alpha=None, strength=2.0, valid=None):
    if normal is None:
        normal = T.normal_from_height(height, strength)
    if metal is None:
        metal = np.zeros(rough.shape, np.float32)
    col = finish_color(col)
    paths = {
        "color": os.path.join(tex, f"{name}_color.png"),
        "normal": os.path.join(tex, f"{name}_normal.png"),
        "rough": os.path.join(tex, f"{name}_rough.png"),
        "metal": os.path.join(tex, f"{name}_metal.png"),
    }
    T.save(T.to_rgba(col, alpha), paths["color"])
    T.save(T.to_rgba(normal), paths["normal"], non_color=True)
    T.save(np.clip(rough, 0.04, 1.0), paths["rough"], non_color=True)
    T.save(metal, paths["metal"], non_color=True)
    print("TEX", name, col.shape[1], "px", "B1", T.block_test(col, valid=valid), "B6", T.albedo_range(col, valid))
    return paths


def grid(h, w, x0=0.0, y0=0.0):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    return xs + x0 + 0.5, ys + y0 + 0.5


# ------------------------------------------------------------------ LH_Logs atlas (4096)


def _end_tile(i):
    n = LG.STRIP_PX
    xs, ys = grid(n, n)
    rng = np.random.default_rng(500 + i)
    cx, cy = 128 + rng.uniform(-6, 6), 128 + rng.uniform(-6, 6)
    dx, dy = xs - cx, ys - cy
    r = np.hypot(dx, dy) / 116.0
    th = np.arctan2(dy, dx)
    warp = fbm(xs * 0.03, ys * 0.03, octaves=3, seed=600 + i)
    rings = 0.5 + 0.5 * np.sin(r * 2 * math.pi * rng.uniform(14, 22) + 3.5 * warp)
    col = lerp(C((112, 98, 84)), C((74, 64, 56)), (rings * 0.55)[..., None])
    col = lerp(col, C((96, 94, 90)), 0.45)
    crack = np.zeros_like(r)
    for k in range(rng.integers(2, 5)):
        t0 = rng.uniform(-math.pi, math.pi)
        reach = rng.uniform(0.45, 1.0)
        d = np.angle(np.exp(1j * (th - t0)))
        wid = 0.9 + 1.6 * r
        crack = np.maximum(crack, np.exp(-((d * r * 116) / wid) ** 2) * (r > 0.08) * (r < reach))
    pith = np.exp(-(r / 0.05) ** 2)
    col = lerp(col, C((52, 44, 38)), np.clip(pith * 0.8, 0, 1)[..., None])
    col = lerp(col, C((40, 36, 32)), (crack * 0.9)[..., None])
    rim = smoothstep(0.86, 0.97, r)
    col = lerp(col, C((58, 48, 40)), rim[..., None])
    col = col * (0.78 + 0.12 * smoothstep(-60, 60, dy))[..., None]   # end grain wicks water: darker, worst low
    rough = 0.88 + 0.06 * rings
    height = 0.4 * rings - 2.0 * crack - 0.5 * rim
    return col, rough, height


def _tow_tile(i):
    n = LG.STRIP_PX
    xs, ys = grid(n, n)
    f = fbm(xs * 0.02, ys * 0.3, octaves=4, seed=700 + i)
    st = fbm(xs * 0.05, ys * 1.1, octaves=2, seed=710 + i)
    col = lerp(C((48, 42, 34)), C((104, 92, 70)), smoothstep(0.3, 0.7, f * 0.7 + st * 0.3)[..., None])
    g = smoothstep(0.5, 0.7, fbm(xs * 0.01, ys * 0.02, octaves=2, seed=720 + i))
    col = lerp(col, C((76, 82, 54)), (g * 0.5)[..., None])
    return col, 0.95 - 0.05 * st, 1.5 * f + 0.6 * st



# ------------------------------------------------------------------ baked masks for unique unwraps
def _cycles(samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "HIP"
        prefs.get_devices()
        ok = False
        for d in prefs.devices:
            d.use = d.type in ("HIP", "CPU")
            ok = ok or d.type == "HIP"
        sc.cycles.device = "GPU" if ok else "CPU"
    except Exception as e:  # noqa: BLE001
        print("CYCLES device fallback", e)
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False


def _link(nt, a, b):
    nt.links.new(a, b)


def bake_masks(objs, size, mat_name, samples=16):
    """Bakes world position, world normal and (AO, edge, part kind) for objects sharing one
    material, into float images; returns numpy arrays (H, W, 3) and the bounds."""
    _cycles(samples)
    sc = bpy.context.scene
    sc.render.bake.margin = 8
    sc.render.bake.use_clear = True
    lo = np.array([min((o.matrix_world @ v.co)[i] for o in objs for v in o.data.vertices) for i in range(3)])
    hi = np.array([max((o.matrix_world @ v.co)[i] for o in objs for v in o.data.vertices) for i in range(3)])
    m = bpy.data.materials[mat_name]
    m.use_nodes = True
    out = {}
    for pas in ("pos", "nrm", "aoe"):
        nt = m.node_tree
        nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        _link(nt, em.outputs[0], o.inputs[0])
        geo_n = nt.nodes.new("ShaderNodeNewGeometry")
        if pas == "pos":
            sub = nt.nodes.new("ShaderNodeVectorMath")
            sub.operation = "SUBTRACT"
            sub.inputs[1].default_value = tuple(lo)
            div = nt.nodes.new("ShaderNodeVectorMath")
            div.operation = "DIVIDE"
            div.inputs[1].default_value = tuple(np.maximum(hi - lo, 1e-3))
            _link(nt, geo_n.outputs["Position"], sub.inputs[0])
            _link(nt, sub.outputs[0], div.inputs[0])
            _link(nt, div.outputs[0], em.inputs["Color"])
        elif pas == "nrm":
            mul = nt.nodes.new("ShaderNodeVectorMath")
            mul.operation = "MULTIPLY_ADD"
            mul.inputs[1].default_value = (0.5, 0.5, 0.5)
            mul.inputs[2].default_value = (0.5, 0.5, 0.5)
            _link(nt, geo_n.outputs["Normal"], mul.inputs[0])
            _link(nt, mul.outputs[0], em.inputs["Color"])
        else:
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao.samples = 16
            ao.inputs["Distance"].default_value = 0.6
            bev = nt.nodes.new("ShaderNodeBevel")
            bev.samples = 8
            bev.inputs["Radius"].default_value = 0.04
            dot = nt.nodes.new("ShaderNodeVectorMath")
            dot.operation = "DOT_PRODUCT"
            _link(nt, bev.outputs["Normal"], dot.inputs[0])
            _link(nt, geo_n.outputs["Normal"], dot.inputs[1])
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            _link(nt, dot.outputs["Value"], inv.inputs[1])
            sc_ = nt.nodes.new("ShaderNodeMath")
            sc_.operation = "MULTIPLY"
            sc_.use_clamp = True
            sc_.inputs[1].default_value = 6.0
            _link(nt, inv.outputs[0], sc_.inputs[0])
            at = nt.nodes.new("ShaderNodeAttribute")
            at.attribute_name = "kind"
            kd = nt.nodes.new("ShaderNodeMath")
            kd.operation = "DIVIDE"
            kd.inputs[1].default_value = 16.0
            _link(nt, at.outputs["Fac"], kd.inputs[0])
            cc = nt.nodes.new("ShaderNodeCombineColor")
            _link(nt, ao.outputs["AO"], cc.inputs[0])
            _link(nt, sc_.outputs[0], cc.inputs[1])
            _link(nt, kd.outputs[0], cc.inputs[2])
            _link(nt, cc.outputs[0], em.inputs["Color"])
        img = bpy.data.images.new(f"_bake_{mat_name}_{pas}", size, size, alpha=False, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img
        nt.nodes.active = tn
        bpy.ops.object.select_all(action="DESELECT")
        for ob in objs:
            ob.hide_render = False  # kit masters are hidden from renders in a saved file; bakes need them
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.bake(type="EMIT", margin=8, use_clear=True)
        a = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(a)
        out[pas] = a.reshape(size, size, 4)[..., :3].copy()
        bpy.data.images.remove(img)
        print("BAKED", mat_name, pas, flush=True)
    P = lo + out["pos"] * (hi - lo)
    N = out["nrm"] * 2 - 1
    valid = np.abs(out["nrm"]).sum(axis=2) > 0.05
    ao = out["aoe"][..., 0]
    edge = out["aoe"][..., 1]
    kind = np.rint(out["aoe"][..., 2] * 16).astype(np.int32)
    return P, N, ao, edge, kind, valid


def n3(P, f, seed, octaves=4):
    """3D fbm on world position (continuous across UV islands)."""
    return fbm(P[..., 0] * f, P[..., 2] * f, P[..., 1] * f, octaves=octaves, seed=seed)


def make_glass(tex, objs, size=1024):
    from .build import PANES

    P, N, ao, edge, kind, valid = bake_masks(objs, size, "LH_Glass")
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    col = np.zeros(P.shape, np.float32) + C((120, 112, 100))
    rough = np.full(x.shape, 0.9, np.float32)
    height = np.zeros(x.shape, np.float32)
    alpha = np.ones(x.shape, np.float32)
    # panes (kind 10-13) and shards (5)
    pane = (kind >= 10) | (kind == 5)
    d_edge = np.full(x.shape, 0.6, np.float32)
    from .build import GLASS_VARIANTS

    all_panes = [(kx, p) for kx, panes in GLASS_VARIANTS for p in panes]
    for kx, (_, a, b, c, d, _st) in all_panes:
        x0, x1, z0, z1 = L.WIN_X + kx + a, L.WIN_X + kx + b, L.WIN_Z0 + c, L.WIN_Z0 + d
        inside = (x >= x0 - 0.02) & (x <= x1 + 0.02) & (z >= z0 - 0.02) & (z <= z1 + 0.02)
        de = np.minimum.reduce([x - x0, x1 - x, z - z0, z1 - z])
        d_edge = np.where(inside, np.clip(de, 0, 0.6), d_edge)
    film = fbm(x * 2.0, z * 2.0, y * 3.0, octaves=4, seed=51)
    rain = smoothstep(0.58, 0.8, fbm(x * 14.0, z * 0.7, octaves=3, seed=52))
    grime = np.exp(-d_edge / 0.22)
    g_alpha = 0.05 + 0.3 * grime + 0.04 * film + 0.06 * rain
    g_col = lerp(C((70, 78, 74)), C((96, 90, 78)), np.clip(grime * 0.8 + film * 0.3, 0, 1)[..., None])
    g_rough = 0.06 + 0.55 * np.clip(grime + film * 0.4, 0, 1)
    boarded = kind == 13
    g_alpha = np.where(boarded, np.clip(g_alpha + 0.3, 0, 0.95), g_alpha)
    # cracked: a frost crack network; star: an impact with radial and ring cracks and a hole
    # cracked (review round 2: the drawn web read as a sticker): a few long cracks that wander
    # from one stress point at the lower corner, where the sash has sagged, out to the putty, each
    # forking once; thin, catching light only along their length
    crk = np.zeros_like(x)
    crng = np.random.default_rng(53)
    for kx, (_, a, b, c, d, st) in all_panes:
        if st != "cracked":
            continue
        x0, x1, z0, z1 = L.WIN_X + kx + a, L.WIN_X + kx + b, L.WIN_Z0 + c, L.WIN_Z0 + d
        m = (x >= x0) & (x <= x1) & (z >= z0) & (z <= z1)
        px, pz = x[m], z[m]
        acc = np.zeros_like(px)
        origin = (x1 - 0.12, z0 + 0.18)
        for n in range(5):
            cx, cz = origin
            ang = math.radians(100 + 38 * n + crng.uniform(-12, 12))
            fork = crng.integers(3, 7)
            for k in range(40):
                ang += crng.uniform(-0.35, 0.35)
                nx_, nz_ = cx + 0.09 * math.cos(ang), cz + 0.09 * math.sin(ang)
                ex, ez = nx_ - cx, nz_ - cz
                tt = np.clip(((px - cx) * ex + (pz - cz) * ez) / (ex * ex + ez * ez), 0, 1)
                dist = np.hypot(px - cx - tt * ex, pz - cz - tt * ez)
                w = 0.006 * (1 - 0.5 * k / 40)
                acc = np.maximum(acc, np.exp(-(dist / w) ** 2) * (0.85 - 0.4 * k / 40))
                if k == fork:
                    bx, bz, ba = nx_, nz_, ang + crng.choice((-1, 1)) * 0.7
                    for _k in range(10):
                        ba += crng.uniform(-0.3, 0.3)
                        qx, qz = bx + 0.08 * math.cos(ba), bz + 0.08 * math.sin(ba)
                        fx, fz = qx - bx, qz - bz
                        t2 = np.clip(((px - bx) * fx + (pz - bz) * fz) / (fx * fx + fz * fz), 0, 1)
                        d2 = np.hypot(px - bx - t2 * fx, pz - bz - t2 * fz)
                        acc = np.maximum(acc, np.exp(-(d2 / 0.004) ** 2) * 0.5)
                        bx, bz = qx, qz
                        if not (x0 < bx < x1 and z0 < bz < z1):
                            break
                cx, cz = nx_, nz_
                if not (x0 < cx < x1 and z0 < cz < z1):
                    break
        crk[m] = acc
    cracked = kind == 11
    star = kind == 12
    sx, sz = L.WIN_X + 0.85, L.WIN_Z0 + 1.45
    r = np.hypot(x - sx, z - sz)
    th = np.arctan2(z - sz, x - sx)
    rays = np.zeros_like(r)
    rng = np.random.default_rng(55)
    for _ in range(11):
        t0 = rng.uniform(-math.pi, math.pi)
        reach = rng.uniform(0.5, 1.4)
        dd = np.angle(np.exp(1j * (th - t0))) * r
        rays = np.maximum(rays, np.exp(-(dd / 0.012) ** 2) * (r < reach))
    rings = np.exp(-((r - 0.22 - 0.02 * np.sin(th * 3)) / 0.012) ** 2) + np.exp(-((r - 0.45 - 0.04 * np.sin(th * 5)) / 0.012) ** 2) * 0.6
    hole = r < 0.1 + 0.03 * np.sin(th * 7)
    lines = np.where(cracked, crk, 0) + np.where(star, np.clip(rays + rings * (r < 0.6), 0, 1), 0)
    g_alpha = np.clip(g_alpha + lines * 0.35, 0, 1)
    g_col = lerp(g_col, C((150, 156, 150)), (np.clip(lines, 0, 1) * 0.6)[..., None])
    g_alpha = np.where(star & hole, 0.0, g_alpha)
    col = np.where(pane[..., None], g_col, col)
    alpha = np.where(pane, np.clip(g_alpha, 0, 1), alpha)
    rough = np.where(pane, g_rough, rough)
    # inside boards (6): grey bare boards, grain along x
    bg = fbm(x * 0.4, z * 10.0, y * 3.0, octaves=4, seed=56)
    bc = C((102, 94, 82)) * (0.8 + 0.4 * bg)[..., None]
    ib = kind == 6
    col = np.where(ib[..., None], bc, col)
    rough = np.where(ib, 0.85, rough)
    height = np.where(ib, bg, height)
    # room (7): faded wallpaper peeling off plaster, stained ceiling, dark floor
    room = kind == 7
    stripe = 0.5 + 0.5 * np.sin(x * 2 * math.pi / 0.55 + 0.4 * np.sin(z * 3))
    motif = smoothstep(0.55, 0.7, fbm(x * 5, z * 5, octaves=2, seed=57)) * stripe
    paper = lerp(C((64, 56, 46)), C((52, 40, 36)), (motif * 0.5)[..., None])
    peel = smoothstep(0.64, 0.68, fbm(x * 3.0, z * 0.5, y, octaves=4, seed=58) + 0.1 * smoothstep(L.WIN_Z1, L.WIN_Z1 + 1.5, z))
    wall = lerp(paper, C((74, 70, 62)), peel[..., None])
    mould = smoothstep(0.55, 0.75, fbm(x * 2, z * 2, octaves=3, seed=59)) * smoothstep(L.WIN_Z1 - 1, L.WIN_Z1 + 1.5, z)
    wall = lerp(wall, C((58, 58, 48)), (mould * 0.7)[..., None])
    floor = C((40, 34, 30)) * (0.8 + 0.4 * fbm(x * 0.5, y * 8, octaves=3, seed=60))[..., None]
    ceil = lerp(C((70, 66, 60)), C((56, 48, 38)), smoothstep(0.5, 0.7, fbm(x * 1.5, y * 1.5, octaves=3, seed=61))[..., None])
    rc = np.where((N[..., 2] > 0.7)[..., None], floor, np.where((N[..., 2] < -0.7)[..., None], ceil, wall))
    col = np.where(room[..., None], rc, col)
    rough = np.where(room, 0.92, rough)
    height = np.where(room, peel * 0.8, height)
    # curtain (8): faded fabric, faint stripes, dust on folds' tops, a stain
    cur = kind == 8
    weave = 0.5 + 0.5 * np.sin(z * 2 * math.pi / 0.4)
    cc = lerp(C((86, 78, 62)), C((72, 64, 52)), (weave * 0.4)[..., None])
    cc = lerp(cc, C((92, 82, 64)), (smoothstep(0.55, 0.75, fbm(x * 2, z * 1, octaves=3, seed=62)) * 0.6)[..., None])
    col = np.where(cur[..., None], cc, col)
    rough = np.where(cur, 0.96, rough)
    height = np.where(cur, 0.2 * fbm(x * 30, z * 30, octaves=2, seed=63), height)
    # whole house: the water damage under the roof hole (15 ceiling, 16 floor), alpha-cut overlays
    # on the interior's own ceiling and floor; a ring where the water spread, mould in its middle
    r = np.hypot((x + 13.0) / 2.4, (y + 5.0) / 2.7)
    wob = fbm(x * 1.5, y * 1.5, octaves=3, seed=65) - 0.5
    blot = smoothstep(0.95, 0.35, r + 0.3 * wob)
    ring = np.exp(-((r + 0.3 * wob - 0.82) / 0.06) ** 2)
    mould = smoothstep(0.55, 0.7, fbm(x * 6, y * 6, octaves=3, seed=66)) * smoothstep(0.85, 0.2, r)
    ceil_st = kind == 15
    sc = lerp(C((96, 76, 50)), C((30, 28, 22)), mould[..., None])
    sc = lerp(sc, C((70, 52, 34)), (ring * 0.7)[..., None])
    col = np.where(ceil_st[..., None], sc, col)
    alpha = np.where(ceil_st, np.clip(blot * 0.5 + ring * 0.6 + mould * 0.5, 0, 0.95), alpha)
    rough = np.where(ceil_st, 0.9, rough)
    floor_st = kind == 16
    boards = 0.5 + 0.5 * np.sin(x * 2 * math.pi / 0.55)
    fc = lerp(C((34, 28, 22)), C((26, 22, 18)), (boards * 0.5)[..., None])
    col = np.where(floor_st[..., None], fc, col)
    alpha = np.where(floor_st, np.clip(blot * 0.85, 0, 0.9), alpha)
    rough = np.where(floor_st, 0.35 + 0.5 * (1 - blot), rough)
    return save_set(tex, "LH_Glass", col, rough, height=height, alpha=alpha, strength=1.0, valid=valid)


# ------------------------------------------------------------------ final shaders
def build_material(mat_name, paths, alpha=False):
    m = bpy.data.materials[mat_name]
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _link(nt, bs.outputs[0], out.inputs[0])

    def img(key, non_color):
        im = bpy.data.images.load(paths[key], check_existing=True)
        im.reload()
        im.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        if key == "color" and alpha:
            im.alpha_mode = "STRAIGHT"
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = im
        n.interpolation = "Linear"
        return n

    c = img("color", False)
    # SurfaceAppearance.Color in Studio: the object colour multiplies the map (white = none)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    _link(nt, c.outputs["Color"], mix.inputs[6])
    _link(nt, oi.outputs["Color"], mix.inputs[7])
    _link(nt, mix.outputs[2], bs.inputs["Base Color"])
    if alpha:
        _link(nt, c.outputs["Alpha"], bs.inputs["Alpha"])
    r = img("rough", True)
    _link(nt, r.outputs["Color"], bs.inputs["Roughness"])
    mt = img("metal", True)
    _link(nt, mt.outputs["Color"], bs.inputs["Metallic"])
    n = img("normal", True)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.space = "TANGENT"
    nm.uv_map = "UVMap"
    _link(nt, n.outputs["Color"], nm.inputs["Color"])
    _link(nt, nm.outputs["Normal"], bs.inputs["Normal"])


def objects_with(mat_name):
    """Objects to bake for a set: instances (whole house: linked copies of a kit master) are left out,
    their master carries the unwrap."""
    return [o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name == mat_name
            and "lh_instance" not in o and not o.name.startswith("RenderOnly_")]


SIZES = {}  # set size per material set (the whole house raises the unique-unwrap sets)


def make_all(root, src, tex, only=None):
    from . import scanmaps as SM

    os.makedirs(tex, exist_ok=True)
    T._perm(7)
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.data.uv_layers.active = o.data.uv_layers.get("UVMap") or o.data.uv_layers[0]
    jobs = {
        "LH_Logs": lambda: SM.make_logs(src, tex),
        "LH_Roof": lambda: SM.make_roof(src, tex),
        "LH_Trim": lambda: SM.make_trim(src, tex, objects_with("LH_Trim"), size=SIZES.get("LH_Trim", 2048)),
        "LH_Plinth": lambda: SM.make_plinth(src, tex, objects_with("LH_Plinth"), size=SIZES.get("LH_Plinth", 1024)),
        "LH_Glass": lambda: make_glass(tex, objects_with("LH_Glass"), size=SIZES.get("LH_Glass", 1024)),
        "LH_Metal": lambda: SM.make_metal(src, tex, objects_with("LH_Metal"), size=SIZES.get("LH_Metal", 512)),
    }
    for name, fn in jobs.items():
        if only and name not in only:
            paths = {k: os.path.join(tex, f"{name}_{k}.png") for k in ("color", "normal", "rough", "metal")}
            if not all(os.path.exists(p) for p in paths.values()):
                print("TEX skipped (not made yet)", name)
                continue
        else:
            paths = fn()
        build_material(name, paths, alpha=name == "LH_Glass")
    for w in WEAR:
        print("WEAR", " | ".join(w))
