"""The gameplay gear by tier (docs/DESIGN_AGENT_PROMPT.md section 2): what a Worn, Standard or
High-End chest piece and pack look like on the body. Realistic, in the Metro spirit: Soviet surplus,
hand repairs, grime. The Standard tier is the existing chest rig and rucksack
(build_gear_chestrig.py, build_gear_backpack.py); this builds the rest on the same pipeline
(weapon_lib: one mesh, one baked PBR set per asset).

    blender -b --factory-startup --python assets/blender/scripts/build_gear_tiers.py -- . <Asset> [geo|mat|full]

Assets, all in UpperTorso space (origin at the chest's centre, -Y forward, Z up, studs; the clothed
chest is 2.24 x 1.24 x 1.72, its front face at -0.62 and back at +0.62):
    PatchedVest   Worn chest: a quilted telogreika vest, patched with leather, canvas and wool,
                  buttoned with cord loops, one sewn-on pocket
    PlateCarrier  High-end chest: front and back plate bags, padded shoulders, a cummerbund, a
                  triple magazine pouch, an admin pouch, a radio with its antenna, a drag handle
    RopeSack      Worn pack: a canvas sidor (kit sack) gathered at the neck, its rope running over
                  both shoulders to the bottom corners
    FramePack     High-end pack: a big canvas pack on a steel tube frame, a blanket roll on top,
                  an entrenching shovel and a kettle strapped on, a gas-mask bag at the side
    RopeBelt      Worn belt: two turns of rope, a drawstring bag, a tin mug, a knife loop
    LeatherBelt   Standard belt: leather, two canvas pouches, a canteen, a knife frog
    BattleBelt    High-end belt: a padded MOLLE sleeve, magazine, medical and dump pouches
    WoolMitts     Worn gloves: fingerless knitted mitts, darned
    WorkGloves    Standard gloves: leather work gloves with canvas gauntlets
    TacGloves     High-end gloves: nylon, a leather palm, rubber knuckle armour, a wrist strap
    WrappedBoots  Worn boots: old shoes, the shins wound with cloth and tied with twine
    Kirza         Standard boots: tall Soviet tarpaulin boots
    CombatBoots   High-end boots: laced leather on lug soles, a steel shin guard strapped on

Belts, gloves and boots are modelled on the fit rig in the same space and placed relative to the
part they are worn on when imported (MOUNTS); boots are two meshes, the shaft and the foot.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils import noise as mnoise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
NAME = ARGS[1] if len(ARGS) > 1 else "PatchedVest"
STAGE = ARGS[2] if len(ARGS) > 2 else "full"

FRONT = -0.63  # just in front of the clothed chest (-0.62)
BACKF = 0.64  # just behind it
SIDE = 1.135  # just outside its sides (1.12)
TOP = 0.92  # the clothed shoulders


# --------------------------------------------------------------------------------------------
# extra recipes: quilting, rope
# --------------------------------------------------------------------------------------------

def recipe_quilted(nb, base="#3f443a", dark="#2a2e27", bleach="#5f6253", mud="#3b3024", channel=0.15,
                   bottom=-0.86):
    """Quilted cotton (a telogreika): the fabric recipe, sewn into vertical padded channels. The
    channels run round the body: along X on the front and back, along Y on the sides."""
    s = W.recipe_fabric(nb, base=base, dark=dark, bleach=bleach, mud=mud, weave=110.0, bottom=bottom,
                        mud_amt=0.5)
    tc = nb.node("ShaderNodeTexCoord")
    obj = nb.out(tc, "Object")
    geo = nb.node("ShaderNodeNewGeometry")
    nsep = nb.node("ShaderNodeSeparateXYZ", {"Vector": nb.out(geo, "Normal")})
    psep = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
    wx = nb.math("POWER", nb.math("ABSOLUTE", nb.out(nsep, "Y")), 2.0)
    wy = nb.math("POWER", nb.math("ABSOLUTE", nb.out(nsep, "X")), 2.0)

    def channels(coord):
        wave = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", coord, math.pi / channel)))
        return nb.math("POWER", wave, 0.45)

    bulge = nb.math("DIVIDE", nb.math("ADD", nb.math("MULTIPLY", channels(nb.out(psep, "X")), wx),
                                      nb.math("MULTIPLY", channels(nb.out(psep, "Y")), wy)),
                    nb.math("MAXIMUM", nb.math("ADD", wx, wy), 0.001))
    seam = nb.maprange(bulge, 0.32, 0.05)
    col = nb.mix(nb.math("MULTIPLY", seam, 0.55), s.color, W.srgb("#1d1f1a"))
    col = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, bulge), 0.22), col, W.srgb("#22241e"))
    height = nb.math("ADD", bulge, nb.math("MULTIPLY", s.height, 0.15))
    return W.Surface(col, s.rough, 0.0, height, 0.018)


def recipe_rope(nb, base="#8a7650", dark="#4a3c26", strands=3, lay=9.0):
    """Hemp rope: three strands twisted round (from a RopeUV attribute: x studs along, y round
    0..1), hairy, dirty."""
    obj, ao, edge, convex, cavity = W._common(nb)
    attr = nb.node("ShaderNodeAttribute", attribute_name="RopeUV", attribute_type="GEOMETRY")
    sep = nb.node("ShaderNodeSeparateXYZ", {"Vector": nb.out(attr, "Vector")})
    along, around = nb.out(sep, "X"), nb.out(sep, "Y")
    phase = nb.math("ADD", nb.math("MULTIPLY", along, lay), nb.math("MULTIPLY", around, float(strands)))
    strand = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", phase, math.pi)))
    strand = nb.math("POWER", strand, 0.5)
    fibre = nb.noise(nb.scale_vec(obj, (60, 60, 60)), 4, 4, 0.7)
    col = nb.mix(nb.maprange(nb.noise(obj, 4, 3), 0.3, 0.7), W.srgb(dark), W.srgb(base))
    col = nb.mix(nb.math("MULTIPLY", nb.maprange(strand, 0.4, 0.0), 0.7), col, W.srgb("#2a2116"))
    col = nb.mix(nb.math("MULTIPLY", fibre, 0.25), col, W.srgb("#a08c64"))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.noise(obj, 7, 3)), 0.2, 0.6)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.6), col, W.srgb("#241c12"))
    r = nb.maprange(fibre, 0.3, 0.7, 0.88, 0.98)
    height = nb.math("ADD", strand, nb.math("MULTIPLY", fibre, 0.3))
    return W.Surface(col, r, 0.0, height, 0.012)


def recipe_knit(nb, base="#5c534a", dark="#3a332d", fleck="#7a6e60", ribs=34.0, rows=60.0):
    """Hand-knitted wool: rib columns running down the piece (along X on the front and back faces,
    along Y on the sides), each a stack of little V stitches, fuzzy, flecked, grubby."""
    obj, ao, edge, convex, cavity = W._common(nb)
    geo = nb.node("ShaderNodeNewGeometry")
    nsep = nb.node("ShaderNodeSeparateXYZ", {"Vector": nb.out(geo, "Normal")})
    psep = nb.node("ShaderNodeSeparateXYZ", {"Vector": obj})
    wx = nb.math("POWER", nb.math("ABSOLUTE", nb.out(nsep, "Y")), 2.0)
    wy = nb.math("POWER", nb.math("ABSOLUTE", nb.out(nsep, "X")), 2.0)
    across = nb.math("DIVIDE", nb.math("ADD", nb.math("MULTIPLY", nb.out(psep, "X"), wx),
                                       nb.math("MULTIPLY", nb.out(psep, "Y"), wy)),
                     nb.math("MAXIMUM", nb.math("ADD", wx, wy), 0.001))
    cell = nb.math("FRACT", nb.math("MULTIPLY", across, ribs))
    lean = nb.math("ABSOLUTE", nb.math("SUBTRACT", cell, 0.5))  # 0 mid-column, 0.5 at its edge
    # each stitch is a V: the row phase shifts with distance from the column's middle
    phase = nb.math("ADD", nb.math("MULTIPLY", nb.out(psep, "Z"), rows), nb.math("MULTIPLY", lean, 2.0))
    stitch = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", phase, math.pi)))
    column = nb.maprange(lean, 0.5, 0.15)
    height = nb.math("MULTIPLY", column, nb.maprange(stitch, 0.0, 1.0, 0.55, 1.0))
    fuzz = nb.noise(obj, 180, 3, 0.7)
    col = nb.mix(nb.maprange(nb.noise(obj, 6, 4, 0.6), 0.3, 0.75), W.srgb(dark), W.srgb(base))
    col = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, height), 0.55), col, W.srgb("#221d19"))
    flecks = nb.maprange(nb.noise(obj, 90, 2), 0.68, 0.74)
    col = nb.mix(nb.math("MULTIPLY", flecks, 0.5), col, W.srgb(fleck))
    dirt = nb.maprange(nb.math("MULTIPLY", cavity, nb.noise(obj, 7, 3)), 0.2, 0.6)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.6), col, W.srgb("#241e18"))
    r = nb.maprange(fuzz, 0.3, 0.7, 0.9, 1.0)
    height = nb.math("ADD", height, nb.math("MULTIPLY", fuzz, 0.25))
    return W.Surface(col, r, 0.0, height, 0.01)


W.RECIPES["Quilted"] = recipe_quilted
W.RECIPES["Knit"] = recipe_knit
W.RECIPES["Rope"] = recipe_rope
W.FLAT.update({"Quilted": "#3f443a", "Rope": "#8a7650", "Knit": "#5c534a"})


# --------------------------------------------------------------------------------------------
# shapes
# --------------------------------------------------------------------------------------------

def sheet(fn, nu, nv, thick, closed_u=False):
    """A surface fn(u, v) -> point given a thickness inward (toward the body), as a solid."""
    bm = bmesh.new()
    cols = nu if closed_u else nu + 1
    pts = [[Vector(fn(i / nu, j / nv)) for i in range(cols)] for j in range(nv + 1)]

    def normal(i, j):
        a = pts[j][(i + 1) % cols if closed_u else min(i + 1, cols - 1)] - \
            pts[j][(i - 1) % cols if closed_u else max(i - 1, 0)]
        b = pts[min(j + 1, nv)][i] - pts[max(j - 1, 0)][i]
        n = a.cross(b)
        return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))

    outer = [[bm.verts.new(pts[j][i]) for i in range(cols)] for j in range(nv + 1)]
    inner = [[bm.verts.new(pts[j][i] - normal(i, j) * thick) for i in range(cols)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            k = (i + 1) % cols
            bm.faces.new((outer[j][i], outer[j][k], outer[j + 1][k], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][k], inner[j][k]))

    def rim(a, b):
        for x in range(len(a) - 1):
            bm.faces.new((a[x], a[x + 1], b[x + 1], b[x]))

    wrap = (lambda row: row + [row[0]]) if closed_u else (lambda row: row)
    rim(wrap(outer[0]), wrap(inner[0]))
    rim(wrap(outer[nv]), wrap(inner[nv]))
    if not closed_u:
        rim([outer[j][0] for j in range(nv + 1)], [inner[j][0] for j in range(nv + 1)])
        rim([outer[j][cols - 1] for j in range(nv + 1)], [inner[j][cols - 1] for j in range(nv + 1)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rope(points, r, seg=8, closed=False):
    """A round cord along a path, with a RopeUV attribute (x = studs along, y = 0..1 round)."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new("RopeUV")
    pts = [Vector(p) for p in points]
    n = len(pts)
    along = [0.0]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1] + (b - a).length)
    rings = []
    prev_side = None
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        b = pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)]
        t = (b - a).normalized()
        ref = prev_side if prev_side is not None else (Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)))
        side = (ref - t * ref.dot(t)).normalized()
        prev_side = side
        up = t.cross(side).normalized()
        ring = []
        for k in range(seg):
            ang = 2 * math.pi * k / seg
            v = bm.verts.new(p + (side * math.cos(ang) + up * math.sin(ang)) * r)
            v[layer] = (along[i], k / seg, 0.0)
            ring.append(v)
        rings.append(ring)
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for r0, r1 in pairs:
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def smooth_path(points, per=6):
    """Catmull-Rom through the points, `per` samples a span."""
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for s in range(per):
            t = s / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return [tuple(p) for p in out]


def round_box_ring(a, b, r, count, z, gap=0.0):
    """Points round a rounded rectangle (half sizes a, b, corner radius r) at height z, evenly by
    length, starting at the front centre and going round through +X; with `gap`, an open front
    from x = +gap round to x = -gap."""
    dense = []
    corners = [(a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180)]
    dense.append(Vector((0, -b, z)))
    for cx, cy, a0 in corners:
        for k in range(13):
            ang = math.radians(a0 + 90 * k / 12)
            dense.append(Vector((cx + r * math.cos(ang), cy + r * math.sin(ang), z)))
    dense.append(Vector((0, -b, z)))
    if gap > 0:
        dense[0] = Vector((gap, -b, z))
        dense[-1] = Vector((-gap, -b, z))
    lengths = [0.0]
    for p, q in zip(dense, dense[1:]):
        lengths.append(lengths[-1] + (q - p).length)
    total = lengths[-1]
    out = []
    j = 0
    for i in range(count + 1):
        s = total * i / count
        while j < len(lengths) - 2 and lengths[j + 1] < s:
            j += 1
        f = (s - lengths[j]) / max(lengths[j + 1] - lengths[j], 1e-9)
        out.append(dense[j].lerp(dense[j + 1], f))
    return out


def stitch_ring(lo, hi, y, inset=0.025, face=-1):
    """A closed stitch line just inside a patch's outline on a face at depth y (face -1 = front,
    +1 = back); a thin Canvas ribbon whose dashed edge stitching reads as hand sewing."""
    (x0, z0), (x1, z1) = lo, hi
    x0, x1, z0, z1 = x0 + inset, x1 - inset, z0 + inset, z1 - inset
    pts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    dense = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        for k in range(4):
            dense.append(Vector(a).lerp(Vector(b), k / 4))
    n = len(dense)
    # each point's width lies in the patch's plane, across the stitch line
    sides = [(dense[(i + 1) % n] - dense[i - 1]).normalized().cross(Vector((0, 1, 0))) for i in range(n)]
    return W.ribbon([tuple(p) for p in dense], 0.03, 0.006, side=lambda i: tuple(sides[i]), closed=True)


# --------------------------------------------------------------------------------------------
# PatchedVest
# --------------------------------------------------------------------------------------------

def vest_materials():
    return {
        "Quilt": W.make_material("Vest_Quilt", "Quilted"),
        "Leather": W.make_material("Vest_Leather", "Leather", base="#4b3221", dark="#26170d", light="#76553a"),
        "Patch": W.make_material("Vest_Patch", "Fabric", base="#6d6244", dark="#4a422e", bleach="#857a5c",
                                 bottom=-0.86, mud_amt=0.4),
        "Wool": W.make_material("Vest_Wool", "Wool", base="#59504a", dark="#3c3631", stripe="#4a3a30",
                                stripes=(9.0, 9.1)),
        "Binding": W.make_material("Vest_Binding", "Canvas", base="#34362d", dark="#22241e"),
        "Button": W.make_material("Vest_Button", "Bakelite", base="#2a1c14", light="#3e2a1c"),
    }


def build_vest(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    A, B, R = 1.2, 0.71, 0.3  # the shell's outer half sizes and corner radius
    z_top, z_bot = 0.74, -0.9
    gap = 0.06
    rings = 64
    rows = 12

    def smoothstep(e0, e1, x):
        t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
        return t * t * (3 - 2 * t)

    def neckline(x, y):
        """The top edge: a rounded neckline dipping at the front, a little at the back."""
        if y < 0:
            return 0.84 - 0.24 * smoothstep(0.58, 0.0, abs(x))
        return 0.86 - 0.05 * smoothstep(0.5, 0.0, abs(x))

    def shell(u, v):
        # padding swells the middle a little; the hem flares
        swell = 0.015 * math.sin(math.pi * v) + 0.03 * max(0.0, v - 0.75) / 0.25
        top = round_box_ring(A, B, R, rings, 0.0, gap)[int(round(u * rings))]
        z = neckline(top.x, top.y) + (z_bot - neckline(top.x, top.y)) * v
        ring = round_box_ring(A + swell, B + swell * 0.8, R, rings, z, gap)
        p = ring[int(round(u * rings))]
        n = mnoise.noise(Vector((p.x * 2.2, p.y * 2.2, p.z * 1.7)))
        return (p.x, p.y + n * 0.012, p.z + n * 0.01 * v)

    add("Shell", sheet(shell, rings, rows, -0.07), M["Quilt"], bevel=0.0)

    # shoulder yokes over the shoulders, between the head and the arms
    for sx in (-1, 1):
        def yoke(u, v, sx=sx):
            x = sx * (0.6 + 0.5 * u)
            ang = math.pi * v
            y = -B * math.cos(ang)
            z = 0.8 + (TOP + 0.09 - 0.8) * math.sin(ang) - 0.03 * u * math.sin(ang)
            return (x, y, z)

        add(f"Yoke{sx}", sheet(yoke, 6, 12, 0.07 * sx), M["Quilt"], bevel=0.0)

    # bindings: hem, neckline and the two front edges
    hem = round_box_ring(A + 0.035, B + 0.03, R, 64, z_bot + 0.02, gap)
    add("Hem", W.ribbon([tuple(p) for p in hem], 0.07, 0.03, side=(0, 0, 1)), M["Binding"], bevel=0.0)
    neck = [Vector((p.x * 1.01, p.y * 1.02, neckline(p.x, p.y) - 0.015)) for p in
            round_box_ring(A, B, R, rings, 0.0, gap)]
    nn = len(neck)
    sides = [(neck[min(i + 1, nn - 1)] - neck[max(i - 1, 0)]).normalized().cross(
        Vector((neck[i].x, neck[i].y, 0)).normalized()) for i in range(nn)]
    add("Neck", W.ribbon([tuple(p) for p in neck], 0.06, 0.03, side=lambda i: tuple(sides[i])), M["Binding"],
        bevel=0.0)
    for sx in (-1, 1):
        edge = [(sx * (gap + 0.015), -B - 0.02, z) for z in (0.6, 0.3, -0.2, z_bot + 0.02)]
        add(f"Edge{sx}", W.ribbon(edge, 0.06, 0.025, side=(1, 0, 0)), M["Binding"], bevel=0.0)

    # buttons on the right panel, cord loops from the left reaching over the gap to them
    for i, z in enumerate((0.52, 0.18, -0.16, -0.5)):
        add(f"Button{i}", W.tube(B + 0.02, B + 0.06, 0.045, v=z, xc=0.13, seg=14), M["Button"], bevel=0.006,
            segments=1)
        loop = [(-0.1, -B - 0.03, z + 0.03), (0.02, -B - 0.06, z + 0.035), (0.13, -B - 0.075, z + 0.03),
                (0.17, -B - 0.07, z), (0.13, -B - 0.075, z - 0.03), (0.02, -B - 0.06, z - 0.035),
                (-0.1, -B - 0.03, z - 0.03)]
        add(f"Loop{i}", rope(smooth_path(loop, 3), 0.012, 6), M["Leather"], bevel=0.0)

    # patches, each sewn on round its edge
    def patch(name, lo, hi, face, mat, wobble):
        y0 = face * (B + 0.022)
        y1 = face * (B + 0.045)
        pb = W.pillow_box((lo[0], min(y0, y1), lo[1]), (hi[0], max(y0, y1), hi[1]), cuts=3,
                          bulge=(0.004, 0.006, 0.004), wrinkle=0.004, seed=wobble)
        add(name, pb, mat, bevel=0.008, segments=1)
        add(name + "Stitch", stitch_ring(lo, hi, face * (B + 0.05)), M["Binding"], bevel=0.0)

    patch("LeatherPatch", (0.32, -0.12), (0.72, 0.3), -1, M["Leather"], 1.0)
    patch("CanvasPatch", (-0.78, -0.72), (-0.36, -0.36), -1, M["Patch"], 2.0)
    patch("WoolPatch", (0.18, 0.12), (0.7, 0.56), 1, M["Wool"], 3.0)
    patch("BackPatch", (-0.66, -0.62), (-0.2, -0.22), 1, M["Patch"], 4.0)

    # a sewn-on breast pocket with a flap, left chest
    add("Pocket", W.pillow_box((-0.74, -B - 0.09, 0.04), (-0.3, -B - 0.02, 0.44), cuts=3,
                                bulge=(0.01, 0.02, 0.01), wrinkle=0.005, seed=6.0), M["Patch"], bevel=0.014, segments=2)
    add("PocketFlap", W.pillow_box((-0.76, -B - 0.105, 0.33), (-0.28, -B - 0.025, 0.47), cuts=2,
                                    bulge=(0.004, 0.008, 0.012), seed=7.0), M["Patch"], bevel=0.012, segments=2)
    add("PocketButton", W.tube(B + 0.1, B + 0.12, 0.03, v=0.38, xc=-0.52, seg=12), M["Button"], bevel=0.004,
        segments=1)
    return parts


# --------------------------------------------------------------------------------------------
# PlateCarrier
# --------------------------------------------------------------------------------------------

def carrier_materials():
    return {
        "Nylon": W.make_material("PC_Nylon", "Fabric", base="#545a41", dark="#393d2c", bleach="#71745c",
                                 weave=140.0, bottom=-0.75, mud_amt=0.45),
        "Webbing": W.make_material("PC_Webbing", "Canvas", base="#4b4f38", dark="#33362a"),
        "Radio": W.make_material("PC_Radio", "Paint", base="#1d1f1c"),
        "Steel": W.make_material("PC_Steel", "Parkerized"),
        "Rubber": W.make_material("PC_Rubber", "Bakelite", base="#121212", light="#1c1c1c"),
    }


def build_carrier(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # plate bags: the front one cut away at the top corners for the arms
    add("FrontBag", W.pillow_box((-0.64, FRONT - 0.17, -0.66), (0.64, FRONT - 0.01, 0.58), cuts=5,
                                 bulge=(0.012, 0.02, 0.012), taper_top=(0, 0.78), wrinkle=0.004, seed=1.0),
        M["Nylon"], bevel=0.03, segments=2)
    add("BackBag", W.pillow_box((-0.66, BACKF + 0.01, -0.62), (0.66, BACKF + 0.17, 0.66), cuts=5,
                                bulge=(0.012, 0.02, 0.012), taper_top=(0, 0.82), wrinkle=0.004, seed=2.0),
        M["Nylon"], bevel=0.03, segments=2)

    # padded shoulder straps over the shoulders
    for sx in (-1, 1):
        path = [(sx * 0.62, FRONT - 0.09, 0.5), (sx * 0.64, FRONT - 0.06, 0.78), (sx * 0.66, -0.4, TOP + 0.06),
                (sx * 0.66, 0.0, TOP + 0.1), (sx * 0.66, 0.4, TOP + 0.06), (sx * 0.64, BACKF + 0.06, 0.8),
                (sx * 0.62, BACKF + 0.09, 0.56)]
        add(f"Shoulder{sx}", W.ribbon(smooth_path(path, 4), 0.26, 0.06, side=(1, 0, 0)), M["Nylon"], bevel=0.0)

    # the cummerbund round the sides, between the bags
    for sx in (-1, 1):
        cb = [(sx * 0.55, FRONT - 0.12, -0.3), (sx * 0.95, FRONT - 0.06, -0.3), (sx * (SIDE + 0.02), -0.3, -0.3),
              (sx * (SIDE + 0.02), 0.3, -0.3), (sx * 0.95, BACKF + 0.06, -0.3), (sx * 0.55, BACKF + 0.12, -0.3)]
        add(f"Cummer{sx}", W.ribbon(smooth_path(cb, 4), 0.5, 0.04, side=(0, 0, 1)), M["Nylon"], bevel=0.0)
        for z in (-0.16, -0.3, -0.44):
            row = [(x, y, z) for x, y, _ in smooth_path(cb, 4)]
            row = [(x * 1.004 + sx * 0.002, y + (0.02 if y > 0 else -0.02) * (abs(x) < 0.97), z) for x, y, z in row]
            add(f"CummerRow{sx}{z}", W.ribbon(row[2:-2], 0.045, 0.012, side=(0, 0, 1)), M["Webbing"], bevel=0.0)

    # MOLLE rows across the front and back bags
    for k, z in enumerate((-0.58, -0.44, -0.3, -0.16)):
        add(f"FrontRow{k}", W.ribbon([(x, FRONT - 0.185, z) for x in (-0.56, 0.0, 0.56)], 0.05, 0.012,
                                     side=(0, 0, 1)), M["Webbing"], bevel=0.0)
    for k, z in enumerate((-0.5, -0.32, -0.14, 0.04, 0.22)):
        add(f"BackRow{k}", W.ribbon([(x, BACKF + 0.185, z) for x in (-0.58, 0.0, 0.58)], 0.05, 0.012,
                                    side=(0, 0, 1)), M["Webbing"], bevel=0.0)

    # triple magazine pouch: open tops with a bungee and pull tab over each magazine
    for i, x in enumerate((-0.38, 0.0, 0.38)):
        add(f"Mag{i}", W.pillow_box((x - 0.16, FRONT - 0.39, -0.6), (x + 0.16, FRONT - 0.19, -0.08), cuts=3,
                                    bulge=(0.01, 0.02, 0.006), wrinkle=0.003, seed=3.0 + i), M["Nylon"], bevel=0.02,
            segments=2)
        add(f"MagTop{i}", W.box((0.22, 0.12, 0.1), (x, FRONT - 0.29, -0.03)), M["Steel"], bevel=0.012, segments=2)
        bungee = [(x - 0.13, FRONT - 0.36, -0.12), (x, FRONT - 0.4, 0.04), (x + 0.13, FRONT - 0.36, -0.12)]
        add(f"Bungee{i}", rope(smooth_path(bungee, 4), 0.012, 6), M["Rubber"], bevel=0.0)
        add(f"Tab{i}", W.box((0.06, 0.03, 0.08), (x, FRONT - 0.41, 0.06)), M["Rubber"], bevel=0.008, segments=1)

    # admin pouch above, with a zip line
    add("Admin", W.pillow_box((-0.26, FRONT - 0.28, 0.02), (0.4, FRONT - 0.17, 0.4), cuts=3, bulge=(0.008, 0.016, 0.008),
                              wrinkle=0.003, seed=6.0), M["Nylon"], bevel=0.02, segments=2)
    add("AdminZip", W.ribbon([(x, FRONT - 0.287, 0.35) for x in (-0.2, 0.07, 0.34)], 0.025, 0.008, side=(0, 0, 1)),
        M["Rubber"], bevel=0.0)

    # a radio in its pouch on the left of the chest, its whip antenna up past the shoulder
    add("RadioPouch", W.pillow_box((-0.6, FRONT - 0.36, -0.02), (-0.32, FRONT - 0.17, 0.36), cuts=3,
                                   bulge=(0.01, 0.02, 0.006), seed=7.0), M["Nylon"], bevel=0.02, segments=2)
    add("Radio", W.box((0.22, 0.15, 0.2), (-0.46, FRONT - 0.27, 0.44)), M["Radio"], bevel=0.02, segments=2)
    add("RadioKnob", W.rod((-0.4, FRONT - 0.27, 0.54), (-0.4, FRONT - 0.27, 0.6), 0.03, 10), M["Rubber"],
        bevel=0.004, segments=1)
    antenna = [(-0.52, FRONT - 0.27, 0.54), (-0.56, FRONT - 0.24, 0.85), (-0.64, -0.45, 1.15), (-0.68, -0.15, 1.42)]
    add("Antenna", rope(smooth_path(antenna, 5), 0.014, 6), M["Rubber"], bevel=0.0)

    # drag handle at the top of the back bag
    handle = [(-0.22, BACKF + 0.17, 0.56), (-0.12, BACKF + 0.27, 0.66), (0.12, BACKF + 0.27, 0.66),
              (0.22, BACKF + 0.17, 0.56)]
    add("Handle", W.ribbon(smooth_path(handle, 4), 0.07, 0.03, side=(0, 0, 1)), M["Webbing"], bevel=0.0)
    return parts


# --------------------------------------------------------------------------------------------
# RopeSack
# --------------------------------------------------------------------------------------------

def sack_materials():
    return {
        "Sack": W.make_material("Sack_Canvas", "Fabric", base="#6a5e41", dark="#463d2a", bleach="#857a5d",
                                weave=60.0, bottom=-0.95, mud_amt=0.55),
        "Rope": W.make_material("Sack_Rope", "Rope"),
        "Patch": W.make_material("Sack_Patch", "Fabric", base="#4f4a3a", dark="#34302a", bleach="#6b6550",
                                 weave=90.0, bottom=-0.95),
        "Binding": W.make_material("Sack_Stitch", "Canvas", base="#3a362a", dark="#28251c"),
    }


def build_sack(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    cx, cy, cz = 0.0, BACKF + 0.36, -0.1
    rx, ry, rz = 0.8, 0.38, 0.74
    neck_z = cz + rz * 0.86
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        # heavier at the bottom, gathered to a neck at the top, flat against the back
        wide = 1.0 + 0.12 * max(0.0, -z) - 0.62 * max(0.0, z - 0.45) ** 1.3
        # a stuffed sack is squarer than a ball: push the sides and bottom out toward a box
        sq = 1.0 + 0.22 * (1 - abs(z)) * (abs(x) ** 0.5)
        px, py, pz = x * rx * wide * sq, y * ry * wide, z * rz * (1.0 + 0.12 * max(0.0, -z) * abs(x))
        if z > 0.7:
            k = (z - 0.7) / 0.3
            px *= 1.0 - 0.55 * k
            py *= 1.0 - 0.55 * k
        lump = mnoise.noise(Vector((x * 1.6 + 3, y * 1.6, z * 1.6))) * 0.05
        lump += 0.06 * math.exp(-((x - 0.4) ** 2 + (z + 0.3) ** 2) * 6)  # something bulky inside
        lump += 0.05 * math.exp(-((x + 0.35) ** 2 + (z - 0.1) ** 2) * 7)
        p = Vector((px, py, pz)) + Vector((x, y * 0.6, z * 0.4)).normalized() * lump
        p.y = max(p.y, -ry * 0.7)  # pressed against the back
        v.co = Vector((cx + p.x, cy + p.y, cz + p.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add("Sack", bm, M["Sack"], bevel=0.0)

    # the gathered top above the tie: a ruffled cone of cloth
    def ruffle(u, v):
        ang = 2 * math.pi * u
        r = 0.15 + 0.1 * v + 0.025 * math.sin(ang * 9) * v
        return (cx + math.cos(ang) * r, cy + math.sin(ang) * r * 0.8, neck_z + 0.02 + 0.16 * v)

    add("Ruffle", sheet(ruffle, 36, 4, 0.02, closed_u=True), M["Sack"], bevel=0.0)

    # the tie round the neck and its knot
    tie = [(cx + math.cos(a) * 0.17, cy + math.sin(a) * 0.1, neck_z) for a in
           [2 * math.pi * k / 16 for k in range(16)]]
    add("Tie", rope(tie, 0.026, 8, closed=True), M["Rope"], bevel=0.0)
    add("Tie2", rope([(p[0] * 1.0, p[1], p[2] - 0.05) for p in tie], 0.026, 8, closed=True), M["Rope"], bevel=0.0)
    add("Knot", W.sphere((cx + 0.02, cy - 0.12, neck_z - 0.02), 0.05, 10, 8, (1.3, 0.8, 1.0)), M["Rope"],
        bevel=0.0)

    # the rope runs from the neck over each shoulder, down the front, under the arm and round to
    # the sack's bottom corner, where it is tied off round a bunched "ear" of cloth
    for sx in (-1, 1):
        path = [(cx + sx * 0.08, cy - 0.14, neck_z - 0.02), (sx * 0.5, BACKF + 0.08, 0.86),
                (sx * 0.72, 0.3, TOP + 0.05), (sx * 0.74, -0.2, TOP + 0.04), (sx * 0.74, FRONT - 0.05, 0.6),
                (sx * 0.8, FRONT - 0.06, 0.15), (sx * 1.0, FRONT - 0.02, -0.3), (sx * (SIDE + 0.03), -0.1, -0.52),
                (sx * (SIDE - 0.02), BACKF - 0.04, -0.62), (sx * 0.72, cy - 0.12, cz - rz * 0.74)]
        add(f"Strap{sx}", rope(smooth_path(path, 5), 0.026, 8), M["Rope"], bevel=0.0)
        ear = (sx * 0.74, cy - 0.04, cz - rz * 0.78)
        add(f"Ear{sx}", W.sphere(ear, 0.09, 10, 8, (0.9, 1.0, 1.1)), M["Sack"], bevel=0.0)
        loop = [(ear[0] + math.cos(a) * 0.1, ear[1] + math.sin(a) * 0.1, ear[2] + 0.06)
                for a in [2 * math.pi * k / 10 for k in range(10)]]
        add(f"EarTie{sx}", rope(loop, 0.022, 6, closed=True), M["Rope"], bevel=0.0)

    return parts


# --------------------------------------------------------------------------------------------
# FramePack
# --------------------------------------------------------------------------------------------

def frame_materials():
    return {
        "Canvas": W.make_material("FP_Canvas", "Fabric", base="#55573c", dark="#3a3b29", bleach="#737358",
                                  bottom=-0.95, mud_amt=0.5),
        "Webbing": W.make_material("FP_Webbing", "Canvas", base="#4d4b36", dark="#343226"),
        "Leather": W.make_material("FP_Leather", "Leather"),
        "Frame": W.make_material("FP_Frame", "Paint", base="#2b2e27"),
        "Steel": W.make_material("FP_Steel", "Steel"),
        "Wood": W.make_material("FP_Wood", "Wood", light="#8a6a44", dark="#3a2414", lacquer=0.6, ring_scale=30.0),
        "Wool": W.make_material("FP_Wool", "Wool", base="#5a5f52", dark="#3d4038", stripe="#2a2a26",
                                axis_center=(BACKF + 0.5, 0.86), stripes=(0.55, 0.62)),
    }


def build_frame(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    y0 = BACKF + 0.12  # the bag's back face, standing off the frame
    # the frame: two uprights bent toward the body at the top, cross bars, a bottom shelf
    for sx in (-1, 1):
        up = [(sx * 0.7, BACKF + 0.06, -0.98), (sx * 0.72, BACKF + 0.08, -0.2), (sx * 0.72, BACKF + 0.08, 0.6),
              (sx * 0.66, BACKF + 0.02, 0.86)]
        add(f"Upright{sx}", rope(smooth_path(up, 4), 0.03, 8), M["Frame"], bevel=0.0)
    for z in (-0.9, -0.3, 0.5):
        add(f"Bar{z}", W.rod((-0.72, BACKF + 0.08, z), (0.72, BACKF + 0.08, z), 0.026, 8), M["Frame"], bevel=0.0)
    add("Shelf", W.rod((-0.7, BACKF + 0.06, -0.98), (-0.7, BACKF + 0.6, -0.98), 0.024, 8), M["Frame"], bevel=0.0)
    add("Shelf2", W.rod((0.7, BACKF + 0.06, -0.98), (0.7, BACKF + 0.6, -0.98), 0.024, 8), M["Frame"], bevel=0.0)

    # the bag, a lid draping over the top, a big pocket, two side pockets
    add("Bag", W.pillow_box((-0.62, y0, -0.94), (0.62, y0 + 0.62, 0.62), cuts=6, bulge=(0.05, 0.07, 0.03),
                            wrinkle=0.012, seed=1.0), M["Canvas"], bevel=0.05, segments=2)
    add("Lid", W.pillow_box((-0.66, y0 - 0.02, 0.5), (0.66, y0 + 0.7, 0.72), cuts=4, bulge=(0.02, 0.03, 0.04),
                            taper_top=(1, 0.9), wrinkle=0.01, seed=2.0), M["Canvas"], bevel=0.05, segments=2)
    add("Pocket", W.pillow_box((-0.42, y0 + 0.6, -0.72), (0.42, y0 + 0.82, -0.08), cuts=4, bulge=(0.02, 0.04, 0.02),
                               wrinkle=0.01, seed=3.0), M["Canvas"], bevel=0.04, segments=2)
    add("PocketFlap", W.pillow_box((-0.44, y0 + 0.62, -0.24), (0.44, y0 + 0.85, -0.04), cuts=3,
                                   bulge=(0.01, 0.02, 0.02), seed=4.0), M["Canvas"], bevel=0.03, segments=2)
    for sx in (-1, 1):
        add(f"Side{sx}", W.pillow_box((sx * 0.62 + (0.0 if sx > 0 else -0.2), y0 + 0.12, -0.8),
                                      (sx * 0.62 + (0.2 if sx > 0 else 0.0), y0 + 0.5, -0.2), cuts=3,
                                      bulge=(0.03, 0.02, 0.02), wrinkle=0.008, seed=5.0 + sx), M["Canvas"],
            bevel=0.03, segments=2)
        # straps down the lid and pocket on steel buckles over leather tabs
        x = sx * 0.3
        strap = [(x, y0 + 0.2, 0.73), (x, y0 + 0.62, 0.74), (x, y0 + 0.74, 0.6), (x, y0 + 0.88, -0.1),
                 (x, y0 + 0.84, -0.5)]
        add(f"LidStrap{sx}", W.ribbon(smooth_path(strap, 4), 0.09, 0.016, side=(1, 0, 0)), M["Webbing"], bevel=0.0)
        add(f"Buckle{sx}", W.rect_frame(0.13, 0.1, 0.018, 0.02, (x, y0 + 0.89, -0.2), rot=(math.radians(90), 0, 0)),
            M["Steel"], bevel=0.003, segments=1)
        add(f"Tab{sx}", W.box((0.1, 0.02, 0.16), (x, y0 + 0.86, -0.32)), M["Leather"], bevel=0.008, segments=1)
        # padded shoulder straps from the frame top over the shoulders to the frame bottom
        sh = [(sx * 0.6, BACKF + 0.04, 0.84), (sx * 0.72, 0.3, TOP + 0.08), (sx * 0.74, -0.2, TOP + 0.06),
              (sx * 0.74, FRONT - 0.06, 0.58), (sx * 0.78, FRONT - 0.07, 0.0), (sx * 0.92, FRONT - 0.02, -0.4),
              (sx * (SIDE + 0.02), -0.1, -0.62), (sx * 0.9, BACKF + 0.04, -0.86)]
        add(f"Shoulder{sx}", W.ribbon(smooth_path(sh, 4), 0.17, 0.045, side=(1, 0, 0)), M["Webbing"], bevel=0.0)

    # blanket roll across the top, strapped down
    add("Roll", W.rod((-0.72, BACKF + 0.5, 0.86), (0.72, BACKF + 0.5, 0.86), 0.16, 20), M["Wool"], bevel=0.02,
        segments=2)
    for x in (-0.45, 0.45):
        loop = [(x, BACKF + 0.5 + math.cos(a) * 0.175, 0.86 + math.sin(a) * 0.175) for a in
                [2 * math.pi * k / 14 for k in range(14)]]
        add(f"RollStrap{x}", W.ribbon(loop, 0.07, 0.012, side=(1, 0, 0), closed=True), M["Leather"], bevel=0.0)

    # an entrenching shovel strapped to the right side, blade down
    sx = 0.92
    add("ShovelHandle", W.rod((sx, y0 + 0.3, 0.55), (sx, y0 + 0.3, -0.5), 0.035, 10), M["Wood"], bevel=0.0)
    blade = W.pillow_box((sx - 0.02, y0 + 0.16, -0.88), (sx + 0.02, y0 + 0.44, -0.5), cuts=2, bulge=(0.01, 0.0, 0.0),
                         taper_top=(1, 1.0))
    add("ShovelBlade", blade, M["Steel"], bevel=0.008, segments=1)
    for z in (0.2, -0.3):
        add(f"ShovelStrap{z}", W.ribbon([(0.62, y0 + 0.24, z), (sx + 0.05, y0 + 0.26, z), (sx + 0.05, y0 + 0.36, z),
                                         (0.62, y0 + 0.38, z)], 0.06, 0.014, side=(0, 0, 1)), M["Leather"], bevel=0.0)

    # a soot-black kettle hanging off the left side on a cord
    kx = -0.9
    lathe = bmesh.new()
    prof = [(0.001, -0.62), (0.12, -0.62), (0.15, -0.55), (0.15, -0.38), (0.12, -0.34), (0.06, -0.32),
            (0.001, -0.32)]
    rings = []
    for r, z in prof:
        rings.append([lathe.verts.new((kx + math.cos(2 * math.pi * i / 16) * r, y0 + 0.34 + math.sin(2 * math.pi * i / 16) * r, z))
                      for i in range(16)])
    for a, b in zip(rings, rings[1:]):
        for i in range(16):
            j = (i + 1) % 16
            lathe.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.remove_doubles(lathe, verts=lathe.verts, dist=1e-6)
    holes = [e for e in lathe.edges if e.is_boundary]
    if holes:
        bmesh.ops.holes_fill(lathe, edges=holes, sides=0)
    bmesh.ops.recalc_face_normals(lathe, faces=lathe.faces)
    add("Kettle", lathe, M["Steel"], bevel=0.0)
    add("Bail", rope(smooth_path([(kx - 0.14, y0 + 0.34, -0.36), (kx, y0 + 0.34, -0.2), (kx + 0.14, y0 + 0.34, -0.36)], 5),
                     0.01, 6), M["Steel"], bevel=0.0)
    add("KettleCord", rope([(kx, y0 + 0.34, -0.2), (kx + 0.12, y0 + 0.3, 0.05), (-0.64, y0 + 0.3, 0.2)], 0.012, 6),
        M["Leather"], bevel=0.0)

    # the gas-mask bag at the left hip of the frame
    add("MaskBag", W.pillow_box((-0.98, y0 - 0.02, -0.98), (-0.66, y0 + 0.3, -0.62), cuts=3, bulge=(0.03, 0.03, 0.02),
                                wrinkle=0.008, seed=8.0), M["Canvas"], bevel=0.03, segments=2)
    add("MaskBagFlap", W.pillow_box((-1.0, y0 - 0.03, -0.72), (-0.64, y0 + 0.32, -0.6), cuts=2,
                                    bulge=(0.01, 0.01, 0.02), seed=9.0), M["Canvas"], bevel=0.02, segments=2)
    return parts


# --------------------------------------------------------------------------------------------
# belts (modelled round the fit rig's LowerTorso, centre z -1.0; imported relative to it)
# --------------------------------------------------------------------------------------------

LT = -1.0  # the LowerTorso's centre in UpperTorso space


def ring_pts(a, b, r, z, count=72, wobble=0.0, phase=0.0, cx=0.0):
    pts = round_box_ring(a, b, r, count, z)[:-1]
    return [(cx + p.x, p.y, p.z + wobble * math.sin(i * 0.9 + phase)) for i, p in enumerate(pts)]


def belt_loop(width, thick, z, a=1.14, b=0.64, r=0.2, cx=0.0):
    """A flat band round a body part (a belt, a cuff, a strap)."""
    return W.ribbon(ring_pts(a, b, r, z, cx=cx), width, thick, side=lambda i: (0, 0, 1), closed=True)


def belt_materials():
    return {
        "Rope": W.make_material("Belt_Rope", "Rope"),
        "Sack": W.make_material("Belt_Sack", "Fabric", base="#6a5e41", dark="#463d2a", bleach="#857a5d", weave=60.0,
                                bottom=-1.35, mud_amt=0.55),
        "Canvas": W.make_material("Belt_Canvas", "Fabric", base="#5a573c", dark="#3d3b29", bleach="#777459",
                                  bottom=-1.35, mud_amt=0.5),
        "Nylon": W.make_material("Belt_Nylon", "Fabric", base="#545a41", dark="#393d2c", bleach="#71745c", weave=140.0,
                                 bottom=-1.35, mud_amt=0.45),
        "Webbing": W.make_material("Belt_Webbing", "Canvas", base="#4b4f38", dark="#33362a"),
        "Leather": W.make_material("Belt_Leather", "Leather"),
        "Steel": W.make_material("Belt_Steel", "Steel"),
        "Rubber": W.make_material("Belt_Rubber", "Bakelite", base="#121212", light="#1c1c1c"),
    }


def mirrored(build):
    """Roblox's importer mirrors X (Blender +X comes in on the character's left, as the fit rig's
    labels say), so the belts, which carry the knife on the left hip, are built for the right and
    flipped here."""
    def wrapped(M):
        parts = build(M)
        for part in parts:
            for v in part.bm.verts:
                v.co.x = -v.co.x
            bmesh.ops.recalc_face_normals(part.bm, faces=part.bm.faces)
        return parts
    return wrapped


def build_rope_belt(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    for k, z in enumerate((LT + 0.04, LT - 0.03)):
        add(f"Rope{k}", rope(ring_pts(1.15, 0.65, 0.22, z, wobble=0.008, phase=k * 1.7), 0.03, 8, closed=True),
            M["Rope"], bevel=0.0)
    knot = (-0.36, -0.69, LT)
    add("Knot", W.sphere(knot, 0.055, 10, 8, (1.3, 0.8, 1.0)), M["Rope"], bevel=0.0)
    for k, dx in enumerate((-0.03, 0.04)):
        tail = [(knot[0] + dx, -0.7, LT - 0.02), (knot[0] + dx * 2, -0.72, LT - 0.17), (knot[0] + dx, -0.71, LT - 0.3)]
        add(f"Tail{k}", rope(smooth_path(tail, 4), 0.024, 6), M["Rope"], bevel=0.0)
    # a drawstring bag tied on at the right back hip
    add("Bag", W.sphere((0.86, 0.5, LT - 0.2), 1.0, 14, 10, (0.17, 0.14, 0.2)), M["Sack"], bevel=0.0)
    add("BagNeck", W.rod((0.86, 0.5, LT - 0.04), (0.86, 0.5, LT + 0.04), 0.05, 10, r1=0.08), M["Sack"], bevel=0.0)
    add("BagTie", rope([(0.86 + math.cos(a) * 0.055, 0.5 + math.sin(a) * 0.055, LT - 0.02) for a in
                        [2 * math.pi * i / 10 for i in range(10)]], 0.014, 6, closed=True), M["Rope"], bevel=0.0)
    # a tin mug hung off the left back on a loop of cord
    mx, my, mz = -0.82, 0.62, LT - 0.2
    add("Mug", W.rod((mx, my, mz - 0.1), (mx, my, mz + 0.09), 0.1, 16), M["Steel"], bevel=0.0)
    add("MugHandle", rope(smooth_path([(mx + 0.1, my, mz + 0.06), (mx + 0.17, my, mz), (mx + 0.1, my, mz - 0.06)], 4),
                          0.012, 6), M["Steel"], bevel=0.0)
    add("MugCord", rope([(mx + 0.1, my, mz + 0.06), (mx + 0.08, my + 0.02, LT - 0.02)], 0.012, 6), M["Rope"],
        bevel=0.0)
    # the knife loop at the left hip
    add("KnifeLoop", rope([(-1.17 + math.cos(a) * 0.07, -0.1 + math.sin(a) * 0.07, LT - 0.08) for a in
                           [2 * math.pi * i / 10 for i in range(10)]], 0.02, 6, closed=True), M["Rope"], bevel=0.0)
    add("KnifeLoopTie", rope([(-1.16, -0.03, LT - 0.06), (-1.16, -0.02, LT + 0.02)], 0.018, 6), M["Rope"], bevel=0.0)
    return parts


def build_leather_belt(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    add("Belt", belt_loop(0.16, 0.03, LT), M["Leather"], bevel=0.0)
    add("Buckle", W.rect_frame(0.2, 0.18, 0.026, 0.03, (0, -0.665, LT)), M["Steel"], bevel=0.004, segments=1)
    add("Keeper", W.box((0.05, 0.035, 0.18), (0.16, -0.66, LT)), M["Leather"], bevel=0.006, segments=1)
    for i, x in enumerate((-0.42, 0.42)):
        add(f"Pouch{i}", W.pillow_box((x - 0.15, -0.86, LT - 0.22), (x + 0.15, -0.66, LT + 0.06), cuts=3,
                                      bulge=(0.01, 0.02, 0.01), wrinkle=0.005, seed=1.0 + i), M["Canvas"], bevel=0.02,
            segments=2)
        add(f"Flap{i}", W.pillow_box((x - 0.16, -0.88, LT - 0.02), (x + 0.16, -0.665, LT + 0.09), cuts=2,
                                     bulge=(0.004, 0.01, 0.012), seed=3.0 + i), M["Canvas"], bevel=0.016, segments=2)
        add(f"Tab{i}", W.box((0.06, 0.02, 0.12), (x, -0.885, LT - 0.04)), M["Leather"], bevel=0.006, segments=1)
        add(f"Stud{i}", W.tube(0.885, 0.9, 0.022, v=LT - 0.08, xc=x, seg=10), M["Steel"], bevel=0.003, segments=1)
    # a canteen in a canvas cover at the right back, its steel cap on top
    add("Canteen", W.pillow_box((0.6, 0.64, LT - 0.34), (0.98, 0.86, LT + 0.06), cuts=4, bulge=(0.03, 0.04, 0.02),
                                wrinkle=0.005, seed=5.0), M["Canvas"], bevel=0.04, segments=2)
    add("Cap", W.rod((0.79, 0.75, LT + 0.06), (0.79, 0.75, LT + 0.14), 0.05, 12), M["Steel"], bevel=0.0)
    # the knife frog at the left hip
    add("Frog", W.pillow_box((-1.22, -0.14, LT - 0.26), (-1.13, 0.1, LT + 0.09), cuts=2, bulge=(0.01, 0.004, 0.004),
                             seed=6.0), M["Leather"], bevel=0.012, segments=1)
    return parts


def build_battle_belt(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    add("Sleeve", belt_loop(0.27, 0.06, LT, a=1.16, b=0.66, r=0.22), M["Nylon"], bevel=0.0)
    for k, z in enumerate((LT + 0.06, LT - 0.06)):
        add(f"Row{k}", belt_loop(0.045, 0.014, z, a=1.195, b=0.695, r=0.24), M["Webbing"], bevel=0.0)
    add("Rigger", W.ribbon([(x, -0.7, LT) for x in (-0.36, -0.12, 0.12, 0.36)], 0.11, 0.02, side=(0, 0, 1)),
        M["Webbing"], bevel=0.0)
    add("Buckle", W.pillow_box((-0.1, -0.76, LT - 0.07), (0.1, -0.69, LT + 0.07), cuts=2, bulge=(0.004, 0.006, 0.004)),
        M["Steel"], bevel=0.012, segments=2)
    # two double magazine pouches at the front right
    for i, x in enumerate((0.36, 0.62)):
        add(f"Mag{i}", W.pillow_box((x - 0.12, -0.96, LT - 0.24), (x + 0.12, -0.72, LT + 0.06), cuts=3,
                                    bulge=(0.008, 0.016, 0.006), wrinkle=0.003, seed=2.0 + i), M["Nylon"], bevel=0.018,
            segments=2)
        add(f"MagTop{i}", W.box((0.17, 0.14, 0.08), (x, -0.84, LT + 0.1)), M["Steel"], bevel=0.01, segments=2)
        add(f"Bungee{i}", rope(smooth_path([(x - 0.1, -0.93, LT + 0.02), (x, -0.97, LT + 0.12),
                                            (x + 0.1, -0.93, LT + 0.02)], 4), 0.011, 6), M["Rubber"], bevel=0.0)
    # a medical pouch and a rolled dump pouch at the back, a canteen pouch at the left back
    add("Med", W.pillow_box((0.24, 0.72, LT - 0.26), (0.7, 0.94, LT + 0.08), cuts=3, bulge=(0.01, 0.02, 0.01),
                            wrinkle=0.004, seed=4.0), M["Nylon"], bevel=0.02, segments=2)
    add("MedTab", W.box((0.08, 0.03, 0.1), (0.47, 0.95, LT + 0.1)), M["Webbing"], bevel=0.006, segments=1)
    add("Dump", W.rod((-0.7, 0.8, LT - 0.02), (-0.24, 0.8, LT - 0.02), 0.09, 12), M["Nylon"], bevel=0.0)
    add("Canteen", W.pillow_box((-1.1, 0.34, LT - 0.32), (-0.82, 0.66, LT + 0.06), cuts=3, bulge=(0.02, 0.02, 0.01),
                                wrinkle=0.004, seed=5.0), M["Nylon"], bevel=0.02, segments=2)
    add("CanteenCap", W.rod((-0.96, 0.5, LT + 0.06), (-0.96, 0.5, LT + 0.13), 0.045, 12), M["Rubber"], bevel=0.0)
    # the knife sheath loop at the left hip
    add("Frog", W.pillow_box((-1.24, -0.36, LT - 0.24), (-1.15, -0.12, LT + 0.1), cuts=2, bulge=(0.008, 0.004, 0.004),
                             seed=6.0), M["Webbing"], bevel=0.01, segments=1)
    return parts


# --------------------------------------------------------------------------------------------
# gloves (modelled on the fit rig's left hand, centre (1.5, 0, -1.48); symmetric, so the same
# piece goes on either hand)
# --------------------------------------------------------------------------------------------

HX, HZ = 1.5, -1.48


def glove_materials():
    return {
        "Wool": W.make_material("Glove_Wool", "Knit"),
        "Darn": W.make_material("Glove_Darn", "Knit", base="#6e5e45", dark="#46392a", fleck="#8a7a5c", ribs=48.0),
        "Leather": W.make_material("Glove_Leather", "Leather", base="#5a3c24", dark="#2e1c10", light="#86603e"),
        "Canvas": W.make_material("Glove_Canvas", "Fabric", base="#6e6448", dark="#4a432f", bleach="#8a8164",
                                  bottom=-1.7, mud_amt=0.4),
        "Nylon": W.make_material("Glove_Nylon", "Fabric", base="#3c4030", dark="#282b20", bleach="#555a46",
                                 weave=160.0, bottom=-1.7, mud_amt=0.3),
        "Rubber": W.make_material("Glove_Rubber", "Bakelite", base="#141414", light="#202020"),
        "Webbing": W.make_material("Glove_Webbing", "Canvas", base="#33362a", dark="#22241c"),
    }


def build_wool_mitts(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # fingerless: the knit stops short of the fingers' edge
    add("Shell", W.pillow_box((HX - 0.54, -0.54, HZ - 0.1), (HX + 0.54, 0.54, HZ + 0.17), cuts=4,
                              bulge=(0.015, 0.015, 0.01), wrinkle=0.008, seed=1.0), M["Wool"], bevel=0.03, segments=2)
    add("Cuff", W.pillow_box((HX - 0.64, -0.64, HZ + 0.12), (HX + 0.64, 0.64, HZ + 0.34), cuts=3,
                             bulge=(0.01, 0.01, 0.0), wrinkle=0.01, seed=2.0), M["Wool"], bevel=0.03, segments=2)
    add("Darn", W.pillow_box((HX - 0.18, -0.57, HZ - 0.02), (HX + 0.14, -0.53, HZ + 0.12), cuts=2,
                             bulge=(0.0, 0.006, 0.0), seed=3.0), M["Darn"], bevel=0.008, segments=1)
    return parts


def build_work_gloves(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    add("Shell", W.pillow_box((HX - 0.55, -0.55, HZ - 0.19), (HX + 0.55, 0.55, HZ + 0.17), cuts=4,
                              bulge=(0.02, 0.02, 0.012), wrinkle=0.01, seed=1.0), M["Leather"], bevel=0.04, segments=2)
    # finger seams along the front, a canvas gauntlet flaring round the wrist
    for k in range(3):
        x = HX - 0.27 + k * 0.27
        add(f"Seam{k}", W.ribbon([(x, -0.565, HZ - 0.18), (x, -0.57, HZ - 0.02)], 0.02, 0.008, side=(1, 0, 0)),
            M["Leather"], bevel=0.0)
    add("Gauntlet", W.pillow_box((HX - 0.68, -0.68, HZ + 0.12), (HX + 0.68, 0.68, HZ + 0.46), cuts=3,
                                 bulge=(0.02, 0.02, 0.0), taper_top=(0, 1.08), wrinkle=0.01, seed=2.0), M["Canvas"],
        bevel=0.03, segments=2)
    add("Binding", belt_loop(0.04, 0.02, HZ + 0.45, a=0.69, b=0.69, r=0.12, cx=HX), M["Leather"], bevel=0.0)
    return parts


def build_tac_gloves(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    add("Shell", W.pillow_box((HX - 0.54, -0.54, HZ - 0.18), (HX + 0.54, 0.54, HZ + 0.17), cuts=4,
                              bulge=(0.012, 0.012, 0.01), wrinkle=0.006, seed=1.0), M["Nylon"], bevel=0.035, segments=2)
    add("Palm", W.pillow_box((HX - 0.5, -0.5, HZ - 0.2), (HX + 0.5, 0.5, HZ - 0.12), cuts=3,
                             bulge=(0.004, 0.004, 0.006), seed=2.0), M["Leather"], bevel=0.02, segments=2)
    # moulded knuckle armour on the front, padded finger backs under it
    add("Knuckles", W.pillow_box((HX - 0.4, -0.62, HZ - 0.02), (HX + 0.4, -0.54, HZ + 0.12), cuts=3,
                                 bulge=(0.006, 0.02, 0.006), seed=3.0), M["Rubber"], bevel=0.02, segments=2)
    for k in range(4):
        x = HX - 0.33 + k * 0.22
        add(f"Pad{k}", W.pillow_box((x - 0.08, -0.6, HZ - 0.17), (x + 0.08, -0.55, HZ - 0.05), cuts=2,
                                    bulge=(0.004, 0.01, 0.004), seed=4.0 + k), M["Rubber"], bevel=0.012, segments=1)
    add("Cuff", W.pillow_box((HX - 0.62, -0.62, HZ + 0.12), (HX + 0.62, 0.62, HZ + 0.3), cuts=3,
                             bulge=(0.006, 0.006, 0.0), seed=8.0), M["Nylon"], bevel=0.02, segments=2)
    add("Strap", belt_loop(0.07, 0.018, HZ + 0.2, a=0.645, b=0.645, r=0.1, cx=HX), M["Webbing"], bevel=0.0)
    add("StrapTab", W.box((0.1, 0.03, 0.08), (HX, -0.66, HZ + 0.2)), M["Webbing"], bevel=0.006, segments=1)
    return parts


# --------------------------------------------------------------------------------------------
# boots (modelled on the fit rig's left shin, centre (0.5, 0, -3.0); the foot below it, centre
# z -3.745; two meshes: Shaft on the shin, Foot on the foot)
# --------------------------------------------------------------------------------------------

BX, SZ, FZ = 0.5, -3.0, -3.745


def boot_materials():
    return {
        "Leather": W.make_material("Boot_Leather", "Leather", base="#3a281a", dark="#1e140c", light="#5e4430"),
        "Kirza": W.make_material("Boot_Kirza", "Leather", base="#241c16", dark="#120d09", light="#3e3228"),
        "Sole": W.make_material("Boot_Sole", "Bakelite", base="#161412", light="#22201c"),
        "Wrap": W.make_material("Boot_Wrap", "Fabric", base="#6a604a", dark="#463f30", bleach="#857b62",
                                bottom=-3.9, mud_amt=0.9),
        "Wrap2": W.make_material("Boot_Wrap2", "Fabric", base="#5a5048", dark="#3c3530", bleach="#726a5f",
                                 bottom=-3.9, mud_amt=0.9),
        "Rope": W.make_material("Boot_Rope", "Rope"),
        "Webbing": W.make_material("Boot_Webbing", "Canvas", base="#2e2a24", dark="#1e1b17"),
        "Steel": W.make_material("Boot_Steel", "Steel"),
        "Guard": W.make_material("Boot_Guard", "Paint", base="#2d3027"),
    }


def boot_foot(add, M, mat, toe=None, lug=False):
    add("Foot", W.pillow_box((BX - 0.53, -0.66, FZ - 0.12), (BX + 0.53, 0.55, FZ + 0.17), cuts=4,
                             bulge=(0.02, 0.03, 0.03), wrinkle=0.006, seed=11.0), mat, bevel=0.05, segments=2,
        group="Foot")
    add("Sole", W.pillow_box((BX - 0.56, -0.7, FZ - 0.2), (BX + 0.56, 0.58, FZ - 0.1), cuts=2,
                             bulge=(0.004, 0.006, 0.0), seed=12.0), M["Sole"], bevel=0.02, segments=2, group="Foot")
    add("Heel", W.box((1.08, 0.36, 0.06), (BX, 0.38, FZ - 0.22)), M["Sole"], bevel=0.015, segments=1, group="Foot")
    if lug:
        for k in range(6):
            add(f"Lug{k}", W.box((1.06, 0.06, 0.03), (BX, -0.6 + k * 0.16, FZ - 0.215)), M["Sole"], bevel=0.008,
                segments=1, group="Foot")
    if toe:
        add("Toe", W.pillow_box((BX - 0.5, -0.71, FZ - 0.1), (BX + 0.5, -0.5, FZ + 0.12), cuts=2,
                                bulge=(0.01, 0.02, 0.02), seed=13.0), toe, bevel=0.04, segments=2, group="Foot")


def build_wrapped_boots(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    boot_foot(add, M, M["Leather"])
    # cloth wound round the shin: one padded wrap, the edge of each turn standing proud and
    # slanting round the leg, tied off with twine
    add("Wrap", W.pillow_box((BX - 0.565, -0.565, SZ - 0.6), (BX + 0.565, 0.565, SZ + 0.36), cuts=6,
                             bulge=(0.02, 0.02, 0.0), wrinkle=0.012, seed=3.0), M["Wrap"], bevel=0.03, segments=2,
        group="Shaft")
    for k in range(6):
        z = SZ - 0.5 + k * 0.16
        pts = [(x, y, zz + 0.06 * (y / 0.58)) for x, y, zz in ring_pts(0.585, 0.585, 0.16, z, count=40, cx=BX)]
        add(f"Turn{k}", W.ribbon(pts, 0.05, 0.022, side=lambda i: (0, 0, 1), closed=True),
            M["Wrap"] if k % 2 else M["Wrap2"], bevel=0.0, group="Shaft")
    for k, z in enumerate((SZ - 0.42, SZ + 0.3)):
        add(f"Twine{k}", rope(ring_pts(0.6, 0.6, 0.18, z, count=40, cx=BX), 0.016, 6, closed=True), M["Rope"],
            bevel=0.0, group="Shaft")
    cross = [(BX - 0.3, -0.6, SZ - 0.4), (BX + 0.3, -0.61, SZ - 0.05), (BX - 0.28, -0.61, SZ + 0.28)]
    add("Cross", rope(smooth_path(cross, 4), 0.016, 6), M["Rope"], bevel=0.0, group="Shaft")
    return parts


def build_kirza(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    boot_foot(add, M, M["Kirza"], toe=M["Kirza"])
    # the tall tarpaulin shaft, creased at the ankle, flaring a little at the top
    add("Shaft", W.pillow_box((BX - 0.56, -0.56, SZ - 0.62), (BX + 0.56, 0.56, SZ + 0.52), cuts=5,
                              bulge=(0.015, 0.015, 0.0), taper_top=(0, 1.05), wrinkle=0.012, seed=1.0), M["Kirza"],
        bevel=0.04, segments=2, group="Shaft")
    add("Top", belt_loop(0.05, 0.02, SZ + 0.5, a=0.6, b=0.6, r=0.14, cx=BX), M["Leather"], bevel=0.0, group="Shaft")
    for k, z in enumerate((SZ - 0.48, SZ - 0.36)):
        add(f"Crease{k}", belt_loop(0.03, 0.012, z, a=0.575, b=0.575, r=0.14, cx=BX), M["Kirza"], bevel=0.0,
            group="Shaft")
    return parts


def build_combat_boots(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    boot_foot(add, M, M["Leather"], toe=M["Leather"], lug=True)
    add("Shaft", W.pillow_box((BX - 0.55, -0.56, SZ - 0.62), (BX + 0.55, 0.55, SZ + 0.12), cuts=4,
                              bulge=(0.012, 0.012, 0.0), wrinkle=0.008, seed=1.0), M["Leather"], bevel=0.04,
        segments=2, group="Shaft")
    add("Collar", belt_loop(0.09, 0.04, SZ + 0.1, a=0.6, b=0.6, r=0.14, cx=BX), M["Webbing"], bevel=0.0,
        group="Shaft")
    # laces up the front, speed hooks either side
    for k in range(6):
        z = SZ - 0.52 + k * 0.12
        for s in (-1, 1):
            add(f"Lace{k}{s}", W.ribbon([(BX - 0.13, -0.575, z), (BX + 0.13, -0.58, z + s * 0.05)], 0.022, 0.01,
                                        side=(0, 0, 1)), M["Webbing"], bevel=0.0, group="Shaft")
            add(f"Hook{k}{s}", W.tube(0.56, 0.6, 0.018, v=z, xc=BX + s * 0.16, seg=8), M["Steel"], bevel=0.0,
                group="Shaft")
    # a steel shin guard strapped on over the boot
    add("Guard", W.pillow_box((BX - 0.36, -0.68, SZ - 0.38), (BX + 0.36, -0.6, SZ + 0.46), cuts=3,
                              bulge=(0.0, 0.04, 0.0), taper_top=(0, 0.85), seed=2.0), M["Guard"], bevel=0.02,
        segments=2, group="Shaft")
    # its two straps run across its face and round to the sides of the shaft
    for k, z in enumerate((SZ - 0.2, SZ + 0.28)):
        path = [(BX - 0.565, -0.2, z), (BX - 0.5, -0.6, z), (BX - 0.3, -0.69, z), (BX + 0.3, -0.69, z),
                (BX + 0.5, -0.6, z), (BX + 0.565, -0.2, z)]
        add(f"GuardStrap{k}", W.ribbon(smooth_path(path, 3), 0.07, 0.016, side=(0, 0, 1)), M["Webbing"],
            bevel=0.0, group="Shaft")
    return parts


# asset: (materials, builder, mesh groups, the body part it is worn on, shots)
TORSO_SHOTS = {
    "front34": ((-2.8, -4.4, 1.3), (0, -0.4, -0.1), dict(lens=45), (1400, 1100)),
    "back34": ((3.0, 4.6, 1.5), (0, 0.5, -0.1), dict(lens=45), (1400, 1100)),
    "side": ((6.0, -0.2, 0.0), (0, 0.0, -0.1), dict(ortho=4.6), (1200, 1200)),
}
BELT_SHOTS = {
    "front34": ((-2.4, -3.8, 0.2), (0, -0.2, LT), dict(lens=45), (1400, 1100)),
    "back34": ((2.6, 3.9, 0.3), (0, 0.3, LT), dict(lens=45), (1400, 1100)),
}
GLOVE_SHOTS = {
    "front34": ((HX - 1.6, -2.6, HZ + 0.6), (HX, 0, HZ + 0.05), dict(lens=50), (1200, 1000)),
    "side": ((HX + 2.6, -0.8, HZ + 0.4), (HX, 0, HZ + 0.05), dict(lens=50), (1200, 1000)),
}
BOOT_SHOTS = {
    "front34": ((BX - 2.0, -3.4, SZ + 0.4), (BX, 0, SZ - 0.35), dict(lens=50), (1200, 1200)),
    "side": ((BX + 3.6, -0.6, SZ + 0.2), (BX, 0, SZ - 0.35), dict(lens=50), (1200, 1200)),
}
BODY = ("Body",)
BUILDERS = {
    "PatchedVest": (vest_materials, build_vest, BODY, "UpperTorso", TORSO_SHOTS),
    "PlateCarrier": (carrier_materials, build_carrier, BODY, "UpperTorso", TORSO_SHOTS),
    "RopeSack": (sack_materials, build_sack, BODY, "UpperTorso", TORSO_SHOTS),
    "FramePack": (frame_materials, build_frame, BODY, "UpperTorso", TORSO_SHOTS),
    "RopeBelt": (belt_materials, mirrored(build_rope_belt), BODY, "LowerTorso", BELT_SHOTS),
    "LeatherBelt": (belt_materials, mirrored(build_leather_belt), BODY, "LowerTorso", BELT_SHOTS),
    "BattleBelt": (belt_materials, mirrored(build_battle_belt), BODY, "LowerTorso", BELT_SHOTS),
    "WoolMitts": (glove_materials, build_wool_mitts, BODY, "Hand", GLOVE_SHOTS),
    "WorkGloves": (glove_materials, build_work_gloves, BODY, "Hand", GLOVE_SHOTS),
    "TacGloves": (glove_materials, build_tac_gloves, BODY, "Hand", GLOVE_SHOTS),
    "WrappedBoots": (boot_materials, build_wrapped_boots, ("Shaft", "Foot"), "LowerLeg/Foot", BOOT_SHOTS),
    "Kirza": (boot_materials, build_kirza, ("Shaft", "Foot"), "LowerLeg/Foot", BOOT_SHOTS),
    "CombatBoots": (boot_materials, build_combat_boots, ("Shaft", "Foot"), "LowerLeg/Foot", BOOT_SHOTS),
}
# where each body part's centre sits in the modelling space (UpperTorso space, Blender axes): the
# importer subtracts it so each mesh is placed relative to the part it is worn on
MOUNTS = {
    "UpperTorso": (0.0, 0.0, 0.0),
    "LowerTorso": (0.0, 0.0, LT),
    "Hand": (HX, 0.0, HZ),
    "LowerLeg": (BX, 0.0, SZ),
    "Foot": (BX, 0.0, FZ),
}


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    rig_col = bpy.data.collections.new("FitRig")
    scene.collection.children.link(rig_col)
    W.r15_fit_rig(rig_col)
    mats_fn, build_fn, groups, mount, shots = BUILDERS[NAME]
    M = mats_fn()
    objs = [W.to_object(p, col) for p in build_fn(M)]
    shots = [(k, *v) for k, v in shots.items()]
    size = 1024  # Roblox's largest map size; every piece gets it
    W.finish(NAME, ROOT, STAGE, col, M, objs, groups, {"Mount": Vector((0, 0, 0))}, shots, W.FLAT, tex=size,
             notes=f"Modelled in UpperTorso space; worn on {mount}. Body-part centres in that space "
                   "(Blender axes): " + ", ".join(f"{k} {v}" for k, v in MOUNTS.items()))


if __name__ == "__main__":
    main()
