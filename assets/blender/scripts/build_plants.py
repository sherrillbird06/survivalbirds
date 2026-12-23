"""The zone kit's five-year plants, moss and litter, wearing make_plant_atlas.py's sheets.

    blender -b --factory-startup --python assets/blender/scripts/build_plants.py [-- Weeds | Stalks | Trees | Broadleaf | Cover]

Out: assets/export/Zone_Kit/plants/<sheet>.fbx beside its maps, and assets/blender/Zone_Plants_<sheet>.blend.
KIT lists every piece. A `_Far` piece is the same plant for the distance. Units are studs, +Z up, feet at 0.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import plant_lib as P
import sheet_lib as S
from mathutils import Vector
from plant_shapes import OUT, WORK, Sheet
from plants_cover import growth, litter
from plants_trees import birch_sapling, birch_tree, broad_tree, pine_sapling, pine_tree, thicket, young_tree
from plants_weeds import burdock, burdock_far, crack_line, goldenrod, mugwort, nettle, nettle_far, oat_grass, oat_grass_far


def pair(make, name, seed, far=None, **more):
    """A piece and its far version: from its own builder if it has one, else the same builder told `far`."""
    tail = (far, f"{name}_Far", seed, more) if callable(far) else (make, f"{name}_Far", seed, {**more, "far": far})
    return [(make, name, seed, more), tail]


def tiers(make, name, sizes, far=4, **more):
    return [piece for i, (seed, tall) in enumerate(sizes) for piece in pair(make, f"{name}_{i + 1:02d}", seed, far, tall=tall, **more)]


KIT = {
    "Weeds": [
        *pair(nettle, "Weed_Nettle_01", 1, nettle_far),
        *pair(nettle, "Weed_Nettle_02", 11, nettle_far, spread=2.5, tall=(3.8, 6.4)),
        *pair(nettle, "Weed_Nettle_03", 12, nettle_far, spread=1.3, tall=(2.0, 3.6)),
        *pair(nettle, "Weed_Nettle_04", 13, nettle_far, stems=15, spread=2.1, tall=(2.6, 4.8)),
        *pair(burdock, "Weed_Burdock_01", 2, burdock_far),
        *pair(burdock, "Weed_Burdock_02", 21, burdock_far, stems=2),
        *pair(burdock, "Weed_Burdock_03", 22, burdock_far, stems=1),
        *pair(burdock, "Weed_Burdock_04", 23, burdock_far, stems=4),
        *pair(oat_grass, "Weed_OatGrass_01", 3, oat_grass_far),
        *pair(oat_grass, "Weed_OatGrass_02", 31, oat_grass_far, tufts=4),
        *pair(oat_grass, "Weed_OatGrass_03", 32, oat_grass_far, tufts=2),
        *pair(oat_grass, "Weed_OatGrass_04", 33, oat_grass_far, tufts=5),
    ],
    "Stalks": [
        *pair(mugwort, "Weed_Mugwort_01", 41, 4),
        *pair(mugwort, "Weed_Mugwort_02", 42, 4, stems=16, spread=1.7, tall=(4.4, 6.5)),
        *pair(mugwort, "Weed_Mugwort_03", 43, 4, stems=7, spread=0.8, tall=(2.4, 3.8)),
        *pair(mugwort, "Weed_Mugwort_04", 44, 4, stems=10, spread=1.6, tall=(2.8, 5.2)),
        *pair(goldenrod, "Weed_Goldenrod_01", 51, 4),
        *pair(goldenrod, "Weed_Goldenrod_02", 52, 4, stems=22, spread=2.1, tall=(4.4, 6.5)),
        *pair(goldenrod, "Weed_Goldenrod_03", 53, 4, stems=9, spread=0.9, tall=(2.6, 4.2)),
        *pair(goldenrod, "Weed_Goldenrod_04", 54, 4, stems=13, spread=1.8, tall=(3.2, 5.4)),
        (crack_line, "WeedLine_8_01", 61, {}),
        (crack_line, "WeedLine_8_02", 62, {"rich": 0.55}),
        (crack_line, "WeedLine_4_01", 63, {"long": 4.0, "rich": 1.3}),
        (crack_line, "WeedLine_4_02", 64, {"long": 4.0, "rich": 0.7}),
    ],
    "Trees": [
        *tiers(birch_sapling, "Sapling_Birch", ((5, 7.5), (15, 2.8), (16, 4.9), (17, 11.5))),
        *tiers(pine_sapling, "Sapling_Pine", ((6, 5.4), (25, 2.4), (26, 3.9), (27, 9.6)), 3),
        *pair(birch_tree, "Tree_Birch_01", 7, True),
        *pair(birch_tree, "Tree_Birch_02", 71, True, tall=50.0),
        *pair(birch_tree, "Tree_Birch_03", 72, True, tall=41.0),
        *pair(birch_tree, "Tree_Birch_04", 73, True, tall=56.0),
        *pair(pine_tree, "Tree_Pine_01", 8, True),
        *pair(pine_tree, "Tree_Pine_02", 81, True, tall=58.0),
        *pair(pine_tree, "Tree_Pine_03", 82, True, tall=47.0),
        *pair(pine_tree, "Tree_Pine_04", 83, True, tall=64.0),
    ],
    "Broadleaf": [
        *tiers(young_tree, "Sapling_Aspen", ((101, 6.4), (102, 3.0), (103, 9.0), (104, 13.0)), kind="aspen"),
        *tiers(young_tree, "Sapling_BoxElder", ((111, 5.2), (112, 2.7), (113, 8.2), (114, 11.0)), kind="boxelder"),
        *tiers(young_tree, "Sapling_Willow", ((121, 4.6), (122, 2.4), (123, 7.2), (124, 10.0)), kind="willow"),
        *tiers(young_tree, "Sapling_Poplar", ((131, 7.0), (132, 3.4), (133, 9.0), (134, 14.0)), kind="poplar"),
        *pair(thicket, "Thicket_Willow_01", 141, 4, kind="willow"),
        *pair(thicket, "Thicket_Willow_02", 142, 4, kind="willow", stems=15, spread=2.8, tall=(6, 10)),
        *pair(thicket, "Thicket_Poplar_01", 143, 4, kind="poplar", stems=20, spread=3.6, tall=(12, 18)),
        *pair(thicket, "Thicket_Poplar_02", 144, 4, kind="poplar", stems=12, spread=2.4, tall=(7, 11)),
        *pair(broad_tree, "Tree_Lime_01", 151, True, kind="lime"),
        *pair(broad_tree, "Tree_Lime_02", 152, True, kind="lime"),
        *pair(broad_tree, "Tree_Lime_03", 155, True, kind="lime"),
        *pair(broad_tree, "Tree_Lime_04", 156, True, kind="lime"),
        *pair(broad_tree, "Tree_Poplar_01", 153, True, kind="poplar"),
        *pair(broad_tree, "Tree_Poplar_02", 154, True, kind="poplar"),
        *pair(broad_tree, "Tree_Poplar_03", 157, True, kind="poplar"),
        *pair(broad_tree, "Tree_Poplar_04", 158, True, kind="poplar"),
    ],
    "Cover": [
        *((growth, f"Moss_Patch_{i + 1:02d}", 0, {"cell": f"Moss{i}", "wide": wide}) for i, wide in enumerate((3.4, 2.2, 1.4))),
        *((growth, f"Moss_Edge_{i + 1:02d}", 0, {"cell": f"MossEdge{i}", "wide": 7.9}) for i in range(2)),
        *((growth, f"Moss_Drip_{i + 1:02d}", 0, {"cell": f"MossDrip{i}", "wide": wide}) for i, wide in enumerate((1.6, 2.2))),
        *((growth, f"Lichen_{i + 1:02d}", 0, {"cell": f"Lichen{i}", "wide": wide, "proud": 0.0}) for i, wide in enumerate((1.6, 1.2, 0.8))),
        (litter, "Litter_Flat_01", 161, {"wide": 7.0, "deep": 6.0, "count": 150}),
        (litter, "Litter_Flat_02", 162, {"wide": 4.5, "deep": 4.0, "count": 60}),
        (litter, "Litter_Flat_03", 163, {"wide": 3.0, "deep": 2.4, "count": 24}),
        (litter, "Litter_Drift_01", 164, {"wide": 8.0, "deep": 2.2, "count": 210, "drift": 0.45}),
        (litter, "Litter_Drift_02", 165, {"wide": 4.0, "deep": 1.6, "count": 90, "drift": 0.3}),
    ],
}


def replace(path, text):
    """Writes a file in one move, so sheets built side by side never read half of it."""
    with open(f"{path}.{os.getpid()}", "w", encoding="utf8", newline="\n") as file:
        file.write(text)
    os.replace(f"{path}.{os.getpid()}", path)


def facts(obj, sheet):
    """What placing it in Studio needs (x, y, z land as -x, z, y): its size, and its middle from its foot."""
    low, high = (Vector([pick(v.co[i] for v in obj.data.vertices) for i in range(3)]) for pick in (min, max))
    middle, size = (low + high) / 2, high - low
    return {"sheet": sheet, "middle": [-middle.x, middle.z, middle.y], "size": [size.x, size.z, size.y], "triangles": len(obj.data.loop_triangles) or len(obj.data.polygons)}


def write_table():
    """src/shared/Config/ZonePlantPieces.luau, from every sheet built so far."""
    pieces = {}
    for group in KIT:
        path = os.path.join(WORK, f"pieces_{group}.json")
        if os.path.exists(path):
            with open(path) as file:
                pieces.update(json.load(file))
    vector = lambda v: "Vector3.new(" + ", ".join(f"{x:.4f}" for x in v) + ")"  # noqa: E731
    rows = [f'\t{n} = {{\n\t\tsheet = "{p["sheet"]}",\n\t\tmiddle = {vector(p["middle"])},\n\t\tsize = {vector(p["size"])},\n\t\ttriangles = {p["triangles"]},\n\t}},\n' for n, p in sorted(pieces.items())]
    replace(os.path.join(S.ROOT, "src", "shared", "Config", "ZonePlantPieces.luau"), ("--!strict\n-- Written by assets/blender/scripts/build_plants.py: change the kit there, not here.\n"
                   "-- Every plant piece: the sheet it wears, its middle measured from its foot, its size in studs and its triangles.\n\n"
                   "export type Piece = { sheet: string, middle: Vector3, size: Vector3, triangles: number }\n\n"
                   "local ZonePlantPieces: { [string]: Piece } = {\n" + "".join(rows) + "}\n\nreturn table.freeze(ZonePlantPieces)\n"))


def build(group):
    S.fresh()
    atlas = Sheet(group)
    material = P.worn(group, OUT)
    objects = [make(atlas, name, seed, **more).finish(material) for make, name, seed, more in KIT[group]]
    tight = {cell: atlas.coverage(cell, segments) for cell, segments in atlas.strips}
    if tight:
        print(f"[tight] {group}: leaf fills {min(tight.values()) * 100:.0f}-{max(tight.values()) * 100:.0f}% of its strip; "
              + ", ".join(f"{c} {v * 100:.0f}" for c, v in sorted(tight.items(), key=lambda i: i[1])[:4]))
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        obj.select_set(obj in objects)
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT, f"{group}.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
        global_scale=1.0, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", path_mode="STRIP",
    )
    replace(os.path.join(WORK, f"pieces_{group}.json"), json.dumps({obj.name: facts(obj, group) for obj in objects}))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(S.ROOT, "assets", "blender", f"Zone_Plants_{group}.blend"), compress=True)


if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else list(KIT)
    for one in asked:
        build(one)
    write_table()
