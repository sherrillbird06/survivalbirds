"""Look step for the gait loops (reference pack, "Fluid animation" E1-E5): Workbench, orthographic side
and front cameras at 480 px, the player's blocky R15 body at its game sizes on a striped floor.

For each loop (Walk, Run, CrouchWalk) it writes to docs/previews/gait/:
  <kind>_sheet.png   every 2nd frame of one cycle, side above front
  <kind>_onion.png   the cycle overlaid in place (ghosts) with trails for the head, both hands, both
                     feet and the pelvis, side and front
  <kind>_plot.png    every exported channel over 2 cycles, contact frames shaded (right foot red,
                     left foot blue)
  <kind>.mp4         3 loops at 60 fps, the body moving over the floor at its speed, side and front

blender -b --factory-startup --python gait_preview.py -- [Walk Run CrouchWalk]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import gait_clips as G  # noqa: E402  (sets AG_BODY=player before anim_lib loads)
import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "previews", "gait")
P = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Roblox <-> Blender (its own inverse)
PX = 480
ORTHO = 7.5  # studs across the frame
SKIN, CLOTH, PANTS, BOOT = (0.78, 0.62, 0.48, 1), (0.25, 0.29, 0.33, 1), (0.3, 0.27, 0.22, 1), (0.12, 0.1, 0.09, 1)
TRAILS = {"Head": (0.95, 0.85, 0.2, 1), "RightHand": (0.95, 0.35, 0.25, 1), "LeftHand": (0.3, 0.55, 0.95, 1),
          "RightFoot": (0.9, 0.2, 0.15, 1), "LeftFoot": (0.2, 0.4, 0.9, 1), "LowerTorso": (0.3, 0.85, 0.4, 1)}


def to_blender(m):
    return P @ m @ P


def bv(v):
    return P.to_3x3() @ Vector(v)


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


def make_body():
    colors = {"UpperTorso": CLOTH, "LowerTorso": PANTS, "Head": SKIN}
    for side in ("Left", "Right"):
        colors.update({side + "UpperArm": CLOTH, side + "LowerArm": CLOTH, side + "Hand": SKIN,
                       side + "UpperLeg": PANTS, side + "LowerLeg": PANTS, side + "Foot": BOOT})
    return {name: box(name, A.SIZES[name], col) for name, col in colors.items()}


def make_floor(length):
    """1-stud stripes along the travel, so a planted foot that slides shows against them."""
    objs = []
    for k in range(int(length) + 8):
        tone = 0.40 if k % 2 else 0.47
        tile = box(f"F{k}", (6, 0.02, 1), (tone, tone + 0.01, tone + 0.02, 1))
        tile.matrix_world = to_blender(A.cf(0, G.GROUND - 0.01, 4 - k - 0.5))
        objs.append(tile)
    return objs


def camera(name):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = ORTHO
    cam = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(cam)
    return cam


def aim(cam, eye, look):
    e, lk = bv(eye), bv(look)
    cam.location = e
    cam.rotation_euler = (lk - e).to_track_quat("-Z", "Y").to_euler()


def views(cams, at_z):
    """Side (from the body's right, +X) and front (from ahead, -Z), centred on the HumanoidRootPart's
    travel and the body's height."""
    mid_y = G.GROUND + 2.6
    aim(cams[0], (20, mid_y, at_z), (0, mid_y, at_z))
    aim(cams[1], (0, mid_y, at_z - 20), (0, mid_y, at_z))


def shot(cam, transparent=False):
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.film_transparent = transparent
    tmp = os.path.join(OUT, "_cell.png")
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp, check_existing=False)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(PX, PX, 4)
    bpy.data.images.remove(img)
    os.remove(tmp)
    return px[::-1]  # top row first


def save(px, path):
    h, w = px.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels[:] = px[::-1].ravel()
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("WROTE", path)


def pose(body, frames, offset):
    for name, obj in body.items():
        obj.matrix_world = to_blender(offset @ frames[name])


def set_visible(objs, on):
    for o in objs:
        o.hide_render = not on


def contact_sheet(g, body, cams):
    views(cams, 0.0)
    rows = [[], []]
    for i in range(0, g.n, 2):
        pose(body, body_lib.body_frames(g.poses[i]), Matrix.Identity(4))
        for r, cam in enumerate(cams):
            rows[r].append(shot(cam)[::2, ::2])
    sheet = np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)
    save(sheet, os.path.join(OUT, f"{g.kind}_sheet.png"))


def trail_curve(name, points, color):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = 0.025
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, v in zip(spline.points, points):
        p.co = (*bv(v), 1)
    spline.use_cyclic_u = True
    data.materials.append(material(color))
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def onion(g, body, cams, floor):
    """The cycle in place: faded ghosts every 3rd frame, trails of 4 samples a frame, the first
    frame solid on top."""
    views(cams, 0.0)
    set_visible(floor, False)
    steps = 4 * g.n
    paths = {name: [] for name in TRAILS}
    for k in range(steps):
        frames = body_lib.body_frames(dict(g.sample(g.cycle * k / steps)))
        for name in TRAILS:
            paths[name].append(frames[name].translation.copy())
    curves = [trail_curve("T" + name, pts, TRAILS[name]) for name, pts in paths.items()]
    out = []
    for cam in cams:
        background = np.empty((PX, PX, 4), np.float32)
        background[:] = (*bpy.context.scene.world.color, 1)
        acc = background.copy()
        set_visible(curves, False)
        set_visible(body.values(), True)
        for i in range(0, g.n, 3):
            pose(body, body_lib.body_frames(g.poses[i]), Matrix.Identity(4))
            layer = shot(cam, transparent=True)
            a = layer[..., 3:4] * 0.22
            acc = acc * (1 - a) + layer * a
        set_visible(body.values(), False)
        set_visible(curves, True)
        layer = shot(cam, transparent=True)
        a = layer[..., 3:4]
        acc = acc * (1 - a) + layer * a
        out.append(acc)
    set_visible(curves, False)
    set_visible(body.values(), True)
    set_visible(floor, True)
    for c in curves:
        bpy.data.objects.remove(c)
    acc = np.concatenate(out, axis=1)
    acc[..., 3] = 1
    save(acc, os.path.join(OUT, f"{g.kind}_onion.png"))


def channels(g):
    """Every exported channel, unwrapped degrees (positions in studs x 100), per frame."""
    out = {}
    for j in G.JOINTS + G.LEGS:
        if j in out or j not in g.poses[0]:
            continue
        prev = g.poses[-1][j].to_3x3().to_euler("XYZ", Euler((0, 0, 0)))
        rows = []
        for p in g.poses:
            prev = p[j].to_3x3().to_euler("XYZ", prev)
            x, y, z = (math.degrees(a) for a in prev)
            if abs(y) > 90:  # the same rotation's other XYZ solution, the one a joint is keyed in
                x, y, z = x + 180, 180 - y, z + 180
            rows.append([(v + 180) % 360 - 180 for v in (x, y, z)])
        rows = np.degrees(np.unwrap(np.radians(np.array(rows)), axis=0))
        out[j] = rows
    out["Root pos"] = np.array([list(p["Root"].translation * 100) for p in g.poses])
    return out


def plot(g):
    """A panel per joint (X red, Y green, Z blue) over 2 cycles, contact frames shaded, drawn as 2D
    pixels with numpy (no plotting library in Blender)."""
    data = channels(g)
    names = list(data)
    cols = 4
    pw, ph = 360, 150
    rows = (len(names) + cols - 1) // cols
    img = np.ones((rows * ph, cols * pw, 4), np.float32)
    img[..., :3] = 0.97
    n2 = 2 * g.n
    for idx, name in enumerate(names):
        r, c = divmod(idx, cols)
        y0, x0 = r * ph, c * pw
        panel = img[y0:y0 + ph, x0:x0 + pw]
        panel[:, :, :3] = 0.99
        for k in range(n2):  # contact shading
            phi = (k % g.n) / g.n
            x = int(6 + k * (pw - 12) / (n2 - 1))
            if g.planted("Right", phi):
                panel[ph - 14:ph - 8, x:x + 6, :3] = (0.95, 0.6, 0.55)
            if g.planted("Left", phi):
                panel[ph - 8:ph - 2, x:x + 6, :3] = (0.55, 0.65, 0.95)
        panel[0, :, :3] = panel[-1, :, :3] = panel[:, 0, :3] = panel[:, -1, :3] = 0.6
        series = np.concatenate([data[name], data[name]], axis=0)
        lo, hi = series.min(), series.max()
        span = max(hi - lo, 1.0)
        for axis, color in enumerate(((0.85, 0.15, 0.1), (0.1, 0.6, 0.15), (0.15, 0.25, 0.85))):
            ys = series[:, axis]
            # dense polyline: 6 sub-samples per segment, linear, 2 px thick
            for k in range(n2 - 1):
                for s in np.linspace(0, 1, 8):
                    v = ys[k] * (1 - s) + ys[k + 1] * s
                    x = int(6 + (k + s) * (pw - 12) / (n2 - 1))
                    y = int(8 + (hi - v) / span * (ph - 30))
                    panel[y:y + 2, x:x + 2, :3] = color
        label(panel, f"{name} {span:.0f}")
    save(img, os.path.join(OUT, f"{g.kind}_plot.png"))


FONT = {}


def label(panel, text):
    """A tiny 3x5 pixel font for the panel titles (letters, digits, space)."""
    glyphs = {
        "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
        "E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "H": "101101111101101",
        "I": "111010010010111", "K": "101101110101101", "L": "100100100100111", "M": "101111111101101",
        "N": "110101101101101", "O": "010101101101010", "P": "110101110100100", "R": "110101110101101",
        "S": "011100010001110", "T": "111010010010010", "U": "101101101101111", "W": "101101111111101",
        "0": "111101101101111", "1": "010110010010111", "2": "110001010100111", "3": "110001010001110",
        "4": "101101111001001", "5": "111100110001110", "6": "011100111101111", "7": "111001010010010",
        "8": "111101111101111", "9": "111101111001110", " ": "000000000000000",
    }
    x = 6
    for ch in text.upper():
        bits = glyphs.get(ch, glyphs[" "])
        for i, b in enumerate(bits):
            if b == "1":
                r, c = divmod(i, 3)
                panel[4 + r * 2:6 + r * 2, x + c * 2:x + c * 2 + 2, :3] = 0.1
        x += 8


def movie(g, body, cams):
    """3 loops at 60 fps, the body travelling over the striped floor, side and front side by side,
    written as frames then cut to an MP4 with Blender's sequencer."""
    frame_dir = os.path.join(OUT, "_frames")
    os.makedirs(frame_dir, exist_ok=True)
    total = 3 * g.n
    paths = []
    for k in range(total + 1):
        z = -g.speed * k / G.FPS
        offset = A.cf(0, 0, z)
        pose(body, body_lib.body_frames(g.poses[k % g.n]), offset)
        views(cams, z)
        px = np.concatenate([shot(cam) for cam in cams], axis=1)
        path = os.path.join(frame_dir, f"{k:04d}.png")
        save(px, path)
        paths.append(path)
    scene = bpy.context.scene
    scene.sequence_editor_create()
    strip = scene.sequence_editor.strips.new_image("frames", paths[0], 1, 1)
    for p in paths[1:]:
        strip.elements.append(os.path.basename(p))
    scene.frame_start, scene.frame_end = 1, len(paths)
    scene.render.fps = G.FPS
    scene.render.resolution_x, scene.render.resolution_y = 2 * PX, PX
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.use_sequencer = True
    scene.render.filepath = os.path.join(OUT, f"{g.kind}.mp4")
    bpy.ops.render.render(animation=True)
    for p in paths:
        os.remove(p)
    os.rmdir(frame_dir)
    print("WROTE", scene.render.filepath)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    kinds = [a for a in args if a in G.SPEC] or list(G.SPEC)
    os.makedirs(OUT, exist_ok=True)
    for kind in kinds:
        g = G.gait(kind)
        reset()
        body = make_body()
        floor = make_floor(3 * g.speed * g.cycle)
        cams = [camera("Side"), camera("Front")]
        contact_sheet(g, body, cams)
        onion(g, body, cams, floor)
        plot(g)
        movie(g, body, cams)


main()
