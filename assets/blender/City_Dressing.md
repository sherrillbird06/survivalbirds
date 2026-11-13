# City dressing

The foggy-street reference on the modelled city: growth over the facades, graffiti, crowd
barriers and skybridges. Pieces are built with the benchmark's helpers; `MapService/CityDressing`
places them (tuning in `src/shared/Config/CityDressing.luau`).

## Rebuilding
1. `python assets/textures/build_graffiti_tex.py` draws `assets/textures/graffiti/Tag1..4.png`
   (original tags, worn by weather). Upload them; their ids are in `Config/CityDressing.TAGS`.
2. `blender -b --factory-startup --python assets/blender/scripts/build_city_dressing.py -- .`
   exports `assets/export/City_Dressing.fbx`.
3. In Studio, import the FBX at scale 0.01 with Upload to Roblox on, run
   `scripts/studio/import_city_dressing.luau`, and save `ReplicatedStorage.Assets.CityDressing`
   as `assets/roblox/CityDressing.rbxm`.

## What's in it
- **IvyRiseA/B/C:** ivy climbing a wall from its foot, 8 to 16 studs wide, 12 to 34 tall. Its
  vines wander, branch and carry clumps of leaves standing off the wall.
- **IvyHangA/B:** growth spilling down from a cornice, with a mat along the ledge.
- **CrowdBarrier:** a galvanised steel crowd-control barrier with posts, bars and flat feet. A
  few bars are knocked out.
- **Skybridge:** an enclosed footbridge with a concrete deck and roof, steel-framed glazing in
  mixed condition, and beams under the deck. It is 60 studs long, stretched to the gap it spans,
  and runs along its model's -X.
- **Graffiti** (decals, not meshes): TURN BACK, ASHFALL, NO SAFE ZONE, WE WERE HERE.

## In the game
- Each modelled city building can get:
  - up to four climbing ivy patches and two hanging ones
  - up to two tags on its ground floor
- About half the crossings in Downtown, the Hospital Complex and the Contested Zone get a line
  of barriers across one arm. A quarter of those barriers are knocked flat. Standing ones block
  movement and shots.
- Tall modelled buildings facing each other across a gap of 30 to 95 studs sometimes get a
  skybridge.
- Every choice draws from a seed of its own spot, so nothing else on the map moves.
