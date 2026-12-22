"""Flat sheets sculpted in Blender: the zone kit's tiling ground and its plant and halt atlases.

A sheet is a rectangle of real meshes lying on z = 0. An orthographic camera above it renders their
colour, roughness and height without any light, and the normal map comes from the height, so what the
map shows is what was modelled. `render_sheet` does the Blender half; the rest is numpy on arrays
indexed [row from the top, column]. Units are studs, +X right, +Y up the sheet.
"""

import math
import os

import bpy
import numpy as np
from creature_lib import node
from mathutils import noise

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SOURCE = os.path.join(ROOT, "assets", "blender", "textures", "source")
LIFT = 10.0  # added to every height, because an emission can't be negative


# --- Colour --------------------------------------------------------------------------------


def to_linear(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(np.asarray(c, np.float64), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def rgb(text):
    """'#4A4A2E' -> linear floats"""
    return to_linear([int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)])


def saturation(srgb):
    top = srgb.max(axis=-1)
    return np.where(top > 0, (top - srgb.min(axis=-1)) / np.maximum(top, 1e-6), 0)


def cap_saturation(srgb, limit):
    """Pulls each texel toward its own grey until it is under the limit (SHEET: ART DIRECTION)."""
    over = np.maximum(saturation(srgb) / limit, 1)[..., None]
    top = srgb.max(axis=-1, keepdims=True)
    return top - (top - srgb) / over


def grade(srgb, target, sat=1.0, contrast=1.0, limit=0.34):
    """Moves a map's average to `target` (sRGB hex) and keeps its variation."""
    lin = to_linear(srgb)
    grey = lin.mean(axis=-1, keepdims=True)
    lin = grey + (lin - grey) * sat
    mean = lin.reshape(-1, 3).mean(axis=0)
    lin = np.maximum(mean + (lin - mean) * contrast, 0.0) * (rgb(target) / np.maximum(mean, 1e-6))
    return np.clip(cap_saturation(to_srgb(lin), limit), 31 / 255, 234 / 255)


# --- Arrays --------------------------------------------------------------------------------


def load(path, raw=True):
    image = bpy.data.images.load(path, check_existing=False)
    if raw:
        image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    out = np.empty(w * h * image.channels, np.float32)
    image.pixels.foreach_get(out)
    channels = image.channels
    bpy.data.images.remove(image)
    return out.reshape(h, w, channels)[::-1].astype(np.float64)


def halve(a):
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a.reshape(h, 2, w, 2, *a.shape[2:]).mean(axis=(1, 3))


def scan(name, kind, res="1k"):
    path = os.path.join(SOURCE, name, f"{name}_{kind}_{res}.jpg")
    if res == "1k" and not os.path.exists(path):
        out = halve(load(path.replace("_1k", "_2k")))
    else:
        out = load(path)
    return out[..., :3] if kind in ("diff", "nor_gl") else out[..., 0]


def save(pixels, path):
    pixels = np.asarray(pixels, np.float64)
    if pixels.ndim == 2:
        pixels = np.repeat(pixels[..., None], 3, axis=2)
    h, w, channels = pixels.shape
    image = bpy.data.images.new("Out", w, h, alpha=channels == 4)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :channels] = np.clip(pixels, 0, 1)
    image.pixels.foreach_set(rgba[::-1].ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


def blur(a, sigma):
    """Gaussian blur that wraps, `sigma` in pixels."""
    if sigma <= 0:
        return a
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    kernel = np.exp(-2 * (math.pi * sigma) ** 2 * (fx**2 + fy**2))
    if a.ndim == 3:
        return np.stack([blur(a[..., i], sigma) for i in range(a.shape[2])], axis=2)
    return np.fft.irfft2(np.fft.rfft2(a) * kernel, s=a.shape)


def clouds(size, waves, seed, octaves=5, falloff=0.5):
    """Wrapping noise, about -1..1. `waves` across the sheet in the first octave."""
    rng = np.random.default_rng(seed)
    out = np.zeros((size, size))
    for octave in range(octaves):
        layer = blur(rng.normal(size=(size, size)), size / (waves * 2**octave) / 2.5)
        out += layer / layer.std() * falloff**octave
    return out / (out.std() * 2)


def smoothstep(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def slopes(height, px):
    """Rise per stud toward +X and +Y; wraps at the edges."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * px)
    dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / (2 * px)
    return dx, dy


def normal_map(dx, dy, limit=2.5):
    """OpenGL (+Y up), as Roblox wants it. `limit` lays back slopes steeper than about 68 degrees."""
    steep = np.maximum(np.hypot(dx, dy) / limit, 1)
    n = np.stack([-dx / steep, -dy / steep, np.ones_like(dx)], axis=2)
    return n / np.linalg.norm(n, axis=2, keepdims=True) / 2 + 0.5


def normal_slopes(srgb):
    n = srgb * 2 - 1
    z = np.maximum(n[..., 2], 0.2)
    return -n[..., 0] / z, -n[..., 1] / z


def bleed(color, alpha, steps=6):
    """Fills the empty texels with their nearest leaf's colour, or mipmaps give it a pale rim."""
    out, known = color * (alpha > 0.5)[..., None], (alpha > 0.5).astype(float)
    base, weight = out.copy(), known.copy()
    for step in range(steps):
        soft, amount = blur(base, 2.0**step), blur(weight, 2.0**step)
        fill = (known < 0.5) & (amount > 1e-3)
        out[fill] = soft[fill] / amount[fill][:, None]
        known[fill] = 1
    mean = color[alpha > 0.5].mean(axis=0)
    out[known < 0.5] = mean
    return np.clip(out, 0, 1)


# --- Materials and meshes for a sheet ---------------------------------------------------------


def paint(name, build):
    """A material whose `build(tree)` returns (linear colour socket, roughness socket or number).
    Both are kept as named reroutes, which render_sheet wires to the output one at a time."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    color, rough = build(tree)
    for label, value in (("color", color), ("rough", rough)):
        tap = node(tree, "ShaderNodeEmission")
        tap.name = label
        if hasattr(value, "links"):
            tree.links.new(value, tap.inputs["Color"])
        else:
            tap.inputs["Color"].default_value = (value, value, value, 1)
    tap = node(tree, "ShaderNodeEmission")
    tap.name = "height"
    split = node(tree, "ShaderNodeSeparateXYZ")
    lift = node(tree, "ShaderNodeMath")
    lift.inputs[1].default_value = LIFT
    tree.links.new(node(tree, "ShaderNodeNewGeometry").outputs["Position"], split.inputs[0])
    tree.links.new(split.outputs[2], lift.inputs[0])
    tree.links.new(lift.outputs[0], tap.inputs["Color"])
    node(tree, "ShaderNodeOutputMaterial").name = "out"
    return material


def object_paint(name, rough=0.85, spread=0.35, scale=6.0):
    """Each object's own `color`, mottled by noise that rides on the object."""

    def build(tree):
        info = node(tree, "ShaderNodeObjectInfo")
        coords = node(tree, "ShaderNodeTexCoord")
        shift = node(tree, "ShaderNodeVectorMath")
        tree.links.new(coords.outputs["Object"], shift.inputs[0])
        tree.links.new(info.outputs["Random"], shift.inputs[1])
        grain = node(tree, "ShaderNodeTexNoise")
        grain.inputs["Scale"].default_value = scale
        grain.inputs["Detail"].default_value = 5
        tree.links.new(shift.outputs[0], grain.inputs["Vector"])
        level = node(tree, "ShaderNodeMapRange")
        level.inputs[1].default_value, level.inputs[2].default_value = 0.3, 0.7
        level.inputs[3].default_value, level.inputs[4].default_value = 1 - spread, 1 + spread
        tree.links.new(grain.outputs[0], level.inputs[0])
        mix = node(tree, "ShaderNodeVectorMath")
        mix.operation = "SCALE"
        tree.links.new(info.outputs["Color"], mix.inputs[0])
        tree.links.new(level.outputs[0], mix.inputs["Scale"])
        return mix.outputs[0], rough

    return paint(name, build)


def attribute_paint(name, rough=0.7):
    """The mesh's own "Col" colour attribute; its alpha is the roughness when `rough` is None."""

    def build(tree):
        a = node(tree, "ShaderNodeAttribute")
        a.attribute_name = "Col"
        return a.outputs["Color"], a.outputs["Alpha"] if rough is None else rough

    return paint(name, build)


def mesh_from(name, verts, faces, material, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if smooth:
        mesh.shade_smooth()
    mesh.materials.append(material)
    return mesh


def lump(name, seed, material, facets=9, clip=0.7, rough=0.22, squash=(1, 0.8, 0.6), detail=4, freq=2.2):
    """A broken stone: a ball cut by flat facets, then roughened. Radius about 1."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1)
    obj = bpy.context.view_layer.objects.active
    mesh = obj.data
    bpy.data.objects.remove(obj)
    mesh.name = name
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(np.float64)
    rng = np.random.default_rng(seed)
    planes = rng.normal(size=(facets, 3))
    planes /= np.linalg.norm(planes, axis=1, keepdims=True)
    reach = np.ones(len(co))
    for plane, depth in zip(planes, rng.uniform(clip - 0.12, clip + 0.12, facets)):
        along = co @ plane
        reach = np.minimum(reach, np.where(along > depth, depth / np.maximum(along, 1e-6), 1))
    at = rng.uniform(-50, 50, 3)
    bump = np.array([noise.fractal(p * freq + at, 0.8, 2.0, 5) for p in co])
    co = co * (reach * (1 + rough * bump))[:, None] * np.asarray(squash)
    mesh.vertices.foreach_set("co", co.astype(np.float32).ravel())
    mesh.shade_smooth()
    mesh.materials.clear()
    mesh.materials.append(material)
    return mesh


def place(mesh, at, turn, scale, color=(1, 1, 1)):
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj.location = at
    obj.rotation_euler = turn
    obj.scale = (scale, scale, scale) if np.isscalar(scale) else scale
    obj.color = (*color, 1)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def fresh():
    """An empty file set up for sheets."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.cycles.transparent_max_bounces = 0
    scene.cycles.pixel_filter_type = "BOX"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    return scene


def render_sheet(width, height, px_wide, samples=16):
    """The rectangle 0..width x 0..height. -> linear colour, roughness, height, alpha"""
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Down", bpy.data.cameras.new("Down"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(width, height)
    camera.data.clip_end = 100
    camera.location = (width / 2, height / 2, 40)
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x = px_wide
    scene.render.resolution_y = round(px_wide * height / width)
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    path = os.path.join(bpy.app.tempdir, "sheet.exr")
    scene.render.filepath = path
    out = {}
    for label in ("color", "rough", "height"):
        for material in bpy.data.materials:
            nodes = material.node_tree.nodes
            if label in nodes and "out" in nodes:
                material.node_tree.links.new(nodes[label].outputs[0], nodes["out"].inputs["Surface"])
        bpy.ops.render.render(write_still=True)
        image = load(path)
        alpha = image[..., 3]
        out[label] = image[..., :3] / np.maximum(alpha, 1e-4)[..., None]
    bpy.data.objects.remove(camera)
    return out["color"], out["rough"][..., 0], out["height"][..., 0] - LIFT, alpha
