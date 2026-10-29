"""Builds the Ashjaw pack hunter (brief section 5.3) end to end.

Mesh (skin-modifier body + teeth, eyes, dorsal plates), armature with automatic
weights, a baked PBR texture set for SurfaceAppearance, animation actions,
LOD1/LOD2 by decimation, FBX exports and preview renders.

Run from the repository root:
    blender -b --factory-startup --python assets/blender/scripts/build_pack_hunter.py -- .

Everything is generated: tweak the tables below and re-run. Units are studs
(1 Blender unit = 1 stud); import into Roblox with File Dimensions = Studs.
Blender axes: -Y is forward, +Z is up.
"""

import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.getcwd())
NAME = "Creature_PackHunter"
BLEND_PATH = os.path.join(ROOT, "assets", "blender", f"{NAME}.blend")
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
TEXTURE_DIR = os.path.join(EXPORT_DIR, "textures")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews")
TEXTURE_SIZE = 1024
FPS = 30

# --- Shape -------------------------------------------------------------------

JOINTS = {
    "pelvis": (0, 1.4, 2.7),
    "mid": (0, 0.0, 2.8),
    "chest": (0, -1.4, 3.05),
    "neckBase": (0, -2.1, 3.35),
    "head": (0, -2.85, 3.55),
    "snoutMid": (0, -3.45, 3.38),
    "snout": (0, -4.05, 3.2),
    "jawMid": (0, -3.4, 3.0),
    "jawTip": (0, -3.85, 2.85),
    "tail1": (0, 2.0, 2.75),
    "tail2": (0, 2.9, 2.45),
    "tail3": (0, 3.7, 1.95),
}
for side, sx in (("L", 1), ("R", -1)):
    JOINTS.update({
        f"hip{side}": (0.55 * sx, 1.45, 2.45),
        f"knee{side}": (0.62 * sx, 0.95, 1.5),
        f"hock{side}": (0.62 * sx, 1.85, 0.95),
        f"hpaw{side}": (0.62 * sx, 1.55, 0.18),
        f"htoe{side}": (0.62 * sx, 1.15, 0.08),
        f"shoulder{side}": (0.62 * sx, -1.45, 2.6),
        f"elbow{side}": (0.68 * sx, -1.15, 1.45),
        f"wrist{side}": (0.68 * sx, -1.5, 0.42),
        f"fpaw{side}": (0.68 * sx, -1.85, 0.1),
    })

# Skin radii (x, y) per joint: deep chest, wasted waist, thin long limbs.
RADII = {
    "pelvis": (0.5, 0.48), "mid": (0.36, 0.44), "chest": (0.58, 0.72), "neckBase": (0.34, 0.42),
    "head": (0.34, 0.4), "snoutMid": (0.24, 0.27), "snout": (0.14, 0.16),
    "jawMid": (0.17, 0.12), "jawTip": (0.1, 0.06),
    "tail1": (0.13, 0.15), "tail2": (0.08, 0.09), "tail3": (0.025, 0.025),
}
for side in "LR":
    RADII.update({
        f"hip{side}": (0.32, 0.34), f"knee{side}": (0.17, 0.19), f"hock{side}": (0.11, 0.11),
        f"hpaw{side}": (0.11, 0.09), f"htoe{side}": (0.1, 0.05),
        f"shoulder{side}": (0.28, 0.3), f"elbow{side}": (0.15, 0.15), f"wrist{side}": (0.1, 0.1),
        f"fpaw{side}": (0.12, 0.06),
    })

EDGES = [
    ("pelvis", "mid"), ("mid", "chest"), ("chest", "neckBase"), ("neckBase", "head"),
    ("head", "snoutMid"), ("snoutMid", "snout"), ("head", "jawMid"), ("jawMid", "jawTip"), ("pelvis", "tail1"), ("tail1", "tail2"), ("tail2", "tail3"),
]
for side in "LR":
    EDGES += [
        ("pelvis", f"hip{side}"), (f"hip{side}", f"knee{side}"), (f"knee{side}", f"hock{side}"),
        (f"hock{side}", f"hpaw{side}"), (f"hpaw{side}", f"htoe{side}"),
        ("chest", f"shoulder{side}"), (f"shoulder{side}", f"elbow{side}"),
        (f"elbow{side}", f"wrist{side}"), (f"wrist{side}", f"fpaw{side}"),
    ]

# Bones: name, head joint, tail joint, parent. "Root" sits on the ground under the pelvis.
BONES = [
    ("Hips", "pelvis", "mid", "Root"),
    ("Spine", "mid", "chest", "Hips"),
    ("Chest", "chest", "neckBase", "Spine"),
    ("Neck", "neckBase", "head", "Chest"),
    ("Head", "head", "snout", "Neck"),
    ("Jaw", "head", "jawTip", "Head"),
    ("Tail1", "tail1", "tail2", "Hips"),
    ("Tail2", "tail2", "tail3", "Tail1"),
]
for side in "LR":
    BONES += [
        (f"Thigh{side}", f"hip{side}", f"knee{side}", "Hips"),
        (f"Shin{side}", f"knee{side}", f"hock{side}", f"Thigh{side}"),
        (f"Meta{side}", f"hock{side}", f"hpaw{side}", f"Shin{side}"),
        (f"HindPaw{side}", f"hpaw{side}", f"htoe{side}", f"Meta{side}"),
        (f"UpperArm{side}", f"shoulder{side}", f"elbow{side}", "Chest"),
        (f"ForeArm{side}", f"elbow{side}", f"wrist{side}", f"UpperArm{side}"),
        (f"FrontPaw{side}", f"wrist{side}", f"fpaw{side}", f"ForeArm{side}"),
    ]

# --- Helpers -------------------------------------------------------------------


def ctx(obj, selected=None):
    return bpy.context.temp_override(
        object=obj, active_object=obj, selected_objects=selected or [obj], selected_editable_objects=selected or [obj]
    )


def activate(obj):
    for other in bpy.context.view_layer.objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_modifiers(obj):
    activate(obj)
    for modifier in list(obj.modifiers):
        with ctx(obj):
            bpy.ops.object.modifier_apply(modifier=modifier.name)


def node(tree, kind, location=(0, 0)):
    created = tree.nodes.new(kind)
    created.location = location
    return created


# --- Materials -------------------------------------------------------------------


def skin_material():
    mat = bpy.data.materials.new("Skin")
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    mottling = node(tree, "ShaderNodeTexNoise", (-900, 200))
    mottling.inputs["Scale"].default_value = 5.0
    mottling.inputs["Detail"].default_value = 6.0
    cells = node(tree, "ShaderNodeTexVoronoi", (-900, -100))
    cells.inputs["Scale"].default_value = 22.0
    blend = node(tree, "ShaderNodeMath", (-650, 100))
    blend.operation = "MULTIPLY_ADD"
    blend.inputs[1].default_value = 0.75
    tree.links.new(mottling.outputs["Fac"], blend.inputs[0])
    tree.links.new(cells.outputs["Distance"], blend.inputs[2])
    ramp = node(tree, "ShaderNodeValToRGB", (-420, 150))
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.07, 0.06, 0.06, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.3, 0.24, 0.23, 1)
    tree.links.new(blend.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    rough = node(tree, "ShaderNodeMapRange", (-420, -120))
    rough.inputs["To Min"].default_value = 0.42
    rough.inputs["To Max"].default_value = 0.7
    tree.links.new(mottling.outputs["Fac"], rough.inputs["Value"])
    tree.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    wrinkles = node(tree, "ShaderNodeTexNoise", (-900, -350))
    wrinkles.inputs["Scale"].default_value = 38.0
    wrinkles.inputs["Detail"].default_value = 8.0
    bump = node(tree, "ShaderNodeBump", (-300, -350))
    bump.inputs["Strength"].default_value = 0.45
    tree.links.new(wrinkles.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def flat_material(name, color, roughness, emission=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = 1.5
    return mat


# --- Mesh -------------------------------------------------------------------------


def build_body(skin):
    names = list(JOINTS)
    mesh = bpy.data.meshes.new(f"{NAME}_Mesh")
    mesh.from_pydata([JOINTS[n] for n in names], [(names.index(a), names.index(b)) for a, b in EDGES], [])
    obj = bpy.data.objects.new(NAME, mesh)
    bpy.context.collection.objects.link(obj)
    activate(obj)
    with ctx(obj):
        bpy.ops.object.modifier_add(type="SKIN")
    for index, name in enumerate(names):
        data = mesh.skin_vertices[0].data[index]
        data.radius = RADII[name]
        data.use_root = name == "pelvis"
    obj.modifiers["Skin"].branch_smoothing = 0.6
    subsurf = obj.modifiers.new("Subsurf", "SUBSURF")
    subsurf.levels = 2
    subsurf.render_levels = 2
    noise = bpy.data.textures.new("SkinLumps", "CLOUDS")
    noise.noise_scale = 0.35
    displace = obj.modifiers.new("Lumps", "DISPLACE")
    displace.texture = noise
    displace.strength = 0.05
    displace.mid_level = 0.5
    apply_modifiers(obj)
    obj.data.materials.append(skin)
    return obj


def add_part(op, material, **kwargs):
    op(**kwargs)
    part = bpy.context.active_object
    part.data.materials.append(material)
    return part


def surface(body, origin, direction):
    """First hit on the body mesh from origin along direction (object space = world here)."""
    hit, location, normal, _ = body.ray_cast(Vector(origin), Vector(direction).normalized())
    return (location, normal) if hit else (None, None)


def bind(part, bone):
    """Marks every vertex of a detail part to follow one bone (applied after auto weights)."""
    group = part.vertex_groups.new(name=f"bind:{bone}")
    group.add(list(range(len(part.data.vertices))), 1.0, "REPLACE")
    return part


def lerp(a, b, t):
    return a + (b - a) * t


def build_details(body, bone_mat, eye_mat):
    parts = []
    # Dorsal plates seated on the back surface, raked backward.
    for i, y in enumerate((1.05, 0.5, -0.05, -0.6, -1.1, -1.6, -2.0)):
        location, _ = surface(body, (0, y, 6), (0, 0, -1))
        if location is None:
            continue
        height = 0.26 + 0.12 * math.sin(i / 6 * math.pi)
        part = add_part(
            bpy.ops.mesh.primitive_cone_add, bone_mat, vertices=6, radius1=0.09, radius2=0.0,
            depth=height, location=(0, y, location.z + height / 2 - 0.06), rotation=(math.radians(-25), 0, 0),
        )
        parts.append(bind(part, "Hips" if y > 0.7 else ("Spine" if y > -0.7 else "Chest")))
    # Teeth: hanging from the muzzle underside and rising from the jaw, following both tapers.
    snout_mid, snout = Vector(JOINTS["snoutMid"]), Vector(JOINTS["snout"])
    jaw_mid, jaw_tip = Vector(JOINTS["jawMid"]), Vector(JOINTS["jawTip"])
    for side in (-1, 1):
        for i in range(6):
            t = 0.1 + 0.8 * i / 5
            center = snout_mid.lerp(snout, t)
            half_width = lerp(RADII["snoutMid"][0], RADII["snout"][0], t) * 0.7
            underside = center.z - lerp(RADII["snoutMid"][1], RADII["snout"][1], t) * 0.85
            depth = 0.13 + 0.05 * (i % 2)
            upper = add_part(
                bpy.ops.mesh.primitive_cone_add, bone_mat, vertices=5, radius1=0.035, radius2=0.0,
                depth=depth, location=(half_width * side, center.y, underside - depth / 2 + 0.03),
                rotation=(math.radians(180), 0, 0),
            )
            parts.append(bind(upper, "Head"))
            jaw = jaw_mid.lerp(jaw_tip, t)
            jaw_top = jaw.z + lerp(RADII["jawMid"][1], RADII["jawTip"][1], t) * 0.85
            lower = add_part(
                bpy.ops.mesh.primitive_cone_add, bone_mat, vertices=5, radius1=0.03, radius2=0.0,
                depth=0.1, location=(lerp(RADII["jawMid"][0], RADII["jawTip"][0], t) * 0.7 * side, jaw.y, jaw_top + 0.03),
            )
            parts.append(bind(lower, "Jaw"))
        # Small, sunken, milky eyes, set into the actual skull surface.
        location, normal = surface(body, (1.5 * side, -3.0, 3.8), (-side, 0, -0.12))
        if location is not None:
            eye = add_part(
                bpy.ops.mesh.primitive_uv_sphere_add, eye_mat, segments=10, ring_count=6, radius=0.06,
                location=location - normal * 0.025,
            )
            parts.append(bind(eye, "Head"))
    return parts


def join(body, parts):
    for part in parts:
        part.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    with ctx(body, [body] + parts):
        bpy.ops.object.join()
    with ctx(body):
        bpy.ops.object.shade_smooth()
    return body


# --- Armature ------------------------------------------------------------------------


def apply_bindings(body):
    """Detail parts are separate islands that heat weighting can't reach: pin each to its bone."""
    binds = {group.index: group.name[len("bind:"):] for group in body.vertex_groups if group.name.startswith("bind:")}
    bones = {group.name: group for group in body.vertex_groups if not group.name.startswith("bind:")}
    for vertex in body.data.vertices:
        target = next((binds[g.group] for g in vertex.groups if g.group in binds), None)
        if target is None:
            continue
        for group in bones.values():
            group.remove([vertex.index])
        if target not in bones:
            bones[target] = body.vertex_groups.new(name=target)
        bones[target].add([vertex.index], 1.0, "REPLACE")
    for group in [g for g in body.vertex_groups if g.name.startswith("bind:")]:
        body.vertex_groups.remove(group)



def build_armature(body):
    data = bpy.data.armatures.new(f"{NAME}_Rig")
    rig = bpy.data.objects.new(f"{NAME}_Rig", data)
    bpy.context.collection.objects.link(rig)
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    root = data.edit_bones.new("Root")
    root.head = (0, 0.6, 0)
    root.tail = (0, -0.4, 0)
    edit = {"Root": root}
    for name, head, tail, parent in BONES:
        bone = data.edit_bones.new(name)
        bone.head = JOINTS[head]
        bone.tail = JOINTS[tail]
        bone.parent = edit[parent]
        bone.use_connect = False
        edit[name] = bone
    bpy.ops.object.mode_set(mode="OBJECT")

    activate(body)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    with ctx(rig, [body, rig]):
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    apply_bindings(body)
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return rig


# --- Texture bake --------------------------------------------------------------------


def bake_textures(body):
    activate(body)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.render.bake.margin = 8

    os.makedirs(TEXTURE_DIR, exist_ok=True)
    images = {}
    for pass_name, colorspace in (("Color", "sRGB"), ("Normal", "Non-Color"), ("Roughness", "Non-Color")):
        image = bpy.data.images.new(f"{NAME}_{pass_name}", TEXTURE_SIZE, TEXTURE_SIZE)
        image.colorspace_settings.name = colorspace
        images[pass_name] = image

    targets = []
    for slot in body.material_slots:
        tree = slot.material.node_tree
        target = node(tree, "ShaderNodeTexImage", (400, 400))
        tree.nodes.active = target
        targets.append(target)

    for pass_name, bake_type, extra in (
        ("Color", "DIFFUSE", {"pass_filter": {"COLOR"}}),
        ("Normal", "NORMAL", {"normal_space": "TANGENT"}),
        ("Roughness", "ROUGHNESS", {}),
    ):
        for target in targets:
            target.image = images[pass_name]
        with ctx(body):
            bpy.ops.object.bake(type=bake_type, use_clear=True, **extra)
        image = images[pass_name]
        image.filepath_raw = os.path.join(TEXTURE_DIR, f"{NAME}_{pass_name}.png")
        image.file_format = "PNG"
        image.save()

    metal = bpy.data.images.new(f"{NAME}_Metalness", 64, 64)
    metal.generated_color = (0, 0, 0, 1)
    metal.filepath_raw = os.path.join(TEXTURE_DIR, f"{NAME}_Metalness.png")
    metal.file_format = "PNG"
    metal.save()

    # Swap to one material driven by the baked set, as Roblox will see it.
    baked = bpy.data.materials.new(f"{NAME}_Baked")
    baked.use_nodes = True
    tree = baked.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    color = node(tree, "ShaderNodeTexImage", (-500, 300))
    color.image = images["Color"]
    tree.links.new(color.outputs["Color"], bsdf.inputs["Base Color"])
    rough = node(tree, "ShaderNodeTexImage", (-500, 0))
    rough.image = images["Roughness"]
    tree.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    normal_tex = node(tree, "ShaderNodeTexImage", (-700, -300))
    normal_tex.image = images["Normal"]
    normal_map = node(tree, "ShaderNodeNormalMap", (-300, -300))
    tree.links.new(normal_tex.outputs["Color"], normal_map.inputs["Color"])
    tree.links.new(normal_map.outputs["Normal"], bsdf.inputs["Normal"])
    tree.nodes.active = color
    body.data.materials.clear()
    body.data.materials.append(baked)


# --- Animation -----------------------------------------------------------------------
# Rotations are given about WORLD axes in the rest pose and converted to each bone's
# local space, so "pitch" means the same thing for every bone:
#   pitch(+): down-pointing bones swing forward, forward-pointing bones tip up.


def world_rotation(rig, bone_name, axis, degrees):
    rest = rig.data.bones[bone_name].matrix_local.to_3x3()
    local_axis = rest.inverted() @ Vector(axis)
    return Quaternion(local_axis.normalized(), math.radians(degrees))


def pose(rig, frame, rotations, root_offset=(0, 0, 0)):
    """rotations: {bone: (pitch, yaw, roll)} in degrees; unlisted bones return to rest."""
    for pose_bone in rig.pose.bones:
        pitch, yaw, roll = rotations.get(pose_bone.name, (0, 0, 0))
        q = world_rotation(rig, pose_bone.name, (1, 0, 0), -pitch)
        q = world_rotation(rig, pose_bone.name, (0, 0, 1), yaw) @ q
        q = world_rotation(rig, pose_bone.name, (0, 1, 0), roll) @ q
        pose_bone.rotation_quaternion = q
        pose_bone.keyframe_insert("rotation_quaternion", frame=frame)
    root = rig.pose.bones["Root"]
    rest = rig.data.bones["Root"].matrix_local.to_3x3()
    root.location = rest.inverted() @ Vector(root_offset)
    root.keyframe_insert("location", frame=frame)


def legs(phase_fl, phase_fr, phase_hl, phase_hr, swing, lift):
    """Leg rotations for a gait. Phases in radians; swing/lift in degrees."""
    rot = {}
    for side, phase in (("L", phase_hl), ("R", phase_hr)):
        s, c = math.sin(phase), max(0.0, math.cos(phase))
        rot[f"Thigh{side}"] = (swing * s, 0, 0)
        rot[f"Shin{side}"] = (-lift * c, 0, 0)
        rot[f"Meta{side}"] = (lift * 0.8 * c, 0, 0)
    for side, phase in (("L", phase_fl), ("R", phase_fr)):
        s, c = math.sin(phase), max(0.0, math.cos(phase))
        rot[f"UpperArm{side}"] = (swing * 0.8 * s, 0, 0)
        rot[f"ForeArm{side}"] = (lift * c, 0, 0)
        rot[f"FrontPaw{side}"] = (-lift * 0.5 * c, 0, 0)
    return rot


def merge(*dicts):
    out = {}
    for d in dicts:
        for key, (p, y, r) in d.items():
            op, oy, orr = out.get(key, (0, 0, 0))
            out[key] = (op + p, oy + y, orr + r)
    return out


def make_action(rig, name, length, frame_fn, step=2):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = action
    for frame in range(0, length + 1, step):
        rotations, offset = frame_fn(frame / length)
        pose(rig, frame, rotations, offset)
    if length % step:
        rotations, offset = frame_fn(1.0)
        pose(rig, length, rotations, offset)
    action.use_frame_range = True
    action.frame_start = 0
    action.frame_end = length
    return action


def ease(t):
    return t * t * (3 - 2 * t)


def window(t, start, end):
    """0 before start, 1 after end, smoothstep between."""
    return ease(min(1.0, max(0.0, (t - start) / (end - start))))


def build_actions(rig):
    tau = math.tau

    def idle(t):
        b = math.sin(t * tau)
        return {
            "Spine": (1.5 * b, 0, 0), "Chest": (1.0 * b, 0, 0), "Neck": (-4, 6 * math.sin(t * tau + 1), 0),
            "Head": (-3 + 2 * b, 0, 0), "Jaw": (4 + 2 * b, 0, 0), "Tail1": (0, 10 * math.sin(t * tau), 0),
            "Tail2": (0, 14 * math.sin(t * tau - 0.8), 0),
        }, (0, 0, 0.03 * b)

    def walk(t):
        p = t * tau
        rot = legs(p, p + math.pi, p + math.pi, p, 22, 35)
        rot.update({"Spine": (0, 3 * math.sin(p), 0), "Neck": (-6, 0, 0), "Head": (2 * math.sin(2 * p), 0, 0),
                    "Tail1": (-5, 8 * math.sin(p), 0)})
        return rot, (0, 0, 0.06 * math.sin(2 * p))

    def run(t):
        p = t * tau
        rot = legs(p, p + 0.4, p + math.pi, p + math.pi + 0.4, 42, 55)
        flex = math.sin(p)
        rot.update({"Hips": (6 * flex, 0, 0), "Spine": (-8 * flex, 0, 0), "Chest": (-5 * flex, 0, 0),
                    "Neck": (-14 + 6 * flex, 0, 0), "Jaw": (12, 0, 0), "Tail1": (-15 + 10 * flex, 0, 0)})
        return rot, (0, 0, 0.22 * abs(math.sin(p)))

    def bite(t):
        coil, spring, settle = window(t, 0, 0.3), window(t, 0.3, 0.55), window(t, 0.7, 1.0)
        crouch = coil * (1 - settle)
        jaw = 40 * window(t, 0.3, 0.45) * (1 - window(t, 0.55, 0.62))
        rot = {"ThighL": (-25 * crouch, 0, 0), "ThighR": (-25 * crouch, 0, 0),
               "ShinL": (-30 * crouch, 0, 0), "ShinR": (-30 * crouch, 0, 0),
               "UpperArmL": (35 * spring * (1 - settle), 0, 0), "UpperArmR": (35 * spring * (1 - settle), 0, 0),
               "Neck": (10 * spring * (1 - settle) - 8 * crouch, 0, 0), "Head": (-6 * spring, 0, 0), "Jaw": (jaw, 0, 0)}
        forward = -1.6 * spring * (1 - settle)
        return rot, (0, forward, -0.35 * crouch + 0.5 * spring * (1 - window(t, 0.45, 0.7)))

    def swipe(t):
        rear, strike, back = window(t, 0, 0.35), window(t, 0.35, 0.55), window(t, 0.6, 1.0)
        up = rear * (1 - back)
        rot = {"Hips": (-10 * up, 0, 0), "Spine": (12 * up, 0, 0), "Chest": (8 * up, 0, 0),
               "UpperArmL": (80 * up - 70 * strike * (1 - back), -25 * strike * (1 - back), 0),
               "ForeArmL": (40 * up, 0, 0), "Jaw": (25 * up, 0, 0), "Neck": (-10 * up, 0, 0)}
        return rot, (0, 0, 0.35 * up)

    def hit(t):
        k = math.sin(min(1.0, t * 1.4) * math.pi)
        return {"Chest": (-8 * k, 4 * k, 0), "Neck": (-14 * k, 0, 0), "Head": (-10 * k, 0, 6 * k), "Jaw": (18 * k, 0, 0)}, (0, 0.2 * k, 0)

    def stagger(t):
        sway = math.sin(t * tau * 1.5) * (1 - t)
        return merge(legs(t * tau, t * tau + 1, t * tau + 2, t * tau + 3, 10 * (1 - t), 15 * (1 - t)),
                     {"Hips": (0, 0, 10 * sway), "Chest": (0, 0, -8 * sway), "Neck": (-10 * (1 - t), 0, 0),
                      "Head": (0, 0, 14 * sway)}), (0.25 * sway, 0.3 * t, -0.15 * math.sin(t * math.pi))

    def death_side(t):
        fall = window(t, 0.1, 0.6)
        limp = window(t, 0.5, 1.0)
        rot = dict({"Hips": (0, 0, 85 * fall), "Neck": (-20 * fall, 0, 25 * limp), "Head": (-15 * limp, 0, 0),
                    "Jaw": (22 * limp, 0, 0), "ThighL": (20 * limp, 0, 0), "UpperArmL": (25 * limp, 0, 0),
                    "ShinL": (-30 * limp, 0, 0), "ForeArmL": (30 * limp, 0, 0), "Tail1": (20 * limp, 0, 0)})
        return rot, (0, 0, -1.9 * fall)

    def death_forward(t):
        fold, drop = window(t, 0.0, 0.45), window(t, 0.35, 0.8)
        rot = {"UpperArmL": (-60 * fold, 0, 0), "UpperArmR": (-55 * fold, 0, 0),
               "ForeArmL": (100 * fold, 0, 0), "ForeArmR": (95 * fold, 0, 0),
               "Spine": (-10 * drop, 0, 0), "Neck": (-35 * drop, 0, 0), "Head": (-20 * drop, 0, 0),
               "Jaw": (18 * drop, 0, 0), "ThighL": (-35 * drop, 0, 0), "ThighR": (-30 * drop, 0, 0),
               "ShinL": (-60 * drop, 0, 0), "ShinR": (-55 * drop, 0, 0)}
        return rot, (0, 0, -1.2 * fold - 0.9 * drop)

    def howl(t):
        sit, lift = window(t, 0, 0.25) * (1 - window(t, 0.85, 1)), window(t, 0.2, 0.4) * (1 - window(t, 0.8, 0.95))
        jaw = 35 * window(t, 0.3, 0.42) * (1 - window(t, 0.78, 0.9))
        quiver = 2 * math.sin(t * tau * 8) * lift
        return {"ThighL": (-35 * sit, 0, 0), "ThighR": (-35 * sit, 0, 0), "ShinL": (-55 * sit, 0, 0),
                "ShinR": (-55 * sit, 0, 0), "Hips": (-12 * sit, 0, 0), "Spine": (10 * sit, 0, 0),
                "Neck": (45 * lift + quiver, 0, 0), "Head": (20 * lift, 0, 0), "Jaw": (jaw, 0, 0),
                "Tail1": (-20 * sit, 0, 0)}, (0, 0.3 * sit, -0.5 * sit)

    def leap(t):
        coil, air, land = window(t, 0, 0.25), window(t, 0.25, 0.75), window(t, 0.75, 1.0)
        arc = math.sin(air * math.pi)
        tuck = arc * (1 - land)
        return {"ThighL": (-30 * coil * (1 - air) + 40 * tuck, 0, 0), "ThighR": (-30 * coil * (1 - air) + 40 * tuck, 0, 0),
                "UpperArmL": (50 * tuck, 0, 0), "UpperArmR": (50 * tuck, 0, 0), "Neck": (8 * tuck, 0, 0),
                "Jaw": (30 * tuck, 0, 0), "Tail1": (-25 * tuck, 0, 0)}, (0, -4.5 * air, -0.3 * coil * (1 - air) + 2.2 * arc)

    specs = [
        ("Idle", 60, idle), ("Walk", 32, walk), ("Run", 16, run), ("AttackBite", 24, bite),
        ("AttackSwipe", 24, swipe), ("HitReact", 12, hit), ("Stagger", 30, stagger),
        ("DeathSide", 40, death_side), ("DeathForward", 40, death_forward), ("Howl", 60, howl),
        ("Leap", 30, leap),
    ]
    actions = [make_action(rig, name, length, fn) for name, length, fn in specs]
    rig.animation_data.action = bpy.data.actions["Idle"]
    return actions


# --- LOD, export, previews ---------------------------------------------------------------


def make_lod(body, rig, ratio, suffix):
    lod = body.copy()
    lod.data = body.data.copy()
    lod.name = f"{NAME}_{suffix}"
    bpy.context.collection.objects.link(lod)
    lod.parent = rig
    decimate = lod.modifiers.new("Decimate", "DECIMATE")
    decimate.ratio = ratio
    # Keep the armature deform after decimation.
    with ctx(lod):
        bpy.ops.object.modifier_move_to_index(modifier="Decimate", index=0)
    activate(lod)
    with ctx(lod):
        bpy.ops.object.modifier_apply(modifier="Decimate")
    return lod


def triangles(obj):
    return sum(len(poly.vertices) - 2 for poly in obj.data.polygons)


def export_fbx(path, objects, animated):
    for other in bpy.context.view_layer.objects:
        other.select_set(other in objects)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y",
        add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
        bake_anim=animated, bake_anim_use_all_actions=animated, bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0.5, mesh_smooth_type="FACE", path_mode="COPY", embed_textures=False,
    )


def render_previews(rig):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 960, 640
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("Preview")
    world.color = (0.12, 0.13, 0.14)
    scene.world = world

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 40
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    def shoot(name, location, target, action=None, frame=0):
        cam.location = location
        direction = Vector(target) - Vector(location)
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        if action:
            rig.animation_data.action = bpy.data.actions[action]
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{NAME}_{name}.png")
        bpy.ops.render.render(write_still=True)

    os.makedirs(PREVIEW_DIR, exist_ok=True)
    shoot("ThreeQuarter", (6.5, -7.5, 4.6), (0, -0.4, 1.9), "Idle", 0)
    shoot("Side", (10.5, 0.0, 2.4), (0, 0, 1.7), "Idle", 0)
    shoot("Head", (2.6, -5.6, 3.8), (0, -3.3, 3.2), "Idle", 0)
    shoot("Run", (9.0, -3.0, 2.6), (0, -0.4, 1.7), "Run", 4)
    shoot("Bite", (8.5, -6.5, 3.0), (0, -2.0, 1.8), "AttackBite", 12)
    shoot("Howl", (8.0, -4.0, 3.0), (0, -0.5, 2.2), "Howl", 34)
    shoot("DeathSide", (7.0, -6.0, 4.5), (0, 0, 0.7), "DeathSide", 40)
    rig.animation_data.action = bpy.data.actions["Idle"]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS

    skin = skin_material()
    bone_mat = flat_material("Bone", (0.66, 0.58, 0.45), 0.45)
    eye_mat = flat_material("Eye", (0.78, 0.8, 0.66), 0.15, emission=(0.45, 0.5, 0.2))

    body = build_body(skin)
    body = join(body, build_details(body, bone_mat, eye_mat))
    budget = body.modifiers.new("Budget", "DECIMATE")  # LOD0 under the ~10k triangle budget
    budget.ratio = 0.85
    apply_modifiers(body)
    rig = build_armature(body)
    bake_textures(body)
    actions = build_actions(rig)

    lod1 = make_lod(body, rig, 0.5, "LOD1")
    lod2 = make_lod(body, rig, 0.22, "LOD2")
    body.name = f"{NAME}_LOD0"

    os.makedirs(EXPORT_DIR, exist_ok=True)
    lod1.hide_set(True)
    lod2.hide_set(True)
    for lod, animated in ((body, True), (lod1, False), (lod2, False)):
        lod.hide_set(False)
        export_fbx(os.path.join(EXPORT_DIR, f"{lod.name}.fbx"), [rig, lod], animated)
        lod.hide_set(lod is not body)

    render_previews(rig)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    print("BUILD_RESULT", {
        "triangles": {o.name: triangles(o) for o in (body, lod1, lod2)},
        "bones": len(rig.data.bones),
        "actions": [a.name for a in actions],
        "blend": BLEND_PATH,
    })


main()
