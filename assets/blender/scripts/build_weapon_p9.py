"""P9 Sidearm: a worn post-war steel service pistol (9x18, 9 rounds in game), for AFTERGROWTH.

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_p9.py -- . [geo|mat|full]

Drawn from Hi-Power-class proportions in millimetres (x forward from the back of the slide, y up
from the bore), scaled to studs around the middle of the grip: 4.3 studs per metre so the pistol is
~0.85 studs like the P9 it replaces; widths x1.5 so the grip is ~0.2 across in a 1-stud hand.

Meshes (one texture set): P9_Body (frame, grips, controls), P9_Slide (cycles on firing),
P9_Magazine (drops on reload), P9_Hammer (cocks).
Attachments: Grip (origin), Muzzle, Sight (rear notch), Eject, MagWell, Lanyard.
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
NAME = "P9"

S = 0.0043
G = (16.0, -64.0)  # middle of the grip
RIGHT, LEFT = -1.0, 1.0
SLIDE_W = 0.12
FRAME_W = 0.11
GRIP_W = 0.14  # frame at the grip; panels add to this


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


def PL(pts):
    return [(U(x), V(y)) for x, y in pts]


def materials():
    return {
        "Steel": W.make_material("P9_Steel", "Steel", base="#2b2e33", tint="#353940", wear_amt=1.15, oxid_amt=0.15),
        "Frame": W.make_material("P9_Frame", "Steel", base="#2e3034", tint="#373a3f", rough=(0.4, 0.55), oxid_amt=0.15),
        "Grips": W.make_material("P9_Grips", "Bakelite", base="#2e120b", light="#42190f", checker=260.0),
        "Mag": W.make_material("P9_Mag", "Paint", base="#191a1c"),
    }


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # ---------------- slide (its own mesh)
    slide = [(0, -12), (190, -12), (193, -9), (193, 10), (186, 15), (40, 16), (10, 16), (2, 12), (0, 6)]
    add("Slide", W.prism(PL(slide), SLIDE_W), M["Steel"], bevel=0.006, group="Slide")
    for i in range(7):
        x = 10 + i * 4.6
        for side in (-1, 1):
            add(f"Serr{i}{side}", W.prism(PL([(x, -8), (x + 2.2, -8), (x + 2.2, 12), (x, 12)]), 0.008,
                                          xc=side * (SLIDE_W / 2 + 0.002)), M["Steel"], bevel=0.0, group="Slide")
    add("FrontSight", W.prism(PL([(176, 15), (188, 15), (188, 22), (180, 22)]), 0.03), M["Steel"], bevel=0.003,
        group="Slide")
    for side in (-1, 1):
        add(f"RearSight{side}", W.prism(PL([(8, 15), (20, 15), (20, 22), (10, 22)]), 0.035,
                                         xc=side * 0.03), M["Steel"], bevel=0.003, group="Slide")
    add("RearSightBase", W.prism(PL([(8, 15), (20, 15), (20, 18), (8, 18)]), 0.095), M["Steel"], bevel=0.002,
        group="Slide")
    add("Barrel", W.tube(U(182), U(195), 0.028, v=V(0), seg=14), M["Steel"], bevel=0.002, group="Slide")
    add("Bore", W.tube(U(194.5), U(195.5), 0.017, v=V(0), seg=12), M["Mag"], bevel=0.0, group="Slide")

    # ---------------- frame
    frame = [(-6, -12), (186, -12), (186, -22), (140, -24), (124, -25), (90, -26), (64, -20), (60, -18), (8, -18),
             (-4, -22), (-10, -24), (-10, -14)]
    add("Frame", W.prism(PL(frame), FRAME_W), M["Frame"], bevel=0.005)
    guard = [(64, -20), (67, -34), (76, -45), (92, -49), (112, -47), (122, -38), (121, -24), (114, -24), (115, -35),
             (108, -41), (94, -42), (81, -39), (74, -31), (72, -20)]
    add("TriggerGuard", W.prism(PL(guard), 0.07), M["Frame"], bevel=0.004)
    add("Trigger", W.prism(PL([(88, -24), (95, -24), (94, -33), (89, -40), (84, -38), (88, -32)]), 0.04),
        M["Steel"], bevel=0.003)
    grip = [(8, -18), (64, -20), (60, -40), (52, -70), (44, -100), (41, -112), (-20, -114), (-24, -104),
            (-20, -78), (-13, -52), (-8, -34), (-4, -22)]

    def grip_taper(u, v):
        return 1.0 + 0.08 * max(0.0, min(1.0, (V(-20) - v) / 0.35))

    add("GripFrame", W.prism(PL(grip), GRIP_W, taper=grip_taper), M["Frame"], bevel=0.008, segments=2)
    panel = [(4, -28), (54, -31), (49, -60), (42, -92), (39, -104), (-16, -106), (-19, -98), (-15, -76),
             (-8, -50), (-3, -34)]
    for side in (-1, 1):
        add(f"GripPanel{side}", W.prism(PL(panel), 0.026, xc=side * (GRIP_W / 2 + 0.008)), M["Grips"], bevel=0.011,
            segments=3, angle=25)
        add(f"GripScrew{side}", W.cyl_x(0.016, 0.012, U(16), V(-66), xc=side * (GRIP_W / 2 + 0.024), seg=10),
            M["Steel"], bevel=0.003, segments=1)
    add("Tang", W.prism(PL([(-4, -14), (8, -14), (8, -22), (-4, -26), (-14, -26), (-14, -20)]), 0.09), M["Frame"],
        bevel=0.004)
    # controls on the left (holder's thumb side), lanyard ring at the heel
    add("SlideStop", W.prism(PL([(70, -16), (104, -16), (108, -12), (104, -8), (88, -8), (70, -12)]), 0.014,
                             xc=LEFT * (FRAME_W / 2 + 0.008)), M["Steel"], bevel=0.003)
    add("SlideStopPin", W.cyl_x(0.016, 0.02, U(100), V(-14), xc=RIGHT * (FRAME_W / 2 + 0.004), seg=10), M["Steel"],
        bevel=0.0)
    add("Safety", W.prism(PL([(-2, -12), (14, -10), (26, -12), (26, -18), (8, -20), (-2, -18)]), 0.014,
                          xc=LEFT * (FRAME_W / 2 + 0.008)), M["Steel"], bevel=0.003)
    add("MagRelease", W.cyl_x(0.024, 0.02, U(62), V(-30), xc=LEFT * (GRIP_W / 2 + 0.006), seg=12), M["Steel"],
        bevel=0.004, segments=1)
    add("LanyardLoop", W.ring_x(0.03, 0.019, 0.016, U(-24), V(-118), xc=0.0), M["Steel"], bevel=0.0)

    # ---------------- hammer (its own mesh)
    add("Hammer", W.prism(PL([(-4, -6), (6, -6), (6, 6), (2, 16), (-8, 20), (-12, 16), (-8, 8)]), 0.06), M["Steel"],
        bevel=0.004, group="Hammer")

    # ---------------- magazine (its own mesh): the base shows below the grip
    add("MagBase", W.prism(PL([(-19, -112), (43, -110), (44, -118), (-21, -120)]), 0.15), M["Mag"], bevel=0.006,
        group="Magazine")
    add("MagBody", W.prism(PL([(6, -20), (52, -22), (40, -100), (41, -112), (-18, -114), (-12, -80), (0, -40)]), 0.1),
        M["Mag"], bevel=0.004, group="Magazine")
    return parts


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Muzzle": Vector((0, -U(196), V(0))),
        "Sight": Vector((0, -U(14), V(21))),
        "Eject": Vector((RIGHT * (SLIDE_W / 2 + 0.01), -U(92), V(8))),
        "MagWell": Vector((0, -U(12), V(-114))),
        "Lanyard": Vector((0, -U(-24), V(-118))),
    }


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    slide = bpy.data.objects["Slide"]
    cutters = [W.boolean_cut(slide, W.box((0.06, 42 * S, 12 * S), (RIGHT * (SLIDE_W / 2), -U(92), V(9))), "PortCut")]
    mid = Vector((0, -U(80), V(-50)))
    shots = [
        ("side", (-1.6, mid.y, mid.z), (0, mid.y, mid.z), dict(ortho=1.15), (1600, 1000)),
        ("34", (0.85, mid.y - 0.9, mid.z + 0.45), tuple(mid), dict(lens=55), (1600, 1000)),
        ("close", (-0.55, mid.y + 0.25, mid.z + 0.3), tuple(mid + Vector((0, 0, 0.05))), dict(lens=50),
         (1600, 1000)),
        ("left", (0.95, mid.y + 0.6, mid.z + 0.35), tuple(mid), dict(lens=55), (1600, 1000)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body", "Slide", "Magazine", "Hammer"), attachments(), shots, W.FLAT,
             notes="Body/Slide/Magazine/Hammer share one texture set; Grip is the origin.", cutters=cutters)


if __name__ == "__main__":
    main()
