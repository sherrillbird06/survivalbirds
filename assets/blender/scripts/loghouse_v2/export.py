"""Export of the v2 log house test piece, with build_houses.py's recipe (FBX, apply_unit_scale,
-Z forward, Y up, 1 Blender unit = 1 stud) plus Studio staging JSON.

Writes to assets/export/loghouse_v2/:
    LogHouseV2_Test.fbx          every model mesh (13 MeshParts), materials named for their sets
    json/<Part>.json             triangles in Roblox axes (X = -x, Y = z, Z = y) with per-corner
                                 smooth normals and UVs, for scripts/studio/stage_loghouse.luau
    json/index.json              part list with its texture set
    stats.json                   triangles, texture set and size, texel density (px/stud) per part
"""

import json
import math
import os

import bmesh
import bpy

SET_SIZE = {"LH_Logs": 4096, "LH_Roof": 2048, "LH_Trim": 2048, "LH_Plinth": 1024, "LH_Glass": 1024, "LH_Metal": 512}
TRI_LIMIT = 19000
FBX_NAME = "LogHouseV2_Test.fbx"


def model_objects():
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("RenderOnly_") and o.get("lh_part")]


def prepare(ob):
    """Transforms applied, positive scale, merged by distance."""
    assert all(s > 0 for s in ob.scale), f"{ob.name}: negative scale"
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def texel_density(ob, size):
    me = ob.data
    uv = me.uv_layers["UVMap"].data
    vals, total_a, total_uv = [], 0.0, 0.0
    for p in me.polygons:
        a = p.area
        if a < 1e-6:
            continue
        pts = [uv[li].uv for li in p.loop_indices]
        ua = 0.0
        for k in range(1, len(pts) - 1):
            ua += abs((pts[k].x - pts[0].x) * (pts[k + 1].y - pts[0].y) - (pts[k + 1].x - pts[0].x) * (pts[k].y - pts[0].y)) / 2
        total_a += a
        total_uv += ua
        vals.append((math.sqrt(ua * size * size / a), a))
    mean = math.sqrt(total_uv * size * size / max(total_a, 1e-9))
    vals.sort()
    acc, p10, p90 = 0.0, None, None
    for d, a in vals:
        acc += a
        if p10 is None and acc >= 0.1 * total_a:
            p10 = d
        if p90 is None and acc >= 0.9 * total_a:
            p90 = d
    return round(mean, 1), round(p10 or 0, 1), round(p90 or 0, 1)


def mesh_json(ob):
    me = ob.data
    me.calc_loop_triangles()
    uv = me.uv_layers["UVMap"].data
    verts = [round(c, 4) for v in me.vertices for c in (-v.co.x, v.co.z, v.co.y)]
    tris, uvs, nrm = [], [], []
    for lt in me.loop_triangles:
        for li in lt.loops:
            tris.append(me.loops[li].vertex_index)
            u = uv[li].uv
            uvs.extend((round(u.x, 5), round(u.y, 5)))
            n = me.corner_normals[li].vector
            nrm.extend((round(-n.x, 4), round(n.z, 4), round(n.y, 4)))
    return {"v": verts, "t": tris, "uv": uvs, "n": nrm}


def export_all(root, tex, export):
    os.makedirs(export, exist_ok=True)
    jdir = os.path.join(export, "json")
    os.makedirs(jdir, exist_ok=True)
    objs = model_objects()
    stats, index = {}, []
    for ob in objs:
        prepare(ob)
        mname = ob.data.materials[0].name
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        assert tris <= TRI_LIMIT, f"{ob.name}: {tris} triangles is over the export limit {TRI_LIMIT}"
        dens = texel_density(ob, SET_SIZE[mname])
        stats[ob.name] = {"tris": tris, "set": mname, "map_px": SET_SIZE[mname], "texel_px_per_stud": dens[0],
                          "texel_p10": dens[1], "texel_p90": dens[2]}
        with open(os.path.join(jdir, f"{ob.name}.json"), "w") as fh:
            json.dump(mesh_json(ob), fh, separators=(",", ":"))
        index.append({"name": ob.name, "set": mname})
    with open(os.path.join(jdir, "index.json"), "w") as fh:
        json.dump(index, fh, indent=1)
    stats["_total_tris"] = sum(v["tris"] for v in stats.values() if isinstance(v, dict))
    with open(os.path.join(export, "stats.json"), "w") as fh:
        json.dump(stats, fh, indent=1)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(export, FBX_NAME), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
        path_mode="STRIP", bake_space_transform=False,
    )
    print("EXPORT", json.dumps(stats))
