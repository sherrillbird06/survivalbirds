"""Scrap Carbine: a makeshift carbine built at a workbench from scrap, for AFTERGROWTH.

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_scrap_carbine.py -- . [geo|mat|full]

A welded sheet-steel receiver with a seam down its belly and rivets along the folds; a length of
water pipe for a barrel inside a cut-down heat shroud of bigger pipe, the shroud drilled and held
by hose clamps; a pipe coupling for a muzzle with a nail for a front sight; a plank stock on two
welded flat bars, a strip of old tyre for a butt pad; a wooden pistol grip and a wooden block
under the shroud for the other hand, black tape where the hand goes; a welded box magazine in
chipped olive paint; a bolt-and-nut charging handle; the same canvas sling as the R-4.

Laid out on the R-4 (AK) points (same millimetre frame and scale: 4 studs per metre, x forward
from the butt, y up from the receiver's underside, grip at (296, -45)), so it holds, aims and
reloads like the R-4 it borrows its action from (Config/Weapons R4Carbine).

Meshes (one texture set): ScrapCarbine_Body, ScrapCarbine_Magazine (drops on reload),
ScrapCarbine_Bolt (the charging handle, cycles on firing), ScrapCarbine_Sling.
Attachments: Grip (origin), Muzzle, Sight, Foregrip, SlingFront, SlingRear, Eject, MagWell.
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
NAME = "ScrapCarbine"

S = 0.004
G = (296.0, -45.0)  # the grip hold point, as on the AK
REC_W = 0.19
REC_HALF = REC_W / 2
RIGHT, LEFT = -1.0, 1.0
BORE = 50.0  # bore height above the receiver's underside, mm


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


def PL(pts):
    return [(U(x), V(y)) for x, y in pts]


def materials():
    return {
        "Steel": W.make_material("ScrapC_Steel", "Steel", base="#1c1916", tint="#26211c", wear="#6e6a64",
                                 rough=(0.36, 0.52), wear_amt=0.9, oxid_amt=1.0),
        "Pipe": W.make_material("ScrapC_Pipe", "Steel", base="#252523", tint="#2e2d2a", wear="#76746e",
                                rough=(0.38, 0.52), wear_amt=0.8, oxid_amt=0.7),
        "Soot": W.make_material("ScrapC_Soot", "Steel", base="#1d1b19", tint="#24211e", wear="#6a665f",
                                rough=(0.38, 0.55), wear_amt=0.7, oxid_amt=0.8,
                                soot=(-U(820), -U(886))),
        "Wood": W.make_material("ScrapC_Wood", "Wood", light="#5a2e16", dark="#1c0e07", lacquer=0.3,
                                ring_scale=9.0),
        "Tape": W.make_material("ScrapC_Tape", "Tape", base="#2b2b29", dark="#141412", turns=10.0),
        "Paint": W.make_material("ScrapC_Paint", "Paint", base="#2a3322", steel="#5c574f"),
        "Rubber": W.make_material("ScrapC_Rubber", "Paint", base="#151514", steel="#2c2b29"),
        "Dark": W.make_material("ScrapC_Dark", "Paint", base="#0d0d0e", steel="#2a2a2a"),
        "Canvas": W.make_material("ScrapC_Canvas", "Canvas"),
    }


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # ---------------- receiver: welded sheet box
    rec = [(250, 0), (520, 0), (528, 8), (528, 58), (520, 66), (262, 66), (250, 56)]
    add("Receiver", W.prism(PL(rec), REC_W), M["Steel"], bevel=0.006, segments=2)
    add("BellySeam", W.prism(PL([(254, -3), (518, -3), (518, 2), (254, 2)]), REC_W * 0.5), M["Steel"], bevel=0.005,
        segments=2)
    add("TopCover", W.prism(PL([(270, 64), (510, 64), (510, 70), (270, 70)]), REC_W * 0.86), M["Steel"],
        bevel=0.004, segments=1)
    for i, (x, y) in enumerate([(266, 50), (300, 52), (340, 52), (380, 52), (500, 52), (266, 12), (330, 10),
                                (400, 10), (500, 12)]):
        for side in (-1, 1):
            if side == RIGHT and 412 <= x <= 478 and y > 40:
                continue  # the ejection port
            add(f"Rivet{i}{side}", W.cyl_x(0.014, 0.014, U(x), V(y), xc=side * (REC_HALF + 0.003), seg=10, r1=0.009),
                M["Steel"], bevel=0.0)
    add("Port", W.prism(PL([(414, 44), (474, 44), (474, 58), (414, 58)]), 0.006, xc=RIGHT * (REC_HALF + 0.001)),
        M["Dark"], bevel=0.0)
    add("HandleSlot", W.prism(PL([(440, 52), (500, 52), (500, 59), (440, 59)]), 0.006,
                              xc=RIGHT * (REC_HALF + 0.001)), M["Dark"], bevel=0.0)

    # ---------------- barrel: pipe in a drilled shroud of bigger pipe, coupling at the muzzle
    add("Pipe", W.tube(U(520), U(860), 0.052, v=V(BORE), seg=18), M["Pipe"], bevel=0.003)
    add("Collar", W.tube(U(520), U(548), 0.072, v=V(BORE), seg=16), M["Steel"], bevel=0.005, segments=1)
    add("Shroud", W.tube(U(548), U(760), 0.086, v=V(BORE), seg=20), M["Pipe"], bevel=0.005, segments=1)
    for i in range(6):
        x = 572 + i * 30
        if 584 < x < 660:
            continue  # under the tape
        for side in (-1, 1):
            add(f"Hole{i}{side}", W.cyl_x(0.02, 0.006, U(x), V(BORE + 6), xc=side * 0.0835, seg=12), M["Dark"],
                bevel=0.0)
    for i, x in enumerate((556, 744)):
        add(f"Clamp{i}", W.tube(U(x), U(x + 9), 0.094, v=V(BORE), seg=20), M["Steel"], bevel=0.002, segments=1)
        add(f"ClampScrew{i}", W.box((0.06, 8 * S, 0.04), (LEFT * 0.11, -U(x + 4.5), V(BORE + 8))), M["Steel"],
            bevel=0.004, segments=1)
    add("Coupling", W.tube(U(846), U(886), 0.07, v=V(BORE), seg=20), M["Soot"], bevel=0.006, segments=1)
    add("CouplingBand", W.tube(U(862), U(868), 0.074, v=V(BORE), seg=20), M["Soot"], bevel=0.002, segments=1)
    add("Bore", W.tube(U(885.4), U(886.4), 0.032, v=V(BORE), seg=14), M["Dark"], bevel=0.0)
    for i in range(4):
        x = 836 + i * 2.6
        add(f"Thread{i}", W.tube(U(x), U(x + 1.3), 0.056, v=V(BORE), seg=18), M["Pipe"], bevel=0.0)
    # front sight: a nail through the coupling
    add("FrontNail", W.prism(PL([(870, 64), (875, 64), (874.4, 82), (870.6, 82)]), 0.02), M["Steel"], bevel=0.002,
        segments=1)
    add("NailHead", W.tube(U(870.2), U(874.8), 0.014, v=V(83), seg=8), M["Steel"], bevel=0.002, segments=1)
    # rear sight: a bent plate with a notch, on a block welded to the top cover
    add("SightBlock", W.prism(PL([(532, 66), (566, 66), (566, 78), (532, 78)]), 0.08), M["Steel"], bevel=0.004)
    for side in (-1, 1):
        add(f"SightEar{side}", W.prism(PL([(540, 78), (558, 78), (556, 98), (542, 98)]), 0.03, xc=side * 0.035),
            M["Steel"], bevel=0.003, segments=1)

    # ---------------- the other hand: a wooden block under the shroud, taped
    guard = [(560, 2), (740, 2), (746, 10), (746, 30), (560, 30), (554, 20)]
    add("Handguard", W.prism(PL(guard), 0.17), M["Wood"], bevel=0.02, segments=2, angle=30)
    add("ShroudTape", W.tube(U(590), U(652), 0.093, v=V(BORE), seg=20), M["Tape"], bevel=0.004, segments=1)
    # sling loop on the left of the handguard's nose
    add("SlingLoopFront", W.ring_x(0.034, 0.021, 0.014, U(758), V(18), xc=LEFT * 0.12), M["Steel"], bevel=0.0)
    add("SlingTabFront", W.prism(PL([(744, 10), (770, 10), (770, 26), (744, 26)]), 0.012, xc=LEFT * 0.1), M["Steel"],
        bevel=0.003)

    # ---------------- stock: a plank on two flat bars, tyre butt pad
    plank = [(250, 50), (196, 46), (40, 30), (34, 22), (34, -108), (42, -112), (78, -100), (196, -24), (250, 6)]
    add("Stock", W.prism(PL(plank), 0.13), M["Wood"], bevel=0.016, segments=2, angle=30)
    add("Butt", W.prism(PL([(22, 32), (36, 32), (36, -116), (22, -116)]), 0.17), M["Rubber"], bevel=0.02,
        segments=2, angle=30)
    for i, (y0, y1) in enumerate(((46, 38), (8, 0))):
        add(f"StockBar{i}", W.prism(PL([(180, y0 - 4), (262, y1), (262, y1 + 8), (180, y0 + 4)]), 0.024,
                                    xc=LEFT * 0.07), M["Steel"], bevel=0.003)
        add(f"StockBarR{i}", W.prism(PL([(180, y0 - 4), (262, y1), (262, y1 + 8), (180, y0 + 4)]), 0.024,
                                     xc=RIGHT * 0.07), M["Steel"], bevel=0.003)
        add(f"StockBolt{i}", W.cyl_x(0.018, 0.2, U(198), V((y0 + y1) / 2), seg=8), M["Steel"], bevel=0.003,
            segments=1)
    add("SlingPlateRear", W.prism(PL([(62, -70), (96, -70), (96, -52), (62, -52)]), 0.012, xc=LEFT * 0.071),
        M["Steel"], bevel=0.003)
    add("SlingLoopRear", W.ring_x(0.035, 0.022, 0.014, U(79), V(-76), xc=LEFT * 0.15), M["Steel"], bevel=0.0)

    # ---------------- pistol grip, trigger
    grip = [(338, 1), (330, -24), (320, -54), (310, -84), (303, -110), (298, -118), (264, -120), (255, -112),
            (258, -88), (266, -58), (274, -30), (281, -8), (283, 1)]
    add("Grip", W.prism(PL(grip), 0.17, taper=lambda u, v: 1.0 + 0.08 * max(0.0, min(1.0, (V(0) - v) / 0.45))),
        M["Wood"], bevel=0.024, segments=3, angle=30)
    add("GripBolt", W.cyl_x(0.02, 0.2, U(296), V(-60), seg=8), M["Steel"], bevel=0.003, segments=1)
    guard_wire = [(339, 0), (342, -18), (352, -32), (372, -38), (404, -38), (418, -30), (424, -10), (426, 0),
                  (418, 0), (416, -10), (411, -25), (402, -31), (374, -31), (358, -26), (349, -15), (347, 0)]
    add("TriggerGuard", W.prism(PL(guard_wire), 0.04), M["Steel"], bevel=0.008, segments=3, angle=20)
    add("Trigger", W.prism(PL([(380, 0), (387, 0), (385, -11), (379, -22), (371, -27), (367, -24), (374, -16),
                               (377, -8)]), 0.04), M["Steel"], bevel=0.003)

    # ---------------- magazine (its own mesh): a straight welded box, chipped olive
    mag = [(440, 2), (496, 2), (500, -150), (444, -154)]
    add("MagBody", W.prism(PL(mag), 0.16), M["Paint"], bevel=0.006, group="Magazine")
    add("MagSeam", W.prism(PL([(468, 0), (472, 0), (473, -152), (469, -152)]), 0.168), M["Steel"], bevel=0.003,
        segments=1, group="Magazine")
    add("MagFloor", W.prism(PL([(440, -150), (504, -146), (506, -160), (440, -164)]), 0.18), M["Paint"],
        bevel=0.005, group="Magazine")

    # ---------------- charging handle (its own mesh): a bolt in the slot, a nut on the end
    add("HandleStem", W.cyl_x(0.017, 0.085, U(470), V(56), xc=RIGHT * (REC_HALF + 0.035), seg=12), M["Steel"],
        bevel=0.0, group="Bolt")
    add("HandleNut", W.cyl_x(0.034, 0.045, U(470), V(56), xc=RIGHT * (REC_HALF + 0.09), seg=6), M["Steel"],
        bevel=0.005, segments=1, group="Bolt")

    # ---------------- sling (its own mesh)
    add("Sling", W.strap(U(758), V(14), U(79), V(-82), xc=LEFT * 0.165), M["Canvas"], bevel=0.0, group="Sling")
    return parts


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Muzzle": Vector((0, -U(886), V(BORE))),
        "Sight": Vector((0, -U(549), V(95))),
        "Foregrip": Vector((0, -U(610), V(24))),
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
    objs = [W.to_object(p, col) for p in build(M)]
    centre = Vector((0, -U(463), V(0)))
    rec_c = Vector((0, -U(420), V(30)))
    shots = [
        ("side", (-3.4, centre.y, centre.z + 0.05), (0, centre.y, centre.z + 0.05), dict(ortho=3.9), (1800, 900)),
        ("34", (2.6, centre.y - 2.4, centre.z + 1.2), tuple(centre), dict(lens=55), (1800, 1000)),
        ("close", (-0.95, rec_c.y + 0.55, rec_c.z + 0.5), tuple(rec_c), dict(lens=50), (1600, 1000)),
        ("left", (2.6, centre.y + 1.8, centre.z + 0.9), tuple(centre), dict(lens=55), (1800, 1000)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body", "Magazine", "Bolt", "Sling"), attachments(), shots, W.FLAT,
             notes="Body/Magazine/Bolt/Sling share one texture set; Grip is the origin; AK points.")


if __name__ == "__main__":
    _ = math
    main()
