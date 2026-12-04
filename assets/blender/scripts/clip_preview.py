"""Contact sheets for the weapon clips: the R15 rig (boxes at the game rig's sizes) and the real weapon
meshes, posed by the clip at evenly spaced moments, from the front right and the front left.
Writes assets/blender/previews/clips/<clip>.png."""

import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import anim_lib as A
from clip_holds import CAPTURED

P = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Blender <-> Roblox (its own inverse)

WEAPONS = {
    "R4Carbine": ("Weapons_AK.blend", {"Magazine": "AK_Magazine", "Bolt": "AK_Bolt"}, ["AK_Body", "AK_Sling"]),
    "P9Sidearm": ("Weapons_P9.blend", {"Slide": "P9_Slide", "Magazine": "P9_Magazine", "Hammer": "P9_Hammer"},
                  ["P9_Body"]),
    "Knife": ("Weapons_Knife.blend", {}, ["Knife_Body"]),
    "ScrapMachete": ("Weapons_ScrapMachete.blend", {}, ["ScrapMachete_Body"]),
    "PipeClub": ("Weapons_PipeClub.blend", {}, ["PipeClub_Body"]),
}
# shrunk to fit in Studio (tools/build_weapon_setup.py FIT)
FIT = {"ScrapMachete": 0.7, "PipeClub": 0.7}
VIEWS = [((4.6, 1.4, -5.2), (0.2, -0.45, -1.1)), ((-5.6, 0.9, -1.6), (0.0, -0.45, -1.0))]
# full-body clips: the HumanoidRootPart at the origin, the whole figure and a floor in frame
BODY_VIEWS = [((-3.2, 6.2, 7.6), (0.0, -1.0, -1.4)), ((6.6, 0.9, -7.4), (0.1, -0.8, -1.2))]  # behind, as the
# reference's camera sits, and from the front right
CELL = (520, 470)
SHOTS = 8


def to_blender(m):
    return P @ m @ P


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "TEXTURE"
    shading.show_shadows = True
    shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = CELL
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("W")
    world.color = (0.32, 0.34, 0.37)
    scene.world = world
    return scene


def box(name, size, color):
    sx, sy, sz = size
    verts = []
    for x in (-sx / 2, sx / 2):
        for y in (-sy / 2, sy / 2):
            for z in (-sz / 2, sz / 2):
                verts.append(tuple(P.to_3x3() @ Vector((x, y, z))))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def load_weapon(root, weapon_id):
    if weapon_id not in WEAPONS:  # the unarmed clips (the watch, the mask)
        return {}, [], {}
    blend, parts, fixed = WEAPONS[weapon_id]
    path = os.path.join(root, "assets", "blender", blend)
    names = list(parts.values()) + fixed
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    objs = {}
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        o.matrix_parent_inverse = Matrix.Identity(4)
        objs[o.name] = o
    return parts, fixed, objs


def body_sheet(root, clip):
    """A full-body clip (body_lib.BodyClip): every part posed from its joints each moment."""
    import body_lib
    parts_map, fixed, objs = load_weapon(root, clip.weapon_id)
    skin, cloth, pants, boot = (0.78, 0.62, 0.48, 1), (0.25, 0.29, 0.33, 1), (0.3, 0.27, 0.22, 1), (0.12, 0.1, 0.09, 1)
    colors = {"UpperTorso": cloth, "LowerTorso": pants, "Head": skin}
    for side in ("Left", "Right"):
        colors.update({side + "UpperArm": cloth, side + "LowerArm": cloth, side + "Hand": skin,
                       side + "UpperLeg": pants, side + "LowerLeg": pants, side + "Foot": boot})
    body = {name: box(name, A.SIZES[name], col) for name, col in colors.items()}
    rest = body_lib.body_frames(clip.stance.t)
    floor_y = min(rest[s + "Foot"].translation.y for s in ("Left", "Right")) - A.SIZES["LeftFoot"][1] / 2
    floor = box("Floor", (12, 0.02, 12), (0.42, 0.43, 0.45, 1))
    floor.matrix_world = to_blender(A.cf(0, floor_y - 0.01, -1))
    return body, parts_map, fixed, objs


def sheet(root, clip):
    reset()
    if getattr(clip, "body", False):
        return render(root, clip, *body_sheet(root, clip), BODY_VIEWS)
    parts_map, fixed, objs = load_weapon(root, clip.weapon_id)
    cap = CAPTURED[clip.weapon_id][clip.aiming]
    t_root = A.rot(A.from_components(cap["Root"]))
    t_waist = A.rot(A.from_components(cap["Waist"]))
    ut_world = t_root @ t_waist  # root at the origin, facing -Z
    skin, cloth, pants = (0.78, 0.62, 0.48, 1), (0.25, 0.29, 0.33, 1), (0.3, 0.27, 0.22, 1)
    body = {
        "UpperTorso": box("UpperTorso", A.SIZES["UpperTorso"], cloth),
        "LowerTorso": box("LowerTorso", A.SIZES["LowerTorso"], pants),
        "Head": box("Head", A.SIZES["Head"], skin),
        "LegL": box("LegL", (1, 2.3, 1), pants),
        "LegR": box("LegR", (1, 2.3, 1), pants),
    }
    for side in ("Left", "Right"):
        for seg, col in (("UpperArm", cloth), ("LowerArm", cloth), ("Hand", skin)):
            body[side + seg] = box(side + seg, A.SIZES[side + seg], col)
    # the fixed body around the arms
    lt = ut_world @ A.c1("Waist") @ t_waist.inverted() @ A.c0("Waist").inverted()
    head = ut_world @ A.c0("Neck") @ t_waist.inverted() @ A.c1("Neck").inverted()
    body["UpperTorso"].matrix_world = to_blender(ut_world)
    body["LowerTorso"].matrix_world = to_blender(lt)
    body["Head"].matrix_world = to_blender(head)
    body["LegL"].matrix_world = to_blender(lt @ A.cf(-0.5, -1.35, 0))
    body["LegR"].matrix_world = to_blender(lt @ A.cf(0.5, -1.35, 0))
    return render(root, clip, body, parts_map, fixed, objs, VIEWS, ut_world)


def render(root, clip, body, parts_map, fixed, objs, views, ut_world=None, times=None, out_name=None, cell=None):
    cams = []
    for i, (eye, look) in enumerate(views):
        cam_data = bpy.data.cameras.new(f"C{i}")
        cam_data.lens = 34
        cam = bpy.data.objects.new(f"C{i}", cam_data)
        bpy.context.scene.collection.objects.link(cam)
        e, l = P.to_3x3() @ Vector(eye), P.to_3x3() @ Vector(look)
        cam.location = e
        cam.rotation_euler = (l - e).to_track_quat("-Z", "Y").to_euler()
        cams.append(cam)

    out_dir = os.path.join(root, "assets", "blender", "previews", "clips")
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(out_dir, "_cell.png")
    shots = 10 if ut_world is None else SHOTS
    times = times or [clip.duration * k / (shots - 1) for k in range(shots)]
    size = cell or CELL
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = size
    rows = []
    for cam in cams:
        row = []
        for t in times:
            poses, weapon, part_frames = clip.sample(t)
            if ut_world is None:  # a full-body clip: every part from its joints
                import body_lib
                frames = body_lib.body_frames(poses)
                for name, obj in body.items():
                    obj.matrix_world = to_blender(frames[name])
                ut = frames["UpperTorso"]
            else:
                ut = ut_world
                for side in ("Left", "Right"):
                    for name, m in A.arm_fk(side, poses).items():
                        body[name].matrix_world = to_blender(ut_world @ m)
            for name in fixed:
                fit = Matrix.Scale(FIT.get(clip.weapon_id, 1.0), 4)
                objs[name].matrix_world = to_blender(ut @ weapon) @ fit
            for part, obj_name in parts_map.items():
                from build_weapon_clips import PARTS
                frame = part_frames[part]
                objs[obj_name].matrix_world = to_blender(ut @ frame @ PARTS[clip.weapon_id][part].inverted())
            bpy.context.scene.camera = cam
            bpy.context.scene.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(tmp, check_existing=False)
            px = np.array(img.pixels[:], dtype=np.float32).reshape(size[1], size[0], 4)
            bpy.data.images.remove(img)
            row.append(px)
        rows.append(np.concatenate(row, axis=1))
    grid = np.concatenate(rows[::-1], axis=0)  # images are stored bottom-up: first view on top
    h, w = grid.shape[:2]
    out = bpy.data.images.new(clip.name, w, h, alpha=True)
    out.pixels[:] = grid.ravel()
    path = os.path.join(out_dir, f"{out_name or clip.name}.png")
    out.filepath_raw = path
    out.file_format = "PNG"
    out.save()
    os.remove(tmp)
    print("SHEET", path, "times", [round(t, 2) for t in times])
    return path
