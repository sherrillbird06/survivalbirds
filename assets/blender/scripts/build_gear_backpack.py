"""Military rucksack for AFTERGROWTH, fitted to the blocky R15 chest (docs/RIG_PROPORTIONS.md).

    blender -b --factory-startup --python assets/blender/scripts/build_gear_backpack.py -- . [geo|mat|full]

Modelled in UpperTorso space: the origin is the chest's centre, -Y is the way the character faces,
Z is up, studs throughout. The clothed chest is 2.24 x 1.24 x 1.72 (2.0 x 1.0 x 1.6 plus 0.12 of
clothing a side), so the pack's back panel sits at +0.64 and every strap clears that box; the
shoulder straps run between the head (x +-0.6) and the arms (x +-0.88 with clothing).

A stuffed canvas body with a lid that drapes down the outer face, a big front pocket and two side
pockets with flaps, webbing straps on steel buckles over leather tabs, padded shoulder straps with
a sternum strap and adjusters, a grab handle, and a wool blanket rolled and strapped underneath.
The renders put it on the R15 fit rig.

Mesh: Rucksack_Body (one texture set). Attachments: Mount (the UpperTorso centre: weld it there with
no offset) and BodyBack (lines up with R15's BodyBackAttachment for an Accessory).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
STAGE = ARGS[1] if len(ARGS) > 1 else "full"
NAME = "Rucksack"

BACK = 0.64  # the pack's back panel, just behind the clothed chest (+0.62)
ROLL_C = (0.93, -0.93)  # bedroll axis (y, z)


def materials():
    return {
        "Canvas": W.make_material("Ruck_Canvas", "Fabric"),
        "CanvasDark": W.make_material("Ruck_CanvasDark", "Fabric", base="#4c4c33", dark="#35352a", bleach="#6c6a52"),
        "Webbing": W.make_material("Ruck_Webbing", "Canvas", base="#4f4d35", dark="#34331f"),
        "Leather": W.make_material("Ruck_Leather", "Leather"),
        "Metal": W.make_material("Ruck_Metal", "Parkerized"),
        "Wool": W.make_material("Ruck_Wool", "Wool", axis_center=ROLL_C),
    }


def taper_outer(bm, back, k_top, z0, z1):
    """Thin the pack toward the top on its outer side only, so the back panel stays flat."""
    for v in bm.verts:
        if v.co.y > back + 1e-4:
            t = max(0.0, min(1.0, (v.co.z - z0) / (z1 - z0)))
            v.co.y = back + (v.co.y - back) * (1 - (1 - k_top) * t)


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    body = W.pillow_box((-0.66, BACK, -0.74), (0.66, 1.22, 0.62), cuts=6, bulge=(0.035, 0.05, 0.03), wrinkle=0.012)
    taper_outer(body, BACK, 0.84, -0.74, 0.62)
    lid = W.pillow_box((-0.7, BACK + 0.005, 0.4), (0.7, 1.27, 0.72), cuts=4, bulge=(0.02, 0.03, 0.05), wrinkle=0.01,
                       seed=3.0)
    taper_outer(lid, BACK, 0.9, 0.4, 0.72)
    pocket = W.pillow_box((-0.42, 1.18, -0.64), (0.42, 1.43, -0.08), cuts=4, bulge=(0.02, 0.05, 0.02), wrinkle=0.01,
                          seed=7.0)
    flap = W.pillow_box((-0.45, 1.17, -0.22), (0.45, 1.47, -0.04), cuts=3, bulge=(0.01, 0.02, 0.03), seed=9.0)
    sides = []
    for sx in (-1, 1):
        lo_x, hi_x = (0.62, 0.88) if sx > 0 else (-0.88, -0.62)
        sp = W.pillow_box((lo_x, 0.74, -0.66), (hi_x, 1.12, -0.04), cuts=3, bulge=(0.04, 0.02, 0.02), wrinkle=0.008,
                          seed=11.0 + sx)
        sf = W.pillow_box((lo_x - 0.01 * sx * -1, 0.72, -0.14), (hi_x + 0.015 * sx, 1.14, 0.0), cuts=2,
                          bulge=(0.01, 0.01, 0.02), seed=13.0 + sx)
        sides.append((sp, sf))

    # strap paths are laid on the real surfaces: a BVH of the fabric shapes to raycast against
    probe = W.merge(*(b.copy() for b in [body, lid, pocket, flap] + [p for pair in sides for p in pair]))
    bvh = BVHTree.FromBMesh(probe)

    def on_surface(origin, direction, lift):
        hit = bvh.ray_cast(Vector(origin), Vector(direction).normalized())
        if hit[0] is None:
            raise RuntimeError(f"strap probe missed at {origin}")
        return hit[0] + hit[1] * lift

    add("Body", body, M["Canvas"], bevel=0.04, segments=2, angle=35)
    add("Lid", lid, M["CanvasDark"], bevel=0.035, segments=2, angle=35)
    add("Pocket", pocket, M["Canvas"], bevel=0.03, segments=2, angle=35)
    add("PocketFlap", flap, M["CanvasDark"], bevel=0.025, segments=2, angle=35)
    for i, (sp, sf) in enumerate(sides):
        add(f"SidePocket{i}", sp, M["Canvas"], bevel=0.03, segments=2, angle=35)
        add(f"SideFlap{i}", sf, M["CanvasDark"], bevel=0.02, segments=2, angle=35)

    # lid straps: over the lid top, down the outer face to buckles on leather tabs
    for i, x in enumerate((-0.3, 0.3)):
        pts = [on_surface((x, y, 2.0), (0, 0, -1), 0.012) for y in (0.95, 1.08, 1.18)]
        pts.append(on_surface((x, 1.9, 1.4), (0, -1, -0.9), 0.012))
        pts += [on_surface((x, 3.0, z), (0, -1, 0), 0.012) for z in (0.6, 0.48, 0.38, 0.3, 0.2)]
        add(f"LidStrap{i}", W.ribbon(pts, 0.11, 0.014, side=(1, 0, 0)), M["Webbing"], bevel=0.0)
        tab = [on_surface((x, 3.0, z), (0, -1, 0), 0.01) for z in (0.19, 0.12, 0.05, 0.01)]
        add(f"LidTab{i}", W.ribbon(tab, 0.12, 0.016, side=(1, 0, 0)), M["Leather"], bevel=0.0)
        bpos = on_surface((x, 3.0, 0.13), (0, -1, 0), 0.03)
        add(f"LidBuckle{i}", W.rect_frame(0.16, 0.11, 0.022, 0.022, tuple(bpos)), M["Metal"], bevel=0.004, segments=1)

    # pocket strap down the middle of the flap
    pts = [on_surface((0.0, 2.0, 0.4), (0, -1, -0.6), 0.012)]
    pts += [on_surface((0.0, 3.0, z), (0, -1, 0), 0.012) for z in (-0.12, -0.22, -0.3)]
    add("PocketStrap", W.ribbon(pts, 0.1, 0.014, side=(1, 0, 0)), M["Webbing"], bevel=0.0)
    ptab = [on_surface((0.0, 3.0, z), (0, -1, 0), 0.01) for z in (-0.3, -0.38, -0.46)]
    add("PocketTab", W.ribbon(ptab, 0.11, 0.016, side=(1, 0, 0)), M["Leather"], bevel=0.0)
    bpos = on_surface((0.0, 3.0, -0.33), (0, -1, 0), 0.03)
    add("PocketBuckle", W.rect_frame(0.15, 0.1, 0.02, 0.022, tuple(bpos)), M["Metal"], bevel=0.004, segments=1)

    # shoulder straps: up the back panel, over the shoulder between head and arm, down the chest
    path_yz = [(BACK + 0.015, 0.45), (BACK + 0.015, 0.82), (0.645, 0.905), (0.6, 0.955), (0.45, 0.962), (0.15, 0.965),
               (-0.15, 0.965), (-0.45, 0.962), (-0.6, 0.955), (-0.645, 0.905), (-0.655, 0.82), (-0.655, 0.5),
               (-0.655, 0.15), (-0.655, -0.12)]
    pad_yz = [p for p in path_yz if p[1] > 0.2] + [(-0.662, 0.22)]
    web_yz = [(-0.655, 0.3), (-0.655, 0.15), (-0.655, -0.12)]
    for i, x in enumerate((-0.76, 0.76)):
        pad = [(x * (1.0 if y > -0.5 else 0.97), y, z) for y, z in pad_yz]
        k = len(pad)
        # wider and thicker over the shoulder, narrowing toward both ends
        add(f"ShoulderPad{i}", W.ribbon(pad, 0.25, 0.05, side=(1, 0, 0)), M["CanvasDark"], bevel=0.016, segments=2,
            angle=40)
        web = [(x * 0.96, y - 0.008, z) for y, z in web_yz]
        add(f"Shoulder{i}", W.ribbon(web, 0.16, 0.014, side=(1, 0, 0)), M["Webbing"], bevel=0.0)
        add(f"Adjuster{i}", W.rect_frame(0.26, 0.1, 0.022, 0.024, (x * 0.96, -0.69, -0.08)), M["Metal"], bevel=0.004,
            segments=1)
        tail = [(x * 0.96, -0.685, z) for z in (-0.06, -0.2, -0.34)]
        add(f"Tail{i}", W.ribbon(tail, 0.17, 0.012, side=(1, 0, 0)), M["Webbing"], bevel=0.0)
    sternum = [(x, -0.692, 0.3) for x in (-0.8, -0.4, 0.0, 0.4, 0.8)]
    add("Sternum", W.ribbon(sternum, 0.075, 0.012, side=(0, 0, 1)), M["Webbing"], bevel=0.0)
    add("SternumBuckle", W.rect_frame(0.14, 0.11, 0.02, 0.022, (0.0, -0.705, 0.3)), M["Metal"], bevel=0.004,
        segments=1)

    # grab handle on the lid
    top = on_surface((0.0, 0.8, 2.0), (0, 0, -1), 0.0)
    handle = [(x, 0.8, top.z + h) for x, h in ((-0.17, 0.0), (-0.12, 0.07), (0.0, 0.1), (0.12, 0.07), (0.17, 0.0))]
    add("Handle", W.ribbon(handle, 0.07, 0.016, side=(0, 1, 0)), M["Webbing"], bevel=0.0)

    # the bedroll and its two straps
    add("Bedroll", W.cyl_x(0.17, 1.42, -ROLL_C[0], ROLL_C[1], seg=18), M["Wool"], bevel=0.03, segments=3, angle=40)
    for i, x in enumerate((-0.45, 0.45)):
        loop = [(x, ROLL_C[0] + 0.184 * math.cos(a), ROLL_C[1] + 0.184 * math.sin(a))
                for a in (2 * math.pi * k / 20 for k in range(20))]
        add(f"RollStrap{i}", W.ribbon(loop, 0.08, 0.012, side=(1, 0, 0), closed=True), M["Leather"], bevel=0.0)
        add(f"RollBuckle{i}", W.rect_frame(0.1, 0.1, 0.018, 0.02, (x, ROLL_C[0] + 0.2, ROLL_C[1] - 0.04)), M["Metal"],
            bevel=0.003, segments=1)
    probe.free()
    return parts


def attachments():
    return {
        "Mount": Vector((0, 0, 0)),
        "BodyBack": Vector((0, 0.5, 0)),
    }


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    rig_col = bpy.data.collections.new("FitRig")
    scene.collection.children.link(rig_col)
    W.r15_fit_rig(rig_col)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    tgt = Vector((0, 0.55, -0.1))
    shots = [
        ("back34", (3.0, 4.4, 1.6), tuple(tgt), dict(lens=45), (1600, 1200)),
        ("side", (6.0, 0.3, -0.2), (0, 0.3, -0.2), dict(ortho=4.4), (1400, 1400)),
        ("front34", (-2.6, -4.6, 1.4), (0, -0.2, 0.0), dict(lens=45), (1600, 1200)),
        ("close", (1.4, 2.6, 0.5), (0, 1.15, -0.1), dict(lens=45), (1600, 1200)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body",), attachments(), shots, W.FLAT,
             notes="UpperTorso space: weld at the UpperTorso centre with no offset (Mount), or use BodyBack.")


if __name__ == "__main__":
    main()
