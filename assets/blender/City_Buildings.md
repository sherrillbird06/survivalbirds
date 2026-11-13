# City buildings

Whole buildings for the street-grid districts, made by the benchmark street's own builders
(`build_benchmark.py`: `tenement`, `office`), so every block in Downtown, the Hospital Complex and
the Contested Zone reaches the street the user called perfect, instead of a box with flat window
panels on it. (The panel kit, `City_Kit.md`, still dresses the hollow shells and ruins.)

## Rebuilding
1. `blender -b --factory-startup --python assets/blender/scripts/build_city_buildings.py -- .`
   exports `assets/export/City_Buildings.fbx` and writes `src/shared/Config/CityBuildingsLayout.luau`
   (each building's footprint and height, its colliders, search spots and ways in). It also
   renders `assets/blender/previews/city_buildings/`: each building from outside, its ground
   floor's plan (`_plan`), and two views inside (`_in`, `_back`).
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

## Ground floors (`city_interiors.py`)
Every building's ground floor is built inside and can be walked into. The furniture, partitions,
pictures, decay and litter are the town houses' own (`build_town.py`), so the city's rooms rot
the same way the suburbs' do.
- **Walk-ups:**
  - The stoop's door stands open on a landing inside, with steps down to a corridor that runs to
    a back door at street level.
  - Off the corridor are flats behind panelled partitions: living rooms, kitchens, bedrooms,
    bathrooms, box rooms.
  - The two with a shopfront have a shop instead at the front: aisles of shelving, a counter
    with its till drawer pulled out, coolers, a fallen shelf, a stockroom behind. The display
    windows are smashed out, so you can climb in through them too.
  - The stairs up are buried where the stairwell above came down.
  - WalkupB, D and F have a wall knocked through on one side, with rubble spilled both ways.
  - Glass and curtains show from both sides. Windows with their glass gone can be climbed through.
- **Office blocks:**
  - The lobby behind the glazed arcade has double doors front and back (one leaf hanging, one
    on the floor), and some panes gone. Each step down from the arcade is half a sidewalk.
  - Inside: a stone-clad lift core with one lift prised open on a dark shaft, a chained stair
    door, a directory board and letterboxes.
  - Also a reception desk, sofas, columns, dead planters, a vending machine, a survivors' camp
    round a fire drum, and a security office with desks and filing cabinets.
  - The suspended ceiling has tiles hanging or down on the floor.

## In the game
- `MapService/Buildings` picks, for each lot, the building that fits it and comes nearest the
  height the district rolled, and turns its front to the road.
- The building stands on its own colliders from the layout: the walls are open at their doors,
  missing windows and breaches; the storeys over the ground floor are one block; the
  partitions, stairs (as ramps) and furniture are solid.
- An invisible body still marks the whole box, for the roof dressing, ladders, ivy, skybridges
  and rooftop loot. A building leaning into its rubble is placed sealed, and its body collides.
- Up to three search spots a building. Walk-ups: kitchens, wardrobes and so on (the house
  tables); shops: the counter and shelves (`Shop`). Offices: the reception and security desks
  and filing cabinets (`Office`), the vending machine (`Shop`), the camp (`House`).
- The ladder goes up a side wall, clear of the doors. The ivy and tags keep off the ways in.
- The terrain under a building you can walk into is turned from grass to plain ground, so the
  ground cover never grows up through its floors.
- The draws from the district's random sequence are unchanged, so nothing placed after the
  districts moves.

## Not yet
- The upper floors: their windows still look into dark rooms.
- Warehouses for the Industrial estate, and the glass towers of the Financial Ruins.
