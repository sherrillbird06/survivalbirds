# Suburbs Zone (O1) Implementation Plan

> **For agentic workers:** this plan is run natively in one session (superpowers:executing-plans). The job's
> own stop point, the test piece, is where the owner reviews it.

**Goal:** the whole zone laid out in grey and walked, then its test piece finished: the water tower and one lane
of houses that ends at the garage cooperative's entrance.

**Architecture:** the layout is data (`Config/SuburbsZone`) read through pure functions (`Util/ZoneLayout`), so the
blockout, the terrain and the specs share one zone. Visible pieces are modelled in Blender with the O0 libraries
(`part_lib`, `brick_lib`), packed into shared atlases, and staged into a local place without an upload.

**Tech stack:** Luau, Rojo, Blender 5.2 in background mode, Studio through MCP.

**Spec:** `docs/superpowers/specs/2026-12-23-suburbs-zone-design.md`; boss: `2026-12-23-suburbs-boss-note.md`.

## Global constraints

- Setting: a post-Soviet city edge, 5 years after. Nothing American.
- Every visible thing is a Blender model; Studio parts are grey blockout or invisible colliders.
- Terrain grass off. Meadow 3-6.5 studs, tallest on old beds; saplings only along fence lines, 2-9 studs.
- Dirt lanes: two Trampled ruts with a grass strip. A bare strip 1-2 studs wide under every gas pipe.
- Gas pipe `#C9A227` aged `#B08E2A`, 0.25 thick, 7-9 studs up. Every other colour at or under 35% saturation.
- Tower 70-90 studs, with a low version, shot from 600 and 1,000 studs.
- Every room you can enter: 15-40 props in three sizes, 1-3 to search, clutter with a cause.
- No new animation. The owner imports every asset himself. Smooth 60 fps on a mid-range PC.

## Review focus

- A player on the platform can be shot from a garage roof: the spec test keeps every roof 150 studs off.
- A door or lane blocked by a prop: walk the lane and every open house with a character-sized box cast.
- A house floor that floats or sinks where the ground slopes: check each house's four corners against the terrain.
- Ferns and flowers from FoliageController on the two mud grounds (`docs/final-touch-up.md`).
- Roofs and gable ends seen from behind or below with no back faces.

## Tasks

- [x] **1. References.** `docs/references/zones/suburbs/` with `sources.md`, one line each.
- [x] **2. Layout as data.** `Config/SuburbsZone`, `Util/ZoneLayout` (`height`, `solid`, `lots`, `cells`, `trees`,
  `searches`, `toPath`, `pointAt`), `Tests/ZoneLayout.spec` (16 rules, all from the spec).
- [x] **3. Grey blockout.** `scripts/studio/build_zone_blockout.luau`; long views measured by ray.
- [x] **4. Walk and map.** `scripts/studio/walk_zone.luau` recorded at 16 studs a second; top-down map with sectors,
  crossings, tiers and loot circles in `docs/previews/O1/`.
- [x] **5. Mood frames.** Day, golden hour and night, before sculpting.
- [x] **6. Water tower.** `assets/blender/scripts/build_suburbs_tower.py`: brick shaft, timber tank house with
  boards gone, tank, ladder, door; `Tower_Low`. Check: height 70-90, outline at 600 and 1,000 studs.
- [x] **7. House kit.** `build_suburbs_house.py`: log walls, window surrounds, doors, porch, roof, gable, stove, floor;
  two house types that share pieces. Check: door 7.5 studs clear, eyes at 5, 25 and 100 studs.
- [x] **8. Yard kit.** `build_suburbs_yard.py`: plank fence and gate, gas pipe run, riser and regulator, pole, shed, bench,
  woodpile, well, beds.
- [x] **9. Garage kit.** `build_suburbs_garage.py`: brick and metal cells, four doors, roof, pit, entrance gate and sign.
- [x] **10. Room kit.** `build_suburbs_room.py`: big, middle and small props for the rooms and the garages.
- [x] **11. Assemble.** `Config/SuburbsKit`, `scripts/studio/build_suburbs_piece.luau`: ground, pieces, colliders, plants by
  cause, lights. Specs for the layout of the lane.
- [x] **12. Check and show.** Captures by day, golden hour and night at 5, 25 and 100 studs; props per room; moving things in
  view; frame time; roblox-reviewer; `check.sh`; all specs. STOP report.

## Rework after the owner's no to the first piece (2026-12-23)

- [x] **13. Fog out.** 7dcd4c2 reverted; the Suburbs load to 448 studs instead (`Build.luau`, `MapTrim.spec`).
- [x] **14. Resculpt.** Log houses, interiors and yard rebuilt as sculpted pieces (`sculpt_suburbs_house.py`).
- [x] **15. Merged features in the piece.** Lighting cycle, sculpted grounds, plant kit, zone kit halt, terrain grass off.
- [x] **16. The railway.** Track and freight spur leave at the zone's edges (`RAIL_EXITS`), spur bridge, a metro train at the
  halt, nothing standing in a train's way; new walk and map.
- [x] **17. Ways in.** Every open house and garage by the lane reached by a character-sized path check; house doors now open
  inward. A test holds them there.
- [x] **18. Show.** New captures and comparison sheets. STOP for the owner's yes.
- [ ] **19. After the yes and the import.** Walk it in a playtest, measure frame time on a mid-range PC, code review, commit.

After the owner's yes: the rest of the zone, the halt, spawns and restock in Config, events, telemetry, the boss.

## Added 2026-12-23: sky and whole-zone ground (owner: "Fix sky and ground first")

- [x] New sky pictures (assets/textures/build_haze_sky.py), shown; upload is the owner's
- [x] What lies where across the zone (Util/SuburbsPiece.ground), with specs
- [x] Whole-zone sculpt (assets/blender/scripts/sculpt_suburbs_ground.py), staged and exported
- [x] Owner's yes (2026-12-23)
- [ ] Import (owner), playtest, frame rate

## Added 2026-12-23: plants on the meadows (owner: the plant kit goes across the Suburbs)

As parts, the zone's weeds would be about 630,000, past the 420,000 an area may hold. None is drawn past 120 studs, so
each player's machine grows the squares round its camera from the same rules and seed.

- [x] Commit the approved piece first, after roblox-reviewer
- [x] `Util/ZoneMeadow` (squares, the same for everyone) with `Tests/ZoneMeadow.spec`; `ZonePlants.plan` takes `dice`,
  `grows` and `rest`
- [x] `SuburbsPiece.meadow()`: the zone's ground, trodden paths and the boxes whose plants the place holds
- [x] `ZonePlantsController` grows and lets go of squares within a time budget per frame
- [x] `build_suburbs_piece` "plants": old trees, and saplings and thickets beside them and by water, as parts
- [x] Captures at the field, pond, stream and crossing road; cost per frame measured

## Added 2026-12-23: the other lanes and the whole garage cooperative (owner: "Game looks good keep going.")

- [x] House kits F, G and H and a second set of log, trim and roof variants, so no two neighbours match; every open house
  furnished by `Util/SuburbsRooms`, each with its own story
- [x] Every garage row: workshops, brick rows, tin boxes, the burned row; what stands in the alleys (`Util/SuburbsCoop`)
- [x] Vehicles: Lada, Moskvich, UAZ and ZIL truck, set on the ground's slope (`SuburbsPiece.rest`)
- [x] The village shop and the burned house on Field Lane; the squat's yard and the chop shop (`Util/SuburbsCamps`)
- [x] Ground pads for the shop and the burned house; the 16 ground files sculpted and exported again
- [x] Clear-sky haze set to 0 at dawn, midday and golden hour: it painted a brown band along the open horizon
- [x] Specs, ways in, captures in docs/previews/O1 (`lanes_*`, `coop_*`)
- [ ] Import (owner), playtest, frame rate

Next: dachas, farm edge and tractor, chapel, gas point, dacha gate arch, halt hook, siding; then loot, camps' people,
patrols, events, sounds, night lights. The boss waits for the owner's own yes.
