# Undercroft Station Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the Undercroft to the owner's lit metro-station references: a ribbed concrete hall
with fluorescent strips and ochre columns, tiled tunnels at both ends, a brick-and-iron market front,
and station furniture, without moving anything players use.

**Architecture:** A pure layout module (`Shared/Util/HubLayout`, from `Config/Hub`) gives every
position; HubService builds the greybox colliders and the lights from it and places the rebuilt
Blender kit (`build_hub.py` → FBX → inventory upload → `import_hub.luau` → `Assets.Hub`). A client
controller flickers two tubes and turns the station clock's hands.

**Tech Stack:** Luau (strict), Rojo, Blender 5.2 Python (bpy), Roblox Studio MCP, Open Cloud assets API.

**Spec:** `docs/superpowers/specs/2026-12-04-undercroft-station-design.md`

## Global Constraints

- The hall stays 180 x 56 x 26 at `Hub.ORIGIN` (-3500, -400, 260); bed 16 wide, 4 deep.
- Traders, givers, spawn, board, stairwell, prompts and the safe zone don't move.
- At most 60 light instances in the hub; at most 2 ms more GPU time than today from the same viewpoint.
- Fixtures: cool white SurfaceLights pointing down, `Shadows = false`; two dead, two flickering.
- Nothing in the kit collides; HubService's greybox is the colliders. `Sky.UNDER` is untouched.
- Kit upload goes to the owner's inventory (Open Cloud assets API), never the Marketplace.
- `stylua src/` and `bash scripts/check.sh` → "All checks passed." before every commit; specs green.
- Commit as `git -c user.name=sherrillbird06 -c user.email=sherrillbird06@gmail.com commit`, messages
  end "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"; never commit `default.project.json`.

## Review Focus

1. The kit missing from a place: the station must still be lit and usable from the greybox alone
   (lights come from HubLayout, not the kit). Task 2 checks it in play with `Assets.Hub` removed.
2. A collider swallowing something players use: no bench, fence, clock post or canopy column may
   cover the spawn, a trader, a giver or the board. Task 1 spec.
3. Walking off the end of a tunnel: both tunnels closed at the far end, floor under every step.
   Task 1 spec, Task 6 walk.
4. A light snuffed inside a mesh hull (the kit's box hulls block shadowed lights): every light
   `Shadows = false`. Task 2 spec on the built lights in play.
5. Frame time on the busiest view: the light budget (Task 1 spec) and a measured render time
   (Task 6) against today's baseline (Task 0).

---

### Task 0: Baseline

- [ ] **Step 1:** In the Hub place (release 27, Play, deployed, 13:00 Clear) bind the camera at
  `ORIGIN + (85, 9, -8)` looking at `ORIGIN + (-40, 5, 4)` and record `Stats.RenderCPUFrameTime` and
  `RenderGPUFrameTime` averaged over 3 s, plus a capture. Ledger the numbers.

### Task 1: The layout

**Files:**
- Modify: `src/shared/Config/Hub.luau` (add the layout values)
- Create: `src/shared/Util/HubLayout.luau`
- Test: `src/server/Tests/HubLayout.spec.luau`

**Interfaces — Produces:**
- `Config/Hub`: `COLUMN_X0 = -80`, `COLUMN_STEP = 16`, `COLUMN_COUNT = 11`, `COLUMN_Z = 10.6`,
  `FRONT_Z = 27.6`, `BAY_WIDTH = 18`, `CANOPY = { z = 16, xs = {-72,-36,0,36,72}, front = 12, low = 12.5, high = 15 }`,
  `TUNNEL = { length = 48, width = 20, crown = 12 }`, `CLOCK = Vector3(40,0,-12)`,
  `BENCHES = { Vector3(-24,0,-20), Vector3(-48,0,-20), Vector3(56,0,-20) }`,
  `LOCKUP = { x0 = -10, x1 = 22, z0 = -28, z1 = -21, gap = { x0 = 2, x1 = 8 } }`, `LIGHT_BUDGET = 60`.
- `HubLayout.columns(): {Vector3}`, `HubLayout.beams(): {number}` (beam x's),
  `HubLayout.fixtures(): {Fixture}` with `type Fixture = { at: Vector3, tunnel: boolean, dead: boolean, flicker: boolean }`,
  `HubLayout.bays(): {Bay}` with `type Bay = { x: number, width: number, trader: string? }`,
  `HubLayout.canopyColumns(): {Vector3}`, `HubLayout.pendants(): {Vector3}`,
  `HubLayout.colliders(): {Box}` with `type Box = { name: string, size: Vector3, at: Vector3 }`
  (tunnel walls, floors, crowns and end caps, the hall's split end walls, canopy columns, benches,
  the clock post, the lock-up fence), `HubLayout.lightCount(): number`,
  `HubLayout.clockAngles(hour: number): (number, number)` (degrees, clockwise from 12).
  All positions are relative to `Hub.ORIGIN`.

- [ ] **Step 1: Write the failing specs** — `HubLayout.spec.luau`:
  - "every trader stands in its arched bay, in front of the brick": for each `Hub.TRADERS` spot a bay
    with `trader == spot.id`, `|spot.at.X - bay.x| <= bay.width/2 - 1`, `spot.at.Z < Hub.FRONT_Z - 2`.
  - "canopy columns stand clear": each canopy column ≥ 9 from every trader bay centre in x, ≥ 4 from
    every giver, the board and every hall column, ≥ 6 from the spawn (distances in the XZ plane).
  - "nothing players use is inside a collider": spawn, every trader and giver spot, the board — none
    inside any `colliders()` box (expanded by 1 stud).
  - "fixtures hang between the beams, inside the hall or a tunnel": every hall fixture ≥ 2 from every
    beam x and within |x| ≤ 88; every tunnel fixture with 90 < |x| < 90 + TUNNEL.length; exactly 2
    dead and 2 flickering, none both.
  - "both tunnels are closed at the far end and floored": for side ±1 a collider spans z ±TUNNEL.width/2
    and y -BED_DEPTH..TUNNEL.crown at x beyond `side*(90+length)`; floor boxes cover x from 90 to
    90+length.
  - "the lights fit the budget": `lightCount() <= Hub.LIGHT_BUDGET` and equals
    #fixtures (not dead) + #pendants + 4 stall lamps + 3 fires + train + stairwell.
  - "the clock reads the hour": `clockAngles(3) == (90, 0)`, `(13.5) == (45, 180)`, `(0) == (0, 0)`,
    `(23.75) == (352.5, 270)` (±1e-6).
- [ ] **Step 2:** Run specs (Studio Edit, sync, `run_specs.luau`). Expected: HubLayout.spec fails to load.
- [ ] **Step 3:** Add the Config/Hub values and write `HubLayout` (fixtures: bed row z = 0 and south
  row z = -15 at x = -72 + 16k, k = 0..9, y = H - 3.2; tunnel fixtures every 9 from 95, y = crown - 1.2,
  z = 0; dead = the hall's 3rd bed and 8th south; flicker = the 6th bed and the west tunnel's 3rd).
  Pendants: z = 19, x = -63, -45, -27, -9, 9, 27, 45, 63, y = 11.
- [ ] **Step 4:** Run specs. Expected: all pass.
- [ ] **Step 5:** stylua, check.sh, commit "Undercroft layout: every position from one module".

### Task 2: HubService builds the greybox and the lights from the layout

**Files:** Modify `src/server/Services/HubService.luau` (build(): dig-out to cover the tunnels, the
split end walls and tunnel colliders from `HubLayout.colliders()`, fixtures and pendants as lights,
hanging bulbs and the TunnelMouth box gone; fixtures tagged `StationFlicker` when flickering).

- [ ] **Step 1:** In play (Hub, kit present and kit removed), a server check: count `Light`
  instances under `Workspace.Undercroft` ≤ 60, every light `Shadows == false`, fixture lights are
  `SurfaceLight` facing down (`Face = Bottom`), dead ones disabled; walking a character to
  `ORIGIN + (±(90 + 46), -4, 0)` stays inside (Y > ORIGIN.Y - 10 after 3 s). Expected before the change:
  fails (no tunnels, bulbs are PointLights).
- [ ] **Step 2:** Implement in HubService; fixture = a 7 x 0.4 x 1.2 Neon diffuser (cool white
  rgb(236, 240, 232)) in a steel housing, `SurfaceLight` Range 18, Brightness 1.4, Angle 120.
  Pendant = warm `PointLight` Range 16, Brightness 1.2.
- [ ] **Step 3:** Re-run the check (both kit present and removed). Expected: passes; a trader, a giver,
  the stash and the board prompt still open.
- [ ] **Step 4:** stylua, check.sh, specs, commit "The Undercroft's lights and tunnels come from the layout".

### Task 3: The station's client touches

**Files:** Create `src/client/Controllers/StationController.luau` (flicker on `StationFlicker`
parts: off for 0.05-0.2 s at random 0.5-6 s gaps, the SurfaceLight and the Neon together; the clock's
`HourHand`/`MinuteHand` turned about the `ClockFace` centre from `Lighting.ClockTime` through
`HubLayout.clockAngles`, every 0.5 s). Only runs when `Workspace.Undercroft` exists.

- [ ] **Step 1:** Spec already covers `clockAngles` (Task 1). In play: the clock hands' angles match
  `clockAngles(Lighting.ClockTime)` within 1°; a flickering fixture's light toggles at least once in 10 s.
- [ ] **Step 2:** Implement; verify in play; commit "Station clock keeps the world's time; two tubes flicker".

### Task 4: The kit

**Files:** Modify `assets/blender/scripts/build_hub.py`, `scripts/studio/import_hub.luau` (LOOK for
the new names), `assets/blender/Hub_Kit.md`.

New and rebuilt pieces (all in the hall frame, positions from the spec's Layout):
- `Hall`: flat ceiling at H with cross-beams 3 deep on the column lines and ribs every 4 between,
  fixture housings at the fixture positions (housing only: HubService adds the glowing diffuser),
  ochre-clad columns on dark plinths, cream tile walls over a dark dado band (0-4), enamel boards,
  a wide yellow tactile edge strip (1.4) with studs, ballast, sleepers, rails, cable runs, grime;
  end walls with the tunnel openings.
- `Tunnel` (built once along -x, placed mirrored for east): rounded crown, ribbed tile lining with a
  dark lower band, a narrow walkway, cable runs on brackets, ballast, sleepers, rails, wall lamps
  (dead), seepage streaks.
- `Collapse`: fallen lining slabs and rubble filling the east tunnel's end.
- `BrickFront`: the brick station building's face along the north wall, arched bays at the trader x's,
  round-headed windows with glazing bars and stone sills between, piers, a corbelled cornice.
- `CanopyBay`: a fluted cast-iron column with ornate brackets, the beams to the brick, and an 36-long
  stretch of ridged roof (corrugated sheet and dirty glazing).
- `Pendant`: a warm enamel shade on a rod.
- `Bench`, `Bin`, `ClockPost` (with separate `ClockFace`, `HourHand`, `MinuteHand` meshes),
  `DangerSign`, `FencePanel` (chain-link on a tube frame).
- Stalls: keep counters, shelves and goods; drop the tin roof and side walls.

- [ ] **Step 1:** Build in Blender, render the viewport from the Task 0 viewpoint and two more
  (market, tunnel), compare with refs 1-3. Expected: the references' read (cool ceiling with strips,
  ochre columns, brick arches with iron canopy, tiled tunnel) at under ~40k triangles for the kit.
- [ ] **Step 2:** Export FBX; upload to the owner's inventory (Open Cloud `POST /assets/v1/assets`,
  Model, `asset:write`); insert into the Hub place as `HubKit`; run `import_hub.luau`; serialize to
  `assets/roblox/Hub.rbxm`. Expected: `Assets.Hub` holds every piece above.
- [ ] **Step 3:** Commit "The Undercroft kit rebuilt to the station references".

### Task 5: Placing the kit

**Files:** Modify `src/server/Services/HubService.luau` (`dress()`: place Tunnel ×2, Collapse,
BrickFront, CanopyBay ×5, Pendant ×8, Bench ×3, Bin, ClockPost, DangerSign, FencePanel round the
lock-up; Barricade moved to the west tunnel's end; HIDE/REMOVE updated; DANGER and NO WAY THROUGH
text via `boardText`).

- [ ] **Step 1:** In play, a server check: every piece named above is under `Workspace.Undercroft`
  once (×n where placed n times). Expected before: fails.
- [ ] **Step 2:** Implement; re-run. Expected: passes.
- [ ] **Step 3:** stylua, check.sh, specs, commit "HubService places the rebuilt station".

### Task 6: Verify against the references

- [ ] **Step 1:** Captures from the Task 0 viewpoint, the market (from `ORIGIN + (-80, 6, 6)` toward
  `(40, 8, 20)`), the tunnel (`ORIGIN + (80, 2, 0)` toward `(140, 2, 0)`), the south platform
  (`ORIGIN + (60, 6, -6)` toward `(0, 4, -24)`), each beside its reference. Judge against the bar.
- [ ] **Step 2:** Render times at the Task 0 viewpoint: GPU within baseline + 2 ms.
- [ ] **Step 3:** Walk both tunnels to their ends; open a trader, a giver, the stash, the wardrobe,
  the workbench, the board; climb the stairwell prompt.
- [ ] **Step 4:** Fix what the captures show; ledger each.

### Task 7: Release 28 (0.19.0)

- [ ] **Step 1:** `Config/Game` VERSION "0.19.0" and patch note; CHANGELOG entry; PROJECT_NOTES.
- [ ] **Step 2:** Copy release27 files to release28; per place: open, sync, set `Map.AREA`, (Hub:
  replace `ReplicatedStorage.Assets.Hub` from `assets/roblox/Hub.rbxm`), save, Publish As, verify
  `updateTime`.
- [ ] **Step 3:** Commit "0.19.0: the Undercroft rebuilt".
