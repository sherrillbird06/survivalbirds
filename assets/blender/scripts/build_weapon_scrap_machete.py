"""Scrap Machete: a makeshift machete built at a workbench, for AFTERGROWTH, with its sheath.

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_scrap_machete.py -- . [geo|mat|full]

The blade is cut from an old two-man crosscut saw: a few of the saw's teeth still run along the
spine near the tip, the saw's rivet holes are left in it, the edge is ground bright on a wheel and
the rest is dark with rust and grinder scale. The tang is sandwiched between two slabs of scrap
plank held by three rivets, the front of the handle bound in black tape for grip, a paracord loop
through the butt. A parang-like blade, widening to the tip, angled off at the point.

The sheath is a strip of old tyre folded over the blade and stitched shut along the edge with
twisted wire, a tread showing on its face, a leather belt loop riveted at the throat. It is built in
the machete's own frame, so the blade sits inside it when both hang from the same mount.

Millimetres (x forward from the butt, y up from the handle axis) at 5 studs per metre, like the
knife: ~3.1 studs long. Thicknesses x1.6 for readability.

Meshes (one texture set): ScrapMachete_Body (the machete), ScrapMachete_Sheath.
Attachments: Grip (origin, middle of the handle), Tip, BladeBase, Pommel. The blade points -Z
with the edge down, like the knife.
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
NAME = "ScrapMachete"

S = 0.005
G = (66.0, 0.0)  # middle of the handle
BLADE_T = 0.036
HANDLE_W = 0.15
SHEATH_W = 0.11


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


def PL(pts):
    return [(U(x), V(y)) for x, y in pts]


def materials():
    return {
        # saw steel gone dark with rust and scale, the edge ground bright
        "Blade": W.make_material("Machete_Blade", "Steel", base="#2b2722", tint="#3a332b", wear="#9c9a95",
                                 rough=(0.42, 0.6), wear_amt=1.1, oxid_amt=1.3, band=(V(-22), V(-30), "#b3b4b6")),
        "Rivet": W.make_material("Machete_Rivet", "Steel", base="#4a3a2c", tint="#5a4636", wear="#a07850",
                                 rough=(0.36, 0.5), wear_amt=0.9, oxid_amt=0.8),
        "Wood": W.make_material("Machete_Wood", "Wood", light="#6a3c1e", dark="#22120a", lacquer=0.25,
                                ring_scale=8.0),
        "Tape": W.make_material("Machete_Tape", "Tape", base="#232321", dark="#121211", turns=14.0),
        "Cord": W.make_material("Machete_Cord", "Fabric", base="#3c4130", dark="#272a1f", bleach="#545a44",
                                weave=160.0, bottom=-1.0, mud_amt=0.4),
        "Rubber": W.make_material("Machete_Rubber", "Leather", base="#191918", dark="#0b0b0b", light="#383734"),
        "Wire": W.make_material("Machete_Wire", "Steel", base="#3a3a38", tint="#45443f", wear="#8c8a84",
                                rough=(0.38, 0.52), wear_amt=0.8, oxid_amt=1.0),
        "Leather": W.make_material("Machete_Leather", "Leather", base="#3a2617", dark="#1c120b", light="#5e4330"),
    }


# the blade's outline: straight spine, saw teeth near the tip, the point angled off, a belly that
# widens toward the tip, the edge running back to the handle
SPINE_Y = 17
TEETH = (360, 470)


def blade_outline():
    spine = [(118, SPINE_Y), (150, SPINE_Y)]
    x = TEETH[0]
    spine.append((x, SPINE_Y))
    while x + 10 <= TEETH[1]:
        spine += [(x + 3, SPINE_Y + 6), (x + 10, SPINE_Y)]
        x += 10
    spine += [(560, SPINE_Y), (574, SPINE_Y - 2)]
    point = [(606, -6), (604, -14)]
    belly = W.quad_bez((604, -14), (575, -44), (500, -42), 6)[1:]
    edge = W.quad_bez((500, -42), (300, -36), (160, -24), 6)[1:] + [(130, -21), (118, -20)]
    return spine + point + belly + edge


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # ---------------- the blade, ground thinner from the grind line down to the edge
    grind = V(-12)

    def blade_taper(u, v):
        k = 1.0 if v >= grind else max(0.16, 1.0 - (grind - v) / (grind - V(-40)) * 0.84)
        tip = max(0.0, (u - U(560)) / (U(606) - U(560)))
        return k * (1.0 - 0.5 * tip)

    cuts = [("v", grind), ("u", U(300)), ("u", U(520)), ("u", U(570))]
    add("Blade", W.prism(PL(blade_outline()), BLADE_T, taper=blade_taper, cuts=cuts), M["Blade"], bevel=0.003,
        segments=1, angle=20)
    # the tang runs back through the handle
    add("Tang", W.prism(PL([(8, 12), (120, 14), (120, -16), (8, -12)]), BLADE_T * 0.9), M["Blade"], bevel=0.002,
        segments=1)

    # ---------------- handle: two slabs of plank on the tang, three rivets, tape over the front
    slab = [(4, 14), (10, 19), (110, 19), (122, 16), (122, -18), (110, -21), (16, -21), (2, -15)]

    def swell(u, v):
        return 1.0 + 0.08 * math.sin(math.pi * max(0.0, min(1.0, (u - U(4)) / (U(122) - U(4)))))

    for side in (-1, 1):
        add(f"Slab{side}", W.prism(PL(slab), (HANDLE_W - BLADE_T) / 2, xc=side * (HANDLE_W + BLADE_T) / 4,
                                   taper=swell), M["Wood"], bevel=0.01, segments=2, angle=30)
    for i, x in enumerate((22, 62, 104)):
        add(f"Rivet{i}", W.cyl_x(0.022, HANDLE_W + 0.03, U(x), V(-1), seg=12), M["Rivet"], bevel=0.004, segments=1)

    def oval(rx, ry, n=16):
        return [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n)) for i in range(n)]

    add("Tape", W.section_sweep(oval(HANDLE_W / 2 + 0.024, 0.126), U(72), U(118), vc=V(-1), steps=4), M["Tape"],
        bevel=0.0)
    # a few turns of tape over the ricasso, where it was bound to stop the hand sliding up
    add("TapeFront", W.section_sweep(oval(BLADE_T / 2 + 0.014, 0.1), U(121), U(134), vc=V(-2), steps=2),
        M["Tape"], bevel=0.0)
    # paracord loop through the butt
    add("CordLoop", W.ring_x(0.075, 0.055, 0.03, U(-10), V(-4)), M["Cord"], bevel=0.0)
    add("CordKnot", W.tube(U(-2), U(10), 0.03, v=V(-2), seg=10), M["Cord"], bevel=0.004, segments=1)

    # ---------------- sheath: tyre rubber folded over the blade, wire-stitched, a belt loop
    # the rubber covers the blade from just ahead of the handle to past the point, the spine's teeth
    # hidden in its fold
    sheath = [(126, SPINE_Y + 7), (566, SPINE_Y + 7), (590, SPINE_Y + 2), (618, -6), (616, -18)]
    sheath += W.quad_bez((616, -18), (582, -54), (500, -51), 6)[1:]
    sheath += W.quad_bez((500, -51), (300, -44), (160, -32), 6)[1:] + [(126, -30)]

    def sheath_taper(u, v):
        # thicker over the blade's spine, pinched where it's stitched along the edge
        return 1.0 if v > V(-24) else max(0.45, 1.0 - (V(-24) - v) / (V(-24) - V(-50)) * 0.55)

    add("Sheath", W.prism(PL(sheath), SHEATH_W, taper=sheath_taper, cuts=[("v", V(-24)), ("u", U(300))]),
        M["Rubber"], bevel=0.01, segments=2, angle=30, group="Sheath")
    # the tread: raised blocks on the outer face
    for i in range(9):
        x = 160 + i * 46
        for side in (-1, 1):
            add(f"Tread{i}{side}", W.prism(PL([(x, 12), (x + 26, 12), (x + 30, -12), (x + 4, -12)]), 0.012,
                                           xc=side * (SHEATH_W / 2 + 0.003)), M["Rubber"], bevel=0.003, segments=1,
                group="Sheath")
    # wire stitches through both layers along the edge
    for i in range(16):
        t = i / 15
        x = 140 + t * 455
        y = -30 - 16 * math.sin(math.pi * min(1.0, t * 1.15)) * (0.6 + 0.4 * t)
        add(f"Stitch{i}", W.cyl_x(0.011, SHEATH_W * 0.75, U(x), V(y), seg=6), M["Wire"], bevel=0.0, group="Sheath")
    # the throat: a wire binding round the mouth, a leather loop for the belt riveted on
    add("Throat", W.prism(PL([(126, SPINE_Y + 9), (142, SPINE_Y + 9), (142, -33), (126, -32)]), SHEATH_W + 0.02),
        M["Wire"], bevel=0.004, segments=1, group="Sheath")
    # the hanger: a leather strap from the throat up past the handle, folded over the belt at the
    # top, on the side that lies against the body
    hang_x = SHEATH_W / 2 + 0.035
    add("Hanger", W.prism(PL([(64, 12), (176, 12), (176, -20), (64, -20)]), 0.028, xc=hang_x), M["Leather"],
        bevel=0.006, segments=2, group="Sheath")
    add("HangerFold", W.prism(PL([(52, 14), (70, 14), (74, -22), (52, -22)]), 0.075, xc=hang_x + 0.024),
        M["Leather"], bevel=0.012, segments=2, group="Sheath")
    for x in (150, 166):
        add(f"HangerRivet{x}", W.cyl_x(0.016, 0.09, U(x), V(-4), xc=hang_x - 0.02, seg=10), M["Rivet"],
            bevel=0.003, segments=1, group="Sheath")
    return parts


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Tip": Vector((0, -U(606), V(-8))),
        "BladeBase": Vector((0, -U(134), V(0))),
        "Pommel": Vector((0, -U(-8), V(-2))),
    }


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    blade = bpy.data.objects["Blade"]
    cutters = []
    # the saw's old rivet holes, left in the blade
    for i, (x, y) in enumerate(((250, 6), (420, -6))):
        cutters.append(W.boolean_cut(blade, W.cyl_x(0.03, 0.2, U(x), V(y), seg=14), f"Hole{i}"))
    mid = Vector((0, -U(300), V(-10)))
    shots = [
        ("side", (-2.6, mid.y, mid.z), (0, mid.y, mid.z), dict(ortho=3.3), (2000, 800)),
        ("34", (1.2, mid.y - 1.4, mid.z + 0.7), tuple(mid), dict(lens=50), (1600, 1000)),
        ("close", (-0.6, -U(80) + 0.2, 0.3), (0, -U(80), 0), dict(lens=50), (1600, 1000)),
        ("left", (1.6, mid.y + 0.9, 0.5), tuple(mid), dict(lens=50), (1600, 1000)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body", "Sheath"), attachments(), shots, W.FLAT,
             notes="Body and Sheath share one texture set; Grip is the origin, the blade points -Z with the edge "
                   "down; the sheath is built in the machete's frame.", cutters=cutters)


if __name__ == "__main__":
    main()
