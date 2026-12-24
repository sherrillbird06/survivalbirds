"""Exports a baked garment: one FBX of its pieces standing on the player's rest pose, its maps, and
meshes for staging it in Studio before it is imported.

    blender -b --factory-startup -P assets/clothing/export_garment.py -- <repo> <work dir> <Garment>

Writes assets/export/clothing/<Garment>.fbx and <Garment>_<BodyPart>_{Color,Normal,Roughness,Metalness}.png,
and <work dir>/stage/<BodyPart>.json (+ raw maps) and frames.json (the body in each pose) for scripts/studio/stage_garment.luau. Origin_Marker, a
0.1 stud cube, sits at the HumanoidRootPart's centre and Front_Marker 2 studs in front of it, so
import_garment.luau can place the pieces whichever way round the importer leaves them.
"""

import base64
import json
import os
import shutil
import sys

os.environ["AG_BODY"] = "player"
ROOT, WORK, GARMENT = sys.argv[sys.argv.index("--") + 1:][:3]
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402
from creature_lib import export_fbx  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[: sys.argv.index("--") + 1] + [ROOT, WORK, "", "rest", "front"]
import wear_preview  # noqa: E402

P = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Blender <-> Roblox
LIMIT = 19000
POSES = ("rest", "Aim", "Run@0.25", "CrouchWalk@0.25")
MAPS = {"color": "Color", "normal": "Normal", "rough": "Roughness", "metal": "Metalness"}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out, stage = os.path.join(ROOT, "assets", "export", "clothing"), os.path.join(WORK, "stage")
    os.makedirs(out, exist_ok=True)
    os.makedirs(stage, exist_ok=True)
    frames = body_lib.body_frames({j: Matrix.Identity(4) for j in A.JOINTS})
    poses = {p: {n: [*m.translation, *(c for row in m.to_3x3() for c in row)]
                 for n, m in body_lib.body_frames(wear_preview.pose(p)).items()} for p in POSES}
    json.dump({"sizes": A.SIZES, "poses": poses}, open(os.path.join(stage, "frames.json"), "w"))
    pieces = []
    for name, y in (("Origin_Marker", 0), ("Front_Marker", -2)):
        bpy.ops.mesh.primitive_cube_add(size=0.1, location=(0, y, 0))
        bpy.context.object.name = name
        pieces.append(bpy.context.object)
    for part in A.SIZES:
        path = os.path.join(WORK, part + ".blend")
        if not os.path.exists(path):
            continue
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = [n for n in src.objects if n == part]
        obj = dst.objects[0]
        bpy.context.scene.collection.objects.link(obj)
        mesh = obj.data
        count = len(mesh.polygons)
        assert count <= LIMIT, f"{part} has {count} triangles"
        uv = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers[0].data.foreach_get("uv", uv)
        assert uv.min() >= 0 and uv.max() <= 1, f"{part}: UVs leave the tile"
        to = P.to_3x3()
        json.dump({
            "v": [round(c, 5) for v in mesh.vertices for c in to @ v.co],
            "n": [round(c, 4) for v in mesh.vertices for c in to @ v.normal],
            "t": [i for p in mesh.polygons for i in p.vertices],
            "uv": [round(float(c), 5) for c in uv],
        }, open(os.path.join(stage, part + ".json"), "w"), separators=(",", ":"))
        for kind, name in MAPS.items():
            source = os.path.join(WORK, f"{part}_{kind}.png")
            shutil.copy(source, os.path.join(out, f"{GARMENT}_{part}_{name}.png"))
            image = bpy.data.images.load(source)
            image.colorspace_settings.name = "Non-Color"
            image.alpha_mode = "CHANNEL_PACKED"
            assert tuple(image.size) == (1024, 1024), f"{part} {name} is {tuple(image.size)}"
            px = np.empty(1024 * 1024 * 4, np.float32)
            image.pixels.foreach_get(px)
            raw = (px.reshape(1024, 1024, 4)[::-1] * 255 + 0.5).astype(np.uint8).tobytes()
            open(os.path.join(stage, f"{part}_{name}.b64"), "wb").write(base64.b64encode(raw))
        obj.name = f"{GARMENT}_{part}"
        obj.matrix_world = P @ frames[part] @ P
        pieces.append(obj)
        print(f"[export] {obj.name} {count} triangles")
    bpy.context.view_layer.update()
    export_fbx(os.path.join(out, GARMENT + ".fbx"), pieces, False)
    # read it back: same pieces, same sizes
    want = {o.name: (len(o.data.polygons), tuple(round(d, 3) for d in o.dimensions)) for o in pieces}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(out, GARMENT + ".fbx"))
    bpy.context.view_layer.update()
    got = {o.name: (len(o.data.polygons), tuple(round(d, 3) for d in o.dimensions)) for o in bpy.data.objects}
    print("[export] read back", "same" if set(got) == set(want) and all(
        got[k][0] == want[k][0] and sorted(got[k][1]) == sorted(want[k][1]) for k in want) else f"DIFFERS {got} {want}")


main()
