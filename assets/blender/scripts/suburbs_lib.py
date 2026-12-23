"""What the Suburbs kits (O1) share: planks and logs to the length wanted, walls bent round a tower, a group's bake,
packing and export, and a quick look at a finished group.

    blender -b --factory-startup --python assets/blender/scripts/build_suburbs_<kit>.py -- parts [name ...]
    ... -- pieces [group ...]      packs the maps, writes assets/export/Suburbs_Kit/<group>.fbx and the .blend
    ... -- look <group> [piece ...]  renders the finished pieces in a row to build/o1/look_<group>.png
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
import build_halt as H
import numpy as np
import part_lib as L
import sheet_lib as S
from brick_lib import COURSE, Brickwork, Face
from part_lib import Part, box, extrude, loft, soft

OUT = os.path.join(S.ROOT, "assets", "export", "Suburbs_Kit")
GROUPS, BUILD, LIMIT = {}, {}, {}
SIZE = 4096


def group(name, parts, build, limit=0.34):
    GROUPS[name], BUILD[name], LIMIT[name] = parts, build, limit


# --- Timber -------------------------------------------------------------------------------------------


def boards(long, wides, thick, seed, gap=0.03, ragged=0.10, lost=(), hole=None, sway=0.03):
    """Boards side by side: they run along x, lie next to each other in z and show their face to -y."""
    rng = np.random.default_rng(seed)
    rows, z = [], 0.0
    for i, w in enumerate(wides):
        lo, hi = rng.uniform(0, ragged), long - rng.uniform(0, ragged * 0.4)
        y = rng.uniform(-sway, sway)
        if i in lost:
            keep = lost[i] if isinstance(lost, dict) else 0
            hi = lo + keep
        runs = [(lo, hi)]
        if hole and z + w > hole[2] and z < hole[3]:
            runs = [(lo, hole[0]), (hole[1], hi)]
        rows += [((a, y, z + gap / 2), (b, y + thick * rng.uniform(0.85, 1.1), z + w - gap / 2)) for a, b in runs if b - a > 0.1]
        z += w

    def base(bm, cell):
        for lo, hi in rows:
            box(bm, lo, hi, 0.0, cell)

    return base


class Standing(L.Coat):
    """A coat whose x runs up the part, for boards that stand."""

    def __init__(self, name, seed):
        super().__init__(name, seed)
        split, join = self.tree.nodes.new("ShaderNodeSeparateXYZ"), self.tree.nodes.new("ShaderNodeCombineXYZ")
        self.link(self.coords, split.inputs[0])
        for a, b in ((2, 0), (1, 1), (0, 2)):
            self.link(split.outputs[a], join.inputs[b])
        self.coords = join.outputs[0]


def upright(**k):
    """part_lib's timber with its grain along z."""

    def coat(name, seed):
        laid, L.Coat = L.Coat, Standing
        try:
            return L.timber(name, seed, **k)
        finally:
            L.Coat = laid

    return coat


def widths(total, mean, seed):
    rng = np.random.default_rng(seed)
    n = max(1, round(total / mean))
    w = rng.uniform(0.8, 1.2, n)
    return (w * total / w.sum()).tolist()


def stretched(k, name, a, b, roll=0.0, sink=(0, 0, 0)):
    """Add a part modelled along x from point a to point b, drawn out or cut short to fit."""
    data = k.atlas.parts[name]
    lo, hi = data["co"][:, 0].min(), data["co"][:, 0].max()
    a, b = np.asarray(a, float), np.asarray(b, float)
    way = b - a
    long = np.linalg.norm(way)
    way = way / long
    yaw, pitch = math.degrees(math.atan2(way[1], way[0])), -math.degrees(math.asin(way[2]))
    mid, scale = (a + b) / 2, long / (hi - lo)
    fit = lambda co: co + ((co - mid) @ way)[:, None] * way * (scale - 1)  # noqa: E731
    r = np.array(L.Matrix.Identity(3))
    r = np.array(L.Euler([math.radians(v) for v in (roll, pitch, yaw)]).to_matrix())
    at = mid - r @ np.array([(lo + hi) / 2, 0, 0]) + np.asarray(sink, float)
    if any(sink):
        mid = mid + np.asarray(sink, float)
    return k.add(name, at, (roll, pitch, yaw), bend=fit)


def sash(cols, rows, w, h, bar_=0.09, frame=0.16, deep=0.14):
    def base(bm, cell):
        box(bm, (-w / 2, 0, 0), (w / 2, deep, frame), 0.0, cell)
        box(bm, (-w / 2, 0, h - frame), (w / 2, deep, h), 0.0, cell)
        for x in (-w / 2, w / 2 - frame):
            box(bm, (x, 0, frame), (x + frame, deep, h - frame), 0.0, cell, "z")
        for i in range(1, cols):
            x = -w / 2 + w * i / cols
            box(bm, (x - bar_ / 2, 0.03, frame), (x + bar_ / 2, deep - 0.03, h - frame), 0.0, cell, "z")
        for i in range(1, rows):
            z = h * i / rows
            box(bm, (-w / 2 + frame, 0.02, z - bar_ / 2), (w / 2 - frame, deep - 0.04, z + bar_ / 2), 0.0, cell)

    return base


def shards(w, h, seed, cols, rows, keep=0.7):
    """What is left of the glass: jagged pieces still held by the putty."""
    luck = lambda seed, *at: np.random.default_rng((seed, *at)).random()  # noqa: E731
    pw, ph = w / cols, h / rows

    def base(bm, cell):
        for i in range(cols):
            for j in range(rows):
                if luck(seed, i, j) < keep:
                    whole = luck(seed + 1, i, j) < 0.55
                    x, z = -w / 2 + i * pw, j * ph
                    top = z + ph * (1 if whole else 0.45)
                    extrude(bm, [(x, z), (x + pw, z), (x + pw, top), (x + pw * 0.45, top - (0 if whole else 0.25 * ph)), (x, top - (0 if whole else 0.1 * ph))], 0.06, 0.075, "y", cell)

    return base


# --- Sculpts whose game mesh is the sculpt ------------------------------------------------------------------


def carve(name, coat, base, real, voxel=0.03, **k):
    """Solids fused into one skin, their edges worn, then cut down to `real` triangles with every nick still in them."""
    return H.part(name, coat, lambda bm: base(bm, None), voxel=voxel, real=real, **k)


def fret(outline, holes, y0, y1):
    """A board sawn to an outline and pierced: the holes go right through."""

    def base(bm, cell):
        obj = solid("Board", lambda b: extrude(b, outline, y0, y1, "y"))
        if holes:
            cut(obj, lambda b: [extrude(b, h, y0 - 0.2, y1 + 0.2, "y") for h in holes])
        bm.from_mesh(obj.data)
        bpy.data.objects.remove(obj)

    return base


def ring(x, z, r, n=10, squash=1.0, turn=0.0):
    return [(x + r * math.cos(t + turn), z + r * squash * math.sin(t + turn)) for t in np.linspace(0, math.tau, n, endpoint=False)]


def drop(x, z, r):
    return [(x, z + 1.5 * r), (x + 0.75 * r, z), (x + 0.5 * r, z - 0.7 * r), (x, z - r), (x - 0.5 * r, z - 0.7 * r), (x - 0.75 * r, z)]


def lathe_y(bm, profile, x, y, z, sides=24):
    """A lathe whose axis comes out of the wall."""
    loft(bm, [[(x + max(q, 0.004) * math.cos(a), y - d, z + max(q, 0.004) * math.sin(a)) for a in np.linspace(0, math.tau, sides, endpoint=False)] for q, d in profile])


def cloth_faces(bm, front, back):
    """Two skins and the rim between them."""
    for flip, g in ((0, front), (1, back)):
        for a, b in zip(g, g[1:]):
            for i in range(len(a) - 1):
                f = (a[i], a[i + 1], b[i + 1], b[i])
                bm.faces.new(f if not flip else f[::-1])
    rim = lambda r: [*r[0], *[s[-1] for s in r[1:]], *r[-1][-2::-1], *[s[0] for s in r[-2:0:-1]]]  # noqa: E731
    t, u = rim(front), rim(back)
    for i in range(len(t)):
        j = (i + 1) % len(t)
        bm.faces.new((t[j], t[i], u[i], u[j]))


def quiet(k, color, rough):
    """The end of every quiet coat: dark where cracks are, a lighter worn edge, wet low down, moss where asked."""
    ridge, cavity, damp, moss, _ = k.attribute("Wear")
    _, split, rust, soot, _ = k.attribute("Hurt")
    color = k.mix(k.mul(ridge, 0.22), color, L.hexes("#A39B8C")[0])
    color = k.mix(k.mul(cavity, 0.45), color, L.hexes("#241F1A")[0])
    color = k.mix(k.mul(split, 0.85), color, L.hexes("#1F1B17")[0])
    color = k.mix(k.mul(rust, 0.6), color, L.hexes("#5B3F2E")[0])
    color = k.mix(k.mul(damp, 0.45), color, L.hexes("#322C24")[0])
    color = k.mix(k.mul(soot, 0.65), color, L.hexes("#38332C")[0])
    grown = k.ramp(k.add(moss, k.mul(k.math("SUBTRACT", k.noise(5, 5), 0.5), 0.6)), 0.42, 0.62)
    color = k.mix(k.mul(grown, 0.85), color, k.mix(k.ramp(k.noise(12, 3), 0.35, 0.65), *L.hexes("#454C2F", "#666C44")))
    k.raise_by(k.mul(grown, k.noise(20, 4)), 0.03)
    return k.finish(color, rough)


def wood(tint="#655849", pale="#8E8475", dark="#30281F", paint=None, up=False):
    """Timber told in big values: `two` silvers it, cracks are the sculpt's own, and the grain is kept faint. `paint` holds
    where channel `one` is high and lets go in patches the size of a hand, not in streaks."""

    def coat(name, seed):
        k = (Standing if up else L.Coat)(name, seed)
        hold, silver, _, _, _ = k.attribute("Paint")
        ends, _, _, _, _ = k.attribute("Hurt")
        mid, high, low = L.hexes(tint, pale, dark)
        patch = k.noise(0.55, 4, (0.3, 1, 1))
        face = k.mix(k.mul(silver, k.ramp(patch, 0.25, 0.7, 0.35, 1.0)), mid, high)
        grain = k.noise(1.0, 6, (0.45, 8, 8))
        face = k.mix(1.0, face, k.ramp(grain, 0.3, 0.7, 0.84, 1.07), "MULTIPLY")
        k.raise_by(grain, 0.014)
        split = L.node(k.tree, "ShaderNodeSeparateXYZ")
        k.link(k.coords, split.inputs[0])
        y, z = k.add(split.outputs[1], 0.05), k.add(split.outputs[2], -0.07)
        far = k.math("SQRT", k.add(k.mul(y, y), k.mul(z, z)))
        rings = k.ramp(k.math("SINE", k.mul(k.add(far, k.mul(k.noise(3, 3), 0.05)), 80.0)), -0.7, 0.8)
        face = k.mix(ends, face, k.mix(k.mul(rings, 0.26), tuple(0.3 * a + 0.7 * b for a, b in zip(low, mid)), high))
        rough = k.ramp(grain, 0.3, 0.7, 0.84, 0.94)
        if paint:
            tone = k.ramp(k.noise(0.9, 4), 0.3, 0.7, 0.90, 1.06)
            laid = k.mix(1.0, L.hexes(paint)[0], tone, "MULTIPLY")
            chip = k.add(hold, k.mul(k.math("SUBTRACT", k.noise(2.6, 7, (0.7, 1, 1)), 0.5), 0.75))
            keep = k.ramp(chip, 0.50, 0.55)
            edge = k.mul(k.ramp(chip, 0.44, 0.50), k.math("SUBTRACT", 1.0, keep))
            face = k.mix(k.mul(edge, 0.5), face, low)
            face = k.mix(keep, face, laid)
            k.raise_by(keep, 0.014)
            rough = k.math("SUBTRACT", rough, k.mul(keep, 0.22))
        return quiet(k, face, rough)

    return coat


def lichen(tint, pale, dark, mortar=None, rough=0.92):
    """Stone, slate, brick, moss: a tone for each stone from channel `two`, crusts of lichen, mortar where `one` is."""

    def coat(name, seed):
        k = L.Coat(name, seed)
        one, two, _, _, _ = k.attribute("Paint")
        mid, high, low = L.hexes(tint, pale, dark)
        face = k.mix(k.ramp(two, 0.5, 1.0), k.mix(k.ramp(two, 0.0, 0.5), k.mix(0.5, low, mid), mid), high)
        face = k.mix(1.0, face, k.ramp(k.noise(3.5, 6), 0.3, 0.7, 0.86, 1.08), "MULTIPLY")
        crust = k.ramp(k.noise(2.1, 6), 0.60, 0.66)
        face = k.mix(k.mul(crust, 0.28), face, L.hexes("#A29F8E")[0])
        if mortar:
            face = k.mix(one, face, L.hexes(mortar)[0])
        k.raise_by(k.noise(16, 5), 0.010)
        return quiet(k, face, rough)

    return coat


def lime(tint="#B5B0A0", under="#7A5040", dark="#4A3226"):
    """Whitewash over clay and brick: `one` holds it, what lies under shows where it broke."""

    def coat(name, seed):
        k = L.Coat(name, seed)
        hold, two, _, _, _ = k.attribute("Paint")
        white, brick_, low = L.hexes(tint, under, dark)
        bare = k.mix(1.0, k.mix(two, brick_, L.hexes("#8B8070")[0]), k.ramp(k.noise(3, 6), 0.3, 0.7, 0.82, 1.1), "MULTIPLY")
        wash = k.mix(1.0, white, k.ramp(k.noise(0.8, 5), 0.3, 0.7, 0.90, 1.04), "MULTIPLY")
        keep = k.ramp(hold, 0.46, 0.54)
        k.raise_by(k.noise(7, 5), 0.010)
        return quiet(k, k.mix(keep, bare, wash), 0.93)

    return coat


# --- Solids cut from solids ------------------------------------------------------------


def solid(name, build):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    build(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def cut(obj, build, how="DIFFERENCE"):
    tool = solid("Tool", build)
    m = obj.modifiers.new("Cut", "BOOLEAN")
    m.object, m.operation, m.solver = tool, how, "EXACT"
    data = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear()
    obj.data = data
    bpy.data.objects.remove(tool)


# --- Walls that bend ------------------------------------------------------------------------------------


class Headers(Face):
    """A round wall is laid in headers: brick ends only. They run over the panel's two ends, so panels meet unseen."""

    def row(self, k):
        n = round(self.long / 0.4645)
        pitch, shift = self.long / n, 0.5 * (k % 2)
        out = [((i - shift) * pitch + 0.018, (i + 1 - shift) * pitch - 0.018) for i in range(n + (k % 2))]
        for u0, u1, k0, k1 in self.openings:
            if k0 <= k < k1:
                out = [q for s, e in out for q in ((s, min(e, u0)), (max(s, u1), e)) if q[1] - q[0] > 0.07]
        return out


class Round(Brickwork):
    """Brick panels with a plain game mesh, `cols` flat faces wide, wrapped round a tower by `warp`."""

    cols = 4

    def game_mesh(self, form):
        bm = L.bmesh.new()
        for face in self.faces:
            us = sorted({*np.linspace(0, face.long, self.cols + 1), *(v for o in face.openings for v in o[:2])})
            ks = sorted({face.first, face.last, *(v for o in face.openings for v in o[2:])})
            for u0, u1 in zip(us, us[1:]):
                for k0, k1 in zip(ks, ks[1:]):
                    if any(o[0] <= (u0 + u1) / 2 <= o[1] and o[2] <= (k0 + k1) / 2 < o[3] for o in face.openings):
                        continue
                    bm.faces.new([bm.verts.new(face.at(u, 0.0, k * COURSE)) for u, k in ((u0, k0), (u1, k0), (u1, k1), (u0, k1))])
                if self.faces.index(face):  # the step's underside
                    bm.faces.new([bm.verts.new(face.at(u, d, face.first * COURSE)) for u, d in ((u0, 0.34), (u1, 0.34), (u1, 0.0), (u0, 0.0))])
            for u0, u1, k0, k1 in face.openings:
                z0, z1, r = k0 * COURSE, k1 * COURSE, face.reveal
                bm.faces.new([bm.verts.new(face.at(u0, d, z)) for d, z in ((0, z0), (r, z0), (r, z1), (0, z1))])
                bm.faces.new([bm.verts.new(face.at(u1, d, z)) for d, z in ((r, z0), (0, z0), (0, z1), (r, z1))])
                bm.faces.new([bm.verts.new(face.at(u, d, z1)) for u, d in ((u0, 0), (u0, r), (u1, r), (u1, 0))])
        L.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        mesh = bpy.data.meshes.new(self.name + "_Low")
        bm.to_mesh(mesh)
        bm.free()
        low = bpy.data.objects.new(self.name + "_Low", mesh)
        bpy.context.scene.collection.objects.link(low)
        bpy.context.view_layer.update()
        return low


# --- Packing -------------------------------------------------------------------------------------------


def quarters(sizes, width, key=lambda w, h: (-h, -w)):
    """part_lib.shelves, but no chart crosses the middle of the map: the four quarters can then be shown in Studio as
    four maps of their own, at twice the sharpness one held in memory allows."""
    half = width // 2
    skies, spots, height = [[(0, 0, half)] for _ in range(4)], [None] * len(sizes), width
    for i in sorted(range(len(sizes)), key=lambda i: key(*sizes[i])):
        w, h = sizes[i]
        for quarter, sky in enumerate(skies):
            best = None
            for s, (x, _, _) in enumerate(sky):
                if x + w > half:
                    continue
                y, left, t = 0, w, s
                while left > 0:
                    y, left, t = max(y, sky[t][1]), left - sky[t][2], t + 1
                if y + h <= half and (best is None or (y, x) < best):
                    best = (y, x)
            if best:
                break
        if best is None:
            return L_SHELVES(sizes, width, key)[0], width * 2
        y, x = best
        spots[i] = (x + half * (quarter % 2), y + half * (quarter // 2))
        new = [(x, y + h, w)]
        for a, b, c in sky:
            if a < x:
                new.append((a, b, min(c, x - a)))
            if a + c > x + w:
                start = max(a, x + w)
                new.append((start, b, a + c - start))
        skies[quarter] = sorted(new)
    return spots, height


L_SHELVES = L.shelves


def pieces(names):
    L.shelves = quarters
    os.makedirs(OUT, exist_ok=True)
    for name in names or GROUPS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        atlas = L.Atlas(name, list(dict.fromkeys(GROUPS[name])), SIZE)
        atlas.save(OUT, LIMIT[name])
        material = H.P.worn(name, OUT)
        objects = [piece.finish(material) for piece in BUILD[name](atlas)]
        bpy.context.view_layer.update()
        for obj in bpy.context.scene.objects:
            obj.select_set(obj in objects)
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", path_mode="STRIP")
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S.ROOT, "assets", "blender", f"Zone_{name}.blend"), compress=True)


def look(name, only=(), turn=30, size=(1500, 900)):
    """Every piece in a row under an overcast sky with a low sun: to judge a shape, not the game's light."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(S.ROOT, "assets", "blender", f"Zone_{name}.blend"))
    x, tall, deep = 0.0, 0.0, 0.0
    for obj in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if obj.type != "MESH":
            continue
        if only and obj.name not in only:
            obj.hide_render = True
            continue
        co = L.E.get_co(obj.data)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        flat = co[:, 0] * c - co[:, 1] * s
        obj.rotation_euler.z = math.radians(turn)
        obj.location = (x - flat.min(), 0, -co[:, 2].min())
        x += np.ptp(flat) + 1.0
        tall, deep = max(tall, np.ptp(co[:, 2])), max(deep, np.ptp(co[:, 1]))
    bpy.ops.mesh.primitive_plane_add(size=4000)
    ground = bpy.data.materials.new("Ground")
    ground.use_nodes = True
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.085, 0.07, 1)
    bpy.context.object.data.materials.append(ground)
    far = max(x * 1.25, tall * 1.25 * size[0] / size[1]) * 1.35 + deep
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.sensor_width, cam.data.lens = 36, 48
    cam.location = (x / 2, -far, tall * 0.5 + far * 0.10)
    cam.data.clip_end = 5000
    aim = L.Vector((x / 2, 0, tall * 0.5)) - cam.location
    cam.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.0, 0.05
    sun.rotation_euler = (math.radians(52), 0, math.radians(-38))
    bpy.context.scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.68, 0.74, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene = bpy.context.scene
    scene.world, scene.camera, scene.render.engine = world, cam, "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 24, True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = os.path.join(S.ROOT, "build", "o1", f"look_{name}{'_' + only[0] if only else ''}.png")
    bpy.ops.render.render(write_still=True)


def scene(out, rows, eye, aim, lens=35, size=(1500, 900), sun=(52, -38), lamps=()):
    """Finished pieces where they belong: rows = [(group, piece, (x, y, z), turn)]."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    held = {}
    for name in dict.fromkeys(r[0] for r in rows):
        with bpy.data.libraries.load(os.path.join(S.ROOT, "assets", "blender", f"Zone_{name}.blend")) as (source, into):
            into.objects = list(source.objects)
        held.update({o.name: o for o in into.objects if o and o.type == "MESH"})
    for _, piece, at, turn in rows:
        obj = bpy.data.objects.new(piece, held[piece].data)
        obj.location, obj.rotation_euler.z = at, math.radians(turn)
        bpy.context.scene.collection.objects.link(obj)
    for x, y, z, power, wide in lamps:  # indoors: the sky at a window, or a lamp
        lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "POINT"))
        lamp.data.energy, lamp.data.shadow_soft_size, lamp.location = power, wide, (x, y, z)
        bpy.context.scene.collection.objects.link(lamp)
    light(eye, aim, lens, size, sun, out)


def light(eye, aim, lens, size, sun_, out):
    bpy.ops.mesh.primitive_plane_add(size=4000)
    ground = bpy.data.materials.new("Ground")
    ground.use_nodes = True
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.085, 0.07, 1)
    bpy.context.object.data.materials.append(ground)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.sensor_width, cam.data.lens, cam.data.clip_end = 36, lens, 5000
    cam.location = eye
    cam.rotation_euler = (L.Vector(aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.0, 0.05
    sun.rotation_euler = (math.radians(sun_[0]), 0, math.radians(sun_[1]))
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.68, 0.74, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    s = bpy.context.scene
    s.collection.objects.link(cam)
    s.collection.objects.link(sun)
    s.world, s.camera, s.render.engine = world, cam, "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = 24, True
    s.render.resolution_x, s.render.resolution_y = size
    s.view_settings.view_transform = "AgX"
    s.render.filepath = os.path.join(S.ROOT, "build", "o1", out + ".png")
    bpy.ops.render.render(write_still=True)


SCENES = {}


def main():
    step_, *names = sys.argv[sys.argv.index("--") + 1 :]
    if step_ == "parts":
        for name in names or dict.fromkeys(p for parts in GROUPS.values() for p in parts):
            if names or not os.path.exists(os.path.join(L.CACHE, name + ".npz")):
                H.PARTS[name].make()
    elif step_ == "list":
        print("LIST", *dict.fromkeys(p for parts in GROUPS.values() for p in parts))
    elif step_ == "scene":
        for name in names or SCENES:
            scene(name, *SCENES[name])
    elif step_ == "look":
        look(names[0], names[1:])
    else:
        pieces(names)
