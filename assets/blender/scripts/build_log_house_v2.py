"""The job-1 log terrace, v2: TEST PIECE (docs/log-house-prompt.md Part 1; SHEET: BLENDER BUILD
QUALITY and SHEET: LOG TERRACE HOUSE in docs/reference-pack.md).

One outside corner (front eave wall 9 studs, side gable wall 8 studs, one storey plus the courses
that carry the eave), one window with double frames, per-pane glass states and the carved surround
traced from the Tomsk photo, the boarded corner with its downpipe, the plinth with its soil bank,
and the eave corner with roof iron. Reuses only build_town.py's layout numbers (loghouse_v2/
layout.py) and build_houses.py's export recipe (FBX, apply_unit_scale, -Z forward, Y up).

    blender -b --factory-startup --python assets/blender/scripts/build_log_house_v2.py -- . [stages]

stages (default all): geo tex render export. Outputs:
    assets/blender/LogHouseV2_Test.blend
    assets/blender/textures/loghouse_v2/*.png   (baked maps, one set per SurfaceAppearance)
    assets/export/loghouse_v2/LogHouseV2_Test.fbx and json/ (meshes for Studio staging)
    assets/blender/previews/loghouse_v2/C1..C5.png (lit Cycles renders)
"""

import json
import os
import random
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
STAGES = {a.split("=")[0] for a in ARGS[1:]} or {"geo", "tex", "render", "export"}
# "tex=LH_Trim,LH_Glass" remakes only those sets (the others are reloaded from disk)
TEX_ONLY = next((set(a.split("=")[1].split(",")) for a in ARGS[1:] if a.startswith("tex=")), None)
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

from loghouse_v2 import build as BD  # noqa: E402
from loghouse_v2 import geo  # noqa: E402
from loghouse_v2 import logs as LG  # noqa: E402

BLEND = os.path.join(ROOT, "assets", "blender", "LogHouseV2_Test.blend")
CARVE = os.path.join(ROOT, "assets", "blender", "carving")
TEX = os.path.join(ROOT, "assets", "blender", "textures", "loghouse_v2")
SRC = os.path.join(ROOT, "assets", "blender", "textures", "source")
PREV = os.path.join(ROOT, "assets", "blender", "previews", "loghouse_v2")
EXPORT = os.path.join(ROOT, "assets", "export", "loghouse_v2")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils

    addon_utils.enable("io_curve_svg", default_set=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0


# face attribute "kind" (FLOAT, per face) tells the texture bake which part a texel belongs to
KIND = {"surround": 1, "frames": 2, "plinth": 3, "soil": 4, "shard": 5, "inside_board": 6, "room": 7,
        "curtain": 8, "pipe": 9, "glass_dirty": 10, "glass_cracked": 11, "glass_star": 12, "glass_boarded": 13,
        "casing": 14}


def tag(objs, kind):
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        if o.modifiers:
            geo.apply_modifiers(o)
        me = o.data
        a = me.attributes.get("kind") or me.attributes.new("kind", "FLOAT", "FACE")
        a.data.foreach_set("value", [float(KIND[kind])] * len(me.polygons))


def build_geometry():
    reset()
    rng = random.Random(2026)
    logs, tables = BD.build_logs()
    rows = tables["F"] + tables["S"]
    LG.print_table(rows)
    with open(os.path.join(PREV, "log_table.json"), "w") as fh:
        json.dump(rows, fh, indent=0)
    beams = BD.build_beams(rng)
    tow = BD.build_tow(tables)
    sur = BD.build_surround(CARVE, rng)
    frames, glass, shards, room, curtain = BD.build_window(rng)
    casing = BD.build_casing(rng)
    pipe = BD.build_downpipe(rng)
    plinth, soil = BD.build_plinth(rng)
    eave = BD.build_eave(rng)
    roof, deck = BD.build_roof(rng)

    # ---- part tags for the texture bake (before any join)
    tag(sur, "surround")
    tag(frames, "frames")
    tag(plinth, "plinth")
    tag(soil, "soil")
    tag(pipe, "pipe")
    tag(room, "room")
    tag(curtain, "curtain")
    tag(casing, "casing")
    for o in shards:
        tag(o, "inside_board" if o.name.startswith(("InsideBoard", "BoardUp")) else "shard")
    for o in glass:
        st = o.get("pane_state", "dirty")
        tag(o, {"cracked": "glass_cracked", "star": "glass_star", "boarded": "glass_boarded"}.get(st, "glass_dirty"))
    # ---- UVs and material sets
    # Trim: surround + window frames, unique unwrap (masks baked from geometry)
    # (review round 2: the casing on a shared board strip repeated its rot on every board)
    BD.smart_uv([sur, frames] + casing, margin=0.003)
    BD.set_material(frames, "LH_Trim")
    # Roof/boards atlas: casing, eave woodwork, gable boards and the deck on board strips
    for o in casing:
        BD.set_material(o, "LH_Trim")
    for o in eave:
        BD.strip_uv(o, BD.BOARDS[o.get("strip", "grey")], rng)
        BD.set_material(o, "LH_Roof")
    BD.strip_uv(deck, BD.BOARDS["dark"], rng)
    BD.set_material(deck, "LH_Roof")
    cas = geo.join(casing, "Casing")
    eav = geo.join(eave + [deck], "Eave")
    # Plinth: unique unwrap of plinth + soil
    BD.smart_uv([plinth, soil], margin=0.004)
    BD.set_material(plinth, "LH_Plinth")
    BD.set_material(soil, "LH_Plinth")
    # Glass set: panes, shards, inside boards, the room and the curtain
    glass_objs = glass + shards + room + [curtain]
    BD.smart_uv(glass_objs, margin=0.004)
    for o in glass_objs:
        BD.set_material(o, "LH_Glass")
    # Metal: the downpipe
    BD.smart_uv([pipe], margin=0.004)
    BD.set_material(pipe, "LH_Metal")
    out = {
        "Logs_Front": logs["F"], "Logs_Side": logs["S"], "Beams": geo.join(beams, "Beams"), "Tow": tow,
        "Surround": sur, "WindowFrames": frames, "Casing": cas, "Eave": eav, "RoofIron": roof,
        "Plinth": geo.join([plinth, soil], "Plinth"), "Downpipe": pipe,
        "Glass": geo.join(glass, "Glass"), "WindowInside": geo.join(shards + room + [curtain], "WindowInside"),
    }
    for name, ob in out.items():
        ob.name = name
        ob["lh_part"] = name
    report = {n: geo.tris(o) for n, o in out.items()}
    print("TRIS", json.dumps(report), "total", sum(report.values()))
    return out


def main():
    os.makedirs(PREV, exist_ok=True)
    os.makedirs(TEX, exist_ok=True)
    os.makedirs(EXPORT, exist_ok=True)
    if "geo" in STAGES:
        build_geometry()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    else:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
    if "tex" in STAGES:
        from loghouse_v2 import textures

        textures.make_all(ROOT, SRC, TEX, only=TEX_ONLY)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    if "render" in STAGES or "quick" in STAGES:
        from loghouse_v2 import render

        render.setup_and_render(ROOT, SRC, TEX, PREV, quick="quick" in STAGES)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    if "export" in STAGES:
        from loghouse_v2 import export

        export.export_all(ROOT, TEX, EXPORT)


if __name__ == "__main__":
    main()
