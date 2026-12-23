"""Look step for slice piece 2's interaction clips: Workbench, orthographic, the player's blocky R15 body
at its game sizes, with the thing it handles drawn as plain boxes so the hands can be judged against it
(a front door or a steel garage leaf turned on its hinge by the right hand from the Unlatch or the Give
to the Release, a body lying on the floor). Each clip plays twice at 30 fps, side and three-quarter views side by side.

Writes docs/previews/piece2/<clip>.mp4 and <clip>_sheet.png (every 6th frame, both views).

blender -b --factory-startup --python piece2_preview.py -- [Body_HouseDoorPush ...]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import piece2_clips as P  # noqa: E402  (loads anim_lib the way the export does)
import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "previews", "piece2")
FPS = 30
PX = 480
ORTHO = 8.5
FLIP = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Roblox <-> Blender
SKIN, CLOTH, PANTS, BOOT = (0.78, 0.62, 0.48, 1), (0.25, 0.29, 0.33, 1), (0.3, 0.27, 0.22, 1), (0.12, 0.1, 0.09, 1)
WOOD, STEEL, CORPSE = (0.36, 0.25, 0.16, 1), (0.45, 0.42, 0.3, 1), (0.22, 0.24, 0.2, 1)
FLOOR = P.SOLE


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


HINGES = {  # (hinge in the root's space, the leaf's width, which way its free end runs from the hinge)
    "Body_HouseDoorPush": (Vector((-2.4, FLOOR, -2.05)), 3.2, 1),
    "Body_HouseDoorPull": (Vector((-2.4, FLOOR, -2.05)), 3.2, 1),
    "Body_GaragePush": (Vector((4.2, FLOOR, -2.05)), 4.2, -1),
    "Body_GaragePull": (Vector((4.2, FLOOR, -2.05)), 4.2, -1),
}


def _bearing(hinge, point):
    return math.atan2(-(point.z - hinge.z), point.x - hinge.x)


def leaf_angle(clip, t, hand_at):
    """How far the leaf has turned (radians, about +Y) t seconds in: where the right hand has taken it
    from the moment it gives (Unlatch or Give) to the Release, then coasting 30 degrees further. The
    leaf goes only where the hand puts it, so a hand that leaves its edge shows."""
    hinge = HINGES[clip.name][0]
    marks = dict(clip.markers)
    give, release = marks.get("Unlatch", marks.get("Give")), marks["Release"]
    start = _bearing(hinge, hand_at(give))
    if t <= give:
        return 0.0
    turned = (_bearing(hinge, hand_at(min(t, release))) - start + math.pi) % (2 * math.pi) - math.pi
    if t > release:
        turned += math.copysign(math.radians(30), turned) * ease((t - release) / 0.5)
    return turned


def leaf(clip, t, hand_at):
    """The handled thing's boxes at time t (Roblox space, root at the origin): name, size, frame, colour."""
    name = clip.name
    if name in HINGES:
        hinge, width, run = HINGES[name]
        turn = A.cf(*hinge) @ Matrix.Rotation(leaf_angle(clip, t, hand_at), 4, "Y")
        if name.startswith("Body_HouseDoor"):
            # 3.2 wide, 7 tall; the lever 3.0 along, 2.83 up, on the body's side
            return [("Leaf", (width, 7.0, 0.15), turn @ A.cf(run * width / 2, 3.5, 0), WOOD),
                    ("Lever", (0.4, 0.06, 0.06), turn @ A.cf(run * 3.0, 2.83, 0.2), STEEL)]
        # one leaf of a steel double door, 7.5 tall, the other shut beside it
        return [("Leaf", (width, 7.5, 0.12), turn @ A.cf(run * width / 2, 3.75, 0), STEEL),
                ("Other", (width, 7.5, 0.12), A.cf(hinge.x + width / 2, FLOOR + 3.75, hinge.z), STEEL)]
    if name == "Body_LootBody":
        # a body on its back across the view, chest 1.5 ahead, 0.7 over the floor at its highest
        return [("Torso", (2.0, 0.7, 1.1), A.cf(0.3, FLOOR + 0.35, -1.55), CORPSE),
                ("Head", (1.0, 0.6, 0.8), A.cf(-1.25, FLOOR + 0.3, -1.6), CORPSE),
                ("Legs", (2.2, 0.5, 0.9), A.cf(2.4, FLOOR + 0.25, -1.4), CORPSE)]
    return []


def bv(v):
    return FLIP.to_3x3() @ Vector(v)


def material(color):
    mat = bpy.data.materials.new("M")
    mat.diffuse_color = color
    return mat


def box(name, size, color):
    sx, sy, sz = size
    verts = [tuple(bv((x, y, z))) for x in (-sx / 2, sx / 2) for y in (-sy / 2, sy / 2) for z in (-sz / 2, sz / 2)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material(color))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def place(obj, frame):
    obj.matrix_world = FLIP @ frame @ FLIP


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_shadows = False
    shading.show_cavity = True
    scene.render.resolution_x = scene.render.resolution_y = PX
    world = bpy.data.worlds.new("W")
    world.color = (0.32, 0.34, 0.37)
    scene.world = world
    scene.view_settings.view_transform = "Standard"
    return scene


def camera(name, eye, look):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = ORTHO
    cam = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(cam)
    e, lk = bv(eye), bv(look)
    cam.location = e
    cam.rotation_euler = (lk - e).to_track_quat("-Z", "Y").to_euler()
    return cam


def shot(cam, path):
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(PX, PX, 4)
    bpy.data.images.remove(img)
    os.remove(path)
    return px[::-1]


def save(px, path):
    h, w = px.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels[:] = px[::-1].ravel()
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("WROTE", path)


def render(clip):
    reset()
    colors = {"UpperTorso": CLOTH, "LowerTorso": PANTS, "Head": SKIN}
    for side in ("Left", "Right"):
        colors.update({side + "UpperArm": CLOTH, side + "LowerArm": CLOTH, side + "Hand": SKIN,
                       side + "UpperLeg": PANTS, side + "LowerLeg": PANTS, side + "Foot": BOOT})
    body = {name: box(name, A.SIZES[name], col) for name, col in colors.items()}
    floor = box("Floor", (16, 0.02, 16), (0.42, 0.43, 0.45, 1))
    place(floor, A.cf(0, FLOOR - 0.01, -1))
    props = {}
    mid = FLOOR + 3.2
    cams = [camera("Side", (20, mid, -0.8), (0, mid, -0.8)),
            camera("Three", (14, mid + 6, 13), (0, mid - 0.4, -0.8))]
    def hand_at(t):
        hand = body_lib.body_frames(clip.sample(t)[0])["RightHand"]
        return hand @ Vector((0, -A.SIZES["RightHand"][1] / 2, 0))

    frame_dir = os.path.join(OUT, "_frames")
    os.makedirs(frame_dir, exist_ok=True)
    n = int(round(clip.duration * FPS))
    still = int(0.3 * FPS)
    order = list(range(n + 1)) + [n] * still
    order = order + order
    cells, paths, cache = [], [], {}
    for idx, k in enumerate(order):
        if k not in cache:
            t = min(clip.duration, k / FPS)
            frames = body_lib.body_frames(clip.sample(t)[0])
            for name, obj in body.items():
                place(obj, frames[name])
            for name, size, frame, color in leaf(clip, t, hand_at):
                if name not in props:
                    props[name] = box(name, size, color)
                place(props[name], frame)
            cache[k] = np.concatenate([shot(c, os.path.join(frame_dir, "_c.png")) for c in cams], axis=1)
            if k % 6 == 0:
                cells.append(cache[k][::2, ::2])
        path = os.path.join(frame_dir, f"{idx:04d}.png")
        save(cache[k], path)
        paths.append(path)
    rows = [np.concatenate(cells[i:i + 4] + [np.zeros_like(cells[0])] * (4 - len(cells[i:i + 4])), axis=1)
            for i in range(0, len(cells), 4)]
    save(np.concatenate(rows, axis=0), os.path.join(OUT, f"{clip.name}_sheet.png"))
    scene = bpy.context.scene
    scene.sequence_editor_create()
    strip = scene.sequence_editor.strips.new_image("frames", paths[0], 1, 1)
    for p in paths[1:]:
        strip.elements.append(os.path.basename(p))
    scene.frame_start, scene.frame_end = 1, len(paths)
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = 2 * PX, PX
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.use_sequencer = True
    scene.render.filepath = os.path.join(OUT, f"{clip.name}.mp4")
    bpy.ops.render.render(animation=True)
    for p in paths:
        os.remove(p)
    os.rmdir(frame_dir)
    print("WROTE", scene.render.filepath)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    wanted = args or ["Body_HouseDoorPush", "Body_HouseDoorPull", "Body_GaragePush", "Body_GaragePull",
                      "Body_LootBody", "Body_Pickup", "Body_OpenPack"]
    os.makedirs(OUT, exist_ok=True)
    for make in P.CLIPS:
        clip = make()
        if clip.name in wanted:
            render(clip)


main()
