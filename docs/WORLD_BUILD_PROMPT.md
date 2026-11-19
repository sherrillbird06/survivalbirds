# AFTERGROWTH — World Build Brief: the Overworld, Buildings, Vault 7 and the Undercroft

You are building the physical world of AFTERGROWTH, a Roblox survival-extraction game made as a homage to Metro Exodus. Use **original assets in Metro's spirit and never Metro's own** (no ripped models, textures, logos or layouts).

This brief covers four things:
- the overworld;
- the buildings in it;
- Vault 7;
- the Undercroft.

Gameplay code already exists and reads the world through tags and attributes (section 8). Your job is to make the world look right **and** keep that contract, so every system keeps working.

---

## 1. Ground rules

- **Quality bar:** the benchmark city street already in the project is the minimum standard for everything. If a piece sits visibly below it next to the benchmark, in the game's own lighting, cut it rather than ship it.
- **Reference look:** these are the targets, inside and out:
  - ruined houses under heavy ivy with dead trees and rubble;
  - dark grimy interiors with papers, boxes, picture frames and stairs;
  - dense sunlit forest with ferns and wildflowers;
  - an overgrown mall atrium with a glass roof and light shafts;
  - foggy, desaturated streets with crowd barriers, graffiti and skybridges.
- **Banned:**
  - brick houses (brick is for city buildings only);
  - low-poly houses;
  - procedural painted clapboard;
  - flat alpha "sticker" plants (crossed-card ground cover is the one exception);
  - fences that don't connect;
  - broken logs dumped by roads;
  - green-tinted paint textures that read as camo;
  - Fabric material on furniture (it renders near-black).
- **Materials:** use built-in Roblox materials, tinted per building: Plaster, WoodPlanks, Wood, Concrete, Metal and Leather for upholstery. Generated MaterialVariants can be used for grime. Decals for decay must be soft and continuous: anything with a hard outline reads as a sticker.
- **Characters stay blocky** (R15, standard Roblox). Doors, stairs, ladders and gaps must fit an R15 avatar: about 5.1 studs tall and 2 studs wide at the shoulders. See `docs/RIG_PROPORTIONS.md`.
- **No HUD in this game:** players read the world, not markers. Landmarks, light and silhouettes do the job a map would.
- **Show only finished work:** nothing half-built goes in front of the owner.

## 1A. What's wrong right now: the owner's complaints, and the fix for each

These are the owner's actual complaints so far. Every one is a hard requirement: if any of them is still true when you deliver, the work is rejected.

**"The only thing you were able to produce with high quality is the city."**
- Today the generated city street (the benchmark) is the one part that reached the bar. Everything else (houses, suburbs, forest, roads, the Undercroft, Vault 7) is below it.
- **Fix:** use the city's approach and pieces everywhere:
  - modelled detail;
  - proven material sets;
  - engine grass and wind;
  - geometry plants.
- Put every new area side by side with the benchmark before calling it done.

**"Low-poly crap" houses.**
- The current houses are boxes with flat walls.
- **Fix:** model every house in Blender at benchmark detail:
  - window frames with sills and lintels, door frames, trims and cornices;
  - gutters and downpipes, porches with posts, steps and railings, chimneys, roof edges with real thickness;
  - broken windows, missing roof sections, sagging porches, boarded doors.
- Silhouettes must vary: one-storey, two-storey, L-shapes, porches, extensions.

**"Not every house needs to be brick, and the brick textures look terrible."**
- **Fix:** no brick on houses at all. Houses are plaster, render, timber siding and wood, modelled rather than painted on.
- Brick is only for city blocks, and only with the benchmark's own brick sets.

**"The textures of the buildings look poor."**
- **Fix:**
  - No procedural painted clapboard.
  - No green-tinted paint (it reads as camo).
  - Use built-in Roblox materials tinted per building (Plaster, WoodPlanks, Wood, Concrete, Metal), plus MaterialVariants for weathering.
  - Weathering is soft and continuous: water stains running from sills, soot over windows, damp at the base. No hard-edged decals, no thin dark streaks that read as ticks.

**"The grass on the buildings looks like stickers."**
- Flat alpha planes stuck to walls are what they meant.
- **Fix:** no flat plant cards on buildings or anywhere visible from the side. Ivy and creepers are geometry:
  - leaf clusters following the wall, spilling over roofs and windows, as in reference 1;
  - grass at the base of walls is engine terrain grass or modelled tufts.
- The only allowed cards are crossed-card ground-cover clumps seen from above.

**"The fences on the houses look terrible and don't even connect."**
- **Fix:**
  - Fences are continuous runs that join at every corner, with a post at every joint, and they follow the ground.
  - Gates sit in openings.
  - No floating segments, no gaps, no overlaps.
  - Pick a few fence types (picket, chain-link, wooden board, low wall), damaged in places (leaning panels, a missing board), never disconnected.

**"The road with the broken tree logs looks horrible."**
- **Fix:** remove the log pieces by roads entirely. Road dressing is what reference 5 shows:
  - crowd barriers, wrecked and abandoned cars, traffic signs, street lights, bins;
  - paper and debris, cracked tarmac with weeds coming through, puddles.

**"Make the forest look alive, because it still looks empty."**
- The target is reference 3 (the NAAP forest).
- **Fix, layered from top to bottom:**
  - tall trees of several species and sizes, with a closed canopy in places and clearings in others;
  - an understory of young trees and saplings;
  - bushes and shrubs;
  - ferns, weeds and wildflowers (white flowers as in the reference);
  - fallen leaves and needles, moss on rocks, rocks and boulders;
  - light shafts through the canopy;
  - everything moving in the wind (GlobalWind).
- There should be no patch of bare ground with nothing on it.
- Keep long sightlines in places, along rides, firebreaks and the ridge, because the forest is a sniping ground: the owner referenced forest-sniping footage.

**"The suburb still looks empty."**
- **Fix:** every lot is a real home gone feral:
  - overgrown gardens and hedges, garden furniture, swings and slides, mailboxes, bins;
  - washing lines, sheds, cars in driveways, kids' bikes, a pool full of leaves.
- Interiors must be full (reference 2).
- Streets have the dressing listed above.

**"Make this game feel alive!!"**
- **Fix:**
  - wind in plants and hanging cloth;
  - birds and flies (modelled, never script-built);
  - smoke from fires at camps and safehouses;
  - flickering lights;
  - dust in light shafts;
  - water in the river and puddles;
  - ambient sound sources placed in the world (wind through broken windows, dripping water, creaking metal).

**"The crow looked like Lego."**
- **Fix:** no creatures or props built from script geometry. Anything alive or organic is a real modelled mesh, or it's left out.

**"Don't show me something poor; keep building until it looks like this."**
- **Fix:** never present work in progress, test renders, Blender previews or edit-mode captures.
- Judge privately against the references and the benchmark. Show only in-game shots under the game's real lighting, and only once it's at the bar.
- If something can't reach the bar, cut it and say so.

**Still short of the references (last audit):**
- the forest isn't as lush as NAAP;
- the houses are cleaner than reference 1 (they need more ivy, rot, collapse and dirt);
- there is **no mall atrium yet** (reference 4);
- the Undercroft and Vault 7 are script-built boxes and need to be built properly.

**Not yet done at all:**
- **The release bake of the full map.**
- Vault 7's spot in the Contested Zone has never been checked against the surrounding buildings.
- The Undercroft and Vault 7 have never been seen in the baked map.

**References to keep open while working:**
- the five environment references above;
- the owner's videos (Deadfall's map and views, the forest-sniping footage, the container yard with breakable glass);
- the benchmark street.
- Glass breaks in this game (`GlassPane`), so shopfronts, offices and the atrium should use it where it makes sense.

## 1B. The work, in order

Do it in this order. Each step ends with in-game shots next to the benchmark that you've judged yourself, and only then is it shown to the owner.

1. **Building kit, houses:**
   - 6+ house types, each in intact, damaged and collapsed states;
   - modelled detail as in 1A;
   - full interiors with furniture and clutter;
   - containers placed and tagged;
   - ivy and weathering to reference 1.
   - Replace every greybox house in Suburbs and the Ridge edge.
2. **Fences, yards and street dressing for the Suburbs:**
   - connected fences, gardens, cars, props;
   - logs removed from roads;
   - the suburb reads as full.
3. **The forest pass on the Ridge, to NAAP density:**
   - all layers from 1A, wind, light shafts;
   - sniping rides kept open;
   - the radio tower and the cult shrine built.
4. **City building kits:** Downtown, Financial, Rail, Industrial and Port types (section 4). Lower floors enterable, stairwells, rooftops, glass. **The mall atrium** goes in the Financial district.
5. **Landmarks:** the dam and spillway, the purifier plant, the fallen skyscraper, the stadium, the hospital, the Militia Post, Rust's Yard, the Raider Den, the Fuel Depot.
6. **The Contested Zone:**
   - the wall and gates;
   - military buildings;
   - both landing pads with cover;
   - **Vault 7's exterior** fitted into the surrounding buildings, with clear approach routes.
7. **Vault 7's interior** (section 5).
8. **The Undercroft** (section 6) and **Haven's surface compound** with the hatch.
9. **Metro stations and tunnels** (section 7).
10. **Release bake:**
    - the full map baked;
    - every site, safe zone, landing, the vault and the Undercroft checked in place;
    - travel between districts tested;
    - streaming and frame rate checked.

## 2. Scale and layout (fixed; don't change the numbers)

**The map** is 4 × 4 km: 14,336 studs square, centred on 0,0, with x and z running from −7168 to 7168 and y = 0 at ground level. It is a 7 × 7 grid of 2,048-stud cells holding 11 districts. Sprinting across takes about 11 minutes.

```
          x: -7168 ........................................ 7168
 z -7168   Ridge  Ridge  Reserv Reserv Reserv  Rail   Rail
           Ridge  Ridge  Financ Financ Financ  Rail   Rail
           Ridge  Ridge  Financ Financ Financ  Rail   Rail
           Suburb Suburb Downtn Downtn Downtn  Indust Indust
           Suburb Suburb Downtn Downtn Downtn  Indust Indust
           Suburb Suburb Hospit Hospit Contst  Contst Port
 z  7168   Suburb Suburb Hospit Hospit Contst  Contst Port
```

**The river** runs south from the dam in the north, through the city core, then east to the sea along the east coast. Its depth is 16 studs.

**The metro** has its floor at y = −64, with tunnels 26 wide and 20 high. Its stations are:

| Station | Position (x, z) |
|---|---|
| Haven | −3840, 1024 |
| Central | −1536, 1024 |
| Eastside | 4608, 1024 |
| Uptown | −1536, −3072 |
| Medical | −1536, 5120 |

The lines run Haven–Central, Central–Eastside, Central–Uptown and Central–Medical.

**Radiation** follows district tier: tier 1 is mild, tier 2 hotter, tier 3 worst. Inside Vault 7 it is level 4. The surface always needs a mask, so the danger of a place is also how fast it eats filters. Make tier visible in the world: greener and lived-in at tier 1, more ash, decay and haze by tier 3.

## 3. The overworld, district by district

For each district, build its identity, its landmarks and its loot places. The tier sets the danger and the loot.

| District | Tier | Character | Must have |
|---|---|---|---|
| **Forest Outskirts & Ridge** | 2 | Dense forest climbing to a ridge, logging tracks and hunting stands | The **Radio Tower** site (−5600, −4200; radius 380) on the ridge, a climbable mast you can see from across the map. The **Cult Shrine**, the Lantern Mother's pyre (−4300, −5300; r 140): a clearing of bone totems, lanterns and a burnt chapel. Old army stores near the tower (its crates roll military loot). |
| **Reservoir & Dam** | 2 | A concrete dam holding back a grey reservoir, a spillway, pump houses | The dam and spillway as one huge walkable landmark. The **Purifier** water-treatment plant on the east bank of the river (420, −300; r 110), where a defend event runs. |
| **Financial Ruins** | 3 | Glass and steel towers, half collapsed, skybridges, an overgrown mall atrium | Towers the Skyharrow perches on (around 1200, −2400). The **Militia Post**, Colonel Hask's outpost (1600, −3300; r 170): sandbagged, fenced, floodlit. Offices and shops full of valuables. **This is the place for the mall atrium reference.** |
| **Rail Yard** | 2 | Freight yards, rusting rolling stock, signal gantries, sheds | **Rust's Yard** (5200, −4200; r 150): a named enemy's fortified hideout among boxcars. Boxcars and sheds as searchable crates. |
| **Suburbs** | 1 | Where players start: overgrown houses, gardens, a corner shop or two | The gentlest district. Houses with full interiors (bedrooms with wardrobes, bathrooms with medicine cabinets, kitchens). This is where ref 1 (the ivy house) and ref 2 (the grimy interior) matter most. |
| **Flooded Downtown** | 2 | Streets under knee-deep water, shopfronts, the fallen tower | The **Collapsed** skyscraper lying across the river (0, 800; r 260), a crossing you can walk. Flooded streets with crowd barriers, graffiti and fog (ref 5). |
| **Industrial & Fuel Depot** | 2 | Factories, tank farms, chimneys, chain-link | The **Fuel Depot** control point (4300, −200; r 190), a Scavenger camp that players can capture. The **Stadium** (6100, −500; r 320), a Skyharrow roost: open bowl, collapsed stands. |
| **Hospital Complex** | 1 | A big hospital and its annex, ambulances, triage tents | The **Hospital** and its annex (−1000, 5000; r 230): multi-floor, wards, a pharmacy, an operating theatre. Its containers roll medical supplies. It's a quest site. |
| **Contested Zone** | 3 | A walled military quarantine zone. **PvP is always on here** | A continuous wall with a few gates. Two **helicopter landings**: West (1700, 5000) and East (4400, 4300), each about 60 r, open pads with cover around them, because people get ambushed while waiting for the rope. **Vault 7's entrance** (section 5) at 3300, 6250, south of the landings. Military kit everywhere. |
| **Container Port** | 2 | Cranes, stacked containers, warehouses, the sea | The **Raider Den**, Nightjar's den (5700, 5300; r 150), a night-only raider stronghold. Containers as crates and as maze-like cover. |

**Safehouses (safe zones, clean air, no damage):**
- **Haven** (−3500, 260; r 120): the main safehouse and player spawn on the surface. It has the hatch down to the Undercroft (section 6). Build a fortified compound: walls, a gate, lights, a few locals.
- **Clinic** (−1700, 1700; r 80): Dr. Brandt's small safehouse.
- Both need a stash locker, an ammo crate, a workbench and a wardrobe (section 8 tags).

**Roads and travel:**
- Connected roads between districts, bridges over the river, and the metro as the safe-ish fast route.
- Players walk everywhere. Leave **quiet stretches** between hot spots: not every street should be busy, and spawns already sit out sometimes.

**Light and air, per district:** fog in the city, sun and haze in the forest, shafts of light indoors. The day/night cycle matters: Raiders only come out at night, and creatures see further in the dark.

## 4. Buildings — what every building needs

The city generator currently places greybox shells by district style. You are replacing these with real buildings. Every enterable building must:

1. **Be enterable for real:**
   - doorways at least 4 studs wide and 7.5 tall;
   - stairs a player can walk up (not ladders inside houses);
   - at least one upper floor on houses and shops.
   - Hollow facades are not allowed.
2. **Have interiors that read as lived in, then abandoned:** furniture, papers, boxes, frames, stains (ref 2). Interiors are dark: windows and holes are the light sources.
3. **Place its searchable containers** where they'd really be, each tagged and given a loot table (section 8):
   - **House:** drawers and cupboards (`House`), wardrobes (`HouseWardrobe`), bathroom cabinets (`HouseMedicine`);
   - **Shop:** counters and stockrooms (`Shop`);
   - **Office:** desks and filing cabinets (`Office`);
   - **Crate:** crates, boxcars and containers outdoors (`Crate`).
   - About **3–6 containers in a house, 4–8 in a shop or office**, spaced so a search is a choice: each search takes time and puts you at risk.
4. **Offer cover and sightlines:** windows to shoot from, interior walls that stop rounds, at least two ways in and out of anything bigger than a shed. Low walls and rubble outside are tagged `CoverObject` (section 8) so the AI can use them.
5. **Offer vertical routes:** fire escapes, ladders and rooftops on city blocks (rooftop routes are part of play), plus breakable windows where it makes sense (`GlassPane`).
6. **Have variants:** a set of building types per district style (at least 4–6 per style), each in several states: intact, damaged, collapsed. Tint and dress them per instance so streets don't repeat.

**Building types needed:**
- **Houses**, Suburbs and Ridge edges: detached, terraced, a farmhouse, a hunting lodge.
- **Shops:** corner shop, pharmacy, hardware, diner.
- **Offices and towers:** Financial and Downtown, with lobbies, office floors and stairwells; some towers fully enterable floor by floor, most with only lower floors enterable.
- **Industrial:** factory hall, warehouse, workshop, tank farm, sheds.
- **Rail:** sheds, a signal box, a station building.
- **Port:** warehouses, a crane base, an office.
- **Hospital:** the main block and the annex, with wards, pharmacy, theatre, morgue.
- **Military**, Contested and Militia Post: barracks, a command post, watchtowers, checkpoints.
- **Landmarks**: one of each: the dam, the radio tower, the stadium, the fallen skyscraper, the mall atrium, the purifier plant.

## 5. Vault 7

**What it is:**
- A pre-war military bunker in the Contested Zone, the best loot on the map.
- A rare **keycard** opens its blast door for **25 seconds**, and the **whole server** is told the moment it opens.
- Anyone who reaches the door in time can go in. Inside is **level-4 radiation** (filters burn 4× as fast).
- There are **8 lockers**, refilled when a card opens the door, at most once every 15 minutes.
- A hatch inside always lets you out.

It should be the place that creates server-wide stories: a race across the zone, a fight at the door, a scramble inside with filters running down.

**Outside, at 3300, 6250, ground level:**
- A squat concrete bunker half sunk into the ground, under the zone's own decay: ash, rusted fencing, a dead watchtower.
- A **two-leaf blast door** in hazard-striped jambs.
- A **card reader** beside it with a lamp: red when sealed, green when open.
- A stencilled "VAULT 7", a vent stack, and warning signage (original designs).
- **The approach is the gameplay.** Around the door, give 2–3 approach routes and cover at different ranges, so a card-holder can be ambushed and can fight back. It shouldn't be a one-way kill funnel. Leave sightlines from a few overwatch spots, but keep the door itself defensible for 25 seconds.
- It must read as **the** destination from inside the Contested Zone: floodlights, a tall vent stack, something visible over the wall.

**Inside, built far below at 3300, −420, 6250:**
1. **A stair landing** down from the door: long enough that the descent feels like going underground, short enough to make in the 25 seconds with a few to spare.
2. **A corridor** under red emergency lamps.
3. **The vault room** with 8 containers. The current layout, relative to the room's centre, is:
   - 3 **Weapons Lockers** on the west wall (−15.2, 0, −6 / 0 / 6);
   - 3 **Supply Lockers** on the east wall (15.2, 0, −6 / 0 / 6);
   - an **Ammunition Crate** (−6, 0, 13.2);
   - a **Medical Cabinet** (6, 0, 13.2).
   - Keep 8 containers. Tall lockers are about 3.4 × 6.4 × 1.8 and crates about 4 × 2.2 × 2.4.
4. **Living quarters dressing:** a desk, bunks and stacked crates, so it reads as a place people lived in and died in.
5. **The exit hatch** inside, always usable, leading back to the surface away from the main door, so the door crowd can't simply camp the only exit.

**Requirements:**
- The interior is one zone (`Zone`, `ZoneId = "Bunker"`) covering everything below the door, so radiation and the "inside" state work.
- The lockers are tagged `LootCrate` with `LootTable = "Bunker"`.
- No other loot inside: the 8 lockers are the reward.
- It must hold several players at once: wide enough to fight in, with some cover between the lockers.

## 6. The Undercroft

**What it is:**
- An old metro station hall far under the Haven safehouse, turned into a market.
- It's the **spawn**, the **only place with clean air**, and a **safe zone** where nobody can be hurt.
- Players come here to sell, buy, craft, take jobs, store gear, change clothes and trade with each other. This is home between expeditions and should feel like it: warm light, people, noise, smoke.

**Dimensions:**

| Element | Value |
|---|---|
| Hall | 180 long (X) × 56 wide (Z) × 26 high |
| Platform floor centre | −3500, −400, 260 (directly under Haven) |
| Sunken track bed | 16 wide, 4 deep, down the middle |
| Way down | a hatch at Haven, (30, 0, −40) from the hall centre on the surface |
| Way out | the stairwell at the hall's east end |
| Player spawn | (70, 0, −18) from the hall centre |

Positions in the table below are relative to the hall centre:

| Who / what | Position | Faces | Notes |
|---|---|---|---|
| Petra, supplies (Supplier) | (−54, 0, 21) | −Z | stall with filters, medkits, ammo on shelves |
| Brannock, guns (Gunsmith) | (−18, 0, 21) | −Z | gun rack, workbench clutter |
| Quill, buys anything (Fence) | (18, 0, 21) | −Z | piled junk, scales, a ledger |
| Wick, the tinker (job giver) | (50, 0, 18) | −Z | wires, radios, generators |
| Sister Oyelaran, medic (giver) | (−40, 0, −18) | +Z | cots, bottles, a still |
| Garrick Hale, warden (giver) | (−78, 0, −12) | +X | a desk by the west end, maps |
| Stash lockers (4) | south platform, about (−6 … 2, 0, −25) | | |
| Wardrobe | (10, 0, −25) | | |
| Workbench | (18, 0, −25) | | press and vice on a scarred table |

**To build:**
- **The hall:** concrete vaults on columns, tiled platform edges, old station signage (original, not Moscow-metro copies), and a **dead train car** in the track bed that people have moved into.
- **Market stalls** of planks and tin with counters. Each trader stands behind a counter: the counter part is the `TraderStation` (section 8).
- **Lived-in dressing:** barrel fires with crates around them, bedrolls, hanging bulbs on cables, laundry lines, a kitchen, kids' drawings. Light is warm and pooled, against the cold blue of the surface.
- **Room for crowds:** clear aisles at least 8 studs wide, so 10–20 players can mill around, queue at stalls and trade face to face.
- **Sound spaces:** the hall should feel big and echoing, with quieter alcoves.

## 7. The metro network

The five stations need halls that work as underground stops, smaller and darker than the Undercroft. Some are creature lairs. The tunnels need:
- service alcoves;
- collapsed sections that force detours;
- dark stretches where light matters (some creatures fear flashlights);
- abandoned trains as cover.

Delvers (burrowing creatures) live under the tunnels between stations and in the fallen tower's rubble.

## 8. The data contract (keep this, or gameplay breaks)

Gameplay finds the world through **CollectionService tags** and **attributes**. Anything you build that plays one of these roles must carry them. Invisible helper parts are fine.

| Tag | On | Attributes | Used by |
|---|---|---|---|
| `LootCrate` | every searchable container | `LootTable` = `House`, `HouseWardrobe`, `HouseMedicine`, `Office`, `Shop`, `Crate` or `Bunker`; optional `ObjectText` (the prompt's name) | loot. The district picks the local pool and tier automatically |
| `Zone` | invisible box parts | `ZoneId`, for example `Undercroft`, `Safehouse`, `Clinic`, `Bunker`, `Contested`, `RadioTower`, `Purifier`, `ScavCamp`, `RustYard`, `HospitalAnnex` | safe zones, radiation, PvP rules, quest "reach" goals |
| `StashStation` | stash lockers | | storage |
| `AmmoStation` | safehouse ammo crates | | a small resupply |
| `Workbench` | workbenches | | crafting (ammo, servicing) |
| `WardrobeStation` | wardrobes | | character look |
| `TraderStation` | the part a trader stands on | `TraderId` = `Supplier`, `Gunsmith` or `Fence` | trading (the NPC is spawned on it) |
| `QuestGiver` | the spot a job giver stands on | `GiverId` = `Tinker`, `Medic`, `Warden`, `Quartermaster`, … | jobs |
| `ExtractionPoint` | the helicopter pad | landing id | extraction |
| `NpcSpawn` | invisible markers | `Faction`, `Roles` (e.g. "Rusher,Sniper"), `Patrol` (radius), `Respawn` (s), `Time` ("Day"/"Night") | human enemies |
| `CreatureSpawn` | invisible markers | `Creature`, `Respawn`, `Time` | creatures |
| `NamedSpawn`, `ActivityStart`, `QuestInteract` (`InteractId`), `QuestPickup` | quest sites | as in the existing sites | quests and events |
| `CoverObject` | waist-to-head-high solid cover | | NPC cover finding |
| `GlassPane` | breakable windows | | glass that shatters |

Other rules:
- **Collision:** collidable geometry stops bullets and blocks sight for the AI. Decorative clutter that shouldn't block (grass, small debris) needs `CanCollide` and `CanQuery` off.
- **Zones must cover the whole space they name**, floor to ceiling. Safe-zone edges should be obvious in the world (a gate, a door), because inside one you can't be hurt and outside you can.

## 9. Performance

- **StreamingEnabled is on:** minimum radius 128 and target 640. Build in streamable chunks: group each building as one Model.
- **The greybox held 800–1,400 parts in memory on a client** out of 30k. Stay in that range.
  - Prefer MeshParts and instancing over thousands of small parts.
  - Reuse meshes across instances.
  - Merge static clutter.
- **Interiors** should be their own models so they stream with the building.
- **Avoid** transparency stacks and per-part lights in dense streets. A district should hold 60 fps on a mid-range PC and be playable on mobile.

## 10. How the current code builds the world (so you can replace it cleanly)

- `MapService` builds the whole map from `Config/Map` at server start: terrain, the river, districts, buildings, sites, spawns and zones. The city generator uses per-style settings: block size, road width, lot size, height range, and the chances of a hollow, collapsed or laddered building.
- `HubService` builds the Undercroft from `Config/Hub`.
- `BunkerService` builds Vault 7 from `Config/Bunker`.
- `assets/roblox/` holds imported asset files the game loads.

When a real asset replaces a generated piece, keep the **positions, tags and attributes** above. Gameplay code shouldn't need to change. Note any position that has to move so the config can be updated.

## 11. Deliverables and acceptance

**Deliver:**
1. Building kits per district style, with variants and states, interiors included, containers placed and tagged.
2. All landmarks and sites listed in section 3.
3. Vault 7, outside and inside.
4. The Undercroft.
5. Metro station halls and tunnel dressing.

**Acceptance (checked in Studio, in the game's lighting):**
- **Looks:** side by side with the benchmark street, nothing is visibly worse.
- **Movement:** an R15 character can walk into every enterable building, climb its stairs, and reach every container without jumping puzzles.
- **Tags:**
  - every container has `LootCrate` and a valid `LootTable`;
  - every station has its tag;
  - every zone covers its full space.
- **Vault 7:**
  - a player can get from the reader through the door to the vault floor in under 20 seconds;
  - the exit hatch works;
  - the room holds 4+ players with cover;
  - the 8 lockers are reachable.
- **The Undercroft:** 20 players fit with clear aisles, and every trader, giver, stash, wardrobe and workbench can be reached and is tagged.
- **Streaming:** walking any district keeps the client's part count in the budget and holds frame rate.
- **Release bake:** the full map is baked so the Undercroft, Vault 7, the landings and the safehouses sit where the config says, and nothing is buried in or floating above the terrain.
