# Suburbs house drawing cost (job 2, part 2) Implementation Plan

> **For agentic workers:** executed inline (owner's instruction: this one job, then stop for approval).

**Goal:** Cut the draw calls the Suburbs houses cost, without changing any house's layout, stairs,
doorways, floors, reach or its look from the street up close.

**Architecture:** The bake tags every Suburbs house (`Build.tagHouses`, area set `Build.INTERIORS`).
A client controller (`InteriorController`) hides each tagged house's furniture meshes (by
LocalTransparencyModifier, never reparenting, so streaming is untouched) while the camera is more
than `HIDE` studs from it, and shows them again inside `SHOW` studs. Names and distances are in
`Config/HouseInteriors`; the hysteresis is pure logic in `Util/HouseInteriors`.

**Tech Stack:** Luau strict, Rojo, Studio MCP (bake, Play, RenderBreakdown, MicroProfiler).

**Spec:** CLAUDE.md "Performance budget"; docs/reference-pack.md "SHEET: JOB 2" and "Quality bar
research: Performance and optimization" (findings 13-16, 21-24).

## Global Constraints

- Suburbs only: the tag is set only when `Build.INTERIORS[area]`; North and SouthEast bake the same.
- No layout, collider, stair, doorway, floor or loot-spot change. Colliders untouched.
- Measure in Play with job 2's harness (spots A-D, the 12 capture spots, Q10 and Q1).
- Draw calls 500 aim / 1,000 limit; triangles 500k aim / 1M limit; frame 16.7 ms.

## What the measurement found (Driveways, Q10, client-only paired tests, before any change)

| Removed on the client | Draws | Triangles |
|---|---|---|
| nothing (base) | 1,873 | 3,927k |
| every House model (shell + yard) | 804 (-1,069) | 1,959k (-1,968k) |
| house shell meshes (40 a house) | 977 (-896) | 3,298k (-629k) |
| furniture + room meshes | 1,441 (-432) | 3,824k (-103k) |
| yard dressing inside House models | 1,726 (-147) | 2,916k (-1,011k) |
| 7,082 invisible colliders | 1,873 (0) | 3,927k (0) |

- Draw calls go per house kind x mesh name in view (about 23 for each name at Driveways), not per
  house: copies already instance. 21 kinds x 40 names is the floor without new art.
- Room, wall, floor, ceiling and PaintWhite meshes can't go: windows and doors go see-through.
- The 16 furniture names (build_town.py furniture builders) are interior-only: the house fronts
  are unchanged with them hidden (capture checked at 46 studs).
- SLIM only draws stand-ins for models already streamed out: no help to the 128-160 houses the
  client holds, and it needs a published Team Create place to test.

## Task 1: Range logic and names (TDD)

**Files:** Create `src/shared/Config/HouseInteriors.luau`, `src/shared/Util/HouseInteriors.luau`,
`src/server/Tests/HouseInteriors.spec.luau`.

- `Config.TAG = "TownHouse"`, `Config.NAMES` (the 16 names), `Config.SHOW = 100`,
  `Config.HIDE = 120`, `Config.CHECK = 0.25` (seconds between sweeps).
- `Util.visible(distance: number, shown: boolean): boolean`: shown stays true to HIDE, hidden
  stays false until SHOW.
- `Util.parts(house: Instance): { BasePart }`: the house's direct MeshPart children named in NAMES.
- Spec: visible at 0, 100, 119 (shown) and false at 121; hidden at 101 stays hidden, 99 shows;
  parts() picks Furn and Mattress, skips Render, Room, a nested yard part, a non-MeshPart.

## Task 2: Bake tag (TDD)

**Files:** Modify `src/server/Services/MapService/Build.luau`; spec in the same spec file.

- `Build.INTERIORS = { Suburbs = true }`; `Build.tagHouses(root: Instance): number` tags every
  Model named "House" carrying a `Kind` attribute; called after the Whole step when
  `Build.INTERIORS[area]`.
- Spec: two houses tagged, a "House" without Kind and a yard Model untouched; Suburbs only.

## Task 3: Client controller

**Files:** Create `src/client/Controllers/InteriorController.luau`.

- Tracks tagged houses (GetTagged + added/removed signals; streamed-out houses dropped).
- Every CHECK seconds (Heartbeat accumulator, `AG_Interiors` label) sets each house's furniture
  LocalTransparencyModifier from `Util.visible(camera distance, shown)`; writes only on change.

## Task 4: Rebake, measure, review, commit

- [x] check.sh, sourcemap, specs (run_specs, Map.AREA = "Hub") incl. HouseReach and the new spec.
- [x] Rebake the Suburbs from this branch; same harness and order as the baseline; before/after table.
- [x] Capture HouseFront and B before/after (look up close unchanged).
- [x] roblox-reviewer, verification-before-completion; one commit on world/overgrowth, no push.

## Review Focus

- A house that streams out while hidden comes back drawn correctly (fresh parts, re-evaluated).
- Standing inside a house or at its window (spot B): its own furniture always drawn.
- Teleport or respawn: near houses show within one sweep (0.25 s).
- Ruins (interiors open to the street) and the job-1 terrace: nothing missing inside 100 studs.
- North and SouthEast: no tag, controller idle.

## Results (2026-12-17, ON BATTERY, Studio Play, build/job3_Suburbs.rbxl opened fresh)

The laptop was on battery for every run, so frame times are noisy. Before and after were
measured as pairs in one session: at each spot the fix was switched off on the client (tags
removed, all furniture drawn, which is exactly job 2's drawing; before draws match job 2's
baseline: A 898 vs 899, B 1,010, C 1,532) and on, alternating which came first. Columns: CPU /
GPU / worst frame ms, draw calls, triangles.

| Spot | Before Q10 | After Q10 | Before Q1 | After Q1 |
|---|---|---|---|---|
| A street | 8.28/10.47/43.09, 898, 1363k | 11.88/10.84/40.42, 817, 1341k | 6.79/9.30/36.98, 602, 1254k | 6.49/9.32/37.12, 539, 1231k |
| B upstairs | 9.08/10.64/42.57, 1010, 1621k | 9.14/10.61/38.09, 884, 1579k | 5.85/7.21/37.23, 327, 538k | 7.94/7.05/37.07, 304, 530k |
| C Junction | 11.20/11.52/36.72, 1532, 2727k | 10.44/11.24/40.70, 1313, 2645k | 9.17/9.75/37.91, 813, 2069k | 9.65/9.27/42.42, 707, 2013k |
| D walk (p95) | 14.08/12.42/47.33 (33.74) | 13.28/12.36/69.69 (33.18) | 8.82/9.59/48.61 (17.90) | 8.37/9.14/39.40 (17.37) |
| 1 Suburbs | 17.78/16.38/49.91, 1953, 3792k | 21.78/17.02/44.75, 1628, 3652k | 6.73/8.20/20.23, 766, 1677k | 6.67/8.34/28.57, 656, 1613k |
| 2 EmptyBlockA | 20.74/15.90/48.44, 1835, 4199k | 15.83/15.50/46.23, 1506, 4046k | 6.51/7.83/19.36, 737, 1693k | 6.96/7.86/62.04, 623, 1650k |
| 3 EmptyBlockB | 19.79/15.94/47.89, 1599, 3762k | 12.96/13.74/40.04, 1315, 3624k | 7.54/8.50/38.36, 840, 1877k | 7.63/8.92/51.46, 700, 1819k |
| 4 EmptyBlockC | 22.91/18.99/61.17, 1934, 4563k | 21.07/17.40/47.72, 1615, 4421k | 7.27/8.71/26.22, 808, 1891k | 9.17/9.19/38.11, 734, 1850k |
| 5 RoadAlong | 28.31/22.81/59.43, 2328, 5893k | 24.97/20.88/68.49, 1927, 5667k | 9.16/10.00/41.01, 991, 2619k | 6.66/9.43/21.21, 825, 2528k |
| 6 HouseFront | 11.52/11.17/41.47, 1262, 2145k | 9.75/10.61/42.19, 1123, 2083k | 9.45/8.69/39.49, 762, 1507k | 8.18/8.68/39.96, 675, 1469k |
| 7 Junction | 21.73/17.99/51.99, 2095, 5771k | 25.49/19.91/52.96, 1788, 5564k | 7.50/9.23/22.15, 861, 2379k | 7.38/9.06/24.97, 729, 2313k |
| 8 BorderEast | 7.58/10.66/29.48, 1516, 2772k | 11.09/11.49/39.25, 1271, 2685k | 6.26/8.86/34.63, 723, 1461k | 6.79/8.81/36.89, 605, 1421k |
| 9 BackFences | 19.78/15.21/40.20, 1829, 4259k | 20.80/15.56/39.99, 1552, 4116k | 7.94/9.24/37.00, 852, 1798k | 7.74/9.27/35.18, 756, 1900k |
| 10 CrossStreet | 12.08/12.98/40.09, 1507, 3203k | 12.46/13.27/40.96, 1300, 3114k | 7.13/9.08/20.58, 757, 1724k | 8.41/9.23/39.72, 656, 1680k |
| 11 NorthEdge | 9.12/12.11/30.25, 1146, 1798k | 7.43/12.13/22.50, 996, 1744k | 7.00/9.12/25.57, 604, 1125k | 6.74/8.94/22.13, 532, 1097k |
| 12 Driveways | 18.41/15.78/57.13, 1871, 3921k | 18.37/15.31/42.04, 1597, 3798k | 8.10/10.63/34.39, 976, 2474k | 8.01/10.78/27.80, 833, 2412k |

- Draw calls at Q10, 15 fixed spots: 24,315 -> 20,632 (-15%); every spot dropped (-81 to -401).
- Mean Q10 CPU 15.89 -> 15.56 ms, GPU 14.57 -> 14.37 ms: inside battery noise (single spots
  swing 3-7 ms either way between runs). Not shown to cut frame time on its own.
- Client instances unchanged (38k-85k by spot); server Map instances unchanged (702,466).
- Functional check at HouseFront after a teleport: 6 houses within 100 studs all drawn, 117 past
  120 all hidden, 0 wrong. specs 336/0, check.sh passed.

## Review (roblox-reviewer) and what changed

- High, fixed: LocalTransparencyModifier is local and a streamed-out house comes back as the same
  instance, so a house hidden before it streamed out kept invisible furniture when the player
  returned next to it. `track` now always sets the state and `drop` draws the furniture again.
  Checked in Play: a house 42 studs away was hidden from 400 studs, streamed out, came back as the
  same instance with its furniture drawn.
- Low, fixed: a camera jump of 50+ studs in one frame (teleport, respawn) checks at once; house
  positions are cached at track time instead of GetPivot every sweep.
- Low, not changed: module-lifetime connections without a cleanup object, as GlassController does.
- Fresh before commit: check.sh "All checks passed"; specs 336 passed, 0 failed.
