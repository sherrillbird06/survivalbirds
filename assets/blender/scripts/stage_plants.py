"""Hands the plants to Studio without an upload, so they can be judged and timed before the owner imports them:
meshes as JSON and maps as raw pixels, packed into text files that Rojo builds into a local test place.
scripts/studio/stage_plants.luau reads them there.

    blender -b --factory-startup --python assets/blender/scripts/stage_plants.py
    rojo build build/plants/stage/stage.project.json -o build/plants/plants_test.rbxl
"""

import base64
import json
import os
import shutil
import sys

import zstandard

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
import sheet_lib as S

ROOT = os.path.join(S.ROOT, "build", "plants", "stage")
MAPS = os.path.join(S.ROOT, "assets", "export", "Zone_Kit", "plants")
CHUNK = 180000  # characters; a StringValue holds 200,000
SIZE = 1024  # the largest image Studio can hold in memory


def studio(v):
    """Blender's x, y, z as the FBX importer lands it: -x, z, y."""
    return np.stack([-v[:, 0], v[:, 2], v[:, 1]], axis=1)


def read(data, field, width, kind=np.float32):
    out = np.empty(len(data) * width, kind)
    data.foreach_get(field, out)
    return out.reshape(-1, width) if width > 1 else out


def mesh_json(mesh, sheet):
    mesh.calc_loop_triangles()
    co = studio(read(mesh.vertices, "co", 3))
    corners = read(mesh.loop_triangles, "loops", 3, np.int32).ravel()
    vert = read(mesh.loops, "vertex_index", 1, np.int32)[corners]
    uv = np.round(read(mesh.uv_layers[0].data, "uv", 2)[corners], 5)
    normal = np.round(studio(read(mesh.corner_normals, "vector", 3))[corners], 3)
    uv, uv_at = np.unique(uv, axis=0, return_inverse=True)
    normal, normal_at = np.unique(normal, axis=0, return_inverse=True)
    flat = lambda a, d: np.round(a.astype(float).ravel(), d).tolist()  # noqa: E731
    return {"sheet": sheet, "v": flat(co, 4), "uv": flat(uv, 5), "n": flat(normal, 3), "t": vert.tolist(),
            "tu": uv_at.ravel().tolist(), "tn": normal_at.ravel().tolist()}


def pack(kind, name, data):
    """zstd, then base64, in pieces small enough for a StringValue: <name>/000.txt, 001.txt, ..."""
    text = base64.b64encode(zstandard.ZstdCompressor(level=12).compress(data)).decode()
    folder = os.path.join(ROOT, "PlantStage", kind, name)
    os.makedirs(folder)
    for i in range(0, len(text), CHUNK):
        with open(os.path.join(folder, f"{i // CHUNK:03d}.txt"), "w") as file:
            file.write(text[i : i + CHUNK])


def pixels(path):
    a = S.load(path)
    step = a.shape[0] // SIZE
    if a.shape[2] == 4:  # weigh colour by alpha, as a good mip does
        weight = np.maximum(a[..., 3:], 1e-3)
        a = np.concatenate([a[..., :3] * weight, a[..., 3:]], axis=2)
    a = a.reshape(SIZE, step, SIZE, step, -1).mean(axis=(1, 3))
    if a.shape[2] == 4:
        a[..., :3] /= np.maximum(a[..., 3:], 1e-3)
    rgba = np.ones((SIZE, SIZE, 4))
    rgba[..., : a.shape[2]] = a
    return np.round(np.clip(rgba, 0, 1) * 255).astype(np.uint8).tobytes()


def main():
    shutil.rmtree(os.path.join(ROOT, "PlantStage"), ignore_errors=True)  # only what this script made
    meshes = 0
    for sheet in ("Weeds", "Stalks", "Trees", "Broadleaf", "Cover"):
        with bpy.data.libraries.load(os.path.join(S.ROOT, "assets", "blender", f"Zone_Plants_{sheet}.blend")) as (source, into):
            into.objects = list(source.objects)
        for obj in into.objects:
            pack("Meshes", obj.name, json.dumps(mesh_json(obj.data, sheet), separators=(",", ":")).encode())
            meshes += 1
        for kind in ("Color", "Normal", "Roughness"):
            pack("Maps", f"{sheet}_{kind}", pixels(os.path.join(MAPS, f"{sheet}_{kind}.png")))
    path = lambda *p: {"$path": os.path.relpath(os.path.join(S.ROOT, *p), ROOT).replace(os.sep, "/")}  # noqa: E731
    project = {"name": "plants_test", "tree": {
        "$className": "DataModel",
        "ReplicatedStorage": {"Shared": path("src", "shared")},
        "ServerScriptService": {"Server": {"$className": "Folder", "Tests": {"$className": "Folder", "Spec": path("src", "server", "Tests", "Spec.luau"), "ZonePlants.spec": path("src", "server", "Tests", "ZonePlants.spec.luau")}}},
        "ServerStorage": {"PlantStage": {"$path": "PlantStage"}, "StagePlants": path("scripts", "studio", "stage_plants.luau"), "StageLook": path("scripts", "studio", "stage_look.luau"), "PlaceZonePlants": path("scripts", "studio", "place_zone_plants.luau")},
    }}
    with open(os.path.join(ROOT, "stage.project.json"), "w", encoding="utf8") as file:
        json.dump(project, file, indent=2)
    print(f"[stage] {meshes} meshes and their maps -> {ROOT}")


if __name__ == "__main__":
    main()
