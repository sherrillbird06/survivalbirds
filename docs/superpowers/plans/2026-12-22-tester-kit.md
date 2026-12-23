# Tester Kit Implementation Plan

**Goal:** Testers can put on any weapon with ammo from a menu and meet enemies more often, without
touching real saves or normal players.

**Architecture:** One server-only config module (`src/server/Config/TestMode.luau`) holds the switch,
the tester list and the encounter multiplier. The server decides who is a tester; the client only
draws the menu and asks. Testers load a separate save.

**Spec:** the owner's request, 2026-12-22 (this file restates it under Global Constraints).

## Global Constraints

- Every gun and melee weapon in Config/Items, with ammo, from a keyboard and controller menu.
- One encounter multiplier, applied only around testers.
- With the switch on: everyone in Studio, and on live servers only the listed user ids.
- `ENABLED = false` in every commit; a spec fails if it is left on.
- Real saved data is never read or written for a tester.
- No zone kit, ground, plant or lighting files.

## Review Focus

- A normal player fires the remote by hand: refused.
- A tester's items reach a normal player (trade, death pack, dropped stack): refused both ways.
- A tester shoots a normal player, who would lose real gear: no damage either way.
- A bad multiplier (0, negative, NaN, huge): clamped to 1..10.
- A full pack: the pick says so, and nothing is half given.

## Tasks

- [x] **1. Config and rules.** `TestMode.allows(userId, inStudio, enabled)`,
  `TestMode.isTester(player)`, `TestMode.mixed(a, b)`, `TestMode.encounterScale(player)`,
  `TestMode.cleanScale(value)`; `Items.weapons()`, `Items.ammoFor(caliber)`;
  `Encounters.quietOver(elapsed, quiet, scale?)`, `Encounters.quietChance(level, scale?)`.
  Specs: `TestMode.spec.luau`, `Encounters.spec.luau`.
- [x] **2. Separate save.** DataService loads testers from `PlayerProfile_Test`.
- [x] **3. Keep testers apart.** PvpService, TradeService and LootService refuse mixed pairs.
- [x] **4. Encounters.** EncounterService and SpawnService use the tester's scale.
- [x] **5. Menu.** `Net.TestKit` (item id), `TestKitService`, `TestKitController`
  (P, or hold D-pad down).
- [x] **6. Verify.** check.sh, all specs in Studio, a dev range playtest, roblox-reviewer, commit.
