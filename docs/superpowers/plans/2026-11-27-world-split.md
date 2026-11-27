# World Split Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split the surface into three area places plus the Undercroft hub, joined by trains and gates, so every server fits under Roblox's ~6 GB cap and the live game can be joined.

**Architecture:** One codebase, four places. `Config/Areas` says which districts, gates and shelter each area has; `Areas.current()` reads the place id (live) or `Map.AREA` (Studio). MapService builds and bakes only the current area; area-scoped services skip what isn't in it. A new `TravelService` groups boarders at the platform or a gate, writes a server-side travel record into the profile and teleports the group with `TeleportService:TeleportAsync`; the arriving server places players from that record, from their logout spot, or at the area's main station. Pure rules (area lookup, arrival, departure grouping, nearest gate, the clock) live in `Util/Travel` with specs.

**Tech Stack:** Luau (strict), Rojo, ProfileStore, TeleportService, Studio MCP, the existing Spec runner.

**Spec:** `docs/superpowers/specs/2026-11-27-world-split-design.md`

## Global Constraints

- Each place's server, idle, measures **at most 3.5 GB** (`Stats:GetTotalMemoryUsageMb()`) in a local `-task StartServer` of its baked release file.
- One universe (10774291668); the root place 108937878322735 becomes the **Undercroft** hub. Area ids: `"Hub"`, `"North"`, `"Suburbs"`, `"SouthEast"`.
- North = Ridge, Reservoir, Financial, RailYard (rect x −7168..7168, z −7168..−1024). Suburbs = Suburbs (x −7168..−3072, z −1024..7168). SouthEast = Downtown, Hospital, Contested, Industrial, Port (x −3072..7168, z −1024..7168).
- Gates: North = Uptown station + hatches at the Rail Yard and by the Radio Tower; Suburbs = Haven station + the Haven hatch; SouthEast = Central, Eastside, Medical stations. The Undercroft stairwell comes out at Haven (Suburbs).
- Death in an area → respawn at that area's shelter in the same server: Suburbs = Haven, SouthEast = Clinic, North = a new shelter at Uptown station.
- Travel is server-authoritative: destination, server and arrival come from the profile's travel record written by the server, never from client TeleportData. Taking a gate or the train is never a combat-log and never sets a logout spot.
- Teleport failures: retry, then tell the player and leave them where they are, unharmed.
- Day/night on real-world time, the same hour in every place.
- Commits: `git -c user.name=sherrillbird06 -c user.email=sherrillbird06@gmail.com commit`, messages ending `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Merging/pushing/publishing only as the owner said (publish to the private "Aftergrowth test" is approved for this work).
- Gate per task: `bash scripts/check.sh` and the Studio specs (`scripts/studio/run_specs.luau` → `tools/spec_result.py`, fresh < 900 s).

## Review Focus

- A group boards the same train: all of them arrive in one server, at the chosen station (Task 4 spec "boarders of one train leave together").
- A teleport that fails mid-way: nobody loses items, the travel record is cleared, and the player can try again (Task 4 playtest + spec "an expired travel record is ignored").
- Quitting on the surface, rejoining: you're sent back to that area at your spot; quitting in the hub keeps you in the hub (Task 1 spec "arrival prefers a fresh travel record, then the logout spot in this area, then the main station").
- Dying in an area: you respawn at that area's shelter in the same server and your pack is where you fell (Task 3 playtest).
- A player joins a friend's area server through Roblox without a travel record: they arrive at that area's main station, not at a stale spot in another area (Task 1 spec "a logout spot in another area is ignored").

---

### Task 1: Areas and the travel rules (pure)

**Files:**
- Create: `src/shared/Config/Areas.luau`, `src/shared/Util/Travel.luau`
- Modify: `src/shared/Config/Map.luau` (add `Map.AREA`), `src/shared/Types.luau` (logout gains `area`; profile gains `travel`)
- Test: `src/server/Tests/Areas.spec.luau`, `src/server/Tests/Travel.spec.luau`

**Interfaces:**
- Produces: `Areas.LIST: { [AreaId]: Area }` with `Area = { id: AreaId, displayName: string, districts: { string }, rect: Map.Rect?, gates: { Gate }, shelter: Vector3?, placeId: number? }`, `Gate = { id: string, kind: "Station" | "Hatch", at: Vector3 }` (station gates take `at` from `Map.METRO.stations`); `Areas.areaAt(position: Vector3): AreaId?` (by district rect); `Areas.contains(area: AreaId, position: Vector3): boolean`; `Areas.current(): AreaId` (Studio → `Map.AREA`; live → by `game.PlaceId`, unknown → `"Hub"`); `Areas.placeIdOf(area: AreaId): number?`.
- Produces: `Travel.arrival(area: AreaId, record: Types.TravelRecord?, logout: Types.Logout?, now: number): { kind: "Gate" | "Logout" | "Main", at: Vector3 }`; `Travel.RECORD_SECONDS = 300`; `Travel.nearestGate(area: AreaId, position: Vector3): Gate?`; `Travel.depart(boarders: { [Player]: AreaId }): { [AreaId]: { Player } }`; `Travel.hourAt(unixTime: number, offsetHours: number): number` (24 h day = 30 real minutes, as WorldClockService today).
- Types: `TravelRecord = { area: AreaId, gate: string?, at: number }`; `Logout = { x: number, y: number, z: number, area: AreaId? }`.

- [ ] **Step 1: Write the failing specs**
  - Areas: `"each district is in exactly one area"` (every `Map.DISTRICTS` id appears once across North/Suburbs/SouthEast); `"areaAt finds the area of a site"` (Haven site → `"Suburbs"`, Clinic → `"SouthEast"`, RadioTower → `"North"`, Vault7 → `"SouthEast"`, Hub.ORIGIN → `"Suburbs"`); `"every area has a gate and a shelter"` (North/Suburbs/SouthEast each ≥1 gate, shelter inside its own rect).
  - Travel: `"arrival prefers a fresh travel record, then the logout spot in this area, then the main station"`; `"an expired travel record is ignored"` (now − at > `RECORD_SECONDS` → not `"Gate"`); `"a logout spot in another area is ignored"` (logout.area `"North"`, arriving `"SouthEast"` → `"Main"`); `"boarders of one train leave together"` (`depart({a=North,b=North,c=Suburbs})` → `{North={a,b}, Suburbs={c}}`); `"the nearest gate is the closest one in the area"`; `"the hour is the same for the same time"` (`hourAt(t,0) == hourAt(t,0)`, advances 24 h per 1800 s).
- [ ] **Step 2: Run** → fail (modules missing).
- [ ] **Step 3: Implement** `Config/Areas` (rects from the Global Constraints; North's hatches at the Rail Yard ~(5000, 0, −3600) and by the Radio Tower ~(−5300, 0, −3900); North shelter ~(−1700, 0, −3300), clear of the Mall; place ids: Hub = 108937878322735, the others `nil` until Task 6) and `Util/Travel`. `Map.AREA = "SouthEast"` (Studio only).
- [ ] **Step 4: Run** specs → pass; `check.sh` passes.
- [ ] **Step 5: Commit** `World split: areas and travel rules`.

### Task 2: Each place builds only its own area (and fits)

**Files:**
- Modify: `src/server/Services/MapService/Build.luau` (`Build.run(area: Areas.AreaId): string`), `Ground.luau` (terrain only within the area rect + margin), `Sites.luau`, `Landmarks.luau` (metro: only the area's station halls; tunnels end in rubble), `Fill.luau`, `WildSection.luau`, `BenchmarkStreet.luau` (only when its area is built), `MapService/init.luau` (bakes carry `Area` attribute; a baked map for another area is not trusted), `scripts/studio/bake_map.luau` (bakes `Map.AREA`; refuses `"Hub"`)
- Create: `src/server/Services/MapService/Edges.luau` (closes an area's inner edges: terrain berms/rubble walls along borders shared with another area)
- Test: `src/server/Tests/Areas.spec.luau` (add)

**Interfaces:**
- Consumes: `Areas.LIST`, `Areas.contains`, `Areas.current()`.
- Produces: `Build.run(area)`; baked `Workspace.Map` with attributes `Baked = true`, `Area = <AreaId>`. Each district gets its own `Random.new(Map.SEED + <district index>)`, so a district looks the same whichever area builds it (builder's call; layouts change once from today's).

- [ ] **Step 1: Spec** `"sites and spawns sort into areas"`: every `Map.SITES` and `Map.SPAWNS` position has an `Areas.areaAt` (nothing falls between areas).
- [ ] **Step 2: Run** → fail if any site is outside; fix data, not the rule.
- [ ] **Step 3: Implement** the per-area build and `Edges`. In the Hub place MapService builds nothing.
- [ ] **Step 4: Measure** each area: `rojo build`, open, `Map.AREA = <area>`, run `bake_map.luau`, save as `build/split_<Area>.rbxl`, copy over `%LOCALAPPDATA%\Roblox\server.rbxl`, `-task StartServer ... -numTestServerPlayersUponStartup 0`, then `Stats:GetTotalMemoryUsageMb()` on the server.
  Expected: North, Suburbs and SouthEast each ≤ 3500 MB. Over → lighten that area only (plants grown on the client, fewer furnished interiors away from sites), re-measure, ledger the ruling.
- [ ] **Step 5: Commit** `World split: each place builds only its area` (record the three measurements in the message).

### Task 3: Area-scoped systems, shelters and the clock

**Files:**
- Modify: `HubService.luau` (builds the Undercroft only in the Hub place; in Suburbs the Haven hatch is a gate, Task 4 wires it), `SessionService.luau` (area places: a SpawnLocation at the area shelter; first spawn placed by `Travel.arrival`), `ApexService.luau` (roosts in the current area), `LeviathanService.luau` (river reaches overlapping the area), `ExtractionService`/`BunkerService`/`NamedEnemyService` (verify they follow the built sites; no change if so), `WorldClockService.luau` (`Travel.hourAt(os.time(), offset)`; `setHour` sets the offset), `Config/Pvp.luau` or zone sites (North shelter is a safe zone)
- Modify: `ExpeditionService.luau` (logout records `area = Areas.current()`; the first spawn uses `Travel.arrival`, replacing the logout block)

**Interfaces:**
- Consumes: `Areas.current()`, `Travel.arrival`, `Travel.hourAt`.

- [ ] **Step 1: Spec** `"the North shelter is safe"` (its position is inside a `PvpConfig.SAFE_ZONES` zone site).
- [ ] **Step 2: Run** → fail; **Step 3: Implement**; **Step 4: Run** → pass, `check.sh`.
- [ ] **Step 5: Playtest** in Studio per area (`Map.AREA` = each): you spawn at the area's main station; die → respawn at the area shelter after `RESPAWN_SECONDS`, pack on the ground where you fell; only that area's roosts, Siltmaw reaches, bosses, extraction pads and Vault 7 exist; `Map.AREA = "Hub"`: the Undercroft only, no surface.
- [ ] **Step 6: Commit** `World split: area-scoped systems, shelters, real-time clock`.

### Task 4: Trains and gates

**Files:**
- Create: `src/server/Services/TravelService.luau`, `src/client/Controllers/TravelController.luau` (platform board, gate countdown, teleport loading screen via `TeleportService:SetTeleportGui`)
- Modify: `src/shared/Net/init.luau` (remotes `Board` {area: AreaId, gate: string?} rate-limited and Guarded; `Departure` state to clients), `HubService.luau` (platform board prompt; stairwell → Suburbs/Haven), `ExpeditionService.luau` (`onLeaving` skips logout and combat-log while `TravelService.isTravelling(player)`), `MainMenuController`/`SessionService.deploy` (in the Hub: a logout spot in an area → travel there instead of spawning)
- Test: `src/server/Tests/Travel.spec.luau` (add)

**Interfaces:**
- Consumes: `Travel.depart`, `Travel.arrival`, `Areas.placeIdOf`, `Types.TravelRecord`.
- Produces: `TravelService.send(players: { Player }, area: AreaId, gate: string?)` (writes `profile.travel = { area, gate, at = os.time() }` for each, marks them travelling, `TeleportAsync(placeId, players, options)`, retries 3× on `TeleportInitFailed`, then clears the record/flag and notifies "THE TRAIN COULDN'T LEAVE"); `TravelService.isTravelling(player): boolean`. Departures: a board/gate group leaves 10 s after its first boarder (builder's call); players who walk off the platform or die drop out. In Studio `send` notifies "WOULD TRAVEL TO <area> · <gate>" and teleports nobody.

- [ ] **Step 1: Specs** `"boarders of one train leave together"` (Task 1's, extended with a player who leaves the platform before departure → not in the group); `"travel is never a combat-log"` (pure helper `Travel.leaveKind(travelling: boolean, inCombat: boolean): "Travel" | "CombatLog" | "Quit"`).
- [ ] **Step 2: Run** → fail; **Step 3: Implement**; **Step 4: Run** → pass, `check.sh`.
- [ ] **Step 5: Playtest** in Studio: board North at the platform → the Studio notice; two players (local 2-player server) board the same area → one departure with both; take a gate in an area → notice; `Board` with an unknown area from the client → rejected.
- [ ] **Step 6: Commit** `World split: trains and gates`.

### Task 5: Pointing the way across areas

**Files:**
- Modify: `src/client/Controllers/QuestController/init.luau` (a target in another area: the waypoint points at `Travel.nearestGate(current, myPosition)`; in the Hub at the platform, labelled with the target's area), `ManhuntController.luau` (city map draws the current area only, when SEASON is on)

- [ ] **Step 1: Spec** `"a target in another area points at a gate"` (pure `Travel.waypoint(current, myPosition, target): (Vector3, string?)`).
- [ ] **Step 2–4:** fail → implement → pass, `check.sh`.
- [ ] **Step 5: Commit** `World split: waypoints across areas`.

### Task 6: Release, live join, docs

**Files:**
- Modify: `src/shared/Config/Areas.luau` (place ids), `docs/PROJECT_NOTES.md` (release steps: four bakes, four publishes, restart servers; where travel lives), `CHANGELOG.md`, `src/shared/Config/Game.luau` (0.14.0 and patch note)

- [ ] **Step 1:** Create the three area places in "Aftergrowth test" (Studio Publish As → "Add as a new place", one per area); record their ids in `Config/Areas`; commit.
- [ ] **Step 2:** `rojo build -o build/release23.rbxl`; bake each area into `build/release23_<Area>.rbxl` (Hub needs no bake); measure each idle server (≤ 3500 MB, Task 2 Step 4).
- [ ] **Step 3:** Publish the Hub file over the root place and each area file over its place; restart all servers in the game.
- [ ] **Step 4: Live test** from this PC (Roblox player): join → Undercroft; board each area; die → shelter; walk back to the pack; take a gate down; quit on the surface and rejoin → same area and spot. Ask the owner to join on console.
- [ ] **Step 5:** Docs, version 0.14.0, commit; final whole-branch review (code-reviewer on the most capable model + roblox reviewer), one fix pass; finish the branch (ask before merging).
