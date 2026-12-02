# Tester Feedback Round 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the weapon-draw freeze, give players something to fight, zone the radiation with loot that pays for hot air, leave a pack instead of a body on death, and add makeshift guns.

**Architecture:** Pure rules in `src/shared/Config` and `src/shared/Util` (specs in `src/server/Tests`), thin server services applying them. One new service (`EncounterService`) and one new config (`Config/Encounters`); everything else edits existing modules.

**Tech Stack:** Luau (strict), Rojo, Roblox Studio specs via `scripts/studio/run_specs.luau`, `bash scripts/check.sh`.

**Spec:** docs/superpowers/specs/2026-12-02-tester-feedback-design.md

## Global Constraints

- No new 3D models; reuse baked assets (Assets.Gear rucksacks, Assets.Weapons P9/R4).
- No HUD additions; the board text is the only new UI copy.
- Text shown to players is upper-case notices in the existing voice.
- `--!strict` everywhere; `bash scripts/check.sh` clean (stylua, selene, luau-lsp).
- Commit as sherrillbird06, messages ending `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. Holstering with every hotbar slot full (rifle on the back, pistol on the thigh, knife at the hip) — the player must still move.
2. Standing in a clean district wearing a mask with no filter — no dose, no alarm, no filter burn.
3. An encounter spot that lands on a roof, in water or inside a shelter zone — rejected, retried elsewhere.
4. A player dying with nothing but the issued kit — no empty pack is left.
5. Crafting a Scrap Pistol with a full pack — nothing spent, "NO ROOM FOR IT".

---

### Task 1: Weapons are placed before they're joined

**Files:** Modify `src/shared/Util/WeaponModel.luau`, `src/server/Services/CombatService/init.luau` (updateSlung, equip), `src/server/Services/AiService/NpcFactory.luau`. Test: create `src/server/Tests/WeaponModel.spec.luau`.

**Interfaces — Produces:** `WeaponModel.sling(model: Model, body: BasePart, offset: CFrame): Weld` (pivots the model so the Handle sits at `body.CFrame * offset`, then welds Handle to body with `C0 = offset`, weld parented to the Handle); `WeaponModel.placeInHand(character: Model, tool: Tool)` (pivots the tool so the Handle sits at `RightHand.CFrame * RightGripAttachment.CFrame * tool.Grip:Inverse()`; no-op without a hand).

- [ ] Spec: `sling` on a body part at `CFrame.new(3000, 10, -3000) * CFrame.Angles(0, 1, 0)` leaves the Handle within 0.01 studs of `body.CFrame * offset`, and the weld has Part0 body, Part1 Handle, C0 offset. `placeInHand` on a model with a RightHand part (far from origin) and a RightGripAttachment puts the Handle within 0.01 of the grip frame.
- [ ] Run specs: FAIL (`sling` is nil).
- [ ] Implement both; use `sling` in `updateSlung`, `placeInHand` before every `EquipTool` (player and NPC).
- [ ] Run specs: PASS. Studio play: holster with the pistol slung, hold W 1.5 s: moved > 10 studs; draw, hold S: moved > 10.
- [ ] Commit.

### Task 2: Radiation by district

**Files:** Modify `src/shared/Config/Radiation.luau`, `src/server/Services/RadiationService.luau`, `src/client/Controllers/HudController/Radiation.luau`, `ActionController.luau`, `SoundController.luau`, `BreathController.luau`, `WatchController.luau`, `TravelController.luau`. Test: create `src/server/Tests/Radiation.spec.luau`.

**Interfaces — Produces:** `Radiation.DISTRICT_LEVEL: {[string]: number}` (Suburbs 0, Hospital 0, Ridge 0, Reservoir 1, RailYard 1, Downtown 1, Port 1, Financial 2, Industrial 2, Contested 3); `Radiation.SHELTERED_ZONES = {"Safehouse","Clinic","Shelter"}`; `Radiation.levelAt(position: Vector3): number` (district level, 1 off the districts); `Radiation.describe(level: number): string` ("CLEAN AIR", "LIGHT", "HOT", "DEADLY"); character attribute `SafeAir: boolean` (clean or level 0).

- [ ] Spec: every Map district has a level 0-3; clean districts cover ≥ 1/3 of the districts' cells; every surface area (Areas.SURFACE) has a clean district; `levelAt(Map.SITES.Haven.position) == 0`; `levelAt` of the Contested centre is 3; `describe(0) == "CLEAN AIR"`.
- [ ] Run: FAIL. Implement. RadiationService: in a sheltered zone or level 0 → dose decays at DECAY_SAFE, no filter burn, no damage; sets `SafeAir`. Clients use `SafeAir` where they used `CleanAir` (TradeController keeps `CleanAir`). Board buttons read `Uptown station · HOT`.
- [ ] Run: PASS; play: in the Suburbs with no filter, dose stays 0. Commit.

### Task 3: Loot pays for the air

**Files:** Modify `src/shared/Config/Loot.luau`, `src/shared/Config/LootTables.luau`, `src/server/Services/LootService.luau`. Test: create `src/server/Tests/Loot.spec.luau`.

**Interfaces — Consumes:** `Radiation.levelAt`. **Produces:** `Loot.LEVELS: {[number]: {emptyChance, level, bias, extraRoll, weaponChance, filterChance}}` for 0..3, `Loot.forLevel(level: number)` (clamped 0..3); `TIERS` removed.

- [ ] Spec: from level 0 to 3, emptyChance strictly falls and level, bias, extraRoll, filterChance strictly rise; weaponChance is 0 at levels 0-1 and > 0 at 2-3; `forLevel(9)` is level 3's, `forLevel(-1)` level 0's; a generic table (House) gives Filter ≥ 15% of its weight.
- [ ] Run: FAIL. Implement: containers roll by `Radiation.levelAt`; an extra `AnyWeapon` roll at `weaponChance`, an extra Filter at `filterChance`; NPC drops use the victim spot's bias; generic filter share 0.2.
- [ ] Run: PASS. Commit.

### Task 4: Encounters

**Files:** Create `src/shared/Config/Encounters.luau`, `src/server/Services/EncounterService.luau`; modify `src/server/Services/SpawnService.luau`. Test: create `src/server/Tests/Encounters.spec.luau`.

**Interfaces — Produces:** `Encounters.pick(level: number, night: boolean, rng: Random): Group` where `Group = {kind: "Squad"|"Pack", faction: string?, roles: {string}?, creature: string?}`; constants `QUIET_SECONDS {min=75,max=120}`, `RANGE {min=140,max=220}`, `NEAR = 350`, `LEAVE = 900`, `MAX_PER_PLAYER = 2`, `MAX_TOTAL = 12`.

- [ ] Spec: every level 0..3 (day and night) picks a valid group (known faction or creature); level 0 never picks Militia, Cultists or Stalker; the mean squad size at level 3 exceeds level 0's over 200 picks.
- [ ] Run: FAIL. Implement; EncounterService ticks every 5 s; spots on ground (hit within 4 studs of the terrain/street height, not water, not in a sheltered/safe zone). SpawnService quiet chances 0.15/0.1/0, activation 850.
- [ ] Run: PASS; play: walking in the Suburbs meets a group within ~2 minutes. Commit.

### Task 5: Death pack

**Files:** Modify `src/server/Services/LootService.luau`, `PvpService.luau`, `ExpeditionService.luau`, `SessionService.luau`; `src/shared/Config/GearLooks.luau`. Test: extend `src/server/Tests/GearLooks.spec.luau`.

**Interfaces — Produces:** `GearLooks.packStyle(rarity: string?): string` (the Backpack style for that rarity, else "RopeSackCanvas"); `LootService.dropPack(owner: string, look: string, rolls: {Roll}, at: Vector3, lifetime: number)`.

- [ ] Spec: `packStyle("Standard") == "RucksackOlive"`, `packStyle(nil) == "RopeSackCanvas"`.
- [ ] Run: FAIL. Implement: pack lies on the ground, anchored, non-colliding, prompt "Open" / "<NAME>'S PACK", hold 0.6 s; opening spills its rolls as public drops and removes it; it goes after `lifetime`. Players' bodies aren't kept on respawn.
- [ ] Run: PASS; play: kill self with loot → one pack, no body after respawn. Commit.

### Task 6: Makeshift guns

**Files:** Modify `src/shared/Config/Items.luau`, `src/shared/Config/Crafting.luau`, `src/server/Services/CraftingService.luau`. Test: create `src/server/Tests/Crafting.spec.luau`.

**Interfaces — Produces:** items `ScrapPistol` (weaponId P9Sidearm, Sidearm) and `ScrapCarbine` (weaponId R4Carbine, Primary); `Recipe.rarity: string?`, `Recipe.condition: number?`.

- [ ] Spec: both recipes exist, need the bench, output Weapon templates, rarity "Worn", condition 0.55; ScrapCarbine costs more Scrap than ScrapPistol.
- [ ] Run: FAIL. Implement: a weapon output is `ItemRoll.equipment(template, rarity, 0, rng)` with `condition` set.
- [ ] Run: PASS; play: craft at the bench, it equips and fires. Commit.

### Task 7: Ship

- [ ] Full specs + `bash scripts/check.sh` green; final review (fresh reviewer).
- [ ] Version 0.15.0, CHANGELOG, PROJECT_NOTES.
- [ ] Bake North, Suburbs, SouthEast from fresh builds; build Hub; publish the four places; push.
