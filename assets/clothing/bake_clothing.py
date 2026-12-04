"""Realistic classic clothing: each garment is modelled in 3D round the blocky R15 body with the
gear kit's own materials (weapon_lib and the gear tiers' quilting, knit and rope), then each face of
each body part is rendered square-on into Roblox's 585 x 559 Shirt or Pants template, with the
cloth's ambient occlusion and a soft top light baked in. So the clothes are made of the same canvas,
quilting, wool and leather as the gear worn over them (docs/DESIGN_AGENT_PROMPT.md section 2).

    blender -b --factory-startup --python assets/clothing/bake_clothing.py -- . <Garment> [<Garment> ...]

Writes assets/clothing/baked/<Kind>_<Garment>.png. The faces are painted as Roblox maps them (checked
with a probe template on 2026-11-26): every side face as seen from outside, upright; the top as seen
from above with the back at the image's top; the bottom from below with the front at its top. Torso
rows 0-96 are the UpperTorso, 96-128 the LowerTorso; limbs rows 0-59 upper, 59-113 lower, 113-128 the
hand or foot.

Body space (Blender): -Y is the front, Z up, the character's right is -X. Studs.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils import noise as mnoise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender", "scripts"))
import weapon_lib as W  # noqa: E402
import build_gear_tiers as T  # noqa: E402  (registers the Quilted, Knit and Rope recipes)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(ARGS[0]) if ARGS else os.getcwd()
WANTED = ARGS[1:]
OUT = os.path.join(ROOT, "assets", "clothing", "baked")
TW, TH = 585, 559
SS = 4  # rendered this many times over and averaged down
GRADE = {"gamma": 0.62, "saturation": 1.12}  # the same lift as the gear's maps (weapon_lib.ROBLOX_GRADE)

# body parts: centre, size (x across, y depth, z height)
PARTS = {
    "UpperTorso": ((0.0, 0.0, 0.0), (2.0, 1.0, 1.6)),
    "LowerTorso": ((0.0, 0.0, -1.0), (2.0, 1.0, 0.4)),
    "RightUpperArm": ((-1.5, 0.0, 0.215), (1.0, 1.0, 1.17)),
    "RightLowerArm": ((-1.5, 0.0, -0.895), (1.0, 1.0, 1.05)),
    "RightHand": ((-1.5, 0.0, -1.57), (1.0, 1.0, 0.3)),
    "LeftUpperArm": ((1.5, 0.0, 0.215), (1.0, 1.0, 1.17)),
    "LeftLowerArm": ((1.5, 0.0, -0.895), (1.0, 1.0, 1.05)),
    "LeftHand": ((1.5, 0.0, -1.57), (1.0, 1.0, 0.3)),
    "RightUpperLeg": ((-0.5, 0.0, -1.81), (1.0, 1.0, 1.22)),
    "RightLowerLeg": ((-0.5, 0.0, -3.015), (1.0, 1.0, 1.19)),
    "RightFoot": ((-0.5, 0.0, -3.76), (1.0, 1.0, 0.3)),
    "LeftUpperLeg": ((0.5, 0.0, -1.81), (1.0, 1.0, 1.22)),
    "LeftLowerLeg": ((0.5, 0.0, -3.015), (1.0, 1.0, 1.19)),
    "LeftFoot": ((0.5, 0.0, -3.76), (1.0, 1.0, 0.3)),
}

# template regions (x, y, w, h)
FACES = {
    "TF": (231, 74, 128, 128), "TB": (427, 74, 128, 128), "TR": (165, 74, 64, 128), "TL": (361, 74, 64, 128),
    "TU": (231, 8, 128, 64), "TD": (231, 204, 128, 64),
    "RL": (19, 355, 64, 128), "RB": (85, 355, 64, 128), "RR": (151, 355, 64, 128), "RF": (217, 355, 64, 128),
    "RU": (217, 289, 64, 64), "RD": (217, 485, 64, 64),
    "LF": (308, 355, 64, 128), "LL": (374, 355, 64, 128), "LB": (440, 355, 64, 128), "LR": (506, 355, 64, 128),
    "LU": (308, 289, 64, 64), "LD": (308, 485, 64, 64),
}
NORMALS = {"F": (0, -1, 0), "B": (0, 1, 0), "L": (1, 0, 0), "R": (-1, 0, 0), "U": (0, 0, 1), "D": (0, 0, -1)}


def segments(kind):
    """(template face, body part, first row, last row) for every piece of the template."""
    limbs = (("R", "RightUpperArm", "RightLowerArm", "RightHand"), ("L", "LeftUpperArm", "LeftLowerArm", "LeftHand"))
    if kind == "Pants":
        limbs = (("R", "RightUpperLeg", "RightLowerLeg", "RightFoot"), ("L", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot"))
    out = []
    for side in "FBLR":
        out.append(("T" + side, "UpperTorso", 0, 96))
        out.append(("T" + side, "LowerTorso", 96, 128))
    out.append(("TU", "UpperTorso", 0, 64))
    out.append(("TD", "LowerTorso", 0, 64))
    for letter, upper, lower, end in limbs:
        for side in "FBLR":
            out.append((letter + side, upper, 0, 59))
            out.append((letter + side, lower, 59, 113))
            out.append((letter + side, end, 113, 128))
        out.append((letter + "U", upper, 0, 64))
        out.append((letter + "D", end, 0, 64))
    return out


# --------------------------------------------------------------------------------------------
# shapes
# --------------------------------------------------------------------------------------------

def shell(part, out=0.03, cuts=10, bulge=0.012, wrinkle=0.006, seed=0.0, z0=None, z1=None):
    """Cloth over a whole body part (or a band of it, between heights z0 and z1)."""
    (cx, cy, cz), (sx, sy, sz) = PARTS[part]
    lo = Vector((cx - sx / 2 - out, cy - sy / 2 - out, cz - sz / 2 - out if z0 is None else z0))
    hi = Vector((cx + sx / 2 + out, cy + sy / 2 + out, cz + sz / 2 + out if z1 is None else z1))
    return W.pillow_box(tuple(lo), tuple(hi), cuts=cuts, bulge=(bulge, bulge, bulge * 0.5), wrinkle=wrinkle, seed=seed)


def folds(bm, centre, axis, spacing, depth, region, seed=0.0):
    """Creases across a sleeve or leg: ridges and troughs every `spacing` along `axis`, strongest at
    `centre`, fading over `region` either side, broken up by noise."""
    a = Vector(axis).normalized()
    c = Vector(centre)
    for v in bm.verts:
        t = (v.co - c).dot(a)
        if abs(t) > region:
            continue
        fade = 0.5 + 0.5 * math.cos(math.pi * t / region)
        n = mnoise.noise(Vector((v.co.x * 3 + seed, v.co.y * 3, v.co.z * 3)))
        wave = math.sin(2 * math.pi * t / spacing + n * 2.0)
        out = Vector((v.co.x - c.x, v.co.y - c.y, 0.0))
        if out.length > 1e-6:
            v.co += out.normalized() * depth * fade * max(wave, -0.4)
    return bm


def patch_on(part, face, u, v, w, h, mat_part, mat, add, stitch_mat=None, seed=0.0, raised=0.032):
    """A sewn-on patch on a face of a part: (u, v) its centre in the face's own across/up
    coordinates, studs from the face's centre."""
    (cx, cy, cz), (sx, sy, sz) = PARTS[part]
    n = Vector(NORMALS[face])
    if face in "FB":
        across, depth = Vector((1, 0, 0)), sy / 2
    else:
        across, depth = Vector((0, 1, 0)), sx / 2
    centre = Vector((cx, cy, cz)) + n * (depth + raised) + across * u + Vector((0, 0, v))
    half = across * (w / 2) + Vector((0, 0, h / 2)) + n * 0.012
    lo = centre - Vector((abs(half.x), abs(half.y), abs(half.z)))
    hi = centre + Vector((abs(half.x), abs(half.y), abs(half.z)))
    add(f"Patch{part}{face}{u:.2f}{v:.2f}", W.pillow_box(tuple(lo), tuple(hi), cuts=3, bulge=(0.004, 0.004, 0.004),
                                                     wrinkle=0.003, seed=seed), mat, mat_part)


# --------------------------------------------------------------------------------------------
# garments
# --------------------------------------------------------------------------------------------

def mats_common():
    return {
        "Quilt": W.make_material("C_Quilt", "Quilted", base="#40443a", dark="#2b2e27", bleach="#5d6152",
                                 mud="#3b3024", channel=0.14, bottom=-1.25),
        "QuiltPants": W.make_material("C_QuiltPants", "Quilted", base="#3d3f37", dark="#292a25", bleach="#575a4f",
                                      mud="#3b3024", channel=0.16, bottom=-3.9),
        "Canvas": W.make_material("C_Canvas", "Fabric", base="#5e5a40", dark="#403d2b", bleach="#7a765a",
                                  bottom=-1.3, mud_amt=0.5),
        "Patch": W.make_material("C_Patch", "Fabric", base="#6e6346", dark="#4a422e", bleach="#857a5c",
                                 bottom=-3.9, mud_amt=0.4),
        # dark: the body bake's grade lifts it, and anything lighter reads as bare skin in game
        "Leather": W.make_material("C_Leather", "Leather", base="#2f2118", dark="#170f0a", light="#4a3626"),
        "Boot": W.make_material("C_Boot", "Leather", base="#241c16", dark="#120d09", light="#3e3228"),
        "Knit": W.make_material("C_Knit", "Knit", base="#4a453d", dark="#2e2b26", ribs=40.0),
        "Binding": W.make_material("C_Binding", "Canvas", base="#34362d", dark="#22241e"),
        "Button": W.make_material("C_Button", "Bakelite", base="#2a1c14", light="#3e2a1c"),
    }


def telogreika(M, add):
    """A Soviet quilted work jacket: padded vertical channels, a buttoned placket, two patch pockets,
    a stand collar, a leather patch on the right elbow, knitted cuffs, the hem bound in canvas."""
    for part in ("UpperTorso", "RightUpperArm", "LeftUpperArm"):
        add(f"{part}Shell", shell(part, seed=hash(part) % 7), M["Quilt"], part)
    add("LowerTorsoShell", shell("LowerTorso", seed=3.0), M["Quilt"], "LowerTorso")
    for side, x in (("Right", -1.5), ("Left", 1.5)):
        bm = shell(f"{side}LowerArm", cuts=14, seed=4.0 if side == "Right" else 5.0)
        folds(bm, (x, 0, -0.45), (0, 0, 1), 0.16, 0.035, 0.32, seed=1.0)  # bunched at the elbow
        add(f"{side}LowerArmShell", bm, M["Quilt"], f"{side}LowerArm")
        # knitted cuff at the wrist
        add(f"{side}Cuff", shell(f"{side}LowerArm", out=0.045, cuts=6, z0=-1.42, z1=-1.26, seed=6.0), M["Knit"],
            f"{side}LowerArm")
    # the placket down the front, buttons on it
    add("Placket", W.pillow_box((-0.07, -0.56, -0.8), (0.07, -0.525, 0.78), cuts=4, bulge=(0.004, 0.006, 0.0)),
        M["Quilt"], "UpperTorso")
    add("PlacketLow", W.pillow_box((-0.07, -0.56, -1.2), (0.07, -0.525, -0.8), cuts=2, bulge=(0.004, 0.006, 0.0)),
        M["Quilt"], "LowerTorso")
    for i, z in enumerate((0.55, 0.2, -0.15, -0.5)):
        add(f"Button{i}", W.tube(0.56, 0.585, 0.045, v=z, xc=0.0, seg=14), M["Button"], "UpperTorso")
    add("Button4", W.tube(0.56, 0.585, 0.045, v=-0.98, xc=0.0, seg=14), M["Button"], "LowerTorso")
    # two patch pockets low on the front, a flap on each
    for i, x in enumerate((-0.55, 0.55)):
        add(f"Pocket{i}", W.pillow_box((x - 0.26, -0.58, -0.78), (x + 0.26, -0.53, -0.32), cuts=3,
                                       bulge=(0.006, 0.012, 0.006), wrinkle=0.004, seed=7.0 + i), M["Quilt"],
            "UpperTorso")
        add(f"PocketFlap{i}", W.pillow_box((x - 0.28, -0.595, -0.4), (x + 0.28, -0.535, -0.28), cuts=2,
                                           bulge=(0.004, 0.008, 0.01), seed=9.0 + i), M["Binding"], "UpperTorso")
    # the stand collar round the neck (the top face), its edge showing at the top of the front
    neck = [(p.x, p.y, 0.83) for p in T.round_box_ring(0.66, 0.66, 0.2, 48, 0.0)]
    add("Collar", W.ribbon(neck, 0.1, 0.06, side=lambda i: (0, 0, 1), closed=True), M["Quilt"], "UpperTorso")
    # a leather patch on the right elbow (the arm's outer side and back), a canvas one on the left
    # shoulder blade
    patch_on("RightLowerArm", "R", 0.05, 0.38, 0.5, 0.36, "RightLowerArm", M["Leather"], add_part(add), seed=1.0)
    patch_on("RightLowerArm", "B", 0.0, 0.38, 0.5, 0.36, "RightLowerArm", M["Leather"], add_part(add), seed=2.0)
    patch_on("UpperTorso", "B", 0.45, 0.25, 0.46, 0.4, "UpperTorso", M["Patch"], add_part(add), seed=3.0)
    # the hem, bound in canvas
    hem = [(p.x, p.y, -1.17) for p in T.round_box_ring(1.04, 0.54, 0.06, 64, 0.0)]
    add("Hem", W.ribbon(hem, 0.07, 0.03, side=lambda i: (0, 0, 1), closed=True), M["Binding"], "LowerTorso")


def padded_trousers(M, add):
    """Quilted work trousers: padded channels, canvas knee patches, a fly, boots of black leather."""
    add("LowerTorsoShell", shell("LowerTorso", seed=1.0), M["QuiltPants"], "LowerTorso")
    add("Fly", W.pillow_box((-0.05, -0.56, -1.2), (0.12, -0.525, -0.8), cuts=2, bulge=(0.003, 0.006, 0.0)),
        M["QuiltPants"], "LowerTorso")
    for side, x in (("Right", -0.5), ("Left", 0.5)):
        add(f"{side}UpperLegShell", shell(f"{side}UpperLeg", cuts=12, seed=2.0), M["QuiltPants"], f"{side}UpperLeg")
        bm = shell(f"{side}LowerLeg", cuts=14, seed=3.0)
        folds(bm, (x, 0, -3.45), (0, 0, 1), 0.14, 0.03, 0.22, seed=2.0)  # bunched over the boot
        add(f"{side}LowerLegShell", bm, M["QuiltPants"], f"{side}LowerLeg")
        patch_on(f"{side}LowerLeg", "F", 0.0, 0.42, 0.62, 0.42, f"{side}LowerLeg", M["Patch"], add_part(add),
                 seed=4.0)
        patch_on(f"{side}UpperLeg", "F", 0.0, -0.46, 0.62, 0.3, f"{side}UpperLeg", M["Patch"], add_part(add),
                 seed=5.0)
        add(f"{side}Boot", shell(f"{side}Foot", out=0.035, cuts=6, seed=6.0), M["Boot"], f"{side}Foot")
        # the outer leg seam
        sx = x + (0.53 if x > 0 else -0.53)
        add(f"{side}Seam", W.ribbon([(sx, 0.0, -1.2), (sx, 0.0, -2.4), (sx, 0.0, -3.6)], 0.03, 0.01,
                                    side=(0, 1, 0)), M["Binding"], f"{side}UpperLeg")


def add_part(add):
    """patch_on's adder: (name, bm, mat, part) like the garments' own."""
    return lambda name, bm, mat, part: add(name, bm, mat, part)


GARMENTS = {
    "Telogreika": ("Shirt", telogreika),
    "PaddedTrousers": ("Pants", padded_trousers),
}


# --------------------------------------------------------------------------------------------
# rendering the template
# --------------------------------------------------------------------------------------------

def shade(mats):
    """Point each material's emission at its colour, darkened by ambient occlusion and lit softly
    from above and in front, and make that the output."""
    for m in mats:
        b = W._BAKE[m.name]
        nb = b["nb"]
        col = b["color"]
        ao = nb.node("ShaderNodeAmbientOcclusion", {"Distance": 0.08}, samples=16, only_local=False)
        if isinstance(col, bpy.types.NodeSocket):
            nb.t.links.new(col, ao.inputs["Color"])
        geo = nb.node("ShaderNodeNewGeometry")
        lit = nb.vmath("DOT_PRODUCT", nb.out(geo, "Normal"), tuple(Vector((0.25, -0.45, 0.86)).normalized()))
        light = nb.maprange(lit, -1.0, 1.0, 0.62, 1.08)
        comb = nb.node("ShaderNodeCombineXYZ")
        for c in ("X", "Y", "Z"):
            nb.set(comb, c, light)
        final = nb.vmath("MULTIPLY", nb.out(ao, "Color"), nb.out(comb, 0))
        for link in list(b["emission"].inputs["Color"].links):
            nb.t.links.remove(link)
        nb.t.links.new(final, b["emission"].inputs["Color"])
        b["out_emit"].is_active_output = True


def face_view(part, face):
    """The rectangle a face of a part covers: its centre, the camera's forward and up, width, height."""
    (cx, cy, cz), (sx, sy, sz) = PARTS[part]
    c = Vector((cx, cy, cz))
    n = Vector(NORMALS[face])
    if face == "U":
        return c + n * sz / 2, -n, Vector((0, 1, 0)), sx, sy
    if face == "D":
        return c + n * sz / 2, -n, Vector((0, -1, 0)), sx, sy
    width = sx if face in "FB" else sy
    depth = sy / 2 if face in "FB" else sx / 2
    return c + n * depth, -n, Vector((0, 0, 1)), width, sz


def render_face(cam, part, face, objs, w_px, h_px):
    centre, forward, up, width, height = face_view(part, face)
    for o in objs:
        o.hide_render = o["part"] != part
    dist = 3.0
    cam.location = centre - forward * dist
    right = forward.cross(up)
    cam.matrix_world = Matrix((
        (right.x, up.x, -forward.x, cam.location.x),
        (right.y, up.y, -forward.y, cam.location.y),
        (right.z, up.z, -forward.z, cam.location.z),
        (0, 0, 0, 1),
    ))
    cam.data.type = "ORTHO"
    cam.data.clip_start = dist - 0.4
    cam.data.clip_end = dist + 0.3
    scene = bpy.context.scene
    rw = w_px * SS
    rh = max(4, round(rw * height / width))
    scene.render.resolution_x, scene.render.resolution_y = rw, rh
    cam.data.ortho_scale = max(width, height)
    path = os.path.join(OUT, "_face.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(rh, rw, 4)[::-1]
    bpy.data.images.remove(img)
    # to the template's rows, then averaged down
    rows = np.linspace(0, rh - 1, h_px * SS).round().astype(int)
    px = px[rows]
    return px.reshape(h_px, SS, w_px, SS, 4).mean(axis=(1, 3))


def bake_garment(gid):
    kind, build = GARMENTS[gid]
    scene = W.reset_scene()
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    col = bpy.data.collections.new(gid)
    scene.collection.children.link(col)
    M = mats_common()
    objs = []

    def add(name, bm, mat, part):
        obj = W.to_object(W.Part(name, bm, mat, bevel=0.0), col)
        obj["part"] = part
        objs.append(obj)

    build(M, add)
    for o in objs:
        W.apply_modifiers(o)
    W.unwrap_atlas(objs)
    W.bake_masks(objs, 2048)
    shade(list(M.values()))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    template = np.zeros((TH, TW, 4), dtype=np.float32)
    for face_id, part, r0, r1 in segments(kind):
        if not any(o["part"] == part for o in objs):
            continue
        x, y, w, h = FACES[face_id]
        rows = r1 - r0
        if face_id[1] in "UD":
            rows = h
        tile = render_face(cam, part, face_id[1], objs, w, rows)
        template[y + r0:y + r0 + rows, x:x + w] = tile
    # the same lift as the gear's colour maps, so the cloth and the kit over it match in the game
    rgb = np.clip(template[..., :3], 0, 1) ** GRADE["gamma"]
    grey = rgb.mean(axis=2, keepdims=True)
    template[..., :3] = np.clip(grey + (rgb - grey) * GRADE["saturation"], 0, 1)
    image = bpy.data.images.new(f"{kind}_{gid}", TW, TH, alpha=True)
    image.pixels.foreach_set(template[::-1].ravel())
    path = os.path.join(OUT, f"{kind}_{gid}.png")
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    print("BAKED", path)


def main():
    os.makedirs(OUT, exist_ok=True)
    for gid in WANTED or list(GARMENTS):
        bake_garment(gid)


if __name__ == "__main__":
    main()
