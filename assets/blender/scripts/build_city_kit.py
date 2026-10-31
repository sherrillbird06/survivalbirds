"""The realistic city kit: window panels with real depth, shopfronts, house and
industrial fronts, foliage and street furniture. Run it in a Blender session or:

    blender -b --factory-startup --python assets/blender/scripts/build_city_kit.py -- .

Panels are one mesh each, UV mapped onto assets/textures/Atlas_Facade_* (see
atlas() in build_facades.py). Blender X is across, Z is up; a panel's back sits
on the wall at Y = 0 and it stands out toward -Y (Roblox -Z). A panel is exactly
as wide and tall as its name says (bays and floors of 12 studs), so the game can
stretch it to fit a wall. Foliage maps onto Atlas_Foliage_Color; street furniture
is one mesh per material, coloured by scripts/studio/import_city_kit.luau.
Outputs assets/export/City_Kit.fbx; see assets/blender/City_Kit.md.
"""

import math
import os
import random
import sys

import bpy

if "__file__" in globals() and "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = KIT_ROOT  # noqa: F821 (set by whoever runs this inside a Blender session)
BAY = 12.0
rng = random.Random(23)

# Atlas cells (col, row, cols wide, rows tall), with row 0 at the top of the image.
GLASS = {"clear": (0, 0), "clear2": (1, 0), "dark": (2, 0), "blinds": (3, 0), "curtain": (0, 1), "cracked": (1, 1)}
PLYWOOD, BLACK, STONE, FRAME, WHITE, SHUTTER = (2, 1), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2)
SIGNS = [(k % 4, 3 + (k // 4) * 0.5) for k in range(8)]
KINDS = ["clear"] * 7 + ["clear2"] * 5 + ["dark"] * 5 + ["blinds"] * 3 + ["curtain"] * 2 + ["cracked", "boarded", "gutted"]


def cell_uv(cell, height=1.0, inset=0.01):
    """(u0, v0, u1, v1) of an atlas cell, with v up as Blender has it. Stays off the edges."""
    col, row = cell
    u0, u1 = col / 4 + inset / 4, (col + 1) / 4 - inset / 4
    v1 = 1 - row / 4 - inset / 4
    v0 = 1 - (row + height) / 4 + inset / 4
    return u0, v0, u1, v1


class Builder:
    def __init__(self):
        self.verts, self.faces, self.uvs = [], [], []

    def quad(self, a, b, c, d, uv):
        """Corners counter-clockwise seen from the front; uv is (u0, v0, u1, v1)."""
        base = len(self.verts)
        self.verts += [a, b, c, d]
        self.faces.append((base, base + 1, base + 2, base + 3))
        u0, v0, u1, v1 = uv
        self.uvs += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]

    def box(self, x0, x1, z0, z1, y0, y1, cell, back=False):
        """A block from y0 (front, more negative) to y1, with every face on an atlas cell.
        Each face takes a patch of the cell in proportion to its size, so stone doesn't smear."""

        def patch(w, h):
            cu0, cv0, cu1, cv1 = cell_uv(cell)
            su, sv = min(1, w / 12), min(1, h / 12)
            ou, ov = rng.random() * (1 - su), rng.random() * (1 - sv)
            du, dv = cu1 - cu0, cv1 - cv0
            return (cu0 + ou * du, cv0 + ov * dv, cu0 + (ou + su) * du, cv0 + (ov + sv) * dv)

        w, h, d = x1 - x0, z1 - z0, y1 - y0
        self.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), patch(w, h))  # front
        self.quad((x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1), patch(w, d))  # top
        self.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), patch(w, d))  # bottom
        self.quad((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), patch(d, h))  # left
        self.quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), patch(d, h))  # right
        if back:
            self.quad((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), patch(w, h))

    def plane(self, x0, x1, z0, z1, y, uv):
        self.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), uv)

    def build(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name="UVMap")
        for k, uv in enumerate(self.uvs):
            layer.data[k].uv = uv
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        COLLECTION.objects.link(obj)
        return obj


def window(b, cx, floor_z, kind, width, height, sill_z, style, frame=FRAME, trim=STONE):
    """One window opening at x = cx, on the floor starting at floor_z."""
    x0, x1 = cx - width / 2, cx + width / 2
    z0, z1 = floor_z + sill_z, floor_z + sill_z + height
    glass_y = -0.12
    if kind == "gutted":
        b.plane(x0, x1, z0, z1, glass_y, cell_uv(BLACK))
    elif kind == "boarded":
        b.plane(x0, x1, z0, z1, glass_y, cell_uv(BLACK))
    else:
        b.plane(x0, x1, z0, z1, glass_y, cell_uv(GLASS[kind]))
    if style == "A":  # heavy stone surround, standing out from the wall like the panes sit deep
        ring, depth = 0.5, -0.62
        b.box(x0 - ring, x1 + ring, z1, z1 + ring, depth, 0, trim)
        b.box(x0 - ring, x0, z0, z1, depth, 0, trim)
        b.box(x1, x1 + ring, z0, z1, depth, 0, trim)
        b.box(x0 - ring - 0.45, x1 + ring + 0.45, z1 + ring, z1 + ring + 0.32, -0.95, 0, trim)  # hood
        b.box(x0 - ring - 0.25, x1 + ring + 0.25, z0 - 0.5, z0, -0.95, 0, trim)  # sill
    else:  # plain: a lintel and sill, the reveal in the brick
        ring, depth = 0.26, -0.42
        b.box(x0 - ring, x1 + ring, z1, z1 + 0.62, depth, 0, trim)
        b.box(x0 - ring, x0, z0, z1, depth, 0, frame)
        b.box(x1, x1 + ring, z0, z1, depth, 0, frame)
        b.box(x0 - 0.5, x1 + 0.5, z0 - 0.42, z0, -0.8, 0, trim)
    if kind == "boarded":
        b.box(x0 - 0.05, x1 + 0.05, z0, z1, depth - 0.1, depth + 0.04, PLYWOOD)
    elif kind != "gutted":
        bar = 0.13
        y0, y1 = glass_y - 0.16, glass_y
        b.box(x0, x1, z1 - bar, z1, y0, y1, frame)
        b.box(x0, x1, z0, z0 + bar, y0, y1, frame)
        b.box(x0, x0 + bar, z0, z1, y0, y1, frame)
        b.box(x1 - bar, x1, z0, z1, y0, y1, frame)
        mid = cx
        b.box(mid - bar / 2, mid + bar / 2, z0, z1, y0, y1, frame)
        rail = z0 + (z1 - z0) * 0.62
        b.box(x0, x1, rail - bar / 2, rail + bar / 2, y0, y1, frame)


def panel(name, bays, floors, style):
    b = Builder()
    width, height = bays * BAY, floors * BAY
    for floor in range(floors):
        for bay in range(bays):
            cx = -width / 2 + (bay + 0.5) * BAY
            window(b, cx, floor * BAY, rng.choice(KINDS), 5.6, 7.0, 2.4, style)
        # a band course at each floor line, and it pins the panel's bounds to the exact size
        band = 0.3 if style == "A" else 0.16
        b.box(-width / 2, width / 2, floor * BAY, floor * BAY + 0.42, -band, 0, STONE)
    b.box(-width / 2, width / 2, height - 0.42, height, -0.3, 0, STONE)
    return b.build(name)


def shop(b, x0, x1, kind, sign):
    h = BAY
    b.box(x0, x0 + 0.7, 0, h, -1.0, 0, STONE)  # pilasters
    b.box(x1 - 0.7, x1, 0, h, -1.0, 0, STONE)
    b.box(x0, x1, 9.4, h, -1.2, 0, FRAME)  # fascia
    col, row = sign
    u0, v0, u1, v1 = cell_uv((col, row), 0.5)
    b.quad((x0 + 0.8, -1.24, 9.7), (x1 - 0.8, -1.24, 9.7), (x1 - 0.8, -1.24, 11.7), (x0 + 0.8, -1.24, 11.7), (u0, v0, u1, v1))
    ix0, ix1 = x0 + 0.7, x1 - 0.7
    b.box(ix0, ix1, 0, 1.6, -0.74, 0, FRAME)  # stall riser
    if kind == "shutter":
        b.plane(ix0, ix1, 1.6, 9.4, -0.5, cell_uv(SHUTTER))
    elif kind == "boarded":
        b.box(ix0, ix1, 1.6, 9.4, -0.72, -0.5, PLYWOOD)
    else:
        b.plane(ix0, ix1, 1.6, 9.4, -0.2, cell_uv(GLASS["cracked" if kind == "broken" else rng.choice(["clear", "clear2", "dark"])]))
        bar = 0.16
        doorx = ix1 - 3.6
        for x in (ix0, doorx, ix1 - bar):
            b.box(x, x + bar, 1.6, 9.4, -0.42, -0.2, FRAME)
        b.box(ix0, ix1, 8.0, 8.0 + bar, -0.42, -0.2, FRAME)


def shopfront(name, kinds, signs):
    b = Builder()
    for k, kind in enumerate(kinds):
        shop(b, -24 + k * BAY, -24 + (k + 1) * BAY, kind, SIGNS[signs[k]])
    return b.build(name)


def house_front(name, door):
    b = Builder()
    width = 24.0
    spots = [-7.6, 7.6]
    for cx in spots:
        window(b, cx, 0, rng.choice(["curtain", "clear", "dark", "blinds", "curtain"]), 4.8, 6.0, 3.4, "B", WHITE, WHITE)
        for side in (-1, 1):  # shutters
            b.box(cx + side * 3.3 - 0.8, cx + side * 3.3 + 0.8, 3.4, 9.4, -0.3, 0, FRAME)
    if door:
        b.box(-2.3, 2.3, 0.6, 8.6, -0.5, 0, WHITE)
        b.plane(-1.8, 1.8, 0.6, 8.0, -0.56, cell_uv(FRAME))
        b.box(-2.9, 2.9, 8.6, 9.0, -1.8, 0, WHITE)  # porch hood
        b.box(-2.9, 2.9, 0, 0.6, -2.6, 0, STONE)  # step
    b.box(-width / 2, width / 2, 0, 0.5, -0.24, 0, WHITE)
    b.box(-width / 2, width / 2, BAY - 0.5, BAY, -0.24, 0, WHITE)
    return b.build(name)


def industrial():
    b = Builder()
    w, h = 48.0, 24.0
    b.box(-w / 2, w / 2, 16, 16.5, -0.6, 0, FRAME)
    b.box(-w / 2, w / 2, h - 2.6, h, -0.6, 0, FRAME)
    b.plane(-w / 2, w / 2, 16.5, h - 2.6, -0.2, cell_uv(GLASS["clear"]))
    for k in range(9):
        x = -w / 2 + k * 6
        b.box(x, min(x + 0.3, w / 2), 16.5, h - 2.6, -0.4, -0.2, FRAME)
    b.box(w / 2 - 0.3, w / 2, 16.5, h - 2.6, -0.4, -0.2, FRAME)
    b.box(-20, -19.3, 0, 13, -1.0, 0, FRAME)  # roller door
    b.box(-3.7, -3, 0, 13, -1.0, 0, FRAME)
    b.box(-20, -3, 13, 14, -1.0, 0, FRAME)
    b.plane(-19.3, -3.7, 0, 13, -0.3, cell_uv(SHUTTER))
    b.box(8, 8.4, 0, 8, -0.5, 0, FRAME)  # steel door
    b.box(12.4, 12.8, 0, 8, -0.5, 0, FRAME)
    b.box(8, 12.8, 8, 8.4, -0.5, 0, FRAME)
    b.plane(8.4, 12.4, 0, 8, -0.18, cell_uv(FRAME))
    b.box(-w / 2, w / 2, 0, 0.3, -0.12, 0, FRAME)
    return b.build("IndustrialFront")


# --- foliage: UVs on the 2 x 2 foliage atlas -----------------------------------------------------

BLADE, FROND, LEAVES_A, LEAVES_B = (0, 0.5, 0.5, 1), (0.5, 0.5, 1, 1), (0, 0, 0.5, 0.5), (0.5, 0, 1, 0.5)


def strip(b, base, heading, lean, length, width, segments, uv, taper=1.0, droop=1.0):
    """A curved ribbon up from `base`, bending along `heading`; v runs up the ribbon."""
    u0, v0, u1, v1 = uv
    dx, dy = math.cos(heading), math.sin(heading)
    sx, sy = -dy, dx
    px, py, pz = base
    angle = lean
    for k in range(segments):
        t0, t1 = k / segments, (k + 1) / segments
        step = length / segments
        nx = px + dx * math.sin(angle) * step
        ny = py + dy * math.sin(angle) * step
        nz = pz + math.cos(angle) * step
        w0, w1 = width * (1 - taper * t0) / 2, width * (1 - taper * t1) / 2
        b.verts += [
            (px - sx * w0, py - sy * w0, pz),
            (px + sx * w0, py + sy * w0, pz),
            (nx + sx * w1, ny + sy * w1, nz),
            (nx - sx * w1, ny - sy * w1, nz),
        ]
        n = len(b.verts)
        b.faces.append((n - 4, n - 3, n - 2, n - 1))
        vv0, vv1 = v0 + (v1 - v0) * t0, v0 + (v1 - v0) * t1
        b.uvs += [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)]
        px, py, pz = nx, ny, nz
        angle += droop * rng.uniform(0.12, 0.26)


def grass(name, blades, tall):
    b = Builder()
    for _ in range(blades):
        a, r = rng.uniform(0, math.tau), rng.random() ** 0.5 * 1.5
        base = (math.cos(a) * r, math.sin(a) * r, 0)
        strip(b, base, rng.uniform(0, math.tau), rng.uniform(0.05, 0.4), rng.uniform(tall * 0.55, tall), rng.uniform(0.2, 0.32), 3, BLADE)
    return b.build(name)


def fern():
    b = Builder()
    for k in range(11):
        heading = k * math.tau / 11 + rng.uniform(-0.2, 0.2)
        strip(b, (0, 0, 0.05), heading, rng.uniform(0.35, 0.8), rng.uniform(3.6, 5.4), rng.uniform(1.8, 2.5), 5, FROND, taper=0.25, droop=1.6)
    return b.build("Fern")


def tube(b, a, c, r0, r1, cell_uv_rect, sides=6):
    """A tapered tube between two points, for bark."""
    ax = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    length = math.sqrt(sum(v * v for v in ax)) or 1
    ax = tuple(v / length for v in ax)
    up = (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)
    s = (ax[1] * up[2] - ax[2] * up[1], ax[2] * up[0] - ax[0] * up[2], ax[0] * up[1] - ax[1] * up[0])
    sl = math.sqrt(sum(v * v for v in s))
    s = tuple(v / sl for v in s)
    t = (ax[1] * s[2] - ax[2] * s[1], ax[2] * s[0] - ax[0] * s[2], ax[0] * s[1] - ax[1] * s[0])
    for k in range(sides):
        q0, q1 = k * math.tau / sides, (k + 1) * math.tau / sides
        ring = lambda q, r, p: tuple(p[i] + (s[i] * math.cos(q) + t[i] * math.sin(q)) * r for i in range(3))
        b.quad(ring(q0, r0, a), ring(q1, r0, a), ring(q1, r1, c), ring(q0, r1, c), cell_uv_rect)


def tree(name, height, spread, crown_low, cards, branches):
    """One tree in two meshes: <name>_Trunk (bark colour from Config/Props) and <name>_Leaves
    (cards on the foliage atlas, in a loose crown with gaps)."""
    wood = Builder()
    flat = (0, 0, 1, 1)
    top = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), height * 0.86)
    tube(wood, (0, 0, 0), top, height * 0.035, height * 0.012, flat)
    ends = []
    for k in range(branches):
        t = rng.uniform(crown_low * 0.8, 0.92)
        start = (top[0] * t, top[1] * t, top[2] * t)
        a = k * 2.4 + rng.uniform(-0.3, 0.3)
        reach = spread * rng.uniform(0.55, 1) * (1.1 - t * 0.6)
        end = (start[0] + math.cos(a) * reach, start[1] + math.sin(a) * reach, start[2] + reach * rng.uniform(0.25, 0.7))
        tube(wood, start, end, height * 0.012, height * 0.004, flat, 5)
        ends.append(end)
    wood.build(name + "_Trunk")
    leaves = Builder()
    for k in range(cards):
        e = ends[k % len(ends)]
        cx = e[0] * rng.uniform(0.55, 1.05) + rng.uniform(-3, 3)
        cy = e[1] * rng.uniform(0.55, 1.05) + rng.uniform(-3, 3)
        cz = e[2] + rng.uniform(-3.2, 2.6)
        size = rng.uniform(4.5, 8)
        a, tilt = rng.uniform(0, math.tau), rng.uniform(-0.8, 0.8)
        ux, uy = math.cos(a) * size / 2, math.sin(a) * size / 2
        vz = math.cos(tilt) * size / 2
        vx, vy = -math.sin(a) * math.sin(tilt) * size / 2, math.cos(a) * math.sin(tilt) * size / 2
        uv = LEAVES_A if rng.random() < 0.5 else LEAVES_B
        leaves.quad(
            (cx - ux - vx, cy - uy - vy, cz - vz),
            (cx + ux - vx, cy + uy - vy, cz - vz),
            (cx + ux + vx, cy + uy + vy, cz + vz),
            (cx - ux + vx, cy - uy + vy, cz + vz),
            uv,
        )
    leaves.build(name + "_Leaves")


# --- street furniture: one mesh per Config/Props look ----------------------------------------------


def hydrant():
    body, flat = Builder(), (0, 0, 1, 1)
    tube(body, (0, 0, 0), (0, 0, 0.3), 0.62, 0.62, flat, 10)
    tube(body, (0, 0, 0.3), (0, 0, 2.5), 0.42, 0.38, flat, 10)
    tube(body, (0, 0, 2.5), (0, 0, 3.0), 0.46, 0.16, flat, 10)
    tube(body, (0, 0, 3.0), (0, 0, 3.25), 0.13, 0.11, flat, 6)
    tube(body, (-0.72, 0, 1.75), (0.72, 0, 1.75), 0.18, 0.18, flat, 8)
    tube(body, (0, -0.72, 1.75), (0, 0, 1.75), 0.26, 0.26, flat, 8)
    body.build("Hydrant_Body")


def trash_can():
    body, flat = Builder(), (0, 0, 1, 1)
    tube(body, (0, 0, 0), (0, 0, 3.4), 0.95, 1.2, flat, 14)
    tube(body, (0, 0, 3.4), (0, 0, 3.6), 1.26, 1.26, flat, 14)
    body.build("TrashCan_Body")


def signal_head(metal, lens, x, y, z):
    metal.box(x - 0.48, x + 0.48, z - 1.5, z + 1.5, y - 0.48, y + 0.48, STONE, back=True)
    for k in (-1, 0, 1):
        cz = z + k * 0.94
        tube(lens, (x, y - 0.5, cz), (x, y - 0.56, cz), 0.33, 0.33, (0, 0, 1, 1), 10)
        metal.box(x - 0.42, x + 0.42, cz + 0.33, cz + 0.4, y - 0.95, y - 0.48, STONE)


def traffic_signal():
    pole, head, lens = Builder(), Builder(), Builder()
    flat = (0, 0, 1, 1)
    tube(pole, (0, 0, 0), (0, 0, 19), 0.42, 0.32, flat, 10)
    tube(pole, (0, 0, 0), (0, 0, 2), 0.62, 0.48, flat, 10)
    tube(pole, (0, 0, 17.5), (22, 0, 18.6), 0.27, 0.1, flat, 8)
    signal_head(head, lens, 21, -0.5, 16.9)
    signal_head(head, lens, 12, -0.5, 16.5)
    signal_head(head, lens, 0, -0.9, 13)
    head.box(-1.2, -0.5, 7, 8.4, -0.5, 0.5, STONE, back=True)  # walk signal
    pole.build("TrafficSignal_Pole")
    head.build("TrafficSignal_Head")
    lens.build("TrafficSignal_Lens")


def utility_pole():
    pole, gear = Builder(), Builder()
    flat = (0, 0, 1, 1)
    tube(pole, (0, 0, 0), (0, 0, 28), 0.5, 0.34, flat, 8)
    tube(pole, (-3.6, 0, 26.2), (3.6, 0, 26.2), 0.16, 0.16, flat, 6)
    tube(pole, (-3, 0, 24.2), (3, 0, 24.2), 0.14, 0.14, flat, 6)
    tube(gear, (0.9, 0, 20), (0.9, 0, 23), 0.6, 0.6, flat, 10)  # transformer
    gear.box(-0.75, 0.75, 8, 10, -0.95, -0.4, FRAME, back=True)  # junction box
    for x in (-3.2, -1.6, 1.6, 3.2):
        tube(gear, (x, 0, 26.3), (x, 0, 26.8), 0.1, 0.07, flat, 6)  # insulators
    pole.build("UtilityPole_Pole")
    gear.build("UtilityPole_Gear")


def main():
    global COLLECTION
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    COLLECTION = bpy.context.scene.collection
    for style in "AB":
        for bays, floors in ((4, 8), (4, 4), (4, 2), (2, 4), (2, 2)):
            panel(f"Panel{bays}x{floors}{style}", bays, floors, style)
    shopfront("ShopA", ["glass", "shutter", "broken", "boarded"], [0, 1, 2, 3])
    shopfront("ShopB", ["shutter", "glass", "glass", "shutter"], [4, 5, 6, 7])
    house_front("HouseFront", True)
    house_front("HouseBack", False)
    industrial()
    grass("GrassTall", 74, 6.2)
    grass("GrassLow", 46, 3.2)
    fern()
    tree("TreeBroad", 34, 13, 0.42, 92, 8)
    tree("TreeSlim", 30, 7, 0.35, 56, 6)
    hydrant()
    trash_can()
    traffic_signal()
    utility_pole()
    b = Builder()
    b.box(-0.1, 0.1, 0, 0.2, -0.1, 0.1, STONE, back=True)
    b.build("Origin_Marker")

    report = {}
    for obj in bpy.context.scene.objects:
        report[obj.name] = len(obj.data.polygons)
        for poly in obj.data.polygons:
            poly.use_smooth = False
    bpy.ops.object.select_all(action="SELECT")
    export = os.path.join(ROOT, "assets", "export")
    os.makedirs(export, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(export, "City_Kit.fbx"),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        global_scale=1.0,
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        path_mode="AUTO",
    )
    return report


result = {"polygons": main()}
print("BUILD_RESULT", result)
