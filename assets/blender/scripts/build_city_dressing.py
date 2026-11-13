"""City dressing for the foggy-street reference: growth over the facades, crowd-control barriers
and a skybridge, built with the benchmark's helpers (build_benchmark.py).

    blender -b --factory-startup --python assets/blender/scripts/build_city_dressing.py -- .

Pieces (each at the origin; in Roblox the wall pieces lie on the model's XY plane with their front
to -Z, so they sit flat on a facade; the skybridge runs along the model's +X):
- IvyRiseA/B/C: ivy climbing a wall from its foot, small to large: wandering vines that branch
  and carry clumps of leaves standing off the wall.
- IvyHangA/B: growth spilling down from a cornice or roof edge.
- CrowdBarrier: a steel crowd-control barrier, posts and bars, feet out both sides.
- Skybridge: an enclosed footbridge, concrete deck and roof, glazed sides in steel frames (some
  panes gone), beams under the deck; 60 studs long, stretched to fit the gap it spans.

Exports assets/export/City_Dressing.fbx. scripts/studio/import_city_dressing.luau maps the looks.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = globals().get("KIT_ROOT", os.getcwd())
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import build_benchmark as B  # noqa: E402

NAME = "City_Dressing"
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews", "city_dressing")
Z = Vector((0, 0, 1))
rng = B.rng


def leaf_clump(group, fr, u, v, spread_u, spread_v):
    """Five leaf cards round a point on a wall, standing off it at every angle."""
    for _ in range(5):
        lu, lv = u + rng.uniform(-spread_u, spread_u), v + rng.uniform(-spread_v, spread_v)
        size = rng.uniform(1.0, 1.8)
        tilt = rng.uniform(-0.6, 0.6)
        spin = rng.uniform(0, math.tau)
        c = fr.p(lu, lv, rng.uniform(0.18, 0.6))
        a_ = Vector((math.cos(spin), 0, math.sin(spin)))
        uvec = fr.u * a_.x + Z * a_.z
        vvec = (fr.u * -a_.z + Z * a_.x) * math.cos(tilt) + fr.n * math.sin(tilt)
        half = size / 2
        corners = [c - uvec * half - vvec * half, c + uvec * half - vvec * half, c + uvec * half + vvec * half, c - uvec * half + vvec * half]
        B.add(group, "Ivy", [tuple(q) for q in corners], [(0, 0), (1, 0), (1, 1), (0, 1)])


def ivy_rise(group, width, height, roots):
    """Ivy climbing from the foot of a `width` x `height` patch of wall (front to -Y)."""
    fr = B.Fr(group, (-width / 2, 0, 0), (0, -1, 0), width)
    for _ in range(roots):
        u = rng.uniform(1.0, width - 1.0)
        stack = [(u, 0.2, 0.0, rng.uniform(height * 0.55, height))]
        while stack:
            u, v, heading, reach = stack.pop()
            prev = fr.p(u, v, 0.12)
            while v < reach:
                heading = max(-0.9, min(0.9, heading + rng.uniform(-0.35, 0.35)))
                nu, nv = u + math.sin(heading) * 0.8, v + math.cos(heading) * 0.8
                if nu < 0.3 or nu > width - 0.3:
                    break
                here = fr.p(nu, nv, 0.12)
                B.tube(group, "Vine", prev, here, 0.07, 0.06, 3, smooth=False)
                leaf_clump(group, fr, nu, nv, 0.9, 0.55)
                if rng.random() < 0.13:
                    stack.append((nu, nv, heading + rng.choice((-0.8, 0.8)), reach * rng.uniform(0.6, 0.95)))
                prev, u, v = here, nu, nv


def ivy_hang(group, width, drop, strands):
    """Growth spilling down from a ledge at the top of the patch (its origin is the ledge)."""
    fr = B.Fr(group, (-width / 2, 0, 0), (0, -1, 0), width)
    # a mat along the ledge itself
    u = 0.4
    while u < width - 0.4:
        leaf_clump(group, fr, u, -0.4, 0.7, 0.5)
        u += 0.9
    for _ in range(strands):
        u = rng.uniform(0.6, width - 0.6)
        v = 0.0
        prev = fr.p(u, v, 0.25)
        length = rng.uniform(drop * 0.35, drop)
        heading = 0.0
        while -v < length:
            heading = max(-0.5, min(0.5, heading + rng.uniform(-0.25, 0.25)))
            u2 = min(width - 0.3, max(0.3, u + math.sin(heading) * 0.7))
            v2 = v - 0.8
            here = fr.p(u2, v2, 0.25)
            B.tube(group, "Vine", prev, here, 0.06, 0.05, 3, smooth=False)
            if rng.random() < 0.85:
                leaf_clump(group, fr, u2, v2, 0.6, 0.45)
            prev, u, v = here, u2, v2


def crowd_barrier():
    """A steel crowd-control barrier: 7.6 studs long, 3.6 tall, on two flat feet."""
    g = "CrowdBarrier"
    length, height = 7.6, 3.6
    x0, x1 = -length / 2, length / 2
    for x in (x0 + 0.25, x1 - 0.25):
        B.tube(g, "Steel", (x, 0, 0.35), (x, 0, height), 0.13, 0.13, 8)
        B.cap(g, "Steel", (x, 0, height), Z, 0.13, 8)
        # the foot: a flat bar out both sides
        B.block(g, "Steel", (x, 0, 0.12), (0.25, 3.2, 0.12))
        B.tube(g, "Steel", (x, -1.5, 0.18), (x, 0, 0.6), 0.06, 0.06, 6)
        B.tube(g, "Steel", (x, 1.5, 0.18), (x, 0, 0.6), 0.06, 0.06, 6)
    for z in (0.75, height - 0.15):
        B.tube(g, "Steel", (x0 + 0.25, 0, z), (x1 - 0.25, 0, z), 0.11, 0.11, 8)
    n = 14
    for k in range(1, n):
        x = x0 + 0.25 + (length - 0.5) * k / n
        if rng.random() < 0.08:
            continue  # a bar knocked out
        B.tube(g, "Steel", (x, 0, 0.75), (x, 0, height - 0.15), 0.045, 0.045, 5)
    # the hooks that link it to the next one
    B.tube(g, "Steel", (x1 - 0.25, 0, height - 0.6), (x1 + 0.2, 0, height - 0.6), 0.05, 0.05, 5)
    B.tube(g, "Steel", (x0 - 0.2, 0, height - 0.6), (x0 + 0.25, 0, height - 0.6), 0.05, 0.05, 5)


def skybridge():
    """An enclosed footbridge 60 studs long along +X (from x = 0), 10 wide, 10 tall inside."""
    g = "Skybridge"
    L, W, H = 60.0, 10.0, 10.0
    deck, roof = 1.2, 1.0
    B.block(g, "Concrete", (L / 2, 0, -deck / 2), (L, W, deck))
    B.block(g, "Concrete", (L / 2, 0, H + roof / 2), (L, W + 0.6, roof))
    B.block(g, "PaintDark", (L / 2, 0, H + roof + 0.2), (L, W + 1.0, 0.4))
    # beams under the deck
    for y in (-W / 2 + 1.2, W / 2 - 1.2):
        B.block(g, "PaintDark", (L / 2, y, -deck - 0.9), (L, 0.8, 1.8))
    x = 0.0
    while x < L - 0.1:
        B.block(g, "PaintDark", (x + 0.3, 0, -deck - 0.6), (0.6, W, 1.2))
        x += 7.5
    for side in (-1, 1):
        # a frame's U runs Z x normal: -X on the +Y side (start at x = L), +X on the -Y side (start at 0)
        fr = B.Fr(g, (L, W / 2, 0), (0, 1, 0), L) if side > 0 else B.Fr(g, (0, -W / 2, 0), (0, -1, 0), L)
        # concrete upstand, glazing above in steel frames
        fr.box("Concrete", 0, L, 0, 3.2, 0, 0.3)
        bay = 5.0
        u = 0.0
        while u < L - 0.1:
            cond = rng.choice(["grimy", "grimy", "clean", "cracked", "holed", "missing", "grimy"])
            if cond != "missing":
                fr.rect("Glass", u + 0.2, u + bay - 0.2, 3.2, H - 0.3, -0.1, B.GLASS["holed" if cond == "holed" else ("cracked" if cond == "cracked" else ("clean" if cond == "clean" else "grimy"))])
            fr.box("PaintDark", u, u + 0.25, 3.2, H, 0, 0.25)
            u += bay
        fr.box("PaintDark", L - 0.25, L, 3.2, H, 0, 0.25)
        fr.box("PaintDark", 0, L, H - 0.3, H, 0, 0.3)
        fr.box("PaintDark", 0, L, 3.0, 3.3, 0, 0.3)
    # inside: the floor and the ceiling, so you see a corridor through the glass
    B.add(g, "Floor", [(0, -W / 2, 0.02), (L, -W / 2, 0.02), (L, W / 2, 0.02), (0, W / 2, 0.02)], [(0, 0), (6, 0), (6, 1), (0, 1)])
    B.add(g, "Room", [(0, W / 2, H - 0.02), (L, W / 2, H - 0.02), (L, -W / 2, H - 0.02), (0, -W / 2, H - 0.02)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def build():
    rng.seed(7777)
    ivy_rise("IvyRiseA", 8.0, 12.0, 3)
    ivy_rise("IvyRiseB", 12.0, 22.0, 5)
    ivy_rise("IvyRiseC", 16.0, 34.0, 7)
    ivy_hang("IvyHangA", 10.0, 8.0, 7)
    ivy_hang("IvyHangB", 16.0, 14.0, 12)
    crowd_barrier()
    skybridge()


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    B.meshes.clear()
    B.TILE.update({"Concrete": 16, "PaintDark": 4, "Floor": 10})
    build()
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    objs = B.build_meshes()
    tris, parts = {}, {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        if asset == "Origin":
            continue
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
        parts[asset] = parts.get(asset, 0) + 1
    os.makedirs(EXPORT_DIR, exist_ok=True)
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXPORT_DIR, f"{NAME}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="FACE", path_mode="AUTO",
    )
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", f"{NAME}.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": parts})


if __name__ == "__main__":
    main()
