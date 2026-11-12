# Street kit

The world fill, built to the benchmark street's standard (`Benchmark.md`). The benchmark's own
pieces come straight from `build_benchmark.py`, one model each; the new ones use the same
helpers and PBR sets. MapService/Fill places them (`src/shared/Config/Fill.luau`).

## Rebuilding
1. `python assets/textures/build_street_tex.py` draws `assets/textures/street/ChainLink.png`
   (uploaded; its id is in `scripts/studio/import_street_kit.luau`).
2. `blender -b --factory-startup --python assets/blender/scripts/build_street_kit.py -- .`
   exports `assets/export/Street_Kit.fbx`, writes `src/shared/Config/StreetKitLayout.luau`
   (colliders and the pole's wire points) and renders shape previews to
   `assets/blender/previews/street/`.
3. In Studio, import the FBX at scale 0.01 with Upload to Roblox on, run
   `scripts/studio/import_street_kit.luau` in the command bar, and save the selected folder as
   `assets/roblox/StreetKit.rbxm`.

## What's in it
- **From the benchmark:** Sedan, SedanFlat (down on two tyres), SedanBurnt (rust, char, no glass,
  on its rims), Pole (crossarms, insulators, transformer), Lamp, Hydrant, Bin, Signal, GrassClump, Fern.
- **Barricades:** Barrier (jersey section, drain slots, lifting loops, pin plates), Sandbags (three
  staggered courses, seams, mouths folded under), Tires (treaded, one leaning with its rim).
- **Debris:** TrashBags, Pallets, Boxes, Cart, Couch, Mattress.
- **Fences:** FenceChain, FenceChainBent (rammed, torn off its bottom rail), FenceRazor (barbed arms
  and a razor coil), FenceWood (missing, broken and leaning pickets).
- **Camps:** Tent, Tarp (lean-to with a bedroll and crate), FireRing (stones, charred logs, ash,
  a pot on a tripod; Fill adds the smoke).

## Rules
- Judge every new piece beside the benchmark's in the game's light before it ships, and redo it
  if it falls short.
- Car bodies and canvas take their colour at placement (Config/Fill palettes).
