# Suburbs triangle cost (job 2, part 3) Implementation Plan

> **For agentic workers:** executed inline (owner's instruction: this one job, then stop for approval).

**Goal:** Cut the triangles the Suburbs yard dressing and house ivy cost, without changing how the
street looks up close; turn off shadow casting on interior furniture (CLAUDE.md).

**Architecture:** The bake already tags every Suburbs house (`Build.tagHouses`, `Build.INTERIORS`).
The same step now also lightens each house (`Build.lightenHouse`): its foliage meshes (house ivy,
yard bushes, the ivy hedge) get `RenderFidelity.Performance`, as CLAUDE.md asks of foliage, and its
furniture meshes (`Config/HouseInteriors.NAMES`) get `CastShadow = false`, as CLAUDE.md asks of
interior clutter. Names live in `Config/HouseInteriors`. No mesh, layout or collider changes.

**Tech Stack:** Luau strict, Rojo, Studio MCP (sync, specs, Play, RenderBreakdown).

**Spec:** CLAUDE.md "Performance budget" (RenderFidelity Performance for clutter and foliage;
CastShadow off on interior clutter); docs/reference-pack.md "SHEET: JOB 2".

## Global Constraints

- Suburbs only (`Build.INTERIORS`); North and SouthEast bake the same.
- No layout, stair, doorway, collider, floor or loot-spot change; no mesh re-export.
- Measure in Play with job 2's harness (spots A-D, the 12 capture spots, Q10 and Q1), before and
  after back to back at each spot, alternating which goes first.
- Draw calls 500 aim / 1,000 limit; triangles 500k aim / 1M limit; frame 16.7 ms.

## What the measurement found (Driveways, Q10, client paired tests, before any change)

Triangle counts per mesh (EditableMesh faces, whole Suburbs): bush leaves are 2.6k-5.7k a part
(BushA/B/Low Leaf, LeafDark, Twig: 7.5k-10k a bush), house IvyLeaf up to 18,000 and IvyStem up to
10,712 a house, the hedge's ivy 4,326; every other yard mesh is 4-1,944.

| Hidden on the client (Automatic) | Triangles | Draws |
|---|---|---|
| bushes (1,110 parts) | -785k | -9 |
| house ivy (308) | -668k | -53 |
| ivy hedge (204) | -147k | -6 |
| rest of the yard (2,746) | -78k | -121 |

- 88% of the bush and ivy triangles in view are houses past 250 studs (bush <100: 7k, ivy <100: 5k).
- RenderFidelity Performance on bushes, hedge and house ivy, twice: 3,558k -> 2,669k (-889k),
  draws 1,570 -> 1,596. The same on the rest of the yard: -35k more, +38 draws: not taken.
- Foliage inside 250 studs costs the same either way (183k): close-up captures match.

## Review Focus

- Furniture with shadows off still hides and shows by distance (InteriorController untouched).
- A hedge keeps its collider (HedgeCore CanCollide) and every house its colliders and reach.
- North and SouthEast: no Performance, no shadow change.
- A yard model that shares a name with a foliage name outside a house is untouched.

## Task 1: Lighten the houses (TDD)

**Files:** Modify `src/shared/Config/HouseInteriors.luau`, `src/server/Services/MapService/Build.luau`,
`src/server/Tests/HouseInteriors.spec.luau`.

- Config: `FOLIAGE = { IvyLeaf, IvyStem }` (the house's own meshes), `YARD_FOLIAGE = { BushA, BushB,
  BushLow, YardHedge }` (yard models inside the house).
- `Build.lightenHouse(house: Model): (number, number)`: Performance on FOLIAGE meshes and on every
  MeshPart inside a YARD_FOLIAGE child model; CastShadow off on NAMES meshes; returns (foliage,
  furniture) counts. Called by `tagHouses` for each house it tags.
- Spec: a house with IvyLeaf, Furn, Render, a BushA model, a YardShed model: IvyLeaf and the bush
  leaf Performance, Furn shadow off; Render, the shed and Render's shadow untouched; counts (2, 1).

## Task 2: Apply, measure, review, commit

- [x] check.sh, sourcemap, specs (Map.AREA = "Hub") incl. HouseReach: 338 passed, 0 failed.
- [x] Applied `tagHouses` to the baked Suburbs map in job3_Suburbs.rbxl (not saved): 1,977
      houses, 25,189 foliage meshes at Performance, furniture casting shadows 25,610 -> 0.
- [x] Before/after pairs at every spot (client toggles back to the old values), alternating order.
- [x] Captures of the same views before and after (specs/assets/2026-12-17-triangles).
- [ ] check_reach: stopped mid-run on the owner's word. The change writes only RenderFidelity and
      CastShadow (no collider, size, position or CanCollide); HouseReach spec passed.
- [x] roblox-reviewer, verification-before-completion; one commit on world/overgrowth, no push.

## Results (2026-12-17, mains power at 2% charge, Studio Play, job3_Suburbs.rbxl)

Columns: CPU / GPU / worst frame ms, draw calls, triangles. Before = the old values restored on
the client; after = as baked now. Frame times on this laptop swing 3-7 ms run to run: the
triangle and draw-call counts are the reliable numbers.

| Spot | Before Q10 | After Q10 | Before Q1 | After Q1 |
|---|---|---|---|---|
| A street | 6.21/9.26/10.17, 816, 1339k | 6.19/9.12/10.91, 819, 1312k | 5.20/6.12/7.00, 538, 1227k | 5.93/7.12/22.73, 544, 1200k |
| B upstairs | 8.19/9.31/10.99, 886, 1603k | 7.89/8.62/12.59, 892, 1168k | 5.44/3.36/11.41, 305, 531k | 5.43/3.70/7.83, 305, 531k |
| C Junction | 8.83/10.70/19.93, 1321, 2746k | 8.94/11.04/14.82, 1339, 2285k | 6.45/7.56/9.04, 699, 2019k | 6.48/7.14/25.95, 713, 1745k |
| D walk (p95) | 11.54/11.88/48.89 (26.13), 3788k | 10.59/11.36/45.44 (21.95), 2690k | 6.62/6.76/23.64 (7.89), 1500k | 6.67/6.46/27.95 (8.32), 1138k |
| 1 Suburbs | 18.20/13.37/37.79, 1635, 3702k | 10.98/12.26/27.76, 1657, 2820k | 6.51/8.37/11.08, 659, 1645k | 6.17/6.70/9.84, 673, 1493k |
| 2 EmptyBlockA | 12.94/14.04/33.03, 1513, 4070k | 10.71/12.64/24.39, 1542, 2989k | 6.33/8.14/8.94, 625, 1692k | 6.58/8.32/22.69, 639, 1523k |
| 3 EmptyBlockB | 10.30/12.24/29.16, 1317, 3645k | 15.00/13.38/41.84, 1349, 2688k | 6.07/6.55/24.36, 701, 1825k | 7.32/10.17/30.12, 715, 1604k |
| 4 EmptyBlockC | 10.60/13.68/30.96, 1615, 4480k | 10.74/12.75/29.65, 1653, 3353k | 6.47/7.45/12.76, 720, 1896k | 6.82/7.67/11.36, 771, 1777k |
| 5 RoadAlong | 16.71/16.24/38.02, 1918, 5659k | 14.08/14.75/41.11, 1954, 4108k | 6.31/9.14/17.54, 826, 2525k | 6.39/8.95/10.18, 841, 2164k |
| 6 HouseFront | 8.08/9.91/14.96, 1131, 2126k | 8.09/9.56/15.84, 1155, 1670k | 6.51/6.25/15.62, 675, 1473k | 6.76/6.12/9.75, 690, 1207k |
| 7 Junction | 16.66/16.09/41.92, 1790, 5567k | 11.92/13.96/26.71, 1827, 4054k | 7.02/8.41/12.09, 729, 2316k | 7.07/8.25/13.04, 744, 1992k |
| 8 BorderEast | 6.85/9.93/10.56, 1269, 2685k | 6.61/8.74/11.50, 1287, 2050k | 5.27/5.46/7.69, 606, 1422k | 5.27/5.23/10.28, 614, 1200k |
| 9 BackFences | 8.99/11.96/12.65, 1523, 4003k | 8.91/10.97/12.13, 1594, 3094k | 5.97/6.36/7.02, 712, 1738k | 5.99/6.44/7.52, 765, 1624k |
| 10 CrossStreet | 8.33/11.46/11.97, 1295, 3111k | 8.30/10.85/11.03, 1319, 2544k | 6.19/6.51/7.97, 653, 1675k | 6.32/6.44/9.81, 664, 1542k |
| 11 NorthEdge | 6.38/8.22/10.28, 1001, 1755k | 6.52/7.83/14.50, 1013, 1417k | 5.29/4.89/6.56, 534, 1097k | 5.36/4.75/8.66, 544, 1015k |
| 12 Driveways | 8.12/12.11/27.01, 1589, 3806k | 8.43/11.48/15.54, 1615, 2916k | 6.17/7.64/11.32, 825, 2419k | 6.28/7.32/12.55, 838, 2056k |

- Triangles at Q10, 15 fixed spots: 50,297k -> 38,468k (-24%); every spot dropped (-27k to
  -1,551k). Draw calls rose 3-71 a spot (20,619 -> 21,015, +1.9%): lower detail splits a few batches.
- No spot is inside 1M triangles at Q10 yet; B upstairs at Q1 (531k) is the closest.
- Captures: up close, at 30 studs and inside the house the before and after are the same.

## Review (roblox-reviewer)

- High, not changed: "RenderFidelity is plugin-only, so a live unbaked build throws". The engine
  API page (MeshPart.RenderFidelity, read 2026-12-17) gives write security None, capability Basic.
- Low, fixed: the spec now checks that tagHouses itself lightens a house (IvyStem, YardHedge) and
  that the hedge keeps its collider.
- Low, not changed: the bake's timing line doesn't print the counts; the hanging-ivy models from
  CityDressing stay Automatic (outside this job).
- Fresh before commit: check.sh "All checks passed"; specs 338 passed, 0 failed.
