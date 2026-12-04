"""The rest of the wardrobe for the body bake (bake_body_pbr.py), modelled like the Telogreika.

Rather than a builder per garment, one top builder and one bottom builder read a spec in
build_clothing.py's own terms (fabric, neck, front, pockets, cuffs, hem, sleeves, knees, belt,
boots, extras: the catalog the classic templates were painted from) and model it in 3D round the
blocky R15 body with the gear kit's materials: the shell of cloth, folds at the elbows and over the
boots, plackets, pockets and flaps, buttons, zips, collars, cuffs, belts, boots, patches, tears.
bake_body_pbr.py then bakes each one onto the body's own atlases.

Importing this adds the garments to bake_clothing.GARMENTS under their appearance style ids (the
ids Config/ClothingMaps maps the styles to).

Colours are the styles' own (the catalog's `c`), taken back through the bake's grade so the cloth
comes out near the colour the style names.
"""

import random

import bmesh
from mathutils import Vector
from mathutils import noise as mnoise

import bake_clothing as C
import build_gear_tiers as T
import weapon_lib as W

GAMMA = 0.62  # bake_body_pbr.GRADE
LIFT = 1.06  # the recipes' dirt and shading land a little under their base colour


def ungraded(rgb, k=1.0):
    """The material colour the bake's grade lifts to about `rgb` (times k)."""
    out = []
    for v in rgb:
        x = min(255.0, v * k * LIFT) / 255.0
        out.append(round(255 * x ** (1 / GAMMA)))
    return "#%02x%02x%02x" % tuple(out)


# --------------------------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------------------------

def recipe_camo(nb, colors, weave=85.0, bottom=-1.3, mud_amt=0.45):
    """Woodland-style camouflage printed on the canvas: blobs of each colour over the first, from
    layered noise, the print a little worn so the canvas's dirt and creases still show."""
    surf = W.recipe_fabric(nb, base=colors[0], dark=colors[0], bleach=colors[0], weave=weave, bottom=bottom,
                           mud_amt=mud_amt)
    obj = W._common(nb)[0]
    col = surf.color
    for i, c in enumerate(colors[1:]):
        warped = nb.add_vec(nb.scale_vec(obj, (1.0, 1.0, 0.62)), (i * 7.3, i * 3.1, i * 5.7))
        n = nb.noise(warped, 1.9 + 0.5 * i, 3.0, 0.55, dist=0.35)
        mask = nb.maprange(n, 0.55 + 0.02 * i, 0.575 + 0.02 * i)
        col = nb.mix(nb.math("MULTIPLY", mask, 0.86), col, W.srgb(c))
    surf.color = col
    return surf


W.RECIPES["Camo"] = recipe_camo

WEAVES = {"canvas": 85.0, "cotton": 130.0, "denim": 100.0, "nylon": 170.0}


def cloth(M, key, fabric, c, bottom, grime=0.0, camo=None, k=1.0):
    """The material for `fabric` in colour c (made once per key)."""
    if key in M:
        return M[key]
    if camo:
        mat = W.make_material(f"G_{key}", "Camo", colors=[ungraded(x, k) for x in camo], bottom=bottom,
                              mud_amt=0.35 + grime * 0.6)
    elif fabric in ("knit", "fleece", "waffle"):
        mat = W.make_material(f"G_{key}", "Knit", base=ungraded(c, k), dark=ungraded(c, 0.68 * k),
                              fleck=ungraded(c, 1.22 * k), ribs=40.0 if fabric == "knit" else 70.0,
                              rows=60.0 if fabric == "knit" else 90.0)
    elif fabric == "leather":
        mat = W.make_material(f"G_{key}", "Leather", base=ungraded(c, k), dark=ungraded(c, 0.55 * k),
                              light=ungraded(c, 1.9 * k))
    else:
        mat = W.make_material(f"G_{key}", "Fabric", base=ungraded(c, k), dark=ungraded(c, 0.74 * k),
                              bleach=ungraded(c, 1.22 * k), weave=WEAVES.get(fabric, 85.0), bottom=bottom,
                              mud_amt=0.35 + grime * 0.6)
    M[key] = mat
    return mat


def kit(M):
    """The small hard bits every garment can use."""
    if "G_Zip" not in M:
        M["G_Zip"] = W.make_material("G_Zip", "Steel", base="#1e1f21", tint="#2a2b2e", wear="#6a6c6e", wear_amt=0.6)
        M["G_Button"] = W.make_material("G_Button", "Bakelite", base="#211813", light="#33251c")
        M["G_Boot"] = W.make_material("G_Boot", "Leather", base="#1f1712", dark="#0e0a08", light="#3a2d23")
        M["G_BootBlack"] = W.make_material("G_BootBlack", "Leather", base="#121212", dark="#070707", light="#2c2c2c")
        M["G_Rubber"] = W.make_material("G_Rubber", "Leather", base="#14160f", dark="#0a0b08", light="#262a1e")
        M["G_Sole"] = W.make_material("G_Sole", "Fabric", base="#8c887c", dark="#6a675e", bleach="#a6a296",
                                      weave=160.0, bottom=-3.9, mud_amt=0.7)
        M["G_Web"] = W.make_material("G_Web", "Canvas", base="#2f3024", dark="#1e1f17")
        M["G_Belt"] = W.make_material("G_Belt", "Leather", base="#2a1c13", dark="#140d08", light="#4a3626")
        M["G_Tape"] = W.make_material("G_Tape", "Fabric", base="#3c3d3b", dark="#2c2d2b", bleach="#5a5b58",
                                      weave=170.0, bottom=-3.9, mud_amt=0.3)
        M["G_Reflect"] = W.make_material("G_Reflect", "Fabric", base="#7d7d76", dark="#5c5c56", bleach="#8f8f88",
                                         weave=170.0, bottom=-3.9, mud_amt=0.5)
        M["G_Red"] = W.make_material("G_Red", "Fabric", base=ungraded((150, 36, 34)), dark=ungraded((110, 28, 26)),
                                     bleach=ungraded((170, 60, 56)), weave=130.0, bottom=-3.9, mud_amt=0.2)
        M["G_Tapeline"] = W.make_material("G_Tapeline", "Fabric", base=ungraded((150, 142, 112)),
                                          dark=ungraded((118, 110, 86)), bleach=ungraded((166, 158, 128)),
                                          weave=130.0, bottom=-3.9, mud_amt=0.3)
    return M


# --------------------------------------------------------------------------------------------
# shapes
# --------------------------------------------------------------------------------------------

def tear(bm, spots, seed=0.0):
    """Holes worn through: the faces round each (centre, radius) spot removed, ragged at the edge."""
    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        for centre, r in spots:
            n = mnoise.noise(c * 9.0 + Vector((seed, 0.0, 0.0)))
            if (c - Vector(centre)).length < r * (1.0 + 0.5 * n):
                gone.append(f)
                break
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    return bm


def fray(bm, z_hem, depth, seed=0.0):
    """A ragged hem: the cloth eaten back unevenly from z_hem by up to `depth`."""
    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        reach = depth * (0.5 + 0.5 * mnoise.noise(Vector((c.x * 5.0 + seed, c.y * 5.0, 0.0))))
        if c.z < z_hem + reach:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    return bm


def open_front(bm, half, z_top=None, v=None):
    """Cut the front open: faces facing forward within `half` of the centre line (above z_top if
    given), or inside a V from the shoulders (v = (half width at the top, depth))."""
    gone = []
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.y > -0.5:
            continue
        if v:
            w, depth = v
            if c.z > 0.8 - depth + depth * abs(c.x) / w:
                gone.append(f)
        elif abs(c.x) < half and (z_top is None or c.z < z_top):
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    return bm


def band(part, z0, z1, out=0.05, cuts=4, seed=0.0):
    return C.shell(part, out=out, cuts=cuts, z0=z0, z1=z1, bulge=0.008, seed=seed)


def front_box(x0, x1, z0, z1, y0=-0.58, y1=-0.53, cuts=3, bulge=(0.006, 0.012, 0.006), seed=0.0):
    return W.pillow_box((x0, y0, z0), (x1, y1, z1), cuts=cuts, bulge=bulge, wrinkle=0.004, seed=seed)


def pocket(add, name, x, z0, z1, w, mat, flap, seed, part="UpperTorso", buttons=None):
    """A patch pocket on the front with a flap over its mouth (and a button on the flap)."""
    add(name, front_box(x - w / 2, x + w / 2, z0, z1, seed=seed), mat, part)
    add(name + "Flap", front_box(x - w / 2 - 0.02, x + w / 2 + 0.02, z1 - 0.12, z1 + 0.02, y0=-0.595, y1=-0.535,
                                 cuts=2, bulge=(0.004, 0.008, 0.01), seed=seed + 1), flap, part)
    if buttons:
        add(name + "Button", W.tube(0.59, 0.61, 0.03, v=z1 - 0.07, xc=x, seg=12), buttons, part)


def neck_ring(z, a=0.66, b=0.66):
    return [(p.x, p.y, z) for p in T.round_box_ring(a, b, 0.2, 48, 0.0)]


# --------------------------------------------------------------------------------------------
# tops
# --------------------------------------------------------------------------------------------

def generic_top(spec):
    """A shirt or jacket from a catalog top spec."""

    def build(M, add):
        kit(M)
        c = spec["c"]
        seed = float(spec.get("seed", 0))
        rng = random.Random(spec.get("seed", 0))
        grime = spec.get("grime", 0.0)
        fabric = spec.get("fabric", "canvas")
        extras = spec.get("extras", ())
        hem = spec.get("hem", "untucked")
        sleeves = spec.get("sleeves", "long")
        neck = spec.get("neck")
        front = spec.get("front")
        torn = "tatter" in extras or "holes" in extras
        body = cloth(M, "Body", fabric, c, -1.25, grime, spec.get("camo"))
        trim = cloth(M, "Trim", fabric, c, -1.25, grime, spec.get("camo"), k=0.84)
        accent = spec.get("accent")
        acc = cloth(M, "Accent", "canvas", accent, -1.25, grime) if accent else trim
        knit = cloth(M, "Rib", "knit", c, -1.25, grime, k=0.9)
        cuts = 18 if torn else 12

        # the body of it
        up = C.shell("UpperTorso", cuts=cuts, seed=seed)
        low = None if hem == "tucked" else C.shell("LowerTorso", cuts=cuts, seed=seed + 1)
        if neck == "vneck":
            open_front(up, 0, v=(0.36, 0.42))
        elif neck == "scoop":
            open_front(up, 0, v=(0.5, 0.2))
        if front == "open":
            open_front(up, 0.2)
            if low:
                open_front(low, 0.2)
            under = cloth(M, "Under", "knit", spec.get("under", (176, 170, 156)), -1.25, grime)
            add("Under", W.pillow_box((-0.24, -0.535, -1.2 if low else -0.8), (0.24, -0.505, 0.8), cuts=4,
                                      bulge=(0.002, 0.006, 0.0)), under, "UpperTorso")
            for x in (-0.21, 0.21):
                add(f"Facing{x}", W.pillow_box((x - 0.03, -0.575, -1.2 if low else -0.8), (x + 0.03, -0.53, 0.8),
                                               cuts=3, bulge=(0.003, 0.006, 0.0)), trim, "UpperTorso")
        if torn:
            spots = [((rng.uniform(-0.8, 0.8), rng.choice((-0.53, 0.53)), rng.uniform(-0.6, 0.6)),
                      rng.uniform(0.1, 0.17)) for _ in range(4)]
            tear(up, spots, seed)
        if low and "tatter" in extras:
            fray(low, -1.23, 0.22, seed)
        add("UpperTorsoShell", up, body, "UpperTorso")
        if low:
            add("LowerTorsoShell", low, body, "LowerTorso")
            if hem == "long":
                ring = [(p.x, p.y, -1.17) for p in T.round_box_ring(1.04, 0.54, 0.06, 64, 0.0)]
                add("Hem", W.ribbon(ring, 0.07, 0.03, side=lambda i: (0, 0, 1), closed=True), trim, "LowerTorso")
            elif hem == "rib":
                add("HemRib", band("LowerTorso", -1.23, -1.02, out=0.05, seed=seed), knit, "LowerTorso")
        else:
            # tucked in: the fold where it goes into the trousers
            ring = [(p.x, p.y, -0.77) for p in T.round_box_ring(1.03, 0.53, 0.05, 64, 0.0)]
            add("Tuck", W.ribbon(ring, 0.05, 0.02, side=lambda i: (0, 0, 1), closed=True), body, "UpperTorso")

        # sleeves
        for side, x in (("Right", -1.5), ("Left", 1.5)):
            if sleeves == "none":
                continue
            if sleeves == "short":
                add(f"{side}Sleeve", C.shell(f"{side}UpperArm", out=0.045, cuts=8, z0=-0.02, seed=seed + 2), body,
                    f"{side}UpperArm")
                add(f"{side}SleeveHem", band(f"{side}UpperArm", -0.06, 0.06, out=0.06, seed=seed), trim,
                    f"{side}UpperArm")
                continue
            add(f"{side}UpperArmShell", C.shell(f"{side}UpperArm", cuts=cuts, seed=seed + 3), body,
                f"{side}UpperArm")
            if sleeves == "rolled":
                add(f"{side}LowerArmShell", C.shell(f"{side}LowerArm", cuts=8, z0=-0.8, seed=seed + 4), body,
                    f"{side}LowerArm")
                add(f"{side}Roll", band(f"{side}LowerArm", -0.86, -0.66, out=0.08, seed=seed), trim,
                    f"{side}LowerArm")
                continue
            bm = C.shell(f"{side}LowerArm", cuts=14, seed=seed + 5)
            C.folds(bm, (x, 0, -0.45), (0, 0, 1), 0.16, 0.03, 0.3, seed=seed)  # bunched at the elbow
            if "tatter" in extras:
                fray(bm, -1.45, 0.25, seed + len(side))
            add(f"{side}LowerArmShell", bm, body, f"{side}LowerArm")
            cuff = spec.get("cuffs")
            if cuff == "rib":
                add(f"{side}Cuff", band(f"{side}LowerArm", -1.42, -1.26, out=0.045, cuts=6), knit,
                    f"{side}LowerArm")
            elif cuff == "band":
                add(f"{side}Cuff", band(f"{side}LowerArm", -1.42, -1.3, out=0.05), trim, f"{side}LowerArm")
            elif cuff == "rolled":
                add(f"{side}Cuff", band(f"{side}LowerArm", -1.42, -1.2, out=0.075), trim, f"{side}LowerArm")
            if "tape" in extras:
                add(f"{side}Tape", band(f"{side}LowerArm", -1.34, -1.18, out=0.065, cuts=6), M["G_Tape"],
                    f"{side}LowerArm")

        # collar
        if neck in ("collar", "standing", "sherpa", "placket"):
            width = {"collar": 0.08, "standing": 0.13, "sherpa": 0.14, "placket": 0.06}[neck]
            mat = cloth(M, "Sherpa", "fleece", (196, 186, 160), -1.25) if neck == "sherpa" else body
            add("Collar", W.ribbon(neck_ring(0.83 + width / 4), width, 0.06, side=lambda i: (0, 0, 1), closed=True),
                mat, "UpperTorso")
            if neck == "collar":
                for x0, x1 in ((-0.34, -0.06), (0.06, 0.34)):
                    add(f"CollarPoint{x0}", front_box(x0, x1, 0.6, 0.83, y0=-0.575, y1=-0.535, cuts=2,
                                                      bulge=(0.003, 0.006, 0.004)), body, "UpperTorso")
        elif neck in ("crew", "scoop"):
            add("NeckRib", W.ribbon(neck_ring(0.83), 0.06, 0.05, side=lambda i: (0, 0, 1), closed=True), knit,
                "UpperTorso")
        elif neck == "vneck":
            v = [(-0.36, -0.535, 0.8), (0.0, -0.535, 0.38), (0.36, -0.535, 0.8)]
            add("VNeck", W.ribbon(v, 0.06, 0.025, side=(0, 0, 1)), trim, "UpperTorso")
            add("NeckBack", W.ribbon(neck_ring(0.83), 0.05, 0.04, side=lambda i: (0, 0, 1), closed=True), trim,
                "UpperTorso")
        elif neck in ("hood", "hoodzip"):
            add("Hood", W.pillow_box((-0.52, 0.5, 0.22), (0.52, 0.8, 0.86), cuts=6, bulge=(0.05, 0.06, 0.04),
                                     wrinkle=0.012, seed=seed), body, "UpperTorso")
            add("HoodRim", W.ribbon(neck_ring(0.85, 0.6, 0.6), 0.08, 0.06, side=lambda i: (0, 0, 1), closed=True),
                trim, "UpperTorso")
        elif neck == "lapel":
            for x in (-0.22, 0.22):
                add(f"Lapel{x}", W.pillow_box((x - 0.14, -0.575, 0.12), (x + 0.14, -0.535, 0.83), cuts=3,
                                              bulge=(0.003, 0.006, 0.003), taper_top=(0, 1.5)), trim, "UpperTorso")

        # the front
        top = 0.8
        bottom = -1.2 if low else -0.8
        if front == "zip" or neck == "hoodzip":
            add("Zip", W.pillow_box((-0.022, -0.566, bottom + 0.02), (0.022, -0.53, top), cuts=2,
                                    bulge=(0.0, 0.003, 0.0)), M["G_Zip"], "UpperTorso")
            add("ZipPull", W.box((0.05, 0.02, 0.1), (0.0, -0.575, top - 0.08)), M["G_Zip"], "UpperTorso")
        elif front in ("buttons", "placket"):
            z_low = bottom if front == "buttons" else 0.3
            add("Placket", W.pillow_box((-0.07, -0.56, z_low), (0.07, -0.525, top), cuts=4,
                                        bulge=(0.004, 0.006, 0.0)), trim, "UpperTorso")
            steps = 5 if front == "buttons" else 3
            for i in range(steps):
                z = top - 0.15 - i * (top - 0.15 - (z_low + 0.12)) / max(steps - 1, 1)
                add(f"Button{i}", W.tube(0.56, 0.585, 0.04, v=z, xc=0.0, seg=12), M["G_Button"], "UpperTorso")

        # pockets
        pockets = set(spec.get("pockets", ()))
        if "cargo4" in pockets:
            pockets |= {"chest2", "hip2"}
        buttons = M["G_Button"] if fabric == "canvas" else None
        if "chest2" in pockets:
            for i, x in enumerate((-0.5, 0.5)):
                pocket(add, f"Chest{i}", x, 0.12, 0.55, 0.42, body, trim, seed + 10 + i, buttons=buttons)
        elif "chest1" in pockets:
            pocket(add, "Chest", 0.5, 0.15, 0.52, 0.36, body, trim, seed + 10, buttons=None)
        if "hip2" in pockets and low is not None:
            for i, x in enumerate((-0.55, 0.55)):
                pocket(add, f"Hip{i}", x, -0.75, -0.3, 0.5, body, trim, seed + 12 + i, buttons=buttons)
        if "hipzip" in pockets:
            for x in (-1, 1):
                add(f"HipZip{x}", W.ribbon([(0.4 * x, -0.538, -0.7), (0.7 * x, -0.538, -0.25)], 0.03, 0.012,
                                           side=(0, 0, 1)), M["G_Zip"], "UpperTorso")
        if "kangaroo" in pockets:
            add("Kangaroo", front_box(-0.62, 0.62, -0.78, -0.3, seed=seed + 14), body, "UpperTorso")

        # extras
        patch_cloth = cloth(M, "Patch", "canvas", c, -1.25, grime, k=1.18)
        if "elbow" in extras:
            mat = cloth(M, "Elbow", "leather" if fabric == "leather" else "canvas", c, -1.25, grime,
                        k=0.7 if fabric != "leather" else 1.4)
            for side in ("Right", "Left"):
                C.patch_on(f"{side}LowerArm", "B", 0.0, 0.36, 0.5, 0.34, f"{side}LowerArm", mat, add, seed=seed)
        if "shoulder" in extras:
            C.patch_on("LeftUpperArm", "L", 0.0, 0.2, 0.42, 0.42, "LeftUpperArm", acc, add, seed=seed + 1)
        if "nametape" in extras:
            add("NameTape", front_box(-0.74, -0.26, 0.6, 0.7, y0=-0.585, y1=-0.535, cuts=2,
                                      bulge=(0.002, 0.004, 0.002)), M["G_Tapeline"], "UpperTorso")
        if "epaulettes" in extras:
            for x in (-0.78, 0.78):
                add(f"Epaulette{x}", W.pillow_box((x - 0.2, -0.32, 0.8), (x + 0.2, 0.32, 0.87), cuts=2,
                                                  bulge=(0.004, 0.004, 0.006)), trim, "UpperTorso")
        if "patch" in extras:
            C.patch_on("UpperTorso", "B", 0.4, 0.25, 0.44, 0.38, "UpperTorso", patch_cloth, add, seed=seed + 2)
        if "drawcord" in extras and low is not None:
            ring = [(p.x, p.y, -1.12) for p in T.round_box_ring(1.05, 0.55, 0.06, 64, 0.0)]
            add("Drawcord", W.ribbon(ring, 0.03, 0.03, side=lambda i: (0, 0, 1), closed=True), trim, "LowerTorso")
        if "sash" in extras and low is not None:
            ring = [(p.x, p.y, -0.92) for p in T.round_box_ring(1.06, 0.56, 0.06, 64, 0.0)]
            add("Sash", W.ribbon(ring, 0.16, 0.035, side=lambda i: (0, 0, 1), closed=True), acc, "LowerTorso")
            add("SashEnd", W.pillow_box((0.28, -0.6, -1.2), (0.42, -0.565, -0.86), cuts=3,
                                        bulge=(0.004, 0.006, 0.0), wrinkle=0.006, seed=seed), acc, "LowerTorso")
        if "reflect" in extras:
            add("ReflectBand", band("UpperTorso", -0.42, -0.3, out=0.045, cuts=6), M["G_Reflect"], "UpperTorso")
            for side in ("Right", "Left"):
                add(f"{side}Reflect", band(f"{side}LowerArm", -0.95, -0.85, out=0.05), M["G_Reflect"],
                    f"{side}LowerArm")
        if "stripes" in extras and accent:
            for side, sx in (("Right", -2.03), ("Left", 2.03)):
                for k, dy in enumerate((-0.12, 0.12)):
                    add(f"{side}Stripe{k}", W.ribbon([(sx, dy, 0.8), (sx, dy, -0.35), (sx, dy, -1.4)], 0.07, 0.012,
                                                     side=(0, 1, 0)), acc, f"{side}UpperArm")
        if "cross" in extras:
            add("CrossV", front_box(0.47, 0.55, 0.2, 0.48, y0=-0.6, y1=-0.575, cuts=2, bulge=(0.0, 0.002, 0.0)),
                M["G_Red"], "UpperTorso")
            add("CrossH", front_box(0.37, 0.65, 0.3, 0.38, y0=-0.6, y1=-0.575, cuts=2, bulge=(0.0, 0.002, 0.0)),
                M["G_Red"], "UpperTorso")
        if "badge" in extras:
            add("Badge", front_box(0.36, 0.56, 0.6, 0.76, y0=-0.6, y1=-0.56, cuts=2, bulge=(0.0, 0.004, 0.0)),
                M["G_Zip"], "UpperTorso")

    return build


# --------------------------------------------------------------------------------------------
# bottoms
# --------------------------------------------------------------------------------------------

def generic_bottom(spec):
    """Trousers (and the boots under them) from a catalog bottom spec."""

    def build(M, add):
        kit(M)
        c = spec["c"]
        seed = float(spec.get("seed", 0))
        grime = spec.get("grime", 0.0)
        fabric = spec.get("fabric", "canvas")
        extras = spec.get("extras", ())
        knees = spec.get("knees")
        belt = spec.get("belt", "none")
        boots = spec.get("boots", "work")
        shorts = spec.get("length") == "shorts"
        torn = "tatter" in extras or knees == "rip"
        body = cloth(M, "Body", fabric, c, -3.9, grime, spec.get("camo"))
        trim = cloth(M, "Trim", fabric, c, -3.9, grime, spec.get("camo"), k=0.84)
        accent = spec.get("accent")
        acc = cloth(M, "Accent", "canvas", accent, -3.9, grime) if accent else trim
        cuts = 16 if torn else 12

        add("LowerTorsoShell", C.shell("LowerTorso", cuts=cuts, seed=seed), body, "LowerTorso")
        if belt not in ("drawstring", "elastic") and "tatter" not in extras:
            add("Fly", W.pillow_box((-0.05, -0.56, -1.2), (0.12, -0.525, -0.86), cuts=2,
                                    bulge=(0.003, 0.006, 0.0)), trim, "LowerTorso")

        boot_mat = {"combat": M["G_BootBlack"], "rain": M["G_Rubber"], "sneaker": M["G_Sole"]}.get(boots, M["G_Boot"])
        shaft_top = {"combat": -3.22, "rain": -3.08, "work": -3.42, "hiking": -3.4}.get(boots)
        for side, x, outer in (("Right", -0.5, "R"), ("Left", 0.5, "L")):
            leg = f"{side}UpperLeg"
            shin = f"{side}LowerLeg"
            if shorts:
                bm = C.shell(leg, cuts=cuts, z0=-2.2, seed=seed + 1)
                add(f"{side}UpperLegShell", bm, body, leg)
                add(f"{side}ShortsHem", band(leg, -2.24, -2.12, out=0.05), trim, leg)
            else:
                up = C.shell(leg, cuts=cuts, seed=seed + 1)
                bm = C.shell(shin, cuts=14 if not torn else 16, seed=seed + 2)
                C.folds(bm, (x, 0, -3.45), (0, 0, 1), 0.14, 0.03, 0.22, seed=seed)  # bunched over the boot
                if knees == "rip":
                    tear(bm, [((x, -0.53, -2.52), 0.15)], seed)
                    tear(up, [((x + 0.15, -0.53, -2.1), 0.06)], seed + 1)
                if "tatter" in extras:
                    fray(bm, (shaft_top or -3.61) - 0.02, 0.2, seed + len(side))
                add(f"{side}UpperLegShell", up, body, leg)
                add(f"{side}LowerLegShell", bm, body, shin)
                if knees == "pad":
                    pad = cloth(M, "Pad", "canvas", c, -3.9, grime, k=0.62)
                    C.patch_on(shin, "F", 0.0, 0.4, 0.66, 0.38, shin, pad, add, seed=seed + 3, raised=0.05)
                elif knees == "patch":
                    patch = cloth(M, "Patch", "canvas", c, -3.9, grime, k=1.2)
                    C.patch_on(shin, "F", 0.0, 0.42, 0.62, 0.42, shin, patch, add, seed=seed + 3)
                elif knees == "fade":
                    fade = cloth(M, "Fade", fabric, c, -3.9, grime, k=1.25)
                    C.patch_on(shin, "F", 0.0, 0.38, 0.58, 0.5, shin, fade, add, seed=seed + 3, raised=0.004)
                if "reflect" in extras:
                    for k, z in enumerate((-2.95, -3.2)):
                        add(f"{side}Reflect{k}", band(shin, z - 0.05, z + 0.05, out=0.05), M["G_Reflect"], shin)
                if "tape" in extras:
                    add(f"{side}Tape", band(shin, -3.5, -3.34, out=0.065, cuts=6), M["G_Tape"], shin)
                if "zipoff" in extras:
                    add(f"{side}ZipOff", band(leg, -2.36, -2.33, out=0.045, cuts=4), M["G_Zip"], leg)
            # pockets on the outer thigh
            pockets = spec.get("pockets", "none")
            if pockets == "cargo":
                C.patch_on(leg, outer, 0.0, -0.08, 0.56, 0.5, leg, body, add, seed=seed + 4, raised=0.045)
                C.patch_on(leg, outer, 0.0, 0.2, 0.6, 0.14, leg, trim, add, seed=seed + 5, raised=0.06)
            elif pockets == "carpenter":
                if side == "Right":
                    C.patch_on(leg, outer, 0.05, -0.05, 0.3, 0.55, leg, body, add, seed=seed + 4, raised=0.04)
                else:
                    C.patch_on(leg, outer, 0.0, 0.25, 0.12, 0.3, leg, trim, add, seed=seed + 4, raised=0.035)
            if "stripes" in extras and accent:
                sx = x + (0.535 if x > 0 else -0.535)
                add(f"{side}Stripe", W.ribbon([(sx, 0.0, -1.2), (sx, 0.0, -2.4), (sx, 0.0, -3.5)], 0.08, 0.012,
                                              side=(0, 1, 0)), acc, leg)
            else:
                # the outer leg seam
                sx = x + (0.53 if x > 0 else -0.53)
                add(f"{side}Seam", W.ribbon([(sx, 0.0, -1.2), (sx, 0.0, -2.4), (sx, 0.0, -3.6)], 0.03, 0.01,
                                            side=(0, 1, 0)), trim, leg)
            # boots
            foot = f"{side}Foot"
            add(f"{side}Boot", C.shell(foot, out=0.035, cuts=6, seed=seed + 6), boot_mat, foot)
            if boots == "sneaker":
                add(f"{side}Sole", band(foot, -3.95, -3.84, out=0.05), M["G_Sole"], foot)
            elif shaft_top and not shorts:
                add(f"{side}Shaft", band(shin, -3.66, shaft_top, out=0.06, cuts=6, seed=seed + 7), boot_mat, shin)
            elif shaft_top:
                add(f"{side}Shaft", band(shin, -3.66, -3.42, out=0.035, cuts=6, seed=seed + 7), boot_mat, shin)

        # the hips: slanted pocket mouths, the belt
        pockets = spec.get("pockets", "none")
        if pockets in ("slash", "jeans", "cargo", "carpenter"):
            for s in (-1, 1):
                add(f"Slash{s}", W.ribbon([(0.62 * s, -0.537, -0.82), (0.9 * s, -0.537, -1.18)], 0.025, 0.01,
                                          side=(0, 0, 1)), trim, "LowerTorso")
        if belt in ("web", "leather"):
            ring = [(p.x, p.y, -0.88) for p in T.round_box_ring(1.04, 0.54, 0.06, 64, 0.0)]
            mat = M["G_Web"] if belt == "web" else M["G_Belt"]
            add("Belt", W.ribbon(ring, 0.12, 0.025, side=lambda i: (0, 0, 1), closed=True), mat, "LowerTorso")
            add("Buckle", W.rect_frame(0.2, 0.16, 0.03, 0.02, (0.0, -0.575, -0.88), cross=belt == "leather"),
                M["G_Zip"], "LowerTorso")
        elif belt == "drawstring":
            ring = [(p.x, p.y, -0.86) for p in T.round_box_ring(1.04, 0.54, 0.06, 64, 0.0)]
            add("Waist", W.ribbon(ring, 0.1, 0.03, side=lambda i: (0, 0, 1), closed=True), trim, "LowerTorso")
            for k, x in enumerate((-0.08, 0.08)):
                add(f"Cord{k}", W.ribbon([(x, -0.56, -0.86), (x * 1.6, -0.565, -1.0), (x * 1.3, -0.565, -1.16)], 0.025,
                                         0.02, side=(1, 0, 0)), M["G_Sole"], "LowerTorso")
        elif belt == "elastic":
            add("Waist", band("LowerTorso", -0.94, -0.79, out=0.05, cuts=6), cloth(M, "Rib", "knit", c, -3.9, grime),
                "LowerTorso")

    return build


# --------------------------------------------------------------------------------------------
# the garments the items wear (Config/Items looks), in build_clothing.py's catalog terms
# --------------------------------------------------------------------------------------------

WOODLAND = [(96, 98, 70), (70, 80, 52), (92, 72, 50), (36, 36, 30)]

TOPS = {
    "Rags": dict(c=(118, 104, 82), fabric="canvas", neck="crew", sleeves="rolled", hem="untucked",
                 extras=("tatter",), seed=393, grime=0.6),
    "SweaterMoss": dict(c=(82, 92, 62), fabric="knit", neck="crew", cuffs="rib", hem="rib", extras=("elbow",),
                        seed=262),
    "BDUWoodland": dict(c=WOODLAND[0], fabric="canvas", neck="collar", front="buttons", pockets=("cargo4",),
                        cuffs="band", hem="untucked", extras=("nametape", "shoulder"), seed=300, camo=WOODLAND),
    "LeatherBlack": dict(c=(30, 30, 32), fabric="leather", neck="lapel", front="zip", pockets=("hipzip", "chest1"),
                         cuffs="band", hem="untucked", extras=("elbow",), seed=190),
    "ScrubsTeal": dict(c=(62, 128, 128), fabric="cotton", sleeves="short", neck="vneck", pockets=("chest1",),
                       hem="untucked", extras=("cross",), seed=310),
    "CoverallGrey": dict(c=(100, 102, 100), fabric="canvas", neck="collar", front="zip", pockets=("chest2",),
                         cuffs="band", hem="long", extras=("nametape",), seed=361),
    "Hazmat": dict(c=(206, 172, 40), fabric="nylon", neck="standing", front="zip", cuffs="band", hem="long",
                   extras=("tape",), seed=391, grime=0.3),
    "Robe": dict(c=(96, 30, 32), fabric="canvas", neck="vneck", cuffs="rolled", hem="long",
                 extras=("sash", "tatter"), accent=(40, 32, 30), seed=392, grime=0.4),
}

BOTTOMS = {
    "RagsPants": dict(c=(104, 92, 72), fabric="canvas", pockets="slash", knees="rip", belt="none", boots="work",
                      extras=("tatter",), seed=742, grime=0.7),
    "CargoKhaki": dict(c=(140, 124, 94), fabric="canvas", pockets="cargo", knees="pad", belt="web", boots="work",
                       seed=502),
    "WorkDuck": dict(c=(132, 100, 64), fabric="canvas", pockets="carpenter", knees="patch", belt="leather",
                     boots="work", seed=540),
    "BDUPantsWoodland": dict(c=WOODLAND[0], fabric="canvas", pockets="cargo", knees="pad", belt="web",
                             boots="combat", seed=560, camo=WOODLAND),
    "CoverallPantsGrey": dict(c=(100, 102, 100), fabric="canvas", pockets="carpenter", knees="patch", belt="none",
                              boots="work", seed=641),
    "HazmatPants": dict(c=(206, 172, 40), fabric="nylon", pockets="none", belt="none", boots="rain",
                        extras=("tape",), seed=740),
    "RobePants": dict(c=(96, 30, 32), fabric="canvas", pockets="none", belt="drawstring", boots="work",
                      extras=("tatter",), seed=741, grime=0.5),
}

for _gid, _spec in TOPS.items():
    C.GARMENTS[_gid] = ("Shirt", generic_top(_spec))
for _gid, _spec in BOTTOMS.items():
    C.GARMENTS[_gid] = ("Pants", generic_bottom(_spec))
