# Flora kit

Grass, weeds, bushes, reeds and saplings as real geometry: no alpha cards, so nothing reads as
a sticker from any side. Tapered, bending blades; cupped, drooping leaves with midribs; stalks
as tubes. Paired with the engine's own terrain grass (Terrain.Decoration, swaying in
Workspace.GlobalWind), which covers lawns, lots and the forest's clearings.

## Rebuilding
1. `python assets/textures/build_flora_tex.py`: Leaf_Color/Normal, Blade_Color, and the
   LifeController sprites (Leaf_Sprite, a 2 x 2 flipbook, and Dot). Upload; ids live in
   `scripts/studio/import_flora.luau` and `Config/Life`.
2. `blender -b --factory-startup --python assets/blender/scripts/build_flora.py -- .` exports
   `assets/export/Flora_Kit.fbx`, previews in `assets/blender/previews/flora/`.
3. In Studio, import the FBX at scale 0.01 with Upload to Roblox on, run
   `scripts/studio/import_flora.luau`, and save the selected folder as `assets/roblox/Flora.rbxm`.

## What's in it
Tuft, Tussock, TussockDry, Meadow; Foxtail, Thistle, Dock, Parsley (cow parsley), Nettle, Reeds;
BushA, BushB, BushLow; Sapling.

## Where it goes
- The forest's scatter (Config/Wild.SCATTER, `kit = "Flora"`), in place of the card grass and shrubs.
- The city's dressing: Dressing swaps the old kit's card grass, ferns and bushes for these.
- MapService/Fill: round wrecks, camps and dumps, and a garden round every house.

The crow was cut: script-built animals don't reach the bar.
