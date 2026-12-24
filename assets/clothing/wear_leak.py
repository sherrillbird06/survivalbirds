"""Does the body show through the clothing's joints? Poses the player's body with the game's own clips,
paints it red under the clothes, looks from 32 sides and measures the widest red gap in studs.

    blender -b --factory-startup -P assets/clothing/wear_leak.py -- <repo> <work dir> <out dir> <pose,pose>

Passes when no gap is wider than 0.05 studs. Limbs with no clothing yet are left out of the picture,
and the forearm's end counts as bare wrist.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[sys.argv.index("--") + 1:]
ROOT, WORK, OUT, POSES = ARGS[:4]
sys.argv = sys.argv[: sys.argv.index("--") + 1] + [ROOT, WORK, OUT, "rest", "front"]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import wear_preview as wear  # noqa: E402

SIZE, SPAN, LIMIT = 700, 5.2, 0.05
P = wear.P


def flat(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    return mat


def widest(mask):
    """The widest gap in pixels: how many times the red can be peeled before none is left, twice over."""
    count, m = 0, mask
    while m.any():
        q = np.pad(m, 1)
        m = m & q[2:, 1:-1] & q[:-2, 1:-1] & q[1:-1, 2:] & q[1:-1, :-2]
        count += 1
    return max(0, 2 * count - 1)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    red, cloth, other = flat("Red", (1, 0, 0)), flat("Cloth", (0, 1, 0)), flat("Other", (0, 0, 1))
    body, worn = {}, {}
    for part, size in wear.A.SIZES.items():
        clothed = os.path.exists(os.path.join(WORK, part + ".blend"))
        if part.startswith("Left") and "Arm" in part or part == "LeftHand":
            continue
        size = [v - 0.004 for v in size]
        body[part] = wear.body_box(part, size, red if clothed and part != "LowerTorso" else other)
        if part.endswith("LowerArm"):  # the wrist, in the sleeve's mouth, is bare like the hand
            body[part].data.materials.append(other)
            for poly in body[part].data.polygons:
                poly.material_index = int(poly.normal.z < -0.5)
        if clothed:
            with bpy.data.libraries.load(os.path.join(WORK, part + ".blend")) as (src, dst):
                dst.objects = [n for n in src.objects if n == part]
            worn[part] = dst.objects[0]
            scene.collection.objects.link(worn[part])
            worn[part].data.materials.clear()
            worn[part].data.materials.append(cloth)
    if "LowerTorso" in worn:  # only the strip of hips the jacket's hem should hide
        hips = wear.body_box("Hips", (1.994, 0.20, 0.994), red)
        hips.data.transform(wear.Matrix.Translation((0, 0, 0.0975)))
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light, shading.color_type = "FLAT", "MATERIAL"
    shading.show_backface_culling = False  # the pieces are worn DoubleSided
    scene.display.render_aa = "OFF"
    scene.view_settings.view_transform = "Raw"
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", SPAN
    scene.collection.objects.link(cam)
    scene.camera = cam
    # 16 ways round at eye height, 8 from above and 8 from below
    ways = [(math.sin(a), -math.cos(a), 0.12) for a in np.arange(16) / 8 * math.pi]
    ways += [(math.sin(a), -math.cos(a), h) for h in (1.0, -0.8) for a in (np.arange(8) + 0.5) / 4 * math.pi]
    worst = 0.0
    for old in os.listdir(OUT):
        if old.startswith("leak") and old.endswith(".png"):
            os.remove(os.path.join(OUT, old))
    for which in POSES.split(","):
        frames = wear.body_lib.body_frames(wear.pose(which))
        for part, o in [*body.items(), *worn.items()]:
            o.matrix_world = P @ frames[part] @ P
        if "LowerTorso" in worn:
            hips.matrix_world = P @ frames["LowerTorso"] @ P
        target = (P @ frames["UpperTorso"] @ P).translation + Vector((0, 0, -0.2))
        found = []
        for i, way in enumerate(ways):
            way = Vector(way).normalized()
            cam.location = target + way * 20
            cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
            path = os.path.join(OUT, "leak.png")
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(path, check_existing=False)
            a = np.empty(SIZE * SIZE * 4, np.float32)
            image.pixels.foreach_get(a)
            a = a.reshape(SIZE, SIZE, 4)
            bpy.data.images.remove(image)
            gap = widest((a[:, :, 0] > 0.5) & (a[:, :, 1] < 0.4)) * SPAN / SIZE
            found.append(gap)
            if gap > LIMIT:
                os.replace(path, os.path.join(OUT, f"leak_{which.replace('@', '_')}_{i}.png"))
        worst = max(worst, *found)
        print(f"[leak] {'PASS' if max(found) <= LIMIT else 'FAIL'} {which:28s} widest {max(found):.3f} studs, "
              f"views over: {[i for i, g in enumerate(found) if g > LIMIT]}", flush=True)
    print(f"[leak] {'PASS' if worst <= LIMIT else 'FAIL'} overall, widest {worst:.3f} (limit {LIMIT})")


main()
