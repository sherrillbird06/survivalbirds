"""The owner's six gas masks, baked (docs/superpowers/specs/2026-11-26-gas-masks-design.md).

Each mask is the owner's OBJ in assets/models, whose parts are named (facepiece_rubber,
strap_temple_0, lens_glass, filter_body, hood_canvas ...). The parts are sorted by name:

    body    the rubber face piece, seal, brow, nose, tape, panoramic visor: takes the mild squash
    rigid   eyepieces, valves, grilles, buckles' frames, goggles: scaled evenly (kept round) and
            moved with the squashed face piece, in clusters so each assembly stays together
    filter  the removable canister (filter_* / pancake_*): rigid, its own mesh (two on the PV-12)
    lens    the glass: rigid, its own mesh
    wrap    straps and the rear pad: refitted to the head within 0.03 studs
    layer   the Strannik's balaclava and scarf: refitted within 0.03
    hood    the IMP hoods: refitted as close cowls within 0.08, cape trimmed at the jaw
    rider   buckles, cords and patches that sit on a wrap/layer/hood: moved onto it after the fit

The face piece is scaled to 1.10 studs wide and to a height clamped to 1.15-1.30 (the mild
squash), centred on the head's face with its back seated on the face. The IMP masks have no face
piece; they are scaled to the head (a real head is about 0.2 m wide; the blocky one is 1.2).
The IMP Strannik gets the GM-41 Shakhta's own canister at the mouth (owner, 2026-11-26).

Modelled in UpperTorso space with the head's centre at (0, 0, 1.4), Blender axes, facing -Y.
Exported as meshes <Asset>_Body, <Asset>_Lens, <Asset>_Filter (and _Filter2 on the PV-12).

    blender -b -P assets/blender/scripts/build_masks.py -- <repo root> <Asset> <report|geo|full>

Every stage prints the fit report the design pins:
    FIT face=<w>x<h> strapGap=<max> strapInside=<min> hoodGap=<max> tris=<n>
`report` stops after fitting; `geo` renders flat-colour checks; `full` bakes and exports.
"""

import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
NAME = ARGS[1] if len(ARGS) > 1 else "MaskGM41Shakhta"
STAGE = ARGS[2] if len(ARGS) > 2 else "full"

SOURCES = {
    "MaskGM41Shakhta": "MASK_GM41_Shakhta",
    "MaskGM41SBokovoy": "MASK_GM41S_Bokovoy",
    "MaskPV9Panorama": "MASK_PV9_Panorama",
    "MaskPV12Dvoyka": "MASK_PV12_Dvoyka",
    "MaskIMPSavan": "MASK_IMP_Savan",
    "MaskIMPStrannik": "MASK_IMP_Strannik",
}
HOODED = {"MaskIMPSavan", "MaskIMPStrannik"}

HEAD_C = Vector((0.0, 0.0, 1.4))  # the head's centre, UpperTorso space (W.r15_fit_rig)
HEAD_HALF = 0.6  # the stock R15 head is a 1.2-stud box
FRONT_Y = HEAD_C.y - HEAD_HALF  # the face plane (the rig faces -Y)
EYES_Z = HEAD_C.z + 0.1  # where the eyes are on the head (MaskController's EYES_AT)
JAW_Z = HEAD_C.z - HEAD_HALF + 0.02  # below this a hood or scarf is cut off

FACE_W = 1.10  # the mild squash: the face piece's width ...
FACE_H = (1.15, 1.28)  # ... and the range its height is clamped to
DEPTH_SQUASH = 0.7  # ... and its depth, against its width's scale
HEAD_SCALE = 6.0  # a real head (0.2 m) to the blocky one (1.2 studs), for the IMP masks
STRAP_OFF, STRAP_T = 0.006, 0.022  # straps: gap to the head, thickness
LAYER_OFF, LAYER_T = 0.004, 0.018  # balaclava and scarf
HOOD_OFF, HOOD_T = 0.035, 0.025  # hood cowl
CLUSTER_PAD = 0.012  # metres (the OBJ's units): parts this close are one assembly
BUDGET = int(os.environ.get("MASK_BUDGET", "8500"))  # triangles in all, in line with the gear tiers (3-9k)

BODY = re.compile(r"^(facepiece|seal_rim|brow_ridge|nose_bulge|oronasal|tape|visor_frame|visor_gasket|visor_screw)")
VISOR = re.compile(r"^visor_")  # a panoramic visor is shaped to the face: its glass squashes with it
DROP = re.compile(r"^(hood_fold|hood_hem|wrap_fold|wrap_tail|neck_cord)")  # drape detail the cowl can't keep
FILTER = re.compile(r"^(filter_body|filter_bottom|filter_label|filter_rib|filter_top_cap|pancake_|intake_hole)")
WRAP = re.compile(r"^(strap_|rear_pad|goggle_band)")
LAYER = re.compile(r"^(balaclava|face_wrap|wrap_fold|wrap_tail)")
HOOD = re.compile(r"^(hood_|shroud_)")
RIDER = re.compile(r"^(buckle_|crown_buckle|neck_cord|patch_canvas)")


def kind_of(obj):
    name = obj.name
    mat = obj.material_slots[0].material.name.split(".")[0] if obj.material_slots else ""
    if mat == "lens_glass":
        return "lens"
    for pattern, kind in ((FILTER, "filter"), (WRAP, "wrap"), (LAYER, "layer"), (HOOD, "hood"), (RIDER, "rider"),
                          (BODY, "body")):
        if pattern.match(name):
            return kind
    return "rigid"


# ------------------------------------------------------------------------------------------------
# the head and the fit report
# ------------------------------------------------------------------------------------------------

PROXY = []  # the rounded head the straps are fitted to (head_proxy), once made


def head_distance(p):
    """Signed distance from p to the head (negative inside): the rounded proxy once it exists,
    the bare box before."""
    if PROXY:
        ok, loc, normal, _ = PROXY[0].closest_point_on_mesh(p)
        if ok:
            d = p - loc
            return d.length if d.dot(normal) >= 0 else -d.length
    d = Vector((abs(p.x - HEAD_C.x), abs(p.y - HEAD_C.y), abs(p.z - HEAD_C.z))) - Vector((HEAD_HALF,) * 3)
    outside = Vector((max(d.x, 0.0), max(d.y, 0.0), max(d.z, 0.0))).length
    inside = min(max(d.x, d.y, d.z), 0.0)
    return outside + inside


def verts_of(objs):
    return [o.matrix_world @ v.co for o in objs for v in o.data.vertices]


def bbox(points):
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return lo, hi


def tri_total(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


def inner_gap(points):
    """(largest gap of the inner half, smallest signed distance): a band's inner surface is the
    half of its vertices nearest the head."""
    if not points:
        return 0.0, 0.0
    ds = sorted(head_distance(p) for p in points)
    return max(ds[: max(1, len(ds) // 2)]), ds[0]


def fit_report(objs):
    by = {}
    for o in objs:
        by.setdefault(o["kind"], []).append(o)
    body = verts_of(by.get("body", []))
    if body:
        lo, hi = bbox(body)
        face = f"{hi.x - lo.x:.3f}x{hi.z - lo.z:.3f}"
    else:
        face = "n/a"
    gap, inside = inner_gap(verts_of(by.get("wrap", []) + by.get("layer", [])))
    hood, hood_in = inner_gap(verts_of(by.get("hood", [])))
    inside = min(inside, hood_in) if by.get("hood") else inside
    line = (f"FIT face={face} strapGap={gap:.3f} strapInside={inside:.3f} hoodGap={hood:.3f} "
            f"tris={tri_total(objs)}")
    print(line)
    return line


# ------------------------------------------------------------------------------------------------
# import and sort
# ------------------------------------------------------------------------------------------------

def import_obj(source):
    path = os.path.join(ROOT, "assets", "models", source + ".obj")
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=path, forward_axis="NEGATIVE_Z", up_axis="Y")
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in objs:
        o.data.transform(o.matrix_world)  # work in world space throughout
        o.matrix_world = Matrix.Identity(4)
        o["kind"] = kind_of(o)
    for o in [o for o in objs if DROP.match(o.name)]:
        objs.remove(o)
        bpy.data.objects.remove(o)
    return objs


def centroid(obj):
    vs = [v.co for v in obj.data.vertices]
    return sum(vs, Vector()) / max(1, len(vs))


def transform(obj, fn):
    for v in obj.data.vertices:
        v.co = fn(v.co.copy())
    obj.data.update()


def clusters(objs, pad):
    """Groups of objects whose bounding boxes touch (within `pad`): assemblies such as an
    eyepiece's glass, ring, clamp and rivets, which must keep their shape together."""
    boxes = [bbox([v.co for v in o.data.vertices]) for o in objs]
    parent = list(range(len(objs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(objs)):
        for j in range(i + 1, len(objs)):
            (alo, ahi), (blo, bhi) = boxes[i], boxes[j]
            if all(alo[k] - pad <= bhi[k] and blo[k] - pad <= ahi[k] for k in range(3)):
                parent[find(i)] = find(j)
    out = {}
    for i, o in enumerate(objs):
        out.setdefault(find(i), []).append(o)
    return list(out.values())


# ------------------------------------------------------------------------------------------------
# placing: the mild squash and the face
# ------------------------------------------------------------------------------------------------

def place(objs):
    """Scale and place everything; returns the even scale used for rigid parts."""
    body = [o for o in objs if o["kind"] == "body"]
    if body and NAME not in HOODED:
        lo, hi = bbox(verts_of(body))
        size = hi - lo
        sx = FACE_W / size.x
        sz = min(max(size.z * sx, FACE_H[0]), FACE_H[1]) / size.z
        sy = sx * DEPTH_SQUASH  # a little shallower, so the bowl doesn't stand off the blocky face
        centre = (lo + hi) / 2
    else:
        lo, hi = bbox(verts_of(objs))
        sx = sy = sz = HEAD_SCALE
        centre = (lo + hi) / 2

    def squash(p):
        d = p - centre
        return Vector((d.x * sx, d.y * sy, d.z * sz))

    rigid_scale = sx
    # rigid assemblies: even scale about their own centre, the centre moved with the squash
    stiff = [o for o in objs if o["kind"] in ("rigid", "filter", "lens") and not VISOR.match(o.name)]
    for group in clusters(stiff, CLUSTER_PAD):
        c = sum((centroid(o) for o in group), Vector()) / len(group)
        moved = squash(c)
        for o in group:
            transform(o, lambda p, c=c, m=moved: m + (p - c) * rigid_scale)
    for o in objs:
        if o not in stiff:
            transform(o, squash)

    # onto the head: centred across, eyes (the lenses, else the face piece) at eye height, the back
    # of the face piece seated on the face
    allv = verts_of(objs)
    lo, hi = bbox(allv)
    eyes = [o for o in objs if o["kind"] == "lens"]
    eye_z = (bbox(verts_of(eyes))[0].z + bbox(verts_of(eyes))[1].z) / 2 if eyes else None
    seat = [o for o in objs if o["kind"] in ("body",)] or [o for o in objs if o["kind"] in ("rigid", "lens")]
    slo, shi = bbox(verts_of(seat))
    dz = (EYES_Z - eye_z) if eye_z is not None else (HEAD_C.z - (slo.z + shi.z) / 2)
    if NAME in HOODED:
        dy = (FRONT_Y - 0.03) - shi.y  # in front of the balaclava / hood
    else:
        dy = FRONT_Y - shi.y
    shift = Vector((-(lo.x + hi.x) / 2, dy, dz))
    cover = [o for o in objs if o["kind"] in ("hood", "layer")]
    if NAME in HOODED and cover:
        # a hooded mask is placed by its hood: centred on the head, its crown just over the top
        clo, chi = bbox(verts_of(cover))
        shift = Vector((HEAD_C.x - (clo.x + chi.x) / 2, HEAD_C.y - (clo.y + chi.y) / 2,
                        HEAD_C.z + HEAD_HALF + 0.04 - chi.z))
    for o in objs:
        transform(o, lambda p: p + shift)
    return rigid_scale


def seat_rim(objs):
    """Bring the face piece's back onto the face: body vertices behind the face plane, or within
    the seal's depth in front of it, are laid on the plane, so the rim meets the face all round."""
    body = [o for o in objs if o["kind"] == "body"]
    if not body:
        return
    for o in body:
        def lay(p):
            if p.y > FRONT_Y - 0.004 and abs(p.x) < HEAD_HALF and abs(p.z - HEAD_C.z) < HEAD_HALF:
                p.y = FRONT_Y - 0.004
            return p
        transform(o, lay)


# ------------------------------------------------------------------------------------------------
# fitting the wraps, layers and hood to the head
# ------------------------------------------------------------------------------------------------

def head_proxy():
    bpy.ops.mesh.primitive_cube_add(size=2 * HEAD_HALF, location=HEAD_C)
    proxy = bpy.context.active_object
    proxy.name = "_HeadProxy"
    bev = proxy.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.1
    bev.segments = 6
    W.apply_modifiers(proxy)
    sub = proxy.modifiers.new("Sub", "SUBSURF")
    sub.levels = 2
    sub.subdivision_type = "SIMPLE"
    W.apply_modifiers(proxy)
    proxy.data.transform(proxy.matrix_world)  # world space, so closest-point lookups need no transform
    proxy.matrix_world = Matrix.Identity(4)
    PROXY[:] = [proxy]
    return proxy


def join_segments(objs):
    """Straps come as many short segment objects (strap_crown_0 .. _27): one object per strap."""
    by = {}
    rest = []
    for o in objs:
        if o["kind"] in ("wrap", "layer", "hood"):
            base = re.sub(r"(_\d+)+$", "", o.name.split(".")[0])
            by.setdefault((o["kind"], base), []).append(o)
        else:
            rest.append(o)
    for (kind, base), group in by.items():
        joined = W.join_group(group, base) if len(group) > 1 else group[0]
        joined["kind"] = kind
        rest.append(joined)
    return rest


def keep_outer(obj, below=None):
    """Only the faces looking away from the head survive (a band's outer side); faces below
    `below` are cut (a hood's cape, a scarf's tails)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        out = (c - HEAD_C).normalized()
        if f.normal.dot(out) < 0.25 or (below is not None and c.z < below):
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def outward(obj, proxy):
    """Every face's normal pointing away from the head (a wrap can fold over during the fit), so
    the thickness added next grows outward, never into the head."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    for f in bm.faces:
        ok, _, n, _ = proxy.closest_point_on_mesh(f.calc_center_median())
        if ok and f.normal.dot(n) < 0:
            f.normal_flip()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


CAPS = {"wrap": 110, "layer": 300, "hood": 380}  # triangles per fitted sheet, before thickness


def fit_to_head(obj, proxy, offset, thickness, below=None):
    """A band, layer or hood refitted to the head: its outer side kept, reduced, wrapped onto
    the rounded head at `offset`, faced outward and given `thickness` outward."""
    keep_outer(obj, below)
    if len(obj.data.polygons) == 0:
        return False
    cap = CAPS[obj["kind"]]
    have = tri_total([obj])
    if have > cap:
        dec = obj.modifiers.new("Reduce", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = cap / have
        W.apply_modifiers(obj)
    sw = obj.modifiers.new("Fit", "SHRINKWRAP")
    sw.target = proxy
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.wrap_mode = "OUTSIDE_SURFACE"
    sw.offset = offset
    W.apply_modifiers(obj)
    outward(obj, proxy)
    sol = obj.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 1.0
    sol.use_rim = True
    sol.use_even_offset = False
    W.apply_modifiers(obj)
    return True


def ride(obj, proxy, lift):
    """Move a buckle or cord onto the fitted surface: its centre to the nearest point of the head
    proxy, `lift` out along the surface normal."""
    c = centroid(obj)
    ok, loc, normal, _ = proxy.closest_point_on_mesh(c)
    if not ok:
        return
    target = loc + normal * lift
    transform(obj, lambda p: p + (target - c))


def on_head(p, proxy, lift):
    """The point on the rounded head nearest p, `lift` out along its normal, and the normal."""
    ok, loc, normal, _ = proxy.closest_point_on_mesh(p)
    return (loc + normal * lift, normal) if ok else (p, (p - HEAD_C).normalized())


def catmull(points, per=8):
    out = []
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(points[-1])
    return out


def band(name, waypoints, width, proxy):
    """A rubber strap along `waypoints`, laid on the head: STRAP_OFF off it, STRAP_T thick,
    `width` across, its sides along the head's surface."""
    # the curve is drawn outside the head and then laid on it, so it rounds the corners instead of
    # cutting through them (points inside a corner would all land on the same spot)
    out = [HEAD_C + (p - HEAD_C) * 1.35 for p in waypoints]
    path = []
    for q in catmull(out, 10):
        p, n = on_head(q, proxy, STRAP_OFF)
        if not path or (p - path[-1][0]).length > 0.02:
            path.append((p, n))
    bm = bmesh.new()
    rings = []
    for i, (p, n) in enumerate(path):
        a = path[max(i - 1, 0)][0]
        b = path[min(i + 1, len(path) - 1)][0]
        t = (b - a).normalized()
        side = n.cross(t).normalized() * (width / 2)
        rings.append([bm.verts.new(v) for v in (p - side, p + side, p + side + n * STRAP_T, p - side + n * STRAP_T)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


PAD_Z = HEAD_C.z + 0.08  # where the straps meet at the back of the head
BACK_Y = HEAD_C.y + HEAD_HALF


def straps(objs, proxy):
    """The owner's straps were made for a real head (they reach only 0.13 m back from the face):
    on the blocky head they're rebuilt as bands from where each meets the mask, round the head,
    to a pad at the back. Their material is the owner's strap rubber."""
    old = [o for o in objs if o["kind"] == "wrap" and o.name.startswith("strap_")]
    if not old:
        return objs
    mat = old[0].material_slots[0].material if old[0].material_slots else None
    starts = []
    for o in old:
        vs = [v.co.copy() for v in o.data.vertices]
        if "crown" in o.name:
            starts.append(("crown", 0, min(vs, key=lambda v: v.y - v.z)))  # where it leaves the top
            continue
        for sgn in (-1, 1):
            mine = [v for v in vs if v.x * sgn > 0.05]
            if mine:
                starts.append((o.name, sgn, min(mine, key=lambda v: v.y)))
    objs = [o for o in objs if o not in old]
    for o in old:
        bpy.data.objects.remove(o)
    new = []
    for name, sgn, s in starts:
        if name == "crown":
            pts = [s, Vector((0.0, -0.35, HEAD_C.z + HEAD_HALF)), Vector((0.0, 0.3, HEAD_C.z + HEAD_HALF)),
                   Vector((0.0, BACK_Y, PAD_Z + 0.07))]
            w = 0.08
        else:
            upper = s.z > HEAD_C.z + 0.05
            end_z = PAD_Z + (0.05 if upper else -0.05)
            pts = [s, Vector((sgn * HEAD_HALF, -0.25, s.z)), Vector((sgn * HEAD_HALF, 0.3, (s.z + end_z) / 2)),
                   Vector((sgn * 0.07, BACK_Y, end_z))]
            w = 0.09
        b = band(f"{name}_{'L' if sgn > 0 else 'R' if sgn < 0 else 'C'}", pts, w, proxy)
        if mat:
            b.data.materials.append(mat)
        b["kind"] = "wrap"
        new.append(b)
    return objs + new


def shell(name, sources, proxy, offset, thickness, below):
    """A hood, balaclava or scarf as a close shell of the head: the rounded head grown by
    `offset`, kept only where the owner's piece covers it (seen from the head's centre), cut at
    `below`, `thickness` thick. Keeps the owner's coverage (face opening, eye holes) and material;
    the folds go to the baked cloth."""
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    trees = [BVHTree.FromObject(o, deps) for o in sources]
    mesh = shell_base()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    covered = {}
    for v in bm.verts:
        d = v.co - HEAD_C
        reach = d.length * 1.8
        hit = False
        for t in trees:
            loc, _, _, dist = t.ray_cast(HEAD_C, d.normalized(), reach)
            if loc is not None:
                hit = True
                break
        covered[v.index] = hit
        v.co = v.co + v.normal * offset
    # uncovered faces go, and the head's underside (it sits on the neck; nothing shows there)
    gone = [f for f in bm.faces if not all(covered[v.index] for v in f.verts) or f.normal.z < -0.6]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    mat = sources[0].material_slots[0].material if sources[0].material_slots else None
    if mat:
        mesh.materials.append(mat)
    sol = obj.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 1.0
    sol.use_rim = True
    W.apply_modifiers(obj)
    return obj


def shell_base():
    """A coarser rounded head than the fitting proxy: shells are whole surfaces, not points."""
    bpy.ops.mesh.primitive_cube_add(size=2 * HEAD_HALF, location=HEAD_C)
    base = bpy.context.active_object
    bev = base.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.1
    bev.segments = 3
    sub = base.modifiers.new("Sub", "SUBSURF")
    sub.levels = 1
    sub.subdivision_type = "SIMPLE"
    W.apply_modifiers(base)
    base.data.transform(base.matrix_world)
    mesh = base.data
    bpy.data.objects.remove(base)
    return mesh


def shells(objs, proxy):
    """The IMP masks' hood, balaclava and scarf, each refitted as a shell (`shell`)."""
    plan = [
        ("hood", "hood_canvas", ("hood_", "shroud_"), HOOD_OFF, HOOD_T),
        ("layer", "balaclava", ("balaclava",), LAYER_OFF, LAYER_T),
        ("layer", "scarf", ("face_wrap",), LAYER_OFF + LAYER_T + 0.004, LAYER_T),
    ]
    for kind, name, prefixes, off, thick in plan:
        sources = [o for o in objs if o.name.startswith(prefixes) and o["kind"] in ("hood", "layer")]
        if not sources:
            continue
        made = shell(name, sources, proxy, off, thick, JAW_Z)
        made["kind"] = kind
        for o in sources:
            objs.remove(o)
            bpy.data.objects.remove(o)
        if len(made.data.polygons):
            objs.append(made)
        else:
            bpy.data.objects.remove(made)
    return objs


def fit(objs, proxy):
    objs = straps(objs, proxy)
    objs = shells(objs, proxy)
    kept = []
    for o in objs:
        k = o["kind"]
        ok = True
        if k == "wrap" and o.name.startswith("rear_pad"):
            # the pad the straps meet at: moved to the back of the head first
            c = centroid(o)
            transform(o, lambda p, c=c: p + (Vector((0.0, BACK_Y + 0.05, PAD_Z)) - c))
            ok = fit_to_head(o, proxy, STRAP_OFF + STRAP_T, STRAP_T)
        elif k == "wrap" and not o.name.startswith(("strap_", "crown")):
            ok = fit_to_head(o, proxy, STRAP_OFF, STRAP_T)
        elif k in ("layer", "hood"):
            ok = True  # shells, made in shells()
        if ok:
            kept.append(o)
        else:
            bpy.data.objects.remove(o)
    for o in kept:
        if o["kind"] == "rider":
            ride(o, proxy, STRAP_OFF + STRAP_T + 0.01)
    return kept


def seat_hooded(objs):
    """A hooded mask's goggles and filter, seated on the blocky head: the owner's are placed round
    a taller real head, so they'd sit low. Each assembly keeps its shape and its bearing round the
    head; goggles go to eye height, a filter to the mouth, and each is pressed onto the cloth."""
    stiff = [o for o in objs if o["kind"] in ("rigid", "filter", "lens")]
    for group in clusters(stiff, 0.04):
        pts = verts_of(group)
        c = sum(pts, Vector()) / len(pts)
        has_glass = any(o["kind"] == "lens" for o in group)
        lift = Vector((0.0, 0.0, (EYES_Z if has_glass else HEAD_C.z - 0.22) - c.z))
        for o in group:
            transform(o, lambda p, d=lift: p + d)
        if has_glass:  # the goggles' band goes up with them
            for o in objs:
                if o.name.startswith("goggle_band"):
                    transform(o, lambda p, d=lift: p + d)
        pts = verts_of(group)
        c = sum(pts, Vector()) / len(pts)
        out = Vector((c.x - HEAD_C.x, c.y - HEAD_C.y, 0.0)).normalized()
        gap = min(head_distance(p) for p in pts)
        push = out * ((HOOD_OFF + HOOD_T + 0.01) - gap)
        for o in group:
            transform(o, lambda p, d=push: p + d)


# ------------------------------------------------------------------------------------------------
# the Strannik's filter: the GM-41's own canister
# ------------------------------------------------------------------------------------------------

def strannik_filter(objs, scale):
    donor = import_obj(SOURCES["MaskGM41Shakhta"])
    keep = [o for o in donor if o["kind"] == "filter" or o.name.startswith(("port_thread", "port_neck"))]
    for o in donor:
        if o not in keep:
            bpy.data.objects.remove(o)
    lo, hi = bbox(verts_of(keep))
    back = Vector(((lo.x + hi.x) / 2, hi.y, (lo.z + hi.z) / 2))  # where it screws on (faces -Y)
    face = [o for o in objs if o["kind"] in ("layer", "hood")]
    flo, fhi = bbox(verts_of(face))
    mouth = Vector((0.0, flo.y - 0.005, HEAD_C.z - 0.22))
    for o in keep:
        transform(o, lambda p: mouth + (p - back) * scale)
        if o["kind"] != "filter":
            o["kind"] = "rigid"
    return objs + keep


# ------------------------------------------------------------------------------------------------
# reduction, materials, groups
# ------------------------------------------------------------------------------------------------

def quads(obj):
    """The OBJ is all triangles; most parts are revolved or swept quad grids underneath."""
    W.select_only([obj])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.tris_convert_to_quads(face_threshold=math.radians(40), shape_threshold=math.radians(40))
    bpy.ops.object.mode_set(mode="OBJECT")


def unsubdivide(obj, iterations):
    dec = obj.modifiers.new("Reduce", "DECIMATE")
    dec.decimate_type = "UNSUBDIV"
    dec.iterations = iterations
    W.apply_modifiers(obj)


def reduce(objs):
    """The rigid and body parts down to what's left of the budget once the fitted wraps are
    counted (those are reduced before their fit, so their points stay on the head). Revolved
    and swept parts lose every other ring and segment (un-subdivide), biggest first, which keeps
    ribs, rings and grilles whole; edge-collapse only finishes off the smooth rubber if needed."""
    fitted = [o for o in objs if o["kind"] in ("wrap", "layer", "hood")]
    glass = [o for o in objs if o["kind"] == "lens"]  # kept whole: it's what you look through
    objs = [o for o in objs if o not in fitted and o not in glass]
    budget = BUDGET - tri_total(fitted) - tri_total(glass)
    for o in objs:
        if tri_total([o]) >= 96:
            quads(o)
    for _ in range(3):
        if tri_total(objs) <= budget:
            break
        for o in sorted(objs, key=lambda o: -tri_total([o])):
            if tri_total(objs) <= budget:
                break
            if tri_total([o]) >= 96 and o["kind"] != "body":  # the face piece is what people see
                unsubdivide(o, 1)
    over = tri_total(objs) - budget
    if over > 0:
        smooth = [o for o in objs if o["kind"] == "body" and tri_total([o]) >= 96]
        have = tri_total(smooth)
        if have:
            ratio = max(0.5, (have - over) / have)
            for o in smooth:
                dec = o.modifiers.new("Reduce", "DECIMATE")
                dec.decimate_type = "COLLAPSE"
                dec.ratio = ratio
                dec.use_collapse_triangulate = True
                W.apply_modifiers(o)


def materials():
    return {
        "mask_rubber": W.make_material("Mask_Rubber", "Bakelite", base="#141514", light="#222322"),
        "strap_rubber": W.make_material("Mask_Strap", "Bakelite", base="#18191a", light="#252627"),
        "weathered_steel": W.make_material("Mask_Steel", "Steel", base="#3a3732", tint="#4a463e", wear="#8c8a84"),
        "dark_steel": W.make_material("Mask_DarkSteel", "Steel", base="#1e2023", tint="#272a2e", wear="#6f7276"),
        "lens_glass": W.make_material("Mask_Glass", "Paint", base="#0e1214", steel="#3a4246"),
        "repair_tape": W.make_material("Mask_Tape", "Tape", base="#4d4b3b", dark="#2b2a20"),
        "filter_olive_paint": W.make_material("Mask_FilterPaint", "Paint", base="#3c412c", steel="#7d7f78"),
        "stencil_paint": W.make_material("Mask_Stencil", "Paint", base="#8a8770", steel="#9a9c98"),
        "hood_canvas": W.make_material("Mask_Canvas", "Canvas", base="#4f4c37", dark="#33311f"),
        "balaclava_wool": W.make_material("Mask_Wool", "Wool", base="#3b3833", dark="#272522", stripe="#3b3833",
                                          stripes=(9.0, 9.1)),
        "scarf_cotton": W.make_material("Mask_Scarf", "Fabric", base="#5e5643", dark="#3f3a2d", bleach="#7a705a",
                                        bottom=-0.5, mud_amt=0.3),
    }


def assign(objs, M):
    for o in objs:
        name = o.material_slots[0].material.name.split(".")[0] if o.material_slots else "mask_rubber"
        mat = M.get(name, M["mask_rubber"])
        o.data.materials.clear()
        o.data.materials.append(mat)
        for poly in o.data.polygons:
            poly.use_smooth = True
        if o["kind"] == "lens":
            o["group"] = "Lens"
        elif o["kind"] == "filter":
            o["group"] = "Filter"
        else:
            o["group"] = "Body"
    # two canisters (the PV-12): one part each, split by side (Blender's .001 suffixes don't
    # follow the sides)
    filters = [o for o in objs if o["kind"] == "filter"]
    xs = [centroid(o).x for o in filters]
    if xs and min(xs) < -0.1 and max(xs) > 0.1:
        for o, x in zip(filters, xs):
            o["group"] = "Filter" if x > 0 else "Filter2"


SHOTS = {
    "front34": ((-2.6, -4.2, 2.0), (0, -0.3, 1.35), dict(lens=50), (1200, 1200)),
    "side": ((4.6, -0.6, 1.6), (0, -0.2, 1.35), dict(lens=50), (1200, 1200)),
    "back34": ((2.8, 4.0, 2.2), (0, 0.2, 1.4), dict(lens=50), (1200, 1200)),
}


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    rig_col = bpy.data.collections.new("FitRig")
    scene.collection.children.link(rig_col)
    W.r15_fit_rig(rig_col)
    objs = import_obj(SOURCES[NAME])
    scale = place(objs)
    seat_rim(objs)
    proxy = head_proxy()
    objs = join_segments(objs)
    objs = fit(objs, proxy)
    if NAME in HOODED:
        seat_hooded(objs)
    if NAME == "MaskIMPStrannik":
        objs = strannik_filter(objs, scale)
    reduce(objs)
    line = fit_report(objs)
    PROXY.clear()
    bpy.data.objects.remove(proxy)
    if STAGE == "report":
        return
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    M = materials()
    assign(objs, M)
    groups = ["Body", "Lens", "Filter", "Filter2"]
    shots = [(k, *v) for k, v in SHOTS.items()]
    W.finish(NAME, ROOT, STAGE, col, M, objs, groups, {"Mount": Vector((0, 0, 0))}, shots, W.FLAT, tex=1024,
             notes=f"Modelled in UpperTorso space; worn on the Head (centre {tuple(HEAD_C)}). {line}")


if __name__ == "__main__":
    main()
