"""Re-export a finished weapon from its .blend without baking again (marker renames, export tweaks).

    blender -b --factory-startup --python assets/blender/scripts/reexport_weapon.py -- . <Name>

Opens assets/blender/Weapons_<Name>.blend, prefixes any attachment marker that is not yet named
<Name>_<Attachment>_Att, saves, and writes assets/export/weapons/<Name>.fbx and .glb again.
"""

import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_lib as W  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
ROOT, NAME = os.path.abspath(ARGS[0]), ARGS[1]
BLEND = os.path.join(ROOT, "assets", "blender", f"Weapons_{NAME}.blend")
OUT = os.path.join(ROOT, "assets", "export", "weapons")

bpy.ops.wm.open_mainfile(filepath=BLEND)
markers, meshes = [], []
for o in list(bpy.data.objects):  # renaming re-sorts the collection
    if o.type != "MESH":
        continue
    if o.name.endswith("_Att"):
        if not o.name.startswith(NAME + "_"):
            o.name = f"{NAME}_{o.name}"
            o.data.name = o.name
        o.hide_render = True
        markers.append(o)
    elif o.name.startswith(NAME + "_") and o.users_collection:
        meshes.append(o)
print("REEXPORT", NAME, [m.name for m in meshes], [m.name for m in markers])
W.export(meshes + markers, os.path.join(OUT, f"{NAME}.fbx"), os.path.join(OUT, f"{NAME}.glb"))
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
