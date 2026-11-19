"""Shared library for the AFTERGROWTH weapons and equipment kit (stylized realism, Roblox scale).

Every asset is modelled in studs around its mount point, gets one UV atlas and one PBR texture
set (Color, Normal, Roughness, Metalness) baked from procedural, wear-aware materials, and is
exported as FBX + glTF with `<Name>_Att` marker meshes that the Roblox importer turns into
Attachments. Axes follow the rest of the project: Blender -Y is forward (Roblox -Z), Z is up
(Roblox +Y), X is the character's right.

Wear is driven by two baked masks rather than painted noise: ambient occlusion (dirt and
oxidation collect in recesses) and an edge mask from the Bevel shader (finish rubs off the
convex edges a hand or a sling touches). Noise only breaks those up, so wear sits where use
would put it instead of being sprinkled over the surface.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

BLENDER_STUDIOLIGHTS = os.path.join(
    os.path.dirname(bpy.app.binary_path), f"{bpy.app.version[0]}.{bpy.app.version[1]}", "datafiles", "studiolights",
    "world",
)


# --------------------------------------------------------------------------------------------
# scene
# --------------------------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "NONE"
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "NONE"
        scene.cycles.device = "CPU"
    except Exception:
        pass
    return scene


def srgb(hex_or_tuple):
    """sRGB colour (hex string or 0-1 tuple) to linear RGBA."""
    if isinstance(hex_or_tuple, str):
        h = hex_or_tuple.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    else:
        c = list(hex_or_tuple)

    def lin(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return (lin(c[0]), lin(c[1]), lin(c[2]), 1.0)


# --------------------------------------------------------------------------------------------
# geometry
# --------------------------------------------------------------------------------------------

def matrix(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


class Part:
    """A modelled piece: a bmesh plus its material and how its edges are finished."""

    def __init__(self, name, bm, mat, bevel=0.006, segments=2, angle=35, group="Body"):
        self.name, self.bm, self.mat = name, bm, mat
        self.bevel, self.segments, self.angle, self.group = bevel, segments, angle, group


def to_object(part, collection):
    mesh = bpy.data.meshes.new(part.name)
    part.bm.to_mesh(mesh)
    part.bm.free()
    obj = bpy.data.objects.new(part.name, mesh)
    collection.objects.link(obj)
    obj["group"] = part.group
    obj.data.materials.append(part.mat)
    if part.bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(part.angle)
        mod.width = part.bevel
        mod.segments = part.segments
        mod.miter_outer = "MITER_ARC"
        mod.harden_normals = True
        mod.use_clamp_overlap = True
    for poly in mesh.polygons:
        poly.use_smooth = True
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    wn.weight = 50
    return obj


def apply_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def prism(profile, width, xc=0.0, taper=None, cuts=()):
    """Extrude a side profile [(u fwd, v up), ...] in studs across X (width), centred on xc.
    taper(u, v) -> width multiplier, for stocks and grips that swell or thin along their length."""
    bm = bmesh.new()
    left = [bm.verts.new((xc - width / 2, -u, v)) for u, v in profile]
    right = [bm.verts.new((xc + width / 2, -u, v)) for u, v in profile]
    n = len(profile)
    bm.faces.new(left)
    bm.faces.new(right[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((left[i], right[i], right[j], left[j]))
    for axis, value in cuts:
        # an edge loop at a grind line (axis "v", height) or across the length (axis "u"), so a taper
        # bends there instead of warping one big face
        co, no = ((0, 0, value), (0, 0, 1)) if axis == "v" else ((0, -value, 0), (0, 1, 0))
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    if taper:
        for v in bm.verts:
            u = -v.co.y
            k = taper(u, v.co.z)
            v.co.x = xc + (v.co.x - xc) * k
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def section_sweep(section, u0, u1, xc=0.0, vc=0.0, scale=None, steps=1):
    """Sweep a front-view cross-section [(x, v), ...] forward from u0 to u1.
    scale(t) -> (sx, sv) multiplies the section along the sweep (t 0..1)."""
    bm = bmesh.new()
    rings = []
    for s in range(steps + 1):
        t = s / steps
        u = u0 + (u1 - u0) * t
        sx, sv = scale(t) if scale else (1, 1)
        rings.append([bm.verts.new((xc + x * sx, -u, vc + v * sv)) for x, v in section])
    n = len(section)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def tube(u0, u1, r0, v=0.0, xc=0.0, r1=None, seg=16, caps=True):
    """A cylinder (or cone) along the forward axis."""
    bm = bmesh.new()
    r1 = r0 if r1 is None else r1
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=abs(u1 - u0))
    # create_cone runs along +Z from -depth/2 (radius1) to +depth/2 (radius2); +90 deg about X maps +Z to -Y (fwd)
    bmesh.ops.transform(bm, matrix=matrix((xc, -(u0 + u1) / 2, v), (math.radians(90), 0, 0)), verts=bm.verts)
    return bm


def cyl_x(r, length, u, v, xc=0.0, seg=12, r1=None):
    """A short cylinder across X (pins, rivets, swivel axles)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r1 is None else r1,
                          depth=length)
    bmesh.ops.transform(bm, matrix=matrix((xc, -u, v), (0, math.radians(90), 0)), verts=bm.verts)
    return bm


def rod(p0, p1, r, seg=10, r1=None, caps=True):
    """A cylinder between two Blender-space points (bent handles, struts)."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r, radius2=r if r1 is None else r1,
                          depth=d.length)
    q = d.to_track_quat("Z", "Y")
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return bm


def sphere(center, r, seg=12, rings=8, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bmesh.ops.transform(bm, matrix=matrix(center, (0, 0, 0), scale), verts=bm.verts)
    return bm


def box(size, center, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=matrix(center, rot, size), verts=bm.verts)
    return bm


def ring_x(r_outer, r_inner, thick, u, v, xc=0.0, seg=16):
    """A flat ring lying in the side plane (sling loops), thickness along X."""
    bm = bmesh.new()
    outer, inner = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for lst, r in ((outer, r_outer), (inner, r_inner)):
            lst.append((math.cos(a) * r, math.sin(a) * r))
    lo = [bm.verts.new((xc - thick / 2, -(u + x), v + y)) for x, y in outer]
    li = [bm.verts.new((xc - thick / 2, -(u + x), v + y)) for x, y in inner]
    ro = [bm.verts.new((xc + thick / 2, -(u + x), v + y)) for x, y in outer]
    ri = [bm.verts.new((xc + thick / 2, -(u + x), v + y)) for x, y in inner]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((lo[i], lo[j], li[j], li[i]))
        bm.faces.new((ro[j], ro[i], ri[i], ri[j]))
        bm.faces.new((lo[j], lo[i], ro[i], ro[j]))
        bm.faces.new((li[i], li[j], ri[j], ri[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def merge(*bms):
    out = bmesh.new()
    for b in bms:
        tmp = bpy.data.meshes.new("_tmp")
        b.to_mesh(tmp)
        out.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        b.free()
    return out


def quad_bez(p0, p1, p2, n):
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        pts.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
    return pts


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def boolean_cut(obj, cutter_bm, name="Cut"):
    mesh = bpy.data.meshes.new(name)
    cutter_bm.to_mesh(mesh)
    cutter_bm.free()
    # the cut walls take the target's material, not an empty slot
    mesh.materials.append(obj.data.materials[0])
    cutter = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(cutter)
    mod = obj.modifiers.new(name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.material_mode = "TRANSFER"
    mod.object = cutter
    # booleans run before the bevel so the cut edges get finished too
    _move_first(obj, name)
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    return cutter


def _move_first(obj, name):
    idx = obj.modifiers.find(name)
    obj.modifiers.move(idx, 0)


def tri_count(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in objs:
        m = o.evaluated_get(dg).to_mesh()
        m.calc_loop_triangles()
        total += len(m.loop_triangles)
        o.evaluated_get(dg).to_mesh_clear()
    return total


def ribbon(points, width, thick, side=(1.0, 0.0, 0.0), closed=False, twist=None):
    """A flat strap along a 3D path (webbing, belts, bands). `side` is the direction the strap's
    width lies along (a vector, or a function of the point index returning one); the thickness
    is across both. Carries a StrapUV attribute (x = studs along, y = 0..1 across) for the weave
    and stitching in recipe_canvas."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new("StrapUV")
    pts = [Vector(p) for p in points]
    n = len(pts)
    along = [0.0]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1] + (b - a).length)
    rows = []
    for i, p in enumerate(pts):
        if closed:
            a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        else:
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        t = (b - a).normalized()
        sd = Vector(side(i) if callable(side) else side)
        sd = (sd - t * sd.dot(t)).normalized()
        nrm = t.cross(sd).normalized()
        ring = []
        for k, (ws, ts) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            v = bm.verts.new(p + sd * ws * width / 2 + nrm * ts * thick / 2)
            v[layer] = (along[i], 0.0 if ws < 0 else 1.0, 0.0)
            ring.append(v)
        rows.append(ring)
    pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else [])
    for r0, r1 in pairs:
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
    if not closed:
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rect_frame(w, h, bar, thick, center, rot=(0, 0, 0), cross=True):
    """A buckle: a rectangular frame (w wide, h tall, bars `bar` thick, `thick` deep) in the
    plane of X and Z before `rot`, with an optional centre bar."""
    parts = [
        box((w, thick, bar), (0, 0, h / 2 - bar / 2)),
        box((w, thick, bar), (0, 0, -h / 2 + bar / 2)),
        box((bar, thick, h), (w / 2 - bar / 2, 0, 0)),
        box((bar, thick, h), (-w / 2 + bar / 2, 0, 0)),
    ]
    if cross:
        parts.append(box((bar * 0.8, thick, h), (0, 0, 0)))
    bm = merge(*parts)
    bmesh.ops.transform(bm, matrix=matrix(center, rot), verts=bm.verts)
    return bm


def pillow_box(lo, hi, cuts=6, bulge=(0.04, 0.04, 0.04), taper_top=None, wrinkle=0.0, seed=0.0):
    """A stuffed fabric box between corners lo and hi: every face bows outward, most in its middle
    (bulge per axis: how far the X, Y and Z facing faces bow). taper_top=(axis_index, k) narrows
    that axis toward the top. A little noise wrinkles it."""
    from mathutils import noise as mnoise
    lo, hi = Vector(lo), Vector(hi)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        q = v.co.copy()  # -1..1 box
        d = Vector((0, 0, 0))
        for ax in range(3):
            if abs(abs(q[ax]) - 1) < 1e-4:
                others = [o for o in range(3) if o != ax]
                f = (1 - q[others[0]] ** 2) * (1 - q[others[1]] ** 2)
                d[ax] += (1 if q[ax] > 0 else -1) * bulge[ax] * f
        p = Vector((c.x + q.x * h.x, c.y + q.y * h.y, c.z + q.z * h.z)) + d
        if taper_top:
            ax, k = taper_top
            t = (q.z + 1) / 2
            p[ax] = c[ax] + (p[ax] - c[ax]) * (1 - (1 - k) * t)
        if wrinkle > 0:
            n = mnoise.noise(Vector((p.x * 7 + seed, p.y * 7, p.z * 5)))
            p += Vector(q).normalized() * n * wrinkle
        v.co = p
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def strap(u0, v0, u1, v1, xc, width=0.1, thick=0.012, sag=0.42, seg=40):
    """A canvas strap hanging between two side loops: a catenary-ish curve in the side plane, flat
    face to the side, with a StrapUV attribute (x = studs along, y = 0..1 across) for the weave."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new("StrapUV")
    pts = []
    for i in range(seg + 1):
        s = i / seg
        u = u0 + (u1 - u0) * s
        v = v0 + (v1 - v0) * s - sag * 4 * s * (1 - s) * (1 - 0.25 * s)
        pts.append(Vector((u, v)))
    along = [0.0]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1] + (b - a).length)
    rows = []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, seg)]
        t = (b - a).normalized()
        nrm = Vector((-t.y, t.x))
        ring = []
        for side, across in ((-1, 0.0), (1, 1.0)):
            q = p + nrm * side * width / 2
            for dx in (-thick / 2, thick / 2):
                ring.append((bm.verts.new((xc + dx, -q.x, q.y)), along[i], across))
        rows.append(ring)
    # ring order: [0] -side,-x  [1] -side,+x  [2] +side,-x  [3] +side,+x
    order = [0, 2, 3, 1]
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(4):
            a, b = order[k], order[(k + 1) % 4]
            bm.faces.new((r0[a][0], r0[b][0], r1[b][0], r1[a][0]))
    bm.faces.new([rows[0][k][0] for k in order])
    bm.faces.new([rows[-1][k][0] for k in order[::-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for row in rows:
        for vert, al, ac in row:
            vert[layer] = (al, ac, 0.0)
    return bm


# --------------------------------------------------------------------------------------------
# node building
# --------------------------------------------------------------------------------------------

class NB:
    """Tiny shader-node builder: sockets by name or identifier, values or sockets as inputs."""

    def __init__(self, mat):
        self.mat = mat
        self.t = mat.node_tree
        self.t.nodes.clear()
        self.x = 0

    def node(self, kind, inputs=None, **props):
        n = self.t.nodes.new(kind)
        n.location = (self.x, 0)
        self.x += 30
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.set(n, k, v)
        return n

    def sock(self, n, key, outputs=False):
        coll = n.outputs if outputs else n.inputs
        for s in coll:
            if s.identifier == key:
                return s
        for s in coll:
            if s.name == key and s.enabled:
                return s
        if isinstance(key, int):
            return coll[key]
        raise KeyError(f"{n.bl_idname} has no socket {key}")

    def set(self, n, key, v):
        s = self.sock(n, key)
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        else:
            s.default_value = v

    def out(self, n, key=0):
        if isinstance(key, int):
            return [s for s in n.outputs if s.enabled][key]
        return self.sock(n, key, outputs=True)

    # --- helpers
    def math(self, op, a, b=0.0, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.set(n, 0, a) if not isinstance(a, bpy.types.NodeSocket) else self.t.links.new(a, n.inputs[0])
        if isinstance(b, bpy.types.NodeSocket):
            self.t.links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = b
        return n.outputs[0]

    def vmath(self, op, a, b=(0, 0, 0)):
        n = self.node("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def maprange(self, v, a, b, c=0.0, d=1.0, clamp=True):
        n = self.node("ShaderNodeMapRange", clamp=clamp)
        self.set(n, "Value", v)
        n.inputs["From Min"].default_value = a
        n.inputs["From Max"].default_value = b
        n.inputs["To Min"].default_value = c
        n.inputs["To Max"].default_value = d
        return n.outputs["Result"]

    def noise(self, vec, scale, detail=3.0, rough=0.5, dist=0.0, lac=2.0, color=False):
        n = self.node("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough,
                                             "Distortion": dist, "Lacunarity": lac})
        return n.outputs["Color" if color else "Fac"]

    def voronoi(self, vec, scale, feature="F1", out="Distance", rand=1.0):
        n = self.node("ShaderNodeTexVoronoi", {"Vector": vec, "Scale": scale, "Randomness": rand}, feature=feature)
        return n.outputs[out]

    def wave(self, vec, scale, kind="BANDS", direction="X", rings="SPHERICAL", dist=0.0, detail=2.0, dscale=1.0,
             drough=0.5, profile="SIN", phase=0.0):
        n = self.node("ShaderNodeTexWave", {"Vector": vec, "Scale": scale, "Distortion": dist, "Detail": detail,
                                            "Detail Scale": dscale, "Detail Roughness": drough, "Phase Offset": phase},
                      wave_type=kind, wave_profile=profile)
        if kind == "BANDS":
            n.bands_direction = direction
        else:
            n.rings_direction = rings
        return n.outputs["Color"]

    def mix(self, fac, a, b, kind="RGBA"):
        n = self.node("ShaderNodeMix", data_type=kind, clamp_factor=True)
        suffix = {"RGBA": "Color", "FLOAT": "Float", "VECTOR": "Vector"}[kind]
        self.set(n, "Factor_Float" if kind != "VECTOR" else "Factor_Float", fac)
        self.set(n, f"A_{suffix}", a)
        self.set(n, f"B_{suffix}", b)
        return self.sock(n, f"Result_{suffix}", outputs=True)

    def mixf(self, fac, a, b):
        return self.mix(fac, a, b, "FLOAT")

    def ramp(self, fac, stops, interp="LINEAR"):
        n = self.node("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = interp
        while len(cr.elements) > len(stops):
            cr.elements.remove(cr.elements[-1])
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for el, (pos, col) in zip(cr.elements, stops):
            el.position = pos
            el.color = col if len(col) == 4 else (*col, 1)
        self.set(n, "Fac", fac)
        return n.outputs["Color"], n.outputs["Alpha"]

    def bw(self, color):
        n = self.node("ShaderNodeRGBToBW")
        self.set(n, "Color", color)
        return n.outputs[0]

    def scale_vec(self, vec, s):
        return self.vmath("MULTIPLY", vec, s)

    def add_vec(self, vec, o):
        return self.vmath("ADD", vec, o)


# --------------------------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------------------------

MASK_IMAGE = "Masks"  # R = ambient occlusion, G = convex/concave edge
MASK_SIZE = 1024


def mask_image():
    """The shared mask image; created once so every material keeps pointing at it."""
    if MASK_IMAGE not in bpy.data.images:
        img = bpy.data.images.new(MASK_IMAGE, MASK_SIZE, MASK_SIZE, alpha=False, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
    return bpy.data.images[MASK_IMAGE]


def mask_material():
    mat = bpy.data.materials.new("_MaskBake")
    nb = NB(mat)
    out = nb.node("ShaderNodeOutputMaterial")
    ao = nb.node("ShaderNodeAmbientOcclusion", {"Distance": 0.07}, samples=16, only_local=False)
    bev = nb.node("ShaderNodeBevel", {"Radius": 0.014}, samples=8)
    geo = nb.node("ShaderNodeNewGeometry")
    dot = nb.vmath("DOT_PRODUCT", nb.out(bev, "Normal"), nb.sock(geo, "True Normal", outputs=True))
    edge = nb.maprange(dot, 0.993, 0.9)
    comb = nb.node("ShaderNodeCombineColor")
    nb.set(comb, "Red", nb.sock(ao, "AO", outputs=True))
    nb.set(comb, "Green", edge)
    nb.set(comb, "Blue", 0.0)
    em = nb.node("ShaderNodeEmission", {"Color": nb.out(comb, 0), "Strength": 1.0})
    nb.t.links.new(em.outputs[0], out.inputs[0])
    tex = nb.node("ShaderNodeTexImage")
    tex.image = mask_image()
    nb.t.nodes.active = tex
    return mat


class Surface:
    """What a material recipe hands back: sockets for each PBR channel."""

    def __init__(self, color, rough, metal, height, height_scale=1.0):
        self.color, self.rough, self.metal, self.height, self.height_scale = color, rough, metal, height, height_scale


def _common(nb, uv_name="UVMap"):
    """Object-space coords plus the baked masks, shared by every recipe."""
    tc = nb.node("ShaderNodeTexCoord")
    obj = nb.out(tc, "Object")
    uv = nb.node("ShaderNodeUVMap", uv_map=uv_name)
    masks = nb.node("ShaderNodeTexImage", {"Vector": nb.out(uv, 0)}, interpolation="Linear")
    masks.image = mask_image()
    sep = nb.node("ShaderNodeSeparateColor", {"Color": nb.out(masks, "Color")})
    ao = nb.out(sep, "Red")
    edge = nb.out(sep, "Green")
    convex = nb.math("MULTIPLY", edge, nb.maprange(ao, 0.72, 0.92))  # an edge that is not in a recess
    cavity = nb.maprange(ao, 0.92, 0.45)  # 0 open, 1 deep in a recess
    return obj, ao, edge, convex, cavity


def recipe_steel(nb, base="#2c2f35", tint="#383c43", wear="#8f9295", rough=(0.34, 0.5), wear_amt=1.0, soot=None,
                 metal_amt=0.9, band=None, oxid_amt=0.5):
    """Blued / blackened steel: dark grey-blue and slightly reflective, the finish rubbed through to
    bright steel along the edges a hand or sling touches, lighter worn patches on high spots, dust
    and a little brown oxidation in recesses, faint handling smudges. Fine scratches live mostly in
    the roughness so they catch light without speckling the colour."""
    obj, ao, edge, convex, cavity = _common(nb)
    big = nb.noise(obj, 2.2, 4, 0.55)
    col = nb.mix(nb.maprange(big, 0.3, 0.75), srgb(base), srgb(tint))
    # long fine scratches mostly along the gun's length (roughness, a hint of colour)
    sc1 = nb.noise(nb.scale_vec(obj, (26, 1.2, 26)), 6, 2, 0.4)
    scratch = nb.maprange(sc1, 0.735, 0.765)
    scratch = nb.math("MULTIPLY", scratch, nb.maprange(nb.noise(obj, 4, 2), 0.5, 0.68))
    # rubbed edges, and a softer, wider rub around them
    brk = nb.noise(obj, 24, 5, 0.6)
    patchy = nb.maprange(nb.noise(obj, 5, 3, 0.5), 0.42, 0.62)  # which stretches of edge are worn at all
    brk = nb.math("MULTIPLY", brk, patchy)
    wearm = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.3, 1.6)), 0.5 / wear_amt, 0.72 / wear_amt)
    halo = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.3, 1.3)), 0.25, 0.6)
    col = nb.mix(nb.math("MULTIPLY", halo, 0.35), col, srgb("#4a4e55"))
    # bluing is never even: faint warm/cool mottling across a part
    mottle = nb.maprange(nb.noise(obj, 7, 4, 0.6), 0.35, 0.75)
    col = nb.mix(nb.math("MULTIPLY", mottle, 0.3), col, srgb("#3b3733"))
    patches = nb.maprange(nb.noise(obj, 1.6, 3, 0.5), 0.55, 0.8)
    col = nb.mix(nb.math("MULTIPLY", patches, 0.22), col, srgb("#565a61"))
    col = nb.mix(wearm, col, srgb(wear))
    col = nb.mix(nb.math("MULTIPLY", scratch, 0.25), col, srgb("#5a5d62"))
    # dirt and oxidation in recesses
    dn = nb.noise(obj, 10, 4, 0.6)
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(dn, 0.5, 1.4)), 0.3, 0.8)
    oxid = nb.math("MULTIPLY", dirt, nb.maprange(nb.noise(obj, 14, 3), 0.55, 0.7))
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.7), col, srgb("#3a342c"))
    col = nb.mix(nb.math("MULTIPLY", oxid, oxid_amt), col, srgb("#5a3a24"))
    metal = nb.mixf(nb.math("MULTIPLY", dirt, 0.9), metal_amt, 0.0)
    metal = nb.mixf(wearm, metal, 1.0)
    smudge = nb.noise(obj, 3.5, 3, 0.6)
    r = nb.maprange(smudge, 0.3, 0.7, rough[0], rough[1])
    r = nb.mixf(nb.math("MULTIPLY", scratch, 0.7), r, 0.22)
    r = nb.mixf(wearm, r, 0.26)
    r = nb.mixf(dirt, r, 0.86)
    height = nb.math("SUBTRACT", nb.math("MULTIPLY", nb.noise(obj, 70, 2, 0.5), 0.04),
                     nb.math("MULTIPLY", scratch, 0.25))
    if band is not None:
        # a sharpened edge: below object height band[0] fading in by band[1], polished brighter
        bz = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
        bm = nb.maprange(nb.out(bz, "Z"), band[0], band[1])
        bm = nb.math("MULTIPLY", bm, nb.mixf(nb.noise(obj, 30, 3), 0.75, 1.0))
        col = nb.mix(bm, col, srgb(band[2]))
        r = nb.mixf(bm, r, 0.22)
        # long grinding marks along the blade
        gm = nb.noise(nb.scale_vec(obj, (60, 0.8, 60)), 4, 2, 0.4)
        r = nb.mixf(nb.math("MULTIPLY", nb.maprange(gm, 0.4, 0.7), 0.35), r, rough[1] + 0.12)
    if soot is not None:
        # carbon from firing, darkest at the muzzle end (soot = (y_start, y_end) in Blender Y)
        sy = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
        s = nb.maprange(nb.out(sy, "Y"), soot[0], soot[1])
        s = nb.math("MULTIPLY", s, nb.mixf(nb.noise(obj, 12, 3), 0.6, 1.0))
        col = nb.mix(nb.math("MULTIPLY", s, 0.75), col, srgb("#141312"))
        r = nb.mixf(s, r, 0.72)
        metal = nb.mixf(s, metal, 0.3)
    return Surface(col, r, metal, height, 0.002)


def recipe_parkerized(nb):
    return recipe_steel(nb, base="#393b3f", tint="#43464a", wear="#9a9c9e", rough=(0.5, 0.64), metal_amt=0.75)


def recipe_wood(nb, light="#7e3f1c", dark="#24100a", lacquer=0.42, offset=(0.0, 0.0, 0.0), ring_scale=12.0):
    """Varnished birch/beech furniture. The grain is irregular streaks running along the gun (varying
    width and darkness, not even stripes), with faint wavy growth lines over them and a broad drift
    of colour through the blank. Lacquer is rubbed back to paler wood on the edges, with a few chips
    and dents, grime in the recesses, and darker, glossier wood where hands hold."""
    obj, ao, edge, convex, cavity = _common(nb)
    o = nb.add_vec(obj, offset)
    warp = nb.noise(nb.scale_vec(o, (1.5, 0.25, 1.5)), 2.0, 3, 0.5, color=True)
    wobble = nb.vmath("MULTIPLY", nb.vmath("SUBTRACT", warp, (0.5, 0.5, 0.5)), (0.06, 0.0, 0.06))
    ow = nb.vmath("ADD", o, wobble)
    streaks = nb.noise(nb.scale_vec(ow, (22, 0.5, 22)), 2.0, 6, 0.62)  # the main grain: irregular streaks
    streaks2 = nb.noise(nb.scale_vec(ow, (70, 1.4, 70)), 1.5, 4, 0.6)  # finer streaks inside them
    rings = nb.bw(nb.wave(nb.add_vec(nb.scale_vec(ow, (1.0, 0.05, 1.0)), (0.9, 0.0, 0.7)), ring_scale, kind="RINGS",
                          rings="SPHERICAL", dist=7.0, detail=3, dscale=1.5, drough=0.6, profile="SIN"))
    figure = nb.noise(nb.scale_vec(o, (2.5, 0.35, 2.5)), 2.0, 4, 0.6)
    tone = nb.maprange(streaks, 0.3, 0.72, 0.62, 1.0)
    tone = nb.math("MULTIPLY", tone, nb.maprange(streaks2, 0.3, 0.7, 0.86, 1.05))
    tone = nb.math("MULTIPLY", tone, nb.maprange(nb.math("POWER", rings, 2.0), 0.0, 1.0, 0.9, 1.02))
    tone = nb.math("MULTIPLY", tone, nb.maprange(figure, 0.3, 0.72, 0.78, 1.08))
    t = nb.maprange(tone, 0.45, 1.05)
    col, _ = nb.ramp(t, [(0.0, srgb(dark)), (0.45, srgb("#45200e")), (0.75, srgb("#5f2c13")), (1.0, srgb(light))])
    # rubbed and chipped edges
    brk = nb.noise(obj, 22, 5, 0.6)
    rub = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.5, 1.4)), 0.3, 0.6)
    chip = nb.maprange(nb.math("MULTIPLY", convex, nb.noise(obj, 40, 2, 0.4)), 0.4, 0.44)
    col = nb.mix(nb.math("MULTIPLY", rub, 0.45), col, srgb("#8e5c38"))
    col = nb.mix(nb.math("MULTIPLY", chip, 0.8), col, srgb("#a87c52"))
    # grime and handling
    dn = nb.noise(obj, 8, 4, 0.6)
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(dn, 0.5, 1.4)), 0.3, 0.8)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.75), col, srgb("#1e140d"))
    handling = nb.maprange(nb.noise(obj, 3, 2), 0.45, 0.8)
    col = nb.mix(nb.math("MULTIPLY", handling, 0.3), col, srgb("#220e06"))
    r = nb.maprange(streaks2, 0.3, 0.7, lacquer - 0.05, lacquer + 0.07)
    r = nb.mixf(nb.math("MULTIPLY", handling, 0.5), r, lacquer - 0.12)
    r = nb.mixf(rub, r, 0.66)
    r = nb.mixf(chip, r, 0.8)
    r = nb.mixf(dirt, r, 0.86)
    height = nb.math("ADD", nb.math("MULTIPLY", streaks, 0.1), nb.math("MULTIPLY", streaks2, 0.1))
    height = nb.math("SUBTRACT", height, nb.math("MULTIPLY", chip, 0.9))
    dents = nb.maprange(nb.voronoi(obj, 26), 0.0, 0.05, 1.0, 0.0)
    height = nb.math("SUBTRACT", height, nb.math("MULTIPLY", dents, nb.maprange(nb.noise(obj, 6, 2), 0.58, 0.66)))
    return Surface(col, r, 0.0, height, 0.0025)


def recipe_bakelite(nb, base="#3a140c", light="#4f1f10", checker=0.0):
    """Moulded phenolic (the reddish-brown grip): faint swirl in the resin, glossy where handled,
    dull and grimy in recesses, edges polished lighter. checker > 0 moulds a diamond checkering of
    that many diamonds per stud into side-facing panels (pistol grips)."""
    obj, ao, edge, convex, cavity = _common(nb)
    if checker > 0:
        sep = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
        y, z = nb.out(sep, "Y"), nb.out(sep, "Z")
        f = math.pi * checker
        d1 = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", nb.math("ADD", y, z), f)))
        d2 = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", nb.math("SUBTRACT", y, z), f)))
        pyramids = nb.math("MULTIPLY", d1, d2)
        surf = recipe_bakelite(nb, base, light, 0.0)
        surf.color = nb.mix(nb.maprange(pyramids, 0.25, 0.0), surf.color, srgb("#140806"))
        surf.rough = nb.mixf(nb.maprange(pyramids, 0.3, 0.0), surf.rough, 0.7)
        surf.height = nb.math("ADD", nb.math("MULTIPLY", surf.height, 0.3), nb.math("MULTIPLY", pyramids, 1.2))
        return surf
    swirl = nb.noise(nb.scale_vec(obj, (1, 1, 3)), 6, 6, 0.65, dist=1.5)
    col = nb.mix(nb.maprange(swirl, 0.35, 0.7), srgb(base), srgb(light))
    col = nb.mix(nb.math("MULTIPLY", nb.maprange(nb.noise(obj, 12, 3), 0.55, 0.75), 0.5), col, srgb("#240b06"))
    brk = nb.noise(obj, 30, 4)
    rub = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.4, 1.4)), 0.5, 0.75)
    col = nb.mix(nb.math("MULTIPLY", rub, 0.35), col, srgb("#6e3824"))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(nb.noise(obj, 12, 3), 0.4, 1.4)), 0.3, 0.85)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.8), col, srgb("#1a0f0b"))
    r = nb.maprange(nb.noise(obj, 5, 2), 0.3, 0.7, 0.32, 0.48)
    r = nb.mixf(dirt, r, 0.85)
    stipple = nb.voronoi(nb.scale_vec(obj, (1, 1, 1)), 120)
    height = nb.math("MULTIPLY", stipple, 0.12)
    return Surface(col, r, 0.0, height, 0.002)


def recipe_paint(nb, base="#141517", steel="#8a8c8e"):
    """Enamel over pressed steel (magazines): satin black, scuffed lighter where it rubs in pouches,
    chipped through to steel on the edges and ribs, dust in the recesses."""
    obj, ao, edge, convex, cavity = _common(nb)
    col = nb.mix(nb.maprange(nb.noise(obj, 3, 3), 0.3, 0.7), srgb(base), srgb("#1c1e21"))
    brk = nb.math("MULTIPLY", nb.noise(obj, 30, 5, 0.6), nb.maprange(nb.noise(obj, 5, 3), 0.42, 0.62))
    chip = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.3, 1.7)), 0.55, 0.65)
    rubm = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.4, 1.2)), 0.12, 0.35)
    scuff = nb.math("MULTIPLY", nb.maprange(nb.noise(nb.scale_vec(obj, (14, 3, 2)), 5, 3), 0.62, 0.75), 0.5)
    col = nb.mix(nb.math("MAXIMUM", nb.math("MULTIPLY", rubm, 0.5), scuff), col, srgb("#45474b"))
    col = nb.mix(chip, col, srgb(steel))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(nb.noise(obj, 10, 3), 0.5, 1.4)), 0.3, 0.8)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.75), col, srgb("#3a342b"))
    metal = nb.mixf(chip, 0.0, 1.0)
    r = nb.maprange(nb.noise(obj, 5, 2), 0.3, 0.7, 0.55, 0.66)
    r = nb.mixf(nb.math("MULTIPLY", rubm, 0.6), r, 0.45)
    r = nb.mixf(chip, r, 0.32)
    r = nb.mixf(dirt, r, 0.88)
    height = nb.math("SUBTRACT", nb.math("MULTIPLY", nb.noise(obj, 60, 2), 0.05), nb.math("MULTIPLY", chip, 0.5))
    return Surface(col, r, metal, height, 0.002)


def recipe_tape(nb, base="#4a4836", dark="#2a291f", turns=9.0):
    """Cloth tape wound round a handle lying along Y through the object origin: a helical seam where
    each turn overlaps the last, a fine weave, sweat-darkened where the palm sits, frayed lighter edges."""
    obj, ao, edge, convex, cavity = _common(nb)
    sep = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
    x, y, z = nb.out(sep, "X"), nb.out(sep, "Y"), nb.out(sep, "Z")
    ang = nb.math("DIVIDE", nb.math("ARCTAN2", z, x), 2 * math.pi)
    phase = nb.math("ADD", nb.math("MULTIPLY", y, turns), ang)
    f = nb.math("FRACT", phase)
    seam = nb.maprange(nb.math("MINIMUM", f, nb.math("SUBTRACT", 1.0, f)), 0.07, 0.0)
    w1 = nb.math("SINE", nb.math("MULTIPLY", y, 2 * math.pi * 130))
    w2 = nb.math("SINE", nb.math("MULTIPLY", ang, 2 * math.pi * 60))
    weave = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("ADD", w1, 1), nb.math("ADD", w2, 1)), 0.25)
    col = nb.mix(nb.maprange(nb.noise(obj, 9, 4), 0.3, 0.75), srgb(dark), srgb(base))
    col = nb.mix(nb.math("MULTIPLY", weave, 0.1), col, srgb("#5a5844"))
    col = nb.mix(nb.math("MULTIPLY", seam, 0.7), col, srgb("#1c1b15"))
    fray = nb.math("MULTIPLY", nb.maprange(f, 0.88, 0.97), nb.maprange(nb.noise(obj, 40, 3), 0.45, 0.6))
    col = nb.mix(nb.math("MULTIPLY", fray, 0.5), col, srgb("#7a7660"))
    sweat = nb.maprange(nb.noise(obj, 4, 3), 0.45, 0.75)
    col = nb.mix(nb.math("MULTIPLY", sweat, 0.45), col, srgb("#211c14"))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.noise(obj, 8, 3)), 0.25, 0.6)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.6), col, srgb("#1a1610"))
    r = nb.maprange(weave, 0.0, 1.0, 0.8, 0.95)
    r = nb.mixf(nb.math("MULTIPLY", sweat, 0.4), r, 0.62)
    height = nb.math("SUBTRACT", nb.math("MULTIPLY", weave, 0.1), seam)
    return Surface(col, r, 0.0, height, 0.003)


def recipe_canvas(nb, base="#5d5c3d", dark="#3c3b27"):
    """Cotton webbing: a visible weave, edge stitching (from the strap UV), dirt and sun fading."""
    obj, ao, edge, convex, cavity = _common(nb)
    attr = nb.node("ShaderNodeAttribute", attribute_name="StrapUV", attribute_type="GEOMETRY")
    suv = nb.out(attr, "Vector")
    sep = nb.node("ShaderNodeSeparateXYZ", {"Vector": suv})
    along, across = nb.out(sep, "X"), nb.out(sep, "Y")
    w1 = nb.math("SINE", nb.math("MULTIPLY", along, 2 * math.pi * 70))
    w2 = nb.math("SINE", nb.math("MULTIPLY", across, 2 * math.pi * 7))
    weave = nb.math("MULTIPLY", nb.math("ADD", w1, 1), nb.math("ADD", w2, 1))
    weave = nb.math("MULTIPLY", weave, 0.25)
    # two stitch rows near the strap edges, dashed
    d1 = nb.math("ABSOLUTE", nb.math("SUBTRACT", across, 0.12))
    d2 = nb.math("ABSOLUTE", nb.math("SUBTRACT", across, 0.88))
    row = nb.maprange(nb.math("MINIMUM", d1, d2), 0.04, 0.022)
    dash = nb.maprange(nb.math("SINE", nb.math("MULTIPLY", along, 2 * math.pi * 28)), -0.2, 0.3)
    stitch = nb.math("MULTIPLY", row, dash)
    col = nb.mix(nb.maprange(nb.noise(obj, 5, 4), 0.3, 0.75), srgb(dark), srgb(base))
    col = nb.mix(nb.math("MULTIPLY", weave, 0.2), col, srgb("#5c5c40"))
    col = nb.mix(nb.math("MULTIPLY", stitch, 0.55), col, srgb("#45432d"))
    dirt = nb.maprange(nb.math("MULTIPLY", nb.noise(obj, 6, 4), nb.math("ADD", cavity, 0.6)), 0.45, 0.8)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.6), col, srgb("#2a241b"))
    r = nb.maprange(weave, 0.0, 1.0, 0.82, 0.95)
    height = nb.math("ADD", nb.math("MULTIPLY", weave, 0.35), nb.math("MULTIPLY", stitch, 0.8))
    return Surface(col, r, 0.0, height, 0.0025)


def _triplanar_weave(nb, obj, freq):
    """A plain weave on any face, blended by which way the surface faces."""
    geo = nb.node("ShaderNodeNewGeometry")
    nsep = nb.node("ShaderNodeSeparateXYZ", {"Vector": nb.out(geo, "Normal")})
    psep = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
    x, y, z = nb.out(psep, "X"), nb.out(psep, "Y"), nb.out(psep, "Z")
    f = 2 * math.pi * freq

    def plane(a, b):
        return nb.math("MULTIPLY", nb.math("SINE", nb.math("MULTIPLY", a, f)),
                       nb.math("SINE", nb.math("MULTIPLY", b, f)))

    total = None
    weights = []
    for comp, pa in (("X", (y, z)), ("Y", (x, z)), ("Z", (x, y))):
        w = nb.math("POWER", nb.math("ABSOLUTE", nb.out(nsep, comp)), 4.0)
        weights.append(w)
        term = nb.math("MULTIPLY", plane(*pa), w)
        total = term if total is None else nb.math("ADD", total, term)
    wsum = nb.math("ADD", nb.math("ADD", weights[0], weights[1]), weights[2])
    weave = nb.math("DIVIDE", total, nb.math("MAXIMUM", wsum, 0.001))
    return nb.maprange(weave, -1.0, 1.0, 0.0, 1.0), nb.out(nsep, "Z")


def recipe_fabric(nb, base="#56563a", dark="#3d3d28", bleach="#77735a", mud="#3b3024", weave=85.0, bottom=-0.8,
                  mud_amt=0.6):
    """Heavy canvas for packs and pouches: a plain weave on every face, faded paler where the sun
    hits the top, mud and grime working up from the bottom, scuffed and fuzzy on the edges, dark
    in the creases, the odd stain."""
    obj, ao, edge, convex, cavity = _common(nb)
    wv, nz = _triplanar_weave(nb, obj, weave)
    col = nb.mix(nb.maprange(nb.noise(obj, 2.5, 4, 0.6), 0.3, 0.75), srgb(dark), srgb(base))
    col = nb.mix(nb.math("MULTIPLY", wv, 0.03), col, srgb("#6a6a4a"))
    # slubs: thicker, lighter threads running both ways through the cloth
    slub = nb.math("MAXIMUM", nb.maprange(nb.noise(nb.scale_vec(obj, (1, 1, 30)), 6, 3), 0.6, 0.72),
                   nb.maprange(nb.noise(nb.scale_vec(obj, (30, 1, 1)), 6, 3), 0.6, 0.72))
    col = nb.mix(nb.math("MULTIPLY", slub, 0.14), col, srgb("#706e52"))
    sun = nb.math("MULTIPLY", nb.maprange(nz, 0.3, 0.9), nb.maprange(nb.noise(obj, 3, 3), 0.3, 0.7, 0.4, 0.8))
    col = nb.mix(sun, col, srgb(bleach))
    sep = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
    low = nb.maprange(nb.out(sep, "Z"), bottom + 0.45, bottom)
    mudm = nb.math("MULTIPLY", low, nb.maprange(nb.noise(obj, 5, 5, 0.65), 0.35, 0.65))
    col = nb.mix(nb.math("MULTIPLY", mudm, mud_amt), col, srgb(mud))
    rub = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(nb.noise(obj, 20, 4), 0.5, 1.4)), 0.35, 0.7)
    col = nb.mix(nb.math("MULTIPLY", rub, 0.5), col, srgb("#8a876c"))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(nb.noise(obj, 8, 3), 0.5, 1.4)), 0.25, 0.75)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.7), col, srgb("#22201a"))
    stain = nb.math("MULTIPLY", nb.maprange(nb.noise(obj, 1.8, 3, 0.5), 0.62, 0.7), 0.35)
    col = nb.mix(stain, col, srgb("#2e2a20"))
    r = nb.maprange(wv, 0.0, 1.0, 0.86, 0.96)
    r = nb.mixf(nb.math("MULTIPLY", mudm, 0.5), r, 0.75)
    # creases: thin ridges where the stuffed cloth folds, mostly running across the pack
    # broad, soft folds (long and mostly horizontal), in the shading only: thin dark lines read
    # as cracks, not cloth
    cn = nb.noise(nb.scale_vec(obj, (1.6, 1.6, 0.5)), 2, 2, 0.4)
    crease = nb.maprange(nb.math("ABSOLUTE", nb.math("SUBTRACT", cn, 0.5)), 0.1, 0.0)
    crease = nb.math("POWER", crease, 2.0)
    crease = nb.math("MULTIPLY", crease, nb.maprange(nb.noise(obj, 1.5, 2), 0.42, 0.62))
    col = nb.mix(nb.math("MULTIPLY", crease, 0.08), col, srgb("#2c2c1f"))
    height = nb.math("ADD", nb.math("MULTIPLY", wv, 0.08), nb.math("MULTIPLY", nb.noise(obj, 30, 3), 0.3))
    height = nb.math("ADD", height, nb.math("MULTIPLY", slub, 0.25))
    height = nb.math("SUBTRACT", height, nb.math("MULTIPLY", crease, 0.9))
    return Surface(col, r, 0.0, height, 0.0025)


def recipe_leather(nb, base="#4a2e1a", dark="#2a170c", light="#7a5232"):
    """Oiled leather: mottled brown, fine creases, darker burnished edges that rub through lighter
    in places, dull where dirty."""
    obj, ao, edge, convex, cavity = _common(nb)
    col = nb.mix(nb.maprange(nb.noise(obj, 6, 5, 0.6), 0.3, 0.75), srgb(dark), srgb(base))
    crease = nb.maprange(nb.noise(nb.scale_vec(obj, (30, 30, 8)), 4, 4, 0.6), 0.48, 0.52)
    crease = nb.math("SUBTRACT", 1.0, nb.math("ABSOLUTE", nb.math("SUBTRACT", nb.math("MULTIPLY", crease, 2), 1)))
    col = nb.mix(nb.math("MULTIPLY", crease, 0.35), col, srgb(dark))
    rub = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(nb.noise(obj, 25, 4), 0.4, 1.5)), 0.45, 0.7)
    col = nb.mix(nb.math("MULTIPLY", rub, 0.6), col, srgb(light))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.noise(obj, 9, 3)), 0.25, 0.65)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.6), col, srgb("#1a120c"))
    r = nb.maprange(nb.noise(obj, 5, 3), 0.3, 0.7, 0.5, 0.7)
    r = nb.mixf(rub, r, 0.42)
    r = nb.mixf(dirt, r, 0.85)
    height = nb.math("SUBTRACT", nb.math("MULTIPLY", nb.noise(obj, 90, 2), 0.25), nb.math("MULTIPLY", crease, 0.6))
    return Surface(col, r, 0.0, height, 0.002)


def recipe_wool(nb, base="#6b6257", dark="#4a433b", stripe="#5a2620", axis_center=(0.0, 0.0), stripes=(0.55, 0.62)):
    """A rolled army blanket: fuzzy felted wool, a dark stripe near each end, and on the end faces
    the spiral of the roll (the roll runs along X through axis_center = (y, z))."""
    obj, ao, edge, convex, cavity = _common(nb)
    sep = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
    x, y, z = nb.out(sep, "X"), nb.out(sep, "Y"), nb.out(sep, "Z")
    dy = nb.math("SUBTRACT", y, axis_center[0])
    dz = nb.math("SUBTRACT", z, axis_center[1])
    rad = nb.math("SQRT", nb.math("ADD", nb.math("MULTIPLY", dy, dy), nb.math("MULTIPLY", dz, dz)))
    ang = nb.math("DIVIDE", nb.math("ARCTAN2", dz, dy), 2 * math.pi)
    spiral = nb.math("FRACT", nb.math("ADD", nb.math("MULTIPLY", rad, 38.0), ang))
    spiral_line = nb.maprange(nb.math("MINIMUM", spiral, nb.math("SUBTRACT", 1.0, spiral)), 0.12, 0.0)
    col = nb.mix(nb.maprange(nb.noise(obj, 9, 6, 0.7), 0.3, 0.75), srgb(dark), srgb(base))
    ax = nb.math("ABSOLUTE", x)
    band = nb.math("MULTIPLY", nb.maprange(ax, stripes[0] - 0.01, stripes[0] + 0.01),
                   nb.maprange(ax, stripes[1] + 0.01, stripes[1] - 0.01))
    col = nb.mix(nb.math("MULTIPLY", band, 0.85), col, srgb(stripe))
    col = nb.mix(nb.math("MULTIPLY", spiral_line, 0.6), col, srgb("#2a2520"))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.noise(obj, 7, 3)), 0.25, 0.65)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.6), col, srgb("#2a241e"))
    fuzz = nb.noise(obj, 160, 3, 0.7)
    r = nb.maprange(fuzz, 0.3, 0.7, 0.9, 1.0)
    height = nb.math("SUBTRACT", nb.math("MULTIPLY", fuzz, 0.4), nb.math("MULTIPLY", spiral_line, 0.8))
    return Surface(col, r, 0.0, height, 0.002)


RECIPES = {
    "Steel": recipe_steel,
    "Parkerized": recipe_parkerized,
    "Wood": recipe_wood,
    "Bakelite": recipe_bakelite,
    "Paint": recipe_paint,
    "Canvas": recipe_canvas,
    "Tape": recipe_tape,
    "Fabric": recipe_fabric,
    "Leather": recipe_leather,
    "Wool": recipe_wool,
}


def make_material(name, recipe, **kw):
    """A bakeable material: recipe -> Principled (for normal bake and Blender previews) plus an
    emission branch the baker points at each channel in turn."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nb = NB(mat)
    surf = RECIPES[recipe](nb, **kw)
    bump = nb.node("ShaderNodeBump", {"Strength": 1.0, "Distance": surf.height_scale, "Height": surf.height})
    bev = nb.node("ShaderNodeBevel", {"Radius": 0.01}, samples=12)
    nb.set(bump, "Normal", nb.out(bev, "Normal"))
    pr = nb.node("ShaderNodeBsdfPrincipled", {"Base Color": surf.color, "Roughness": surf.rough, "Metallic": surf.metal,
                                              "Normal": nb.out(bump, "Normal")})
    out_bsdf = nb.node("ShaderNodeOutputMaterial")
    nb.t.links.new(pr.outputs[0], out_bsdf.inputs[0])
    em = nb.node("ShaderNodeEmission", {"Strength": 1.0})
    out_emit = nb.node("ShaderNodeOutputMaterial")
    nb.t.links.new(em.outputs[0], out_emit.inputs[0])
    out_bsdf.is_active_output = True
    tex = nb.node("ShaderNodeTexImage")
    nb.t.nodes.active = tex
    mat["_sockets"] = True
    mat["recipe"] = recipe
    _BAKE[mat.name] = dict(color=surf.color, rough=surf.rough, metal=surf.metal, emission=em, out_bsdf=out_bsdf,
                           out_emit=out_emit, tex=tex, nb=nb)
    return mat


_BAKE = {}


# --------------------------------------------------------------------------------------------
# UVs, baking, preview material
# --------------------------------------------------------------------------------------------

def select_only(objs, active=None):
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


def unwrap_atlas(objs, margin=0.004):
    """One UV atlas shared by every mesh of the asset (one texture set, one SurfaceAppearance)."""
    for o in objs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UVMap")
    select_only(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=margin, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def new_image(name, size, non_color, float_buf=False):
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name, size, size, alpha=False, float_buffer=float_buf)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    return img


def bake(objs, kind, samples, margin=8):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.render.bake.margin = margin
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = True
    select_only(objs)
    if kind == "NORMAL":
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_clear=True, margin=margin)
    else:
        bpy.ops.object.bake(type="EMIT", use_clear=True, margin=margin)


def check_slots(objs):
    for o in objs:
        print("SLOTS", o.name, [s.material.name if s.material else None for s in o.material_slots])


def bake_masks(objs, size):
    img = mask_image()
    if tuple(img.size) != (size, size):
        img.scale(size, size)
    mm = mask_material()
    saved = {o.name: [s.material for s in o.material_slots] for o in objs}
    for o in objs:
        for s in o.material_slots:
            s.material = mm
    bake(objs, "EMIT", 32)
    for o in objs:
        for s, m in zip(o.material_slots, saved[o.name]):
            s.material = m
    return img


def bake_maps(objs, mats, prefix, size, out_dir):
    """Bake Color, Roughness, Metalness and Normal into one texture set; returns {channel: path}."""
    os.makedirs(out_dir, exist_ok=True)
    plan = [("Color", "color", False), ("Roughness", "rough", True), ("Metalness", "metal", True),
            ("Normal", None, True)]
    paths = {}
    for chan, key, non_color in plan:
        img = new_image(f"{prefix}_{chan}", size, non_color)
        for m in mats:
            b = _BAKE[m.name]
            b["tex"].image = img
            m.node_tree.nodes.active = b["tex"]
            nb = b["nb"]
            if key:
                src = b[key]
                if not isinstance(src, bpy.types.NodeSocket):
                    for link in list(b["emission"].inputs["Color"].links):
                        nb.t.links.remove(link)
                    b["emission"].inputs["Color"].default_value = (src, src, src, 1.0)
                    b["out_emit"].is_active_output = True
                    continue
                if src.type == "VALUE":
                    comb = nb.node("ShaderNodeCombineColor")
                    for c in ("Red", "Green", "Blue"):
                        nb.set(comb, c, src)
                    src = comb.outputs[0]
                nb.t.links.new(src, b["emission"].inputs["Color"])
                b["out_emit"].is_active_output = True
            else:
                b["out_bsdf"].is_active_output = True
        bake(objs, "NORMAL" if chan == "Normal" else "EMIT", 48 if chan == "Normal" else 6)
        path = os.path.join(out_dir, f"{prefix}_{chan}.png")
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        paths[chan] = path
    for m in mats:
        _BAKE[m.name]["out_bsdf"].is_active_output = True
    grade_for_roblox(paths)
    return paths


# The game's light is a cold, desaturated dusk (Config/WorldLook: exposure -0.15, contrast +0.24,
# saturation -0.4, specular scale 0.4). Checked in Studio on 2026-11-19: true-to-life albedos (dark
# blued steel ~17%, lacquered wood ~30%) crush to black there, and a 0.9-metal receiver gets almost
# no diffuse light at that specular scale. So the baked maps are graded for Roblox: the colour map
# lifted with a curve that opens the darks most, and metalness halved.
ROBLOX_GRADE = {"gamma": 0.62, "saturation": 1.12, "metal": 0.5}


def grade_for_roblox(paths, grade=ROBLOX_GRADE):
    import numpy as np

    def load(path):
        img = bpy.data.images.load(path, check_existing=False)
        px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
        return img, px

    img, px = load(paths["Color"])
    rgb = np.clip(px[:, :3], 0.0, 1.0) ** grade["gamma"]
    grey = rgb.mean(axis=1, keepdims=True)
    px[:, :3] = np.clip(grey + (rgb - grey) * grade["saturation"], 0.0, 1.0)
    img.pixels[:] = px.ravel()
    img.save()
    bpy.data.images.remove(img)
    img, px = load(paths["Metalness"])
    px[:, :3] *= grade["metal"]
    img.pixels[:] = px.ravel()
    img.save()
    bpy.data.images.remove(img)


def textured_material(name, paths):
    """The single exported material: the baked set on a Principled BSDF (what the importer and the
    previews read)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nb = NB(mat)
    out = nb.node("ShaderNodeOutputMaterial")
    pr = nb.node("ShaderNodeBsdfPrincipled")
    nb.t.links.new(pr.outputs[0], out.inputs[0])

    def img(chan, non_color):
        t = nb.node("ShaderNodeTexImage")
        t.image = bpy.data.images.load(paths[chan], check_existing=True)
        t.image.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        return t

    nb.t.links.new(img("Color", False).outputs["Color"], pr.inputs["Base Color"])
    nb.t.links.new(img("Roughness", True).outputs["Color"], pr.inputs["Roughness"])
    nb.t.links.new(img("Metalness", True).outputs["Color"], pr.inputs["Metallic"])
    nm = nb.node("ShaderNodeNormalMap", uv_map="UVMap")
    nb.t.links.new(img("Normal", True).outputs["Color"], nm.inputs["Color"])
    nb.t.links.new(nm.outputs["Normal"], pr.inputs["Normal"])
    return mat


def assign_single(objs, mat):
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(mat)


def join_group(objs, name):
    select_only(objs)
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name
    return obj


def triangulate(obj):
    mod = obj.modifiers.new("Tri", "TRIANGULATE")
    mod.quad_method = "BEAUTY"
    mod.ngon_method = "BEAUTY"
    mod.keep_custom_normals = True
    apply_modifiers(obj)


# --------------------------------------------------------------------------------------------
# attachment markers, export
# --------------------------------------------------------------------------------------------

def marker(name, loc, collection, size=0.03):
    """A tiny cube named <Name>_Att; the Roblox importer turns it into <Name>Attachment."""
    bm = box((size, size, size), loc)
    mesh = bpy.data.meshes.new(f"{name}_Att")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_Att", mesh)
    collection.objects.link(obj)
    obj.hide_render = True
    return obj


def bounds_center(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (lo + hi) / 2, hi - lo


def roblox_vec(v):
    """Blender (forward -Y, up Z, so the holder's right is -X) to the game's space after the usual
    180-degree turn of an imported file (forward -Z, up Y, right +X)."""
    return [round(-v.x, 4), round(v.z, 4), round(v.y, 4)]


def write_manifest(path, asset, meshes, attachments, texture_paths, tris, notes):
    data = {
        "asset": asset,
        "units": "studs",
        "axes": "Game space: +Y up, -Z forward, +X the holder's right, relative to the Grip. Imported like the earlier kits (FBX scale 0.01) the meshes come in facing -Z; scripts/studio/setup_weapons.luau checks and turns them if not.",
        "meshes": {},
        "attachments": {k: roblox_vec(Vector(v)) for k, v in attachments.items()},
        "textures": {k: os.path.basename(v) for k, v in texture_paths.items()},
        "triangles": tris,
        "notes": notes,
    }
    for o in meshes:
        c, s = bounds_center(o)
        data["meshes"][o.name] = {"center": roblox_vec(c), "size": [round(s.x, 4), round(s.z, 4), round(s.y, 4)]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def export(objs, fbx_path, glb_path):
    select_only(objs)
    bpy.ops.export_scene.fbx(filepath=fbx_path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                             global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF",
                             use_tspace=True, path_mode="COPY", embed_textures=True, add_leaf_bones=False)
    select_only(objs)
    bpy.ops.export_scene.gltf(filepath=glb_path, use_selection=True, export_format="GLB", export_yup=True,
                              export_tangents=True, export_image_format="AUTO")


# --------------------------------------------------------------------------------------------
# previews and the R15 scale check
# --------------------------------------------------------------------------------------------

def world_hdri(name="forest.exr", strength=1.0, bg=None):
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nb = NB(world)
    out = nb.node("ShaderNodeOutputWorld")
    env = nb.node("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(BLENDER_STUDIOLIGHTS, name))
    bgn = nb.node("ShaderNodeBackground", {"Color": nb.out(env, "Color"), "Strength": strength})
    if bg is None:
        nb.t.links.new(bgn.outputs[0], out.inputs[0])
    else:
        # lit by the HDRI, but the camera sees a flat backdrop colour
        flat = nb.node("ShaderNodeBackground", {"Color": srgb(bg), "Strength": 1.0})
        lp = nb.node("ShaderNodeLightPath")
        mix = nb.node("ShaderNodeMixShader")
        nb.t.links.new(nb.out(lp, "Is Camera Ray"), mix.inputs[0])
        nb.t.links.new(bgn.outputs[0], mix.inputs[1])
        nb.t.links.new(flat.outputs[0], mix.inputs[2])
        nb.t.links.new(mix.outputs[0], out.inputs[0])


def camera(name, loc, target, lens=50, ortho=None):
    cam_data = bpy.data.cameras.new(name)
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho
    else:
        cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return cam


def sun(strength=3.0, rot=(math.radians(50), 0, math.radians(30))):
    data = bpy.data.lights.new("Sun", "SUN")
    data.energy = strength
    data.angle = math.radians(3)
    obj = bpy.data.objects.new("Sun", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = rot
    return obj


def render(path, cam, res=(1600, 900), samples=96):
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.filepath = os.path.splitext(path)[0] + ".jpg"
    bpy.ops.render.render(write_still=True)


def r15_proxy(collection, root=(0, 0, 0)):
    """The blocky R15 rig at its real stud sizes (docs/RIG_PROPORTIONS.md), standing at root (the
    HumanoidRootPart centre), facing -Y. Returns {part: object}."""
    skin = bpy.data.materials.new("_Skin")
    skin.use_nodes = True
    skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#9c8a78")
    cloth = bpy.data.materials.new("_Cloth")
    cloth.use_nodes = True
    cloth.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#3b3f36")
    rx, ry, rz = root
    spec = {
        # name: (size x, y(up), z(depth)), centre relative to root (x, up, fwd-negative z), material
        "Head": ((1.2, 1.2, 1.2), (0, 1.5, 0), skin),
        "UpperTorso": ((2.0, 1.6, 1.0), (0, 0.1, 0), cloth),
        "LowerTorso": ((2.0, 0.4, 1.0), (0, -0.9, 0), cloth),
        "LeftUpperLeg": ((1.0, 1.22, 1.0), (-0.5, -1.71, 0), cloth),
        "RightUpperLeg": ((1.0, 1.22, 1.0), (0.5, -1.71, 0), cloth),
        "LeftLowerLeg": ((1.0, 1.19, 1.0), (-0.5, -2.915, 0), cloth),
        "RightLowerLeg": ((1.0, 1.19, 1.0), (0.5, -2.915, 0), cloth),
    }
    parts = {}
    for name, (size, c, mat) in spec.items():
        bm = box((size[0], size[2], size[1]), (rx + c[0], ry - c[2], rz + c[1]))
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        o = bpy.data.objects.new(name, mesh)
        o.data.materials.append(mat)
        collection.objects.link(o)
        parts[name] = o
    parts["_mats"] = (skin, cloth)
    return parts


def arm_segments(collection, shoulder, hand_center, mats, name):
    """An arm (upper arm, forearm, hand) as 1x1 blocks from a shoulder joint to a hand centre, in a
    straight line: enough to read scale and reach against a held weapon."""
    skin, cloth = mats
    s, h = Vector(shoulder), Vector(hand_center)
    d = h - s
    length = d.length
    q = d.to_track_quat("-Z", "Y")  # local -Z along the arm
    pieces = [("Upper", 0.0, 1.17, cloth), ("Lower", 1.17, 1.05, cloth), ("Hand", 2.22, 0.3, skin)]
    scale = length / (2.22 + 0.15)
    out = []
    for nm, start, ln, mat in pieces:
        ln_s = ln * scale
        centre = s + d.normalized() * (start * scale + ln_s / 2)
        bm = box((1.0 if nm != "Hand" else 1.0, 1.0 if nm != "Hand" else 1.0, ln_s), (0, 0, 0))
        mesh = bpy.data.meshes.new(name + nm)
        bm.to_mesh(mesh)
        bm.free()
        o = bpy.data.objects.new(name + nm, mesh)
        o.data.materials.append(mat)
        collection.objects.link(o)
        o.location = centre
        o.rotation_euler = q.to_euler()
        out.append(o)
    return out


# --------------------------------------------------------------------------------------------
# the per-asset pipeline
# --------------------------------------------------------------------------------------------

def shoot(out_dir, name, tag, shots, samples, bg="#2b2b2b"):
    """shots: [(label, cam_loc, target, dict(lens=..|ortho=..), (w, h))]"""
    world_hdri("forest.exr", 1.0, bg=bg)
    sun(2.5, (math.radians(55), 0, math.radians(-40)))
    for label, loc, target, lens, res in shots:
        cam = camera(label, tuple(loc), tuple(target), **lens)
        render(os.path.join(out_dir, f"{name}_{tag}_{label}.png"), cam, res, samples)


def finish(name, root, stage, col, mats, objs, groups, attachments, shots, flat, tex=1024, notes="",
           cutters=()):
    """Apply, join per group, triangulate; then either flat-colour checks (stage 'geo') or the full
    bake, previews, FBX/glTF export, manifest and .blend."""
    out_tex = os.path.join(root, "assets", "textures", "weapons", name)
    out_export = os.path.join(root, "assets", "export", "weapons")
    out_preview = os.path.join(root, "assets", "blender", "previews", "weapons")
    blend = os.path.join(root, "assets", "blender", f"Weapons_{name}.blend")
    for d in (out_tex, out_export, out_preview):
        os.makedirs(d, exist_ok=True)

    for o in objs:
        apply_modifiers(o)
    for c in cutters:
        if c.name in bpy.data.objects:
            bpy.data.objects.remove(c)
    by_group = {}
    for o in objs:
        by_group.setdefault(o["group"], []).append(o)
    meshes = []
    for g in groups:
        if g in by_group:
            meshes.append(join_group(by_group[g], f"{name}_{g}") if len(by_group[g]) > 1 else _rename(by_group[g][0], f"{name}_{g}"))
    for m in meshes:
        triangulate(m)
    tris = {m.name: len(m.data.polygons) for m in meshes}
    print("TRIS", tris, sum(tris.values()))

    if stage == "geo":
        for m in mats.values():
            fm = bpy.data.materials.new(m.name + "_flat")
            fm.use_nodes = True
            bsdf = fm.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Base Color"].default_value = srgb(flat.get(m["recipe"], "#808080"))
            bsdf.inputs["Roughness"].default_value = 0.5
            for o in meshes:
                for s in o.material_slots:
                    if s.material == m:
                        s.material = fm
        shoot(out_preview, name, "geo", shots, 24)
        return meshes

    unwrap_atlas(meshes)
    check_slots(meshes)
    if stage == "mat":
        # quick look: low-res masks, procedural materials rendered directly, two shots
        bake_masks(meshes, 512)
        shoot(out_preview, name, "mat", [s for s in shots if s[0] in ("side", "close", "34", "back34")], 40)
        return meshes
    bake_masks(meshes, tex)
    paths = bake_maps(meshes, list(mats.values()), name, tex, out_tex)
    final = textured_material(f"{name}_Mat", paths)
    assign_single(meshes, final)
    att_objs = [marker(f"{name}_{k}", v, col) for k, v in attachments.items()]
    shoot(out_preview, name, "final", shots, 128)
    export(meshes + att_objs, os.path.join(out_export, f"{name}.fbx"), os.path.join(out_export, f"{name}.glb"))
    write_manifest(os.path.join(out_export, f"{name}.json"), name, meshes, attachments, paths, tris, notes)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    return meshes


def _rename(obj, nm):
    obj.name = nm
    obj.data.name = nm
    return obj


FLAT = {"Fabric": "#56563a", "Leather": "#4a2e1a", "Wool": "#6b6257", "Tape": "#3b3a2e", "Steel": "#2a2c30", "Parkerized": "#3a3b3e", "Wood": "#7a3a18", "Bakelite": "#5a2012", "Paint": "#1c1d20",
        "Canvas": "#4d4d33"}


def r15_fit_rig(collection, clothed=0.12):
    """The blocky R15 rig for fitting gear, posed at rest, in UpperTorso space (origin = the
    chest's centre, facing -Y), with clothing bulk added on the torso and arms. Returns objects."""
    skin = bpy.data.materials.new("_Skin")
    skin.use_nodes = True
    skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#c8a882")
    cloth = bpy.data.materials.new("_Cloth")
    cloth.use_nodes = True
    cloth.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#3f4a52")
    pants = bpy.data.materials.new("_Pants")
    pants.use_nodes = True
    pants.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb("#4a4236")
    c2 = 2 * clothed
    spec = [
        # name, size (x, depth, up), centre (x, y, z) in UpperTorso space, material
        ("Head", (1.2, 1.2, 1.2), (0, 0, 1.4), skin),
        ("UpperTorso", (2.0 + c2, 1.0 + c2, 1.6 + clothed), (0, 0, clothed / 2), cloth),
        ("LowerTorso", (2.0 + c2, 1.0 + c2, 0.4), (0, 0, -1.0), pants),
        ("LeftUpperArm", (1.0 + c2, 1.0 + c2, 1.17), (1.5, 0, 0.3), cloth),
        ("RightUpperArm", (1.0 + c2, 1.0 + c2, 1.17), (-1.5, 0, 0.3), cloth),
        ("LeftLowerArm", (1.0 + c2, 1.0 + c2, 1.05), (1.5, 0, -0.81), cloth),
        ("RightLowerArm", (1.0 + c2, 1.0 + c2, 1.05), (-1.5, 0, -0.81), cloth),
        ("LeftHand", (1.0, 1.0, 0.3), (1.5, 0, -1.48), skin),
        ("RightHand", (1.0, 1.0, 0.3), (-1.5, 0, -1.48), skin),
        ("LeftUpperLeg", (1.0, 1.0, 1.22), (0.5, 0, -1.81), pants),
        ("RightUpperLeg", (1.0, 1.0, 1.22), (-0.5, 0, -1.81), pants),
        ("LeftLowerLeg", (1.0, 1.0, 1.19), (0.5, 0, -3.0), pants),
        ("RightLowerLeg", (1.0, 1.0, 1.19), (-0.5, 0, -3.0), pants),
    ]
    objs = []
    for name, size, centre, mat in spec:
        bm = box(size, centre)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        o = bpy.data.objects.new(name, mesh)
        o.data.materials.append(mat)
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = 0.04 if name != "Head" else 0.12
        mod.segments = 3
        collection.objects.link(o)
        objs.append(o)
    return objs
