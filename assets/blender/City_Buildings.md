# City buildings

Whole buildings for the street-grid districts, made by the benchmark street's own builders
(`build_benchmark.py`: `tenement`, `office`), so every block in Downtown, the Hospital Complex and
the Contested Zone reaches the street the user called perfect, instead of a box with flat window
panels on it. (The panel kit, `City_Kit.md`, still dresses the hollow shells and ruins.)

## Rebuilding
1. `blender -b --factory-startup --python assets/blender/scripts/build_city_buildings.py -- .`
   exports `assets/export/City_Buildings.fbx`, writes `src/shared/Config/CityBuildingsLayout.luau`
   (each building's footprint and height) and renders `assets/blender/previews/city_buildings/`.
2. In Studio, import the FBX at scale 0.01 with Upload to Roblox on, run
   `scripts/studio/import_city_buildings.luau` (the benchmark's PBR sets), and save
   `ReplicatedStorage.Assets.CityBuildings` as `assets/roblox/CityBuildings.rbxm`.

## What's in it
- **Walk-ups** (WalkupA–F): brick, red or brown, three to seven floors. They have:
  - a stone plinth and a belt over the ground floor
  - tall sash windows in deep reveals, in mixed condition, with dark rooms behind
  - hood or lintel surrounds and a heavy cornice
  - a stoop at the door
  - two with a shopfront, some with a water tank on the roof
- **Office blocks** (OfficeA–C): concrete, five to eleven floors. They have:
  - board-formed piers the full height
  - ribbon steel windows set back between them
  - a dark glazed lobby behind the piers
- Every side is modelled, because the city's lots stand apart with gaps between them.

## In the game
- `MapService/Buildings` picks, for each lot, the building that fits it and comes nearest the
  height the district rolled, and turns its front to the road.
- One invisible body collider fills each building. The roof dressing, ladders and rooftop loot use
  it as they used the old box.
- The draws from the district's random sequence are unchanged, so nothing placed after the
  districts moves.

## Not yet
- Enterable ground floors: the shopfronts are dark and solid.
- Overgrown facades, crowd barriers, graffiti and skybridges (the foggy-street reference).
- Warehouses for the Industrial estate, and the glass towers of the Financial Ruins.
