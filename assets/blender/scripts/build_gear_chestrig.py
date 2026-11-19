"""Canvas chest rig for AFTERGROWTH (the ChestRig gear slot), fitted to the blocky R15 chest.

    blender -b --factory-startup --python assets/blender/scripts/build_gear_chestrig.py -- . [geo|mat|full]

UpperTorso space like the rucksack: origin at the chest's centre, -Y forward, Z up, studs. The clothed
chest's front face is at -0.62, so the backing panel sits at -0.63..-0.69 and everything else
stands off it.

A canvas backing panel carrying three AK magazine pouches (flaps closed by a leather loop over a
wooden toggle), two small utility pouches with snap flaps, an H-harness of webbing over the
shoulders (between the head and the arms) and down the back, and a waist strap all the way round
with a steel buckle. The renders put it on the R15 fit rig.

Mesh: ChestRig_Body (one texture set). Attachments: Mount (UpperTorso centre, no offset) and
BodyFront (lines up with R15's BodyFrontAttachment).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
STAGE = ARGS[1] if len(ARGS) > 1 else "full"
NAME = "ChestRig"

FRONT = -0.63  # just in front of the clothed chest (-0.62)
BACKF = 0.64  # just behind it
SIDE = 1.135  # just outside the clothed chest's sides (1.12)


def materials():
    return {
        "Canvas": W.make_material("Rig_Canvas", "Fabric", base="#5f5b40", dark="#433f2b", bleach="#7c7658",
                                  bottom=-0.62, mud_amt=0.45),
        "Webbing": W.make_material("Rig_Webbing", "Canvas", base="#55523a", dark="#3a3826"),
        "Leather": W.make_material("Rig_Leather", "Leather"),
        "Metal": W.make_material("Rig_Metal", "Parkerized"),
        "Wood": W.make_material("Rig_Wood", "Wood", light="#8a6a44", dark="#3a2414", lacquer=0.6, ring_scale=30.0),
    }


def loop_path(z, y0, y1, x, r=0.06, n=4):
    """A rectangle with rounded corners round the torso at height z (closed path)."""
    pts = []
    corners = [(x - r, y1 - r, 0), (-x + r, y1 - r, 90), (-x + r, y0 + r, 180), (x - r, y0 + r, 270)]
    for cx, cy, a0 in corners:
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    panel = W.pillow_box((-0.92, FRONT - 0.06, -0.62), (0.92, FRONT, 0.12), cuts=4, bulge=(0.01, 0.012, 0.01),
                         wrinkle=0.006)
    add("Panel", panel, M["Canvas"], bevel=0.02, segments=2, angle=35)

    # three magazine pouches, flaps closed with a leather loop over a wooden toggle
    for i, x in enumerate((-0.4, 0.0, 0.4)):
        pouch = W.pillow_box((x - 0.17, -0.94, -0.58), (x + 0.17, FRONT - 0.05, 0.02), cuts=4,
                             bulge=(0.02, 0.04, 0.012), wrinkle=0.008, seed=2.0 + i)
        add(f"MagPouch{i}", pouch, M["Canvas"], bevel=0.025, segments=2, angle=35)
        flap = W.pillow_box((x - 0.185, -0.965, -0.08), (x + 0.185, FRONT - 0.045, 0.085), cuts=2,
                            bulge=(0.008, 0.012, 0.02), seed=5.0 + i)
        add(f"MagFlap{i}", flap, M["Canvas"], bevel=0.018, segments=2, angle=35)
        loop = [(x, -0.972, z) for z in (-0.02, -0.08, -0.13)] + [(x, -0.985, -0.165)]
        add(f"Loop{i}", W.ribbon(loop, 0.05, 0.012, side=(1, 0, 0)), M["Leather"], bevel=0.0)
        add(f"Toggle{i}", W.cyl_x(0.024, 0.13, 0.955, -0.19, xc=x, seg=10), M["Wood"], bevel=0.008, segments=2,
            angle=30)
        add(f"ToggleCord{i}", W.ribbon([(x, -0.945, -0.19), (x, -0.958, -0.21), (x, -0.952, -0.26)], 0.03, 0.01,
                                      side=(1, 0, 0)), M["Leather"], bevel=0.0)

    # two utility pouches with snap flaps
    for i, x in enumerate((-0.74, 0.74)):
        pouch = W.pillow_box((x - 0.13, -0.88, -0.5), (x + 0.13, FRONT - 0.05, -0.06), cuts=3,
                             bulge=(0.02, 0.03, 0.01), wrinkle=0.006, seed=9.0 + i)
        add(f"UtilPouch{i}", pouch, M["Canvas"], bevel=0.022, segments=2, angle=35)
        flap = W.pillow_box((x - 0.14, -0.9, -0.17), (x + 0.14, FRONT - 0.045, -0.03), cuts=2,
                            bulge=(0.006, 0.01, 0.015), seed=11.0 + i)
        add(f"UtilFlap{i}", flap, M["Canvas"], bevel=0.016, segments=2, angle=35)
        add(f"Snap{i}", W.tube(0.9, 0.918, 0.026, v=-0.13, xc=x, seg=12), M["Metal"], bevel=0.004, segments=1)

    # H-harness: over the shoulders (between head and arm), down the back, a cross strap between
    path_yz = [(FRONT - 0.04, 0.08), (FRONT - 0.03, 0.55), (-0.645, 0.82), (-0.645, 0.9), (-0.6, 0.95), (-0.45, 0.958),
               (0.0, 0.96), (0.45, 0.958), (0.6, 0.95), (0.645, 0.9), (0.655, 0.8), (0.655, 0.3), (0.655, -0.42)]
    for i, x in enumerate((-0.74, 0.74)):
        pts = [(x * (0.95 if y < -0.66 else 1.0), y, z) for y, z in path_yz]
        add(f"Harness{i}", W.ribbon(pts, 0.13, 0.016, side=(1, 0, 0)), M["Webbing"], bevel=0.0)
        add(f"Slider{i}", W.rect_frame(0.17, 0.08, 0.018, 0.02, (x * 0.95, -0.69, 0.4)), M["Metal"], bevel=0.003,
            segments=1)
    cross = [(x, BACKF + 0.03, 0.25) for x in (-0.8, -0.4, 0.0, 0.4, 0.8)]
    add("BackCross", W.ribbon(cross, 0.1, 0.014, side=(0, 0, 1)), M["Webbing"], bevel=0.0)

    # waist strap all the way round, buckled at the front left
    waist = loop_path(-0.5, FRONT - 0.035, BACKF + 0.02, SIDE + 0.01)
    add("Waist", W.ribbon(waist, 0.11, 0.016, side=(0, 0, 1), closed=True), M["Webbing"], bevel=0.0)
    add("WaistBuckle", W.rect_frame(0.2, 0.15, 0.024, 0.024, (0.98, -0.705, -0.5)), M["Metal"], bevel=0.004,
        segments=1)
    tail = [(0.98 + d, -0.7, -0.5) for d in (0.0, 0.06, 0.12)]
    add("WaistTab", W.ribbon(tail, 0.1, 0.018, side=(0, 0, 1)), M["Leather"], bevel=0.0)
    return parts


def attachments():
    return {
        "Mount": Vector((0, 0, 0)),
        "BodyFront": Vector((0, -0.5, 0)),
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
    shots = [
        ("front34", (-2.8, -4.4, 1.3), (0, -0.6, -0.15), dict(lens=45), (1600, 1200)),
        ("side", (6.0, -0.2, -0.2), (0, -0.2, -0.2), dict(ortho=4.4), (1400, 1400)),
        ("back34", (3.0, 4.4, 1.4), (0, 0.4, 0.0), dict(lens=45), (1600, 1200)),
        ("close", (-1.2, -2.6, 0.4), (0, -0.8, -0.2), dict(lens=45), (1600, 1200)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body",), attachments(), shots, W.FLAT,
             notes="UpperTorso space: weld at the UpperTorso centre with no offset (Mount), or use BodyFront.")


if __name__ == "__main__":
    main()
