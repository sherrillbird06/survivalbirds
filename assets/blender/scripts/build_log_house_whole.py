"""The job-1 log terrace, v2: THE WHOLE HOUSE (docs/log-house-prompt.md Part 2; SHEET: LOG TERRACE
HOUSE and SHEET: BLENDER BUILD QUALITY in docs/reference-pack.md).

Both units of the TownTerrace pair (34 x 22 studs, two storeys) on the job-1 house's layout: every
wall in round logs on hewn bottom beams, the boarded corners, the carved window kit (4 surround
variants, 4 glass variants, instanced on every window), the doors and front porches, the deep
front eave on brackets with its valance, the gables, the iron roof with its sag and its hole, the
chimneys, plinth, soil and downpipes. Built with the approved test piece's code (loghouse_v2/) and
its texture sets.

    blender -b --factory-startup --python assets/blender/scripts/build_log_house_whole.py -- . [stages]

stages (default all): geo tex render export; "quick" renders at half size and 32 samples.
Outputs:
    assets/blender/LogHouseV2_Whole.blend
    assets/blender/textures/loghouse_v2_whole/*.png
    assets/blender/previews/loghouse_v2_whole/C1..C7.png
    assets/export/loghouse_v2_whole/ (LogHouseV2_Whole.fbx, json/, stats.json, placements.json)
"""

import json
import math
import os
import random
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
STAGES = {a.split("=")[0] for a in ARGS[1:]} or {"geo", "tex", "render", "export"}
TEX_ONLY = next((set(a.split("=")[1].split(",")) for a in ARGS[1:] if a.startswith("tex=")), None)
CAMS = next((a.split("=")[1].split(",") for a in ARGS[1:] if a.startswith("cams=")), None)
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

from mathutils import Euler, Matrix, Vector  # noqa: E402

from loghouse_v2 import build as BD  # noqa: E402
from loghouse_v2 import geo  # noqa: E402
from loghouse_v2 import layout as L  # noqa: E402
from loghouse_v2 import whole as WH  # noqa: E402

BLEND = os.path.join(ROOT, "assets", "blender", "LogHouseV2_Whole.blend")
CARVE = os.path.join(ROOT, "assets", "blender", "carving")
TEX = os.path.join(ROOT, "assets", "blender", "textures", "loghouse_v2_whole")
SRC = os.path.join(ROOT, "assets", "blender", "textures", "source")
PREV = os.path.join(ROOT, "assets", "blender", "previews", "loghouse_v2_whole")
EXPORT = os.path.join(ROOT, "assets", "export", "loghouse_v2_whole")

KIND = {"surround": 1, "frames": 2, "plinth": 3, "soil": 4, "shard": 5, "inside_board": 6, "room": 7,
        "curtain": 8, "pipe": 9, "glass_dirty": 10, "glass_cracked": 11, "glass_star": 12, "glass_boarded": 13,
        "casing": 14, "stain_ceiling": 15, "stain_floor": 16}
# set sizes: the unique-unwrap sets cover far more surface than the test piece's corner
SIZES = {"LH_Trim": 4096, "LH_Plinth": 2048, "LH_Glass": 2048, "LH_Metal": 1024}
TRI_LIMIT = 19000


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils

    addon_utils.enable("io_curve_svg", default_set=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0


def tag(objs, kind):
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        if o.modifiers:
            geo.apply_modifiers(o)
        me = o.data
        a = me.attributes.get("kind") or me.attributes.new("kind", "FLOAT", "FACE")
        a.data.foreach_set("value", [float(KIND[kind])] * len(me.polygons))


def wall_dist(P):
    import numpy as np

    return np.minimum(np.abs(np.abs(P[..., 0]) - 2 * WH.UW), np.abs(np.abs(P[..., 1]) - WH.UD))


def split_x(ob, x=0.0, names=("A", "B")):
    """Split a mesh by face centre x (for a run over the 19,000-triangle limit)."""
    import bmesh

    other = ob.copy()
    other.data = ob.data.copy()
    geo.link(other)
    for o, keep_low in ((ob, True), (other, False)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        gone = [f for f in bm.faces if (f.calc_center_median().x < x) != keep_low]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
    ob.name, other.name = names
    return ob, other


def build_geometry():
    reset()
    WH.setup_layout()
    L.wall_dist = wall_dist
    rng = random.Random(2026)
    logs, tables = WH.build_walls()
    with open(os.path.join(PREV, "log_table.json"), "w") as fh:
        json.dump(tables, fh, indent=0)
    beams = WH.build_beams(rng)
    tow = WH.build_tow(tables)
    casings = WH.build_casings(rng)
    casings[1] += WH.build_debris(rng)  # fallen apron and boards: trim set, soil at the foot
    pipes = WH.build_pipes(rng)
    plinths = WH.build_plinth(rng)
    doors = {}
    for face in WH.faces():
        if any(o[4] == "door" for o in face["openings"]):
            doors[face["id"]] = WH.build_door(face, rng, front=face["side"] == "S")
    eaves = WH.build_eaves(rng)
    roof_s, roof_n = WH.build_roof(rng)
    chimneys = WH.build_chimneys(rng)
    aerial = WH.build_aerial(rng)
    stains = WH.build_stains(rng)
    kit_raw = WH.build_kit(CARVE, rng)

    # ---- kit masters: tag, join each variant into one master mesh
    kit = {}
    for name, v in kit_raw.items():
        if name.startswith("Surround_"):
            tag(v[0], "surround")
            v[0].name = "Kit_" + name
            kit[name] = v
        elif name.startswith("Frames"):
            tag(v[0], "frames")
            v[0].name = "Kit_" + name
            kit[name] = v
        else:
            glass, kx, inside = v
            for o in glass:
                st = o.get("pane_state", "dirty")
                tag(o, {"cracked": "glass_cracked", "star": "glass_star", "boarded": "glass_boarded"}.get(st, "glass_dirty"))
            for o in inside:
                if o.name.startswith("Curtain"):
                    tag(o, "curtain")
                else:
                    tag(o, "inside_board" if o.name.startswith(("InsideBoard", "BoardUp")) else "shard")
            g = geo.join(glass, "Kit_" + name)
            ins = geo.join(inside, "Kit_Inside_" + name.split("_")[1]) if inside else None
            kit[name] = (g, kx, [ins] if ins else [])
    # ---- part tags (before joins)
    for u in (0, 1):
        tag(casings[u], "casing")
        tag(pipes[u], "pipe")
        for o in plinths[u]:
            tag(o, o["lh_kind"])
        tag(chimneys[u], "plinth")
    tag(aerial, "pipe")
    tag(stains[0], "stain_ceiling")
    tag(stains[1], "stain_floor")

    # ---- UVs and material sets
    trim_objs = [kit[k][0] for k in kit if k.startswith("Surround_")] + [kit[k][0] for k in ("Frames", "Frames_lite") if k in kit] + casings[0] + casings[1]
    door_trim, door_leaf, door_stone, door_roof = [], [], [], []
    for fid, (trim, leaf, stone, roof) in doors.items():
        door_trim += trim
        door_leaf += leaf
        door_stone += stone
        door_roof += roof
    BD.smart_uv(trim_objs + door_trim + door_leaf, margin=0.002)
    for o in trim_objs + door_trim + door_leaf:
        BD.set_material(o, "LH_Trim")
    for u in (0, 1):
        for o in eaves[u]:
            BD.strip_uv(o, BD.BOARDS[o.get("strip", "grey")], rng)
            BD.set_material(o, "LH_Roof")
    for o in door_roof:
        BD.strip_uv(o, BD.BOARDS[o.get("strip", "iron")], rng)
        BD.set_material(o, "LH_Roof")
    for o in roof_s + roof_n:
        if o.name.startswith("Deck_"):
            BD.set_material(o, "LH_Roof")
    plinth_objs = plinths[0] + plinths[1] + [chimneys[0], chimneys[1]] + door_stone
    BD.smart_uv(plinth_objs, margin=0.002)
    for o in plinth_objs:
        BD.set_material(o, "LH_Plinth")
    glass_objs = [o for k, v in kit.items() if k.startswith("Glass_") for o in [v[0]] + v[2]] + stains
    BD.smart_uv(glass_objs, margin=0.003)
    for o in glass_objs:
        BD.set_material(o, "LH_Glass")
    metal_objs = [pipes[0], pipes[1], aerial]
    BD.smart_uv(metal_objs, margin=0.003)
    for o in metal_objs:
        BD.set_material(o, "LH_Metal")

    # ---- where the triangles go, by piece kind (report)
    import re as _re

    groups = {}
    for o in eaves[0] + eaves[1] + casings[0] + casings[1] + [x for d in doors.values() for part in d for x in part]:
        if o.modifiers:
            geo.apply_modifiers(o)
        key = _re.sub(r"[-\d.]+$|\d+(lo|hi)?$", "", o.name)
        groups[key] = groups.get(key, 0) + geo.tris(o)
    print("BREAKDOWN", sorted(groups.items(), key=lambda kv: -kv[1]))
    # ---- MeshParts (each under the export limit; the window kit masters are their own parts)
    out = {}
    for u in (0, 1):
        for side in ("S", "N", "W", "E"):
            for zone in ("near", "mid", "far"):
                ob = logs.get((u, side, zone))
                if ob is not None:
                    out[f"Logs_U{u}{side}_{zone}"] = ob
        out[f"LogBeamsTow_U{u}"] = geo.join(beams[u] + [tow[u]], f"LogBeamsTow_U{u}")
        trim_u = casings[u] + [o for fid, d in doors.items() if fid.startswith(f"U{u}") for o in d[0] + d[1]]
        out[f"Trim_U{u}"] = geo.join(trim_u, f"Trim_U{u}")
        roof_u = eaves[u] + [o for fid, d in doors.items() if fid.startswith(f"U{u}") for o in d[3]]
        out[f"Eave_U{u}"] = geo.join(roof_u, f"Eave_U{u}")
        stone_u = plinths[u] + [chimneys[u]] + [o for fid, d in doors.items() if fid.startswith(f"U{u}") for o in d[2]]
        out[f"Plinth_U{u}"] = geo.join(stone_u, f"Plinth_U{u}")
    out["Metal_U0"] = pipes[0]
    out["Metal_U1"] = geo.join([pipes[1], aerial], "Metal_U1")
    for o in roof_s + roof_n:
        if o.name.startswith(("RoofIron", "Deck", "RidgeCap")):
            WH.orient_out(o, WH.roof_inside)
    rs = geo.join(roof_s, "Roof_S")
    rn = geo.join(roof_n, "Roof_N")
    for name, ob in (("Roof_S", rs), ("Roof_N", rn)):
        if geo.tris(ob) > TRI_LIMIT:
            a, b = split_x(ob, 0.0, (f"{name}_U0", f"{name}_U1"))
            out[a.name], out[b.name] = a, b
        else:
            out[name] = ob
    out["Stains_U0"] = geo.join(stains, "Stains_U0")
    for k, v in kit.items():
        out[v[0].name] = v[0]
        for o in (v[2] if len(v) > 2 else []):
            out[o.name] = o
    # split any other part over the limit along x (the logs and eaves run along x)
    for name in list(out):
        ob = out[name]
        if geo.tris(ob) > TRI_LIMIT and not name.startswith("Kit_"):
            cx = sum((ob.matrix_world @ v.co).x for v in ob.data.vertices) / max(1, len(ob.data.vertices))
            del out[name]
            a, b = split_x(ob, cx, (f"{name}_a", f"{name}_b"))
            out[a.name], out[b.name] = a, b
    for name, ob in out.items():
        ob.name = name
        ob["lh_part"] = name

    plan = WH.window_plan()
    insts = WH.place_kit(kit, plan)
    WH.render_interior()
    report = {n: geo.tris(o) for n, o in out.items()}
    kit_tris = {n: t for n, t in report.items() if n.startswith("Kit_")}
    inst_tris = sum(geo.tris(o) for o in insts)
    shell = sum(t for n, t in report.items() if not n.startswith("Kit_"))
    total = shell + inst_tris
    print("TRIS", json.dumps(report))
    print("TRIS shell %d, window instances %d (%d windows), whole house %d, kit masters %d" % (
        shell, inst_tris, len(plan), total, sum(kit_tris.values())))
    with open(os.path.join(PREV, "tris.json"), "w") as fh:
        json.dump({"parts": report, "shell": shell, "window_instances": inst_tris, "windows": len(plan),
                   "whole_house": total}, fh, indent=1)
    with open(os.path.join(PREV, "units.json"), "w") as fh:
        json.dump({"differences": WH.DIFFS, "wear": WH.WEAR,
                   "windows": [{"face": p["face"]["id"], "u": round(p["uc"], 3), "v0": p["v0"], "surround": p["surround"],
                                "glass": p["glass"], "unit": p["unit"]} for p in plan]}, fh, indent=1)
    return out


# ------------------------------------------------------------------ renders
def setup_and_render(quick=False):
    from loghouse_v2 import render as R
    from loghouse_v2.textures import _cycles

    sc = bpy.context.scene
    _cycles(128)
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    sc.cycles.max_bounces = 8
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    R.setup_world(SRC)
    R.setup_ground()
    for o in bpy.data.objects:
        if o.get("lh_master"):
            o.hide_render = True
    # C1: the photo-matched camera of the test piece, on the same corner of the whole house (unit
    # 0's front-left corner, world (-17, -11)); C3-C5 likewise; C2 widened to the whole front
    best, rms = R.fit_c1()
    x, y, z, yaw, pitch, roll, f = best
    cx, cy = -2 * WH.UW, -WH.UD
    # the C1 window now sits 0.8 studs nearer the corner than the test piece's (WH.openings): the
    # photo-fitted camera moves with it, so the window lands where the photo's does
    wx = 2 * WH.UW * 0.203
    dwx = wx - L.WIN_X
    cams = {
        "C1": R.camera("C1", (x + cx + dwx, y + cy, z), lens=f, rot=Euler((pitch, roll, yaw), "XYZ")),
        "C2": R.camera("C2", (0.0, cy - 30.0, 5.0), (0.0, cy, 16.0), lens=20.0),
        "C3": R.camera("C3", (cx - 10.6, cy - 10.6, 5.0), (cx + 2.5, cy + 1.0, 8.5), lens=28.0),
        "C4": R.camera("C4", (cx - 2.2, cy - 2.2, 5.0), (cx + 0.3, cy + 0.3, 4.3), lens=24.0),
        # the C1 window's whole surround, crest to pendant, as the photo crop frames it (the test
        # piece's C5 offset framed only the sash on the whole house)
        "C5": R.camera("C5", (cx + wx - 2.6, cy - 19.0, 5.0), (cx + wx, cy, 7.4), lens=30.0),
        # whole-house three-quarters (both units, the gable and the roof) and the back
        "C6": R.camera("C6", (-40.0, -42.0, 7.0), (-3.0, -4.0, 15.0), lens=28.0),
        "C7": R.camera("C7", (30.0, 40.0, 7.0), (2.0, 3.0, 15.0), lens=26.0),
        # the roof from above the street (iron, sag, the hole, chimneys, aerial)
        "C8": R.camera("C8", (-26.0, -46.0, 44.0), (-2.0, -2.0, 28.0), lens=30.0),
    }
    R.assert_lit_and_textured()
    samples = 32 if quick else 128
    scale = 50 if quick else 100
    for name, cam in cams.items():
        if CAMS and name not in CAMS:
            continue
        R.render_to(cam, os.path.join(PREV, f"{name}.png"), samples, scale)
    if CAMS and "C1" not in CAMS:
        return
    # C4 outline mask: the C1 window's surround alone from C1
    c1_sur = next(o for o in bpy.data.objects if o.get("lh_c1"))
    sc.render.film_transparent = True
    hidden = []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob is not c1_sur and not ob.hide_render:
            ob.hide_render = True
            hidden.append(ob)
    sc.cycles.use_denoising = False
    R.render_to(cams["C1"], os.path.join(PREV, "C1_mask_surround.png"), 4, 100)
    for ob in hidden:
        ob.hide_render = False
    sc.render.film_transparent = False
    sc.cycles.use_denoising = True
    with open(os.path.join(PREV, "c1_fit.txt"), "w") as fh:
        fh.write("loc %.3f %.3f %.3f yaw %.2f pitch %.2f roll %.2f focal %.2f rms_px %.2f\n" % (
            x + cx, y + cy, z, math.degrees(yaw), math.degrees(pitch), math.degrees(roll), f, rms))


# ------------------------------------------------------------------ export
def roblox_cframe(m):
    """Blender world matrix -> Roblox CFrame components (x, y, z, R00..R22) with (x, y, z) ->
    (-x, z, y); applied to a master MeshPart as cf * part.CFrame."""
    P = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    r = P @ m @ P.inverted()
    return [round(r[0][3], 4), round(r[1][3], 4), round(r[2][3], 4)] + [round(r[i][j], 6) for i in range(3) for j in range(3)]


def export_whole():
    from loghouse_v2 import export as EX

    EX.SET_SIZE.update(SIZES)
    EX.TRI_LIMIT = TRI_LIMIT
    EX.FBX_NAME = "LogHouseV2_Whole.fbx"
    places = []
    for o in bpy.data.objects:
        if "lh_instance" in o:
            places.append({"name": o.name, "master": o["lh_instance"], "cframe": roblox_cframe(o.matrix_world),
                           "color": [round(c, 3) for c in o.color[:3]], "unit": o.get("lh_unit", 0)})
    # the FBX carries each kit master once (one MeshId per window piece); instances go in placements.json
    for o in [o for o in bpy.data.objects if "lh_instance" in o]:
        bpy.data.objects.remove(o)
    EX.export_all(ROOT, TEX, EXPORT)
    os.makedirs(EXPORT, exist_ok=True)
    with open(os.path.join(EXPORT, "placements.json"), "w") as fh:
        json.dump(places, fh, indent=0)
    print("PLACEMENTS", len(places))


def main():
    for d in (PREV, TEX, EXPORT):
        os.makedirs(d, exist_ok=True)
    if "geo" in STAGES:
        build_geometry()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    else:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
        WH.setup_layout()
        L.wall_dist = wall_dist
    if "tex" in STAGES:
        from loghouse_v2 import textures

        textures.SIZES.update(SIZES)
        textures.make_all(ROOT, SRC, TEX, only=TEX_ONLY)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    if "render" in STAGES or "quick" in STAGES:
        setup_and_render(quick="quick" in STAGES)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    if "export" in STAGES:
        export_whole()


if __name__ == "__main__":
    main()
