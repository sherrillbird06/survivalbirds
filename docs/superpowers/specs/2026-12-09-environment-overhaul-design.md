# Environment overhaul: a road network and a world with a past (design)

Date: 2026-12-09. Owner: sherrillbird06. Status: written, awaiting the owner's approval.

The owner's two briefs, verbatim: `docs/references/2026-12-09-environment/1-road-system-brief.md`
(roads) and `2-too-barren-brief.md` (density, storytelling, atmosphere). Earlier references still
stand: `docs/references/2026-12-04-fullness/` and `2026-12-04-target-look/` (overgrown streets,
amber haze, ivy).

## 1. Intent

The surface world reads as a scattering of buildings on a flat green or grey slab, crossed by
flat, straight, single-texture road strips. The owner wants a place that plainly had a working
civilisation and lost it: a real road network gone to ruin, and ground that everywhere tells you
who was here and what happened to them. Their test is the screenshot: anyone looking at one
should see a post-apocalyptic world at once, and the player should keep meeting evidence of the
people who were here before them.

It follows the owner's "ngl that still looks bad" about the weathered plaza paving (shelved, see
§11) and their 2026-12-04 note that the overworld has "not enough forestation".

## 2. What is there now (audit, 2026-12-09)

Every surface area was cut into 256-stud squares and sampled from above with 64 rays a square
(anything but terrain, roads, sidewalks and crossings counts as cover). Full grids are in the
appendix.

| Area | Squares | Nothing at all | Under 5% cover | What the captures show |
|---|---|---|---|---|
| North | 1,344 | 634 (47%) | 347 (26%) | Reservoir district: an empty meadow with spruces. Rail Yard: three thin bands of track, ~1,700 studs of bare concrete between them. Ridge forest: under 5% canopy from above. Financial: moderate. |
| Suburbs | 512 | 63 (12%) | 140 (27%) | Full but repetitive: the same rows of houses every 768 studs; empty strips between back fences; little sign of the people who lived there. |
| South-east | 1,280 | 105 (8%) | 87 (7%) | Downtown, Hospital, Contested: dense. Industrial: huge bare concrete lots, blank box warehouses. Empty corridors along district borders, river banks and the map edge. |

How the world is built today (code read 2026-12-09):
- **Roads.** `Kit.road` lays one 0.6-stud Part per stretch, dead straight, in an orthogonal grid
  every `block` studs inside the city districts only (`City.build`). Financial alone has 76
  strips up to 2,048 studs long. One `AG_Asphalt` variant everywhere, plus a line-and-crack
  Texture (`Dressing.roadMarks`). Sidewalks are flat slabs. Plazas and yards are terrain
  (`Ground.paving`). Nothing joins the districts; Ridge and Reservoir have one track each.
- **Ground.** A flat terrain slab at y = 0 everywhere but the Ridge hills.
- **Fill.** `MapService/Fill` spreads the street kit by count per district (camps, dumps,
  fences, wrecks, checkpoints, trees): the whole Rail Yard gets ~60 dumps, about one per
  650 × 650 studs. That is why props read as random dots rather than places.
- **The bar.** The benchmark street (Downtown, `assets/blender/Benchmark.md`) already has most of
  the road brief as models: curved stone kerbs, paver sidewalks, zebras, stop bars, sealed
  cracks, tar patches, manholes, mast-arm signals, poles with wires, wrecks. At 126k triangles a
  crossing it can't be repeated as it is, but its pieces and PBR sets are the starting kit.
- **Kits that already exist** and are reused: Street kit (sedans in three states, poles, lamps,
  hydrants, bins, signals, barriers, sandbags, tyres, debris, fences, tent, tarp, fire ring),
  Props kit (police car, wagon, dumpster, barrel, rubble, rebar, vines, bushes), Yard kit (shed,
  washing line, swing, slide, trampoline, pool, hedge, kennel, BBQ, patio set, bike, wheelie
  bin), Yards kit (track bays, wagons, signal box, engine shed), Houses kit (seven types in kept,
  damaged and ruin states), City dressing (ivy, crowd barrier, skybridge, graffiti), Military
  kit (hesco, light tower, watchtower), Flora, Groundcover, Wild trees.
- **Places.** North, Suburbs and South-east are separate places, each baked in Studio (~25 min
  for the North) and published; area borders are a rock ridge with a wall.
  `StreamingTargetRadius` is 640.

## 3. Goals, non-goals, anti-goals

**Goals**
1. A road network with recognisable construction: road classes with true proportions, kerbs,
   shoulders, medians, intersections with turning lanes, and roads outside the cities that curve
   and follow the ground.
2. Road surfaces that vary and decay believably, more in some places than others.
3. Every playable square of ground has a reason to exist: no empty stretches, no building
   standing in nothing, no road without surroundings.
4. Environmental storytelling as composed scenes, each with a reason to be where it is.
5. Distinct identities by location: urban, residential, industrial, wilderness, roadside, highway.
6. Buildings that show who used them and how they were left.
7. Vegetation that varies from heavily overgrown to exposed and dead.
8. All of it holds frame rate on the dev laptop and streams sensibly for low-end clients.

**Non-goals**
- Re-laying the city grids. The owner chose to keep them (2026-12-09).
- Drivable vehicles. Roads are built to proportions that would carry them; driving is not in
  scope.
- New gameplay systems. Scenes may hold existing loot spots and cover; no new mechanics.
- Mobile tuning (standing owner instruction: not now).

**Anti-goals** (what would fail even if it technically works)
- Hundreds of randomly scattered props. Density must be composed.
- One repeated asphalt texture, or every road equally damaged.
- Flat alpha cards standing alone, procedural organic weathering that reads as camo, low-poly
  or brick houses, Creator Store models (standing quality rules, see memory "city is the bar").
- Particles hanging round the camera (owner, 2026-12-09; overrides the brief's "dust and
  environmental particles" line, see §6.9).
- Heavy fog, artificial grading, anything that makes the world hard to read or navigate.
- A frame-rate drop players notice.

## 4. Constraints

- Roblox: no runtime mesh cutting; terrain is voxels; EditableMesh is too memory-hungry for
  world geometry at this scale. Large flat surfaces are Parts; detail is MeshParts.
- Every asset is original, built by Blender scripts in `assets/blender/scripts/`, imported with
  Upload to Roblox, saved as `.rbxm` under `assets/roblox/` (the existing kit pipeline). No
  Creator Store. No Robux spent without approval.
- Each piece is judged beside the benchmark in the game's lighting before it ships; anything
  short of it is redone or cut.
- Map generation is deterministic from `Map.SEED`; new layers draw from their own Random so they
  never shift existing layouts (the pattern Fill and Ground already follow).
- Every road or world change costs a rebake of all three areas (~75–90 min) before release.
- Areas are separate places: a road leaving an area must end at the border ridge for a reason
  a player believes.

## 5. Approaches

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| A | **Composed scenes placed by rules.** A library of ~30 authored scenes (data: pieces and offsets) plus edge-dressing rules, placed where they make sense (junctions, roadsides, lots, building fronts, forest edges) to a measured coverage target. | Most work up front (scene authoring, new assets); every placement has a reason; survives rebakes; tunable per area. | **Chosen** (proposed 2026-12-09, owner: "Yes, write it up"). |
| B | Raise the counts of the current scatter (5–10×). | Fast, but it produces exactly the random props the brief rules out. | Rejected. |
| C | Hand-dress each area in Studio. | Best authorship per spot, but the map is generated and rebaked, so hand work is lost; three areas of ~25M square studs each is far too much ground. | Rejected. |

For the network, the owner chose (2026-12-09) **keep the city grids, add an outer network**
over re-laying the whole map.

## 6. Design

### 6.1 Road classes

Proportions in studs (a character is ~5 studs; a lane ~11 studs ≈ 3.5 m). Existing widths are
kept so the city layout does not move.

| Class | Where | Carriageway | Edges |
|---|---|---|---|
| Highway | the spine through the North and South-east, the existing elevated stretch (`Map.OVERPASS`, 44 wide) | 4 lanes of 11 (44 in all, as the overpass), split by an 8-stud median at grade; 64 overall with shoulders | paved shoulders 6, guardrail, jersey median, reflector posts, gantry signs, exit ramps |
| Arterial | existing city roads 40–44 wide (Financial, Industrial) | 4 lanes | kerbs, sidewalks, turning lanes at signalled junctions, median islands on the widest |
| City street | existing 30–36 wide (Downtown, Hospital, Contested) | 2 lanes + parking | kerbs, sidewalks, crossings |
| Residential | Suburbs (existing 30) | 2 lanes, no centre line | kerbs with dropped driveway kerbs, grass verge, sidewalk |
| Rural | Ridge, Reservoir, the outer North, area fringes | 2 lanes, 24 | gravel shoulders 4, ditches, timber or wire fences, no kerbs |
| Service | Industrial, Port, Rail Yard | 2 lanes, 32, concrete slab | broken concrete edges, loading aprons |
| Track | to sites, camps, farms, the reservoir shore | 12–14, dirt or gravel | wheel ruts with grass down the middle |

### 6.2 The road kit (milestone 1)

**Bed.** Roads stay Parts for cheap, seamless collision, but each road is cut into segments
(≤ 128 studs straight, ≤ 24 on curves, rotated and pitched along the road's line) so condition
can change along it. Each segment takes a condition from low-frequency noise × its district's
age (`Config/Roads`), and the condition picks its MaterialVariant and tint:
- asphalt: sound, worn (faded, polished wheel tracks), cracked (block and alligator cracking),
  failing (exposed aggregate, ravelled edges);
- concrete: slab road (joints, spalling), patched slab;
- gravel; dirt.

The variants are built from the benchmark's PBR sets and the city kit's `build_materials.py`
(geometric patterns, which procedural textures do well), not the generated `AG_PlazaSlab` look
the owner rejected.

**Markings.** Lines, arrows, stop bars, crossings and parking bays as Textures from an atlas in
three wear states (crisp, faded, nearly gone), chosen per segment by condition. Turning-lane
arrows and box junctions at signalled crossings.

**Detail meshes** (Road kit, new). These are real geometry: a pothole or broken section is a
gap in the bed holding a bowl mesh with crumbled edges and standing water, never a flat
decal.
- Wear: pothole (three sizes), broken section with exposed sub-base, utility-cut patch, tar
  sealed cracks, raised and heaved slab.
- Drainage and covers: manhole, drain grate, kerb inlet, storm channel and culvert mouth.
- Kerbs and walks: straight, curved and broken kerb pieces, dropped kerb, sidewalk slab with
  heave and a root lifting it, tree pit with a tree grown through the grate.
- Surface: tyre marks and oil stains (thin decal meshes), dirt and leaf drifts in gutters.

**Infrastructure.**
- From the benchmark and Street kit: signals, poles, lamps.
- New pieces:
  - signals: a signal with dead heads, or hanging off its mast;
  - signs: stop, yield, speed and street-name blades, each in standing, bent and fallen states;
  - highway: gantry and exit signs, guardrail runs (straight, end, crumpled), reflector posts,
    retaining-wall panels, a culvert headwall;
  - bridges: a bridge-deck edge with railings.
- Street names come from a fixed list in `Config/Roads`, so a junction always shows the same
  names.

**Growth.** The existing road growth layer (`Util/RoadGrowth`, `FoliageController`) carries on
over the new beds, keyed by condition: failing segments grow most.

### 6.3 The network (milestone 2)

`Config/RoadNetwork` holds each area's roads outside the city grids as polylines of control
points, with a class and a district age for each. A pure `Util/RoadLine` turns a polyline into
segments: a centripetal Catmull–Rom curve sampled by arc length, a minimum curve radius per class,
and a height profile from the ground with a maximum grade per class.

Before any network road is built, an overhead map of every area's network (the grids plus the
new roads, sites and borders) is rendered to `docs/superpowers/specs/assets/` and shown to the
owner.

Intended shape:
- **North.**
  - The highway enters the Reservoir district from the west fringe and crosses the dam valley on
    an embankment.
  - It skirts Financial on its north side with an interchange (exit ramps to Financial's grid).
  - It continues east through the Rail Yard on a bridge over the tracks, then reaches the border.
  - Rural roads wind through Ridge and Reservoir over new low hills, linking the radio tower,
    the dam road and the valley road.
  - Service roads run through the Rail Yard between the track bands.
- **South-east.**
  - The elevated highway (`Map.OVERPASS`) is extended with ramps down to Downtown and Industrial.
  - Truck routes and service roads run through Industrial and the Port.
  - A riverside road runs along the bank corridor the audit found empty.
- **Suburbs.**
  - A collector road curves round the estate's outer edge.
  - Two tracks lead to allotments and a farm edge on the western fringe.
- **Borders.** A road reaching an area border ends for a reason a player can see: a collapsed
  bridge, a rockslide, a military blockade, or a sinkhole.

**Ground relief.** The rural and fringe districts (Ridge, Reservoir, the North's outer edges,
the Suburbs' west fringe) get gentle rolling ground: low-amplitude noise, kept flat under sites,
reserved rects and water. Rural roads are graded into it, with terrain cut and filled under a
road's bed and shoulders, and banks either side. The cities stay flat.

The order matters:
1. Relief is laid in `Ground`, before any district builds.
2. Network roads are graded next.
3. Everything placed in a relief district then finds its height with a ray or `Regions.groundY`,
   never y = 0. `Regions.forest` and `Regions.reservoir` must be checked for that.

### 6.4 Scenes (milestones 3–5)

A scene is data in `Config/Scenes`:
- an anchor kind: road verge, junction, lot, building front, overpass, forest clearing, area
  border, or water edge;
- a footprint;
- a list of pieces with offsets, including optional pieces and alternates so no two copies
  match;
- the areas and districts it belongs to, and a weight.

`MapService/Scenes` places them after Fill:
- **Finding anchors.** It finds anchors (from roads, building footprints, the network and open
  lots), scores them, and places scenes until the coverage target is met. Each scene snaps its
  pieces to the ground with rays, keeps clear of sites, water and buildings, and plants grass and
  weeds round its pieces the way Fill does.
- **Streaming.** A scene is one Model with `ModelStreamingMode = Atomic`.
- **What is placed.** Small debris has collision and queries off. Only cover-sized pieces
  collide, with simple colliders in the existing `Kit.collider` pattern. Loot spots and cover
  tags are kept where a scene replaces Fill's old props.

The library. Status: **K** = existing kits only, **N** = needs new assets.

| Scene | Its story | Anchor | Where | K/N |
|---|---|---|---|---|
| Police roadblock | two cruisers angled across the lanes, barriers, cones, a spike strip, a fallen sign | road, district edge | all | N (cones, spike strip, signs) |
| Military checkpoint | hesco, sandbags, gate arm, light tower, an army truck, a sign-in table | highway or arterial entry | North, South-east | N (gate arm, army truck) |
| Evacuation point | tent rows, crowd barriers, two buses, luggage piles, a fallen banner | open lot near an arterial, stadium, hospital | South-east, North | N (bus, luggage, cots) |
| Bus crash | a bus on its side across the lanes, belongings strewn, an ambulance | road | all | N (bus, ambulance, luggage) |
| Exodus jam | cars nose to tail out of town, doors open, cases on roof racks | highway, arterial | North, South-east | N (luggage, roof racks) |
| Roadside gas station | canopy (standing or collapsed), pumps, kiosk shell, cars at the pumps | rural road or highway junction | North, Suburbs fringe | N (gas station set) |
| Shelter under the overpass | tarps, mattresses, carts, a cold fire ring, washing on a line | overpass piers | South-east, North | K |
| Forest camp | tent, cold fire ring, bedroll, cooler, axe in a stump | forest clearing | Ridge, Reservoir | K + cooler |
| Barricaded house | boarded windows, furniture in the doorway, a car across the drive, graffiti | building front (house) | Suburbs | N (board-up set) |
| Loading dock | a trailer backed in, pallets, a forklift, the roller door half up | warehouse front | Industrial, Port, Rail Yard | N (semi and trailer, forklift) |
| Scrap yard | scrap piles, crushed cars, a stack of tyres, a crane | lot | Industrial, Port | N (scrap pile, crushed car) |
| Derailment | wagons on their sides, a spilled container, a torn-up track bay | track | Rail Yard | K (Yards kit, new poses) |
| Parking lot | marked bays, cars in rows with gaps, carts, a cart corral, light poles | lot by a store, mall, hospital | all | N (cart corral) |
| Triage station | ambulance, stretchers, medical bins, a tent with a red cross | near the hospital | South-east | N (ambulance, stretcher) |
| Fallen tree | a trunk across the lanes, a car crushed under it | rural road | North, Suburbs | N (fallen trunk) |
| Sinkhole | the road broken into slabs over a hole, a car nose-down | road, area border | all | N (broken slabs) |
| Bridge out | a collapsed span, barriers on the approach, a detour sign | river or area border | North, South-east | N (broken deck) |
| Rockslide | rocks across a road at the border ridge | area border | all | K (terrain + rock) |
| Packed car | a sedan with its doors open, suitcases, a child seat | roadside | all | N (luggage, child seat) |
| Looted store | a cart and spilled bags outside, a smashed door, a sign hanging | storefront | South-east, North | N (shopping bags) |
| Raider toll | a barricade of cars and tyres, painted warning boards, a burnt-out drum | road | South-east, Suburbs | K + boards |
| Fuel convoy | tankers on the hard shoulder, one jack-knifed | highway | North, South-east | N (tanker truck) |
| Utility works | bucket truck, cable drums, an open manhole, cones | city road | South-east, Financial | N (bucket truck, drums) |
| Playground | swings, slide, a roundabout, overgrown | park lot | Suburbs | K (Yard kit) + roundabout |
| Bus stop | shelter, bench, a timetable, a suitcase left | city or residential road | all | N (bus shelter, bench) |
| Farm edge | a tractor, rotted bales, a collapsed fence | rural road | North, Suburbs fringe | N (tractor, bales) |
| Rest area | picnic tables, bins, an info board, a dead car | highway | North | N (picnic table, board) |
| Aid drop | parachute crates caught in a tree | forest | Ridge, Reservoir | N (crates with canopy) |
| Hunter's stand | a tree stand, its ladder, a cooler | forest edge | Ridge | N (tree stand) |
| Scavenged spot | prised doors, emptied boxes, a chalk mark, a lantern | building front, vehicle | all | K + chalk decal |

**Edge dressing** is not a scene but a rule on everything of its kind:
- **Building feet:** a strip of dirt, leaf litter, rubble and weeds along walls, thicker in
  corners and under downpipes.
- **Entrances:** each takes a state from neglect (clear, overgrown, blocked, boarded, kicked in).
- **Road shoulders:** growth by class and condition, litter in gutters, the odd lost item.
- **Sidewalks:** heave, weeds in the joints, a tree grown through.
- **Lots:** never bare. A lot becomes a car park, a yard, a camp or a field gone wild.

**Coverage target** (checked by the audit, §8): in every area's playable ground, at most 5% of
256-stud squares empty and at most 20% under 5% cover. Playable ground is the area's rect less
200 studs inside each border, less squares that are mostly water, less squares whose centre is in
a reserved site (`Map.isReserved`). The scenes give foreground and middle-ground; the background
comes from the network, tree lines and building masses.

**Where scenes may not go:**
- the benchmark street's rect (`Benchmark.CLEAR`);
- reserved sites, metro gates and hatches, with their approach kept walkable;
- water, and anywhere a building stands.

**Fill hands over.** Fill keeps its trees, pole lines, fences and growth. As each milestone's
scenes cover a district, that district's Fill camps, dumps, checkpoints and off-road wrecks are
turned down in `Config/Fill`, so the same story isn't told twice by two systems.

### 6.5 Identity by location

Each district style gets a tuning row in `Config/Scenes` (scene weights, edge-dressing
strength, road age, growth, vegetation mood):
- **Urban** (Downtown, Financial, Contested): dense traffic jams, looted stores, barricades,
  collapsed frontages, heavy road wear and debris.
- **Residential** (Suburbs): cars in driveways, toys and garden furniture (the Yard kit), mixed
  house states so rows stop repeating, barricaded homes, playgrounds.
- **Industrial** (Industrial, Port, Rail Yard): rusted machinery, trucks, scrap, loading docks,
  service roads, big lots made into yards.
- **Wilderness** (Ridge, Reservoir): dense growth, trails, fallen trees, camps, aid drops,
  vehicles half swallowed.
- **Roadside and highway:** jams, convoys, rest areas, gas stations, checkpoints, signs.

### 6.6 Buildings (milestone 6)

- **City walls.** Window panels already carry conditions (clean to missing). The milestone adds:
  - storefronts on ground floors facing streets: roller shutters up, down or torn, smashed
    display glass, hanging signs;
  - boarded and kicked-in entrances;
  - dark rooms behind windows with furniture silhouettes, the benchmark's approach;
  - roof-collapse caps for the tallest blocks;
  - stain, soot and moss overlays on wall variants.
- **Houses.** The Houses kit's kept, damaged and ruin states are mixed by neglect, adding:
  - boarded, burnt and barricaded variants;
  - porch clutter;
  - interiors visible through broken front windows.
- **Accessible entrances** keep their existing searchable interiors (District kit).

### 6.7 Vegetation (milestone 7)

- **Mood map.** A low-frequency noise map gives each place a vegetation mood: overgrown, mixed,
  exposed, or dead. Districts bias it (Ridge overgrown, Industrial exposed).
- **New pieces:**
  - a fallen trunk with exposed roots;
  - dead bushes and standing dead trees in groups;
  - branch litter;
  - moss on concrete, as a wall and kerb variant;
  - ivy over more facades (the City dressing pieces);
  - trees through sidewalks and pavement (Fill already roots trees in broken paving).
- **Ridge.** Moves from scattered trees to true forest, with tree count and canopy measured by
  the audit.

### 6.8 Fringe and borders

The audit's empty strips along district borders, river banks and the map's edge get:
- tree lines;
- the riverside road;
- bank growth (reeds, washed-up debris);
- fences, power lines, and scenes that suit an edge (bridge out, rockslide, blockade).

### 6.9 Atmosphere and sound (milestone 7)

- **Light and grade.** The current amber haze, fog and grade stay (sky and weather design,
  2026-12-04).
- **Dust.** Owner's call, 2026-12-09: nothing floats round the camera in clear weather. Dust
  appears only:
  - in weather (dust storms, ashfall, which exist);
  - in place-bound effects: light shafts through broken roofs indoors, and dust blowing off a
    collapse.
- **Ambient sound.**
  - beds by district: wind through trees in the wilds, creaking metal and distant clanks in the
    industrial areas, wind and loose sheeting in the city;
  - point sounds on scenes: a flapping tarp, a swinging sign, crows over the derailment.
  - Sounds come only from Roblox's own audio library or are made in-repo, with no paid assets.
- **Wind.** It keeps moving the terrain grass (GlobalWind). The kit plants and trees sway only
  where their models already do.

### 6.10 From the owner's reels (2026-12-10)

The owner sent five short videos on beating "AI slop" and asked for everything in them
(notes in memory, `reels-direction`). They approved this split on 2026-12-10:
- **In milestone 1 (roads):**
  - every road-kit piece under a face budget;
  - wet asphalt and slab in the rain, with rings on the puddles;
  - a few street lamps still burning;
  - a seam check on every tiling texture;
  - a reachability check: the roads leave nothing a player can't reach.
- **Milestone 1b (after 0.20.0):**
  - a project rules file (palette, fonts, how the game should feel), read at the start of every
    session;
  - our own project skills for maps, textures and models;
  - deploy and extraction cutscenes;
  - layered hit sounds;
  - creature packs that steer round each other;
  - lit windows;
  - optional film grain (an Options toggle, off by default unless the owner likes it).
- **Not possible in Roblox:** the C++ and Godot libraries named in the fifth video (Jolt,
  Terrain3D, Effekseer, Voxel Tools, Recast). Only their ideas carry over, through Roblox's own
  physics, terrain, particles and pathfinding.

## 7. Performance

Baseline (0.20.0, North, dev laptop, Clear, 13:00): CPU 10.65 ms, GPU 7.67 ms, 306k instances.
- **Frame time.** At each capture spot, client CPU and GPU frame time must stay within +20% of
  that milestone's baseline. The worst spot must hold 60 fps on the dev laptop with Studio in
  front.
- **Instance budget.** At most 420k per area on the server. Scenes reuse kit meshes so the
  client caches them, and small pieces don't cast shadows.
- **Collision.** Debris doesn't collide and can't be queried. Cover-sized pieces use simple box
  colliders.
- **Streaming.** Scenes are Atomic models within the 640-stud streaming radius. Nothing far out
  depends on small props.
- **Measurement.** Use the method of the overgrowth release (QA camera, fixed spots, the
  MicroProfiler numbers), recorded in each milestone's ledger.

## 8. Verification (every milestone)

Tooling, built in milestone 0:
1. **`scripts/studio/audit_coverage.luau`:** the coverage grid of §2 for the open place. It
   prints the grid plus per-district and per-area tallies against the §6.4 target, and fails
   when the target is missed in the districts the milestone covered.
2. **`scripts/studio/capture_set.luau` + `Config/CaptureSpots`:** about 12 fixed spots per area
   at eye height (each district, worst squares, a road, a building front, a border). In play it
   visits each, waits for streaming and foliage, and the captures are taken in order. The same
   spots are captured before and after.

Every milestone ends with:
- `bash scripts/check.sh` passing;
- specs green, with new pure logic covered (RoadLine, condition and age, scene placement
  scoring, the coverage maths);
- the audit at target;
- the capture set taken, compared side by side with the last set, and judged against the
  benchmark;
- the performance numbers.

Captures and numbers go to the owner before a release. Only finished, in-game results are
shown.

## 9. Milestones

Emptiest first; each one is its own plan, written when the last is done.

| # | Milestone | Areas | Outcome |
|---|---|---|---|
| 0 | Audit and capture tooling, baseline sets | all | numbers and captures to beat |
| 1 | Road kit; every existing street rebuilt in segments with condition, markings, detail, infrastructure | all | first release, with the held 0.20.0 overgrowth |
| 1b | The reels' pass (§6.10): rules file, project skills, cutscenes, layered hits, pack steering, lit windows, film grain option | all | release |
| 2 | Network: highway, rural roads over new relief, service roads, tracks, border endings (overhead map first) | North, then South-east, Suburbs | release |
| 3 | Scenes and edge dressing, North (Reservoir, Rail Yard, Ridge, Financial edges) | North | release |
| 4 | Scenes and edge dressing, South-east (Industrial, Port, borders and banks, then Downtown, Hospital, Contested) | South-east | release |
| 5 | Suburbs: house-state mix, driveways, yards, barricaded homes, playgrounds, the fringe | Suburbs | release |
| 6 | Buildings tell stories | all | release |
| 7 | Vegetation variety, atmosphere and sound | all | release |

New asset kits fall to the milestone that first needs them:
- Road kit (1–2);
- Vehicles kit: bus, ambulance, army truck, semi and trailer, tanker, bucket truck, tractor,
  forklift, crushed car (3–4). This absorbs "part 2: vehicles and gas stations" from the
  overgrowth design;
- Scene kit: luggage, cones, signs, gas station, shelter, benches, scrap and the rest (3–5).

## 10. Left to the builder

- Exact control points of each network road, within §6.3's shape and the owner's check of the
  overhead map.
- Exact condition thresholds, variant tints and age per district.
- Scene piece offsets and alternates; each scene's final look is judged in game.
- Which scene a lot or front becomes, inside the weights.
- Instance and timing tuning inside §7's budget.
- Splitting a milestone into releases when a bake or a review makes that sensible.

## 11. Calls made in writing this (for the owner to check)

1. **Plaza slab texture shelved.** The `AG_PlazaSlab` and `AG_CrackedAsphalt` texture work was
   shelved, not committed; the owner said it still looked bad, and milestone 1 replaces it. The
   patch is kept in the session scratchpad only. The spores removal was committed separately
   (c7a2168).
2. **0.20.0 held.** The overgrowth release is held and ships with milestone 1, saving one round
   of bakes.
3. **Dust.** Dust only in weather and in places, never round the camera; the owner's earlier
   call wins over the brief's particles line.
4. **Roads stay Parts.** The road bed stays Parts, cut into segments; detail is meshes. Potholes
   and broken sections are real depressions, not decals.
5. **Gentle relief only.** Ground relief is limited to the rural and fringe districts; the
   cities stay flat (they keep their grids).
6. **Scenes as data.** Scenes are data placed by rules, not hand-placed models, so they survive
   rebakes.
7. **Vehicles folded in.** Overgrowth's planned "part 2: vehicles and gas stations" is folded
   into milestones 3–4.

## Appendix: audit grids (2026-12-09)

`.` nothing, `,` under 5% cover, `:` 5–15%, `+` 15–35%, `#` over 35%, `~` water. 256-stud
squares; rows run north to south, columns west to east.

North (x −7168..7168, z −7168..−1024; columns 0–15 Ridge, 16–39 Reservoir rows 0–7 and
Financial rows 8–23, 40–55 Rail Yard):
```
,.,.,,,:.,..,,,:........~~~~~~~~................,.......
,,,.,,,.,,,,,.,,........~~~~~~~~........................
:,,,.,,.,,,.,.,,........~~~~~~~~........................
.,,.,.,,,,,,.,,,........~~~~~~~~.........,,,,..,,:,...,.
..,,.,,,,,,,.,,,........~~~~~~~~........:::::+::::::::::
,,..,..,...,,.,,.......:++++#+++:.......................
,..,,,,,,.,,,,,.............,,..........................
,.,,.,,,,,.,,,,,........................................
..,,.,,.,,.:.,,,.:,....:,.....,....,....................
,.,,:,.,,..,:,,,.#+:+::+::+..+::+::+::+.................
.,,,...,..,,,,,,.,,,::::::+.:+:,::::::#.,..,........,,..
,,,,,.:.,,.,.,,,.:::::,:,,#,,::::::+..:...,...,...,.,,,.
..,,,...,.,,:,,,.+:++::+::+..+::+:,++#+.::::::::::::::::
.,,.,,.,,,,,,.,,.::,:::+:,:..:,,:::::::,...........,....
.,,.,,,,:.,:,,,,.::+::,:,::..:#+::,:,::.................
.,.,..,,.,,,,,...++++:,+#++.,+:++.,:::#:................
,,,,,,.:.,,,,,,:.::,:,:::::,:+,,::::,,+.................
,..,:,,.,,:,.,,,,,,:+:+,::+,:#+:+,,.::+.................
,.,.:,,:,.,,,,..,+:++:++:+#,.++#+::+::+......,,.......,,
,,,.,.,...:..,,,:+:,+:,::++,,:#,:::::,:..,,....,....,,..
.,,:,,.,,,,,.,.,.:++++,+++,.:+:::,,+:,,.................
,.,.,.,,...,,,,..+:#+::##:+..+::+::+:,+.................
,,,,.,,,.,,,.,.,,::+::::::+..:::::+,:::..+,:,...........
,.,.,,,,,,,,.,.,:+::::,.:::..:::::,:,::.................
```

Suburbs (x −7168..−3072, z −1024..7168; release 28 bake):
```
,::,:::::,::,:,,
.,,.,,.,:,,:,...
,+::+::++:+:::::
,++:+::+::+:::::
.,:.,:.,,.,,,.,.
,+::++:++:+:::::
,+::+::+::+:::::
,,,,,,,,,,,,,...
,+::+::+::+:::::
,++:+:::+:+:::::
.,,,,,,,,,,,.,..
,++:++:+::++::::
,+::++:++:+:::::
.,,,,,.,,.,,,,,.
,+::+::+::++::::
,+::+::++:++::::
.,,.,,.,,,,,,..,
,++:+::+::::::::
,++:+::++:++::::
.,,.,,,,,,,,,...
,+::+:,+::++::::
,+::+::++:+:::::
.,,,,,.,,.,,....
,++:+::++:++::::
,+::++:+::++::::
.,,,,,.,,,,,..,.
,++:+::+::++::::
,++:+::++:+:::::
.,,,,:,,,.,,,...
,++:+::+::+:::::
,:::::,::,::,:,,
,..,.,..........
```

South-east (x −3072..7168, z −1024..7168; release 28 bake; columns 0–23 Downtown, Hospital and
Contested, 24–39 Industrial and Port):
```
:::::+::::+::++++::+:++..,..............
+++##+##+##++##+++#+++#:::::::+++::##++.
:+:+++++++#+::##+:+++#+..:::,:::,::##,,.
+++:#++++++:::+++++++++..+:#:+:++:++:+:.
+#++#++++#++:+#++#++++#..:,:,:::+,:+:::.
++++#++++++::##++++++:+..:+:::+:::#++++.
:++#++#+++#,.+#++++#+#+..#+++:::#:+::+:.
:++#++++++++++##+++++#+..+::::::+:,:,,:.
++++++:++++:~#++::+++++..#++++:++:++++:.
:++##++++#+:.#+++++++++..::,+:::+::::,,.
++:+#+:+++#::#+++#+++#+..#+:+:+:+,++:~~~
:+++#++++++:.++++++++++..::+::+:::+:.~~~
:++++++++++,,+#+++++++#..:::++:::,:+.~~~
:++++++++##+:++:++++:++..:...,....,.~~~~
+#+++++++##:.~~~~~~~~~~~.~.~.~..~.~.~~~~
,,,......,,.......................,..~~~
,:+,,:::,:,:,,,,:::+:+:::++::++:,,,,:~~~
:+#::+,::+:+++:::++++++:++++:++:::::+~~~
:+:++++##+:++#::+++:+++,+:+++++:.::,:~~~
:+:::++:,+::::+:,++++++++++:++::,:::+~~~
:+++:::+:+++++:,:++++++#++:+:++:,:::+~~~
++#+++++:+:+++:::++++:+#+++++++:,,,,:~~~
,:++:++:.++::++:+++:++++++++#+:+,::,+~~~
,:++++.+++::+++::++++::++++++++::+::+~~~
,:+,++:.,+,:+::::++++:++++++:++,,,,,:~~~
:##++#++:+:+#++:,+++++++++:+:++:::,:+~~~
,++,:+++++::+::,:+++++++:+++:++:::::+~~~
:++:::+::+++++:+++++++++++:++:::::,,:~~~
,+++:++++#+#++::,::++++++++++++:,:::+~~~
:++:+++++#++++++++++++++++++:++::+:::~~~
:::,:+++:+::++,++++++++++:+++++::,,,:~~~
,:+:+:+:::,:+:::,::+:::::::::+,,,:,::~~~
```
