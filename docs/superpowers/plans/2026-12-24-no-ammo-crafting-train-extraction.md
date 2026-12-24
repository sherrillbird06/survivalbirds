# No Ammo Crafting, Train Extraction: Implementation Plan

**Goal:** Ammo is never craftable or free, and the only way home from a zone is a train you wait for.

**Architecture:** `Util/TrainSchedule` (pure) turns "seconds since the server's trains started" into what
each station's train is doing. `TravelService` opens boarding while a train is stopped and tells everyone
when one is coming. `TrainController` draws the train and sounds the horn from the same schedule, so no
new remote is needed. Contaminated loot turns clean when its carrier steps off in the Undercroft.

**Spec:** the owner's request, 2026-12-24; CLAUDE.md "NEW RULES"; SHEET: EXTRACTION BY TRAIN.

## Global Constraints

- No recipe outputs ammo; no free ammo crate. Loot, traders and NPC rewards stay.
- No helicopter, flare, helipad or rope anywhere. No raid timer. No countdown on screen for the way home.
- A train every 8 minutes (sheet: 6-10), stopped 60 s (sheet: 45-60). Horn and one line of text, no voice.
- Hatches bring you in but not home: only stations have trains.
- Not touched: guns, melee, menus, clothing, `Config/Audio`, `SoundController`, `Config/Game`.
- Nothing uploaded or imported.

## Review Focus

- A client fires a station's prompt from across the map, or with no train in: refused.
- A rider dies or walks off before the train leaves: stays behind, keeps their contaminated loot dirty.
- A teleport fails: nothing was cleaned or stashed early.
- Two stations in one area: their trains never call together.
- A player standing where the train stops: not trapped inside it.

## Tasks

- [x] **1. Ammo.** `Crafting.spec`: no recipe's output has kind "Ammo". Drop the three recipes, the
  resupply (InventoryService) and its crates (Sites, DevRangeService).
- [x] **2. Schedule.** `TrainSchedule.at(elapsed, index, count) -> (Phase, number)`, `.offset(phase, into)
  -> number`, `.untilNext(elapsed, index, count) -> number`; `Config/Trains`. Spec: phases, staggering, ends.
- [x] **3. Boarding.** `Travel.nearestStation`, `Travel.cameHome`; TravelService's station trains; hatches
  and the Haven hatch lose their way down; arrival cleans loot and counts for the Airlift quest.
- [x] **4. Client.** `TrainController`; the banner says who is aboard, with no clock.
- [x] **5. Helicopter out.** ExtractionService, landings, remotes, types, markers, HUD tag, pads.
- [x] **6. Prove it.** Gate, specs, a playtest at Haven station, roblox-reviewer, commit.
