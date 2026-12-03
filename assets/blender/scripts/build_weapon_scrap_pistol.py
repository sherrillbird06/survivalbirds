"""Scrap Pistol: a makeshift pistol built at a workbench from scrap, for AFTERGROWTH.

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_scrap_pistol.py -- . [geo|mat|full]

A length of galvanised water pipe for a barrel, screwed into a pipe coupling at the muzzle and
held to a folded sheet-steel receiver by two hose clamps and a welded strap; a planed block of
scrap timber for a grip, held on with carriage bolts; a bent-wire trigger guard; a bolt-and-nut
cocking handle in a slot; a welded box magazine in chipped olive paint; black electrical tape
round the joint where the pipe meets the receiver. Rust in every seam.

Laid out on the P9's points (same millimetre frame and scale: 4.3 studs per metre, x forward from
the back of the receiver, y up from the bore, grip centre at (16, -64)), so the pistol holds,
aims and reloads like the P9 it borrows its action from (Config/Weapons P9Sidearm).

Meshes (one texture set): ScrapPistol_Body, ScrapPistol_Slide (the cocking handle, cycles on
firing), ScrapPistol_Magazine (drops on reload), ScrapPistol_Hammer (the striker, cocks).
Attachments: Grip (origin), Muzzle, Sight, Eject, MagWell, Lanyard.
"""

import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
STAGE = ARGS[1] if len(ARGS) > 1 else "full"
NAME = "ScrapPistol"

S = 0.0043
G = (16.0, -64.0)  # middle of the grip, as on the P9
RIGHT, LEFT = -1.0, 1.0
REC_W = 0.13  # the folded receiver box, studs across
GRIP_W = 0.17


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


def PL(pts):
    return [(U(x), V(y)) for x, y in pts]


def materials():
    return {
        # raw mild steel gone brown: the receiver, strap, clamps and bolts
        "Steel": W.make_material("ScrapP_Steel", "Steel", base="#1c1916", tint="#26211c", wear="#6e6a64",
                                 rough=(0.36, 0.52), wear_amt=0.9, oxid_amt=1.0),
        # galvanised pipe: duller, paler, white-rusted
        "Pipe": W.make_material("ScrapP_Pipe", "Steel", base="#252523", tint="#2e2d2a", wear="#76746e",
                                rough=(0.38, 0.52), wear_amt=0.8, oxid_amt=0.7),
        "Wood": W.make_material("ScrapP_Wood", "Wood", light="#5a2e16", dark="#1c0e07", lacquer=0.3,
                                ring_scale=9.0),
        "Tape": W.make_material("ScrapP_Tape", "Tape", base="#2b2b29", dark="#141412", turns=11.0),
        "Paint": W.make_material("ScrapP_Paint", "Paint", base="#2a3322", steel="#5c574f"),
        "Dark": W.make_material("ScrapP_Dark", "Paint", base="#0d0d0e", steel="#2a2a2a"),
    }


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # ---------------- barrel: galvanised pipe, coupling at the muzzle
    PIPE_R = 0.048
    add("Pipe", W.tube(U(40), U(182), PIPE_R, v=V(0), seg=18), M["Pipe"], bevel=0.003)
    add("Coupling", W.tube(U(176), U(196), 0.061, v=V(0), seg=20), M["Pipe"], bevel=0.006, segments=1)
    add("CouplingBand", W.tube(U(184), U(188), 0.064, v=V(0), seg=20), M["Pipe"], bevel=0.002, segments=1)
    add("Bore", W.tube(U(195.4), U(196.4), 0.03, v=V(0), seg=14), M["Dark"], bevel=0.0)
    # thread showing between the pipe and the coupling
    for i in range(4):
        x = 168 + i * 2.2
        add(f"Thread{i}", W.tube(U(x), U(x + 1.1), PIPE_R + 0.004, v=V(0), seg=18), M["Pipe"], bevel=0.0)

    # ---------------- receiver: a box folded from sheet, welded along the bottom
    rec = [(-6, -16), (72, -16), (76, -12), (76, 16), (70, 20), (2, 20), (-6, 14)]
    add("Receiver", W.prism(PL(rec), REC_W), M["Steel"], bevel=0.005, segments=2)
    add("WeldSeam", W.prism(PL([(-4, -18), (74, -18), (74, -15), (-4, -15)]), REC_W * 0.55), M["Steel"],
        bevel=0.004, segments=2)
    # the pipe goes into a collar on the receiver's face
    add("Collar", W.tube(U(70), U(86), 0.06, v=V(0), seg=12), M["Steel"], bevel=0.004, segments=1)
    # rivets along the fold, both sides
    for i, (x, y) in enumerate([(4, 12), (24, 12), (44, 12), (64, 12), (4, -10), (34, -10), (64, -10)]):
        for side in (-1, 1):
            add(f"Rivet{i}{side}", W.cyl_x(0.012, 0.012, U(x), V(y), xc=side * (REC_W / 2 + 0.003), seg=10, r1=0.008),
                M["Steel"], bevel=0.0)
    # cocking slot cut along the right side (a dark strip read as the slot)
    add("Slot", W.prism(PL([(8, 6), (58, 6), (58, 11), (8, 11)]), 0.006, xc=RIGHT * (REC_W / 2 + 0.001)), M["Dark"],
        bevel=0.0)

    # ---------------- the strap welded under the barrel, and two hose clamps over it
    add("Strap", W.prism(PL([(70, -18), (176, -18), (180, -14), (176, -12), (70, -12)]), 0.05), M["Steel"],
        bevel=0.004)
    for i, x in enumerate((104, 150)):
        add(f"Clamp{i}", W.tube(U(x), U(x + 7), PIPE_R + 0.011, v=V(-2), seg=18), M["Steel"], bevel=0.002,
            segments=1)
        add(f"ClampScrew{i}", W.box((0.05, 6 * S, 0.035), (LEFT * (PIPE_R + 0.03), -U(x + 3.5), V(2))), M["Steel"],
            bevel=0.004, segments=1)
        add(f"ClampScrewHead{i}", W.cyl_x(0.016, 0.02, U(x + 3.5), V(2), xc=LEFT * (PIPE_R + 0.062), seg=8),
            M["Steel"], bevel=0.002, segments=1)

    # ---------------- tape round the joint where the pipe meets the collar
    add("Tape", W.tube(U(84), U(100), PIPE_R + 0.008, v=V(0), seg=18), M["Tape"], bevel=0.003, segments=1)

    # ---------------- sights: a nail driven up through the coupling, a notched strip at the back
    add("FrontNail", W.prism(PL([(186, 12), (190, 12), (189.4, 22), (186.6, 22)]), 0.018), M["Steel"], bevel=0.002,
        segments=1)
    add("NailHead", W.tube(U(186.4), U(189.6), 0.012, v=V(23), seg=8), M["Steel"], bevel=0.002, segments=1)
    for side in (-1, 1):
        add(f"RearNotch{side}", W.prism(PL([(8, 20), (20, 20), (19, 25), (9, 25)]), 0.032, xc=side * 0.03), M["Steel"],
            bevel=0.003, segments=1)

    # ---------------- grip: a planed block of scrap wood, bolted on
    grip = [(6, -16), (58, -16), (55, -40), (50, -70), (46, -100), (44, -112), (-18, -114), (-22, -104),
            (-18, -78), (-12, -52), (-6, -30), (-4, -16)]

    def swell(u, v):
        return 1.0 + 0.06 * max(0.0, min(1.0, (V(-30) - v) / 0.3))

    add("Grip", W.prism(PL(grip), GRIP_W, taper=swell), M["Wood"], bevel=0.012, segments=2, angle=30)
    for i, (x, y) in enumerate([(22, -34), (14, -88)]):
        for side in (-1, 1):
            add(f"BoltHead{i}{side}", W.cyl_x(0.02, 0.014, U(x), V(y), xc=side * (GRIP_W / 2 + 0.012), seg=10),
                M["Steel"], bevel=0.004, segments=1)
        add(f"Nut{i}", W.cyl_x(0.024, 0.016, U(x), V(y), xc=RIGHT * (GRIP_W / 2 + 0.02), seg=6), M["Steel"],
            bevel=0.003, segments=1)

    # ---------------- bent-wire trigger guard and a strip trigger
    guard = [(58, -16), (62, -30), (72, -42), (90, -47), (112, -45), (120, -36), (120, -18), (115, -18), (115, -33),
             (109, -40), (92, -42), (76, -37), (67, -28), (64, -16)]
    add("TriggerGuard", W.prism(PL(guard), 0.035), M["Steel"], bevel=0.008, segments=3, angle=20)
    add("Trigger", W.prism(PL([(86, -16), (93, -16), (92, -26), (88, -36), (83, -35), (86, -26)]), 0.04), M["Steel"],
        bevel=0.004)

    # wire lanyard loop at the heel
    add("LanyardLoop", W.ring_x(0.03, 0.02, 0.016, U(-24), V(-118), xc=0.0), M["Steel"], bevel=0.0)

    # ---------------- the cocking handle (its own mesh): a bolt through the slot, a nut on the end
    add("HandleStem", W.cyl_x(0.016, 0.07, U(46), V(8.5), xc=RIGHT * (REC_W / 2 + 0.03), seg=10), M["Steel"],
        bevel=0.0, group="Slide")
    add("HandleNut", W.cyl_x(0.03, 0.036, U(46), V(8.5), xc=RIGHT * (REC_W / 2 + 0.07), seg=6), M["Steel"],
        bevel=0.004, segments=1, group="Slide")
    add("BoltBody", W.tube(U(4), U(66), 0.028, v=V(8.5), xc=0.0, seg=12), M["Steel"], bevel=0.003, segments=1,
        group="Slide")

    # ---------------- striker (its own mesh): a bent bolt sticking out the back
    add("Striker", W.prism(PL([(-12, 0), (-2, 0), (-2, 10), (-6, 18), (-14, 20), (-17, 15), (-12, 8)]), 0.05),
        M["Steel"], bevel=0.005, group="Hammer")

    # ---------------- magazine (its own mesh): welded box, chipped paint, base below the grip
    add("MagBody", W.prism(PL([(6, -18), (48, -20), (42, -100), (42, -126), (-16, -128), (-14, -86), (-2, -40)]),
                           0.11), M["Paint"], bevel=0.005, group="Magazine")
    add("MagBase", W.prism(PL([(-19, -124), (46, -122), (47, -132), (-21, -134)]), 0.15), M["Paint"], bevel=0.006,
        segments=2, group="Magazine")
    add("MagWeld", W.prism(PL([(-16, -121), (43, -119), (43, -123), (-16, -125)]), 0.118), M["Steel"], bevel=0.003,
        segments=1, group="Magazine")
    return parts


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Muzzle": Vector((0, -U(196), V(0))),
        "Sight": Vector((0, -U(14), V(21))),
        "Eject": Vector((RIGHT * (REC_W / 2 + 0.01), -U(40), V(8))),
        "MagWell": Vector((0, -U(12), V(-114))),
        "Lanyard": Vector((0, -U(-24), V(-118))),
    }


FLAT = dict(W.FLAT)


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    mid = Vector((0, -U(80), V(-50)))
    shots = [
        ("side", (-1.6, mid.y, mid.z), (0, mid.y, mid.z), dict(ortho=1.25), (1600, 1000)),
        ("34", (0.85, mid.y - 0.9, mid.z + 0.45), tuple(mid), dict(lens=55), (1600, 1000)),
        ("close", (-0.55, mid.y + 0.25, mid.z + 0.3), tuple(mid + Vector((0, 0, 0.05))), dict(lens=50),
         (1600, 1000)),
        ("left", (0.95, mid.y + 0.6, mid.z + 0.35), tuple(mid), dict(lens=55), (1600, 1000)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body", "Slide", "Magazine", "Hammer"), attachments(), shots, FLAT,
             notes="Body/Slide/Magazine/Hammer share one texture set; Grip is the origin; P9 points.")


if __name__ == "__main__":
    main()
