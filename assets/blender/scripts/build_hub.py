"""The Undercroft and Haven, built to the benchmark street's standard (brief section 6).

The Undercroft (HubService, Config/Hub: a 180 x 56 x 26 station hall, platforms at 0, a 16-wide track
bed 4 down the middle). Every piece sits over HubService's greybox, which stays as the colliders:
  Hall          the station: a tiled barrel vault on ribs, tiled walls with the old livery band and
                enamel name boards, tiled platform tops and edges with the safety line, clad columns,
                ballast, rails and sleepers, cable runs and grime
  Barricade     the west tunnel mouth shut with scrap sheets, timber and sandbags
  Stairwell     the east stairs up: tiled risers, nosings, handrails, the dark way out at the top
  TrainCar      the dead train in the bed, its doors open, lived in: curtains, mattresses, a stove
  StallSupplies, StallGuns, StallFence, StallRepairs    plank-and-tin stalls with their own stock
  StashLocker, Wardrobe, Workbench    the south platform's stations
  FireDrum      an oil drum for a fire (HubService keeps the flame and the light)
  MedicCorner, WardenDesk, Kitchen, DrawingBoard, Laundry, Bedroll, TarpTent    lived-in dressing
Haven, on the surface (Sites.haven):
  ScrapWall     26 of the compound's wall: posts, corrugated sheets, a sandbag foot, barbed wire
  HavenGate     a timber gate frame with a lamp and a board over it
  HatchHouse    the shed over the hatch down to the Undercroft
  LampPost      a timber post with a bulb on a bracket

    blender -b --factory-startup --python assets/blender/scripts/build_hub.py -- .
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

if "--" in sys.argv:
    ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
else:
    ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "assets", "blender", "scripts"))
sys.argv = [sys.argv[0], "--", ROOT]

import build_benchmark as B  # noqa: E402
import build_town as T  # noqa: E402

Z = Vector((0, 0, 1))
rng = random.Random(5150)
for _m, _t in (("Tile", 4), ("PlatformTile", 4), ("Vault", 8), ("Plaster", 8), ("Ballast", 6), ("Plank", 6), ("Tin", 6)):
    B.TILE[_m] = _t

L, W, H = 180.0, 56.0, 26.0
BED, DEPTH = 16.0, 4.0


def blk(g, mat, x0, x1, y0, y1, z0, z1, yaw=0.0):
    B.block(g, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), yaw=yaw)


def tube(g, mat, a, b, r, sides=6):
    B.tube(g, mat, tuple(a), tuple(b), r, r, sides)


def quad(g, mat, pts, inside):
    T.quad(g, mat, [tuple(p) for p in pts], tuple(inside))


def flat(g, mat, x0, x1, y0, y1, z, up=True):
    quad(g, mat, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (x0, y0, z - 10 if up else z + 10))


def vwall(g, mat, x0, x1, y, z0, z1, toward):
    """A wall face along x at y, facing toward the sign of `toward` in y."""
    quad(g, mat, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (x0, y - toward * 10, z0))


def xwall(g, mat, x, y0, y1, z0, z1, toward):
    quad(g, mat, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], (x - toward * 10, y0, z0))


def plank_wall(g, mat, a, b, z0, z1, width=0.7, gap=0.06, thick=0.12, out=None):
    """Planks standing between a and b (on the ground plane), out along `out`."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    n = int(d.length / width)
    out = Vector(out) if out is not None else d.cross(Z).normalized()
    for k in range(n):
        c = a + d * ((k + 0.5) / n)
        top = z1 - rng.uniform(0, 0.4)
        T.obox(g, mat, Vector((c.x, c.y, (z0 + top) / 2)), d.normalized() * (d.length / n / 2 - gap / 2), out * thick / 2, Vector((0, 0, (top - z0) / 2)))


def corrugated(g, mat, origin, u, v, lu, lv, pitch=0.5, depth=0.12, rust=0.0):
    """A corrugated sheet: lu along u, lv along v (its ribs run along v), out along u x v."""
    o, u, v = Vector(origin), Vector(u).normalized(), Vector(v).normalized()
    n = u.cross(v).normalized()
    k = 0
    x = 0.0
    while x < lu - 1e-4:
        x1 = min(lu, x + pitch / 2)
        h0 = depth if k % 2 == 0 else 0.0
        h1 = depth - h0
        m = "Rust" if rng.random() < rust else mat
        pts = [o + u * x + n * h0, o + u * x1 + n * h1, o + u * x1 + v * lv + n * h1, o + u * x + v * lv + n * h0]
        B.add(g, m, [tuple(p) for p in pts], [(x / 2, 0), (x1 / 2, 0), (x1 / 2, lv / 2), (x / 2, lv / 2)])
        B.add(g, m, [tuple(p) for p in pts[::-1]], [(0, 0), (1, 0), (1, 1), (0, 1)])
        x = x1
        k += 1


# ------------------------------------------------------------------ the station

def hall(g):
    hw = W / 2
    spring, crown = 16.0, 25.9
    n = 22
    pts = []
    for i in range(n + 1):
        t = -hw + i * W / n
        pts.append((t, spring + (crown - spring) * math.sqrt(max(0.0, 1 - (t / hw) ** 2))))
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        quad(g, "Vault", [(-L / 2, y0, z0), (L / 2, y0, z0), (L / 2, y1, z1), (-L / 2, y1, z1)], (0, (y0 + y1) / 2, 60))
    # ribs over the columns
    for x in [-L / 2 + 10 + 16 * k for k in range(11)]:
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            for xx in (x - 1.2, x + 1.2):
                quad(g, "Concrete", [(xx, y0, z0), (xx, y1, z1), (xx, y1, z1 - 1.0), (xx, y0, z0 - 1.0)], (x, (y0 + y1) / 2, (z0 + z1) / 2 - 0.5))
            quad(g, "Concrete", [(x - 1.2, y0, z0 - 1.0), (x + 1.2, y0, z0 - 1.0), (x + 1.2, y1, z1 - 1.0), (x - 1.2, y1, z1 - 1.0)], (x, (y0 + y1) / 2, 60))
        # the columns: tiled skirts, concrete shafts, a flared capital into the rib
        for s in (-1, 1):
            cy = s * (BED / 2 + 2.6)
            for (a0, a1, mat) in ((0, 8, "Tile"), (8, H - 4, "Concrete")):
                for f in range(4):
                    ang = f * math.pi / 2
                    nx, ny = math.cos(ang), math.sin(ang)
                    c = Vector((x + nx * 1.36, cy + ny * 1.36, 0))
                    t_ = Vector((-ny, nx, 0)) * 1.36
                    quad(g, mat, [c - t_ + Z * a0, c + t_ + Z * a0, c + t_ + Z * a1, c - t_ + Z * a1], (x, cy, (a0 + a1) / 2))
            blk(g, "Concrete", x - 1.8, x + 1.8, cy - 1.8, cy + 1.8, H - 4, H - 2.6)
            blk(g, "Livery", x - 1.42, x + 1.42, cy - 1.42, cy + 1.42, 7.6, 8.2)
    # the walls: tiles to 10, the livery band, plaster above to the vault, name boards
    for s in (-1, 1):
        y = s * (hw - 0.02)
        vwall(g, "Tile", -L / 2, L / 2, y, 0, 6, -s)
        vwall(g, "Livery", -L / 2, L / 2, y - s * 0.02, 6, 7.2, -s)
        vwall(g, "Tile", -L / 2, L / 2, y, 7.2, 10, -s)
        vwall(g, "Plaster", -L / 2, L / 2, y, 10, spring, -s)
        for x in (-60.0, -20.0, 20.0, 60.0):
            blk(g, "Enamel", x - 7, x + 7, s * (hw - 0.25), s * (hw - 0.05), 11, 13.4)
            blk(g, "Trim", x - 7.2, x + 7.2, s * (hw - 0.3), s * (hw - 0.04), 10.8, 11)
            blk(g, "Trim", x - 7.2, x + 7.2, s * (hw - 0.3), s * (hw - 0.04), 13.4, 13.6)
        # grime running down from the spring line, a cable run
        for _ in range(26):
            x = rng.uniform(-L / 2 + 2, L / 2 - 4)
            ln = rng.uniform(2, 9)
            vwall(g, "Grime", x, x + rng.uniform(0.6, 2.4), y - s * 0.04, spring - ln, spring, -s)
        for k, zc in enumerate((14.6, 15.1)):
            tube(g, "Cable", Vector((-L / 2, s * (hw - 0.4 - k * 0.3), zc)), Vector((L / 2, s * (hw - 0.4 - k * 0.3), zc)), 0.12, 5)
        for x in range(int(-L / 2) + 6, int(L / 2), 8):
            blk(g, "Steel", x - 0.15, x + 0.15, s * (hw - 0.9), s * hw, 14.2, 15.5)
    # platform tops, the tiled edge and its safety line, the edge face down to the bed
    for s in (-1, 1):
        inner, outer = s * BED / 2, s * hw
        a, b = sorted((inner + s * 1.6, outer))
        flat(g, "PlatformTile", -L / 2, L / 2, a, b, 0.03)
        a, b = sorted((inner, inner + s * 1.0))
        flat(g, "EdgeTile", -L / 2, L / 2, a, b, 0.04)
        a, b = sorted((inner + s * 1.0, inner + s * 1.6))
        flat(g, "SafetyLine", -L / 2, L / 2, a, b, 0.04)
        vwall(g, "EdgeFace", -L / 2, L / 2, inner - s * 0.02, -DEPTH, 0.04, -s)
    # the bed: ballast, sleepers and rails
    flat(g, "Ballast", -L / 2, L / 2, -BED / 2, BED / 2, -DEPTH + 0.02)
    x = -L / 2 + 1.5
    while x < L / 2 - 1:
        blk(g, "Sleeper", x - 0.45, x + 0.45, -3.2, 3.2, -DEPTH, -DEPTH + 0.3, yaw=rng.uniform(-0.03, 0.03))
        x += 3.0
    for s in (-1, 1):
        blk(g, "Rail", -L / 2, L / 2, s * 2.4 - 0.15, s * 2.4 + 0.15, -DEPTH + 0.3, -DEPTH + 0.75)
        blk(g, "Rail", -L / 2, L / 2, s * 2.4 - 0.35, s * 2.4 + 0.35, -DEPTH + 0.3, -DEPTH + 0.4)
    # the ends: tiled end walls above the tunnel mouths
    for s in (-1, 1):
        xwall(g, "Tile", s * (L / 2 - 0.02), -hw, hw, 10, spring, -s)


def barricade(g):
    """Across the west tunnel mouth (16 wide, the bed floor at 0, built facing -y = into the hall)."""
    w = BED - 1
    for k in range(9):
        x0 = -w / 2 + k * w / 9
        corrugated(g, "Tin", (x0, 0.4 + rng.uniform(-0.2, 0.2), rng.uniform(0, 1)), (1, 0, 0), (0, 0, 1), w / 9 + 0.3, rng.uniform(9, 12.5), rust=0.4)
    for x in (-w / 2, -w / 4, 0, w / 4, w / 2):
        tube(g, "Timber", Vector((x, -0.2, 0)), Vector((x + rng.uniform(-0.3, 0.3), -0.2, 12.5)), 0.22, 6)
    tube(g, "Timber", Vector((-w / 2, -0.4, 2)), Vector((w / 2, -0.4, 9)), 0.18, 6)
    tube(g, "Timber", Vector((-w / 2, -0.4, 9)), Vector((w / 2, -0.4, 2)), 0.18, 6)
    for row in range(3):
        x = -w / 2 + (0.75 if row % 2 else 0)
        while x < w / 2 - 0.8:
            B.block(g, "Sandbag", (x + 0.8, -1.8, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.08, 0.08))
            x += 1.7
    blk(g, "Board", -3, 3, -0.6, -0.4, 6.5, 8.5)
    n = 50
    prev = None
    for i in range(n + 1):
        f = i / n
        a = f * 14 * math.tau
        p = Vector((-w / 2 + f * w, -0.4 + math.cos(a) * 0.5, 12.6 + math.sin(a) * 0.5))
        if prev is not None:
            tube(g, "Wire", prev, p, 0.03, 3)
        prev = p


def stairwell(g):
    """The east stairs: 12 steps climbing toward -x (Roblox +X), 14 wide."""
    for k in range(12):
        x0, x1 = -(k - 0.5), -(k + 0.5)
        top = 1.0 + 0.9 * k
        flat(g, "StepTread", x1, x0, -7, 7, top + 0.02)
        xwall(g, "Tile", x0 + 0.02, -7, 7, top - 0.9, top, 1)
        blk(g, "Nosing", x0 - 0.3, x0 + 0.02, -7, 7, top - 0.06, top + 0.04)
    for s in (-1, 1):
        y = s * 7.0
        tube(g, "Steel", Vector((1, y - s * 0.4, 3.6)), Vector((-12, y - s * 0.4, 3.6 + 11.7)), 0.08, 6)
        for k in (0, 4, 8, 12):
            tube(g, "Steel", Vector((-k + 0.5, y - s * 0.4, 1 + 0.9 * max(0, k - 0.5))), Vector((-k + 0.5, y - s * 0.4, 3.6 + 0.9 * k)), 0.06, 4)
        if s < 0:  # against the hall's south wall: a tiled side wall
            vwall(g, "Tile", -14, 2, y, 0, 6, -s)
            vwall(g, "Livery", -14, 2, y - s * 0.02, 6, 7.2, -s)
            vwall(g, "Plaster", -14, 2, y, 7.2, 22, -s)
        else:  # open to the platform: a low parapet along the flight
            for k in range(12):
                blk(g, "Concrete", -(k + 0.5), -(k - 0.5), y - 0.3, y + 0.3, 0, 1.0 + 0.9 * k + 1.2)
    for z0, z1 in ((19, 20), (10.5, 11)):
        blk(g, "Steel", -12.6, -12.3, -7.2, 7.2, z0, z1)
    # a painted arrow and the word up the wall
    blk(g, "PaintWhite", -6, -2, 6.9, 6.96, 12, 12.6)
    T.tri(g, "PaintWhite", (-6.5, 6.93, 12.3), (-5.6, 6.93, 13.2), (-5.6, 6.93, 11.4), (-6, 10, 12.3))


def train_car(g):
    """44 long (x), 10 wide, its floor at 2 and its roof at 11.6 above the bed; the doors are the
    2.6 gaps between HubService's panels (centres every 8.6)."""
    hl, hw = 22.0, 5.0
    floor, eave, roof = 2.0, 11.4, 12.2
    # bogies and the frame
    for x in (-15, 15):
        blk(g, "Dark", x - 4, x + 4, -2.4, 2.4, 0.6, 1.6)
        for dx in (-2.4, 2.4):
            for s in (-1, 1):
                tube(g, "Steel", Vector((x + dx, s * 2.4, 0.9)), Vector((x + dx, s * 2.0, 0.9)), 0.9, 10)
    blk(g, "Steel", -hl, hl, -hw + 0.4, hw - 0.4, 1.4, floor)
    blk(g, "FloorPlate", -hl + 0.3, hl - 0.3, -hw + 0.3, hw - 0.3, floor, floor + 0.04)
    doors = [k * 8.6 for k in range(-2, 3)]
    gaps = []
    for k in range(-2, 2):
        a, b = doors[k + 2] + 3, doors[k + 3] - 3
        gaps.append((a, b))
    for s in (-1, 1):
        y = s * hw
        edges = [-hl] + [v for gp in gaps for v in gp] + [hl]
        spans = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
        for x0, x1 in spans:
            vwall(g, "CarBody", x0, x1, y, floor, 7.0, s)
            vwall(g, "CarBody", x0, x1, y, 9.6, eave, s)
            vwall(g, "CarStripe", x0, x1, y + s * 0.03, 4.4, 5.0, s)
            # windows: glass (some gone) with a frame
            vwall(g, "CarGlass" if rng.random() > 0.3 else "Dark", x0 + 0.4, x1 - 0.4, y - s * 0.1, 7.0, 9.6, s)
            for xx in (x0 + 0.2, x1 - 0.2):
                blk(g, "CarBody", xx - 0.2, xx + 0.2, y - 0.1, y + 0.1, 7.0, 9.6)
            vwall(g, "Board" if s > 0 else "CarBody", x0, x1, y - s * 0.3, floor, eave, -s)  # the inside
        # the door leaves, slid open over the panels
        for a, b in gaps:
            for xx, d in ((a, -1), (b, 1)):
                blk(g, "CarDoor", (xx - 1.3) if d < 0 else xx, xx if d < 0 else (xx + 1.3), y + s * 0.12 - 0.06, y + s * 0.12 + 0.06, floor + 0.1, eave - 0.4)
    # the ends, the roof
    for s in (-1, 1):
        xwall(g, "CarBody", s * hl, -hw, hw, floor, eave, s)
        blk(g, "Dark", s * (hl + 0.02) - 0.02, s * (hl + 0.02) + 0.02, -1.4, 1.4, 6.4, 9.8)
    n = 8
    for i in range(n):
        a0 = -math.pi / 2 + i * math.pi / n
        a1 = a0 + math.pi / n
        y0, z0 = math.sin(a0) * hw, eave + math.cos(a0) * (roof - eave)
        y1, z1 = math.sin(a1) * hw, eave + math.cos(a1) * (roof - eave)
        quad(g, "CarRoof", [(-hl, y0, z0), (hl, y0, z0), (hl, y1, z1), (-hl, y1, z1)], (0, 0, eave - 2))
        quad(g, "Board", [(-hl, y0 * 0.95, z0 - 0.3), (hl, y0 * 0.95, z0 - 0.3), (hl, y1 * 0.95, z1 - 0.3), (-hl, y1 * 0.95, z1 - 0.3)], (0, 0, roof + 3))
    # lived in: curtains on lines, mattresses, a stove with its pipe out of a window, crates
    for x in (-12.0, 0.0, 12.0):
        tube(g, "Wire", Vector((x, -hw + 0.5, 9.5)), Vector((x, hw - 0.5, 9.5)), 0.03, 3)
        for k in range(6):
            y = -hw + 0.8 + k * 1.4
            T.obox(g, "Curtain" if (k + int(x)) % 3 else "Curtain2", Vector((x, y, 6.0)), Vector((0.05, 0, 0)), Vector((0, 0.7, 0)), Vector((0, 0, 3.4)))
    for x in (-18.0, -6.0, 6.0, 18.0):
        blk(g, "Mattress", x - 3, x + 3, -hw + 0.6, -hw + 3.0, floor + 0.04, floor + 0.6, yaw=rng.uniform(-0.05, 0.05))
        blk(g, "Blanket", x - 2.6, x + 1.0, -hw + 0.8, -hw + 2.8, floor + 0.6, floor + 0.75, yaw=rng.uniform(-0.2, 0.2))
    B.tube(g, "Steel", (16, 3.4, floor), (16, 3.4, floor + 2.6), 0.8, 0.8, 10)
    tube(g, "Steel", Vector((16, 3.4, floor + 2.6)), Vector((16, 4.9, 8.3)), 0.15, 6)
    for x, y in ((-20.0, 3.4), (8.0, 3.6), (9.6, 3.2)):
        blk(g, "Crate", x - 0.9, x + 0.9, y - 0.8, y + 0.8, floor, floor + 1.4, yaw=rng.uniform(0, 1))


# ------------------------------------------------------------------ the stalls

def stall_base(g):
    """HubService's stall: 16 wide, the back at +3.2, the counter at -2.6 (front -y), the roof at
    10.4 sloping down to the front; origin at the stall's floor centre."""
    plank_wall(g, "Plank", (-8, 3.2), (8, 3.2), 0, 11, out=(0, 1, 0))
    for s in (-1, 1):
        plank_wall(g, "Plank", (s * 8, -3.4), (s * 8, 3.4), 0, 10, out=(s, 0, 0))
        tube(g, "Timber", Vector((s * 7.6, -3.4, 0)), Vector((s * 7.6, -3.4, 9.6)), 0.3, 6)
    # the counter: planks on a frame, a tin top
    plank_wall(g, "Plank", (-7, -3.4), (7, -3.4), 0, 3.4, width=0.5, out=(0, -1, 0))
    blk(g, "TinTop", -7.2, 7.2, -3.7, -1.5, 3.4, 3.7)
    blk(g, "Plank", -7, 7, -2.2, -1.6, 0, 3.4)
    # the roof: tin sheets on rafters, sloping to the front
    for x in (-8.2, 0, 8.2):
        tube(g, "Timber", Vector((x, 4.2, 11.2)), Vector((x, -4.8, 9.6)), 0.18, 6)
    for k in range(6):
        x0 = -8.75 + k * 2.92
        sheet_o = Vector((x0, 4.2, 11.3))
        corrugated(g, "Tin", sheet_o, (1, 0, 0), Vector((0, -9.0, -1.6)), 3.1, 9.14, rust=0.35)
    # shelves behind the counter
    for row in range(2):
        z = 4.5 + row * 2.6
        blk(g, "Plank", -6, 6, 1.4, 3.0, z - 0.15, z + 0.15)
        for x in (-6, 6):
            blk(g, "Timber", x - 0.1, x + 0.1, 2.9, 3.1, 0, 9.6)


def goods(g, kind):
    for row in range(2):
        z = 4.65 + row * 2.6
        x = -5.6
        while x < 5.4:
            if kind == "supplies":
                pick = rng.random()
                if pick < 0.35:  # filters: short canisters
                    B.tube(g, "Olive", (x + 0.35, 2.2, z), (x + 0.35, 2.2, z + 0.9), 0.32, 0.32, 8)
                    x += 0.8
                elif pick < 0.6:  # medkits
                    blk(g, "White", x, x + 1.2, 1.7, 2.7, z, z + 0.8)
                    blk(g, "Red", x + 0.45, x + 0.75, 1.68, 1.7, z + 0.2, z + 0.6)
                    x += 1.4
                else:  # ammo boxes
                    blk(g, "Olive", x, x + 1.0, 1.8, 2.6, z, z + 0.6)
                    blk(g, "Olive", x + 0.1, x + 0.9, 1.9, 2.5, z + 0.6, z + 1.1)
                    x += 1.2
            elif kind == "fence":
                pick = rng.random()
                if pick < 0.3:
                    B.tube(g, "Rust", (x + 0.3, 2.2, z), (x + 0.3, 2.2, z + 1.0), 0.3, 0.3, 8)
                    x += 0.8
                elif pick < 0.6:
                    blk(g, "Cardboard", x, x + 1.4, 1.6, 2.8, z, z + rng.uniform(0.6, 1.4), yaw=rng.uniform(-0.2, 0.2))
                    x += 1.6
                else:
                    blk(g, "Radio", x, x + 1.2, 1.8, 2.6, z, z + 0.8)
                    x += 1.4
            elif kind == "repairs":
                pick = rng.random()
                if pick < 0.4:
                    blk(g, "Radio", x, x + 1.3, 1.7, 2.7, z, z + 0.9)
                    blk(g, "Dark", x + 0.2, x + 0.7, 1.68, 1.7, z + 0.25, z + 0.65)
                    x += 1.5
                else:
                    B.tube(g, "Wire", (x + 0.4, 2.2, z + 0.4), (x + 0.4, 2.2, z + 0.7), 0.4, 0.4, 10)
                    x += 1.0
            else:  # guns: magazines and boxes on the shelves
                blk(g, "Dark", x, x + 0.4, 1.9, 2.5, z, z + 0.9, yaw=0.1)
                blk(g, "Olive", x + 0.5, x + 1.5, 1.8, 2.6, z, z + 0.5)
                x += 1.8
    if kind == "guns":
        # a rack of long guns on the back wall: stocks, receivers, barrels
        for k in range(6):
            x = -5 + k * 2
            tube(g, "Wood", Vector((x, 2.95, 1.0)), Vector((x + 0.1, 2.95, 2.6)), 0.18, 6)
            blk(g, "Dark", x - 0.15, x + 0.25, 2.8, 3.05, 2.6, 4.2)
            tube(g, "Dark", Vector((x + 0.05, 2.9, 4.2)), Vector((x + 0.05, 2.9, 5.6)), 0.06, 5)
        blk(g, "Steel", -3, 3, -3.5, -2.2, 3.7, 3.9)
        blk(g, "Dark", -1.2, 0.6, -3.2, -2.5, 3.9, 4.3)  # a receiver on the counter
    if kind == "fence":
        # scales and a ledger on the counter, junk piled by it
        tube(g, "Steel", Vector((-3, -2.6, 3.7)), Vector((-3, -2.6, 5.2)), 0.06, 4)
        tube(g, "Steel", Vector((-4.2, -2.6, 5.2)), Vector((-1.8, -2.6, 5.2)), 0.05, 4)
        for x in (-4.2, -1.8):
            B.tube(g, "Brass", (x, -2.6, 4.3), (x, -2.6, 4.4), 0.5, 0.4, 10)
        blk(g, "Ledger", 1, 2.6, -3.2, -2.2, 3.7, 3.9, yaw=0.15)
        for _ in range(8):
            x, y = rng.uniform(-7.5, -5.5), rng.uniform(-6, -4)
            blk(g, rng.choice(["Rust", "Cardboard", "Steel"]), x - 0.6, x + 0.6, y - 0.5, y + 0.5, 0, rng.uniform(0.6, 1.4), yaw=rng.uniform(0, 3))
    if kind == "repairs":
        # a generator by the counter and coils of wire
        blk(g, "Hazard", 6.0, 8.0, -6.5, -4.5, 0, 1.8)
        B.tube(g, "Dark", (7.0, -5.5, 1.8), (7.0, -5.5, 2.2), 0.5, 0.5, 8)
        for x in (-2, 1):
            B.tube(g, "Wire", (x, -2.8, 3.7), (x, -2.8, 4.0), 0.5, 0.5, 10)
    if kind == "supplies":
        for k in range(3):
            B.tube(g, "Olive", (-4 + k * 1.0, -2.8, 3.7), (-4 + k * 1.0, -2.8, 4.6), 0.32, 0.32, 8)


def stall(g, kind):
    stall_base(g)
    goods(g, kind)


# ------------------------------------------------------------------ the south platform

def stash_locker(g):
    """2.4 x 7 x 2.4, its door to -y."""
    blk(g, "Locker", -1.2, 1.2, -1.0, 1.2, 0, 7)
    blk(g, "Locker", -1.1, 1.1, -1.2, -1.0, 0.2, 6.8)
    for z in (5.6, 5.9, 6.2):
        blk(g, "Dark", -0.6, 0.6, -1.22, -1.2, z, z + 0.12)
    blk(g, "Steel", 0.7, 0.85, -1.3, -1.2, 3.0, 4.0)
    blk(g, "Stencil", -0.7, 0.7, -1.22, -1.21, 4.4, 5.0)


def wardrobe(g):
    blk(g, "Wood", -2.5, 2.5, -1.0, 1.2, 0, 8)
    blk(g, "WoodDark", -2.6, 2.6, -1.1, 1.3, 7.8, 8.2)
    for s in (-1, 1):
        blk(g, "Wood", s * 0.05 if s > 0 else -2.35, 2.35 if s > 0 else -0.05, -1.25, -1.0, 0.4, 7.6)
    blk(g, "Mirror", 0.4, 2.0, -1.27, -1.25, 2.6, 7.0)
    for x in (-0.3, 0.3):
        blk(g, "Brass", x - 0.08, x + 0.08, -1.35, -1.25, 3.8, 4.2)
    # a coat hung on the outside
    T.obox(g, "Cloth", Vector((-1.4, -1.5, 5.2)), Vector((0.7, 0, 0)), Vector((0, 0.25, 0)), Vector((0, 0, 1.6)))


def workbench(g):
    """6 x 3.2 x 2.6: a scarred top, a press and a vice, tools (front -y)."""
    blk(g, "WoodDark", -3, 3, -1.3, 1.3, 2.9, 3.2)
    for x in (-2.7, 2.7):
        for y in (-1.0, 1.0):
            blk(g, "Wood", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0, 2.9)
    blk(g, "Wood", -2.7, 2.7, -1.0, 1.0, 0.6, 0.8)
    blk(g, "Steel", 1.6, 2.4, -0.9, -0.1, 3.2, 3.9)  # the vice
    blk(g, "Steel", 1.8, 2.2, -1.3, -0.9, 3.4, 3.7)
    blk(g, "Steel", -2.6, -1.4, -0.4, 0.6, 3.2, 3.5)  # the press
    tube(g, "Steel", Vector((-2.0, 0.1, 3.5)), Vector((-2.0, 0.1, 5.4)), 0.12, 6)
    tube(g, "Steel", Vector((-2.8, 0.1, 5.4)), Vector((-1.2, 0.1, 5.4)), 0.08, 6)
    for k in range(4):
        x = -0.8 + k * 0.5
        blk(g, "Steel", x - 0.05, x + 0.05, -0.8, 0.4, 3.2, 3.26, yaw=rng.uniform(-0.3, 0.3))
    blk(g, "Board", -2.8, 2.8, 1.3, 1.4, 3.6, 6.4)  # a tool board behind it
    for k in range(6):
        x = -2.3 + k * 0.9
        blk(g, "Steel", x - 0.08, x + 0.08, 1.2, 1.3, 4.2, 5.6)


def fire_drum(g):
    B.tube(g, "Rust", (0, 0, 0), (0, 0, 3.0), 1.1, 1.1, 14)
    for z in (0.9, 2.1):
        B.tube(g, "Steel", (0, 0, z), (0, 0, z + 0.1), 1.14, 1.14, 14)
    for k in range(6):
        a = k * math.tau / 6
        blk(g, "Ember", math.cos(a) * 1.1 - 0.15, math.cos(a) * 1.1 + 0.15, math.sin(a) * 1.1 - 0.15, math.sin(a) * 1.1 + 0.15, 0.6, 0.9)
    for k in range(4):
        blk(g, "Steel", -1.2, 1.2, -0.04 + (k - 1.5) * 0.4, 0.04 + (k - 1.5) * 0.4, 3.0, 3.06)
    B.tube(g, "Ember", (0, 0, 2.6), (0, 0, 2.7), 0.95, 0.95, 12)


# ------------------------------------------------------------------ lived-in corners

def medic_corner(g):
    """Behind the medic (front -y): two cots, a shelf of bottles, a still."""
    for x in (-5.0, 5.0):
        blk(g, "Canvas", x - 1.4, x + 1.4, -1.5, 3.5, 1.6, 1.75)
        for xx in (x - 1.3, x + 1.3):
            for yy in (-1.4, 3.4):
                tube(g, "Steel", Vector((xx, yy, 0)), Vector((xx, yy, 1.6)), 0.05, 4)
        blk(g, "Blanket", x - 1.2, x + 1.2, 1.0, 3.2, 1.75, 1.9)
    blk(g, "Plank", -2, 2, 2.4, 3.4, 0, 0.2)
    for z in (1.4, 3.0, 4.6):
        blk(g, "Plank", -2, 2, 2.4, 3.4, z, z + 0.15)
        for k in range(7):
            x = -1.7 + k * 0.55
            B.tube(g, rng.choice(["Bottle", "Bottle2", "White"]), (x, 2.9, z + 0.15), (x, 2.9, z + rng.uniform(0.5, 0.9)), 0.16, 0.16, 6)
    for x in (-2, 2):
        blk(g, "Timber", x - 0.1, x + 0.1, 2.3, 3.5, 0, 5.2)
    # the still: a copper pot on a fire box, a coil, a jug
    blk(g, "Brick", 7.5, 9.5, 0.5, 2.5, 0, 1.2)
    B.tube(g, "Copper", (8.5, 1.5, 1.2), (8.5, 1.5, 3.2), 0.9, 0.7, 12)
    tube(g, "Copper", Vector((8.5, 1.5, 3.2)), Vector((8.5, 1.5, 4.0)), 0.12, 6)
    tube(g, "Copper", Vector((8.5, 1.5, 4.0)), Vector((10.2, 1.5, 3.4)), 0.1, 6)
    for k in range(5):
        a0 = k * 1.2
        tube(g, "Copper", Vector((10.4 + math.cos(a0) * 0.4, 1.5 + math.sin(a0) * 0.4, 3.2 - k * 0.4)), Vector((10.4 + math.cos(a0 + 1.2) * 0.4, 1.5 + math.sin(a0 + 1.2) * 0.4, 3.0 - k * 0.4)), 0.07, 4)
    B.tube(g, "Bottle", (10.4, 1.5, 0), (10.4, 1.5, 1.0), 0.4, 0.3, 8)


def warden_desk(g):
    """The warden's desk by the west end (front -y): maps, a lamp, a chair, a map board behind."""
    blk(g, "WoodDark", -3, 3, -1.4, 1.4, 2.6, 2.9)
    for x in (-2.7, 2.7):
        blk(g, "Wood", x - 0.25, x + 0.25, -1.2, 1.2, 0, 2.6)
    blk(g, "Map", -2.4, 0.6, -1.1, 0.9, 2.9, 2.92, yaw=0.08)
    blk(g, "Paper", 0.8, 2.2, -0.8, 0.4, 2.9, 2.93, yaw=-0.2)
    tube(g, "Steel", Vector((2.3, 0.9, 2.9)), Vector((2.3, 0.9, 4.0)), 0.05, 4)
    tube(g, "Steel", Vector((2.3, 0.9, 4.0)), Vector((1.8, 0.4, 4.2)), 0.05, 4)
    B.tube(g, "Steel", (1.8, 0.4, 4.25), (1.8, 0.4, 3.8), 0.15, 0.4, 8)
    blk(g, "Wood", -0.7, 0.7, 2.0, 3.2, 0, 1.6)
    blk(g, "Wood", -0.7, 0.7, 3.0, 3.2, 1.6, 3.6)
    blk(g, "Board", -4, 4, 4.0, 4.2, 3, 8)
    blk(g, "Map", -3.6, 3.6, 3.95, 4.0, 3.4, 7.6)
    for _ in range(6):
        x, z = rng.uniform(-3.4, 3.4), rng.uniform(3.6, 7.4)
        blk(g, "Red", x - 0.08, x + 0.08, 3.9, 3.95, z - 0.08, z + 0.08)


def kitchen(g):
    """A cooking stand (front -y): a grill on a drum, pots, a table, shelves of tins."""
    B.tube(g, "Rust", (-2, 0, 0), (-2, 0, 2.4), 1.1, 1.1, 12)
    blk(g, "Steel", -3.4, -0.6, -1.4, 1.4, 2.4, 2.5)
    for x, r in ((-2.6, 0.6), (-1.3, 0.5)):
        B.tube(g, "Steel", (x, 0, 2.5), (x, 0, 3.4), r, r, 10)
    blk(g, "Ember", -2.8, -1.2, -0.6, 0.6, 1.9, 2.3)
    blk(g, "Wood", 0.5, 4.5, -1.2, 1.2, 2.6, 2.8)
    for x in (0.7, 4.3):
        blk(g, "Wood", x - 0.15, x + 0.15, -1.0, 1.0, 0, 2.6)
    for k in range(5):
        B.tube(g, "Steel", (1 + k * 0.7, 0.2, 2.8), (1 + k * 0.7, 0.2, 3.2), 0.25, 0.25, 8)
    blk(g, "Plank", -3.5, 4.5, 2.2, 3.0, 4.6, 4.75)
    for k in range(10):
        x = -3.2 + k * 0.8
        B.tube(g, "Steel", (x, 2.6, 4.75), (x, 2.6, 5.3), 0.25, 0.25, 8)
    for x in (-3.4, 4.4):
        blk(g, "Timber", x - 0.1, x + 0.1, 2.5, 2.7, 0, 5.0)


def drawing_board(g):
    """A board on the wall with children's drawings pinned up (front -y)."""
    blk(g, "Board", -3, 3, 0, 0.15, 3, 7)
    colours = ["DrawA", "DrawB", "DrawC", "Paper"]
    for k in range(9):
        x = -2.4 + (k % 3) * 2.0
        z = 3.5 + (k // 3) * 1.25
        yaw = rng.uniform(-0.12, 0.12)
        blk(g, "Paper", x - 0.7, x + 0.7, -0.03, 0, z, z + 1.0, yaw=yaw)
        # crayon marks: a sun, a house, figures
        blk(g, colours[k % 3], x - 0.4, x - 0.1, -0.05, -0.03, z + 0.55, z + 0.85)
        blk(g, colours[(k + 1) % 3], x - 0.1, x + 0.5, -0.05, -0.03, z + 0.15, z + 0.5)


def laundry(g):
    """A line 16 long between two columns at 9, washing pegged on it."""
    tube(g, "Wire", Vector((-8, 0, 9)), Vector((8, 0, 8.6)), 0.03, 3)
    x = -7.0
    while x < 7:
        w = rng.uniform(0.8, 1.6)
        h = rng.uniform(1.0, 2.4)
        z = 9 - (x + 8) / 16 * 0.4
        T.obox(g, rng.choice(["Cloth", "Cloth2", "Cloth3", "Blanket"]), Vector((x + w / 2, 0, z - h / 2)), Vector((w / 2, 0, 0)), Vector((0, 0.03, 0)), Vector((0, 0, h / 2)))
        x += w + rng.uniform(0.3, 1.0)


def bedroll(g):
    blk(g, "Blanket", -3, 3, -1.3, 1.3, 0, 0.35)
    tube(g, "Blanket2", Vector((-2.9, -1.2, 0.5)), Vector((-2.9, 1.2, 0.5)), 0.5, 10)
    blk(g, "Cloth", 2.0, 2.9, -0.9, 0.9, 0.35, 0.7)
    blk(g, "Cardboard", 3.2, 4.2, 0.2, 1.2, 0, 0.9)
    B.tube(g, "Steel", (3.6, -0.6, 0), (3.6, -0.6, 0.5), 0.25, 0.25, 8)


def tarp_tent(g):
    """A tarp over a ridge line between two poles, pegged out (front -y)."""
    for x in (-5, 5):
        tube(g, "Timber", Vector((x, 0, 0)), Vector((x, 0, 6)), 0.15, 6)
    tube(g, "Wire", Vector((-6, 0, 6)), Vector((6, 0, 6)), 0.04, 3)
    for s in (-1, 1):
        quad(g, "Tarp", [(-5.5, 0, 6), (5.5, 0, 6), (5.5, s * 5.0, 0.4), (-5.5, s * 5.0, 0.4)], (0, 0, 0))
        quad(g, "Tarp", [(-5.5, 0, 6), (5.5, 0, 6), (5.5, s * 5.0, 0.4), (-5.5, s * 5.0, 0.4)], (0, s * 20, 20))
    blk(g, "Blanket", -2, 3, 1, 3.6, 0, 0.3)
    blk(g, "Cardboard", -4, -2.5, 1.2, 2.6, 0, 1.0)


# ------------------------------------------------------------------ Haven, on the surface

def scrap_wall(g):
    """26 along x, 10 tall, centred on the greybox wall (2 thick at y 0); the outside is -y."""
    for x in (-13, -6.5, 0, 6.5, 13):
        tube(g, "Timber", Vector((x, -1.4, 0)), Vector((x + rng.uniform(-0.2, 0.2), -1.4, 11)), 0.3, 6)
        tube(g, "Timber", Vector((x, 1.4, 0)), Vector((x, 1.4, 10.4)), 0.25, 6)
    for side, y in ((-1, -1.2), (1, 1.2)):
        x = -13.0
        while x < 13:
            w = rng.uniform(2.4, 3.4)
            h0 = rng.uniform(0.2, 1.4)
            h1 = rng.uniform(8.6, 10.2)
            mat = rng.choice(["Tin", "Tin", "TinBlue", "TinRed"]) if side < 0 else "Tin"
            o = Vector((x, y, h0))
            if side < 0:
                corrugated(g, mat, o + Vector((min(w, 13 - x), 0, 0)), (-1, 0, 0), (0, 0, 1), min(w, 13 - x), h1 - h0, rust=0.4)
            else:
                corrugated(g, mat, o, (1, 0, 0), (0, 0, 1), min(w, 13 - x), h1 - h0, rust=0.3)
            x += w - 0.3
    for z in (2.5, 7.5):
        tube(g, "Timber", Vector((-13, -1.6, z)), Vector((13, -1.6, z)), 0.18, 6)
    for row in range(3):
        x = -13 + (0.75 if row % 2 else 0)
        while x < 12.4:
            B.block(g, "Sandbag", (x + 0.8, -2.4, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.08, 0.08))
            x += 1.7
    n = 60
    prev = None
    for i in range(n + 1):
        f = i / n
        a = f * 16 * math.tau
        p = Vector((-13 + f * 26, -1.4 + math.cos(a) * 0.45, 11.0 + math.sin(a) * 0.45))
        if prev is not None:
            tube(g, "Wire", prev, p, 0.03, 3)
        prev = p


def haven_gate(g):
    """A frame over a 24-wide gap in the compound wall (the outside -y): two heavy posts, a beam
    with a board and a lamp, a leaf of scrap swung open inside."""
    for x in (-12.6, 12.6):
        blk(g, "Timber", x - 0.7, x + 0.7, -0.7, 0.7, 0, 14)
        for row in range(4):
            B.block(g, "Sandbag", (x + (1.6 if x > 0 else -1.6), -1.8, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.1, 0.1))
    blk(g, "Timber", -13.4, 13.4, -0.6, 0.6, 13, 14.4)
    blk(g, "Board", -6, 6, -0.75, -0.6, 10.6, 12.8)
    tube(g, "Steel", Vector((0, -0.6, 13)), Vector((0, -2.2, 12.6)), 0.08, 4)
    blk(g, "Lamp", -0.4, 0.4, -2.6, -1.8, 11.9, 12.5)
    # a gate leaf of scrap swung back inside
    o = Vector((11.8, 1.0, 0.4))
    corrugated(g, "Tin", o, Vector((-0.3, 1, 0)), (0, 0, 1), 10, 8.5, rust=0.4)
    for z in (1.0, 4.6, 8.2):
        tube(g, "Timber", o + Vector((0, 0, z)), o + Vector((-0.3, 1, 0)).normalized() * 10 + Vector((0, 0, z)), 0.15, 6)


def hatch_house(g):
    """A tin shed over the hatch, open to -y: three walls, a roof, a lamp, a board."""
    w, d, h = 5.0, 4.5, 8.0
    for x0, x1, y0, y1 in ((-w, w, d - 0.2, d), (-w, -w + 0.2, -d, d), (w - 0.2, w, -d, d)):
        blk(g, "Timber", x0, x1, y0, y1, 0, 0.3)
    for x in (-w, w):
        for y in (-d, d):
            tube(g, "Timber", Vector((x, y, 0)), Vector((x, y, h + 0.4)), 0.2, 6)
    corrugated(g, "Tin", (-w, d, 0.3), (1, 0, 0), (0, 0, 1), 2 * w, h - 0.3, rust=0.35)
    corrugated(g, "TinBlue", (-w, -d, 0.3), (0, 1, 0), (0, 0, 1), 2 * d, h - 0.3, rust=0.3)
    corrugated(g, "Tin", (w, d, 0.3), (0, -1, 0), (0, 0, 1), 2 * d, h - 0.3, rust=0.35)
    corrugated(g, "Tin", (-w - 0.6, d + 0.6, h + 0.6), (1, 0, 0), Vector((0, -2 * d - 1.6, -1.2)), 2 * w + 1.2, 2 * d + 1.8, rust=0.3)
    blk(g, "Board", -3, 3, -d - 0.15, -d + 0.05, h - 1.6, h - 0.2)
    tube(g, "Steel", Vector((0, -d, h - 0.2)), Vector((0, -d - 1.2, h - 0.4)), 0.06, 4)
    blk(g, "Lamp", -0.3, 0.3, -d - 1.5, -d - 0.9, h - 1.0, h - 0.4)
    for row in range(2):
        for s in (-1, 1):
            B.block(g, "Sandbag", (s * (w - 1.2), -d - 1.0, row * 0.9 + 0.45), (1.6, 1.0, 0.86), yaw=rng.uniform(-0.1, 0.1))


def lamp_post(g):
    tube(g, "Timber", Vector((0, 0, 0)), Vector((0, 0, 11)), 0.25, 6)
    tube(g, "Timber", Vector((0, 0, 10.2)), Vector((0, -2.2, 10.6)), 0.12, 6)
    tube(g, "Wire", Vector((0, -2.2, 10.6)), Vector((0, -2.2, 9.6)), 0.03, 3)
    B.tube(g, "Steel", (0, -2.2, 9.7), (0, -2.2, 9.3), 0.15, 0.55, 8)
    blk(g, "Lamp", -0.2, 0.2, -2.4, -2.0, 9.0, 9.35)


PIECES = {
    "Hall": hall, "Barricade": barricade, "Stairwell": stairwell, "TrainCar": train_car,
    "StallSupplies": lambda g: stall(g, "supplies"), "StallGuns": lambda g: stall(g, "guns"),
    "StallFence": lambda g: stall(g, "fence"), "StallRepairs": lambda g: stall(g, "repairs"),
    "StashLocker": stash_locker, "Wardrobe": wardrobe, "Workbench": workbench, "FireDrum": fire_drum,
    "MedicCorner": medic_corner, "WardenDesk": warden_desk, "Kitchen": kitchen, "DrawingBoard": drawing_board,
    "Laundry": laundry, "Bedroll": bedroll, "TarpTent": tarp_tent,
    "ScrapWall": scrap_wall, "HavenGate": haven_gate, "HatchHouse": hatch_house, "LampPost": lamp_post,
}


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj)
    B.meshes.clear()
    for name, fn in PIECES.items():
        fn(name)
    B.block("Origin", "Marker", (0, 0, 0), (0.2, 0.2, 0.2))
    import build_houses as Hs

    objs = Hs.build_meshes()
    tris = {}
    for name, obj in objs.items():
        asset = name.rsplit("_", 1)[0].rstrip("0123456789")
        tris[asset] = tris.get(asset, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    out = os.path.join(ROOT, "assets", "export", "Hub_Kit.fbx")
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="AUTO")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets", "blender", "Hub_Kit.blend"))
    print("BUILD_RESULT", {"tris": tris, "meshes": len(objs)})


if __name__ == "__main__":
    main()
