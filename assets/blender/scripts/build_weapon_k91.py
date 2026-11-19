"""K-91 Longrifle: a scoped bolt-action of the Mosin pattern, for AFTERGROWTH (Roblox R15 scale).

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_k91.py -- . [geo|full]

Drawn from 91/30 proportions in millimetres (x forward from the butt, y up from the bore axis),
scaled to studs around the wrist where the right hand holds: 3.8 studs per metre, so the rifle is
~4.7 studs like the K-91 it replaces; widths x1.4 so it reads in a 1-stud hand. A PU-style 4x
scope sits on rings over the receiver with the bolt handle bent down to clear it.

Meshes (one shared texture set; the lenses get Roblox Glass on top of it):
  K91_Body   stock, barrel, receiver, scope, sights, bands
  K91_Bolt   bolt body, cocking knob and the bent handle (works between shots)
  K91_Lens   front and rear scope glass
  K91_Sling  canvas sling
Attachments: Grip (origin), Muzzle, Sight (scope eyepiece, on the scope axis), Foregrip,
SlingFront, SlingRear, Eject (the open top of the receiver).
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
NAME = "K91"

S = 0.0038
G = (330.0, -51.0)  # wrist hold point
RIGHT, LEFT = -1.0, 1.0  # facing -Y, Z up: the holder's right is -X
SCOPE_Y = 47.0  # scope axis above the bore, mm (PU rings sit low over the receiver)


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


def PL(pts):
    return [(U(x), V(y)) for x, y in pts]


def materials():
    return {
        "Steel": W.make_material("K91_Steel", "Steel"),
        "SteelSoot": W.make_material("K91_SteelSoot", "Steel", soot=(-U(1150), -U(1232))),
        "Blued": W.make_material("K91_Blued", "Steel", base="#14161c", tint="#1c2029", wear="#8a8c90",
                                 rough=(0.3, 0.42), wear_amt=0.8),
        "Wood": W.make_material("K91_Wood", "Wood", light="#94572c", dark="#3a1a0b", lacquer=0.48,
                                offset=(2.0, 0.0, 1.3), ring_scale=6.0),
        "Canvas": W.make_material("K91_Canvas", "Canvas", base="#55503a", dark="#34301f"),
        "Glass": W.make_material("K91_Glass", "Paint", base="#0d1418", steel="#0d1418"),
    }


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # ---------------- stock: one piece from butt to nose
    stock = [(0, -48), (60, -44), (150, -38), (240, -33), (300, -30), (345, -22), (372, -10), (380, -6), (590, -4),
             (1040, -4), (1046, -12), (1042, -24), (900, -27), (760, -31), (600, -38), (560, -45), (390, -45),
             (352, -50), (318, -64), (280, -80), (220, -104), (150, -130), (80, -155), (20, -170), (0, -172)]

    def stock_taper(u, v):
        x = u / S + G[0]
        table = [(0, 1.42), (120, 1.38), (280, 1.0), (360, 1.05), (600, 1.12), (1040, 0.92)]
        for (x0, k0), (x1, k1) in zip(table, table[1:]):
            if x <= x1:
                t = max(0.0, min(1.0, (x - x0) / (x1 - x0)))
                return k0 + (k1 - k0) * t
        return table[-1][1]

    add("Stock", W.prism(PL(stock), 0.17, taper=stock_taper), M["Wood"], bevel=0.028, segments=3, angle=30)
    add("Buttplate", W.prism(PL([(-8, -46), (2, -46), (2, -174), (-8, -172)]), 0.245), M["Steel"], bevel=0.016,
        segments=3, angle=30)

    def guard_sec():
        hw, h = 0.075, 0.1
        sec = [(hw, 0.0)]
        for i in range(1, 9):
            a = math.pi * i / 9
            sec.append((hw * math.cos(a), h * 0.4 + h * 0.6 * math.sin(a)))
        return sec + [(-hw, 0.0)]

    def ends(t):
        e = min(t, 1 - t)
        return (1.0, 1.0 if e > 0.05 else 0.85 + 0.15 * e / 0.05)

    add("UpperGuard", W.section_sweep(guard_sec(), U(612), U(905), vc=V(-4), scale=ends, steps=6), M["Wood"],
        bevel=0.01, segments=2)

    # ---------------- barrel, bands, sights
    add("Barrel", W.tube(U(590), U(1232), 0.06, v=V(0), r1=0.05, seg=16), M["SteelSoot"], bevel=0.0)
    add("Crown", W.tube(U(1226), U(1234), 0.053, v=V(0), r1=0.046, seg=16), M["SteelSoot"], bevel=0.003)

    def band_sec(hw, top, bottom):
        sec = []
        for i in range(10):
            a = 2 * math.pi * i / 10
            sec.append((hw * math.cos(a), (top + bottom) / 2 + (top - bottom) / 2 * math.sin(a)))
        return sec

    for nm, x0, x1, hw in (("BandRear", 760, 776, 0.105), ("BandFront", 1008, 1022, 0.095)):
        add(nm, W.section_sweep(band_sec(hw, 0.11, -0.115), U(x0), U(x1), vc=V(-6)), M["Blued"], bevel=0.004)
    add("NoseCap", W.section_sweep(band_sec(0.085, 0.075, -0.09), U(1036), U(1050), vc=V(-6)), M["Blued"],
        bevel=0.004)
    add("FrontSightBase", W.tube(U(1194), U(1222), 0.07, v=V(0), seg=16), M["Blued"], bevel=0.004)
    hood = W.tube(U(1196), U(1220), 0.072, v=V(42), seg=16, caps=False)
    inner = W.tube(U(1196), U(1220), 0.06, v=V(42), seg=16, caps=False)
    add("SightHood", hood, M["Blued"], bevel=0.0)
    add("SightHoodIn", inner, M["Blued"], bevel=0.0)
    add("SightHoodBase", W.prism(PL([(1196, 14), (1220, 14), (1220, 30), (1196, 30)]), 0.06), M["Blued"],
        bevel=0.003)
    add("SightPost", W.box((0.018, 0.018, 34 * S), (0, -U(1212), V(30))), M["Blued"], bevel=0.002, segments=1)
    add("RearSight", W.prism(PL([(600, 8), (684, 8), (684, 18), (644, 26), (600, 28)]), 0.12), M["Blued"],
        bevel=0.004)
    add("RearLeaf", W.prism(PL([(606, 24), (676, 16), (676, 21), (606, 30)]), 0.09), M["Blued"], bevel=0.003)

    # ---------------- receiver, tang, magazine box, trigger guard
    add("Receiver", W.tube(U(380), U(560), 0.068, v=V(0), seg=16), M["Blued"], bevel=0.003)
    add("ReceiverRing", W.tube(U(556), U(592), 0.08, v=V(0), seg=8), M["Blued"], bevel=0.005, angle=20)
    add("Tang", W.prism(PL([(330, -14), (384, -10), (384, -2), (330, -8)]), 0.05), M["Blued"], bevel=0.003)
    add("MagBox", W.prism(PL([(440, -40), (548, -40), (548, -60), (540, -68), (446, -68), (440, -60)]), 0.13),
        M["Blued"], bevel=0.005)
    add("FloorLatch", W.prism(PL([(526, -66), (540, -66), (540, -74), (526, -72)]), 0.05), M["Blued"], bevel=0.003)
    add("TriggerGuard", W.prism(PL([(372, -40), (372, -60), (380, -76), (396, -82), (420, -80), (436, -64), (440, -40),
                                    (432, -40), (430, -60), (418, -73), (398, -74), (384, -68), (380, -56),
                                    (380, -40)]), 0.055), M["Blued"], bevel=0.004)
    add("Trigger", W.prism(PL([(404, -40), (411, -40), (409, -54), (402, -66), (397, -63), (403, -53)]), 0.04),
        M["Blued"], bevel=0.003)
    for i, x in enumerate((452, 532)):
        add(f"Screw{i}", W.cyl_x(0.014, 0.012, U(x), V(-55), xc=LEFT * 0.068, seg=8), M["Steel"], bevel=0.0)

    # ---------------- scope on rings (PU pattern)
    sy = V(SCOPE_Y)
    add("ScopeTube", W.tube(U(330), U(560), 0.05, v=sy, seg=16), M["Blued"], bevel=0.0)
    add("Ocular", W.tube(U(296), U(344), 0.066, v=sy, r1=0.056, seg=16), M["Blued"], bevel=0.004)
    add("OcularRim", W.tube(U(292), U(300), 0.07, v=sy, seg=16), M["Blued"], bevel=0.003)
    add("Objective", W.tube(U(540), U(594), 0.055, v=sy, r1=0.072, seg=16), M["Blued"], bevel=0.004)
    add("ObjectiveRim", W.tube(U(590), U(600), 0.076, v=sy, seg=16), M["Blued"], bevel=0.003)
    turret = bmesh.new()
    bmesh.ops.create_cone(turret, cap_ends=True, segments=14, radius1=0.042, radius2=0.042, depth=0.075)
    bmesh.ops.transform(turret, matrix=W.matrix((0, -U(450), sy + 0.065), (0, 0, 0)), verts=turret.verts)
    add("TurretTop", turret, M["Blued"], bevel=0.004)
    add("TurretSide", W.cyl_x(0.04, 0.07, U(450), sy, xc=LEFT * 0.065, seg=14), M["Blued"], bevel=0.004)
    add("TurretSaddle", W.prism(PL([(430, SCOPE_Y - 16), (470, SCOPE_Y - 16), (470, SCOPE_Y + 16),
                                    (430, SCOPE_Y + 16)]), 0.115), M["Blued"], bevel=0.006)
    for i, x in enumerate((372, 522)):
        add(f"Ring{i}", W.tube(U(x - 8), U(x + 8), 0.064, v=sy, seg=16), M["Steel"], bevel=0.004)
        add(f"RingBase{i}", W.prism(PL([(x - 9, 10), (x + 9, 10), (x + 9, SCOPE_Y - 8), (x - 9, SCOPE_Y - 8)]), 0.07),
            M["Steel"], bevel=0.004)
        add(f"RingScrew{i}", W.cyl_x(0.016, 0.03, U(x), sy, xc=RIGHT * 0.07, seg=8), M["Steel"], bevel=0.0)
    lens_r = W.tube(U(293), U(296), 0.058, v=sy, seg=16)
    lens_f = W.tube(U(596), U(599), 0.066, v=sy, seg=16)
    add("LensRear", lens_r, M["Glass"], bevel=0.0, group="Lens")
    add("LensFront", lens_f, M["Glass"], bevel=0.0, group="Lens")

    # ---------------- bolt (its own mesh)
    add("BoltBody", W.tube(U(392), U(548), 0.052, v=V(4), seg=14), M["Steel"], bevel=0.0, group="Bolt")
    add("CockingKnob", W.tube(U(352), U(392), 0.05, v=V(0), r1=0.054, seg=14), M["Steel"], bevel=0.008, group="Bolt")
    root = Vector((RIGHT * 0.05, -U(404), V(2)))
    tip = Vector((RIGHT * 0.17, -U(398), V(-34)))
    add("BoltHandle", W.rod(root, tip, 0.019, seg=10), M["Steel"], bevel=0.0, group="Bolt")
    add("BoltKnob", W.sphere(tip, 0.042, seg=12, rings=8), M["Steel"], bevel=0.0, group="Bolt")

    # ---------------- sling
    add("SlingLoopFront", W.ring_x(0.034, 0.021, 0.014, U(768), V(-50), xc=LEFT * 0.1), M["Steel"], bevel=0.0)
    add("SlingLoopRear", W.ring_x(0.034, 0.021, 0.014, U(120), V(-118), xc=LEFT * 0.14), M["Steel"], bevel=0.0)
    add("SlingPlateRear", W.prism(PL([(100, -112), (140, -112), (140, -96), (100, -96)]), 0.012, xc=LEFT * 0.132),
        M["Steel"], bevel=0.003)
    add("Sling", W.strap(U(768), V(-58), U(120), V(-126), xc=LEFT * 0.16, sag=0.5), M["Canvas"], bevel=0.0,
        group="Sling")
    return parts


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Muzzle": Vector((0, -U(1234), V(0))),
        "Sight": Vector((0, -U(292), V(SCOPE_Y))),
        "Foregrip": Vector((0, -U(700), V(-34))),
        "SlingFront": Vector((LEFT * 0.1, -U(768), V(-50))),
        "SlingRear": Vector((LEFT * 0.14, -U(120), V(-118))),
        "Eject": Vector((RIGHT * 0.07, -U(470), V(12))),
    }


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    rec = bpy.data.objects["Receiver"]
    cutters = [W.boolean_cut(rec, W.box((0.09, 120 * S, 0.12), (RIGHT * 0.04, -U(470), V(40))), "PortCut")]
    mid = Vector((0, -U(600), V(-40)))
    shots = [
        ("side", (-5.2, mid.y, mid.z), (0, mid.y, mid.z), dict(ortho=5.2), (1800, 800)),
        ("34", (3.4, mid.y - 3.3, mid.z + 1.6), tuple(mid), dict(lens=55), (1800, 1000)),
        ("close", (-1.2, -U(420) + 0.75, V(10) + 0.7), (0, -U(450), V(10)), dict(lens=50), (1600, 1000)),
        ("left", (-3.2, mid.y + 2.3, mid.z + 1.1), tuple(mid), dict(lens=55), (1800, 1000)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body", "Bolt", "Lens", "Sling"), attachments(), shots, W.FLAT,
             notes="Body/Bolt/Lens/Sling share one texture set; set K91_Lens to Glass with some transparency.",
             cutters=cutters)


if __name__ == "__main__":
    main()
