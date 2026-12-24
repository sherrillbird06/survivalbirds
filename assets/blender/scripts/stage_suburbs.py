"""Hands the Suburbs kit to Studio without an upload, beside the halt's kit, the grounds and the plants, which it takes
as stage_zone_kit.py and stage_plants.py left them. Studio holds a map in memory at 1024 at most, so each 4096 map
goes over as its four quarters and each piece as the parts of it that lie on each; an import has one part and one map.
Also writes every piece's sheet, middle and size into src/shared/Config/SuburbsKit.luau.

    blender -b --factory-startup --python assets/blender/scripts/stage_suburbs.py -- build/o1 [groups]
    rojo build build/o1/stage.project.json -o build/o1/piece.rbxl
"""

import glob
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
import sheet_lib as S
import stage_zone_kit as Z

KIT = os.path.join(S.ROOT, "assets", "export", "Suburbs_Kit")
CONFIG = os.path.join(S.ROOT, "src", "shared", "Config", "SuburbsKit.luau")
# Collision: only what a player walks on, in or against is exact; furniture is a box; the rest is passed through.
# The first kit's houses, and a plain garage front and tower foot, stay only as what stops feet and bullets inside
# the sculpted ones: no look, so no maps.
n = lambda stem, last: [f"{stem}_0{i}" if i < 10 else f"{stem}_{i}" for i in range(1, last + 1)]  # noqa: E731
COLLIDERS = [f"House_{k}_{p}" for k in "ABCDEFGH" for p in ("Walls", "Inside", "Base")] + ["Garage_FrontStop_01", "Work_FrontStop_01", "Shop_Stop_01", "Burned_Stop_01"] + n("Tower_Ring", 8)
PRECISE = COLLIDERS + """Tower_House_01 Tower_Floor_01 Tower_Stair_01 Garage_Inside_01 Gate_Frame_01 Yard_Shed_01 Wreck_Lada_01 Wreck_Uaz_01 Wreck_Moskvich_01 Wreck_Truck_01 Wreck_TruckBed_01 Room_Stove_01
    Tin_Open_01 Work_Inside_01 Burn_Inside_01 Burn_Inside_02 Burn_Inside_03 Burn_Roof_01 Burn_Roof_02 Burn_Roof_03 Coop_Tyres_01 Coop_WallHole_01 Coop_WallDown_01""".split()
SOLID = [
    *"""Izba_Door_01 Gate_Wall_01 Gate_Leaf_01 Garage_Side_01 Garage_Side_02 Garage_Leaf_01 Garage_Leaf_02 Yard_Gate_01 Yard_Gate_02 Yard_GatePost_01
    Yard_Woodpile_01 Yard_Bench_01 Gas_House_01 Room_Table_01 Room_Table_02 Room_Bench_01 Room_Bed_01 Room_Wardrobe_01 Room_Commode_01 Room_Chest_01 Room_Crate_01
    Work_Back_01 Work_Side_01 Work_Side_02 Work_Leaf_01 Work_Leaf_02 Tin_Leaf_01 Tin_Leaf_02 Burn_Leaf_01 Burn_Leaf_02
    Coop_Drum_01 Coop_Drum_02 Coop_Sofa_01 Coop_Fridge_01 Coop_Engine_01 Coop_Bench_01 Coop_Rack_01 Coop_Post_01 Wreck_Jack_01 Camp_ChopBlock_01 Camp_Stack_01 Camp_FireDrum_01 Camp_CarParts_01""".split(),
    *n("Garage_Roof", 3), *n("Garage_Door", 10), *n("Yard_Fence", 6), *n("Work_Door", 4), *n("Tin_Shut", 5),
]
NO_SHADOW = """Room_Runner_01 Room_Kilim_01 Room_Carpet_01 Room_Glass_01 Room_Plates_01 Room_Books_01 Room_Lamp_01 Room_Photos_01
    Room_Icon_01 Room_Clock_01 Room_Boots_01 Room_Jars_01 Room_Pots_01 Room_Bucket_01 Camp_Coals_01 Room_Radio_01 Room_Samovar_01 Room_Board_01""".split()
TABLES = (
    ("COLLIDER", COLLIDERS, "Never seen: they stand inside the sculpted walls for feet and bullets."),
    ("PRECISE", PRECISE, "Exact collision: what a player walks on, in or against. Each hole in them is one you can shoot or step through."),
    ("LOOSE", ["Burn_Roof_02"], "Of the exact ones, those Studio can't work out exactly (loose rafters): import these with Default collision."),
    ("SOLID", SOLID, "A box round the whole piece is close enough."),
    ("NO_SHADOW", NO_SHADOW, "Small or flat things cast none."),
)
RULES = "".join(f"-- {about}\nSuburbsKit.{name} = table.freeze({{\n" + "".join(f"\t{piece} = true,\n" for piece in names) + "} :: { [string]: boolean })\n" for name, names, about in TABLES)
# Groups made of the same parts as another, packed the same way: they wear its maps, which need importing only once.
SAME = {"Izba2_Logs": "Izba_Logs", "Izba2_Trim": "Izba_Trim", "Izba2_Cover": "Izba_Cover"}
QUARTERS = "abcd"  # low left, low right, high left, high right, as uv runs


def split(obj, sheet):
    """One mesh_json per quarter of the map the piece uses, its uv spread to fill that quarter."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    get = lambda data, kind, n, t: (lambda a: (data.foreach_get(kind, a), a)[1])(np.empty(n, t))  # noqa: E731
    co = Z.studio(get(mesh.vertices, "co", len(mesh.vertices) * 3, np.float32).reshape(-1, 3))
    corners = get(mesh.loop_triangles, "loops", len(mesh.loop_triangles) * 3, np.int32).reshape(-1, 3)
    vert = get(mesh.loops, "vertex_index", len(mesh.loops), np.int32)
    uv = get(mesh.uv_layers[0].data, "uv", len(mesh.loops) * 2, np.float32).reshape(-1, 2)
    normal = Z.studio(get(mesh.corner_normals, "vector", len(mesh.loops) * 3, np.float32).reshape(-1, 3))
    middle = uv[corners].mean(axis=1)
    where = (middle[:, 0] > 0.5) + 2 * (middle[:, 1] > 0.5)
    flat = lambda a, d: np.round(np.asarray(a, float).ravel(), d).tolist()  # noqa: E731
    out = {}
    for q in range(4):
        c = corners[where == q].ravel()
        if not len(c):
            continue
        used, at = np.unique(vert[c], return_inverse=True)
        u, u_at = np.unique(np.round(np.clip(uv[c] * 2 - (q % 2, q // 2), 0, 1), 5), axis=0, return_inverse=True)
        n, n_at = np.unique(np.round(normal[c], 3), axis=0, return_inverse=True)
        out[QUARTERS[q]] = {"sheet": f"{sheet}_{QUARTERS[q]}", "v": flat(co[used], 4), "uv": flat(u, 5), "n": flat(n, 3), "t": at.ravel().tolist(), "tu": u_at.ravel().tolist(), "tn": n_at.ravel().tolist()}
    low, high = co.min(axis=0), co.max(axis=0)
    return out, (low + high) / 2, high - low, len(corners)


def quarters(path):
    """The four quarters of a map, each at 1024, as Studio's rows run (top first)."""
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    w, h = image.size
    a = np.empty(w * h * image.channels, np.float32)
    image.pixels.foreach_get(a)
    a = a.reshape(h, w, image.channels)
    bpy.data.images.remove(image)
    half = w // 2
    for q in range(4):
        b = a[half * (q // 2) : half * (q // 2 + 1), half * (q % 2) : half * (q % 2 + 1)][::-1]
        step = half // 1024
        b = b.reshape(1024, step, 1024, step, -1).mean(axis=(1, 3))
        rgba = np.ones((1024, 1024, 4))
        rgba[..., :3] = b[..., :3]
        yield QUARTERS[q], np.round(rgba * 255).astype(np.uint8).tobytes()


def main(root, *groups):
    root = os.path.join(S.ROOT, root)
    folder = os.path.join(root, "SuburbsStage")
    every = sorted(os.path.basename(p)[:-10] for p in glob.glob(os.path.join(KIT, "*_Color.png")))
    if not groups:
        shutil.rmtree(folder, ignore_errors=True)  # only what this script made
    rows_path = os.path.join(root, "suburbs_rows.json")
    rows = json.load(open(rows_path)) if groups and os.path.exists(rows_path) else {}
    rows = {k: v if len(v) > 4 else [*v, v[0]] for k, v in rows.items()}
    for sheet in groups or every:
        wears = SAME.get(sheet, sheet)
        for kind in ("Color", "Normal", "Roughness") if wears != sheet else ():
            a, b = (open(os.path.join(KIT, f"{one}_{kind}.png"), "rb").read() for one in (sheet, wears))
            assert a == b, f"{sheet} no longer matches {wears}: give it maps of its own"
        rows = {k: v for k, v in rows.items() if v[4] != sheet}
        used = set()
        with bpy.data.libraries.load(os.path.join(S.ROOT, "assets", "blender", f"Zone_{sheet}.blend")) as (source, into):
            into.objects = list(source.objects)
        for obj in into.objects:
            if obj is None or obj.type != "MESH" or (obj.name.startswith("House_") and obj.name not in COLLIDERS):
                continue
            data, middle, size, count = split(obj, wears)
            for q, one in data.items():
                if obj.name not in COLLIDERS:
                    used.add(q)
                Z.pack(os.path.join(folder, "Meshes"), f"{obj.name}.{q}", json.dumps(one, separators=(",", ":")).encode())
            rows[obj.name] = [wears, [round(float(c), 4) + 0.0 for c in middle], [round(float(c), 4) for c in size], count, sheet]
        for kind in ("Color", "Normal", "Roughness") if wears == sheet else ():
            for q, data in quarters(os.path.join(KIT, f"{sheet}_{kind}.png")):
                if q in used:
                    Z.pack(os.path.join(folder, "Maps"), f"{sheet}_{q}_{kind}", data)
        print(f"[stage] {sheet}: quarters {''.join(sorted(used))}", flush=True)
    json.dump(rows, open(rows_path, "w"))
    v = lambda a: "Vector3.new(" + ", ".join(f"{c:.4f}" for c in a) + ")"  # noqa: E731
    lines = [f'\t{n} = {{ sheet = "{s}", middle = {v(m)}, size = {v(z)}, triangles = {t} }},' for n, (s, m, z, t, _) in sorted(rows.items())]
    with open(CONFIG, "w", encoding="utf8", newline="\n") as file:
        file.write("--!strict\n-- The Suburbs kit's pieces (O1): the sheet each wears, its middle and size from its own origin, in studs.\n-- Written by assets/blender/scripts/stage_suburbs.py; change the kit scripts, not this file.\n\nexport type Piece = { sheet: string, middle: Vector3, size: Vector3, triangles: number }\n\nlocal SuburbsKit = {}\n\nSuburbsKit.PIECES = table.freeze({\n" + "\n".join(lines) + "\n} :: { [string]: Piece })\n\n" + RULES + "\nreturn table.freeze(SuburbsKit)\n")
    project(root)
    print(f"[stage] {len(rows)} pieces, {sum(r[3] for r in rows.values()):,} triangles")


def project(root):
    with open(os.path.join(S.ROOT, "default.project.json"), encoding="utf8") as file:
        tree = json.load(file)

    def rebase(node):
        for key, value in node.items():
            if key == "$path":
                node[key] = os.path.relpath(os.path.join(S.ROOT, value), root).replace(os.sep, "/")
            elif isinstance(value, dict):
                rebase(value)

    rebase(tree["tree"])
    looks = tree["tree"].get("MaterialService", {})  # as in stage_zone_kit.py: Studio would try to upload their maps
    for name in [n for n, x in looks.items() if isinstance(x, dict) and x.get("$className") == "MaterialVariant"]:
        del looks[name]
    tree["tree"]["Workspace"]["Terrain"]["$properties"]["Decoration"] = False  # the zones wear sculpted ground and plants
    storage = tree["tree"].setdefault("ServerStorage", {})
    storage["SuburbsStage"] = {"$path": "SuburbsStage"}
    storage["StudioSteps"] = {"$path": os.path.relpath(os.path.join(S.ROOT, "scripts", "studio"), root).replace(os.sep, "/")}
    for name, path in (("PlantStage", "build/plants/stage/PlantStage"),):
        if os.path.isdir(os.path.join(S.ROOT, path)):
            storage[name] = {"$path": os.path.relpath(os.path.join(S.ROOT, path), root).replace(os.sep, "/")}
    maps = os.path.relpath(os.path.join(S.ROOT, "build", "o0", "ZoneStage", "Maps"), root).replace(os.sep, "/")
    storage["ZoneStage"] = {"$className": "Folder", "Maps": {"$path": maps}, "Meshes": {"$path": maps[:-4] + "Meshes"}}
    with open(os.path.join(root, "stage.project.json"), "w", encoding="utf8") as file:
        json.dump(tree, file, indent=2)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])
