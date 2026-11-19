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


def prism(profile, width, xc=0.0, taper=None):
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
    cutter = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(cutter)
    mod = obj.modifiers.new(name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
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
    bev = nb.node("ShaderNodeBevel", {"Radius": 0.012}, samples=8)
    geo = nb.node("ShaderNodeNewGeometry")
    dot = nb.vmath("DOT_PRODUCT", nb.out(bev, "Normal"), nb.sock(geo, "True Normal", outputs=True))
    edge = nb.maprange(dot, 0.985, 0.80)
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


def recipe_steel(nb, base="#1b1d21", tint="#23262c", wear="#8d8f91", rough=(0.36, 0.5), wear_amt=1.0, soot=None):
    """Blued / blackened steel: dark, slightly reflective, bright where edges are rubbed through,
    dust and a little brown oxidation in recesses, faint handling smudges and fine scratches."""
    obj, ao, edge, convex, cavity = _common(nb)
    big = nb.noise(nb.scale_vec(obj, (1, 1, 1)), 3.5, 4, 0.55)
    col = nb.mix(nb.maprange(big, 0.35, 0.7), srgb(base), srgb(tint))
    # long fine scratches mostly along the gun's length
    sc1 = nb.noise(nb.scale_vec(obj, (60, 2.2, 60)), 9, 2, 0.4)
    sc2 = nb.noise(nb.scale_vec(nb.vmath("ADD", obj, (3.1, 1.7, 0.4)), (2.5, 40, 50)), 7, 2, 0.4)
    scratch = nb.math("MAXIMUM", nb.maprange(sc1, 0.71, 0.76), nb.maprange(sc2, 0.73, 0.775))
    scratch = nb.math("MULTIPLY", scratch, nb.maprange(nb.noise(obj, 5, 2), 0.45, 0.65))
    # rubbed edges
    brk = nb.noise(obj, 38, 5, 0.6)
    wearm = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.55, 1.6)), 0.38 / wear_amt, 0.62 / wear_amt)
    wearm = nb.math("MAXIMUM", wearm, nb.math("MULTIPLY", scratch, 0.55))
    col = nb.mix(wearm, col, srgb(wear))
    # dirt and oxidation in recesses
    dn = nb.noise(obj, 14, 4, 0.6)
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(dn, 0.4, 1.4)), 0.35, 0.85)
    oxid = nb.math("MULTIPLY", dirt, nb.maprange(nb.noise(obj, 22, 3), 0.55, 0.7))
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.75), col, srgb("#2f2a24"))
    col = nb.mix(nb.math("MULTIPLY", oxid, 0.55), col, srgb("#4a3020"))
    metal = nb.mixf(nb.math("MULTIPLY", dirt, 0.85), 1.0, 0.0)
    smudge = nb.noise(obj, 6, 3, 0.6)
    r = nb.maprange(smudge, 0.3, 0.7, rough[0], rough[1])
    r = nb.mixf(wearm, r, 0.28)
    r = nb.mixf(dirt, r, 0.88)
    height = nb.math("SUBTRACT", nb.math("MULTIPLY", nb.noise(obj, 160, 2, 0.5), 0.15), nb.math("MULTIPLY", scratch, 0.5))
    if soot is not None:
        # carbon from firing, darkest at the muzzle end (soot = (u_start, u_end) in Blender -Y)
        sy = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
        s = nb.maprange(nb.out(sy, "Y"), soot[0], soot[1])
        s = nb.math("MULTIPLY", s, nb.mixf(nb.noise(obj, 18, 3), 0.6, 1.0))
        col = nb.mix(nb.math("MULTIPLY", s, 0.8), col, srgb("#0d0c0b"))
        r = nb.mixf(s, r, 0.75)
    return Surface(col, r, metal, height, 0.0025)


def recipe_parkerized(nb):
    return recipe_steel(nb, base="#26272a", tint="#303134", wear="#7d7f80", rough=(0.5, 0.66))


def recipe_wood(nb, light="#8a4a24", dark="#3c180a", lacquer=0.42, offset=(0.0, 0.0, 0.0), ring_scale=7.0):
    """Varnished laminated birch/beech furniture: long grain along the gun, growth-ring figure where
    the surface cuts the rings, darker streaks, lacquer rubbed back to pale wood on edges, small
    chips and dents, grime in the recesses."""
    obj, ao, edge, convex, cavity = _common(nb)
    o = nb.add_vec(obj, offset)
    stretched = nb.scale_vec(o, (1.0, 0.07, 1.0))
    warp = nb.noise(nb.scale_vec(o, (1, 0.25, 1)), 2.2, 3, 0.5, color=True)
    warped = nb.vmath("ADD", stretched, nb.vmath("MULTIPLY", nb.vmath("SUBTRACT", warp, (0.5, 0.5, 0.5)), (0.12, 0.12, 0.12)))
    rings = nb.wave(nb.add_vec(warped, (0.9, 0.0, 0.7)), ring_scale, kind="RINGS", rings="SPHERICAL", dist=3.5, detail=3,
                    dscale=1.4, profile="SAW")
    rings_v = nb.bw(rings)
    fine = nb.noise(nb.scale_vec(o, (90, 2.5, 90)), 3, 3, 0.55)  # pores / fine longitudinal grain
    streak = nb.noise(nb.scale_vec(o, (14, 0.6, 14)), 2, 4, 0.6)
    tone = nb.math("MULTIPLY", nb.maprange(rings_v, 0.15, 0.95, 0.25, 1.0), nb.maprange(fine, 0.3, 0.7, 0.8, 1.05))
    tone = nb.math("MULTIPLY", tone, nb.maprange(streak, 0.35, 0.65, 0.75, 1.08))
    col, _ = nb.ramp(tone, [(0.0, srgb(dark)), (0.55, srgb("#62290f")), (1.0, srgb(light))])
    # rubbed and chipped edges
    brk = nb.noise(obj, 30, 5, 0.6)
    rub = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.4, 1.5)), 0.4, 0.7)
    chip = nb.maprange(nb.math("MULTIPLY", convex, nb.noise(obj, 55, 2, 0.4)), 0.42, 0.47)
    col = nb.mix(nb.math("MULTIPLY", rub, 0.6), col, srgb("#9a6a44"))
    col = nb.mix(chip, col, srgb("#b58a60"))
    # grime
    dn = nb.noise(obj, 9, 4, 0.6)
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(dn, 0.4, 1.4)), 0.3, 0.85)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.8), col, srgb("#1d140e"))
    handling = nb.maprange(nb.noise(obj, 4, 2), 0.4, 0.8)  # darker, oilier where hands hold
    col = nb.mix(nb.math("MULTIPLY", handling, 0.25), col, srgb("#2a120a"))
    r = nb.maprange(fine, 0.3, 0.7, lacquer - 0.06, lacquer + 0.08)
    r = nb.mixf(rub, r, 0.68)
    r = nb.mixf(chip, r, 0.8)
    r = nb.mixf(dirt, r, 0.86)
    height = nb.math("ADD", nb.math("MULTIPLY", rings_v, 0.12), nb.math("MULTIPLY", fine, 0.25))
    height = nb.math("SUBTRACT", height, nb.math("MULTIPLY", chip, 1.2))
    dents = nb.maprange(nb.voronoi(nb.scale_vec(obj, (1, 1, 1)), 34), 0.0, 0.06, 1.0, 0.0)
    height = nb.math("SUBTRACT", height, nb.math("MULTIPLY", dents, nb.maprange(nb.noise(obj, 7, 2), 0.55, 0.65)))
    return Surface(col, r, 0.0, height, 0.003)


def recipe_bakelite(nb, base="#4a1a10", light="#6a2a18"):
    """Moulded phenolic (the reddish-brown grip): faint swirl in the resin, glossy where handled,
    dull and grimy in recesses, edges polished lighter."""
    obj, ao, edge, convex, cavity = _common(nb)
    swirl = nb.noise(nb.scale_vec(obj, (1, 1, 3)), 6, 6, 0.65, dist=1.5)
    col = nb.mix(nb.maprange(swirl, 0.35, 0.7), srgb(base), srgb(light))
    col = nb.mix(nb.maprange(nb.noise(obj, 40, 3), 0.6, 0.75), col, srgb("#2a0d07"))
    brk = nb.noise(obj, 30, 4)
    rub = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.5, 1.4)), 0.45, 0.75)
    col = nb.mix(nb.math("MULTIPLY", rub, 0.5), col, srgb("#8a4a32"))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(nb.noise(obj, 12, 3), 0.4, 1.4)), 0.3, 0.85)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.8), col, srgb("#1a0f0b"))
    r = nb.maprange(nb.noise(obj, 5, 2), 0.3, 0.7, 0.32, 0.48)
    r = nb.mixf(dirt, r, 0.85)
    stipple = nb.voronoi(nb.scale_vec(obj, (1, 1, 1)), 260)
    height = nb.math("MULTIPLY", stipple, 0.35)
    return Surface(col, r, 0.0, height, 0.002)


def recipe_paint(nb, base="#16171a", steel="#7a7c7e"):
    """Enamel over pressed steel (magazines): flat black, scuffed through to steel on edges and ribs."""
    obj, ao, edge, convex, cavity = _common(nb)
    col = nb.mix(nb.maprange(nb.noise(obj, 4, 3), 0.3, 0.7), srgb(base), srgb("#202226"))
    brk = nb.noise(obj, 45, 5, 0.6)
    chip = nb.maprange(nb.math("MULTIPLY", convex, nb.mixf(brk, 0.4, 1.7)), 0.5, 0.56)
    scuff = nb.maprange(nb.noise(nb.scale_vec(obj, (40, 6, 3)), 6, 3), 0.7, 0.78)
    scuff = nb.math("MULTIPLY", scuff, 0.6)
    col = nb.mix(nb.math("MULTIPLY", scuff, 0.5), col, srgb("#3a3b3d"))
    col = nb.mix(chip, col, srgb(steel))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.mixf(nb.noise(obj, 12, 3), 0.4, 1.4)), 0.3, 0.85)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.8), col, srgb("#2c2721"))
    metal = nb.mixf(chip, 0.0, 1.0)
    r = nb.maprange(nb.noise(obj, 6, 2), 0.3, 0.7, 0.42, 0.58)
    r = nb.mixf(chip, r, 0.3)
    r = nb.mixf(dirt, r, 0.88)
    height = nb.math("SUBTRACT", nb.math("MULTIPLY", nb.noise(obj, 120, 2), 0.2), nb.math("MULTIPLY", chip, 0.6))
    return Surface(col, r, metal, height, 0.002)


def recipe_canvas(nb, base="#4a4a30", dark="#2e2e1d"):
    """Cotton webbing: a visible weave, edge stitching (from the strap UV), dirt and sun fading."""
    obj, ao, edge, convex, cavity = _common(nb)
    attr = nb.node("ShaderNodeAttribute", attribute_name="StrapUV", attribute_type="GEOMETRY")
    suv = nb.out(attr, "Vector")
    sep = nb.node("ShaderNodeSeparateXYZ", {"Vector": suv})
    along, across = nb.out(sep, "X"), nb.out(sep, "Y")
    w1 = nb.math("SINE", nb.math("MULTIPLY", along, 2 * math.pi * 260))
    w2 = nb.math("SINE", nb.math("MULTIPLY", across, 2 * math.pi * 14))
    weave = nb.math("MULTIPLY", nb.math("ADD", w1, 1), nb.math("ADD", w2, 1))
    weave = nb.math("MULTIPLY", weave, 0.25)
    # two stitch rows near the strap edges, dashed
    d1 = nb.math("ABSOLUTE", nb.math("SUBTRACT", across, 0.12))
    d2 = nb.math("ABSOLUTE", nb.math("SUBTRACT", across, 0.88))
    row = nb.maprange(nb.math("MINIMUM", d1, d2), 0.035, 0.015)
    dash = nb.maprange(nb.math("SINE", nb.math("MULTIPLY", along, 2 * math.pi * 55)), -0.2, 0.3)
    stitch = nb.math("MULTIPLY", row, dash)
    col = nb.mix(nb.maprange(nb.noise(obj, 5, 4), 0.3, 0.75), srgb(dark), srgb(base))
    col = nb.mix(nb.math("MULTIPLY", weave, 0.35), col, srgb("#5c5c40"))
    col = nb.mix(nb.math("MULTIPLY", stitch, 0.9), col, srgb("#3a3826"))
    dirt = nb.maprange(nb.math("MULTIPLY", nb.noise(obj, 6, 4), nb.math("ADD", cavity, 0.6)), 0.45, 0.8)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.6), col, srgb("#2a241b"))
    r = nb.maprange(weave, 0.0, 1.0, 0.82, 0.95)
    height = nb.math("ADD", nb.math("MULTIPLY", weave, 0.6), nb.math("MULTIPLY", stitch, 0.8))
    return Surface(col, r, 0.0, height, 0.0025)


RECIPES = {
    "Steel": recipe_steel,
    "Parkerized": recipe_parkerized,
    "Wood": recipe_wood,
    "Bakelite": recipe_bakelite,
    "Paint": recipe_paint,
    "Canvas": recipe_canvas,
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
    return paths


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
        "axes": "Game space: +Y up, -Z forward, +X the holder's right, relative to the Grip. The files themselves face +Z like every kit in this repo; turn them 180 degrees about Y.",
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
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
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
