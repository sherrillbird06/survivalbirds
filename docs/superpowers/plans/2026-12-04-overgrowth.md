# Overgrowth Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Roads grown over with grass and weeds round every player, and trees baked along road verges and in open lots, so the overworld reads full like the owner's references.

**Architecture:** Road growth is a new layer in the client's FoliageController (deterministic cells round the camera), masked by a pure `Util/RoadGrowth`. Trees are baked by `MapService/Fill` from per-style `trees` config, placed with Fill's existing ground checks.

**Tech Stack:** Luau (strict), Rojo, Studio MCP (sync, specs, bake, Play captures).

**Spec:** `docs/superpowers/specs/2026-12-04-overgrowth-design.md`

## Global Constraints

- Plants never collide (kit pieces are CanCollide false); nothing grows inside buildings, on roofs or in water.
- Road layer at most 40 plants a cell; trees at most 2,500 per surface area.
- No new models: Groundcover, Flora and Wild kits only.
- `--!strict`, config in `src/shared/Config`, `scripts/check.sh` passes, specs green.
- Release 0.20.0 rebakes North, Suburbs and South-east (Fill changed) and syncs the Hub.

## Review Focus

- A road part that's tilted (DamRoad on the dam, ramps): `edge` must still be 0..1 from the part's own frame.
- A sample hitting a part named `Road` inside a building's interior or the Undercroft: the Hub has no surface districts, so `districtAt` is nil and nothing grows.
- Cells straddling a road and terrain: the terrain biome cap and the road cap are counted separately, so a verge cell doesn't starve its road half.
- Verge trees on a road's end near a district border: `spot()`'s reserved and water checks still apply.
- A district whose style has no `trees`: Fill skips it without error.

---

### Task 1: RoadGrowth

**Files:** Create `src/shared/Util/RoadGrowth.luau`; Test `src/server/Tests/RoadGrowth.spec.luau`

**Produces:**
- `RoadGrowth.cover(growth: number, x: number, z: number, edge: number): number` (0..1, deterministic, 0 when growth <= 0)
- `RoadGrowth.edge(frame: CFrame, size: Vector3, point: Vector3): number` (0 on the long axis, 1 at a long side, clamped)
- `RoadGrowth.vergeTrees(length: number, spacing: number, rng: Random): { { along: number, side: number, out: number } }` (along in -length/2..length/2, side ±1 alternating with a 1-in-4 repeat, out 6..14, same-side gaps >= 0.7 x spacing)

- [ ] Step 1: Write specs: "cover stays within 0..1 and repeats" (grid of samples, two calls equal); "nothing grows where growth is 0"; "kerbs grow more than the crown" (mean over a 200x200 grid, edge 1 vs 0, difference > 0.15); "wild roads grow more than downtown" (growth 0.85 vs 0.4, difference > 0.2); "edge reads the part's own frame" (size (24,0.6,200) at yaw 0 and 90°: centre 0, a point 12 across 1, 30 across clamps to 1); "verge trees keep their spacing and sides" (length 1000, spacing 60).
- [ ] Step 2: Sync, run specs: the new ones fail (module missing).
- [ ] Step 3: Implement. Cover: `patch = noise(x/46, z/46, 0.37)*0.8 + noise(x/11, z/11, 0.81)*0.35 + edge*0.45`, result `clamp((patch + growth*1.4 - 0.75) * 1.6, 0, 1)`, 0 when growth <= 0.
- [ ] Step 4: Specs pass; `bash scripts/check.sh` passes.
- [ ] Step 5: Commit "RoadGrowth: where a road's grown over".

### Task 2: The road layer in FoliageController

**Files:** Modify `src/shared/Config/Foliage.luau`, `src/client/Controllers/FoliageController.luau`; Test `src/server/Tests/RoadGrowth.spec.luau` (config checks)

**Consumes:** `RoadGrowth.cover`, `RoadGrowth.edge`, `Map.districtAt`.
**Produces:** `Foliage.ROAD_PARTS: { [string]: true }`, `Foliage.ROAD_GROWTH: { [style]: number }`, `Foliage.ROAD: Biome`; `Entry.kit: string?` ("Groundcover" when nil).

- [ ] Step 1: Specs: "every ROAD_GROWTH style is a district style" (each key appears as some `Map.DISTRICTS[i].style`), "the road biome keeps to the cap" (`ROAD.perCell <= 40`, every entry's kit is Groundcover or Flora).
- [ ] Step 2: Run: fail (fields missing).
- [ ] Step 3: Config: ROAD_PARTS Road, ValleyRoad, DamRoad, Sidewalk; ROAD_GROWTH Forest 0.85, Suburbs 0.7, Reservoir 0.6, RailYard 0.55, Hospital 0.5, Industrial 0.45, Downtown 0.45, Port 0.4, Financial 0.4, Contested 0.3; ROAD = biome(36, GrassTall 6, Grass 5, Tussock 3, Meadow 2, TussockDry 2, Wildflowers 2, Foxtail 2, Dock 1, Nettle 1, Yarrow 1, Undershrub 1, BushLow 0.6). Controller: kits by name (Groundcover, Flora), pools keyed kit/name, a road sample grows if `rng:NextNumber() < cover` and the road count is under ROAD.perCell; the terrain count stays separate. Keep the rng sequence fixed per sample whatever was hit.
- [ ] Step 4: Specs pass, check.sh passes. In Play on a dev North (Task 3 builds it): plants stand on road parts, none inside buildings (a client check counts Groundcover-folder models whose ray-down hits a road part).
- [ ] Step 5: Commit "Roads grown over round the player".

### Task 3: Trees along verges and in lots

**Files:** Modify `src/shared/Config/Fill.luau`, `src/server/Services/MapService/Fill.luau`; Test `src/server/Tests/RoadGrowth.spec.luau` (tree config)

**Consumes:** `RoadGrowth.vergeTrees`; Fill's `spot`, `place`-style cloning, `plant`.
**Produces:** `Style.trees: { verge: number?, lots: number, kinds: { { kit: string, name: string, weight: number, scale: { number } } } }?`

- [ ] Step 1: Spec "tree config stays in budget": per style, verge spacing >= 40 when set, lots <= 600, every kind's kit is Wild or Flora.
- [ ] Step 2: Run: fail.
- [ ] Step 3: Config per style (Forest verge 50, Suburbs verge 60 / lots 160, Reservoir 70 / 120, RailYard 80 / 140, Financial 70 / 220, Downtown 80 / 160, Hospital 70 / 120, Industrial 90 / 140, Port 100 / 80, Contested 90 / 120); kinds: birches, oaks at 0.45-0.65, snags, Sapling, BushA/B, spruces in Forest and Reservoir only. Fill: a `trees` pass after the props: verge trees per road from `vergeTrees`, each through `spot(x, z, 4, OPEN, 30)`; lot trees by up to 6 tries each at random points in the district rect; weeds at each foot; skip WildSection's area for Forest lots. Trees go in a `Trees` folder under Fill.
- [ ] Step 4: Specs and check.sh pass. Bake a dev North (`rojo build -o build/dev_North.rbxl`, fresh Studio, `Map.AREA = "North"`, `bake_map.luau`): count trees (<= 2,500), none whose pivot is over a road part, water or a reserved site (a script check).
- [ ] Step 5: Commit "Trees along the verges and in the lots".

### Task 4: Look and cost

- [ ] Step 1: Play the dev North at a Financial street, the Ridge valley road and a Rail Yard road at 13:00 Clear: captures beside fullness ref 1 and target ref 1; tune ROAD_GROWTH, noise and tree spacing until it reads grown over but walkable.
- [ ] Step 2: Measure render CPU/GPU over 3 s (Studio in front) at a Financial street with the road layer on and off (`Foliage.ROAD.perCell = 0`); server instance count before and after the bake.
- [ ] Step 3: Commit tuning; record the numbers in the changelog entry.

### Task 5: Release 29 (0.20.0)

- [ ] Step 1: `Config/Game` VERSION "0.20.0" and patch note; CHANGELOG; commit.
- [ ] Step 2: `rojo build` release29 files for North, Suburbs, South-east; bake each in a fresh Studio with its `Map.AREA`; check `Map`'s Area attribute; save. Hub: copy release28_Hub, sync, `Map.AREA = "Hub"`, save.
- [ ] Step 3: Publish As each over its place; verify `updateTime`; PROJECT_NOTES; commit "Release 29 (0.20.0) published to all four places".
