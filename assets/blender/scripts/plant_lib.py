"""Plants for the zone kit: sculpted leaves laid out on an atlas sheet, and game meshes that wear it.

The atlas half (`Atlas`) lays dense leaf and twig meshes on a sheet and renders it with sheet_lib. The
mesh half (`Plant`) builds stems as tubes and leaves as short bent strips. Each strip is cut to its
cell's own alpha, row by row, so almost no clear texels are drawn. Units are studs, +Z up.
"""

import math
import os

import bpy
import numpy as np
import sheet_lib as S
from creature_lib import node
from mathutils import Matrix, Vector, noise

OUT = os.path.join(S.ROOT, "assets", "export", "Zone_Kit", "foliage")


# --- Dense leaves for the sheet ----------------------------------------------------------------


def fract(x, y, z, octaves=4):
    return noise.fractal(Vector((x, y, z)), 0.8, 2.0, octaves)


def dense_leaf(name, material, outline, color, rib, tip, seed, teeth=0, bite=0.0, veins=8, rows=90, half=20,
               rise=0.05, cup=0.25, rough=0.62, blight=0.35):
    """A leaf one stud long from its stalk at (0, 0) to its tip at (0, 1). `outline(t)` = half width.
    Side veins stand proud, the blade swells between them, and brown blight creeps in from the edge."""
    verts, faces, cols = [], [], []
    color, rib, tip = S.rgb(color), S.rgb(rib), S.rgb(tip)
    for r in range(rows + 1):
        t = r / rows
        saw = (t * teeth) % 1.0
        w = outline(t) * (1 - bite * (1 - saw)) + 0.002
        for c in range(-half, half + 1):
            u = c / half
            x = u * w
            y = t + (abs(u) ** 1.5) * bite * 0.25 * saw / max(teeth, 1)
            along = (t - abs(u) * w * 1.1) * veins
            near = abs(along - round(along)) * 2  # 0 on a side vein, 1 between two
            vein = max(math.exp(-((near * 5) ** 2)) * (1 - abs(u)) * 0.7, math.exp(-((u * w * 45) ** 2)))
            swell = near * (1 - u * u) * rise
            z = cup * x * x + swell * 0.6 - vein * 0.012 + 0.03 * fract(x * 4, y * 4, seed)
            verts.append((x, y, z))
            spot = fract(x * 9, y * 9, seed + 7, 5)
            age = np.clip((abs(u) ** 3 * 0.5 + t**4 * 0.4 + spot * 0.7 - (1 - blight)) * 2.2, 0, 1)
            shade = 1 + 0.22 * fract(x * 5, y * 5, seed + 3) + 0.10 * near
            base = color * shade * (1 - vein * 0.55) + rib * vein * 0.55
            cols.append((*np.clip(base * (1 - age) + tip * age * shade, 0, 1), rough + 0.2 * age))
    wide = 2 * half + 1
    for r in range(rows):
        for c in range(2 * half):
            a = r * wide + c
            faces.append((a, a + 1, a + wide + 1, a + wide))
    mesh = S.mesh_from(name, verts, faces, material)
    set_cols(mesh, cols)
    return mesh


def set_cols(mesh, cols):
    layer = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", np.asarray(cols, np.float32).ravel())


def dense_stalk(name, material, points, radii, color, seed, sides=8, ridges=0, rough=0.75):
    """A tube through `points` with ridges down it, for twigs and flower heads on the sheet."""
    verts, faces, cols = [], [], []
    points = [Vector(p) for p in points]
    base = S.rgb(color)
    for i, p in enumerate(points):
        way = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = way.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        up = side.cross(way)
        for s in range(sides):
            a = math.tau * s / sides
            r = radii[i] * (1 + (0.12 * math.cos(a * ridges) if ridges else 0))
            v = p + (side * math.cos(a) + up * math.sin(a)) * r
            verts.append(tuple(v))
            cols.append((*np.clip(base * (1 + 0.3 * fract(v.x * 9, v.y * 3, seed + s)), 0, 1), rough))
        if i:
            for s in range(sides):
                a, b = (i - 1) * sides + s, (i - 1) * sides + (s + 1) % sides
                faces.append((a, b, b + sides, a + sides))
    mesh = S.mesh_from(name, verts, faces, material)
    set_cols(mesh, cols)
    return mesh


# --- The atlas ----------------------------------------------------------------------------------


class Atlas:
    """A square sheet, `span` studs a side at `size` px, with named cells (x, y, w, h) in studs from
    the bottom left. Plants grow up their cell from the middle of its bottom edge."""

    def __init__(self, name, size=2048, span=8.0):
        self.name, self.size, self.span = name, size, span
        self.cells, self.panels, self.strips = {}, [], {}
        S.fresh()
        self.paint = S.attribute_paint("Leafy", None)

    def cell(self, name, x, y, w, h):
        assert 0 <= x and 0 <= y and x + w <= self.span + 1e-6 and y + h <= self.span + 1e-6, name
        for other, (ox, oy, ow, oh) in self.cells.items():
            assert x + w <= ox + 1e-6 or ox + ow <= x + 1e-6 or y + h <= oy + 1e-6 or oy + oh <= y + 1e-6, (name, other)
        self.cells[name] = (x, y, w, h)

    def lay(self, cell, mesh, at=(0, 0, 0), turn=0.0, scale=1.0, tilt=(0, 0)):
        """`at` is measured from the middle of the cell's bottom edge."""
        x, y, w, _ = self.cells[cell]
        return S.place(mesh, (x + w / 2 + at[0], y + at[1], at[2]), (tilt[0], tilt[1], turn), scale)

    def panel(self, cell, color, height, rough):
        """A bark or stem strip made as arrays: it fills its cell and wraps."""
        self.panels.append((cell, color, height, rough))

    def shape(self, cell):
        x, y, w, h = self.cells[cell]
        px = self.size / self.span
        return round(self.size - (y + h) * px), round(self.size - y * px), round(x * px), round((x + w) * px)

    def bake(self, folder=OUT, limit=0.34):
        color, rough, height, alpha = S.render_sheet(self.span, self.span, self.size)
        px = self.span / self.size
        solid = alpha > 0.5
        height = np.where(solid, height, 0)
        height = S.bleed(np.repeat(height[..., None] * 0.1 + 0.5, 3, axis=2), alpha)[..., 0] * 10 - 5
        dx, dy = S.slopes(height, px)
        srgb, rough = S.to_srgb(color), np.where(solid, rough, 0.7)
        for cell, tone, relief, gloss in self.panels:
            r0, r1, c0, c1 = self.shape(cell)
            sx, sy = S.slopes(relief, px)
            srgb[r0:r1, c0:c1], rough[r0:r1, c0:c1], alpha[r0:r1, c0:c1] = tone, gloss, 1
            dx[r0:r1, c0:c1], dy[r0:r1, c0:c1] = sx, sy
        srgb = np.clip(S.cap_saturation(S.bleed(srgb, alpha), limit), 31 / 255, 234 / 255)
        self.alpha = alpha
        flat = alpha <= 0.5
        dx[flat] = dy[flat] = 0
        base = os.path.join(folder, self.name)
        S.save(np.concatenate([srgb, alpha[..., None]], axis=2), f"{base}_Color.png")
        S.save(S.normal_map(dx, dy, 1.6), f"{base}_Normal.png")
        S.save(rough, f"{base}_Roughness.png")
        used = sum(w * h for _, _, w, h in self.cells.values()) / self.span**2
        print(f"[atlas] {self.name}: {len(self.cells)} cells over {used * 100:.0f}% of the sheet, "
              f"saturation max {S.saturation(srgb).max():.2f}, albedo {srgb.min() * 255:.0f}-{srgb.max() * 255:.0f}")

    def strip(self, cell, segments):
        """The cell's outline as rows [(t, u0, u1)]: t up the cell 0..1, u across it -1..1. Each row
        takes the widest alpha between its neighbours, so the strip never clips the leaf."""
        key = (cell, segments)
        if key not in self.strips:
            r0, r1, c0, c1 = self.shape(cell)
            a = self.alpha[r0:r1, c0:c1][::-1] > 0.3
            full = np.nonzero(a.any(axis=1))[0]
            low, high = full[0], full[-1]
            rows = []
            for i in range(segments + 1):
                t = low + (high - low) * i / segments
                reach = (high - low) / segments * 0.5
                band = a[max(0, int(t - reach)) : int(t + reach) + 2].any(axis=0)
                across = np.nonzero(band)[0]
                wide = c1 - c0
                rows.append((min(1, max(0, t / (r1 - r0))), max(0, across[0] - 2) / wide * 2 - 1, min(wide, across[-1] + 3) / wide * 2 - 1))
            self.strips[key] = rows
        return self.strips[key]

    def coverage(self, cell, segments):
        """How much of the strip's area is leaf: 1 = no clear texels drawn."""
        r0, r1, c0, c1 = self.shape(cell)
        rows = self.strip(cell, segments)
        area = sum((b[0] - a[0]) * ((a[2] - a[1]) + (b[2] - b[1])) / 4 for a, b in zip(rows, rows[1:]))
        return float((self.alpha[r0:r1, c0:c1] > 0.5).mean() / area)


# --- Game meshes ---------------------------------------------------------------------------------


class Plant:
    """One game mesh: triangles, UVs into the atlas, and normals bent outward so a clump shades as a
    soft mass, not as cards."""

    def __init__(self, name, atlas, heart=(0, 0, 1.5), soft=0.65):
        self.name, self.atlas = name, atlas
        self.heart, self.soft = Vector(heart), soft
        self.verts, self.faces, self.uvs, self.normals = [], [], [], []

    def _uv(self, cell, u, t):
        x, y, w, h = self.atlas.cells[cell]
        return (x + (u + 1) / 2 * w) / self.atlas.span, (y + t * h) / self.atlas.span

    def _add(self, v, uv, n):
        self.verts.append(tuple(v))
        self.uvs.append(uv)
        self.normals.append(tuple(n))
        return len(self.verts) - 1

    def leaf(self, cell, at, way, face, length, segments=3, droop=0.0, fold=0.25, width=1.0, soft=None, outward=False):
        """A strip from `at` along `way`, its upper side toward `face`. `length` is the whole cell's
        length in studs; `droop` bends it down (radians over its length), `fold` lifts its sides."""
        at, way, face = Vector(at), Vector(way).normalized(), Vector(face)
        if outward and face.dot(at + way * length / 2 - self.heart) < 0:
            face = -face  # the back of a card shades as its underside: keep the front to the light
        side = way.cross(face).normalized()
        _, _, w, h = self.atlas.cells[cell]
        half = length * w / h / 2 * width
        soft = self.soft if soft is None else soft
        rows = self.atlas.strip(cell, segments)
        here, last, previous = at.copy(), rows[0][0], None
        turn = Matrix.Rotation(-droop / segments, 3, side)
        for t, u0, u1 in rows:
            here = here + way * (t - last) * length
            last = t
            up = side.cross(way).normalized()
            mid = min(max(0.0, u0), u1) if u0 < 0 < u1 else (u0 + u1) / 2
            row = []
            for u in (u0, mid, u1):
                p = here + side * u * half + up * abs(u - mid) * half * fold
                out = p - self.heart
                out = out.normalized() if out.length > 1e-3 else Vector((0, 0, 1))
                n = (up * (1 - soft) + (out + Vector((0, 0, 0.5))).normalized() * soft).normalized()
                row.append(self._add(p, self._uv(cell, u, t), n))
            if previous:
                a, b = previous, row
                self.faces += [(a[0], a[1], b[1]), (a[0], b[1], b[0]), (a[1], a[2], b[2]), (a[1], b[2], b[1])]
            previous = row
            way = (turn @ way).normalized()
        return here

    def tube(self, cell, points, radii, sides=5, studs_per_cell=8.0, start=0.0, close=False):
        """A stem or trunk up a bark strip. A strip can't tile past its cell, so where the bark runs
        out the ring is doubled and starts again from the bottom."""
        points = [Vector(p) for p in points]
        v, previous = start % 1.0, None
        along = (points[-1] - points[0]).normalized()
        ref = Vector((1, 0, 0)) if abs(along.x) < 0.7 else Vector((0, 1, 0))
        for i, p in enumerate(points):
            way = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            side = (ref - way * ref.dot(way)).normalized()
            up = way.cross(side)
            if i:
                step = (p - points[i - 1]).length / studs_per_cell
                if v + step > 1.0:
                    v = 0.0
                    previous = self._ring(cell, points[i - 1], before[0], before[1], radii[i - 1], sides, v)
                v += min(step, 1.0)
            ring = self._ring(cell, p, side, up, radii[i], sides, v)
            if previous:
                for s in range(sides):
                    a, b = previous[s], previous[s + 1]
                    self.faces += [(a, b, ring[s + 1]), (a, ring[s + 1], ring[s])]
            previous, before = ring, (side, up)
        if close:
            rise = radii[-1] / studs_per_cell
            tip = self._add(points[-1], self._uv(cell, 0, v - rise if v > rise else v + rise), way)
            self.faces += [(previous[s], previous[s + 1], tip) for s in range(sides)]

    def _ring(self, cell, p, side, up, radius, sides, v):
        ring = []
        for s in range(sides + 1):
            a = math.tau * s / sides
            n = side * math.cos(a) + up * math.sin(a)
            r = radius(a, p.z) if callable(radius) else radius
            ring.append(self._add(p + n * r, self._uv(cell, (s / sides * 2 - 1) * 0.995, min(v, 0.999)), n))
        return ring

    def burr(self, cell, at, radius, turn):
        """A round seed head: two crossed cards cut to the burr's own outline."""
        at = Vector(at)
        for a in (turn, turn + math.pi / 2):
            face = Vector((math.cos(a), math.sin(a), 0.25))
            way = (Vector((0, 0, 1)) - face * face.z / face.length_squared).normalized()
            self.leaf(cell, at - way * radius, way, face, radius * 2, 2, 0, 0, 1.0, 0.9)

    def _tidy(self):
        """Drops triangles with no area (a turned shape's closed ends make them) and corners nothing uses."""
        co = np.asarray(self.verts, np.float64)
        faces = np.asarray(self.faces, np.int64)
        a, b, c = co[faces[:, 0]], co[faces[:, 1]], co[faces[:, 2]]
        faces = faces[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-7]
        used, faces = np.unique(faces, return_inverse=True)
        self.verts, self.uvs, self.normals = ([getattr(self, name)[i] for i in used] for name in ("verts", "uvs", "normals"))
        self.faces = faces.reshape(-1, 3).tolist()

    def finish(self, material):
        self._tidy()
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        uv = mesh.uv_layers.new(name="UVMap")
        loops = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", loops)
        uv.data.foreach_set("uv", np.asarray(self.uvs, np.float32)[loops].ravel())
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(self.normals)
        mesh.materials.append(material)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        co = np.asarray(self.verts)
        size = co.max(axis=0) - co.min(axis=0)
        assert len(self.faces) < 20000, f"{self.name} has {len(self.faces)} triangles"
        uvs = np.asarray(self.uvs)
        assert uvs.min() >= 0 and uvs.max() <= 1, f"{self.name} leaves the atlas"
        print(f"[plant] {self.name}: {len(self.faces)} triangles, {co[:, 2].max():.1f} studs tall, {size[0]:.1f} x {size[1]:.1f}")
        return obj


def worn(name, folder=OUT, prefix=None):
    """A Blender material wearing a baked atlas, for the previews (light comes through the leaves)."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    images = {}
    for kind in ("Color", "Normal", "Roughness"):
        tex = node(tree, "ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(folder, f"{prefix or name}_{kind}.png"))
        tex.image.colorspace_settings.name = "sRGB" if kind == "Color" else "Non-Color"
        images[kind] = tex
    images["Color"].image.alpha_mode = "CHANNEL_PACKED"
    bump = node(tree, "ShaderNodeNormalMap")
    cut = node(tree, "ShaderNodeMath")
    cut.operation = "GREATER_THAN"
    cut.inputs[1].default_value = 0.5  # Roblox cuts at a half while the part is opaque
    tree.links.new(images["Color"].outputs[0], bsdf.inputs["Base Color"])
    tree.links.new(images["Color"].outputs[1], cut.inputs[0])
    tree.links.new(cut.outputs[0], bsdf.inputs["Alpha"])
    tree.links.new(images["Roughness"].outputs[0], bsdf.inputs["Roughness"])
    tree.links.new(images["Normal"].outputs[0], bump.inputs["Color"])
    tree.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return material
