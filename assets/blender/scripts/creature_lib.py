"""Shared pipeline for creatures built in headless Blender (brief section 5.3).

A creature script describes a Spec (joints and skin radii for the body, bones,
materials, detail parts, animation actions, preview shots) and calls build(spec).
The pipeline: skin-modifier body, detail parts pinned to bones, armature with
automatic weights, a baked PBR set for SurfaceAppearance, actions, LOD1/LOD2 by
decimation, FBX exports, preview renders and the .blend, the same steps the
Ashjaw (build_pack_hunter.py) was made with.

Units are studs (1 Blender unit = 1 stud). Blender axes: -Y is forward, +Z is up.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Quaternion, Vector

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.getcwd())
EXPORT_DIR = os.path.join(ROOT, "assets", "export")
TEXTURE_DIR = os.path.join(EXPORT_DIR, "textures")
PREVIEW_DIR = os.path.join(ROOT, "assets", "blender", "previews")
FPS = 30


class Spec:
    """Everything one creature needs. Callables get the objects they decorate."""

    def __init__(self, **fields):
        self.name = fields["name"]  # "Creature_Stalker"
        self.joints = fields["joints"]  # {joint: (x, y, z)}
        self.radii = fields["radii"]  # {joint: (rx, ry)}
        self.edges = fields["edges"]  # [(joint, joint)]
        self.root_joint = fields["root_joint"]  # skin root
        self.bones = fields["bones"]  # [(bone, head joint, tail joint, parent)]
        self.root_bone = fields.get("root_bone", ((0, 0.6, 0), (0, -0.4, 0)))
        self.materials = fields["materials"]  # () -> {name: material}; must include "skin"
        self.details = fields.get("details")  # (body, materials) -> [parts]
        self.actions = fields["actions"]  # (rig) -> [(name, frames, fn)]
        self.shots = fields.get("shots", [])  # [(name, camera, target, action, frame)]
        self.lumps = fields.get("lumps", 0.05)
        self.branch_smoothing = fields.get("branch_smoothing", 0.6)
        self.budget = fields.get("budget", 0.85)  # LOD0 decimate ratio
        self.lods = fields.get("lods", ((0.5, "LOD1"), (0.22, "LOD2")))
        self.texture_size = fields.get("texture_size", 1024)
        # v2: muscle and bone masses pushed into the skin [(centre, (rx, ry, rz), height)], and the
        # dense copy whose wrinkles and creases are baked into the game mesh's maps (0 = old path)
        self.masses = fields.get("masses", [])
        self.fine = fields.get("fine", 0.0)
        self.tris = fields.get("tris")  # LOD0 triangle target; overrides `budget` when given


# --- Helpers -----------------------------------------------------------------------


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


def lerp(a, b, t):
    return a + (b - a) * t


# --- Materials ---------------------------------------------------------------------


def skin_material(name, dark, light, roughness=(0.42, 0.7), mottle=5.0, cells=22.0, bump=0.45, cavity=0.0):
    """Mottled organic surface: noise and voronoi blended into a two-tone ramp, with bump. With
    `cavity`, creases go dark and ridges light (pointiness, read off the dense bake source)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    noise = node(tree, "ShaderNodeTexNoise", (-900, 200))
    noise.inputs["Scale"].default_value = mottle
    noise.inputs["Detail"].default_value = 6.0
    voronoi = node(tree, "ShaderNodeTexVoronoi", (-900, -100))
    voronoi.inputs["Scale"].default_value = cells
    blend = node(tree, "ShaderNodeMath", (-650, 100))
    blend.operation = "MULTIPLY_ADD"
    blend.inputs[1].default_value = 0.75
    tree.links.new(noise.outputs["Fac"], blend.inputs[0])
    tree.links.new(voronoi.outputs["Distance"], blend.inputs[2])
    ramp = node(tree, "ShaderNodeValToRGB", (-420, 150))
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*light, 1)
    tree.links.new(blend.outputs[0], ramp.inputs[0])
    if cavity > 0:
        geometry = node(tree, "ShaderNodeNewGeometry", (-900, 450))
        curve = node(tree, "ShaderNodeMapRange", (-650, 450))
        curve.inputs["From Min"].default_value = 0.47
        curve.inputs["From Max"].default_value = 0.53
        tree.links.new(geometry.outputs["Pointiness"], curve.inputs["Value"])
        shade = node(tree, "ShaderNodeMapRange", (-420, 450))
        shade.inputs["To Min"].default_value = 1 - cavity
        shade.inputs["To Max"].default_value = 1 + cavity * 0.6
        tree.links.new(curve.outputs["Result"], shade.inputs["Value"])
        tint = node(tree, "ShaderNodeVectorMath", (-200, 300))
        tint.operation = "SCALE"
        tree.links.new(ramp.outputs["Color"], tint.inputs[0])
        tree.links.new(shade.outputs["Result"], tint.inputs["Scale"])
        tree.links.new(tint.outputs["Vector"], bsdf.inputs["Base Color"])
    else:
        tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    rough = node(tree, "ShaderNodeMapRange", (-420, -120))
    rough.inputs["To Min"].default_value = roughness[0]
    rough.inputs["To Max"].default_value = roughness[1]
    tree.links.new(noise.outputs["Fac"], rough.inputs["Value"])
    tree.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    wrinkles = node(tree, "ShaderNodeTexNoise", (-900, -350))
    wrinkles.inputs["Scale"].default_value = 38.0
    wrinkles.inputs["Detail"].default_value = 8.0
    bumper = node(tree, "ShaderNodeBump", (-300, -350))
    bumper.inputs["Strength"].default_value = bump
    tree.links.new(wrinkles.outputs["Fac"], bumper.inputs["Height"])
    tree.links.new(bumper.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def chitin_material(name, dark, worn, roughness=(0.22, 0.5), wear=0.5):
    """Lacquered shell: dark and glossy in the hollows, worn pale and dull along edges and ridges
    (pointiness on the dense bake source), with a fine grain."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    geometry = node(tree, "ShaderNodeNewGeometry", (-900, 300))
    edges = node(tree, "ShaderNodeMapRange", (-650, 300))
    edges.inputs["From Min"].default_value = 0.5
    edges.inputs["From Max"].default_value = 0.5 + 0.06 / max(wear, 0.05)
    tree.links.new(geometry.outputs["Pointiness"], edges.inputs["Value"])
    grain = node(tree, "ShaderNodeTexNoise", (-900, 0))
    grain.inputs["Scale"].default_value = 30.0
    grain.inputs["Detail"].default_value = 8.0
    mix = node(tree, "ShaderNodeMath", (-450, 200))
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.35
    tree.links.new(grain.outputs["Fac"], mix.inputs[0])
    tree.links.new(edges.outputs["Result"], mix.inputs[2])
    ramp = node(tree, "ShaderNodeValToRGB", (-250, 200))
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (*worn, 1)
    tree.links.new(mix.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    rough = node(tree, "ShaderNodeMapRange", (-250, -100))
    rough.inputs["To Min"].default_value = roughness[0]
    rough.inputs["To Max"].default_value = roughness[1]
    tree.links.new(mix.outputs[0], rough.inputs["Value"])
    tree.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    bumper = node(tree, "ShaderNodeBump", (-250, -350))
    bumper.inputs["Strength"].default_value = 0.25
    tree.links.new(grain.outputs["Fac"], bumper.inputs["Height"])
    tree.links.new(bumper.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def flat_material(name, color, roughness, emission=None, strength=1.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = strength
    return mat


# --- Mesh ---------------------------------------------------------------------------


def build_body(spec, skin):
    names = list(spec.joints)
    mesh = bpy.data.meshes.new(f"{spec.name}_Mesh")
    mesh.from_pydata(
        [spec.joints[n] for n in names], [(names.index(a), names.index(b)) for a, b in spec.edges], []
    )
    obj = bpy.data.objects.new(spec.name, mesh)
    bpy.context.collection.objects.link(obj)
    activate(obj)
    with ctx(obj):
        bpy.ops.object.modifier_add(type="SKIN")
    for index, name in enumerate(names):
        data = mesh.skin_vertices[0].data[index]
        data.radius = spec.radii[name]
        data.use_root = name == spec.root_joint
    obj.modifiers["Skin"].branch_smoothing = spec.branch_smoothing
    subsurf = obj.modifiers.new("Subsurf", "SUBSURF")
    subsurf.levels = 2
    subsurf.render_levels = 2
    if spec.masses:
        apply_modifiers(obj)
        sculpt_masses(obj, spec.masses)
    if spec.lumps > 0:
        noise = bpy.data.textures.new("SkinLumps", "CLOUDS")
        noise.noise_scale = 0.35
        displace = obj.modifiers.new("Lumps", "DISPLACE")
        displace.texture = noise
        displace.strength = spec.lumps
        displace.mid_level = 0.5
    apply_modifiers(obj)
    obj.data.materials.append(skin)
    return obj


def sculpt_masses(obj, masses):
    """Pushes the skin out over muscle and bone: each mass an ellipsoid (centre, radii, height)
    that lifts the surface along its normal, smoothly to nothing at its edge."""
    mesh = obj.data
    mesh.update()
    moved = []
    for vertex in mesh.vertices:
        p, n = vertex.co.copy(), vertex.normal.copy()
        push = 0.0
        for centre, radii, height in masses:
            d = Vector(((p.x - centre[0]) / radii[0], (p.y - centre[1]) / radii[1], (p.z - centre[2]) / radii[2]))
            k = d.length
            if k < 1:
                push += height * (1 - k * k) ** 2
        moved.append(p + n * push)
    for vertex, co in zip(mesh.vertices, moved):
        vertex.co = co
    mesh.update()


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


def segment(material, bone, a, b, radius, vertices=8, tip=None):
    """A cylinder (or cone, with tip radius) from point a to point b, bound to a bone."""
    a, b = Vector(a), Vector(b)
    direction = b - a
    op = bpy.ops.mesh.primitive_cone_add if tip is not None else bpy.ops.mesh.primitive_cylinder_add
    kwargs = {"vertices": vertices, "depth": direction.length, "location": (a + b) / 2}
    if tip is not None:
        kwargs.update(radius1=radius, radius2=tip)
    else:
        kwargs.update(radius=radius)
    part = add_part(op, material, **kwargs)
    part.rotation_mode = "QUATERNION"
    part.rotation_quaternion = direction.to_track_quat("Z", "Y")
    with ctx(part):
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return bind(part, bone)


def plate(material, bone, location, size, rotation=(0, 0, 0), bevel=0.06):
    """A bevelled box (armour plate, carapace segment) bound to a bone."""
    part = add_part(bpy.ops.mesh.primitive_cube_add, material, size=1, location=location, rotation=rotation)
    part.scale = size
    with ctx(part):
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel > 0:
        modifier = part.modifiers.new("Bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        apply_modifiers(part)
    return bind(part, bone)


def shell(material, bone, location, size, rotation=(0, 0, 0), dome=0.65, ridges=0, ridge_depth=0.05, rim=0.0,
          seed=1, flat_under=True):
    """A chitin plate shaped like one: a rounded dome (not a box), optionally ridged across its
    length in segments, its rim a little ragged, its underside flattened to sit on the body."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    part = bpy.context.active_object
    part.data.materials.append(material)
    sub = part.modifiers.new("Sub", "SUBSURF")
    sub.levels = 4
    sub.subdivision_type = "SIMPLE"
    cast = part.modifiers.new("Cast", "CAST")
    cast.factor = dome
    cast.cast_type = "SPHERE"
    apply_modifiers(part)
    r = random.Random(seed)
    jitter = {}
    for vertex in part.data.vertices:
        x, y, z = vertex.co
        if flat_under and z < 0:
            z *= 0.35
        if ridges and z > 0:
            z += ridge_depth * (0.5 + 0.5 * math.cos((y + 0.5) * math.pi * 2 * ridges)) * min(1.0, z * 4)
        if rim and abs(z) < 0.12:
            key = round(math.atan2(y, x), 1)
            jitter.setdefault(key, r.uniform(-rim, rim))
            x *= 1 + jitter[key]
            y *= 1 + jitter[key]
        vertex.co = Vector((x * size[0], y * size[1], z * size[2]))
    part.data.update()
    part.location = location
    part.rotation_euler = rotation
    with ctx(part):
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    with ctx(part):
        bpy.ops.object.shade_smooth()
    return bind(part, bone)


def blob(material, bone, location, radii, rough=0.08, seed=1, subdivisions=3):
    """An organic lump (sacs, glands, swellings): an icosphere pushed about by noise, smooth."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1.0, location=(0, 0, 0))
    part = bpy.context.active_object
    part.data.materials.append(material)
    r = random.Random(seed)
    lobes = [(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))).normalized(), r.uniform(0.5, 1.0))
             for _ in range(4)]
    for vertex in part.data.vertices:
        n = vertex.co.normalized()
        bump = sum(w * max(0.0, n.dot(d)) ** 3 for d, w in lobes) * rough
        vertex.co = Vector((n.x * radii[0], n.y * radii[1], n.z * radii[2])) * (1 + bump)
    part.data.update()
    part.location = location
    with ctx(part):
        bpy.ops.object.shade_smooth()
    return bind(part, bone)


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


# --- Armature ----------------------------------------------------------------------------


def apply_bindings(body):
    """Detail parts are separate islands that heat weighting can't reach: pin each to its bone."""
    binds = {g.index: g.name[len("bind:"):] for g in body.vertex_groups if g.name.startswith("bind:")}
    bones = {g.name: g for g in body.vertex_groups if not g.name.startswith("bind:")}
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


def build_armature(spec, body):
    data = bpy.data.armatures.new(f"{spec.name}_Rig")
    rig = bpy.data.objects.new(f"{spec.name}_Rig", data)
    bpy.context.collection.objects.link(rig)
    activate(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    root = data.edit_bones.new("Root")
    root.head, root.tail = spec.root_bone
    edit = {"Root": root}
    for name, head, tail, parent in spec.bones:
        bone = data.edit_bones.new(name)
        bone.head = spec.joints[head]
        bone.tail = spec.joints[tail]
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


# --- Texture bake ------------------------------------------------------------------------


def make_high(spec, body):
    """The dense copy the maps are baked from: one more subdivision, then fine wrinkles and
    creases as real displacement. Built before the budget decimate and the armature."""
    high = body.copy()
    high.data = body.data.copy()
    high.name = f"{spec.name}_High"
    bpy.context.collection.objects.link(high)
    sub = high.modifiers.new("Sub", "SUBSURF")
    sub.levels = 1
    creases = bpy.data.textures.new("Creases", "VORONOI")
    creases.noise_scale = 0.22
    creases.distance_metric = "DISTANCE"
    fold = high.modifiers.new("Creases", "DISPLACE")
    fold.texture = creases
    fold.strength = spec.fine
    fold.mid_level = 0.6
    pores = bpy.data.textures.new("Pores", "CLOUDS")
    pores.noise_scale = 0.05
    fine = high.modifiers.new("Pores", "DISPLACE")
    fine.texture = pores
    fine.strength = spec.fine * 0.35
    apply_modifiers(high)
    with ctx(high):
        bpy.ops.object.shade_smooth()
    return high


def bake_textures(spec, body, high=None):
    activate(body)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if spec.fine > 0:
        # fewer, bigger islands packed tight: the dense bake needs the texels
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    else:
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.render.bake.margin = 8

    os.makedirs(TEXTURE_DIR, exist_ok=True)
    size = spec.texture_size
    images = {}
    for pass_name, colorspace in (("Color", "sRGB"), ("Normal", "Non-Color"), ("Roughness", "Non-Color")):
        image = bpy.data.images.new(f"{spec.name}_{pass_name}", size, size)
        image.colorspace_settings.name = colorspace
        images[pass_name] = image

    targets = []
    for slot in body.material_slots:
        tree = slot.material.node_tree
        target = node(tree, "ShaderNodeTexImage", (400, 400))
        tree.nodes.active = target
        targets.append(target)

    selected = {}
    if high is not None:
        selected = {"use_selected_to_active": True, "cage_extrusion": 0.08, "max_ray_distance": 0.3}
    for pass_name, bake_type, extra in (
        ("Color", "DIFFUSE", {"pass_filter": {"COLOR"}}),
        ("Normal", "NORMAL", {"normal_space": "TANGENT"}),
        ("Roughness", "ROUGHNESS", {}),
    ):
        for target in targets:
            target.image = images[pass_name]
        if high is not None:
            # from the dense copy onto the game mesh
            for other in bpy.context.view_layer.objects:
                other.select_set(other in (high, body))
            bpy.context.view_layer.objects.active = body
            with ctx(body, [high, body]):
                bpy.ops.object.bake(type=bake_type, use_clear=True, **extra, **selected)
        else:
            with ctx(body):
                bpy.ops.object.bake(type=bake_type, use_clear=True, **extra)
        image = images[pass_name]
        image.filepath_raw = os.path.join(TEXTURE_DIR, f"{spec.name}_{pass_name}.png")
        image.file_format = "PNG"
        image.save()

    metal = bpy.data.images.new(f"{spec.name}_Metalness", 64, 64)
    metal.generated_color = (0, 0, 0, 1)
    metal.filepath_raw = os.path.join(TEXTURE_DIR, f"{spec.name}_Metalness.png")
    metal.file_format = "PNG"
    metal.save()

    # One material driven by the baked set, as Roblox will see it.
    baked = bpy.data.materials.new(f"{spec.name}_Baked")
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


# --- Animation -------------------------------------------------------------------------
# Rotations are about WORLD axes in the rest pose, converted to each bone's local space,
# so "pitch" means the same for every bone (down-pointing bones swing forward, forward-
# pointing bones tip up); yaw turns about +Z; roll about +Y (the body's long axis).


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


# --- LOD, export, previews ------------------------------------------------------------


def make_lod(spec, body, rig, ratio, suffix):
    lod = body.copy()
    lod.data = body.data.copy()
    lod.name = f"{spec.name}_{suffix}"
    bpy.context.collection.objects.link(lod)
    lod.parent = rig
    decimate = lod.modifiers.new("Decimate", "DECIMATE")
    decimate.ratio = ratio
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


def render_previews(spec, rig):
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

    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for name, location, target, action, frame in spec.shots:
        cam.location = location
        direction = Vector(target) - Vector(location)
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        rig.animation_data.action = bpy.data.actions[action]
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(PREVIEW_DIR, f"{spec.name}_{name}.png")
        bpy.ops.render.render(write_still=True)
    rig.animation_data.action = bpy.data.actions["Idle"]


def build(spec):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS

    materials = spec.materials()
    body = build_body(spec, materials["skin"])
    if spec.details:
        body = join(body, spec.details(body, materials))
    high = make_high(spec, body) if spec.fine > 0 else None
    budget = body.modifiers.new("Budget", "DECIMATE")
    budget.ratio = min(1.0, spec.tris / triangles(body)) if spec.tris else spec.budget
    apply_modifiers(body)
    rig = build_armature(spec, body)
    bake_textures(spec, body, high)
    if high is not None:
        bpy.data.objects.remove(high)
    actions = [make_action(rig, name, length, fn) for name, length, fn in spec.actions(rig)]
    rig.animation_data.action = bpy.data.actions["Idle"]

    lods = [make_lod(spec, body, rig, ratio, suffix) for ratio, suffix in spec.lods]
    body.name = f"{spec.name}_LOD0"

    os.makedirs(EXPORT_DIR, exist_ok=True)
    for lod in lods:
        lod.hide_set(True)
    for lod in [body] + lods:
        lod.hide_set(False)
        export_fbx(os.path.join(EXPORT_DIR, f"{lod.name}.fbx"), [rig, lod], lod is body)
        lod.hide_set(lod is not body)

    render_previews(spec, rig)
    blend = os.path.join(ROOT, "assets", "blender", f"{spec.name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print("BUILD_RESULT", {
        "triangles": {o.name: triangles(o) for o in [body] + lods},
        "bones": len(rig.data.bones),
        "actions": [a.name for a in actions],
        "blend": blend,
    })
