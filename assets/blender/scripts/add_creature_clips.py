"""Adds new clips to a built creature without rebuilding it: opens its .blend, makes any of the
named actions its build script defines that the file doesn't have yet, saves, and renders one
preview frame of each into assets/blender/previews/. The mesh, rig and textures stay as they are,
so nothing needs uploading again; re-export the clips with export_creature_animations.py.

    blender -b assets/blender/Creature_Brute.blend --python assets/blender/scripts/add_creature_clips.py \
        -- . build_brute Creature_Brute Dazed
"""

import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
ROOT = os.path.abspath(ARGS[0])
MODULE, NAME, CLIPS = ARGS[1], ARGS[2], ARGS[3:]
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))

import creature_lib as lib  # noqa: E402

build = importlib.import_module(MODULE)
rig = bpy.data.objects[f"{NAME}_Rig"]
made = []
for name, length, fn in build.actions(rig):
    if name in CLIPS and name not in bpy.data.actions:
        lib.make_action(rig, name, length, fn)
        made.append(name)

# a still of each new clip, from the shot list when the build script gives one
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 900, 600
shots = {shot[2]: shot for shot in build.SPEC.get("shots", [])}
cam = scene.camera or bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
if cam.name not in scene.collection.objects and scene.camera is None:
    scene.collection.objects.link(cam)
scene.camera = cam
out_dir = os.path.join(ROOT, "assets", "blender", "previews")
os.makedirs(out_dir, exist_ok=True)
for name in made:
    rig.animation_data.action = bpy.data.actions[name]
    _, eye, target, _, frame = shots.get(name, (name, (9.0, -9.0, 5.0), (0, 0, 2.0), name, 0))
    scene.frame_set(frame)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(out_dir, f"{NAME}_{name}.png")
    bpy.ops.render.render(write_still=True)

rig.animation_data.action = bpy.data.actions["Idle"]
bpy.ops.wm.save_mainfile()
print("CLIPS_ADDED", made)
