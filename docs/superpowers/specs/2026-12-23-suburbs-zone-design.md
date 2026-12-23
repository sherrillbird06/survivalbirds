# O1: the Suburbs zone (the owner's spec, 2026-12-23)

The job as sent, word for word. Two paths in it moved: `docs/finish-queue.md` is `finish/finish-queue.md`,
and "SHEET:" names are sections of `finish/reference-pack (2).md` (both in the main checkout).
The plan is `docs/superpowers/plans/2026-12-23-suburbs-zone.md`.

Here is the full O1 prompt. Your plan is fine: fast-forward your branch to 7dcd4c2 and build O1 there, leaving merge-build untouched, and follow the main checkout CLAUDE.md. This message is the whole spec for O1. Where it names docs/finish-queue.md, use finish/finish-queue.md; where it names SHEET: lines, use "finish/reference-pack (2).md". Use the merged lighting cycle, 12 sculpted grounds, plant kit and outer zone kit already in the branch.

Fresh session for AFTERGROWTH. One job: bring the Suburbs zone up to the quality of the new Undercroft:
terrain, ground and growth, light, landmarks, its train halt and its boss arena. Follow CLAUDE.md
(NEW RULES section first) and the queue rules at the top of docs/finish-queue.md. Names are placeholders.

SHARED RULES (every zone)
- The world is 5 years after the disaster. Growth by surface: asphalt = weed lines in cracks, saplings
  2-6 studs only in wide kerb cracks; lawns and squares = tall-weed meadow 2-6.5 studs with dead brown
  stems, no new trees; open rail ballast = grass and weeds only, NO saplings; forest edges = young birch,
  aspen, pine 3-9 studs pushing 5-20 studs into clearings; brownfield rubble = birch and box elder 2-9;
  inside buildings = nothing except a weed patch and moss under a roof hole. No sapling over 14 studs
  (trees planted before the disaster are full size). No closed canopy over streets. Moss on north faces,
  roof edges and under drips; climbers only where they grew before.
- Terrain: Expanded Terrain on; the shared palette from job O0 plus at most 3 materials of the zone's
  own; grass blades only on Grass-based materials; wet twin materials in low spots and under drips;
  terrain at least 16 voxels (64 studs) thick under playable ground, never hollowed. Everything built
  (roads, kerbs, platforms, quays, slabs, ballast beds, rubble) is a sculpted mesh, not terrain. Tall
  weeds are mesh clusters from the O0 foliage kit.
- Pacing: a flag landmark visible from everywhere in the zone; something new comes into view at least
  every 360 studs of travel; no spot more than 720 studs from lootable content; one vantage that shows
  2+ landmarks and the halt; combat spaces 180-360 studs across.
- Halt (O0 kit): concrete platform 3.9 studs high (commuter) or 0.7 (branch line) and at least 140 studs
  long; worn edge stripe; a shelter or small brick ticket office; km post; the extraction timetable
  board; one settler-powered warm lamp visible from 300+ studs at night; planks across the rails; painted
  train arrows on approach roads 300-400 studs out.
- Boss arena: one 180-360-stud space; 2-3 entries, each with low cover beside a high wall; the boss gets
  height or cover from one direction only; one environmental tool the player can use on the boss; a
  midpoint change to the arena; lair signs readable from 30 studs; lit for night fights. Write the boss
  design note (who, lair, tells, drop) and STOP for the owner's yes before building the boss. Reuse
  existing rigs and clips: no new animation.
- Everything visible is sculpted in Blender (SHEET: SCULPT PIPELINE) with the P2 material library; hero
  landmarks get a hand-made low LOD and are screenshotted from 600 and 1,000 studs.
DESIGN RESEARCH (owner, 2026-12-23: "I want a vibrant world that will keep players coming back"; Escape
from Tarkov and ARC Raiders lead, "heavy inspiration on how game looks in the overworld and the cycle of
looking around the map"). Every number marked [tune] is a starting point: put it in Config, change it
after playtests. Open these first and write one line each on what you took (references-first rule):
- https://pcgamer.com/games/action/huh-arc-raiders-maps-are-heavily-based-on-real-world-locations-spaceport-is-tenerife
  (maps from real satellite topography; "playable but ugly" for weeks; "the real work is actually making
  sure the map plays well")
- https://arcraiders.com/news/risk-and-reward-blog (hotspots, locked rooms worth their key, heatmaps)
- https://80.lv/articles/full-circle-building-terminal-escape-from-tarkov-s-final-location (no
  backtracking, shortened sightlines, guidance read as real geography, soft night lights on routes)
- https://80.lv/articles/escape-from-tarkov-game-tech-overview/ (mood set per location, reusable props)
- https://pcgamer.com/games/this-is-the-most-polished-map-we-ve-ever-shipped-hunt-showdown-1896-director-goes-deep-on-hunt-s-first-new-map-in-3-years
  (16 compounds in about 1 km, megastructures, "the best, highest vantage points ... are also the most
  exposed", tunnels, animals as sound alarms)
- Watch 10+ minutes each of a Tarkov Customs or Streets raid and an ARC Raiders Dam or Buried City run
  (watch-video skill): note how often a player stops to loot, how they read the skyline, where fights start.
THE LOOP TO BUILD (Tarkov and ARC): arrive, read the skyline, pick a target, move between cover from one
search spot to the next, hear someone, choose fight or avoid, push into a hotspot or skirt it, then work
toward the halt and hold out for the train. Every rule below serves that loop.
MAP
D1 Real place first: pick a real Soviet town or site of this zone's type, trace its aerial layout (roads,
   blocks, rail, river) and scale it to play (ARC builds from satellite data; Tarkov planned the region).
D2 BLOCKOUT FIRST: lay the whole zone out in grey layout boxes (allowed by CLAUDE.md) before sculpting.
   Walk every route at jog speed, fix the pacing, then sculpt. Show the blockout top-down and in one
   recorded walk at the test-piece STOP.
D3 Size: 1,800-3,600 studs across [tune]. POIs: 1 megastructure (one big interior, 6+ entries, 2+ floors),
   3-5 major POIs, 8-15 minor ones (a car, a shed, a camp, a cache) filling the gaps [tune].
D4 Routes: every major POI has 3+ approaches, one of them covered (through buildings, a ditch, a cellar).
   No long dead ends that make players walk out and back (Tarkov cut two areas for this). A way out of
   every fight.
D5 Split the zone into 3-5 sectors with a river, rail embankment, fence or cutting; crossings are few,
   known risk spots with cover on both sides.
D6 One climbable high point that is the best view and the most exposed; one underground link (cellars,
   culverts, service tunnel) between two POIs.
D7 Sightlines: lanes over 400 studs only where placed on purpose (trim growth to open them); no spot where
   a player can be shot from a place they can't answer, above all onto the halt platform and train doors.
D8 Guidance is real geography: rails, power lines, pipes and roads lead to the halt and the hotspots.
ENGAGEMENT
D9 Risk geography: 1-2 HOTSPOTS per zone (best loot, strongest enemies, central or on a crossing) and quiet
   edges with modest loot for solo and new players. A hotspot is never safe: if its loot is good its
   guards must be real (ARC raised spawns where rich areas were too easy).
D10 Fixed theme, random contents: each POI's loot theme and container kinds never change (a pharmacy holds
   medicine); what's inside, and which of its 2-3 hero containers holds the rare roll, changes on every
   restock. (Tarkov's fixed loot made routes solved; fully random felt like a lottery and killed hotspots.)
D11 Missable finds: per POI one hidden stash (behind boxes, under a floor, in a pit), one cache you hear
   before you see (a radio hissing, a clock ticking), one locked room worth more than its key costs.
D12 "What happened here": every POI gets one staged scene told by props alone, never anonymous dressing
   (Smith and Worch, GDC). Some must be easy to miss.
D13 The world talks: birds burst up when someone walks near, dogs bark far off, distant gunfire from
   faction fights the player didn't start, smoke from camps. Sound is how players find each other.
D14 Loadout picks the route: every zone has a rifle ridge, a close-quarters interior and a quiet overgrown
   path, so different kits play the same zone differently.
D15 Goals send players places: list which POIs hold wanderer fetch items, quest items and schematics.
SPAWNS [all tune, all in Config]
D16 Loot tiers: T1 quiet edges, T2 ordinary POIs, T3 hotspots and the boss lair (T4 is the Contested Zone
   only). Night adds the approved better-rarity chance (SHEET: WORLD AND NIGHT).
D17 Restock (DayZ-style, no raid timer here): per container group a target count, refill when below,
   cooldown T1 10-15 min, T2 15-20, T3 20-30, rare hero items 45-60 min per server. Never restock while a
   player is within 180 studs or can see it.
D18 Human AI by day: 2-4 camps of 2-5 at fixed spots (fires, cots, a lookout), 1-2 patrols walking between
   camps; a wiped camp refills after 10-15 min out of view. Mutants at night: 3-6 packs, more in T3. Any
   enemy spawns at least 300 studs from every player and out of every player's sight (STALKER 2 spawned
   inside sight range and it felt unfair). Factions move between camps when nobody is near, so the zone
   has changed when you come back (STALKER's A-Life).
D19 Boss: always in its lair; respawns 30-45 min after death (owner, 2026-12-23).
D20 Players: plan for about one party per 1,800 x 1,800 studs. Arrival (owner, 2026-12-23): the train
   opens its doors on the side away from the most exposed overlook, after a short wait at the platform
   (5-10 s [tune]) so campers can't time the doors. No raid timer and one main halt per zone stay.
D20a Freight siding (owner, 2026-12-23): every zone also gets one rarely used freight siding, the quiet way
   home: a slow freight train stops every 20-30 min [tune] for 20-30 s, far from the main halt and the
   hotspots, no settler lamp, a bare buffer stop and a wagon to climb into. Still a train, announced the
   same way. Place it where DESIGN FOR THIS ZONE says.
D20b Zone events (owner, 2026-12-23): two, run by the server, never both at once in one zone [tune]:
   RADIATION STORM: 10-20 min, 2-4 times per server day; green-brown sky, wind, thunder that covers
   footsteps, radiation rising outdoors, mutant packs may come out in it [tune], one storm-only collectible; halts
   keep running. Mark shelters (cellars, halls, tunnels) per zone. FACTION CONVOY: every 30-45 min one
   faction moves 2-4 vehicles or carts with 6-10 guards along a set route through the zone, one cargo
   vehicle carrying T3 loot; players hear it coming 30-60 s ahead and can ambush it, follow it or hide.
   Build the route and its ambush spots (2-3 with cover both sides) per zone.
LEVEL DESIGN
D21 Fights are loops: no room with one way in unless it's a marked hard point. Interiors narrow (fight to
   the front), exteriors give flanks. Low cover and high cover alternate every 20-40 studs on any route a
   fight can take.
D22 Reveal: approach every POI facing it; one threat or prize visible, the next hidden.
D23 Readable at a glance with the art direction's 10% highlights: doors framed, ladders and climbs lit,
   containers placed in light.
D24 Night: many soft, low, warm lights along main routes and at camps rather than a few bright ones
   (Tarkov Terminal); the halt lamp is the warmest.
D25 Telemetry: log positions, deaths, container opens, PvP and PvE damage and train boardings to a server
   log so heatmaps can be drawn after playtests (ARC tunes from these).
THE LOOK (Tarkov's lived-in grey Russian place plus ARC's rolling green land dotted with wrecks, inside
SHEET: ART DIRECTION, no saturation change): vibrant means ALIVE AND FULL (below), not brighter colour.
Green five-year growth over everything, golden hours, weather, warm lights at night, colour accents on
signs, murals, pipes and boxes, buildings and wrecks sunk into the ground as if they belong there.
Concept the zone's mood in 3 frames (day, golden hour, night) before sculpting.
ALIVE AND FULL (owner, 2026-12-23: "When I said vibrant I meant the world should feel alive, not bleak and
empty filled with nothing. When I look at our game pre over world pass I see nothing that would hook me
in"). EMPTINESS IS A FAILURE. Tarkov's buildings are "littered with individual items of debris", "gutted
shelves", "boxes everywhere"; ARC's skies are "filled with flying ARC drones that relentlessly patrol key
thoroughfares", players carry "more loot than you can carry after 10 minutes", and drawers, cupboards and
nightstands all pay off. Do the same here. All numbers [tune]:
F1 HOOK ON ARRIVAL: within 30-60 s of stepping off the train the player sees the flag, one thing happening
   (smoke from a camp, a faction patrol crossing, a lit window, birds over a body, a wreck burning) and one
   lootable spot within 360 studs of the halt. Each zone's hook is in DESIGN FOR THIS ZONE.
F2 SOMETHING EVERY MINUTE: on any route, every 60-90 s of jogging something happens: a sound cue (shots far
   off, a dog, a door banging, a radio), an animal, an AI patrol seen at a distance, a body to loot, a
   scene. A fight or a choice to avoid one (AI) every 2-4 min; a sign of another player (shots, an open
   door, a fresh body) every 5-10 min. Loot fills a pack in about 10-15 min in T2 ground.
F3 ENTERABLE AND WORTH IT: at least 2 in 3 buildings on main routes can be entered (Tarkov's Customs rework
   opened closed buildings); every enterable building has at least one reason to go in: a container, a
   staged scene, a view, a shortcut or a stash. Sealed buildings show why (boarded, burned, collapsed).
F4 ROOM DENSITY: every enterable room 15-40 props in three scales: 1-2 hero pieces (a stove, a bed, a
   workbench), 4-8 mid (chairs, shelves, boxes, a TV), 10-30 small (tins, bottles, papers, clothes, shoes,
   tools, photos); 1-3 searchable containers per room; corridors and stairwells 5-10 props. Clutter has
   a cause (ransacked drawers pulled out, a fallen shelf, belongings packed and left) and never sits in
   even rows. Mix scales: a room of only small bits reads as empty.
F5 STREETS: something to read every 30-60 studs of street (a car, a barricade, a bench, a pile of bags, a
   sign, a cart); 3-6 wrecked or abandoned vehicles per 360 studs of road, a third of them searchable.
F6 SURVIVORS WERE HERE: at least 2 signs per POI and 1 per 360 studs of route: chalk and paint marks
   (arrows to water, "mines", "no one left", faction tags), barricades, old camps with cold fires, notes,
   graves, laundry lines, a door with names, a trade post. Each faction has its own marks and camp style.
F7 FACTION LIFE YOU CAN WATCH OR AMBUSH: every camp shows activity (cooking at a fire drum, sleeping, mending,
   a sentry, card games, a radio playing; static poses or existing clips, no new animation), visible from
   cover 120-200 studs away so players can scout,
   sneak past or attack. Patrols walk from where they live to their posts (Arkane: guards go "from where
   they live or drink to where they're posted"), never standing in empty fields.
F8 MOVING THINGS: at least 3 moving things in view outdoors by day (birds, crows on wires, laundry, smoke,
   a swinging sign, leaves, a flapping tarp, insects at dusk), 2 at night (fire light, mutant eyes, a
   flickering lamp, mist). Harmless day animals (crows, pigeons, stray cats, deer and boar at forest edges)
   tell the player nobody is near; when they bolt, someone is.
F9 SOUND BEDS: each sector has its own ambience (wind in wires, water, creaking metal, a far radio, dogs) and
   2-4 one-off sounds a minute; no silent stretch longer than 20 s (still no music).
F10 Keep it fast: density comes from reusable sculpted props (Tarkov reuses every prop it can), shared
   MeshIds and SurfaceAppearances, small clutter streamed out past 150-250 studs. Smooth 60 fps on a
   mid-range PC still holds.
SHARED PASS
- References opened and one line each on what you copied; growth, terrain, pacing, halt and arena rules
  above all met (screenshots from 8 grid spots, a recorded 1,500-stud walk, a top-down map with loot
  circles); smooth 60 fps on a mid-range PC at the densest spot and in the arena.
- DESIGN RESEARCH met: blockout top-down and walk shown at the test piece; a map marking sectors,
  crossings, hotspots (T3), T1 edges, megastructure, 3+ approaches per major POI, the high point, the
  underground link, every lane over 400 studs and why; a list of each POI's theme, hero containers,
  hidden stash, heard cache, locked room and staged scene; spawn and restock numbers in Config; a
  night capture of route lights; the telemetry log written in a test run.
- EMPTY-WALK TEST (fails the zone): a recorded 5-minute jog from the halt along the main route and one side
  route, with a timestamped list of what happened. Fails if: the first 60 s from the train shows no hook;
  any 60 s passes with nothing to search, nothing moving in view and no sound cue; any enterable room has
  under 15 props or nothing worth going in for; any camp shows nobody doing anything. Print props per room
  for 10 sample rooms and the count of moving things in 6 screenshots.

THIS ZONE
What it is: the slice area: houses, log terraces, dachas, a garage cooperative, yellow gas pipes. Reuse
SHEET: LOG TERRACE HOUSE, GARAGE ROW, YARD SET AND YELLOW GAS PIPE and IZBA. This adds the zone around them.
References first (save to docs/references/zones/suburbs/ with sources.md; open every "page read" link and at
least 2 of the others; write one line per reference on what you copied):
- https://nemoskva.net/en/2024/10/15/garazh/ (page read): a cooperative is a long grid of 2-3 row types,
  metal and brick mixed, one workshop row, often by a railway or ravine.
- https://www.new-east-archive.org/articles/show/2931/russia-sheds-garages-urbanism (page read): from
  above the cooperative is one grey roof field with holes, 1990s steel doors, burned roofs.
- https://www.gw2ru.com/history/1084-soviet-russian-garage-culture (page read): every open garage has an
  inspection pit (a fall hazard and a loot spot).
- https://petapixel.com/2023/09/22/photographer-preserves-the-colorful-charm-of-russian-dacha-cottages
  (page read): dachas are the one place for pale paint (faded pink and yellow), near grey.
- https://commons.wikimedia.org/wiki/Category:Garages_built_in_the_Soviet_Union : row and door details.
Ground and growth: yards and old vegetable beds = meadow 3-6.5 studs (tallest on old beds: nettle,
burdock). Fruit trees are pre-disaster, full size. Young birch and box elder 2-9 studs along fence lines
only. Dirt lanes = two Trampled ruts with a grass strip. Garage alleys = cracked asphalt or slag with
weed lines, oil stains at doors, puddles at low doors. A 1-2-stud bare strip under every gas pipe run,
posts rusted at the foot.
Light and weather: the warmest outdoor zone. Low sun through birch and fruit trees, smoke from one or
two squatter chimneys, morning mist in the lanes, wet lanes dark and glossy.
Landmarks (each 400-900 studs from the next, each visible from at least one other):
- L1 The collective farm water tower, brick or a steel tank on a lattice, 70-90 studs. The flag.
- L2 The garage cooperative, 6-10 rows, one row burned. Its walkable roof field is the vantage.
- L3 A wooden chapel with a leaning onion dome.
- L4 The gas regulating point: a yellow box on legs where all the pipes meet, hissing.
- L5 A dacha gate with a painted name arch.
Halt: "the dacha platform": 3.9-stud commuter platform on an embankment at the dacha edge, no roof, a
rusted steel shelter, planks over the rails to the dacha lane, km post. Train: armoured 81-717 metro cars pushed by a diesel shunter (owner may change).
Boss arena: the cooperative's central alley at night, 240 x 80 studs between two rows, a cross alley at
each third (three entries). Roofs walkable by ladders and a stacked-tyre climb (height for the player,
not the boss). Pits are hazards, one burned garage is a gap. A dropped truck halfway splits the gunline
into two 120-stud lanes. Tool: a car on a jack the player can drop, gas bottles that
burn. Midpoint: the burning bottles set one garage row alight. Boss: a scavenger leader running a chop
shop, or a mutated human nesting in a sealed garage (pick one in the design note). Why there: the whole
suburb's loot was hoarded in the garages.
DESIGN FOR THIS ZONE (applies DESIGN RESEARCH above; all [tune])
- Real place to trace: an aerial view of a chastny sektor edge with a garage cooperative by a railway
  (search "гаражный кооператив вид сверху" and "частный сектор вид сверху"); keep the lane grid and plot sizes.
- Sectors: dacha plots / log-house lanes / garage cooperative / farm edge, split by the rail embankment
  (crossings: the halt planks, one culvert, one level crossing) and a ravine with a footbridge.
- Megastructure: the garage cooperative (rows as corridors, 6+ alley entries, roofs as a second floor,
  pits as a lower floor). HOTSPOT T3: its burned row and the boss alley. Second hotspot: the gas
  regulating point crossing. Quiet T1 edge: the dacha plots (food, tools, clothes, junk for fetch quests).
- Rifle ridge: the water tower and the embankment. Close quarters: garage interiors and log-house rooms.
  Quiet path: the overgrown old vegetable beds and fence lines.
- Underground: house cellars and the garage inspection pits; one culvert under the embankment.
- Loot themes: dachas = food, seeds, tools, clothes; garages = car parts, fuel, weapon parts, hoarded stashes
  (hero containers: a locked workshop safe, a toolbox in a pit, a car boot); chapel = candles, icons,
  collectibles; gas point = filters, gauges.
- Staged scenes: a family's packed car never driven off; a garage turned into a last stand with a mattress
  and tins; a dacha table still laid. The heard cache: a radio hissing in a sealed garage.
- Halt: overlooked by the embankment, so give the platform cover on both sides and no garage roof with a
  clear view of the doors inside 150 studs.
- HOOK ON ARRIVAL (F1): Smoke from a scavenger camp in the garage cooperative and crows lifting off the water tower; a half-looted car with its boot open at the foot of the embankment, 60 studs from the doors.
- Freight siding (D20a): behind the garage cooperative on the cooperative's own spur, the far side of the zone from the dacha platform.
- Events (D20b): Convoy route: the dirt lane from the farm edge, past the gas point, into the cooperative. Storm shelter: garages and cellars.
Test piece: the water tower flag plus one lane of houses that ends at the garage cooperative entrance.
STOP for the owner's yes, then the rest.
PASS (print evidence for each):
- Cooperative of 6+ rows, metal and brick mixed, one row burned, roof field walkable.
- Every open garage has an inspection pit.
- Dachas in faded pale colours inside ART DIRECTION's limit. Bare strip under every gas pipe.
- Water tower flag 70-90 studs.
- plus every line of SHARED PASS above.
STOP with the report the queue rules ask for.

## Trains in this zone (owner, 2026-12-23)

- Trains are the only way in and out. The one-map plan (job W0) isn't written yet, so the neighbours come from
  `Config/Areas.luau`: South-east to the east, North to the north. Change `SuburbsZone.RAIL_EXITS` if that plan differs.
- The track leaves at the east edge for the South-east and at the west edge for the North. The freight spur leaves the
  track behind the cooperative, crosses the ravine on its own bridge and runs north out of the zone.
- The halt takes two 81-717 cars, pushed by a diesel shunter. The doors open on the south side, away from the water
  tower; the nearest garage roof is 355 studs from them.
- The freight siding is the quiet way home. Its goods wagon stands beside the line, not on it.
- Not built in this job: the map picker, the ride, the timetable, the horn and the on-screen line.
