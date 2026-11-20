# Town kit

Superseded by the second pass in `Houses_Kit.md` (build_houses.py builds on this script).

The suburb houses and their fences, built to the benchmark street's standard (`Benchmark.md`) with
its wall, window and room helpers, outside and in. The target is the user's five references of
2026-11-12: an ivy-covered white house, a grimy abandoned interior, an overgrown mall atrium, a
foggy street and a sunlit forest. No brick, no low-poly boxes, fences that join.
MapService/TownSection places them on the suburb lots (`src/server/Services/MapService/TownSection.luau`).

## Rebuilding
1. `python assets/textures/build_interior_tex.py` draws `assets/textures/interior/` (Clutter,
   Decay, Pictures) and `python assets/textures/build_groundcover_tex.py` the grime atlas
   (`assets/textures/groundcover/Grime.png`). Upload them; their ids are in
   `scripts/studio/import_town.luau`.
2. `blender -b --factory-startup --python assets/blender/scripts/build_town.py -- .` exports
   `assets/export/Town_Kit.fbx` and writes `src/shared/Config/TownLayout.luau` (colliders, the
   stair ramp's pitch, each house's footprint and doors; formatted by StyLua when it's on the PATH).
3. In Studio, import the FBX at scale 0.01 with Upload to Roblox on, run
   `scripts/studio/import_town.luau` in the command bar, and save the selected folder as
   `assets/roblox/Town.rbxm`.

## What's in it
- **Houses:** TownRender (two storeys, render), TownBoard (two storeys, clapboard),
  TownRenderWide (wider, the worst kept: roof fallen in over a bedroom, a gutter hanging off) and
  TownBungalow (one storey, roof and living-room ceiling broken).
  - **Outside:** real openings with reveals, sash windows in mixed condition (clean, grimy,
    cracked, holed, missing, boarded), sills, lintels and casings, a door standing open in a
    pilastered surround, porch steps and canopy, plinth, gable roof with thickness, fascia,
    bargeboards, half-round gutters with weeds in them, downpipes, a gable chimney. An alpha grime
    layer (dirt at the foot, a wash under sills and eaves, damp, algae), moss on the roofs, ivy.
  - **Inside (every house):** a hall with a staircase (treads, risers, stringers, balusters,
    newels) up to a landing with a balustrade; four rooms a floor behind partitions with lined
    doorways, a hanging door or two, skirting, window boards, radiators, ceiling lights; a
    fireplace on the chimney breast. Living room, kitchen run with cooker and sink, dining room,
    utility, bedrooms, a box room and a bathroom, furnished and left: sofas, beds, wardrobes,
    dressers with drawers out, bookcases, boxes, pictures hanging crooked or fallen. Papers,
    leaves, water stains and fallen plaster on the floors; leaks, peeling paint, mould and cracks
    on the walls; an attic with rafters seen through the broken ceilings.
- **Fences:** FencePicket and FencePicketB (pointed pickets, some gone, snapped or leaning),
  FenceBoard and FenceBoardB (close boards, split and slipped), each a 24-stud piece with posts
  every 12; FencePost and FenceBoardPost close a run; FenceGate hangs open on its post. A piece
  runs along its model's +X from the pivot and faces +Z; TownSection stretches pieces to fit a run.

## In the game
- One house per suburb lot, its paint, roof, door and inside walls from TownSection's palettes.
- Every house stands open and is walkable on the full colliders (the stair is one pitched ramp).
  Boarding most of them shut to save parts was tried and dropped: the planks looked a mess.
- Each lot: pickets across the front with a gate at the path and down the front yard's sides,
  close boards down the back garden and across the back, every boundary once.

## Rules
- Judge in the game's light against the references before showing anything.
- Minor looks are folded together at build time (`MERGE` in the script) to keep a house to
  35–39 meshes, and there are no colliders over inside doorways: there are about 2,000 suburb lots.
