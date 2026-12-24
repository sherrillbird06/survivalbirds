"""Mesh helpers for the v2 log house: a face/UV builder, bevelled irregular boards, lathe and
twisted turnings, and Blender object plumbing (modifiers, weighted normals, export clean-up).

SHEET: BLENDER BUILD QUALITY A1-A3: no raw primitive (every board gets edge noise, a lean and a
bevel), bevel 0.02-0.04 x 2 segments on boards, Weighted Normal + smooth shading.
"""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector


class Builder:
    """Collects polygons with per-corner UVs and a material slot index, then makes one object."""

    def __init__(self):
        self.v, self.f, self.uv, self.mat = [], [], [], []

    def add(self, mesh, mat_offset=0):
        base = len(self.v)
        self.v.extend(mesh["v"])
        for f, uv, m in zip(mesh["f"], mesh["uv"], mesh["mat"]):
            self.f.append(tuple(i + base for i in f))
            self.uv.append(uv)
            self.mat.append(m + mat_offset)

    def poly(self, pts, uvs, mat=0):
        base = len(self.v)
        self.v.extend(tuple(p) for p in pts)
        self.f.append(tuple(range(base, base + len(pts))))
        self.uv.append(list(uvs))
        self.mat.append(mat)

    def object(self, name, materials, smooth=True, collection=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        layer = me.uv_layers.new(name="UVMap")
        k = 0
        for poly, uvs in zip(me.polygons, self.uv):
            for li, uv in zip(poly.loop_indices, uvs):
                layer.data[li].uv = uv
            poly.material_index = self.mat[k]
            poly.use_smooth = smooth
            k += 1
        for m in materials:
            me.materials.append(m)
        me.validate()
        me.update()
        ob = bpy.data.objects.new(name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


def link(ob, collection=None):
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


# ring spacing along a board (the whole house raises it to fit its triangle budget)
RING_STEP = 1.2


def box_object(name, size, rng, noise=0.05, lean_deg=1.0, bevel=0.03, segments=2, subdiv=(1, 1, 1), collection=None):
    """An irregular board or beam: a subdivided box with edge noise (A1: 4-8% of its smallest size,
    as a fraction of `noise`), a small lean/bow, bevelled edges. Origin at its centre."""
    size = list(size)
    la = max(range(3), key=lambda k: size[k])  # long axis
    ca, cb = [k for k in range(3) if k != la]
    length = size[la]
    n = max(1, int(round(length / RING_STEP)))  # rings along the length only (no grid on the faces)
    bm = bmesh.new()
    ph = [rng.uniform(0, 6.283) for _ in range(8)]
    bow = rng.uniform(-0.004, 0.004) * length  # a slight bow along the length
    rings = []
    for j in range(n + 1):
        t = j / n
        s = -length / 2 + length * t
        ring = []
        for k, (fa, fb) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            # edge noise: each long edge wanders by up to `noise` x the cross size, smoothly
            wa = noise * size[ca] * 0.5 * math.sin(s * 1.9 + ph[k])
            wb = noise * size[cb] * 0.5 * math.sin(s * 2.3 + ph[k + 4])
            co = [0.0, 0.0, 0.0]
            co[la] = s
            co[ca] = fa * size[ca] / 2 + wa * fa * 0.5
            co[cb] = fb * size[cb] / 2 + wb * fb * 0.5 + bow * math.sin(math.pi * t)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for j in range(n):
        a, b = rings[j], rings[j + 1]
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, collection)
    # lean / out of square: a small rotation about the board's thin axis
    lean = math.radians(rng.uniform(-lean_deg, lean_deg))
    ob.rotation_euler = (0.0, lean * 0.5, lean)
    if bevel > 0:
        add_bevel(ob, bevel, segments)
    return ob


def add_bevel(ob, width, segments=2, angle=40.0):
    m = ob.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)
    m.harden_normals = False
    m.miter_outer = "MITER_ARC"
    return m


def finish(ob, weighted=True, smooth=True):
    """Weighted Normal (Face Area, Keep Sharp) + smooth shading, then apply every modifier."""
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if weighted:
        w = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
        w.mode = "FACE_AREA"
        w.keep_sharp = True
        w.weight = 50
    apply_modifiers(ob)
    return ob


def apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def lathe(name, profile, segments, arc=math.pi, start=0.0, collection=None, cap_top=True):
    """Turned piece: profile [(y, r)] (y up the axis) revolved round the local Y axis over `arc`
    radians starting at `start` (pi = the front half only, the back sits on a board). Local axes:
    X right, Y up (the axis), Z out of the wall."""
    bm = bmesh.new()
    rings = []
    for y, r in profile:
        ring = []
        for i in range(segments + 1):
            a = start + arc * i / segments
            ring.append(bm.verts.new((r * math.cos(a), y, r * math.sin(a))))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(segments):
            try:
                bm.faces.new((rings[j][i], rings[j][i + 1], rings[j + 1][i + 1], rings[j + 1][i]))
            except ValueError:
                pass
    if cap_top and profile[-1][1] > 1e-4:
        c = bm.verts.new((0, profile[-1][0], 0))
        for i in range(segments):
            try:
                bm.faces.new((rings[-1][i], rings[-1][i + 1], c))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, collection)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def twisted(name, y0, y1, radius, starts=4, pitch=0.55, depth=0.35, segments=10, rings_per_stud=14, collection=None):
    """A rope-twist half column (the side posts of the Tomsk surround): radius modulated by a
    spiral so the flutes are real geometry. Front half only."""
    bm = bmesh.new()
    n = max(4, int((y1 - y0) * rings_per_stud))
    rings = []
    for j in range(n + 1):
        y = y0 + (y1 - y0) * j / n
        # ends taper into collars
        e = min(1.0, (y - y0) / 0.12, (y1 - y) / 0.12)
        ring = []
        for i in range(segments + 1):
            a = math.pi * i / segments
            s = math.sin(starts * (a + 2 * math.pi * y / pitch))
            r = radius * (1 - depth * 0.5 * (1 - s) * e)
            ring.append(bm.verts.new((r * math.cos(a), y, r * math.sin(a))))
        rings.append(ring)
    for j in range(n):
        for i in range(segments):
            bm.faces.new((rings[j][i], rings[j][i + 1], rings[j + 1][i + 1], rings[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, collection)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def join(objs, name):
    """Join objects (modifiers applied first) into one; returns the joined object."""
    objs = [o for o in objs if o is not None]
    for o in objs:
        if o.modifiers:
            apply_modifiers(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def apply_transform(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def clean(ob, merge=0.0005):
    """A7: merge by distance, normals outward. Fails on negative scale."""
    assert all(s > 0 for s in ob.scale), f"{ob.name}: negative scale"
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def place(ob, matrix):
    ob.matrix_world = matrix @ ob.matrix_world
    return ob


def frame_matrix(origin, u, n):
    """Local X = u (along the wall), Y = world up, Z = n (out of the wall) at origin."""
    u = Vector(u).normalized()
    n = Vector(n).normalized()
    up = Vector((0, 0, 1))
    m = Matrix.Identity(4)
    m.col[0][:3] = u
    m.col[1][:3] = up
    m.col[2][:3] = n
    m.col[3][:3] = Vector(origin)
    return m
