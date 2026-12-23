"""What every zone plant is made with: a stamped sheet, a plant whose leaves show both sides, and stem curves."""

import json
import math
import os

import plant_lib as P
import sheet_lib as S
from mathutils import Vector
from mathutils.bvhtree import BVHTree

UP, DOWN = Vector((0, 0, 1)), Vector((0, 0, -1))
OUT = os.path.join(S.ROOT, "assets", "export", "Zone_Kit", "plants")
WORK = os.path.join(S.ROOT, "build", "plants")


class Sheet(P.Atlas):
    """An atlas that is already stamped: only its cells and its alpha are needed."""

    def __init__(self, name):
        with open(os.path.join(WORK, f"{name}.json")) as file:
            data = json.load(file)
        self.name, self.size, self.span = name, data["size"], data["span"]
        self.cells, self.strips = {k: tuple(v) for k, v in data["cells"].items()}, {}
        self.alpha = S.load(os.path.join(OUT, f"{name}_Color.png"))[..., 3]


class Plant(P.Plant):
    """`backs`: each leaf gets a second face the other way round with the same outward normals. Roblox's
    DoubleSided turns the normal over on the back, which leaves half of a plant black in daylight."""

    def __init__(self, *args, backs=True, far=0):
        super().__init__(*args)
        self.backs, self.cards, self.stems = backs, [], []
        self.far, self.count = far, 0  # `far` keeps one leaf in that many, each larger, on plainer stems

    def tube(self, cell, points, radii, sides=5, *args, **more):
        if self.far:
            keep = sorted({*range(0, len(points), 2 if sides < 5 else 1), len(points) - 1})  # main stems keep their line
            points, radii, sides = [points[i] for i in keep], [radii[i] * 1.12 for i in keep], max(3, sides // 2)  # a little stout, or thin stems vanish
        first = len(self.faces)
        super().tube(cell, points, radii, sides, *args, **more)
        self.stems.append((first, len(self.faces)))

    def leaf(self, *args, **more):
        first = len(self.faces)
        end = super().leaf(*args, **more)
        self.cards.append((first, len(self.faces)))
        return end

    def part(self):
        """Lifts any leaf, or else the later stem, that lies in the same plane as another face, where the two would flicker."""
        parts = self.stems + self.cards  # a leaf moves before a stem does
        card = {f: i for i, (first, last) in enumerate(parts) for f in range(first, last)}
        for _ in range(8):
            points = [Vector(v) for v in self.verts]
            tree = BVHTree.FromPolygons(points, self.faces, epsilon=0.001)
            normal = [(points[b] - points[a]).cross(points[c] - points[a]).normalized() for a, b, c in self.faces]
            lift = {}
            for i, face in enumerate(self.faces):
                a, b, c = (points[k] for k in face)
                middle = (a + b + c) / 3
                for spot in (middle, middle.lerp(a, 0.6), middle.lerp(b, 0.6), middle.lerp(c, 0.6)):
                    for _, _, j, _ in tree.find_nearest_range(spot, 0.002):
                        if j != i and not set(face) & set(self.faces[j]) and abs(normal[i].dot(normal[j])) > 0.998:
                            pick = max((k for k in (i, j) if k in card), key=card.get, default=None)
                            if pick is not None and card.get(i) != card.get(j):
                                lift[card[pick]] = normal[pick]
            for i, j in tree.overlap(tree):  # slivers that cross without either covering the other's spots
                if i < j and card.get(i) != card.get(j) and not set(self.faces[i]) & set(self.faces[j]) and abs(normal[i].dot(normal[j])) > 0.998:
                    if all(abs((points[k] - points[self.faces[i][0]]).dot(normal[i])) < 0.004 for k in self.faces[j]):
                        pick = max((k for k in (i, j) if k in card), key=card.get)
                        lift[card[pick]] = normal[pick]
            if not lift:
                return
            for i, way in lift.items():
                first, last = parts[i]
                for k in {k for face in self.faces[first:last] for k in face}:
                    self.verts[k] = tuple(Vector(self.verts[k]) + way * (0.006 + 0.0017 * (i % 4)))

    def finish(self, material):
        self.part()
        if self.backs:
            copy = {}
            for first, last in self.cards:
                for a, b, c in self.faces[first:last]:
                    for i in (a, b, c):
                        if i not in copy:  # its own corners, so an importer can't drop it as a repeat
                            copy[i] = self._add(self.verts[i], self.uvs[i], self.normals[i])
                    self.faces.append((copy[a], copy[c], copy[b]))
        return super().finish(material)

    def seed_head(self, at, radius, turn):
        """A round burr: two crossed squares."""
        at = Vector(at)
        for a in (turn, turn + math.pi / 2):
            self.ribbon("Burr", at - UP * radius, UP, around(a, 0), radius * 2.03, 1, UP, 0, 1.0, 0.85)

    def ribbon(self, cell, at, way, side, length, segments=3, toward=DOWN, pull=0.0, width=1.0, soft=None):
        """A flat strip, two corners a row: for grass blades and hanging twigs, where a fold wouldn't show.
        Each row turns `way` toward `toward` by `pull` / segments."""
        way, side = Vector(way).normalized(), Vector(side)
        if self.far:
            self.count += 1
            if self.count % self.far:
                return Vector(at)
            tops = way.z > 0.8  # an upright tip grows wider, not taller, so both versions stand as high
            length, width, segments = length * self.far ** (0.05 if tops else 0.36), width * (self.far**0.36 if tops else 1), 1
        side = (side - way * side.dot(way)).normalized()
        if side.cross(way).dot(Vector(at) + way * length / 2 - self.heart) < 0:
            side = -side  # the front goes to the light
        _, _, w, h = self.atlas.cells[cell]
        half = length * w / h / 2 * width
        soft = self.soft if soft is None else soft
        rows, first = self.atlas.strip(cell, segments), len(self.faces)
        here, last, previous = Vector(at) - way * rows[0][0] * length, 0.0, None
        for t, u0, u1 in rows:
            if previous is None:  # the root always crosses the stem it grows from
                u0, u1 = min(u0, -0.04), max(u1, 0.04)
            here = here + way * (t - last) * length
            last = t
            up = side.cross(way).normalized()
            row = []
            for u in (u0, u1):
                p = here + side * u * half
                out = (p - self.heart).normalized() + Vector((0, 0, 0.5))
                row.append(self._add(p, self._uv(cell, u, t), (up * (1 - soft) + out.normalized() * soft).normalized()))
            if previous:
                (a, b), (c, d) = previous, row
                self.faces += [(a, b, d), (a, d, c)]
            previous = row
            way = (way + toward * pull / segments).normalized()
            side = (side - way * side.dot(way)).normalized()
        self.cards.append((first, len(self.faces)))
        return here


def around(a, tilt):
    """A unit vector at compass angle `a`, `tilt` radians up from level."""
    return Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt)))


def curve(start, way, length, steps, rng, bend=0.0, wander=0.05, toward=UP):
    """Points along a stem that turns toward `toward` (away, if `bend` < 0) as it goes."""
    points, way = [Vector(start)], Vector(way).normalized()
    for _ in range(steps):
        way = (way + toward * bend / steps + Vector(rng.normal(0, wander, 3))).normalized()
        points.append(points[-1] + way * length / steps)
    return points


def on(points, f):
    """The spot `f` steps along a curve."""
    i = min(len(points) - 2, int(f))
    return points[i].lerp(points[i + 1], f - i)


def heading(points, i):
    way = (points[i] - points[i - 1]).normalized()
    return math.atan2(way.y, way.x)


def reed(plant, cell, points, face, wide=0.034):
    """A stem as a strip."""
    for low, high in zip(points, points[1:]):
        long = (high - low).length
        plant.ribbon(cell, low, high - low, face, long * 1.01, 1, UP, 0, wide / (long * 0.064))
