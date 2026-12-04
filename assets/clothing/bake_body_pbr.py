"""Realistic flat clothing, baked straight onto the body: each garment (modelled round the blocky R15
body by bake_clothing.py's builders, with the gear kit's materials) is baked selected-to-active onto
the body part meshes themselves, in their own UV layout: Roblox's five-texture body composite
(Torso: UpperTorso + LowerTorso; each arm: upper, lower, hand; each leg: upper, lower, foot). The
layouts come from the meshes (assets/clothing/r15/uv_<Part>.json, read in Studio with EditableMesh).

Per garment and atlas it writes Color (with alpha: 0 where there's no cloth, so skin shows through
the SurfaceAppearance's Overlay), Normal (tangent) and Roughness, 1024 square, graded like the gear:

    blender -b --factory-startup --python assets/clothing/bake_body_pbr.py -- . <Garment> [...]

-> assets/clothing/pbr/<Garment>/<Atlas>_{Color,Normal,Roughness}.png

Body space (Blender, as bake_clothing): -Y front, Z up, the character's right is -X. A Roblox mesh
point (x right, y up, z back) is (-x, z, y) here, about the part's centre.
"""

import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "blender", "scripts"))
import weapon_lib as W  # noqa: E402
import bake_clothing as C  # noqa: E402  (garment builders, body parts; registers the gear recipes)
import garments  # noqa: E402,F401  (the rest of the wardrobe, added to C.GARMENTS)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
WANTED = ARGS[1:]
SIZE = 1024
UV_DIR = os.path.join(ROOT, "assets", "clothing", "r15")
OUT = os.path.join(ROOT, "assets", "clothing", "pbr")
GRADE = {"gamma": 0.62, "saturation": 1.12}

ATLASES = {
    "Torso": ("UpperTorso", "LowerTorso"),
    "LeftArm": ("LeftUpperArm", "LeftLowerArm", "LeftHand"),
    "RightArm": ("RightUpperArm", "RightLowerArm", "RightHand"),
    "LeftLeg": ("LeftUpperLeg", "LeftLowerLeg", "LeftFoot"),
    "RightLeg": ("RightUpperLeg", "RightLowerLeg", "RightFoot"),
}


def body_atlas(name, parts, col):
    """One object per atlas: its body parts' meshes, placed on the body, with the meshes' own UVs."""
    verts, faces, uvs = [], [], []
    for part in parts:
        data = json.load(open(os.path.join(UV_DIR, f"uv_{part}.json"), encoding="utf-8"))
        (cx, cy, cz), _ = C.PARTS[part]
        for tri in data["tris"]:
            idx = []
            for x, y, z, u, v in tri:
                verts.append((cx - x, cy + z, cz + y))
                uvs.append((u, 1.0 - v))
                idx.append(len(verts) - 1)
            faces.append(tuple(idx))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            layer.data[li].uv = uvs[mesh.loops[li].vertex_index]
    mesh.validate()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    # outward normals (the meshes are closed boxes)
    bpy.context.view_layer.objects.active = obj
    W.select_only([obj], obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for poly in mesh.polygons:
        poly.use_smooth = False
    return obj


def target_material(obj, img):
    """The body mesh's own material: just an image node to bake into."""
    mat = bpy.data.materials.new(f"{obj.name}_Bake")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.nodes.active = tex
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return tex


def point_emission(mats, key):
    """Every garment material emits one channel (colour, roughness) or plain white (coverage)."""
    for m in mats:
        b = W._BAKE[m.name]
        nb = b["nb"]
        for link in list(b["emission"].inputs["Color"].links):
            nb.t.links.remove(link)
        if key == "cover":
            b["emission"].inputs["Color"].default_value = (1, 1, 1, 1)
        else:
            src = b[key]
            if isinstance(src, bpy.types.NodeSocket):
                if src.type == "VALUE":
                    comb = nb.node("ShaderNodeCombineColor")
                    for c in ("Red", "Green", "Blue"):
                        nb.set(comb, c, src)
                    src = comb.outputs[0]
                nb.t.links.new(src, b["emission"].inputs["Color"])
            else:
                b["emission"].inputs["Color"].default_value = (src, src, src, 1.0)
        b["out_emit"].is_active_output = True


def bake_onto(target, sources, kind, samples, extrusion):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    bake = scene.render.bake
    bake.use_selected_to_active = True
    bake.cage_extrusion = extrusion
    bake.max_ray_distance = extrusion * 2
    bake.margin = 6
    bake.margin_type = "EXTEND"
    W.select_only(sources + [target], target)
    if kind == "NORMAL":
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_selected_to_active=True,
                            cage_extrusion=extrusion, max_ray_distance=extrusion * 2, margin=6)
    else:
        bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=extrusion,
                            max_ray_distance=extrusion * 2, margin=6, use_clear=True)


MAX_TILT_Z = 0.72  # cloth on a box never leans more than ~45 degrees off the body's face


def limit_tilt(rgb):
    """Tangent normals (0..1 encoded) leaned no further than MAX_TILT_Z: where the cage's rays graze
    the garment's side walls (the shoulders' and hems' caps), the bake reads them as near-sideways
    and paints the cap yellow; real cloth there lies almost flat."""
    n = rgb * 2.0 - 1.0
    z = np.clip(n[..., 2:3], -1.0, 1.0)
    xy = n[..., :2]
    over = z < MAX_TILT_Z
    length = np.linalg.norm(xy, axis=-1, keepdims=True) + 1e-6
    xy_max = np.sqrt(1.0 - MAX_TILT_Z ** 2)
    xy = np.where(over, xy / length * xy_max, xy)
    z = np.where(over, MAX_TILT_Z, z)
    return (np.concatenate([xy, z], axis=-1) + 1.0) / 2.0


def pixels(img):
    return np.array(img.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)


def save(arr, path, non_color):
    img = bpy.data.images.new(os.path.basename(path), SIZE, SIZE, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def bake_garment(gid):
    _, build = C.GARMENTS[gid]
    scene = W.reset_scene()
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "Standard"
    col = bpy.data.collections.new(gid)
    scene.collection.children.link(col)
    M = C.mats_common()
    cloth = []

    def add(name, bm, mat, part):
        obj = W.to_object(W.Part(name, bm, mat, bevel=0.0), col)
        obj["part"] = part
        cloth.append(obj)

    build(M, add)
    for o in cloth:
        W.apply_modifiers(o)
    # the cloth's own masks (cavity, edges) for its wear-aware materials
    W.unwrap_atlas(cloth)
    W.bake_masks(cloth, 2048)
    mats = list(M.values())
    out_dir = os.path.join(OUT, gid)
    os.makedirs(out_dir, exist_ok=True)
    for atlas, parts in ATLASES.items():
        sources = [o for o in cloth if o["part"] in parts]
        if not sources:
            continue
        target = body_atlas(atlas, parts, col)
        maps = {}
        for chan, key, kind, non_color, samples in (
            ("Cover", "cover", "EMIT", True, 4),
            ("Color", "color", "EMIT", False, 16),
            ("Roughness", "rough", "EMIT", True, 4),
            ("Normal", None, "NORMAL", True, 32),
        ):
            img = W.new_image(f"{gid}_{atlas}_{chan}", SIZE, non_color)
            target_material(target, img)
            if key:
                point_emission(mats, key)
            else:
                for m in mats:
                    W._BAKE[m.name]["out_bsdf"].is_active_output = True
            bake_onto(target, sources, kind, samples, 0.16)
            maps[chan] = pixels(img)
        cover = maps["Cover"][..., 0:1]
        alpha = np.clip((cover - 0.05) / 0.9, 0.0, 1.0)
        rgb = np.clip(maps["Color"][..., :3], 0, 1) ** GRADE["gamma"]
        grey = rgb.mean(axis=2, keepdims=True)
        rgb = np.clip(grey + (rgb - grey) * GRADE["saturation"], 0, 1)
        color = np.concatenate([rgb, alpha], axis=2)
        save(color, os.path.join(out_dir, f"{atlas}_Color.png"), False)
        rough = maps["Roughness"].copy()
        rough[..., 3] = 1.0
        save(rough, os.path.join(out_dir, f"{atlas}_Roughness.png"), True)
        normal = maps["Normal"].copy()
        normal[..., :3] = limit_tilt(normal[..., :3])
        # flat where there's no cloth
        flat = np.array([0.5, 0.5, 1.0], dtype=np.float32)
        normal[..., :3] = normal[..., :3] * alpha + flat * (1 - alpha)
        normal[..., 3] = 1.0
        save(normal, os.path.join(out_dir, f"{atlas}_Normal.png"), True)
        print("BAKED", gid, atlas)
    for m in mats:
        W._BAKE[m.name]["out_bsdf"].is_active_output = True


def main():
    for gid in WANTED or list(C.GARMENTS):
        bake_garment(gid)


if __name__ == "__main__":
    main()
