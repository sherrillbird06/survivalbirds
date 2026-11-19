"""Survival knife (the starting weapon) for AFTERGROWTH, Roblox R15 scale.

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_knife.py -- . [geo|mat|full]

A clip-point survival knife: a satin carbon-steel blade with a real edge grind (the blade thins
from the spine to the edge), a fuller, a short sawback; a blackened steel crossguard and pommel; a
handle wound in worn cloth tape. Millimetres (x forward from the pommel, y up from the handle
axis) at 5 studs per metre, so it is ~1.5 studs like the knife it replaces; thicknesses x1.6.

Mesh: Knife_Body (one texture set). Attachments: Grip (origin, middle of the handle), Tip,
BladeBase (at the guard), Pommel. The blade points -Z with the edge down, like the old knife.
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
NAME = "Knife"

S = 0.005
G = (68.0, 0.0)
BLADE_T = 0.042  # blade thickness at the spine


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


def PL(pts):
    return [(U(x), V(y)) for x, y in pts]


def materials():
    return {
        "Blade": W.make_material("Knife_Blade", "Steel", base="#767a80", tint="#83878d", wear="#b4b7ba",
                                 rough=(0.4, 0.52), metal_amt=1.0, band=(V(-9), V(-13), "#b9bcc0")),
        "Fittings": W.make_material("Knife_Fittings", "Parkerized"),
        "Tape": W.make_material("Knife_Tape", "Tape"),
    }


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # blade: spine with a sawback near the guard, clip to the tip, a curved belly up from the edge
    spine = [(128, 12)]
    for i in range(6):
        x = 150 + i * 9
        spine += [(x, 12), (x + 4.5, 16), (x + 9, 12)]
    spine += [(232, 12), (246, 11)]
    clip = W.quad_bez((246, 11), (275, 6), (302, -1), 6)[1:]
    belly = W.quad_bez((302, -1), (282, -18), (240, -19), 6)[1:]
    edge = [(160, -19), (140, -18), (132, -14), (128, -12)]
    blade = spine + clip + belly + edge
    grind = V(-5)  # the grind line: full thickness above, thinning to the edge below

    def blade_taper(u, v):
        if v >= grind:
            k = 1.0
        else:
            k = max(0.18, 1.0 - (grind - v) / (grind - V(-19)) * 0.82)
        # the clip and tip thin out too
        tip = max(0.0, (u - U(250)) / (U(302) - U(250)))
        return k * (1.0 - 0.55 * tip)

    cuts = [("v", grind), ("u", U(250)), ("u", U(276))]
    add("Blade", W.prism(PL(blade), BLADE_T, taper=blade_taper, cuts=cuts), M["Blade"], bevel=0.003, segments=1,
        angle=20)

    # guard and pommel
    guard = [(120, 28), (124, 32), (130, 32), (132, 26), (132, -26), (130, -34), (124, -36), (120, -30)]
    add("Guard", W.prism(PL(guard), 0.085), M["Fittings"], bevel=0.008, segments=2)
    pommel = [(0, 10), (4, 15), (14, 16), (18, 13), (18, -13), (14, -16), (4, -15), (0, -10)]
    add("Pommel", W.prism(PL(pommel), 0.13), M["Fittings"], bevel=0.016, segments=3, angle=30)
    add("PommelNut", W.tube(U(-4), U(1), 0.03, v=V(0), seg=12), M["Fittings"], bevel=0.004)

    # handle: an oval core, swelled for the palm, wound in tape
    def oval(rx, ry, n=14):
        return [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n)) for i in range(n)]

    def swell(t):
        k = 1.0 + 0.1 * math.sin(math.pi * t) - 0.05 * max(0.0, t - 0.75) / 0.25
        return (k, k)

    add("Handle", W.section_sweep(oval(0.068, 0.072), U(17), U(121), vc=V(0), scale=swell, steps=8), M["Tape"],
        bevel=0.0)
    return parts


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Tip": Vector((0, -U(302), V(-1))),
        "BladeBase": Vector((0, -U(132), V(0))),
        "Pommel": Vector((0, -U(-4), V(0))),
    }


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    blade = bpy.data.objects["Blade"]
    cutters = []
    for side in (-1, 1):
        cutters.append(W.boolean_cut(blade, W.box((0.02, 82 * S, 5 * S), (side * BLADE_T / 2, -U(186), V(3))),
                                     f"FullerCut{side}"))
    mid = Vector((0, -U(150), 0))
    shots = [
        ("side", (-1.9, mid.y, mid.z), (0, mid.y, mid.z), dict(ortho=1.7), (1800, 800)),
        ("34", (0.9, mid.y - 1.0, mid.z + 0.55), tuple(mid), dict(lens=55), (1600, 1000)),
        ("close", (-0.55, -U(110) + 0.2, 0.3), (0, -U(110), 0), dict(lens=50), (1600, 1000)),
        ("left", (1.1, mid.y + 0.7, 0.4), tuple(mid), dict(lens=55), (1600, 1000)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body",), attachments(), shots, W.FLAT,
             notes="One mesh; Grip is the origin, the blade points -Z with the edge down.", cutters=cutters)


if __name__ == "__main__":
    main()
