"""AK-pattern rifle for AFTERGROWTH (stylized realism, Roblox R15 scale).

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_ak.py -- . [geo|full]

`geo` builds the model and renders quick flat-colour checks; `full` (default) also bakes the
texture set, renders the previews and exports.

Drawn from AKM side-profile proportions in millimetres (x forward from the butt, y up from the
receiver's underside), then scaled to studs around the pistol grip: 4 studs per metre lengthwise,
so the rifle is ~3.4 studs like the R-4 it replaces, and widths x1.6 so it reads chunky in a
1-stud Roblox hand. The stock is shortened 15% so it clears the torso in the hold pose.

Meshes (one shared texture set):
  AK_Body      everything fixed
  AK_Magazine  drops on reload
  AK_Bolt      carrier face + charging handle, cycles on firing
  AK_Sling     canvas sling, hide it when not wanted
Attachments: Grip (origin), Muzzle, Sight (rear notch, on the sight line), Foregrip, SlingFront,
SlingRear, Eject (ejection port), MagWell.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
STAGE = ARGS[1] if len(ARGS) > 1 else "full"

NAME = "AK"
TEX = 1024
OUT_TEX = os.path.join(ROOT, "assets", "textures", "weapons", NAME)
OUT_EXPORT = os.path.join(ROOT, "assets", "export", "weapons")
OUT_PREVIEW = os.path.join(ROOT, "assets", "blender", "previews", "weapons")
BLEND = os.path.join(ROOT, "assets", "blender", "Weapons_AK.blend")

S = 0.004  # studs per mm along the profile
G = (296.0, -45.0)  # the grip hold point in profile mm


def P(x, y):
    return ((x - G[0]) * S, (y - G[1]) * S)


def PL(pts):
    return [P(x, y) for x, y in pts]


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


REC_W = 0.19  # receiver width, studs
REC_HALF = REC_W / 2
# Facing -Y with Z up, the holder's right hand side is -X: selector, charging handle and ejection
# port go there; the side rail and the sling go on +X (the holder's left).
RIGHT, LEFT = -1.0, 1.0


def build(col, M):
    parts = []

    def add(name, bm, mat, **kw):
        p = W.Part(name, bm, mat, **kw)
        parts.append(p)
        return p

    # ---------------- receiver
    add("Receiver", W.prism(PL([(252, 0), (506, 0), (506, 57), (252, 57)]), REC_W), M["Steel"], bevel=0.005)
    # left-side optic rail (the AK's side mount)
    add("SideRail", W.prism(PL([(336, 18), (426, 18), (426, 44), (336, 44)]), 0.022, xc=LEFT * (REC_HALF + 0.008)),
        M["Steel"], bevel=0.004)
    add("SideRailLip", W.prism(PL([(338, 40), (424, 40), (424, 47), (338, 47)]), 0.03, xc=LEFT * (REC_HALF + 0.016)),
        M["Steel"], bevel=0.003)

    # dust cover: a rounded lid over the top of the receiver, ribbed at the back
    def lid(scale_x=1.0, scale_v=1.0):
        hw, h = 0.102 * scale_x, 0.11 * scale_v
        sec = [(hw, 0.0), (hw, 0.055)]
        for i in range(1, 8):
            a = math.pi * i / 8
            sec.append((hw * math.cos(a), 0.055 + (h - 0.055) * math.sin(a) ** 0.7))
        sec += [(-hw, 0.055), (-hw, 0.0)]
        return sec

    add("DustCover", W.section_sweep(lid(), U(258), U(507), vc=V(55)), M["Steel"], bevel=0.004)
    for i in range(5):
        x0 = 268 + i * 10
        add(f"Rib{i}", W.section_sweep(lid(1.05, 1.06), U(x0), U(x0 + 4), vc=V(55)), M["Steel"], bevel=0.002,
            segments=1)
    add("CoverTab", W.box((0.055, 9 * S, 11 * S), (0, -U(254), V(71))), M["Steel"], bevel=0.004)

    # rear sight block and leaf
    add("SightBlock", W.prism(PL([(505, 30), (580, 30), (580, 62), (568, 72), (505, 80)]), 0.17), M["Parkerized"],
        bevel=0.005)
    add("SightLeaf", W.prism(PL([(578, 72), (580, 76), (553, 84), (553, 96), (545, 96), (545, 80)]), 0.11),
        M["Parkerized"], bevel=0.003)
    add("SightSlider", W.prism(PL([(560, 76), (570, 74), (570, 83), (560, 86)]), 0.135), M["Parkerized"],
        bevel=0.003)

    # handguards
    def upper_sec():
        hw, h = 0.1, 0.12
        sec = [(hw, 0.0), (hw, 0.05)]
        for i in range(1, 9):
            a = math.pi * i / 9
            sec.append((hw * math.cos(a), 0.05 + (h - 0.05) * math.sin(a) ** 0.75))
        sec += [(-hw, 0.05), (-hw, 0.0)]
        return sec

    def end_round(t):
        e = min(t, 1 - t)
        k = 1.0 if e > 0.08 else 0.86 + 0.14 * (e / 0.08)
        return (1.0 if e > 0.04 else 0.94 + 0.06 * e / 0.04, k)

    add("UpperGuard", W.section_sweep(upper_sec(), U(578), U(748), vc=V(58), scale=end_round, steps=8), M["Wood"],
        bevel=0.012, segments=2)

    def lower_sec():
        hw, top = 0.135, 0.17
        sec = [(hw - 0.015, top), (hw, top - 0.03), (hw, 0.07)]
        for i in range(1, 9):
            a = -math.pi * i / 9
            sec.append((hw * math.cos(a), 0.07 + 0.07 * math.sin(a)))
        sec += [(-hw, 0.07), (-hw, top - 0.03), (-hw + 0.015, top)]
        return [(x, v) for x, v in sec]

    def swell(t):
        e = min(t, 1 - t)
        sx = 0.92 + 0.1 * math.sin(math.pi * t) ** 0.5
        k = 1.0 if e > 0.06 else 0.9 + 0.1 * (e / 0.06)
        return (sx * (1.0 if e > 0.03 else 0.95 + 0.05 * e / 0.03), k)

    add("LowerGuard", W.section_sweep(lower_sec(), U(588), U(748), vc=V(14), scale=swell, steps=10), M["Wood"],
        bevel=0.012, segments=2)
    add("RearFerrule", W.section_sweep(lower_sec(), U(578), U(590), vc=V(14), scale=lambda t: (0.99, 1.0)),
        M["Parkerized"], bevel=0.004)
    add("FrontFerrule", W.section_sweep(lower_sec(), U(746), U(758), vc=V(14), scale=lambda t: (0.95, 1.0)),
        M["Parkerized"], bevel=0.004)

    # barrel, gas system, front sight, muzzle
    add("Barrel", W.tube(U(750), U(856), 0.056, v=V(50), r1=0.05, seg=16), M["SteelSoot"], bevel=0.0)
    add("GasTube", W.tube(U(738), U(762), 0.046, v=V(76), seg=16), M["Parkerized"], bevel=0.0)
    add("GasBlock", W.prism(PL([(756, 32), (800, 32), (800, 58), (790, 74), (778, 94), (756, 94)]), 0.15),
        M["Parkerized"], bevel=0.005)
    add("GasPort", W.box((0.03, 8 * S, 6 * S), (0, -U(790), V(80)), (math.radians(-35), 0, 0)), M["Parkerized"],
        bevel=0.002, segments=1)
    add("FrontSight", W.prism(PL([(812, 32), (852, 32), (852, 58), (845, 68), (841, 90), (827, 90), (822, 68),
                                  (812, 60)]), 0.12), M["Parkerized"], bevel=0.004)
    for side in (-1, 1):
        add(f"SightEar{side}", W.prism(PL([(822, 62), (846, 62), (843, 106), (826, 106)]), 0.018, xc=side * 0.047),
            M["Parkerized"], bevel=0.003)
    add("SightPost", W.box((0.02, 0.02, 24 * S), (0, -U(834), V(86))), M["Parkerized"], bevel=0.002, segments=1)
    add("BayonetLug", W.prism(PL([(816, 20), (848, 20), (848, 32), (816, 32)]), 0.05), M["Parkerized"], bevel=0.003)
    add("CleaningRod", W.tube(U(600), U(852), 0.014, v=V(25), seg=10), M["Parkerized"], bevel=0.0)
    add("RodHead", W.box((0.045, 8 * S, 14 * S), (0, -U(852), V(24))), M["Parkerized"], bevel=0.003)

    brake = W.tube(U(853), U(886), 0.064, v=V(50), seg=16)
    front_u = U(886)
    for vert in brake.verts:
        if abs(-vert.co.y - front_u) < 1e-4:
            up = (vert.co.z - V(50)) / 0.064  # -1 bottom .. 1 top
            vert.co.y += 0.045 * (up + 1) / 2  # cut back toward the top: the slant
    add("Brake", brake, M["SteelSoot"], bevel=0.004)
    add("BrakeDetent", W.box((0.03, 10 * S, 8 * S), (0, -U(848), V(34))), M["Parkerized"], bevel=0.002)

    # stock, tangs, buttplate, rear sling loop
    stock_pts = [(262, 62), (220, 56), (160, 46), (100, 36), (52, 28), (45, 20), (44, -40), (44, -102), (48, -110),
                 (62, -102), (100, -82), (150, -57), (196, -32), (226, -15), (262, 2)]
    butt_u, wrist_u = U(44), U(262)

    def stock_taper(u, v):
        f = (wrist_u - u) / (wrist_u - butt_u)
        return 1.0 + 0.5 * max(0.0, min(1.0, f)) ** 0.8

    add("Stock", W.prism(PL(stock_pts), 0.18, taper=stock_taper), M["Wood"], bevel=0.03, segments=3, angle=30)
    add("TangTop", W.prism(PL([(232, 58), (262, 60), (262, 66), (232, 64)]), 0.07), M["Steel"], bevel=0.003)
    add("TangBottom", W.prism(PL([(226, -14), (262, 0), (262, 6), (226, -8)]), 0.07), M["Steel"], bevel=0.003)
    add("Buttplate", W.prism(PL([(37, 26), (47, 28), (47, -113), (37, -111)]), 0.272), M["Steel"], bevel=0.02,
        segments=3, angle=30)
    add("SlingPlateRear", W.prism(PL([(62, -70), (96, -70), (96, -52), (62, -52)]), 0.012, xc=LEFT * 0.142),
        M["Steel"], bevel=0.003)
    add("SlingLoopRear", W.ring_x(0.035, 0.022, 0.014, U(79), V(-76), xc=LEFT * 0.15), M["Steel"], bevel=0.0)

    # pistol grip
    grip_pts = [(338, 1), (331, -22), (321, -50), (309, -80), (300, -106), (297, -113), (291, -118), (282, -121),
                (266, -120), (256, -116), (252, -109), (254, -90), (260, -68), (268, -46), (275, -26), (281, -10),
                (283, 1)]
    add("Grip", W.prism(PL(grip_pts), 0.165, taper=lambda u, v: 1.0 + 0.12 * max(0.0, min(1.0, (V(0) - v) / 0.45))),
        M["Bakelite"], bevel=0.028, segments=3, angle=30)

    # trigger group and controls
    add("TriggerGuard", W.prism(PL([(339, 2), (339, -18), (343, -31), (356, -37), (404, -37), (416, -30), (424, -8),
                                    (426, 2), (414, 2), (412, -8), (406, -25), (398, -29), (360, -29), (350, -24),
                                    (347, -14), (347, 2)]), 0.06), M["Steel"], bevel=0.004)
    add("Trigger", W.prism(PL([(380, 1), (387, 1), (385, -10), (379, -20), (370, -27), (366, -24), (373, -17),
                               (377, -8)]), 0.04), M["Steel"], bevel=0.003)
    add("Selector", W.prism(PL([(262, 52), (276, 54), (420, 47), (429, 41), (431, 29), (424, 29), (421, 38),
                                (276, 43), (262, 45)]), 0.016, xc=RIGHT * (REC_HALF + 0.009)), M["Steel"], bevel=0.003)
    add("SelectorBoss", W.cyl_x(0.026, 0.022, U(268), V(48), xc=RIGHT * (REC_HALF + 0.01), seg=14), M["Steel"], bevel=0.003)
    add("MagRelease", W.prism(PL([(424, 1), (433, 1), (433, -16), (429, -23), (422, -19)]), 0.05), M["Steel"],
        bevel=0.003)
    rivets = [(446, 47), (463, 47), (480, 47), (452, 10), (474, 10), (262, 22), (262, 42), (352, 22), (392, 22)]
    for i, (x, y) in enumerate(rivets):
        for side in (-1, 1):
            if side == LEFT and 336 <= x <= 426 and 18 <= y <= 47:
                continue  # under the side rail
            add(f"Rivet{i}{side}", W.cyl_x(0.013, 0.014, U(x), V(y), xc=side * (REC_HALF + 0.003), seg=8, r1=0.009),
                M["Steel"], bevel=0.0)

    # front sling loop on the front ferrule, left side
    add("SlingLoopFront", W.ring_x(0.034, 0.021, 0.014, U(758), V(18), xc=LEFT * 0.12), M["Steel"], bevel=0.0)

    # ---------------- magazine (its own mesh)
    # a banana: both edges are arcs about one centre ahead of the well, so the floorplate is radial
    MAG_RB, MAG_DEPTH, MAG_SWEEP = 340.0, 70.0, math.radians(42)
    mc = (432.0 + MAG_RB, 4.0)

    def mag_pt(t, r_off):
        th = t * MAG_SWEEP
        r = MAG_RB - r_off
        return (mc[0] - r * math.cos(th), mc[1] - r * math.sin(th))

    n = 14
    front = [mag_pt(i / n, MAG_DEPTH) for i in range(n + 1)]
    back = [mag_pt(i / n, 0) for i in range(n + 1)]
    add("MagBody", W.prism(PL(front + back[::-1]), 0.17), M["Paint"], bevel=0.006, group="Magazine")
    for k, t in enumerate((0.2, 0.36, 0.52, 0.68)):
        q = [mag_pt(t, 12), mag_pt(t, MAG_DEPTH - 12), mag_pt(t + 0.03, MAG_DEPTH - 12), mag_pt(t + 0.03, 12)]
        add(f"MagRib{k}", W.prism(PL(q), 0.18), M["Paint"], bevel=0.004, segments=1, group="Magazine")
    floor = [mag_pt(0.93, -3), mag_pt(0.93, MAG_DEPTH + 4), mag_pt(1.025, MAG_DEPTH + 5), mag_pt(1.025, -3)]
    add("MagFloor", W.prism(PL(floor), 0.19), M["Paint"], bevel=0.005, group="Magazine")
    add("MagLugFront", W.prism(PL([(498, -8), (510, -8), (510, 4), (498, 4)]), 0.08), M["Paint"], bevel=0.003,
        group="Magazine")
    spine = [mag_pt(i / 12, 0) for i in range(5)] + [mag_pt(i / 12, 8) for i in range(5)][::-1]
    add("MagSpine", W.prism(PL(spine), 0.12), M["Paint"], bevel=0.004, group="Magazine")

    # ---------------- bolt carrier face and charging handle (its own mesh)
    add("CarrierFace", W.box((0.02, 70 * S, 11 * S), (RIGHT * (REC_HALF - 0.012), -U(442), V(51))), M["Steel"], bevel=0.003,
        group="Bolt")
    add("HandleStem", W.cyl_x(0.017, 0.085, U(470), V(56), xc=RIGHT * (REC_HALF + 0.035), seg=12), M["Steel"], bevel=0.0,
        group="Bolt")
    add("HandleKnob", W.cyl_x(0.031, 0.045, U(470), V(57), xc=RIGHT * (REC_HALF + 0.09), seg=14), M["Steel"], bevel=0.006,
        group="Bolt")

    # ---------------- sling (its own mesh)
    add("Sling", sling(U(758), V(14), U(79), V(-82), xc=LEFT * 0.165), M["Canvas"], bevel=0.0, group="Sling")
    return parts


def sling(u0, v0, u1, v1, xc, width=0.1, thick=0.012, sag=0.42, seg=40):
    """A canvas strap hanging between two side loops: a catenary-ish curve in the side plane, flat
    face to the side, with a StrapUV attribute (x = studs along, y = 0..1 across) for the weave."""
    bm = bmesh.new()
    layer = bm.verts.layers.float_vector.new("StrapUV")
    pts = []
    for i in range(seg + 1):
        s = i / seg
        u = u0 + (u1 - u0) * s
        v = v0 + (v1 - v0) * s - sag * 4 * s * (1 - s) * (1 - 0.25 * s)
        pts.append(Vector((u, v)))
    along = [0.0]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1] + (b - a).length)
    rows = []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, seg)]
        t = (b - a).normalized()
        nrm = Vector((-t.y, t.x))
        ring = []
        for side, across in ((-1, 0.0), (1, 1.0)):
            q = p + nrm * side * width / 2
            for dx in (-thick / 2, thick / 2):
                ring.append((bm.verts.new((xc + dx, -q.x, q.y)), along[i], across))
        rows.append(ring)
    # ring order: [0] -side,-x  [1] -side,+x  [2] +side,-x  [3] +side,+x
    order = [0, 2, 3, 1]
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(4):
            a, b = order[k], order[(k + 1) % 4]
            bm.faces.new((r0[a][0], r0[b][0], r1[b][0], r1[a][0]))
    bm.faces.new([rows[0][k][0] for k in order])
    bm.faces.new([rows[-1][k][0] for k in order[::-1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for row in rows:
        for vert, al, ac in row:
            vert[layer] = (al, ac, 0.0)
    return bm


def materials():
    return {
        "Steel": W.make_material("AK_Steel", "Steel"),
        "SteelSoot": W.make_material("AK_SteelSoot", "Steel", soot=(-U(800), -U(886))),
        "Parkerized": W.make_material("AK_Parkerized", "Parkerized"),
        "Wood": W.make_material("AK_Wood", "Wood"),
        "Bakelite": W.make_material("AK_Bakelite", "Bakelite"),
        "Paint": W.make_material("AK_Paint", "Paint"),
        "Canvas": W.make_material("AK_Canvas", "Canvas"),
    }


FLAT = {"AK_Steel": "#2a2c30", "AK_SteelSoot": "#1f1f20", "AK_Parkerized": "#3a3b3e", "AK_Wood": "#7a3a18",
        "AK_Bakelite": "#5a2012", "AK_Paint": "#1c1d20", "AK_Canvas": "#4d4d33"}


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Muzzle": Vector((0, -U(886), V(50))),
        "Sight": Vector((0, -U(549), V(95))),
        "Foregrip": Vector((0, -U(668), V(22))),
        "SlingFront": Vector((LEFT * 0.12, -U(758), V(18))),
        "SlingRear": Vector((LEFT * 0.15, -U(79), V(-76))),
        "Eject": Vector((RIGHT * (REC_HALF + 0.01), -U(442), V(51))),
        "MagWell": Vector((0, -U(466), V(0))),
    }


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    M = materials()
    parts = build(col, M)
    objs = [W.to_object(p, col) for p in parts]

    # recesses cut into the receiver: ejection port (right) and the magazine-well dimples
    rec = bpy.data.objects["Receiver"]
    W.boolean_cut(rec, W.box((0.05, 74 * S, 13 * S), (RIGHT * REC_HALF, -U(441), V(51))), "PortCut")
    for side in (-1, 1):
        dimple = bmesh.new()
        bmesh.ops.create_cone(dimple, cap_ends=True, segments=20, radius1=1, radius2=1, depth=1)
        bmesh.ops.transform(dimple, matrix=W.matrix((side * (REC_HALF + 0.0), -U(466), V(28)),
                                                      (0, math.radians(90), 0), (12 * S, 25 * S, 0.02)),
                            verts=dimple.verts)
        W.boolean_cut(rec, dimple, f"Dimple{side}")
    upper = bpy.data.objects["UpperGuard"]
    for side in (-1, 1):
        W.boolean_cut(upper, W.box((0.03, 150 * S, 5 * S), (side * 0.1, -U(663), V(70))), f"Groove{side}")

    for o in objs:
        W.apply_modifiers(o)
    for o in list(bpy.data.objects):
        if o.name.endswith("Cut") or o.name.startswith(("Dimple", "Groove")):
            bpy.data.objects.remove(o)

    groups = {}
    for o in objs:
        groups.setdefault(o["group"], []).append(o)
    meshes = [W.join_group(groups[g], f"{NAME}_{g}") for g in ("Body", "Magazine", "Bolt", "Sling")]
    for m in meshes:
        W.triangulate(m)
    tris = {m.name: len(m.data.polygons) for m in meshes}
    print("TRIS", tris, sum(tris.values()))

    att = attachments()
    os.makedirs(OUT_PREVIEW, exist_ok=True)

    if STAGE == "geo":
        for m in M.values():
            flat = bpy.data.materials.new(m.name + "_flat")
            flat.use_nodes = True
            flat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = W.srgb(FLAT[m.name])
            flat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
            for o in meshes:
                for s in o.material_slots:
                    if s.material == m:
                        s.material = flat
        previews(meshes, att, "geo", samples=24)
        return

    W.unwrap_atlas(meshes)
    W.bake_masks(meshes, TEX)
    paths = W.bake_maps(meshes, list(M.values()), NAME, TEX, OUT_TEX)
    final = W.textured_material(f"{NAME}_Mat", paths)
    W.assign_single(meshes, final)

    att_objs = [W.marker(k, v, col) for k, v in att.items()]
    os.makedirs(OUT_EXPORT, exist_ok=True)
    previews(meshes, att, "final", samples=128)
    W.export(meshes + att_objs, os.path.join(OUT_EXPORT, f"{NAME}.fbx"), os.path.join(OUT_EXPORT, f"{NAME}.glb"))
    W.write_manifest(os.path.join(OUT_EXPORT, f"{NAME}.json"), NAME, meshes, {k: v for k, v in att.items()}, paths,
                     tris, "Body/Magazine/Bolt/Sling share one texture set; Grip is the origin.")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)


def previews(meshes, att, tag, samples):
    import math as m
    W.world_hdri("forest.exr", 1.0, bg="#2b2b2b")
    W.sun(2.5, (m.radians(55), 0, m.radians(-40)))
    centre = Vector((0, -U(463), V(0)))
    side = W.camera("Side", (-3.4, centre.y, centre.z + 0.05), (0, centre.y, centre.z + 0.05), ortho=3.9)
    W.render(os.path.join(OUT_PREVIEW, f"{NAME}_{tag}_side.png"), side, (1800, 900), samples)
    three = W.camera("Three", (2.6, centre.y - 2.4, centre.z + 1.2), tuple(centre), lens=55)
    W.render(os.path.join(OUT_PREVIEW, f"{NAME}_{tag}_34.png"), three, (1800, 1000), samples)
    rec = Vector((0, -U(420), V(30)))
    close = W.camera("Close", (0.95, rec.y + 0.55, rec.z + 0.5), tuple(rec), lens=50)
    W.render(os.path.join(OUT_PREVIEW, f"{NAME}_{tag}_close.png"), close, (1600, 1000), samples)
    left = W.camera("Left", (-2.6, centre.y + 1.8, centre.z + 0.9), tuple(centre), lens=55)
    W.render(os.path.join(OUT_PREVIEW, f"{NAME}_{tag}_left.png"), left, (1800, 1000), samples)


main()
