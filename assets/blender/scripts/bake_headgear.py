"""Paints the head gear (Wear_Kit.blend's hats, masks, glasses) the way Deepwoken's pieces are
painted: every piece gets its own UVs and a texture with its shading baked in, so it reads as
a made thing instead of a flat-coloured shape. The shadow under a brim and in every crease,
edges worn lighter, and each material's own grain: a cloth weave, leather pores, scratched
metal, scuffed rubber.

    blender -b --python assets/blender/scripts/bake_headgear.py -- .   (after build_wear.py)

Bakes ambient occlusion, edge curvature and a material-ID map per asset (Cycles), then
composes them into one greyscale texture per asset, assets/textures/headgear/<Asset>.png. In
Studio the texture is a SurfaceAppearance ColorMap and its Color carries the style's tint
(scripts/studio/import_wear.luau, Util/Look). The baked UVs replace the old box UVs, and
Wear_Kit.fbx is exported again.
"""

import math
import os
import random
import sys

import bpy
import numpy as np

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else os.getcwd()
BLEND = os.path.join(ROOT, "assets", "blender", "Wear_Kit.blend")
OUT = os.path.join(ROOT, "assets", "textures", "headgear")
EXPORT = os.path.join(ROOT, "assets", "export", "Wear_Kit.fbx")
SIZE = 1024
SAMPLES = 48

HEAD = ["Aviators", "Balaclava", "BallCap", "Beanie", "BoneMask", "Boonie", "ClothWrap", "DustMask", "Eyeglasses",
        "Eyepatch", "Fedora", "Gaiter", "GasMask", "Goggles", "HardHat", "Headband", "Helmet", "HockeyMask", "Hood",
        "JarGoggles", "KnitBand", "KnitMask", "OutlawMask", "PatrolCap", "RectGlasses", "Respirator", "RoundGoggles",
        "SafetyGoggles", "ScrapMask", "Sunglasses", "TacticalGlasses", "WeldingMask", "WesternHat"]
SKIP = {"Lens", "Clear", "Light"}  # glass and lamps stay as they are
# material ids for the ID map (red channel / 255)
IDS = {"Cloth": 1, "Trim": 2, "Fur": 3, "Plastic": 4, "Leather": 5, "Metal": 6, "Brass": 7, "Rubber": 8, "Strap": 9}


def material(name, color=None, image=None, emit=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    if emit == "pointiness":
        geo = nodes.new("ShaderNodeNewGeometry")
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.42
        ramp.color_ramp.elements[1].position = 0.58
        em = nodes.new("ShaderNodeEmission")
        links.new(geo.outputs["Pointiness"], ramp.inputs[0])
        links.new(ramp.outputs[0], em.inputs[0])
        links.new(em.outputs[0], out.inputs[0])
    elif emit is not None:
        em = nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (*emit, 1)
        links.new(em.outputs[0], out.inputs[0])
    else:
        bsdf = nodes.new("ShaderNodeBsdfDiffuse")
        bsdf.inputs[0].default_value = (0.8, 0.8, 0.8, 1)
        links.new(bsdf.outputs[0], out.inputs[0])
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    nodes.active = tex
    return mat


def unwrap(objs):
    for obj in objs:
        mesh = obj.data
        while len(mesh.uv_layers) > 0:
            mesh.uv_layers.remove(mesh.uv_layers[0])
        mesh.uv_layers.new(name="UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.02, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=0.012, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(objs, kind, image, emit_for):
    for obj in objs:
        mat_name = obj.name.split("_", 1)[1]
        emit = emit_for(mat_name)
        obj.data.materials.clear()
        obj.data.materials.append(material(f"{obj.name}_{kind}", image=image, emit=emit))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    scene = bpy.context.scene
    bpy.ops.object.bake(type="AO" if kind == "ao" else "EMIT", margin=6, use_clear=True)
    pixels = np.array(image.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)
    return pixels


def noise(shape, scale, rng):
    """Smooth value noise at `scale` pixels."""
    h, w = shape
    gh, gw = max(2, h // scale + 2), max(2, w // scale + 2)
    grid = rng.random((gh, gw)).astype(np.float32)
    ys = np.linspace(0, gh - 1.001, h)
    xs = np.linspace(0, gw - 1.001, w)
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = grid[y0][:, x0]
    b = grid[y0][:, x0 + 1]
    c = grid[y0 + 1][:, x0]
    d = grid[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def grain(mat, rng):
    """A material's own surface, around 1.0 (multiplied into the shading)."""
    shape = (SIZE, SIZE)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    blotch = noise(shape, 96, rng) * 0.5 + noise(shape, 24, rng) * 0.5
    if mat in ("Cloth", "Trim", "Strap"):
        # a twill weave: fine diagonal threads, a few slubs and fading
        weave = 0.5 + 0.5 * np.sin((xx + yy) * 0.9) * np.sin((xx - yy) * 0.25)
        fibre = rng.random(shape).astype(np.float32)
        return 0.86 + 0.07 * weave + 0.05 * (fibre - 0.5) + 0.12 * (blotch - 0.5)
    if mat == "Fur":
        streak = noise((SIZE, SIZE // 8), 2, rng)
        streak = np.repeat(streak, 8, axis=1)
        return 0.8 + 0.3 * (streak - 0.5) + 0.1 * (blotch - 0.5)
    if mat == "Leather":
        pores = noise(shape, 3, rng)
        creases = np.abs(noise(shape, 40, rng) - 0.5) < 0.02
        return 0.84 + 0.12 * (pores - 0.5) + 0.14 * (blotch - 0.5) - 0.12 * creases
    if mat in ("Metal", "Brass"):
        out = 0.9 + 0.12 * (blotch - 0.5)
        for _ in range(140):  # scratches
            x, y = rng.integers(0, SIZE, 2)
            ang = rng.uniform(0, math.pi)
            length = rng.integers(12, 70)
            for t in range(length):
                px = int(x + math.cos(ang) * t) % SIZE
                py = int(y + math.sin(ang) * t) % SIZE
                out[py, px] += 0.18
        return out
    if mat == "Rubber":
        return 0.85 + 0.08 * (noise(shape, 4, rng) - 0.5) + 0.08 * (blotch - 0.5)
    # plastic and anything else: scuffed, a little uneven
    scuffs = (noise(shape, 6, rng) > 0.8).astype(np.float32)
    return 0.9 + 0.1 * (blotch - 0.5) - 0.08 * scuffs


def compose(asset, ao, edge, ids):
    rng = np.random.default_rng(abs(hash(asset)) % (2 ** 32))
    a = ao[:, :, 0]
    e = edge[:, :, 0]
    idmap = np.rint(ids[:, :, 0] * 255).astype(int)
    covered = ids[:, :, 3] > 0.5
    value = np.full((SIZE, SIZE), 0.85, np.float32)
    for mat, mid in IDS.items():
        mask = idmap == mid
        if mask.any():
            value[mask] = grain(mat, rng)[mask]
    # the baked shading: creases and the shadow under a brim go dark, worn edges go light
    shade = 0.32 + 0.68 * np.clip(a, 0, 1) ** 1.3
    wear = np.clip((e - 0.5) * 2, -1, 1)
    grime = noise((SIZE, SIZE), 60, rng)
    out = value * shade + 0.14 * np.maximum(wear, 0) - 0.1 * np.maximum(-wear, 0) - 0.08 * (grime > 0.68) * (1 - a)
    out = np.clip(out, 0.05, 1.0)
    out[~covered] = 0.85
    rgb = np.dstack([out, out, out, np.ones_like(out)])
    return rgb


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.render.bake.margin = 6
    # shadow only from what's close: a brim, a strap, a crease (the head gear is about a stud across)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Bake")
    scene.world.light_settings.distance = 0.14
    os.makedirs(OUT, exist_ok=True)
    done = []
    for asset in HEAD:
        objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.split("_", 1)[0] == asset and o.name.split("_", 1)[1] not in SKIP]
        if not objs:
            print("NO OBJECTS", asset)
            continue
        # every piece of the kit is modelled round the same body origin: only this one (its glass
        # and lamps too) may cast shadow while it bakes, or every hat is shadowed by every mask
        mine = {o.name for o in bpy.data.objects if o.name.split("_", 1)[0] == asset}
        for o in bpy.data.objects:
            o.hide_render = o.name not in mine
        for obj in objs:
            obj.data = obj.data.copy()
        unwrap(objs)
        img = bpy.data.images.new(f"Bake_{asset}", SIZE, SIZE, alpha=True, float_buffer=True)
        ao = bake(objs, "ao", img, lambda m: None)
        edge = bake(objs, "edge", img, lambda m: "pointiness")
        ids = bake(objs, "id", img, lambda m: (IDS.get(m, 1) / 255.0, 0.0, 0.0))
        rgb = compose(asset, ao, edge, ids)
        out = bpy.data.images.new(f"Tex_{asset}", SIZE, SIZE, alpha=False)
        out.pixels.foreach_set(rgb.astype(np.float32).ravel())
        out.filepath_raw = os.path.join(OUT, f"{asset}.png")
        out.file_format = "PNG"
        out.save()
        bpy.data.images.remove(out)
        for obj in objs:
            obj.data.materials.clear()
        bpy.data.images.remove(img)
        done.append(asset)
        print("BAKED", asset, len(objs))
    for o in bpy.data.objects:
        o.hide_render = False
    # export the whole kit again, with the head gear on its new UVs
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=EXPORT, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                             global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("BAKE_RESULT", len(done), "assets")


main()
