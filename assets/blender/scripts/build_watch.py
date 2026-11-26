"""The RDW-7 radiation watch, rebuilt to the rig (docs/RIG_PROPORTIONS.md, docs/DESIGN_AGENT_PROMPT.md
section 5) on the gear pipeline (weapon_lib: one mesh, one baked PBR set): a worn steel case with a
knurled bezel, a plain dark dial the game draws on (needle, filter readout, zone arcs and lamp are
live, in WatchController), lugs, a crown and a Geiger button at 3 o'clock, on an olive canvas
strap round the forearm with a steel buckle on the inside of the wrist.

    blender -b --factory-startup --python assets/blender/scripts/build_watch.py -- . [geo|mat|full]

Modelled in forearm space: the origin is the strap's centre on the arm's axis, 0.3 up from the
wrist; the arm runs along Z. The forearm is a 1 x 1 square (inner strap 1.03 square, snug). The dial
faces +X, which Roblox's importer mirrors to the arm's -X: the outside of the left forearm. 12
o'clock is -Y (the arm's +Z after import), 3 o'clock -Z (toward the hand).

Face: 0.5 across (the brief asks 0.45-0.55); case 0.56 across, 0.15 deep.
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
NAME = "RDW7"

ARM = 0.5  # the forearm's half width
STRAP_IN = 0.515  # the strap's inner half width: snug on the bare 1-stud forearm (clothes are flat textures)
STRAP_T = 0.05
STRAP_W = 0.24
CASE_R = 0.28
CASE_X0 = STRAP_IN + STRAP_T  # the case sits on the strap
CASE_X1 = CASE_X0 + 0.12
BEZEL_X = CASE_X1 + 0.03
DIAL_R = 0.23


def materials():
    return {
        "Steel": W.make_material("Watch_Steel", "Steel", base="#3a3d40", tint="#4a4e52", wear="#a4a7aa",
                                 rough=(0.3, 0.5), wear_amt=1.2),
        "Strap": W.make_material("Watch_Strap", "Canvas", base="#4e4c35", dark="#33321f"),
        "Rubber": W.make_material("Watch_Rubber", "Bakelite", base="#0c0d0c", light="#161716"),
    }


def ring_points(half, r, z, count=64):
    """A rounded square round the arm at height z (closed, evenly spaced by angle per corner)."""
    pts = []
    corners = [(half - r, half - r, 0), (-half + r, half - r, 90), (-half + r, -half + r, 180),
               (half - r, -half + r, 270)]
    per = count // 4
    for cx, cy, a0 in corners:
        for k in range(per):
            a = math.radians(a0 + 90 * k / per)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def disc_x(r0, r1, x0, x1, seg=40):
    """A solid of revolution about the X axis between x0 and x1, radius r0 at x0 and r1 at x1."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=r1,
                          depth=abs(x1 - x0))
    # cone runs along +Z; turn +Z onto +X and move into place
    bmesh.ops.transform(bm, matrix=W.matrix(((x0 + x1) / 2, 0, 0), (0, math.radians(90), 0)), verts=bm.verts)
    return bm


def build(M):
    parts = []

    def add(name, bm, mat, **kw):
        parts.append(W.Part(name, bm, mat, **kw))

    # the strap round the forearm, its edges stitched (the Canvas recipe), a keeper loop and a buckle
    # on the inside of the wrist
    pts = ring_points(STRAP_IN + STRAP_T / 2, 0.14, 0.0)
    add("Strap", W.ribbon(pts, STRAP_W, STRAP_T, side=lambda i: (0, 0, 1), closed=True), M["Strap"], bevel=0.0)
    add("Buckle", W.rect_frame(0.2, 0.28, 0.026, 0.03, (-(STRAP_IN + STRAP_T + 0.015), 0, 0),
                               rot=(0, 0, math.radians(90)), cross=True), M["Steel"], bevel=0.004, segments=1)
    add("Keeper", W.box((0.035, 0.06, STRAP_W + 0.04), (-(STRAP_IN + STRAP_T + 0.01), 0.2, 0)), M["Strap"],
        bevel=0.008, segments=1)
    tail = [(-(STRAP_IN + STRAP_T + 0.012), y, 0) for y in (0.1, 0.24, 0.36)]
    add("Tail", W.ribbon(tail, STRAP_W - 0.02, 0.03, side=(0, 0, 1)), M["Strap"], bevel=0.0)

    # the case: a flanged back, the body, a knurled bezel with four screws, the dial under a crystal
    add("Back", disc_x(CASE_R - 0.03, CASE_R, CASE_X0 - 0.01, CASE_X0 + 0.03), M["Steel"], bevel=0.008)
    add("Body", disc_x(CASE_R, CASE_R, CASE_X0 + 0.03, CASE_X1), M["Steel"], bevel=0.012)
    # the bezel is a ring standing proud of the dial, so the dial sits recessed inside it
    add("Bezel", W.ring_x(CASE_R + 0.01, DIAL_R + 0.012, BEZEL_X - CASE_X1, 0.0, 0.0, xc=(CASE_X1 + BEZEL_X) / 2,
                          seg=60), M["Steel"], bevel=0.006)
    for k in range(60):
        a = 2 * math.pi * k / 60
        add(f"Knurl{k}", W.box((0.026, 0.01, 0.012), (CASE_X1 + 0.015, math.cos(a) * (CASE_R + 0.006),
                                                     math.sin(a) * (CASE_R + 0.006)), (a, 0, 0)),
            M["Steel"], bevel=0.0)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        y, z = math.cos(a) * (DIAL_R + 0.03), math.sin(a) * (DIAL_R + 0.03)
        add(f"Screw{k}", disc_x(0.016, 0.014, BEZEL_X, BEZEL_X + 0.008, seg=10), M["Steel"], bevel=0.0)
        for v in parts[-1].bm.verts:
            v.co.y += y
            v.co.z += z
    add("Dial", disc_x(DIAL_R, DIAL_R, BEZEL_X - 0.025, BEZEL_X - 0.012, seg=48), M["Rubber"], bevel=0.0)

    # lugs to the strap at 12 and 6, the crown at 3 (toward the hand), the Geiger button at 2
    for sy in (-1, 1):
        for sz in (-1, 1):
            add(f"Lug{sy}{sz}", W.box((0.09, 0.08, 0.05), (CASE_X0 + 0.04, sy * (CASE_R + 0.02), sz * 0.08)),
                M["Steel"], bevel=0.012, segments=2)
    crown = W.rod((CASE_X0 + 0.075, 0, -(CASE_R - 0.01)), (CASE_X0 + 0.075, 0, -(CASE_R + 0.07)), 0.038, 16)
    add("Crown", crown, M["Steel"], bevel=0.0)
    for k in range(12):
        a = 2 * math.pi * k / 12
        add(f"CrownGrip{k}", W.box((0.012, 0.012, 0.06), (CASE_X0 + 0.075 + math.cos(a) * 0.038,
                                                          math.sin(a) * 0.038, -(CASE_R + 0.035))),
            M["Steel"], bevel=0.0)
    gy, gz = -math.sin(math.radians(60)) * CASE_R, -math.cos(math.radians(60)) * CASE_R
    add("Button", W.rod((CASE_X0 + 0.075, gy * 0.95, gz * 0.95), (CASE_X0 + 0.075, gy * 1.2, gz * 1.2), 0.03, 12),
        M["Rubber"], bevel=0.0)
    return parts


def main():
    scene = W.reset_scene()
    col = bpy.data.collections.new(NAME)
    scene.collection.children.link(col)
    # a forearm to fit to: 1 x 1 x 1.05, its wrist end 0.3 below the strap
    rig = bpy.data.collections.new("FitRig")
    scene.collection.children.link(rig)
    arm = W.box((2 * ARM, 2 * ARM, 1.05), (0, 0, 0.525 - 0.3))
    mesh = bpy.data.meshes.new("Forearm")
    arm.to_mesh(mesh)
    arm.free()
    skin = bpy.data.materials.new("_Sleeve")
    skin.use_nodes = True
    skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = W.srgb("#3f4a52")
    obj = bpy.data.objects.new("Forearm", mesh)
    obj.data.materials.append(skin)
    rig.objects.link(obj)
    M = materials()
    objs = [W.to_object(p, col) for p in build(M)]
    shots = [
        ("face", (3.0, -0.6, 0.4), (0.7, 0, 0), dict(lens=60), (1200, 1200)),
        ("34", (2.0, -1.8, 1.2), (0.5, 0, 0), dict(lens=50), (1200, 1200)),
    ]
    W.finish(NAME, ROOT, STAGE, col, M, objs, ("Body",), {"Mount": Vector((0, 0, 0))}, shots, W.FLAT, tex=1024,
             notes="Forearm space: the strap centre on the arm's axis, 0.3 above the wrist. The dial faces +X "
                   "(the arm's outside after import).")


if __name__ == "__main__":
    main()
