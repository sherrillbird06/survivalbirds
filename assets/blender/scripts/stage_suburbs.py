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
COLLIDERS = [f"House_{k}_{p}" for k in "ABC" for p in ("Walls", "Inside", "Base")] + ["Garage_FrontStop_01"] + [f"Tower_Ring_0{i}" for i in range(1, 9)]
RULES = """-- Never seen: they stand inside the sculpted walls for feet and bullets.
SuburbsKit.COLLIDER = table.freeze({
	House_A_Walls = true, House_B_Walls = true, House_C_Walls = true,
	House_A_Inside = true, House_B_Inside = true, House_C_Inside = true,
	House_A_Base = true, House_B_Base = true, House_C_Base = true,
	Garage_FrontStop_01 = true,
	Tower_Ring_01 = true, Tower_Ring_02 = true, Tower_Ring_03 = true, Tower_Ring_04 = true, Tower_Ring_05 = true, Tower_Ring_06 = true, Tower_Ring_07 = true, Tower_Ring_08 = true,
} :: { [string]: boolean })
-- Exact collision: what a player walks on, in or against. Each hole in them is one you can shoot or step through.
SuburbsKit.PRECISE = table.freeze({
	House_A_Walls = true, House_B_Walls = true, House_C_Walls = true,
	House_A_Inside = true, House_B_Inside = true, House_C_Inside = true,
	House_A_Base = true, House_B_Base = true, House_C_Base = true,
	Garage_FrontStop_01 = true,
	Tower_Ring_01 = true, Tower_Ring_02 = true, Tower_Ring_03 = true, Tower_Ring_04 = true, Tower_Ring_05 = true, Tower_Ring_06 = true, Tower_Ring_07 = true, Tower_Ring_08 = true,
	Tower_House_01 = true, Tower_Floor_01 = true, Tower_Stair_01 = true,
	Garage_Inside_01 = true,
	Gate_Frame_01 = true, Yard_Shed_01 = true, Wreck_Lada_01 = true, Room_Stove_01 = true,
} :: { [string]: boolean })
-- A box round the whole piece is close enough.
SuburbsKit.SOLID = table.freeze({
	Izba_Door_01 = true, Gate_Wall_01 = true, Gate_Leaf_01 = true, Garage_Roof_01 = true, Garage_Roof_02 = true, Garage_Roof_03 = true,
	Garage_Side_01 = true, Garage_Side_02 = true, Garage_Leaf_01 = true, Garage_Leaf_02 = true, Garage_Door_01 = true, Garage_Door_02 = true, Garage_Door_03 = true, Garage_Door_04 = true, Garage_Door_05 = true,
	Garage_Door_06 = true, Garage_Door_07 = true, Garage_Door_08 = true, Garage_Door_09 = true, Garage_Door_10 = true,
	Yard_Fence_01 = true, Yard_Fence_02 = true, Yard_Fence_03 = true, Yard_Fence_04 = true, Yard_Fence_05 = true, Yard_Fence_06 = true, Yard_Gate_01 = true, Yard_Gate_02 = true, Yard_GatePost_01 = true,
	Yard_Woodpile_01 = true, Yard_Bench_01 = true, Gas_House_01 = true, Room_Table_01 = true, Room_Table_02 = true, Room_Bench_01 = true,
	Room_Bed_01 = true, Room_Wardrobe_01 = true, Room_Commode_01 = true, Room_Chest_01 = true, Room_Crate_01 = true,
} :: { [string]: boolean })
-- Small or flat things cast none.
SuburbsKit.NO_SHADOW = table.freeze({
	Room_Runner_01 = true, Room_Kilim_01 = true, Room_Carpet_01 = true, Room_Glass_01 = true, Room_Plates_01 = true, Room_Books_01 = true, Room_Lamp_01 = true, Room_Photos_01 = true,
	Room_Icon_01 = true, Room_Clock_01 = true, Room_Boots_01 = true, Room_Jars_01 = true, Room_Pots_01 = true, Room_Bucket_01 = true, Room_Radio_01 = true, Room_Samovar_01 = true, Room_Board_01 = true,
} :: { [string]: boolean })
"""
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
    for sheet in groups or every:
        rows = {k: v for k, v in rows.items() if v[0] != sheet}
        used = set()
        with bpy.data.libraries.load(os.path.join(S.ROOT, "assets", "blender", f"Zone_{sheet}.blend")) as (source, into):
            into.objects = list(source.objects)
        for obj in into.objects:
            if obj is None or obj.type != "MESH" or (obj.name.startswith("House_") and obj.name not in COLLIDERS):
                continue
            data, middle, size, count = split(obj, sheet)
            for q, one in data.items():
                if obj.name not in COLLIDERS:
                    used.add(q)
                Z.pack(os.path.join(folder, "Meshes"), f"{obj.name}.{q}", json.dumps(one, separators=(",", ":")).encode())
            rows[obj.name] = [sheet, [round(float(c), 4) + 0.0 for c in middle], [round(float(c), 4) for c in size], count]
        for kind in ("Color", "Normal", "Roughness"):
            for q, data in quarters(os.path.join(KIT, f"{sheet}_{kind}.png")):
                if q in used:
                    Z.pack(os.path.join(folder, "Maps"), f"{sheet}_{q}_{kind}", data)
        print(f"[stage] {sheet}: quarters {''.join(sorted(used))}", flush=True)
    json.dump(rows, open(rows_path, "w"))
    v = lambda a: "Vector3.new(" + ", ".join(f"{c:.4f}" for c in a) + ")"  # noqa: E731
    lines = [f'\t{n} = {{ sheet = "{s}", middle = {v(m)}, size = {v(z)}, triangles = {t} }},' for n, (s, m, z, t) in sorted(rows.items())]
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
