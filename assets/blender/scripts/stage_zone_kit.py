"""Hands the zone kit to Studio without an upload: meshes as JSON and maps as raw pixels, packed into
text files that Rojo builds into a local test place as values. scripts/studio/stage_zone_kit.luau
reads them there. Also writes every piece's sheet, middle and size into src/shared/Config/ZoneKit.luau
and the plot's layout into scripts/studio/build_zone_plot.luau, so render and place share one list.

    blender -b --factory-startup --python assets/blender/scripts/stage_zone_kit.py -- build/o0
    rojo build build/o0/stage.project.json -o build/o0_plot.rbxl
"""

import base64
import json
import os
import re
import shutil
import sys

import zstandard

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
import render_zone_plot as plot
import sheet_lib as S

FILES = {"Halt_Platform": "halt/Halt_Platform", "Halt_Shelter": "halt/Halt_Shelter", "Halt_Track": "halt/Halt_Track", "Halt_Trim": "halt/Halt_Trim", "Halt_Low": "halt/Halt_Low", "Halt_Brick": "halt/Halt_Brick", "Halt_Tiled": "halt/Halt_Tiled", "Halt_Marks": "halt/Halt_Marks"}
CHUNK = 180000  # characters; a StringValue holds 200,000
PLOT = os.path.join(S.ROOT, "scripts", "studio", "build_zone_plot.luau")


CONFIG = os.path.join(S.ROOT, "src", "shared", "Config", "ZoneKit.luau")


def studio(v):
    """Blender's x, y, z as the FBX importer lands it: -x, z, y."""
    return np.stack([-v[:, 0], v[:, 2], v[:, 1]], axis=1)


def mesh_json(obj, sheet):
    mesh = obj.data
    mesh.calc_loop_triangles()
    get = lambda data, kind, n, t: (lambda a: (data.foreach_get(kind, a), a)[1])(np.empty(n, t))  # noqa: E731
    co = studio(get(mesh.vertices, "co", len(mesh.vertices) * 3, np.float32).reshape(-1, 3))
    corners = get(mesh.loop_triangles, "loops", len(mesh.loop_triangles) * 3, np.int32)
    vert = get(mesh.loops, "vertex_index", len(mesh.loops), np.int32)[corners]
    uv = get(mesh.uv_layers[0].data, "uv", len(mesh.loops) * 2, np.float32).reshape(-1, 2)[corners]
    normal = studio(get(mesh.corner_normals, "vector", len(mesh.loops) * 3, np.float32).reshape(-1, 3))[corners]
    uv, uv_at = np.unique(np.round(uv, 5), axis=0, return_inverse=True)
    normal, normal_at = np.unique(np.round(normal, 3), axis=0, return_inverse=True)
    low, high = co.min(axis=0), co.max(axis=0)
    flat = lambda a, d: np.round(np.asarray(a, float).ravel(), d).tolist()  # noqa: E731
    out = {"sheet": sheet, "v": flat(co, 4), "uv": flat(uv, 5), "n": flat(normal, 3), "t": vert.tolist(), "tu": uv_at.ravel().tolist(), "tn": normal_at.ravel().tolist()}
    return out, (low + high) / 2, high - low


def pack(folder, name, data):
    """zstd, then base64, in pieces small enough for a StringValue: <name>/000.txt, 001.txt, ..."""
    text = base64.b64encode(zstandard.ZstdCompressor(level=12).compress(data)).decode()
    os.makedirs(os.path.join(folder, name), exist_ok=True)
    for old in os.listdir(os.path.join(folder, name)):  # a longer one from before would leave its tail
        os.remove(os.path.join(folder, name, old))
    for i in range(0, len(text), CHUNK):
        with open(os.path.join(folder, name, f"{i // CHUNK:03d}.txt"), "w") as file:
            file.write(text[i : i + CHUNK])


def pixels(path, size):
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    w, h = image.size
    a = np.empty(w * h * image.channels, np.float32)
    image.pixels.foreach_get(a)
    a = a.reshape(h, w, image.channels)[::-1]
    step = w // size
    a = a.reshape(size, step, size, step, -1).mean(axis=(1, 3))
    rgba = np.ones((size, size, 4))
    rgba[..., : a.shape[2]] = a
    bpy.data.images.remove(image)
    return np.round(rgba * 255).astype(np.uint8).tobytes()


def write(path, block):
    with open(path, encoding="utf8", newline="") as file:
        text = file.read()
    text, n = re.subn(r"(-- <generated[^\n]*\n).*?(-- </generated>)", lambda m: m[1] + block + "\n" + m[2], text, flags=re.S)
    assert n == 1, f"{path} has lost its generated block"
    with open(path, "w", encoding="utf8", newline="\n") as file:
        file.write(text)


def main(root):
    folder = os.path.join(root, "ZoneStage")
    shutil.rmtree(folder, ignore_errors=True)  # only what this script made
    kit = os.path.join(S.ROOT, "assets", "export", "Zone_Kit")
    names, middles, maps = [], [], 0
    for file, sheet in FILES.items():
        with bpy.data.libraries.load(os.path.join(S.ROOT, "assets", "blender", f"Zone_{file}.blend")) as (source, into):
            into.objects = list(source.objects)
        for obj in into.objects:
            if obj is None or obj.type != "MESH":
                continue
            data, middle, size = mesh_json(obj, file)
            pack(os.path.join(folder, "Meshes"), obj.name, json.dumps(data, separators=(",", ":")).encode())
            names.append(obj.name)
            v = lambda a: "Vector3.new(" + ", ".join(f"{c + 0.0:.4f}" for c in a) + ")"  # noqa: E731
            middles.append(f'\t{obj.name} = {{ sheet = "{file}", middle = {v(middle)}, size = {v(size)} }},')
        for kind in ("Color", "Normal", "Roughness"):
            pack(os.path.join(folder, "Maps"), f"{file}_{kind}", pixels(os.path.join(kit, f"{sheet}_{kind}.png"), 1024))
            maps += 1
    pack(os.path.join(folder, "Maps"), "Halt_Glow", pixels(os.path.join(kit, "halt", "Halt_Glow.png"), 128))
    for path in sorted(os.listdir(os.path.join(kit, "ground"))):
        if path.endswith(("_Color.png", "_Normal.png", "_Roughness.png")):
            size = 512 if path.endswith("_Roughness.png") else 1024
            pack(os.path.join(folder, "Maps"), path[:-4], pixels(os.path.join(kit, "ground", path), size))
            maps += 1
    with open(os.path.join(S.ROOT, "default.project.json"), encoding="utf8") as file:
        project = json.load(file)

    def rebase(node):  # the project sits two folders down
        for key, value in node.items():
            if key == "$path":
                node[key] = os.path.relpath(os.path.join(S.ROOT, value), root).replace(os.sep, "/")
            elif isinstance(value, dict):
                rebase(value)

    rebase(project["tree"])
    # Studio tries to upload the maps of the game's own materials whenever it opens a place with them, so this
    # one goes without. RoadCondition.spec looks for them: that one test fails here and passes in a full place.
    looks = project["tree"].get("MaterialService", {})
    for name in [n for n, v in looks.items() if isinstance(v, dict) and v.get("$className") == "MaterialVariant"]:
        del looks[name]
    project["tree"].setdefault("ServerStorage", {})["ZoneStage"] = {"$path": "ZoneStage"}
    plants = os.path.join(S.ROOT, "build", "plants", "stage", "PlantStage")  # stage_plants.py's, if it has run
    if os.path.isdir(plants):
        project["tree"]["ServerStorage"]["PlantStage"] = {"$path": os.path.relpath(plants, root).replace(os.sep, "/")}
    steps = os.path.relpath(os.path.join(S.ROOT, "scripts", "studio"), root).replace(os.sep, "/")
    project["tree"]["ServerStorage"]["ZoneSteps"] = {"$path": steps}  # so they can be required there
    with open(os.path.join(root, "stage.project.json"), "w", encoding="utf8") as file:
        json.dump(project, file, indent=2)
    rows = [f'\t{{ "{n}", {-x:.3f}, {z:.3f}, {y:.3f}, {turn % 360} }},' for n, x, y, z, turn in plot.layout()]
    bx, by, bz = plot.bulb_at()
    rows.append(f'\t{{ "Halt_Lamp_Bulb", {-bx:.3f}, {bz:.3f}, {by:.3f}, 0 }},')
    write(PLOT, "local LAYOUT = { -- piece, x, y, z, degrees\n" + "\n".join(rows) + "\n}")
    write(CONFIG, "ZoneKit.PIECES = table.freeze({\n" + "\n".join(sorted(middles)) + "\n} :: { [string]: Piece })")
    print(f"[stage] {len(names)} meshes, {maps} maps -> {folder}; {len(rows)} pieces in the layout")


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])
