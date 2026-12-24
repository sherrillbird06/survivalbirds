"""Sculpted parts: each is shaped as a dense mesh, its game mesh is cut down from that same shape, and
the sculpt is baked onto it. A builder then assembles parts into pieces and packs their charts into one
shared atlas (SHEET: SCULPT PIPELINE; SHEET: BLENDER BUILD QUALITY).

  Part -> form (voxel solid, worn arrises, chiselled breaks, warp)
       -> game mesh (the form decimated, so its broken edges are real) and sculpt (form + relief)
       -> its own small bake -> build/o0/parts/<name>.npz
  Atlas -> packs every part's charts; Piece -> places parts, each with its own turn and tilt

Baking part by part keeps memory low, and a change to one part re-bakes only that part. Units are studs.
"""

import math
import os

import bmesh
import bpy
import env_sculpt_lib as E
import numpy as np
import sheet_lib as S
from creature_lib import activate, apply_modifiers, node, triangles
from mathutils import Euler, Matrix, Vector

CACHE = os.path.join(S.ROOT, "build", "o0", "parts")
GAP = 5  # px kept round every chart
MARGIN = 4


# --- Closed shells -------------------------------------------------------------------------------


def loft(bm, rings):
    """Rings of equal length joined into one closed shell."""
    rows = [[bm.verts.new(tuple(p)) for p in ring] for ring in rings]
    n = len(rows[0])
    faces = [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for a, b in zip(rows, rows[1:]) for i in range(n)]
    faces += [bm.faces.new(rows[0][::-1]), bm.faces.new(rows[-1])]
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def refine(outline, cell):
    """The outline with no side longer than `cell`."""
    out = []
    outline = [np.asarray(p, float) for p in outline]
    for a, b in zip(outline, outline[1:] + outline[:1]):
        n = max(1, math.ceil(np.linalg.norm(b - a) / cell - 1e-6)) if cell else 1
        out += [a + (b - a) * i / n for i in range(n)]
    return out


def extrude(bm, outline, a, b, axis="x", cell=None):
    """A prism: the outline is in the two other axes, in x, y, z order."""
    pts = refine(outline, cell)
    steps = max(1, math.ceil((b - a) / cell)) if cell else 1
    at = {"x": lambda t, p: (t, p[0], p[1]), "y": lambda t, p: (p[0], t, p[1]), "z": lambda t, p: (p[0], p[1], t)}[axis]
    loft(bm, [[at(a + (b - a) * i / steps, p) for p in pts] for i in range(steps + 1)])


def box(bm, lo, hi, chamfer=0.0, cell=None, axis="x"):
    """A box; `chamfer` cuts the four edges that run along `axis`."""
    k = "xyz".index(axis)
    (a0, b0), (a1, b1) = [[v[i] for i in range(3) if i != k] for v in (lo, hi)]
    c = chamfer
    ring = [(a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c), (a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c)] if c else [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    extrude(bm, ring, lo[k], hi[k], axis, cell)


def tube(bm, points, radii, sides=8, smooth=0):
    """A round bar along a path."""
    points = [Vector(p) for p in points]
    radii = list(radii) if hasattr(radii, "__len__") else [radii] * len(points)
    for _ in range(smooth):  # corner cutting: a bent bar has no kinks
        new, r = [points[0]], [radii[0]]
        for i in range(len(points) - 1):
            new += [points[i].lerp(points[i + 1], 0.25), points[i].lerp(points[i + 1], 0.75)]
            r += [radii[i] * 0.75 + radii[i + 1] * 0.25, radii[i] * 0.25 + radii[i + 1] * 0.75]
        points, radii = new + [points[-1]], r + [radii[-1]]
    rings, side = [], None
    for i, p in enumerate(points):
        way = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = way.orthogonal().normalized() if side is None else (side - way * side.dot(way)).normalized()
        up = way.cross(side)
        rings.append([p + (side * math.cos(t) + up * math.sin(t)) * radii[i] for t in (math.tau * k / sides for k in range(sides))])
    loft(bm, rings)


def lathe(bm, profile, sides, at=(0, 0, 0)):
    """[(radius, z)] turned about z; a radius of 0 is given a pinhole so the shell stays closed."""
    at = Vector(at)
    loft(bm, [[at + Vector((max(r, 0.004) * math.cos(a), max(r, 0.004) * math.sin(a), z)) for a in (math.tau * k / sides for k in range(sides))] for r, z in profile])


def to_object(name, build):
    bm = bmesh.new()
    build(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


# --- Noise and distance on vertices ---------------------------------------------------------------


def soft(co, freq, seed, octaves=4):
    return E.fractal(co + np.array([seed * 5.37, seed * 3.11, seed * 7.73]), freq, octaves)


def step(low, high, x):
    return S.smoothstep(low, high, x)


def path_distance(co, path):
    """Distance to a polyline through space."""
    best = np.full(len(co), 1e9)
    path = np.asarray(path, float)
    for a, b in zip(path, path[1:]):
        d = b - a
        t = np.clip((co - a) @ d / max(d @ d, 1e-9), 0, 1)
        best = np.minimum(best, np.linalg.norm(co - (a + t[:, None] * d), axis=1))
    return best


def wander(a, b, seed, amount=0.12, steps=14):
    """A crack's path from a to b: a random walk pinned at both ends."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    walk = np.cumsum(rng.normal(0, amount / 2.2, (steps + 1, 3)), axis=0)
    t = np.linspace(0, 1, steps + 1)[:, None]
    walk -= walk[0] * (1 - t) + walk[-1] * t
    return a + (b - a) * t + walk


# --- Materials --------------------------------------------------------------------------------------


class Coat(E.Layers):
    """A sculpt's material. Scans are laid on from three sides by the object's own axes, grain along
    x. Everything finer than the mesh goes through a bump, which the normal bake keeps."""

    def __init__(self, name, seed):
        super().__init__(name)
        self.seed = seed
        self.relief = []

    def scan(self, folder, kind, tile, res="2k"):
        raw = kind != "diff"
        tex = node(self.tree, "ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(S.SOURCE, folder, f"{folder}_{kind}_{res}.jpg"), check_existing=True)
        tex.image.colorspace_settings.name = "Non-Color" if raw else "sRGB"
        tex.projection, tex.projection_blend = "BOX", 0.12
        m = node(self.tree, "ShaderNodeMapping")
        m.inputs["Scale"].default_value = (1 / tile,) * 3
        m.inputs["Location"].default_value = (self.seed * 0.317 % 1, self.seed * 0.713 % 1, self.seed * 0.529 % 1)
        self.link(self.coords, m.inputs["Vector"])
        self.link(m.outputs[0], tex.inputs["Vector"])
        return tex.outputs["Color"]

    def cells(self, scale, feature="F1", warp=0.0):
        """Broken stone in concrete: -> distance, colour. `warp` studs of noise bend the cells."""
        v = node(self.tree, "ShaderNodeTexVoronoi")
        v.feature = feature
        v.inputs["Scale"].default_value = scale
        at = self.coords
        if warp:
            wave = node(self.tree, "ShaderNodeTexNoise")
            wave.inputs["Scale"].default_value = scale * 0.8
            wave.inputs["Detail"].default_value = 3.0
            self.link(at, wave.inputs["Vector"])
            push = node(self.tree, "ShaderNodeVectorMath")
            push.operation = "MULTIPLY_ADD"
            self.link(wave.outputs["Color"], push.inputs[0])
            push.inputs[1].default_value = (2 * warp,) * 3
            self.link(at, push.inputs[2])
            at = push.outputs[0]
        self.link(at, v.inputs["Vector"])
        return v.outputs["Distance"], v.outputs.get("Color")

    def grey(self, color):
        n = node(self.tree, "ShaderNodeRGBToBW")
        self._put(color, n.inputs[0])
        return n.outputs[0]

    def add(self, *terms):
        out = terms[0]
        for t in terms[1:]:
            out = self.math("ADD", out, t)
        return out

    def mul(self, *terms):
        out = terms[0]
        for t in terms[1:]:
            out = self.math("MULTIPLY", out, t)
        return out

    def raise_by(self, value, studs):
        """`value` (0..1) times `studs` joins the relief."""
        self.relief.append(self.math("MULTIPLY", value, studs))

    def picture(self, path, lo, hi):
        """An image laid on the x-z plane between two corners, seen from -y."""
        tex = node(self.tree, "ShaderNodeTexImage")
        tex.image = bpy.data.images.load(path, check_existing=False)
        tex.image.colorspace_settings.name = "Non-Color"
        tex.extension = "CLIP"
        m = node(self.tree, "ShaderNodeMapping")
        split = node(self.tree, "ShaderNodeSeparateXYZ")
        join = node(self.tree, "ShaderNodeCombineXYZ")
        self.link(self.coords, split.inputs[0])
        self.link(split.outputs[0], join.inputs[0])
        self.link(split.outputs[2], join.inputs[1])
        size = (hi[0] - lo[0], hi[1] - lo[1])
        m.inputs["Scale"].default_value = (1 / size[0], 1 / size[1], 1)
        m.inputs["Location"].default_value = (-lo[0] / size[0], -lo[1] / size[1], 0)
        self.link(join.outputs[0], m.inputs["Vector"])
        self.link(m.outputs[0], tex.inputs["Vector"])
        return self.grey(tex.outputs["Color"])

    def finish(self, color, rough):
        out = super().finish(color, rough, {})
        if self.relief:
            bump = node(self.tree, "ShaderNodeBump")
            bump.inputs["Distance"].default_value = 1.0
            bump.inputs["Strength"].default_value = 1.0
            self.link(self.add(*self.relief), bump.inputs["Height"])
            self.link(bump.outputs[0], self.bsdf.inputs["Normal"])
        return out


def hexes(*names):
    return [tuple(float(v) for v in S.rgb(n)) for n in names]


def coat_of_paint(k, under, color, level, seed, stain="#5E4A38", halo=0.4, grain=1.5):
    """Old paint: `level` (0..1) is how much of it holds here. The edge is crisp, lifted, and dirty.
    A low `grain` leaves the loss to `level`, so it stays where something caused it."""
    flakes = k.add(k.mul(k.noise(1.1 + seed * 0.07, 9), 0.62), k.mul(k.noise(7.0 + seed, 6), 0.38))
    edge = k.math("SUBTRACT", k.add(level, k.mul(k.math("SUBTRACT", flakes, 0.5), grain)), 0.5)
    keep = k.ramp(edge, -0.008, 0.012)
    rim = k.mul(keep, k.ramp(edge, 0.16 * grain / 1.5, 0.0))
    chalk = k.ramp(k.noise(1.9, 10), 0.3, 0.7, 0.68, 1.08)
    coat = k.mix(1.0, color, chalk, "MULTIPLY")
    coat = k.mix(k.mul(k.ramp(k.noise(26, 4), 0.58, 0.66), 0.5), coat, tuple(c * 0.72 for c in color))
    coat = k.mix(k.mul(rim, halo), coat, hexes(stain)[0])
    k.raise_by(keep, 0.010)
    k.raise_by(k.mul(rim, keep), 0.006)
    return k.mix(keep, under, coat), keep


def asphalt(k, laid):
    """Sixty-year-old asphalt: the binder has gone grey, feet have bared the stone, frost has crazed
    it. Raises its own relief where `laid`; gives its colour."""
    worn, craze, _, patch, _ = k.attribute("Deck")
    scan, height = k.scan("asphalt_02", "diff", 4.0, "1k"), k.grey(k.scan("asphalt_02", "disp", 4.0, "1k"))
    color = k.mix(0.35, k.hsv(scan, 0.55, 1.0), hexes("#6A645A")[0])
    color = k.mix(1.0, color, k.ramp(k.noise(0.55, 8), 0.3, 0.7, 0.80, 1.14), "MULTIPLY")
    new = k.ramp(k.add(patch, k.mul(k.math("SUBTRACT", k.noise(4, 6), 0.5), 0.2)), 0.47, 0.53)
    color = k.mix(new, color, k.mix(1.0, color, hexes("#D2CEC8")[0], "MULTIPLY"))
    # the stone in it, two sizes, bare where people walk
    bare = k.ramp(k.add(worn, k.mul(k.math("SUBTRACT", k.noise(1.8, 8), 0.5), 0.9)), 0.30, 0.75)
    for size, share, lift in ((15.0, 0.52, 0.014), (24.0, 0.50, 0.009)):
        rim = k.cells(size, "DISTANCE_TO_EDGE", 0.02)[0]
        pick = k.grey(k.cells(size, "F1", 0.02)[1])
        stone = k.mul(k.ramp(rim, 0.05, 0.13), k.ramp(pick, share, share + 0.04), k.ramp(bare, 0.0, 1.0, 0.15, 1.0))
        color = k.mix(k.mul(stone, 0.60), color, k.mix(k.ramp(pick, share, 0.75), hexes("#5C564D")[0], hexes("#8F877A")[0]))
        k.raise_by(k.mul(laid, stone, k.ramp(rim, 0.05, 0.30)), lift)
    # a net of hair cracks where the ground of it gave
    net = k.cells(2.1, "DISTANCE_TO_EDGE", 0.09)[0]
    fine = k.cells(4.6, "DISTANCE_TO_EDGE", 0.05)[0]
    weak = k.ramp(k.add(craze, k.mul(k.math("SUBTRACT", k.noise(1.4, 6), 0.5), 0.9)), 0.45, 0.80)
    line = k.math("MAXIMUM", k.ramp(net, 0.045, 0.008), k.mul(k.ramp(fine, 0.060, 0.012), k.ramp(weak, 0.7, 1.0)))
    line = k.mul(line, weak)
    color = k.mix(k.mul(line, 0.70), color, hexes("#2F2B25")[0])
    k.raise_by(k.mul(laid, line), -0.022)
    k.raise_by(k.mul(laid, height), 0.030)
    k.raise_by(k.mul(laid, new), 0.018)
    return color


def concrete(name, seed, tint="#8E887B", one="#B9B3A3", two="#A38B48", coat3=None, dark="#57524A", lumps=1.0, grain=1.5, topping=False):
    """Cast concrete. Attributes: Wear = ridge, cavity, damp, moss; Paint = first coat, second coat,
    third coat, screed; Hurt = broken, crack, rust, soot. `lumps` scales the skin's unevenness: thin
    castings came out of steel moulds and lie flatter than slabs. With `topping` the screed is old
    asphalt, and a fourth attribute, Deck, says where it is worn, crazed, silted and patched."""
    k = Coat(name, seed)
    ridge, cavity, damp, moss, _ = k.attribute("Wear")
    p1, p2, p3, screed, _ = k.attribute("Paint")
    broken, crack, rust, soot, _ = k.attribute("Hurt")
    diff, disp = k.scan("dirty_concrete", "diff", 8.0), k.grey(k.scan("dirty_concrete", "disp", 8.0))
    tone = hexes(tint, dark, "#B8B1A2", "#6B655A", "#A89F8F", "#7B6350", "#3B382F", "#5C3C28", "#74502F", "#474F31", "#6A7046")
    skin = k.mix(0.45, k.hsv(diff, 0.7, 1.05), tone[0])
    skin = k.mix(1.0, skin, k.ramp(k.noise(0.6, 9), 0.32, 0.68, 0.66, 1.12), "MULTIPLY")
    # the skin of cement: board marks, pinholes, a bloom of lime
    holes = k.ramp(k.cells(9.0)[0], 0.13, 0.06)
    holes = k.mul(holes, k.ramp(k.noise(1.7, 3), 0.52, 0.60))
    lime = k.ramp(k.noise(3.1, 9), 0.56, 0.70)
    skin = k.mix(k.mul(lime, 0.35), skin, tone[2])
    skin = k.mix(k.mul(holes, 0.7), skin, tone[6])
    # a screed of poor asphalt over the slab
    grit, gritc = k.cells(22.0)
    top = k.mix(k.mul(k.grey(gritc), k.ramp(k.noise(1.6, 6), 0.35, 0.65, 0.25, 0.8)), tone[1], hexes("#746D61")[0])
    top = k.mix(1.0, top, k.ramp(k.noise(0.7, 9), 0.3, 0.7, 0.66, 1.18), "MULTIPLY")
    top = k.mix(k.mul(k.ramp(k.noise(2.6, 9), 0.54, 0.66), 0.45), top, hexes("#7D7566")[0])  # dust and silt
    laid = k.ramp(k.add(screed, k.mul(k.math("SUBTRACT", k.noise(5, 6), 0.5), 0.15 if topping else 0.35)), 0.49, 0.51)
    if topping:
        top = asphalt(k, laid)
    skin = k.mix(laid, skin, top)
    skin = k.mix(k.mul(ridge, 0.45), skin, tone[2])
    # where it broke: gravel in a paler, sandy matrix
    stone, stonec = k.cells(8.5)
    pebble = k.mul(k.ramp(stone, 0.42, 0.30), k.ramp(k.grey(stonec), 0.35, 0.45))
    inside = k.mix(k.ramp(k.noise(16, 6), 0.35, 0.65), tone[4], tone[3])
    rocks = k.mix(k.grey(stonec), hexes("#5F5850")[0], hexes("#9A8C7C")[0])
    inside = k.mix(pebble, inside, rocks)
    torn = k.ramp(k.add(broken, k.mul(k.math("SUBTRACT", k.noise(9, 5), 0.5), 0.6)), 0.44, 0.52)
    color = k.mix(torn, skin, inside)
    whole = k.math("SUBTRACT", 1.0, torn)
    k.raise_by(disp, 0.036 * lumps)
    k.raise_by(k.noise(30, 4), 0.010 * lumps)
    k.raise_by(holes, -0.03 * lumps)
    if topping:
        silt = k.attribute("Deck")[2]
        drift = k.ramp(k.add(silt, k.mul(k.math("SUBTRACT", k.noise(3.4, 8), 0.5), 0.8)), 0.42, 0.62)
        sand = k.mix(k.ramp(k.noise(34, 3), 0.35, 0.65), hexes("#5E5546")[0], hexes("#857A66")[0])
        color = k.mix(k.mul(drift, 0.85), color, sand)
        k.raise_by(k.mul(drift, k.noise(28, 4)), 0.022)
    else:
        k.raise_by(k.mul(laid, k.ramp(grit, 0.5, 0.0)), 0.016)
    k.raise_by(k.mul(laid, whole), 0.03)
    k.raise_by(k.mul(torn, pebble, k.ramp(stone, 0.42, 0.0)), 0.07)
    k.raise_by(k.mul(torn, k.noise(13, 6)), 0.05)
    # the coats, each only on whole concrete
    held = None
    for i, (paint, tint_) in enumerate(((p1, one), (p2, two), (p3, coat3))):
        if tint_ is None:
            continue
        color, keep = coat_of_paint(k, color, hexes(tint_)[0], k.mul(paint, k.math("SUBTRACT", 1.0, k.mul(broken, 0.9))), i * 1.7 + seed % 5, grain=grain)
        held = keep if held is None else k.math("MAXIMUM", held, keep)
    # rust weeps, damp, soot, dirt in the hollows, moss
    weep = k.ramp(k.add(rust, k.mul(k.math("SUBTRACT", k.noise(4, 7, (1, 1, 0.18)), 0.5), 0.5)), 0.30, 0.95)
    color = k.mix(k.mul(weep, 0.75), color, k.mix(k.noise(7, 5), tone[7], tone[8]))
    wet = k.ramp(k.add(damp, k.mul(k.math("SUBTRACT", k.noise(2.2, 8, (1, 1, 0.3)), 0.5), 0.7)), 0.32, 0.80)
    color = k.mix(k.mul(wet, 0.80), color, k.mix(1.0, color, hexes("#77705F")[0], "MULTIPLY"))
    color = k.mix(k.mul(soot, k.ramp(k.noise(3, 7), 0.3, 0.7, 0.3, 1.0), 0.7), color, tone[6])
    color = k.mix(k.mul(cavity, 0.55), color, tone[6])
    color = k.mix(k.mul(crack, 0.85), color, hexes("#25221D")[0])
    grown = k.ramp(k.add(moss, k.mul(k.math("SUBTRACT", k.noise(6, 8), 0.5), 0.9)), 0.46, 0.62)
    color = k.mix(k.mul(grown, 0.9), color, k.mix(k.ramp(k.noise(19, 4), 0.35, 0.65), tone[9], tone[10]))
    k.raise_by(k.mul(grown, k.add(0.6, k.noise(24, 5))), 0.05)
    rough = k.math("SUBTRACT", k.ramp(k.grey(k.scan("dirty_concrete", "rough", 8.0)), 0.2, 0.9, 0.74, 0.95), k.mul(wet, 0.20))
    rough = k.math("SUBTRACT", rough, k.mul(held, 0.14)) if held is not None else rough
    return k.finish(color, k.add(rough, k.mul(grown, 0.15)))


def steel(name, seed, paint=None, base="#5A3D2B", level=1.0, picture=None, ink="#22282B", second=None, polish=None, grain=1.5, pale="#764C2F"):
    """Rolled steel gone to rust, under what is left of its paint. Wear = ridge, cavity, damp, moss;
    Paint = first coat, second coat, polish, the side a sign is painted on; Hurt = -, -, rust runs, dirt."""
    k = Coat(name, seed)
    ridge, cavity, damp, _, _ = k.attribute("Wear")
    p1, p2, p3, front, _ = k.attribute("Paint")
    _, _, runs, soot, _ = k.attribute("Hurt")
    diff, disp = k.scan("rusty_metal_02", "diff", 3.6), k.grey(k.scan("rusty_metal_02", "disp", 3.6))
    old, light, deep = hexes(base, pale, "#33271F")
    metal = k.mix(0.72 if polish else 0.55, k.hsv(diff, 0.95, 0.58), old)
    metal = k.mix(k.mul(k.ramp(k.noise(3.5, 8), 0.50, 0.68), 0.45 if polish else 1.0), metal, light)
    metal = k.mix(k.ramp(k.noise(2.1, 7), 0.55, 0.75), metal, deep)
    color, held = metal, None
    rough = k.ramp(k.grey(k.scan("rusty_metal_02", "rough", 3.6)), 0.2, 0.9, 0.80, 0.96)
    for i, (tint, amount) in enumerate(((paint, p1), (second, p2))):
        if tint is None:
            continue
        amount = k.math("SUBTRACT", k.mul(amount, level), k.mul(ridge, 0.16))
        coat = hexes(tint)[0]
        if picture and i == 0:
            path, lo, hi = picture
            words = k.mul(k.picture(path, lo, hi), k.ramp(k.noise(5, 8), 0.28, 0.42, 0.45, 1.0))
            words = k.mul(words, front)
            coat = (k.mix(words, coat, hexes(ink)[0]),)
            color, keep = printed(k, color, coat[0], amount, seed, grain)
        else:
            color, keep = coat_of_paint(k, color, coat, amount, i * 1.3 + seed % 4, "#55341F", 0.7, grain)
        held = keep if held is None else k.math("MAXIMUM", held, keep)
    if held is not None:
        rough = k.math("SUBTRACT", rough, k.mul(held, 0.30))
    bare = k.math("SUBTRACT", 1.0, held) if held is not None else 1.0
    k.raise_by(k.mul(disp, bare), 0.018)  # rust is pitted, paint lies smooth over it
    k.raise_by(k.mul(k.ramp(k.noise(17, 5), 0.35, 0.65), bare), 0.006)
    k.raise_by(k.noise(2.0, 4), 0.012)
    if polish:  # a rail's running line: wheels kept it bright until five years ago
        shine = k.ramp(k.add(p3, k.mul(k.math("SUBTRACT", k.noise(3, 7, (0.15, 1, 1)), 0.5), 0.8)), 0.42, 0.62)
        streak = k.ramp(k.noise(6, 7, (0.10, 1, 1)), 0.32, 0.66, 0.55, 1.25)
        color = k.mix(k.mul(shine, 0.85), color, k.mix(1.0, hexes(polish)[0], streak, "MULTIPLY"))
        rough = k.math("SUBTRACT", rough, k.mul(shine, 0.30))
    weep = k.ramp(k.add(runs, k.mul(k.math("SUBTRACT", k.noise(5, 7, (1, 1, 0.14)), 0.5), 0.9)), 0.42, 1.0)
    color = k.mix(k.mul(weep, 0.7), color, hexes("#5C3A25")[0])
    color = k.mix(k.mul(cavity, 0.5), color, hexes("#33291F")[0])
    color = k.mix(k.mul(k.add(soot, k.mul(damp, 0.4)), k.ramp(k.noise(2.7, 7), 0.35, 0.7), 0.55), color, hexes("#4A4438")[0])
    return k.finish(color, rough)


def printed(k, under, coat, level, seed, grain=1.5):
    """coat_of_paint, for a coat that is itself a picture."""
    flakes = k.add(k.mul(k.noise(1.3, 9), 0.6), k.mul(k.noise(8.0, 6), 0.4))
    edge = k.math("SUBTRACT", k.add(level, k.mul(k.math("SUBTRACT", flakes, 0.5), grain)), 0.5)
    keep = k.ramp(edge, -0.008, 0.012)
    rim = k.mul(keep, k.ramp(edge, 0.14 * grain / 1.5, 0.0))
    sun = k.mix(1.0, coat, k.ramp(k.noise(1.4, 8), 0.3, 0.7, 0.82, 1.08), "MULTIPLY")
    sun = k.mix(k.mul(rim, 0.75), sun, hexes("#55341F")[0])
    k.raise_by(keep, 0.010)
    return k.mix(keep, under, sun), keep


def timber(name, seed, tint="#7E766A", dark="#4A4238", paint=None, tar=0.0):
    """Weathered timber, grain along x, end grain on faces that look along x."""
    k = Coat(name, seed)
    ridge, cavity, damp, moss, _ = k.attribute("Wear")
    p1, _, _, _, _ = k.attribute("Paint")
    ends, split, runs, soot, _ = k.attribute("Hurt")
    pale, deep = hexes(tint, dark)
    diff = k.scan("weathered_brown_planks", "diff", 7.1)
    grain = k.noise(1.0, 9, (0.55, 11, 11))
    fine = k.noise(1.0, 7, (1.6, 46, 46))
    face = k.mix(0.6, k.hsv(diff, 0.45, 1.1), pale)
    face = k.mix(k.ramp(grain, 0.42, 0.62), face, deep)
    face = k.mix(k.mul(k.ramp(fine, 0.52, 0.66), 0.55), face, tuple(c * 0.5 for c in deep))
    face = k.mix(k.mul(ridge, 0.35), face, hexes("#A39B8C")[0])
    k.raise_by(grain, 0.035)
    k.raise_by(fine, 0.016)
    # end grain: rings about a heart that isn't in the middle
    split_xyz = node(k.tree, "ShaderNodeSeparateXYZ")
    k.link(k.coords, split_xyz.inputs[0])
    y, z = k.add(split_xyz.outputs[1], 0.07), k.add(split_xyz.outputs[2], -0.11)
    radius = k.math("SQRT", k.add(k.mul(y, y), k.mul(z, z)))
    ring = k.math("SINE", k.mul(k.add(radius, k.mul(k.noise(3, 4), 0.06)), 95.0))
    ring = k.ramp(ring, -0.6, 0.8)
    cut = k.mix(ring, tuple(c * 0.8 for c in deep), tuple(c * 0.85 for c in pale))
    face = k.mix(ends, face, cut)
    k.raise_by(k.mul(ends, ring), 0.012)
    color, rough = face, k.ramp(grain, 0.3, 0.7, 0.82, 0.96)
    if paint:
        color, keep = coat_of_paint(k, color, hexes(paint)[0], k.math("SUBTRACT", p1, k.mul(k.ramp(grain, 0.5, 0.7), 0.25)), seed % 5, "#5A5144")
        rough = k.math("SUBTRACT", rough, k.mul(keep, 0.2))
    if tar:
        color = k.mix(k.mul(k.ramp(k.noise(1.3, 8), 0.3, 0.6), tar), color, hexes("#2E2A25")[0])
    color = k.mix(k.mul(cavity, 0.6), color, hexes("#2A251F")[0])
    color = k.mix(k.mul(split, 0.9), color, hexes("#1F1B17")[0])
    color = k.mix(k.mul(k.ramp(k.add(runs, k.mul(k.math("SUBTRACT", k.noise(5, 6), 0.5), 0.8)), 0.4, 0.9), 0.6), color, hexes("#5B3F2E")[0])
    color = k.mix(k.mul(damp, k.ramp(k.noise(2, 7), 0.3, 0.7), 0.6), color, hexes("#3F392F")[0])
    color = k.mix(k.mul(soot, 0.6), color, hexes("#5E564A")[0])
    grown = k.ramp(k.add(moss, k.mul(k.math("SUBTRACT", k.noise(7, 8), 0.5), 0.9)), 0.46, 0.62)
    color = k.mix(k.mul(grown, 0.85), color, k.mix(k.ramp(k.noise(20, 4), 0.35, 0.65), *hexes("#474F31", "#6A7046")))
    k.raise_by(k.mul(grown, k.noise(24, 5)), 0.05)
    return k.finish(color, rough)


def ballast(name, seed):
    """Crushed granite that trains have rusted. Paint = each stone's own shade, its own hue, brake dust
    and rust, dirt between the stones; Wear as ever."""
    k = Coat(name, seed)
    ridge, cavity, damp, moss, _ = k.attribute("Wear")
    shade, hue, rusty, dirt, _ = k.attribute("Paint")
    dark, pale, pink, brown, rust, soil, edge = hexes("#4A443D", "#8B8274", "#7F6C5E", "#64513F", "#5E4430", "#40382E", "#A39A8A")
    face = k.mix(shade, dark, pale)
    face = k.mix(k.ramp(hue, 0.78, 0.90, 0.0, 0.55), face, pink)
    face = k.mix(k.ramp(hue, 0.45, 0.10, 0.0, 0.8), face, brown)
    scan = k.grey(k.scan("concrete_debris", "diff", 3.0, "1k"))
    face = k.mix(0.8, face, k.ramp(scan, 0.08, 0.55, 0.6, 1.35), "MULTIPLY")
    face = k.mix(k.mul(k.ramp(k.cells(34.0)[0], 0.42, 0.25), 0.4), face, dark)  # the grain of granite
    face = k.mix(k.mul(ridge, 0.35), face, edge)
    dust = k.mul(rusty, k.ramp(k.noise(2.3, 8), 0.3, 0.65, 0.35, 1.0))
    face = k.mix(k.mul(dust, 0.62), face, rust)
    face = k.mix(k.mul(dirt, k.ramp(k.noise(9, 6), 0.3, 0.6, 0.7, 1.0)), face, soil)
    face = k.mix(k.mul(cavity, 0.55), face, hexes("#2E2821")[0])
    grown = k.ramp(k.add(moss, k.mul(k.math("SUBTRACT", k.noise(6, 8), 0.5), 0.9)), 0.46, 0.62)
    face = k.mix(k.mul(grown, 0.8), face, k.mix(k.ramp(k.noise(19, 4), 0.35, 0.65), *hexes("#474F31", "#6A7046")))
    k.raise_by(k.noise(14, 6), 0.012)
    k.raise_by(k.noise(40, 4), 0.005)
    return k.finish(face, k.ramp(scan, 0.1, 0.5, 0.80, 0.95))


def plain(name, seed, tint, rough=0.6, dust=0.5):
    """Rubber, bakelite, porcelain: one colour under dust."""
    k = Coat(name, seed)
    ridge, cavity, _, _, _ = k.attribute("Wear")
    base = hexes(tint)[0]
    color = k.mix(1.0, base, k.ramp(k.noise(3, 7), 0.3, 0.7, 0.8, 1.15), "MULTIPLY")
    settle = k.ramp(k.noise(2.4, 8), 0.35, 0.72)
    color = k.mix(k.mul(settle, dust), color, hexes("#80766A")[0])
    color = k.mix(k.mul(cavity, 0.5), color, hexes("#2A2621")[0])
    color = k.mix(k.mul(ridge, 0.25), color, tuple(min(1, c * 1.5 + 0.03) for c in base))
    k.raise_by(k.noise(24, 5), 0.006)
    return k.finish(color, k.add(rough, k.mul(settle, 0.25)))


# --- Parts -----------------------------------------------------------------------------------------


class Part:
    """name, coat = a material factory (name, seed) -> material; base(bm) builds the solid.

    voxel   None: the base is used as it is (thin steel); base(bm, cell) is then called twice, with
            cell None for the game mesh and a fine one for the sculpt
    cuts    [(centre, radii)] broken out; warp(co) -> co bends the whole part
    grooves [(path, half width, depth)] cracks and splits pressed into the surface; into the top, with `deep`
    relief(co, n) -> height added to the sculpt only; paint(co, n) -> dict of attribute channels
    deep(co, fine) -> studs the shape is sunk by; the game mesh asks with fine False, for what it can hold
    deck(co, n) -> four channels (worn, crazed, silted, patched) for a concrete with a topping
    hidden  {side: share of `texels`} for sides nobody sees: 0 -x, 1 +x, 2 -y, 3 +y, 4 below, 5 above
    extras  [(base(bm, cell), coat)] bars, bolts and loops fixed into it
    crisp   sawn edges stay sharp: only what bends less than 38 degrees is shaded smooth
    real    triangles of a game mesh cut from the finished sculpt, cracks and all, not from the plain base
    flat    sharp faces, for glass
    """

    def __init__(self, name, coat, base, tris=600, voxel=0.03, arris=0.04, cuts=(), warp=None, grooves=(), relief=None,
                 paint=None, extras=(), texels=128, seed=0, cell=0.05, moss=None, bevel=0.0, faceted=False, deep=None, deck=None, hidden=None, real=None, flat=False, crisp=False):
        self.__dict__.update(locals())
        self.seed = seed or sum(map(ord, name))

    # -- shape

    def form(self, coat):
        if self.voxel is None:
            obj = to_object(self.name, lambda bm: self.base(bm, self.cell))
            obj.data.materials.append(coat)
            self.edges = E.sharp_edges(to_object("Edges", lambda bm: self.base(bm, None)))
            bpy.data.objects.remove(bpy.data.objects["Edges"])
            if self.real and self.arris and len(self.edges):
                E.wear_arris(obj, E.contact_mask(obj, self.edges, self.arris * 3), self.arris, 2.2)
            self.hurt = np.zeros(len(obj.data.vertices))
            return obj
        obj = to_object(self.name, self.base)
        self.edges = E.sharp_edges(obj)
        m = obj.modifiers.new("Voxel", "REMESH")
        m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", self.voxel, True
        apply_modifiers(obj)
        obj.data.materials.clear()
        obj.data.materials.append(coat)
        if self.arris and len(self.edges):
            E.wear_arris(obj, E.contact_mask(obj, self.edges, self.arris * 3), self.arris, 2.2)
        torn = bpy.data.materials.new("Torn")
        self.hurt = np.zeros(len(obj.data.vertices))
        for i, (centre, radii) in enumerate(self.cuts):  # one by one: breaks may run into each other
            E.carve(obj, [E.chip_cutter("Cut", centre, radii, self.seed + i * 13, 0.45)], torn, lambda co, n: co[:, :2])
        if self.cuts:
            self.hurt = E.cut_mask(obj, torn)
            obj.data.polygons.foreach_set("material_index", np.zeros(len(obj.data.polygons), np.int32))
            obj.data.materials.pop(index=1)
        return obj

    def sink(self, obj, fine):
        if self.deep:
            co = E.get_co(obj.data)
            co[:, 2] -= self.deep(co, fine)
            E.set_co(obj.data, co)

    def game_mesh(self, form):
        if self.voxel is None:
            low = to_object(self.name + "_Low", lambda bm: self.base(bm, None))
            if self.bevel:
                b = low.modifiers.new("Bevel", "BEVEL")
                b.width, b.segments, b.limit_method, b.angle_limit = self.bevel, 1, "ANGLE", math.radians(35)
        else:
            low = form.copy()
            low.data = form.data.copy()
            bpy.context.scene.collection.objects.link(low)
            self.sink(low, False)
            d = low.modifiers.new("Few", "DECIMATE")
            d.ratio, d.use_collapse_triangulate = min(1.0, self.tris / triangles(form)), True
        apply_modifiers(low)
        return low

    def bend(self, obj):
        if self.warp:
            E.set_co(obj.data, self.warp(E.get_co(obj.data)))

    # -- sculpt

    def sculpt(self, obj):
        mesh = obj.data
        co, n = E.get_co(mesh), E.get_normals(mesh)
        crack = np.zeros(len(co))
        for path, half, depth in self.grooves:
            if self.deep:  # the top has sunk away from the path: follow it from above
                d = np.where(n[:, 2] > 0.3, path_distance(co * (1, 1, 0), np.asarray(path) * (1, 1, 0)), 9.0)
            else:
                d = path_distance(co, path)
            d = d * (1 + 0.5 * soft(co, 6.0, self.seed, 2))
            dip = 1 - step(half * 0.25, half * 1.3, d)
            crack = np.maximum(crack, dip)
            co = co - n * (dip * depth)[:, None]
        lift = np.zeros(len(co))
        if self.hurt.any():
            lift += self.hurt * (0.09 * np.abs(soft(co, 3.2, 3, 4)) + 0.05 * soft(co, 8.0, 5, 3))
        if self.relief:
            lift += self.relief(co, n)
        E.set_co(mesh, co + n * lift[:, None])
        co, n = E.get_co(mesh), E.get_normals(mesh)
        contact = E.contact_mask(obj, self.edges, 0.10) if len(self.edges) else np.zeros(len(co))
        height = E.ridge_height(obj, 0.06)
        ridge = step(0.004, 0.024, height) * (0.35 + 0.65 * contact)
        cavity = step(0.004, 0.026, -height)
        zero = np.zeros(len(co))
        made = dict(one=zero, two=zero, three=zero, four=zero, damp=zero, rust=zero, soot=zero, broken=self.hurt)
        if self.paint:
            made.update({key: np.broadcast_to(np.asarray(v, float), len(co)) for key, v in self.paint(co, n).items()})
        moss = np.broadcast_to(np.clip(self.moss(co, n), 0, 1), len(co)) if self.moss else zero
        E.set_color(mesh, "Wear", np.stack([ridge, cavity, made["damp"], moss], axis=1))
        E.set_color(mesh, "Paint", np.stack([made["one"], made["two"], made["three"], made["four"]], axis=1))
        E.set_color(mesh, "Hurt", np.stack([made["broken"], crack, made["rust"], made["soot"]], axis=1))
        if self.deck:
            E.set_color(mesh, "Deck", np.clip(np.stack(self.deck(co, n), axis=1), 0, 1))

    def real_mesh(self, high):
        return fewer(high, self.real)

    # -- the whole run

    def make(self):
        with E.Timer(f"part {self.name}"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            coat = self.coat(self.name + "_Coat", self.seed)
            high = self.form(coat)
            low = None if self.real else self.game_mesh(high)
            self.sink(high, True)
            self.sculpt(high)
            if self.real:
                low = self.real_mesh(high)
            self.bend(high)
            self.bend(low)
            highs, lows = [high], [low]
            for i, (base, coat_) in enumerate(self.extras):
                lows.append(to_object(f"Low{i}", lambda bm, base=base: base(bm, None)))
                fine = to_object(f"High{i}", lambda bm, base=base: base(bm, 0.05))
                fine.data.materials.append(coat_(f"Extra{i}", self.seed + i))
                zero = np.zeros((len(fine.data.vertices), 4))
                for attribute in ("Wear", "Paint", "Hurt"):
                    E.set_color(fine.data, attribute, zero)
                self.bend(lows[-1])
                self.bend(fine)
                highs.append(fine)
            high, low = joined(highs), joined(lows)
            for obj in (high, low):
                activate(obj)
                if self.flat or (obj is high and self.faceted):
                    bpy.ops.object.shade_flat()
                elif self.crisp:
                    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
                else:
                    bpy.ops.object.shade_smooth()
            clean(low, self.flat)
            charts, (w, h) = unwrap(low, self.texels, self.hidden or {})
            images = bake(high, low, w, h)
            save(self.name, low, charts, images)
            print(f"[part] {self.name}: sculpt {triangles(high):,} triangles, game mesh {triangles(low):,}, {len(charts)} charts, {w} x {h} px at {self.texels} px a stud", flush=True)


def fewer(form, count):
    """The sculpt itself with only the triangles its shape needs."""
    low = form.copy()
    low.data = form.data.copy()
    bpy.context.scene.collection.objects.link(low)
    d = low.modifiers.new("Few", "DECIMATE")
    d.ratio, d.use_collapse_triangulate = min(1.0, count / triangles(form)), True
    apply_modifiers(low)
    return low


def joined(objects):
    activate(objects[0])
    for obj in objects:
        obj.select_set(True)
    if len(objects) > 1:
        bpy.ops.object.join()
    return objects[0]


def clean(low, flat=False):
    bm = bmesh.new()
    bm.from_mesh(low.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.002)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context="FACES")
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) > 2])  # where two shells touch
    left = set(bm.faces)
    while left:  # crumbs a cut left hanging
        shell, edge = set(), [left.pop()]
        while edge:
            face = edge.pop()
            shell.add(face)
            for near in (f for v in face.verts for f in v.link_faces if f in left):
                left.discard(near)
                edge.append(near)
        if len(shell) <= 4:
            bmesh.ops.delete(bm, geom=list(shell), context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(low.data)
    bm.free()
    if flat:
        return
    w = low.modifiers.new("WN", "WEIGHTED_NORMAL")
    w.mode = "FACE_AREA"
    apply_modifiers(low)


def unwrap(low, texels, hidden={}):
    """One chart for each side a shape turns to, small scraps given to a neighbour, each at its true
    scale. -> [(loops, x, y, w, h)] in pixels and the tile's size; the UVs are left in pixels."""
    mesh = low.data
    count = len(mesh.polygons)
    normals = np.array([p.normal for p in mesh.polygons])
    area = np.array([p.area for p in mesh.polygons])
    lean = normals * (1, 1, 0.9)
    axis = np.argmax(np.abs(lean), axis=1)
    label = axis * 2 + (normals[np.arange(count), axis] > 0)
    sides = np.array([[(-1 if s == 0 else 1) * (a == i) for i in range(3)] for a in range(3) for s in (0, 1)], float)
    owners = {}
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            owners.setdefault(key, []).append(poly.index)
    pairs = np.array([f for f in owners.values() if len(f) == 2])

    def groups():
        parent = np.arange(count)

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for a, b in pairs:
            if label[a] == label[b]:
                parent[root(a)] = root(b)
        return np.array([root(i) for i in range(count)])

    for _ in range(5):
        chart = groups()
        size = np.bincount(chart, area, count)
        for index in np.unique(chart[size[chart] < 0.10]):
            faces = np.nonzero(chart == index)[0]
            near = pairs[np.isin(pairs, faces).sum(axis=1) == 1]
            around = [f for f in near.ravel() if chart[f] != index]
            for f in sorted(around, key=lambda f: -size[chart[f]]):
                if size[chart[f]] > size[index] and (normals[faces] @ sides[label[f]]).min() > 0.25:
                    label[faces] = label[f]
                    break
    chart = groups()
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    layer = mesh.uv_layers.new(name=E.UV_BAKE).data
    uv = np.zeros((len(mesh.loops), 2))
    vert = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", vert)
    co = E.get_co(mesh)
    boxes = []

    def lay(polys):
        """Every chart is all but flat, so it is looked at straight on. One that rambles (a cable, a
        bent bar) is cut in two until it fills its box."""
        side = label[polys[0]]
        loops = np.concatenate([np.arange(3) + mesh.polygons[int(p)].loop_start for p in polys])
        local = co[vert[loops]][:, [a for a in range(3) if a != side // 2]]
        span = np.ptp(local, axis=0)
        if span.prod() > 0.8 and span.prod() > 3.0 * area[polys].sum() and len(polys) > 1:
            middle = local.reshape(-1, 3, 2).mean(axis=1)[:, np.argmax(span)]
            first = middle <= (middle.min() + middle.max()) / 2
            if first.any() and not first.all():
                lay(polys[first])
                lay(polys[~first])
                return
        if (side // 2 == 1) == (side % 2 == 1):  # from behind: turn it over, never mirror
            local = local * (-1, 1)
        a, b = (local.reshape(-1, 3, 2)[:, i] - local.reshape(-1, 3, 2)[:, 0] for i in (1, 2))
        seen = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2
        local = local * texels * hidden.get(int(side), 1) * min(1.25, math.sqrt(area[polys].sum() / max(seen, 1e-9)))
        if np.ptp(local[:, 1]) > np.ptp(local[:, 0]):
            local = np.stack([-local[:, 1], local[:, 0]], axis=1)
        local -= local.min(axis=0)
        wide, tall = np.ceil(local.max(axis=0)).astype(int) + 1
        boxes.append([loops, local, int(wide), int(tall)])

    for index in np.unique(chart):
        lay(np.nonzero(chart == index)[0])
    width = max(max(b[2] for b in boxes) + 2 * GAP, int(math.sqrt(sum((b[2] + 2 * GAP) * (b[3] + 2 * GAP) for b in boxes)) * 1.1))
    spots, height = shelves([(b[2] + 2 * GAP, b[3] + 2 * GAP) for b in boxes], width)
    out = []
    for (loops, local, wide, tall), (x, y) in zip(boxes, spots):
        uv[loops] = local + (x + GAP, y + GAP)
        out.append((loops, x, y, wide + 2 * GAP, tall + 2 * GAP))
    layer.foreach_set("uv", (uv / (width, height)).astype(np.float32).ravel())
    return out, (width, height)


def shelves(sizes, width, key=lambda w, h: (-h, -w)):
    """A skyline packer: each box goes to the lowest place it fits. -> [(x, y)], height"""
    sky = [(0, 0, width)]  # x, y, w
    spots = [None] * len(sizes)
    for i in sorted(range(len(sizes)), key=lambda i: key(*sizes[i])):
        w, h = sizes[i]
        best = None
        for s, (x, _, _) in enumerate(sky):
            if x + w > width:
                continue
            y, left, t = 0, w, s
            while left > 0:
                y, left, t = max(y, sky[t][1]), left - sky[t][2], t + 1
            if best is None or (y, x) < best[:2]:
                best = (y, x)
        y, x = best
        spots[i] = (x, y)
        new = []
        for a, b, c in sky:
            if a < x:
                new.append((a, b, min(c, x - a)))
            if a + c > x + w:
                start = max(a, x + w)
                new.append((start, b, a + c - start))
        new.append((x, y + h, w))
        sky = sorted(new)
    return spots, max(y + h for (_, h), (_, y) in zip(sizes, spots))


def bake(high, low, w, h):
    """Colour, normal and roughness as arrays, top row first."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = scene.cycles.use_denoising = False
    material = bpy.data.materials.new("Target")
    material.use_nodes = True
    target = node(material.node_tree, "ShaderNodeTexImage")
    material.node_tree.nodes.active = target
    low.data.materials.clear()
    low.data.materials.append(material)
    low.data.polygons.foreach_set("material_index", np.zeros(len(low.data.polygons), np.int32))
    extrusion, reach = E.measure_cage(high, low, 12000)
    extrusion, reach = max(extrusion, 0.02), max(reach, 0.09)
    out = {}
    for name, kind, samples, extra in (("Color", "DIFFUSE", 9, {"pass_filter": {"COLOR"}}), ("Normal", "NORMAL", 9, {"normal_space": "TANGENT"}), ("Roughness", "ROUGHNESS", 4, {})):
        image = bpy.data.images.new(name, w, h, alpha=False)
        image.colorspace_settings.name = "sRGB" if name == "Color" else "Non-Color"
        target.image = image
        scene.cycles.samples = samples
        activate(low)
        high.select_set(True)
        bpy.ops.object.bake(type=kind, use_clear=True, use_selected_to_active=True, use_cage=True, cage_extrusion=extrusion,
                            max_ray_distance=reach, margin=MARGIN, margin_type="EXTEND", **extra)
        if name == "Normal":
            E.limit_tilt(image, 78)
        out[name] = np.round(np.clip(E.image_array(image)[..., :3], 0, 1) * 255).astype(np.uint8)
    return out


def save(name, low, charts, images):
    mesh = low.data
    get = lambda data, kind, n, t: (lambda a: (data.foreach_get(kind, a), a)[1])(np.empty(n, t))  # noqa: E731
    order = np.concatenate([c[0] for c in charts])
    os.makedirs(CACHE, exist_ok=True)
    np.savez_compressed(
        os.path.join(CACHE, name + ".npz"),
        co=E.get_co(mesh),
        vert=get(mesh.loops, "vertex_index", len(mesh.loops), np.int32).reshape(-1, 3),
        normal=get(mesh.corner_normals, "vector", len(mesh.loops) * 3, np.float32).reshape(-1, 3),
        uv=get(mesh.uv_layers[0].data, "uv", len(mesh.loops) * 2, np.float32).reshape(-1, 2) * np.array(images["Color"].shape[1::-1]),
        loops=order,
        cuts=np.cumsum([len(c[0]) for c in charts]),
        boxes=np.array([c[1:] for c in charts]),
        **images,
    )


SETTLED = {}  # part: how much of its colour the dirt on its small ledges leaves, or 0 to shade its upper bevels like the wall


def facing(data):
    """Each triangle's own normal, and its height on its longest side."""
    p = data["co"][data["vert"]]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    area = np.linalg.norm(n, axis=1)
    edge = np.linalg.norm(p - np.roll(p, 1, axis=1), axis=2).max(axis=1)
    return n / (area[:, None] + 1e-12), area / (edge + 1e-9)


def texels(data, which):
    """A mask of the pixels those triangles cover."""
    tall, wide = data["Normal"].shape[:2]
    mask = np.zeros((tall, wide), bool)
    for t in data["uv"].reshape(-1, 3, 2)[which]:
        (x0, y0), (x1, y1) = np.maximum(np.floor(t.min(axis=0)).astype(int) - 1, 0), np.ceil(t.max(axis=0)).astype(int) + 1
        x, y = np.meshgrid(np.arange(x0, min(x1, wide)) + 0.5, np.arange(y0, min(y1, tall)) + 0.5)
        inside = np.ones(x.shape, bool)
        turn = np.sign((t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0]))
        for q, r in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):  # half a pixel over each side, so no edge is missed
            along = r - q
            inside &= turn * (along[0] * (y - q[1]) - along[1] * (x - q[0])) >= -0.6 * np.linalg.norm(along)
        mask[(tall - 1 - np.floor(y).astype(int))[inside], np.floor(x).astype(int)[inside]] = True
    return mask


def shade_as(data, which, normal):
    """These triangles take this normal, and a flat normal map to go with it."""
    corners = data["normal"].reshape(-1, 3, 3).copy()
    corners[which] = normal[which][:, None]
    data["normal"] = corners.reshape(-1, 3)
    data["Normal"] = np.where(texels(data, which)[..., None], (128, 128, 255), data["Normal"]).astype(np.uint8)


def square_up(data, least=0.25):
    """Smoothing across a sharp corner leaves some narrow bevels with a normal that points away from their own face, and
    the game's sun then lights a side that is turned from it: a bright line along every joint and rail."""
    n, _ = facing(data)
    shade_as(data, np.einsum("ij,ikj->ik", n, data["normal"].reshape(-1, 3, 3)).min(axis=1) < least, n)


def settle(data, left):
    """The game's sun shadows are too coarse to reach a ledge this small, so near a sunlit corner a clean one shows as a
    bright line. On a door dirt lies there and keeps it dark. On brick, dark ledges would read as clapboard: there the
    upper bevels keep their shape and colour but take the light as the wall does."""
    n, high = facing(data)
    thin = high < 0.07
    if left:
        ledge = thin & ((n[:, 2] > 0.3) | (np.abs(n[:, 0]) > 0.98))
        data["Color"] = np.where(texels(data, ledge)[..., None], data["Color"] * left, data["Color"]).astype(np.uint8)
    else:
        ledge = thin & (n[:, 2] > 0.3) & (n[:, 2] < 0.9)
        shade_as(data, ledge, n * (1, 1, 0) / (np.linalg.norm(n[:, :2], axis=1)[:, None] + 1e-9))


def flood(maps):
    """Fill what no chart covers with the colours beside it. A bake leaves roughness 0 there, a mirror, and at a
    distance the smaller mip levels mix that into every thin edge as a bright line."""
    rough, color = maps["Roughness"], maps["Color"]
    hole = (rough[..., 0] == 0) | ((rough[..., 0] == 220) & (color == 110).all(axis=2))
    for name, sheet in maps.items():
        levels = [(sheet.astype(np.float32) * ~hole[..., None], (~hole).astype(np.float32))]
        while levels[-1][1].shape[0] > 1:
            half = [x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1).sum(axis=(1, 3)) for x in levels[-1]]
            known = half[1][..., 0]
            scale = 1 / np.maximum(known, 1)
            levels.append((half[0] * scale[..., None], np.minimum(known, 1)))
        under = levels[-1][0]
        for total, known in reversed(levels[:-1]):
            under = under.repeat(2, axis=0).repeat(2, axis=1)
            under = np.where(known[..., None] > 0, total, under)
        maps[name] = np.where(hole[..., None], np.round(np.clip(under, 0, 255)).astype(np.uint8), sheet)
    return hole.mean()


# --- The atlas and the pieces --------------------------------------------------------------------------


class Atlas:
    """Every part's charts packed into one square map."""

    def __init__(self, name, parts, size=4096):
        self.name, self.size, self.parts = name, size, {}
        sizes, home = [], []
        for part in parts:
            data = dict(np.load(os.path.join(CACHE, part + ".npz")))
            square_up(data)
            if part in SETTLED:
                settle(data, SETTLED[part])
            self.parts[part] = data
            for i, (_, _, w, h) in enumerate(data["boxes"]):
                sizes.append((int(w), int(h)))
                home.append((part, i))
        spots, height = shelves(sizes, size)
        for key in (lambda w, h: (-max(w, h), -h), lambda w, h: -w * h, lambda w, h: -w - h, lambda w, h: (-w, -h)):
            if height <= size:
                break
            again = shelves(sizes, size, key)
            spots, height = again if again[1] < height else (spots, height)
        if height > size:
            raise RuntimeError(f"{name}: the charts need {height} rows, the map has {size}")
        self.maps = {k: np.zeros((size, size, 3), np.uint8) for k in ("Color", "Normal", "Roughness")}
        self.maps["Color"][:] = 110
        self.maps["Normal"][:] = (128, 128, 255)
        self.maps["Roughness"][:] = 220
        for part, data in self.parts.items():
            data["at"] = data["uv"].astype(float).copy()
        for (part, i), (x, y) in zip(home, spots):
            data = self.parts[part]
            bx, by, w, h = (int(v) for v in data["boxes"][i])
            tall = data["Color"].shape[0]
            for kind, sheet in self.maps.items():  # both are stored top row first, UVs count from the foot
                sheet[size - y - h : size - y, x : x + w] = data[kind][tall - by - h : tall - by, bx : bx + w]
            loops = data["loops"][data["cuts"][i - 1] if i else 0 : data["cuts"][i]]
            data["at"][loops] += (x - bx, y - by)
        self.fill = sum(w * h for w, h in sizes) / size**2
        flood(self.maps)

    def save(self, folder, limit=0.34):
        color = np.clip(S.cap_saturation(self.maps["Color"] / 255, limit), 31 / 255, 234 / 255)
        S.save(color, os.path.join(folder, f"{self.name}_Color.png"))
        S.save(self.maps["Normal"] / 255, os.path.join(folder, f"{self.name}_Normal.png"))
        S.save(self.maps["Roughness"] / 255, os.path.join(folder, f"{self.name}_Roughness.png"))
        print(f"[atlas] {self.name}: {len(self.parts)} parts fill {self.fill * 100:.0f}% of {self.size} px, "
              f"albedo {color.min() * 255:.0f}-{color.max() * 255:.0f}, saturation max {S.saturation(color).max():.2f}")


class Piece:
    """What the game places: parts set at their own turn, tilt and offset."""

    def __init__(self, name, atlas):
        self.name, self.atlas = name, atlas
        self.co, self.tri, self.normal, self.uv, self.rows, self.count = [], [], [], [], [], 0

    def add(self, part, at=(0, 0, 0), turn=(0, 0, 0), bend=None, drop=None):
        """`turn` in degrees about x, y, z; `bend(co)` after placing; `drop(centres)` True = leave out."""
        data = self.atlas.parts[part]
        m = Matrix.Translation(at) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4()
        r = np.array(m.to_3x3())
        co = data["co"] @ r.T + np.array(m.translation)
        if bend:
            co = bend(co)
        tri, normal, uv = data["vert"], (data["normal"] @ r.T).reshape(-1, 3, 3), (data["at"] / self.atlas.size).reshape(-1, 3, 2)
        if drop is not None:
            keep = ~drop(co[tri].mean(axis=1))
            tri, normal, uv = tri[keep], normal[keep], uv[keep]
        self.co.append(co)
        self.tri.append(tri + self.count)
        self.normal.append(normal)
        self.uv.append(uv)
        self.count += len(co)
        self.rows.append((part, *(round(float(v), 3) for v in at), *(round(float(v), 2) for v in turn)))
        return self

    def finish(self, material):
        tri = np.concatenate(self.tri)
        used, at = np.unique(tri, return_inverse=True)
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(np.concatenate(self.co)[used].tolist(), [], at.reshape(-1, 3).tolist())
        mesh.uv_layers.new(name=E.UV_BAKE).data.foreach_set("uv", np.concatenate(self.uv).astype(np.float32).ravel())
        mesh.shade_smooth()
        mesh.normals_split_custom_set(np.concatenate(self.normal).reshape(-1, 3).tolist())
        mesh.materials.append(material)
        obj = bpy.data.objects.new(self.name, mesh)
        assert obj.name == self.name, obj.name
        bpy.context.scene.collection.objects.link(obj)
        size = np.ptp(E.get_co(mesh), axis=0)
        if len(tri) >= 19000:
            raise RuntimeError(f"{self.name}: {len(tri)} triangles, the limit is 19,000")
        print(f"[piece] {self.name}: {len(tri):,} triangles, {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f}, {len(self.rows)} parts")
        return obj
