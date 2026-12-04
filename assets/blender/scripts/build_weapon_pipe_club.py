"""Pipe Club: a makeshift two-handed club built at a workbench, for AFTERGROWTH, with its back loop.

    blender -b --factory-startup --python assets/blender/scripts/build_weapon_pipe_club.py -- . [geo|mat|full]

A length of galvanised water pipe with a cast-iron tee screwed onto the end for a head, its two
branches capped; hex bolts run into the caps and a few nails are driven through holes near the
head. A cap on the butt, the lower part of the pipe bound in cloth tape for both hands, a hose clamp
where the tape stops, wire wound under the head, a paracord wrist loop through the butt.

It is carried handle-up on the back through a loop of webbing that the tape and clamp can't pass,
the loop's strap running up to a buckle on the harness; the loop is built in the club's own frame,
so the club sits in it when both hang from the same mount.

Millimetres (x forward from the butt, y up from the pipe axis) at 5 studs per metre: ~3.5 studs
long. Thicknesses x1.3 for readability.

Meshes (one texture set): PipeClub_Body (the club), PipeClub_Loop.
Attachments: Grip (origin, the right hand, the upper hand), Support (the left hand, below it),
Head (the middle of the tee), Pommel. The head points -Z, the tee's branches along Y.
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
NAME = "PipeClub"

S = 0.005
G = (160.0, 0.0)  # the right hand, the upper one
SUPPORT_X = 70.0  # the left hand, below it
PIPE_R = 0.085
LOOP_X = 286.0


def U(x):
    return (x - G[0]) * S


def V(y):
    return (y - G[1]) * S


def materials():
    return {
        # galvanised pipe: dull, pale, white-rusted, brown where the zinc has gone
        "Pipe": W.make_material("Pipe_Pipe", "Steel", base="#3a3936", tint="#45433f", wear="#8a8780",
                                rough=(0.42, 0.58), wear_amt=0.9, oxid_amt=1.1),
        # black cast-iron fittings, rusty in every thread
        "Iron": W.make_material("Pipe_Iron", "Steel", base="#1a1816", tint="#24211e", wear="#6a655e",
                                rough=(0.46, 0.62), wear_amt=0.8, oxid_amt=1.4),
        "Bolt": W.make_material("Pipe_Bolt", "Steel", base="#2e2d2b", tint="#3a3835", wear="#9a9890",
                                rough=(0.36, 0.5), wear_amt=1.0, oxid_amt=0.9),
        "Tape": W.make_material("Pipe_Tape", "Tape", base="#4a4434", dark="#27231a", turns=16.0),
        "Cord": W.make_material("Pipe_Cord", "Fabric", base="#4a2c22", dark="#2e1b15", bleach="#64423a",
                                weave=160.0, bottom=-1.0, mud_amt=0.4),
        "Web": W.make_material("Pipe_Web", "Canvas", base="#3a3b2a", dark="#25261b"),
    }


def ring_round(x, r, width, thick, seg=20):
    """A band round the pipe's axis at x (studs radius r), `width` along the pipe."""
    pts = [(r * math.cos(2 * math.pi * i / seg), -U(x), V(0) + r * math.sin(2 * math.pi * i / seg))
           for i in range(seg)]
    return W.ribbon(pts, width, thick, side=(0, 1, 0), closed=True)


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # ---------------- the pipe, threads showing where it goes into the fittings
    add("Pipe", W.tube(U(4), U(640), PIPE_R, v=V(0), seg=20), M["Pipe"], bevel=0.003)
    for i in range(4):
        x = 626 + i * 3.2
        add(f"Thread{i}", W.tube(U(x), U(x + 1.6), PIPE_R + 0.005, v=V(0), seg=20), M["Pipe"], bevel=0.0)

    # ---------------- the head: a tee, its run on the pipe and its branches capped
    TEE_R = 0.13
    add("TeeRun", W.tube(U(636), U(716), TEE_R, v=V(0), seg=20), M["Iron"], bevel=0.008, segments=2)
    for k, x in enumerate((636, 708)):
        add(f"TeeBead{k}", W.tube(U(x), U(x + 8), TEE_R + 0.014, v=V(0), seg=20), M["Iron"], bevel=0.004,
            segments=1)
    hx = -U(676)  # the branches cross the run here (Blender y)
    for side in (-1, 1):
        add(f"Branch{side}", W.rod((0, hx, V(0)), (0, hx, V(0) + side * 0.3), TEE_R * 0.95, seg=20), M["Iron"],
            bevel=0.006, segments=1)
        add(f"Cap{side}", W.rod((0, hx, V(0) + side * 0.28), (0, hx, V(0) + side * 0.38), TEE_R + 0.022, seg=20),
            M["Iron"], bevel=0.012, segments=2)
        # a hex bolt run into each cap
        add(f"CapBolt{side}", W.rod((0, hx, V(0) + side * 0.37), (0, hx, V(0) + side * 0.44), 0.05, seg=6),
            M["Bolt"], bevel=0.006, segments=1)
        # and two through the sides of the branch
        for j, a in enumerate((0.0, math.pi)):
            d = Vector((math.cos(a), 0.0, 0.0))
            base = Vector((0, hx, V(0) + side * 0.2))
            add(f"SideBolt{side}{j}", W.rod(base + d * 0.1, base + d * 0.22, 0.036, seg=6), M["Bolt"], bevel=0.004,
                segments=1)
    # the run's end is plugged
    add("Plug", W.tube(U(716), U(728), 0.1, v=V(0), seg=6), M["Iron"], bevel=0.006, segments=1)

    # ---------------- nails driven through the pipe below the head
    for i, (x, a) in enumerate(((566, 0.3), (588, 2.2), (604, 4.1), (578, 5.3))):
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        base = Vector((0, -U(x), V(0)))
        add(f"Nail{i}", W.rod(base - d * 0.06, base + d * 0.2, 0.014, seg=6, r1=0.006), M["Bolt"], bevel=0.0)
        add(f"NailHead{i}", W.rod(base - d * 0.11, base - d * 0.08, 0.03, seg=8), M["Bolt"], bevel=0.0)

    # ---------------- wire wound under the head
    for i in range(7):
        add(f"Wire{i}", ring_round(536 + i * 4.2, PIPE_R + 0.008, 0.016, 0.014), M["Bolt"], bevel=0.0)

    # ---------------- the grip: tape from the butt up to the hose clamp, a cap on the butt
    add("Tape", W.tube(U(14), U(262), PIPE_R + 0.014, v=V(0), seg=20), M["Tape"], bevel=0.004, segments=1)
    for i, x in enumerate((40, 112, 196)):
        add(f"TapeLap{i}", W.tube(U(x), U(x + 14), PIPE_R + 0.022, v=V(0), seg=20), M["Tape"], bevel=0.004,
            segments=1)
    add("ButtCap", W.tube(U(-14), U(16), 0.112, v=V(0), seg=8), M["Iron"], bevel=0.008, segments=2)
    add("Clamp", W.tube(U(262), U(274), PIPE_R + 0.022, v=V(0), seg=20), M["Bolt"], bevel=0.003, segments=1)
    add("ClampScrew", W.box((0.06, 10 * S, 0.045), (0.0, -U(268), V(0) + PIPE_R + 0.045)), M["Bolt"], bevel=0.004,
        segments=1)
    # paracord wrist loop through a hole by the butt
    add("CordLoop", W.ring_x(0.13, 0.1, 0.035, U(-60), V(0)), M["Cord"], bevel=0.0)
    add("CordKnot", W.tube(U(-34), U(-14), 0.038, v=V(0), seg=10), M["Cord"], bevel=0.006, segments=1)

    # ---------------- the back loop: webbing round the pipe below the clamp, its strap running
    # back up along the pipe to a buckle, on the side that lies against the back (+X)
    r = PIPE_R + 0.028
    add("Loop", ring_round(LOOP_X + 12, r, 0.11, 0.026), M["Web"], bevel=0.0, group="Loop")
    y0 = -U(LOOP_X + 12)
    strap = [(r, y0, 0.0), (r + 0.05, y0 + 0.04, 0.0), (r + 0.06, y0 + 0.3, 0.0), (r + 0.06, y0 + 0.8, 0.0)]
    add("Strap", W.ribbon(strap, 0.11, 0.024, side=(0, 0, 1)), M["Web"], bevel=0.0, group="Loop")
    add("Buckle", W.rect_frame(0.16, 0.15, 0.024, 0.024, (r + 0.075, y0 + 0.42, 0.0), rot=(0, 0, math.radians(90)),
                               cross=True), M["Bolt"], bevel=0.003, segments=1, group="Loop")
    return parts


def attachments():
    return {
        "Grip": Vector((0, 0, 0)),
        "Support": Vector((0, -U(SUPPORT_X), V(0))),
        "Head": Vector((0, -U(676), V(0))),
        "Pommel": Vector((0, -U(-14), V(0))),
    }


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    mid = Vector((0, -U(360), 0))
    shots = [
        ("side", (-2.8, mid.y, mid.z), (0, mid.y, mid.z), dict(ortho=3.9), (2000, 800)),
        ("34", (1.3, mid.y - 1.6, mid.z + 0.8), tuple(mid), dict(lens=50), (1600, 1000)),
        ("close", (-0.9, -U(676) + 0.5, 0.45), (0, -U(676), 0), dict(lens=50), (1600, 1000)),
        ("left", (1.7, mid.y + 1.0, 0.5), tuple(mid), dict(lens=50), (1600, 1000)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body", "Loop"), attachments(), shots, W.FLAT,
             notes="Body and Loop share one texture set; Grip (the right hand) is the origin, the head points -Z; "
                   "the loop is built in the club's frame.")


if __name__ == "__main__":
    main()
