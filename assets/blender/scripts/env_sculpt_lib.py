"""Sculpt by script, headless: a dense mesh shaped by modifiers, scans and noise, baked onto the
clean game mesh (SHEET: SCULPT PIPELINE). Generalised from creature_lib.make_high / bake_textures.

Order for one piece:
  low    grid_solid -> shape-changing damage -> finish_low (bevel, weighted normals) -> unwrap_low
  dense  grid_solid -> subdivide -> boolean chips -> wear_arris -> scan displace, relief -> write_masks
  then   measure_cage -> bake_set -> check_* (T1-T4) -> render_pairs -> check_* (T5, T6) -> write_sheet

No sculpt-mode operators: their brushes need a viewport. Units are studs, +Z is up, north is +Y.
"""

import math
import os
import time

import bpy
import numpy as np
from creature_lib import activate, apply_modifiers, ctx, node, triangles
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

TEXELS = 128  # px per stud (CLAUDE.md)
FINEST = TEXELS / 2.5  # waves per stud: anything finer can't survive the bake, so noise stops here
SHARP = math.radians(30)
BEVEL = 0.03
UV_BAKE = "UVMap"  # the game mesh's own unwrap
UV_SCAN = "Scan"  # the dense mesh's mapping into the CC0 scan


class Timer:
    """Prints each stage's seconds, so a slow stage shows up in the log."""

    def __init__(self, label):
        self.label = label

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, *_):
        self.seconds = time.perf_counter() - self.start
        print(f"[time] {self.label}: {self.seconds:.1f} s", flush=True)


# --- Arrays ------------------------------------------------------------------------------


def get_co(mesh):
    out = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", out)
    return out.reshape(-1, 3).astype(np.float64)


def set_co(mesh, co):
    mesh.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    mesh.update()


def get_normals(mesh):
    out = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertex_normals.foreach_get("vector", out)
    return out.reshape(-1, 3).astype(np.float64)


def get_edges(mesh):
    out = np.empty(len(mesh.edges) * 2, np.int32)
    mesh.edges.foreach_get("vertices", out)
    return out.reshape(-1, 2)


def set_color(mesh, name, rgba):
    layer = mesh.color_attributes.get(name) or mesh.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", np.asarray(rgba, np.float32).ravel())


def smoothstep(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def octave_cap(freq, octaves):
    """Fewer octaves when the last ones would be finer than the map."""
    return max(1, min(octaves, 1 + math.floor(math.log2(max(FINEST / np.max(freq), 1)))))


def fractal(points, freq, octaves=5, h=0.7, basis="PERLIN_NEW"):
    """mathutils.noise.fractal over an (n, 3) array; freq is a number or one per axis."""
    octaves = octave_cap(freq, octaves)
    return np.fromiter(
        (noise.fractal(p, h, 2.0, octaves, noise_basis=basis) for p in (points * freq).tolist()), np.float64, len(points)
    )


def ridged(points, freq, octaves=4):
    octaves = octave_cap(freq, octaves)
    return np.fromiter(
        (noise.ridged_multi_fractal(p, 0.9, 2.0, octaves, 1.0, 2.0) for p in (points * freq).tolist()),
        np.float64,
        len(points),
    )


def image_array(image):
    """Stored values, top row first."""
    width, height = image.size
    out = np.empty(width * height * image.channels, np.float32)
    image.pixels.foreach_get(out)
    return out.reshape(height, width, image.channels)[::-1]


def load_raw(path):
    image = bpy.data.images.load(path, check_existing=True)
    image.colorspace_settings.name = "Non-Color"
    return image


# --- Building ----------------------------------------------------------------------------


def new_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def grid_lines(breaks, cell):
    """Coordinates that hit every break, no more than `cell` apart."""
    out = [breaks[0]]
    for a, b in zip(breaks, breaks[1:]):
        steps = max(1, math.ceil((b - a) / cell - 1e-6))
        out += [a + (b - a) * i / steps for i in range(1, steps + 1)]
    return out


def grid_solid(name, xs, ys, zs, inside=lambda x, y, z: True):
    """A closed solid made of lattice cells, only its skin kept: even quads, welded, no T-joins."""
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
    mid = lambda a, i: (a[i] + a[i + 1]) / 2  # noqa: E731
    solid = {
        (i, j, k)
        for i in range(nx)
        for j in range(ny)
        for k in range(nz)
        if inside(mid(xs, i), mid(ys, j), mid(zs, k))
    }
    sides = (
        ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
        ((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
        ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
        ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
        ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))),
        ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
    )
    index, verts, faces = {}, [], []
    for i, j, k in sorted(solid):
        for (di, dj, dk), corners in sides:
            if (i + di, j + dj, k + dk) in solid:
                continue
            face = []
            for a, b, c in corners:
                key = (i + a, j + b, k + c)
                if key not in index:
                    index[key] = len(verts)
                    verts.append((xs[key[0]], ys[key[1]], zs[key[2]]))
                face.append(index[key])
            faces.append(face)
    return new_object(name, verts, faces)


def prism(name, outline, y0, y1, step=None, wobble=None):
    """A closed prism from an (x, z) outline. With `step` it is resampled and `wobble(points)`
    pushes its wall about, which makes a torn edge rather than a cookie-cutter one."""
    outline = np.asarray(outline, float)
    if step:
        points = []
        for a, b in zip(outline, np.roll(outline, -1, axis=0)):
            count = max(1, round(np.linalg.norm(b - a) / step))
            points += [a + (b - a) * i / count for i in range(count)]
        outline = np.array(points)
    rows = 1 if step is None else max(2, round((y1 - y0) / step))
    n = len(outline)
    ys = np.linspace(y0, y1, rows + 1)
    verts = np.array([(x, y, z) for y in ys for x, z in outline])
    if wobble:
        verts = wobble(verts)
    faces = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(rows) for i in range(n)]
    faces += [list(range(n))[::-1], [rows * n + i for i in range(n)]]
    obj = new_object(name, verts.tolist(), faces)
    activate(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def chip_cutter(name, centre, radii, seed, rough=0.25):
    """The chisel: a displaced icosphere. Scoops with a few flat facets, like a real break."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    co = get_co(obj.data)
    offset = np.array([seed * 7.31, seed * 3.17, seed * 1.93])
    planes = np.random.default_rng(seed).normal(size=(7, 3))
    planes /= np.linalg.norm(planes, axis=1, keepdims=True)
    reach = np.full(len(co), 1.0)
    for plane in planes:  # facets: clip the ball by planes at 0.72 of its radius
        along = co @ plane
        reach = np.minimum(reach, np.where(along > 0.72, 0.72 / np.maximum(along, 1e-6), 1.0))
    scale = reach * (1 + rough * 0.35 * fractal(co + offset, 2.2, 5))
    set_co(obj.data, co * scale[:, None] * np.asarray(radii) + np.asarray(centre))
    return obj


def set_scan_uv(obj, mapping):
    """`mapping(points, normals) -> (n, 2)` for every face corner, by its face's normal."""
    mesh = obj.data
    layer = mesh.uv_layers.get(UV_SCAN) or mesh.uv_layers.new(name=UV_SCAN)
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    totals = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_total", totals)
    normals = np.empty(len(mesh.polygons) * 3, np.float32)
    mesh.polygons.foreach_get("normal", normals)
    uv = mapping(get_co(mesh)[loops], np.repeat(normals.reshape(-1, 3), totals, axis=0))
    layer.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())


# --- The low (game) mesh -------------------------------------------------------------------


def sharp_edges(obj):
    """Convex edges over 30 degrees before bevelling: where wear belongs (T3). -> (n, 2, 3)"""
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    out = [
        [tuple(v.co) for v in e.verts]
        for e in bm.edges
        if len(e.link_faces) == 2 and e.is_convex and e.calc_face_angle(0) > SHARP
    ]
    bm.free()
    return np.array(out)


def finish_low(obj, bevel=BEVEL):
    """Real bevels, weighted normals, then triangulated so every engine agrees on the surface."""
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = bevel
    m.segments = 2
    m.limit_method = "ANGLE"
    m.angle_limit = SHARP
    m.use_clamp_overlap = True
    m.harden_normals = True
    w = obj.modifiers.new("WN", "WEIGHTED_NORMAL")
    w.mode = "FACE_AREA"
    w.keep_sharp = True
    t = obj.modifiers.new("Tri", "TRIANGULATE")
    t.keep_custom_normals = True
    activate(obj)
    bpy.ops.object.shade_smooth()
    apply_modifiers(obj)


def unwrap_low(obj, size=1024, texels=TEXELS, gap=16):
    """One chart per side (faces grouped by their main axis, so seams run down the middle of a
    bevel), each scaled to the exact texel density and shelf-packed `gap` pixels apart."""
    mesh = obj.data
    # upright faces win ties, so a sloped ledge stays in its wall's chart
    normals = np.array([p.normal for p in mesh.polygons]) * (1, 1, 0.75)
    axis = np.argmax(np.abs(normals), axis=1)
    label = axis * 2 + (normals[np.arange(len(axis)), axis] > 0)
    owners = {}
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            owners.setdefault(key, []).append(poly.index)
    order = np.sort(np.abs(normals), axis=1)
    for index in np.nonzero(order[:, 2] - order[:, 1] < 0.05)[0]:  # a corner patch leans no one way
        near = [f for key in mesh.polygons[index].edge_keys for f in owners[key] if f != index]
        label[index] = label[max(near, key=lambda f: order[f, 2])]
    for edge in mesh.edges:
        faces = owners.get(edge.key, [])
        edge.use_seam = len(faces) != 2 or bool(label[faces[0]] != label[faces[1]])

    if UV_BAKE not in mesh.uv_layers:
        mesh.uv_layers.new(name=UV_BAKE)
    mesh.uv_layers.active = mesh.uv_layers[UV_BAKE]
    activate(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")

    parent = list(range(len(mesh.polygons)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for edge in mesh.edges:
        if not edge.use_seam:
            a, b = owners[edge.key]
            parent[root(a)] = root(b)
    charts = {}
    for poly in mesh.polygons:
        charts.setdefault(root(poly.index), []).append(poly)

    uv = np.empty(len(mesh.loops) * 2, np.float32)
    layer = mesh.uv_layers[UV_BAKE].data
    layer.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2).astype(np.float64)
    co = get_co(mesh)
    boxes = []
    for polys in charts.values():
        loops = np.concatenate([list(p.loop_indices) for p in polys])
        verts = np.array([mesh.loops[i].vertex_index for i in loops])
        # turn the chart so its long axis lies along U, then scale studs to pixels
        side = label[polys[0].index] // 2
        axes = [a for a in range(3) if a != side]
        flat = co[verts][:, axes] - co[verts][:, axes].mean(axis=0)
        chart = uv[loops] - uv[loops].mean(axis=0)
        fit, *_ = np.linalg.lstsq(chart, flat, rcond=None)
        u, _, vt = np.linalg.svd(fit)
        chart = chart @ (u @ vt)
        if np.linalg.det(u @ vt) < 0:  # never mirror a chart
            chart[:, 0] *= -1
        area_uv = 0.0
        at = 0
        for p in polys:
            a, b, c = chart[at : at + 3]
            area_uv += abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
            at += 3
        chart *= texels * math.sqrt(sum(p.area for p in polys) / area_uv)
        if np.ptp(chart[:, 1]) > np.ptp(chart[:, 0]):
            chart = np.stack([-chart[:, 1], chart[:, 0]], axis=1)
        chart -= chart.min(axis=0)
        boxes.append((loops, chart, chart.max(axis=0)))
    boxes.sort(key=lambda b: -b[2][1])
    x = y = gap
    shelf = 0.0
    for loops, chart, (width, height) in boxes:
        if x + width + gap > size:
            x, y, shelf = gap, y + shelf + gap, 0.0
        uv[loops] = (chart + (x, y)) / size
        x, shelf = math.ceil(x + width + gap), max(shelf, math.ceil(height))
    if y + shelf + gap > size:
        raise RuntimeError(f"{obj.name}: charts need {y + shelf + gap:.0f} px, the map is {size}")
    layer.foreach_set("uv", uv.astype(np.float32).ravel())
    print(f"[low] {obj.name}: {triangles(obj)} tris, {len(charts)} charts, map filled to row {y + shelf:.0f}/{size}")


# --- The dense mesh: the sculpt --------------------------------------------------------------


def subdivide(obj, levels, rounding=0):
    """SIMPLE keeps corners square and the scan UVs true; `rounding` smooth steps then wear the arrises."""
    s = obj.modifiers.new("Sub", "SUBSURF")
    s.subdivision_type = "SIMPLE"
    s.levels = s.render_levels = levels
    if rounding:
        m = obj.modifiers.new("Arris", "SMOOTH")
        m.factor = 0.5
        m.iterations = rounding
    apply_modifiers(obj)


def carve(obj, cutters, cut_material, scan_map, solver="MANIFOLD"):
    """Boolean chisel: all cutters joined into one cut (one apply on a dense mesh takes seconds, so
    they must not touch each other). Their material marks the broken faces for the masks."""
    activate(cutters[0])
    for cutter in cutters:
        cutter.data.materials.clear()
        cutter.data.materials.append(cut_material)
        cutter.select_set(True)
    if len(cutters) > 1:
        bpy.ops.object.join()
    chisel = cutters[0]
    set_scan_uv(chisel, scan_map)
    b = obj.modifiers.new("Chisel", "BOOLEAN")
    b.operation = "DIFFERENCE"
    b.solver = solver
    b.material_mode = "TRANSFER"
    b.object = chisel
    before = len(obj.data.vertices)
    apply_modifiers(obj)
    if len(obj.data.vertices) == before:
        raise RuntimeError(f"{obj.name}: the chisel cut nothing")
    bpy.data.objects.remove(chisel)
    bpy.context.view_layer.update()  # or the layer keeps a dead entry


def cut_mask(obj, cut_material):
    """1 on broken faces' vertices, a fraction on the rim they share with sound ones."""
    mesh = obj.data
    index = mesh.materials.find(cut_material.name)
    count = len(mesh.polygons)
    material = np.empty(count, np.int32)
    mesh.polygons.foreach_get("material_index", material)
    totals = np.empty(count, np.int32)
    mesh.polygons.foreach_get("loop_total", totals)
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    broken = np.repeat(material == index, totals).astype(float) if index >= 0 else np.zeros(len(loops))
    n = len(mesh.vertices)
    return np.bincount(loops, broken, n) / np.maximum(np.bincount(loops, minlength=n), 1)


def scan_midlevel(path, window):
    """The scan's own resting height. Poly Haven's maps sit near 0.8, not 0.5: with the wrong
    midlevel the whole surface moves. window = (x0, y0, x1, y1) in pixels, y down."""
    x0, y0, x1, y1 = window
    return float(np.median(image_array(load_raw(path))[y0:y1, x0:x1, 0]))


def displace_scan(obj, path, strength, mid_level, group=None):
    texture = bpy.data.textures.new("Scan", "IMAGE")
    texture.image = load_raw(path)
    texture.extension = "REPEAT"
    m = obj.modifiers.new("Scan", "DISPLACE")
    m.texture = texture
    m.texture_coords = "UV"
    m.uv_layer = UV_SCAN
    m.strength = strength
    m.mid_level = mid_level
    if group:
        m.vertex_group = group
    apply_modifiers(obj)


def displace_clouds(obj, scale, strength, name="Clouds"):
    texture = bpy.data.textures.new(name, "CLOUDS")
    texture.noise_scale = scale
    m = obj.modifiers.new(name, "DISPLACE")
    m.texture = texture
    m.texture_coords = "LOCAL"
    m.direction = "NORMAL"
    m.mid_level = 0.5
    m.strength = strength
    apply_modifiers(obj)


def set_group(obj, name, weights):
    """Weights rounded to 32 steps, so writing half a million of them takes one call per step."""
    group = obj.vertex_groups.new(name=name)
    steps = np.round(np.clip(weights, 0, 1) * 32).astype(int)
    for step in range(1, 33):
        members = np.nonzero(steps == step)[0]
        if len(members):
            group.add(members.tolist(), step / 32, "REPLACE")


def soften(obj, factor=0.35, repeat=2):
    m = obj.modifiers.new("Soft", "SMOOTH")
    m.factor = factor
    m.iterations = repeat
    apply_modifiers(obj)


# --- Masks -------------------------------------------------------------------------------


def ridge_height(obj, radius):
    """Height over the surface averaged within about `radius` studs: + on ridges, - in cavities."""
    mesh = obj.data
    co, edges = get_co(mesh), get_edges(mesh)
    step = float(np.median(np.linalg.norm(co[edges[:, 0]] - co[edges[:, 1]], axis=1)))
    m = obj.modifiers.new("Average", "SMOOTH")
    m.factor = 1.0
    m.iterations = min(600, max(4, round(4 * (radius / step) ** 2)))  # each pass spreads half a step
    smooth = get_co(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    obj.modifiers.remove(m)
    return ((co - smooth) * get_normals(mesh)).sum(axis=1)


def contact_mask(obj, edges, reach=0.10):
    """1 on the convex edges hands, boots and weather get at, 0 beyond `reach`. Call it before
    any relief moves the surface."""
    return 1 - smoothstep(0.02, reach, distance_to_segments(get_co(obj.data), edges))


def wear_arris(obj, contact, depth, freq):
    """Eats the edges back unevenly, so none of them runs dead straight. Before any relief: the
    normals of a plain edge are clean, a ragged surface's would shred it."""
    mesh = obj.data
    co = get_co(mesh)
    bite = np.clip(fractal(co + 11.7, np.asarray(freq, float), 3) + 0.25, 0, 1.2)
    set_co(mesh, co - get_normals(mesh) * (contact * depth * bite)[:, None])


def write_masks(obj, contact, radius=0.025, height=2.5):
    """Colour attribute "Wear": R ridges (edge wear, mostly where things touch), G cavities (dirt),
    B splash zone, A moss."""
    mesh = obj.data
    lift = ridge_height(obj, radius)
    co, normals = get_co(mesh), get_normals(mesh)
    ridge = smoothstep(0.12 * radius, 0.5 * radius, lift)
    ratio = ridge[contact > 0].mean() / max(ridge[contact == 0].mean(), 1e-6)
    print(f"[wear] {obj.name}: ridges are {ratio:.1f}x denser on exposed edges before the contact weight")
    ridge *= 0.3 + 0.7 * contact
    cavity = smoothstep(0.08 * radius, 0.45 * radius, -lift)
    splash = np.clip(1 - co[:, 2] / height, 0, 1)
    patches = smoothstep(-0.1, 0.35, fractal(co, 3.0, 4))
    facing = np.clip(normals[:, 2] * 1.4, 0, 1) + 0.55 * np.clip(normals[:, 1], 0, 1)  # up, north
    moss = np.clip(facing + 0.5 * cavity, 0, 1) * patches * splash**2
    set_color(mesh, "Wear", np.stack([ridge, cavity, splash, np.clip(moss, 0, 1)], axis=1))


# --- Dense material ----------------------------------------------------------------------


class Layers:
    """A Principled material built up as layers, with two emission taps for the mask bakes."""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.link = self.tree.links.new
        self.bsdf = self.tree.nodes["Principled BSDF"]
        self.out = self.tree.nodes["Material Output"]
        self.uv = node(self.tree, "ShaderNodeUVMap")
        self.uv.uv_map = UV_SCAN
        self.coords = node(self.tree, "ShaderNodeTexCoord").outputs["Object"]

    def image(self, path, raw=False, width=None):
        """`width` shrinks a scan that is finer than the bake."""
        tex = node(self.tree, "ShaderNodeTexImage")
        tex.image = bpy.data.images.load(path, check_existing=not raw and not width)
        if width:
            tex.image.scale(width, round(tex.image.size[1] * width / tex.image.size[0]))
            tex.image.pack()  # Cycles reads the file again unless the image is packed
        tex.image.colorspace_settings.name = "Non-Color" if raw else "sRGB"
        self.link(self.uv.outputs["UV"], tex.inputs["Vector"])
        return tex.outputs["Color"]

    def attribute(self, name):
        """-> r, g, b, a sockets and the colour itself"""
        a = node(self.tree, "ShaderNodeAttribute")
        a.attribute_name = name
        split = node(self.tree, "ShaderNodeSeparateColor")
        self.link(a.outputs["Color"], split.inputs[0])
        return (*split.outputs[:3], a.outputs["Alpha"], a.outputs["Color"])

    def noise(self, scale, detail=6.0, stretch=(1, 1, 1)):
        m = node(self.tree, "ShaderNodeMapping")
        m.inputs["Scale"].default_value = stretch
        self.link(self.coords, m.inputs["Vector"])
        n = node(self.tree, "ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = min(detail, max(0.0, math.log2(FINEST / (scale * max(stretch)))))
        self.link(m.outputs[0], n.inputs["Vector"])
        return n.outputs[0]

    def _put(self, value, socket):
        if hasattr(value, "links"):
            self.link(value, socket)
        else:
            socket.default_value = (*value, 1) if isinstance(value, tuple) and len(value) == 3 else value

    def math(self, op, a, b=0.0):
        m = node(self.tree, "ShaderNodeMath")
        m.operation = op
        self._put(a, m.inputs[0])
        self._put(b, m.inputs[1])
        return m.outputs[0]

    def ramp(self, value, low, high, to_low=0.0, to_high=1.0):
        m = node(self.tree, "ShaderNodeMapRange")
        m.interpolation_type = "SMOOTHSTEP"
        for socket, v in zip(m.inputs[:5], (value, low, high, to_low, to_high)):
            self._put(v, socket)
        return m.outputs[0]

    def mix(self, factor, a, b, blend="MIX"):
        m = node(self.tree, "ShaderNodeMix")
        m.data_type = "RGBA"
        m.blend_type = blend
        self._put(factor, m.inputs[0])
        self._put(a, m.inputs[6])
        self._put(b, m.inputs[7])
        return m.outputs[2]

    def hsv(self, color, saturation, value):
        m = node(self.tree, "ShaderNodeHueSaturation")
        m.inputs["Saturation"].default_value = saturation
        m.inputs["Value"].default_value = value
        self.link(color, m.inputs["Color"])
        return m.outputs[0]

    def finish(self, color, roughness, taps):
        """taps = {"MaskA": (r, g, b), ...}: each becomes its own EMIT bake"""
        self._put(color, self.bsdf.inputs["Base Color"])
        self._put(roughness, self.bsdf.inputs["Roughness"])
        self.bsdf.inputs["Metallic"].default_value = 0
        for name, channels in taps.items():
            join = node(self.tree, "ShaderNodeCombineColor")
            for socket, channel in zip(join.inputs, channels):
                self._put(channel, socket)
            emit = node(self.tree, "ShaderNodeEmission")
            emit.name = name
            self.link(join.outputs[0], emit.inputs["Color"])
        return self.material


def show_tap(material, name=None):
    tree = material.node_tree
    source = tree.nodes[name] if name else tree.nodes["Principled BSDF"]
    tree.links.new(source.outputs[0], tree.nodes["Material Output"].inputs["Surface"])


# --- Bake --------------------------------------------------------------------------------


def world_bvh(obj):
    return BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())


def measure_cage(high, low, samples=40000):
    """Cage numbers from the sculpt itself: how far it stands proud of the game mesh, and how deep
    it cuts in. The ray starts at the cage, so it must reach the deepest cut from there. Distances
    are to the nearest surface; at a corner the ray runs slantwise, up to sqrt(3) as far."""
    co = get_co(high.data)
    co = co[:: max(1, len(co) // samples)]
    tree = world_bvh(low)
    signed = []
    for p in co:
        hit, normal, _, distance = tree.find_nearest(Vector(p))
        signed.append(distance if (Vector(p) - hit).dot(normal) > 0 else -distance)
    signed = np.array(signed)
    proud, deep = float(signed.max()), float(-signed.min())
    extrusion = max(0.01, proud * 1.3)
    reach = max(2 * extrusion, extrusion + deep * 1.75)
    print(f"[cage] {high.name}: proud {proud:.3f}, deep {deep:.3f} -> cage_extrusion {extrusion:.3f}, max_ray {reach:.3f}")
    return extrusion, reach


BAKE_PASSES = (
    # name, bake type, tap, colour space, samples, extra
    ("Color", "DIFFUSE", None, "sRGB", 16, {"pass_filter": {"COLOR"}}),
    ("Normal", "NORMAL", None, "Non-Color", 16, {"normal_space": "TANGENT"}),
    ("Roughness", "ROUGHNESS", None, "Non-Color", 8, {}),
    ("MaskA", "EMIT", "MaskA", "Non-Color", 8, {}),
    ("MaskB", "EMIT", "MaskB", "Non-Color", 8, {}),
)


def limit_tilt(image, degrees=80):
    """Where a chip wall leans past the game mesh's horizon its normal points into the surface and
    renders as a black fleck. Those texels are laid back to `degrees`. -> the map as it was baked"""
    baked = image_array(image).copy()
    grid = baked[::-1].reshape(-1, image.channels).copy()
    n = grid[:, :3] * 2 - 1
    floor = math.cos(math.radians(degrees))
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    steep = n[:, 2] < floor
    flat = np.linalg.norm(n[steep, :2], axis=1, keepdims=True)
    n[steep, :2] *= math.sin(math.radians(degrees)) / np.maximum(flat, 1e-6)
    n[steep, 2] = floor
    grid[steep, :3] = n[steep] / 2 + 0.5
    image.pixels.foreach_set(grid.ravel())
    image.update()
    return baked


def bake_set(high, low, material, name, out_dir, cage, size=1024, margin=8):
    """Selected to active, one image per pass. Leaves `low` wearing the baked set, as Roblox will.
    -> images by pass, and the normal map from before limit_tilt"""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = False  # the noise threshold leaves a bake speckled
    scene.cycles.use_denoising = False
    os.makedirs(out_dir, exist_ok=True)

    target_material = bpy.data.materials.new(f"{name}_Target")
    target_material.use_nodes = True
    target = node(target_material.node_tree, "ShaderNodeTexImage")
    target_material.node_tree.nodes.active = target
    low.data.materials.clear()
    low.data.materials.append(target_material)
    low.data.uv_layers.active = low.data.uv_layers[UV_BAKE]
    low.data.uv_layers[UV_BAKE].active_render = True

    images, seconds = {}, {}
    for pass_name, kind, tap, space, samples, extra in BAKE_PASSES:
        image = bpy.data.images.new(f"{name}_{pass_name}", size, size, alpha=False)
        image.colorspace_settings.name = space
        target.image = image
        show_tap(material, tap)
        scene.cycles.samples = samples
        for other in bpy.context.view_layer.objects:
            other.select_set(other in (high, low))
        bpy.context.view_layer.objects.active = low
        with Timer(f"bake {name} {pass_name}") as timer, ctx(low, [high, low]):
            bpy.ops.object.bake(
                type=kind,
                use_clear=True,
                use_selected_to_active=True,
                use_cage=True,
                cage_extrusion=cage[0],
                max_ray_distance=cage[1],
                margin=margin,
                margin_type="EXTEND",
                **extra,
            )
        seconds[pass_name] = timer.seconds
        if pass_name == "Normal":
            as_baked = limit_tilt(image)
        images[pass_name] = image
    show_tap(material)

    metal = bpy.data.images.new(f"{name}_Metalness", size, size, alpha=False)
    metal.colorspace_settings.name = "Non-Color"
    images["Metalness"] = metal
    for pass_name, image in images.items():
        image.filepath_raw = os.path.join(out_dir, f"{name}_{pass_name}.png")
        image.file_format = "PNG"
        image.save()

    baked = bpy.data.materials.new(f"{name}_Baked")
    baked.use_nodes = True
    tree = baked.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    nodes = {}
    for pass_name in ("Color", "Normal", "Roughness", "Metalness"):
        nodes[pass_name] = node(tree, "ShaderNodeTexImage")
        nodes[pass_name].image = images[pass_name]
    normal_map = node(tree, "ShaderNodeNormalMap")
    normal_map.uv_map = UV_BAKE
    tree.links.new(nodes["Color"].outputs[0], bsdf.inputs["Base Color"])
    tree.links.new(nodes["Roughness"].outputs[0], bsdf.inputs["Roughness"])
    tree.links.new(nodes["Metalness"].outputs[0], bsdf.inputs["Metallic"])
    tree.links.new(nodes["Normal"].outputs[0], normal_map.inputs["Color"])
    tree.links.new(normal_map.outputs[0], bsdf.inputs["Normal"])
    low.data.materials.clear()
    low.data.materials.append(baked)
    print(f"[bake] {name}: " + ", ".join(f"{k} {v:.1f} s" for k, v in seconds.items()) + f", total {sum(seconds.values()):.1f} s")
    return images, as_baked


# --- Proof renders -------------------------------------------------------------------------


def setup_light(hdri, sun_from=(-3, -4, 5), sun=2.2, sky=1.0):
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("Overcast")
    scene.world = world
    world.use_nodes = True
    env = node(world.node_tree, "ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri, check_existing=True)
    background = world.node_tree.nodes["Background"]
    background.inputs["Strength"].default_value = sky
    world.node_tree.links.new(env.outputs[0], background.inputs["Color"])
    light = bpy.data.lights.new("Sun", "SUN")
    light.energy = sun
    light.angle = math.radians(4)
    obj = bpy.data.objects.new("Sun", light)
    obj.rotation_euler = Vector(sun_from).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(obj)


def render_pairs(high, low, shots, out_dir, name, samples=128):
    """Each shot (label, camera, target, lens, (w, h)) rendered twice, same camera and light.
    -> {label: (dense rgba, low rgba)} as displayed (AgX)."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    for material in low.data.materials:  # SHEET C1: no render without its maps
        assert any(n.type == "TEX_IMAGE" and n.image for n in material.node_tree.nodes), material.name
    camera = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    strays = [o.name for o in scene.objects if o.type == "MESH" and o not in (high, low)]
    assert not strays, f"other meshes would render over the piece: {strays}"
    out = {}
    for label, position, target, lens, (width, height) in shots:
        camera.location = position
        camera.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.resolution_percentage = 100
        pair = []
        for obj in (high, low):
            high.hide_render, low.hide_render = obj is not high, obj is not low
            scene.render.filepath = os.path.join(out_dir, f"{name}_{label}_{'dense' if obj is high else 'low'}.png")
            with Timer(f"render {name} {label} {'dense' if obj is high else 'low'}"):
                bpy.ops.render.render(write_still=True)
            pair.append(image_array(load_raw(scene.render.filepath)).copy())
        out[label] = tuple(pair)
    high.hide_render = low.hide_render = False
    return out


def text_strip(text, width, height=44, size=24):
    """A dark label bar drawn by Blender's own font module (there is no PIL in its Python)."""
    import blf
    import imbuf

    path = os.path.join(bpy.app.tempdir, "label.png")
    strip = imbuf.new((width, height))
    blf.size(0, size)
    blf.color(0, 0.92, 0.92, 0.9, 1.0)
    with blf.bind_imbuf(0, strip):
        blf.position(0, 14, 14, 0)
        blf.draw_buffer(0, text)
    imbuf.write(strip, filepath=path)
    image = bpy.data.images.load(path, check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    pixels = image_array(image)
    bar = np.full((height, width, 3), 0.09)
    alpha = pixels[..., 3:4] if pixels.shape[2] == 4 else pixels[..., :1]
    bar = bar * (1 - alpha) + pixels[..., :3] * alpha
    bpy.data.images.remove(image)
    return bar


def resize(pixels, height):
    """Area average down to a height (whole-pixel boxes are close enough for a contact sheet)."""
    h, w = pixels.shape[:2]
    width = max(1, round(w * height / h))
    ys = np.linspace(0, h, height + 1).astype(int)
    xs = np.linspace(0, w, width + 1).astype(int)
    if height >= h:
        return pixels[(np.arange(height) * h // height)][:, (np.arange(width) * w // width)]
    rows = np.add.reduceat(pixels, ys[:-1], axis=0) / np.diff(ys)[:, None, None]
    return np.add.reduceat(rows, xs[:-1], axis=1) / np.diff(xs)[None, :, None]


def over_backdrop(rgba):
    h = rgba.shape[0]
    shade = np.linspace(0.44, 0.30, h)[:, None, None]
    alpha = rgba[..., 3:4]
    return rgba[..., :3] * alpha + np.broadcast_to(shade * np.array([0.96, 1.0, 1.04]), (*rgba.shape[:2], 3)) * (1 - alpha)


def save_png(pixels, path):
    h, w = pixels.shape[:2]
    image = bpy.data.images.new("Sheet", w, h, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(pixels, 0, 1)
    image.pixels.foreach_set(rgba[::-1].ravel())
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


def write_sheet(path, title, pairs, extras, strip_height=430, gap=10):
    """Row of dense | low pairs, then a strip of maps and references. extras = [(label, pixels)]"""

    def row(cells, height, widest=10000):
        blocks = []
        for label, pixels in cells:
            fit = min(height, round(widest * pixels.shape[0] / pixels.shape[1]))  # long maps get lower
            pixels = resize(pixels[..., :3], fit)
            pixels = np.pad(pixels, ((0, height - fit), (0, 0), (0, 0)), constant_values=0.05)
            blocks += [np.concatenate([text_strip(label, pixels.shape[1]), pixels]), np.full((height + 44, gap, 3), 0.05)]
        return np.concatenate(blocks[:-1], axis=1)

    cells = []
    for label, (dense, low) in pairs.items():
        cells += [(f"{label}: dense mesh", over_backdrop(dense)), (f"{label}: low + maps", over_backdrop(low))]
    rows = [row(cells, max(p.shape[0] for _, p in cells)), row(extras, strip_height, 620)]
    width = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, gap), (0, width - r.shape[1]), (0, 0)), constant_values=0.05) for r in rows]
    save_png(np.concatenate([text_strip(title, width, 60, 32), *rows]), path)
    print(f"[sheet] {path}")


# --- Checks T1-T6 (sculpted-buildings.md section 6) -----------------------------------------


def report(test, passed, text):
    print(f"[{test}] {'PASS' if passed else 'FAIL' if passed is not None else 'N/A'}: {text}", flush=True)
    return test, passed, text


class Texels:
    """The low mesh rasterised into its own map: position, normal and tangent frame per texel."""

    def __init__(self, low, size=1024):
        mesh = low.data
        mesh.calc_tangents(uvmap=UV_BAKE)
        self.size = size
        self.position = np.zeros((size, size, 3))
        self.normal = np.zeros((size, size, 3))
        self.tangent = np.zeros((size, size, 3))
        self.sign = np.zeros((size, size))
        self.covered = np.zeros((size, size), bool)
        self.density = []
        uv = mesh.uv_layers[UV_BAKE].data
        co = get_co(mesh)
        for tri in mesh.polygons:
            loops = [mesh.loops[i] for i in tri.loop_indices]
            p = np.array([uv[i].uv for i in tri.loop_indices]) * size
            p[:, 1] = size - p[:, 1]
            (x0, y0), (x1, y1), (x2, y2) = p
            det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            self.density.append((math.sqrt(abs(det) / 2 / max(tri.area, 1e-12)), tri.area))
            if abs(det) < 1e-9:
                continue
            lo, hi = np.floor(p.min(axis=0)).astype(int), np.ceil(p.max(axis=0)).astype(int)
            gx, gy = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
            cx, cy = gx + 0.5, gy + 0.5
            a = ((y1 - y2) * (cx - x2) + (x2 - x1) * (cy - y2)) / det
            b = ((y2 - y0) * (cx - x2) + (x0 - x2) * (cy - y2)) / det
            w = np.stack([a, b, 1 - a - b], axis=-1)
            keep = (w >= -1e-6).all(axis=-1)
            at = (gy[keep], gx[keep])
            w = w[keep]
            self.position[at] = w @ np.array([co[l.vertex_index] for l in loops])
            self.normal[at] = w @ np.array([l.normal for l in loops])
            self.tangent[at] = w @ np.array([l.tangent for l in loops])
            self.sign[at] = loops[0].bitangent_sign
            self.covered[at] = True
        mesh.free_tangents()

    def to_object(self, normal_map, flip_green=False):
        """Tangent-space colours back to object-space normals."""
        t = normal_map[..., :3] * 2 - 1
        if flip_green:
            t = t * (1, -1, 1)
        bitangent = np.cross(self.normal, self.tangent) * self.sign[..., None]
        out = t[..., :1] * self.tangent + t[..., 1:2] * bitangent + t[..., 2:3] * self.normal
        return out / np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)


def distance_to_segments(points, segments):
    best = np.full(len(points), np.inf)
    for a, b in segments:
        ab = b - a
        t = np.clip((points - a) @ ab / max(ab @ ab, 1e-12), 0, 1)
        best = np.minimum(best, np.linalg.norm(points - a - t[:, None] * ab, axis=1))
    return best


def check_edges(low):
    """T1, stricter than asked: every edge of any length, and a 50 degree step at most."""
    mesh = low.data
    faces = {}
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            faces.setdefault(key, []).append(poly)

    def width(poly):
        longest = max((mesh.vertices[a].co - mesh.vertices[b].co).length for a, b in poly.edge_keys)
        return 2 * poly.area / longest

    failing, bent, worst = [], 0, 0.0
    for (a, b), pair in faces.items():
        angle = pair[0].normal.angle(pair[1].normal, 0) if len(pair) == 2 else math.pi
        if angle <= SHARP:
            continue
        bent += 1
        worst = max(worst, angle)
        if angle > math.radians(50) or min(width(p) for p in pair) >= 0.12:
            middle = (mesh.vertices[a].co + mesh.vertices[b].co) / 2
            failing.append(f"{low.name} at ({middle.x:.2f}, {middle.y:.2f}, {middle.z:.2f})")
    text = f"{bent} edges over 30 deg, all on bevel strips, sharpest step {math.degrees(worst):.0f} deg"
    if failing:
        text = f"{len(failing)} of {bent} edges unbevelled, e.g. " + "; ".join(failing[:4])
    return report("T1", not failing, text)


def check_unique(objects):
    """T2 for boards: edge offsets at 8 stations along Z, and the front outline, for every pair.

    Offsets are where the four sides stand from the straight line between the ends, so bow and crook
    count, as they do to the eye. The radii about each section's own centre are printed beside them:
    on a thin board they hardly change, whatever its shape."""
    radii, offsets, outlines = [], [], []
    for obj in objects:
        tree = world_bvh(obj)
        co = get_co(obj.data)
        low, high = co[:, 2].min(), co[:, 2].max()
        rows, sides, centres = [], [], []
        for station in np.linspace(low + 0.06 * (high - low), high - 0.06 * (high - low), 8):
            section = co[np.abs(co[:, 2] - station) < 0.03]
            sides.append([section.min(axis=0)[:2], section.max(axis=0)[:2]])
            x, y = np.mean(sides[-1], axis=0)
            centres.append((x, y))
            for k in range(16):
                angle = 2 * math.pi * k / 16
                away = Vector((math.cos(angle), math.sin(angle), 0))
                hit = tree.ray_cast(Vector((x, y, station)) + away * 5, -away, 5)
                rows.append(5 - hit[3] if hit[0] else 0.0)  # 0: a hole through the middle, as at the rot
        radii.append(np.array(rows))
        straight = np.linspace(centres[0], centres[-1], 8)
        offsets.append(np.array(sides) - straight[:, None])
        cells = np.zeros((40, 200), bool)
        ij = np.floor((co[:, [0, 2]] + (0.5, 0.25)) / 0.025).astype(int)
        cells[np.clip(ij[:, 0], 0, 39), np.clip(ij[:, 1], 0, 199)] = True
        outlines.append(cells)
    rms, own, overlap = [], [], []
    for i in range(len(objects)):
        for j in range(i):
            rms.append(float(np.sqrt(((offsets[i] - offsets[j]) ** 2).mean())))
            own.append(float(np.sqrt(((radii[i] - radii[j]) ** 2).mean())))
            overlap.append(float((outlines[i] & outlines[j]).sum() / (outlines[i] | outlines[j]).sum()))
    return report(
        "T2",
        min(rms) >= 0.03 and max(overlap) < 0.97,
        f"{len(objects)} seeds: least pair RMS {min(rms):.3f} studs by edge offsets (need 0.030; {min(own):.3f} by radii about its own centre), most outline overlap {max(overlap):.3f} (need < 0.970)",
    )


def flat_area(texels, images, edges):
    """Covered texels over 0.15 studs from a convex edge and not broken: MaskB is moss, cut, lost."""
    at = texels.covered
    near = distance_to_segments(texels.position[at], edges)
    damage = image_array(images["MaskB"])[at]
    return near, (near >= 0.15) & (damage[:, 1] < 0.1) & (damage[:, 2] < 0.1)


def check_wear(texels, images, edges, exposed):
    """T3: normal deviation, wear mask and chips gather on convex edges. `exposed` filters the
    edges chips are counted along (ground and joint edges can't be chipped)."""
    at = texels.covered
    points = texels.position[at]
    near, flat = flat_area(texels, images, edges)
    sound = image_array(images["MaskB"])[at][:, 2] < 0.1  # rot and bare brick are rough everywhere
    band = (near < 0.15) & sound
    normal = image_array(images["Normal"])[at][:, :3] * 255
    deviation = np.linalg.norm(normal - (128, 128, 255), axis=1)
    wear = image_array(images["MaskA"])[at][:, 0] * 255
    bend = deviation[band].mean() / max(deviation[flat].mean(), 1e-6)
    worn = wear[band].mean() / max(wear[flat].mean(), 1e-6)
    # chips: broken texels joined into clusters in 3D, so one chip over two charts counts once
    chosen = np.array([e for e in edges if exposed(e.mean(axis=0))])
    length = float(np.linalg.norm(chosen[:, 1] - chosen[:, 0], axis=1).sum())
    broken = image_array(images["MaskB"])[at][:, 1] > 0.5
    spots = points[broken & (distance_to_segments(points, chosen) < 0.15)]
    clusters = cluster(spots, 0.03)
    chips = sum(np.linalg.norm(np.ptp(c, axis=0)) > 0.05 for c in clusters)
    need = length / 3
    return report(
        "T3",
        bend >= 2 and worn >= 2 and chips >= need,
        f"normal deviation {bend:.2f}x flat ({deviation[band].mean():.1f} vs {deviation[flat].mean():.1f}), "
        f"wear mask {worn:.2f}x flat (need 2x each), {chips} chips on {length:.1f} studs of exposed edge (need {need:.1f})",
    )


def cluster(points, cell):
    """Points grouped by touching cells."""
    cells = {}
    for p, key in zip(points, map(tuple, np.floor(points / cell).astype(int).tolist())):
        cells.setdefault(key, []).append(p)
    out = []
    while cells:
        key, found = next(iter(cells)), []
        stack = [key]
        while stack:
            k = stack.pop()
            if k not in cells:
                continue
            found += cells.pop(k)
            stack += [(k[0] + i, k[1] + j, k[2] + l) for i in (-1, 0, 1) for j in (-1, 0, 1) for l in (-1, 0, 1)]
        out.append(np.array(found))
    return out


def check_normals(texels, images, as_baked, low, high, edges, cage):
    """T4: flat mean, blue channel, seams, and the green channel against the sculpt itself."""
    at = texels.covered
    normal = image_array(images["Normal"])
    flat = flat_area(texels, images, edges)[1]
    mean = (normal[at][flat][:, :3] * 255).mean(axis=0)
    off = np.abs(mean - (128, 128, 255)).max()
    blue = float((normal[at][:, 2] * 255 < 128).mean() * 100)
    blue_before = float((as_baked[at][:, 2] * 255 < 128).mean() * 100)

    # the bake's rays shot again: how many miss, and does the baked answer agree, green as is or flipped?
    decoded, flipped = texels.to_object(normal), texels.to_object(normal, flip_green=True)
    tree = world_bvh(high)
    ys, xs = np.nonzero(at)
    pick = np.random.default_rng(1).choice(len(ys), min(6000, len(ys)), replace=False)
    dots = []
    for y, x in zip(ys[pick], xs[pick]):
        n = Vector(texels.normal[y, x]).normalized()
        hit, true, _, _ = tree.ray_cast(Vector(texels.position[y, x]) + n * cage[0], -n, cage[1])
        if hit:
            dots.append((np.dot(decoded[y, x], true), np.dot(flipped[y, x], true)))
    right, wrong = np.array(dots).mean(axis=0)
    # a ray can slip out through an open joint at a corner; the bake's margin fills such a texel from
    # its neighbours, so what counts is texels still empty. Read them off the roughness map: it clears
    # to black, where a normal map clears to flat blue and a hole would look perfect
    missed = 100 * (1 - len(dots) / len(pick))
    holes = float((image_array(images["Roughness"])[at][:, 0] < 0.02).mean() * 100)

    seams = seam_steps(texels, images, low, high, decoded, tree, cage)
    return report(
        "T4",
        off <= 3 and blue <= 0.1 and missed <= 1 and holes == 0 and right > max(wrong, 0.95) and max(added for *_, added in seams.values()) < 6,
        f"flat mean ({mean[0]:.1f}, {mean[1]:.1f}, {mean[2]:.1f}) (need 128, 128, 255 +-3), blue < 128 on {blue:.3f}% (need 0.1; {blue_before:.3f}% before limit_tilt), "
        f"rays that miss {missed:.3f}% (need 1), holes they leave {holes:.3f}% (need 0), OpenGL green matches the sculpt {right:.3f} vs {wrong:.3f} flipped, "
        "seams, step in the map / in the sculpt / error / error with no seam / added by the seam: "
        + ", ".join(f"{k} " + "/".join(f"{v:.1f}" for v in row) for k, row in seams.items())
        + " (need < 6 added)",
    )


def sculpt_colors(high):
    """The dense mesh's own colour per vertex, sRGB: the truth the colour map is held against."""
    mesh = high.data
    layer = mesh.color_attributes.new("Truth", "FLOAT_COLOR", "POINT")
    mesh.color_attributes.active_color = layer
    with ctx(high, [high]):
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, target="VERTEX_COLORS")
    out = np.empty(len(mesh.vertices) * 4, np.float32)
    mesh.color_attributes["Truth"].data.foreach_get("color", out)
    out = np.clip(out.reshape(-1, 4)[:, :3], 0, 1)
    return np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)


def seam_steps(texels, images, low, high, decoded, tree, cage):
    """Per map, in 8-bit levels, for spots a pixel either side of each UV seam: the mean step in the
    map, the sculpt's own step between those spots (rounded edge, grain), how far the two differ, how
    far they differ two pixels apart inside one chart, and what the seam adds to that."""
    mesh = low.data
    uv = mesh.uv_layers[UV_BAKE].data
    sides = {}
    for poly in mesh.polygons:
        loops = list(poly.loop_indices)
        centre = sum((uv[i].uv for i in loops), Vector((0, 0))) / 3
        for k in range(3):
            i, j = loops[k], loops[(k + 1) % 3]
            a, b = mesh.loops[i].vertex_index, mesh.loops[j].vertex_index
            ends = {a: uv[i].uv.copy(), b: uv[j].uv.copy()}
            sides.setdefault((min(a, b), max(a, b)), []).append((ends, centre))
    size = texels.size

    def sculpted(at):
        n = Vector(texels.normal[at]).normalized()
        _, normal, face, _ = tree.ray_cast(Vector(texels.position[at]) + n * cage[0], -n, cage[1])
        return None if face is None else (np.array(normal) / 2, colors[list(high.data.polygons[face].vertices)].mean(axis=0))

    colors = sculpt_colors(high)
    maps = (decoded / 2, image_array(images["Color"])[..., :3])  # object space: charts are turned
    rough = image_array(images["Roughness"])[..., 0]
    steps = {"Normal": [], "Color": [], "Roughness": []}
    for edge in mesh.edges:
        pair = sides.get(edge.key, [])
        if not edge.use_seam or len(pair) != 2:
            continue
        a, b = edge.key
        length = (mesh.vertices[a].co - mesh.vertices[b].co).length
        for t in np.linspace(0.1, 0.9, max(2, int(length * 40))):
            spots = []  # one side at 1 and 3 px in, then the other
            for ends, centre in pair:
                p = ends[a].lerp(ends[b], float(t))
                along = (ends[b] - ends[a]).normalized()
                inward = Vector((-along.y, along.x))
                if (centre - p).dot(inward) < 0:
                    inward.negate()
                for depth in (1, 3):
                    q = p * size + inward * depth
                    spots.append((min(size - 1, max(0, int(size - q.y))), min(size - 1, max(0, int(q.x)))))
            true = [sculpted(at) if texels.covered[at] else None for at in spots]
            if None in true:
                continue
            for name, pixels, own in zip(steps, maps, zip(*true)):
                error = [pixels[at] - value for at, value in zip(spots, own)]
                row = (pixels[spots[0]] - pixels[spots[2]], own[0] - own[2], error[0] - error[2])
                inside = (np.abs(error[0] - error[1]).mean() + np.abs(error[2] - error[3]).mean()) / 2
                steps[name].append([*(np.abs(v).mean() for v in row), inside])
            step = abs(rough[spots[0]] - rough[spots[2]])
            steps["Roughness"].append([step, 0.0, step, 0.0])  # held to the raw step
    out = {}
    for name, rows in steps.items():
        step, true, error, inside = np.mean(rows, axis=0) * 255
        out[name] = (step, true, error, inside, math.sqrt(max(error**2 - inside**2, 0)))
    return out


def ssim(a, b, mask):
    """Structural similarity (11 px Gaussian window, sigma 1.5) of two luminance images, averaged
    over the piece only: a shared empty background would flatter it."""
    k = np.exp(-(np.arange(-5, 6) ** 2) / (2 * 1.5**2))
    k /= k.sum()

    def blur(x):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (5, 5)
            padded = np.pad(x, pad, mode="edge")
            x = sum(w * np.take(padded, np.arange(i, i + x.shape[axis]), axis=axis) for i, w in enumerate(k))
        return x

    ma, mb = blur(a), blur(b)
    va, vb, cov = blur(a * a) - ma**2, blur(b * b) - mb**2, blur(a * b) - ma * mb
    c1, c2 = 0.01**2, 0.03**2
    value = ((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma**2 + mb**2 + c1) * (va + vb + c2))
    return float(value[mask].mean())


def check_fidelity(pairs):
    """T5: the same picture from the dense mesh and from the game mesh with its maps."""
    parts, passed = [], True
    for label, (dense, low) in pairs.items():
        a, b = (over_backdrop(p) @ (0.2126, 0.7152, 0.0722) for p in (dense, low))
        ma, mb = dense[..., 3] > 0.5, low[..., 3] > 0.5
        score, outline = ssim(a, b, ma | mb), float((ma & mb).sum() / (ma | mb).sum())
        passed &= score >= 0.85 and outline >= 0.95
        parts.append(f"{label} SSIM {score:.3f}, outline {outline:.3f}")
    return report("T5", passed, "; ".join(parts) + " (need 0.85 and 0.95)")


def check_density(texels, low, images):
    values = np.array(texels.density)
    ok = (values[:, 0] >= 96) & (values[:, 0] <= 160)
    share = float((values[:, 1] * ok).sum() / values[:, 1].sum() * 100)
    mean = float((values[:, 0] * values[:, 1]).sum() / values[:, 1].sum())
    maps = [m for m in ("Color", "Normal", "Roughness", "Metalness") if os.path.getsize(images[m].filepath_raw) and tuple(images[m].size) == (1024, 1024)]
    count = triangles(low)
    return report(
        "T6",
        share > 99.9 and len(maps) == 4 and count < 20000,
        f"{mean:.0f} px/stud mean, {values[:, 0].min():.0f}-{values[:, 0].max():.0f} by face, {share:.1f}% of area within 96-160; "
        f"maps {', '.join(maps)}; {count} triangles (cap 20000)",
    )
