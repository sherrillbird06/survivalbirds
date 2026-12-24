"""The whole job-1 log terrace (docs/log-house-prompt.md Part 2; SHEET: LOG TERRACE HOUSE).

Two units of build_houses.py's TownTerrace (17 x 22 each, w 8.5, d 11) on a blind party wall at x = 0,
two storeys (g0 1.6, storey 10.4), the job-1 openings from build_town.py House.openings(), the
windows 3.0 x 6.6 (owner's call 2026-12-17, round 3) centred on the same bays at the same sill.

World axes: x along the street (front wall at y = -11 faces -y), z up, 1 unit = 1 stud. Unit 0 is
x -17..0, unit 1 is x 0..17.

A "face frame" is the test piece's frame: x along the wall from the face's origin, y into the wall
(the wall face is y = 0, outside is -y), z up. Anything built in it is placed with face_matrix().
The window kit (surround variants, frames, glass variants) is built once in the test piece's
window position and every window is an instance of it (one MeshId each in Studio).
"""

import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from . import build as BD
from . import geo
from . import layout as L
from . import logs as LG

UW, UD = 8.5, 11.0
G0, STOREY, STOREYS = 1.6, 10.4, 2
TOP = G0 + STOREY * STOREYS  # 22.4: the interior's wall top (ceiling at 22.2)
DX = (-UW, UW)
# the upper windows' crowns reach 24.42; the soffit sits 1.2 over them so the brackets clear
SOFFIT = 25.6
LOG_TOP = SOFFIT + 1.0
EAVE_FRONT, EAVE_BACK = 2.8, 2.0
VO = 1.85
KX, KZ = L.WIN_X, L.WIN_Z0  # the kit window's opening: centre x, bottom z (face frame)
KIT_STEP = 12.0  # kit variants sit this far apart along x so their bakes don't overlap
KIT_BASE = 200.0  # and well clear of the house, so its walls don't shade their bakes

# what makes the two units different (SHEET: THE TERRACE UNITS; at least 6 of the list)
UNITS = [
    dict(moss=2, sag_course=None, tint=(1.0, 1.0, 1.0), pipe="whole", door=85.0, door_drop=0.0, canopy=None,
         chimney="whole", roof_hole=True, lifted=True, aerial=False, vent=False, broken_bays=(6, 31), glass_bias=0,
         gable_gap=6),
    dict(moss=3, sag_course=8, tint=(0.66, 0.77, 0.84), pipe="broken", door=72.0, door_drop=4.0, canopy=None,
         chimney="broken", roof_hole=False, lifted=False, aerial=True, vent=True, broken_bays=(3, 14, 15, 27), glass_bias=1,
         gable_gap=None),
]
DIFFS = [
    ("roof", "unit 0: a rust hole over the front bedroom and the eave-corner sheet lifted by wind; unit 1: intact iron, a bent aerial on its ridge"),
    ("surround paint", "unit 0: the photo's cream; unit 1: faded blue (SurfaceAppearance.Color 0.66 0.77 0.84)"),
    ("windows out of true", "every window rolls 0.35-1.1 degrees in the wall and leans out at the top; unit 1's 1.4x more, over its sagging course"),
    ("fallen trim", "unit 1: the lost apron and boards lie split in the soil under their window"),
    ("surround damage", "unit 0: one crest split and fallen; unit 1: one apron and pendant gone"),
    ("glass", "unit 1 has more boarded and missing panes (variant mix per window, listed in placements.json)"),
    ("moss", "unit 0: 2 wet mossy bottom courses; unit 1: 3"),
    ("sagging course", "unit 1: front course 8 sags 0.14 mid-length where the log under it has rotted"),
    ("downpipe", "unit 0: whole; unit 1: broken off at 5.5 studs, the lower length lying in the soil"),
    ("door", "unit 0: open 85 degrees; unit 1: hanging off its top hinge, open 72 degrees and dropped 4 degrees"),
    ("porch steps", "unit 0: three steps, worn; unit 1: the top step cracked through and its outer half sunk 4 degrees"),
    ("chimney", "unit 0: whole; unit 1: top courses fallen, one corner open"),
    ("valance", "unit 0: 2 bays broken; unit 1: 4 bays broken"),
    ("gable", "unit 0: one gable board missing; unit 1: a louvred attic vent"),
]
WEAR = [
    ("log walls, south (front) faces, upper courses", "sun and rain faces", "silver-grey (clean strips, silver 0.85)"),
    ("logs under the eaves, top 2 courses", "sheltered by the deep eave", "browner, less grey (sheltered strips)"),
    ("bottom 2-3 courses all round", "splash zone to about 3 studs, more on unit 1 and the north side", "dark, wet, moss in the joints (wet strips)"),
    ("lowest north course, unit 0's left half", "north, never dries", "rot strip"),
    ("course under each window", "rain off the sill", "a darker streak below the sill (sill strips at the window's u)"),
    ("tow in the joints", "old caulking", "dark, fuller in places, loose strands near the door"),
    ("casing boards", "rain off the cap, splash at the foot", "streaks down from the cap, soil and flaking at the foot, one board pulled loose by frost"),
    ("surround paint", "weather side and horizontal tops", "flaking to grey wood on tops, edges and the apron where rain sits"),
    ("roof iron", "seams, laps, the eave edge, round the chimneys", "rust worst at seams and the drip edge; the lifted sheet rusted through"),
    ("roof hole, unit 0 front slope", "where the lifted sheet let water in for years", "iron rusted through, deck boards rotted and broken"),
    ("bedroom ceiling under the hole, unit 0", "water through the attic", "brown ring stain and black mould on the ceiling, wet dark boards on the floor under it"),
    ("glass", "stones, frost, a sagging sash", "cracks from the lower corner, panes missing with shards in the putty, boards nailed over"),
    ("plinth", "ground water and splash", "plaster washed off the top, damp dark band low, soil banked against it"),
    ("downpipe, unit 1", "ice in the pipe", "split and broken off, the lower length lying in the soil"),
    ("chimney, unit 1", "frost in the mortar", "top courses fallen, render cracked off"),
]


# ------------------------------------------------------------------ layout
def openings(side, width):
    """(u0, u1, v0, v1, kind) per opening on a face: build_town.py House.openings() with the window
    3.0 x 6.6 on the same bay centres and sill."""
    out = []
    w, h = L.WIN_W, L.WIN_H
    if side in ("S", "N"):
        # outer bays 0.8 studs further out than build_town's quarters: the door's casing reaches 2.8
        # from its centre and a carved surround 2.3 from its own, so at the quarters they overlapped
        cols = [width * f for f in (0.18, 0.4, 0.6, 0.82)] if width > 26 else [width * 0.203, width * 0.5, width * 0.797]
    else:
        cols = [width * f for f in (0.3, 0.7)]
    for floor in range(STOREYS):
        base = G0 + STOREY * floor
        for k, cx in enumerate(cols):
            # whole-house review: a carved surround is 4.6 studs wide and the bays 4.25 apart, so three
            # windows ran together under one frame. As in the photo, every window keeps its own
            # surround: the middle bay is the front door below and blank wall above it; at the back
            # the door bay below, and only the outer bays carry windows
            if len(cols) == 3 and k == 1 and not (side == "S" and floor == 0):
                continue
            if side == "S" and floor == 0 and k == len(cols) // 2:
                out.append((cx - 2.1, cx + 2.1, base, base + 8.0, "door"))
                continue
            if side == "N" and floor == 0 and k == 0:
                out.append((cx - 1.9, cx + 1.9, base, base + 7.8, "door"))
                continue
            out.append((cx - w / 2, cx + w / 2, base + 2.6, base + 2.6 + h, "window"))
    return out


def faces():
    """The visible log walls: each unit's front (S), back (N) and outer gable (the party walls are
    blind and inside)."""
    out = []
    for k, dx in enumerate(DX):
        w, d = UW, UD
        out.append(dict(unit=k, side="S", origin=(-w + dx, -d, 0.0), along=(1.0, 0.0, 0.0), out=(0.0, -1.0, 0.0), length=2 * w))
        out.append(dict(unit=k, side="N", origin=(w + dx, d, 0.0), along=(-1.0, 0.0, 0.0), out=(0.0, 1.0, 0.0), length=2 * w))
        if k == 0:
            out.append(dict(unit=k, side="W", origin=(-w + dx, d, 0.0), along=(0.0, -1.0, 0.0), out=(-1.0, 0.0, 0.0), length=2 * d))
        else:
            out.append(dict(unit=k, side="E", origin=(w + dx, -d, 0.0), along=(0.0, 1.0, 0.0), out=(1.0, 0.0, 0.0), length=2 * d))
    for f in out:
        f["openings"] = openings(f["side"], f["length"])
        f["z0"] = L.BEAM_TOP_FRONT if f["side"] in ("S", "N") else L.BEAM_TOP_SIDE
        f["id"] = f"U{f['unit']}{f['side']}"
    return out


def face_matrix(face):
    a = Vector(face["along"])
    n = Vector(face["out"])
    m = Matrix.Identity(4)
    m.col[0][:3] = a
    m.col[1][:3] = -n
    m.col[2][:3] = (0.0, 0.0, 1.0)
    return Matrix.Translation(Vector(face["origin"])) @ m


def kit_matrix(face, uc, v0, kx=0.0):
    """Kit space (the test piece's window at KX + kx, bottom KZ) -> this opening."""
    return face_matrix(face) @ Matrix.Translation((uc, 0.0, v0)) @ Matrix.Translation((-(KX + kx), 0.0, -KZ))


def corner_matrix(x, y, quarter_turns):
    return Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(quarter_turns * math.pi / 2, 4, "Z")


def bake_xf(ob, m):
    """Apply the object's transform, then m, into its mesh; mirror-safe."""
    if ob.modifiers:
        geo.apply_modifiers(ob)
    geo.apply_transform(ob)
    ob.data.transform(m)
    if m.determinant() < 0:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
    ob.data.update()
    return ob


# Detail. Owner, 2026-12-17: build first at full detail, trim once later only if it is slow (the
# only performance rule: 60 fps on a mid-range PC). FULL is the approved test piece's detail;
# BUDGET is the level that fitted 150,000 triangles (149,947), kept for that later trim pass.
Q_FULL = dict(log_lod={"near": (11, 2.0, True), "mid": (9, 1.3, False), "far": (7, 1.0, False)},
              tow=(0.25, 0.8, 0.8), roof=(6, 0.45, 20, (38, 14)), brackets=(1.3, 10), barge=12, verge=0.6,
              planks=False, ring_override=False, upstairs=("full", "Frames"), plain_lite=False)
Q_BUDGET = dict(log_lod={"near": (7, 1.0, True), "mid": (5, 0.7, False), "far": (5, 0.45, False)},
                tow=(0.5, 1.2, 2.4), roof=(3, 0.9, 10, (19, 7)), brackets=(1.55, 6), barge=6, verge=1.2,
                planks=True, ring_override=True, upstairs=("mid", "Frames_lite"), plain_lite=True)
Q = Q_FULL


def setup_layout(budget=False):
    global Q
    Q = Q_BUDGET if budget else Q_FULL
    if budget:
        # level of detail for a whole house inside 150,000 triangles
        geo.RING_STEP = 2.4
        BD.BOARD_SEGS = 1
        BD.CARVE_TOL = 0.012
        BD.BEAM_SEGS = 2
        BD.VALANCE_PTS = (4, 6, 4)
        BD.VALANCE_BEVEL = 0.0
        BD.CURTAIN_GRID = (18, 6)
        BD.OPENWORK = {}
        BD.TWIST_SEGS = 5
    BD.PLAIN_MIN = Q["plain_lite"]
    L.EAVE_SOFFIT_Z = SOFFIT
    L.EAVE_OVER = EAVE_FRONT
    L.LOG_TOP = LOG_TOP
    L.ZR0 = SOFFIT + L.CORNICE_H + L.TAN * EAVE_FRONT
    L.SIDE_LEN = 2 * UD
    L.FRONT_LEN = 4 * UW


def roof_z_world(y, x=None, sag=None):
    """Top of the roof iron above world y (both slopes), before ridge sag."""
    yl = UD - abs(y)  # distance in from the eave wall face
    return L.ZR0 + L.TAN * yl


# ------------------------------------------------------------------ walls


def zone_of(face, row):
    if face["side"] == "S":
        return "near" if row["z"] < 12.5 else "mid"
    return "far"


def build_walls(seed=17):
    rng = random.Random(seed)
    parts = {}
    tables = {}
    for face in faces():
        u = UNITS[face["unit"]]
        courses = BD.wall_courses(rng, face["z0"], LOG_TOP)
        n = len(courses)
        length = face["length"]
        ops = face["openings"]

        def spans(k, z, d, ops=ops, length=length):
            r = d / 2
            cuts = sorted((a, b) for a, b, v0, v1, _ in ops if z + r * 0.7 > v0 and z - r * 0.7 < v1)
            out, cur, cap = [], 0.0, False
            for a, b in cuts:
                if a - cur > 0.3:
                    out.append((cur, a, cap, True))
                cur, cap = b, True
            if length - cur > 0.3:
                out.append((cur, length, cap, False))
            return out

        wins = [(0.5 * (a + b), v0) for a, b, v0, v1, kind in ops if kind == "window"]

        def strip_of(row, n=n, face=face, u=u, wins=wins):
            k = row["course"]
            wet = u["moss"] + (1 if face["side"] in ("E", "W") else 0)
            if k == 0 and face["side"] == "N" and face["unit"] == 0 and row["u0"] > 8.0:
                return "rot", None
            if k < wet:
                return "wet", None
            if k >= n - 2:
                return "sheltered", None
            for cx, v0 in wins:
                off = LG.SILL_STREAK_AT - (cx - row["u0"])
                if row["u0"] <= cx <= row["u1"] and v0 - 3.0 < row["z"] < v0 and 0.0 <= off <= 28.0 - row["len"]:
                    return "sill", off
            return "clean", None

        rows = LG.log_table(seed * 31 + sum(ord(c) * (i + 1) for i, c in enumerate(face["id"])), face["id"], courses, spans, strip_of)
        if face["side"] == "S" and u["sag_course"] is not None:
            for r in rows:
                if r["course"] == u["sag_course"] and r["len"] > 3.0:
                    r["sag"] = 0.14
        tables[face["id"]] = rows
        for zone in ("near", "mid", "far"):
            segs, rings, cracks = Q["log_lod"][zone]
            zrows = [r for r in rows if zone_of(face, r) == zone]
            if not zrows:
                continue
            b = geo.Builder()
            for r in zrows:
                rr = dict(r) if cracks else dict(r, cracks=[])
                b.add(LG.log_mesh(rr, face["origin"], face["along"], face["out"], rings_per_stud=rings, base_segments=segs))
            b.mat = [0] * len(b.f)
            ob = b.object(f"Logs_{face['id']}_{zone}", [BD.mat("LH_Logs")])
            parts[(face["unit"], face["side"], zone)] = ob
    return parts, tables


def build_beams(rng):
    out = {0: [], 1: []}
    for face in faces():
        ln = face["length"]
        h = face["z0"] - L.PLINTH_TOP
        ob = BD.hewn_beam(f"Beam_{face['id']}", (ln + 0.2, 1.0, h), (ln / 2, 0.5, (L.PLINTH_TOP + face["z0"]) / 2), rng)
        geo.finish(ob)
        geo.apply_transform(ob)
        BD.beam_uv(ob, 6 + rng.randrange(3), rng)
        BD.set_material(ob, "LH_Logs")
        bake_xf(ob, face_matrix(face))
        out[face["unit"]].append(ob)
    return out


def build_tow(tables, seed=5):
    """BD.build_tow for any face: dark fibrous caulking in the joints; full detail with loose strands
    on the front's lower storey, a plain strip elsewhere."""
    rng = random.Random(seed)
    per_unit = {0: geo.Builder(), 1: geo.Builder()}
    fmap = {f["id"]: f for f in faces()}
    for fid, rows in tables.items():
        face = fmap[fid]
        b = per_unit[face["unit"]]
        ox, oy, _ = face["origin"]
        ux, uy, _ = face["along"]
        nx, ny, _ = face["out"]
        by_course = {}
        for r in rows:
            by_course.setdefault(r["course"], []).append(r)
        ks = sorted(by_course)
        for k in ks[:-1]:
            for lo in by_course[k]:
                for hi in by_course[k + 1]:
                    a0, a1 = max(lo["u0"], hi["u0"]), min(lo["u1"], hi["u1"])
                    if a1 - a0 < 0.3:
                        continue
                    near = face["side"] == "S" and lo["z"] < 12.5
                    r1, r2 = lo["d"] / 2, hi["d"] / 2
                    dz = hi["z"] - lo["z"]
                    zi = lo["z"] + (dz * dz + r1 * r1 - r2 * r2) / (2 * dz)
                    front = math.sqrt(max(0.0, r1 * r1 - (zi - lo["z"]) ** 2))
                    depth = r1 - front
                    tu, tv, ts = LG.end_tile(28 + rng.randrange(4))
                    step = Q["tow"][0] if near else (Q["tow"][1] if face["side"] == "S" else Q["tow"][2])
                    n = max(2, int((a1 - a0) / step))
                    prev = None
                    for i in range(n + 1):
                        uu = a0 + (a1 - a0) * i / n
                        fill = 0.5 + 0.5 * math.sin(uu * 1.7 + k * 2.1) * math.sin(uu * 0.63 + k)
                        # whole-house review: no tow could be seen; it sat 0.07 in front of the joint
                        # line, hidden in the V between the logs. The sheet: set back 0.05-0.1 from the
                        # wall face, so it bulges out between the courses, fuller in places
                        h = 0.1 + 0.22 * max(0.0, fill) ** 1.5 + rng.uniform(0, 0.04)
                        back = min(depth - 0.02, 0.1 - 0.05 * fill)
                        px = ox + ux * uu - nx * back
                        py = oy + uy * uu - ny * back
                        top = (px, py, zi + h / 2)
                        bot = (px, py, zi - h / 2)
                        mid = (px + nx * 0.02, py + ny * 0.02, zi)
                        if prev:
                            pt, pm, pb, pu = prev
                            uu0 = tu + ts * ((pu * 0.5) % 1.0) * 0.98
                            uu1 = uu0 + ts * min(0.45, (uu - pu) * 0.5)
                            if near:
                                for (q0, q1, q2, q3), (va, vb) in (((pt, top, mid, pm), (1.0, 0.5)), ((pm, mid, bot, pb), (0.5, 0.0))):
                                    b.poly([q0, q1, q2, q3], [(uu0, tv + ts * va), (uu1, tv + ts * va), (uu1, tv + ts * vb), (uu0, tv + ts * vb)])
                            else:
                                b.poly([pt, top, bot, pb], [(uu0, tv + ts), (uu1, tv + ts), (uu1, tv), (uu0, tv)])
                        prev = (top, mid, bot, uu)
                        if near and rng.random() < 0.2 * (0.4 + fill):
                            ln = rng.uniform(0.1, 0.35)
                            sway = rng.uniform(-0.04, 0.04)
                            w = rng.uniform(0.015, 0.03)
                            p0 = (px - ux * w, py - uy * w, zi)
                            p1 = (px + ux * w, py + uy * w, zi)
                            p2 = (px + ux * sway + nx * 0.05, py + uy * sway + ny * 0.05, zi - ln)
                            b.poly([p0, p1, p2], [(tu + ts * 0.2, tv + ts * 0.8), (tu + ts * 0.3, tv + ts * 0.8), (tu + ts * 0.25, tv + ts * 0.2)])
    out = {}
    for k, b in per_unit.items():
        b.mat = [0] * len(b.f)
        out[k] = b.object(f"Tow_U{k}", [BD.mat("LH_Logs")])
    return out


# ------------------------------------------------------------------ corners, pipes, plinth
def build_debris(rng):
    """What fell off unit 1's front: the apron and one drop of the upstairs window that lost them
    (the no_apron surround), split boards in the weeds under it, half sunk in the soil."""
    out = []
    u = 0.203 * 2 * UW  # unit 1 runs x 0..17; its left bay (openings())
    pieces = [("FallenApron", 3.9, 0.55, 0.08, (u - 0.6, -UD - 1.9, 0.06), (4.0, 1.5, 17.0)),
              ("FallenApronEnd", 0.48, 0.58, 0.2, (u + 1.6, -UD - 1.2, 0.12), (68.0, -6.0, -32.0)),
              ("FallenBoard", 2.3, 0.3, 0.07, (u - 2.1, -UD - 1.4, 0.05), (-3.0, 2.0, 61.0))]
    for name, lx, ly, lz, loc, rot in pieces:
        ob = BD.board(name, -lx / 2, lx / 2, -ly / 2, ly / 2, -lz / 2, lz / 2, rng, noise=0.03, bevel=0.012, segs=1)
        geo.apply_transform(ob)
        ob.matrix_world = Matrix.Translation(loc) @ Euler(tuple(math.radians(a) for a in rot), "XYZ").to_matrix().to_4x4()
        geo.apply_transform(ob)
        out.append(ob)
    return out


def build_casings(rng):
    """Boarded corners at the four outer corners (the test piece's casing, turned to each corner)
    and a flat pilaster where the units meet, front and back."""
    out = {0: [], 1: []}
    corners = [(-2 * UW, -UD, 0, 0), (2 * UW, -UD, 1, 1), (2 * UW, UD, 2, 1), (-2 * UW, UD, 3, 0)]
    step = geo.RING_STEP
    if Q["ring_override"]:
        geo.RING_STEP = 4.0  # the corner boards' edge wander is slow; fewer rings
    for x, y, q, unit in corners:
        # frost pulled one board loose at the front-left and the back-right corner only
        obs = BD.build_casing(rng, loose_board=q in (0, 2))
        m = corner_matrix(x, y, q)
        for o in obs:
            bake_xf(o, m)
        out[unit] += obs
    geo.RING_STEP = step
    out_, t = L.CASING_OUT, 0.12
    zb, zt = L.PLINTH_TOP - 0.05, SOFFIT
    if Q["ring_override"]:
        geo.RING_STEP = 4.0
    for y, q, unit in ((-UD, 0, 0), (UD, 2, 1)):
        obs = [
            BD.board("PartyL", -0.82, -0.02, -out_, -out_ + t, zb, zt, rng, noise=0.03, bevel=0.03),
            BD.board("PartyR", 0.0, 0.82, -out_, -out_ + t, zb, zt, rng, noise=0.03, bevel=0.03),
            BD.board("PartyBase", -0.9, 0.9, -out_ - 0.06, -out_ + 0.02, zb, zb + 0.55, rng, noise=0.03, bevel=0.03),
            BD.board("PartyCap", -0.95, 0.95, -out_ - 0.1, -out_ + 0.02, zt - 0.35, zt, rng, noise=0.02, bevel=0.03),
            BD.board("PartyBelt", -0.92, 0.92, -out_ - 0.05, -out_ + 0.02, G0 + STOREY - 0.18, G0 + STOREY, rng, noise=0.02, bevel=0.025),
            BD.board("PartyRetL", -0.82, -0.7, -out_, 0.05, zb, zt, rng, noise=0.02, bevel=0.02),
            BD.board("PartyRetR", 0.7, 0.82, -out_, 0.05, zb, zt, rng, noise=0.02, bevel=0.02),
        ]
        m = corner_matrix(0.0, y, q)
        for o in obs:
            geo.finish(o)
            bake_xf(o, m)
        out[unit] += obs
    geo.RING_STEP = step
    return out


def build_pipes(rng):
    p0 = BD.build_downpipe(rng)
    bake_xf(p0, corner_matrix(-2 * UW, -UD, 0))
    p1 = BD.build_downpipe(rng)
    # unit 1's pipe, at the other front corner (mirrored: a pipe has no hand)
    bake_xf(p1, Matrix.Translation((2 * UW, -UD, 0.0)) @ Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))
    # ice split it: broken off at 5.5, the lower length lying in the soil
    bm = bmesh.new()
    bm.from_mesh(p1.data)
    low = [f for f in bm.faces if f.calc_center_median().z < 5.5]
    bmesh.ops.delete(bm, geom=low, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(p1.data)
    bm.free()
    fallen = geo.lathe("PipeFallen", [(0.0, 0.27), (3.9, 0.27 * 1.02)], 12, arc=2 * math.pi, cap_top=False)
    # the lathe's axis is local +y: lying in the soil it only turns about z, one end sunk a little
    fallen.matrix_world = Matrix.Translation((2 * UW - 3.6, -UD - 1.6, 0.2)) @ Matrix.Rotation(math.radians(70), 4, "Z") @ Matrix.Rotation(math.radians(-3), 4, "X")
    geo.apply_transform(fallen)
    for p in fallen.data.polygons:
        p.use_smooth = True
    p1 = geo.join([p1, fallen], "Downpipe_U1")
    p0.name = "Downpipe_U0"
    return {0: p0, 1: p1}


def build_plinth(rng):
    """BD.build_plinth along every outer face: the rendered rubble footing and its soil bank."""
    out = {0: [], 1: []}
    for face in faces():
        ln = face["length"]
        pl = BD.board(f"Plinth_{face['id']}", -0.45, ln + 0.45, -0.12, 0.9, -0.4, L.PLINTH_TOP, rng, noise=0.1, bevel=0.05, segs=2)
        geo.finish(pl)
        me = bpy.data.meshes.new(f"Soil_{face['id']}")
        verts, fcs, rows = [], [], []
        n = int(ln / 0.5) + 5
        for i in range(n):
            px = -1.0 + i * (ln + 2.0) / (n - 1)
            corner = 1.0 + 1.1 * math.exp(-min(px, ln - px) ** 2 / 4.0)
            ring = []
            for j, (d, h) in enumerate(((0.0, 0.32), (0.35, 0.22), (0.8, 0.08), (1.4, -0.02))):
                dd = d * corner * (1 + 0.25 * math.sin(i * 1.3 + rng.random()))
                hh = h * corner * (0.8 + 0.4 * rng.random()) * (1.25 if face["side"] == "N" else 1.0)
                verts.append((px, -0.15 - dd, hh - 0.05))
                ring.append(len(verts) - 1)
            rows.append(ring)
        for i in range(len(rows) - 1):
            a, b = rows[i], rows[i + 1]
            for j in range(3):
                fcs.append((a[j], a[j + 1], b[j + 1], b[j]))
        me.from_pydata(verts, [], fcs)
        me.validate()
        so = bpy.data.objects.new(me.name, me)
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
        m = face_matrix(face)
        bake_xf(pl, m)
        bake_xf(so, m)
        pl["lh_kind"] = "plinth"
        so["lh_kind"] = "soil"
        out[face["unit"]] += [pl, so]
    return out


# ------------------------------------------------------------------ doors and porch
def build_door(face, rng, front):
    """Door casing (trim), jamb liners, a plank door standing open into the house; on the front, the
    porch: three concrete steps on the job-1 step colliders and a small canopy on posts."""
    u = UNITS[face["unit"]]
    d = next(o for o in face["openings"] if o[4] == "door")
    u0, u1, v0, v1 = d[0], d[1], d[2], d[3]
    cx = 0.5 * (u0 + u1)
    trim, leaf, stone, roof = [], [], [], []
    # casing: side boards, head, frieze and a moulded cornice (the front one with a sawn crest)
    trim += [
        BD.board("DoorPostL", u0 - 0.62, u0 + 0.02, -0.3, 0.0, v0, v1 + 0.1, rng, noise=0.02, bevel=0.025),
        BD.board("DoorPostR", u1 - 0.02, u1 + 0.62, -0.3, 0.0, v0, v1 + 0.1, rng, noise=0.02, bevel=0.025),
        BD.board("DoorHead", u0 - 0.7, u1 + 0.7, -0.34, 0.0, v1, v1 + 0.75, rng, noise=0.02, bevel=0.025),
    ]
    cor = BD.profile_extrude("DoorCornice", [(v1 + 0.75, 0.1), (v1 + 0.82, 0.2), (v1 + 0.88, 0.32), (v1 + 0.98, 0.4), (v1 + 1.05, 0.4), (v1 + 1.05, 0.0)], u0 - 0.95, u1 + 0.95)
    # profile_extrude puts z out of the wall: turn it so out is -y
    cor.data.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    trim.append(cor)
    # jamb liners over the cut log ends
    t = 0.8
    trim += [
        BD.board("DoorJambL", u0 - 0.05, u0 + 0.1, -0.05, t + 0.05, v0, v1 + 0.05, rng, noise=0.02, bevel=0.015),
        BD.board("DoorJambR", u1 - 0.1, u1 + 0.05, -0.05, t + 0.05, v0, v1 + 0.05, rng, noise=0.02, bevel=0.015),
        BD.board("DoorJambHead", u0, u1, -0.05, t + 0.05, v1 - 0.1, v1 + 0.05, rng, noise=0.02, bevel=0.015),
    ]
    # the leaf: vertical planks on two ledges and a brace, open into the house
    lw, lh = u1 - u0 - 0.16, v1 - v0 - 0.1
    planks = []
    step = geo.RING_STEP
    if Q["ring_override"]:
        geo.RING_STEP = 9.0  # straight planks: no rings along them
    x = 0.0
    while x < lw - 0.05:
        pw = min(rng.uniform(0.5, 0.62), lw - x)
        planks.append(BD.board("Plank", x, x + pw - 0.02, 0.0, 0.14, 0.0, lh - rng.uniform(0.0, 0.08), rng, noise=0.03, bevel=0.015, segs=1))
        x += pw
    for zl in (0.8, lh - 0.9):
        planks.append(BD.board("Ledge", 0.15, lw - 0.15, 0.14, 0.26, zl, zl + 0.45, rng, noise=0.02, bevel=0.015, segs=1))
    geo.RING_STEP = step
    lf = geo.join(planks, "DoorLeaf")
    swing = math.radians(u["door"] if front else 80.0)
    drop = math.radians(u["door_drop"] if front else 0.0)
    # a dropped leaf hangs from its top hinge: its free end rests on the floor
    m = Matrix.Translation((u0 + 0.1, t, v0 + 0.05)) @ Matrix.Rotation(swing, 4, "Z") @ Matrix.Translation((0.0, 0.0, lw * math.sin(drop))) @ Matrix.Rotation(drop, 4, "Y")
    bake_xf(lf, m)
    leaf.append(lf)
    if front:
        # steps exactly on House.porch()'s step colliders
        for k in range(3):
            z = G0 * (k + 1) / 3
            out_ = 1.0 + (2 - k) * 1.0
            st = BD.board(f"Step{k}", cx - 3.2 - (2 - k) * 0.2, cx + 3.2 + (2 - k) * 0.2, -out_, 0.0, z - G0 / 3 - (0.3 if k == 0 else 0.0), z, rng, noise=0.05, bevel=0.06, segs=2, lean=0.4)
            if k == 2 and u["door_drop"] > 0:
                # unit 1: frost heave cracked the top step; its outer half has sunk toward the yard
                piv = Vector((cx, -out_ + 0.6, z - G0 / 3))
                bake_xf(st, Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-4.0), 4, "X") @ Matrix.Rotation(math.radians(1.5), 4, "Y") @ Matrix.Translation(-piv))
            stone.append(st)
        # canopy: two turned posts on the bottom step, a small gable roof with a sawn board
        # under the old canopy's 11.4 so the upstairs window above keeps its sill clear
        top = v1 + 0.9
        ridge = top + 1.0
        # whole-house review: the canopy covered the ground windows' crests; the photo has none
        posts = () if not u["canopy"] else ((-1, 1) if u["canopy"] == "whole" else (-1,))
        for s in posts:
            px = cx + s * 2.9
            prof = [(0.53, 0.16), (0.7, 0.16), (0.75, 0.12), (top - 0.6, 0.11), (top - 0.5, 0.15), (top - 0.35, 0.15), (top - 0.3, 0.12), (top, 0.12)]
            po = geo.lathe(f"CanopyPost{s}", prof, 8, arc=2 * math.pi)
            po.matrix_world = Matrix.Translation((px, -2.5, 0.0)) @ Matrix.Rotation(math.radians(90), 4, "X")
            geo.apply_transform(po)
            for p in po.data.polygons:
                p.use_smooth = True
            trim.append(po)
        sag = 0.0 if u["canopy"] in (None, "whole") else math.radians(6.0)
        cb = []
    if front and u["canopy"]:
        cb.append(BD.board("CanopyBeam", cx - 3.3, cx + 3.3, -2.65, -2.35, top - 0.3, top, rng, noise=0.03, bevel=0.02))
        cb.append(BD.board("CanopyWallPlate", cx - 3.3, cx + 3.3, -0.3, 0.0, top - 0.3, top, rng, noise=0.03, bevel=0.02))
        for s in (-1, 1):
            # the two roof planes, planked, with iron on top
            pts = [(cx, -2.9, ridge), (cx + s * 3.6, -2.9, top - 0.15), (cx + s * 3.6, 0.0, top - 0.15), (cx, 0.0, ridge)]
            pl = bpy.data.meshes.new("CanopyRoof")
            off = 0.08
            vv = [Vector(p) for p in pts] + [Vector(p) + Vector((0, 0, off)) for p in pts]
            pl.from_pydata([tuple(v) for v in vv], [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (3, 7, 4, 0)])
            pl.validate()
            po = bpy.data.objects.new("CanopyRoof", pl)
            po["strip"] = "iron"
            geo.link(po)
            roof.append(po)
        gb = BD.board("CanopyGableBoard", cx - 3.4, cx + 3.4, -2.98, -2.9, top - 0.15, ridge + 0.1, rng, noise=0.02, bevel=0.02, segs=1)
        trim += cb + [gb]
        if sag:
            piv = Vector((cx - 2.9, 0.0, top))
            for o in cb + [gb] + roof:
                bake_xf(o, Matrix.Translation(piv) @ Matrix.Rotation(-sag, 4, "Y") @ Matrix.Translation(-piv))
    fm = face_matrix(face)
    for o in trim + stone + roof:
        if o.modifiers:
            geo.finish(o)
        bake_xf(o, fm)
    bake_xf(leaf[0], fm)
    return trim, leaf, stone, roof


# ------------------------------------------------------------------ eaves, verges, gables
def plank(name, x0, x1, y0, y1, z0, z1, faces, lean_deg=0.0, rng=None):
    """A board built from only its seen faces ("-x", "+x", "-y", "+y", "-z", "+z"): soffit planks
    are seen from below and the front, gable boards from outside and the sides."""
    lo, hi = (x0, y0, z0), (x1, y1, z1)
    quads = {
        "-x": [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], "+x": [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
        "-y": [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], "+y": [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
        "-z": [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], "+z": [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    }
    verts, fcs = [], []
    for f in faces:
        q = []
        for c in quads[f]:
            verts.append(tuple(lo[i] if c[i] == 0 else hi[i] for i in range(3)))
            q.append(len(verts) - 1)
        fcs.append(tuple(q))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], fcs)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    geo.link(ob)
    if lean_deg and rng is not None:
        c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        a = math.radians(rng.uniform(-lean_deg, lean_deg))
        ob.data.transform(Matrix.Translation(c) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Translation(-c))
    return ob



def gable_board(name, u0, u1, z0, z1, rng, top=False):
    if Q["planks"]:
        return plank(name, u0, u1, -0.14, -0.04, z0, z1, ("-y", "-x", "+x", "-z") + (("+z",) if top else ()), 0.8, rng)
    return BD.board(name, u0, u1, -0.14, -0.04, z0, z1, rng, noise=0.04, bevel=0.015, lean=0.8)


def eave_run(rng, unit, over, brackets, y_sign):
    """One unit's half of an eave, built in the front frame (x along the wall from the unit's left
    end, wall face y = 0, outside -y) and placed by the caller."""
    ov = over
    y_e = -ov
    zs = SOFFIT
    zr_e = L.ZR0 - L.TAN * ov  # the roof edge height at this eave's line
    x0, x1 = (-VO, 2 * UW) if (unit == 0) == (y_sign < 0) else (0.0, 2 * UW + VO)
    boards = []
    boards.append(("fascia", BD.board("Fascia", x0 - (0.12 if x0 < 0 else 0), x1 + (0.12 if x1 > 2 * UW else 0), y_e - 0.06, y_e + 0.06, zs - 0.02, zr_e - 0.05, rng, noise=0.03, bevel=0.025)))
    x = x0
    k = 0
    while x < x1 - 0.05:
        w = min(0.55 + rng.uniform(-0.03, 0.03), x1 - x)
        drop = rng.uniform(0.0, 0.03) if rng.random() > 0.06 else 0.18
        if Q["planks"]:
            sb = plank(f"Soffit{k}", x, x + w - 0.015, y_e + 0.05, 0.0, zs - 0.08 - drop, zs - drop, ("-z", "-y", "-x", "+x"), 0.3, rng)
        else:
            sb = BD.board(f"Soffit{k}", x, x + w - 0.015, y_e + 0.05, 0.0, zs - 0.08 - drop, zs - drop, rng, noise=0.03, bevel=0.015, lean=0.3)
        boards.append(("grey", sb))
        x += w
        k += 1
    if brackets:
        bs, bp = Q["brackets"]
        for k, cx in enumerate([0.75 + bs * i for i in range(20) if 0.75 + bs * i < 2 * UW - 0.4]):
            reach = ov - 0.9 + rng.uniform(-0.08, 0.08)
            hgt = 1.05 + rng.uniform(-0.06, 0.06)
            prof = [(0.0, zs), (-reach, zs)]
            for i in range(1, bp + 1):
                t = i / bp
                yy = -reach + reach * t
                zz = zs - 0.16 - (hgt - 0.16) * (t ** 1.4) - 0.12 * math.sin(math.pi * t * 3) * (1 - t)
                prof.append((yy, zz))
            bm = bmesh.new()
            v0 = [bm.verts.new((cx - 0.12, yy, zz)) for yy, zz in prof]
            v1 = [bm.verts.new((cx + 0.12, yy, zz)) for yy, zz in prof]
            bm.faces.new(v0)
            bm.faces.new(list(reversed(v1)))
            for i in range(len(prof)):
                j = (i + 1) % len(prof)
                bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new("Bracket")
            bm.to_mesh(me)
            bm.free()
            co = bpy.data.objects.new(f"Bracket{k}", me)
            geo.link(co)
            geo.add_bevel(co, 0.025, 1)
            geo.apply_modifiers(co)
            if rng.random() < 0.12:
                piv = Vector((cx, 0.0, zs))
                co.data.transform(Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-9.0), 4, "X") @ Matrix.Translation(-piv))
            boards.append(("cream", co))
        val = BD.build_valance(x0, x1, y_e - 0.07, zs + 0.25, rng, broken=UNITS[unit]["broken_bays"][: 2 if unit == 0 else 4])
        boards.append(("cream", val))
    return boards


def build_eaves(rng):
    out = {0: [], 1: []}
    # front: frame origin at each unit's left end of the front wall
    for unit, dx in enumerate(DX):
        bs = eave_run(rng, unit, EAVE_FRONT, True, -1)
        m = Matrix.Translation((dx - UW, -UD, 0.0))
        for kind, o in bs:
            o["strip"] = kind
            bake_xf(o, m)
            out[unit].append(o)
    # back: frame turned 180 degrees, its x running from each unit's right end westward
    for unit, dx in enumerate(DX):
        bs = eave_run(rng, unit, EAVE_BACK, False, 1)
        m = Matrix.Translation((dx + UW, UD, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z")
        for kind, o in bs:
            o["strip"] = kind
            bake_xf(o, m)
            out[unit].append(o)
    # verges and gable boards on each outer gable
    for unit, sx in ((0, -1), (1, 1)):
        xb = sx * (2 * UW + VO + 0.12)
        for half in (-1, 1):
            # barge board along one slope: from the eave edge up to the ridge
            ye = half * (UD + (EAVE_FRONT if half < 0 else EAVE_BACK) + 0.1)
            bm = bmesh.new()
            n = Q["barge"]
            vs = []
            for i in range(n + 1):
                yy = ye + (0.0 - ye) * i / n
                zt = roof_z_world(yy) - 0.06
                sag = 0.04 * math.sin(math.pi * i / n)
                for xo, zo in ((0.0, -0.72), (0.0, 0.0), (0.1 * sx, 0.0), (0.1 * sx, -0.72)):
                    vs.append(bm.verts.new((xb + xo, yy, zt + zo - sag)))
            for i in range(n):
                a = vs[4 * i: 4 * i + 4]
                b = vs[4 * i + 4: 4 * i + 8]
                for j in range(4):
                    bm.faces.new((a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]))
            bm.faces.new(vs[0:4])
            bm.faces.new(list(reversed(vs[-4:])))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new("Barge")
            bm.to_mesh(me)
            bm.free()
            bo = bpy.data.objects.new(f"Barge{unit}{half}", me)
            geo.link(bo)
            geo.add_bevel(bo, 0.025, 1)
            bo["strip"] = "fascia"
            out[unit].append(bo)
            # sloped verge soffit planks from the barge to the wall
            yy = ye
            while (yy < 0.0) if half < 0 else (yy > 0.0):
                w = Q["verge"]
                y2 = yy - half * w
                y2 = min(y2, 0.0) if half < 0 else max(y2, 0.0)
                za, zb = roof_z_world(yy) - 0.72, roof_z_world(y2) - 0.72
                xs = (xb, sx * 2 * UW)
                bm = bmesh.new()
                vv = [bm.verts.new((xs[0], yy, za)), bm.verts.new((xs[1], yy, za)), bm.verts.new((xs[1], y2, zb)), bm.verts.new((xs[0], y2, zb))]
                tp = [bm.verts.new((v.co.x, v.co.y, v.co.z + 0.08)) for v in vv]
                bm.faces.new(vv)  # the top, against the verge rafter, is never seen
                for i in range(4):
                    j = (i + 1) % 4
                    bm.faces.new((vv[i], vv[j], tp[j], tp[i]))
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                me = bpy.data.meshes.new("VergeSoffit")
                bm.to_mesh(me)
                bm.free()
                vo = bpy.data.objects.new("VergeSoffit", me)
                geo.link(vo)
                vo["strip"] = "grey"
                out[unit].append(vo)
                yy = y2
                if abs(yy) < 0.05:
                    break
        # vertical gable boards over the logs, up under the roof
        gface = next(f for f in faces() if f["unit"] == unit and f["side"] in ("E", "W"))
        u = 0.0
        k = 0
        gb = []
        while u < gface["length"] - 0.05:
            w = min(0.5 + rng.uniform(-0.04, 0.04), gface["length"] - u)
            yw = gface["origin"][1] + gface["along"][1] * (u + w / 2)
            top = roof_z_world(yw) - 0.75
            vent = UNITS[unit]["vent"] and abs(yw) < 0.9
            if top > LOG_TOP + 0.2 and k != UNITS[unit]["gable_gap"]:
                if vent:
                    gb.append(gable_board(f"Gable{k}lo", u + 0.01, u + w - 0.01, LOG_TOP - 0.3, LOG_TOP + 2.0, rng, True))
                    gb.append(gable_board(f"Gable{k}hi", u + 0.01, u + w - 0.01, LOG_TOP + 4.2, top, rng))
                else:
                    gb.append(gable_board(f"Gable{k}", u + 0.01, u + w - 0.01, LOG_TOP - 0.3, top, rng))
            u += w
            k += 1
        if UNITS[unit]["vent"]:
            # a louvred attic vent: slats sloped out to shed rain
            uc = 0.5 * gface["length"]
            for i in range(6):
                z = LOG_TOP + 2.1 + i * 0.35
                sl = BD.board(f"Louvre{i}", uc - 1.0, uc + 1.0, -0.3, -0.05, z, z + 0.3, rng, noise=0.02, bevel=0.01, segs=1)
                geo.finish(sl)
                geo.apply_transform(sl)
                piv = Vector((uc, -0.15, z + 0.15))
                sl.data.transform(Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-35), 4, "X") @ Matrix.Translation(-piv))
                gb.append(sl)
        fm = face_matrix(gface)
        for o in gb:
            if o.modifiers:
                geo.finish(o)
            bake_xf(o, fm)
            o["strip"] = "dark"
            out[unit].append(o)
    for unit in out:
        for o in out[unit]:
            if o.modifiers:
                geo.finish(o)
            geo.apply_transform(o)
    return out


# ------------------------------------------------------------------ roof
RIDGE_SAG = (0.32, 0.18)


def sag_at(xw):
    """Ridge sag (studs) at world x: each unit's ridge dips between the gable and the party wall."""
    if -2 * UW <= xw < 0.0:
        return RIDGE_SAG[0] * math.sin(math.pi * (xw + 2 * UW) / (2 * UW))
    if 0.0 <= xw <= 2 * UW:
        return RIDGE_SAG[1] * math.sin(math.pi * xw / (2 * UW))
    return 0.0


def hole_poly():
    """The rust hole over unit 0's front bedroom, in world x, y: an irregular ring."""
    cx, cy = -13.0, -5.0
    rng = random.Random(41)
    return [(cx + (1.15 + rng.uniform(-0.3, 0.3)) * math.cos(a), cy + (0.85 + rng.uniform(-0.25, 0.25)) * math.sin(a)) for a in [i * math.tau / 11 for i in range(11)]]


def in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


def roof_slope(rng, back):
    """One slope of roof iron (BD.build_roof for the whole length), its standing seams, the verge
    folds and the deck; built in world coordinates. back: the north slope."""
    over = EAVE_BACK if back else EAVE_FRONT
    sgn = 1 if back else -1
    x0, x1 = -2 * UW - VO - 0.18, 2 * UW + VO + 0.18
    # y measured from the ridge outward to the eave edge, mapped to world y = sgn * s
    s_edge = UD + over + 0.08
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
    hole = hole_poly() if not back else None
    s_total = s_edge * slope

    def surf(xx, yl):
        """yl: distance from the eave edge up the plan (0 at the edge, s_edge at the ridge)."""
        yw = sgn * (s_edge - yl)
        z = L.ZR0 + L.TAN * (UD - abs(yw)) + 0.02
        z -= sag_at(xx) * max(0.0, 1.0 - abs(yw) / s_edge)
        return xx, yw, z

    for k in range(len(seams) - 1):
        xa, xb = seams[k], seams[k + 1]
        stagger = (k % 2) * L.SHEET_LEN / 2
        cuts = [0.0]
        s = L.SHEET_LEN - stagger if stagger else L.SHEET_LEN
        while s < s_total - 0.2:
            cuts.append(s)
            s += L.SHEET_LEN
        cuts.append(s_total)
        for j in range(len(cuts) - 1):
            sa, sb = cuts[j], cuts[j + 1]
            eave_row = j == 0
            lifted = eave_row and k == 0 and not back
            tile = 0 if lifted else (1 + tiles[t_i % 15] % 7 if eave_row else 8 + tiles[t_i % 15] % 8)
            t_i += 1
            tu0 = (tile % 8) * BD.PANEL_W_PX / BD.ROOF_PX
            tv0 = (tile // 8) * BD.PANEL_H_PX / BD.ROOF_PX
            nu, nv = Q["roof"][0], max(2, int((sb - sa) / Q["roof"][1]))
            grid = []
            for jj in range(nv + 1):
                row = []
                for ii in range(nu + 1):
                    fu, fv = ii / nu, jj / nv
                    xx = xa + (xb - xa) * fu
                    ss = sa + (sb - sa) * fv
                    yl = ss / slope
                    px, py, pz = surf(xx, yl)
                    pz += 0.025 * (1 if j % 2 else 0)
                    pz += 0.018 * math.sin(math.pi * fu) * math.sin(ss * 1.9 + k * 1.7)
                    if eave_row and ss < 0.16:
                        pz -= (0.16 - ss) * 1.8
                    if lifted:
                        w = max(0.0, 1 - fu) * max(0.0, 1 - ss / (sb - sa))
                        pz += 0.55 * w ** 1.6
                    row.append((px, py, pz))
                grid.append(row)
            for jj in range(nv):
                for ii in range(nu):
                    q = [grid[jj][ii], grid[jj][ii + 1], grid[jj + 1][ii + 1], grid[jj + 1][ii]]
                    if hole:
                        cxq = sum(p[0] for p in q) / 4
                        cyq = sum(p[1] for p in q) / 4
                        if in_poly(cxq, cyq, hole):
                            continue
                    if back:
                        q = list(reversed(q))
                    uvq = [(tu0 + BD.PANEL_W_PX / BD.ROOF_PX * (a / nu), tv0 + BD.PANEL_H_PX / BD.ROOF_PX * (c / nv)) for a, c in ((ii, jj), (ii + 1, jj), (ii + 1, jj + 1), (ii, jj + 1))]
                    if back:
                        uvq = list(reversed(uvq))
                    b.poly(q, uvq)
    iron_v0 = (BD.BOARD_ROW0 + BD.BOARDS["iron"] * 128) / BD.ROOF_PX
    for k, xs in enumerate(seams[1:-1], start=1):
        prof = [(-0.035, 0.0), (-0.025, 0.07), (0.0, 0.095), (0.025, 0.07), (0.035, 0.0)]
        n = Q["roof"][2]
        rows = []
        for j in range(n + 1):
            yl = 0.1 + (s_edge - 0.1) * j / n
            if hole and in_poly(xs, sgn * (s_edge - yl), hole):
                rows.append(None)
                continue
            rows.append([(lambda p: (p[0], p[1], p[2] + dz + 0.012 * math.sin(yl * 2.3 + k)))(surf(xs + dx, yl)) for dx, dz in prof])
        for j in range(n):
            if rows[j] is None or rows[j + 1] is None:
                continue
            for i in range(len(prof) - 1):
                q = [rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]]
                if back:
                    q = list(reversed(q))
                u0_ = (j / n) * 0.9
                b.poly(q, [(u0_, iron_v0 + 0.015 * i), (u0_ + 0.04, iron_v0 + 0.015 * i), (u0_ + 0.04, iron_v0 + 0.015 * (i + 1)), (u0_, iron_v0 + 0.015 * (i + 1))])
    # verge folds at both ends
    for xe, d in ((x0, -0.02), (x1, 0.02)):
        rows = []
        n = 14
        for j in range(n + 1):
            yl = s_edge * j / n
            px, py, pz = surf(xe, yl)
            rows.append([(px, py, pz), (px + d, py, pz - 0.14)])
        for j in range(n):
            q = [rows[j][1], rows[j + 1][1], rows[j + 1][0], rows[j][0]]
            if (d > 0) != back:
                q = list(reversed(q))
            b.poly(q, [(0.02 * j, iron_v0), (0.02 * (j + 1), iron_v0), (0.02 * (j + 1), iron_v0 + 0.06), (0.02 * j, iron_v0 + 0.06)])
    b.mat = [0] * len(b.f)
    ob = b.object("RoofIron_" + ("N" if back else "S"), [BD.mat("LH_Roof")])
    # deck: one plank surface 0.19 under the iron (top only), cut round the hole, broken planks in it
    dk = geo.Builder()
    dv0 = (BD.BOARD_ROW0 + BD.BOARDS["dark"] * 128) / BD.ROOF_PX
    nx_, ny_ = Q["roof"][3]
    for i in range(nx_):
        for j in range(ny_):
            xa = x0 + 0.05 + (x1 - x0 - 0.1) * i / nx_
            xb = x0 + 0.05 + (x1 - x0 - 0.1) * (i + 1) / nx_
            ya, yb = (s_edge - 0.05) * j / ny_, (s_edge - 0.05) * (j + 1) / ny_
            if hole:
                c = surf((xa + xb) / 2, (ya + yb) / 2)
                if in_poly(c[0], c[1], [(hx + (hx + 13.0) * -0.25, hy + (hy + 5.0) * -0.25) for hx, hy in hole]):
                    continue
            q = [surf(xa, ya), surf(xb, ya), surf(xb, yb), surf(xa, yb)]
            q = [(p[0], p[1], p[2] - 0.19) for p in q]
            if back:
                q = list(reversed(q))
            uvq = [((xa - x0) / 16 % 1, dv0), ((xb - x0) / 16 % 1 + 0.001, dv0), ((xb - x0) / 16 % 1 + 0.001, dv0 + 0.06), ((xa - x0) / 16 % 1, dv0 + 0.06)]
            if back:
                uvq = list(reversed(uvq))
            dk.poly(q, uvq)
    dk.mat = [0] * len(dk.f)
    deck = dk.object("Deck_" + ("N" if back else "S"), [BD.mat("LH_Roof")])
    return ob, deck


def build_roof(rng):
    front, deck_f = roof_slope(rng, False)
    back, deck_b = roof_slope(random.Random(rng.random()), True)
    extra = []
    # broken deck boards and a rafter across the hole, the attic floor under it
    hole = hole_poly()
    for k, (ya, yb) in enumerate(((-6.2, -5.7), (-5.2, -4.75))):
        xa = -14.4 + 0.5 * k
        bd = BD.board(f"HoleBoard{k}", xa, xa + 1.3 + 0.4 * k, ya, yb, 0.0, 0.1, rng, noise=0.04, bevel=0.015, segs=1, lean=2.0)
        geo.finish(bd)
        geo.apply_transform(bd)
        for v in bd.data.vertices:
            v.co.z += roof_z_world(v.co.y) - 0.24 - sag_at(v.co.x) * max(0.0, 1.0 - abs(v.co.y) / 13.9)
        bd.data.update()
        bd["strip"] = "dark"
        extra.append(bd)
    raf = BD.board("Rafter", -12.35, -12.05, -13.0, 0.0, 0.0, 0.35, rng, noise=0.03, bevel=0.02)
    geo.finish(raf)
    geo.apply_transform(raf)
    for v in raf.data.vertices:
        v.co.z += roof_z_world(v.co.y) - 0.62 - sag_at(v.co.x) * max(0.0, 1.0 - abs(v.co.y) / 13.9)
    raf.data.update()
    raf["strip"] = "grey"
    extra.append(raf)
    # ridge cap: two narrow folded strips along the ridge
    rc = geo.Builder()
    iron_v0 = (BD.BOARD_ROW0 + BD.BOARDS["iron"] * 128) / BD.ROOF_PX
    n = 40
    xs0, xs1 = -2 * UW - VO - 0.18, 2 * UW + VO + 0.18
    for i in range(n):
        xa = xs0 + (xs1 - xs0) * i / n
        xb = xs0 + (xs1 - xs0) * (i + 1) / n
        for sgn in (-1, 1):
            pa = [(xa, 0.0, L.ZR0 + L.TAN * UD + 0.14 - sag_at(xa)), (xb, 0.0, L.ZR0 + L.TAN * UD + 0.14 - sag_at(xb))]
            pb = [(xb, sgn * 0.32, L.ZR0 + L.TAN * (UD - 0.32) + 0.05 - sag_at(xb)), (xa, sgn * 0.32, L.ZR0 + L.TAN * (UD - 0.32) + 0.05 - sag_at(xa))]
            q = pa + pb
            if sgn < 0:
                q = list(reversed(q))
            rc.poly(q, [(i / n, iron_v0), ((i + 1) / n, iron_v0), ((i + 1) / n, iron_v0 + 0.05), (i / n, iron_v0 + 0.05)])
    rc.mat = [0] * len(rc.f)
    ridge = rc.object("RidgeCap", [BD.mat("LH_Roof")])
    for o in extra:
        BD.strip_uv(o, BD.BOARDS[o["strip"]], rng)
        BD.set_material(o, "LH_Roof")
    return [front, deck_f, ridge] + extra, [back, deck_b]


def build_chimneys(rng):
    """The two stacks back to back over the party wall: lime render over brick, a corbelled cap;
    unit 1's top courses have fallen."""
    out = {}
    ridge = L.ZR0 + L.TAN * UD
    for unit, x in ((0, -1.7), (1, 1.7)):
        z0, z1 = ridge - 1.6, ridge + 3.0
        top = z1 - (0.9 if UNITS[unit]["chimney"] == "broken" else 0.0)
        parts = [BD.board(f"Stack{unit}", x - 1.3, x + 1.3, -1.2, 1.2, z0, top, rng, noise=0.06, bevel=0.06, segs=2, lean=0.8)]
        if UNITS[unit]["chimney"] == "whole":
            parts.append(BD.board(f"Corbel{unit}a", x - 1.45, x + 1.45, -1.35, 1.35, top - 0.5, top - 0.2, rng, noise=0.05, bevel=0.04, segs=1))
            parts.append(BD.board(f"Corbel{unit}b", x - 1.55, x + 1.55, -1.45, 1.45, top - 0.2, top + 0.1, rng, noise=0.05, bevel=0.04, segs=1))
            for k in (-0.55, 0.55):
                pot = geo.lathe(f"Pot{unit}{k}", [(top + 0.1, 0.32), (top + 0.9, 0.27), (top + 1.0, 0.3)], 8, arc=2 * math.pi)
                pot.matrix_world = Matrix.Translation((x + k, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90), 4, "X")
                geo.apply_transform(pot)
                parts.append(pot)
        else:
            # the corner that fell: a few broken brick-sized lumps left on the top, the rest gone
            for i in range(5):
                bx = x - 1.0 + rng.uniform(0, 1.6)
                by = rng.uniform(-0.9, 0.9)
                parts.append(BD.board(f"Rubble{i}", bx, bx + 0.45, by, by + 0.22, top, top + 0.24, rng, noise=0.04, bevel=0.03, segs=1, lean=6))
        for o in parts:
            if o.modifiers:
                geo.finish(o)
            geo.apply_transform(o)
        ob = geo.join(parts, f"Chimney_U{unit}")
        ob["lh_kind"] = "plinth"
        out[unit] = ob
    return out


def build_aerial(rng):
    """A bent TV aerial on unit 1's ridge (a roofline break): a pipe mast, a crossbar, elements."""
    ridge = L.ZR0 + L.TAN * UD
    x = 9.5
    parts = []
    mast = geo.lathe("Mast", [(0.0, 0.07), (4.2, 0.06)], 8, arc=2 * math.pi, cap_top=True)
    mast.matrix_world = Matrix.Translation((x, 0.0, ridge - 0.2)) @ Matrix.Rotation(math.radians(14), 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "X")
    geo.apply_transform(mast)
    parts.append(mast)
    top = Vector((x + 4.2 * math.sin(math.radians(14)), 0.0, ridge - 0.2 + 4.2 * math.cos(math.radians(14))))
    bar = geo.lathe("Boom", [(0.0, 0.04), (3.0, 0.04)], 6, arc=2 * math.pi)
    bar.matrix_world = Matrix.Translation(top - Vector((0, 1.5, 0))) @ Matrix.Rotation(math.radians(-8), 4, "X")
    geo.apply_transform(bar)
    parts.append(bar)
    for i in range(5):
        el = geo.lathe(f"El{i}", [(0.0, 0.025), (1.6 - 0.15 * i, 0.025)], 5, arc=2 * math.pi)
        bend = math.radians(rng.uniform(-25, 25) if i in (1, 3) else rng.uniform(-6, 6))
        el.matrix_world = Matrix.Translation(top + Vector((-(0.8 - 0.075 * i), -1.3 + 0.6 * i, 0.0))) @ Matrix.Rotation(bend, 4, "Y") @ Matrix.Rotation(math.radians(-90), 4, "Z")
        geo.apply_transform(el)
        parts.append(el)
    for o in parts:
        for p in o.data.polygons:
            p.use_smooth = True
    return geo.join(parts, "Aerial_U1")


def build_stains(rng):
    """Inside unit 0's front bedroom under the roof hole: the ceiling's water ring and mould, wet
    dark boards on the floor below. Alpha-cut quads in the glass set (kinds 15 and 16)."""
    obs = []
    for name, z, down in (("CeilingStain", TOP - 0.2 - 0.01, True), ("FloorStain", G0 + STOREY + 0.006, False)):
        x0, x1, y0, y1 = -15.6, -11.0, -8.2, -2.0
        me = bpy.data.meshes.new(name)
        vs = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        me.from_pydata(vs, [], [(3, 2, 1, 0)] if down else [(0, 1, 2, 3)])
        me.validate()
        ob = bpy.data.objects.new(name, me)
        geo.link(ob)
        obs.append(ob)
    return obs


def render_interior():
    """Render-only stand-in for the game's existing interiors (never exported): a dark room box per
    unit so the glass shows a room, not the sky."""
    m = bpy.data.materials.get("RenderOnly_Interior") or bpy.data.materials.new("RenderOnly_Interior")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    # whole-house review: the doorways read as flat grey slabs (this box's back wall, lit through the
    # door). An unlit hall: near-black walls with a little warmth, light only falling off the floor
    ramp.color_ramp.elements[0].color = (0.006, 0.005, 0.004, 1)
    ramp.color_ramp.elements[1].color = (0.022, 0.018, 0.014, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.9
    nt.links.new(bs.outputs[0], out.inputs[0])
    for unit, dx in enumerate(DX):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(dx, 0.0, (G0 + TOP) / 2))
        ob = bpy.context.active_object
        ob.name = f"RenderOnly_Interior{unit}"
        ob.scale = (2 * UW - 1.6, 2 * UD - 1.6, TOP - G0)
        geo.apply_transform(ob)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.materials.clear()
        ob.data.materials.append(m)


# ------------------------------------------------------------------ the window kit
# (kit name, build_surround variant, detail): "hi" on the ground floor's front windows (the close-up
# cameras), "mid" upstairs at the front (no bevel on the hole edges, the smallest dots left out)
SURROUND_VARIANTS = [("full", "full", "hi"), ("mid", "full", "mid"), ("broken_crown", "broken_crown", "mid"),
                     ("no_apron", "no_apron", "mid"), ("plain", "plain", "mid")]
DETAIL = {"hi": dict(CARVE_TOL=0.012, CARVE_BEVEL=None, CARVE_MIN_AREA=0.0, TWIST_RINGS=None),
          "mid": dict(CARVE_TOL=0.03, CARVE_BEVEL=0.0, CARVE_MIN_AREA=0.012, TWIST_RINGS=2.0)}
GLASS_SETS = [
    # (name, x0, x1, z0, z1, state) on the 3.6 x 6.2 drawing (scaled by SX, SZ)
    [("Top", -1.62, 1.62, 3.98, 5.96, "dirty"), ("LSmall", -1.62, -0.06, 3.0, 3.72, "missing"), ("RSmall", 0.06, 1.62, 3.0, 3.72, "dirty"),
     ("LBig", -1.62, -0.06, 0.2, 2.9, "boarded"), ("RBig", 0.06, 1.62, 0.2, 2.9, "cracked")],
    [("Top", -1.62, 1.62, 3.98, 5.96, "cracked"), ("LSmall", -1.62, -0.06, 3.0, 3.72, "dirty"), ("RSmall", 0.06, 1.62, 3.0, 3.72, "dirty"),
     ("LBig", -1.62, -0.06, 0.2, 2.9, "dirty"), ("RBig", 0.06, 1.62, 0.2, 2.9, "dirty")],
    [("Top", -1.62, 1.62, 3.98, 5.96, "missing"), ("LSmall", -1.62, -0.06, 3.0, 3.72, "dirty"), ("RSmall", 0.06, 1.62, 3.0, 3.72, "missing"),
     ("LBig", -1.62, -0.06, 0.2, 2.9, "dirty"), ("RBig", 0.06, 1.62, 0.2, 2.9, "boarded")],
    [("Top", -1.62, 1.62, 3.98, 5.96, "dirty"), ("LSmall", -1.62, -0.06, 3.0, 3.72, "dirty"), ("RSmall", 0.06, 1.62, 3.0, 3.72, "cracked"),
     ("LBig", -1.62, -0.06, 0.2, 2.9, "dirty"), ("RBig", 0.06, 1.62, 0.2, 2.9, "dirty")],
]


GLASS_LITE = [
    [("Top", -1.62, 1.62, 3.98, 5.96, "dirty"), ("LSmall", -1.62, -0.06, 3.0, 3.72, "dirty"), ("RSmall", 0.06, 1.62, 3.0, 3.72, "dirty"),
     ("LBig", -1.62, -0.06, 0.2, 2.9, "cracked"), ("RBig", 0.06, 1.62, 0.2, 2.9, "dirty")],
    [("Top", -1.62, 1.62, 3.98, 5.96, "missing"), ("LSmall", -1.62, -0.06, 3.0, 3.72, "dirty"), ("RSmall", 0.06, 1.62, 3.0, 3.72, "dirty"),
     ("LBig", -1.62, -0.06, 0.2, 2.9, "dirty"), ("RBig", 0.06, 1.62, 0.2, 2.9, "boarded")],
]


def build_kit(carve_dir, rng):
    """Masters, each at its own kit offset: 4 surround variants, one frame set, 4 glass variants
    (panes, shards, boards, curtain)."""
    kit = {}
    budget = Q is Q_BUDGET
    full_detail = dict(CARVE_TOL=0.0, CARVE_BEVEL=None, CARVE_MIN_AREA=0.0, TWIST_RINGS=None)
    for i, (kname, var, detail) in enumerate(SURROUND_VARIANTS):
        if not budget and kname == "mid":
            continue  # full detail: every front window carries the full carving
        for k, v in (DETAIL[detail] if budget else full_detail).items():
            setattr(BD, k, v)
        kit[f"Surround_{kname}"] = (BD.build_surround(carve_dir, rng, variant=var, kx=KIT_BASE + i * KIT_STEP, name=f"Kit_Surround_{kname}"), KIT_BASE + i * KIT_STEP)
    for k, v in (DETAIL["hi"] if budget else full_detail).items():
        setattr(BD, k, v)
    BD.GLASS_VARIANTS = []
    for i, gs in enumerate(GLASS_SETS):
        panes = [(n, a * L.SX, b * L.SX, c * L.SZ, d * L.SZ, st) for n, a, b, c, d, st in gs]
        kx = KIT_BASE + i * KIT_STEP
        BD.GLASS_VARIANTS.append((kx, panes))
        frames, glass, shards, room, curtain = BD.build_window(rng, panes=panes, kx=kx, tag_name=f"_{i}")
        for o in room:
            bpy.data.objects.remove(o)
        if i == 0:
            kit["Frames"] = (frames, kx)
        else:
            bpy.data.objects.remove(frames)
        if i in (1, 3):
            inside = shards + [curtain]
        else:
            bpy.data.objects.remove(curtain)
            inside = shards
        kit[f"Glass_{i}"] = (glass, kx, inside)
    # back and gable windows: one frame, single panes (seen from the yard and the side lots)
    for j, gs in enumerate(GLASS_LITE if budget else []):
        i = len(GLASS_SETS) + j
        panes = [(n, a * L.SX, b * L.SX, c * L.SZ, d * L.SZ, st) for n, a, b, c, d, st in gs]
        kx = KIT_BASE + i * KIT_STEP
        BD.GLASS_VARIANTS.append((kx, panes))
        frames, glass, shards, room, curtain = BD.build_window(rng, panes=panes, kx=kx, tag_name=f"_{i}", lite=True)
        for o in room + [curtain]:
            bpy.data.objects.remove(o)
        if j == 0:
            kit["Frames_lite"] = (frames, kx)
        else:
            bpy.data.objects.remove(frames)
        kit[f"Glass_{i}"] = (glass, kx, shards)
    return kit


def window_plan():
    """Every window: (face, u centre, sill v0, surround variant, glass variant, unit)."""
    rng = random.Random(77)
    plan = []
    for face in faces():
        front = face["side"] == "S"
        for a, b, v0, v1, kind in face["openings"]:
            if kind != "window":
                continue
            u = UNITS[face["unit"]]
            if front:
                # upstairs: one frame (the inner sash only shows from close by)
                var, frames = ("full", "Frames") if v0 < 10 else Q["upstairs"]
                g = rng.choice((0, 1, 3, 3, 1) if u["glass_bias"] == 0 else (0, 2, 2, 1, 0, 3))
            else:
                if Q is Q_BUDGET:
                    var, frames = "plain", "Frames_lite"
                    g = len(GLASS_SETS) + (rng.choice((0, 0, 1)) if u["glass_bias"] == 0 else rng.choice((0, 1, 1)))
                else:
                    var, frames = "plain", "Frames"
                    g = rng.choice((0, 3, 3, 1) if u["glass_bias"] == 0 else (2, 2, 0, 3))
            plan.append(dict(face=face, uc=0.5 * (a + b), v0=v0, surround=var, frames=frames, glass=g, unit=face["unit"], c1=False))
    # the damage variants, one per unit on the front, upper floor
    fronts = [p for p in plan if p["face"]["side"] == "S" and p["v0"] > 12]
    fronts[1]["surround"] = "broken_crown"
    fronts[2]["surround"] = "no_apron"
    # the C1 window (unit 0, ground floor, left of the door) keeps the test piece's glass
    c1 = next(p for p in plan if p["face"]["id"] == "U0S" and p["v0"] < 10 and p["uc"] < 6)
    c1["glass"] = 0
    c1["c1"] = True
    return plan


def place_kit(kit, plan):
    """Instances share their master's mesh; masters stay at kit space, hidden from renders."""
    insts = []
    for i, p in enumerate(plan):
        f = p["face"]
        tag = f"W{i:02d}_{f['id']}"
        sur, kx = kit[f"Surround_{p['surround']}"]
        fr, fkx = kit[p["frames"]]
        gl, gkx, inside = kit[f"Glass_{p['glass']}"]
        # out of true (review: every window plumb and identical): the wall has settled under each
        # window, so the whole window rolls a little in the wall plane about its sill and leans out
        # at the top; more on unit 1, whose front course sags
        rr = random.Random(500 + i)
        roll = rr.uniform(0.35, 1.1) * rr.choice((-1, 1)) * (1.4 if p["unit"] == 1 else 1.0)
        lean = rr.uniform(0.1, 0.45)
        fm = face_matrix(f)
        rot = fm.to_3x3().to_4x4()
        settle = rot @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(lean), 4, "X") @ rot.inverted()
        pv = fm @ Vector((p["uc"], 0.0, p["v0"]))
        for src, k, name in ((sur, kx, "Surround"), (fr, fkx, "Frames"), (gl, gkx, "Glass")) + tuple((o, gkx, f"Inside{j}") for j, o in enumerate(inside)):
            ob = bpy.data.objects.new(f"{tag}_{name}", src.data)
            geo.link(ob)
            ob.matrix_world = Matrix.Translation(pv) @ settle @ Matrix.Translation(-pv) @ kit_matrix(f, p["uc"], p["v0"], k)
            ob["lh_instance"] = src.name
            ob["lh_unit"] = p["unit"]
            if p["c1"] and name == "Surround":
                ob["lh_c1"] = 1
            if name == "Surround":
                ob.color = (*UNITS[p["unit"]]["tint"], 1.0)
            insts.append(ob)
    for name, v in kit.items():
        objs = [v[0]] + (list(v[2]) if len(v) > 2 else [])
        for o in objs:
            o["lh_master"] = 1
    return insts


def orient_out(ob, inside):
    """Flip faces whose normal points toward `inside(center) -> point` (single-sided surfaces)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    flip = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - inside(f.calc_center_median())) < 0]
    bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def roof_inside(c):
    return Vector((max(-2 * UW + 1, min(2 * UW - 1, c.x)), 0.0, L.ZR0 - 5.0))
