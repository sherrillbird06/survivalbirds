# District dressing kit

Built entirely by `scripts/build_props.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_props.py -- .`

## What's in it
| Prop | Dresses | Parts (one MeshPart per material) |
|---|---|---|
| CarSedan, CarWagon, CarPolice | greybox car wrecks (cover) | Body (paint), Glass, Dark (tyres, bumpers); police: Doors, LightBar |
| Barrier | concrete barriers (cover) | Concrete |
| Sandbags | sandbag walls and rooftop nests (cover) | Bags |
| Container | shipping containers (cover, stacks) | Body (livery colour) |
| Crate | searchable supply crates | Body, Trim |
| TreeOak, TreePine, TreeDead | every greybox tree | Trunk, Leaves |
| StreetLamp | new: along city kerbs, some fallen across the road | Pole |
| Dumpster, Barrel | new: kerbside clutter | Body (+ Trim) |
| Rubble, Rebar | new: heaps around collapsed buildings | Concrete, Brick / Rods |
| Vines | new: ivy up building walls | Vines |
| Bush, Grass, Fungus | new: building feet, kerbs, the forest floor | Leaves / Grass / Caps, Pods (faint neon spores) |

Every prop is modelled around the origin (bottom centre, front along Blender -Y = Roblox -Z) at
the size of the greybox piece it replaces, so the greybox part can stay underneath as the
invisible collider, cover point and hit surface. Vines hang from their origin (top centre of
a wall face). Meshes are box-projected at 6 studs per UV tile so Roblox materials tile evenly;
materials and colours come from `src/shared/Config/Props.luau`, not from Blender.

## Budget
About 15.6k triangles for the whole kit (Sandbags 4.6k is the heaviest; most props are under
1k). No hand-made LODs: Roblox's automatic mesh LOD covers props this small. A full map has
about 39k prop MeshParts and 67k parts in all; StreamingEnabled sends only what's near.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Props_Kit.fbx`. Scale Unit Stud with **Scale Factor
   0.01**, Upload to Roblox on, Set Pivot to Scene Origin on (the default).
2. Paste `scripts/studio/import_props.luau` into the command bar and run it: it groups the
   `<Prop>_<Part>` MeshParts into one Model per prop under `ReplicatedStorage.Assets.Props`,
   applies `Config/Props` looks and collision fidelity, anchors everything, sets each pivot from
   the `Origin_Marker` cube, and deletes the marker.
3. Explorer > Props > Save / Export > Save to File > `assets/roblox/Props.rbxm`.

Colour and material changes need no re-import: `MapService/Dressing` reapplies `Config/Props`
to the templates when the server starts. Collision fidelity is baked at import.
