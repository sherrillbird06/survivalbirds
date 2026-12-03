"""The six gas masks refitted to the head the characters really have (owner, 2026-12-03: "the gas
mask still isn't flush on our head").

build_masks.py fitted every mask to a 1.2-stud box with 0.1 rounding (its head_proxy). The head the
characters wear is Roblox's default head: a cylinder 1.2 across and 1.2 tall about the vertical
axis, its rims rounded at 0.3 (measured in Studio by raycasting the head mesh). On that head a mask
fitted to the box floats: the face piece's rim stands off the cheeks (the box's corners are 0.2
further out than the cylinder at 45 degrees) and the straps loop clear of the head's sides.

This moves every vertex along its direction from the head's centre by the difference between the
two heads' surfaces in that direction, so whatever sat on the box (or a set distance off it) sits
on the round head (or the same distance off it): the face piece wraps round the face, the straps
lie on the head. Straight ahead the two heads meet, so the eyepieces, valves and canister barely
move. Topology and UVs are untouched, so the masks' baked maps still fit; normals are carried
through the warp (J^-T). The canisters move rigidly (they are screwed-on parts, not rubber).

    blender -b --factory-startup --python assets/blender/scripts/fit_masks_round_head.py -- <repo root>

Reads assets/export/weapons/<Asset>.glb, writes assets/export/weapons/Masks_RoundHead.fbx (+ .glb):
one file with all six masks' pieces, named as before, for one Import 3D; and prints, per mask, how
far the face piece's rim and the straps sit off the round head before and after.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
DIR = os.path.join(ROOT, "assets", "export", "weapons")
ASSETS = ["MaskGM41Shakhta", "MaskGM41SBokovoy", "MaskIMPSavan", "MaskIMPStrannik", "MaskPV12Dvoyka",
          "MaskPV9Panorama"]

HEAD_C = Vector((0.0, 0.0, 1.4))  # build_masks.py's head centre (UpperTorso space, Blender axes)
HALF = 0.6
BOX_ROUND = 0.1  # build_masks.head_proxy's bevel
CYL_ROUND = 0.3  # the real head's rim (Studio: r 0.55 at 0.45 up, 0.455 at 0.55, 0.3 at the top)


def sdf_box(q):
    d = Vector((abs(q.x), abs(q.y), abs(q.z))) - Vector((HALF - BOX_ROUND,) * 3)
    outside = Vector((max(d.x, 0.0), max(d.y, 0.0), max(d.z, 0.0))).length
    return outside + min(max(d.x, d.y, d.z), 0.0) - BOX_ROUND


def sdf_head(q):
    r = math.hypot(q.x, q.y)
    a, b = r - (HALF - CYL_ROUND), abs(q.z) - (HALF - CYL_ROUND)
    return math.hypot(max(a, 0.0), max(b, 0.0)) + min(max(a, b), 0.0) - CYL_ROUND


def surface(sdf, w):
    """How far from the centre, along unit `w`, the surface is."""
    lo, hi = 0.0, 2.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if sdf(w * mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def warp(p):
    q = p - HEAD_C
    length = q.length
    if length < 1e-6:
        return p.copy()
    w = q / length
    shift = surface(sdf_head, w) - surface(sdf_box, w)
    return HEAD_C + w * max(length + shift, 0.05)


def jacobian(p, h=0.002):
    cols = []
    for axis in range(3):
        e = Vector((0.0, 0.0, 0.0))
        e[axis] = h
        cols.append((warp(p + e) - warp(p - e)) / (2 * h))
    return Matrix((
        (cols[0].x, cols[1].x, cols[2].x),
        (cols[0].y, cols[1].y, cols[2].y),
        (cols[0].z, cols[1].z, cols[2].z),
    ))


def import_glb(asset):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(DIR, asset + ".glb"))
    objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in objs if o.type == "MESH"]
    # world positions into the vertices, no parents, so the warp reads real space
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    W.select_only(meshes, meshes[0])
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in objs:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    return meshes


def warp_mesh(obj):
    mesh = obj.data
    loops = [Vector(n.vector) for n in mesh.corner_normals]
    jac = {}
    for v in mesh.vertices:
        p = v.co.copy()
        jac[v.index] = jacobian(p).inverted_safe().transposed()
    new = [warp(v.co.copy()) for v in mesh.vertices]
    normals = []
    for loop in mesh.loops:
        n = jac[loop.vertex_index] @ loops[loop.index]
        normals.append(n.normalized() if n.length > 1e-9 else loops[loop.index])
    for v, p in zip(mesh.vertices, new):
        v.co = p
    mesh.update()
    mesh.normals_split_custom_set(normals)
    mesh.update()


def move_rigid(obj):
    vs = [v.co for v in obj.data.vertices]
    c = sum(vs, Vector()) / len(vs)
    d = warp(c) - c
    for v in obj.data.vertices:
        v.co += d
    obj.data.update()


def report(asset, obj, label):
    """The rubber's fit on the round head: the inner half of its vertices' distances off it."""
    ds = sorted(sdf_head(v.co - HEAD_C) for v in obj.data.vertices)
    inner = ds[: max(1, len(ds) // 2)]
    near = [d for d in inner if d < 0.4]
    worst = max(near) if near else 0.0
    print(f"FIT {asset} {label}: inner gap max {worst:.3f}, deepest {ds[0]:.3f}, "
          f"within 0.05: {sum(1 for d in inner if abs(d) <= 0.05) / len(inner):.0%}")


def main():
    W.reset_scene()
    out = []
    for asset in ASSETS:
        meshes = import_glb(asset)
        for o in meshes:
            piece = o.name.split("_")[-1].split(".")[0]
            o.name = f"{asset}_{piece}"
            o.data.name = o.name
            if piece == "Body":
                report(asset, o, "before")
                warp_mesh(o)
                report(asset, o, "after")
            elif piece == "Lens":
                warp_mesh(o)
            elif piece.startswith("Filter"):
                move_rigid(o)
            out.append(o)
        print("FITTED", asset, sorted(o.name for o in meshes))
    W.export(out, os.path.join(DIR, "Masks_RoundHead.fbx"), os.path.join(DIR, "Masks_RoundHead.glb"))
    print("EXPORTED", len(out))


if __name__ == "__main__":
    main()
