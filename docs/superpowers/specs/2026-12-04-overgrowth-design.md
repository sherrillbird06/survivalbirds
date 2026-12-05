# Overgrowth: the overworld grown over (part 1 of the fullness pass)

## Why

The owner (2026-12-04): the overworld is barren, "not enough forestation or things to make the
game feel full". The fullness and target-look references (`docs/references/2026-12-04-fullness/`,
`2026-12-04-target-look/`) all put growth near, mid and far: grass over the whole carriageway with
vans sunk in it, trees between towers and along the roads, ivy and bushes at building feet. The
owner handed over the design ("do whatever you think is best"); these are my calls.

What's there now (release 28, the baked North, 14,000 x 6,000 studs): 82 cars (one sedan model),
39 poles, about 1,100 weed clumps, no trees in the Financial district. Roads and city streets are
clean asphalt. Plants only grow on terrain: Fill's weeds round props, and the client's ground
cover (FoliageController) on Grass, LeafyGrass and Mud.

## Goals

1. **Roads grown over** like fullness ref 1: grass, weeds and low bushes in patches across the
   carriageway and in strips at the kerbs, more of it in the wild districts than downtown.
2. **Forestation**: trees along road verges and in open lots in every district, saplings and
   bushes where they break through, so a street view has trees near, mid and far (target refs 1-3).
3. No frame-rate loss a player can feel, and no server memory problem.

Non-goals (part 2, its own design after this ships): new vehicle models (van, taxi, pickup, box
truck), gas stations. Not here either: building ivy, interiors.

Anti-goals: flat alpha-card plants standing alone (the crossed-card ground-cover clumps are the
accepted exception), plants inside buildings, on roofs or in water, a road so choked a player
can't see the way, anything that blocks movement.

## Approaches considered

- **Terrain grass over the asphalt** (tried in a spike on the North's valley road): the engine's
  grass decoration on a thin terrain layer reads as a flat green carpet, not knee-high grass, and
  the 4-stud voxels round off the kerbs. Rejected.
- **Bake plant clumps into the map** (Fill): looks right up close, but at the density of ref 1 the
  North's 5.9M square studs of road would need over 100,000 clumps on the server. Rejected.
- **Grow the road plants on the client** (chosen): FoliageController already fills 24-stud cells
  round the camera with ground cover, deterministic per cell so every player sees the same plants,
  recycled as you move. Extend it to road and sidewalk parts with its own mask and plant list.
  Dense where the player is, free on the server. Trees can't work this way (they must be seen far
  off), so trees are baked by Fill, which already places everything else on the surface.

## Design

### Road growth (client)
- `Config/Foliage` gets the road layer: which part names count as road (`Road`, `ValleyRoad`,
  `DamRoad`, `Sidewalk`), how much each district style's roads are grown over (`ROAD_GROWTH`,
  Forest most, Contested and Financial least), and a road biome: Groundcover's GrassTall, Grass,
  Wildflowers, Yarrow and Undershrub with the Flora kit's Tussock, TussockDry, Meadow, Foxtail,
  Dock, Nettle and BushLow. A biome entry names its kit (Groundcover by default).
- A pure `Util/RoadGrowth.cover(growth, x, z, edge)` gives the chance a sample on a road grows: two
  noise octaves make patches across the carriageway, `edge` (0 on the crown, 1 at the kerb) pushes
  growth to the sides. Deterministic, 0..1, zero when `growth` is 0.
- FoliageController: a sample that hits a road part asks `Map.districtAt` for the style, works out
  `edge` from the part's own frame, and grows a road-biome plant if the roll beats the cover.

### Trees (baked, server)
- `Config/Fill` styles get `trees`: spacing along road verges (none for districts with no verges),
  open-lot trees per district, and the kinds (Wild kit birch, oak, spruce and snags; Flora sapling
  and bushes), scales chosen so the 80-stud oaks stand 35-55.
- Fill plants verge trees on open terrain 6-14 studs outside a road's edge, staggered side to side,
  and lot trees on open terrain anywhere in the district, each with a few weeds at its foot. They
  use Fill's existing checks: not on roads, in water, on reserved sites or the benchmark street,
  not inside anything. Trees in the Forest style skip the forest itself (WildSection has its own).

### Budget and checks
- Road growth adds at most 40 plants a cell (`perCell`), inside the controller's existing radius.
- Trees: at most 2,500 a surface area. Measured: instance count after the bake, server memory,
  and client frame time on a street before and after (Studio in front, same viewpoint).
- Specs: `RoadGrowth` (bounds, determinism, kerbs over crown, wild over downtown) and the tree
  spacing helper.

## Release
0.20.0: every surface area is rebaked (Fill changed), the Hub synced; patch note and changelog.

## Left to the builder
Exact noise scales and weights (tune against captures beside fullness ref 1 in the game's
lighting); which tree kinds per style.
