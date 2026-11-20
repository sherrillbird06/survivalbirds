# District kit

The city's missing building types (`assets/blender/scripts/build_district.py`), in
`ReplicatedStorage.Assets.District` (`assets/roblox/District.rbxm`, upload asset 94464236170463),
with their colliders, search spots and ways in in `src/shared/Config/DistrictLayout.luau` (the same
schema as CityBuildingsLayout). `MapService/Buildings` merges both kits.

| Building | Where | What | Triangles |
|---|---|---|---|
| TowerGlassA | Financial lots | 18-storey curtain-wall tower: spandrels, mullions, dark glass with bays gone onto a dark floor, a tall stone lobby (recessed glazing, columns, canopy, reception desk, lift core, rubble) you can walk into | ~9.1k |
| TowerGlassB | Financial lots | 14 storeys, its top sheared off at an angle, rebar at the break, more glass gone | ~9.2k |
| Warehouse | Industrial, Port, Rail lots | 60 x 100 steel portal-frame shed: clad walls with panels missing and battens, a clerestory band, rooflights (some broken), two roller-door openings at the front (one door half up) and doors at the back and side; inside: pallet racking with pallets and cartons, a forklift, a portacabin site office (desk, filing cabinet), crates to search | ~5.3k |
| MallAtrium | the Mall site in the Financial Ruins (-1500, -2900) | 140 x 92, two levels of shopfronts (glazed, smashed or shuttered, dark shops behind with shelving and counters) round a 96 x 32 atrium under a steel-gridded glass roof with a third of its panes gone, galleries with glass balustrades, two stalled escalators up, planters grown into small trees, benches, a dry fountain, glass and rubble on the floor; Sites adds shafts of light coming down through the roof | ~30k |

`Buildings.pick` gives a Financial lot a tower and an Industrial, Port or Rail lot the warehouse
when one fits; otherwise (and everywhere else) the city kit's walk-ups and offices as before.
Search spots: desks and filing cabinets (`Office`), shop counters and shelves (`Shop`), crates
(`Crate`).

## Not yet
- Upper floors of the towers are a dark core behind the glass (not enterable).
- The Rail Yard's and the Port's own pieces (signal boxes, the engine shed, rolling stock, cranes,
  the quay and piers) are in the Yards kit (`Yards_Kit.md`); there is still no station building.
