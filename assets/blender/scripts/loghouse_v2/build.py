"""Geometry of the v2 log house test piece (SHEET: LOG TERRACE HOUSE, test piece per BLENDER BUILD
QUALITY C6): one outside corner of the front (eave) wall and the side (gable) wall, one window with
its frame, glass and carved surround, the boarded corner with its downpipe, the plinth, and one
eave corner with roof iron.

Every object ends with a material slot named for its texture set (LH_Logs, LH_Trim, LH_Roof,
LH_Glass, LH_Plinth, LH_Metal) and UVs laid out for that set (textures.py)."""

import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import geo, layout as L, logs as LG

Z = Vector((0, 0, 1))
ROOT = None
SETS = ("LH_Logs", "LH_Trim", "LH_Roof", "LH_Glass", "LH_Plinth", "LH_Metal")

# roof atlas (2048): 16 panel tiles in two rows (256 x 640 px = 2.0 x 5.0 studs) at the bottom,
# then 6 board strips of 128 px (16 studs long) above them
ROOF_PX = 2048
PANEL_W_PX, PANEL_H_PX = 256, 640
BOARD_ROW0 = 1280
BOARDS = {"cream": 0, "cream_splash": 1, "grey": 2, "dark": 3, "iron": 4, "fascia": 5}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    return m


def set_material(ob, name):
    ob.data.materials.clear()
    ob.data.materials.append(mat(name))
    for p in ob.data.polygons:
        p.material_index = 0


# ------------------------------------------------------------------ UV helpers
def strip_uv(ob, strip, rng, long_axis=None, px=ROOF_PX, row0=BOARD_ROW0, strip_px=128, per_stud=128.0, off=None):
    """Lay a board's faces along one board strip of the roof/boards atlas: u along the board's long
    axis (with a random start), v across (width or thickness, whichever the face shows)."""
    me = ob.data
    mw = ob.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    if long_axis is None:
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ext = hi - lo
        long_axis = Vector([1.0 if i == max(range(3), key=lambda k: ext[k]) else 0.0 for i in range(3)])
    la = Vector(long_axis).normalized()
    s_min = min(p.dot(la) for p in pts)
    length = max(p.dot(la) for p in pts) - s_min
    room = max(0.0, 16.0 - length)
    off = rng.uniform(0, room) if off is None else off
    v0 = (row0 + strip * strip_px) / px
    vh = strip_px / px
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    nrm_mat = mw.to_3x3().inverted().transposed()
    for poly in me.polygons:
        n = (nrm_mat @ poly.normal).normalized()
        # the cross axis: of the two axes perpendicular to la, the one most perpendicular to n
        cands = []
        for ax in (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))):
            if abs(ax.dot(la)) > 0.9:
                continue
            cands.append(ax)
        cross = min(cands, key=lambda a: abs(a.dot(n))) if cands else la.orthogonal()
        c_min = min(p.dot(cross) for p in pts)
        for li in poly.loop_indices:
            p = pts[me.loops[li].vertex_index]
            u = (p.dot(la) - s_min + off) * per_stud / px
            w = (p.dot(cross) - c_min) * per_stud / px
            layer.data[li].uv = (u, v0 + min(vh * 0.98, w % vh))


def smart_uv(objs, margin=0.004):
    """Unique unwrap of several objects together (one atlas)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=margin, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


# ------------------------------------------------------------------ logs
def wall_courses(rng, z0, top):
    ds, zs, s = LG.course_heights(rng, z0, top, L.D_BOTTOM, L.D_TOP)
    return [(k, z, d * s) for k, (z, d) in enumerate(zip(zs, ds))]


def build_logs(seed=17):
    rng = random.Random(seed)
    tables = {}
    objs = {}
    walls = {
        # wall: origin, along, out, length, first course bottom
        "F": ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0), L.FRONT_LEN, L.BEAM_TOP_FRONT),
        "S": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), L.SIDE_LEN, L.BEAM_TOP_SIDE),
    }
    w0, w1 = L.WIN_X - L.WIN_W / 2, L.WIN_X + L.WIN_W / 2
    for wall, (origin, along, out, length, z0) in walls.items():
        courses = wall_courses(rng, z0, L.LOG_TOP)
        n = len(courses)

        def spans(k, z, d, wall=wall, length=length):
            r = d / 2
            if wall == "F" and z + r * 0.7 > L.WIN_Z0 and z - r * 0.7 < L.WIN_Z1:
                return [(0.0, w0, False, True), (w1, length, True, True)]
            return [(0.0, length, False, True)]

        rot_course = 2 if wall == "S" else None

        def strip_of(row, n=n, wall=wall, rot_course=rot_course):
            k = row["course"]
            if k < (3 if wall == "S" else 2):
                if k == rot_course and row["u0"] < 1.0:
                    return "rot", None
                return "wet", None
            if k >= n - 2:
                return "sheltered", None
            if wall == "F" and row["z"] < L.WIN_Z0 and row["u0"] <= L.WIN_X <= row["u1"] and row["z"] > L.WIN_Z0 - 3.0:
                return "sill", LG.SILL_STREAK_AT - (L.WIN_X - row["u0"])
            return "clean", None

        rows = LG.log_table(seed * 31 + ord(wall), wall, courses, spans, strip_of)
        tables[wall] = rows
        b = geo.Builder()
        for row in rows:
            b.add(LG.log_mesh(row, origin, along, out))
        b.mat = [0] * len(b.f)
        ob = b.object(f"Logs_{'Front' if wall == 'F' else 'Side'}", [mat("LH_Logs")])
        objs[wall] = ob
    return objs, tables


def hewn_beam(name, size, loc, rng, along_x=True):
    """The hewn bottom course (okladnoy venets): flat-faced by the adze, edges rounded, wavy."""
    ob = geo.box_object(name, size, rng, noise=0.08, lean_deg=0.4, bevel=0.24, segments=BEAM_SEGS, subdiv=(6, 1, 1))
    ob.location = loc
    return ob


def beam_uv(ob, tile_strip, rng):
    """Beams use a log-atlas wet strip: u along their length, v round their section."""
    me = ob.data
    mw = ob.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    along_x = (max(xs) - min(xs)) > (max(ys) - min(ys))
    la = Vector((1, 0, 0)) if along_x else Vector((0, 1, 0))
    s0 = min(p.dot(la) for p in pts)
    off = rng.uniform(0, 12)
    v0 = tile_strip * LG.STRIP_PX / LG.ATLAS
    vh = LG.STRIP_PX / LG.ATLAS
    zc = sum(p.z for p in pts) / len(pts)
    oc = sum((p.y if along_x else p.x) for p in pts) / len(pts)
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            p = pts[me.loops[li].vertex_index]
            u = (p.dot(la) - s0 + off) * LG.PX_PER_STUD / LG.ATLAS
            o = (p.y if along_x else p.x) - oc
            ang = math.atan2(p.z - zc, -o)  # 0 = out of the wall (front walls face -y / -x)
            v = v0 + vh * min(0.999, max(0.0, (ang + LG.ARC) / (2 * LG.ARC)))
            layer.data[li].uv = (min(SIDE_U, u), v)


SIDE_U = LG.SIDE_PX / LG.ATLAS - 0.001


def build_beams(rng):
    f = hewn_beam("Beam_Front", (L.FRONT_LEN + 0.2, 1.0, L.BEAM_TOP_FRONT - L.PLINTH_TOP), (L.FRONT_LEN / 2 - 0.1 + 0.1, 0.5, (L.PLINTH_TOP + L.BEAM_TOP_FRONT) / 2), rng)
    s = hewn_beam("Beam_Side", (1.0, L.SIDE_LEN + 0.0, L.BEAM_TOP_SIDE - L.PLINTH_TOP), (0.5, L.SIDE_LEN / 2, (L.PLINTH_TOP + L.BEAM_TOP_SIDE) / 2), rng)
    for ob in (f, s):
        geo.finish(ob)
        geo.apply_transform(ob)
    beam_uv(f, 6, rng)
    beam_uv(s, 7, rng)
    for ob in (f, s):
        set_material(ob, "LH_Logs")
    return [f, s]


# ------------------------------------------------------------------ tow between courses
def build_tow(tables, seed=5):
    """Dark fibrous moss/tow in the joints, set back, fuller in places, loose strands in a few."""
    rng = random.Random(seed)
    b = geo.Builder()
    walls = {"F": ((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)), "S": ((0.0, 1.0, 0.0), (-1.0, 0.0, 0.0))}
    for wall, rows in tables.items():
        ux, uy, _ = walls[wall][0]
        nx, ny, _ = walls[wall][1]
        by_course = {}
        for r in rows:
            by_course.setdefault(r["course"], []).append(r)
        ks = sorted(by_course)
        for k in ks[:-1]:
            lo_rows, hi_rows = by_course[k], by_course[k + 1]
            for lo in lo_rows:
                for hi in hi_rows:
                    a0, a1 = max(lo["u0"], hi["u0"]), min(lo["u1"], hi["u1"])
                    if a1 - a0 < 0.3:
                        continue
                    r1, r2 = lo["d"] / 2, hi["d"] / 2
                    dz = hi["z"] - lo["z"]
                    zi = lo["z"] + (dz * dz + r1 * r1 - r2 * r2) / (2 * dz)
                    front = math.sqrt(max(0.0, r1 * r1 - (zi - lo["z"]) ** 2))
                    depth = r1 - front  # how far the crevice is behind the face
                    tile = 28 + rng.randrange(4)
                    tu, tv, ts = LG.end_tile(tile)
                    step = 0.25
                    n = max(2, int((a1 - a0) / step))
                    prev = None
                    for i in range(n + 1):
                        u = a0 + (a1 - a0) * i / n
                        fill = 0.5 + 0.5 * math.sin(u * 1.7 + k * 2.1) * math.sin(u * 0.63 + k)
                        h = 0.04 + 0.12 * max(0.0, fill) ** 1.5 + rng.uniform(0, 0.03)
                        back = depth - 0.07 - 0.03 * fill  # set back from the logs' faces, a touch proud of the crevice
                        cx = ux * u + nx * (-back + 0.0) + 0.0
                        cy = uy * u + ny * (-back)
                        # world: wall face at 0 along n; crevice depth measured into the wall (-n)
                        px = ux * u - nx * back
                        py = uy * u - ny * back
                        top = (px, py, zi + h / 2)
                        bot = (px, py, zi - h / 2)
                        mid = (px + nx * 0.02, py + ny * 0.02, zi)
                        cur = (top, mid, bot, u)
                        if prev:
                            pt, pm, pb, pu = prev
                            uu0 = tu + ts * ((pu * 0.5) % 1.0) * 0.98
                            uu1 = uu0 + ts * (u - pu) * 0.5
                            for (q0, q1, q2, q3), (va, vb) in (((pt, top, mid, pm), (1.0, 0.5)), ((pm, mid, bot, pb), (0.5, 0.0))):
                                b.poly([q0, q1, q2, q3], [(uu0, tv + ts * va), (uu1, tv + ts * va), (uu1, tv + ts * vb), (uu0, tv + ts * vb)])
                        prev = cur
                        # a loose strand now and then, hanging over the lower log's face
                        if rng.random() < 0.2 * (0.4 + fill):
                            ln = rng.uniform(0.1, 0.35)
                            sway = rng.uniform(-0.04, 0.04)
                            w = rng.uniform(0.015, 0.03)
                            p0 = (px + ux * -w, py + uy * -w, zi)
                            p1 = (px + ux * w, py + uy * w, zi)
                            p2 = (px + ux * sway + nx * 0.05, py + uy * sway + ny * 0.05, zi - ln)
                            b.poly([p0, p1, p2], [(tu + ts * 0.2, tv + ts * 0.8), (tu + ts * 0.3, tv + ts * 0.8), (tu + ts * 0.25, tv + ts * 0.2)])
    b.mat = [0] * len(b.f)
    ob = b.object("Tow", [mat("LH_Logs")])
    return ob


# ------------------------------------------------------------------ carved surround
def import_svg_piece(path, thickness, bevel=0.015):
    """Carving method step 2: read the SVG's one evenodd path (outline plus holes), fill it, extrude
    to `thickness`, bevel the edges, convert to a mesh; returns the object in photo-stud units
    (x right, y up, z out).

    Blender's SVG importer fills each sub-path on its own and stacks the fills (the frieze came in
    with 3.3x its own area of caps and its holes solid), so the path is read here and every
    sub-path goes into ONE 2D curve, where Blender's fill treats inner loops as holes."""
    import re

    with open(path, encoding="utf-8") as fh:
        d = re.search(r' d="([^"]+)"', fh.read()).group(1)
    loops = []
    for sub in re.findall(r"M([^MZ]+)Z", d):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", sub)]
        loops.append(simplify([(nums[i] / 100.0, -nums[i + 1] / 100.0) for i in range(0, len(nums) - 1, 2)], CARVE_TOL))
    assert loops, f"no path in {path}"
    piece = os.path.basename(path)[len("surround_"):-len(".svg")]
    if OPENWORK.get(piece, 1.0) > 1.0:
        # open the sawn fretwork up toward the photo's (whole-house review: read as stamped relief)
        from . import openwork
        before = openwork.open_fraction(loops)
        loops = openwork.open_up(loops, OPENWORK[piece], OPENWORK_WEB)
        print("OPENWORK", piece, "open %.0f%% -> %.0f%%" % (100 * before, 100 * openwork.open_fraction(loops)))
    if CARVE_MIN_AREA > 0 and len(loops) > 1:
        def area(lp):
            return abs(sum(lp[i][0] * lp[i - 1][1] - lp[i - 1][0] * lp[i][1] for i in range(len(lp)))) / 2
        big = max(loops, key=area)
        loops = [lp for lp in loops if lp is big or area(lp) >= CARVE_MIN_AREA]
    cu = bpy.data.curves.new(os.path.basename(path), "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = thickness / 2
    cu.bevel_depth = bevel
    cu.bevel_resolution = 0  # one chamfer segment (carving step 2: bevel 0.01-0.02, 1 segment)
    cu.resolution_u = 1
    for loop in loops:
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for pt, (x, y) in zip(sp.points, loop):
            pt.co = (x, y, 0.0, 1.0)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(os.path.basename(path), cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.view_layer.objects.active
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def normalise_svg(ob, bounds):
    """Scale and move an imported SVG mesh so its outline lands on `bounds` (photo studs)."""
    me = ob.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    bx0, by0, bx1, by1 = bounds
    # extrusion bevel adds bevel_depth round the outline; scale on the outline's span
    sx = (bx1 - bx0) / ((max(xs) - min(xs)) or 1)
    sy = (by1 - by0) / ((max(ys) - min(ys)) or 1)
    s = (sx + sy) / 2
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    tx, ty = (bx0 + bx1) / 2, (by0 + by1) / 2
    zmin = min(zs)
    zspan = (max(zs) - zmin) or 1
    for v in me.vertices:
        v.co = Vector(((v.co.x - cx) * s + tx, (v.co.y - cy) * s + ty, (v.co.z - zmin)))
    me.update()
    return s


def drop_back_faces(ob, eps=0.001):
    """Faces against the wall (normal pointing into it, at the back plane) are never seen: delete."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    # the back cap and the back half of the edge chamfer: against the wall, never seen
    kill = [f for f in bm.faces if f.normal.z < -0.25 and all(v.co.z < zmin + 0.45 * (zmax - zmin) for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


def svg_piece(name, carve_dir, meta, thickness, z_at, bevel=0.015, flip=False):
    ob = import_svg_piece(os.path.join(carve_dir, f"surround_{name}.svg"), thickness, bevel if CARVE_BEVEL is None else CARVE_BEVEL)
    normalise_svg(ob, meta["pieces"][name]["bounds"])
    ob.location = (0, 0, z_at)
    drop_back_faces(ob)
    ob.name = f"Carve_{name}"
    return ob


# level-of-detail knobs, left at the test piece's values; the whole house sets them (its budget)
BOARD_SEGS = None  # bevel segments on every board when set
CARVE_TOL = 0.0  # Douglas-Peucker tolerance (photo studs) on the carving outlines when > 0
VALANCE_PTS = (8, 10, 6)  # points per bay edge, per hole, per dot
CARVE_BEVEL = None  # overrides the carving pieces' edge bevel when set (0: none)
VALANCE_BEVEL = 0.015  # the valance board's edge bevel
CURTAIN_GRID = (28, 10)
PLAIN_MIN = False  # the minimal plain surround (budget level)
OPENWORK = {"frieze": 1.6, "crown": 1.7, "apron": 1.4}  # hole growth per carving piece (photo ~40% open)
OPENWORK_WEB = 0.05  # thinnest wooden web left between holes, photo studs (about 1.3 cm)
TWIST_SEGS = 10  # segments round the half column
TWIST_RINGS = None  # rope-twist rings per stud when set
BEAM_SEGS = 4  # bevel segments on the hewn bottom beams
CARVE_MIN_AREA = 0.0  # holes smaller than this (photo studs^2) are left out when > 0


def simplify(loop, tol):
    """Douglas-Peucker on a closed outline (keeps at least 4 points)."""
    if tol <= 0 or len(loop) < 8:
        return loop

    def dp(pts):
        if len(pts) < 3:
            return pts
        (ax, ay), (bx, by) = pts[0], pts[-1]
        dx, dy = bx - ax, by - ay
        ln = math.hypot(dx, dy) or 1e-9
        best, bi = -1.0, 0
        for i in range(1, len(pts) - 1):
            px, py = pts[i]
            d = abs(dy * (px - ax) - dx * (py - ay)) / ln
            if d > best:
                best, bi = d, i
        if best <= tol:
            return [pts[0], pts[-1]]
        return dp(pts[: bi + 1])[:-1] + dp(pts[bi:])

    # split at the two points farthest apart so the closed loop keeps its extent
    i0 = 0
    far = max(range(len(loop)), key=lambda i: (loop[i][0] - loop[0][0]) ** 2 + (loop[i][1] - loop[0][1]) ** 2)
    a = dp(loop[i0: far + 1])
    b = dp(loop[far:] + [loop[0]])
    out = a[:-1] + b[:-1]
    return out if len(out) >= 4 else loop


def board(name, x0, x1, y0, y1, z0, z1, rng, noise=0.04, bevel=0.025, segs=2, lean=0.5):
    segs = segs if BOARD_SEGS is None else min(segs, BOARD_SEGS)
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    ob = geo.box_object(name, (sx, sy, sz), rng, noise=noise, lean_deg=lean, bevel=bevel, segments=segs,
                        subdiv=(max(1, int(max(sx, sy) / 0.6)), 1, 1) if max(sx, sy) > 1.2 else (1, 1, 1))
    ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return ob


def profile_extrude(name, profile, x0, x1, returns=True):
    """A moulding: profile [(y, z)] (z out of the wall) swept along x from x0 to x1, ends mitred
    back to the wall (returns)."""
    bm = bmesh.new()
    pts = list(profile)
    r0 = [bm.verts.new((x0 - (z if returns else 0), y, z)) for y, z in pts]
    r1 = [bm.verts.new((x1 + (z if returns else 0), y, z)) for y, z in pts]
    for i in range(len(pts) - 1):
        bm.faces.new((r0[i], r1[i], r1[i + 1], r0[i + 1]))
    if returns:
        w0 = [bm.verts.new((x0, y, 0.0)) for y, z in pts]
        w1 = [bm.verts.new((x1, y, 0.0)) for y, z in pts]
        for i in range(len(pts) - 1):
            bm.faces.new((w0[i], r0[i], r0[i + 1], w0[i + 1]))
            bm.faces.new((r1[i], w1[i], w1[i + 1], r1[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    geo.link(ob)
    return ob


def baluster_profile(y0, y1, rmax):
    """A turned post: plinth, vase, beads (photo: below the X block)."""
    h = y1 - y0
    f = [(0.0, 0.85), (0.04, 0.85), (0.05, 0.95), (0.09, 0.95), (0.1, 0.7), (0.18, 0.6), (0.3, 0.85), (0.42, 1.0),
         (0.52, 0.95), (0.6, 0.7), (0.66, 0.55), (0.7, 0.6), (0.72, 0.78), (0.76, 0.78), (0.78, 0.6), (0.84, 0.55),
         (0.88, 0.7), (0.92, 0.85), (0.96, 0.85), (1.0, 0.7)]
    return [(y0 + h * a, rmax * r) for a, r in f]


def drop_profile(y_top, length, rmax):
    f = [(0.0, 0.7), (0.08, 0.7), (0.12, 0.95), (0.2, 1.0), (0.32, 0.75), (0.42, 0.55), (0.55, 0.8), (0.7, 0.9),
         (0.82, 0.6), (0.92, 0.3), (1.0, 0.02)]
    return [(y_top - length * a, rmax * r) for a, r in f]


def finial_profile(y0, h, rmax):
    f = [(0.0, 0.8), (0.1, 0.8), (0.2, 0.55), (0.4, 0.9), (0.55, 1.0), (0.7, 0.75), (0.82, 0.35), (0.9, 0.45), (1.0, 0.05)]
    return [(y0 + h * a, rmax * r) for a, r in f]


def build_surround(carve_dir, rng, variant="full", kx=0.0, name="Surround"):
    """The whole nalichnik in photo studs (x from the opening centre, y up from the glass bottom,
    z out from the wall face), then scaled by SURROUND_SCALE in x and y and placed.

    variant: "full" (the photo's), "broken_crown" (the crest split and half fallen), "no_apron"
    (the apron and pendant gone, one drop left), "plain" (the back and gable windows: the same
    boards, cornice and sill without the sawn fretwork). kx shifts the kit along x so variants bake
    apart (whole house: every window is an instance of one of these)."""
    import json

    meta = json.load(open(os.path.join(carve_dir, "surround.json")))
    parts = []
    plain = variant == "plain"
    # posts: backing boards, X blocks, turned balusters, rope-twist columns, capitals and consoles
    for s in (-1, 1):
        xa, xb = (2.0, 2.75) if s > 0 else (-2.75, -2.0)
        xc = s * 2.375
        parts.append(board(f"PostBoard{s}", xa, xb, -0.95, 7.0, 0.0, 0.1, rng, noise=0.03, bevel=0.02, segs=1))
        if not (plain and PLAIN_MIN):  # minimal plain surround: boards, cornice, sill and apron only
            parts.append(board(f"PostBlock{s}", xc - 0.3, xc + 0.3, 2.6, 3.2, 0.08, 0.3, rng, noise=0.02, bevel=0.025, segs=1))
        # rope-twist below the block too, as in the photo (review round 2: balusters read wrong)
        if not plain:
            # 18 rings a stud: 4 under-sampled the 0.62 pitch and the rope read as lumps (review)
            bal = geo.twisted(f"TwistLow{s}", -0.4, 2.6, 0.2, starts=3, pitch=0.62, depth=0.32, segments=TWIST_SEGS, rings_per_stud=TWIST_RINGS or 18)
            bal.location = (xc, 0, 0.1)
            parts.append(bal)
            # the pierced side ear outside the post
            ear = svg_piece("ear", carve_dir, meta, 0.07, 0.02)
            if s < 0:
                ear.scale = (-1, 1, 1)
            parts.append(ear)
        else:
            parts.append(board(f"PostFace{s}", xc - 0.22, xc + 0.22, -0.4, 6.15, 0.08, 0.2, rng, noise=0.02, bevel=0.02, segs=1))
        if not (plain and PLAIN_MIN):
            parts.append(board(f"PostFoot{s}", xc - 0.32, xc + 0.32, -0.95, -0.4, 0.06, 0.32, rng, noise=0.02, bevel=0.025, segs=1))
        if not plain:
            tw = geo.twisted(f"Twist{s}", 3.25, 6.15, 0.2, starts=3, pitch=0.62, depth=0.32, segments=TWIST_SEGS, rings_per_stud=TWIST_RINGS or 18)
            tw.location = (xc, 0, 0.1)
            parts.append(tw)
        for y in (3.2, 6.15) if not plain else ():
            col = geo.lathe(f"Collar{s}{y}", [(y - 0.05, 0.25), (y + 0.05, 0.25)], 6, arc=math.pi, cap_top=False)
            col.location = (xc, 0, 0.1)
            parts.append(col)
        if plain and PLAIN_MIN:
            continue
        parts.append(board(f"PostCap{s}", xc - 0.34, xc + 0.34, 6.15, 7.0, 0.06, 0.32, rng, noise=0.02, bevel=0.025, segs=1))
        if plain:
            continue  # no console or cross on a plain surround
        # the scroll console on the post's outer side
        con = svg_piece("console", carve_dir, meta, 0.16, 0.0)
        con.rotation_euler = (0.0, 0.0, 0.0)
        if s < 0:
            con.scale = (-1, 1, 1)
        con.location = (s * 2.72, 0.0, 0.0)
        parts.append(con)
        cross = svg_piece("post_cross", carve_dir, meta, 0.05, 0.3)
        cross.location = (xc, 2.9, 0.3)
        parts.append(cross)
    # head board over the frame, frieze panel, its end blocks and rosettes
    parts.append(board("HeadBoard", -2.0, 2.0, 6.2, 7.0, 0.0, 0.1, rng, noise=0.02, bevel=0.02, segs=1))
    if plain:
        parts.append(board("FriezePlain", -2.15, 2.15, 7.0, 8.5, 0.0, 0.1, rng, noise=0.02, bevel=0.02, segs=1))
    else:
        fr = svg_piece("frieze", carve_dir, meta, 0.08, 0.08)
        parts.append(fr)
    for s in (-1, 1):
        xc = s * 2.375
        if plain and PLAIN_MIN:
            continue
        parts.append(board(f"FriezeEnd{s}", xc - 0.24, xc + 0.24, 7.0, 8.5, 0.04, 0.22, rng, noise=0.02, bevel=0.025, segs=1))
        for y in (7.4, 8.05) if not plain else ():
            ro = svg_piece("rosette", carve_dir, meta, 0.06, 0.22)
            ro.location = (xc, y, 0.22)
            parts.append(ro)
    # cornice (stepped moulding with returns) and the crown on it, corner finials
    corn = profile_extrude("Cornice", [(8.5, 0.12), (8.58, 0.2), (8.64, 0.28), (8.72, 0.3), (8.76, 0.38), (8.82, 0.45),
                                       (8.95, 0.45), (8.95, 0.0)], -2.95, 2.95)
    parts.append(corn)
    if not plain:
        cr = svg_piece("crown", carve_dir, meta, 0.08, 0.3)  # stands on the cornice top, behind its lip
        if variant == "broken_crown":
            # the crest split along the grain right of centre; that half fell, this one leans
            bm = bmesh.new()
            bm.from_mesh(cr.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x > 0.35], context="FACES")
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
            bm.to_mesh(cr.data)
            bm.free()
            piv = Vector((0.35, 8.95, 0.3))
            cr.data.transform(Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-7.0), 4, "Z") @ Matrix.Translation(-piv))
        parts.append(cr)
        for s in (-1, 1):
            if variant == "broken_crown" and s > 0:
                continue
            fin = geo.lathe(f"Finial{s}", finial_profile(8.95, 0.45, 0.11), 6, arc=2 * math.pi)
            fin.location = (s * 2.72, 0, 0.3)
            parts.append(fin)
    # sill box (top sloping out, front face, drip), apron panel, end blocks, moulding, drops, pendant
    sill_top = profile_extrude("SillTop", [(-0.42, 0.0), (-0.42, 0.62), (-0.36, 0.66), (-0.3, 0.62), (-0.24, 0.0)], -2.9, 2.9)
    parts.append(sill_top)
    parts.append(board("SillFront", -2.85, 2.85, -1.02, -0.42, 0.42, 0.56, rng, noise=0.02, bevel=0.02, segs=1))
    if variant in ("full", "broken_crown"):
        ap = svg_piece("apron", carve_dir, meta, 0.08, 0.06)
        parts.append(ap)
    elif plain:
        parts.append(board("ApronPlain", -2.15, 2.15, -1.6, -1.02, 0.0, 0.08, rng, noise=0.02, bevel=0.02, segs=1))
    for s in (-1, 1):
        xc = s * 2.375
        if plain and PLAIN_MIN:
            continue
        parts.append(board(f"ApronEnd{s}", xc - 0.24, xc + 0.24, -1.6, -1.02, 0.02, 0.22, rng, noise=0.02, bevel=0.02, segs=1))
        if not plain:
            ro = svg_piece("rosette", carve_dir, meta, 0.06, 0.22)
            ro.location = (xc, -1.31, 0.22)
            parts.append(ro)
        if (variant == "no_apron" and s > 0) or (plain and PLAIN_MIN):
            continue  # this drop was knocked off with the apron; plain surrounds have none
        dr = geo.lathe(f"Drop{s}", drop_profile(-1.75, 0.62, 0.14), 6, arc=2 * math.pi)
        dr.location = (xc, 0, 0.16)
        parts.append(dr)
    parts.append(profile_extrude("ApronMould", [(-1.75, 0.0), (-1.75, 0.2), (-1.7, 0.26), (-1.6, 0.26), (-1.6, 0.0)], -2.7, 2.7))
    if variant in ("full", "broken_crown"):
        pe = svg_piece("pendant", carve_dir, meta, 0.07, 0.08)
        parts.append(pe)
    for o in parts:
        if o.modifiers:
            geo.apply_modifiers(o)
    print("SURROUND_PARTS", sorted(((geo.tris(o), o.name) for o in parts), reverse=True)[:40])
    sur = geo.join(parts, name)
    geo.apply_transform(sur)
    geo.clean(sur, 0.0004)
    geo.finish(sur, weighted=True)
    # photo studs -> game studs, and stand it on the wall: local (x, y, z) -> world (x, -z, y)
    s = L.SURROUND_SCALE
    sur.matrix_world = Matrix.Translation((L.WIN_X + kx, -0.08, L.WIN_Z0)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((s * L.SX, s * L.SZ, 1.0, 1.0))
    geo.apply_transform(sur)
    set_material(sur, "LH_Trim")
    return sur


# ------------------------------------------------------------------ window
_PANES_36 = [
    # name, x0, x1, z0, z1 (drawn for the 3.6 x 6.2 opening: x from centre, z up from its bottom), state
    ("Top", -1.62, 1.62, 3.98, 5.96, "dirty"),
    ("LSmall", -1.62, -0.06, 3.0, 3.72, "missing"),
    ("RSmall", 0.06, 1.62, 3.0, 3.72, "dirty"),
    ("LBig", -1.62, -0.06, 0.2, 2.9, "boarded"),
    ("RBig", 0.06, 1.62, 0.2, 2.9, "cracked"),
]
PANES = [(n, a * L.SX, b * L.SX, c * L.SZ, d * L.SZ, st) for n, a, b, c, d, st in _PANES_36]
# (kit x offset, panes) for every glass variant built; the glass texture bakes each at its offset
GLASS_VARIANTS = [(0.0, PANES)]


def build_window(rng, panes=None, kx=0.0, tag_name="", lite=False):
    """Double wooden frames in a jamb-lined opening: outer frame 0.3-0.5 behind the log face, inner
    frame 0.9-1.05, glazing bars, each pane its own state, a dark room with a curtain behind."""
    panes = PANES if panes is None else panes
    x0, x1 = L.WIN_X + kx - L.WIN_W / 2, L.WIN_X + kx + L.WIN_W / 2
    z0, z1 = L.WIN_Z0, L.WIN_Z1
    trim = []
    cx = L.WIN_X + kx
    # jamb liner (covers the cut log ends inside the reveal)
    trim.append(board("JambL", x0 - 0.05, x0 + 0.1, -0.05, 1.15, z0 - 0.05, z1 + 0.05, rng, noise=0.02, bevel=0.015))
    trim.append(board("JambR", x1 - 0.1, x1 + 0.05, -0.05, 1.15, z0 - 0.05, z1 + 0.05, rng, noise=0.02, bevel=0.015))
    trim.append(board("JambHead", x0, x1, -0.05, 1.15, z1 - 0.1, z1 + 0.05, rng, noise=0.02, bevel=0.015))
    trim.append(board("JambSill", x0, x1, -0.05, 1.15, z0 - 0.05, z0 + 0.08, rng, noise=0.02, bevel=0.015))
    # the frames: (depth y0, y1)
    for tag, ya, yb, out_open in (("Out", 0.3, 0.5, 1.5),) + ((() if lite else (("In", 0.88, 1.03, -0.8),))):
        m = 0.2  # frame member width
        trim.append(board(f"Fr{tag}L", x0 + 0.08, x0 + 0.08 + m, ya, yb, z0 + 0.08, z1 - 0.1, rng, noise=0.015, bevel=0.02))
        trim.append(board(f"Fr{tag}R", x1 - 0.08 - m, x1 - 0.08, ya, yb, z0 + 0.08, z1 - 0.1, rng, noise=0.015, bevel=0.02))
        trim.append(board(f"Fr{tag}T", x0 + 0.08, x1 - 0.08, ya, yb, z1 - 0.1 - m, z1 - 0.1, rng, noise=0.015, bevel=0.02))
        trim.append(board(f"Fr{tag}B", x0 + 0.08, x1 - 0.08, ya, yb, z0 + 0.08, z0 + 0.08 + 0.22, rng, noise=0.015, bevel=0.02))
        # transom, mullion, casement rails
        trim.append(board(f"Fr{tag}Transom", x0 + 0.2, x1 - 0.2, ya, yb, z0 + 3.8 * L.SZ, z0 + 3.98 * L.SZ, rng, noise=0.015, bevel=0.02))
        trim.append(board(f"Fr{tag}Mull", cx - 0.07, cx + 0.07, ya, yb, z0 + 0.2, z0 + 3.8 * L.SZ, rng, noise=0.015, bevel=0.015))
        for s in (() if lite else (-1, 1)):
            xa, xb = (cx + 0.07, x1 - 0.2) if s > 0 else (x0 + 0.2, cx - 0.07)
            trim.append(board(f"Fr{tag}Rail{s}", xa, xb, ya + 0.02, yb - 0.02, z0 + 2.9 * L.SZ, z0 + 3.0 * L.SZ, rng, noise=0.015, bevel=0.012))
    for o in trim:
        geo.finish(o)
        geo.apply_transform(o)
    frames = geo.join(trim, "WindowFrames" + tag_name)
    set_material(frames, "LH_Trim")
    # glass: outer panes at y 0.4, inner at 0.96; per-pane states
    glass = []
    shards = []
    for name, a, b_, c, d, state in panes:
        if state == "boarded":
            # boarded up from the street: three boards nailed over the outer frame, one slipped
            for k, (za, zb, lean) in enumerate(((0.35, 0.95, 1.5), (1.15, 1.75, -2.5), (1.95, 2.5, 6.0))):
                bo = board(f"BoardUp{k}", cx + a - 0.12, cx + b_ + 0.1, 0.16, 0.25, z0 + za * L.SZ, z0 + zb * L.SZ, rng, noise=0.05, bevel=0.015, lean=lean)
                geo.finish(bo)
                geo.apply_transform(bo)
                shards.append(bo)
        for tag, yg in (("O", 0.4), ("I", 0.955)):
            if lite and tag == "I":
                continue
            if state == "missing" and tag == "I":
                continue  # both panes are gone: the room shows through
            if state == "missing" and tag == "O":
                # the outer pane is gone: a few shards left in the putty, the rest on the sill and ground
                for k in range(3):
                    w = rng.uniform(0.1, 0.25)
                    h = rng.uniform(0.12, 0.3)
                    xs = cx + rng.uniform(a + 0.05, b_ - 0.25)
                    zs = z0 + (c if k < 2 else d - h)
                    sh = bpy.data.meshes.new(f"Shard{k}")
                    sh.from_pydata([(xs, yg, zs), (xs + w, yg, zs), (xs + w * rng.uniform(0.2, 0.8), yg, zs + h)], [], [(0, 1, 2)])
                    so = bpy.data.objects.new(f"Shard{name}{k}", sh)
                    geo.link(so)
                    shards.append(so)
                continue
            if False and state == "boarded" and tag == "I":
                bo = board("InsideBoard", cx + a - 0.05, cx + b_ + 0.05, 1.08, 1.16, z0 + c + 0.3, z0 + c + 1.1, rng, noise=0.04, bevel=0.015, lean=3.0)
                geo.finish(bo)
                geo.apply_transform(bo)
                bo2 = board("InsideBoard2", cx + a - 0.08, cx + b_ + 0.02, 1.08, 1.16, z0 + c + 1.5, z0 + c + 2.2, rng, noise=0.04, bevel=0.015, lean=4.0)
                geo.finish(bo2)
                geo.apply_transform(bo2)
                shards += [bo, bo2]
            me = bpy.data.meshes.new(f"Glass{name}{tag}")
            gx0, gx1 = cx + a, cx + b_
            gz0, gz1 = z0 + c, z0 + d
            # a touch of waviness: old glass
            verts, faces = [], []
            nx_, nz_ = (1, 1) if lite else (4, 4)
            for j in range(nz_ + 1):
                for i in range(nx_ + 1):
                    x = gx0 + (gx1 - gx0) * i / nx_
                    z = gz0 + (gz1 - gz0) * j / nz_
                    wob = 0.004 * math.sin(x * 7.1 + z * 3.3)
                    verts.append((x, yg + wob, z))
            for j in range(nz_):
                for i in range(nx_):
                    q = j * (nx_ + 1) + i
                    faces.append((q, q + 1, q + nx_ + 2, q + nx_ + 1))
            me.from_pydata(verts, [], faces)
            go = bpy.data.objects.new(f"Glass{name}{tag}", me)
            go["pane_state"] = state if tag == "O" else "dirty"
            geo.link(go)
            glass.append(go)
    # the room behind: back wall 4 studs in, a curtain half drawn on the inner frame
    room = board("RoomBack", x0 - 1.2, x1 + 1.2, 4.6, 4.8, z0 - 3.0, z1 + 1.5, rng, noise=0.01, bevel=0.0)
    geo.apply_transform(room)
    rl = board("RoomSideL", x0 - 1.2, x0 - 1.0, 1.1, 4.7, z0 - 3.0, z1 + 1.5, rng, noise=0.01, bevel=0.0)
    rr = board("RoomSideR", x1 + 1.0, x1 + 1.2, 1.1, 4.7, z0 - 3.0, z1 + 1.5, rng, noise=0.01, bevel=0.0)
    rc = board("RoomCeil", x0 - 1.2, x1 + 1.2, 1.1, 4.8, z1 + 1.3, z1 + 1.5, rng, noise=0.01, bevel=0.0)
    rf = board("RoomFloor", x0 - 1.2, x1 + 1.2, 1.1, 4.8, L.G0 - 0.2, L.G0, rng, noise=0.01, bevel=0.0)
    for o in (rl, rr, rc, rf):
        geo.apply_transform(o)
    curtain = build_curtain(x0 + 0.1, cx + 0.5, 1.25, z0 - 0.4, z1 - 0.2, rng)
    inner = glass + shards + [room, rl, rr, rc, rf, curtain]
    for o in inner:
        if o.modifiers:
            geo.apply_modifiers(o)
    return frames, glass, shards, [room, rl, rr, rc, rf], curtain


def build_curtain(xa, xb, y, za, zb, rng):
    """A faded curtain in folds, hanging a little crooked, on the room side of the inner frame."""
    me = bpy.data.meshes.new("Curtain")
    nx_, nz_ = CURTAIN_GRID
    verts, faces = [], []
    for j in range(nz_ + 1):
        for i in range(nx_ + 1):
            t = i / nx_
            z = za + (zb - za) * j / nz_
            sag = 0.08 * math.sin(math.pi * t) * (1 - j / nz_)
            x = xa + (xb - xa) * t
            fold = 0.07 * math.sin(t * 6.283 * 4.5 + 0.6 * math.sin(z * 1.3)) * (0.6 + 0.4 * j / nz_)
            verts.append((x, y + fold + 0.05, z - sag))
    for j in range(nz_):
        for i in range(nx_):
            q = j * (nx_ + 1) + i
            faces.append((q, q + nx_ + 1, q + nx_ + 2, q + 1))
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            i, j = vi % (nx_ + 1), vi // (nx_ + 1)
            uv.data[li].uv = (i / nx_, j / nz_)
    ob = bpy.data.objects.new("Curtain", me)
    geo.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob


# ------------------------------------------------------------------ corner casing and downpipe
def build_casing(rng, loose_board=True):
    out, w = L.CASING_OUT, L.CASING_W
    zb, zt = L.PLINTH_TOP - 0.05, L.EAVE_SOFFIT_Z
    t = 0.12
    obs = []
    # front face: two boards; the second one's lower part has come loose
    obs.append(board("CasF1", -out, 0.52, -out, -out + t, zb, zt, rng, noise=0.03, bevel=0.03))
    if loose_board:
        obs.append(board("CasF2up", 0.54, w, -out, -out + t, 4.4, zt, rng, noise=0.03, bevel=0.03))
        loose = board("CasF2low", 0.54, w, -out, -out + t, zb, 4.38, rng, noise=0.04, bevel=0.03, lean=0.2)
        _hang_loose(loose, out, t)
        obs.append(loose)
    else:
        obs.append(board("CasF2", 0.54, w, -out, -out + t, zb, zt, rng, noise=0.03, bevel=0.03))
    _casing_rest(obs, out, w, t, zb, zt, rng)
    for o in obs:
        if o.modifiers:
            geo.finish(o)
        geo.apply_transform(o)
    return obs


def _hang_loose(loose, out, t):
    geo.finish(loose)
    geo.apply_transform(loose)
    # hinge it out at the bottom round its top nail line (z 4.38): weather and frost pulled it
    pivot = Vector((0.0, -out + t, 4.38))
    loose.matrix_world = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(-5.5), 4, "X") @ Matrix.Rotation(math.radians(2.0), 4, "Y") @ Matrix.Translation(-pivot)
    geo.apply_transform(loose)


def _casing_rest(obs, out, w, t, zb, zt, rng):
    obs.append(board("CasFRet", w - t, w, -out, 0.05, zb, zt, rng, noise=0.03, bevel=0.025))
    # side face
    obs.append(board("CasS1", -out, -out + t, -out + t, 0.52, zb, zt, rng, noise=0.03, bevel=0.03))
    obs.append(board("CasS2", -out, -out + t, 0.54, w, zb, zt, rng, noise=0.03, bevel=0.03))
    obs.append(board("CasSRet", -out, 0.05, w - t, w, zb, zt, rng, noise=0.03, bevel=0.025))
    # base boards and the cap moulding
    obs.append(board("CasBaseF", -out - 0.06, w + 0.04, -out - 0.06, -out + 0.02, zb, zb + 0.55, rng, noise=0.03, bevel=0.03))
    obs.append(board("CasBaseS", -out - 0.06, -out + 0.02, -out + 0.02, w + 0.04, zb, zb + 0.55, rng, noise=0.03, bevel=0.03))
    obs.append(board("CasCapF", -out - 0.1, w + 0.08, -out - 0.1, -out + 0.02, zt - 0.35, zt, rng, noise=0.02, bevel=0.03))
    obs.append(board("CasCapS", -out - 0.1, -out + 0.02, -out + 0.02, w + 0.08, zt - 0.35, zt, rng, noise=0.02, bevel=0.03))
    # the storey belt (a capital where the floor line runs)
    zb2 = L.G0 + L.STOREY
    obs.append(board("CasBeltF", -out - 0.05, w + 0.03, -out - 0.05, -out + 0.02, zb2 - 0.18, zb2, rng, noise=0.02, bevel=0.025))
    obs.append(board("CasBeltS", -out - 0.05, -out + 0.02, -out + 0.02, w + 0.03, zb2 - 0.18, zb2, rng, noise=0.02, bevel=0.025))
    for o in obs:
        if o.modifiers:
            geo.finish(o)
        geo.apply_transform(o)
    return obs


def build_downpipe(rng):
    """The drainpipe on the corner (photo: in front of the boarding), collars, a funnel and a
    swan neck to the gutter end at the eave."""
    x, y = 0.55, -L.CASING_OUT - 0.45
    r = 0.27
    pieces = []
    z_bot, z_top = 1.1, L.EAVE_SOFFIT_Z - 3.0
    pipe = geo.lathe("PipeBody", [(z_bot + (z_top - z_bot) * i / 12, r * (1 + 0.015 * math.sin(i * 1.7))) for i in range(13)], 12, arc=2 * math.pi, cap_top=False)
    pipe.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(90), 4, "X")
    geo.apply_transform(pipe)
    # lathe makes the axis local Y; rotating by +90 about X maps it to world Z
    pieces.append(pipe)
    for k, zc in enumerate([2.6 + 3.0 * i for i in range(int((z_top - 2.6) / 3.0) + 1)]):
        col = geo.lathe(f"PipeCollar{k}", [(zc - 0.08, r + 0.05), (zc - 0.04, r + 0.07), (zc + 0.04, r + 0.07), (zc + 0.08, r + 0.05)], 12, arc=2 * math.pi, cap_top=False)
        col.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(90), 4, "X")
        geo.apply_transform(col)
        pieces.append(col)
        strap = board(f"PipeStrap{k}", x - 0.05, x + 0.05, y + r, -L.CASING_OUT, zc - 0.05, zc + 0.05, rng, noise=0.01, bevel=0.01)
        geo.finish(strap)
        geo.apply_transform(strap)
        pieces.append(strap)
    # outlet: bent out at the bottom, mouth cut on a slant
    out_pipe = geo.lathe("PipeOutlet", [(0.0, r), (0.55, r * 1.05), (0.6, r * 1.18)], 12, arc=2 * math.pi, cap_top=False)
    out_pipe.matrix_world = Matrix.Translation((x, y, z_bot)) @ Matrix.Rotation(math.radians(140), 4, "X")
    geo.apply_transform(out_pipe)
    pieces.append(out_pipe)
    # offset out under the deep eave at 45 degrees, then straight up in front of the cornice
    fy = -L.EAVE_OVER - 0.38
    ln = (y - fy) / math.sin(math.radians(45))
    neck = geo.lathe("PipeNeck", [(0.0, r), (ln, r)], 12, arc=2 * math.pi, cap_top=False)
    neck.matrix_world = Matrix.Translation((x, y, z_top)) @ Matrix.Rotation(math.radians(90 + 45), 4, "X")
    geo.apply_transform(neck)
    pieces.append(neck)
    z_up = z_top + (y - fy)
    fz = L.roof_z(-L.EAVE_OVER) - 0.75
    up = geo.lathe("PipeUpper", [(0.0, r), (fz - z_up, r)], 12, arc=2 * math.pi, cap_top=False)
    up.matrix_world = Matrix.Translation((x, fy, z_up)) @ Matrix.Rotation(math.radians(90), 4, "X")
    geo.apply_transform(up)
    pieces.append(up)
    fun = geo.lathe("Funnel", [(0.0, r), (0.2, r * 1.1), (0.55, r * 1.9), (0.62, r * 2.0)], 12, arc=2 * math.pi, cap_top=False)
    fun.matrix_world = Matrix.Translation((x, fy, fz - 0.05)) @ Matrix.Rotation(math.radians(90), 4, "X")
    geo.apply_transform(fun)
    pieces.append(fun)
    for o in pieces:
        for p in o.data.polygons:
            p.use_smooth = True
    dp = geo.join(pieces, "Downpipe")
    return dp


# ------------------------------------------------------------------ plinth and soil
def build_plinth(rng):
    """Rubble footing rendered with lime plaster, its top washed (sloped), a little proud of the
    hewn beam; soil and leaves banked against it."""
    obs = []
    f = board("PlinthF", -0.45, L.FRONT_LEN, -0.12, 0.9, -0.4, L.PLINTH_TOP, rng, noise=0.1, bevel=0.05, segs=2)
    s = board("PlinthS", -0.12, 0.9, -0.12, L.SIDE_LEN, -0.4, L.PLINTH_TOP, rng, noise=0.1, bevel=0.05, segs=2)
    obs += [f, s]
    for o in obs:
        geo.finish(o)
        geo.apply_transform(o)
    pl = geo.join(obs, "Plinth")
    # soil bank: a low mound along the foot, higher in the corner where leaves drift
    me = bpy.data.meshes.new("Soil")
    verts, faces = [], []
    rows = []
    path = [(-1.6, -1.6)] + [(x, -0.15) for x in [0.0 + i * 0.5 for i in range(19)]]
    path = [(L.FRONT_LEN - i * 0.5, -0.15) for i in range(19)] + [(-0.15, -0.15)] + [(-0.15, 0.5 + i * 0.5) for i in range(16)]
    for k, (px, py) in enumerate(path):
        if py == -0.15 and px > -0.1:
            outward = Vector((0, -1, 0))
        elif px == -0.15 and py > 0:
            outward = Vector((-1, 0, 0))
        else:
            outward = Vector((-0.707, -0.707, 0))
        corner = 1.0 + 1.2 * math.exp(-((px + 0.15) ** 2 + (py + 0.15) ** 2) / 4.0)
        ring = []
        for j, (d, h) in enumerate(((0.0, 0.32), (0.35, 0.22), (0.8, 0.08), (1.4, -0.02))):
            dd = d * corner * (1 + 0.2 * math.sin(k * 1.3))
            hh = h * corner * (0.85 + 0.3 * rng.random())
            verts.append((px + outward.x * dd, py + outward.y * dd, hh - 0.05))
            ring.append(len(verts) - 1)
        rows.append(ring)
    for k in range(len(rows) - 1):
        a, b = rows[k], rows[k + 1]
        for j in range(3):
            faces.append((a[j], b[j], b[j + 1], a[j + 1]))
    me.from_pydata(verts, [], faces)
    me.validate()
    so = bpy.data.objects.new("Soil", me)
    geo.link(so)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        if fc.normal.z < 0:
            fc.normal_flip()
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return pl, so


# ------------------------------------------------------------------ eave, gable and roof iron
def build_eave(rng):
    """Boxed eave on the front: fascia, soffit boards, two scroll consoles, a pierced valance; the
    verge on the gable side with its barge board and sloped soffit; vertical gable boards."""
    ov, vo = L.EAVE_OVER, L.VERGE_OVER
    y_e = -ov
    z_soffit = L.EAVE_SOFFIT_Z
    zr_e = L.roof_z(y_e)
    boards = []
    # fascia along the eave, from the verge corner to the piece's end
    boards.append(("fascia", board("Fascia", -vo - 0.12, L.FRONT_LEN, y_e - 0.06, y_e + 0.06, z_soffit - 0.02, zr_e - 0.05, rng, noise=0.03, bevel=0.025)))
    # soffit boards running from the fascia back to the wall
    x = -vo
    k = 0
    while x < L.FRONT_LEN - 0.05:
        w = min(0.55 + rng.uniform(-0.03, 0.03), L.FRONT_LEN - x)
        drop = rng.uniform(0.0, 0.03) if k != 3 else 0.18  # one board sagging away from its nails
        boards.append(("grey", board(f"Soffit{k}", x, x + w - 0.015, y_e + 0.05, 0.0 if x > 0.0 else -L.CASING_OUT, z_soffit - 0.08 - drop, z_soffit - drop, rng, noise=0.03, bevel=0.015, lean=0.3)))
        x += w
        k += 1
    # consoles (scroll brackets) under the soffit
    # a row of carved brackets along the wall (photo: the cornice stands on a row of them), each
    # hand-cut a little differently; one has split and dropped
    for k, cx in enumerate((0.75, 2.05, 3.3, 4.6, 5.9, 7.15, 8.45)):
        reach = 1.9 + rng.uniform(-0.08, 0.08)
        hgt = 1.05 + rng.uniform(-0.06, 0.06)
        y_w = -L.CASING_OUT if cx < L.CASING_W + 0.2 else 0.0
        prof = [(y_w, z_soffit), (y_w - reach, z_soffit)]
        for i in range(1, 11):
            t = i / 10
            yy = y_w - reach + reach * t
            zz = z_soffit - 0.16 - (hgt - 0.16) * (t ** 1.4) - 0.12 * math.sin(math.pi * t * 3) * (1 - t)
            prof.append((yy, zz))
        bm = bmesh.new()
        verts0 = [bm.verts.new((cx - 0.12, yy, zz)) for yy, zz in prof]
        verts1 = [bm.verts.new((cx + 0.12, yy, zz)) for yy, zz in prof]
        bm.faces.new(verts0)
        bm.faces.new(list(reversed(verts1)))
        n = len(prof)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((verts0[i], verts0[j], verts1[j], verts1[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("Console")
        bm.to_mesh(me)
        bm.free()
        co = bpy.data.objects.new(f"Console{k}", me)
        geo.link(co)
        geo.add_bevel(co, 0.025, 1)
        if k == 4:  # split along the grain and hanging off its top nail
            geo.apply_modifiers(co)
            pv = Vector((cx, y_w, z_soffit))
            co.matrix_world = Matrix.Translation(pv) @ Matrix.Rotation(math.radians(-9.0), 4, "X") @ Matrix.Translation(-pv)
        boards.append(("cream", co))
    # valance: a pierced board under the fascia, scalloped with round holes (not a zigzag)
    val = build_valance(-vo, L.FRONT_LEN, y_e - 0.07, z_soffit + 0.25, rng)
    boards.append(("cream", val))
    # verge: barge board along the slope, sloped soffit under the overhang
    xb = -vo - 0.12
    bm = bmesh.new()
    pts = []
    for yy in (y_e - 0.1, L.SIDE_LEN):
        pts.append((yy, L.roof_z(yy) - 0.06, L.roof_z(yy) - 0.72))
    a0 = bm.verts.new((xb, pts[0][0], pts[0][2]))
    a1 = bm.verts.new((xb, pts[1][0], pts[1][2]))
    a2 = bm.verts.new((xb, pts[1][0], pts[1][1]))
    a3 = bm.verts.new((xb, pts[0][0], pts[0][1]))
    b0 = bm.verts.new((xb + 0.1, pts[0][0], pts[0][2]))
    b1 = bm.verts.new((xb + 0.1, pts[1][0], pts[1][2]))
    b2 = bm.verts.new((xb + 0.1, pts[1][0], pts[1][1]))
    b3 = bm.verts.new((xb + 0.1, pts[0][0], pts[0][1]))
    for f in ((a0, a1, a2, a3), (b3, b2, b1, b0), (a0, b0, b1, a1), (a3, a2, b2, b3), (a0, a3, b3, b0), (a1, b1, b2, a2)):
        bm.faces.new(f)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 1.0], cuts=12)
    for v in bm.verts:
        v.co.z -= 0.12 * math.sin(math.pi * max(0.0, min(1.0, (v.co.y - y_e) / (L.SIDE_LEN - y_e))))  # it sags
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Barge")
    bm.to_mesh(me)
    bm.free()
    bo = bpy.data.objects.new("Barge", me)
    geo.link(bo)
    geo.add_bevel(bo, 0.025, 2)
    boards.append(("fascia", bo))
    # sloped verge soffit planks (x from the barge to the casing/wall)
    yy = y_e
    k = 0
    while yy < L.SIDE_LEN - 0.05:
        w = min(0.6, L.SIDE_LEN - yy)
        za = L.roof_z(yy) - 0.72
        zb = L.roof_z(yy + w) - 0.72
        bm = bmesh.new()
        xs = (xb + 0.1, -L.CASING_OUT if yy < L.CASING_W else 0.0)
        vv = [bm.verts.new((xs[0], yy, za)), bm.verts.new((xs[1], yy, za)), bm.verts.new((xs[1], yy + w - 0.02, zb)), bm.verts.new((xs[0], yy + w - 0.02, zb))]
        top = [bm.verts.new((v.co.x, v.co.y, v.co.z + 0.08)) for v in vv]
        bm.faces.new(vv)
        bm.faces.new(list(reversed(top)))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vv[i], vv[j], top[j], top[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"VergeSoffit{k}")
        bm.to_mesh(me)
        bm.free()
        vo_ = bpy.data.objects.new(f"VergeSoffit{k}", me)
        geo.link(vo_)
        geo.add_bevel(vo_, 0.015, 1)
        boards.append(("grey", vo_))
        yy += w
        k += 1
    # gable: vertical boards over the log wall above the top course, up to the roof
    yy = 0.0
    k = 0
    while yy < L.SIDE_LEN - 0.05:
        w = min(0.5 + rng.uniform(-0.04, 0.04), L.SIDE_LEN - yy)
        top = L.roof_z(yy + w / 2) - 0.75
        if top > L.LOG_TOP + 0.2:
            missing = k == 6
            if not missing:
                boards.append(("dark", board(f"Gable{k}", -0.14, -0.04, yy + 0.01, yy + w - 0.01, L.LOG_TOP - 0.3, top, rng, noise=0.04, bevel=0.015, lean=0.8)))
        yy += w
        k += 1
    out = []
    for kind, o in boards:
        if o.modifiers:
            geo.finish(o)
        geo.apply_transform(o)
        o["strip"] = kind
        out.append(o)
    return out


def build_valance(x0, x1, y, ztop, rng, h=0.78, step=0.8, broken=(6,)):
    """Pierced cornice valance on the fascia: hand-sawn bays, each a pointed arch with a leaf or a
    round hole over a pair of dots, long and short drops in turn, the board sagging between its
    nails, and one bay broken off (review round 2: the even scallop-and-dot strip read as CG)."""
    outline = [(x0, ztop)]
    x = x0
    k = 0
    holes = []
    broken = set(broken)  # these bays have split off along the grain

    def sag(xx):
        return 0.05 * math.sin(math.pi * (xx - x0) / (x1 - x0) * 3.0) ** 2

    while x < x1 - 1e-3:
        xe = min(x + step + rng.uniform(-0.05, 0.05), x1)
        depth = h * (0.45 if k in broken else 1.0)
        ne = VALANCE_PTS[0]
        for i in range(1, ne):
            t = i / ne
            xx = x + (xe - x) * t
            zz = ztop - depth + 0.2 * math.sin(math.pi * t) ** 0.7 + 0.04 * math.sin(math.pi * t * 2) - sag(xx)
            outline.append((xx, zz))
        if xe < x1 - 1e-3:
            drop = 0.22 if k % 2 == 0 else 0.1
            outline.append((xe, ztop - h - drop + rng.uniform(-0.02, 0.02) - sag(xe)))  # the drop tip
        else:
            outline.append((xe, ztop - depth - sag(xe)))
        cx = (x + xe) / 2
        if k not in broken:
            hz = ztop - 0.36 - sag(cx)
            nh, nd = VALANCE_PTS[1], VALANCE_PTS[2]
            if k % 2 == 0:
                holes.append([(cx + 0.07 * math.sin(a) * (1 - 0.5 * math.cos(a)), hz + 0.17 * math.cos(a)) for a in [i * 2 * math.pi / nh for i in range(nh)]])
            else:
                holes.append([(cx + 0.12 * math.cos(a), hz + 0.12 * math.sin(a)) for a in [i * 2 * math.pi / nh for i in range(nh)]])
            for dx in (-0.2, 0.2):
                holes.append([(cx + dx + 0.05 * math.cos(a), hz - 0.02 + 0.05 * math.sin(a)) for a in [i * 2 * math.pi / nd for i in range(nd)]])
        x = xe
        k += 1
    outline.append((x1, ztop))
    cu = bpy.data.curves.new("Valance", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = 0.05
    cu.bevel_depth = VALANCE_BEVEL
    cu.bevel_resolution = 0
    cu.resolution_u = 1
    for loop in [outline] + holes:
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for i, (a, b) in enumerate(loop):
            sp.points[i].co = (a, b, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new("Valance", cu)
    geo.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.view_layer.objects.active
    # stand the 2D board up in the eave plane: curve (x, z) -> world (x, y, z)
    for v in ob.data.vertices:
        v.co = Vector((v.co.x, y + v.co.z, v.co.y))
    ob.data.update()
    return ob


def build_roof(rng):
    """Roof iron: standing-seam sheets (seams every ~2 studs), cross joints staggered, a drip fold
    at the eave, folded over the verge; one sheet at the eave corner lifted by wind; oil-canning."""
    x0, x1 = -L.VERGE_OVER - 0.18, L.FRONT_LEN
    y0, y1 = -L.EAVE_OVER - 0.08, L.SIDE_LEN
    seams = [x0]
    x = x0
    while x + L.SEAM_STEP < x1 - 0.3:
        x += L.SEAM_STEP + rng.uniform(-0.06, 0.06)
        seams.append(x)
    seams.append(x1)
    b = geo.Builder()
    slope = math.sqrt(1 + L.TAN ** 2)
    tiles = list(range(16))
    rng.shuffle(tiles)
    t_i = 0
    for k in range(len(seams) - 1):
        xa, xb = seams[k], seams[k + 1]
        stagger = (k % 2) * L.SHEET_LEN / 2
        s_total = (y1 - y0) * slope
        cuts = [0.0]
        s = L.SHEET_LEN - stagger if stagger else L.SHEET_LEN
        while s < s_total - 0.2:
            cuts.append(s)
            s += L.SHEET_LEN
        cuts.append(s_total)
        for j in range(len(cuts) - 1):
            sa, sb = cuts[j], cuts[j + 1]
            eave_row = j == 0
            lifted = eave_row and k == 0
            tile = 0 if lifted else (1 + tiles[t_i % 15] % 7 if eave_row else 8 + tiles[t_i % 15] % 8)
            t_i += 1
            tu0 = (tile % 8) * PANEL_W_PX / ROOF_PX
            tv0 = (tile // 8) * PANEL_H_PX / ROOF_PX
            nu, nv = 6, max(3, int((sb - sa) / 0.45))
            grid = []
            for jj in range(nv + 1):
                row = []
                for ii in range(nu + 1):
                    fu = ii / nu
                    fv = jj / nv
                    xx = xa + (xb - xa) * fu
                    ss = sa + (sb - sa) * fv
                    yy = y0 + ss / slope
                    zz = L.roof_z(yy) + 0.02
                    # the upper sheet laps over the lower at a cross joint
                    zz += 0.025 * (1 if j % 2 else 0)
                    # oil-canning between seams
                    zz += 0.018 * math.sin(math.pi * fu) * math.sin(ss * 1.9 + k * 1.7)
                    if eave_row and ss < 0.16:
                        # the drip fold: turned down over the fascia
                        d = (0.16 - ss)
                        zz -= d * 1.8
                        yy -= 0.02
                    if lifted:
                        # wind got under the corner: lift growing toward the outer eave corner
                        w = max(0.0, 1 - fu) * max(0.0, 1 - ss / (sb - sa))
                        zz += 0.55 * w ** 1.6
                    row.append((xx, yy, zz))
                grid.append(row)
            for jj in range(nv):
                for ii in range(nu):
                    q = [grid[jj][ii], grid[jj][ii + 1], grid[jj + 1][ii + 1], grid[jj + 1][ii]]
                    uvq = [(tu0 + PANEL_W_PX / ROOF_PX * (a / nu), tv0 + PANEL_H_PX / ROOF_PX * (c / nv)) for a, c in ((ii, jj), (ii + 1, jj), (ii + 1, jj + 1), (ii, jj + 1))]
                    b.poly(q, uvq)
    # standing seams: a folded rib along each seam line up the slope
    iron_v0 = (BOARD_ROW0 + BOARDS["iron"] * 128) / ROOF_PX
    for k, xs in enumerate(seams[1:-1], start=1):
        prof = [(-0.035, 0.0), (-0.025, 0.07), (0.0, 0.095), (0.025, 0.07), (0.035, 0.0)]
        n = 18
        rows = []
        for j in range(n + 1):
            yy = y0 + 0.1 + (y1 - y0 - 0.1) * j / n
            zz = L.roof_z(yy) + 0.02
            rows.append([(xs + dx, yy, zz + dz + 0.012 * math.sin(yy * 2.3 + k)) for dx, dz in prof])
        for j in range(n):
            for i in range(len(prof) - 1):
                q = [rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]]
                u0_ = ((j / n) * (y1 - y0) * slope * 128) / ROOF_PX
                u1_ = (((j + 1) / n) * (y1 - y0) * slope * 128) / ROOF_PX
                b.poly(q, [(u0_ % 1, iron_v0 + 0.015 * i), (u1_ % 1 if u1_ % 1 > u0_ % 1 else u0_ % 1 + 0.01, iron_v0 + 0.015 * i),
                           (u1_ % 1 if u1_ % 1 > u0_ % 1 else u0_ % 1 + 0.01, iron_v0 + 0.015 * (i + 1)), (u0_ % 1, iron_v0 + 0.015 * (i + 1))])
    # verge fold: the edge sheet turned down over the barge board
    rows = []
    n = 14
    for j in range(n + 1):
        yy = y0 + (y1 - y0) * j / n
        zz = L.roof_z(yy) + 0.02
        rows.append([(x0, yy, zz), (x0 - 0.02, yy, zz - 0.14)])
    for j in range(n):
        q = [rows[j][1], rows[j + 1][1], rows[j + 1][0], rows[j][0]]
        b.poly(q, [(0.02 * j, iron_v0), (0.02 * (j + 1), iron_v0), (0.02 * (j + 1), iron_v0 + 0.06), (0.02 * j, iron_v0 + 0.06)])
    b.mat = [0] * len(b.f)
    ob = b.object("RoofIron", [mat("LH_Roof")])
    # the deck under the iron, seen at the eave and the verge (boards end-on)
    # kept 0.07 under the iron: level with it, the deck showed through every oil-can dip as dark
    # ovals (review round 2)
    deck = board("Deck", x0 + 0.05, x1, y0 + 0.05, y1, 0, 0.12, rng, noise=0.0, bevel=0.0, lean=0.0)
    geo.apply_transform(deck)
    for v in deck.data.vertices:
        v.co.z += L.roof_z(v.co.y) - 0.19
    deck.data.update()
    return ob, deck
