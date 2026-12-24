"""Lit renders of welded clothing on the player's R15 body, in the game's own poses.

    blender -b --factory-startup -P assets/clothing/wear_preview.py -- <repo> <work dir> <out.png> <pose> <view,view> [w h]

Poses: rest, or one of the game's existing clips and stances (Aim is the R-4's captured aim; the rest
come from gait_clips and combat_clips). Pieces are whatever <work dir>/<BodyPart>.blend files exist.
"""

import math
import os
import sys

os.environ["AG_BODY"] = "player"
ARGS = sys.argv[sys.argv.index("--") + 1:]
ROOT, WORK, OUT, POSE, VIEW = ARGS[:5]
W, H = (int(ARGS[5]), int(ARGS[6])) if len(ARGS) > 6 else (760, 900)
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import anim_lib as A  # noqa: E402
import body_lib  # noqa: E402

P = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # Blender <-> Roblox, its own inverse
TINT = tuple(float(v) for v in os.environ.get("TINT", "0.265,0.215,0.135").split(","))  # linear
JOINTS = list(A.JOINTS)


def pose(which=POSE):
    rest = {j: Matrix.Identity(4) for j in JOINTS}
    if which == "rest":
        return rest
    if which in ("Aim", "Hold"):
        import clip_holds

        t = dict(rest)
        t.update({j: A.from_components(c) for j, c in clip_holds.CAPTURED["R4Carbine"][which == "Aim"].items()})
        return t
    name, phase = which.split("@")
    phase = float(phase)
    if name in ("Run", "CrouchWalk", "Walk"):
        import gait_clips

        g = gait_clips.gait(name)
        t = g.sample(phase * g.cycle)
    else:
        import combat_clips

        clip = next(c for c in ((m() if callable(m) else m) for m in combat_clips.CLIPS) if c.name == name)
        t = clip.sample(phase * clip.duration)
        t = t[0] if isinstance(t, tuple) else t
    return {**rest, **t}


def material(name, color, rough=0.8, maps=None):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if maps:
        def image(kind, space):
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(f"{maps}_{kind}.png")
            n.image.colorspace_settings.name = space
            n.image.alpha_mode = "CHANNEL_PACKED"
            return n

        c = image("color", "sRGB")
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        nt.links.new(c.outputs["Alpha"], mul.inputs[0])
        nt.links.new(c.outputs["Color"], mul.inputs[6])
        mul.inputs[7].default_value = (*TINT, 1)
        nt.links.new(mul.outputs[2], b.inputs["Base Color"])
        nt.links.new(image("rough", "Non-Color").outputs["Color"], b.inputs["Roughness"])
        nt.links.new(image("metal", "Non-Color").outputs["Color"], b.inputs["Metallic"])
        m = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(image("normal", "Non-Color").outputs["Color"], m.inputs["Color"])
        nt.links.new(m.outputs["Normal"], b.inputs["Normal"])
    return mat


def body_box(name, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.view_layer.objects.active
    o.name = "Body_" + name
    o.data.transform(Matrix.Diagonal((size[0], size[2], size[1], 1)))
    m = o.modifiers.new("b", "BEVEL")
    m.width = 0.16 if name == "Head" else 0.015
    m.segments = 5 if name == "Head" else 2
    o.data.materials.append(mat)
    if name == "Head":
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    skin = material("Skin", (0.42, 0.26, 0.18), 0.6)
    trousers = material("Trousers", (0.035, 0.036, 0.040), 0.85)
    frames = body_lib.body_frames(pose())
    low, done = 1e9, []
    for part, size in A.SIZES.items():
        frame = P @ frames[part] @ P
        clothed = os.path.exists(os.path.join(WORK, part + ".blend"))
        legs = "Leg" in part or "Foot" in part or part == "LowerTorso"
        inset = 0.002 * (1 + len(done))  # overlapping boxes share faces: keep them from flickering
        done.append(part)
        o = body_box(part, [v - inset for v in size], trousers if legs else skin)
        o.matrix_world = frame
        low = min(low, *((frame @ Vector(c)).z for c in o.bound_box))
        if clothed:
            with bpy.data.libraries.load(os.path.join(WORK, part + ".blend")) as (src, dst):
                dst.objects = [n for n in src.objects if n == part]
            c = dst.objects[0]
            scene.collection.objects.link(c)
            c.matrix_world = frame
            c.data.materials.clear()
            c.data.materials.append(material(part, (1, 1, 1), 1, os.path.join(WORK, part)))
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, low))
    bpy.context.object.data.materials.append(material("Floor", (0.16, 0.15, 0.135), 0.95))

    world = bpy.data.worlds.new("W")
    scene.world = world
    nt = world.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(ROOT, "assets/blender/textures/source/hdri/kloofendal_overcast_puresky_1k.hdr"))
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    nt.links.new(env.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.55
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 2.6, 0.05, (1, 0.90, 0.76)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-38))
    scene.collection.objects.link(sun)

    views = {  # target, direction to the camera, distance, lens
        "front": ((0, 0, -0.45), (0.0, -1, 0.10), 9.5, 60), "back": ((0, 0, -0.45), (0.15, 1, 0.12), 9.5, 60),
        "three": ((-0.3, 0, -0.15), (-0.62, -1, 0.25), 8.0, 60), "side": ((-0.6, 0, -0.2), (-1, -0.12, 0.12), 8.5, 60),
        "rear": ((-0.3, 0, -0.15), (-0.75, 1, 0.25), 8.0, 60), "chest": ((0, -0.3, 0.35), (0.12, -1, 0.05), 4.2, 60),
        "sleeve": ((-1.5, 0, -0.35), (-1, -0.55, 0.12), 4.6, 60), "elbow": ((-1.5, 0.2, -0.35), (-0.55, 1, 0.1), 4.4, 60),
        "ten": ((0, 0, -0.4), (-0.35, -1, 0.12), 13, 60), "far": ((0, 0, -0.4), (-0.35, -1, 0.12), 24, 60),
    }
    # the views are aimed from the chest; follow the body when a pose drops it
    lift = (P @ frames["UpperTorso"] @ P).translation
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = W, H
    for view in VIEW.split(","):
        target, way, distance, lens = views[view]
        target = Vector(target) + lift
        cam.data.lens = lens
        cam.location = target + Vector(way).normalized() * distance
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = OUT.replace(".png", f"_{view}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
