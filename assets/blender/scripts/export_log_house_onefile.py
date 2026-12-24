"""One-file import of the whole log house (owner, 2026-12-17: "Yes, one-file import").

Writes assets/export/loghouse_v2_onefile/LogHouseV2_OneFile.fbx: the shell parts plus the 22 windows
as real geometry (no script, no placements), unit 1's surrounds on their own faded-blue copy of the
trim maps, every texture embedded at 1024 px (Roblox stores images at 1024 at most, so larger maps
would only be shrunk on upload), the same axes and scale recipe as every other FBX in the project
(-Z forward, Y up, 1 unit = 1 stud), and the footprint centred on the origin at ground level.

Run:  blender -b assets/blender/LogHouseV2_Whole.blend --python assets/blender/scripts/export_log_house_onefile.py
"""

import os
import sys

import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TEX = os.path.join(ROOT, "assets", "blender", "textures", "loghouse_v2_whole")
OUT = os.path.join(ROOT, "assets", "export", "loghouse_v2_onefile")
OUT_TEX = os.path.join(OUT, "textures")
SETS = ("LH_Logs", "LH_Roof", "LH_Trim", "LH_Plinth", "LH_Glass", "LH_Metal")
MAP_PX = 1024
TRI_LIMIT = 20000


def small_image(src_name, dst_name, tint=None):
    """The map at 1024 px, written next to the FBX (embedded on export)."""
    im = bpy.data.images.load(os.path.join(TEX, src_name), check_existing=False)
    im.scale(MAP_PX, MAP_PX)
    if tint is not None:
        px = np.empty(MAP_PX * MAP_PX * 4, np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        px[:, :3] *= np.array(tint, np.float32)
        im.pixels.foreach_set(px.ravel())
    path = os.path.join(OUT_TEX, dst_name)
    im.name = dst_name  # the FBX names each embedded image after this: unique per set and tint
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return im


def fbx_material(name, set_name, tint=None):
    """A plain PBR material the FBX exporter can follow: each map wired straight to its input."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs[0], out.inputs[0])
    tag = name.replace("LH_", "")

    def tex(kind, non_color, t=None):
        im = small_image(f"{set_name}_{kind}.png", f"{tag}_{kind}.png", t)
        im.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = im
        return n

    c = tex("color", False, tint)
    nt.links.new(c.outputs["Color"], bs.inputs["Base Color"])
    if set_name == "LH_Glass":
        nt.links.new(c.outputs["Alpha"], bs.inputs["Alpha"])
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"
    r = tex("rough", True)
    nt.links.new(r.outputs["Color"], bs.inputs["Roughness"])
    mt = tex("metal", True)
    nt.links.new(mt.outputs["Color"], bs.inputs["Metallic"])
    nm_img = tex("normal", True)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(nm_img.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    return m


def main():
    os.makedirs(OUT_TEX, exist_ok=True)
    mats = {s: fbx_material(s, s) for s in SETS}
    tint = None
    for o in bpy.data.objects:
        if o.get("lh_instance") and o.name.endswith("_Surround") and tuple(round(c, 3) for c in o.color[:3]) != (1.0, 1.0, 1.0):
            tint = tuple(o.color[:3])
            break
    blue = fbx_material("LH_TrimBlue", "LH_Trim", tint) if tint else None

    keep = []
    # shell parts (the export's MeshParts), not the window kit masters off at the side
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.get("lh_part") and not o.name.startswith(("Kit_", "RenderOnly_")):
            keep.append(o)
    # the windows: each linked instance becomes its own real mesh where it stands
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.get("lh_instance"):
            o.data = o.data.copy()
            o.data.transform(o.matrix_world)
            o.matrix_world = o.matrix_world.Identity(4)
            if blue is not None and o.name.endswith("_Surround") and o.color[0] < 0.999:
                o.data.materials.clear()
                o.data.materials.append(blue)
            keep.append(o)
    for o in keep:
        if o.matrix_world != o.matrix_world.Identity(4):
            o.data = o.data.copy() if o.data.users > 1 else o.data
            o.data.transform(o.matrix_world)
            o.matrix_world = o.matrix_world.Identity(4)
        if o.data.materials and o.data.materials[0] and o.data.materials[0].name in mats:
            o.data.materials[0] = mats[o.data.materials[0].name]
        elif o.data.materials and o.data.materials[0] and o.data.materials[0].name.split(".")[0] in mats:
            o.data.materials[0] = mats[o.data.materials[0].name.split(".")[0]]
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        assert tris <= TRI_LIMIT, f"{o.name}: {tris} triangles"
    bad = [o.name for o in keep if not o.data.materials or o.data.materials[0] not in list(mats.values()) + [blue]]
    assert not bad, f"parts without an export material: {bad[:8]}"
    # footprint centred on the origin at ground level (the build already is): check
    xs = [(o.matrix_world @ v.co).x for o in keep for v in list(o.data.vertices)[::50]]
    ys = [(o.matrix_world @ v.co).y for o in keep for v in list(o.data.vertices)[::50]]
    print("FOOTPRINT x %.2f..%.2f y %.2f..%.2f" % (min(xs), max(xs), min(ys), max(ys)))

    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    path = os.path.join(OUT, "LogHouseV2_OneFile.fbx")
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
        path_mode="COPY", embed_textures=True, bake_space_transform=False,
    )
    total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in keep)
    windows = len({o.name.split("_")[0] for o in keep if o.get("lh_instance")})
    print("ONEFILE", path, "parts", len(keep), "windows", windows, "tris", total, "MB %.1f" % (os.path.getsize(path) / 1e6))


main()
sys.stdout.flush()
